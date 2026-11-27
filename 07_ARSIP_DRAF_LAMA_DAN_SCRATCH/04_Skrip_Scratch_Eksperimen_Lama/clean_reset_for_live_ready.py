import os
import sys
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import shutil
import json
import pandas as pd
import openpyxl

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
ARCHIVE_DIR = os.path.join(BASE_DIR, "04_ARSIP_MODEL_DAN_NOTEBOOK", "Arsip_Sebelum_Reset_02Nov2026_Monolitik73F")
os.makedirs(ARCHIVE_DIR, exist_ok=True)

print("="*80)
print("🛡️ MEMULAI PROSES ARSIP & RESET BERSIH KEDUA SISTEM (SKRIPSI 65F & PRO 73F)")
print("="*80)

# 1. Arsipkan File Excel & Log
files_to_backup = [
    "Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx",
    "Laporan_Forward_Testing_M15_PRO.xlsx",
    "Laporan_Forward_Testing_M15_PRO_Master_73F.xlsx",
    "Evaluasi_Skenario_Trade.csv",
    "evaluasi_skenario_trade.csv",
    "Evaluasi_Skenario_Trade.xlsx",
    "entry_context_cache.json",
    "telemetry_m15.json",
    "telemetry_m15_pro.json"
]

for fname in files_to_backup:
    src = os.path.join(BASE_DIR, fname)
    if os.path.exists(src):
        dst = os.path.join(ARCHIVE_DIR, fname)
        shutil.copy2(src, dst)
        print(f"📦 [ARSIP OK] {fname} -> {ARCHIVE_DIR}")

# 2. Reset File Excel PRO 73F ke 0 baris (Header Saja)
p_pro_73 = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO_Master_73F.xlsx")
if os.path.exists(p_pro_73):
    wb = openpyxl.load_workbook(p_pro_73)
    if "Trade_History_PRO" in wb.sheetnames:
        ws = wb["Trade_History_PRO"]
        if ws.max_row > 1:
            ws.delete_rows(2, ws.max_row - 1)
        print("✅ [RESET OK] Laporan_Forward_Testing_M15_PRO_Master_73F.xlsx (Trade_History_PRO = 0 baris).")
    wb.save(p_pro_73)

# 3. Reset File Excel Skripsi 65F ke 0 baris (Header Saja)
p_skripsi = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx")
if os.path.exists(p_skripsi):
    wb = openpyxl.load_workbook(p_skripsi)
    sh_name = "Trade Log Skripsi 65F (v5.2)"
    if sh_name in wb.sheetnames:
        ws = wb[sh_name]
        if ws.max_row > 1:
            ws.delete_rows(2, ws.max_row - 1)
        print(f"✅ [RESET OK] Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx ({sh_name} = 0 baris).")
    wb.save(p_skripsi)

# 4. Reset Entry Context Cache
with open(os.path.join(BASE_DIR, "entry_context_cache.json"), "w", encoding="utf-8") as f:
    json.dump({}, f)
print("✅ [RESET OK] entry_context_cache.json dikosongkan.")

print("="*80)
print("🎉 SISTEM TELAH DIBERSIHKAN! SIAP MULAI DARI 0 TRANSAKSI DENGAN AKUN FRESH!")
print("="*80)
