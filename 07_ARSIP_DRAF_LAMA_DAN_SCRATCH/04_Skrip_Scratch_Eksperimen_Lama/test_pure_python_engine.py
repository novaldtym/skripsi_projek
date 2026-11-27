import json
import numpy as np
import time

def parse_tree_to_flat(tree_dict):
    # Flatten tree into parallel arrays for ultra-fast iteration
    split_feat = []
    threshold = []
    left_child = []
    right_child = []
    leaf_val = []

    def traverse(node):
        idx = len(split_feat)
        if 'leaf_value' in node:
            split_feat.append(-1)
            threshold.append(0.0)
            left_child.append(-1)
            right_child.append(-1)
            leaf_val.append(float(node['leaf_value']))
            return idx
        
        split_feat.append(int(node['split_feature']))
        threshold.append(float(node['threshold']))
        leaf_val.append(0.0)
        
        # Placeholder for left & right
        left_child.append(-1)
        right_child.append(-1)
        
        l_idx = traverse(node['left_child'])
        r_idx = traverse(node['right_child'])
        
        left_child[idx] = l_idx
        right_child[idx] = r_idx
        return idx

    traverse(tree_dict)
    return (
        np.array(split_feat, dtype=np.int16),
        np.array(threshold, dtype=np.float32),
        np.array(left_child, dtype=np.int16),
        np.array(right_child, dtype=np.int16),
        np.array(leaf_val, dtype=np.float32)
    )

print("Loading JSON...")
with open('model_m15_skripsi_65f_real_macro_v19.json', 'r') as f:
    d = json.load(f)

trees = d['tree_info']
num_trees = len(trees)
print(f"Flattening {num_trees} trees...")

flattened_trees = []
for t in trees:
    flattened_trees.append(parse_tree_to_flat(t['tree_structure']))

# Test prediction speed
def predict_single(x, flat_trees):
    raw = np.zeros(3, dtype=np.float32)
    for i in range(len(flat_trees)):
        c = i % 3
        s_feat, thresh, left, right, leaf = flat_trees[i]
        curr = 0
        while s_feat[curr] != -1:
            val = x[s_feat[curr]]
            if val <= thresh[curr]:
                curr = left[curr]
            else:
                curr = right[curr]
        raw[c] += leaf[curr]
    
    # Softmax
    raw -= np.max(raw)
    exp_r = np.exp(raw)
    return exp_r / np.sum(exp_r)

x = np.zeros(65, dtype=np.float32)

t0 = time.perf_counter()
res = predict_single(x, flattened_trees)
t1 = (time.perf_counter() - t0) * 1000

print(f"Flat trees prediction time: {t1:.2f} ms")
print("Prediction result:", res)

