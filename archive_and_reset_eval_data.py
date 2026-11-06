import os, sys, shutil, json
try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass
import pandas as pd
import openpyxl

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"

print("="*80)
print("ARCHIVING OLD SCENARIO EVALUATION DATA & RESETTING TO ZERO TRADES")
print("="*80)

# 1. Archive files if not already archived
files_to_archive = [
    ("Evaluasi_Skenario_Trade.xlsx", "Evaluasi_Skenario_Trade_Arsip_v42.xlsx"),
    ("matriks_performa_skenario.json", "matriks_performa_skenario_Arsip_v42.json"),
    ("entry_context_cache.json", "entry_context_cache_Arsip_v42.json"),
    ("dataset_skenario_ml_retrain.csv", "dataset_skenario_ml_retrain_Arsip_v42.csv"),
]

for src_name, dst_name in files_to_archive:
    src_path = os.path.join(BASE_DIR, src_name)
    dst_path = os.path.join(BASE_DIR, dst_name)
    if os.path.exists(src_path) and not os.path.exists(dst_path):
        shutil.copy2(src_path, dst_path)
        print(f"[ARCHIVED] {src_name} -> {dst_name}")
    elif os.path.exists(dst_path):
        print(f"[EXISTS] Archive {dst_name} already exists.")

# 2. Reset CSV files to headers only (0 trades)
csv_cols = [
    'Ticket Posisi', 'Waktu Open', 'Waktu Close', 'Simbol', 'Tipe', 'Lot',
    'Harga Entry', 'Harga Exit', 'Pips (P/L)', 'Profit ($ USD)', 'Hasil',
    'Model AI', 'Skenario Entry', 'Zona Entry', 'Tren H4 Entry', 'Tren DXY Entry',
    'Kondisi Makro News', 'Probabilitas Model (%)', 'Analisis Diagnostik (Menang/Kalah)',
    'Evaluasi & Pembelajaran', 'Tanggal Evaluasi', 'Close Candle 75m ($)',
    'Validasi Model 75M', 'Pips Model 75M', 'Durasi', 'Stop Loss (SL)',
    'Take Profit (TP)', 'Keterangan / Alasan Exit'
]
df_empty_eval = pd.DataFrame(columns=csv_cols)

for c_name in ["Evaluasi_Skenario_Trade.csv", "evaluasi_skenario_trade.csv"]:
    p = os.path.join(BASE_DIR, c_name)
    df_empty_eval.to_csv(p, index=False)
    print(f"[RESET OK] {c_name} (0 trades)")

# 3. Reset JSON caches
for j_name in ["matriks_performa_skenario.json", "entry_context_cache.json"]:
    p = os.path.join(BASE_DIR, j_name)
    with open(p, "w", encoding="utf-8") as f:
        json.dump({}, f, indent=2)
    print(f"[RESET OK] {j_name} (empty dict)")

# 4. Reset ML retrain CSV
p_ml = os.path.join(BASE_DIR, "dataset_skenario_ml_retrain.csv")
if os.path.exists(p_ml):
    try:
        df_ml = pd.read_csv(p_ml)
        cols_ml = list(df_ml.columns)
        pd.DataFrame(columns=cols_ml).to_csv(p_ml, index=False)
        print(f"[RESET OK] dataset_skenario_ml_retrain.csv (0 rows)")
    except Exception as e:
        print(f"[WARN] dataset_skenario_ml_retrain.csv: {e}")

# 5. Reset Evaluasi_Skenario_Trade.xlsx via Scenario_Evaluator_Engine
try:
    import Scenario_Evaluator_Engine as see
    see.sync_scenario_evaluation_to_excel()
    print("[RESET OK] Evaluasi_Skenario_Trade.xlsx disinkronkan ke kondisi 0 trades.")
except Exception as e:
    print(f"[WARN] Error syncing Evaluasi_Skenario_Trade.xlsx: {e}")

print("="*80)
print("DATA PERJALANAN PORTOFOLIO DAN EVALUASI TELAH 100% BERSIH!")
print("="*80)
