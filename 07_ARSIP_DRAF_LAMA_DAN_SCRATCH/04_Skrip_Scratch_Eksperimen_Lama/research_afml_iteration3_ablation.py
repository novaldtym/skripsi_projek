"""
Deep R&D Iteration 3: Surgical Ablation (65F vs No-ATR14 vs Clean58 vs Clean58+TopAFML)
+ Multi-Horizon Consensus (H24 + H48 + FirstPassage96) + LGBM/XGB Ensemble
Strictly Train-Only Purged 5-Fold CV (Embargo = 96, 19,936 bars). ZERO OOS peeking.
"""
import os, sys, time, warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

BASE = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE)

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
from xgboost import XGBClassifier
import real_macro_pipeline as rmp

TP = 8.50; SL = 6.50; FRICTION = 0.35; TEST_LEN = 5000; BUFFER = 96; N_SPLITS = 5
t0 = time.time()

mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
sym = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
df_m15 = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 25032))
df_h1  = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1, 0, 8000))
df_h4  = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4, 0, 2500))
mt5.symbol_select("DXY", True)
df_dxy = to_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 25032))
mt5.shutdown()

# Causal base + only high-value non-redundant AFML continuous additions
df_c = rmp.extract_real_macro_features(df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy).copy()
df_c["Macro_Volatility_Regime"] = df_c["Macro_Volatility_Regime"].ffill().fillna(1.0)

c = df_c["close"].astype(float); o = df_c["open"].astype(float)
h = df_c["high"].astype(float);  l = df_c["low"].astype(float)
v = np.maximum(df_c["tick_volume"].astype(float), 1.0)
idx = df_c.index
atr_pct = np.maximum(df_c["ATR_Pct"].astype(float), 1e-6)
atr_val = np.maximum(atr_pct * c, 1e-6)

# 1. VarRatio_4_16
r1 = np.log(np.maximum(c / c.shift(1).fillna(c), 1e-6))
r4 = np.log(np.maximum(c / c.shift(4).fillna(c), 1e-6))
df_c["VarRatio_4_16"] = np.clip(
    r4.rolling(64, min_periods=16).var().fillna(4e-8) /
    (4.0 * np.maximum(r1.rolling(64, min_periods=16).var().fillna(1e-8), 1e-11)), 0.1, 4.0
)
# 2. GK_Vol_Ratio
log_hl = np.log(np.maximum(h / np.maximum(l, 1e-6), 1.0 + 1e-9))
log_co = np.log(np.maximum(c / np.maximum(o, 1e-6), 1e-6))
gk_bar = np.maximum(0.5 * (log_hl ** 2) - (2.0 * np.log(2.0) - 1.0) * (log_co ** 2), 1e-12)
gk_16 = np.sqrt(gk_bar.rolling(16, min_periods=4).mean().fillna(gk_bar))
gk_96 = np.sqrt(gk_bar.rolling(96, min_periods=16).mean().fillna(gk_16))
df_c["GK_Vol_Ratio"] = np.clip(gk_16 / (gk_96 + 1e-9), 0.1, 6.0)
# 3. MTF_Trend_Align
df_c["MTF_Trend_Align"] = np.clip(df_c["H1_Trend_Strength"] * df_c["Trend_H4_Bull"], -6.0, 6.0)
# 4. VWAP_Session_Z
tp = (h + l + c) / 3.0
vwap = pd.Series(tp * v, index=idx).groupby(idx.date).cumsum() / np.maximum(pd.Series(v, index=idx).groupby(idx.date).cumsum(), 1e-6)
df_c["VWAP_Session_Z"] = np.clip((c - vwap) / atr_val, -8.0, 8.0)
# 5. Kaufman_ER_12 & DXY_Beta_Res_4
abs_chg1 = c.diff().abs().fillna(0.0)
df_c["Kaufman_ER_12"] = np.clip((c - c.shift(12).fillna(c)).abs() / (abs_chg1.rolling(12, min_periods=2).sum() + 1e-9), 0.0, 1.0)
dxy_c = df_dxy["close"].reindex(idx, method="ffill").fillna(100.0).astype(float)
dxy_r1 = np.log(np.maximum(dxy_c / dxy_c.shift(1).fillna(dxy_c), 1e-6))
beta_dxy = np.clip(r1.rolling(96, min_periods=24).cov(dxy_r1).fillna(0.0) /
                   np.maximum(dxy_r1.rolling(96, min_periods=24).var().fillna(1e-8), 1e-11), -3.0, 1.0)
