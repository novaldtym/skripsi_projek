"""
Deep R&D Iteration 2: Compact Non-Redundant Stationary Feature Core (~58-62 features)
Testing on STRICT Train-Only Purged 5-Fold CV (Embargo = 96 bars, 19,936 bars):
  - CORE_60 (Pruned 65F + Top 4 Institutional Levels + Top Non-Redundant AFML Features)
  - Strict Binary=0, >50%Zero=0, NaN=0, |r|>=0.90 check
  - Direct 3C (H48, Dual H24+H48), LGBM+XGB Blend, AFML Uniqueness+Calm Weights
  - Focused Compact Meta-Labeling (24 orthogonal meta-features + calibrated LogReg/LGBM/XGB)
ZERO OOS peeking.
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
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score

import real_macro_pipeline as rmp

TP = 8.50
SL = 6.50
FRICTION = 0.35
TEST_LEN = 5000
BUFFER = 96
N_SPLITS = 5

t0_all = time.time()
mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
sym = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
df_m15 = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 25032))
df_h1  = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1, 0, 8000))
df_h4  = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4, 0, 2500))
mt5.symbol_select("DXY", True)
df_dxy = to_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 25032))
mt5.shutdown()

def _ffd_weights(d=0.40, thresh=1e-3, max_k=36):
    w = [1.0]; k = 1
    while k < max_k:
        wk = -w[-1] * (d - k + 1.0) / k
        if abs(wk) < thresh: break
        w.append(wk); k += 1
    return np.array(w, dtype=float)

# Base keep list: high-value 65F minus noisy/redundant/non-stationary/binary + top 4 institutional 73F levels
DROP_FROM_65 = {
    "Session_Asia",            # pure binary 60.8% zeros
    "Macro_Post_Event_Decay",  # 89.4% zeros
    "Struct_Trend_Score",      # discrete ternary 40.9% zeros
    "ATR_14",                  # raw non-stationary USD level (|r|=0.990 w/ ATR_Pct)
    "H1_EMA50_Slope",          # |r|=0.953 w/ H1_Dist_EMA50 & |r|=0.921 w/ H1_Trend_Strength
    "BB_Bandwidth",            # |r|=0.944 w/ Swing_Range_Ratio
    "Overextension_EMA9",      # |r|=0.917 w/ EMA_21_Dist_ATR
    "BB_Pos",                  # |r|=0.911 w/ EMA_21_Dist_ATR (keep ATR-standardized EMA_21_Dist_ATR!)
    "Dist_Active_OB_Bull",     # 40.9% zero sparse
    "Dist_Active_OB_Bear",     # 38.4% zero sparse
    "Wick_Absorption_Bull",    # very low gain 370 / collinear wick
    "Lower_Wick_Ratio",        # weak noise 395
    "Upper_Wick_Ratio",        # weak AUC 50.05%
    "Body_Ratio",              # weak AUC 50.35%
}
INST_LEVELS_73 = ["Dist_Asia_High", "Dist_Asia_Low", "Dist_PDH", "Dist_PDL"]

def build_core_afml(m15, h1, h4, dxy, include_day=False):
    base = rmp.extract_real_macro_features(m15, df_h1=h1, df_h4=h4, df_dxy=dxy).copy()
    if "Macro_Volatility_Regime" in base.columns:
        base["Macro_Volatility_Regime"] = base["Macro_Volatility_Regime"].ffill().fillna(1.0)

    c = base["close"].astype(float); o = base["open"].astype(float)
    h = base["high"].astype(float);  l = base["low"].astype(float)
    v = np.maximum(base["tick_volume"].astype(float), 1.0)
    idx = base.index
    atr_pct = np.maximum(base["ATR_Pct"].astype(float), 1e-6)
    atr_val = np.maximum(atr_pct * c, 1e-6)

    # 1. Fixed Fractional Diff d=0.40 -> stationary Z-score (mean-centered causally, NO constant clipping!)
    log_c = np.log(np.maximum(c.values, 1e-6))
    w_ffd = _ffd_weights(d=0.40, thresh=1e-3, max_k=36)
    K = len(w_ffd)
    ffd_arr = np.full(len(c), np.nan, dtype=float)
    for t in range(K - 1, len(c)):
        ffd_arr[t] = float(np.dot(w_ffd, log_c[t - K + 1 : t + 1][::-1]))
    ffd_s = pd.Series(ffd_arr, index=idx).ffill().fillna(0.0)
    base["FFD_Z_96"] = np.clip((ffd_s - ffd_s.rolling(96, min_periods=16).mean().fillna(ffd_s)) /
                               np.maximum(ffd_s.rolling(96, min_periods=16).std().fillna(1e-4), 1e-6), -5.0, 5.0)
    base["FFD_Z_Slope5"] = np.clip(base["FFD_Z_96"].diff(5).fillna(0.0), -5.0, 5.0)

    # 2. Garman-Klass Realized Vol Ratio (16 vs 96 bars)
    log_hl = np.log(np.maximum(h / np.maximum(l, 1e-6), 1.0 + 1e-9))
    log_co = np.log(np.maximum(c / np.maximum(o, 1e-6), 1e-6))
    gk_bar = np.maximum(0.5 * (log_hl ** 2) - (2.0 * np.log(2.0) - 1.0) * (log_co ** 2), 1e-12)
    gk_16 = np.sqrt(gk_bar.rolling(16, min_periods=4).mean().fillna(gk_bar))
    gk_96 = np.sqrt(gk_bar.rolling(96, min_periods=16).mean().fillna(gk_16))
    base["GK_Vol_Ratio"] = np.clip(gk_16 / (gk_96 + 1e-9), 0.1, 6.0)

    # 3. Stationary Trailing Volatility Rank (48h)
    base["ATR_PctRank_192"] = atr_pct.rolling(192, min_periods=24).apply(
        lambda x: float(np.mean(x <= x[-1])), raw=True
    ).fillna(0.5)

    # 4. Causal Daily UTC Session VWAP Z & Slope
    tp = (h + l + c) / 3.0
    cum_tpv = pd.Series(tp * v, index=idx).groupby(idx.date).cumsum()
    cum_vol = pd.Series(v, index=idx).groupby(idx.date).cumsum()
    vwap = cum_tpv / np.maximum(cum_vol, 1e-6)
    base["VWAP_Session_Z"] = np.clip((c - vwap) / atr_val, -8.0, 8.0)
    base["VWAP_Session_Slope"] = np.clip(base["VWAP_Session_Z"].diff(4).fillna(0.0), -5.0, 5.0)

    # 5. Kaufman Efficiency Ratio (3h & 12h) & Lo-MacKinlay Variance Ratio
    abs_chg1 = c.diff().abs().fillna(0.0)
    base["Kaufman_ER_12"] = np.clip((c - c.shift(12).fillna(c)).abs() / (abs_chg1.rolling(12, min_periods=2).sum() + 1e-9), 0.0, 1.0)
    base["Kaufman_ER_48"] = np.clip((c - c.shift(48).fillna(c)).abs() / (abs_chg1.rolling(48, min_periods=4).sum() + 1e-9), 0.0, 1.0)
    r1 = np.log(np.maximum(c / c.shift(1).fillna(c), 1e-6))
    r4 = np.log(np.maximum(c / c.shift(4).fillna(c), 1e-6))
    base["VarRatio_4_16"] = np.clip(r4.rolling(64, min_periods=16).var().fillna(4e-8) /
                                    (4.0 * np.maximum(r1.rolling(64, min_periods=16).var().fillna(1e-8), 1e-11)), 0.1, 4.0)

    # 6. Orthogonal EMA Spread (EMA9 - EMA21) / ATR & DXY Beta-Adjusted Residuals
    ema9  = c.ewm(span=9, adjust=False).mean()
    ema21 = c.ewm(span=21, adjust=False).mean()
    base["EMA_9_21_Spread_ATR"] = np.clip((ema9 - ema21) / atr_val, -5.0, 5.0)
    if dxy is not None and len(dxy) > 0:
        dxy_c = dxy["close"].reindex(idx, method="ffill").fillna(100.0).astype(float)
        dxy_r1 = np.log(np.maximum(dxy_c / dxy_c.shift(1).fillna(dxy_c), 1e-6))
        beta_dxy = np.clip(r1.rolling(96, min_periods=24).cov(dxy_r1).fillna(0.0) /
                           np.maximum(dxy_r1.rolling(96, min_periods=24).var().fillna(1e-8), 1e-11), -3.0, 1.0)
        res1 = r1 - beta_dxy * dxy_r1
    else:
        res1 = r1
    base["DXY_Beta_Res_4"] = np.clip(res1.rolling(4, min_periods=1).sum() / atr_pct, -8.0, 8.0)
    base["DXY_Beta_Res_16"] = np.clip(res1.rolling(16, min_periods=2).sum() / atr_pct, -12.0, 12.0)

    # 7. Clean MTF Trend Alignment (closed-bar H1 x H4)
    base["MTF_Trend_Align"] = np.clip(base["H1_Trend_Strength"] * base["Trend_H4_Bull"], -6.0, 6.0)

    keep_base = [col for col in rmp.FEATS_SKRIPSI_65 if col not in DROP_FROM_65]
    if not include_day:
        keep_base = [col for col in keep_base if col not in ("Day_Sin", "Day_Cos")]
    feats = keep_base + INST_LEVELS_73 + [
        "FFD_Z_96", "FFD_Z_Slope5", "GK_Vol_Ratio", "ATR_PctRank_192",
        "VWAP_Session_Z", "VWAP_Session_Slope",
        "Kaufman_ER_12", "Kaufman_ER_48", "VarRatio_4_16",
        "EMA_9_21_Spread_ATR", "DXY_Beta_Res_4", "DXY_Beta_Res_16", "MTF_Trend_Align",
    ]
    for col in feats:
        base[col] = base[col].replace([np.inf, -np.inf], np.nan).fillna(0.0)
    return base, feats

df_c, CORE_NODAY = build_core_afml(df_m15, df_h1, df_h4, df_dxy, include_day=False)
CORE_DAY = CORE_NODAY + ["Day_Sin", "Day_Cos"]

# Also prepare original 65F (same df_c base already contains all 65F!)
FEATS_65 = list(rmp.FEATS_SKRIPSI_65)
df_c["Macro_Volatility_Regime"] = df_c["Macro_Volatility_Regime"].ffill().fillna(1.0)

train_df = df_c.iloc[: len(df_c) - TEST_LEN - BUFFER].copy()
N_TR = len(train_df)

# Verify feature audit quality of CORE_DAY and CORE_NODAY on Train ONLY
for nm, fl in [("CORE_NODAY", CORE_NODAY), ("CORE_DAY", CORE_DAY)]:
    corr = train_df[fl].corr().abs()
    hi = [(corr.iloc[i, j], fl[i], fl[j]) for i in range(len(fl)) for j in range(i + 1, len(fl)) if corr.iloc[i, j] >= 0.90]
    nb = sum(1 for c in fl if train_df[c].nunique() <= 2)
    nz = sum(1 for c in fl if (train_df[c] == 0).mean() > 0.40)
    print(f"{nm:10s} ({len(fl)} feats) | NaN=0 | Binary={nb} | >40%Zero={nz} | Collinear|r|>=0.90={len(hi)}")
    for v, a, b in hi:
        print(f"    |r|={v:.3f} : {a} <--> {b}")

# Labels & Folds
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

def sim_pure(p_buy, p_sell, p_hold, df_eval, th=0.545, friction=FRICTION):
    c = df_eval["close"].values; h = df_eval["high"].values; l = df_eval["low"].values
    n = len(c); in_pos = False; pt = 0; ep = 0.0; ei = 0
    trades = []; eq = 500.0; eqs = [eq]
    for i in range(n):
        if in_pos:
            if pt == 1:
                if l[i] <= ep - SL: pnl = -SL - friction; eq += pnl; trades.append((pnl, -1)); in_pos = False
                elif h[i] >= ep + TP: pnl = TP - friction; eq += pnl; trades.append((pnl, 1)); in_pos = False
            else:
                if h[i] >= ep + SL: pnl = -SL - friction; eq += pnl; trades.append((pnl, -1)); in_pos = False
                elif l[i] <= ep - TP: pnl = TP - friction; eq += pnl; trades.append((pnl, 1)); in_pos = False
        if not in_pos and i < n - 1:
            pb = float(p_buy[i]); ps = float(p_sell[i]); pn = float(p_hold[i]) if p_hold is not None else 0.0
            if pb >= th and pb > ps and pb > pn: in_pos = True; pt = 1; ep = c[i]
            elif ps >= th and ps > pb and ps > pn: in_pos = True; pt = 2; ep = c[i]
        eqs.append(eq)
    nt = len(trades)
    if nt == 0: return dict(trades=0, win=0, loss=0, pnl=0.0, dd=0.0)
    w = sum(1 for t in trades if t[1] == 1)
    arr = np.array(eqs)
    return dict(trades=nt, win=w, loss=nt - w, pnl=sum(t[0] for t in trades), dd=float(np.max(np.maximum.accumulate(arr) - arr)))

def report_cv(tag, pb, ps, ph, fold_slices, th_list):
    print(f"--- {tag} ---")
    for th in th_list:
        tr = w = pf_pos = 0; pnl = max_dd = 0.0
        for v0, v1 in fold_slices:
            r = sim_pure(pb[v0:v1], ps[v0:v1], ph[v0:v1] if ph is not None else None, train_df.iloc[v0:v1], th=th)
            tr += r["trades"]; w += r["win"]; pnl += r["pnl"]; max_dd = max(max_dd, r["dd"])
            if r["pnl"] > 0: pf_pos += 1
        gw = w * (TP - FRICTION); gl = (tr - w) * (SL + FRICTION)
        wr = w / tr * 100.0 if tr else 0.0
        pf = gw / gl if gl > 0 else (99.0 if gw > 0 else 0.0)
        p100 = pnl / tr * 100.0 if tr else 0.0
        print(f"  th={th:.3f} | Tr={tr:4d} (WR={wr:5.1f}%) | PF={pf:4.2f} | Net=${pnl:+7.2f} ($/100=${p100:+6.1f}) | Folds+={pf_pos}/5 | MaxF_DD=${max_dd:5.2f}")

y48 = label_tb(train_df, 48)
y24 = label_tb(train_df, 24)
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

P_LGBM_SFT = dict(objective="multiclass", num_class=3, n_estimators=360, learning_rate=0.018,
                  max_depth=4, num_leaves=12, min_child_samples=120, subsample=0.75, subsample_freq=1,
                  colsample_bytree=0.55, reg_alpha=2.0, reg_lambda=10.0, min_split_gain=0.02, n_jobs=-1, verbose=-1)
P_LGBM_D3  = dict(objective="multiclass", num_class=3, n_estimators=420, learning_rate=0.015,
                  max_depth=3, num_leaves=7, min_child_samples=150, subsample=0.75, subsample_freq=1,
                  colsample_bytree=0.50, reg_alpha=2.5, reg_lambda=14.0, min_split_gain=0.02, n_jobs=-1, verbose=-1)
P_XGB_3C   = dict(objective="multi:softprob", num_class=3, n_estimators=320, learning_rate=0.018,
                  max_depth=3, min_child_weight=100, subsample=0.75, colsample_bytree=0.50,
                  reg_alpha=2.5, reg_lambda=12.0, tree_method="hist", n_jobs=-1, eval_metric="mlogloss")

SEEDS5 = (11, 22, 33, 42, 77)
SEEDS3 = (11, 42, 77)

def cv_3c(feats, y, params=P_LGBM_SFT, seeds=SEEDS5, mix_xgb=0.0, weight_arr=None):
    X = train_df[feats].values
    pb = np.zeros(N_TR); ps = np.zeros(N_TR); ph = np.zeros(N_TR)
    gains = np.zeros(len(feats))
    for tr_idx, v0, v1 in folds:
        sw = weight_arr[tr_idx] if weight_arr is not None else None
        p_l = np.zeros((v1 - v0, 3))
        for sd in seeds:
            m = LGBMClassifier(**{**params, "random_state": sd}).fit(X[tr_idx], y[tr_idx], sample_weight=sw)
            p_l += m.predict_proba(X[v0:v1]) / len(seeds)
            gains += m.booster_.feature_importance(importance_type="gain") / (len(folds) * len(seeds))
        if mix_xgb > 0.0:
            p_x = np.zeros((v1 - v0, 3))
            for sd in SEEDS3:
                xm = XGBClassifier(**{**P_XGB_3C, "random_state": sd}).fit(X[tr_idx], y[tr_idx], sample_weight=sw)
                p_x += xm.predict_proba(X[v0:v1]) / len(SEEDS3)
            p_tot = (1.0 - mix_xgb) * p_l + mix_xgb * p_x
        else:
            p_tot = p_l
        ph[v0:v1] = p_tot[:, 0]; pb[v0:v1] = p_tot[:, 1]; ps[v0:v1] = p_tot[:, 2]
    return pb, ps, ph, gains

# Inverse volatility calm weights + AFML time-decay recency weights (mild linear 0.65 -> 1.0)
ap = train_df["ATR_Pct"].values
med_ap = pd.Series(ap).rolling(200, min_periods=20).median().fillna(np.median(ap)).values
calm_w = np.clip(1.0 / np.maximum(ap / (med_ap + 1e-9), 0.8), 0.5, 1.2)
rec_w  = np.linspace(0.70, 1.00, N_TR)

print("\n=== [1] COMPACT CORE_AFML (~66-68 FEATS) DIRECT 3C PURGED 5-FOLD CV ===")
pb0, ps0, ph0, _ = cv_3c(FEATS_65, y48, P_LGBM_SFT, SEEDS5)
report_cv("B0_Orig65F_H48Bag5", pb0, ps0, ph0, fold_slices, [0.525, 0.535, 0.545, 0.555])

pb_cd, ps_cd, ph_cd, g_cd = cv_3c(CORE_DAY, y48, P_LGBM_SFT, SEEDS5)
report_cv("C1_CoreDay_H48Bag5", pb_cd, ps_cd, ph_cd, fold_slices, [0.525, 0.535, 0.545, 0.555])

pb_cnd, ps_cnd, ph_cnd, g_cnd = cv_3c(CORE_NODAY, y48, P_LGBM_SFT, SEEDS5)
report_cv("C2_CoreNoDay_H48Bag5", pb_cnd, ps_cnd, ph_cnd, fold_slices, [0.525, 0.535, 0.545, 0.555])

pb_mix, ps_mix, ph_mix, _ = cv_3c(CORE_NODAY, y48, P_LGBM_SFT, SEEDS5, mix_xgb=0.35)
report_cv("C3_CoreNoDay_65LGBM+35XGB", pb_mix, ps_mix, ph_mix, fold_slices, [0.520, 0.530, 0.540, 0.550])

pb_cw, ps_cw, ph_cw, _ = cv_3c(CORE_NODAY, y48, P_LGBM_SFT, SEEDS5, mix_xgb=0.35, weight_arr=calm_w)
report_cv("C4_CoreNoDay_CalmW_LGBM+XGB", pb_cw, ps_cw, ph_cw, fold_slices, [0.520, 0.530, 0.540, 0.550])

# Dual Horizon H24 + H48 on CORE_NODAY
pb24, ps24, ph24, _ = cv_3c(CORE_NODAY, y24, P_LGBM_SFT, SEEDS5, mix_xgb=0.30)
report_cv("C5_CoreNoDay_DualH(24+48)/2", 0.5*(pb24+pb_mix), 0.5*(ps24+ps_mix), 0.5*(ph24+ph_mix), fold_slices, [0.515, 0.525, 0.535, 0.545])

# Also Dual Horizon on CORE_DAY
pb24d, ps24d, ph24d, _ = cv_3c(CORE_DAY, y24, P_LGBM_SFT, SEEDS5, mix_xgb=0.30)
pb_mixd, ps_mixd, ph_mixd, _ = cv_3c(CORE_DAY, y48, P_LGBM_SFT, SEEDS5, mix_xgb=0.30)
report_cv("C6_CoreDay_DualH_LGBM+XGB", 0.5*(pb24d+pb_mixd), 0.5*(ps24d+ps_mixd), 0.5*(ph24d+ph_mixd), fold_slices, [0.515, 0.525, 0.535, 0.545])

# Print top 10 & bottom 5 gain of CORE_NODAY to confirm zero dead AFML features
gdf = pd.DataFrame({"feat": CORE_NODAY, "gain": g_cnd}).sort_values("gain", ascending=False)
print("\n[CORE_NODAY Top 10 & Bottom 5 Gain Check]")
for _, r in gdf.head(10).iterrows(): print(f"    TOP {r['feat']:26s} gain={r['gain']:7.1f}")
for _, r in gdf.tail(5).iterrows():  print(f"    LOW {r['feat']:26s} gain={r['gain']:7.1f}")

# ---------------------------------------------------------------------------
# [2] FOCUSED LOW-DIMENSIONAL META-LABELING (AFML CH.3, ~24 ORTHOGONAL META-FEATURES)
# ---------------------------------------------------------------------------
print("\n=== [2] COMPACT 24-FEATURE STAGE-2 META-LABELING (OOF STAGE-1 MARGIN GATE) ===")
META_CTX_COLS = [
    "ATR_Pct", "ATR_PctRank_192", "GK_Vol_Ratio", "Range_24H_Ratio", "Swing_Range_Ratio",
    "Kaufman_ER_12", "Kaufman_ER_48", "VarRatio_4_16", "ADX_14",
    "Hour_Sin", "Hour_Cos", "Macro_Danger_Zone", "DXY_EMA20_Dist", "XAU_DXY_Divergence_Z"
]
ALIGN_COLS = [
    "H1_Trend_Strength", "H4_Dist_EMA50", "Trend_H4_Bull",
    "EMA_21_Dist_ATR", "FFD_Z_Slope5", "VWAP_Session_Z", "DXY_Beta_Res_4", "MTF_Trend_Align"
]

def build_compact_meta_X(df_s, s1_pb, s1_ps, s1_ph, side_sign):
    margin = np.abs(s1_pb - s1_ps)
    conf_dir = np.maximum(s1_pb, s1_ps)
    dom = conf_dir / np.maximum(s1_pb + s1_ps, 1e-6)
    cols = [side_sign, conf_dir, margin, dom, s1_ph]
    for col in ALIGN_COLS:
        cols.append(side_sign * df_s[col].values)
    for col in META_CTX_COLS:
        cols.append(df_s[col].values)
    return np.column_stack(cols)

def run_compact_metalabel(feats, min_margin=0.06, blend_s1=0.0):
    X = train_df[feats].values
    pb_out = np.zeros(N_TR); ps_out = np.zeros(N_TR)
    aucs = []
    for tr_idx, v0, v1 in folds:
        n_sub = len(tr_idx); sub_sz = n_sub // 4
        oof_pb = np.zeros(n_sub); oof_ps = np.zeros(n_sub); oof_ph = np.zeros(n_sub)
        for sf in range(4):
            sv0 = sf * sub_sz; sv1 = (sf + 1) * sub_sz if sf < 3 else n_sub
            val_orig = tr_idx[sv0:sv1]
            in_tr = tr_idx[(tr_idx < val_orig[0] - BUFFER) | (tr_idx > val_orig[-1] + BUFFER)]
            m1 = LGBMClassifier(**{**P_LGBM_SFT, "n_estimators": 280, "random_state": 42 + sf}).fit(X[in_tr], y48[in_tr])
            pr = m1.predict_proba(X[val_orig])
            oof_ph[sv0:sv1] = pr[:, 0]; oof_pb[sv0:sv1] = pr[:, 1]; oof_ps[sv0:sv1] = pr[:, 2]

        # Full outer Stage-1
        vp1 = np.zeros((v1 - v0, 3))
        for sd in SEEDS3:
            vp1 += LGBMClassifier(**{**P_LGBM_SFT, "random_state": sd}).fit(X[tr_idx], y48[tr_idx]).predict_proba(X[v0:v1]) / len(SEEDS3)
        v_ph = vp1[:, 0]; v_pb = vp1[:, 1]; v_ps = vp1[:, 2]

        # Directional proposal: directional prob leads opposite by >= min_margin and beats neutral or passes base floor
        tr_side = np.where((oof_pb - oof_ps >= min_margin) & (oof_pb > oof_ph * 0.70), 1.0,
                  np.where((oof_ps - oof_pb >= min_margin) & (oof_ps > oof_ph * 0.70), -1.0, 0.0))
        v_side  = np.where((v_pb - v_ps >= min_margin) & (v_pb > v_ph * 0.70), 1.0,
                  np.where((v_ps - v_pb >= min_margin) & (v_ps > v_ph * 0.70), -1.0, 0.0))

        tr_meta_y = np.where(tr_side == 1.0, (br96[tr_idx] == 1).astype(int), (sr96[tr_idx] == 1).astype(int))
        tr_valid = (tr_side != 0.0) & np.where(tr_side == 1.0, br96[tr_idx] != 0, sr96[tr_idx] != 0)
        X_tr_m = build_compact_meta_X(train_df.iloc[tr_idx], oof_pb, oof_ps, oof_ph, tr_side)
        X_va_m = build_compact_meta_X(train_df.iloc[v0:v1], v_pb, v_ps, v_ph, v_side)

        # Compact strongly regularized Stage-2 ensemble (L2 LogReg + Depth-2/3 LGBM + XGB)
        sc = StandardScaler()
        lr = LogisticRegression(C=0.05, max_iter=500).fit(sc.fit_transform(X_tr_m[tr_valid]), tr_meta_y[tr_valid])
        p2_lr = lr.predict_proba(sc.transform(X_va_m))[:, 1]

        p2_tree = np.zeros(v1 - v0); den = 0
        for sd in SEEDS3:
            m2 = LGBMClassifier(objective="binary", n_estimators=220, learning_rate=0.015, max_depth=3, num_leaves=6,
                                min_child_samples=100, subsample=0.75, colsample_bytree=0.70, reg_alpha=3.0, reg_lambda=15.0,
                                random_state=sd, n_jobs=-1, verbose=-1).fit(X_tr_m[tr_valid], tr_meta_y[tr_valid])
            x2 = XGBClassifier(objective="binary:logistic", n_estimators=200, learning_rate=0.015, max_depth=2,
                               min_child_weight=80, subsample=0.75, colsample_bytree=0.70, reg_alpha=3.0, reg_lambda=15.0,
                               tree_method="hist", random_state=sd, n_jobs=-1, eval_metric="logloss").fit(X_tr_m[tr_valid], tr_meta_y[tr_valid])
            p2_tree += 0.5 * m2.predict_proba(X_va_m)[:, 1] + 0.5 * x2.predict_proba(X_va_m)[:, 1]
            den += 1
        p2_va = 0.35 * p2_lr + 0.65 * (p2_tree / den)
        if blend_s1 > 0.0:
            s1_dir_p = np.where(v_side == 1.0, v_pb, np.where(v_side == -1.0, v_ps, 0.0))
            p2_final = (1.0 - blend_s1) * p2_va + blend_s1 * s1_dir_p
        else:
            p2_final = p2_va

        v_my = np.where(v_side == 1.0, (br96[v0:v1] == 1).astype(int), (sr96[v0:v1] == 1).astype(int))
        vv = (v_side != 0.0) & np.where(v_side == 1.0, br96[v0:v1] != 0, sr96[v0:v1] != 0)
        if vv.sum() > 20 and len(np.unique(v_my[vv])) == 2:
            aucs.append(roc_auc_score(v_my[vv], p2_final[vv]))

        pb_out[v0:v1] = np.where(v_side == 1.0, p2_final, 0.0)
        ps_out[v0:v1] = np.where(v_side == -1.0, p2_final, 0.0)
    print(f"  [Compact Meta-Label margin>={min_margin:.2f}, blend_s1={blend_s1:.2f}] Stage-2 OOF ROC-AUC = {np.mean(aucs)*100:.2f}% (folds={len(aucs)})")
    return pb_out, ps_out

for mg in (0.04, 0.08):
    pm_b, pm_s = run_compact_metalabel(CORE_NODAY, min_margin=mg, blend_s1=0.0)
    report_cv(f"M1_CompactMeta_mg{int(mg*100)}", pm_b, pm_s, None, fold_slices, [0.47, 0.49, 0.51, 0.53])
    pm_b2, pm_s2 = run_compact_metalabel(CORE_NODAY, min_margin=mg, blend_s1=0.50)
    report_cv(f"M2_Meta+S1Blend_mg{int(mg*100)}", pm_b2, pm_s2, None, fold_slices, [0.49, 0.51, 0.53, 0.545])

print(f"\nCompleted R&D Iteration 2 in {time.time() - t0_all:.1f}s")

