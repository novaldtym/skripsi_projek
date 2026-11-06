# -*- coding: utf-8 -*-
"""
TRAIN & EXPORT PRODUCTION MODEL: REF 21 (PRO 79F IN-MODEL SLANTED RAY & BREAKER RETEST)
- Zero External If-Else Rules (100% In-Model Machine Learning)
- Triple-Barrier Labeling ($8.50 TP / $6.50 SL, Horizon 8 Bars)
- Cost-Sensitive Weighting: Mid-Zone Suppression (2.0x), Breaker Retest Alpha (2.5x)
- Dual Export: .pkl and Pure NumPy .npz (Zero C++ DLL, 100% Anti-Crash)
"""

import os
import sys
import json
import warnings
warnings.filterwarnings('ignore')

sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
import MetaTrader5 as mt5
import joblib

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"

print("="*90)
print("TRAINING & EXPORT: MODEL PRO 79F IN-MODEL SLANTED RAY & BREAKER RETEST (REF 21)")
print("="*90)

if not mt5.initialize():
    print("❌ MT5 Init failed!")
    sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
n_total = 25032
print(f"📥 Mengambil data MT5: 25.000 lilin {symbol} M15, H1, H4, D1, DXY...")

rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, n_total)
rates_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1,  0, 8000)
rates_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4,  0, 2500)
rates_d1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_D1,  0, 500)

mt5.symbol_select("DXY", True)
rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, n_total)
mt5.shutdown()

def to_df(r):
    d = pd.DataFrame(r)
    d['time'] = pd.to_datetime(d['time'], unit='s')
    d.set_index('time', inplace=True)
    return d

df_m  = to_df(rates_m15)
df_1  = to_df(rates_h1)
df_4  = to_df(rates_h4)
df_d  = to_df(rates_d1)
df_x  = to_df(rates_dxy) if rates_dxy is not None else None

import real_macro_pipeline as rmp
print("⚙️ Mengekstrak 79 Fitur (73 Makro-Institusional + 6 Slanted Ray & Retest)...")
df_feats = rmp.extract_real_macro_features(df_m, df_h1=df_1, df_h4=df_4, df_dxy=df_x, df_d1=df_d)

FEATS_79 = rmp.FEATS_PRO_79
print(f"✅ Fitur siap: {len(FEATS_79)} fitur")

test_len = 5000
buffer = 32
train_len = len(df_feats) - test_len - buffer

train_df = df_feats.iloc[:train_len].copy()
test_df  = df_feats.iloc[-test_len:].copy()

print(f"📊 Dataset: Train = {len(train_df):,} lilin, Test OOS = {len(test_df):,} lilin")

# Triple-Barrier Labeling & In-Model Weighting
HORIZON = 8
TP = 8.50
SL = 6.50
FRICTION = 0.35

c_tr = train_df['close'].values
h_tr = train_df['high'].values
l_tr = train_df['low'].values
n_tr = len(c_tr)
y_tr = np.zeros(n_tr, dtype=int)
w_tr = np.ones(n_tr, dtype=float)

dist_res = train_df['Dist_Resistance'].values
dist_sup = train_df['Dist_Support'].values
pos_slanted = train_df['Slanted_Position'].values
eq_dist_tr = train_df['Equilibrium_Zone_Distance'].values
retest_bear_tr = train_df['Slanted_Retest_Bear'].values
retest_bull_tr = train_df['Slanted_Retest_Bull'].values
up_wick = train_df['Upper_Wick_Ratio'].values
lo_wick = train_df['Lower_Wick_Ratio'].values

