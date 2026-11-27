import os, re

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"

# 1. PATCH Eksekusi_Otomatis_Trading_Bot.py
sk_path = os.path.join(BASE_DIR, "Eksekusi_Otomatis_Trading_Bot.py")
with open(sk_path, "r", encoding="utf-8") as f:
    sk_code = f.read()

# Add import real_macro_pipeline
if "import real_macro_pipeline as rmp" not in sk_code:
    sk_code = sk_code.replace("from canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features",
                              "import real_macro_pipeline as rmp\nfrom canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features")

# Add get_active_skripsi_config before get_skripsi_sync_params
sk_cfg_func = '''def get_active_skripsi_config():
    """Membaca konfigurasi model Skripsi aktif secara dinamis dari active_model_state.json (Hot-Reloadable)."""
    state_file = os.path.join(BASE_DIR, "active_model_state.json")
    default_cfg = {
        "model_id": "SKRIPSI-65F-REALMACRO",
        "model_name": "Model Skripsi 65F Makro Riil Kausal (Ref 14 - Backbone Resmi S1)",
        "model_path": os.path.join(BASE_DIR, "model_m15_skripsi_65f_real_macro.pkl"),
        "excel_path": os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx"),
        "sheet_title": "Trade_History_Skripsi",
        "summary_sheet_title": "Ringkasan_Statistik_Skripsi",
        "start_date": datetime(2026, 11, 2, 0, 0, 0),
        "threshold_entry": 54.5,
        "is_off": False
    }
    if not os.path.exists(state_file):
        return default_cfg
    try:
        with open(state_file, "r", encoding="utf-8") as f:
            s = json.load(f)
        active_id = s.get("active_skripsi_model_id", "SKRIPSI-65F-REALMACRO")
        if active_id in ["OFF", "NONE"]:
            default_cfg["is_off"] = True
            default_cfg["model_id"] = "OFF"
            return default_cfg
        elif active_id == "SKRIPSI-65F-REALMACRO":
            default_cfg["model_id"] = "SKRIPSI-65F-REALMACRO"
            default_cfg["model_name"] = "Model Skripsi 65F Makro Riil Kausal (Ref 14 - Backbone Resmi S1)"
            default_cfg["model_path"] = os.path.join(BASE_DIR, "model_m15_skripsi_65f_real_macro.pkl")
            default_cfg["excel_path"] = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx")
            default_cfg["start_date"] = datetime(2026, 11, 2, 0, 0, 0)
        elif active_id == "SKRIPSI-65F-PATHDEP":
            default_cfg["model_id"] = "SKRIPSI-65F-PATHDEP"
            default_cfg["model_name"] = "Model Skripsi 65F Kanonikal (Single Monolithic Architecture)"
            default_cfg["model_path"] = os.path.join(BASE_DIR, "model_m15_path_dependent_65f.pkl")
            default_cfg["excel_path"] = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx")
            default_cfg["start_date"] = datetime(2026, 11, 2, 0, 0, 0)
        elif active_id == "MASTER-65F-HORIZON32":
            default_cfg["model_id"] = "MASTER-65F-HORIZON32"
            default_cfg["model_name"] = "Model Master 65F Causal Purged (Horizon 32)"
            default_cfg["model_path"] = os.path.join(BASE_DIR, "model_m15_zone_integrated_50.pkl")
            default_cfg["excel_path"] = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_Skripsi_Master_65F.xlsx")
            default_cfg["start_date"] = datetime(2026, 10, 29, 1, 30, 0)
        return default_cfg
    except Exception:
        return default_cfg
'''

if "def get_active_skripsi_config():" not in sk_code:
    sk_code = sk_code.replace("def get_skripsi_sync_params():", sk_cfg_func + "\ndef get_skripsi_sync_params():")

# Replace load_canonical_model
old_load_canon = '''def load_canonical_model():
    for p in [MODEL_PATH_PRIMARY, MODEL_PATH_FALLBACK]:
        if os.path.exists(p):
            try:
                m = joblib.load(p)
                n_f = getattr(m, 'n_features_in_', 0)
                if n_f in [65, 50]:
                    log_m15(f"✅ Model Kanonikal {n_f} Fitur (v5.2 SMT POI) Berhasil Dimuat dari: {p}")
                    return m
            except Exception as e:
                log_m15(f"Gagal memuat {p}: {e}")
    log_m15("❌ ERROR: Model kanonikal (65/50 fitur) tidak ditemukan!")
    sys.exit(1)'''

new_load_canon = '''def load_canonical_model():
    cfg = get_active_skripsi_config()
    m_path = cfg["model_path"]
    if os.path.exists(m_path):
        try:
            m = joblib.load(m_path)
            n_f = getattr(m, 'n_features_in_', 0)
            log_m15(f"✅ Model Skripsi Aktif [{cfg['model_id']}] ({n_f} Fitur) Berhasil Dimuat dari: {m_path}")
            return m
        except Exception as e:
            log_m15(f"Gagal memuat {m_path}: {e}")
    for p in [MODEL_PATH_PRIMARY, MODEL_PATH_FALLBACK]:
        if os.path.exists(p):
            try:
                m = joblib.load(p)
                n_f = getattr(m, 'n_features_in_', 0)
                log_m15(f"✅ Model Kanonikal {n_f} Fitur Berhasil Dimuat dari: {p}")
                return m
            except Exception as e:
                log_m15(f"Gagal memuat {p}: {e}")
    log_m15("❌ ERROR: Model kanonikal tidak ditemukan!")
    sys.exit(1)'''

