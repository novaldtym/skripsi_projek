import os
import sys
import shutil
import json
import datetime
import openpyxl
import pandas as pd

try:
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
ARCHIVE_DIR = os.path.join(BASE_DIR, "04_ARSIP_MODEL_DAN_NOTEBOOK", "Arsip_Sebelum_Reset_Skripsi_14Okt2026")
os.makedirs(ARCHIVE_DIR, exist_ok=True)

print("="*80)
print("🛡️ MEMULAI PROSES RESET BERSIH PORTOFOLIO & REKAP SKRIPSI 65F")
print("📌 PERINGATAN: VERSI PRO 77F MASTER DIPERTAHANKAN 100% UTUH")
print("="*80)

# 1. ARSIPKAN SEMUA DATA EVALUASI & REKAP SEBELUM DI-RESET
files_to_backup = [
    "Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx",
    "Evaluasi_Skenario_Trade.csv",
    "evaluasi_skenario_trade.csv",
    "Evaluasi_Skenario_Trade.xlsx",
    "matriks_performa_skenario.json",
    "entry_context_cache.json",
    "dataset_skenario_ml_retrain.csv"
]

for fname in files_to_backup:
    src = os.path.join(BASE_DIR, fname)
    if os.path.exists(src):
        dst = os.path.join(ARCHIVE_DIR, fname)
        shutil.copy2(src, dst)
        print(f"📦 [ARSIP BERHASIL] {fname} -> {dst}")

# 2. RESET CSV EVALUASI SKENARIO KE HEADER KOSONG (0 TRANSAKSI)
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
    print(f"✅ [RESET OK] {c_name} (0 baris).")

# 3. RESET JSON CACHES KE EMPTY DICT
for j_name in ["matriks_performa_skenario.json", "entry_context_cache.json"]:
    p = os.path.join(BASE_DIR, j_name)
    with open(p, "w", encoding="utf-8") as f:
        json.dump({}, f, indent=2)
    print(f"✅ [RESET OK] {j_name} (empty dict).")

# 4. RESET ML RETRAIN CSV KE HEADER KOSONG
p_ml = os.path.join(BASE_DIR, "dataset_skenario_ml_retrain.csv")
if os.path.exists(p_ml):
    try:
        df_ml = pd.read_csv(p_ml)
        cols_ml = list(df_ml.columns)
        pd.DataFrame(columns=cols_ml).to_csv(p_ml, index=False)
        print(f"✅ [RESET OK] dataset_skenario_ml_retrain.csv (0 baris).")
    except Exception as e:
        print(f"⚠️ [WARN] dataset_skenario_ml_retrain.csv: {e}")

# 5. RESET Evaluasi_Skenario_Trade.xlsx KE KOSONG
excel_eval = os.path.join(BASE_DIR, "Evaluasi_Skenario_Trade.xlsx")
if os.path.exists(excel_eval):
    try:
        wb_ev = openpyxl.load_workbook(excel_eval)
        for sname in wb_ev.sheetnames:
            ws = wb_ev[sname]
            if ws.max_row > 1:
                ws.delete_rows(2, ws.max_row - 1)
        wb_ev.save(excel_eval)
        print(f"✅ [RESET OK] Evaluasi_Skenario_Trade.xlsx (0 baris).")
    except Exception as e:
        print(f"⚠️ [WARN] Evaluasi_Skenario_Trade.xlsx: {e}")

# 6. RESET Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx (KHUSUS SKRIPSI 65F)
excel_m15 = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx")
if os.path.exists(excel_m15):
    wb_m15 = openpyxl.load_workbook(excel_m15)
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S WIB")

    sheet_log = 'Trade Log Skripsi 65F (v5.2)'
    if sheet_log in wb_m15.sheetnames:
        ws = wb_m15[sheet_log]
        if ws.max_row > 1:
            ws.delete_rows(2, ws.max_row - 1)
        print(f"✅ [RESET OK] Sheet '{sheet_log}' di-reset ke 0 baris.")

    updates_skripsi = {
        2: ("Nama Model", "LightGBM Kanonikal M15 (65 Fitur Balanced v5.2)"),
        4: ("Ambang Batas Keyakinan (Threshold)", "Versi 5.2 Pure AI 65F Balanced (Ambang 60% / 65% Sniper)"),
        6: ("Saldo Awal Evaluasi", "$500.00 USD"),
        7: ("Saldo Terkini", "$500.00 USD"),
        8: ("Total Trade Otomatis Selesai", "0 Trade"),
        9: ("Progres Evaluasi (%)", "0.0%"),
        10: ("Jumlah Trade WIN (Murni)", "0 Trade"),
        11: ("Jumlah Trade BEP (Netral)", "0 Trade"),
        12: ("Jumlah Trade LOSS (Rugi)", "0 Trade"),
        13: ("Win Rate Murni (%) [Win/(Win+Loss)]", "0.00%"),
        14: ("Win Rate Total (%) [Win/Total]", "0.00%"),
        15: ("Total Akumulasi Profit ($ USD)", "$+0.00 USD"),
        16: ("Return on Investment (ROI)", "+0.00%"),
        17: ("Rata-rata Profit per Trade", "$0.00 USD"),
        18: ("Profit Factor", "0.00"),
        19: ("Waktu Pembaruan Terakhir", now_str)
    }

    sheet_stat = 'Ringkasan Statistik (v5.2)'
    if sheet_stat in wb_m15.sheetnames:
        ws = wb_m15[sheet_stat]
        for row_idx, (metric, val) in updates_skripsi.items():
            ws.cell(row_idx, 1).value = metric
            ws.cell(row_idx, 2).value = val
        print(f"✅ [RESET OK] Sheet '{sheet_stat}' di-reset ke baseline $500.00 & 0 trade.")

    wb_m15.save(excel_m15)
    print(f"✅ [RESET OK] File {excel_m15} berhasil disimpan.")

# 7. PERIKSA BAHWA FILE PRO TIDAK TERSENTUH
excel_pro = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO.xlsx")
if os.path.exists(excel_pro):
    wb_pro = openpyxl.load_workbook(excel_pro, data_only=True)
    ws_pro = wb_pro['Ringkasan_Statistik_PRO']
    t_val = ws_pro.cell(8, 2).value
    p_val = ws_pro.cell(7, 2).value
    print(f"🔒 [PRO CONFIRMED UTUH] Total Trade PRO: {t_val} | Saldo Terkini: {p_val}")

print("="*80)
print("🎉 BERHASIL: REKAP DAN PORTO SKRIPSI BERSIH KE TITIK AWAL ($500.00, 0 TRADES)!")
print("="*80)
