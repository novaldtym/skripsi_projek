import joblib
import numpy as np


def export_pkl_to_npz(pkl_path, npz_out):
    """Export a fitted LGBMClassifier (.pkl) to a pure NumPy float64 .npz file with global node offsets."""
    clf = joblib.load(pkl_path)
    booster = clf.booster_
    dump = booster.dump_model()

    tree_starts = []
    all_split_feat = []
    all_threshold = []
    all_left = []
    all_right = []
    all_leaf = []

    for t_info in dump['tree_info']:
        st = len(all_split_feat)
        tree_starts.append(st)
        local_nodes = []

        def visit(node):
            local_idx = len(local_nodes)
            local_nodes.append(None)
            if 'leaf_value' in node:
                local_nodes[local_idx] = (-1, 0.0, -1, -1, float(node['leaf_value']))
            else:
                l_local = visit(node['left_child'])
                r_local = visit(node['right_child'])
                local_nodes[local_idx] = (
                    int(node['split_feature']),
                    float(node['threshold']),
                    st + l_local,
                    st + r_local,
                    0.0,
                )
            return local_idx

        visit(t_info['tree_structure'])
        for sf, th, l_g, r_g, lf in local_nodes:
            all_split_feat.append(sf)
            all_threshold.append(th)
            all_left.append(l_g)
            all_right.append(r_g)
            all_leaf.append(lf)

    tree_starts.append(len(all_split_feat))

    num_classes = int(dump.get('num_class', getattr(clf, 'n_classes_', 3)))
    num_features = int(booster.num_feature())

    np.savez_compressed(
        npz_out,
        split_feat=np.array(all_split_feat, dtype=np.int32),
        threshold=np.array(all_threshold, dtype=np.float64),
        left=np.array(all_left, dtype=np.int32),
        right=np.array(all_right, dtype=np.int32),
        leaf=np.array(all_leaf, dtype=np.float64),
        tree_starts=np.array(tree_starts, dtype=np.int32),
        num_classes=np.int32(num_classes),
        num_features=np.int32(num_features),
    )
    return len(all_split_feat), len(dump['tree_info'])


if __name__ == "__main__":
    import os
    for name in [
        "model_m15_skripsi_65f_real_macro_v19",
        "model_m15_pro_79f_quant_trader_v23",
    ]:
        pkl = rf"d:\SKRIPSI INFORMATIKA\{name}.pkl"
        npz = rf"d:\SKRIPSI INFORMATIKA\{name}.npz"
        if os.path.exists(pkl):
            n_nodes, n_trees = export_pkl_to_npz(pkl, npz)
            print(f"Exported {name}.npz: {n_trees} trees, {n_nodes} nodes (float64 / int32 global offsets)")