res1 = r1 - beta_dxy * dxy_r1
df_c["DXY_Beta_Res_4"] = np.clip(res1.rolling(4, min_periods=1).sum() / atr_pct, -8.0, 8.0)
# 6. ATR_PctRank_192 (replaces non-stationary USD ATR_14 cleanly)
df_c["ATR_PctRank_192"] = atr_pct.rolling(192, min_periods=24).apply(lambda x: float(np.mean(x <= x[-1])), raw=True).fillna(0.5)

FEATS_65 = list(rmp.FEATS_SKRIPSI_65)
FEATS_65_NOATR = [col for col in FEATS_65 if col != "ATR_14"]
JUNK_7 = {"Session_Asia", "ATR_14", "Macro_Post_Event_Decay", "Struct_Trend_Score", "H1_EMA50_Slope", "BB_Bandwidth", "Overextension_EMA9"}
FEATS_CLEAN58 = [col for col in FEATS_65 if col not in JUNK_7]
FEATS_CLEAN62 = FEATS_CLEAN58 + ["VarRatio_4_16", "GK_Vol_Ratio", "MTF_Trend_Align", "VWAP_Session_Z"]
FEATS_CLEAN65 = FEATS_CLEAN62 + ["Kaufman_ER_12", "DXY_Beta_Res_4", "ATR_PctRank_192"]
FEATS_CLEAN69 = FEATS_CLEAN65 + ["Dist_Asia_High", "Dist_Asia_Low", "Dist_PDH", "Dist_PDL"]

for fl_name, fl in [("CLEAN58", FEATS_CLEAN58), ("CLEAN65", FEATS_CLEAN65), ("CLEAN69", FEATS_CLEAN69)]:
    for col in fl:
        df_c[col] = df_c[col].replace([np.inf, -np.inf], np.nan).fillna(0.0)

train_df = df_c.iloc[: len(df_c) - TEST_LEN - BUFFER].copy()
N_TR = len(train_df)

for fl_name, fl in [("ORIG65", FEATS_65), ("CLEAN58", FEATS_CLEAN58), ("CLEAN65", FEATS_CLEAN65), ("CLEAN69", FEATS_CLEAN69)]:
    corr = train_df[fl].corr().abs()
    hi = [(corr.iloc[i, j], fl[i], fl[j]) for i in range(len(fl)) for j in range(i + 1, len(fl)) if corr.iloc[i, j] >= 0.90]
    nb = sum(1 for col in fl if train_df[col].nunique() <= 2)
    nz = sum(1 for col in fl if (train_df[col] == 0).mean() > 0.50)
    print(f"{fl_name:8s} ({len(fl)}f) | NaN=0 | Binary={nb} | >50%Zero={nz} | |r|>=0.90={len(hi)} {[(a,b,round(val,3)) for val,a,b in hi]}")

def label_tb(df_sub, horizon=48):
    c = df_sub["close"].values; h = df_sub["high"].values; l = df_sub["low"].values
    n = len(c); y = np.zeros(n, dtype=np.int8)
    for i in range(n - horizon):
        c0 = c[i]; bh = bb = sh = sb = 0
        for s in range(1, horizon + 1):
            if l[i + s] <= c0 - SL: bh = -1; bb = s; break
            if h[i + s] >= c0 + TP: bh = 1;  bb = s; break
        for s in range(1, horizon + 1):
            if h[i + s] >= c0 + SL: sh = -1; sb = s; break
            if l[i + s] <= c0 - TP: sh = 1;  sb = s; break
        if bh == 1 and sh != 1: y[i] = 1
        elif sh == 1 and bh != 1: y[i] = 2
        elif bh == 1 and sh == 1: y[i] = 1 if bb < sb else (2 if sb < bb else 0)
    return y

