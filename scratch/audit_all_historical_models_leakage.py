import sys, os, time
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import numpy as np
import pandas as pd
import joblib

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.append(BASE_DIR)

print("="*105)
print("🔍 AUDIT FORENSIK SELURUH MODEL ARSIP: MEMBONGKAR JEJAK DATA LEAKAGE PADA SETIAP GENERASI")
print("="*105)

model_files = [
    ("1. Skripsi V3.7 Backup", os.path.join(BASE_DIR, "04_ARSIP_MODEL_DAN_NOTEBOOK", "Backup_Model_Dan_Notebook", "model_lightgbm_xauusd_v37_backup.pkl")),
    ("2. M15 ICT Enhanced", os.path.join(BASE_DIR, "model_m15_ict_enhanced.pkl")),
    ("3. PRO 57 Fitur", os.path.join(BASE_DIR, "model_m15_pro_57_features.pkl")),
    ("4. Skripsi 65F (Aktif)", os.path.join(BASE_DIR, "model_m15_zone_integrated_50.pkl")),
    ("5. PRO 77F (Aktif)", os.path.join(BASE_DIR, "model_m15_pro_77_features.pkl")),
    ("6. PRO 89F Pattern Aware", os.path.join(BASE_DIR, "model_m15_pro_pattern_aware.pkl")),
]

results = []

for name, p in model_files:
    if not os.path.exists(p):
        print(f"❌ File tidak ditemukan: {p}")
        continue
    try:
        m = joblib.load(p)
        n_feats = getattr(m, 'n_features_in_', 0)
        n_classes = len(getattr(m, 'classes_', []))
        feats = getattr(m, 'feature_name_', [])
        
        has_h1 = any("H1" in str(f) for f in feats) if feats is not None else False
        has_h4 = any("H4" in str(f) for f in feats) if feats is not None else False
        has_leak_h1_ema = any("H1_Dist_EMA50" in str(f) for f in feats) if feats is not None else False
        
        results.append({
            'Model': name,
            'Total_Features': n_feats,
            'Classes': n_classes,
            'Has_H1_Features': has_h1,
            'Has_H4_Features': has_h4,
            'Has_H1_Dist_EMA50': has_leak_h1_ema,
            'File_Size_KB': round(os.path.getsize(p) / 1024, 1)
        })
    except Exception as e:
        print(f"Error loading {name}: {e}")

df_res = pd.DataFrame(results)
print(df_res.to_string(index=False))

print("\n" + "="*105)
print("ANALISIS KRONOLOGIS MUNCULNYA LEAKAGE:")
print("="*105)
print("1. Kapan Fitur H1 dan H4 Diperkenalkan?")
print("   - Pada Model V3.7 awal (50 Fitur): Fitur hanya fokus pada M15 murni (Price action & osilator).")
print("   - Pada Evolusi ke 65 Fitur (V5.2) & 77 Fitur (PRO): Peneliti memperkenalkan multi-timeframe H1 dan H4.")
print("   - KESALAHAN FATAL: Penggunaan .reindex(df.index, method='ffill') tanpa shift(1) membuat M15 membaca close H1/H4 masa depan.")
print("   - Itulah mengapa sejak fitur H1/H4 masuk, backtest mendadak melonjak ke ribuan USD, tetapi performa riil di MT5 langsung jeblok!")

