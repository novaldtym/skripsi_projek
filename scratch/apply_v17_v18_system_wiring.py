import os

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"

# 1. Update Eksekusi_Otomatis_Trading_Bot.py
path_sk_bot = os.path.join(BASE_DIR, "Eksekusi_Otomatis_Trading_Bot.py")
with open(path_sk_bot, "r", encoding="utf-8") as f:
    c_sk = f.read()

target_sk = 'elif active_id == "SKRIPSI-65F-REALMACRO":'
replacement_sk = '''elif active_id == "SKRIPSI-65F-V17":
            default_cfg["model_id"] = "SKRIPSI-65F-V17"
            default_cfg["model_name"] = "Model Skripsi 65F Makro-Struktural (Ref 17 - Aligned Horizon & Whipsaw Suppression)"
            default_cfg["model_path"] = os.path.join(BASE_DIR, "model_m15_skripsi_65f_real_macro_v17.pkl")
            default_cfg["excel_path"] = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_V17.xlsx")
            default_cfg["start_date"] = datetime(2026, 11, 4, 20, 30, 0)
        elif active_id == "SKRIPSI-65F-REALMACRO":'''

if target_sk in c_sk and 'SKRIPSI-65F-V17' not in c_sk:
    c_sk = c_sk.replace(target_sk, replacement_sk, 1)
    with open(path_sk_bot, "w", encoding="utf-8") as f:
        f.write(c_sk)
    print("Eksekusi_Otomatis_Trading_Bot.py updated with SKRIPSI-65F-V17")
else:
    print("Eksekusi_Otomatis_Trading_Bot.py already contains SKRIPSI-65F-V17 or target not found")

# 2. Update Eksekusi_Otomatis_Trading_Bot_M15_PRO.py
path_pro_bot = os.path.join(BASE_DIR, "Eksekusi_Otomatis_Trading_Bot_M15_PRO.py")
with open(path_pro_bot, "r", encoding="utf-8") as f:
    c_pro = f.read()

target_pro = 'elif active_id == "PRO-73F-REALMACRO":'
replacement_pro = '''elif active_id == "PRO-73F-V18":
            return {
                "model_id": active_id,
                "model_name": "Model PRO 73F Institutional Makro (Ref 18 - Slanted Breakout & Sweep Precision)",
                "model_path": os.path.join(BASE_DIR, "model_m15_pro_73f_real_macro_v18.pkl"),
                "excel_path": os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_V18.xlsx"),
                "start_date": datetime(2026, 11, 4, 20, 30, 0),
                "threshold_entry": 54.5,
                "threshold_sniper": 60.0,
                "features_count": 73,
                "is_off": False
            }
        elif active_id == "PRO-73F-REALMACRO":'''

if target_pro in c_pro and 'PRO-73F-V18' not in c_pro:
    c_pro = c_pro.replace(target_pro, replacement_pro, 1)
    with open(path_pro_bot, "w", encoding="utf-8") as f:
        f.write(c_pro)
    print("Eksekusi_Otomatis_Trading_Bot_M15_PRO.py updated with PRO-73F-V18")
else:
    print("Eksekusi_Otomatis_Trading_Bot_M15_PRO.py already contains PRO-73F-V18 or target not found")

# 3. Update Web_Dashboard_Server.py
path_server = os.path.join(BASE_DIR, "Web_Dashboard_Server.py")
with open(path_server, "r", encoding="utf-8") as f:
    c_srv = f.read()

# in ensure_trades_synced skripsi
target_srv_sk1 = 'if active_skripsi_id == "SKRIPSI-65F-REALMACRO":'
replacement_srv_sk1 = '''if active_skripsi_id == "SKRIPSI-65F-V17":
                target_skripsi_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_V17.xlsx")
                sk_label = "Model Skripsi 65F Makro-Struktural (Ref 17 - Aligned Horizon & Whipsaw Suppression)"
                sk_sheet = "Trade_History_Skripsi"
                sk_sum = "Ringkasan_Statistik_Skripsi"
                sk_start = datetime.datetime(2026, 11, 4, 20, 30, 0)
            elif active_skripsi_id == "SKRIPSI-65F-REALMACRO":'''

