"""
=============================================================================
CLEAN RESET FORWARD TESTING SYSTEM — ZERO TRADES & $500.00 BALANCE
=============================================================================
Mereset seluruh database, excel, dan telemetri ke kondisi awal bersih:
- Bot Skripsi 65F M15 (Magic: 123242): 0 Trade, Saldo $500.00
- Bot PRO 77F Master (Magic: 155701): 0 Trade, Saldo $500.00
- Seluruh riwayat transaksi sebelumnya diarsipkan dengan aman ke:
  04_ARSIP_MODEL_DAN_NOTEBOOK/Arsip_Sebelum_Reset_V6_PRO77F_Master
=============================================================================
"""

import os
import sys
import shutil
import json
import datetime
import pandas as pd
import openpyxl

try:
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
ARCHIVE_DIR = os.path.join(BASE_DIR, "04_ARSIP_MODEL_DAN_NOTEBOOK", "Arsip_Forward_Testing_Sebelum_Reset_22Okt2026_InModelAI")
os.makedirs(ARCHIVE_DIR, exist_ok=True)

print("="*80)
print("🛡️ MEMULAI PROSES CLEAN RESET KE TITIK 0 TRANSAKSI & SALDO $500.00")
print("="*80)

# 1. ARSIPKAN FILE SEBELUM RESET
files_to_backup = [
    "Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx",
    "Laporan_Forward_Testing_M15_PRO.xlsx",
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

# 2. RESET CSV EVALUASI SKENARIO KE HEADER KOSONG (0 BARIS)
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
    print(f"✅ [RESET OK] {c_name} (0 transaksi).")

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
        print(f"✅ [RESET OK] Evaluasi_Skenario_Trade.xlsx (0 baris di semua sheet).")
    except Exception as e:
        print(f"⚠️ [WARN] Evaluasi_Skenario_Trade.xlsx: {e}")

# 6. RESET Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx (BOT SKRIPSI 65F)
excel_m15 = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx")
if os.path.exists(excel_m15):
    wb_m15 = openpyxl.load_workbook(excel_m15)
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S WIB")

    for s_log in ['Trade Log Skripsi 65F (v5.2)', 'Trade Log Pure 100 (v4.2)']:
        if s_log in wb_m15.sheetnames:
            ws = wb_m15[s_log]
            if ws.max_row > 1:
                ws.delete_rows(2, ws.max_row - 1)
            print(f"✅ [RESET OK] Sheet '{s_log}' di-reset ke 0 baris.")

    updates_skripsi = {
        2: ("Nama Model", "LightGBM Kanonikal M15 (65 Fitur In-Model Intelligence v5.3)"),
        4: ("Ambang Batas Keyakinan (Threshold)", "Pure In-Model AI 65F (Ambang 58% / 60% Sniper | Fixed TP $8.50 / SL $6.50)"),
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

    for s_stat in ['Ringkasan Statistik (v5.2)', 'Ringkasan Statistik (v4.2)']:
        if s_stat in wb_m15.sheetnames:
            ws = wb_m15[s_stat]
            for row_idx, (metric, val) in updates_skripsi.items():
                ws.cell(row_idx, 1).value = metric
                ws.cell(row_idx, 2).value = val
            print(f"✅ [RESET OK] Sheet '{s_stat}' di-reset ke nilai awal ($500.00, 0 trade).")

    wb_m15.save(excel_m15)
    print(f"✅ [RESET OK] File {excel_m15} tersimpan rapi.")

# 7. RESET Laporan_Forward_Testing_M15_PRO.xlsx (BOT PRO 77F MASTER)
excel_pro = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO.xlsx")
if os.path.exists(excel_pro):
    wb_pro = openpyxl.load_workbook(excel_pro)
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S WIB")

    for s_log in ['Trade_History_PRO', 'Trade_Log_PRO']:
        if s_log in wb_pro.sheetnames:
            ws = wb_pro[s_log]
            if ws.max_row > 1:
                ws.delete_rows(2, ws.max_row - 1)
            print(f"✅ [RESET OK] Sheet '{s_log}' di-reset ke 0 baris.")

    updates_pro = {
        2: ("Nama Model", "PRO V6.3 In-Model Intelligence (65 Fitur Triple-Barrier Master)"),
        4: ("Ambang Batas Keyakinan (Threshold)", "Pure In-Model AI 65F (Ambang 58% / 60% Sniper | Fixed TP $8.50 / SL $6.50)"),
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

    if 'Ringkasan_Statistik_PRO' in wb_pro.sheetnames:
        ws = wb_pro['Ringkasan_Statistik_PRO']
        for row_idx, (metric, val) in updates_pro.items():
            ws.cell(row_idx, 1).value = metric
            ws.cell(row_idx, 2).value = val
        print(f"✅ [RESET OK] Sheet 'Ringkasan_Statistik_PRO' di-reset ke nilai awal ($500.00, 0 trade).")

    wb_pro.save(excel_pro)
    print(f"✅ [RESET OK] File {excel_pro} tersimpan rapi.")

# 8. RESET FILE TELEMETRI
now_time = datetime.datetime.now().timestamp()
init_telemetry_m15 = {
    "timeframe": "M15",
    "prob_buy": 50.0,
    "prob_sell": 50.0,
    "h1_trend": "STANDBY",
    "mins_left": 15,
    "secs_left": 0,
    "seconds_left": 900,
    "status_str": "STANDBY (Mulai Ulang Titik 0)",
    "stoch_k": 50.0,
    "ask_p": 0.0,
    "bid_p": 0.0,
    "m15_sup": 0.0,
    "m15_res": 0.0,
    "holding_trades": 0,
    "floating_pnl": 0.0,
    "is_unified": True,
    "timestamp": now_time
}

init_telemetry_pro = {
    "timeframe": "M15 PRO (89F Pattern-Aware)",
    "engine_version": "PRO 89F PATTERN-AWARE MASTER",
    "active_head": "PRO 89F PATTERN-AWARE",
    "regime_name": "TRIPLE-BARRIER BALANCED",
    "prob_buy": 50.0,
    "prob_sell": 50.0,
    "adx": 20.0,
    "h1_trend": "STANDBY",
    "mins_left": 15,
    "secs_left": 0,
    "seconds_left": 900,
    "status_str": "STANDBY (Mulai Ulang Titik 0)",
    "stoch_k": 50.0,
    "ask_p": 0.0,
    "bid_p": 0.0,
    "m15_sup": 0.0,
    "m15_res": 0.0,
    "holding_trades": 0,
    "floating_pnl": 0.0,
    "is_pro": True,
    "timestamp": now_time
}

with open(os.path.join(BASE_DIR, "telemetry_m15.json"), "w", encoding="utf-8") as f:
    json.dump(init_telemetry_m15, f, indent=2)
with open(os.path.join(BASE_DIR, "telemetry_m15_pro.json"), "w", encoding="utf-8") as f:
    json.dump(init_telemetry_pro, f, indent=2)
print("✅ [RESET OK] File Telemetri telemetry_m15.json & telemetry_m15_pro.json di-reset.")

print("="*80)
print("🎉 SELURUH DATA SISTEM TELAH DI-RESET DENGAN SEMPURNA KE TITIK AWAL 0 TRADES!")
print("="*80)
