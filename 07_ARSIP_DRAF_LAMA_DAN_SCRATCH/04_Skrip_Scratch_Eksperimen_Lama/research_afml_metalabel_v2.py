"""
Deep R&D Script (Step 1): Feature Cleanup + AFML Literature Microstructure Features
+ Diverse Ensemble (LightGBM + XGBoost) + Genuine Two-Stage Meta-Labeling
Strictly Purged 5-Fold CV (Embargo = 96 bars) on Train Set ONLY (~19,936 bars).
ZERO OOS peeking. ZERO production file mutations.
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
print("=" * 118)
print("  DEEP R&D V2: AFML CLEAN FEATURES + LGBM/XGB ENSEMBLE + TWO-STAGE META-LABELING")
print("  STRICT TRAIN-ONLY PURGED 5-FOLD CV (EMBARGO=96) | PURE TP $8.50 / SL $6.50 | FRIC $0.35")
print("=" * 118)

# 1. Fetch exact live MT5 data
mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
sym = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
df_m15 = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 25032))
df_h1  = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1, 0, 8000))
df_h4  = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4, 0, 2500))
mt5.symbol_select("DXY", True)
df_dxy = to_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 25032))
mt5.shutdown()

print(f"Loaded MT5 {sym}: M15={len(df_m15)} bars ({df_m15.index[0]} -> {df_m15.index[-1]})")

# ---------------------------------------------------------------------------
# 2. Strictly Causal AFML V2 Feature Builder
# ---------------------------------------------------------------------------
DROP_JUNK_79 = {
    "Session_Asia",            # pure binary 60.8% zeros, redundant w/ Hour_Sin/Cos
    "Slanted_Retest_Bull",     # 83.1% zeros sparse flag
    "Slanted_Retest_Bear",     # 82.6% zeros sparse flag
    "Macro_Post_Event_Decay",  # 89.4% zeros ultra-sparse
    "Struct_Trend_Score",      # crude ternary discrete uniq=3
    "ATR_14",                  # raw USD scale non-stationary (|r|=0.990 w/ ATR_Pct)
    "H1_EMA50_Slope",          # |r|=0.953 w/ H1_Dist_EMA50 & |r|=0.921 w/ H1_Trend_Strength
    "BB_Bandwidth",            # |r|=0.944 w/ Swing_Range_Ratio
    "Overextension_EMA9",      # |r|=0.917 w/ EMA_21_Dist_ATR & |r|=0.909 w/ BB_Pos
}

def _ffd_weights(d=0.40, thresh=1e-3, max_k=40):
    w = [1.0]
    k = 1
    while k < max_k:
        wk = -w[-1] * (d - k + 1.0) / k
        if abs(wk) < thresh:
            break
        w.append(wk)
        k += 1
    return np.array(w, dtype=float)

def build_afml_v2_features(m15, h1, h4, dxy, include_day_cycle=True):
    base = rmp.extract_real_macro_features(m15, df_h1=h1, df_h4=h4, df_dxy=dxy).copy()
    # Fix warmup-only 13 NaNs strictly forward/neutral (zero bfill!)
    if "Macro_Volatility_Regime" in base.columns:
        base["Macro_Volatility_Regime"] = base["Macro_Volatility_Regime"].ffill().fillna(1.0)

    c = base["close"].astype(float)
    o = base["open"].astype(float)
    h = base["high"].astype(float)
    l = base["low"].astype(float)
    v = np.maximum(base["tick_volume"].astype(float), 1.0)
    idx = base.index
    atr_pct = np.maximum(base["ATR_Pct"].astype(float), 1e-6)
    atr_val = np.maximum(atr_pct * c, 1e-6)

    # A. Fixed-Width Window Fractional Differentiation d=0.40 on log(close)
    log_c = np.log(np.maximum(c.values, 1e-6))
    w_ffd = _ffd_weights(d=0.40, thresh=1e-3, max_k=36)
    K = len(w_ffd)
    ffd_arr = np.zeros(len(c), dtype=float)
    # Causal convolution: ffd[t] = sum_{k=0..K-1} w[k] * log_c[t-k]
    for t in range(K - 1, len(c)):
        ffd_arr[t] = float(np.dot(w_ffd, log_c[t - K + 1 : t + 1][::-1]))
    # Warmup first K-1 bars neutrally using expanding stationary mean proxy (=0)
    ffd_s = pd.Series(ffd_arr, index=idx)
    ffd_mean96 = ffd_s.rolling(96, min_periods=16).mean().fillna(0.0)
    ffd_std96  = np.maximum(ffd_s.rolling(96, min_periods=16).std().fillna(1e-4), 1e-6)
    base["FFD_Z_96"] = np.clip((ffd_s - ffd_mean96) / ffd_std96, -5.0, 5.0)
    base["FFD_Norm_ATR"] = np.clip(ffd_s / atr_pct, -10.0, 10.0)
    base["FFD_Slope_5"] = base["FFD_Norm_ATR"].diff(5).fillna(0.0)

    # B. Garman-Klass (1980) & Parkinson (1980) Realized Volatility Ratios (strictly causal)
    log_hl = np.log(np.maximum(h / np.maximum(l, 1e-6), 1.0 + 1e-9))
    log_co = np.log(np.maximum(c / np.maximum(o, 1e-6), 1e-6))
    gk_bar = np.maximum(0.5 * (log_hl ** 2) - (2.0 * np.log(2.0) - 1.0) * (log_co ** 2), 1e-12)
    gk_16 = np.sqrt(gk_bar.rolling(16, min_periods=4).mean().fillna(gk_bar))
    gk_96 = np.sqrt(gk_bar.rolling(96, min_periods=16).mean().fillna(gk_16))
    base["GK_Vol_Ratio"] = np.clip(gk_16 / (gk_96 + 1e-9), 0.1, 6.0)

    pk_bar = (log_hl ** 2) / (4.0 * np.log(2.0))
    pk_16 = np.sqrt(pk_bar.rolling(16, min_periods=4).mean().fillna(pk_bar))
    base["Parkinson_ATR_Ratio"] = np.clip(pk_16 / atr_pct, 0.1, 6.0)

    # C. Stationary Trailing Volatility Regime (replaces raw non-stationary USD ATR_14)
    atr_m96 = atr_pct.rolling(96, min_periods=16).mean().fillna(atr_pct)
    atr_s96 = np.maximum(atr_pct.rolling(96, min_periods=16).std().fillna(atr_pct * 0.25), 1e-7)
    base["ATR_Z_96"] = np.clip((atr_pct - atr_m96) / atr_s96, -4.0, 6.0)
    base["ATR_PctRank_192"] = atr_pct.rolling(192, min_periods=24).apply(
        lambda x: float(np.mean(x <= x[-1])), raw=True
    ).fillna(0.5)

    # D. Causal Daily UTC Session VWAP Z-Score & Slope (cumsum = 100% causal)
    tp = (h + l + c) / 3.0
    tp_v = pd.Series(tp * v, index=idx)
    vol_s = pd.Series(v, index=idx)
    cum_tpv = tp_v.groupby(idx.date).cumsum()
    cum_vol = vol_s.groupby(idx.date).cumsum()
    vwap = cum_tpv / np.maximum(cum_vol, 1e-6)
    base["VWAP_Session_Z"] = np.clip((c - vwap) / atr_val, -8.0, 8.0)
    base["VWAP_Session_Slope"] = np.clip(base["VWAP_Session_Z"].diff(4).fillna(0.0), -5.0, 5.0)

    # E. Corwin-Schultz (2012) Effective Spread / Liquidity Stress Proxy (bars t-1, t)
    h_prev = h.shift(1).fillna(h)
    l_prev = l.shift(1).fillna(l)
    log_hl_prev = np.log(np.maximum(h_prev / np.maximum(l_prev, 1e-6), 1.0 + 1e-9))
    beta_cs = (log_hl ** 2) + (log_hl_prev ** 2)
    h2 = np.maximum(h, h_prev)
    l2 = np.minimum(l, l_prev)
    gamma_cs = np.log(np.maximum(h2 / np.maximum(l2, 1e-6), 1.0 + 1e-9)) ** 2
    denom_cs = 3.0 - 2.0 * np.sqrt(2.0)
    alpha_cs = np.maximum((np.sqrt(2.0 * beta_cs) - np.sqrt(beta_cs)) / denom_cs - np.sqrt(gamma_cs / denom_cs), 0.0)
    cs_sp = 2.0 * (np.exp(alpha_cs) - 1.0) / (1.0 + np.exp(alpha_cs))
    base["CS_Spread_Proxy"] = np.clip(cs_sp.rolling(8, min_periods=2).mean().fillna(0.0) / atr_pct, 0.0, 4.0)

    # F. Kaufman Efficiency Ratio (12 bars = 3h, 48 bars = 12h) & Variance Ratio
    abs_chg1 = c.diff().abs().fillna(0.0)
    base["Kaufman_ER_12"] = np.clip((c - c.shift(12).fillna(c)).abs() / (abs_chg1.rolling(12, min_periods=2).sum() + 1e-9), 0.0, 1.0)
    base["Kaufman_ER_48"] = np.clip((c - c.shift(48).fillna(c)).abs() / (abs_chg1.rolling(48, min_periods=4).sum() + 1e-9), 0.0, 1.0)

    r1 = np.log(np.maximum(c / c.shift(1).fillna(c), 1e-6))
    r4 = np.log(np.maximum(c / c.shift(4).fillna(c), 1e-6))
    v1 = r1.rolling(64, min_periods=16).var().fillna(1e-8)
    v4 = r4.rolling(64, min_periods=16).var().fillna(4e-8)
    base["VarRatio_4_16"] = np.clip(v4 / (4.0 * np.maximum(v1, 1e-11)), 0.1, 4.0)

    # G. Orthogonal EMA Spread & Signed Candle Flow Skew
    ema9  = c.ewm(span=9, adjust=False).mean()
    ema21 = c.ewm(span=21, adjust=False).mean()
    base["EMA_9_21_Spread_ATR"] = np.clip((ema9 - ema21) / atr_val, -5.0, 5.0)
    signed_flow = ((c - o) / (np.maximum(h - l, 1e-6))) * (v / np.maximum(v.rolling(20, min_periods=2).mean().fillna(v), 1e-6))
    base["Candle_Signed_Skew_8"] = np.clip(signed_flow.rolling(8, min_periods=2).mean().fillna(0.0), -4.0, 4.0)

    # H. Causal DXY 24h Rolling Beta-Adjusted Gold Residual
    if dxy is not None and len(dxy) > 0:
        dxy_c = dxy["close"].reindex(idx, method="ffill").fillna(100.0).astype(float)
        # Causal exact alignment fallback if first bars predate dxy
        dxy_r1 = np.log(np.maximum(dxy_c / dxy_c.shift(1).fillna(dxy_c), 1e-6))
        cov96 = r1.rolling(96, min_periods=24).cov(dxy_r1).fillna(0.0)
        var96 = dxy_r1.rolling(96, min_periods=24).var().fillna(1e-8)
        beta_dxy = np.clip(cov96 / np.maximum(var96, 1e-11), -3.0, 1.0)
        res1 = r1 - beta_dxy * dxy_r1
        base["DXY_Beta_Res_4"] = np.clip(res1.rolling(4, min_periods=1).sum() / atr_pct, -8.0, 8.0)
        base["DXY_Beta_Res_16"] = np.clip(res1.rolling(16, min_periods=2).sum() / atr_pct, -12.0, 12.0)
    else:
        base["DXY_Beta_Res_4"] = np.clip(r1.rolling(4, min_periods=1).sum() / atr_pct, -8.0, 8.0)
        base["DXY_Beta_Res_16"] = np.clip(r1.rolling(16, min_periods=2).sum() / atr_pct, -12.0, 12.0)

    # I. Clean H1-H4 Alignment Product (continuous, closed-bar derived)
    base["MTF_Trend_Align"] = np.clip(base["H1_Trend_Strength"] * base["Trend_H4_Bull"], -6.0, 6.0)

    keep_base = [col for col in rmp.FEATS_REF_23 if col not in DROP_JUNK_79]
    if not include_day_cycle:
        keep_base = [col for col in keep_base if col not in ("Day_Sin", "Day_Cos")]
    new_cols = [
        "FFD_Z_96", "FFD_Norm_ATR", "FFD_Slope_5",
        "GK_Vol_Ratio", "Parkinson_ATR_Ratio",
        "ATR_Z_96", "ATR_PctRank_192",
        "VWAP_Session_Z", "VWAP_Session_Slope",
        "CS_Spread_Proxy",
        "Kaufman_ER_12", "Kaufman_ER_48", "VarRatio_4_16",
        "EMA_9_21_Spread_ATR", "Candle_Signed_Skew_8",
        "DXY_Beta_Res_4", "DXY_Beta_Res_16",
        "MTF_Trend_Align",
    ]
    feats = keep_base + new_cols
    # Final NaN/Inf safety
    for col in feats:
        base[col] = base[col].replace([np.inf, -np.inf], np.nan).fillna(0.0)
    return base, feats

df_v2, FEATS_V2 = build_afml_v2_features(df_m15, df_h1, df_h4, df_dxy, include_day_cycle=True)
FEATS_V2_NODAY = [c for c in FEATS_V2 if c not in ("Day_Sin", "Day_Cos")]
FEATS_65 = list(rmp.FEATS_SKRIPSI_65)

train_df = df_v2.iloc[: len(df_v2) - TEST_LEN - BUFFER].copy()
N_TR = len(train_df)
print(f"Built AFML_V2: {len(FEATS_V2)} clean features (no-day={len(FEATS_V2_NODAY)}), Train={N_TR} bars ({train_df.index[0]} -> {train_df.index[-1]})")

# Check AFML_V2 for NaNs, Binary flags, Sparse flags, and Collinearity |r| >= 0.90 on Train ONLY
corr = train_df[FEATS_V2].corr().abs()
hi_pairs = []
for i in range(len(FEATS_V2)):
    for j in range(i + 1, len(FEATS_V2)):
        val = corr.iloc[i, j]
        if pd.notna(val) and val >= 0.90:
            hi_pairs.append((val, FEATS_V2[i], FEATS_V2[j]))
n_bin = sum(1 for c in FEATS_V2 if train_df[c].nunique() <= 2)
n_sp50 = sum(1 for c in FEATS_V2 if (train_df[c] == 0).mean() > 0.50)
print(f"AFML_V2 Train Quality: NaNs={int(train_df[FEATS_V2].isna().sum().sum())} | Binary={n_bin} | >50%Zero={n_sp50} | Collinear|r|>=0.90={len(hi_pairs)}")
for val, a, b in hi_pairs:
    print(f"    |r|={val:.3f} : {a} <--> {b}")

# ---------------------------------------------------------------------------
# 3. Labels & Simulator (Strictly Pure TP $8.50 / SL $6.50, Zero Trailing/BEP)
# ---------------------------------------------------------------------------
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

def sim_pure(p_buy, p_sell, p_hold, df_eval, th=0.545, chop_mask=None, friction=FRICTION):
    c = df_eval["close"].values; h = df_eval["high"].values; l = df_eval["low"].values
    n = len(c); in_pos = False; pt = 0; ep = 0.0; ei = 0
    trades = []; eq = 500.0; eqs = [eq]; consec = 0; max_consec = 0
    for i in range(n):
        if in_pos:
            if pt == 1:
                if l[i] <= ep - SL:
                    pnl = -SL - friction; eq += pnl; trades.append((ei, i, 1, pnl, -1))
                    consec += 1; max_consec = max(max_consec, consec); in_pos = False
                elif h[i] >= ep + TP:
                    pnl = TP - friction; eq += pnl; trades.append((ei, i, 1, pnl, 1))
                    consec = 0; in_pos = False
            else:
                if h[i] >= ep + SL:
                    pnl = -SL - friction; eq += pnl; trades.append((ei, i, 2, pnl, -1))
                    consec += 1; max_consec = max(max_consec, consec); in_pos = False
                elif l[i] <= ep - TP:
                    pnl = TP - friction; eq += pnl; trades.append((ei, i, 2, pnl, 1))
                    consec = 0; in_pos = False
        if not in_pos and i < n - 1:
            if chop_mask is not None and not chop_mask[i]:
                eqs.append(eq); continue
            pb = float(p_buy[i]); ps = float(p_sell[i]); pn = float(p_hold[i]) if p_hold is not None else 0.0
            if pb >= th and pb > ps and pb > pn:
                in_pos = True; pt = 1; ep = c[i]; ei = i
            elif ps >= th and ps > pb and ps > pn:
                in_pos = True; pt = 2; ep = c[i]; ei = i
        eqs.append(eq)
    nt = len(trades)
    if nt == 0:
        return dict(trades=0, win=0, loss=0, wr=0.0, pf=0.0, pnl=0.0, dd=0.0)
    w = sum(1 for t in trades if t[4] == 1)
    gw = sum(t[3] for t in trades if t[3] > 0)
    gl = abs(sum(t[3] for t in trades if t[3] <= 0))
    arr = np.array(eqs)
    dd = float(np.max(np.maximum.accumulate(arr) - arr))
    return dict(trades=nt, win=w, loss=nt - w, wr=w / nt * 100.0, pf=(gw / gl if gl > 0 else 99.0), pnl=sum(t[3] for t in trades), dd=dd)

def eval_folds_summary(tag, pb, ps, ph, fold_slices, th_list, chop_mask=None):
    for th in th_list:
        tot_tr = 0; tot_w = 0; tot_pnl = 0.0; pos_f = 0; max_dd = 0.0; gw = 0.0; gl = 0.0
        for (v0, v1) in fold_slices:
            cm = chop_mask[v0:v1] if chop_mask is not None else None
            r = sim_pure(pb[v0:v1], ps[v0:v1], ph[v0:v1] if ph is not None else None, train_df.iloc[v0:v1], th=th, chop_mask=cm)
            tot_tr += r["trades"]; tot_w += r["win"]; tot_pnl += r["pnl"]
            max_dd = max(max_dd, r["dd"])
            if r["pnl"] > 0: pos_f += 1
            # Reconstruct gross win/loss approx using fixed payouts
            gw += r["win"] * (TP - FRICTION)
            gl += r["loss"] * (SL + FRICTION)
        wr = (tot_w / tot_tr * 100.0) if tot_tr else 0.0
        pf = (gw / gl) if gl > 0 else (99.0 if gw > 0 else 0.0)
        p100 = (tot_pnl / tot_tr * 100.0) if tot_tr else 0.0
        print(f"  {tag:36s} | th={th:.3f} | Tr={tot_tr:4d} (WR={wr:5.1f}%) | PF={pf:4.2f} | Net=${tot_pnl:+7.2f} ($/100=${p100:+6.1f}) | Folds+={pos_f}/{len(fold_slices)} | MaxF_DD=${max_dd:5.2f}")

y48 = label_tb(train_df, 48)
y24 = label_tb(train_df, 24)
br96, sr96 = first_passage_labels(train_df, 96)

# Fold index boundaries on train_df
fsz = N_TR // N_SPLITS
folds = []
for f in range(N_SPLITS):
    v0 = f * fsz
    v1 = (f + 1) * fsz if f < N_SPLITS - 1 else N_TR
    tr_parts = []
    if v0 - BUFFER > 0: tr_parts.append(np.arange(0, v0 - BUFFER))
    if v1 + BUFFER < N_TR: tr_parts.append(np.arange(v1 + BUFFER, N_TR))
    folds.append((np.concatenate(tr_parts), v0, v1))
fold_slices = [(v0, v1) for _, v0, v1 in folds]

# Model hyperparameters (strongly regularized to kill noise memorization)
P_LGBM_SFT = dict(objective="multiclass", num_class=3, n_estimators=360, learning_rate=0.018,
                  max_depth=4, num_leaves=12, min_child_samples=120, subsample=0.75, subsample_freq=1,
                  colsample_bytree=0.55, reg_alpha=2.0, reg_lambda=10.0, min_split_gain=0.02, n_jobs=-1, verbose=-1)
P_XGB_3C   = dict(objective="multi:softprob", num_class=3, n_estimators=320, learning_rate=0.020,
                  max_depth=3, min_child_weight=80, subsample=0.75, colsample_bytree=0.55,
                  reg_alpha=2.0, reg_lambda=10.0, tree_method="hist", n_jobs=-1, eval_metric="mlogloss")
P_LGBM_BIN = dict(objective="binary", n_estimators=320, learning_rate=0.016,
                  max_depth=3, num_leaves=7, min_child_samples=120, subsample=0.75, subsample_freq=1,
                  colsample_bytree=0.55, reg_alpha=2.5, reg_lambda=12.0, min_split_gain=0.02, n_jobs=-1, verbose=-1)
P_XGB_BIN  = dict(objective="binary:logistic", n_estimators=300, learning_rate=0.016,
                  max_depth=3, min_child_weight=80, subsample=0.75, colsample_bytree=0.55,
                  reg_alpha=2.5, reg_lambda=12.0, tree_method="hist", n_jobs=-1, eval_metric="logloss")

SEEDS3 = (11, 42, 77)
SEEDS5 = (11, 22, 33, 42, 77)

def run_3c_cv(feats, y, seeds=SEEDS3, use_xgb=False, weight_arr=None):
    X = train_df[feats].values
    pb = np.zeros(N_TR); ps = np.zeros(N_TR); ph = np.zeros(N_TR)
    gains = np.zeros(len(feats))
    for tr_idx, v0, v1 in folds:
        p_fold = np.zeros((v1 - v0, 3))
        sw = weight_arr[tr_idx] if weight_arr is not None else None
        denom = 0
        for sd in seeds:
            m = LGBMClassifier(**{**P_LGBM_SFT, "random_state": sd}).fit(X[tr_idx], y[tr_idx], sample_weight=sw)
            p_fold += m.predict_proba(X[v0:v1])
            gains += m.booster_.feature_importance(importance_type="gain")
            denom += 1
            if use_xgb:
                xm = XGBClassifier(**{**P_XGB_3C, "random_state": sd}).fit(X[tr_idx], y[tr_idx], sample_weight=sw)
                p_fold += xm.predict_proba(X[v0:v1])
                denom += 1
        p_fold /= denom
        ph[v0:v1] = p_fold[:, 0]; pb[v0:v1] = p_fold[:, 1]; ps[v0:v1] = p_fold[:, 2]
    gains /= (len(folds) * len(seeds))
    return pb, ps, ph, gains

# ---------------------------------------------------------------------------
# EXP 0 vs EXP 1 vs EXP 2 vs EXP 3: Direct Feature Cleanup & Ensembles
# ---------------------------------------------------------------------------
print("\n[A] 3-CLASS H48 PURGED 5-FOLD CV: BASELINE 65F vs AFML_V2 vs LGBM+XGB vs NODAY")
pb0, ps0, ph0, _ = run_3c_cv(FEATS_65, y48, seeds=SEEDS5, use_xgb=False)
eval_folds_summary("B0_65F_LGBM5", pb0, ps0, ph0, fold_slices, [0.515, 0.535, 0.545, 0.555, 0.565])

pb1, ps1, ph1, g_v2 = run_3c_cv(FEATS_V2, y48, seeds=SEEDS5, use_xgb=False)
eval_folds_summary("E1_AFML_V2_LGBM5", pb1, ps1, ph1, fold_slices, [0.515, 0.535, 0.545, 0.555, 0.565])

pb1n, ps1n, ph1n, _ = run_3c_cv(FEATS_V2_NODAY, y48, seeds=SEEDS5, use_xgb=False)
eval_folds_summary("E1b_AFML_V2_NoDay_LGBM5", pb1n, ps1n, ph1n, fold_slices, [0.515, 0.535, 0.545, 0.555, 0.565])

pb2, ps2, ph2, _ = run_3c_cv(FEATS_V2, y48, seeds=SEEDS3, use_xgb=True)
eval_folds_summary("E2_AFML_V2_LGBM+XGB", pb2, ps2, ph2, fold_slices, [0.515, 0.535, 0.545, 0.555, 0.565])

pb2n, ps2n, ph2n, _ = run_3c_cv(FEATS_V2_NODAY, y48, seeds=SEEDS3, use_xgb=True)
eval_folds_summary("E2b_AFML_NoDay_LGBM+XGB", pb2n, ps2n, ph2n, fold_slices, [0.515, 0.535, 0.545, 0.555, 0.565])

# Calm weighting on AFML_V2_NODAY
ap = train_df["ATR_Pct"].values
med_ap = pd.Series(ap).rolling(200, min_periods=20).median().fillna(np.median(ap)).values
calm_w = np.clip(1.0 / np.maximum(ap / (med_ap + 1e-9), 0.8), 0.5, 1.2)
pb2w, ps2w, ph2w, _ = run_3c_cv(FEATS_V2_NODAY, y48, seeds=SEEDS3, use_xgb=True, weight_arr=calm_w)
eval_folds_summary("E2c_AFML_NoDay_CalmW_LGBM+XGB", pb2w, ps2w, ph2w, fold_slices, [0.515, 0.535, 0.545, 0.555, 0.565])

# Print Top-15 and Bottom-10 Gain features of AFML_V2
top_df = pd.DataFrame({"feat": FEATS_V2, "gain": g_v2}).sort_values("gain", ascending=False)
print("\n[AFML_V2 Feature Gain Check - Top 12 & Bottom 8]")
for _, r in top_df.head(12).iterrows():
    print(f"    TOP  {r['feat']:28s} gain={r['gain']:7.1f}")
for _, r in top_df.tail(8).iterrows():
    print(f"    LOW  {r['feat']:28s} gain={r['gain']:7.1f}")

# ---------------------------------------------------------------------------
# EXP 4: Direct Asymmetric First-Passage OVR (P(TP before SL | BUY/SELL), LGBM+XGB)
# ---------------------------------------------------------------------------
print("\n[B] DIRECT FIRST-PASSAGE (96b) OVR BINARY (LGBM + XGB) ON AFML_V2")
def run_ovr_fp(feats, use_xgb=True):
    X = train_df[feats].values
    pb = np.zeros(N_TR); ps = np.zeros(N_TR)
    vb = (br96 != 0); vs = (sr96 != 0)
    yb = (br96 == 1).astype(int); ys = (sr96 == 1).astype(int)
    for tr_idx, v0, v1 in folds:
        tr_b = tr_idx[vb[tr_idx]]; tr_s = tr_idx[vs[tr_idx]]
        p_b_f = np.zeros(v1 - v0); p_s_f = np.zeros(v1 - v0); denom = 0
        for sd in SEEDS3:
            mb = LGBMClassifier(**{**P_LGBM_BIN, "random_state": sd}).fit(X[tr_b], yb[tr_b])
            ms = LGBMClassifier(**{**P_LGBM_BIN, "random_state": sd}).fit(X[tr_s], ys[tr_s])
            p_b_f += mb.predict_proba(X[v0:v1])[:, 1]
            p_s_f += ms.predict_proba(X[v0:v1])[:, 1]
            denom += 1
            if use_xgb:
                xb = XGBClassifier(**{**P_XGB_BIN, "random_state": sd}).fit(X[tr_b], yb[tr_b])
                xs = XGBClassifier(**{**P_XGB_BIN, "random_state": sd}).fit(X[tr_s], ys[tr_s])
                p_b_f += xb.predict_proba(X[v0:v1])[:, 1]
                p_s_f += xs.predict_proba(X[v0:v1])[:, 1]
                denom += 1
        pb[v0:v1] = p_b_f / denom; ps[v0:v1] = p_s_f / denom
    return pb, ps

pb_ovr, ps_ovr = run_ovr_fp(FEATS_V2_NODAY, use_xgb=True)
eval_folds_summary("E3_OVR_FP96_NoDay_LGBM+XGB", pb_ovr, ps_ovr, None, fold_slices, [0.510, 0.530, 0.545, 0.555, 0.570])

# Test Causal Microstructure Chop / Regime Gate on Direct Ensembles
er12 = train_df["Kaufman_ER_12"].values
vr = train_df["VarRatio_4_16"].values
mask_trend = (er12 >= 0.15) & (vr >= 0.80)
print(f"\n[C] CAUSAL CHOP-FILTER CHECK (ER12>=0.15 & VR>=0.80 keeps {mask_trend.mean()*100:.1f}% bars)")
eval_folds_summary("E2b_NoDay+ChopFilter", pb2n, ps2n, ph2n, fold_slices, [0.525, 0.535, 0.545, 0.555], chop_mask=mask_trend)

# ---------------------------------------------------------------------------
# EXP 5: GENUINE LOPEZ DE PRADO TWO-STAGE META-LABELING (OUT-OF-FOLD INSIDE TRAIN FOLDS!)
# Stage-1: Side direction from Purged inner OOF 3C H48/FP model
# Stage-2: Binary P(TP before SL | Stage-1 side & Trade-Aligned Context)
# ---------------------------------------------------------------------------
print("\n[D] GENUINE TWO-STAGE META-LABELING (AFML CH.3 - STRICT INNER-OOF STAGE-1)")
def build_meta_features(df_s, X_base, s1_pb, s1_ps, side_sign):
    # side_sign in {-1.0, 0.0, +1.0}
    margin = np.abs(s1_pb - s1_ps)
    conf_dir = np.maximum(s1_pb, s1_ps)
    p_sum = np.maximum(s1_pb + s1_ps, 1e-6)
    dom_ratio = conf_dir / p_sum

    # Directional trade-aligned confirmation features (causal context * proposed direction)
    al_h1    = side_sign * df_s["H1_Trend_Strength"].values
    al_h4    = side_sign * df_s["H4_Dist_EMA50"].values
    al_ema21 = side_sign * df_s["EMA_21_Dist_ATR"].values
    al_ffd   = side_sign * df_s["FFD_Slope_5"].values
    al_vwap  = side_sign * df_s["VWAP_Session_Z"].values
    al_dxy   = side_sign * df_s["DXY_Beta_Res_4"].values
    al_flow  = side_sign * df_s["Candle_Signed_Skew_8"].values

    meta_block = np.column_stack([
        side_sign, conf_dir, margin, dom_ratio,
        al_h1, al_h4, al_ema21, al_ffd, al_vwap, al_dxy, al_flow,
    ])
    return np.hstack([X_base, meta_block])

def run_metalabel_cv(feats, s1_gate=0.40, use_logreg=True):
    X = train_df[feats].values
    pb_meta = np.zeros(N_TR); ps_meta = np.zeros(N_TR)
    pb_s1_out = np.zeros(N_TR); ps_s1_out = np.zeros(N_TR)
    s2_aucs = []
    for f_idx, (tr_idx, v0, v1) in enumerate(folds):
        # Step 1: Strictly inside tr_idx, run 4-split inner Purged OOF for Stage-1 so Stage-2 trains ONLY on honest OOF Stage-1 proposals!
        n_sub = len(tr_idx)
        sub_sz = n_sub // 4
        oof_pb = np.zeros(n_sub); oof_ps = np.zeros(n_sub); oof_ph = np.zeros(n_sub)
        for sf in range(4):
            sv0 = sf * sub_sz; sv1 = (sf + 1) * sub_sz if sf < 3 else n_sub
            # Purged inner gap measured on original index distance > BUFFER
            val_orig = tr_idx[sv0:sv1]
            vmin, vmax = val_orig[0], val_orig[-1]
            in_tr_mask = (tr_idx < vmin - BUFFER) | (tr_idx > vmax + BUFFER)
            in_tr = tr_idx[in_tr_mask]
            m1 = LGBMClassifier(**{**P_LGBM_SFT, "n_estimators": 260, "random_state": 42 + sf}).fit(X[in_tr], y48[in_tr])
            pr = m1.predict_proba(X[val_orig])
            oof_ph[sv0:sv1] = pr[:, 0]; oof_pb[sv0:sv1] = pr[:, 1]; oof_ps[sv0:sv1] = pr[:, 2]

        # Full Stage-1 trained on ALL tr_idx to predict outer fold [v0:v1]
        val_p_s1 = np.zeros((v1 - v0, 3))
        for sd in (11, 42, 77):
            m1_full = LGBMClassifier(**{**P_LGBM_SFT, "random_state": sd}).fit(X[tr_idx], y48[tr_idx])
            val_p_s1 += m1_full.predict_proba(X[v0:v1]) / 3.0
        v_pb = val_p_s1[:, 1]; v_ps = val_p_s1[:, 2]
        pb_s1_out[v0:v1] = v_pb; ps_s1_out[v0:v1] = v_ps

        # Step 2: Determine Stage-1 side & exact Pure-TP/SL First-Passage target for tr_idx & [v0:v1]
        # Candidate active signals on tr_idx:
        tr_side = np.where((oof_pb > oof_ps) & (oof_pb >= s1_gate), 1.0,
                  np.where((oof_ps > oof_pb) & (oof_ps >= s1_gate), -1.0, 0.0))
        # Exact Meta-Label: did proposed direction hit TP before SL?
        tr_meta_y = np.where(tr_side == 1.0, (br96[tr_idx] == 1).astype(int), (sr96[tr_idx] == 1).astype(int))
        tr_valid = (tr_side != 0.0) & np.where(tr_side == 1.0, br96[tr_idx] != 0, sr96[tr_idx] != 0)

        X_tr_meta = build_meta_features(train_df.iloc[tr_idx], X[tr_idx], oof_pb, oof_ps, tr_side)
        X_m = X_tr_meta[tr_valid]; y_m = tr_meta_y[tr_valid]

        v_side = np.where((v_pb > v_ps) & (v_pb >= s1_gate), 1.0,
                 np.where((v_ps > v_pb) & (v_ps >= s1_gate), -1.0, 0.0))
        X_va_meta = build_meta_features(train_df.iloc[v0:v1], X[v0:v1], v_pb, v_ps, v_side)

        # Stage-2 Ensemble: LGBM Bin + XGB Bin + L2 LogisticRegression
        p2_va = np.zeros(v1 - v0); den2 = 0
        for sd in (11, 42, 77):
            m2l = LGBMClassifier(**{**P_LGBM_BIN, "random_state": sd}).fit(X_m, y_m)
            m2x = XGBClassifier(**{**P_XGB_BIN, "random_state": sd}).fit(X_m, y_m)
            p2_va += m2l.predict_proba(X_va_meta)[:, 1] + m2x.predict_proba(X_va_meta)[:, 1]
            den2 += 2
        if use_logreg:
            sc = StandardScaler()
            lr = LogisticRegression(C=0.05, max_iter=500).fit(sc.fit_transform(X_m), y_m)
            p2_va += lr.predict_proba(sc.transform(X_va_meta))[:, 1]
            den2 += 1
        p2_va /= den2

        # Compute outer-fold Meta AUC among Stage-1 active bars
        v_meta_y = np.where(v_side == 1.0, (br96[v0:v1] == 1).astype(int), (sr96[v0:v1] == 1).astype(int))
        v_valid = (v_side != 0.0) & np.where(v_side == 1.0, br96[v0:v1] != 0, sr96[v0:v1] != 0)
        if v_valid.sum() > 20 and len(np.unique(v_meta_y[v_valid])) == 2:
            s2_aucs.append(roc_auc_score(v_meta_y[v_valid], p2_va[v_valid]))

        pb_meta[v0:v1] = np.where(v_side == 1.0, p2_va, 0.0)
        ps_meta[v0:v1] = np.where(v_side == -1.0, p2_va, 0.0)

    print(f"  [Meta-Label S1_gate={s1_gate:.2f}] Stage-2 OOF ROC-AUC mean = {np.mean(s2_aucs)*100:.2f}% (folds={len(s2_aucs)})")
    return pb_meta, ps_meta

for gate in (0.36, 0.42, 0.46):
    pbm, psm = run_metalabel_cv(FEATS_V2_NODAY, s1_gate=gate, use_logreg=True)
    eval_folds_summary(f"E4_MetaLabel_NoDay_g{int(gate*100)}", pbm, psm, None, fold_slices, [0.48, 0.50, 0.52, 0.54, 0.56])

# Also test Stage-1 Direct OVR (first passage) + Stage-2 Meta-Label vs Blending E2b + MetaLabel
pbm42, psm42 = run_metalabel_cv(FEATS_V2, s1_gate=0.42, use_logreg=True)
eval_folds_summary("E5_MetaLabel_V2Day_g42", pbm42, psm42, None, fold_slices, [0.48, 0.50, 0.52, 0.54, 0.56])

print(f"\nCompleted R&D V2 Sweep in {time.time() - t0_all:.1f}s")

