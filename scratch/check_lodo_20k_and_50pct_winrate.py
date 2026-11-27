# -*- coding: utf-8 -*-
"""
1. 20,000-Bar (4-Fold) LODO Ablation for Thesis Defense (SKRIPSI-V27 97F 3-Class AND Pure LGBM Dual Binary 97F/117F).
2. Symmetric 1:1 vs Asymmetric R:R 1:1.5 / 1:2.0 Win Rate Comparison on the SAME models (explaining why 36% at 1:2 == >50% at 1:1, and how Hedge Fund 51-55% is measured!).
"""
import sys, time, warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import MetaTrader5 as mt5
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.metrics import roc_auc_score, f1_score

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
import ref29_pro_engine as r29
import ref30_pro_engine as r30
from scratch.design_and_benchmark_v30 import fetch_rates, make_sym_labels_v27, make_bin_labels, P_LGBM_M, P_BIN, H_MAX

t0 = time.time()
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

b_all, f117, sb_all, ss_all, atr_all = r30.extract_ref30_117_features(
    df_m15, df_h1=m_h1, df_h4=m_h4, df_dxy=dxy_al, df_dxy_h1=m_dh1, df_dxy_h4=m_dh4
)
f97 = f117[:97]
std_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
b = b_all.iloc[std_i:].copy()
sb_b1 = sb_all[std_i:].astype(float); ss_b1 = ss_all[std_i:].astype(float); atr_u = atr_all[std_i:].astype(float)
zb = b["Zone_SL_Buy_USD_V27"].values.astype(float); zs = b["Zone_SL_Sell_USD_V27"].values.astype(float)
gk = b["GK_Vol_Ratio"].values.astype(float)
cl = b["close"].values.astype(float); hi = b["high"].values.astype(float); lo = b["low"].values.astype(float)
sep06_i = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
folds = [("F1", sep06_i-15000, sep06_i-10000), ("F2", sep06_i-10000, sep06_i-5000), ("F3", sep06_i-5000, sep06_i), ("F4", sep06_i, sep06_i+5000)]

y3_v27 = make_sym_labels_v27(cl, hi, lo, zb, zs, atr_u)
tb_b1 = np.maximum(sb_b1 * 1.5, atr_u); ts_b1 = np.maximum(ss_b1 * 1.5, atr_u)
yb_b1, ys_b1 = make_bin_labels(cl, hi, lo, sb_b1, ss_b1, tb_b1, ts_b1)
# Also symmetric 1:1 binary labels using B1 SL (sd_b = sb_b1, td_b = sb_b1)
yb_11, ys_11 = make_bin_labels(cl, hi, lo, sb_b1, ss_b1, sb_b1, ss_b1)

def sim_rr_override(idx20, pb20, ps20, rr_mult, em=0.05, tb=0.0, ts=0.0, gk_min=0.0, use_b1=True, cds=2):
    nets = []; n_tp = 0; n_sl = 0; i = 0; n = len(idx20); st_d = 0; st_c = 0; last_l = -999
    while i < n - 1:
        g_i = int(idx20[i]); pb = pb20[i]; ps = ps20[i]; diff = pb - ps
        if gk[g_i] < gk_min: i += 1; continue
        if diff >= em and pb >= tb: s = 1
        elif -diff >= em and ps >= ts: s = -1
        else: i += 1; continue
        if cds > 0 and s == st_d and st_c >= cds and (i - last_l) < 6: i += 1; continue
        sd = float(sb_b1[g_i] if s == 1 else ss_b1[g_i]) if use_b1 else float(zb[g_i] if s == 1 else zs[g_i])
        td = sd * rr_mult
        en = cl[g_i]; ex = min(g_i + H_MAX, len(cl) - 1)
        rp = (cl[ex] - en) if s == 1 else (en - cl[ex]); rsn = "TIME"
        for j in range(g_i + 1, min(g_i + H_MAX + 1, len(cl))):
            fav = (hi[j] - en) if s == 1 else (en - lo[j])
            adv = (lo[j] - en) if s == 1 else (en - hi[j])
            if adv <= -sd: rp = -sd; ex = j; rsn = "SL"; break
            if fav >= td:  rp = td;  ex = j; rsn = "TP"; break
        net = rp - 0.35
        nets.append(net)
        if rsn == "TP": n_tp += 1
        elif rsn == "SL": n_sl += 1
        if net <= 0: st_c = (st_c + 1) if st_d == s else 1; st_d = s; last_l = ex - int(idx20[0])
        else: st_d = 0; st_c = 0
        i = max((ex - int(idx20[0])) + 1, i + 1)
    arr = np.array(nets, dtype=float)
    if len(arr) == 0: return dict(Tr=0, WR_tp=0.0, WR_net=0.0, PnL=0.0, PF=0.0, DD=0.0)
    gw = float(arr[arr > 0].sum()); gl = float(-arr[arr <= 0].sum())
    eq = np.cumsum(arr); pk = np.maximum(0.0, np.maximum.accumulate(eq))
    return dict(
        Tr=len(arr), WR_tp=round(100.0 * n_tp / len(arr), 2), WR_net=round(100.0 * np.mean(arr > 0), 2),
        PnL=round(float(arr.sum()), 2), PF=round(gw / max(gl, 1e-9), 2), DD=round(float(np.max(np.maximum(0.0, pk - eq))), 2)
    )

