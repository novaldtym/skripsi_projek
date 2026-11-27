# -*- coding: utf-8 -*-
"""
CLEAN RESET FORWARD TESTING SYSTEM — PROTOKOL SKRIPSI V27 & PRO V27 (DYNAMIC ZONE-SL 1:2.0 & 1:2.2)
- Start Date: 2026-11-17 22:00:00 WIB
- Akun MT5: Saldo Awal $500.00 Skripsi (Magic 123242) + $500.00 PRO (Magic 155701) = Total $1,000.00
- Reset Excel, CSV Evaluasi, Registry JSON, dan State
"""
import os, sys, shutil, json, openpyxl
from datetime import datetime
import pandas as pd

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
NOW_STR = "2026-11-17 22:00:00 WIB"
NOW_DT = datetime(2026, 11, 17, 22, 0, 0)

ARCHIVE_DIR = os.path.join(BASE_DIR, "04_ARSIP_MODEL_DAN_NOTEBOOK", "Arsip_Sebelum_Reset_17Nov2026_V27_Official")
os.makedirs(ARCHIVE_DIR, exist_ok=True)

print("="*80)
print(f"🛡️ MEMULAI CLEAN RESET: V27 SKRIPSI & V27 PRO ({NOW_STR})")
print("="*80)

# 1. ARSIPKAN FILE LAMA
files_to_backup = [
    "Laporan_Forward_Testing_Skripsi_V27.xlsx",
    "Laporan_Forward_Testing_M15_PRO.xlsx",
    "Laporan_Forward_Testing_PRO_V28.xlsx",
    "Evaluasi_Skenario_Trade.csv",
    "evaluasi_skenario_trade.csv",
    "MASTER_DATABASE_FORWARD_TESTING.xlsx",
    "telemetry_m15.json",
    "telemetry_m15_pro.json"
]
for fname in files_to_backup:
    src = os.path.join(BASE_DIR, fname)
    if os.path.exists(src):
        dst = os.path.join(ARCHIVE_DIR, fname)
        shutil.copy2(src, dst)
        print(f"📦 [ARSIP OK] {fname}")

# 2. RESET CSV EVALUASI SKENARIO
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

# 3. RESET JSON CACHES
for j_name in ["matriks_performa_skenario.json", "entry_context_cache.json"]:
    p = os.path.join(BASE_DIR, j_name)
    with open(p, "w", encoding="utf-8") as f:
        json.dump({}, f, indent=2)
    print(f"✅ [RESET OK] {j_name}.")

# 4. RESET EXCEL SKRIPSI & PRO
def reset_excel_log(filepath, trade_sheet_name, summary_sheet_name, model_display_name, execution_method_name, threshold_desc):
    if not os.path.exists(filepath):
        # Buat baru jika tidak ada
        wb = openpyxl.Workbook()
        ws_s = wb.active
        ws_s.title = summary_sheet_name
        ws_t = wb.create_sheet(title=trade_sheet_name)
        # Header trade
        headers = [
            "Ticket", "Open Time", "Close Time", "Type", "Volume",
            "Open Price", "Close Price", "P/L ($)", "Result", "Model Label", "Comment"
        ]
        ws_t.append(headers)
    else:
        wb = openpyxl.load_workbook(filepath)
    
    if trade_sheet_name in wb.sheetnames:
        ws_t = wb[trade_sheet_name]
        if ws_t.max_row > 1:
            ws_t.delete_rows(2, ws_t.max_row - 1)
        print(f"✅ [RESET OK] {os.path.basename(filepath)} -> {trade_sheet_name} (0 trade).")
        
    if summary_sheet_name in wb.sheetnames:
        ws_s = wb[summary_sheet_name]
        updates = {
            "Nama Model": model_display_name,
            "Metode Eksekusi": execution_method_name,
            "Ambang Batas Keyakinan (Threshold)": threshold_desc,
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
            "Waktu Pembaruan Terakhir": NOW_STR
        }
        for r in range(1, ws_s.max_row + 1):
            key = ws_s.cell(r, 1).value
            if key in updates:
                ws_s.cell(r, 2, updates[key])
        print(f"✅ [RESET OK] {os.path.basename(filepath)} -> {summary_sheet_name} ($500.00 & 0 trade).")
        
    wb.save(filepath)

reset_excel_log(
    os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_V27.xlsx"),
    "Trade_History_Skripsi", "Ringkasan_Statistik_Skripsi",
    "Model Skripsi V27 Pure LightGBM 97F (Dynamic Zone-SL R:R 1:2.0, GK 0.70)",
    "Market Order Dynamic Zone-SL (R:R 1:2.0, Margin >= 0.08, GK >= 0.70)",
    "Selective Prediction (|P_buy - P_sell| >= 0.08, GK_Vol >= 0.70)"
)

