import sys, os
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.append(BASE_DIR)

from Eksekusi_Otomatis_Trading_Bot import FEATURES_65

# Load features dari test_causal_h1_h4_retrain
# Mari kita lihat fitur mana yang benar-benar memberikan alpha sejati (bukan ilusi)
# ketika leakage dibersihkan!
from test_causal_h1_h4_retrain import df_b, compute_3class_triple_barrier

train = df_b.iloc[:-5000].copy()
test  = df_b.iloc[-5000:].copy()

tgt_train = compute_3class_triple_barrier(train, horizon=5, tp_val=8.50, sl_val=6.50)
tgt_test  = compute_3class_triple_barrier(test, horizon=5, tp_val=8.50, sl_val=6.50)

# Cek distribusi target pada model murni tanpa leakage
print("Distribusi Target Train Murni:")
print(f"Class 0 (Noise): {np.sum(tgt_train==0)} ({np.mean(tgt_train==0)*100:.1f}%)")
print(f"Class 1 (Buy)  : {np.sum(tgt_train==1)} ({np.mean(tgt_train==1)*100:.1f}%)")
print(f"Class 2 (Sell) : {np.sum(tgt_train==2)} ({np.mean(tgt_train==2)*100:.1f}%)")

# Latih LightGBM dengan regularisasi kuat (mencegah overfit)
clf = LGBMClassifier(
    n_estimators=150, learning_rate=0.03, num_leaves=15, # Num leaves diperkecil dari 31 ke 15 agar tidak overfit
    min_child_samples=50, subsample=0.7, colsample_bytree=0.7,
    class_weight='balanced', random_state=42, verbose=-1,
    objective='multiclass', num_class=3
)
clf.fit(train[FEATURES_65].values, tgt_train)

# Feature importance murni
importances = clf.feature_importances_
df_imp = pd.DataFrame({'Feature': FEATURES_65, 'Gain': importances}).sort_values(by='Gain', ascending=False)
print("\nTOP 15 FITUR PALING SIGNIFIKAN PADA MODEL BERSIH (ZERO-LEAKAGE):")
print(df_imp.head(15).to_string(index=False))

