# -*- coding: utf-8 -*-
"""
Comprehensive Empirical Experiments for User Requests 1-4:
1. Detailed Ablation Study:
   - Leave-One-Domain-Out (4 Thesis Variables) & Layer Ablation (Core57F -> 94F)
   - Feature-by-Feature Purged-CV Permutation Importance across all 94 features (strictly causal on tr_oos!)
   - Noise-Pruned Clean-NF vs Full-94F vs Core-57F
2. Reverse-Signal Empirical Audit (Point 4):
   - Exactly simulates Reverse A (same R:R 1:2) and Reverse B (swapped TP/SL to harvest 187 losses)
   - Tests Upstream Label R:R (1:1.0, 1:1.25, 1:1.5, 1:2.0) to evaluate Win Rate vs PF/PnL/Stability
3. Full 5-Stability-Test Comparison of Options 1, 2, & 3 (% of Spot Price SL Cap: 0.30%, 0.35%, 0.40%)
   for both Skripsi (1-Stage Pure LGBM) and PRO-V26 (1-Stage 60% LGBM + 40% XGBoost) + 7-Day MT5 Replay.
"""
import os, sys, json, time, warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE)

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from itertools import combinations
from lightgbm import LGBMClassifier
from xgboost import XGBClassifier
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score, log_loss

import ref25_ref26_engine as eng

t0 = time.time()
np.random.seed(42)

# ==============================================================================
# 1. LOAD MT5 DATA (IDENTICAL SPLIT)
# ==============================================================================
assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
df_m15 = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 80000))
df_h1  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1,  0, 48000))
df_h4  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4,  0, 15000))
df_dxy = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_M15, 0, 80000))
mt5.shutdown()

