import os

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"

# Patch Eksekusi_Otomatis_Trading_Bot.py
sk_bot_file = os.path.join(BASE_DIR, "Eksekusi_Otomatis_Trading_Bot.py")
with open(sk_bot_file, "r", encoding="utf-8") as f:
    sk_code = f.read()

sk_helper = '''
def get_skripsi_sync_params():
    state_file = os.path.join(BASE_DIR, "active_model_state.json")
    sk_id = "SKRIPSI-65F-REALMACRO"
    if os.path.exists(state_file):
        try:
            with open(state_file, "r", encoding="utf-8") as f:
                s = json.load(f)
                sk_id = s.get("active_skripsi_model_id", "SKRIPSI-65F-REALMACRO")
        except Exception:
            pass
    if sk_id in ["SKRIPSI-65F-REALMACRO", "SKRIPSI-65F-PATHDEP"]:
        return {
            "excel_path": os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx"),
            "model_label": "Model Skripsi 65F Makro Riil Kausal (Ref 14 - Backbone Resmi S1)" if sk_id == "SKRIPSI-65F-REALMACRO" else "Model Skripsi 65F Kanonikal (Single Monolithic Architecture)",
            "sheet_title": "Trade_History_Skripsi",
            "summary_sheet_title": "Ringkasan_Statistik_Skripsi",
            "start_date": datetime(2026, 11, 2, 0, 0, 0)
        }
    elif sk_id == "MASTER-65F-HORIZON32":
        return {
            "excel_path": os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_Skripsi_Master_65F.xlsx"),
            "model_label": "Model Master 65F Causal Purged (Horizon 32)",
            "sheet_title": "Trade_History_Skripsi",
            "summary_sheet_title": "Ringkasan_Statistik_Skripsi",
            "start_date": datetime(2026, 10, 29, 1, 30, 0)
        }
    else:
        return {
            "excel_path": EXCEL_M15_PATH,
            "model_label": "LightGBM Kanonikal M15 (65 Fitur Balanced v5.2)",
            "sheet_title": "Trade Log Skripsi 65F (v5.2)",
            "summary_sheet_title": "Ringkasan Statistik (v5.2)",
            "start_date": datetime(2026, 10, 29, 13, 0, 0)
        }
'''

if "def get_skripsi_sync_params():" not in sk_code:
    sk_code = sk_code.replace('peak_profits = {}', 'peak_profits = {}\n' + sk_helper)

# Replace sync calls in manage_open_positions and order_send
sync_call_target = '''            sync_mt5_trades_to_excel(
                excel_path=EXCEL_M15_PATH,
                magic_number=MAGIC_M15,
                model_label="LightGBM v5.2 SMC/DXY M15 (65 Fitur)",
                sheet_title="Trade Log Skripsi 65F (v5.2)",
                summary_sheet_title="Ringkasan Statistik (v5.2)",
                silent=True
            )'''

sync_call_new = '''            sp = get_skripsi_sync_params()
            sync_mt5_trades_to_excel(
                excel_path=sp["excel_path"],
                magic_number=MAGIC_M15,
                model_label=sp["model_label"],
                sheet_title=sp["sheet_title"],
                summary_sheet_title=sp["summary_sheet_title"],
                start_date=sp.get("start_date"),
                silent=True
            )'''

if sync_call_target.strip() in sk_code:
    sk_code = sk_code.replace(sync_call_target.strip(), sync_call_new.strip())

sync_call2_target = '''            sync_mt5_trades_to_excel(
                excel_path=EXCEL_M15_PATH,
                magic_number=MAGIC_M15,
                model_label="LightGBM v5.2 SMC/DXY M15 (65 Fitur)",
                sheet_title="Trade Log Skripsi 65F (v5.2)",
                summary_sheet_title="Ringkasan Statistik (v5.2)"
            )'''

sync_call2_new = '''            sp = get_skripsi_sync_params()
            sync_mt5_trades_to_excel(
                excel_path=sp["excel_path"],
                magic_number=MAGIC_M15,
                model_label=sp["model_label"],
                sheet_title=sp["sheet_title"],
                summary_sheet_title=sp["summary_sheet_title"],
                start_date=sp.get("start_date")
            )'''

if sync_call2_target.strip() in sk_code:
    sk_code = sk_code.replace(sync_call2_target.strip(), sync_call2_new.strip())

with open(sk_bot_file, "w", encoding="utf-8") as f:
    f.write(sk_code)
print("Eksekusi_Otomatis_Trading_Bot.py patched successfully!")

# Patch Eksekusi_Otomatis_Trading_Bot_M15_PRO.py
pro_bot_file = os.path.join(BASE_DIR, "Eksekusi_Otomatis_Trading_Bot_M15_PRO.py")
with open(pro_bot_file, "r", encoding="utf-8") as f:
    pro_code = f.read()

pro_rep_target = '''        elif active_id in ["PRO-73F-CHAMPION", "PRO-73F-GEOM-CHAMP"]:
            champion_path = os.path.join(BASE_DIR, "model_m15_pro_73_features.pkl")
            return {
                "model_id": active_id,
                "model_name": "Model PRO 73F Geometric Multiscale (Dual Consensus Partner)",
                "model_path": champion_path,
                "excel_path": os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO_Master_73F.xlsx"),
                "start_date": datetime(2026, 10, 29, 12, 0, 0),
                "threshold_entry": 54.5,
                "threshold_sniper": 60.0,
                "features_count": 73,
                "is_off": False
            }'''

pro_rep_new = '''        elif active_id in ["PRO-73F-REALMACRO", "PRO-73F-GEOM-CHAMP"]:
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
            }
        elif active_id == "PRO-73F-CHAMPION":
            champion_path = os.path.join(BASE_DIR, "model_m15_pro_73_features.pkl")
            return {
                "model_id": active_id,
                "model_name": "Model PRO 73F Geometric Multiscale (Dual Consensus Partner)",
                "model_path": champion_path,
                "excel_path": os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO_Master_73F.xlsx"),
                "start_date": datetime(2026, 10, 29, 12, 0, 0),
                "threshold_entry": 54.5,
                "threshold_sniper": 60.0,
                "features_count": 73,
                "is_off": False
            }'''

if pro_rep_target.strip() in pro_code:
    pro_code = pro_code.replace(pro_rep_target.strip(), pro_rep_new.strip())

with open(pro_bot_file, "w", encoding="utf-8") as f:
    f.write(pro_code)
print("Eksekusi_Otomatis_Trading_Bot_M15_PRO.py patched successfully!")