def first_passage_labels(df_sub, max_wait=96):
    c = df_sub["close"].values; h = df_sub["high"].values; l = df_sub["low"].values
    n = len(c); br = np.zeros(n, dtype=np.int8); sr = np.zeros(n, dtype=np.int8)
    for i in range(n - 1):
        c0 = c[i]; lim = min(n - 1 - i, max_wait)
        for k in range(1, lim + 1):
            if l[i + k] <= c0 - SL: br[i] = -1; break
            if h[i + k] >= c0 + TP: br[i] = 1;  break
        for k in range(1, lim + 1):
            if h[i + k] >= c0 + SL: sr[i] = -1; break
            if l[i + k] <= c0 - TP: sr[i] = 1;  break
    return br, sr

def sim_pure(p_buy, p_sell, p_hold, df_eval, th=0.545, gap=0.0):
    c = df_eval["close"].values; h = df_eval["high"].values; l = df_eval["low"].values
    n = len(c); in_pos = False; pt = 0; ep = 0.0
    trades = []; eq = 500.0; eqs = [eq]
    for i in range(n):
        if in_pos:
            if pt == 1:
                if l[i] <= ep - SL: pnl = -SL - FRICTION; eq += pnl; trades.append((pnl, -1)); in_pos = False
                elif h[i] >= ep + TP: pnl = TP - FRICTION; eq += pnl; trades.append((pnl, 1)); in_pos = False
            else:
                if h[i] >= ep + SL: pnl = -SL - FRICTION; eq += pnl; trades.append((pnl, -1)); in_pos = False
                elif l[i] <= ep - TP: pnl = TP - FRICTION; eq += pnl; trades.append((pnl, 1)); in_pos = False
        if not in_pos and i < n - 1:
            pb = float(p_buy[i]); ps = float(p_sell[i]); pn = float(p_hold[i]) if p_hold is not None else 0.0
            if pb >= th and pb - ps >= gap and pb > pn: in_pos = True; pt = 1; ep = c[i]
            elif ps >= th and ps - pb >= gap and ps > pn: in_pos = True; pt = 2; ep = c[i]
        eqs.append(eq)
    nt = len(trades)
    if nt == 0: return dict(trades=0, win=0, pnl=0.0, dd=0.0)
    w = sum(1 for t in trades if t[1] == 1)
    arr = np.array(eqs)
    return dict(trades=nt, win=w, pnl=sum(t[0] for t in trades), dd=float(np.max(np.maximum.accumulate(arr) - arr)))

y24 = label_tb(train_df, 24); y48 = label_tb(train_df, 48); y72 = label_tb(train_df, 72)
br96, sr96 = first_passage_labels(train_df, 96)

fsz = N_TR // N_SPLITS
folds = []
for f in range(N_SPLITS):
    v0 = f * fsz; v1 = (f + 1) * fsz if f < N_SPLITS - 1 else N_TR
    tr_parts = []
    if v0 - BUFFER > 0: tr_parts.append(np.arange(0, v0 - BUFFER))
    if v1 + BUFFER < N_TR: tr_parts.append(np.arange(v1 + BUFFER, N_TR))
    folds.append((np.concatenate(tr_parts), v0, v1))
fold_slices = [(v0, v1) for _, v0, v1 in folds]

P_SFT = dict(objective="multiclass", num_class=3, n_estimators=360, learning_rate=0.018,
             max_depth=4, num_leaves=12, min_child_samples=120, subsample=0.75, subsample_freq=1,
             colsample_bytree=0.55, reg_alpha=2.0, reg_lambda=10.0, min_split_gain=0.02, n_jobs=-1, verbose=-1)
P_XGB = dict(objective="multi:softprob", num_class=3, n_estimators=320, learning_rate=0.018,
             max_depth=3, min_child_weight=100, subsample=0.75, colsample_bytree=0.50,
             reg_alpha=2.5, reg_lambda=12.0, tree_method="hist", n_jobs=-1, eval_metric="mlogloss")
SEEDS5 = (11, 22, 33, 42, 77)
SEEDS3 = (11, 42, 77)

