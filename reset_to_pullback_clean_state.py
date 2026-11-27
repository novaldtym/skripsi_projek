"""
=============================================================================
CLEAN RESET FORWARD TESTING SYSTEM — PROTOKOL REF-27B & REF-28B (SMART PULLBACK)
=============================================================================
Mereset seluruh database, excel, telemetri, dan model state ke kondisi awal bersih:
- Tanggal Mulai (Start Date): 2026-11-16 01:35:00 WIB
- Akun MT5 Balance: $1,000.00 USD (Alokasi: $500 Skripsi + $500 PRO)
- Bot Skripsi REF-27B (Magic: 123242): 0 Trade, Saldo $500.00
- Bot PRO REF-28B (Magic: 155701): 0 Trade, Saldo $500.00
- Seluruh riwayat transaksi diarsipkan dengan aman ke:
  04_ARSIP_MODEL_DAN_NOTEBOOK/Arsip_Sebelum_Reset_16Nov2026_SmartPullback
=============================================================================
"""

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
ARCHIVE_DIR = os.path.join(BASE_DIR, "04_ARSIP_MODEL_DAN_NOTEBOOK", "Arsip_Sebelum_Reset_16Nov2026_SmartPullback")
os.makedirs(ARCHIVE_DIR, exist_ok=True)

print("="*80)
print("🛡️ MEMULAI CLEAN RESET: SMART PULLBACK PROTOCOL (REF-27B & REF-28B)")
print(f"⏰ Timestamp Acuan: 2026-11-16 01:35:00 WIB | Saldo Awal: $500.00 / Bot ($1,000 Total)")
print("="*80)

# 1. ARSIPKAN SEMUA FILE REKAP SEBELUM RESET
files_to_backup = [
    "Laporan_Forward_Testing_Skripsi_V27.xlsx",
    "Laporan_Forward_Testing_PRO_V28.xlsx",
    "Evaluasi_Skenario_Trade.csv",
    "evaluasi_skenario_trade.csv",
    "Evaluasi_Skenario_Trade.xlsx",
    "MASTER_DATABASE_FORWARD_TESTING.xlsx",
    "matriks_performa_skenario.json",
    "entry_context_cache.json",
    "telemetry_m15.json",
    "telemetry_m15_pro.json"
]

for fname in files_to_backup:
    src = os.path.join(BASE_DIR, fname)
    if os.path.exists(src):
        dst = os.path.join(ARCHIVE_DIR, fname)
        shutil.copy2(src, dst)
        print(f"📦 [ARSIP OK] {fname} -> {dst}")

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
    print(f"✅ [RESET OK] {c_name} (0 baris).")

# 3. RESET JSON CACHES KE EMPTY DICT
for j_name in ["matriks_performa_skenario.json", "entry_context_cache.json"]:
    p = os.path.join(BASE_DIR, j_name)
    with open(p, "w", encoding="utf-8") as f:
        json.dump({}, f, indent=2)
    print(f"✅ [RESET OK] {j_name} (empty dict).")

# 4. RESET EXCEL SKRIPSI V27 & PRO V28
def reset_excel_log(filepath, trade_sheet_name, summary_sheet_name, model_display_name, execution_method_name):
    if not os.path.exists(filepath):
        print(f"⚠️ [SKIP] {filepath} tidak ditemukan.")
        return
    wb = openpyxl.load_workbook(filepath)
    
    # Reset Sheet Trade Log (Hapus data di bawah header baris 1)
    if trade_sheet_name in wb.sheetnames:
        ws_t = wb[trade_sheet_name]
        if ws_t.max_row > 1:
            ws_t.delete_rows(2, ws_t.max_row - 1)
        print(f"✅ [RESET OK] {filepath} -> {trade_sheet_name} (0 baris transaksi tersisa).")
        
    # Reset Sheet Ringkasan Statistik
    if summary_sheet_name in wb.sheetnames:
        ws_s = wb[summary_sheet_name]
        updates = {
            "Nama Model": model_display_name,
            "Metode Eksekusi": execution_method_name,
            "Ambang Batas Keyakinan (Threshold)": "Selective Prediction (|P_buy - P_sell| >= 0.08, GK_Vol >= 0.85)",
            "Target Forward Testing Skripsi": "100 Trade",
            "Saldo Awal Evaluasi": "$500.00 USD",
            "Saldo Terkini": "$500.00 USD",
            "Total Trade Otomatis Selesai": "0 Trade",
            "Progres Evaluasi (%)": "0.0%",
            "Jumlah Trade WIN (Murni)": "0 Trade",
            "Jumlah Trade BEP (Netral)": "0 Trade",
            "Jumlah Trade LOSS (Rugi)": "0 Trade",
            "Win Rate Murni (%) [Win/(Win+Loss)]": "0.00%",
            "Win Rate Total (%) [Win/Total]": "0.00%",
            "Total Akumulasi Profit ($ USD)": "$+0.00 USD",
            "Return on Investment (ROI)": "+0.00%",
            "Rata-rata Profit per Trade": "$+0.00 USD",
            "Profit Factor": "-",
            "Waktu Pembaruan Terakhir": "2026-11-16 01:35:00 WIB"
        }
        for r in range(1, ws_s.max_row + 1):
            key = ws_s.cell(r, 1).value
            if key in updates:
                ws_s.cell(r, 2, updates[key])
        print(f"✅ [RESET OK] {filepath} -> {summary_sheet_name} (Ringkasan statistik di-reset ke $500.00 & 0 trade).")
        
    wb.save(filepath)

