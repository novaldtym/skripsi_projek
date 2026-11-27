# -*- coding: utf-8 -*-
"""
Official Production Trainer & Thesis Verification Metrics Generator for:
  - [REF-27] SKRIPSI-V27 -> model_m15_skripsi_v27.pkl (+ ref27_thesis_metrics.json)
  - [REF-28] PRO-V28     -> model_m15_pro_v28.pkl

Arsitektur Resmi (1-Stage Selective Classification + NewDXY-97F + Opsi 1 Scale-Invariant Zone-SL R:R 1:2.0):
  - Zero Lookahead Leakage: Backward merge_asof H1/H4/DXY + shift(1) HTF DXY.
  - 97 Fitur Multidomain Stasioner (85 Non-DXY + 12 Upgraded Causal DXY).
  - R:R 1:2.0 Path-Dependent Triple Barrier (H=48, SL_Cap=1.50*ATR, SL_Floor=max(0.75*ATR, $2.50)).
  - Selective Guard: margin |P(Buy) - P(Sell)| >= 0.08 & GK_Vol_Ratio >= 0.85.
"""
import os, sys, json, time, warnings, joblib
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from scipy.stats import kurtosis, skew
from lightgbm import LGBMClassifier
from xgboost import XGBClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.dummy import DummyClassifier
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score, log_loss

import ref25_ref26_engine as eng

t0 = time.time()
np.random.seed(42)

# ==============================================================================
# 1. AKUISISI DATA MT5 CAUSAL MURNI (MID-2024 .. TERKINI)
# ==============================================================================
assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
df_m15_raw = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 80000))
df_h1_raw  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1,  0, 48000))
df_h4_raw  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4,  0, 15000))
df_dxy_m15 = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_M15, 0, 80000))
df_dxy_h1  = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_H1,  0, 48000))
df_dxy_h4  = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_H4,  0, 15000))
mt5.shutdown()

