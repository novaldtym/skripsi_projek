import os

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"

# 1. Patch Eksekusi_Otomatis_Trading_Bot.py
f_sk = os.path.join(BASE_DIR, "Eksekusi_Otomatis_Trading_Bot.py")
with open(f_sk, "r", encoding="utf-8") as f:
    c_sk = f.read()

c_sk_norm = c_sk.replace("\r\n", "\n")

old_v19_cfg = """        elif active_id == "SKRIPSI-65F-V19":
            default_cfg["model_id"] = "SKRIPSI-65F-V19"
            default_cfg["model_name"] = "Model Skripsi 65F Makro-Struktural (Ref 17 - Aligned Horizon & Whipsaw Suppression)"
            default_cfg["model_path"] = os.path.join(BASE_DIR, "model_m15_skripsi_65f_real_macro_v19.pkl")
            default_cfg["excel_path"] = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_V19.xlsx")
            default_cfg["start_date"] = datetime(2026, 11, 4, 20, 48, 0)"""

new_v19_cfg = """        elif active_id == "SKRIPSI-65F-V19":
            default_cfg["model_id"] = "SKRIPSI-65F-V19"
            default_cfg["model_name"] = "Model Skripsi 65F Boundary-Aware (Ref 19 - Ceiling Exhaustion & Support Reversal)"
            default_cfg["model_path"] = os.path.join(BASE_DIR, "model_m15_skripsi_65f_real_macro_v19.pkl")
            default_cfg["excel_path"] = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_V19.xlsx")
            default_cfg["start_date"] = datetime(2026, 11, 4, 23, 45, 0)
            default_cfg["threshold_entry"] = 62.0"""

if old_v19_cfg in c_sk_norm:
    c_sk_norm = c_sk_norm.replace(old_v19_cfg, new_v19_cfg)
    with open(f_sk, "w", encoding="utf-8", newline="\r\n") as f:
        f.write(c_sk_norm)
    print("Eksekusi_Otomatis_Trading_Bot.py patched successfully!")
else:
    print("Warning: old_v19_cfg not found in Eksekusi_Otomatis_Trading_Bot.py")

# 2. Patch Eksekusi_Otomatis_Trading_Bot_M15_PRO.py
f_pro = os.path.join(BASE_DIR, "Eksekusi_Otomatis_Trading_Bot_M15_PRO.py")
with open(f_pro, "r", encoding="utf-8") as f:
    c_pro = f.read()

c_pro_norm = c_pro.replace("\r\n", "\n")

old_v20_cfg = """        elif active_id == "PRO-73F-V20":
            return {
                "model_id": active_id,
                "model_name": "Model PRO 73F Institutional Makro (Ref 18 - Slanted Breakout & Sweep Precision)",
                "model_path": os.path.join(BASE_DIR, "model_m15_pro_73f_real_macro_v20.pkl"),
                "excel_path": os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_V20.xlsx"),
                "start_date": datetime(2026, 11, 4, 20, 48, 0),
                "threshold_entry": 54.5,
                "threshold_sniper": 60.0,
                "features_count": 73,
                "is_off": False
            }"""

new_v20_cfg = """        elif active_id == "PRO-73F-V20":
            return {
                "model_id": active_id,
                "model_name": "Model PRO 73F Institutional Boundary-Aware (Ref 20 - Multi-Zone Precision)",
                "model_path": os.path.join(BASE_DIR, "model_m15_pro_73f_real_macro_v20.pkl"),
                "excel_path": os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_V20.xlsx"),
                "start_date": datetime(2026, 11, 4, 23, 45, 0),
                "threshold_entry": 62.0,
                "threshold_sniper": 62.0,
                "features_count": 73,
                "is_off": False
            }"""

if old_v20_cfg in c_pro_norm:
    c_pro_norm = c_pro_norm.replace(old_v20_cfg, new_v20_cfg)
    with open(f_pro, "w", encoding="utf-8", newline="\r\n") as f:
        f.write(c_pro_norm)
    print("Eksekusi_Otomatis_Trading_Bot_M15_PRO.py patched successfully!")
else:
    print("Warning: old_v20_cfg not found in Eksekusi_Otomatis_Trading_Bot_M15_PRO.py")

