"""
Follow-up Hypothesis Lab (Exp B-Fine + Exp C1 Diagnosis + Exp C2 Candle Sequences, Algos & Solving Uncertain Zone)
Fixes missing Kaufman_ER_12 column and skips already-completed Exp A & coarse Exp B.
100% Causal Closed H1/H4 | Strict Train Purged 5-Fold CV (Embargo=96, 19,936 bars).
ZERO production files touched.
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
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
import real_macro_pipeline as rmp

TEST_LEN = 5000; BUFFER = 96; N_SPLITS = 5; FRICTION = 0.35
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
df_c["GK_Vol_Ratio"] = np.clip(
    np.sqrt(gk_bar.rolling(16, min_periods=4).mean().fillna(gk_bar)) /
    (np.sqrt(gk_bar.rolling(96, min_periods=16).mean().fillna(gk_bar)) + 1e-9), 0.1, 6.0
)
df_c["MTF_Trend_Align"] = np.clip(df_c["H1_Trend_Strength"] * df_c["Trend_H4_Bull"], -6.0, 6.0)
tp_p = (h + l + c) / 3.0
vwap = pd.Series(tp_p * v, index=idx).groupby(idx.date).cumsum() / np.maximum(pd.Series(v, index=idx).groupby(idx.date).cumsum(), 1e-6)
df_c["VWAP_Session_Z"] = np.clip((c - vwap) / atr_val, -8.0, 8.0)

abs_chg1 = c.diff().abs().fillna(0.0)
df_c["Kaufman_ER_12"] = np.clip((c - c.shift(12).fillna(c)).abs() / (abs_chg1.rolling(12, min_periods=2).sum() + 1e-9), 0.0, 1.0)

# Multi-Bar Candle Pattern Sequence Features (strictly causal)
signed_body = (c - o) / atr_val
rng_atr     = (h - l) / atr_val
up_wick     = (h - np.maximum(c, o)) / np.maximum(h - l, 1e-6)
dn_wick     = (np.minimum(c, o) - l) / np.maximum(h - l, 1e-6)
df_c["Seq_Body_t0"]   = np.clip(signed_body, -5.0, 5.0)
df_c["Seq_Body_t1"]   = np.clip(signed_body.shift(1).fillna(0.0), -5.0, 5.0)
df_c["Seq_Body_t2"]   = np.clip(signed_body.shift(2).fillna(0.0), -5.0, 5.0)
df_c["Seq_Rng_t1"]    = np.clip(rng_atr.shift(1).fillna(1.0), 0.0, 6.0)
df_c["Seq_UpWick_t1"] = up_wick.shift(1).fillna(0.0)
df_c["Seq_DnWick_t1"] = dn_wick.shift(1).fillna(0.0)
df_c["Pat_Bull_Engulf"] = np.clip(signed_body - np.minimum(signed_body.shift(1).fillna(0.0), 0.0), -5.0, 8.0)
df_c["Pat_Bear_Engulf"] = np.clip((-signed_body) - (-np.maximum(signed_body.shift(1).fillna(0.0), 0.0)), -5.0, 8.0)
prev_rng = np.maximum((h - l).shift(1).fillna(h - l), 1e-6)
df_c["Pat_Inside_Ratio"] = np.clip((h - l) / prev_rng, 0.05, 5.0)
df_c["Pat_3Bar_HH_LL"]   = np.clip(((h - h.shift(1).fillna(h)) + (l - l.shift(1).fillna(l))) / atr_val, -5.0, 5.0)
df_c["Pat_CLV_3Mean"]    = (((c - l) - (h - c)) / np.maximum(h - l, 1e-6)).rolling(3, min_periods=1).mean().fillna(0.0)
df_c["Pat_Vol_Delta_t1"] = np.clip((df_c["Volume_Ratio"] - df_c["Volume_Ratio"].shift(1).fillna(1.0)), -4.0, 4.0)

JUNK_7 = {"Session_Asia", "ATR_14", "Macro_Post_Event_Decay", "Struct_Trend_Score", "H1_EMA50_Slope", "BB_Bandwidth", "Overextension_EMA9"}
FEATS_CLEAN62 = [col for col in rmp.FEATS_SKRIPSI_65 if col not in JUNK_7] + ["VarRatio_4_16", "GK_Vol_Ratio", "MTF_Trend_Align", "VWAP_Session_Z"]
FEATS_CLEAN61 = [col for col in FEATS_CLEAN62 if col != "BB_Pos"]
PATTERN_COLS  = [
    "Seq_Body_t0", "Seq_Body_t1", "Seq_Body_t2", "Seq_Rng_t1", "Seq_UpWick_t1", "Seq_DnWick_t1",
    "Pat_Bull_Engulf", "Pat_Bear_Engulf", "Pat_Inside_Ratio", "Pat_3Bar_HH_LL", "Pat_CLV_3Mean", "Pat_Vol_Delta_t1"
]
FEATS_PAT73 = FEATS_CLEAN61 + PATTERN_COLS

for col in set(FEATS_PAT73) | set(FEATS_CLEAN62) | {"Kaufman_ER_12"}:
    df_c[col] = df_c[col].replace([np.inf, -np.inf], np.nan).fillna(0.0)

train_df = df_c.iloc[: len(df_c) - TEST_LEN - BUFFER].copy()
N_TR = len(train_df)

fsz = N_TR // N_SPLITS
folds = []
for f in range(N_SPLITS):
    v0 = f * fsz; v1 = (f + 1) * fsz if f < N_SPLITS - 1 else N_TR
    tr_parts = []
    if v0 - BUFFER > 0: tr_parts.append(np.arange(0, v0 - BUFFER))
    if v1 + BUFFER < N_TR: tr_parts.append(np.arange(v1 + BUFFER, N_TR))
    folds.append((np.concatenate(tr_parts), v0, v1))
fold_slices = [(v0, v1) for _, v0, v1 in folds]

def label_tb(df_sub, tp_val=8.50, sl_val=6.50, horizon=48):
    c = df_sub["close"].values; h = df_sub["high"].values; l = df_sub["low"].values
    n = len(c); y = np.zeros(n, dtype=np.int8)
    for i in range(n - horizon):
        c0 = c[i]; bh = bb = sh = sb = 0
        for s in range(1, horizon + 1):
            if l[i + s] <= c0 - sl_val: bh = -1; bb = s; break
            if h[i + s] >= c0 + tp_val: bh = 1;  bb = s; break
        for s in range(1, horizon + 1):
            if h[i + s] >= c0 + sl_val: sh = -1; sb = s; break
            if l[i + s] <= c0 - tp_val: sh = 1;  sb = s; break
        if bh == 1 and sh != 1: y[i] = 1
        elif sh == 1 and bh != 1: y[i] = 2
        elif bh == 1 and sh == 1: y[i] = 1 if bb < sb else (2 if sb < bb else 0)
    return y

def sim_pure(p_buy, p_sell, p_hold, df_eval, th=0.545, tp_val=8.50, sl_val=6.50, collect=False):
    c = df_eval["close"].values; h = df_eval["high"].values; l = df_eval["low"].values
    n = len(c); in_pos = False; pt = 0; ep = 0.0; ei = 0
    trades = []; eq = 500.0; eqs = [eq]
    for i in range(n):
        if in_pos:
            if pt == 1:
                if l[i] <= ep - sl_val: pnl = -sl_val - FRICTION; eq += pnl; trades.append((ei, i, 1, ep, pnl, -1)); in_pos = False
                elif h[i] >= ep + tp_val: pnl = tp_val - FRICTION; eq += pnl; trades.append((ei, i, 1, ep, pnl, 1)); in_pos = False
            else:
                if h[i] >= ep + sl_val: pnl = -sl_val - FRICTION; eq += pnl; trades.append((ei, i, 2, ep, pnl, -1)); in_pos = False
                elif l[i] <= ep - tp_val: pnl = tp_val - FRICTION; eq += pnl; trades.append((ei, i, 2, ep, pnl, 1)); in_pos = False
        if not in_pos and i < n - 1:
            pb = float(p_buy[i]); ps = float(p_sell[i]); pn = float(p_hold[i]) if p_hold is not None else 0.0
            if pb >= th and pb > ps and pb > pn: in_pos = True; pt = 1; ep = c[i]; ei = i
            elif ps >= th and ps > pb and ps > pn: in_pos = True; pt = 2; ep = c[i]; ei = i
        eqs.append(eq)
    nt = len(trades)
    if nt == 0: return dict(trades=0, win=0, loss=0, wr=0.0, pf=0.0, pnl=0.0, dd=0.0, details=[])
    w = sum(1 for t in trades if t[5] == 1)
    gw = sum(t[4] for t in trades if t[4] > 0); gl = abs(sum(t[4] for t in trades if t[4] <= 0))
    arr = np.array(eqs)
    return dict(trades=nt, win=w, loss=nt - w, wr=w / nt * 100.0, pf=(gw / gl if gl > 0 else 99.0),
                pnl=sum(t[4] for t in trades), dd=float(np.max(np.maximum.accumulate(arr) - arr)),
                details=(trades if collect else []))

P_SFT = dict(objective="multiclass", num_class=3, n_estimators=360, learning_rate=0.018,
             max_depth=4, num_leaves=12, min_child_samples=120, subsample=0.75, subsample_freq=1,
             colsample_bytree=0.55, reg_alpha=2.0, reg_lambda=10.0, min_split_gain=0.02, n_jobs=-1, verbose=-1)
SEEDS5 = (11, 22, 33, 42, 77); SEEDS3 = (11, 42, 77)

def cv_preds(feats, tp_val=8.50, sl_val=6.50, hor=48, seeds=SEEDS5):
    X = train_df[feats].values
    y = label_tb(train_df, tp_val, sl_val, hor)
    pb = np.zeros(N_TR); ps = np.zeros(N_TR); ph = np.zeros(N_TR)
    for tr_idx, v0, v1 in folds:
        pr = sum(LGBMClassifier(**{**P_SFT, "random_state": sd}).fit(X[tr_idx], y[tr_idx]).predict_proba(X[v0:v1]) for sd in seeds) / len(seeds)
        ph[v0:v1] = pr[:, 0]; pb[v0:v1] = pr[:, 1]; ps[v0:v1] = pr[:, 2]
    return pb, ps, ph, y

# ===========================================================================
# EXP B-FINE: FINE TP / SL NEIGHBORHOOD AROUND SWEET SPOT ($7.5..$9.5 / $5.5..$6.5)
# ===========================================================================
print("=" * 116)
print("[EXP B-FINE] NEIGHBORHOOD TP / SL / HORIZON AROUND $8.50/$6.50 ON AFML_61F TRAIN CV")
print("=" * 116)
for cname, tpv, slv, hor in [
    ("TP7.5_SL6.5_H40", 7.50, 6.50, 40),
    ("TP8.5_SL5.5_H48", 8.50, 5.50, 48),
    ("TP8.5_SL6.5_H48", 8.50, 6.50, 48),
    ("TP9.5_SL6.5_H56", 9.50, 6.50, 56),
    ("TP9.5_SL5.5_H56", 9.50, 5.50, 56),
]:
    pbb, psb, phb, _ = cv_preds(FEATS_CLEAN61, tpv, slv, hor, SEEDS3)
    for th_b in (0.495, 0.525, 0.545, 0.560):
        tr = w = posf = 0; pnl = 0.0
        for v0, v1 in fold_slices:
            rb = sim_pure(pbb[v0:v1], psb[v0:v1], phb[v0:v1], train_df.iloc[v0:v1], th=th_b, tp_val=tpv, sl_val=slv)
            tr += rb["trades"]; w += rb["win"]; pnl += rb["pnl"]
            if rb["pnl"] > 0: posf += 1
        if tr < 20: continue
        wr = w / tr * 100.0; p100 = pnl / tr * 100.0
        tr_5k = tr * (5000.0 / N_TR); pnl_5k = pnl * (5000.0 / N_TR)
        days_100 = (100.0 / max(tr_5k, 1e-6)) * 52.0
        print(f"  {cname:18s} th={th_b:.3f} | Tr={tr:4d} (~{tr_5k:5.0f}/2.5mo, 100tr/{days_100:5.1f}d) | WR={wr:5.1f}% | $/100=${p100:+6.1f} | 5K_Eq=${pnl_5k:+6.1f} | F+={posf}/5")

# ===========================================================================
# EXP C1: DIAGNOSTIC REGIME & CONFIDENCE SEGMENTATION (AFML_61F TRAIN CV)
# ===========================================================================
print("\n" + "=" * 116)
print("[EXP C1] REGIME & CONFIDENCE SEGMENTATION ON AFML_61F TRAIN CV (th=0.515, TP=8.50, SL=6.50)")
print("=" * 116)
pb_61, ps_61, ph_61, y48 = cv_preds(FEATS_CLEAN61, 8.50, 6.50, 48, SEEDS5)
r_diag = sim_pure(pb_61, ps_61, ph_61, train_df, th=0.515, tp_val=8.50, sl_val=6.50, collect=True)
diag_rows = []
for ei, xi, pt, ep, pnl, outc in r_diag["details"]:
    row = train_df.iloc[ei]
    conf = float(pb_61[ei] if pt == 1 else ps_61[ei])
    side_s = 1.0 if pt == 1 else -1.0
    hr = row.name.hour
    sess = "Asia(0-7)" if hr < 7 else ("London(7-13)" if hr < 13 else ("NY(13-20)" if hr < 20 else "Late(20-24)"))
    diag_rows.append(dict(
        win=(1 if outc == 1 else 0), pnl=pnl, side=("BUY" if pt == 1 else "SELL"),
        conf=conf, atr_rank=row["ATR_Pct"], adx=row["ADX_14"], vr=row["VarRatio_4_16"],
        er12=row["Kaufman_ER_12"], vwap_z=row["VWAP_Session_Z"], h4_aligned=(side_s * row["Trend_H4_Bull"] > 0),
        sess=sess
    ))
ddf = pd.DataFrame(diag_rows)
print(f"  Total Active Sample (th=0.515): {len(ddf)} trades | WR={ddf['win'].mean()*100:.1f}% | Net=${ddf['pnl'].sum():+.2f}")

def show_slice(title, groups):
    print(f"  -- {title} --")
    for gname, sub in groups:
        if len(sub) < 10: continue
        wr = sub["win"].mean() * 100.0; net = sub["pnl"].sum(); p100 = net / len(sub) * 100.0
        print(f"    {str(gname):24s} | n={len(sub):4d} ({len(sub)/len(ddf)*100:4.1f}%) | WR={wr:5.1f}% | Net=${net:+7.2f} ($/100=${p100:+6.1f})")

ddf["conf_bin"] = pd.cut(ddf["conf"], [0.514, 0.530, 0.545, 0.560, 1.0], labels=["0.515-0.530(Ragu)", "0.530-0.545(Sedang)", "0.545-0.560(Tinggi)", ">=0.560(Sniper)"])
ddf["atr_bin"]  = pd.qcut(ddf["atr_rank"], 3, labels=["Vol_Rendah(T1)", "Vol_Sedang(T2)", "Vol_Tinggi(T3)"])
ddf["vr_bin"]   = pd.cut(ddf["vr"], [0.0, 0.85, 1.15, 10.0], labels=["VR<0.85(Chop/MR)", "VR_0.85-1.15(Walk)", "VR>=1.15(Trend)"])
ddf["er_bin"]   = pd.cut(ddf["er12"], [0.0, 0.15, 0.30, 1.01], labels=["ER<0.15(Sideways)", "ER_0.15-0.30(Normal)", "ER>=0.30(Bersih)"])
ddf["adx_bin"]  = pd.cut(ddf["adx"], [0.0, 18.0, 28.0, 100.0], labels=["ADX<18(Sideways)", "ADX_18-28(Transisi)", "ADX>28(TrenKuat)"])

show_slice("By Confidence Bucket", ddf.groupby("conf_bin", observed=True))
show_slice("By Side (BUY vs SELL)", ddf.groupby("side"))
show_slice("By H4 Alignment", ddf.groupby("h4_aligned"))
show_slice("By Volatility Regime", ddf.groupby("atr_bin", observed=True))
show_slice("By Variance Ratio (Trend vs Chop)", ddf.groupby("vr_bin", observed=True))
show_slice("By Kaufman Efficiency Ratio", ddf.groupby("er_bin", observed=True))
show_slice("By ADX Regime", ddf.groupby("adx_bin", observed=True))
show_slice("By Trading Session (UTC)", ddf.groupby("sess"))

# ===========================================================================
# EXP C2: MULTI-BAR CANDLE SEQUENCES + ALGO DIVERSITY + REGIME SOLVING
# ===========================================================================
print("\n" + "=" * 116)
print("[EXP C2] MULTI-BAR CANDLE SEQUENCES (PAT73) + ALGO DIVERSITY + WEAK-ZONE SOLVING (TRAIN CV)")
print("=" * 116)

def report_cv(tag, pb, ps, ph, ths=(0.515, 0.535, 0.545, 0.555)):
    for th in ths:
        tr = w = posf = 0; pnl = dd = 0.0; fp = []
        for v0, v1 in fold_slices:
            r = sim_pure(pb[v0:v1], ps[v0:v1], ph[v0:v1] if ph is not None else None, train_df.iloc[v0:v1], th=th)
            tr += r["trades"]; w += r["win"]; pnl += r["pnl"]; dd = max(dd, r["dd"])
            if r["pnl"] > 0: posf += 1
            fp.append(round(r["pnl"], 1))
        if tr == 0: continue
        wr = w / tr * 100.0; p100 = pnl / tr * 100.0
        gw = w * (8.50 - FRICTION); gl = (tr - w) * (6.50 + FRICTION)
        pf = gw / gl if gl > 0 else 0.0
        print(f"  {tag:34s} th={th:.3f} | Tr={tr:4d} WR={wr:5.1f}% PF={pf:4.2f} Net=${pnl:+7.2f} ($/100=${p100:+6.1f}) F+={posf}/5 {fp} DD=${dd:5.2f}")

report_cv("C0_AFML61F_LGBM5 (Baseline)", pb_61, ps_61, ph_61, (0.525, 0.535, 0.545, 0.555))

pb_p73, ps_p73, ph_p73, _ = cv_preds(FEATS_PAT73, 8.50, 6.50, 48, SEEDS5)
report_cv("C2a_PAT73_LGBM5 (+12 CandleSeq)", pb_p73, ps_p73, ph_p73, (0.525, 0.535, 0.545, 0.555))

X61 = train_df[FEATS_CLEAN61].values
pb_et = np.zeros(N_TR); ps_et = np.zeros(N_TR); ph_et = np.zeros(N_TR)
pb_xg = np.zeros(N_TR); ps_xg = np.zeros(N_TR); ph_xg = np.zeros(N_TR)
pb_mlp = np.zeros(N_TR); ps_mlp = np.zeros(N_TR); ph_mlp = np.zeros(N_TR)

for tr_idx, v0, v1 in folds:
    et = ExtraTreesClassifier(n_estimators=260, max_depth=8, min_samples_leaf=80, max_features=0.45, random_state=42, n_jobs=-1)
    et.fit(X61[tr_idx], y48[tr_idx])
    pe = et.predict_proba(X61[v0:v1])
    ph_et[v0:v1] = pe[:, 0]; pb_et[v0:v1] = pe[:, 1]; ps_et[v0:v1] = pe[:, 2]

    px = sum(XGBClassifier(
        objective="multi:softprob", num_class=3, n_estimators=320, learning_rate=0.018,
        max_depth=3, min_child_weight=100, subsample=0.75, colsample_bytree=0.50,
        reg_alpha=2.5, reg_lambda=12.0, tree_method="hist", random_state=sd, n_jobs=-1, eval_metric="mlogloss"
    ).fit(X61[tr_idx], y48[tr_idx]).predict_proba(X61[v0:v1]) for sd in SEEDS3) / 3.0
    ph_xg[v0:v1] = px[:, 0]; pb_xg[v0:v1] = px[:, 1]; ps_xg[v0:v1] = px[:, 2]

    sc = StandardScaler()
    Xtr_s = sc.fit_transform(X61[tr_idx]); Xva_s = sc.transform(X61[v0:v1])
    mlp = MLPClassifier(hidden_layer_sizes=(64, 32), alpha=2.0, learning_rate_init=1e-3,
                        max_iter=60, early_stopping=True, n_iter_no_change=6, random_state=42)
    mlp.fit(Xtr_s, y48[tr_idx])
    pm = mlp.predict_proba(Xva_s)
    ph_mlp[v0:v1] = pm[:, 0]; pb_mlp[v0:v1] = pm[:, 1]; ps_mlp[v0:v1] = pm[:, 2]

report_cv("C2b_ExtraTrees_CLEAN61F", pb_et, ps_et, ph_et, (0.450, 0.480, 0.500, 0.520))
report_cv("C2c_XGBoost3_CLEAN61F",   pb_xg, ps_xg, ph_xg, (0.515, 0.535, 0.545))
report_cv("C2d_MLP_Neural_CLEAN61F", pb_mlp, ps_mlp, ph_mlp, (0.500, 0.535, 0.555))

pb_all = 0.45*pb_61 + 0.25*pb_xg + 0.15*pb_et + 0.15*pb_mlp
ps_all = 0.45*ps_61 + 0.25*ps_xg + 0.15*ps_et + 0.15*ps_mlp
ph_all = 0.45*ph_61 + 0.25*ph_xg + 0.15*ph_et + 0.15*ph_mlp
report_cv("C2e_SuperBlend_LGBM+XGB+ET+MLP", pb_all, ps_all, ph_all, (0.495, 0.515, 0.525, 0.535))

# 3. Specialist Model on Weak Zone + Regime Solving Tests (discovered in C1!)
# Train dedicated specialist ONLY on Choppy/Counter zones vs Trend zones to test if weak zones can be solved!
vr_tr = train_df["VarRatio_4_16"].values
h4_tr = train_df["Trend_H4_Bull"].values
adx_tr = train_df["ADX_14"].values
pb_spec = np.zeros(N_TR); ps_spec = np.zeros(N_TR); ph_spec = np.zeros(N_TR)
for tr_idx, v0, v1 in folds:
    # Regime specialist: separate models for Choppy (VR<0.90) vs Trending (VR>=0.90)
    tr_chop = tr_idx[vr_tr[tr_idx] < 0.90]
    tr_trnd = tr_idx[vr_tr[tr_idx] >= 0.90]
    mc = LGBMClassifier(**{**P_SFT, "random_state": 42}).fit(X61[tr_chop], y48[tr_chop])
    mt = LGBMClassifier(**{**P_SFT, "random_state": 42}).fit(X61[tr_trnd], y48[tr_trnd])
    is_v_chop = (vr_tr[v0:v1] < 0.90)[:, None]
    pr = np.where(is_v_chop, mc.predict_proba(X61[v0:v1]), mt.predict_proba(X61[v0:v1]))
    ph_spec[v0:v1] = pr[:, 0]; pb_spec[v0:v1] = pr[:, 1]; ps_spec[v0:v1] = pr[:, 2]
report_cv("C2f_RegimeSpecialist_ChopVsTrend", pb_spec, ps_spec, ph_spec, (0.525, 0.535, 0.545, 0.555))

# Conditional Stricter Gate in weak zone (identified from data):
for th_base in (0.525, 0.535, 0.545):
    pb_reg = np.where((vr_tr < 0.85) | (h4_tr < 0), pb_61 - 0.025, pb_61)
    ps_reg = np.where((vr_tr < 0.85) | (h4_tr > 0), ps_61 - 0.025, ps_61)
    report_cv(f"C2g_DataSolved_61F(base={th_base})", pb_reg, ps_reg, ph_61, (th_base,))

# 4. Lot Scaling Summary
print("\n[LOT SCALING REALITY ON CAUSAL AFML_61F SEALED OOS (39 tr / 2.5mo, +$47.85 @ 0.01 lot, MaxDD=$20.55)]")
for lot in (0.01, 0.05, 0.10, 0.20, 0.25):
    mult = lot / 0.01
    print(f"  Lot={lot:.2f} | OOS_2.5mo=${47.85*mult:+7.2f} | Monthly=${(47.85*mult/2.5):+6.2f}/mo | $/100tr=${(47.85/39*100*mult):+6.2f} | MaxDD=${20.55*mult:6.2f}")

print(f"\nCompleted Follow-up Lab in {time.time() - t0_all:.1f}s")

