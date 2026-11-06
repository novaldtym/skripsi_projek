import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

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
test_len = 5000
BUFFER = 32
train_n = len(df_feat) - test_len - BUFFER

train_df = df_feat.iloc[:train_n].copy()
test_df  = df_feat.iloc[-test_len:].copy()

c_tr = train_df['close'].values; h_tr = train_df['high'].values; l_tr = train_df['low'].values
c_te = test_df['close'].values;  h_te = test_df['high'].values;  l_te = test_df['low'].values

TP = 8.50; SL = 6.50; HORIZON = 32; FRICTION = 0.35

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
w_tr[(y_tr == 1) & (train_df['Bull_Ribbon_M15'].values == 1)] = 1.4
w_tr[(y_tr == 2) & (train_df['Bear_Ribbon_M15'].values == 1)] = 1.4

clf_65 = LGBMClassifier(n_estimators=550, learning_rate=0.02, num_leaves=32, max_depth=6, min_child_samples=42,
                        subsample=0.85, subsample_freq=1, colsample_bytree=0.68, reg_alpha=2.2, reg_lambda=7.0,
                        random_state=42, verbose=-1, n_jobs=-1)
clf_65.fit(train_df[f65], y_tr, sample_weight=w_tr)
probs_65 = clf_65.predict_proba(test_df[f65])

# Analyze what distinguishes winning signals from losing signals
trades = []
act = -1
for i in range(len(test_df) - HORIZON):
    if i <= act: continue
    p = probs_65[i]
    pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
    if pb - ps >= 30.0 and pb > pn: sig = 'BUY'
    elif ps - pb >= 30.0 and ps > pn: sig = 'SELL'
    else: continue

    entry = c_te[i]; res = None; pnl = 0.0
    for s in range(1, HORIZON + 1):
        ci = i + s
        if sig == 'BUY':
            if l_te[ci] <= entry - SL: res = 'LOSS'; pnl = -SL - FRICTION; act = ci; break
            if h_te[ci] >= entry + TP: res = 'WIN'; pnl = TP - FRICTION; act = ci; break
        else:
            if h_te[ci] >= entry + SL: res = 'LOSS'; pnl = -SL - FRICTION; act = ci; break
            if l_te[ci] <= entry - TP: res = 'WIN'; pnl = TP - FRICTION; act = ci; break
    if res is None:
        cx = c_te[i + HORIZON]
        raw = (cx - entry) if sig == 'BUY' else (entry - cx)
        pnl = raw - FRICTION
        res = 'WIN' if pnl >= 1.50 else ('LOSS' if pnl <= -1.50 else 'BEP')
        act = i + HORIZON

    trades.append({'idx': i, 'sig': sig, 'res': res, 'pnl': pnl, 'hour': test_df.index[i].hour,
                   'dxy_slope': test_df['dxy_slope_12'].iloc[i] if 'dxy_slope_12' in test_df.columns else 0,
                   'h1_trend': test_df['h1_trend'].iloc[i] if 'h1_trend' in test_df.columns else 0,
                   'atr': test_df['atr_14'].iloc[i] if 'atr_14' in test_df.columns else 0,
                   'rsi': test_df['rsi_14'].iloc[i] if 'rsi_14' in test_df.columns else 0,
                   'dist_ma': test_df['dist_ema_50'].iloc[i] if 'dist_ema_50' in test_df.columns else 0})

df_tr = pd.DataFrame(trades)
print(f"Total Base Trades: {len(df_tr)} | WIN: {(df_tr['res']=='WIN').sum()} | LOSS: {(df_tr['res']=='LOSS').sum()}")
print("Win rate by hour:")
print(df_tr.groupby('hour')['res'].apply(lambda x: (x == 'WIN').mean() * 100).round(1))

print("\nLosses by DXY alignment:")
if 'dxy_slope' in df_tr.columns:
    df_tr['dxy_aligned'] = ((df_tr['sig'] == 'BUY') & (df_tr['dxy_slope'] < 0)) | ((df_tr['sig'] == 'SELL') & (df_tr['dxy_slope'] > 0))
    print(df_tr.groupby('dxy_aligned')['res'].apply(lambda x: pd.Series({'count': len(x), 'wr': (x == 'WIN').mean() * 100})))

print("\nLosses by H1 alignment:")
if 'h1_trend' in df_tr.columns:
    df_tr['h1_aligned'] = ((df_tr['sig'] == 'BUY') & (df_tr['h1_trend'] > 0)) | ((df_tr['sig'] == 'SELL') & (df_tr['h1_trend'] < 0))
    print(df_tr.groupby('h1_aligned')['res'].apply(lambda x: pd.Series({'count': len(x), 'wr': (x == 'WIN').mean() * 100})))