for p_xl in ["Laporan_Forward_Testing_M15_PRO.xlsx", "Laporan_Forward_Testing_PRO_V28.xlsx"]:
    reset_excel_log(
        os.path.join(BASE_DIR, p_xl),
        "Trade_History_PRO", "Ringkasan_Statistik_PRO",
        "Model PRO V27 Single LightGBM 97F (Dynamic Zone-SL R:R 1:2.2, Max Cuan PRO)",
        "Market Order Dynamic Zone-SL (R:R 1:2.2, Margin >= 0.07, GK >= 0.00)",
        "Pure Probabilistic (|P_buy - P_sell| >= 0.07, GK_Vol >= 0.00)"
    )

# 5. UPDATE models_registry_full.json
reg_path = os.path.join(BASE_DIR, "models_registry_full.json")
if os.path.exists(reg_path):
    with open(reg_path, "r", encoding="utf-8") as f:
        reg_data = json.load(f)
    for m in reg_data.get("models", []):
        if m.get("id") == "SKRIPSI-V27":
            m["name"] = "Model Skripsi V27 Pure LightGBM 97F (Dynamic Zone-SL R:R 1:2.0, GK 0.70)"
            m["short_name"] = "[SKRIPSI-V27] Dynamic Zone-SL R:R 1:2.0"
            m["start_date"] = "2026-11-17 22:00:00"
            m["starting_balance"] = 500.0
            m["current_balance"] = 500.0
            m["net_pnl_usd"] = 0.0
            m["total_trades"] = 0
            m["wins"] = 0
            m["losses"] = 0
            m["beps"] = 0
            m["win_rate"] = 0.0
            m["profit_factor"] = 0.0
            m["max_drawdown"] = 0.0
            m["execution_protocol"] = "MARKET_DYNAMIC"
            m["execution_name"] = "Dynamic Zone-SL Market Protocol (R:R 1:2.0, Margin 0.08, GK 0.70)"
            m["trade_log"] = []
        elif m.get("id") in ["PRO-V27", "PRO-V28"]:
            m["name"] = "Model PRO V27 Single LightGBM 97F Dynamic Zone-SL R:R 1:2.2 (Max Cuan PRO)"
            m["short_name"] = "[PRO-V27] Dynamic Zone-SL R:R 1:2.2"
            m["start_date"] = "2026-11-17 22:00:00"
            m["starting_balance"] = 500.0
            m["current_balance"] = 500.0
            m["net_pnl_usd"] = 0.0
            m["total_trades"] = 0
            m["wins"] = 0
            m["losses"] = 0
            m["beps"] = 0
            m["win_rate"] = 0.0
            m["profit_factor"] = 0.0
            m["max_drawdown"] = 0.0
            m["execution_protocol"] = "MARKET_DYNAMIC"
            m["execution_name"] = "Dynamic Zone-SL Market Protocol (R:R 1:2.2, Margin 0.07, GK 0.00)"
            m["trade_log"] = []
    with open(reg_path, "w", encoding="utf-8") as f:
        json.dump(reg_data, f, indent=2)
    print("✅ [REGISTRY OK] models_registry_full.json reset.")

# 6. UPDATE active_model_state.json
state_path = os.path.join(BASE_DIR, "active_model_state.json")
state_content = {
    "active_skripsi_model_id": "SKRIPSI-V27",
    "active_skripsi_model_name": "Model Skripsi V27 Pure LightGBM 97F (Dynamic Zone-SL R:R 1:2.0, GK 0.70)",
    "active_pro_model_id": "PRO-V27",
    "active_pro_model_name": "Model PRO V27 Single LightGBM 97F (Dynamic Zone-SL R:R 1:2.2, Max Cuan PRO)",
    "active_model_id": "SKRIPSI-V27",
    "active_model_name": "Model Skripsi V27 Pure LightGBM 97F (Dynamic Zone-SL R:R 1:2.0, GK 0.70)",
    "updated_at": "2026-11-17 22:00:00"
}
with open(state_path, "w", encoding="utf-8") as f:
    json.dump(state_content, f, indent=2)
print("✅ [STATE OK] active_model_state.json reset ke PRO-V27 & SKRIPSI-V27.")

# 7. UPDATE Auto_Logger_Forward_Testing.py START DATE
logger_path = os.path.join(BASE_DIR, "Auto_Logger_Forward_Testing.py")
if os.path.exists(logger_path):
    with open(logger_path, "r", encoding="utf-8") as f:
        code = f.read()
    import re
    # Ganti tanggal start_date pada v27 / v28 / pro
    code_mod = re.sub(
        r'start_date\s*=\s*datetime\(2026,\s*11,\s*\d+,\s*\d+,\s*\d+,\s*\d+\)',
        'start_date = datetime(2026, 11, 17, 22, 0, 0)',
        code
    )
    with open(logger_path, "w", encoding="utf-8") as f:
        f.write(code_mod)
    print("✅ [LOGGER OK] Auto_Logger_Forward_Testing.py start_date di-update ke 2026-11-17 22:00:00.")

print("="*80)
print("🎉 CLEAN RESET V27 RESMI SELESAI 100%! SALDO $500.00 & 0 TRANSAKSI.")
print("="*80)
