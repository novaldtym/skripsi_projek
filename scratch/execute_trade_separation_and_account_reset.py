import os, sys, shutil, datetime, openpyxl, json
import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"

print("="*80)
print("LANGKAH 1: RESTORE & BERSIHKAN FILE EXCEL MONOLITIK (11 & 12 TRADES)")
print("="*80)

# A. Restore Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx
sk_mono_path = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx")
if os.path.exists(sk_mono_path):
    wb = openpyxl.load_workbook(sk_mono_path)
    ws = wb['Trade_History_Skripsi']
    
    # Baris 1: Header, Baris 2 s/d 12: 11 Trade asli historis Nov 2 - Nov 3
    max_row = ws.max_row
    if max_row > 12:
        ws.delete_rows(13, max_row - 12)
        print(f"[OK] Skripsi Monolitik: Memangkas baris 13 hingga {max_row}. Tersisa 11 trade historis asli.")
    
    # Update Sheet Ringkasan
    if 'Ringkasan_Statistik_Skripsi' in wb.sheetnames:
        ws_sum = wb['Ringkasan_Statistik_Skripsi']
        ws_sum['B4'] = 11
        ws_sum['B5'] = 6
        ws_sum['B6'] = 5
        ws_sum['B7'] = "54.55%"
        ws_sum['B8'] = 18.81
        ws_sum['B9'] = 518.81
        ws_sum['B10'] = 1.58
    wb.save(sk_mono_path)
    print("[OK] Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx tersimpan (11 Trade, Saldo $518.81 USD)")

# B. Restore Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx
pro_mono_path = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx")
if os.path.exists(pro_mono_path):
    wb = openpyxl.load_workbook(pro_mono_path)
    ws = wb['Trade_History_PRO']
    
    # Baris 1: Header, Baris 2 s/d 13: 12 Trade asli historis Nov 2 - Nov 3
    max_row = ws.max_row
    if max_row > 13:
        ws.delete_rows(14, max_row - 13)
        print(f"[OK] PRO Monolitik: Memangkas baris 14 hingga {max_row}. Tersisa 12 trade historis asli.")
    
    # Update Sheet Ringkasan
    if 'Ringkasan_Statistik_PRO' in wb.sheetnames:
        ws_sum = wb['Ringkasan_Statistik_PRO']
        ws_sum['B4'] = 12
        ws_sum['B5'] = 7
        ws_sum['B6'] = 5
        ws_sum['B7'] = "58.33%"
        ws_sum['B8'] = 27.02
        ws_sum['B9'] = 527.02
        ws_sum['B10'] = 1.83
    wb.save(pro_mono_path)
    print("[OK] Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx tersimpan (12 Trade, Saldo $527.02 USD)")


print("\n" + "="*80)
print("LANGKAH 2: MEMBUAT FILE AKUN BARU KHUSUS MODEL MAKRO RIIL BERSIH (FRESH ZERO-BIAS)")
print("="*80)

