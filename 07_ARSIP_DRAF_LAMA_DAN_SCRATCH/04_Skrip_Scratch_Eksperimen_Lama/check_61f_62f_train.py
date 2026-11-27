"""
Quick 35-second Train-ONLY Check:
Compare CLEAN_62F+4AFML vs CLEAN_61F (removing last collinear |r|=0.911 pair BB_Pos<->EMA_21_Dist_ATR)
with H48 Bag5, DualH(24+48), and 75LGBM+25XGB strictly on Train Purged 5-Fold CV.
ZERO OOS peeking.
"""
import os, sys, time, warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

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

df_c = rmp.extract_real_macro_features(df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy).copy()
df_c["Macro_Volatility_Regime"] = df_c["Macro_Volatility_Regime"].ffill().fillna(1.0)

c = df_c["close"].astype(float); o = df_c["open"].astype(float)
h = df_c["high"].astype(float);  l = df_c["low"].astype(float)
v = np.maximum(df_c["tick_volume"].astype(float), 1.0)
idx = df_c.index
atr_pct = np.maximum(df_c["ATR_Pct"].astype(float), 1e-6)
atr_val = np.maximum(atr_pct * c, 1e-6)

r1 = np.log(np.maximum(c / c.shift(1).fillna(c), 1e-6))
r4 = np.log(np.maximum(c / c.shift(4).fillna(c), 1e-6))
df_c["VarRatio_4_16"] = np.clip(
    r4.rolling(64, min_periods=16).var().fillna(4e-8) /
    (4.0 * np.maximum(r1.rolling(64, min_periods=16).var().fillna(1e-8), 1e-11)), 0.1, 4.0
)
log_hl = np.log(np.maximum(h / np.maximum(l, 1e-6), 1.0 + 1e-9))
log_co = np.log(np.maximum(c / np.maximum(o, 1e-6), 1e-6))
gk_bar = np.maximum(0.5 * (log_hl ** 2) - (2.0 * np.log(2.0) - 1.0) * (log_co ** 2), 1e-12)
gk_16 = np.sqrt(gk_bar.rolling(16, min_periods=4).mean().fillna(gk_bar))
gk_96 = np.sqrt(gk_bar.rolling(96, min_periods=16).mean().fillna(gk_16))
df_c["GK_Vol_Ratio"] = np.clip(gk_16 / (gk_96 + 1e-9), 0.1, 6.0)
df_c["MTF_Trend_Align"] = np.clip(df_c["H1_Trend_Strength"] * df_c["Trend_H4_Bull"], -6.0, 6.0)
tp = (h + l + c) / 3.0
vwap = pd.Series(tp * v, index=idx).groupby(idx.date).cumsum() / np.maximum(pd.Series(v, index=idx).groupby(idx.date).cumsum(), 1e-6)
df_c["VWAP_Session_Z"] = np.clip((c - vwap) / atr_val, -8.0, 8.0)

FEATS_65 = list(rmp.FEATS_SKRIPSI_65)
JUNK_7 = {"Session_Asia", "ATR_14", "Macro_Post_Event_Decay", "Struct_Trend_Score", "H1_EMA50_Slope", "BB_Bandwidth", "Overextension_EMA9"}
FEATS_CLEAN62 = [col for col in FEATS_65 if col not in JUNK_7] + ["VarRatio_4_16", "GK_Vol_Ratio", "MTF_Trend_Align", "VWAP_Session_Z"]
FEATS_CLEAN61 = [col for col in FEATS_CLEAN62 if col != "BB_Pos"]

for col in FEATS_CLEAN62:
    df_c[col] = df_c[col].replace([np.inf, -np.inf], np.nan).fillna(0.0)

train_df = df_c.iloc[: len(df_c) - TEST_LEN - BUFFER].copy()
N_TR = len(train_df)

for nm, fl in [("CLEAN_62F", FEATS_CLEAN62), ("CLEAN_61F", FEATS_CLEAN61)]:
    corr = train_df[fl].corr().abs()
    hi = [(corr.iloc[i, j], fl[i], fl[j]) for i in range(len(fl)) for j in range(i + 1, len(fl)) if corr.iloc[i, j] >= 0.90]
    nb = sum(1 for col in fl if train_df[col].nunique() <= 2)
    nz = sum(1 for col in fl if (train_df[col] == 0).mean() > 0.50)
    print(f"{nm} ({len(fl)}f) | NaN=0 | Binary={nb} | >50%Zero={nz} | |r|>=0.90={len(hi)} {[(a,b,round(val,3)) for val,a,b in hi]}")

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

