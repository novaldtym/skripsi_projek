import json
import numpy as np
import os
import joblib

def export_model_to_npz(pkl_path, npz_out):
    print(f"Loading {pkl_path}...")
    m = joblib.load(pkl_path)
    b = m.booster_
    d = b.dump_model()
    trees = d['tree_info']
    num_trees = len(trees)
    
    # Pack all nodes into single flattened 2D arrays:
    # We can concatenate all trees into flat arrays with tree offsets!
    all_split_feat = []
    all_threshold = []
    all_left = []
    all_right = []
    all_leaf = []
    tree_starts = [0]
    
    for t in trees:
        node_dict = t['tree_structure']
        s_feat = []
        thresh = []
        left = []
        right = []
        leaf = []
        
        def trav(n):
            idx = len(s_feat)
            if 'leaf_value' in n:
                s_feat.append(-1)
                thresh.append(0.0)
                left.append(-1)
                right.append(-1)
                leaf.append(float(n['leaf_value']))
                return idx
            s_feat.append(int(n['split_feature']))
            thresh.append(float(n['threshold']))
            leaf.append(0.0)
            left.append(-1)
            right.append(-1)
            l = trav(n['left_child'])
            r = trav(n['right_child'])
            left[idx] = l
            right[idx] = r
            return idx
            
        trav(node_dict)
        all_split_feat.extend(s_feat)
        all_threshold.extend(thresh)
        all_left.extend(left)
        all_right.extend(right)
        all_leaf.extend(leaf)
        tree_starts.append(len(all_split_feat))
        
    np.savez_compressed(
        npz_out,
        split_feat=np.array(all_split_feat, dtype=np.int16),
        threshold=np.array(all_threshold, dtype=np.float32),
        left=np.array(all_left, dtype=np.int16),
        right=np.array(all_right, dtype=np.int16),
        leaf=np.array(all_leaf, dtype=np.float32),
        tree_starts=np.array(tree_starts, dtype=np.int32),
        num_classes=np.int32(3),
        num_features=np.int32(b.num_feature())
    )
    sz_kb = os.path.getsize(npz_out) / 1024
    print(f"Exported {npz_out}: {sz_kb:.1f} KB ({num_trees} trees)")

# Export Skripsi 65F
export_model_to_npz(
    'model_m15_skripsi_65f_real_macro_v19.pkl',
    'model_m15_skripsi_65f_real_macro_v19.npz'
)

# Export PRO 73F
export_model_to_npz(
    'model_m15_pro_73f_real_macro_v20.pkl',
    'model_m15_pro_73f_real_macro_v20.npz'
)