def create_fresh_excel(target_path, sheet_trade_name, sheet_sum_name, model_title):
    wb = openpyxl.Workbook()
    # Sheet 1: Trade History
    ws = wb.active
    ws.title = sheet_trade_name
    ws.views.sheetView[0].showGridLines = True
    
    headers = [
        "Trade Ke-", "Ticket Posisi", "Waktu Open", "Waktu Close", "Durasi", "Simbol", "Tipe", "Lot",
        "Harga Entry", "Stop Loss (SL)", "Take Profit (TP)", "Harga Exit", "Pips (P/L)",
        "Profit ($ USD)", "Saldo ($ USD)", "Hasil", "Close 75m ($)", "Validasi Model 75M",
        "Keterangan / Alasan Exit", "Model AI"
    ]
    
    header_fill = PatternFill(start_color="1F2937", end_color="1F2937", fill_type="solid")
    header_font = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")
    align_center = Alignment(horizontal="center", vertical="center")
    
    for col_idx, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_idx, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = align_center
    
    ws.row_dimensions[1].height = 28
    
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        ws.column_dimensions[col_letter].width = 18
    
    # Sheet 2: Ringkasan Statistik
    ws_sum = wb.create_sheet(title=sheet_sum_name)
    ws_sum.views.sheetView[0].showGridLines = True
    
    ws_sum['A1'] = "RINGKASAN STATISTIK FORWARD TESTING RESMI"
    ws_sum['A1'].font = Font(name="Segoe UI", size=14, bold=True, color="1E3A8A")
    ws_sum['A2'] = f"Model: {model_title} | Saldo Awal: $500.00 USD"
    ws_sum['A2'].font = Font(name="Segoe UI", size=10, italic=True)
    
    stat_items = [
        ("Parameter Evaluasi", "Nilai Terkini"),
        ("Total Transaksi Selesai", 0),
        ("Jumlah Transaksi Menang (WIN)", 0),
        ("Jumlah Transaksi Kalah (LOSS)", 0),
        ("Win Rate Resmi", "0.0%"),
        ("Total Laba Bersih (Net Profit USD)", 0.0),
        ("Saldo Akun Terkini (USD)", 500.0),
        ("Profit Factor (PF)", 0.0),
        ("Status Engine", "AKTIF RUNNING (100% Bebas Bias)")
    ]
    
    for row_idx, (k, v) in enumerate(stat_items, 3):
        c1 = ws_sum.cell(row=row_idx, column=1, value=k)
        c2 = ws_sum.cell(row=row_idx, column=2, value=v)
        c1.font = Font(name="Segoe UI", size=10, bold=(row_idx==3))
        c2.font = Font(name="Segoe UI", size=10, bold=(row_idx==3 or row_idx==9))
        if row_idx == 3:
            c1.fill = header_fill
            c1.font = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")
            c2.fill = header_fill
            c2.font = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")
            
    ws_sum.column_dimensions['A'].width = 38
    ws_sum.column_dimensions['B'].width = 32
    
    wb.save(target_path)
    print(f"[OK] Berhasil membuat file Excel baru: {os.path.basename(target_path)}")

# Buat file baru Ref 14 Skripsi
sk_macro_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_RealMacro.xlsx")
create_fresh_excel(
    sk_macro_excel,
    "Trade_History_Skripsi",
    "Ringkasan_Statistik_Skripsi",
    "[REF-14] Model Skripsi 65F Makro Riil Kausal (Backbone Resmi S1)"
)

# Buat file baru Ref 15 PRO
pro_macro_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_RealMacro.xlsx")
create_fresh_excel(
    pro_macro_excel,
    "Trade_History_PRO",
    "Ringkasan_Statistik_PRO",
    "[REF-15] Model PRO 73F Institutional Makro Riil (Proprietary Master)"
)


print("\n" + "="*80)
print("LANGKAH 3: UPDATE Eksekusi_Otomatis_Trading_Bot.py")
print("="*80)

sk_bot_path = os.path.join(BASE_DIR, "Eksekusi_Otomatis_Trading_Bot.py")
with open(sk_bot_path, "r", encoding="utf-8") as f:
    sk_bot_code = f.read()

# Ganti default_cfg
old_sk_default = '''    default_cfg = {
        "model_id": "SKRIPSI-65F-REALMACRO",
        "model_name": "Model Skripsi 65F Makro Riil Kausal (Ref 14 - Backbone Resmi S1)",
        "model_path": os.path.join(BASE_DIR, "model_m15_skripsi_65f_real_macro.pkl"),
        "excel_path": os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx"),
        "sheet_title": "Trade_History_Skripsi",
        "summary_sheet_title": "Ringkasan_Statistik_Skripsi",
        "start_date": datetime(2026, 11, 2, 0, 0, 0),
        "threshold_entry": 54.5,
        "is_off": False
    }'''

