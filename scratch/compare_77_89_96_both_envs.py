import sys, warnings, joblib
warnings.filterwarnings('ignore')
sys.path.append(r'd:\SKRIPSI INFORMATIKA')
sys.path.append(r'd:\SKRIPSI INFORMATIKA\scratch')

import numpy as np, pandas as pd
from test_pro_pattern_augmented import df_test_augmented, FEATS_77, FEATS_96, evaluate_skripsi
from test_pro_77_balanced_retrained import evaluate_pro_balanced_unstrangled
from test_pro_89_core_pattern import FEATS_89

# Load or train
m77 = joblib.load(r'd:\SKRIPSI INFORMATIKA\model_m15_pro_77_features.pkl')
m89 = joblib.load(r'd:\SKRIPSI INFORMATIKA\model_m15_pro_pattern_aware.pkl')

from test_pro_pattern_augmented import train_df_aug, tb_targets, valid_mask
from lightgbm import LGBMClassifier

print("Training 96F Model...")
m96 = LGBMClassifier(
    n_estimators=450, learning_rate=0.02, num_leaves=35,
    subsample=0.85, subsample_freq=1, colsample_bytree=0.85,
    class_weight='balanced', random_state=42, verbose=-1
).fit(train_df_aug[FEATS_96].values[valid_mask], tb_targets[valid_mask])

p77 = m77.predict_proba(df_test_augmented[FEATS_77].values)
p89 = m89.predict_proba(df_test_augmented[FEATS_89].values)
p96 = m96.predict_proba(df_test_augmented[FEATS_96].values)

print("\n" + "="*110)
print("📌 LINGKUNGAN A: 5-BAR CUT-OFF (TUTUP PAKSA DI MENIT KE-75 / STANDAR SKRIPSI)")
print("="*110)
r77_5b = evaluate_skripsi(p77, "1. PRO 77F (Tanpa Pola)", friction=0.35)
r89_5b = evaluate_skripsi(p89, "2. PRO 89F (12 Pola Inti)", friction=0.35)
r96_5b = evaluate_skripsi(p96, "3. PRO 96F (19 Pola Lengkap)", friction=0.35)

for r in [r77_5b, r89_5b, r96_5b]:
    print(f"{r['name']:<35} | PnL: ${r['pnl']:>8.2f} | Tr: {r['trades']:>4} | WR: {r['wr']:>5.1f}% | PF: {r['pf']:>4.2f} | MaxDD: ${r['max_dd']:>6.2f}")

print("\n" + "="*110)
print("📌 LINGKUNGAN B: UNSTRANGLED SWING (DIBIARKAN JALAN ALAMI HINGGA TP/TRAILING / STANDAR PRO)")
print("="*110)
r77_unstr = evaluate_pro_balanced_unstrangled(p77, "1. PRO 77F (Tanpa Pola)", friction=0.35)
r89_unstr = evaluate_pro_balanced_unstrangled(p89, "2. PRO 89F (12 Pola Inti)", friction=0.35)
r96_unstr = evaluate_pro_balanced_unstrangled(p96, "3. PRO 96F (19 Pola Lengkap)", friction=0.35)

for r in [r77_unstr, r89_unstr, r96_unstr]:
    print(f"{r['name']:<35} | PnL: ${r['pnl']:>8.2f} | Tr: {r['trades']:>4} | WR: {r['wr']:>5.1f}% | PF: {r['pf']:>4.2f} | MaxDD: ${r['max_dd']:>6.2f}")
print("="*110)
