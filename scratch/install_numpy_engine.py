import os

ENGINE_SNIPPET = '''import os
import sys
import time
import socket
import json
import joblib
from datetime import datetime, timedelta
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

class NativeNumpyLGBMModel:
    """Zero C++ DLL, Zero AVX, Zero Crash on AMD/Old CPUs Pure NumPy Engine"""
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
            return b, txt_path
        except Exception:
            pass
    # 3. Fallback Pickle .pkl
    if os.path.exists(path):
        try:
            import joblib
            m = joblib.load(path)
            try: m.set_params(n_jobs=1)
            except Exception: pass
            return m, path
        except Exception:
            pass
    return None, None
'''

files = [
    r"D:\SKRIPSI INFORMATIKA\mempermudah\Eksekusi_Otomatis_Trading_Bot.py",
    r"D:\SKRIPSI INFORMATIKA\mempermudah\Eksekusi_Otomatis_Trading_Bot_M15_PRO.py"
]

for fpath in files:
    if os.path.exists(fpath):
        with open(fpath, "r", encoding="utf-8") as f:
            content = f.read()
        
        idx_start = content.find("class NativeNumpyLGBMModel:")
        if idx_start != -1:
            idx_start = content.rfind("import os", 0, idx_start)
            if idx_start == -1:
                idx_start = content.rfind("import numpy as np", 0, content.find("class NativeNumpyLGBMModel:"))
        else:
            idx_start = content.find("import lightgbm as lgb")
            
        idx_end = content.find("def get_active_skripsi_config():") if "get_active_skripsi_config" in content else content.find("def load_canonical_model():")
        if idx_end == -1:
            idx_end = content.find("def load_pro_model(")
            
        if idx_start != -1 and idx_end != -1:
            content = content[:idx_start] + ENGINE_SNIPPET + "\n\n" + content[idx_end:]
            with open(fpath, "w", encoding="utf-8") as f:
                f.write(content)
            print(f"Successfully patched {fpath} with imports!")
        else:
            print(f"Could not find anchor in {fpath} (start={idx_start}, end={idx_end})")

import shutil
shutil.copy(r"D:\SKRIPSI INFORMATIKA\mempermudah\Eksekusi_Otomatis_Trading_Bot.py", r"D:\SKRIPSI INFORMATIKA\Eksekusi_Otomatis_Trading_Bot.py")
shutil.copy(r"D:\SKRIPSI INFORMATIKA\mempermudah\Eksekusi_Otomatis_Trading_Bot_M15_PRO.py", r"D:\SKRIPSI INFORMATIKA\Eksekusi_Otomatis_Trading_Bot_M15_PRO.py")
print("Copied patched bots to root workspace!")