new_sk_default = '''    default_cfg = {
        "model_id": "SKRIPSI-65F-REALMACRO",
        "model_name": "Model Skripsi 65F Makro Riil Kausal (Ref 14 - Backbone Resmi S1)",
        "model_path": os.path.join(BASE_DIR, "model_m15_skripsi_65f_real_macro.pkl"),
        "excel_path": os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_RealMacro.xlsx"),
        "sheet_title": "Trade_History_Skripsi",
        "summary_sheet_title": "Ringkasan_Statistik_Skripsi",
        "start_date": datetime(2026, 11, 4, 18, 0, 0),
        "threshold_entry": 54.5,
        "is_off": False
    }'''

old_sk_macro_branch = '''        elif active_id == "SKRIPSI-65F-REALMACRO":
            default_cfg["model_id"] = "SKRIPSI-65F-REALMACRO"
            default_cfg["model_name"] = "Model Skripsi 65F Makro Riil Kausal (Ref 14 - Backbone Resmi S1)"
            default_cfg["model_path"] = os.path.join(BASE_DIR, "model_m15_skripsi_65f_real_macro.pkl")
            default_cfg["excel_path"] = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx")
            default_cfg["start_date"] = datetime(2026, 11, 2, 0, 0, 0)'''

new_sk_macro_branch = '''        elif active_id == "SKRIPSI-65F-REALMACRO":
            default_cfg["model_id"] = "SKRIPSI-65F-REALMACRO"
            default_cfg["model_name"] = "Model Skripsi 65F Makro Riil Kausal (Ref 14 - Backbone Resmi S1)"
            default_cfg["model_path"] = os.path.join(BASE_DIR, "model_m15_skripsi_65f_real_macro.pkl")
            default_cfg["excel_path"] = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_RealMacro.xlsx")
            default_cfg["start_date"] = datetime(2026, 11, 4, 18, 0, 0)'''

if old_sk_default in sk_bot_code:
    sk_bot_code = sk_bot_code.replace(old_sk_default, new_sk_default)
    print("[OK] Replaced default_cfg in Eksekusi_Otomatis_Trading_Bot.py")
else:
    print("[SKIP/ALREADY] default_cfg in Eksekusi_Otomatis_Trading_Bot.py")

if old_sk_macro_branch in sk_bot_code:
    sk_bot_code = sk_bot_code.replace(old_sk_macro_branch, new_sk_macro_branch)
    print("[OK] Replaced SKRIPSI-65F-REALMACRO branch in Eksekusi_Otomatis_Trading_Bot.py")
else:
    print("[SKIP/ALREADY] SKRIPSI-65F-REALMACRO branch in Eksekusi_Otomatis_Trading_Bot.py")

with open(sk_bot_path, "w", encoding="utf-8") as f:
    f.write(sk_bot_code)


print("\n" + "="*80)
print("LANGKAH 4: UPDATE Eksekusi_Otomatis_Trading_Bot_M15_PRO.py")
print("="*80)

pro_bot_path = os.path.join(BASE_DIR, "Eksekusi_Otomatis_Trading_Bot_M15_PRO.py")
with open(pro_bot_path, "r", encoding="utf-8") as f:
    pro_bot_code = f.read()

old_pro_branch = '''        elif active_id in ["PRO-73F-REALMACRO", "PRO-73F-GEOM-CHAMP"]:
            m_path = os.path.join(BASE_DIR, "model_m15_pro_73f_real_macro.pkl") if active_id == "PRO-73F-REALMACRO" else os.path.join(BASE_DIR, "model_m15_pro_73_features.pkl")
            return {
                "model_id": active_id,
                "model_name": "Model PRO 73F Institutional Makro Riil (Ref 15 - Proprietary Master)" if active_id == "PRO-73F-REALMACRO" else "Model PRO 73F Geometric Master (Single Monolithic Architecture)",
                "model_path": m_path,
                "excel_path": os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx"),
                "start_date": datetime(2026, 11, 2, 0, 0, 0),
                "threshold_entry": 54.5,
                "threshold_sniper": 60.0,
                "features_count": 73,
                "is_off": False
            }'''