# ==============================================================================
# PART 1: 20K OOS LODO ABLATION ON SKRIPSI-V27 (97F 3-Class)
# ==============================================================================
print("=== [PART 1] 20K OOS LODO ABLATION: SKRIPSI-V27 (97F 3-Class, em=0.08, GK>=0.70, RR 1:2) ===", flush=True)
DOMS_97 = {
    "All_97F (SKRIPSI-V27)": [],
    "Tanpa DXY_12F":         list(r29.NEW_DXY_12_COLS),
    "Tanpa MTF_H1_H4":       [c for c in f97 if any(k in c for k in ["H1_", "H4_", "MTF_", "HTF_", "Weekly_", "24H_", "Dist_PDH", "Dist_PDL"])],
    "Tanpa Makro_Sesi":      [c for c in f97 if any(k in c for k in ["Macro_", "Hour_", "Day_", "VWAP_Session", "Dist_Asia_"])],
    "Tanpa SMC_Geom_Vol":    [c for c in f97 if c not in r29.NEW_DXY_12_COLS and not any(k in c for k in ["H1_", "H4_", "MTF_", "HTF_", "Weekly_", "24H_", "Dist_PDH", "Dist_PDL", "Macro_", "Hour_", "Day_", "VWAP_Session", "Dist_Asia_"])],
}

v27_idx, v27_pb, v27_ps = None, None, None
for dname, drops in DOMS_97.items():
    sub = [c for c in f97 if c not in set(drops)]
    Xm = b[sub].values.astype(float)
    i_l, pb_l, ps_l, y_l, p3_l = [], [], [], [], []
    for fn, fs, fe in folds:
        tr = np.arange(0, fs - 96); te = np.arange(fs, fe)
        clf = LGBMClassifier(**P_LGBM_M).fit(Xm[tr], y3_v27[tr])
        pr = clf.predict_proba(Xm[te])
        i_l.append(te); pb_l.append(pr[:, 1]); ps_l.append(pr[:, 2]); y_l.append(y3_v27[te]); p3_l.append(pr)
    i20 = np.concatenate(i_l); pb20 = np.concatenate(pb_l); ps20 = np.concatenate(ps_l); y20 = np.concatenate(y_l); p320 = np.vstack(p3_l)
    msk = np.isin(y20, [1, 2])
    dir_auc = roc_auc_score((y20[msk] == 1).astype(int), pb20[msk] / np.maximum(pb20[msk] + ps20[msk], 1e-9))
    f1m = f1_score(y20, np.argmax(p320, axis=1), average="macro") * 100.0
    sim = sim_rr_override(i20, pb20, ps20, 2.0, em=0.08, gk_min=0.70, use_b1=False, cds=0)
    print(f"  {dname:24s} ({len(sub):2d}F) | Dir-AUC={dir_auc:.4f} | F1={f1m:.2f}% | Tr={sim['Tr']} WR={sim['WR_net']}% PnL=${sim['PnL']:+8.2f} PF={sim['PF']} DD=${sim['DD']:.2f}", flush=True)
    if "All_97F" in dname: v27_idx, v27_pb, v27_ps = i20, pb20, ps20

# ==============================================================================
# PART 2: 20K OOS LODO ABLATION ON DUAL BINARY 117F (V30)
# ==============================================================================
print("\n=== [PART 2] 20K OOS LODO ABLATION: Pure LGBM Dual Binary 117F (V30, B1 RR1.5) ===", flush=True)
DOMS_117 = {
    "All_117F (PRO-V30)":    [],
    "Tanpa OR_LdnNY_4F":     list(r30.PRO_V30_EXTRA_4_COLS),
    "Tanpa DXY_12F":         list(r29.NEW_DXY_12_COLS),
    "Tanpa MTF_H1_H4":       [c for c in f117 if any(k in c for k in ["H1_", "H4_", "MTF_", "HTF_", "Weekly_", "24H_", "Dist_PDH", "Dist_PDL"])],
    "Tanpa Makro_Sesi":      [c for c in f117 if any(k in c for k in ["Macro_", "Hour_", "Day_", "VWAP_Session", "Dist_Asia_", "PRO_LDN", "PRO_NY", "PRO_Hour", "V30_Dist"])],
}