for i in range(n_tr - HORIZON):
    c0 = c_tr[i]
    b_hit = 0; s_hit = 0
    for s in range(1, HORIZON + 1):
        if l_tr[i + s] <= c0 - SL: b_hit = -1; break
        if h_tr[i + s] >= c0 + TP: b_hit = 1; break
    for s in range(1, HORIZON + 1):
        if h_tr[i + s] >= c0 + SL: s_hit = -1; break
        if l_tr[i + s] <= c0 - TP: s_hit = 1; break

    # In-Model Learning
    if eq_dist_tr[i] < 0.15:
        if b_hit != 1 or s_hit != 1:
            y_tr[i] = 0; w_tr[i] = 2.0; continue
    if retest_bear_tr[i] > 0.15 and s_hit == 1 and b_hit != 1:
        y_tr[i] = 2; w_tr[i] = 2.5; continue
    if retest_bull_tr[i] > 0.15 and b_hit == 1 and s_hit != 1:
        y_tr[i] = 1; w_tr[i] = 2.5; continue
    if (dist_res[i] < 0.0020 or pos_slanted[i] > 0.85) and s_hit == 1 and b_hit != 1:
        y_tr[i] = 2; w_tr[i] = 2.0 if up_wick[i] >= 0.25 else 1.6; continue
    if (dist_sup[i] < 0.0020 or pos_slanted[i] < 0.15) and b_hit == 1 and s_hit != 1:
        y_tr[i] = 1; w_tr[i] = 2.0 if lo_wick[i] >= 0.25 else 1.6; continue

    if b_hit == 1 and s_hit != 1:
        y_tr[i] = 1; w_tr[i] = 1.0
    elif s_hit == 1 and b_hit != 1:
        y_tr[i] = 2; w_tr[i] = 1.0
    else:
        y_tr[i] = 0; w_tr[i] = 1.5

lgb_params = {
    'n_estimators': 300,
    'learning_rate': 0.03,
    'num_leaves': 31,
    'max_depth': 6,
    'subsample': 0.85,
    'colsample_bytree': 0.85,
    'random_state': 42,
    'n_jobs': -1,
    'verbose': -1
}

print("🔥 Fitting LightGBM Classifier (300 Trees, 79 Features)...")
clf = LGBMClassifier(**lgb_params)
clf.fit(train_df[FEATS_79].values, y_tr, sample_weight=w_tr)

# Save .pkl
pkl_out = os.path.join(BASE_DIR, "model_m15_pro_79f_slanted_v21.pkl")
joblib.dump(clf, pkl_out)
print(f"💾 Model tersimpan: {pkl_out}")

# Save .txt booster
txt_out = os.path.join(BASE_DIR, "model_m15_pro_79f_slanted_v21.txt")
clf.booster_.save_model(txt_out)
print(f"💾 Booster TXT tersimpan: {txt_out}")

# Export to Native NumPy .npz
npz_out = os.path.join(BASE_DIR, "model_m15_pro_79f_slanted_v21.npz")
b = clf.booster_
d = b.dump_model()
trees = d['tree_info']
num_trees = len(trees)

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
print(f"💾 Native NumPy NPZ tersimpan: {npz_out} ({sz_kb:.1f} KB, {num_trees} trees)")

# Save feature list & metadata
meta = {
    "model_id": "PRO-79F-V21",
    "name": "Model PRO 79F In-Model Slanted Ray & Breaker Retest (Ref 21)",
    "num_features": len(FEATS_79),
    "features": FEATS_79,
    "slanted_features_6": rmp.SLANTED_FEATURES_6,
    "horizon": HORIZON,
    "tp": TP,
    "sl": SL,
    "threshold": 54.5,
    "threshold_sniper": 62.0,
    "trained_date": "2026-11-05 23:25:00",
    "architecture": "LightGBM Monolithic 79-Features + Slanted Ray Projection & Role Reversal Retest"
}
meta_out = os.path.join(BASE_DIR, "model_m15_pro_79f_slanted_v21_meta.json")
with open(meta_out, "w", encoding="utf-8") as f:
    json.dump(meta, f, indent=2)
print(f"💾 Metadata tersimpan: {meta_out}")

# Save pro_79_features_list.json
feat_list_out = os.path.join(BASE_DIR, "pro_79_features_list.json")
with open(feat_list_out, "w", encoding="utf-8") as f:
    json.dump(FEATS_79, f, indent=2)
print(f"💾 Feature list JSON tersimpan: {feat_list_out}")

print("\n" + "="*90)
print("TRAINING & EXPORT BERHASIL 100%!")
print("="*90)