sk_code = sk_code.replace(old_load_canon, new_load_canon)

# Update hot-reload logic in main loop
old_hot_reload = '''                        new_sk_id = s.get("active_skripsi_model_id", "SKRIPSI-65F-OCT23")
                        if new_sk_id != current_skripsi_id:
                            log_m15(f"🔄 [SKRIPSI HOT-RELOAD] Beralih dari {current_skripsi_id} ke {new_sk_id}!")
                            current_skripsi_id = new_sk_id
                            if new_sk_id in ["OFF", "NONE"]:
                                log_m15("⏸️ [MESIN SKRIPSI DINONAKTIFKAN (OFF)] Bot dalam kondisi standby & tidak mengeksekusi order.")
                            elif new_sk_id == "MASTER-65F-HORIZON32":
                                log_m15("👑 [SKRIPSI MASTER 65F AKTIF] Menggunakan model in-model intelligence 65F.")'''

new_hot_reload = '''                        new_cfg = get_active_skripsi_config()
                        new_sk_id = new_cfg["model_id"]
                        if new_sk_id != current_skripsi_id:
                            log_m15(f"🔄 [SKRIPSI HOT-RELOAD] Beralih dari {current_skripsi_id} ke {new_sk_id} ({new_cfg['model_name']})!")
                            current_skripsi_id = new_sk_id
                            if new_cfg.get("is_off", False):
                                log_m15("⏸️ [MESIN SKRIPSI DINONAKTIFKAN (OFF)] Bot dalam kondisi standby & tidak mengeksekusi order.")
                            else:
                                if os.path.exists(new_cfg["model_path"]):
                                    try:
                                        model = joblib.load(new_cfg["model_path"])
                                        log_m15(f"✅ [SKRIPSI MODEL RELOADED] Berhasil memuat bobot model baru: {new_cfg['model_path']}")
                                    except Exception as reload_e:
                                        log_m15(f"⚠️ Gagal hot-reload bobot model: {reload_e}")'''

sk_code = sk_code.replace(old_hot_reload, new_hot_reload)

# Update feature extraction in main loop
old_extract_loop = '''            df_feats = extract_65_features(df_m, df_1, df_4, df_x, df_d)
            vector_closed = df_feats[FEATURES_65].iloc[-2:-1]
            vector_live   = df_feats[FEATURES_65].iloc[-1:]'''

new_extract_loop = '''            if current_skripsi_id == "SKRIPSI-65F-REALMACRO" or "REALMACRO" in current_skripsi_id:
                df_feats = rmp.extract_real_macro_features(df_m, df_1, df_4, df_x, df_d)
                feats_to_use = rmp.FEATS_SKRIPSI_65
            else:
                df_feats = extract_65_features(df_m, df_1, df_4, df_x, df_d)
                feats_to_use = FEATURES_65
            vector_closed = df_feats[feats_to_use].iloc[-2:-1]
            vector_live   = df_feats[feats_to_use].iloc[-1:]'''

sk_code = sk_code.replace(old_extract_loop, new_extract_loop)

# Also update initial current_skripsi_id to match get_active_skripsi_config
sk_code = sk_code.replace('current_skripsi_id = "SKRIPSI-65F-OCT23"', 'current_skripsi_id = get_active_skripsi_config()["model_id"]')

with open(sk_path, "w", encoding="utf-8") as f:
    f.write(sk_code)

print("[OK] Patched Eksekusi_Otomatis_Trading_Bot.py successfully!")


# 2. PATCH Eksekusi_Otomatis_Trading_Bot_M15_PRO.py
pro_path = os.path.join(BASE_DIR, "Eksekusi_Otomatis_Trading_Bot_M15_PRO.py")
with open(pro_path, "r", encoding="utf-8") as f:
    pro_code = f.read()

# Add import real_macro_pipeline
if "import real_macro_pipeline as rmp" not in pro_code:
    pro_code = pro_code.replace("import pro_73_features as p73",
                                "import pro_73_features as p73\nimport real_macro_pipeline as rmp")

# Update feature extraction in PRO bot loop
old_pro_extract = '''            if current_model_id == "PRO-73F-CHAMPION" or "73F" in current_model_id:
                df_feats = extract_73_pro_features(df_m, df_1, df_4, df_x, df_d)
                feats_to_use = PRO_73_FEATS'''

new_pro_extract = '''            if current_model_id == "PRO-73F-REALMACRO":
                df_feats = rmp.extract_real_macro_features(df_m, df_1, df_4, df_x, df_d)
                feats_to_use = rmp.FEATS_PRO_73
            elif current_model_id == "PRO-73F-CHAMPION" or "73F" in current_model_id:
                df_feats = extract_73_pro_features(df_m, df_1, df_4, df_x, df_d)
                feats_to_use = PRO_73_FEATS'''

pro_code = pro_code.replace(old_pro_extract, new_pro_extract)

with open(pro_path, "w", encoding="utf-8") as f:
    f.write(pro_code)

print("[OK] Patched Eksekusi_Otomatis_Trading_Bot_M15_PRO.py successfully!")
