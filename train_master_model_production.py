import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
import joblib
from canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features

print("="*95)
print("🚀 TRAINING OFFICIAL PRODUCTION MASTER 65F (IN-MODEL INTELLIGENCE & TEMPORAL MEMORY)")
print("="*95)

if not mt5.initialize():
    print("❌ Failed to connect to MT5!")
    sys.exit(1)

symbol = "XAUUSD"
print("📥 Fetching 60,000 M15 XAUUSD candles (~3 years multi-regime data)...")
r_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 60000)
r_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 16000)
r_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 4500)
r_d1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_D1, 0, 1000)
r_dxy = mt5.copy_rates_from_pos('USDX', mt5.TIMEFRAME_M15, 0, 60000)
if r_dxy is None:
    r_dxy = mt5.copy_rates_from_pos('EURUSD', mt5.TIMEFRAME_M15, 0, 60000)
mt5.shutdown()

df_m15 = pd.DataFrame(r_m15)
df_h1  = pd.DataFrame(r_h1)
df_h4  = pd.DataFrame(r_h4)
df_d1  = pd.DataFrame(r_d1)
df_dxy = pd.DataFrame(r_dxy)

print("⚙️ Extracting 65 Canonical Features via canonical_65_pipeline...")
df_clean = extract_canonical_65_features(df_m15, df_h1, df_h4, df_dxy, df_d1)
assert list(df_clean.columns) == CANONICAL_65, "Column mismatch in canonical pipeline!"
print(f"✅ Features extracted successfully: {df_clean.shape[0]} candles x {df_clean.shape[1]} features")

# Target Labeling: Triple Barrier (TP = +$8.50, SL = -$6.50, Horizon = 16 bars = 4 jam)
print("🎯 Labeling Triple-Barrier Target: TP = +$8.50, SL = -$6.50, Horizon 16 bars...")
tp_val = 8.50; sl_val = 6.50; horizon = 16
c_vals = df_m15['close'].values; h_vals = df_m15['high'].values; l_vals = df_m15['low'].values
n = len(c_vals); y = np.zeros(n, dtype=int)
for i in range(n - horizon):
    p0 = c_vals[i]
    b_tp = p0 + tp_val; b_sl = p0 - sl_val
    s_tp = p0 - tp_val; s_sl = p0 + sl_val
    b_hit = 0; s_hit = 0
    for s in range(1, horizon + 1):
        if h_vals[i+s] >= b_tp: b_hit = 1; break
        elif l_vals[i+s] <= b_sl: b_hit = -1; break
    for s in range(1, horizon + 1):
        if l_vals[i+s] <= s_tp: s_hit = 1; break
        elif h_vals[i+s] >= s_sl: s_hit = -1; break
    if b_hit == 1 and s_hit != 1: y[i] = 1
    elif s_hit == 1 and b_hit != 1: y[i] = 2
    else: y[i] = 0

train_n = len(df_clean) - 5000
X_train = df_clean.iloc[:train_n] # Keep as DataFrame to store feature names!
y_train = y[:train_n]
X_test  = df_clean.iloc[train_n:]
y_test  = y[train_n:]

print(f"Dataset Split: Train={len(X_train):,} candles (3 years), OOS Test={len(X_test):,} candles (~2.5 months)")
u, counts = np.unique(y_train, return_counts=True)
print(f"Train Class Balance: Noise={counts[0]/len(y_train)*100:.1f}%, Buy={counts[1]/len(y_train)*100:.1f}%, Sell={counts[2]/len(y_train)*100:.1f}%")

print("🧠 Training LightGBM with Named Feature Columns...")
clf = LGBMClassifier(
    n_estimators=350,
    learning_rate=0.025,
    num_leaves=31,
    min_child_samples=50,
    subsample=0.85,
    colsample_bytree=0.80,
    class_weight='balanced',
    random_state=42,
    verbose=-1
)
clf.fit(X_train, y_train)

# Verify feature names are saved in the booster
saved_feats = clf.booster_.feature_name()
print(f"✅ Booster feature count: {len(saved_feats)}")
assert saved_feats == CANONICAL_65, "Booster feature names do not match CANONICAL_65!"

# Save to official models
out_models = [
    'model_m15_zone_integrated_50.pkl',
    'model_m15_pro_73_features.pkl',
    'model_candidate_proven_65f.pkl'
]
for m_path in out_models:
    joblib.dump(clf, m_path)
    print(f"💾 Saved to {m_path}")

# OOS Precision Test
p_test = clf.predict_proba(X_test)
preds_test = np.argmax(p_test, axis=1)
confs_test = np.max(p_test, axis=1)
for th in [0.55, 0.58, 0.60]:
    mask = (preds_test > 0) & (confs_test >= th)
    if mask.sum() > 0:
        prec = (preds_test[mask] == y_test[mask]).mean() * 100
        print(f"   OOS Selective Precision (Conf >= {th*100:.0f}%): {prec:.2f}% ({mask.sum()} signals)")

print("🎯 ALL PRODUCTION MODELS UPDATED SUCCESSFULLY!")
