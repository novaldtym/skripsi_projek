UNIVERSAL_MODEL_CODE = '''
import lightgbm as lgb

class UniversalLGBMModel:
    def __init__(self, booster):
        self.booster = booster
        self.n_features_in_ = booster.num_feature()

    def predict_proba(self, X):
        if hasattr(X, 'values'):
            X = X.values
        X = np.ascontiguousarray(X, dtype=np.float64)
        return self.booster.predict(X)

    def set_params(self, **kwargs):
        pass

def load_universal_lgbm_model(path):
    txt_path = os.path.splitext(path)[0] + ".txt"
    if os.path.exists(txt_path):
        try:
            b = lgb.Booster(model_file=txt_path)
            return UniversalLGBMModel(b), txt_path
        except Exception:
            pass
    if os.path.exists(path):
        try:
            b = lgb.Booster(model_file=path)
            return UniversalLGBMModel(b), path
        except Exception:
            pass
        try:
            m = joblib.load(path)
            try: m.set_params(n_jobs=1)
            except Exception: pass
            return m, path
        except Exception:
            pass
    return None, None
'''

# 1. Update Eksekusi_Otomatis_Trading_Bot.py
with open('Eksekusi_Otomatis_Trading_Bot.py', 'r', encoding='utf-8') as f:
    c = f.read()

if 'class UniversalLGBMModel' not in c:
    c = c.replace('import joblib', 'import joblib\n' + UNIVERSAL_MODEL_CODE)

# Replace load_canonical_model implementation
old_load = '''def load_canonical_model():
    cfg = get_active_skripsi_config()
    m_path = cfg["model_path"]
    if os.path.exists(m_path):
        try:
            m = joblib.load(m_path)
            try: m.set_params(n_jobs=1)
            except Exception: pass
            n_f = getattr(m, 'n_features_in_', 0)
            log_m15(f"✅ Model Skripsi Aktif [{cfg['model_id']}] ({n_f} Fitur) Berhasil Dimuat dari: {m_path}")
            return m
        except Exception as e:
            log_m15(f"Gagal memuat {m_path}: {e}")
    for p in [MODEL_PATH_PRIMARY, MODEL_PATH_FALLBACK]:
        if os.path.exists(p):
            try:
                m = joblib.load(p)
                try: m.set_params(n_jobs=1)
                except Exception: pass
                n_f = getattr(m, 'n_features_in_', 0)
                log_m15(f"✅ Model Kanonikal {n_f} Fitur Berhasil Dimuat dari: {p}")
                return m
            except Exception as e:
                log_m15(f"Gagal memuat {p}: {e}")
    log_m15("❌ ERROR: Model kanonikal tidak ditemukan!")
    sys.exit(1)'''

new_load = '''def load_canonical_model():
    cfg = get_active_skripsi_config()
    m_path = cfg["model_path"]
    m, loaded_path = load_universal_lgbm_model(m_path)
    if m is not None:
        n_f = getattr(m, 'n_features_in_', 0)
        log_m15(f"✅ Model Skripsi Aktif [{cfg['model_id']}] ({n_f} Fitur) Berhasil Dimuat dari: {loaded_path}")
        return m
    for p in [MODEL_PATH_PRIMARY, MODEL_PATH_FALLBACK]:
        m, loaded_path = load_universal_lgbm_model(p)
        if m is not None:
            n_f = getattr(m, 'n_features_in_', 0)
            log_m15(f"✅ Model Kanonikal {n_f} Fitur Berhasil Dimuat dari: {loaded_path}")
            return m
    log_m15("❌ ERROR: Model kanonikal tidak ditemukan!")
    sys.exit(1)'''

c = c.replace(old_load, new_load)

# Hot reload in Skripsi
old_reload = '''model = joblib.load(new_cfg["model_path"])
                                        try: model.set_params(n_jobs=1)
                                        except Exception: pass'''
new_reload = '''new_m, _ = load_universal_lgbm_model(new_cfg["model_path"])
                                        if new_m is not None: model = new_m'''
c = c.replace(old_reload, new_reload)

with open('Eksekusi_Otomatis_Trading_Bot.py', 'w', encoding='utf-8') as f:
    f.write(c)
print("Eksekusi_Otomatis_Trading_Bot.py patched with UniversalLGBMModel!")

# 2. Update Eksekusi_Otomatis_Trading_Bot_M15_PRO.py
with open('Eksekusi_Otomatis_Trading_Bot_M15_PRO.py', 'r', encoding='utf-8') as f:
    c_pro = f.read()

if 'class UniversalLGBMModel' not in c_pro:
    c_pro = c_pro.replace('import joblib', 'import joblib\n' + UNIVERSAL_MODEL_CODE)

old_pro_load = '''    if os.path.exists(model_path):
        try:
            m = joblib.load(model_path)
            n_f = getattr(m, 'n_features_in_', 0)
            log_pro(f"✅ Model PRO {n_f} Fitur Berhasil Dimuat dari: {os.path.basename(model_path)}")
            return m
        except Exception as e:
            log_pro(f"Gagal memuat {model_path}: {e}")'''

new_pro_load = '''    m, loaded_path = load_universal_lgbm_model(model_path)
    if m is not None:
        n_f = getattr(m, 'n_features_in_', 0)
        log_pro(f"✅ Model PRO {n_f} Fitur Berhasil Dimuat dari: {os.path.basename(loaded_path)}")
        return m
    else:
        log_pro(f"Gagal memuat {model_path}")'''

c_pro = c_pro.replace(old_pro_load, new_pro_load)

# Hot reload in PRO
old_pro_reload = 'new_m = joblib.load(latest_cfg["model_path"])'
new_pro_reload = 'new_m, _ = load_universal_lgbm_model(latest_cfg["model_path"]) if latest_cfg["model_path"] else (None, None)'
c_pro = c_pro.replace(old_pro_reload, new_pro_reload)

with open('Eksekusi_Otomatis_Trading_Bot_M15_PRO.py', 'w', encoding='utf-8') as f:
    f.write(c_pro)
print("Eksekusi_Otomatis_Trading_Bot_M15_PRO.py patched with UniversalLGBMModel!")

