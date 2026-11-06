import os, sys, time, warnings, joblib, json
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.append(BASE_DIR)
sys.path.append(os.path.join(BASE_DIR, "scratch"))

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier

print("="*115)
print("🚀 RETRAIN & SERIALISASI RESMI: SKRIPSI 65F & PRO 89F TRIPLE-BARRIER 3-CLASS (PURE QUANT AI)")
print("="*115)

from audit_investigasi_lengkap_pro54_vs_skripsi65 import df, df_test, FEATS_77, FEATS_65
from test_pro_pattern_augmented import df_augmented, df_test_augmented
from test_pro_89_core_pattern import FEATS_89, CORE_PATTERN_FEATS
from test_trader_zonal_triple_barrier import compute_3class_triple_barrier

train_df = df_augmented.iloc[:-5000].copy()
test_df  = df_test_augmented.copy()
full_df  = pd.concat([train_df, test_df])
print(f"Data Train: {len(train_df):,} lilin | Data OOS Test: {len(test_df):,} lilin | Total: {len(full_df):,} lilin")

# =============================================================================
# 1. RETRAIN SKRIPSI 65F TRIPLE-BARRIER 3-CLASS (HORIZON 5 BAR / 75 MENIT)
# =============================================================================
print("\n" + "="*80)
print("🧠 [1/2] Melatih Model Skripsi 65F Triple-Barrier 3-Class (Horizon 5 Bar)...")
print("="*80)

tb_skripsi_train = compute_3class_triple_barrier(train_df, horizon=5, tp_val=8.50, sl_val=6.50)
print(f"Distribusi Target Skripsi (Train): Class 0 (Noise)={np.sum(tb_skripsi_train==0)}, Class 1 (Buy)={np.sum(tb_skripsi_train==1)}, Class 2 (Sell)={np.sum(tb_skripsi_train==2)}")

model_skripsi_3c = LGBMClassifier(
    n_estimators=400, learning_rate=0.02, num_leaves=31,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
    class_weight='balanced', random_state=42, verbose=-1,
    objective='multiclass', num_class=3
)
model_skripsi_3c.fit(train_df[FEATS_65].values, tb_skripsi_train)

# Evaluasi Singkat OOS
p_sk_oos = model_skripsi_3c.predict_proba(test_df[FEATS_65].values)
tb_skripsi_test = compute_3class_triple_barrier(test_df, horizon=5, tp_val=8.50, sl_val=6.50)
print("✅ Pelatihan Model Skripsi 65F Selesai.")

path_sk_primary  = os.path.join(BASE_DIR, "model_m15_zone_integrated_50.pkl")
path_sk_fallback = os.path.join(BASE_DIR, "model_lightgbm_xauusd.pkl")
joblib.dump(model_skripsi_3c, path_sk_primary)
joblib.dump(model_skripsi_3c, path_sk_fallback)
print(f"💾 Model Skripsi 65F disimpan ke:\n  - {path_sk_primary}\n  - {path_sk_fallback}")

meta_skripsi = {
    "model_name": "Skripsi 65F Kanonikal Triple-Barrier 3-Class (Pure AI)",
    "version": "v5.5_TRIPLE_BARRIER_3CLASS",
    "target_method": "Triple-Barrier Method (Marcos Lopez de Prado, 2018)",
    "horizon_bars": 5,
    "horizon_minutes": 75,
    "tp_val": 8.50,
    "sl_val": 6.50,
    "classes": [0, 1, 2],
    "class_labels": {"0": "NOISE_STANDBY", "1": "BUY_ALPHA", "2": "SELL_ALPHA"},
    "threshold_entry": 0.42,
    "features": FEATS_65,
    "n_features": len(FEATS_65),
    "trained_at": time.strftime("%Y-%m-%d %H:%M:%S")
}
meta_sk_path = os.path.join(BASE_DIR, "model_features_50_meta.json")
with open(meta_sk_path, "w", encoding="utf-8") as f:
    json.dump(meta_skripsi, f, indent=2)
print(f"📄 Metadata Skripsi disimpan ke: {meta_sk_path}")

# =============================================================================
# 2. RETRAIN PRO 89F TRIPLE-BARRIER 3-CLASS (HORIZON 10 BAR / 150 MENIT)
# =============================================================================
print("\n" + "="*80)
print("🧠 [2/2] Melatih Model PRO 89F Triple-Barrier 3-Class (Horizon 10 Bar)...")
print("="*80)

tb_pro_train = compute_3class_triple_barrier(train_df, horizon=10, tp_val=8.50, sl_val=6.50)
print(f"Distribusi Target PRO (Train): Class 0 (Noise)={np.sum(tb_pro_train==0)}, Class 1 (Buy)={np.sum(tb_pro_train==1)}, Class 2 (Sell)={np.sum(tb_pro_train==2)}")

model_pro_89_3c = LGBMClassifier(
    n_estimators=450, learning_rate=0.02, num_leaves=35,
    subsample=0.85, subsample_freq=1, colsample_bytree=0.85,
    class_weight='balanced', random_state=42, verbose=-1,
    objective='multiclass', num_class=3
)
model_pro_89_3c.fit(train_df[FEATS_89].values, tb_pro_train)

print("✅ Pelatihan Model PRO 89F Selesai.")

path_pro_pattern = os.path.join(BASE_DIR, "model_m15_pro_pattern_aware.pkl")
path_pro_legacy  = os.path.join(BASE_DIR, "model_m15_pro_77_features.pkl")
joblib.dump(model_pro_89_3c, path_pro_pattern)
joblib.dump(model_pro_89_3c, path_pro_legacy)
print(f"💾 Model PRO 89F disimpan ke:\n  - {path_pro_pattern}\n  - {path_pro_legacy}")

meta_pro = {
    "model_name": "PRO 89F Core Pattern Master (Triple-Barrier 3-Class)",
    "version": "v6.5_TRIPLE_BARRIER_3CLASS_89F",
    "target_method": "Triple-Barrier Method (Marcos Lopez de Prado, 2018)",
    "horizon_bars": 10,
    "horizon_minutes": 150,
    "tp_val": 8.50,
    "sl_val": 6.50,
    "classes": [0, 1, 2],
    "class_labels": {"0": "NOISE_STANDBY", "1": "BUY_ALPHA", "2": "SELL_ALPHA"},
    "threshold_entry": 0.42,
    "features": FEATS_89,
    "n_features": len(FEATS_89),
    "core_pattern_features": CORE_PATTERN_FEATS,
    "trained_at": time.strftime("%Y-%m-%d %H:%M:%S")
}
meta_pro_path1 = os.path.join(BASE_DIR, "model_m15_pro_pattern_aware_meta.pkl")
meta_pro_path2 = os.path.join(BASE_DIR, "model_m15_pro_77_features_meta.pkl")
joblib.dump(meta_pro, meta_pro_path1)
joblib.dump(meta_pro, meta_pro_path2)
print(f"📄 Metadata PRO disimpan ke:\n  - {meta_pro_path1}\n  - {meta_pro_path2}")

print("\n" + "="*115)
print("🎉 KEDUA ENGINE MODEL TELAH RESMI DILATIH & DISERIALISASI DENGAN TRIPLE-BARRIER 3-CLASS!")
print("="*115)