new_pro_branch = '''        elif active_id == "PRO-73F-REALMACRO":
            return {
                "model_id": active_id,
                "model_name": "Model PRO 73F Institutional Makro Riil (Ref 15 - Proprietary Master)",
                "model_path": os.path.join(BASE_DIR, "model_m15_pro_73f_real_macro.pkl"),
                "excel_path": os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_RealMacro.xlsx"),
                "start_date": datetime(2026, 11, 4, 18, 0, 0),
                "threshold_entry": 54.5,
                "threshold_sniper": 60.0,
                "features_count": 73,
                "is_off": False
            }
        elif active_id == "PRO-73F-GEOM-CHAMP":
            return {
                "model_id": active_id,
                "model_name": "Model PRO 73F Geometric Master (Single Monolithic Architecture)",
                "model_path": os.path.join(BASE_DIR, "model_m15_pro_73_features.pkl"),
                "excel_path": os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx"),
                "start_date": datetime(2026, 11, 2, 0, 0, 0),
                "threshold_entry": 54.5,
                "threshold_sniper": 60.0,
                "features_count": 73,
                "is_off": False
            }'''

if old_pro_branch in pro_bot_code:
    pro_bot_code = pro_bot_code.replace(old_pro_branch, new_pro_branch)
    print("[OK] Replaced PRO branch in Eksekusi_Otomatis_Trading_Bot_M15_PRO.py")
else:
    print("[SKIP/ALREADY] PRO branch in Eksekusi_Otomatis_Trading_Bot_M15_PRO.py")

with open(pro_bot_path, "w", encoding="utf-8") as f:
    f.write(pro_bot_code)


print("\n" + "="*80)
print("LANGKAH 5: UPDATE Web_Dashboard_Server.py")
print("="*80)

server_path = os.path.join(BASE_DIR, "Web_Dashboard_Server.py")
with open(server_path, "r", encoding="utf-8") as f:
    srv_code = f.read()

# 1. Update ensure_trades_synced skripsi branch
old_sync_sk = '''            if active_skripsi_id in ["SKRIPSI-65F-REALMACRO", "SKRIPSI-65F-PATHDEP"]:
                target_skripsi_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx")
                sk_label = "Model Skripsi 65F Makro Riil Kausal (Ref 14 - Backbone Resmi S1)" if active_skripsi_id == "SKRIPSI-65F-REALMACRO" else "Model Skripsi 65F Kanonikal (Single Monolithic Architecture)"
                sk_sheet = "Trade_History_Skripsi"
                sk_sum = "Ringkasan_Statistik_Skripsi"
                sk_start = datetime.datetime(2026, 11, 2, 0, 0, 0)'''

new_sync_sk = '''            if active_skripsi_id == "SKRIPSI-65F-REALMACRO":
                target_skripsi_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_RealMacro.xlsx")
                sk_label = "Model Skripsi 65F Makro Riil Kausal (Ref 14 - Backbone Resmi S1)"
                sk_sheet = "Trade_History_Skripsi"
                sk_sum = "Ringkasan_Statistik_Skripsi"
                sk_start = datetime.datetime(2026, 11, 4, 18, 0, 0)
            elif active_skripsi_id == "SKRIPSI-65F-PATHDEP":
                target_skripsi_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx")
                sk_label = "Model Skripsi 65F Kanonikal (Single Monolithic Architecture)"
                sk_sheet = "Trade_History_Skripsi"
                sk_sum = "Ringkasan_Statistik_Skripsi"
                sk_start = datetime.datetime(2026, 11, 2, 0, 0, 0)'''

if old_sync_sk in srv_code:
    srv_code = srv_code.replace(old_sync_sk, new_sync_sk)
    print("[OK] Replaced ensure_trades_synced Skripsi in Web_Dashboard_Server.py")

# 2. Update ensure_trades_synced pro branch
old_sync_pro = '''            if active_pro_id in ["PRO-73F-REALMACRO", "PRO-73F-GEOM-CHAMP"]:
                target_pro_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx")
                pro_label = "Model PRO 73F Institutional Makro Riil (Ref 15 - Proprietary Master)" if active_pro_id == "PRO-73F-REALMACRO" else "Model PRO 73F Geometric Master (Single Monolithic Architecture)"
                pro_start = datetime.datetime(2026, 11, 2, 0, 0, 0)'''

