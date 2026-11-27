# -*- coding: utf-8 -*-
"""
Scientific Control Test for SKRIPSI-V27:
Does SKRIPSI-V27 (LightGBM 97F) beat Random / Coin-Flip under IDENTICAL Money Management (Zone-SL + R:R 1:2.0)?
Also checks: Probability Calibration & Margin Monotonicity across 20K OOS & Paper 5K.
"""
import sys, time, warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import MetaTrader5 as mt5
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.metrics import roc_auc_score

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
import ref29_pro_engine as r29
from scratch.design_and_benchmark_v30 import fetch_rates, make_sym_labels_v27, sim_window, P_LGBM_M

assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
for s in ["XAUUSD", "DXY"]: mt5.symbol_select(s, True)
m_m15 = fetch_rates("XAUUSD", mt5.TIMEFRAME_M15, 75000)
m_h1  = fetch_rates("XAUUSD", mt5.TIMEFRAME_H1, 35000)
m_h4  = fetch_rates("XAUUSD", mt5.TIMEFRAME_H4, 12000)
m_dm15 = fetch_rates("DXY", mt5.TIMEFRAME_M15, 75000)
m_dh1  = fetch_rates("DXY", mt5.TIMEFRAME_H1, 35000)
m_dh4  = fetch_rates("DXY", mt5.TIMEFRAME_H4, 12000)
mt5.shutdown()

df_m15 = m_m15[m_m15.index <= m_m15.index[-2]].copy()
df_m15 = df_m15[df_m15.index >= max(df_m15.index[0], m_dm15.index[0])]
dxy_al = pd.merge_asof(
    pd.DataFrame({"time": df_m15.index}).sort_values("time"),
    m_dm15.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward",
).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

b_all, f113, _, _, atr_all = r29.extract_ref29_113_features(
    df_m15, df_h1=m_h1, df_h4=m_h4, df_dxy=dxy_al, df_dxy_h1=m_dh1, df_dxy_h4=m_dh4
)
f97 = f113[:97]
std_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
b = b_all.iloc[std_i:].copy()
atr_u = atr_all[std_i:].astype(float)
zb = b["Zone_SL_Buy_USD_V27"].values.astype(float)
zs = b["Zone_SL_Sell_USD_V27"].values.astype(float)
gk = b["GK_Vol_Ratio"].values.astype(float)
vr = b["VarRatio_4_16"].values.astype(float)
mtf = b["MTF_Trend_Align"].values.astype(float)
cl = b["close"].values.astype(float); hi = b["high"].values.astype(float); lo = b["low"].values.astype(float)

aug30_i = b.index.get_indexer([pd.Timestamp("2026-08-30 22:30:00")], method="bfill")[0]
sep06_i = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
folds = [("F1", sep06_i-15000, sep06_i-10000), ("F2", sep06_i-10000, sep06_i-5000), ("F3", sep06_i-5000, sep06_i), ("F4", sep06_i, sep06_i+5000)]

y3 = make_sym_labels_v27(cl, hi, lo, zb, zs, atr_u)
X97 = b[f97].values.astype(float)

# Fit V27 4-fold + Paper 5K
p20_idx, p20_pb, p20_ps, p20_y = [], [], [], []
v27_pnls = []; v27_nets = []
for fn, fs, fe in folds:
    tr = np.arange(0, fs - 96); te = np.arange(fs, fe)
    clf = LGBMClassifier(**P_LGBM_M).fit(X97[tr], y3[tr])
    pr = clf.predict_proba(X97[te])
    p20_idx.append(te); p20_pb.append(pr[:, 1]); p20_ps.append(pr[:, 2]); p20_y.append(y3[te])
    r = sim_window(te, pr[:, 1], pr[:, 2], cl, hi, lo, hi, lo, zb, zs, atr_u, vr, mtf, gk, b.index, mode="v27", em=0.08, gk_min=0.70, dyn_rr=False, cds=0)
    v27_pnls.append(r["PnL"]); v27_nets.append(r["nets"])

idx20 = np.concatenate(p20_idx); pb20 = np.concatenate(p20_pb); ps20 = np.concatenate(p20_ps); y20 = np.concatenate(p20_y)
p3_20 = np.column_stack([np.maximum(0.0, 1.0 - pb20 - ps20), pb20, ps20])
msk20 = np.isin(y20, [1, 2])
dir_auc_20 = roc_auc_score((y20[msk20] == 1).astype(int), pb20[msk20] / np.maximum(pb20[msk20] + ps20[msk20], 1e-9))

