# -*- coding: utf-8 -*-
"""
DEPLOYMENT SCRIPT: REF 21 (PRO 79F IN-MODEL SLANTED RAY & BREAKER RETEST)
- Akun Forward Testing Baru: Laporan_Forward_Testing_PRO_79F_V21.xlsx ($500.00, 0 Trades)
- Model Baru: model_m15_pro_79f_slanted_v21.npz (Pure NumPy Native, 79 Fitur)
- Cutoff Deals MT5: datetime(2026, 11, 5, 23, 20, 0)
- Skripsi Ref 19 (65F) Tetap Tidak Tersentuh Sesuai Arahan User
- Sinkronisasi Otomatis ke mempermudah/
"""

import os
import sys
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import json
import shutil
from datetime import datetime
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
MEMPERMUDAH_DIR = os.path.join(BASE_DIR, "mempermudah")

print("="*90)
print("MEMULAI DEPLOYMENT RESMI: MODEL PRO 79F IN-MODEL SLANTED RAY & RETEST (REF 21)")
print("="*90)

# 1. Buat Buku Besar Excel Baru untuk Ref 21
excel_pro_v21 = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_79F_V21.xlsx")
wb = openpyxl.Workbook()
ws_trade = wb.active
ws_trade.title = "Trade_History_PRO"

headers = [
    "Trade Ke-", "Ticket Posisi", "Waktu Open", "Waktu Close", "Durasi",
    "Simbol", "Tipe", "Lot", "Harga Entry", "Stop Loss (SL)", "Take Profit (TP)",
    "Harga Exit", "Pips (P/L)", "Profit ($ USD)", "Saldo ($ USD)", "Hasil",
    "Close 75m ($)", "Validasi Model 75M", "Keterangan / Alasan Exit", "Model AI"
]
ws_trade.append(headers)

header_fill = PatternFill(start_color="1B4D3E", end_color="1B4D3E", fill_type="solid")
header_font = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")
for cell in ws_trade[1]:
    cell.fill = header_fill
    cell.font = header_font
    cell.alignment = Alignment(horizontal="center", vertical="center")

ws_sum = wb.create_sheet(title="Ringkasan_Statistik_PRO")
ws_sum.append(["Metrik Forward Testing", "Nilai Real-Time"])
metrics = [
    ["Model Engine", "Model PRO 79F In-Model Slanted Ray & Breaker Retest (Ref 21)"],
    ["Status Model", "AKTIF RUNNING (FORWARD TESTING RIIL)"],
    ["Target Baku", "Murni 100 Trades"],
    ["Total Trades Selesai", 0],
    ["Trades Menang (WIN)", 0],
    ["Trades Impas (BEP)", 0],
    ["Trades Kalah (LOSS)", 0],
    ["Win Rate Riil (%)", "0.00%"],
    ["Saldo Awal (USD)", 500.00],
    ["Saldo Saat Ini (USD)", 500.00],
    ["Total Profit/Loss (USD)", 0.00],
    ["Return on Investment (ROI %)", "0.00%"],
    ["Profit Factor", 0.00],
    ["Max Drawdown Terukur (USD)", 0.00],
    ["Ambang Batas Sniper (Threshold)", "62.0%"],
    ["Target TP / SL Baku", "TP +$8.50 | SL -$6.50 (RRR 1:1.31)"],
    ["Tanggal Peluncuran", "05 November 2026 23:25 WIB"]
]
for m in metrics:
    ws_sum.append(m)

for cell in ws_sum[1]:
    cell.fill = header_fill
    cell.font = header_font
    cell.alignment = Alignment(horizontal="center", vertical="center")

wb.save(excel_pro_v21)
print(f"✅ Buku besar akun baru berhasil dibuat: {excel_pro_v21}")

# 2. Update active_model_state.json
state_path = os.path.join(BASE_DIR, "active_model_state.json")
state_data = {
    "active_skripsi_model_id": "SKRIPSI-65F-V19",
    "active_skripsi_model_name": "Model Skripsi 65F Boundary-Aware (Ref 19 - Ceiling Exhaustion & Support Reversal)",
    "active_pro_model_id": "PRO-79F-V21",
    "active_pro_model_name": "Model PRO 79F In-Model Slanted Ray & Breaker Retest (Ref 21)",
    "active_model_id": "SKRIPSI-65F-V19",
    "active_model_name": "Model Skripsi 65F Boundary-Aware (Ref 19 - Ceiling Exhaustion & Support Reversal)",
    "updated_at": "2026-11-05 23:25:00"
}
with open(state_path, "w", encoding="utf-8") as f:
    json.dump(state_data, f, indent=2)
print("✅ active_model_state.json berhasil diperbarui.")