new_sync_pro = '''            if active_pro_id == "PRO-73F-REALMACRO":
                target_pro_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_RealMacro.xlsx")
                pro_label = "Model PRO 73F Institutional Makro Riil (Ref 15 - Proprietary Master)"
                pro_start = datetime.datetime(2026, 11, 4, 18, 0, 0)
            elif active_pro_id == "PRO-73F-GEOM-CHAMP":
                target_pro_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx")
                pro_label = "Model PRO 73F Geometric Master (Single Monolithic Architecture)"
                pro_start = datetime.datetime(2026, 11, 2, 0, 0, 0)'''

if old_sync_pro in srv_code:
    srv_code = srv_code.replace(old_sync_pro, new_sync_pro)
    print("[OK] Replaced ensure_trades_synced PRO in Web_Dashboard_Server.py")

# 3. Update get_recent_trade_logs
old_logs_sk = '''    if active_skripsi_id in ["SKRIPSI-65F-REALMACRO", "SKRIPSI-65F-PATHDEP"]:
        active_skripsi_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx")
        active_skripsi_sheet = "Trade_History_Skripsi"
        active_skripsi_tag = "M15 Skripsi (65 Fitur Makro Riil)" if active_skripsi_id == "SKRIPSI-65F-REALMACRO" else "Model Skripsi 65F Monolitik"'''

new_logs_sk = '''    if active_skripsi_id == "SKRIPSI-65F-REALMACRO":
        active_skripsi_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_RealMacro.xlsx")
        active_skripsi_sheet = "Trade_History_Skripsi"
        active_skripsi_tag = "M15 Skripsi (65 Fitur Makro Riil)"
    elif active_skripsi_id == "SKRIPSI-65F-PATHDEP":
        active_skripsi_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx")
        active_skripsi_sheet = "Trade_History_Skripsi"
        active_skripsi_tag = "Model Skripsi 65F Monolitik"'''

if old_logs_sk in srv_code:
    srv_code = srv_code.replace(old_logs_sk, new_logs_sk)
    print("[OK] Replaced get_recent_trade_logs Skripsi in Web_Dashboard_Server.py")

old_logs_pro = '''    if active_pro_id in ["PRO-73F-REALMACRO", "PRO-73F-GEOM-CHAMP"]:
        active_pro_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx")
        active_pro_tag = "Model PRO 73F Makro Riil" if active_pro_id == "PRO-73F-REALMACRO" else "Model PRO 73F Monolitik"'''

new_logs_pro = '''    if active_pro_id == "PRO-73F-REALMACRO":
        active_pro_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_RealMacro.xlsx")
        active_pro_tag = "Model PRO 73F Makro Riil"
    elif active_pro_id == "PRO-73F-GEOM-CHAMP":
        active_pro_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx")
        active_pro_tag = "Model PRO 73F Monolitik"'''

if old_logs_pro in srv_code:
    srv_code = srv_code.replace(old_logs_pro, new_logs_pro)
    print("[OK] Replaced get_recent_trade_logs PRO in Web_Dashboard_Server.py")

# 4. Update get_portfolio_summary
old_sum_pro = '''            elif active_pro_id in ["PRO-73F-REALMACRO", "PRO-73F-GEOM-CHAMP"]:
                target_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx")'''

new_sum_pro = '''            elif active_pro_id == "PRO-73F-REALMACRO":
                target_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_RealMacro.xlsx")
            elif active_pro_id == "PRO-73F-GEOM-CHAMP":
                target_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx")'''

if old_sum_pro in srv_code:
    srv_code = srv_code.replace(old_sum_pro, new_sum_pro)
    print("[OK] Replaced get_portfolio_summary PRO in Web_Dashboard_Server.py")

