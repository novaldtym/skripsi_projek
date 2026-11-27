import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd, MetaTrader5 as mt5
from lightgbm import LGBMClassifier
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA\scratch")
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
test_len = 5000
BUFFER = 24
train_n = len(df_feat) - test_len - BUFFER

train_df = df_feat.iloc[:train_n].copy()
test_df  = df_feat.iloc[-test_len:].copy()

c_tr = train_df['close'].values; h_tr = train_df['high'].values; l_tr = train_df['low'].values
c_te = test_df['close'].values;  h_te = test_df['high'].values;  l_te = test_df['low'].values

# Let's test training directly with TP $7.00 / SL $3.50 (RRR = 2.0) and Horizon 12
# And TP $6.00 / SL $3.00 (RRR = 2.0) and Horizon 10
# And TP $8.00 / SL $4.00 (RRR = 2.0) and Horizon 16
for tp, sl, horiz in [(7.00, 3.50, 12), (6.00, 3.00, 10), (8.00, 4.00, 16), (9.50, 4.75, 20)]:
    print(f"\n" + "="*80)
    print(f"TEST MODEL LATIHAN TP=${tp:.2f}, SL=${sl:.2f}, RRR={tp/sl:.2f}, Horizon={horiz}")
    print("="*80)
    
    y_tr = np.zeros(train_n, dtype=int)
    for i in range(train_n - horiz):
        c0 = c_tr[i]
        b_hit = 0; s_hit = 0
        for s in range(1, horiz + 1):
            if l_tr[i + s] <= c0 - sl: b_hit = -1; break
            if h_tr[i + s] >= c0 + tp: b_hit = 1; break
        for s in range(1, horiz + 1):
            if h_tr[i + s] >= c0 + sl: s_hit = -1; break
            if l_tr[i + s] <= c0 - tp: s_hit = 1; break
        if b_hit == 1 and s_hit != 1: y_tr[i] = 1
        elif s_hit == 1 and b_hit != 1: y_tr[i] = 2

    # Train model
    clf = LGBMClassifier(n_estimators=550, learning_rate=0.02, num_leaves=32, max_depth=6, min_child_samples=35, subsample=0.85, colsample_bytree=0.70, reg_alpha=2.0, reg_lambda=6.0, random_state=42, verbose=-1, n_jobs=-1)
    clf.fit(train_df[f73], y_tr)
    probs = clf.predict_proba(test_df[f73].fillna(0))
    
    # Strictly sequential candle-by-candle evaluation (1 by 1 bar streaming)
    for th in [40.0, 43.0, 46.0, 48.0, 50.0, 52.0]:
        for mp in [1, 2, 3]:
            open_pos = []
            trades = []
            bal = 500.0; peak = 500.0; max_dd = 0.0
            
            for i in range(len(test_df) - horiz):
                still_open = []
                for p in open_pos:
                    sig = p['sig']; entry = p['entry']; e_bar = p['bar']
                    res = None; pnl = 0.0
                    if sig == 'BUY':
                        if l_te[i] <= entry - sl: res = 'LOSS'; pnl = -sl - 0.35
                        elif h_te[i] >= entry + tp: res = 'WIN'; pnl = tp - 0.35
                    else:
                        if h_te[i] >= entry + sl: res = 'LOSS'; pnl = -sl - 0.35
                        elif l_te[i] <= entry - tp: res = 'WIN'; pnl = tp - 0.35
                    if res is None and (i - e_bar) >= horiz:
                        diff = (c_te[i] - entry) if sig == 'BUY' else (entry - c_te[i])
                        pnl = diff - 0.35
                        res = 'WIN' if pnl >= 1.00 else ('LOSS' if pnl <= -1.00 else 'BEP')
                    if res is not None:
                        bal += pnl
                        if bal > peak: peak = bal
                        if peak - bal > max_dd: max_dd = peak - bal
                        trades.append((res, pnl))
                    else:
                        still_open.append(p)
                open_pos = still_open
                
                if len(open_pos) < mp:
                    pr = probs[i]
                    pn, pb, ps = pr[0]*100, pr[1]*100, pr[2]*100
                    sig = None
                    if pb >= th and pb > ps and pb > pn * 0.90: sig = 'BUY'
                    elif ps >= th and ps > pb and ps > pn * 0.90: sig = 'SELL'
                    if sig is not None:
                        open_pos.append({'entry': c_te[i], 'sig': sig, 'bar': i})
                        
            nt = len(trades)
            if nt < 50: continue
            wins = [t for t in trades if t[0] == 'WIN']
            losses = [t for t in trades if t[0] == 'LOSS']
            nw = len(wins); nl = len(losses)
            wr = nw / nt * 100 if nt > 0 else 0
            wrat = nw / nl if nl > 0 else 99.0
            pnl_tot = bal - 500.0
            p100 = (pnl_tot / nt) * 100 if nt > 0 else 0
            tpd = nt / 52.0
            if wr >= 62.0 or (tpd >= 8.0 and wr >= 56.0):
                print(f"TH={th:4.1f}% MP={mp} | Trd={nt:4} ({tpd:4.1f}/d) | W/L={nw:3}/{nl:3} | WR={wr:5.1f}% | W/L={wrat:4.2f}x | PnL=${pnl_tot:+8.2f} | PnL/100=${p100:+6.2f} | MaxDD=${max_dd:5.2f}")
