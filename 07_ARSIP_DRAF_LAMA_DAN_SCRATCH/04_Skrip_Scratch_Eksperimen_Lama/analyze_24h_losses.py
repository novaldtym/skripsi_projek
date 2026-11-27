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

# Collect raw trade results for every trade at threshold 54.0 without any hour filtering
act = -1; raw_trades = []
for i in range(n - HORIZON_tr):
    if i <= act: continue
    hr = hours[i]
    p = probs[i]
    pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
    sig = None
    if pb >= 54.0 and pb > ps and pb > pn: sig = 'BUY'
    elif ps >= 54.0 and ps > pb and ps > pn: sig = 'SELL'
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

    raw_trades.append({'i': i, 'hour': hr, 'sig': sig, 'res': res, 'pnl': pnl})

df_raw = pd.DataFrame(raw_trades)
print(f"Total raw trades: {len(df_raw)}")
print("\n" + "="*80)
print(f"{'Hour':<6} | {'Trades':<8} | {'Wins':<6} | {'Losses':<8} | {'Win Rate':<10} | {'Win/Loss':<10} | {'Net PnL':<10}")
print("-" * 80)
for hr in range(24):
    sub = df_raw[df_raw['hour'] == hr]
    nt = len(sub)
    nw = len(sub[sub['res'] == 'WIN'])
    nl = len(sub[sub['res'] == 'LOSS'])
    wr = (nw / nt * 100) if nt > 0 else 0
    wl = (nw / nl) if nl > 0 else 99.0
    pnl = sub['pnl'].sum()
    flag = "❌ TOXIC" if wr < 55.0 else ("⭐ EXCELLENT" if wr >= 66.7 else "")
    print(f"{hr:<6} | {nt:<8} | {nw:<6} | {nl:<8} | {wr:<9.1f}% | {wl:<9.2f}x | ${pnl:<9.2f} {flag}")
