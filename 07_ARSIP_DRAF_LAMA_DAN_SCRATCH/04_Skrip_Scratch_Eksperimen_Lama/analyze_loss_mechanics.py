import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import pandas as pd, numpy as np, MetaTrader5 as mt5
from lightgbm import LGBMClassifier

BASE_DIR = r'd:\SKRIPSI INFORMATIKA'
sys.path.insert(0, os.path.join(BASE_DIR, 'scratch'))
from test_master_feature_refinement import extract_master_features

MT5_PATH = r'C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe'
mt5.initialize(path=MT5_PATH)
symbol = 'XAUUSDm' if mt5.symbol_info('XAUUSDm') else 'XAUUSD'
r = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 25000)
try: r_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 25000)
except: r_dxy = None
mt5.shutdown()

df = pd.DataFrame(r); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_dxy = pd.DataFrame(r_dxy) if r_dxy is not None else None
if df_dxy is not None: df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

df_feat, f65, f73 = extract_master_features(df, df_dxy=df_dxy)
test_len = 5000
train_n = len(df_feat) - test_len - 32
train_df = df_feat.iloc[:train_n].copy()
test_df  = df_feat.iloc[-test_len:].copy()

TP = 9.0; SL = 6.0; HORIZON = 24
c_tr = train_df['close'].values; h_tr = train_df['high'].values; l_tr = train_df['low'].values
y_tr = np.zeros(train_n, dtype=int)
for i in range(train_n - HORIZON):
    c0 = c_tr[i]
    b = 0; s = 0
    for st in range(1, HORIZON + 1):
        if l_tr[i+st] <= c0 - SL: b = -1; break
        if h_tr[i+st] >= c0 + TP: b = 1; break
    for st in range(1, HORIZON + 1):
        if h_tr[i+st] >= c0 + SL: s = -1; break
        if l_tr[i+st] <= c0 - TP: s = 1; break
    if b == 1 and s != 1: y_tr[i] = 1
    elif s == 1 and b != 1: y_tr[i] = 2

w_tr = np.ones(train_n)
w_tr[(y_tr == 1) & (train_df['Bull_Ribbon_M15'].values == 1)] = 1.3
w_tr[(y_tr == 2) & (train_df['Bear_Ribbon_M15'].values == 1)] = 1.3

clf = LGBMClassifier(n_estimators=500, learning_rate=0.02, num_leaves=32, max_depth=6, min_child_samples=40, subsample=0.85, colsample_bytree=0.7, reg_alpha=2.0, reg_lambda=6.0, random_state=42, verbose=-1, n_jobs=-1)
clf.fit(train_df[f73], y_tr, sample_weight=w_tr)
probs = clf.predict_proba(test_df[f73])

c_te = test_df['close'].values; h_te = test_df['high'].values; l_te = test_df['low'].values

losses_info = []
wins_info = []
act = -1
for i in range(len(c_te) - HORIZON):
    if i <= act: continue
    p = probs[i]
    pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
    dsum = pb + ps
    if dsum < 1e-6: continue
    rb = pb / dsum * 100; rs = ps / dsum * 100
    sig = 'BUY' if (rb >= 56.0 and pb > pn) else ('SELL' if (rs >= 56.0 and ps > pn) else None)
    if sig is None: continue
    entry = c_te[i]; res = None
    for s in range(1, HORIZON + 1):
        ci = i + s
        if sig == 'BUY':
            if l_te[ci] <= entry - SL: res = 'LOSS'; act = ci; break
            if h_te[ci] >= entry + TP: res = 'WIN'; act = ci; break
        else:
            if h_te[ci] >= entry + SL: res = 'LOSS'; act = ci; break
            if l_te[ci] <= entry - TP: res = 'WIN'; act = ci; break
    if res is None:
        cx = c_te[i + HORIZON]
        raw = (cx - entry) if sig == 'BUY' else (entry - cx)
        res = 'WIN' if raw >= 1.5 else ('LOSS' if raw <= -1.5 else 'BEP')
        act = i + HORIZON

    row = test_df.iloc[i]
    info = {
        'sig': sig, 'res': res, 'h1_bull': row['Trend_H1_Bull'], 'h4_bull': row['Trend_H4_Bull'],
        'm15_bull': row['Bull_Ribbon_M15'], 'm15_bear': row['Bear_Ribbon_M15'],
        'premium': row['In_Premium_Zone'], 'discount': row['In_Discount_Zone'],
        'dist_res': row['Dist_Resistance'], 'dist_sup': row['Dist_Support'],
        'dxy_trend': row['DXY_Trend'], 'rsi': row['RSI_14'],
        'prob_buy': pb, 'prob_sell': ps, 'prob_noise': pn, 'conf': max(pb, ps)
    }
    if res == 'LOSS': losses_info.append(info)
    elif res == 'WIN': wins_info.append(info)

df_loss = pd.DataFrame(losses_info)
df_win  = pd.DataFrame(wins_info)
print(f'Total Wins: {len(df_win)}, Total Losses: {len(df_loss)}')

print('\n--- CORRELATIONS IN LOSS TRADES ---')
b_loss = df_loss[df_loss['sig'] == 'BUY']
s_loss = df_loss[df_loss['sig'] == 'SELL']
b_win  = df_win[df_win['sig'] == 'BUY']
s_win  = df_win[df_win['sig'] == 'SELL']

print(f"BUY Losses: {len(b_loss)}, BUY Wins: {len(b_win)}")
print(f"  BUY Loss in Premium Zone (buying near highs): {b_loss['premium'].sum()} / {len(b_loss)} ({b_loss['premium'].mean()*100:.1f}%) vs Win: {b_win['premium'].mean()*100:.1f}%")
print(f"  BUY Loss against H1 Trend (H1 bear): {(b_loss['h1_bull'] == 0).sum()} / {len(b_loss)} ({(b_loss['h1_bull'] == 0).mean()*100:.1f}%) vs Win: {(b_win['h1_bull'] == 0).mean()*100:.1f}%")
print(f"  BUY Loss against M15 Ribbon: {(b_loss['m15_bull'] == 0).sum()} / {len(b_loss)} ({(b_loss['m15_bull'] == 0).mean()*100:.1f}%)")

print(f"\nSELL Losses: {len(s_loss)}, SELL Wins: {len(s_win)}")
print(f"  SELL Loss in Discount Zone (selling near lows): {s_loss['discount'].sum()} / {len(s_loss)} ({s_loss['discount'].mean()*100:.1f}%) vs Win: {s_win['discount'].mean()*100:.1f}%")
print(f"  SELL Loss against H1 Trend (H1 bull): {(s_loss['h1_bull'] == 1).sum()} / {len(s_loss)} ({(s_loss['h1_bull'] == 1).mean()*100:.1f}%) vs Win: {(s_win['h1_bull'] == 1).mean()*100:.1f}%")
print(f"  SELL Loss against M15 Ribbon: {(s_loss['m15_bear'] == 0).sum()} / {len(s_loss)} ({(s_loss['m15_bear'] == 0).mean()*100:.1f}%)")

print(f"\nConfidence Distributions:")
print(f"  Win mean confidence: {df_win['conf'].mean():.2f}%")
print(f"  Loss mean confidence: {df_loss['conf'].mean():.2f}%")
