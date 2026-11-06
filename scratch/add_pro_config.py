PRO_CONFIG_FUNC = '''
def get_active_pro_config():
    """Membaca konfigurasi model PRO aktif secara dinamis dari active_model_state.json (Hot-Reloadable)."""
    state_file = os.path.join(BASE_DIR, "active_model_state.json")
    default_cfg = {
        "model_id": "PRO-73F-V20",
        "model_name": "Model PRO 73F Institutional Boundary-Aware (Ref 20 - Multi-Zone Precision)",
        "model_path": os.path.join(BASE_DIR, "model_m15_pro_73f_real_macro_v20.npz"),
        "excel_path": os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_V20.xlsx"),
        "sheet_title": "Trade_History_PRO",
        "summary_sheet_title": "Ringkasan_Statistik_PRO",
        "start_date": datetime(2026, 11, 4, 23, 45, 0),
        "threshold_entry": 54.5,
        "is_off": False
    }
    if not os.path.exists(state_file):
        return default_cfg
    try:
        with open(state_file, "r", encoding="utf-8") as f:
            s = json.load(f)
        active_id = s.get("active_pro_model_id", "PRO-73F-V20")
        if active_id in ["OFF", "NONE"]:
            default_cfg["is_off"] = True
            default_cfg["model_id"] = "OFF"
            return default_cfg
        elif active_id == "PRO-73F-V20":
            default_cfg["model_id"] = "PRO-73F-V20"
            default_cfg["model_name"] = "Model PRO 73F Institutional Boundary-Aware (Ref 20 - Multi-Zone Precision)"
            default_cfg["model_path"] = os.path.join(BASE_DIR, "model_m15_pro_73f_real_macro_v20.npz")
            default_cfg["excel_path"] = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_V20.xlsx")
            default_cfg["start_date"] = datetime(2026, 11, 4, 23, 45, 0)
            default_cfg["threshold_entry"] = 54.5
        elif active_id == "PRO-73F-CHAMPION":
            default_cfg["model_id"] = "PRO-73F-CHAMPION"
            default_cfg["model_name"] = "Model PRO 73F Champion (Adaptive Boundary)"
            default_cfg["model_path"] = os.path.join(BASE_DIR, "model_m15_pro_73f_real_macro.pkl")
            default_cfg["excel_path"] = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_Champion.xlsx")
            default_cfg["start_date"] = datetime(2026, 11, 4, 18, 0, 0)
        return default_cfg
    except Exception:
        return default_cfg

def get_pro_sync_params():
    state_file = os.path.join(BASE_DIR, "active_model_state.json")
    pro_id = "PRO-73F-V20"
    if os.path.exists(state_file):
        try:
            with open(state_file, "r", encoding="utf-8") as f:
                s = json.load(f)
            pro_id = s.get("active_pro_model_id", "PRO-73F-V20")
        except Exception:
            pass
    if pro_id == "PRO-73F-V20":
        return {
            "excel_path": os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_73F_V20.xlsx"),
            "model_label": "PRO 73F Institutional Boundary-Aware (Ref 20)",
            "sheet_title": "Trade_History_PRO",
            "summary_sheet_title": "Ringkasan_Statistik_PRO",
            "start_date": datetime(2026, 11, 4, 23, 45, 0)
        }
    return {
        "excel_path": os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO.xlsx"),
        "model_label": "PRO 77F Master (Balanced)",
        "sheet_title": "Trade Log PRO 77F",
        "summary_sheet_title": "Ringkasan Statistik PRO 77F",
        "start_date": datetime(2026, 11, 3, 22, 0, 0)
    }
'''

for fpath in [
    r"D:\SKRIPSI INFORMATIKA\mempermudah\Eksekusi_Otomatis_Trading_Bot_M15_PRO.py",
    r"D:\SKRIPSI INFORMATIKA\Eksekusi_Otomatis_Trading_Bot_M15_PRO.py"
]:
    with open(fpath, "r", encoding="utf-8") as f:
        c = f.read()
    
    # insert before def load_pro_model(
    idx = c.find("def load_pro_model(")
    if idx != -1:
        c = c[:idx] + PRO_CONFIG_FUNC + "\n\n" + c[idx:]
        with open(fpath, "w", encoding="utf-8") as f:
            f.write(c)
        print(f"Added get_active_pro_config to {fpath}!")

