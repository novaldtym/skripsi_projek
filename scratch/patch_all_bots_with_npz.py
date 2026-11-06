NPZ_MODEL_CODE = '''
class NativeNumpyLGBMModel:
    """Pure NumPy Decision Tree Inference Engine (Zero C++ DLL, Zero AVX, Zero Crash on AMD/Old CPUs)"""
    def __init__(self, npz_path):
        data = np.load(npz_path)
        self.split_feat = data['split_feat']
        self.threshold = data['threshold']
        self.left = data['left']
        self.right = data['right']
        self.leaf = data['leaf']
        self.tree_starts = data['tree_starts']
        self.num_trees = len(self.tree_starts) - 1
        self.num_classes = int(data['num_classes'])
        self.n_features_in_ = int(data['num_features'])

    def predict_proba(self, X):
        if hasattr(X, 'values'):
            X = X.values
        X = np.asarray(X, dtype=np.float32)
        if len(X.shape) == 1:
            X = X.reshape(1, -1)
        
        n_samples = X.shape[0]
        results = np.zeros((n_samples, self.num_classes), dtype=np.float32)
        
        split_feat = self.split_feat
        threshold = self.threshold
        left = self.left
        right = self.right
        leaf = self.leaf
        tree_starts = self.tree_starts
        num_classes = self.num_classes
        num_trees = self.num_trees
        
        for s in range(n_samples):
            row = X[s]
            raw = np.zeros(num_classes, dtype=np.float32)
            for t in range(num_trees):
                c = t % num_classes
                base = tree_starts[t]
                curr = 0
                while split_feat[base + curr] != -1:
                    val = row[split_feat[base + curr]]
                    if np.isnan(val) or val <= threshold[base + curr]:
                        curr = left[base + curr]
                    else:
                        curr = right[base + curr]
                raw[c] += leaf[base + curr]
            
            # Softmax
            raw -= np.max(raw)
            exp_r = np.exp(raw)
            results[s] = exp_r / np.sum(exp_r)
            
        return results

    def set_params(self, **kwargs):
        pass

def load_universal_lgbm_model(path):
    # 1. Paling Prioritas: Pure NumPy .npz (Zero C++ DLL, 100% Anti-Crash di Semua CPU)
    npz_path = os.path.splitext(path)[0] + ".npz"
    if os.path.exists(npz_path):
        try:
            return NativeNumpyLGBMModel(npz_path), npz_path
        except Exception:
            pass
    if path.endswith(".npz") and os.path.exists(path):
        try:
            return NativeNumpyLGBMModel(path), path
        except Exception:
            pass
    # 2. Universal Text .txt
    txt_path = os.path.splitext(path)[0] + ".txt"
    if os.path.exists(txt_path):
        try:
            import lightgbm as lgb
            b = lgb.Booster(model_file=txt_path)
            return UniversalLGBMModel(b), txt_path
        except Exception:
            pass
    # 3. Fallback Pickle .pkl
    if os.path.exists(path):
        try:
            m = joblib.load(path)
            try: m.set_params(n_jobs=1)
            except Exception: pass
            return m, path
        except Exception:
            pass
    return None, None
'''

# Patch Eksekusi_Otomatis_Trading_Bot.py
with open('Eksekusi_Otomatis_Trading_Bot.py', 'r', encoding='utf-8') as f:
    c = f.read()

# Replace UniversalLGBMModel definition with NPZ_MODEL_CODE
start_idx = c.find('class UniversalLGBMModel:')
end_idx = c.find('def load_canonical_model():')
if start_idx != -1 and end_idx != -1:
    c = c[:start_idx] + NPZ_MODEL_CODE + '\n' + c[end_idx:]

with open('Eksekusi_Otomatis_Trading_Bot.py', 'w', encoding='utf-8') as f:
    f.write(c)
print("Patched Eksekusi_Otomatis_Trading_Bot.py with NativeNumpyLGBMModel!")

# Patch Eksekusi_Otomatis_Trading_Bot_M15_PRO.py
with open('Eksekusi_Otomatis_Trading_Bot_M15_PRO.py', 'r', encoding='utf-8') as f:
    c_pro = f.read()

start_idx = c_pro.find('class UniversalLGBMModel:')
end_idx = c_pro.find('def load_pro_model(model_path=None):')
if start_idx != -1 and end_idx != -1:
    c_pro = c_pro[:start_idx] + NPZ_MODEL_CODE + '\n' + c_pro[end_idx:]

with open('Eksekusi_Otomatis_Trading_Bot_M15_PRO.py', 'w', encoding='utf-8') as f:
    f.write(c_pro)
print("Patched Eksekusi_Otomatis_Trading_Bot_M15_PRO.py with NativeNumpyLGBMModel!")