def sim_pure(p_buy, p_sell, p_hold, df_eval, th=0.545):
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
            if pb >= th and pb > ps and pb > pn: in_pos = True; pt = 1; ep = c[i]
            elif ps >= th and ps > pb and ps > pn: in_pos = True; pt = 2; ep = c[i]
        eqs.append(eq)
    nt = len(trades)
    if nt == 0: return dict(trades=0, win=0, pnl=0.0, dd=0.0)
    w = sum(1 for t in trades if t[1] == 1)
    arr = np.array(eqs)
    return dict(trades=nt, win=w, pnl=sum(t[0] for t in trades), dd=float(np.max(np.maximum.accumulate(arr) - arr)))

y24 = label_tb(train_df, 24); y48 = label_tb(train_df, 48)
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

def cv_3c(feats, y, mix_xgb=0.0):
    X = train_df[feats].values
    pb = np.zeros(N_TR); ps = np.zeros(N_TR); ph = np.zeros(N_TR)
    for tr_idx, v0, v1 in folds:
        pl = np.zeros((v1 - v0, 3))
        for sd in SEEDS5:
            pl += LGBMClassifier(**{**P_SFT, "random_state": sd}).fit(X[tr_idx], y[tr_idx]).predict_proba(X[v0:v1]) / 5.0
        if mix_xgb > 0.0:
            px = np.zeros((v1 - v0, 3))
            for sd in SEEDS3:
                px += XGBClassifier(**{**P_XGB, "random_state": sd}).fit(X[tr_idx], y[tr_idx]).predict_proba(X[v0:v1]) / 3.0
            pt = (1.0 - mix_xgb) * pl + mix_xgb * px
        else:
            pt = pl
        ph[v0:v1] = pt[:, 0]; pb[v0:v1] = pt[:, 1]; ps[v0:v1] = pt[:, 2]
    return pb, ps, ph

def report(tag, pb, ps, ph, ths):
    for th in ths:
        tr = w = pf_pos = 0; pnl = max_dd = 0.0; fpnls = []
        for v0, v1 in fold_slices:
            r = sim_pure(pb[v0:v1], ps[v0:v1], ph[v0:v1], train_df.iloc[v0:v1], th=th)
            tr += r["trades"]; w += r["win"]; pnl += r["pnl"]; max_dd = max(max_dd, r["dd"])
            if r["pnl"] > 0: pf_pos += 1
            fpnls.append(round(r["pnl"], 1))
        gw = w * (TP - FRICTION); gl = (tr - w) * (SL + FRICTION)
        wr = w / tr * 100.0 if tr else 0.0
        pf = gw / gl if gl > 0 else 0.0
        p100 = pnl / tr * 100.0 if tr else 0.0
        print(f"  {tag:30s} | th={th:.3f} | Tr={tr:4d} (WR={wr:5.1f}%) | PF={pf:4.2f} | Net=${pnl:+7.2f} ($/100=${p100:+6.1f}) | F+={pf_pos}/5 {fpnls} | DD=${max_dd:5.2f}")

for nm, fl in [("CLEAN_62F", FEATS_CLEAN62), ("CLEAN_61F", FEATS_CLEAN61)]:
    pb48, ps48, ph48 = cv_3c(fl, y48, mix_xgb=0.0)
    report(f"{nm}_H48_Bag5", pb48, ps48, ph48, [0.535, 0.545, 0.555])
    pb24, ps24, ph24 = cv_3c(fl, y24, mix_xgb=0.0)
    report(f"{nm}_DualH_Bag5", 0.5*(pb24+pb48), 0.5*(ps24+ps48), 0.5*(ph24+ph48), [0.525, 0.535, 0.545, 0.555])
    pb48x, ps48x, ph48x = cv_3c(fl, y48, mix_xgb=0.25)
    report(f"{nm}_H48_LX25", pb48x, ps48x, ph48x, [0.535, 0.545, 0.555])

print(f"\nCompleted in {time.time() - t0:.1f}s")