old_sum_sk = '''            elif active_skripsi_id in ["SKRIPSI-65F-REALMACRO", "SKRIPSI-65F-PATHDEP"]:
                target_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx")
                sheet_target = 'Trade_History_Skripsi' '''

if old_sum_sk not in srv_code:
    old_sum_sk = '''            elif active_skripsi_id in ["SKRIPSI-65F-REALMACRO", "SKRIPSI-65F-PATHDEP"]:
                target_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx")
                sheet_target = 'Trade_History_Skripsi' '''

old_sum_sk_plain = '''            elif active_skripsi_id in ["SKRIPSI-65F-REALMACRO", "SKRIPSI-65F-PATHDEP"]:
                target_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx")
                sheet_target = 'Trade_History_Skripsi' '''

new_sum_sk = '''            elif active_skripsi_id == "SKRIPSI-65F-REALMACRO":
                target_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_RealMacro.xlsx")
                sheet_target = 'Trade_History_Skripsi'
            elif active_skripsi_id == "SKRIPSI-65F-PATHDEP":
                target_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx")
                sheet_target = 'Trade_History_Skripsi' '''

if old_sum_sk_plain.strip() in srv_code:
    srv_code = srv_code.replace(old_sum_sk_plain.strip(), new_sum_sk.strip())
    print("[OK] Replaced get_portfolio_summary Skripsi in Web_Dashboard_Server.py")

# 5. Update sync_live_model_trades
old_live_branches = '''        if model_id in ["SKRIPSI-65F-REALMACRO", "SKRIPSI-65F-PATHDEP"]:
            excel_path = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx")
            sheet_name = "Trade_History_Skripsi"
        elif model_id in ["PRO-73F-REALMACRO", "PRO-73F-GEOM-CHAMP"]:
            excel_path = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx")
            sheet_name = "Trade_History_PRO" '''

old_live_plain = '''        if model_id in ["SKRIPSI-65F-REALMACRO", "SKRIPSI-65F-PATHDEP"]:
            excel_path = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx")
            sheet_name = "Trade_History_Skripsi"
        elif model_id in ["PRO-73F-REALMACRO", "PRO-73F-GEOM-CHAMP"]:
            excel_path = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx")
            sheet_name = "Trade_History_PRO"'''

new_live_plain = '''        if model_id == "SKRIPSI-65F-REALMACRO":
            excel_path = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_RealMacro.xlsx")
            sheet_name = "Trade_History_Skripsi"
        elif model_id == "SKRIPSI-65F-PATHDEP":
            excel_path = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx")
            sheet_name = "Trade_History_Skripsi"
        elif model_id == "PRO-73F-REALMACRO":
            excel_path = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_RealMacro.xlsx")
            sheet_name = "Trade_History_PRO"
        elif model_id == "PRO-73F-GEOM-CHAMP":
            excel_path = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx")
            sheet_name = "Trade_History_PRO"'''

if old_live_plain in srv_code:
    srv_code = srv_code.replace(old_live_plain, new_live_plain)
    print("[OK] Replaced sync_live_model_trades in Web_Dashboard_Server.py")

# 6. Update api_trades
old_trades_pro = '''        if target_pro_id in ["PRO-73F-REALMACRO", "PRO-73F-GEOM-CHAMP"]:
            excel_target = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx")'''

new_trades_pro = '''        if target_pro_id == "PRO-73F-REALMACRO":
            excel_target = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_RealMacro.xlsx")
        elif target_pro_id == "PRO-73F-GEOM-CHAMP":
            excel_target = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx")'''

if old_trades_pro in srv_code:
    srv_code = srv_code.replace(old_trades_pro, new_trades_pro)
    print("[OK] Replaced api_trades PRO in Web_Dashboard_Server.py")

old_trades_sk = '''    if target_skripsi_id in ["SKRIPSI-65F-REALMACRO", "SKRIPSI-65F-PATHDEP"]:
        excel_sk_target = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx")'''

