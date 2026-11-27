import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd, MetaTrader5 as mt5, joblib, json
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
test_df_mt5  = df_feat.iloc[-test_len:].copy()

c_tr = train_df['close'].values; h_tr = train_df['high'].values; l_tr = train_df['low'].values

TP = 9.50; SL = 5.50; HORIZON = 24; FRICTION = 0.35
y_tr = np.zeros(train_n, dtype=int)
for i in range(train_n - HORIZON):
    c0 = c_tr[i]
    b_hit = 0; s_hit = 0
    for s in range(1, HORIZON + 1):
        if l_tr[i + s] <= c0 - 4.50: b_hit = -1; break
        if h_tr[i + s] >= c0 + TP: b_hit = 1; break
    for s in range(1, HORIZON + 1):
        if h_tr[i + s] >= c0 + 4.50: s_hit = -1; break
        if l_tr[i + s] <= c0 - TP: s_hit = 1; break
    if b_hit == 1 and s_hit != 1: y_tr[i] = 1
    elif s_hit == 1 and b_hit != 1: y_tr[i] = 2

w_tr = np.ones(train_n)
w_tr[(y_tr == 1) & (train_df['Bull_Ribbon_M15'].values == 1)] = 1.4
w_tr[(y_tr == 2) & (train_df['Bear_Ribbon_M15'].values == 1)] = 1.4

print("Melatih dan menyimpan Model Produksi Resmi...", flush=True)
clf_73 = LGBMClassifier(n_estimators=550, learning_rate=0.02, num_leaves=32, max_depth=6, min_child_samples=38, subsample=0.85, colsample_bytree=0.70, reg_alpha=2.0, reg_lambda=6.0, random_state=42, verbose=-1, n_jobs=-1)
clf_73.fit(train_df[f73], y_tr, sample_weight=w_tr)

clf_65 = LGBMClassifier(n_estimators=500, learning_rate=0.02, num_leaves=30, max_depth=6, min_child_samples=40, subsample=0.85, colsample_bytree=0.70, reg_alpha=2.0, reg_lambda=6.0, random_state=42, verbose=-1, n_jobs=-1)
clf_65.fit(train_df[f65], y_tr, sample_weight=w_tr)

# Simpan model
joblib.dump(clf_73, os.path.join(BASE_DIR, "model_m15_pro_73_features.pkl"))
joblib.dump(clf_65, os.path.join(BASE_DIR, "model_m15_canonical_65.pkl"))
joblib.dump(clf_65, os.path.join(BASE_DIR, "model_m15_zone_integrated_50.pkl"))
joblib.dump(clf_65, os.path.join(BASE_DIR, "model_lightgbm_xauusd.pkl"))
print("✅ Seluruh model produksi resmi (.pkl) berhasil diperbarui!")

# Metadata JSON
meta_73 = {
    "model_id": "PRO-73F-MASTER-2026",
    "architecture": "LightGBM Multi-Barrier Clean Drawdown (73 Features)",
    "n_features": 73,
    "features": f73,
    "target_tp": 9.50,
    "target_sl": 5.50,
    "horizon": 24,
    "trained_bars": train_n
}
with open(os.path.join(BASE_DIR, "model_m15_pro_meta.json"), "w", encoding="utf-8") as f:
    json.dump(meta_73, f, indent=2)

meta_65 = {
    "model_id": "SKRIPSI-65F-CANONICAL-2026",
    "architecture": "LightGBM Multi-Barrier Clean Drawdown (65 Features)",
    "n_features": 65,
    "features": f65,
    "target_tp": 9.50,
    "target_sl": 5.50,
    "horizon": 24,
    "trained_bars": train_n
}
with open(os.path.join(BASE_DIR, "model_m15_canonical_65_metadata.json"), "w", encoding="utf-8") as f:
    json.dump(meta_65, f, indent=2)

print("✅ File metadata JSON berhasil diperbarui!")
