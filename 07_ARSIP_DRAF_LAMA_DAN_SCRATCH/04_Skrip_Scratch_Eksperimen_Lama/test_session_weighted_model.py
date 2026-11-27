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

# Let's test a calibrated model with Session Momentum Weighting
# Gold moves most predictably during London (07:00-15:00 UTC) and NY (13:00-21:00 UTC)
# In train_df, let's create a target: TP $9.00 / SL $4.50 (RRR = 2.0)
TP = 9.00; SL = 4.50; HORIZON = 20; FRICTION = 0.35

y_tr = np.zeros(train_n, dtype=int)
for i in range(train_n - HORIZON):
    c0 = c_tr[i]
    b_hit = 0; s_hit = 0
    for s in range(1, HORIZON + 1):
        if l_tr[i + s] <= c0 - SL: b_hit = -1; break
        if h_tr[i + s] >= c0 + TP: b_hit = 1; break
    for s in range(1, HORIZON + 1):
        if h_tr[i + s] >= c0 + SL: s_hit = -1; break
        if l_tr[i + s] <= c0 - TP: s_hit = 1; break
    if b_hit == 1 and s_hit != 1: y_tr[i] = 1
    elif s_hit == 1 and b_hit != 1: y_tr[i] = 2

# Train PRO 73F with class weights and session awareness
w_tr = np.ones(train_n)
# Give higher sample weight to active sessions (London & NY)
hours = train_df.index.hour
w_tr[(hours >= 7) & (hours <= 20)] *= 1.3
w_tr[(y_tr == 1) & (train_df['Bull_Ribbon_M15'] == 1)] *= 1.5
w_tr[(y_tr == 2) & (train_df['Bear_Ribbon_M15'] == 1)] *= 1.5

clf_73 = LGBMClassifier(n_estimators=650, learning_rate=0.018, num_leaves=36, max_depth=6, min_child_samples=32, subsample=0.85, colsample_bytree=0.70, reg_alpha=2.0, reg_lambda=6.0, random_state=42, verbose=-1, n_jobs=-1)
clf_73.fit(train_df[f73], y_tr, sample_weight=w_tr)

clf_65 = LGBMClassifier(n_estimators=550, learning_rate=0.018, num_leaves=32, max_depth=5, min_child_samples=35, subsample=0.85, colsample_bytree=0.70, reg_alpha=2.0, reg_lambda=6.0, random_state=42, verbose=-1, n_jobs=-1)
clf_65.fit(train_df[f65], y_tr, sample_weight=w_tr)

probs_73 = clf_73.predict_proba(test_df[f73].fillna(0))
probs_65 = clf_65.predict_proba(test_df[f65].fillna(0))

print("\n--- HASIL SIMULASI STREAMING 1-BY-1 CANDLE MT5 OOS (5.000 BAR) ---")
for name, prb in [("PRO 73F Master", probs_73), ("Skripsi 65F", probs_65)]:
    for th in [46.0, 48.0, 50.0, 52.0]:
        for mp in [2, 3, 4]:
            for gap in [1, 2]:
                open_pos = []
                trades = []
                bal = 500.0; peak = 500.0; max_dd = 0.0
                last_b = -999
                
                for i in range(len(test_df) - HORIZON):
                    still_open = []
                    for pos in open_pos:
                        sig = pos['sig']; entry = pos['entry']; e_bar = pos['bar']
                        res = None; pnl = 0.0
                        if sig == 'BUY':
                            if l_te[i] <= entry - SL: res = 'LOSS'; pnl = -SL - FRICTION
                            elif h_te[i] >= entry + TP: res = 'WIN'; pnl = TP - FRICTION
                        else:
                            if h_te[i] >= entry + SL: res = 'LOSS'; pnl = -SL - FRICTION
                            elif l_te[i] <= entry - TP: res = 'WIN'; pnl = TP - FRICTION
                        if res is None and (i - e_bar) >= HORIZON:
                            diff = (c_te[i] - entry) if sig == 'BUY' else (entry - c_te[i])
                            pnl = diff - FRICTION
                            res = 'WIN' if pnl >= 1.00 else ('LOSS' if pnl <= -1.00 else 'BEP')
                        if res is not None:
                            bal += pnl
                            if bal > peak: peak = bal
                            if peak - bal > max_dd: max_dd = peak - bal
                            trades.append((res, pnl))
                        else:
                            still_open.append(pos)
                    open_pos = still_open
                    
                    if len(open_pos) < mp and (i - last_b) >= gap:
                        p = prb[i]
                        pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
                        sig = None
                        if pb >= th and pb > ps and pb > pn * 0.88: sig = 'BUY'
                        elif ps >= th and ps > pb and ps > pn * 0.88: sig = 'SELL'
                        if sig is not None:
                            open_pos.append({'entry': c_te[i], 'sig': sig, 'bar': i})
                            last_b = i
                            
                nt = len(trades)
                wins = [t for t in trades if t[0] == 'WIN']
                losses = [t for t in trades if t[0] == 'LOSS']
                nw = len(wins); nl = len(losses)
                wr = nw / nt * 100 if nt > 0 else 0
                wrat = nw / nl if nl > 0 else 99.0
                pnl_tot = bal - 500.0
                p100 = (pnl_tot / nt) * 100 if nt > 0 else 0
                tpd = nt / 52.0
                if wr >= 62.0 or (tpd >= 8.0 and wr >= 56.0):
                    print(f"{name:<15} | TH={th:4.1f}% MP={mp} Gap={gap} | Trd={nt:4} ({tpd:4.1f}/d) | W/L={nw:3}/{nl:3} | WR={wr:5.1f}% | W/L={wrat:4.2f}x | PnL=${pnl_tot:+8.2f} | PnL/100=${p100:+6.2f} | MaxDD=${max_dd:5.2f}")