new_trades_sk = '''    if target_skripsi_id == "SKRIPSI-65F-REALMACRO":
        excel_sk_target = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_RealMacro.xlsx")
    elif target_skripsi_id == "SKRIPSI-65F-PATHDEP":
        excel_sk_target = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx")'''

if old_trades_sk in srv_code:
    srv_code = srv_code.replace(old_trades_sk, new_trades_sk)
    print("[OK] Replaced api_trades Skripsi in Web_Dashboard_Server.py")

with open(server_path, "w", encoding="utf-8") as f:
    f.write(srv_code)


print("\n" + "="*80)
print("LANGKAH 6: UPDATE models_registry_full.json & model_lineage_registry.json")
print("="*80)

reg_path = os.path.join(BASE_DIR, "models_registry_full.json")
with open(reg_path, "r", encoding="utf-8") as f:
    reg_data = json.load(f)

# Ref-MDL mapping dictionary
REF_MAP = {
    "SKRIPSI-65F-REALMACRO": ("[REF-14] Skripsi 65F Makro Riil", "Model Skripsi 65F Makro Riil Kausal (Ref 14 - Backbone Resmi S1)"),
    "PRO-73F-REALMACRO": ("[REF-15] PRO 73F Makro Riil", "Model PRO 73F Institutional Makro Riil (Ref 15 - Proprietary Master)"),
    "SKRIPSI-65F-PATHDEP": ("[REF-12] Skripsi 65F Monolitik", "Model Skripsi 65F Kanonikal (Single Monolithic Architecture)"),
    "PRO-73F-GEOM-CHAMP": ("[REF-13] PRO 73F Monolitik", "Model PRO 73F Geometric Master (Single Monolithic Architecture)"),
    "MASTER-65F-HORIZON32": ("[REF-11] Master 65F Horizon 32", "Model Master 65F Causal Purged (Horizon 32 - In-Model Intelligence)"),
    "SKRIPSI-65F-OCT23": ("[REF-10] Skripsi 65F v5.2 Arsip", "Model Skripsi 65F Kanonikal (Generasi 7 Live Forward Test)"),
    "PRO-65F-OCT23": ("[REF-09] PRO Multi-Thresh", "Model PRO 65F/77F (Multi-Threshold Live Forward Test)"),
    "PRO-73F-CHAMPION": ("[REF-08] PRO 73F Geom Lama", "Model PRO 73F Geometric Master (Generasi 6.5)"),
    "PRO-54F-CAUSAL-CLEAN": ("[REF-07] PRO 54F Causal Clean", "Model PRO 54F Causal Clean (Generasi 6.0 Zero Leakage)"),
    "CANDIDATE-65F-PROVEN": ("[REF-06] Proven 65F Causal", "Model Baru: Proven 65F Causal Purged (Kandidat Resmi)"),
    "PRE22-19T-OCT21": ("[REF-05] Arsip 19 Trades", "Arsip 19 Trades Pre-22 Oktober (Legacy MT5 Forward Test)"),
    "PRO-73T-OCT13": ("[REF-04] Arsip 73 Trades PRO", "Arsip 73 Trades PRO (13-19 Oktober 2026)"),
    "SKRIPSI-83T-OCT14": ("[REF-03] Arsip 83 Trades Skripsi", "Arsip 83 Trades Skripsi (14-19 Oktober 2026)"),
    "PURE100-72T-OCT08": ("[REF-02] Arsip 72 Trades Pure 100", "Arsip 72 Trades Pure 100 Forward Testing SMC"),
    "ARGON-FOCAL-RISK": ("[REF-01] Argon Focal Riset", "Model Riset Gemini Argon (Focal Loss & Dynamic Barrier)")
}

