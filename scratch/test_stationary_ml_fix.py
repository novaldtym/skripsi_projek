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

# 1. Inspect Current Existing Model on Last 1000 candles
curr_model = joblib.load("model_m15_canonical_65.pkl")
probs_curr = curr_model.predict_proba(df_feats[FEATURES_65].iloc[-1000:])
b_curr = (probs_curr[:, 1] >= 0.50).sum()
s_curr = (probs_curr[:, 2] >= 0.50).sum()
print("=== EXISTING MODEL (LAST 1000 CANDLES) ===")
print(f"Prob(BUY) >= 50%: {b_curr} | Prob(SELL) >= 50%: {s_curr} (Sell/Buy Ratio: {s_curr / max(1, b_curr):.2f}x)")
print(f"Mean Prob BUY: {probs_curr[:, 1].mean()*100:.1f}% | Mean Prob SELL: {probs_curr[:, 2].mean()*100:.1f}%")

# 2. Now let's test Stationarized Features:
# Replace Swing_High_20 with Swing_Range_Ratio = (Swing_High_20 - Swing_Low_20) / close
df_feats['Swing_Range_Ratio'] = (df_feats['Swing_High_20'] - df_feats['Swing_Low_20']) / df_feats['close']

FEATS_65_STATIONARY = [f if f != 'Swing_High_20' else 'Swing_Range_Ratio' for f in FEATURES_65]
assert len(FEATS_65_STATIONARY) == 65

# Target Triple-Barrier
c = df_feats['close'].values; h = df_feats['high'].values; l = df_feats['low'].values
n = len(c); y = np.zeros(n, dtype=int); tp_v = 6.50; sl_v = 6.50; horizon = 6 # 6 bars = 90m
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

# Train with class_weight=None (Empirical prior calibrated) and robust regularization
new_model = LGBMClassifier(
    n_estimators=300,
    learning_rate=0.03,
    num_leaves=25,
    min_child_samples=50,
    subsample=0.8,
    colsample_bytree=0.7,
    reg_alpha=0.5,
    reg_lambda=2.0,
    class_weight=None,
    random_state=42,
    verbose=-1,
    objective='multiclass',
    num_class=3
)
new_model.fit(X_train, y_train)

# Test new model on last 1000 candles
probs_new = new_model.predict_proba(df_feats[FEATS_65_STATIONARY].iloc[-1000:])
b_new = (probs_new[:, 1] >= 0.50).sum()
s_new = (probs_new[:, 2] >= 0.50).sum()
print("\n=== NEW STATIONARY MODEL (LAST 1000 CANDLES) ===")
print(f"Prob(BUY) >= 50%: {b_new} | Prob(SELL) >= 50%: {s_new} (Sell/Buy Ratio: {s_new / max(1, b_new):.2f}x)")
print(f"Mean Prob BUY: {probs_new[:, 1].mean()*100:.1f}% | Mean Prob SELL: {probs_new[:, 2].mean()*100:.1f}%")

# Check predictions on today's afternoon breakout bars (e.g. 11:00 UTC / 18:00 WIB)
print("\n=== PREDIKSI MODEL BARU PADA LILIN SORE INI (18:00 WIB BREAKOUT) ===")
for idx in range(-8, 0):
    t_bar = df_feats.index[idx]
    vec_old = df_feats[FEATURES_65].iloc[idx:idx+1]
    vec_new = df_feats[FEATS_65_STATIONARY].iloc[idx:idx+1]
    p_old = curr_model.predict_proba(vec_old)[0]
    p_new = new_model.predict_proba(vec_new)[0]
    cp = df_feats['close'].iloc[idx]
    print(f"Bar {t_bar} (Close {cp:.2f}):")
    print(f"   OLD Model -> BUY: {p_old[1]*100:.1f}%, SELL: {p_old[2]*100:.1f}%, NOISE: {p_old[0]*100:.1f}%")
    print(f"   NEW Model -> BUY: {p_new[1]*100:.1f}%, SELL: {p_new[2]*100:.1f}%, NOISE: {p_new[0]*100:.1f}%")
