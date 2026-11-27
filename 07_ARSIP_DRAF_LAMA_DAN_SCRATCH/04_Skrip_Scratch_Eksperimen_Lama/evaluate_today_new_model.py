import numpy as np
import pandas as pd
import MetaTrader5 as mt5
import joblib
from lightgbm import LGBMClassifier

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
mt5.initialize(path=MT5_PATH)
r_m15 = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 25000)
r_h1  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1, 0, 8000)
r_h4  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4, 0, 2500)
r_d1  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_D1, 0, 600)
r_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 25000)
mt5.shutdown()

df_m = pd.DataFrame(r_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(r_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(r_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_d = pd.DataFrame(r_d1); df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
df_x = pd.DataFrame(r_dxy); df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

import sys; sys.path.append(r"d:\SKRIPSI INFORMATIKA")
from Eksekusi_Otomatis_Trading_Bot import extract_50_features, FEATURES_65

df_feats = extract_50_features(df_m, df_1, df_4, df_x, df_d)
df_feats['Swing_Range_Ratio'] = (df_feats['Swing_High_20'] - df_feats['Swing_Low_20']) / df_feats['close']
FEATS_65_STATIONARY = [f if f != 'Swing_High_20' else 'Swing_Range_Ratio' for f in FEATURES_65]

c = df_feats['close'].values; h = df_feats['high'].values; l = df_feats['low'].values
n = len(c); y = np.zeros(n, dtype=int); tp_v = 6.50; sl_v = 6.50; horizon = 5

for i in range(n - horizon):
    p0 = c[i]; b_tp = p0 + tp_v; b_sl = p0 - sl_v; s_tp = p0 - tp_v; s_sl = p0 + sl_v
    b_hit = 0
    for s in range(1, horizon + 1):
        if h[i+s] >= b_tp: b_hit = 1; break
        elif l[i+s] <= b_sl: b_hit = -1; break
    s_hit = 0
    for s in range(1, horizon + 1):
        if l[i+s] <= s_tp: s_hit = 1; break
        elif h[i+s] >= s_sl: s_hit = -1; break
    if b_hit == 1 and s_hit != 1: y[i] = 1
    elif s_hit == 1 and b_hit != 1: y[i] = 2
    else: y[i] = 0

train_mask = np.arange(n) < (n - 5000)
X_train = df_feats[FEATS_65_STATIONARY].values[train_mask]
y_train = y[train_mask]

model = LGBMClassifier(
    n_estimators=300,
    learning_rate=0.03,
    num_leaves=24,
    min_child_samples=50,
    subsample=0.8,
    colsample_bytree=0.7,
    reg_alpha=1.0,
    reg_lambda=5.0,
    class_weight=None,
    random_state=42,
    verbose=-1,
    objective='multiclass',
    num_class=3
)
model.fit(X_train, y_train)

# Filter today's bars: 2026-10-21 UTC
today_mask = df_feats.index >= '2026-10-21 00:00:00'
df_today = df_feats[today_mask]
probs_today = model.predict_proba(df_today[FEATS_65_STATIONARY].values)

print(f"Total bars today: {len(df_today)}")
print("=== PREDIKSI SETIAP BAR HARI INI (THRESHOLD >= 55%) ===")
for i, idx_time in enumerate(df_today.index):
    pb = probs_today[i, 1] * 100
    ps = probs_today[i, 2] * 100
    pn = probs_today[i, 0] * 100
    c_p = df_today['close'].iloc[i]
    
    sig = "STANDBY"
    if pb >= 55.0 and pb > ps and pb > pn:
        sig = f"🟢 BUY ({pb:.1f}%)"
    elif ps >= 55.0 and ps > pb and ps > pn:
        sig = f"🔴 SELL ({ps:.1f}%)"
        
    if sig != "STANDBY":
        print(f"Bar: {idx_time} (WIB: {idx_time + pd.Timedelta(hours=7)}) | Close: {c_p:.2f} | BUY: {pb:.1f}% | SELL: {ps:.1f}% | Noise: {pn:.1f}% | SIG: {sig}")