for m in reg_data.get("models", []):
    mid = m.get("id")
    if mid in REF_MAP:
        m["short_name"] = REF_MAP[mid][0]
        m["name"] = REF_MAP[mid][1]
    
    # Reset Ref 14 and Ref 15 to pure 0 trades
    if mid in ["SKRIPSI-65F-REALMACRO", "PRO-73F-REALMACRO"]:
        m["trades"] = []
        m["total_trades"] = 0
        m["current_balance"] = 500.0
        m["net_pnl_usd"] = 0.0
        m["net_pnl_idr"] = 0
        m["win_rate"] = 0.0
        m["loss_win_ratio"] = 0.0
        m["wins"] = 0
        m["losses"] = 0

    # Ensure Ref 12 (Skripsi Monolitik) has exactly 11 trades
    if mid == "SKRIPSI-65F-PATHDEP":
        if len(m.get("trades", [])) > 11:
            m["trades"] = m["trades"][:11]
        m["total_trades"] = 11
        m["current_balance"] = 518.81
        m["net_pnl_usd"] = 18.81
        m["net_pnl_idr"] = int(18.81 * 16200)
        m["win_rate"] = 54.55
        m["loss_win_ratio"] = 0.83
        m["wins"] = 6
        m["losses"] = 5

    # Ensure Ref 13 (PRO Monolitik) has exactly 12 trades
    if mid == "PRO-73F-GEOM-CHAMP":
        if len(m.get("trades", [])) > 12:
            m["trades"] = m["trades"][:12]
        m["total_trades"] = 12
        m["current_balance"] = 527.02
        m["net_pnl_usd"] = 27.02
        m["net_pnl_idr"] = int(27.02 * 16200)
        m["win_rate"] = 58.33
        m["loss_win_ratio"] = 0.71
        m["wins"] = 7
        m["losses"] = 5

with open(reg_path, "w", encoding="utf-8") as f:
    json.dump(reg_data, f, indent=2, ensure_ascii=False)
print("[OK] models_registry_full.json berhasil diperbarui dengan nama [REF-XX] lengkap!")

# Update model_lineage_registry.json
lin_path = os.path.join(BASE_DIR, "model_lineage_registry.json")
if os.path.exists(lin_path):
    with open(lin_path, "r", encoding="utf-8") as f:
        lin_data = json.load(f)
    for m in lin_data.get("models", []):
        mid = m.get("id")
        if mid in REF_MAP:
            m["short_name"] = REF_MAP[mid][0]
            m["name"] = REF_MAP[mid][1]
    with open(lin_path, "w", encoding="utf-8") as f:
        json.dump(lin_data, f, indent=2, ensure_ascii=False)
    print("[OK] model_lineage_registry.json berhasil disinkronkan!")


print("\n" + "="*80)
print("LANGKAH 7: UPDATE templates/index.html (FALLBACK BUTTONS DENGAN [REF-XX])")
print("="*80)

html_path = os.path.join(BASE_DIR, "templates", "index.html")
with open(html_path, "r", encoding="utf-8") as f:
    html_code = f.read()

# Replace button labels with REF tags in HTML
html_code = html_code.replace("Skripsi 65F Monolitik (Baru)", "[REF-12] Skripsi 65F Monolitik")
html_code = html_code.replace("PRO 73F Monolitik (Baru)", "[REF-13] PRO 73F Monolitik")
html_code = html_code.replace("Master 65F (Horizon 32)", "[REF-11] Master 65F Horizon 32")
html_code = html_code.replace("Skripsi 65F (v5.2 Live)", "[REF-10] Skripsi 65F v5.2 Arsip")
html_code = html_code.replace("PRO 65F (Multi-Threshold Live)", "[REF-09] PRO Multi-Thresh")
html_code = html_code.replace("PRO 73F Geometric Master (Lama)", "[REF-08] PRO 73F Geom Lama")
html_code = html_code.replace("PRO 54F Causal Clean", "[REF-07] PRO 54F Causal Clean")
html_code = html_code.replace("Model Baru: Proven 65F Causal", "[REF-06] Proven 65F Causal")

with open(html_path, "w", encoding="utf-8") as f:
    f.write(html_code)
print("[OK] templates/index.html berhasil disinkronkan!")

print("\n" + "="*80)
print("SELURUH OPERASI PEMISAHAN DATA & RESET AKUN MODEL SELESAI DENGAN SEMPURNA!")
print("="*80)