reset_excel_log(
    os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_V27.xlsx"),
    "Trade_History_Skripsi",
    "Ringkasan_Statistik_Skripsi",
    "Model Skripsi V27 Pure LightGBM 97F (Protokol REF-27B Smart Pullback Retest)",
    "Smart Pullback Sniper Retest (Limit Diskon 0.35x ATR, SL $6.50, TP $8.50, R:R 1:1.31)"
)

reset_excel_log(
    os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_V28.xlsx"),
    "Trade_History_PRO",
    "Ringkasan_Statistik_PRO",
    "Model PRO V28 Ensemble 97F (Protokol REF-28B Smart Pullback Retest)",
    "Smart Pullback Sniper Retest (Limit Diskon 0.35x ATR, SL $6.50, TP $8.50, R:R 1:1.31)"
)

# 5. UPDATE models_registry_full.json
reg_path = os.path.join(BASE_DIR, "models_registry_full.json")
if os.path.exists(reg_path):
    with open(reg_path, "r", encoding="utf-8") as f:
        reg_data = json.load(f)
    
    for m in reg_data.get("models", []):
        if m.get("id") == "SKRIPSI-V27":
            m["name"] = "Model Skripsi V27 Pure LightGBM 97F (Protokol REF-27B Smart Pullback Retest)"
            m["short_name"] = "[REF-27B] Skripsi V27 Smart Pullback Retest"
            m["start_date"] = "2026-11-16 01:35:00"
            m["starting_balance"] = 500.0
            m["current_balance"] = 500.0
            m["net_pnl_usd"] = 0.0
            m["net_pnl_idr"] = 0
            m["total_trades"] = 0
            m["wins"] = 0
            m["losses"] = 0
            m["beps"] = 0
            m["win_rate"] = 0.0
            m["profit_factor"] = 0.0
            m["max_drawdown"] = 0.0
            m["tp_usd"] = 8.50
            m["sl_usd"] = 6.50
            m["tp_sl_label"] = "Smart Pullback (SL $6.50 / TP $8.50, R:R 1:1.31)"
            m["execution_protocol"] = "PULLBACK"
            m["execution_name"] = "Smart Pullback Sniper Retest Protocol (SL $6.50, Diskon 0.35xATR)"
            m["trade_log"] = []
            print("✅ [REGISTRY OK] SKRIPSI-V27 diperbarui ke REF-27B Smart Pullback.")
            
        elif m.get("id") == "PRO-V28":
            m["name"] = "Model PRO V28 Ensemble 97F (Protokol REF-28B Smart Pullback Retest)"
            m["short_name"] = "[REF-28B] PRO V28 Smart Pullback Retest"
            m["start_date"] = "2026-11-16 01:35:00"
            m["starting_balance"] = 500.0
            m["current_balance"] = 500.0
            m["net_pnl_usd"] = 0.0
            m["net_pnl_idr"] = 0
            m["total_trades"] = 0
            m["wins"] = 0
            m["losses"] = 0
            m["beps"] = 0
            m["win_rate"] = 0.0
            m["profit_factor"] = 0.0
            m["max_drawdown"] = 0.0
            m["tp_usd"] = 8.50
            m["sl_usd"] = 6.50
            m["tp_sl_label"] = "Smart Pullback (SL $6.50 / TP $8.50, R:R 1:1.31)"
            m["execution_protocol"] = "PULLBACK"
            m["execution_name"] = "Smart Pullback Sniper Retest Protocol (SL $6.50, Diskon 0.35xATR)"
            m["trade_log"] = []
            print("✅ [REGISTRY OK] PRO-V28 diperbarui ke REF-28B Smart Pullback.")
            
    with open(reg_path, "w", encoding="utf-8") as f:
        json.dump(reg_data, f, indent=2)

# 6. UPDATE active_model_state.json
state_path = os.path.join(BASE_DIR, "active_model_state.json")
state_content = {
    "active_skripsi_model_id": "SKRIPSI-V27",
    "active_skripsi_model_name": "Model Skripsi V27 Pure LightGBM 97F (Protokol REF-27B Smart Pullback Retest)",
    "active_pro_model_id": "PRO-V28",
    "active_pro_model_name": "Model PRO V28 Ensemble 97F (Protokol REF-28B Smart Pullback Retest)",
    "active_model_id": "SKRIPSI-V27",
    "active_model_name": "Model Skripsi V27 Pure LightGBM 97F (Protokol REF-27B Smart Pullback Retest)",
    "updated_at": "2026-11-16 01:35:00"
}
with open(state_path, "w", encoding="utf-8") as f:
    json.dump(state_content, f, indent=2)
print("✅ [STATE OK] active_model_state.json sinkron.")

# 7. UPDATE Auto_Logger_Forward_Testing.py START DATE
logger_path = os.path.join(BASE_DIR, "Auto_Logger_Forward_Testing.py")
if os.path.exists(logger_path):
    with open(logger_path, "r", encoding="utf-8") as f:
        log_code = f.read()
    old_tgt = 'if "v27" in base_lower or "v28" in base_lower:\n            start_date = datetime(2026, 11, 12, 23, 25, 0)'
    new_tgt = 'if "v27" in base_lower or "v28" in base_lower:\n            start_date = datetime(2026, 11, 16, 1, 35, 0)'
    if old_tgt in log_code:
        log_code = log_code.replace(old_tgt, new_tgt)
        with open(logger_path, "w", encoding="utf-8") as f:
            f.write(log_code)
        print("✅ [LOGGER OK] Auto_Logger_Forward_Testing.py start_date di-update ke 2026-11-16 01:35:00.")

print("="*80)
print("🎉 CLEAN RESET SELESAI 100%! SEMUA METRIK KEMBALI BERSIH KE $500.00 & 0 TRANSAKSI.")
print("="*80)