# Calibration / Margin Monotonicity on 20K OOS (label-level TP-First precision at bar i)
print(f"[1] 20K OOS Classification (N=20,000):")
print(f"    Dir-AUC (BUY vs SELL) = {dir_auc_20:.4f} (Random = 0.5000)")
print("    Margin Bin Calibration (Raw Bar Labels on 20K OOS, R:R 1:2.0):")
margin = np.abs(pb20 - ps20)
pred_dir = np.where(pb20 > ps20, 1, 2)
for lo_m, hi_m in [(0.00, 0.04), (0.04, 0.08), (0.08, 0.12), (0.12, 0.20), (0.20, 1.00)]:
    m = (margin >= lo_m) & (margin < hi_m) & (gk[idx20] >= 0.70)
    if m.sum() == 0: continue
    tp_rate = np.mean(y20[m] == pred_dir[m]) * 100.0
    opp_rate = np.mean(y20[m] == (3 - pred_dir[m])) * 100.0
    print(f"      Margin [{lo_m:.2f}, {hi_m:.2f}) & GK>=0.70 | bars={m.sum():5d} | Pure TP-First HitRate={tp_rate:5.2f}% | Opp-Win={opp_rate:5.2f}%")

# Control Test: 50x Random Coin-Flip with IDENTICAL R:R 1:2.0, Zone-SL, GK>=0.70, and ~same trade rate!
# In V27 (em=0.08, gk>=0.70), let's see trade rate & compare against 50 random seeds
cat27 = np.concatenate(v27_nets)
print(f"\n[2] SKRIPSI-V27 (97F, em=0.08, GK>=0.70) 20K OOS: Tr={len(cat27)} WR={100*np.mean(cat27>0):.2f}% PnL=${cat27.sum():+.2f} Folds={[round(x,1) for x in v27_pnls]}")

rng = np.random.default_rng(42)
cov_rate = float(np.mean((margin >= 0.08) & (gk[idx20] >= 0.70)))
rand_pnls, rand_wrs = [], []
for seed in range(50):
    u = rng.random(len(idx20))
    # Random BUY or SELL at identical coverage rate cov_rate
    r_pb = np.where(u < cov_rate * 0.5, 0.60, 0.20)
    r_ps = np.where((u >= cov_rate * 0.5) & (u < cov_rate), 0.60, 0.20)
    rr_nets = []
    for f_k, (fn, fs, fe) in enumerate(folds):
        sl_ = slice(f_k * 5000, (f_k + 1) * 5000)
        r = sim_window(idx20[sl_], r_pb[sl_], r_ps[sl_], cl, hi, lo, hi, lo, zb, zs, atr_u, vr, mtf, gk, b.index, mode="v27", em=0.08, gk_min=0.70, dyn_rr=False, cds=0)
        rr_nets.append(r["nets"])
    rcat = np.concatenate(rr_nets)
    rand_pnls.append(float(rcat.sum()))
    rand_wrs.append(float(100 * np.mean(rcat > 0)))

# Also test Always-BUY and Always-SELL with identical R:R 1:2.0 + GK>=0.70!
r_buy = sim_window(idx20, np.full(len(idx20), 0.60), np.full(len(idx20), 0.20), cl, hi, lo, hi, lo, zb, zs, atr_u, vr, mtf, gk, b.index, mode="v27", em=0.08, gk_min=0.70, dyn_rr=False, cds=0)
r_sel = sim_window(idx20, np.full(len(idx20), 0.20), np.full(len(idx20), 0.60), cl, hi, lo, hi, lo, zb, zs, atr_u, vr, mtf, gk, b.index, mode="v27", em=0.08, gk_min=0.70, dyn_rr=False, cds=0)

print(f"    50x Random Coin-Flip (IDENTICAL R:R 1:2.0 + Zone-SL + GK>=0.70 + same coverage {cov_rate*100:.1f}%):")
print(f"      Mean PnL=${np.mean(rand_pnls):+.2f} | Median PnL=${np.median(rand_pnls):+.2f} | Mean WR={np.mean(rand_wrs):.2f}% | P(Rand >= V27)={100*np.mean(np.array(rand_pnls)>=cat27.sum()):.1f}%")
print(f"    Always-BUY  (IDENTICAL R:R 1:2.0): Tr={r_buy['Tr']} WR={r_buy['WR']}% PnL=${r_buy['PnL']:+.2f} DD=${r_buy['DD']:.2f}")
print(f"    Always-SELL (IDENTICAL R:R 1:2.0): Tr={r_sel['Tr']} WR={r_sel['WR']}% PnL=${r_sel['PnL']:+.2f} DD=${r_sel['DD']:.2f}")