def cv_3c(feats, y, mix_xgb=0.0, seeds=SEEDS5):
    X = train_df[feats].values
    pb = np.zeros(N_TR); ps = np.zeros(N_TR); ph = np.zeros(N_TR)
    for tr_idx, v0, v1 in folds:
        pl = np.zeros((v1 - v0, 3))
        for sd in seeds:
            pl += LGBMClassifier(**{**P_SFT, "random_state": sd}).fit(X[tr_idx], y[tr_idx]).predict_proba(X[v0:v1]) / len(seeds)
        if mix_xgb > 0.0:
            px = np.zeros((v1 - v0, 3))
            for sd in SEEDS3:
                px += XGBClassifier(**{**P_XGB, "random_state": sd}).fit(X[tr_idx], y[tr_idx]).predict_proba(X[v0:v1]) / len(SEEDS3)
            pt = (1.0 - mix_xgb) * pl + mix_xgb * px
        else:
            pt = pl
        ph[v0:v1] = pt[:, 0]; pb[v0:v1] = pt[:, 1]; ps[v0:v1] = pt[:, 2]
    return pb, ps, ph

def report(tag, pb, ps, ph, ths):
    for th in ths:
        tr = w = pf_pos = 0; pnl = max_dd = 0.0; fpnls = []
        for v0, v1 in fold_slices:
            r = sim_pure(pb[v0:v1], ps[v0:v1], ph[v0:v1] if ph is not None else None, train_df.iloc[v0:v1], th=th)
            tr += r["trades"]; w += r["win"]; pnl += r["pnl"]; max_dd = max(max_dd, r["dd"])
            if r["pnl"] > 0: pf_pos += 1
            fpnls.append(round(r["pnl"], 1))
        gw = w * (TP - FRICTION); gl = (tr - w) * (SL + FRICTION)
        wr = w / tr * 100.0 if tr else 0.0
        pf = gw / gl if gl > 0 else 0.0
        p100 = pnl / tr * 100.0 if tr else 0.0
        print(f"  {tag:32s} | th={th:.3f} | Tr={tr:4d} (WR={wr:5.1f}%) | PF={pf:4.2f} | Net=${pnl:+7.2f} ($/100=${p100:+6.1f}) | F+={pf_pos}/5 {fpnls} | DD=${max_dd:5.2f}")

print("\n=== SURGICAL FEATURE ABLATION (H48 BAG5) ===")
for nm, fl in [("ORIG_65F", FEATS_65), ("NO_ATR14_64F", FEATS_65_NOATR), ("CLEAN_58F", FEATS_CLEAN58),
               ("CLEAN_62F+4AFML", FEATS_CLEAN62), ("CLEAN_65F+7AFML", FEATS_CLEAN65), ("CLEAN_69F+INST", FEATS_CLEAN69)]:
    pb, ps, ph = cv_3c(fl, y48)
    report(nm, pb, ps, ph, [0.535, 0.545, 0.555])

print("\n=== MULTI-HORIZON + DIVERSE ENSEMBLE ON CLEAN_65F vs ORIG_65F ===")
# DualH (24+48) & TripleH (24+48+72) on CLEAN65 & CLEAN69 & ORIG65
for nm, fl in [("ORIG_65F", FEATS_65), ("CLEAN_65F", FEATS_CLEAN65), ("CLEAN_69F", FEATS_CLEAN69)]:
    pb24, ps24, ph24 = cv_3c(fl, y24, mix_xgb=0.25)
    pb48, ps48, ph48 = cv_3c(fl, y48, mix_xgb=0.25)
    pb72, ps72, ph72 = cv_3c(fl, y72, mix_xgb=0.25)
    report(f"{nm}_DualH(24+48)_LX", 0.5*(pb24+pb48), 0.5*(ps24+ps48), 0.5*(ph24+ph48), [0.515, 0.525, 0.535, 0.545])
    report(f"{nm}_TriH(24+48+72)_LX", (pb24+pb48+pb72)/3, (ps24+ps48+ps72)/3, (ph24+ph48+ph72)/3, [0.525, 0.535, 0.545, 0.555])

print(f"\nDone Surgical Ablation in {time.time() - t0:.1f}s")

