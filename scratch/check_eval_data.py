import sys, os
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import numpy as np
import pandas as pd
import joblib

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.append(BASE_DIR)

# Muat model skripsi asli yang ada di disk
model_sk = joblib.load(os.path.join(BASE_DIR, "model_m15_zone_integrated_50.pkl"))

# Muat dataset yang tersimpan atau buat dari cache
# Mari kita periksa dataset evaluasi
eval_csv = os.path.join(BASE_DIR, "evaluasi_skenario_trade.csv")
if os.path.exists(eval_csv):
    df_eval = pd.read_csv(eval_csv)
    print(f"File evaluasi_skenario_trade.csv memuat {len(df_eval)} baris")

print("Model classes_:", model_sk.classes_)
print("Model n_features_in_:", getattr(model_sk, 'n_features_in_', 0))
