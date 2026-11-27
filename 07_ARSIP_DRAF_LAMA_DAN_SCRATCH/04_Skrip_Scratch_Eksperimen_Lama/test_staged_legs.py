import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd, MetaTrader5 as mt5
from lightgbm import LGBMClassifier
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA\scratch")
from test_master_feature_refinement import extract_master_features
import joblib

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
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

TP = 9.50; SL = 5.50; HORIZON = 24; FRICTION = 0.35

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

w_tr = np.ones(train_n)
w_tr[(y_tr == 1) & (train_df['Bull_Ribbon_M15'] == 1)] = 1.4
w_tr[(y_tr == 2) & (train_df['Bear_Ribbon_M15'] == 1)] = 1.4

clf_73 = LGBMClassifier(n_estimators=550, learning_rate=0.02, num_leaves=32, max_depth=6, min_child_samples=38, subsample=0.85, colsample_bytree=0.70, reg_alpha=2.0, reg_lambda=6.0, random_state=42, verbose=-1, n_jobs=-1)
clf_73.fit(train_df[f73], y_tr, sample_weight=w_tr)

probs = clf_73.predict_proba(test_df[f73].fillna(0))

print("\n" + "="*110)
print("TEST ARCHITECTURE 1: MULTI-LEG STAGED ENTRY ON HIGH CONVICTION SWINGS")
print("="*110)

# In this architecture:
# We maintain a high threshold (e.g. 52-55%) to ensure WR >= 66.7% (2.0x Win/Loss)
# When a high-conviction setup triggers, we allow up to max_legs (e.g. 3 or 4) staged entries:
# Leg 1: Initial signal
# Leg 2: Pullback entry (e.g. price retraces by $1.00-$2.00 while model still favors direction)
# Leg 3: Breakout continuation
for th in [52.0, 53.0, 54.0, 55.0]:
    for max_legs in [2, 3, 4, 5]:
        for pullback_filter in [True, False]:
            open_pos = []
            trades = []
            bal = 500.0; peak = 500.0; max_dd = 0.0
            
            for i in range(len(test_df) - HORIZON):
                still_open = []
                for p in open_pos:
                    sig = p['sig']; entry = p['entry']; e_bar = p['bar']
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
                        still_open.append(p)
                open_pos = still_open
                
                # Check model signal
                pr = probs[i]
                pn, pb, ps = pr[0]*100, pr[1]*100, pr[2]*100
                sig = None
                if pb >= th and pb > ps and pb > pn * 0.88: sig = 'BUY'
                elif ps >= th and ps > pb and ps > pn * 0.88: sig = 'SELL'
                
                if sig is not None and len(open_pos) < max_legs:
                    can_enter = True
                    if pullback_filter and len(open_pos) > 0:
                        # Only enter subsequent leg if price is at a favorable pullback price
                        same_side = [p for p in open_pos if p['sig'] == sig]
                        if len(same_side) > 0:
                            last_e = same_side[-1]['entry']
                            if sig == 'BUY' and c_te[i] > last_e + 0.50: can_enter = False
                            if sig == 'SELL' and c_te[i] < last_e - 0.50: can_enter = False
                    if can_enter:
                        open_pos.append({'entry': c_te[i], 'sig': sig, 'bar': i})
                        
            nt = len(trades)
            if nt < 100: continue
            wins = [t for t in trades if t[0] == 'WIN']
            losses = [t for t in trades if t[0] == 'LOSS']
            nw = len(wins); nl = len(losses)
            wr = nw / nt * 100 if nt > 0 else 0
            wrat = nw / nl if nl > 0 else 99.0
            pnl_tot = bal - 500.0
            p100 = (pnl_tot / nt) * 100 if nt > 0 else 0
            tpd = nt / 52.0
            
            if wr >= 64.0:
                print(f"TH={th:4.1f}% Legs={max_legs} PB={str(pullback_filter):<5} | Trd={nt:4} ({tpd:4.1f}/d) | W/L={nw:3}/{nl:3} | WR={wr:5.1f}% | W/L={wrat:4.2f}x | PnL=${pnl_tot:+8.2f} | P100=${p100:+6.2f} | MaxDD=${max_dd:5.2f}")