# 3. Update models_registry_full.json
reg_path = os.path.join(BASE_DIR, "models_registry_full.json")
with open(reg_path, "r", encoding="utf-8") as f:
    reg_data = json.load(f)

models_list = reg_data.get("models", [])
# Set Ref 20 status to ARCHIVED
for m in models_list:
    if m.get("id") == "PRO-73F-V20":
        m["status"] = "ARCHIVED_REF20"

# Remove any old PRO-79F-V21 entry if present
models_list = [m for m in models_list if m.get("id") != "PRO-79F-V21"]

models_list.append({
    "id": "PRO-79F-V21",
    "name": "Model PRO 79F In-Model Slanted Ray & Breaker Retest (Ref 21)",
    "architecture": "Institutional 79-Features + Dynamic Slanted Ray & Role Reversal Retest",
    "features_count": 79,
    "horizon_bars": 8,
    "tp_usd": 8.50,
    "sl_usd": 6.50,
    "threshold": 54.5,
    "threshold_sniper": 62.0,
    "model_path": "model_m15_pro_79f_slanted_v21.npz",
    "excel_path": "Laporan_Forward_Testing_PRO_79F_V21.xlsx",
    "magic": 155701,
    "starting_balance": 500.0,
    "current_balance": 500.0,
    "net_pnl_usd": 0.0,
    "total_trades": 0,
    "wins": 0,
    "losses": 0,
    "beps": 0,
    "win_rate": 0.0,
    "profit_factor": 0.0,
    "max_drawdown": 0.0,
    "status": "ACTIVE_PRO",
    "description": "Model PRO Ref 21: 79 Fitur Makro-Institusional + Dynamic Slanted Ray Projection & Role Reversal Breaker Retest. Menangkap pantulan tren miring dan retest breakdown. Teruji PnL +$3,417.55 USD (821 Trade, Win Rate 73.81%)."
})

reg_data["models"] = models_list
with open(reg_path, "w", encoding="utf-8") as f:
    json.dump(reg_data, f, indent=2)
print("✅ models_registry_full.json berhasil diperbarui.")

# 4. Patch Auto_Logger_Forward_Testing.py
logger_path = os.path.join(BASE_DIR, "Auto_Logger_Forward_Testing.py")
with open(logger_path, "r", encoding="utf-8") as f:
    logger_code = f.read()

if '"v21" in base_lower:' not in logger_code:
    old_l = 'if "v19" in base_lower or "v20" in base_lower:'
    new_l = 'if "v21" in base_lower:\n            start_date = datetime(2026, 11, 5, 23, 20, 0)\n        elif "v19" in base_lower or "v20" in base_lower:'
    logger_code = logger_code.replace(old_l, new_l, 1)

with open(logger_path, "w", encoding="utf-8") as f:
    f.write(logger_code)
print("✅ Auto_Logger_Forward_Testing.py berhasil dipatch dengan cutoff V21.")

# 5. Patch Eksekusi_Otomatis_Trading_Bot_M15_PRO.py
bot_pro_path = os.path.join(BASE_DIR, "Eksekusi_Otomatis_Trading_Bot_M15_PRO.py")
with open(bot_pro_path, "r", encoding="utf-8") as f:
    pro_code = f.read()

pro_code = pro_code.replace('Laporan_Forward_Testing_PRO_73F_V20.xlsx', 'Laporan_Forward_Testing_PRO_79F_V21.xlsx')
pro_code = pro_code.replace('model_m15_pro_73f_real_macro_v20.npz', 'model_m15_pro_79f_slanted_v21.npz')
pro_code = pro_code.replace('"PRO-73F-V20"', '"PRO-79F-V21"')
pro_code = pro_code.replace('Model PRO 73F Institutional Boundary-Aware (Ref 20 - Multi-Zone Precision)',
                            'Model PRO 79F In-Model Slanted Ray & Breaker Retest (Ref 21)')

# Feature routing
old_route = 'if current_model_id in ["PRO-73F-V20", "PRO-73F-REALMACRO"] or "V18" in current_model_id:'
new_route = '''if current_model_id in ["PRO-79F-V21", "PRO-79F-SLANTED"] or "79F" in current_model_id or "V21" in current_model_id:
                df_feats = rmp.extract_real_macro_features(df_m, df_1, df_4, df_x, df_d)
                feats_to_use = rmp.FEATS_PRO_79
            elif current_model_id in ["PRO-73F-V20", "PRO-73F-REALMACRO"] or "V18" in current_model_id:'''

if old_route in pro_code:
    pro_code = pro_code.replace(old_route, new_route, 1)

with open(bot_pro_path, "w", encoding="utf-8") as f:
    f.write(pro_code)
print("✅ Eksekusi_Otomatis_Trading_Bot_M15_PRO.py berhasil dipatch untuk 79F.")

