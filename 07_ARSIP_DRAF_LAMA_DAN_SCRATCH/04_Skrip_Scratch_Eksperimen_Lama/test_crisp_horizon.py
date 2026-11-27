import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd, MetaTrader5 as mt5
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, os.path.join(BASE_DIR, "scratch"))
from test_master_feature_refinement import extract_master_features

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
mt5.initialize(path=MT5_PATH)
symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
n_candles = 25000
r_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, n_candles)
try: r_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, n_candles)
except: r_dxy = None
mt5.shutdown()

df = pd.DataFrame(r_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_dxy = pd.DataFrame(r_dxy) if r_dxy is not None else None
if df_dxy is not None:
    df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

df_feat, f65, f73 = extract_master_features(df, df_dxy=df_dxy)
test_len = 5000; BUFFER = 32; train_n = len(df_feat) - test_len - BUFFER

train_df = df_feat.iloc[:train_n].copy()
test_df  = df_feat.iloc[-test_len:].copy()

c_tr = train_df['close'].values; h_tr = train_df['high'].values; l_tr = train_df['low'].values
c_te = test_df['close'].values;  h_te = test_df['high'].values;  l_te = test_df['low'].values

# Let's test training with faster execution targets:
# Target 1: TP=7.50, SL=5.50, Horizon=16 (4 hours)
# Target 2: TP=8.00, SL=5.80, Horizon=18
# Target 3: TP=8.50, SL=6.00, Horizon=20
targets = [
    (7.50, 5.50, 16),
    (8.00, 5.80, 18),
    (8.00, 6.00, 20),
    (8.50, 6.00, 20),
    (8.50, 6.50, 24)
]

hours = test_df.index.hour.values
n = len(c_te)
FRICTION = 0.35

print("\n" + "="*165)
print("TESTING CRISP HORIZON RETRAINING FOR RAPID TRADE RESOLUTION & HIGH WIN RATE")
print(f"{'Target Setup':<24} | {'Thresh':<7} | {'Trades':<7} | {'Trd/D':<6} | {'W / L':<10} | {'Win Rate':<9} | {'Win/Loss':<9} | {'PF':<6} | {'Net PnL':<14} | {'PnL/100':<10} | {'Max DD':<7}")
print("-" * 165)

for TP_tr, SL_tr, HORIZON_tr in targets:
    y_tr = np.zeros(train_n, dtype=int)
    for i in range(train_n - HORIZON_tr):
        c0 = c_tr[i]
        b_hit = 0; s_hit = 0
        for s in range(1, HORIZON_tr + 1):
            if l_tr[i + s] <= c0 - SL_tr: b_hit = -1; break
            if h_tr[i + s] >= c0 + TP_tr: b_hit = 1; break
        for s in range(1, HORIZON_tr + 1):
            if h_tr[i + s] >= c0 + SL_tr: s_hit = -1; break
            if l_tr[i + s] <= c0 - TP_tr: s_hit = 1; break
        if b_hit == 1 and s_hit != 1: y_tr[i] = 1
        elif s_hit == 1 and b_hit != 1: y_tr[i] = 2

    w_tr = np.ones(train_n)
    w_tr[(y_tr == 1) & (train_df['Bull_Ribbon_M15'].values == 1)] = 1.4
    w_tr[(y_tr == 2) & (train_df['Bear_Ribbon_M15'].values == 1)] = 1.4

    clf = LGBMClassifier(n_estimators=550, learning_rate=0.02, num_leaves=35, max_depth=6, min_child_samples=40,
                         subsample=0.85, subsample_freq=1, colsample_bytree=0.68, reg_alpha=2.2, reg_lambda=7.0,
                         random_state=42, verbose=-1, n_jobs=-1)
    clf.fit(train_df[f73], y_tr, sample_weight=w_tr)
    probs = clf.predict_proba(test_df[f73])

    # Test thresholds
    for th in [52.0, 54.0, 55.0, 56.0, 57.0, 58.0, 59.0, 60.0]:
        act = -1; trades = []; bal = 500.0; peak = 500.0; max_dd = 0.0
        for i in range(n - HORIZON_tr):
            if i <= act: continue
            hr = hours[i]
            
            # Whipsaw penalty
            extra = 12.0 if hr in [8, 10, 13, 19, 20] else 0.0
            eff_th = th + extra
            
            p = probs[i]
            pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
            sig = None
            if pb >= eff_th and pb > ps and pb > pn: sig = 'BUY'
            elif ps >= eff_th and ps > pb and ps > pn: sig = 'SELL'
            if sig is None: continue

            entry = c_te[i]; res = None; pnl = 0.0
            for s in range(1, HORIZON_tr + 1):
                ci = i + s
                if sig == 'BUY':
                    if l_te[ci] <= entry - SL_tr: res = 'LOSS'; pnl = -SL_tr - FRICTION; act = ci; break
                    if h_te[ci] >= entry + TP_tr: res = 'WIN'; pnl = TP_tr - FRICTION; act = ci; break
                else:
                    if h_te[ci] >= entry + SL_tr: res = 'LOSS'; pnl = -SL_tr - FRICTION; act = ci; break
                    if l_te[ci] <= entry - TP_tr: res = 'WIN'; pnl = TP_tr - FRICTION; act = ci; break

            if res is None:
                cx = c_te[i + HORIZON_tr]
                raw = (cx - entry) if sig == 'BUY' else (entry - cx)
                pnl = raw - FRICTION
                res = 'WIN' if pnl >= 1.0 else ('LOSS' if pnl <= -1.0 else 'BEP')
                act = i + HORIZON_tr

            bal += pnl
            if bal > peak: peak = bal
            dd = peak - bal
            if dd > max_dd: max_dd = dd
            trades.append((res, pnl))

        nt = len(trades)
        wins = [t for t in trades if t[0] == 'WIN']
        losses = [t for t in trades if t[0] == 'LOSS']
        nw = len(wins); nl = len(losses)
        wr = (nw / nt * 100) if nt > 0 else 0
        w_rat = (nw / nl) if nl > 0 else 99.0
        tot_win = sum(t[1] for t in wins)
        tot_loss = abs(sum(t[1] for t in losses))
        pf = (tot_win / tot_loss) if tot_loss > 0 else 99.0
        net_pnl = bal - 500.0
        pnl_100 = (net_pnl / nt) * 100 if nt > 0 else 0
        tpd = nt / 52.0
        
        t_str = f"TP{TP_tr}/SL{SL_tr}/H{HORIZON_tr}"
        flag = ""
        if wr >= 66.66 and w_rat >= 2.0: flag = "⭐ WIN RATE >= 66.7%!"
        elif wr >= 63.0: flag = "✨ SANGAT BAGUS"
        print(f"{t_str:<24} | {th:<7.1f} | {nt:<7} | {tpd:<6.1f} | {nw}/{nl:<6} | {wr:<8.1f}% | {w_rat:<8.2f}x | {pf:<6.2f} | ${net_pnl:<13.2f} | ${pnl_100:<9.2f} | ${max_dd:<6.2f} {flag}", flush=True)