if target_srv_sk1 in c_srv and 'SKRIPSI-65F-V17' not in c_srv:
    c_srv = c_srv.replace(target_srv_sk1, replacement_srv_sk1, 1)

# in ensure_trades_synced pro
target_srv_pro1 = 'if active_pro_id == "PRO-73F-REALMACRO":'
replacement_srv_pro1 = '''if active_pro_id == "PRO-73F-V18":
                target_pro_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_V18.xlsx")
                pro_label = "Model PRO 73F Institutional Makro (Ref 18 - Slanted Breakout & Sweep Precision)"
                pro_start = datetime.datetime(2026, 11, 4, 20, 30, 0)
            elif active_pro_id == "PRO-73F-REALMACRO":'''

if target_srv_pro1 in c_srv and 'PRO-73F-V18' not in c_srv:
    c_srv = c_srv.replace(target_srv_pro1, replacement_srv_pro1, 1)

# in get_recent_trade_logs skripsi
target_srv_sk2 = 'if active_skripsi_id == "SKRIPSI-65F-REALMACRO":'
replacement_srv_sk2 = '''if active_skripsi_id == "SKRIPSI-65F-V17":
        active_skripsi_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_V17.xlsx")
        active_skripsi_sheet = "Trade_History_Skripsi"
        active_skripsi_tag = "M15 Skripsi (65F Makro-Struktural V17)"
    elif active_skripsi_id == "SKRIPSI-65F-REALMACRO":'''

if target_srv_sk2 in c_srv:
    c_srv = c_srv.replace(target_srv_sk2, replacement_srv_sk2, 1)

# in get_recent_trade_logs pro
target_srv_pro2 = 'if active_pro_id == "PRO-73F-REALMACRO":'
replacement_srv_pro2 = '''if active_pro_id == "PRO-73F-V18":
        active_pro_excel = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_V18.xlsx")
        active_pro_tag = "Model PRO 73F Makro V18"
    elif active_pro_id == "PRO-73F-REALMACRO":'''

if target_srv_pro2 in c_srv:
    c_srv = c_srv.replace(target_srv_pro2, replacement_srv_pro2, 1)

# in sync_live_model_trades
target_srv_sync = 'if model_id == "SKRIPSI-65F-REALMACRO":'
replacement_srv_sync = '''if model_id == "SKRIPSI-65F-V17":
            excel_path = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_V17.xlsx")
            sheet_name = "Trade_History_Skripsi"
        elif model_id == "PRO-73F-V18":
            excel_path = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_V18.xlsx")
            sheet_name = "Trade_History_PRO"
        elif model_id == "SKRIPSI-65F-REALMACRO":'''

if target_srv_sync in c_srv:
    c_srv = c_srv.replace(target_srv_sync, replacement_srv_sync, 1)

# in /api/trades PRO
target_srv_api_pro = 'if target_pro_id == "PRO-73F-REALMACRO":'
replacement_srv_api_pro = '''if target_pro_id == "PRO-73F-V18":
            excel_target = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_V18.xlsx")
        elif target_pro_id == "PRO-73F-REALMACRO":'''

if target_srv_api_pro in c_srv:
    c_srv = c_srv.replace(target_srv_api_pro, replacement_srv_api_pro, 1)

# in /api/trades SKRIPSI
target_srv_api_sk = 'if target_skripsi_id == "SKRIPSI-65F-REALMACRO":'
replacement_srv_api_sk = '''if target_skripsi_id == "SKRIPSI-65F-V17":
        excel_sk_target = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_V17.xlsx")
    elif target_skripsi_id == "SKRIPSI-65F-REALMACRO":'''

if target_srv_api_sk in c_srv:
    c_srv = c_srv.replace(target_srv_api_sk, replacement_srv_api_sk, 1)

with open(path_server, "w", encoding="utf-8") as f:
    f.write(c_srv)
print("Web_Dashboard_Server.py fully wired for SKRIPSI-65F-V17 and PRO-73F-V18!")

