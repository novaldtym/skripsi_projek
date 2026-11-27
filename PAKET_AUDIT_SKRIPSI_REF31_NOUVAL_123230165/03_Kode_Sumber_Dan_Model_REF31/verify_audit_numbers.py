# -*- coding: utf-8 -*-
r"""
Skrip Verifikasi Independen (100% Offline, Tanpa MT5) bagi Auditor Eksternal.
Dapat dijalankan dari root paket ataupun langsung dari dalam 03_Kode_Sumber_Dan_Model_REF31/.
"""
import os
import warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score, log_loss, confusion_matrix

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "02_Data_Uji_Dan_Rekap_Performa")
CSV_DIR = os.path.join(DATA_DIR, "csv_tabel_bab4")

df_snap = pd.read_csv(os.path.join(DATA_DIR, "02_Data_Snapshot_Kanonikal_Full_56670_Bar_Split.csv"))
df_5k = pd.read_csv(os.path.join(DATA_DIR, "01_Data_Uji_Canonical_5K_OOS_5000_Bar_dan_Prediksi.csv"))
df_un387 = pd.read_csv(os.path.join(DATA_DIR, "02B_Data_Unseen_387_Bar_Nov20_Nov26.csv"))
df_un339 = pd.read_csv(os.path.join(DATA_DIR, "02C_Data_Unseen_339_Bar_PostBuffer_Nov23_Nov26.csv"))
df_tr5_c = pd.read_csv(os.path.join(CSV_DIR, "Trade_Log_5K_OOS_SimC_288_Trades.csv"))
df_tr5_a = pd.read_csv(os.path.join(CSV_DIR, "Trade_Log_5K_OOS_RefSimA_289_Trades.csv"))
df_tr20_c = pd.read_csv(os.path.join(CSV_DIR, "Trade_Log_20K_WFA_SimC_1262_Trades.csv"))
df_tru_387 = pd.read_csv(os.path.join(CSV_DIR, "Trade_Log_Unseen_387Bar_SimC_35_Trades.csv"))
df_tru_339 = pd.read_csv(os.path.join(CSV_DIR, "Trade_Log_Unseen_339Bar_SimC_28_Trades.csv"))
df_perm = pd.read_csv(os.path.join(CSV_DIR, "Controlled_Permutation_5000_Summary.csv"))

print("=== 1. VERIFIKASI PARTISI KANONIKAL (56.670 BAR) ===")
print(df_snap["split_partisi"].value_counts().to_dict())
assert len(df_snap) == 56670

print("\n=== 2. VERIFIKASI CANONICAL 5K OOS (5.000 BAR) ===")
y_true = df_5k["y3_actual"].values
probs = df_5k[["prob_noise", "prob_buy", "prob_sell"]].values
probs_norm = probs / np.sum(probs, axis=1, keepdims=True)
y_pred = np.argmax(probs, axis=1)
oh = np.eye(3)[y_true]
msk = np.isin(y_true, [1, 2])
dauc = roc_auc_score((y_true[msk] == 1).astype(int), probs[msk, 1] / np.maximum(probs[msk, 1] + probs[msk, 2], 1e-9))

acc = accuracy_score(y_true, y_pred) * 100.0
f1m = f1_score(y_true, y_pred, average="macro") * 100.0
ovr = roc_auc_score(y_true, probs_norm, multi_class="ovr")
ll = log_loss(y_true, probs_norm)
brier = float(np.mean(np.sum((probs - oh) ** 2, axis=1)))
cm = confusion_matrix(y_true, y_pred)
cov_n = int((df_5k["dss_signal"] != "STANDBY").sum())

print(f"Rentang 5K OOS : {df_5k['time'].iloc[0]} .. {df_5k['time'].iloc[-1]} (N={len(df_5k)})")
print(f"Accuracy       : {acc:.2f}%")
print(f"Macro F1-Score : {f1m:.2f}%")
print(f"OvR ROC-AUC    : {ovr:.4f}")
print(f"Dir ROC-AUC    : {dauc:.4f}")
print(f"Log Loss       : {ll:.4f}")
print(f"Brier Score    : {brier:.4f}")
print(f"Gate Coverage  : {cov_n}/5000 ({100*cov_n/5000:.2f}%)")
print(f"Confusion Mat  : {cm.tolist()}")

assert len(df_5k) == 5000
assert round(acc, 2) == 40.26 and round(f1m, 2) == 37.19

print("\n=== 3. VERIFIKASI TRADE LOG DSS (Sim C Utama & Sim A Referensi) ===")
print(f"5K OOS  Sim C  : Trades={len(df_tr5_c)} | WR={np.mean(df_tr5_c['net']>0)*100:.2f}% | PnL=${df_tr5_c['net'].sum():+.2f} | AvgCost=${df_tr5_c['cost_usd'].mean():.3f}")
print(f"5K OOS  Sim A  : Trades={len(df_tr5_a)} | WR={np.mean(df_tr5_a['net']>0)*100:.2f}% | PnL=${df_tr5_a['net'].sum():+.2f}")
print(f"20K WFA Sim C  : Trades={len(df_tr20_c)} | WR={np.mean(df_tr20_c['net']>0)*100:.2f}% | PnL=${df_tr20_c['net'].sum():+.2f}")
print(f"Unseen 387b C  : Trades={len(df_tru_387)} | WR={np.mean(df_tru_387['net']>0)*100:.2f}% | PnL=${df_tru_387['net'].sum():+.2f} (bars={len(df_un387)})")
print(f"Unseen 339b C  : Trades={len(df_tru_339)} | WR={np.mean(df_tru_339['net']>0)*100:.2f}% | PnL=${df_tru_339['net'].sum():+.2f} (bars={len(df_un339)})")
print(f"Permutasi 5K x : Mean=${df_perm['Perm_Mean_USD'].iloc[0]:+.2f} | p-value={df_perm['Empirical_p_value'].iloc[0]:.4f} | Beats={df_perm['Observed_Beats_Pct'].iloc[0]:.1f}%")

assert len(df_tr5_c) == 288 and abs(float(df_tr5_c["net"].sum()) - 471.95) < 0.02
assert len(df_tr20_c) == 1262 and abs(float(df_tr20_c["net"].sum()) - 1663.93) < 0.02
assert len(df_tru_387) == 35 and abs(float(df_tru_387["net"].sum()) - 103.89) < 0.02
assert len(df_tru_339) == 28 and abs(float(df_tru_339["net"].sum()) - 60.53) < 0.02
print("\nSELURUH VERIFIKASI AUDIT CSV/TRADE OFFLINE LOLOS 100%.")