v30_idx, v30_pb, v30_ps = None, None, None
for dname, drops in DOMS_117.items():
    sub = [c for c in f117 if c not in set(drops)]
    Xm = b[sub].values.astype(float)
    i_l, pb_l, ps_l, yb_l, ys_l = [], [], [], [], []
    for fn, fs, fe in folds:
        tr = np.arange(0, fs - 96); te = np.arange(fs, fe)
        cb = LGBMClassifier(**P_BIN).fit(Xm[tr], yb_b1[tr]); cs = LGBMClassifier(**P_BIN).fit(Xm[tr], ys_b1[tr])
        i_l.append(te); pb_l.append(cb.predict_proba(Xm[te])[:, 1]); ps_l.append(cs.predict_proba(Xm[te])[:, 1])
        yb_l.append(yb_b1[te]); ys_l.append(ys_b1[te])
    i20 = np.concatenate(i_l); pb20 = np.concatenate(pb_l); ps20 = np.concatenate(ps_l)
    auc_b = roc_auc_score(np.concatenate(yb_l), pb20); auc_s = roc_auc_score(np.concatenate(ys_l), ps20)
    sim = sim_rr_override(i20, pb20, ps20, 1.5, em=0.05, tb=0.36, ts=0.35, use_b1=True, cds=2)
    print(f"  {dname:24s} ({len(sub):3d}F) | AUC_B={auc_b:.4f} AUC_S={auc_s:.4f} | Tr={sim['Tr']} WR_TP={sim['WR_tp']}% (Net {sim['WR_net']}%) PnL=${sim['PnL']:+8.2f} PF={sim['PF']} DD=${sim['DD']:.2f}", flush=True)
    if "All_117F" in dname: v30_idx, v30_pb, v30_ps = i20, pb20, ps20

# ==============================================================================
# PART 3: WHY 36% AT 1:2 == >52% AT SYMMETRIC 1:1! (EXACT SAME MODELS ON 20K OOS)
# ==============================================================================
print("\n=== [PART 3] SAME MODELS ON SYMMETRIC R:R 1:1 (TP=SL, Random=50%) vs 1:1.25 vs 1:1.5 vs 1:2.0 ===", flush=True)
print("  [A] SKRIPSI-V27 (97F 3-Class):", flush=True)
for rr_m, em_v in [(2.0, 0.08), (1.5, 0.08), (1.0, 0.08), (1.0, 0.14)]:
    r = sim_rr_override(v27_idx, v27_pb, v27_ps, rr_m, em=em_v, gk_min=0.70, use_b1=False, cds=0)
    print(f"    RR 1:{rr_m:<3} em>={em_v:.2f} | Tr={r['Tr']:4d} | WR_TP={r['WR_tp']:5.2f}% | WR_Net={r['WR_net']:5.2f}% | PnL=${r['PnL']:+8.2f} | PF={r['PF']} | DD=${r['DD']:.2f}", flush=True)

print("  [B] PRO-V30-117F (Dual Binary):", flush=True)
for rr_m, em_v, t_v in [(1.5, 0.05, 0.36), (1.25, 0.05, 0.36), (1.0, 0.05, 0.36), (1.0, 0.10, 0.38)]:
    r = sim_rr_override(v30_idx, v30_pb, v30_ps, rr_m, em=em_v, tb=t_v, ts=t_v-0.01, use_b1=True, cds=2)
    print(f"    RR 1:{rr_m:<4} em>={em_v:.2f} p>={t_v:.2f} | Tr={r['Tr']:4d} | WR_TP={r['WR_tp']:5.2f}% | WR_Net={r['WR_net']:5.2f}% | PnL=${r['PnL']:+8.2f} | PF={r['PF']} | DD=${r['DD']:.2f}", flush=True)

# Train Dual Binary directly on Symmetric 1:1 target (117F) to see pure 1:1 peak WR!
i_l, pb_l, ps_l = [], [], []
X117 = b[f117].values.astype(float)
for fn, fs, fe in folds:
    tr = np.arange(0, fs - 96); te = np.arange(fs, fe)
    cb = LGBMClassifier(**P_BIN).fit(X117[tr], yb_11[tr]); cs = LGBMClassifier(**P_BIN).fit(X117[tr], ys_11[tr])
    i_l.append(te); pb_l.append(cb.predict_proba(X117[te])[:, 1]); ps_l.append(cs.predict_proba(X117[te])[:, 1])
i20_11, pb20_11, ps20_11 = np.concatenate(i_l), np.concatenate(pb_l), np.concatenate(ps_l)
print("  [C] Dual Binary 117F Trained Directly on Symmetric 1:1 Barrier (Random=50%):", flush=True)
for em_v, t_v in [(0.04, 0.50), (0.06, 0.52), (0.08, 0.54), (0.10, 0.56)]:
    r = sim_rr_override(i20_11, pb20_11, ps20_11, 1.0, em=em_v, tb=t_v, ts=t_v, use_b1=True, cds=2)
    print(f"    RR 1:1.0 em>={em_v:.2f} p>={t_v:.2f} | Tr={r['Tr']:4d} | WR_TP={r['WR_tp']:5.2f}% | WR_Net={r['WR_net']:5.2f}% | PnL=${r['PnL']:+8.2f} | PF={r['PF']} | DD=${r['DD']:.2f}", flush=True)

print(f"\nDone in {time.time()-t0:.1f}s.", flush=True)
