import sys, warnings
warnings.filterwarnings('ignore')
sys.path.append(r'd:\SKRIPSI INFORMATIKA')
sys.path.append(r'd:\SKRIPSI INFORMATIKA\scratch')

import numpy as np, pandas as pd
from lightgbm import LGBMClassifier
from test_pro_pattern_augmented import df_augmented, df_test_augmented, FEATS_77, train_df_aug, tb_targets, valid_mask, evaluate_skripsi, df_test

CORE_PATTERN_FEATS = [
    'Slope_Upper_Channel', 'Slope_Lower_Channel', 'Channel_Convergence',
    'Slanted_Channel_Pos', 'Dist_Slanted_Support', 'Dist_Slanted_Resistance',
    'Double_Top_Delta', 'Double_Bottom_Delta',
    'Is_Rising_Wedge', 'Is_Falling_Wedge', 'Is_Ascending_Channel', 'Is_Descending_Channel'
]

FEATS_89 = FEATS_77 + CORE_PATTERN_FEATS

print(f"Training PRO 89F Core Pattern Model with {len(FEATS_89)} features...")
m_pro_89 = LGBMClassifier(
    n_estimators=450, learning_rate=0.02, num_leaves=35,
    subsample=0.85, subsample_freq=1, colsample_bytree=0.85,
    class_weight='balanced', random_state=42, verbose=-1
).fit(train_df_aug[FEATS_89].values[valid_mask], tb_targets[valid_mask])

p_pro_89 = m_pro_89.predict_proba(df_test_augmented[FEATS_89].values)
r_89_5b = evaluate_skripsi(p_pro_89, "PRO 89F Core-Pattern Balanced (5 Bar)", friction=0.35)

from test_pro_77_balanced_retrained import evaluate_pro_balanced_unstrangled
r_89_unstr = evaluate_pro_balanced_unstrangled(p_pro_89, "PRO 89F Core-Pattern Balanced (Unstrangled Runner)", friction=0.35)

print("\n" + "="*120)
print("=== HASIL PRO 89F CORE PATTERN (77 INSTITUSIONAL + 12 POLA PASAR INTI) ===")
print("="*120)
for r in [r_89_5b, r_89_unstr]:
    print(f"{r['name']:<55} | PnL: ${r['pnl']:>8.2f} | Tr: {r['trades']:>4} | WR: {r['wr']:>5.1f}% | PF: {r['pf']:>4.2f} | MaxDD: ${r['max_dd']:>6.2f}")
print("="*120)