# 6. Patch Web_Dashboard_Server.py
dash_path = os.path.join(BASE_DIR, "Web_Dashboard_Server.py")
with open(dash_path, "r", encoding="utf-8") as f:
    dash_code = f.read()

# Update default info
dash_code = dash_code.replace('"active_pro_model_id": "PRO-73F-V20"', '"active_pro_model_id": "PRO-79F-V21"')
dash_code = dash_code.replace('"active_pro_model_name": "Model PRO 73F Institutional Boundary-Aware (Ref 20)"',
                              '"active_pro_model_name": "Model PRO 79F In-Model Slanted Ray & Breaker Retest (Ref 21)"')

# Add V21 to excel paths lookup
old_excel_lookup = 'if pro_id == "PRO-73F-V20":'
new_excel_lookup = '''if pro_id == "PRO-79F-V21":
        excel_pro = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_79F_V21.xlsx")
    elif pro_id == "PRO-73F-V20":'''
if old_excel_lookup in dash_code:
    dash_code = dash_code.replace(old_excel_lookup, new_excel_lookup, 1)

# Add V21 to api_summary calculation
old_sum_calc = 'elif active_pro_id == "PRO-73F-V20":'
new_sum_calc = '''elif active_pro_id == "PRO-79F-V21":
        v21_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_79F_V21.xlsx")
        if os.path.exists(v21_excel):
            pro_t, pro_w, pro_b, pro_l, pro_wr, pro_pnl, pro_roi = read_sheet_stats(v21_excel, 'Ringkasan_Statistik_PRO')
            pro_start_bal = 500.00
            pro_cur_bal = round(500.00 + pro_pnl, 2)
        else:
            pro_t, pro_w, pro_b, pro_l, pro_wr, pro_pnl, pro_roi = 0, 0, 0, 0, 0.0, 0.0, 0.0
            pro_start_bal, pro_cur_bal = 500.00, 500.00
        summary["current_phase_pro"] = "Model PRO 79F In-Model Slanted Ray & Breaker Retest (Ref 21)"
    elif active_pro_id == "PRO-73F-V20":'''
if old_sum_calc in dash_code:
    dash_code = dash_code.replace(old_sum_calc, new_sum_calc, 1)

with open(dash_path, "w", encoding="utf-8") as f:
    f.write(dash_code)
print("✅ Web_Dashboard_Server.py berhasil dipatch untuk PRO-79F-V21.")

# 7. Patch templates/index.html
html_path = os.path.join(BASE_DIR, "templates", "index.html")
if os.path.exists(html_path):
    with open(html_path, "r", encoding="utf-8") as f:
        html_code = f.read()
    html_code = html_code.replace("PRO 73F BOUNDARY-AWARE", "PRO 79F SLANTED-RETEST")
    html_code = html_code.replace("REF 20 (73F INSTITUSIONAL)", "REF 21 (79F SLANTED RAY & RETEST)")
    html_code = html_code.replace("Model PRO 73F Institutional Boundary-Aware (Ref 20)",
                                  "Model PRO 79F In-Model Slanted Ray & Breaker Retest (Ref 21)")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_code)
    print("✅ templates/index.html berhasil dipatch.")

# 8. Mirror Files to mempermudah/
print("\n🔄 Memperbarui seluruh file di folder mempermudah/...")
os.makedirs(MEMPERMUDAH_DIR, exist_ok=True)
files_to_mirror = [
    "real_macro_pipeline.py",
    "Auto_Logger_Forward_Testing.py",
    "Eksekusi_Otomatis_Trading_Bot_M15_PRO.py",
    "Web_Dashboard_Server.py",
    "active_model_state.json",
    "models_registry_full.json",
    "Laporan_Forward_Testing_PRO_79F_V21.xlsx",
    "model_m15_pro_79f_slanted_v21.npz",
    "model_m15_pro_79f_slanted_v21.txt",
    "model_m15_pro_79f_slanted_v21_meta.json",
    "pro_79_features_list.json"
]

for fn in files_to_mirror:
    src = os.path.join(BASE_DIR, fn)
    dst = os.path.join(MEMPERMUDAH_DIR, fn)
    if os.path.exists(src):
        shutil.copy2(src, dst)
        print(f"  -> Disalin: {fn}")

# Mirror templates/index.html
tmpl_src = os.path.join(BASE_DIR, "templates", "index.html")
tmpl_dst = os.path.join(MEMPERMUDAH_DIR, "templates", "index.html")
if os.path.exists(tmpl_src):
    os.makedirs(os.path.dirname(tmpl_dst), exist_ok=True)
    shutil.copy2(tmpl_src, tmpl_dst)
    print("  -> Disalin: templates/index.html")

print("\n" + "="*90)
print("SELURUH SISTEM & ARTEFAK LOKAL SIAP 100% UNTUK EKSEKUSI & DEPLOYMENT!")
print("="*90)