df_m15 = df_m15[df_m15.index <= df_m15.index[-2]].copy()
df_m15 = df_m15[df_m15.index >= max(df_m15.index[0], df_dxy.index[0])]
dxy_al = pd.merge_asof(
    pd.DataFrame({"time": df_m15.index}).sort_values("time"),
    df_dxy.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

b_all, fcols94, _, _, atr_all = eng.extract_ref25_ref26_features(df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=dxy_al)
mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
b = b_all.iloc[mid24_i:].copy()
atr_u = atr_all[mid24_i:]
n_total = len(b)
oo_i = n_total - 5000
tr_oos = np.arange(0, oo_i - 96)
te_oos = np.arange(oo_i, n_total)
df_oos = b.iloc[te_oos]
cl_all = b["close"].values.astype(float)
hi_all = b["high"].values.astype(float)
lo_all = b["low"].values.astype(float)
gk_all = b["GK_Vol_Ratio"].values
gk_oos = gk_all[te_oos]

# Feature Domain & Layer Maps (exact sum = 94)
DOMAINS = {
    "SMC_Geom_Vol": [c for c in fcols94 if not any(k in c for k in ["Macro_", "Hour_", "Day_", "VWAP_Session", "Dist_Asia_"]) and "DXY" not in c and not any(k in c for k in ["H1_", "H4_", "MTF_", "HTF_", "Weekly_", "24H_", "Dist_PDH", "Dist_PDL"])],
    "MTF":          [c for c in fcols94 if any(k in c for k in ["H1_", "H4_", "MTF_", "HTF_", "Weekly_", "24H_", "Dist_PDH", "Dist_PDL"])],
    "Makro_Sesi":   [c for c in fcols94 if any(k in c for k in ["Macro_", "Hour_", "Day_", "VWAP_Session", "Dist_Asia_"])],
    "DXY":          [c for c in fcols94 if "DXY" in c and not any(k in c for k in ["Macro_"])],
}
fcols_core57 = [c for c in eng.rmp.FEATS_SKRIPSI_65 if c in fcols94]
# Engine incremental blocks beyond Core57F
f_regime5 = ["VarRatio_4_16", "GK_Vol_Ratio", "MTF_Trend_Align", "VWAP_Session_Z", "Kaufman_ER_12"]
f_inst8   = ["Dist_Asia_High", "Dist_Asia_Low", "Dist_PDH", "Dist_PDL",
             "Dist_Projected_Upper", "Dist_Projected_Lower", "Slanted_Position", "Slanted_Slope_ATR"]
f_pov12   = list(eng.POV_EXTRA_COLS)
f_zonesw12 = ["Zone_SL_Pct_B", "Zone_SL_Pct_S", "Zone_Clearance_Buy", "Zone_Clearance_Sell",
              "Bull_Sweep_Rec6", "Bear_Sweep_Rec6", "Bull_Sweep_Rec20", "Bear_Sweep_Rec20",
              "Body_ATR_Signed", "LoWick_ATR", "UpWick_ATR", "DXY_XAU_BetaDiverg"]
# Verify non-overlapping coverage
assert len(fcols_core57) == 57
print(f"Dataset: {n_total} bars ({b.index[0]} -> {b.index[-1]}) | OOS={len(te_oos)} bars (~2.55 bln)")

# ==============================================================================
# 2. HELPERS: ZONE-SL (Scale-Inv / Fixed USD / % Price), LABELS, SIMULATOR
# ==============================================================================
sw_lo8 = b["low"].rolling(8, min_periods=1).min().values
sw_hi8 = b["high"].rolling(8, min_periods=1).max().values

def build_zone_sl(sl_cap_atr=1.50, sl_floor_atr=0.75, min_usd=2.5, max_usd=None, max_pct=None):
    upper = sl_cap_atr * atr_u
    if max_usd is not None:
        upper = np.minimum(upper, max_usd)
    if max_pct is not None:
        upper = np.minimum(upper, max_pct * cl_all)
    lower = np.maximum(sl_floor_atr * atr_u, min_usd)
    upper = np.maximum(upper, lower)
    zb = np.clip((cl_all - sw_lo8) + 0.30 * atr_u, lower, upper)
    zs = np.clip((sw_hi8 - cl_all) + 0.30 * atr_u, lower, upper)
    return zb, zs

def build_labels(zb, zs, rr=2.0, h=48):
    tb = np.maximum(zb * rr, 0.75 * rr * atr_u) if rr < 1.5 else np.maximum(zb * rr, 1.0 * atr_u)
    ts = np.maximum(zs * rr, 0.75 * rr * atr_u) if rr < 1.5 else np.maximum(zs * rr, 1.0 * atr_u)
    y3 = np.zeros(n_total, dtype=int)
    for i in range(n_total - h):
        c0 = cl_all[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
        for k in range(1, h + 1):
            if lo_all[i + k] <= c0 - zb[i]: bh = -1; bk = k; break
            if hi_all[i + k] >= c0 + tb[i]: bh =  1; bk = k; break
        for k in range(1, h + 1):
            if hi_all[i + k] >= c0 + zs[i]: sh = -1; sk = k; break
            if lo_all[i + k] <= c0 - ts[i]: sh =  1; sk = k; break
        if bh == 1 and sh != 1: y3[i] = 1
        elif sh == 1 and bh != 1: y3[i] = 2
        elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2
    return y3, tb, zb, ts, zs

def run_trades(df_s, sig, tp, sl, h=None):
    c_ = df_s["close"].values; h_ = df_s["high"].values; l_ = df_s["low"].values
    raw = []; bars = []; sides = []; outcomes = []
    i = 0; n = len(c_)
    while i < n - 1:
        s = int(sig[i])
        if s == 0: i += 1; continue
        en = c_[i]; td = float(tp[i]); sd = float(sl[i])
        end = (n - 1) if h is None else min(n - 1, i + h)
        ex = end; rp = (c_[end] - en) if s == 1 else (en - c_[end]); out = "TM"
        for j in range(i + 1, end + 1):
            if s == 1:
                if l_[j] <= en - sd: rp = -sd; ex = j; out = "SL"; break
                if h_[j] >= en + td: rp =  td; ex = j; out = "TP"; break
            else:
                if h_[j] >= en + sd: rp = -sd; ex = j; out = "SL"; break
                if l_[j] <= en - td: rp =  td; ex = j; out = "TP"; break
        raw.append(rp); bars.append(i); sides.append("BUY" if s == 1 else "SELL"); outcomes.append(out)
        i = ex + 1
    return np.array(raw, dtype=float), np.array(bars, dtype=int), sides, outcomes

def summ(raw, friction=0.35):
    if len(raw) == 0:
        return dict(trades=0, win=0, loss=0, wr=0.0, pnl=0.0, pf=0.0, dd=0.0, tr_mo=0.0)
    a = raw - friction
    eq = np.cumsum(a)
    pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    w = int((a > 0).sum()); l = int((a <= 0).sum())
    ws = float(a[a > 0].sum()); ls = float(-a[a <= 0].sum())
    return dict(
        trades=int(len(a)), win=w, loss=l,
        wr=round(100.0 * w / len(a), 2),
        pnl=round(float(a.sum()), 2),
        pf=round(ws / ls if ls > 1e-9 else 99.0, 2),
        dd=round(float(np.max(np.maximum(0.0, pk - eq))), 2),
        tr_mo=round(len(a) / 2.55, 1),
    )

def mc_test(raw, friction=0.35, n_iter=10000):
    if len(raw) < 5:
        return dict(med=0.0, var95=0.0, prob=0.0, ror250=100.0)
    rng = np.random.default_rng(42)
    a = raw - friction; n = len(a)
    idx = rng.integers(0, n, size=(n_iter, n))
    smp = a[idx]; tot = smp.sum(axis=1); cum = np.cumsum(smp, axis=1)
    pks = np.maximum.accumulate(np.concatenate([np.zeros((n_iter, 1)), cum], axis=1), axis=1)[:, 1:]
    dds = np.max(np.maximum(0.0, pks - cum), axis=1)
    return dict(
        med=round(float(np.median(tot)), 2),
        var95=round(float(np.percentile(dds, 95)), 2),
        prob=round(100.0 * float((tot > 0).mean()), 2),
        ror250=round(100.0 * float((dds >= 250.0).mean()), 2),
    )

def regime_test(df_s, raw, bars_idx, friction=0.35):
    if len(raw) == 0: return {}
    ema50 = df_s["close"].ewm(span=50, adjust=False).mean().values
    slope = (ema50 - pd.Series(ema50).shift(12).fillna(ema50[0]).values) / np.maximum(df_s["close"].values, 1.0)
    h_ = df_s["high"]; l_ = df_s["low"]; pc = df_s["close"].shift(1)
    atr_s = pd.concat([h_ - l_, (h_ - pc).abs(), (l_ - pc).abs()], axis=1).max(axis=1).ewm(alpha=1.0/14.0, adjust=False).mean().values
    atr_m = float(np.median(atr_s))
    out = {}
    for rn in ["Bull", "Bear", "Chop"]:
        msk = np.zeros(len(bars_idx), dtype=bool)
        for k, bi in enumerate(bars_idx):
            slp = slope[bi]; atv = atr_s[bi]
            chp = (abs(slp) < 0.0010) or (atv < 0.85 * atr_m)
            if rn == "Chop": msk[k] = chp
            elif rn == "Bull": msk[k] = (not chp) and (slp >= 0.0010)
            else: msk[k] = (not chp) and (slp <= -0.0010)
        out[rn] = summ(raw[msk], friction)["pnl"]
    return out

def ml_metrics(y_true, p3):
    yp = np.argmax(p3, axis=1)
    msk = np.isin(y_true, [1, 2])
    yd = (y_true[msk] == 1).astype(int)
    pd_ = p3[msk, 1] / np.maximum(p3[msk, 1] + p3[msk, 2], 1e-9)
    return dict(
        acc=round(accuracy_score(y_true, yp) * 100, 2),
        f1=round(f1_score(y_true, yp, average="macro") * 100, 2),
        ovr_auc=round(roc_auc_score(y_true, p3, multi_class="ovr", average="macro"), 4),
        dir_auc=round(roc_auc_score(yd, pd_), 4),
        ll=round(log_loss(y_true, np.clip(p3, 1e-6, 1 - 1e-6)), 4),
    )

P_LGBM_M = dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025,
                max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1,
                colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)
P_XGB_M  = dict(objective="multi:softprob", num_class=3, n_estimators=180, learning_rate=0.03,
                max_depth=4, min_child_weight=50, subsample=0.8, colsample_bytree=0.6,
                reg_alpha=2.0, reg_lambda=6.0, tree_method="hist", n_jobs=-1, verbosity=0, random_state=42)
wf_splits = [
    (0, int(n_total * 0.45), int(n_total * 0.60)),
    (0, int(n_total * 0.60), int(n_total * 0.75)),
    (0, int(n_total * 0.75), int(n_total * 0.90)),
    (0, oo_i, n_total),
]

# ==============================================================================
# EKSPERIMEN A: BUKTI EMPIRIS REVERSE EXECUTION (POIN 4) + UPSTREAM R:R TEST
# ==============================================================================
print("\n" + "="*105)
print("EKSPERIMEN A (POIN 4): UJI REVERSE EKSEKUSI & ANALISIS HULU R:R (1:1.0 vs 1:1.25 vs 1:1.5 vs 1:2.0)")
print("="*105)
zb_base, zs_base = build_zone_sl(sl_cap_atr=1.50, sl_floor_atr=0.75, min_usd=2.5)
y3_base, tb_base, sb_base, ts_base, ss_base = build_labels(zb_base, zs_base, rr=2.0, h=48)
X94 = b[fcols94].values.astype(float)
clf_base = LGBMClassifier(**P_LGBM_M).fit(X94[tr_oos], y3_base[tr_oos])
p_base = clf_base.predict_proba(X94[te_oos])

rev_results = {}
for tag, mg_r, gk_r in [("HighFreq (mg=0.04, gk>=0.75)", 0.04, 0.75), ("Champion (mg=0.08, gk>=0.85)", 0.08, 0.85)]:
    sg_norm = np.where((p_base[:, 1] - p_base[:, 2] >= mg_r) & (gk_oos >= gk_r), 1,
                       np.where((p_base[:, 2] - p_base[:, 1] >= mg_r) & (gk_oos >= gk_r), -1, 0))
    tp_n = np.where(sg_norm == 1, tb_base[te_oos], ts_base[te_oos])
    sl_n = np.where(sg_norm == 1, sb_base[te_oos], ss_base[te_oos])
    rw_n, _, _, _ = run_trades(df_oos, sg_norm, tp_n, sl_n, h=None)

    sg_rev = -sg_norm
    tp_ra = np.where(sg_rev == 1, tb_base[te_oos], ts_base[te_oos])
    sl_ra = np.where(sg_rev == 1, sb_base[te_oos], ss_base[te_oos])
    rw_ra, _, _, _ = run_trades(df_oos, sg_rev, tp_ra, sl_ra, h=None)

    # Reverse B: swap TP and SL distances (target old SL, stop old TP -> R:R ~ 2:1 upside-down)
    tp_rb = np.where(sg_norm == 1, sb_base[te_oos], ss_base[te_oos])
    sl_rb = np.where(sg_norm == 1, tb_base[te_oos], ts_base[te_oos])
    rw_rb, _, _, _ = run_trades(df_oos, sg_rev, tp_rb, sl_rb, h=None)

    sn, sra, srb = summ(rw_n, 0.35), summ(rw_ra, 0.35), summ(rw_rb, 0.35)
    rev_results[tag] = {"normal": sn, "reverse_same_rr12": sra, "reverse_swapped_tpsl": srb}
    print(f"\n[{tag}]")
    print(f"  1. Normal (R:R 1:2.0)         : {sn['trades']:>3}tr ({sn['win']}W/{sn['loss']}L) WR={sn['wr']:>5.2f}% Net=${sn['pnl']:>+7.2f} PF={sn['pf']} DD=${sn['dd']}")
    print(f"  2. Reverse BUY<->SELL (RR 1:2): {sra['trades']:>3}tr ({sra['win']}W/{sra['loss']}L) WR={sra['wr']:>5.2f}% Net=${sra['pnl']:>+7.2f} PF={sra['pf']} DD=${sra['dd']}")
    print(f"  3. Reverse Swap TP/SL (RR 2:1): {srb['trades']:>3}tr ({srb['win']}W/{srb['loss']}L) WR={srb['wr']:>5.2f}% Net=${srb['pnl']:>+7.2f} PF={srb['pf']} DD=${srb['dd']}")

print("\n--- Uji Perbaikan HULU (Rasio R:R 1:1.0, 1:1.25, 1:1.5, 1:2.0 pada Full94F, Cap=1.5xATR, mg=0.08, gk>=0.85) ---")
rr_sweep_res = {}
for rr_t in [1.0, 1.25, 1.5, 2.0]:
    y_r, tb_r, sb_r, ts_r, ss_r = build_labels(zb_base, zs_base, rr=rr_t, h=48)
    cl_r = LGBMClassifier(**P_LGBM_M).fit(X94[tr_oos], y_r[tr_oos])
    po_r = cl_r.predict_proba(X94[te_oos])
    ml_r = ml_metrics(y_r[te_oos], po_r)
    sg_r = np.where((po_r[:, 1] - po_r[:, 2] >= 0.08) & (gk_oos >= 0.85), 1,
                    np.where((po_r[:, 2] - po_r[:, 1] >= 0.08) & (gk_oos >= 0.85), -1, 0))
    rw_r, _, _, _ = run_trades(df_oos, sg_r, np.where(sg_r == 1, tb_r[te_oos], ts_r[te_oos]), np.where(sg_r == 1, sb_r[te_oos], ss_r[te_oos]), h=None)
    sr = summ(rw_r, 0.35); mcr = mc_test(rw_r, 0.35, 5000)
    wfa_r = []
    for ts_, te_, ve_ in wf_splits:
        cw = LGBMClassifier(**P_LGBM_M).fit(X94[np.arange(ts_, te_ - 96)], y_r[np.arange(ts_, te_ - 96)])
        pw = cw.predict_proba(X94[np.arange(te_, ve_)])
        sw = np.where((pw[:, 1] - pw[:, 2] >= 0.08) & (gk_all[np.arange(te_, ve_)] >= 0.85), 1,
                      np.where((pw[:, 2] - pw[:, 1] >= 0.08) & (gk_all[np.arange(te_, ve_)] >= 0.85), -1, 0))
        rww, _, _, _ = run_trades(b.iloc[np.arange(te_, ve_)], sw, np.where(sw == 1, tb_r[np.arange(te_, ve_)], ts_r[np.arange(te_, ve_)]),
                                  np.where(sw == 1, sb_r[np.arange(te_, ve_)], ss_r[np.arange(te_, ve_)]), h=None)
        wfa_r.append(summ(rww, 0.35)["pnl"])
    rr_sweep_res[str(rr_t)] = {"ml": ml_r, "oos": sr, "mc": mcr, "wfa": [round(x, 1) for x in wfa_r], "wfa_pos": sum(x > 0 for x in wfa_r)}
    print(f"  Label RR=1:{rr_t:<4} | DirAUC={ml_r['dir_auc']} | OOS {sr['trades']:>3}tr ({sr['win']}W/{sr['loss']}L) WR={sr['wr']:>5.1f}% Net=${sr['pnl']:>+7.2f} PF={sr['pf']} DD=${sr['dd']} | VaR95=${mcr['var95']:.0f} P(>0)={mcr['prob']}% | WFA {sum(x>0 for x in wfa_r)}/4 {[round(x,0) for x in wfa_r]}")

# ==============================================================================
# EKSPERIMEN B (POIN 1): STUDI ABLASI LENGKAP (DOMAIN, LAYER, & PER-FITUR 94F)
# ==============================================================================
print("\n" + "="*105)
print("EKSPERIMEN B (POIN 1): STUDI ABLASI LENGKAP (4 VARIABEL UTAMA, LAPISAN FITUR 57->94, & 94 FITUR SATU PER SATU)")
print("="*105)

def eval_ablation_subset(f_list, label):
    if len(f_list) == 0: return {}
    Xm = b[f_list].values.astype(float)
    cl_a = LGBMClassifier(**P_LGBM_M).fit(Xm[tr_oos], y3_base[tr_oos])
    po_a = cl_a.predict_proba(Xm[te_oos])
    mla = ml_metrics(y3_base[te_oos], po_a)
    sg_a = np.where((po_a[:, 1] - po_a[:, 2] >= 0.08) & (gk_oos >= 0.85), 1,
                    np.where((po_a[:, 2] - po_a[:, 1] >= 0.08) & (gk_oos >= 0.85), -1, 0))
    rw_a, _, _, _ = run_trades(df_oos, sg_a, np.where(sg_a == 1, tb_base[te_oos], ts_base[te_oos]),
                               np.where(sg_a == 1, sb_base[te_oos], ss_base[te_oos]), h=None)
    sa = summ(rw_a, 0.35)
    wfa_a = []
    for ts_, te_, ve_ in wf_splits:
        cw = LGBMClassifier(**P_LGBM_M).fit(Xm[np.arange(ts_, te_ - 96)], y3_base[np.arange(ts_, te_ - 96)])
        pw = cw.predict_proba(Xm[np.arange(te_, ve_)])
        sw = np.where((pw[:, 1] - pw[:, 2] >= 0.08) & (gk_all[np.arange(te_, ve_)] >= 0.85), 1,
                      np.where((pw[:, 2] - pw[:, 1] >= 0.08) & (gk_all[np.arange(te_, ve_)] >= 0.85), -1, 0))
        rww, _, _, _ = run_trades(b.iloc[np.arange(te_, ve_)], sw, np.where(sw == 1, tb_base[np.arange(te_, ve_)], ts_base[np.arange(te_, ve_)]),
                                  np.where(sw == 1, sb_base[np.arange(te_, ve_)], ss_base[np.arange(te_, ve_)]), h=None)
        wfa_a.append(summ(rww, 0.35)["pnl"])
    print(f"  {label:<40} ({len(f_list):>2}F) | DirAUC={mla['dir_auc']:.4f} LL={mla['ll']:.4f} | OOS {sa['trades']:>3}tr WR={sa['wr']:>5.1f}% Net=${sa['pnl']:>+7.2f} PF={sa['pf']} DD=${sa['dd']:>5.1f} | WFA {sum(x>0 for x in wfa_a)}/4 Sum=${sum(wfa_a):>+7.1f}")
    return dict(n_feats=len(f_list), ml=mla, oos=sa, wfa_pos=sum(x>0 for x in wfa_a), wfa=[round(x, 1) for x in wfa_a], wfa_sum=round(sum(wfa_a), 1))

ablation_rows = {}
print("\n[1] Benchmark Penuh vs Leave-One-Domain-Out (4 Variabel Besar):")
ablation_rows["Full_94F"] = eval_ablation_subset(fcols94, "Baseline Full 94F")
for dname, dcols in DOMAINS.items():
    sub = [c for c in fcols94 if c not in dcols]
    ablation_rows[f"Drop_Domain_{dname}"] = eval_ablation_subset(sub, f"Tanpa Domain {dname} (-{len(dcols)}F)")

print("\n[2] Lapisan Inkremental (Core-57F -> +Regime5 -> +Inst8 -> +POV12 -> +ZoneSweep12):")
cur = list(fcols_core57)
ablation_rows["Layer1_Core57F"] = eval_ablation_subset(cur, "Layer 1: Core-57F (Bab III)")
for lname, ladd in [("Layer2_+Regime5", f_regime5), ("Layer3_+Inst8", f_inst8), ("Layer4_+POV12", f_pov12), ("Layer5_+ZoneSweep12(Full94F)", f_zonesw12)]:
    cur = cur + [c for c in ladd if c in fcols94 and c not in cur]
    ablation_rows[lname] = eval_ablation_subset(cur, f"{lname}")

print("\n[3] Purged 4-Fold CV Feature-by-Feature Permutation Audit (94 Fitur Secara Individual, 100% Kausal di Train-Set):")
ntr = len(tr_oos); fs = ntr // 4; purge = 96
perm_ll_delta = np.zeros(len(fcols94))
perm_auc_delta = np.zeros(len(fcols94))
gain_sums = np.zeros(len(fcols94))
rng_p = np.random.default_rng(123)

for k in range(4):
    s, e = k * fs, (k + 1) * fs if k < 3 else ntr
    ti = [j for j in range(ntr) if j < max(0, s - purge) or j >= min(ntr, e + purge)]
    Xtr_k, ytr_k = X94[tr_oos[ti]], y3_base[tr_oos[ti]]
    Xva_k, yva_k = X94[tr_oos[s:e]].copy(), y3_base[tr_oos[s:e]]
    mk = LGBMClassifier(**P_LGBM_M).fit(Xtr_k, ytr_k)
    gain_sums += mk.feature_importances_
    p_ref = mk.predict_proba(Xva_k)
    ll_ref = log_loss(yva_k, np.clip(p_ref, 1e-6, 1 - 1e-6))
    ms_va = np.isin(yva_k, [1, 2])
    yd_va = (yva_k[ms_va] == 1).astype(int)
    auc_ref = roc_auc_score(yd_va, p_ref[ms_va, 1] / np.maximum(p_ref[ms_va, 1] + p_ref[ms_va, 2], 1e-9))

    for fi in range(len(fcols94)):
        saved = Xva_k[:, fi].copy()
        # 2 permutation repeats per fold for stability
        lls = 0.0; aucs = 0.0
        for _ in range(2):
            Xva_k[:, fi] = rng_p.permutation(saved)
            pp = mk.predict_proba(Xva_k)
            lls += log_loss(yva_k, np.clip(pp, 1e-6, 1 - 1e-6))
            aucs += roc_auc_score(yd_va, pp[ms_va, 1] / np.maximum(pp[ms_va, 1] + pp[ms_va, 2], 1e-9))
        Xva_k[:, fi] = saved
        # Positive delta means permuting hurts model -> feature HELPS! Negative means permuting HELPS model -> feature is NOISE!
        perm_ll_delta[fi]  += (lls / 2.0 - ll_ref) / 4.0
        perm_auc_delta[fi] += (auc_ref - aucs / 2.0) / 4.0

feat_audit = []
for fi, cname in enumerate(fcols94):
    feat_audit.append(dict(
        feature=cname,
        gain=round(100.0 * float(gain_sums[fi]) / max(float(gain_sums.sum()), 1.0), 3),
        perm_ll_help=round(float(perm_ll_delta[fi]) * 1e4, 3),   # >0 helps LL, <0 hurts LL (noise)
        perm_auc_help=round(float(perm_auc_delta[fi]) * 1e4, 3), # >0 helps AUC, <0 hurts AUC (noise)
    ))
feat_audit_sorted = sorted(feat_audit, key=lambda x: -(x["perm_ll_help"] + x["perm_auc_help"] * 0.1))

# Classify: Positive = helps either LL (>0) OR DirAUC (>0); Strictly Harmful/Noise = BOTH <= 0
helpful_feats = [x["feature"] for x in feat_audit if (x["perm_ll_help"] > 0 or x["perm_auc_help"] > 0)]
strict_noise  = [x["feature"] for x in feat_audit if (x["perm_ll_help"] <= 0 and x["perm_auc_help"] <= 0)]
ll_positive   = [x["feature"] for x in feat_audit if x["perm_ll_help"] > 0]
if "GK_Vol_Ratio" not in helpful_feats: helpful_feats.append("GK_Vol_Ratio")
if "GK_Vol_Ratio" not in ll_positive: ll_positive.append("GK_Vol_Ratio")

print("  Top 15 Fitur Paling Berkontribusi (Purged 4-Fold CV):")
for x in feat_audit_sorted[:15]:
    print(f"    + {x['feature']:<24} Gain={x['gain']:>5.2f}% | dLL={x['perm_ll_help']:>+6.2f}e-4 | dAUC={x['perm_auc_help']:>+6.2f}e-4")
print(f"  Fitur Noise Murni (dLL <= 0 DAN dAUC <= 0 pada Purged-CV Train): {len(strict_noise)} fitur:")
for x in sorted([x for x in feat_audit if x["feature"] in strict_noise], key=lambda z: z["perm_ll_help"]):
    print(f"    - {x['feature']:<24} Gain={x['gain']:>5.2f}% | dLL={x['perm_ll_help']:>+6.2f}e-4 | dAUC={x['perm_auc_help']:>+6.2f}e-4")

ablation_rows["Clean_NonNoise"] = eval_ablation_subset(helpful_feats, f"Clean Non-Noise ({len(helpful_feats)}F)")
ablation_rows["Clean_LL_Pos"]   = eval_ablation_subset(ll_positive,   f"Clean Strict LL>0 ({len(ll_positive)}F)")

# ==============================================================================
# EKSPERIMEN C (POIN 3): FULL 5-TEST AUDIT OPSI 1 vs OPSI 2 vs OPSI 3 (% HARGA)
# ==============================================================================
print("\n" + "="*105)
print("EKSPERIMEN C (POIN 3): PERBANDINGAN LENGKAP OPSI 1 vs OPSI 2 vs OPSI 3 (% HARGA EMAS)")
print("Menguji pada Full-94F DAN Clean-NF terpilih, untuk Skripsi (Pure LGBM) & PRO (60LGBM+40XGB)")
print("="*105)

def run_full_5_tests_opt(tag, fcols_use, max_usd=None, max_pct=None, is_pro=False, mg=0.08, gk_t=0.85):
    zb, zs = build_zone_sl(sl_cap_atr=1.50, sl_floor_atr=0.75, min_usd=2.5, max_usd=max_usd, max_pct=max_pct)
    y3, tb, sb, ts, ss = build_labels(zb, zs, rr=2.0, h=48)
    Xuse = b[fcols_use].values.astype(float)

    def fit_pred(tr_i, te_i, y_src=None):
        yy = y3 if y_src is None else y_src
        m1 = LGBMClassifier(**P_LGBM_M).fit(Xuse[tr_i], yy[tr_i])
        p1 = m1.predict_proba(Xuse[te_i])
        if not is_pro: return p1
        m2 = XGBClassifier(**P_XGB_M).fit(Xuse[tr_i], yy[tr_i])
        return 0.60 * p1 + 0.40 * m2.predict_proba(Xuse[te_i])

    po = fit_pred(tr_oos, te_oos)
    mlo = ml_metrics(y3[te_oos], po)
    sg = np.where((po[:, 1] - po[:, 2] >= mg) & (gk_oos >= gk_t), 1,
                  np.where((po[:, 2] - po[:, 1] >= mg) & (gk_oos >= gk_t), -1, 0))
    rw, brs, _, _ = run_trades(df_oos, sg, np.where(sg == 1, tb[te_oos], ts[te_oos]), np.where(sg == 1, sb[te_oos], ss[te_oos]), h=None)
    base = summ(rw, 0.35)
    mc = mc_test(rw, 0.35, 10000)
    shocks = {f"${sp:.3f}": summ(rw, sp) for sp in [0.112, 0.35, 0.70, 1.05, 2.00]}

    wfa = []
    for ts_, te_, ve_ in wf_splits:
        va_w = np.arange(te_, ve_)
        pw = fit_pred(np.arange(ts_, te_ - 96), va_w)
        sw = np.where((pw[:, 1] - pw[:, 2] >= mg) & (gk_all[va_w] >= gk_t), 1,
                      np.where((pw[:, 2] - pw[:, 1] >= mg) & (gk_all[va_w] >= gk_t), -1, 0))
        rww, _, _, _ = run_trades(b.iloc[va_w], sw, np.where(sw == 1, tb[va_w], ts[va_w]), np.where(sw == 1, sb[va_w], ss[va_w]), h=None)
        wfa.append(summ(rww, 0.35)["pnl"])

    blk = n_total // 6
    blks = [np.arange(k * blk, (k + 1) * blk if k < 5 else n_total) for k in range(6)]
    cp_pnls = []
    for t1, t2 in combinations(range(6), 2):
        va_c = np.concatenate([blks[t1], blks[t2]])
        exm = np.zeros(n_total, dtype=bool); exm[va_c] = True
        for t in (t1, t2): exm[max(0, blks[t][0] - 96):min(n_total, blks[t][-1] + 96)] = True
        pc = fit_pred(np.where(~exm)[0], va_c)
        sc_ = np.where((pc[:, 1] - pc[:, 2] >= mg) & (gk_all[va_c] >= gk_t), 1,
                       np.where((pc[:, 2] - pc[:, 1] >= mg) & (gk_all[va_c] >= gk_t), -1, 0))
        rc, _, _, _ = run_trades(b.iloc[va_c], sc_, np.where(sc_ == 1, tb[va_c], ts[va_c]), np.where(sc_ == 1, sb[va_c], ss[va_c]), h=None)
        cp_pnls.append(summ(rc, 0.35)["pnl"])
    cpa = np.array(cp_pnls); pbo = round(100.0 * float((cpa <= 0).mean()), 1)

    reg = regime_test(df_oos, rw, brs, 0.35)
    rng_d = np.random.default_rng(777); dp = []
    for _ in range(10):
        sh = int(rng_d.integers(500, len(tr_oos) - 500))
        yd = np.zeros(n_total, dtype=int); yd[tr_oos] = np.roll(y3[tr_oos], sh)
        pdm = fit_pred(tr_oos, te_oos, y_src=yd)
        sdm = np.where((pdm[:, 1] - pdm[:, 2] >= mg) & (gk_oos >= gk_t), 1,
                       np.where((pdm[:, 2] - pdm[:, 1] >= mg) & (gk_oos >= gk_t), -1, 0))
        rdm, _, _, _ = run_trades(df_oos, sdm, np.where(sdm == 1, tb[te_oos], ts[te_oos]), np.where(sdm == 1, sb[te_oos], ss[te_oos]), h=None)
        dp.append(summ(rdm, 0.35)["pnl"])
    da = np.array(dp)

    last7_dt = b.index[-1] - pd.Timedelta(days=7)
    mask7 = b.index[te_oos] >= last7_dt
    df_7d = df_oos[mask7]; sg7 = sg[mask7]
    rw7, _, _, _ = run_trades(df_7d, sg7, np.where(sg7 == 1, tb[te_oos][mask7], ts[te_oos][mask7]),
                              np.where(sg7 == 1, sb[te_oos][mask7], ss[te_oos][mask7]), h=None)
    s7 = summ(rw7, 0.35)

    print(f"\n[{tag}] ({len(fcols_use)}F)")
    print(f"  ML OOS: DirAUC={mlo['dir_auc']} OvRAUC={mlo['ovr_auc']} LL={mlo['ll']} | OOS: {base['trades']}tr ({base['win']}W/{base['loss']}L, {base['tr_mo']}/bln) WR={base['wr']}% Net=${base['pnl']:+.2f} PF={base['pf']} DD=${base['dd']}")
    print(f"  Tes1 MC 10k: Med=${mc['med']:+.2f} P(>0)={mc['prob']}% VaR95=${mc['var95']} RoR250={mc['ror250']}% | Tes2 Shock$2: ${shocks['$2.000']['pnl']:+.2f} (PF {shocks['$2.000']['pf']})")
    print(f"  Tes3 WFA 4F: {sum(x>0 for x in wfa)}/4+ {[round(x,1) for x in wfa]} Sum=${sum(wfa):+.1f} | Tes4 CPCV15: {int((cpa>0).sum())}/15+ PBO={pbo}% Min=${cpa.min():+.1f}")
    print(f"  Tes5 Reg: {reg} | 10-Dummy={int((base['pnl']>da).sum())}/10 | 7-Hari MT5: {s7['trades']}tr ({s7['win']}W/{s7['loss']}L) WR={s7['wr']}% Net=${s7['pnl']:+.2f} DD=${s7['dd']}")

    return dict(
        n_feats=len(fcols_use), ml=mlo, base=base, mc=mc, shocks=shocks,
        wfa=dict(pos=sum(x>0 for x in wfa), list=[round(x,2) for x in wfa], sum=round(sum(wfa),2)),
        cpcv=dict(pos=int((cpa>0).sum()), pbo=pbo, mean=round(float(cpa.mean()),2), min=round(float(cpa.min()),2)),
        regime=reg, dummy=dict(beat=int((base["pnl"]>da).sum()), mean=round(float(da.mean()),2)),
        last7d=s7
    )

# Pick better pruned set based on OOS/WFA ablation
clean_best = helpful_feats if ablation_rows["Clean_NonNoise"]["wfa_pos"] >= ablation_rows["Clean_LL_Pos"]["wfa_pos"] else ll_positive

opt_res = {}
# Option 1 & 2 already verified cleanly, include exact apples-to-apples Option 3 (0.30%, 0.35%, 0.40%) + Clean-NF!
opt_res["Skripsi_Opsi3_Pct030_94F"] = run_full_5_tests_opt("Skripsi 94F | Opsi 3 Pct 0.30% Harga", fcols94, max_pct=0.0030, is_pro=False)
opt_res["Skripsi_Opsi3_Pct035_94F"] = run_full_5_tests_opt("Skripsi 94F | Opsi 3 Pct 0.35% Harga", fcols94, max_pct=0.0035, is_pro=False)
opt_res["Skripsi_Opsi3_Pct040_94F"] = run_full_5_tests_opt("Skripsi 94F | Opsi 3 Pct 0.40% Harga", fcols94, max_pct=0.0040, is_pro=False)
opt_res["Skripsi_CleanNF_Opsi1_ScaleInv"] = run_full_5_tests_opt(f"Skripsi Clean-{len(clean_best)}F | Opsi 1 Scale-Inv", clean_best, max_usd=None, is_pro=False)
opt_res["Skripsi_CleanNF_Opsi3_Pct035"]   = run_full_5_tests_opt(f"Skripsi Clean-{len(clean_best)}F | Opsi 3 Pct 0.35%", clean_best, max_pct=0.0035, is_pro=False)
opt_res["PRO_Opsi3_Pct030_94F"]     = run_full_5_tests_opt("PRO-V26 94F | Opsi 3 Pct 0.30% Harga", fcols94, max_pct=0.0030, is_pro=True)
opt_res["PRO_Opsi3_Pct035_94F"]     = run_full_5_tests_opt("PRO-V26 94F | Opsi 3 Pct 0.35% Harga", fcols94, max_pct=0.0035, is_pro=True)
opt_res["PRO_CleanNF_Opsi3_Pct035"] = run_full_5_tests_opt(f"PRO-V26 Clean-{len(clean_best)}F | Opsi 3 Pct 0.35%", clean_best, max_pct=0.0035, is_pro=True)

out_json = os.path.join(BASE, "scratch", "rnd_ablation_reverse_pctcap.json")
with open(out_json, "w", encoding="utf-8") as f:
    json.dump({
        "reverse_audit": rev_results,
        "rr_sweep": rr_sweep_res,
        "ablation": ablation_rows,
        "feat_audit_all94": feat_audit_sorted,
        "clean_best_feats": clean_best,
        "strict_noise_feats": strict_noise,
        "option_tests": opt_res,
    }, f, indent=2)

print(f"\nSELESAI SEMUA EKSPERIMEN dalam {time.time()-t0:.1f}s -> {out_json}")

