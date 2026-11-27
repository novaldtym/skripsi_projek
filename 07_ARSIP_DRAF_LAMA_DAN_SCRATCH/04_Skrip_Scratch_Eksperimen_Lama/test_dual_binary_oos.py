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

TP = 9.50; SL = 5.00; HORIZON = 24; FRICTION = 0.35

# Dual Binary Labels:
# y_buy = 1 if hits +TP before -SL
# y_sell = 1 if hits -TP before +SL
y_buy = np.zeros(train_n, dtype=int)
y_sell = np.zeros(train_n, dtype=int)

for i in range(train_n - HORIZON):
    c0 = c_tr[i]
    for s in range(1, HORIZON + 1):
        if l_tr[i + s] <= c0 - SL: break
        if h_tr[i + s] >= c0 + TP: y_buy[i] = 1; break
    for s in range(1, HORIZON + 1):
        if h_tr[i + s] >= c0 + SL: break
        if l_tr[i + s] <= c0 - TP: y_sell[i] = 1; break

print(f"Positives: Buy={np.sum(y_buy)} ({np.mean(y_buy)*100:.1f}%), Sell={np.sum(y_sell)} ({np.mean(y_sell)*100:.1f}%)")

clf_b_73 = LGBMClassifier(n_estimators=500, learning_rate=0.02, num_leaves=32, max_depth=6, min_child_samples=35, subsample=0.85, colsample_bytree=0.70, reg_alpha=2.0, reg_lambda=6.0, random_state=42, verbose=-1, n_jobs=-1)
clf_b_73.fit(train_df[f73], y_buy)

clf_s_73 = LGBMClassifier(n_estimators=500, learning_rate=0.02, num_leaves=32, max_depth=6, min_child_samples=35, subsample=0.85, colsample_bytree=0.70, reg_alpha=2.0, reg_lambda=6.0, random_state=42, verbose=-1, n_jobs=-1)
clf_s_73.fit(train_df[f73], y_sell)

p_b_te = clf_b_73.predict_proba(test_df[f73].fillna(0))[:, 1]
p_s_te = clf_s_73.predict_proba(test_df[f73].fillna(0))[:, 1]

# Strictly sequential candle-by-candle streaming simulation
for th_b in [0.48, 0.50, 0.52, 0.54]:
    for mp in [2, 3, 4]:
        for min_gap in [0, 1, 2]:
            open_pos = []
            trades = []
            bal = 500.0; peak = 500.0; max_dd = 0.0
            last_entry = -999
            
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
                
                if len(open_pos) < mp and (i - last_entry) >= min_gap:
                    pb = p_b_te[i]; ps = p_s_te[i]
                    sig = None
                    if pb >= th_b and pb > ps * 1.20: sig = 'BUY'
                    elif ps >= th_b and ps > pb * 1.20: sig = 'SELL'
                    if sig is not None:
                        open_pos.append({'entry': c_te[i], 'sig': sig, 'bar': i})
                        last_entry = i
                        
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
            if wr >= 62.0 or (tpd >= 8.0 and wr >= 57.0):
                print(f"TH={th_b:.2f} MP={mp} Gap={min_gap} | Trd={nt:4} ({tpd:4.1f}/d) | W/L={nw:3}/{nl:3} | WR={wr:5.1f}% | W/L={wrat:4.2f}x | PnL=${pnl_tot:+8.2f} | PnL/100=${p100:+6.2f} | MaxDD=${max_dd:5.2f}")
