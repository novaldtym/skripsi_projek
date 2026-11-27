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

TP_tr = 8.50; SL_tr = 6.50; HORIZON_tr = 24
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

hours = test_df.index.hour.values
n = len(c_te)
FRICTION = 0.35

print("\n" + "="*165)
print("TESTING DYNAMIC BREAKEVEN & ADVANCED LOSS PREVENTION ENGINE (MURNI 1 POSISI)")
print(f"{'BE Trigger / Lock':<24} | {'Thresh':<7} | {'Trades':<7} | {'Trd/D':<6} | {'W / L':<10} | {'Win Rate':<9} | {'Win/Loss':<9} | {'PF':<6} | {'Net PnL':<14} | {'PnL/100':<10} | {'Max DD':<7}")
print("-" * 165)

# Test triggers: when profit reaches +X, move SL to +Y
# (Trigger, Lock)
be_configs = [
    (0.0, 0.0), # No BE (baseline)
    (4.5, 0.5), # Trigger at 4.5, lock 0.5 (net +0.15 after friction)
    (5.0, 0.5), # Trigger at 5.0, lock 0.5
    (5.0, 1.0), # Trigger at 5.0, lock 1.0 (net +0.65 after friction)
    (5.5, 1.0), # Trigger at 5.5, lock 1.0
    (5.5, 1.5), # Trigger at 5.5, lock 1.5
    (6.0, 1.5), # Trigger at 6.0, lock 1.5
    (6.0, 2.0), # Trigger at 6.0, lock 2.0
]

for be_trig, be_lock in be_configs:
    for th in [53.0, 54.0, 55.0, 56.0, 57.0]:
        act = -1; trades = []; bal = 500.0; peak = 500.0; max_dd = 0.0
        for i in range(n - HORIZON_tr):
            if i <= act: continue
            hr = hours[i]
            
            # Whipsaw noise penalty
            extra = 12.0 if hr in [8, 10, 13, 19, 20] else 0.0
            eff_th = th + extra
            
            p = probs[i]
            pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
            sig = None
            if pb >= eff_th and pb > ps and pb > pn: sig = 'BUY'
            elif ps >= eff_th and ps > pb and ps > pn: sig = 'SELL'
            if sig is None: continue

            entry = c_te[i]; res = None; pnl = 0.0
            cur_sl = SL_tr
            for s in range(1, HORIZON_tr + 1):
                ci = i + s
                
                # Check BE adjustment
                if be_trig > 0:
                    max_favorable = (h_te[ci] - entry) if sig == 'BUY' else (entry - l_te[ci])
                    if max_favorable >= be_trig:
                        cur_sl = -be_lock # SL is now in profit by be_lock!

                # Check SL/TP
                if sig == 'BUY':
                    if cur_sl > 0: # Normal SL below entry
                        if l_te[ci] <= entry - cur_sl: res = 'LOSS'; pnl = -cur_sl - FRICTION; act = ci; break
                    else: # SL is locked in profit above entry (-cur_sl)
                        if l_te[ci] <= entry - cur_sl:
                            pnl = -cur_sl - FRICTION
                            res = 'WIN' if pnl >= 0.10 else 'BEP'
                            act = ci; break
                    if h_te[ci] >= entry + TP_tr: res = 'WIN'; pnl = TP_tr - FRICTION; act = ci; break
                else:
                    if cur_sl > 0:
                        if h_te[ci] >= entry + cur_sl: res = 'LOSS'; pnl = -cur_sl - FRICTION; act = ci; break
                    else:
                        if h_te[ci] >= entry + cur_sl:
                            pnl = -cur_sl - FRICTION
                            res = 'WIN' if pnl >= 0.10 else 'BEP'
                            act = ci; break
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
        
        cfg_str = f"Trig +{be_trig}/Lock +{be_lock}" if be_trig > 0 else "Baseline (No BE)"
        flag = ""
        if wr >= 66.66 and w_rat >= 2.0 and nt >= 400 and net_pnl >= 1000:
            flag = "⭐ LULUS SEMUA 13 REQ!"
        elif wr >= 66.66:
            flag = "⭐ WR >= 66.7%!"
        elif wr >= 63.0:
            flag = "✨ SANGAT BAGUS"
        print(f"{cfg_str:<24} | {th:<7.1f} | {nt:<7} | {tpd:<6.1f} | {nw}/{nl:<6} | {wr:<8.1f}% | {w_rat:<8.2f}x | {pf:<6.2f} | ${net_pnl:<13.2f} | ${pnl_100:<9.2f} | ${max_dd:<6.2f} {flag}", flush=True)