df_m15 = df_m15_raw[df_m15_raw.index <= df_m15_raw.index[-2]].copy()
df_m15 = df_m15[df_m15.index >= max(df_m15.index[0], df_dxy_m15.index[0])]
dxy_al = pd.merge_asof(
    pd.DataFrame({"time": df_m15.index}).sort_values("time"),
    df_dxy_m15.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

b_all, fcols, zb_all, zs_all, atr_all = eng.extract_ref27_ref28_features(
    df_m15, df_h1=df_h1_raw, df_h4=df_h4_raw,
    df_dxy=dxy_al, df_dxy_h1=df_dxy_h1, df_dxy_h4=df_dxy_h4
)
mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
b = b_all.iloc[mid24_i:].copy()
zb = zb_all[mid24_i:].copy()
zs = zs_all[mid24_i:].copy()
atr_u = atr_all[mid24_i:].copy()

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

# Labels R:R 1:2.0 Path-Dependent Triple Barrier (H=48)
H_MAX = 48
tb = np.maximum(zb * 2.0, 1.0 * atr_u)
ts = np.maximum(zs * 2.0, 1.0 * atr_u)
y3 = np.zeros(n_total, dtype=int)
for i in range(n_total - H_MAX):
    c0 = cl_all[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
    for k in range(1, H_MAX + 1):
        if lo_all[i + k] <= c0 - zb[i]: bh = -1; bk = k; break
        if hi_all[i + k] >= c0 + tb[i]: bh =  1; bk = k; break
    for k in range(1, H_MAX + 1):
        if hi_all[i + k] >= c0 + zs[i]: sh = -1; sk = k; break
        if lo_all[i + k] <= c0 - ts[i]: sh =  1; sk = k; break
    if bh == 1 and sh != 1: y3[i] = 1
    elif sh == 1 and bh != 1: y3[i] = 2
    elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2

def run_trades(df_s, sig, tp_v, sl_v):
    c_ = df_s["close"].values; h_ = df_s["high"].values; l_ = df_s["low"].values
    raw = []; bars = []
    i = 0; n = len(c_)
    while i < n - 1:
        s = int(sig[i])
        if s == 0: i += 1; continue
        en = c_[i]; td = float(tp_v[i]); sd = float(sl_v[i])
        ex = n - 1; rp = (c_[-1] - en) if s == 1 else (en - c_[-1])
        for j in range(i + 1, n):
            if s == 1:
                if l_[j] <= en - sd: rp = -sd; ex = j; break
                if h_[j] >= en + td: rp =  td; ex = j; break
            else:
                if h_[j] >= en + sd: rp = -sd; ex = j; break
                if l_[j] <= en - td: rp =  td; ex = j; break
        raw.append(rp); bars.append(i)
        i = ex + 1
    return np.array(raw, dtype=float), np.array(bars, dtype=int)

def summ(raw, friction=0.35):
    if len(raw) == 0:
        return dict(trades=0, win=0, loss=0, wr=0.0, pnl=0.0, pf=0.0, dd=0.0, tr_mo=0.0)
    a = raw - friction; eq = np.cumsum(a); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    w = int((a > 0).sum()); l = int((a <= 0).sum())
    ws = float(a[a > 0].sum()); ls = float(-a[a <= 0].sum())
    return dict(trades=int(len(a)), win=w, loss=l, wr=round(100.0 * w / len(a), 2), pnl=round(float(a.sum()), 2),
                pf=round(ws / ls if ls > 1e-9 else 99.0, 2), dd=round(float(np.max(np.maximum(0.0, pk - eq))), 2),
                tr_mo=round(len(a) / 2.55, 1))

def cls_metrics(name, p3, y_true):
    yp = np.argmax(p3, axis=1)
    msk = np.isin(y_true, [1, 2]); yd = (y_true[msk] == 1).astype(int)
    pd_ = p3[msk, 1] / np.maximum(p3[msk, 1] + p3[msk, 2], 1e-9)
    return dict(
        model=name,
        acc=round(accuracy_score(y_true, yp) * 100.0, 2),
        f1=round(f1_score(y_true, yp, average="macro") * 100.0, 2),
        ovr_auc=round(roc_auc_score(y_true, p3, multi_class="ovr", average="macro"), 4),
        dir_auc=round(roc_auc_score(yd, pd_), 4),
        log_loss=round(log_loss(y_true, np.clip(p3, 1e-6, 1 - 1e-6)), 4),
    )

P_LGBM_M = dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025,
                max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1,
                colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)
P_XGB_M  = dict(objective="multi:softprob", num_class=3, n_estimators=180, learning_rate=0.03,
                max_depth=4, min_child_weight=50, subsample=0.8, colsample_bytree=0.6,
                reg_alpha=2.0, reg_lambda=6.0, tree_method="hist", n_jobs=-1, verbosity=0, random_state=42)

# ==============================================================================
# 2. GENERATE THESIS TABLES (BAB IV METRICS EXACTLY REPRODUCIBLE)
# ==============================================================================
Xmat = b[fcols].values.astype(float)
y_te = y3[te_oos]

# Tabel 4.1: Descriptive Stats
xau_c = b["close"].astype(float)
xau_lr = np.log(xau_c / xau_c.shift(1)).dropna()
dxy_sub = dxy_al.reindex(b.index).ffill().bfill()
dxy_c = dxy_sub["close"].astype(float)
dxy_lr = np.log(dxy_c / dxy_c.shift(1)).dropna()
spr_usd = b["spread"].astype(float) * 0.01 if "spread" in b.columns else pd.Series(0.135, index=b.index)

def desc_row(nm, s):
    arr = s.values.astype(float)
    return dict(attr=nm, mean=round(float(np.mean(arr)), 6), std=round(float(np.std(arr)), 6),
                min=round(float(np.min(arr)), 6), max=round(float(np.max(arr)), 6),
                kurt=round(float(kurtosis(arr)), 2), skew=round(float(skew(arr)), 2))

tabel_4_1 = [
    desc_row("XAUUSD Close ($)", xau_c),
    desc_row("XAUUSD Log-Return M15", xau_lr),
    desc_row("DXY Close (Poin)", dxy_c),
    desc_row("DXY Log-Return M15", dxy_lr),
    desc_row("Spread Broker ($/oz)", spr_usd),
]

# Tabel 4.2: Classifier OOS Comparison (97F)
clf_dum = DummyClassifier(strategy="prior").fit(Xmat[tr_oos], y3[tr_oos])
clf_rf  = RandomForestClassifier(n_estimators=120, max_depth=8, min_samples_leaf=40, n_jobs=-1, random_state=42).fit(Xmat[tr_oos], y3[tr_oos])
clf_xgb = XGBClassifier(**P_XGB_M).fit(Xmat[tr_oos], y3[tr_oos])
clf_def = LGBMClassifier(objective="multiclass", num_class=3, n_jobs=-1, verbose=-1, random_state=42).fit(Xmat[tr_oos], y3[tr_oos])
clf_27  = LGBMClassifier(**P_LGBM_M).fit(Xmat[tr_oos], y3[tr_oos])

p27 = clf_27.predict_proba(Xmat[te_oos])
pxg = clf_xgb.predict_proba(Xmat[te_oos])
p28 = 0.60 * p27 + 0.40 * pxg

tabel_4_2 = [
    cls_metrics("Dummy (Prior)", clf_dum.predict_proba(Xmat[te_oos]), y_te),
    cls_metrics("Random Forest (120 Trees)", clf_rf.predict_proba(Xmat[te_oos]), y_te),
    cls_metrics("XGBoost (Depth 4, Hist)", pxg, y_te),
    cls_metrics("LightGBM Baseline (Default)", clf_def.predict_proba(Xmat[te_oos]), y_te),
    cls_metrics("LightGBM Tuned REF-27 (Usulan Skripsi)", p27, y_te),
    cls_metrics("PRO-V28 Ensemble (60% LGBM + 40% XGB)", p28, y_te),
]
print("\n[Tabel 4.2] OOS Classification:")
for r in tabel_4_2: print(" ", r)

# Tabel 4.3: Selective Margin & GK Gate Trade-Off (REF-27)
tabel_4_3 = []
for lbl, mg_v, gk_v in [
    ("Tanpa Selective Gate (Semua Argmax, GK>=0)", 0.00, 0.00),
    ("Margin >= 0,04 + GK >= 0,75 (Aktif)",        0.04, 0.75),
    ("Margin >= 0,06 + GK >= 0,80 (Moderat)",      0.06, 0.80),
    ("Margin >= 0,08 + GK >= 0,85 (REF-27 Resmi)", 0.08, 0.85),
    ("Margin >= 0,10 + GK >= 0,85 (Selektif Ketat)", 0.10, 0.85),
]:
    sg_ = np.where((p27[:, 1] - p27[:, 2] >= mg_v) & (gk_oos >= gk_v), 1,
                   np.where((p27[:, 2] - p27[:, 1] >= mg_v) & (gk_oos >= gk_v), -1, 0))
    rw_, _ = run_trades(df_oos, sg_, np.where(sg_==1, tb[te_oos], ts[te_oos]), np.where(sg_==1, zb[te_oos], zs[te_oos]))
    cov = round(100.0 * float((sg_ != 0).mean()), 2)
    tabel_4_3.append({"label": lbl, "cov_pct": cov, **summ(rw_, 0.35)})
print("\n[Tabel 4.3] Selective Trade-off (REF-27):")
for r in tabel_4_3: print(" ", r)

# Tabel 4.4: Top 15 Normalized Feature Gain
gains = clf_27.booster_.feature_importance(importance_type="gain").astype(float)
gains_pct = 100.0 * gains / np.maximum(gains.sum(), 1e-9)
order = np.argsort(gains_pct)[::-1][:15]
acc = 0.0; tabel_4_4 = []
for rank, ix in enumerate(order, 1):
    gp = float(gains_pct[ix]); acc += gp
    tabel_4_4.append({"rank": rank, "feature": fcols[ix], "gain_pct": round(gp, 2), "cum_pct": round(acc, 2)})

# Tabel 4.5: Leave-One-Domain-Out Ablation on 97F
DOMS = {
    "DXY_Upgraded_12F": list(eng.NEW_DXY_12_COLS),
    "MTF_H1_H4":        [c for c in fcols if any(k in c for k in ["H1_", "H4_", "MTF_", "HTF_", "Weekly_", "24H_", "Dist_PDH", "Dist_PDL"])],
    "Makro_Sesi":       [c for c in fcols if any(k in c for k in ["Macro_", "Hour_", "Day_", "VWAP_Session", "Dist_Asia_"])],
    "SMC_Geom_Vol":     [c for c in fcols if c not in eng.NEW_DXY_12_COLS and not any(k in c for k in ["H1_", "H4_", "MTF_", "HTF_", "Weekly_", "24H_", "Dist_PDH", "Dist_PDL", "Macro_", "Hour_", "Day_", "VWAP_Session", "Dist_Asia_"])],
}
tabel_4_5 = []
for dname, drop_list in [("All_97F (Model Penuh REF-27)", [])] + [(f"Ablasi {k}", v) for k, v in DOMS.items()]:
    sub = [c for c in fcols if c not in set(drop_list)]
    Xm_ = b[sub].values.astype(float)
    cl_ = LGBMClassifier(**P_LGBM_M).fit(Xm_[tr_oos], y3[tr_oos])
    po_ = cl_.predict_proba(Xm_[te_oos])
    ml_ = cls_metrics(dname, po_, y_te)
    sg_ = np.where((po_[:, 1] - po_[:, 2] >= 0.08) & (gk_oos >= 0.85), 1, np.where((po_[:, 2] - po_[:, 1] >= 0.08) & (gk_oos >= 0.85), -1, 0))
    rw_, _ = run_trades(df_oos, sg_, np.where(sg_==1, tb[te_oos], ts[te_oos]), np.where(sg_==1, zb[te_oos], zs[te_oos]))
    tabel_4_5.append({"config": dname, "n_feats": len(sub), **ml_, **summ(rw_, 0.35)})
print("\n[Tabel 4.5] LODO Ablation:")
for r in tabel_4_5: print(" ", r)

metrics_out = {
    "dataset": {"n_total": n_total, "start": str(b.index[0]), "end": str(b.index[-1]), "oos_start": str(b.index[oo_i]), "oos_bars": len(te_oos)},
    "tabel_4_1": tabel_4_1, "tabel_4_2": tabel_4_2, "tabel_4_3": tabel_4_3, "tabel_4_4": tabel_4_4, "tabel_4_5": tabel_4_5,
}
with open(os.path.join(BASE_DIR, "ref27_thesis_metrics.json"), "w", encoding="utf-8") as f:
    json.dump(metrics_out, f, indent=2)

# ==============================================================================
# 3. TRAIN FINAL PRODUCTION BUNDLES (ALL BARS 0..N-49) & SAVE PKLs
# ==============================================================================
print("\n[TRAIN FINAL] Melatih model produksi penuh REF-27 (Skripsi) & REF-28 (PRO) pada seluruh data...")
full_tr = np.arange(0, n_total - H_MAX)
final_lgb = LGBMClassifier(**P_LGBM_M).fit(Xmat[full_tr], y3[full_tr])
final_xgb = XGBClassifier(**P_XGB_M).fit(Xmat[full_tr], y3[full_tr])

bundle_27 = eng.SingleStageScaleInvBundle(
    model_id="SKRIPSI-V27", ref_id="REF-27", feature_cols=fcols,
    stage1_lgbm=final_lgb, stage1_xgb=None, weights_s1=(1.0, 0.0),
    rr=2.0, margin_thr=0.08, gk_min=0.85, friction=0.35, metadata=metrics_out
)
p27_path = os.path.join(BASE_DIR, "model_m15_skripsi_v27.pkl")
joblib.dump(bundle_27, p27_path, compress=3)

bundle_28 = eng.SingleStageScaleInvBundle(
    model_id="PRO-V28", ref_id="REF-28", feature_cols=fcols,
    stage1_lgbm=final_lgb, stage1_xgb=final_xgb, weights_s1=(0.60, 0.40),
    rr=2.0, margin_thr=0.08, gk_min=0.85, friction=0.35, metadata=metrics_out
)
p28_path = os.path.join(BASE_DIR, "model_m15_pro_v28.pkl")
joblib.dump(bundle_28, p28_path, compress=3)

b27_ok = joblib.load(p27_path)
b28_ok = joblib.load(p28_path)
t_inf = time.time()
dec27 = b27_ok.decide_trade(b, row_idx=-2)
dec28 = b28_ok.decide_trade(b, row_idx=-2)
ms_inf = (time.time() - t_inf) * 1000.0

print(f"[SAVED] {p27_path} ({os.path.getsize(p27_path)/1024:.1f} KB)")
print(f"[SAVED] {p28_path} ({os.path.getsize(p28_path)/1024:.1f} KB)")
print(f"[VERIFIED] Reload & Inference OK ({ms_inf:.1f} ms)")
print(f"  REF-27 latest bar: {dec27['reason']}")
print(f"  REF-28 latest bar: {dec28['reason']}")
print(f"\nCompleted in {time.time()-t0:.1f}s.")

