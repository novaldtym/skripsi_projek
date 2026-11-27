import numpy as np
import time
import joblib

class NativeNumpyLGBMModel:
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
                curr = 0  # 0-indexed within this tree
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

# Compare with Joblib LightGBM
m_skripsi_pkl = joblib.load('model_m15_skripsi_65f_real_macro_v19.pkl')
model_skripsi_npz = NativeNumpyLGBMModel('model_m15_skripsi_65f_real_macro_v19.npz')

x = np.zeros((1, 65), dtype=np.float64)
p_pkl = m_skripsi_pkl.predict_proba(x)[0]
p_npz = model_skripsi_npz.predict_proba(x)[0]

print('PKL Probs: ', p_pkl)
print('NPZ Probs: ', p_npz)
print('Match:     ', np.allclose(p_pkl, p_npz, atol=1e-5))
