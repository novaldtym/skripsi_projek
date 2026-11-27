import sys, os, time, warnings, joblib, json
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
import MetaTrader5 as mt5

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.append(BASE_DIR)
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"

print("="*110)
print("💾 SERIALISASI MODEL RESMI: ZERO-LEAKAGE CAUSAL MODEL (SKRIPSI 65F & PRO 89F)")
print("=============================================================================")

from train_and_validate_pure_zero_leakage_system import train_65, train_89, FEATURES_65, FEATURES_89, compute_3class

# Konfigurasi Optimum Terbukti OOS: TP $4.50 / SL $6.50 (Skripsi Horizon 5) & TP $6.50 / SL $6.50 (PRO Horizon 10)
print("🤖 Melatih Model Skripsi 65F Causal Zero-Leakage (TP $4.50, SL $6.50, H=5)...")
y_sk = compute_3class(train_65, horizon=5, tp_val=4.50, sl_val=6.50)
model_skripsi_clean = LGBMClassifier(
    n_estimators=200, learning_rate=0.03, num_leaves=20, max_depth=6,
    min_child_samples=50, subsample=0.8, colsample_bytree=0.8,
    class_weight='balanced', random_state=42, verbose=-1,
    objective='multiclass', num_class=3
)
model_skripsi_clean.fit(train_65[FEATURES_65].values, y_sk)

path_sk_primary  = os.path.join(BASE_DIR, "model_m15_zone_integrated_50.pkl")
path_sk_fallback = os.path.join(BASE_DIR, "model_lightgbm_xauusd.pkl")
joblib.dump(model_skripsi_clean, path_sk_primary)
joblib.dump(model_skripsi_clean, path_sk_fallback)
print(f"✅ Model Skripsi 65F Clean disimpan ke: {path_sk_primary}")

print("\n🏆 Melatih Model PRO 89F Causal Zero-Leakage (TP $4.50, SL $6.50, H=10)...")
y_pro = compute_3class(train_89, horizon=10, tp_val=4.50, sl_val=6.50)
model_pro_clean = LGBMClassifier(
    n_estimators=250, learning_rate=0.03, num_leaves=25, max_depth=7,
    min_child_samples=50, subsample=0.8, colsample_bytree=0.8,
    class_weight='balanced', random_state=42, verbose=-1,
    objective='multiclass', num_class=3
)
model_pro_clean.fit(train_89[FEATURES_89].values, y_pro)

path_pro_primary  = os.path.join(BASE_DIR, "model_m15_pro_pattern_aware.pkl")
path_pro_fallback = os.path.join(BASE_DIR, "model_m15_pro_77_features.pkl")
joblib.dump(model_pro_clean, path_pro_primary)
joblib.dump(model_pro_clean, path_pro_fallback)
print(f"✅ Model PRO 89F Clean disimpan ke: {path_pro_primary}")

meta_info = {
    "version": "v6.0_CAUSAL_ZERO_LEAKAGE",
    "leakage_audit_status": "100% Clean (H1 and H4 strictly shifted by 1 bar before reindexing)",
    "target_parameters": {
        "tp_usd": 4.50,
        "sl_usd": 6.50,
        "horizon_skripsi": 5,
        "horizon_pro": 10
    },
    "trained_date": time.strftime("%Y-%m-%d %H:%M:%S")
}
with open(os.path.join(BASE_DIR, "model_features_50_meta.json"), "w") as f:
    json.dump(meta_info, f, indent=4)

print("\n🎉 SELURUH MODEL RESMI BERHASIL DISERIALISASIKAN SECARA BERSIH DAN CAUSAL!")

