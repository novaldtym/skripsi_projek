import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd, MetaTrader5 as mt5

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, os.path.join(BASE_DIR, "scratch"))
from test_master_feature_refinement import extract_master_features
from lightgbm import LGBMClassifier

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

TP = 8.00; SL = 6.50; HORIZON = 32; FRICTION = 0.35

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

clf_73 = LGBMClassifier(n_estimators=600, learning_rate=0.02, num_leaves=35, max_depth=6, min_child_samples=40,
                        subsample=0.85, subsample_freq=1, colsample_bytree=0.68, reg_alpha=2.2, reg_lambda=7.0,
                        random_state=42, verbose=-1, n_jobs=-1)
clf_73.fit(train_df[f73], y_tr, sample_weight=w_tr)

p65 = clf_65.predict_proba(test_df[f65])
p73 = clf_73.predict_proba(test_df[f73])
pens = 0.52 * p73 + 0.48 * p65

hours = test_df.index.hour.values
n = len(c_te)

# Collect all trades with Multiclass 57.0
trades_info = []
act = -1
for i in range(n - HORIZON):
    if i <= act: continue
    hr = hours[i]
    eff_th = 57.0 + (12.0 if hr in [8, 10, 13, 19, 20] else 0.0)
    p = pens[i]
    pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
    sig = None
    if pb >= eff_th and pb > ps and pb > pn: sig = 'BUY'
    elif ps >= eff_th and ps > pb and ps > pn: sig = 'SELL'
    if sig is None: continue

    entry = c_te[i]; res = None; pnl = 0.0; dur = 0
    for s in range(1, HORIZON + 1):
        ci = i + s
        if sig == 'BUY':
            if l_te[ci] <= entry - SL: res = 'LOSS'; pnl = -SL - FRICTION; act = ci; dur = s; break
            if h_te[ci] >= entry + TP: res = 'WIN'; pnl = TP - FRICTION; act = ci; dur = s; break
        else:
            if h_te[ci] >= entry + SL: res = 'LOSS'; pnl = -SL - FRICTION; act = ci; dur = s; break
            if l_te[ci] <= entry - TP: res = 'WIN'; pnl = TP - FRICTION; act = ci; dur = s; break

    if res is None:
        cx = c_te[i + HORIZON]
        raw = (cx - entry) if sig == 'BUY' else (entry - cx)
        pnl = raw - FRICTION
        res = 'WIN' if pnl >= 1.0 else ('LOSS' if pnl <= -1.0 else 'BEP')
        act = i + HORIZON; dur = HORIZON

    trades_info.append({
        'i': i, 'time': test_df.index[i], 'sig': sig, 'res': res, 'pnl': pnl, 'dur': dur,
        'hour': hr, 'rsi': test_df['RSI_14'].values[i], 'adx': test_df['ADX_14'].values[i],
        'atr': test_df['ATR_14'].values[i], 'vol_ratio': test_df['Volume_Ratio'].values[i],
        'h1_bull': test_df['Trend_H1_Bull'].values[i], 'bull_ribbon': test_df['Bull_Ribbon_M15'].values[i],
        'bear_ribbon': test_df['Bear_Ribbon_M15'].values[i], 'bb_bw': test_df['BB_Bandwidth'].values[i],
        'pb': pb, 'ps': ps
    })

df_ti = pd.DataFrame(trades_info)
print(f"Total trades: {len(df_ti)}, Wins: {len(df_ti[df_ti['res']=='WIN'])}, Losses: {len(df_ti[df_ti['res']=='LOSS'])}")
print("\n--- LOSS PATTERNS ANALYSIS ---")
print("Loss count by Hour:")
print(df_ti[df_ti['res']=='LOSS']['hour'].value_index if hasattr(df_ti[df_ti['res']=='LOSS']['hour'], 'value_index') else df_ti[df_ti['res']=='LOSS']['hour'].value_counts().head(10))

print("\nLoss count by Duration:")
print(df_ti[df_ti['res']=='LOSS']['dur'].describe())

print("\nWin count by Duration:")
print(df_ti[df_ti['res']=='WIN']['dur'].describe())

print("\nLoss rate when Contra H1 Trend:")
h1_contra_loss = len(df_ti[(df_ti['res']=='LOSS') & (((df_ti['sig']=='BUY') & (df_ti['h1_bull']==0)) | ((df_ti['sig']=='SELL') & (df_ti['h1_bull']==1)))])
h1_contra_win = len(df_ti[(df_ti['res']=='WIN') & (((df_ti['sig']=='BUY') & (df_ti['h1_bull']==0)) | ((df_ti['sig']=='SELL') & (df_ti['h1_bull']==1)))])
print(f"Contra H1: Wins={h1_contra_win}, Losses={h1_contra_loss}, Loss Rate={h1_contra_loss/(h1_contra_win+h1_contra_loss+1e-6):.2%}")

h1_agree_loss = len(df_ti[(df_ti['res']=='LOSS') & (((df_ti['sig']=='BUY') & (df_ti['h1_bull']==1)) | ((df_ti['sig']=='SELL') & (df_ti['h1_bull']==0)))])
h1_agree_win = len(df_ti[(df_ti['res']=='WIN') & (((df_ti['sig']=='BUY') & (df_ti['h1_bull']==1)) | ((df_ti['sig']=='SELL') & (df_ti['h1_bull']==0)))])
print(f"Agree H1: Wins={h1_agree_win}, Losses={h1_agree_loss}, Win Rate={h1_agree_win/(h1_agree_win+h1_agree_loss+1e-6):.2%}, Win/Loss={h1_agree_win/(h1_agree_loss+1e-6):.2f}x")

print("\nRSI in Losses vs Wins:")
print(f"Mean RSI in Losses: {df_ti[df_ti['res']=='LOSS']['rsi'].mean():.1f}, Wins: {df_ti[df_ti['res']=='WIN']['rsi'].mean():.1f}")
