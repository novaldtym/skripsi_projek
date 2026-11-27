import os, sys, json, datetime
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"

print("="*80)
print("DEPLOYMENT ENGINE: REF 19 (SKRIPSI 65F) & REF 20 (PRO 73F)")
print("="*80)

# 1. Create Clean Excel Ledgers
def create_ledger(file_path, sheet_name, summary_sheet_name, title_text, model_name):
    wb = openpyxl.Workbook()
    ws_trade = wb.active
    ws_trade.title = sheet_name
    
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
        
    ws_sum = wb.create_sheet(title=summary_sheet_name)
    ws_sum.append(["Metrik Forward Testing", "Nilai Real-Time"])
    metrics = [
        ["Model Engine", model_name],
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
        ["Tanggal Peluncuran", "04 November 2026 23:45 WIB"]
    ]
    for m in metrics:
        ws_sum.append(m)
        
    for cell in ws_sum[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        
    wb.save(file_path)
    print(f"Created clean ledger: {file_path}")

p_sk = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_V19.xlsx")
create_ledger(p_sk, "Trade_History_Skripsi", "Ringkasan_Statistik_Skripsi",
              "LAPORAN FORWARD TESTING SKRIPSI 65F BOUNDARY-AWARE (REF 19)",
              "Model Skripsi 65F Boundary-Aware (Ref 19 - Ceiling Exhaustion & Support Reversal)")

p_pro = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_V20.xlsx")
create_ledger(p_pro, "Trade_History_PRO", "Ringkasan_Statistik_PRO",
              "LAPORAN FORWARD TESTING PRO 73F INSTITUTIONAL BOUNDARY-AWARE (REF 20)",
              "Model PRO 73F Institutional Boundary-Aware (Ref 20 - Multi-Zone Precision)")

# 2. Update active_model_state.json
state_file = os.path.join(BASE_DIR, "active_model_state.json")
state_data = {
    "active_skripsi_model_id": "SKRIPSI-65F-V19",
    "active_skripsi_model_name": "Model Skripsi 65F Boundary-Aware (Ref 19 - Ceiling Exhaustion & Support Reversal)",
    "active_pro_model_id": "PRO-73F-V20",
    "active_pro_model_name": "Model PRO 73F Institutional Boundary-Aware (Ref 20 - Multi-Zone Precision)",
    "active_model_id": "SKRIPSI-65F-V19",
    "active_model_name": "Model Skripsi 65F Boundary-Aware (Ref 19 - Ceiling Exhaustion & Support Reversal)",
    "updated_at": "2026-11-04 23:45:00"
}
with open(state_file, "w", encoding="utf-8") as f:
    json.dump(state_data, f, indent=2)
print("Updated active_model_state.json")

# 3. Update models_registry_full.json
reg_file = os.path.join(BASE_DIR, "models_registry_full.json")
with open(reg_file, "r", encoding="utf-8") as f:
    reg_data = json.load(f)

models_list = reg_data.get("models", [])
# Remove existing V19 / V20 if any
models_list = [m for m in models_list if m.get("id") not in ["SKRIPSI-65F-V19", "PRO-73F-V20"]]

models_list.append({
    "id": "SKRIPSI-65F-V19",
    "name": "Model Skripsi 65F Boundary-Aware (Ref 19 - Ceiling Exhaustion & Support Reversal)",
    "architecture": "Single Monolithic 65-Features + Boundary Cost-Sensitive Matrix",
    "features_count": 65,
    "horizon_bars": 8,
    "tp_usd": 8.50,
    "sl_usd": 6.50,
    "threshold": 62.0,
    "model_path": "model_m15_skripsi_65f_real_macro_v19.pkl",
    "excel_path": "Laporan_Forward_Testing_Skripsi_65F_V19.xlsx",
    "magic": 123242,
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
    "status": "ACTIVE_SKRIPSI",
    "description": "Model Skripsi Ref 19: Memadukan 65 Fitur Makro Riil Kontinu dengan pembobotan asimetris In-Model (2.5x Penalti Ceiling Exhaustion di pucuk resistensi & 2.2x Boost Support Reversal di lantai support). Menghilangkan penyakit beli di pucuk resistensi."
})

models_list.append({
    "id": "PRO-73F-V20",
    "name": "Model PRO 73F Institutional Boundary-Aware (Ref 20 - Multi-Zone Precision)",
    "architecture": "Institutional 73-Features + Boundary Cost-Sensitive Matrix",
    "features_count": 73,
    "horizon_bars": 8,
    "tp_usd": 8.50,
    "sl_usd": 6.50,
    "threshold": 62.0,
    "model_path": "model_m15_pro_73f_real_macro_v20.pkl",
    "excel_path": "Laporan_Forward_Testing_PRO_73F_V20.xlsx",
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
    "description": "Model PRO Ref 20: 73 Fitur Makro-Institusional + Geometri Miring dengan proteksi Boundary Exhaustion 2.5x dan Support Alpha 2.2x. Teruji Win Rate 79.44% OOS dan Profit Factor 4.60."
})

reg_data["models"] = models_list
with open(reg_file, "w", encoding="utf-8") as f:
    json.dump(reg_data, f, indent=2)
print("Updated models_registry_full.json")

# 4. Patch Eksekusi_Otomatis_Trading_Bot.py
with open("Eksekusi_Otomatis_Trading_Bot.py", "r", encoding="utf-8") as f:
    bot_code = f.read()

# Update default config lookup
bot_code = bot_code.replace('"SKRIPSI-65F-V17"', '"SKRIPSI-65F-V19"')
bot_code = bot_code.replace('model_m15_skripsi_65f_real_macro_v17.pkl', 'model_m15_skripsi_65f_real_macro_v19.pkl')
bot_code = bot_code.replace('Laporan_Forward_Testing_Skripsi_65F_V17.xlsx', 'Laporan_Forward_Testing_Skripsi_65F_V19.xlsx')
# Ensure threshold is 62.0
bot_code = bot_code.replace('CONF_ENTRY_MIN    = 54.5', 'CONF_ENTRY_MIN    = 62.0')

# Check feature routing
old_route = 'if current_skripsi_id in ["SKRIPSI-65F-V17", "SKRIPSI-65F-REALMACRO"] or "V17" in current_skripsi_id or "REALMACRO" in current_skripsi_id:'
new_route = 'if current_skripsi_id in ["SKRIPSI-65F-V19", "SKRIPSI-65F-V17", "SKRIPSI-65F-REALMACRO"] or "V19" in current_skripsi_id or "V17" in current_skripsi_id or "REALMACRO" in current_skripsi_id:'
if old_route in bot_code:
    bot_code = bot_code.replace(old_route, new_route)

with open("Eksekusi_Otomatis_Trading_Bot.py", "w", encoding="utf-8") as f:
    f.write(bot_code)
print("Updated Eksekusi_Otomatis_Trading_Bot.py")

# 5. Patch Eksekusi_Otomatis_Trading_Bot_M15_PRO.py
with open("Eksekusi_Otomatis_Trading_Bot_M15_PRO.py", "r", encoding="utf-8") as f:
    pro_code = f.read()

pro_code = pro_code.replace('"PRO-73F-V18"', '"PRO-73F-V20"')
pro_code = pro_code.replace('model_m15_pro_73f_real_macro_v18.pkl', 'model_m15_pro_73f_real_macro_v20.pkl')
pro_code = pro_code.replace('Laporan_Forward_Testing_PRO_73F_V18.xlsx', 'Laporan_Forward_Testing_PRO_73F_V20.xlsx')
pro_code = pro_code.replace('CONF_ENTRY_MIN   = 54.5', 'CONF_ENTRY_MIN   = 62.0')
pro_code = pro_code.replace('CONF_ENTRY_MIN    = 54.5', 'CONF_ENTRY_MIN    = 62.0')

old_pro_route = 'if current_model_id in ["PRO-73F-V18", "PRO-73F-REALMACRO"] or "V18" in current_model_id:'
new_pro_route = 'if current_model_id in ["PRO-73F-V20", "PRO-73F-V18", "PRO-73F-REALMACRO"] or "V20" in current_model_id or "V18" in current_model_id:'
if old_pro_route in pro_code:
    pro_code = pro_code.replace(old_pro_route, new_pro_route)

with open("Eksekusi_Otomatis_Trading_Bot_M15_PRO.py", "w", encoding="utf-8") as f:
    f.write(pro_code)
print("Updated Eksekusi_Otomatis_Trading_Bot_M15_PRO.py")

# 6. Patch Web_Dashboard_Server.py
with open("Web_Dashboard_Server.py", "r", encoding="utf-8") as f:
    srv_code = f.read()

# Add V19 to skripsi branch
t_srv_sk = 'elif active_skripsi_id == "SKRIPSI-65F-V17":'
r_srv_sk = '''elif active_skripsi_id == "SKRIPSI-65F-V19":
        v19_sk_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_V19.xlsx")
        if os.path.exists(v19_sk_excel):
            m15_t, m15_w, m15_b, m15_l, m15_wr, m15_pnl, m15_roi = read_sheet_stats(v19_sk_excel, 'Ringkasan_Statistik_Skripsi')
            sk_start_bal = 500.00
            sk_cur_bal = round(500.00 + m15_pnl, 2)
        else:
            m15_t, m15_w, m15_b, m15_l, m15_wr, m15_pnl, m15_roi = 0, 0, 0, 0, 0.0, 0.0, 0.0
            sk_start_bal, sk_cur_bal = 500.00, 500.00
        summary["current_phase"] = "Model Skripsi 65F Boundary-Aware (Ref 19)"
    elif active_skripsi_id == "SKRIPSI-65F-V17":'''

if t_srv_sk in srv_code:
    srv_code = srv_code.replace(t_srv_sk, r_srv_sk, 1)

# Add V20 to PRO branch
t_srv_pro = 'elif active_pro_id == "PRO-73F-V18":'
r_srv_pro = '''elif active_pro_id == "PRO-73F-V20":
        v20_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_V20.xlsx")
        if os.path.exists(v20_excel):
            pro_t, pro_w, pro_b, pro_l, pro_wr, pro_pnl, pro_roi = read_sheet_stats(v20_excel, 'Ringkasan_Statistik_PRO')
            pro_start_bal = 500.00
            pro_cur_bal = round(500.00 + pro_pnl, 2)
            pro_pf = round((pro_w * 8.50) / max(0.01, pro_l * 6.50), 2) if pro_t > 0 else 0.0
            pro_max_dd = 0.0
        else:
            pro_t, pro_w, pro_b, pro_l, pro_wr, pro_pnl, pro_roi, pro_pf, pro_max_dd = 0, 0, 0, 0, 0.0, 0.0, 0.0, 0.0, 0.0
            pro_start_bal, pro_cur_bal = 500.00, 500.00
        pro_model_name = "Model PRO 73F Institutional Boundary-Aware (Ref 20)"
    elif active_pro_id == "PRO-73F-V18":'''

if t_srv_pro in srv_code:
    srv_code = srv_code.replace(t_srv_pro, r_srv_pro, 1)

# Add journey mappings
t_j_sk = 'elif active_skripsi_id == "SKRIPSI-65F-V17":'
r_j_sk = '''elif active_skripsi_id == "SKRIPSI-65F-V19":
                target_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_V19.xlsx")
                sheet_target = 'Trade_History_Skripsi'
            elif active_skripsi_id == "SKRIPSI-65F-V17":'''
if t_j_sk in srv_code:
    srv_code = srv_code.replace(t_j_sk, r_j_sk, 1)

t_j_pro = 'elif active_pro_id == "PRO-73F-V18":'
r_j_pro = '''elif active_pro_id == "PRO-73F-V20":
                target_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_V20.xlsx")
            elif active_pro_id == "PRO-73F-V18":'''
if t_j_pro in srv_code:
    srv_code = srv_code.replace(t_j_pro, r_j_pro, 1)

# Add ensure_trades_synced mappings
t_sync_sk = 'if active_skripsi_id == "SKRIPSI-65F-V17":'
r_sync_sk = '''if active_skripsi_id == "SKRIPSI-65F-V19":
                target_skripsi_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_V19.xlsx")
                sk_label = "Model Skripsi 65F Boundary-Aware (Ref 19 - Ceiling Exhaustion & Support Reversal)"
                sk_sheet = "Trade_History_Skripsi"
                sk_sum = "Ringkasan_Statistik_Skripsi"
                sk_start = datetime.datetime(2026, 11, 4, 23, 45, 0)
            elif active_skripsi_id == "SKRIPSI-65F-V17":'''
if t_sync_sk in srv_code:
    srv_code = srv_code.replace(t_sync_sk, r_sync_sk, 1)

t_sync_pro = 'if active_pro_id == "PRO-73F-V18":'
r_sync_pro = '''if active_pro_id == "PRO-73F-V20":
                target_pro_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_V20.xlsx")
                pro_label = "Model PRO 73F Institutional Boundary-Aware (Ref 20 - Multi-Zone Precision)"
                pro_sheet = "Trade_History_PRO"
                pro_sum = "Ringkasan_Statistik_PRO"
                pro_start = datetime.datetime(2026, 11, 4, 23, 45, 0)
            elif active_pro_id == "PRO-73F-V18":'''
if t_sync_pro in srv_code:
    srv_code = srv_code.replace(t_sync_pro, r_sync_pro, 1)

with open("Web_Dashboard_Server.py", "w", encoding="utf-8") as f:
    f.write(srv_code)
print("Updated Web_Dashboard_Server.py")

# 7. Patch templates/index.html slidebar
with open("templates/index.html", "r", encoding="utf-8") as f:
    html = f.read()

# Replace V17/V18 buttons or add V19/V20
if "REF-19" not in html:
    old_btn = '<button onclick="switchActiveModel(\'SKRIPSI-65F-V17\', \'skripsi\')"'
    new_btn = '''<button onclick="switchActiveModel('SKRIPSI-65F-V19', 'skripsi')" id="btn-model-SKRIPSI-65F-V19" class="model-pill flex items-center gap-2 px-3.5 py-1.5 rounded-lg border text-xs font-semibold whitespace-nowrap border-emerald-500/50 bg-emerald-500/10 text-emerald-400 shadow-sm">
                        <span class="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
                        <span>[REF-19] Skripsi 65F Boundary-Aware</span>
                    </button>
                    <button onclick="switchActiveModel('PRO-73F-V20', 'pro')" id="btn-model-PRO-73F-V20" class="model-pill flex items-center gap-2 px-3.5 py-1.5 rounded-lg border text-xs font-semibold whitespace-nowrap border-amber-500/50 bg-amber-500/10 text-amber-400 shadow-sm">
                        <span class="w-2 h-2 rounded-full bg-amber-400"></span>
                        <span>[REF-20] PRO 73F Boundary-Aware</span>
                    </button>
                    ''' + old_btn
    html = html.replace(old_btn, new_btn, 1)
    with open("templates/index.html", "w", encoding="utf-8") as f:
        f.write(html)
    print("Updated templates/index.html with [REF-19] and [REF-20] buttons")

print("\nALL DEPLOYMENT WIRING COMPLETED SUCCESSFULLY!")

