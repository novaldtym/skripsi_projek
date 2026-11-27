import sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

sys.path.append(r"d:\SKRIPSI INFORMATIKA")
sys.path.append(r"d:\SKRIPSI INFORMATIKA\scratch")

import pandas as pd
import numpy as np
from lightgbm import LGBMClassifier
from test_trader_zonal_triple_barrier import train_df, test_df, FEATS_65, compute_3class_triple_barrier, run_simulation, p_base, sig_baseline

print("="*95)
print("🔬 EKSPERIMEN AKADEMIS S1: SKRIPSI 65F MENGGUNAKAN TRIPLE-BARRIER 3-CLASS PATH TARGET")
print("="*95)

# Pada Skripsi S1, batasan wajib: horizon maksimal 5 lilin (75 menit)!
print("⏳ Menghitung Target Triple-Barrier 3-Class (Horizon 5 Lilin / 75 Menit)...")
train_tb_5b = compute_3class_triple_barrier(train_df, horizon=5, tp_val=8.50, sl_val=6.50)
test_tb_5b  = compute_3class_triple_barrier(test_df, horizon=5, tp_val=8.50, sl_val=6.50)

print(f"Distribusi Target Skripsi (5 Lilin): Class 0 (Noise)={np.sum(train_tb_5b==0)}, Class 1 (Buy)={np.sum(train_tb_5b==1)}, Class 2 (Sell)={np.sum(train_tb_5b==2)}")

print("🧠 Melatih Model Skripsi 65F Triple-Barrier 3-Class...")
m_sk_3c = LGBMClassifier(
    n_estimators=400, learning_rate=0.02, num_leaves=31,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
    class_weight='balanced', random_state=42, verbose=-1,
    objective='multiclass', num_class=3
).fit(train_df[FEATS_65].values, train_tb_5b)

p_sk_3c = m_sk_3c.predict_proba(test_df[FEATS_65].values)

def sig_sk_3c(threshold=0.45):
    def func(i):
        p_noise, p_buy, p_sell = p_sk_3c[i]
        if p_buy >= threshold and p_buy > p_sell and p_buy > p_noise:
            return 'BUY'
        elif p_sell >= threshold and p_sell > p_buy and p_sell > p_noise:
            return 'SELL'
        return None
    return func

print("\n" + "="*95)
print("HASIL KOMPARASI HEAD-TO-HEAD PADA DATASET OOS 5.000 CANDLE:")
print("="*95)

r_old    = run_simulation("0. Skripsi 65F Lama (Binary T+5, Prob >= 60%)", sig_baseline, test_df)
r_new_45 = run_simulation("1. Skripsi 65F Baru (Triple-Barrier 3-Class, Prob >= 45%)", sig_sk_3c(0.45), test_df)
r_new_42 = run_simulation("2. Skripsi 65F Baru (Triple-Barrier 3-Class, Prob >= 42%)", sig_sk_3c(0.42), test_df)
r_new_40 = run_simulation("3. Skripsi 65F Baru (Triple-Barrier 3-Class, Prob >= 40%)", sig_sk_3c(0.40), test_df)

for r in [r_old, r_new_40, r_new_42, r_new_45]:
    pnl_str = f"${r['pnl']:>8.2f}"
    dd_str  = f"${r['max_dd']:>6.2f}"
    print(f"{r['name']:<58} | PnL: {pnl_str} | Tr: {r['trades']:>4} | WR: {r['wr']:>5.1f}% | PF: {r['pf']:>4.2f} | MaxDD: {dd_str}")
print("="*95)
