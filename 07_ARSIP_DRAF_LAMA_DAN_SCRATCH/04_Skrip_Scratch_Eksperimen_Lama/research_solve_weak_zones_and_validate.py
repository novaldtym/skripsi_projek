"""
Final Verification Check for User's Question 1 & 3 Sub-Cases:
1. Can the weak/uncertain zone (ADX<18 / ER<0.15 / Asia) be "flipped to profit" OR solved In-Model?
2. Does combining the TWO 5/5-Fold+ algorithms (AFML_61F LGBM5 + ExtraTrees) + In-Model Weak-Zone Hold-Weighting beat baseline?
3. Check PAT73_LGBM5_555, AFML_61F_LGBM5_555, LGBM+ExtraTrees, and InModel_Solved on Train CV -> then Sealed Validation!
ZERO OOS tuning. ZERO production files touched.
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
from sklearn.ensemble import ExtraTreesClassifier
import real_macro_pipeline as rmp

TEST_LEN = 5000; BUFFER = 96; N_SPLITS = 5; TP = 8.50; SL = 6.50; FRICTION = 0.35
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

def extract_full(m15, h1, h4, dxy):
    base = rmp.extract_real_macro_features(m15, df_h1=h1, df_h4=h4, df_dxy=dxy).copy()
    if "Macro_Volatility_Regime" in base.columns:
        base["Macro_Volatility_Regime"] = base["Macro_Volatility_Regime"].ffill().fillna(1.0)
    c = base["close"].astype(float); o = base["open"].astype(float)
    h = base["high"].astype(float);  l = base["low"].astype(float)
    v = np.maximum(base["tick_volume"].astype(float), 1.0)
    idx = base.index
    atr_pct = np.maximum(base["ATR_Pct"].astype(float), 1e-6)
    atr_val = np.maximum(atr_pct * c, 1e-6)

    r1 = np.log(np.maximum(c / c.shift(1).fillna(c), 1e-6))
    r4 = np.log(np.maximum(c / c.shift(4).fillna(c), 1e-6))
    base["VarRatio_4_16"] = np.clip(
        r4.rolling(64, min_periods=16).var().fillna(4e-8) /
        (4.0 * np.maximum(r1.rolling(64, min_periods=16).var().fillna(1e-8), 1e-11)), 0.1, 4.0
    )
    log_hl = np.log(np.maximum(h / np.maximum(l, 1e-6), 1.0 + 1e-9))
    log_co = np.log(np.maximum(c / np.maximum(o, 1e-6), 1e-6))
    gk_bar = np.maximum(0.5 * (log_hl ** 2) - (2.0 * np.log(2.0) - 1.0) * (log_co ** 2), 1e-12)
    base["GK_Vol_Ratio"] = np.clip(
        np.sqrt(gk_bar.rolling(16, min_periods=4).mean().fillna(gk_bar)) /
        (np.sqrt(gk_bar.rolling(96, min_periods=16).mean().fillna(gk_bar)) + 1e-9), 0.1, 6.0
    )
    base["MTF_Trend_Align"] = np.clip(base["H1_Trend_Strength"] * base["Trend_H4_Bull"], -6.0, 6.0)
    tp_p = (h + l + c) / 3.0
    vwap = pd.Series(tp_p * v, index=idx).groupby(idx.date).cumsum() / np.maximum(pd.Series(v, index=idx).groupby(idx.date).cumsum(), 1e-6)
    base["VWAP_Session_Z"] = np.clip((c - vwap) / atr_val, -8.0, 8.0)

    abs_chg1 = c.diff().abs().fillna(0.0)
    base["Kaufman_ER_12"] = np.clip((c - c.shift(12).fillna(c)).abs() / (abs_chg1.rolling(12, min_periods=2).sum() + 1e-9), 0.0, 1.0)

    signed_body = (c - o) / atr_val; rng_atr = (h - l) / atr_val
    up_wick = (h - np.maximum(c, o)) / np.maximum(h - l, 1e-6); dn_wick = (np.minimum(c, o) - l) / np.maximum(h - l, 1e-6)
    base["Seq_Body_t0"]   = np.clip(signed_body, -5.0, 5.0)
    base["Seq_Body_t1"]   = np.clip(signed_body.shift(1).fillna(0.0), -5.0, 5.0)
    base["Seq_Body_t2"]   = np.clip(signed_body.shift(2).fillna(0.0), -5.0, 5.0)
    base["Seq_Rng_t1"]    = np.clip(rng_atr.shift(1).fillna(1.0), 0.0, 6.0)
    base["Seq_UpWick_t1"] = up_wick.shift(1).fillna(0.0)
    base["Seq_DnWick_t1"] = dn_wick.shift(1).fillna(0.0)
    base["Pat_Bull_Engulf"] = np.clip(signed_body - np.minimum(signed_body.shift(1).fillna(0.0), 0.0), -5.0, 8.0)
    base["Pat_Bear_Engulf"] = np.clip((-signed_body) - (-np.maximum(signed_body.shift(1).fillna(0.0), 0.0)), -5.0, 8.0)
    prev_rng = np.maximum((h - l).shift(1).fillna(h - l), 1e-6)
    base["Pat_Inside_Ratio"] = np.clip((h - l) / prev_rng, 0.05, 5.0)
    base["Pat_3Bar_HH_LL"]   = np.clip(((h - h.shift(1).fillna(h)) + (l - l.shift(1).fillna(l))) / atr_val, -5.0, 5.0)
    base["Pat_CLV_3Mean"]    = (((c - l) - (h - c)) / np.maximum(h - l, 1e-6)).rolling(3, min_periods=1).mean().fillna(0.0)
    base["Pat_Vol_Delta_t1"] = np.clip((base["Volume_Ratio"] - base["Volume_Ratio"].shift(1).fillna(1.0)), -4.0, 4.0)
    for col in base.columns:
        if base[col].dtype.kind in "fc":
            base[col] = base[col].replace([np.inf, -np.inf], np.nan).fillna(0.0)
    return base

df_all = extract_full(df_m15, df_h1, df_h4, df_dxy)
train_df = df_all.iloc[: len(df_all) - TEST_LEN - BUFFER].copy()
oos_df   = df_all.iloc[len(df_all) - TEST_LEN :].copy()
N_TR = len(train_df)

JUNK_7 = {"Session_Asia", "ATR_14", "Macro_Post_Event_Decay", "Struct_Trend_Score", "H1_EMA50_Slope", "BB_Bandwidth", "Overextension_EMA9"}
FEATS_CLEAN62 = [col for col in rmp.FEATS_SKRIPSI_65 if col not in JUNK_7] + ["VarRatio_4_16", "GK_Vol_Ratio", "MTF_Trend_Align", "VWAP_Session_Z"]
FEATS_CLEAN61 = [col for col in FEATS_CLEAN62 if col != "BB_Pos"]
PATTERN_COLS  = ["Seq_Body_t0", "Seq_Body_t1", "Seq_Body_t2", "Seq_Rng_t1", "Seq_UpWick_t1", "Seq_DnWick_t1",
                 "Pat_Bull_Engulf", "Pat_Bear_Engulf", "Pat_Inside_Ratio", "Pat_3Bar_HH_LL", "Pat_CLV_3Mean", "Pat_Vol_Delta_t1"]
FEATS_PAT73 = FEATS_CLEAN61 + PATTERN_COLS

def label_tb(df_sub, hor=48):
    c = df_sub["close"].values; h = df_sub["high"].values; l = df_sub["low"].values
    n = len(c); y = np.zeros(n, dtype=np.int8)
    for i in range(n - hor):
        c0 = c[i]; bh = bb = sh = sb = 0
        for s in range(1, hor + 1):
            if l[i + s] <= c0 - SL: bh = -1; bb = s; break
            if h[i + s] >= c0 + TP: bh = 1;  bb = s; break
        for s in range(1, hor + 1):
            if h[i + s] >= c0 + SL: sh = -1; sb = s; break
            if l[i + s] <= c0 - TP: sh = 1;  sb = s; break
        if bh == 1 and sh != 1: y[i] = 1
        elif sh == 1 and bh != 1: y[i] = 2
        elif bh == 1 and sh == 1: y[i] = 1 if bb < sb else (2 if sb < bb else 0)
    return y

def sim_pure(p_buy, p_sell, p_hold, df_eval, th=0.545, friction=FRICTION):
    c = df_eval["close"].values; h = df_eval["high"].values; l = df_eval["low"].values
    n = len(c); in_pos = False; pt = 0; ep = 0.0
    trades = []; eq = 500.0; eqs = [eq]; consec = 0; max_consec = 0
    for i in range(n):
        if in_pos:
            if pt == 1:
                if l[i] <= ep - SL: pnl = -SL - friction; eq += pnl; trades.append((pnl, -1)); consec += 1; max_consec = max(max_consec, consec); in_pos = False
                elif h[i] >= ep + TP: pnl = TP - friction; eq += pnl; trades.append((pnl, 1)); consec = 0; in_pos = False
            else:
                if h[i] >= ep + SL: pnl = -SL - friction; eq += pnl; trades.append((pnl, -1)); consec += 1; max_consec = max(max_consec, consec); in_pos = False
                elif l[i] <= ep - TP: pnl = TP - friction; eq += pnl; trades.append((pnl, 1)); consec = 0; in_pos = False
        if not in_pos and i < n - 1:
            pb = float(p_buy[i]); ps = float(p_sell[i]); pn = float(p_hold[i]) if p_hold is not None else 0.0
            if pb >= th and pb > ps and pb > pn: in_pos = True; pt = 1; ep = c[i]
            elif ps >= th and ps > pb and ps > pn: in_pos = True; pt = 2; ep = c[i]
        eqs.append(eq)
    nt = len(trades)
    if nt == 0: return dict(trades=0, win=0, loss=0, wr=0.0, pf=0.0, pnl=0.0, dd=0.0, max_cl=0)
    w = sum(1 for t in trades if t[1] == 1)
    gw = sum(t[0] for t in trades if t[0] > 0); gl = abs(sum(t[0] for t in trades if t[0] <= 0))
    arr = np.array(eqs)
    return dict(trades=nt, win=w, loss=nt - w, wr=w / nt * 100.0, pf=(gw / gl if gl > 0 else 99.0),
                pnl=sum(t[0] for t in trades), dd=float(np.max(np.maximum.accumulate(arr) - arr)), max_cl=max_consec)

y48 = label_tb(train_df, 48)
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
SEEDS5 = (11, 22, 33, 42, 77)

def report_cv(tag, pb, ps, ph, ths):
    for th in ths:
        tr = w = posf = 0; pnl = dd = 0.0; fp = []
        for v0, v1 in fold_slices:
            r = sim_pure(pb[v0:v1], ps[v0:v1], ph[v0:v1], train_df.iloc[v0:v1], th=th)
            tr += r["trades"]; w += r["win"]; pnl += r["pnl"]; dd = max(dd, r["dd"])
            if r["pnl"] > 0: posf += 1
            fp.append(round(r["pnl"], 1))
        wr = w / tr * 100.0 if tr else 0.0; p100 = pnl / tr * 100.0 if tr else 0.0
        gw = w * (TP - FRICTION); gl = (tr - w) * (SL + FRICTION)
        pf = gw / gl if gl > 0 else 0.0
        print(f"  {tag:34s} th={th:.3f} | Tr={tr:4d} WR={wr:5.1f}% PF={pf:4.2f} Net=${pnl:+7.2f} ($/100=${p100:+6.1f}) F+={posf}/5 {fp} DD=${dd:5.2f}")

# ---------------------------------------------------------------------------
# PART 1: WEAK-ZONE SOLVING ON TRAIN PURGED 5-FOLD CV
# Weak zone uncovered in Exp C1: (ADX < 18) OR (ER_12 < 0.15)
# Test:
#   (a) Flip decisions in weak zone (ADX<18 or ER<0.15)
#   (b) In-Model Suppression: set weak-zone HOLD label or 2.0x Hold-Weight in training
#   (c) LGBM5 + ExtraTrees Ensemble (two 5/5 Folds+ winners blended!)
# ---------------------------------------------------------------------------
print("=" * 116)
print("[PART 1] TRAIN-CV WEAK-ZONE SOLVING & LGBM5+EXTRATREES ENSEMBLE")
print("=" * 116)
X61 = train_df[FEATS_CLEAN61].values
X73 = train_df[FEATS_PAT73].values

pb_lgb = np.zeros(N_TR); ps_lgb = np.zeros(N_TR); ph_lgb = np.zeros(N_TR)
pb_et  = np.zeros(N_TR); ps_et  = np.zeros(N_TR); ph_et  = np.zeros(N_TR)
pb_ins = np.zeros(N_TR); ps_ins = np.zeros(N_TR); ph_ins = np.zeros(N_TR)

adx_tr = train_df["ADX_14"].values
er_tr  = train_df["Kaufman_ER_12"].values
weak_zone = (adx_tr < 18.0) | (er_tr < 0.15)
print(f"  Weak Zone (ADX<18 or ER12<0.15) covers {weak_zone.mean()*100:.1f}% of Train bars.")

# In-Model Hold-Suppression label & weights: in deep dead sideways (ADX<18 & ER<0.15), boost Hold weight 2.2x
very_dead = (adx_tr < 18.0) & (er_tr < 0.15)
y_ins = np.where(very_dead, 0, y48)
w_ins = np.where(weak_zone & (y_ins == 0), 1.8, 1.0)

for tr_idx, v0, v1 in folds:
    pl = sum(LGBMClassifier(**{**P_SFT, "random_state": sd}).fit(X61[tr_idx], y48[tr_idx]).predict_proba(X61[v0:v1]) for sd in SEEDS5) / 5.0
    ph_lgb[v0:v1] = pl[:, 0]; pb_lgb[v0:v1] = pl[:, 1]; ps_lgb[v0:v1] = pl[:, 2]

    pe = sum(ExtraTreesClassifier(n_estimators=240, max_depth=8, min_samples_leaf=80, max_features=0.45, random_state=sd, n_jobs=-1)
             .fit(X61[tr_idx], y48[tr_idx]).predict_proba(X61[v0:v1]) for sd in (11, 42, 77)) / 3.0
    ph_et[v0:v1] = pe[:, 0]; pb_et[v0:v1] = pe[:, 1]; ps_et[v0:v1] = pe[:, 2]

    pi = sum(LGBMClassifier(**{**P_SFT, "random_state": sd}).fit(X61[tr_idx], y_ins[tr_idx], sample_weight=w_ins[tr_idx]).predict_proba(X61[v0:v1]) for sd in SEEDS5) / 5.0
    ph_ins[v0:v1] = pi[:, 0]; pb_ins[v0:v1] = pi[:, 1]; ps_ins[v0:v1] = pi[:, 2]

report_cv("S0_AFML61F_LGBM5", pb_lgb, ps_lgb, ph_lgb, [0.535, 0.545, 0.555])

# Test flipping weak-zone entries vs filtering weak-zone entries vs In-Model solving
pb_flip_w = np.where(weak_zone, ps_lgb, pb_lgb)
ps_flip_w = np.where(weak_zone, pb_lgb, ps_lgb)
report_cv("S1_FlipSignalsInWeakZone", pb_flip_w, ps_flip_w, ph_lgb, [0.525, 0.535, 0.545])

pb_filt_w = np.where(weak_zone, 0.0, pb_lgb)
ps_filt_w = np.where(weak_zone, 0.0, ps_lgb)
report_cv("S2_SkipWeakZone(ADX<18|ER<.15)", pb_filt_w, ps_filt_w, ph_lgb, [0.525, 0.535, 0.545, 0.555])

report_cv("S3_InModel_DeadChopSuppressed", pb_ins, ps_ins, ph_ins, [0.525, 0.535, 0.545, 0.555])

report_cv("S4_ExtraTrees3_CLEAN61F", pb_et, ps_et, ph_et, [0.470, 0.480, 0.490, 0.500])

# Rank/probability-aligned blend of 70% LGBM5 + 30% ExtraTrees3 (ET sits ~0.06 lower, so shift ET by +0.06 on directional prob)
pb_le = 0.70 * pb_lgb + 0.30 * (pb_et + 0.06)
ps_le = 0.70 * ps_lgb + 0.30 * (ps_et + 0.06)
ph_le = 0.70 * ph_lgb + 0.30 * (ph_et - 0.12)
report_cv("S5_Blend_70LGBM+30ET", pb_le, ps_le, ph_le, [0.535, 0.545, 0.555])

# ---------------------------------------------------------------------------
# PART 2: QUICK SEALED OOS + WFA CHECK ON BEST NEW CANDIDATES (ZERO TUNING!)
# ---------------------------------------------------------------------------
print("\n" + "=" * 116)
print("[PART 2] SEALED OOS (5,000 BARS) + 4-FOLD EXPANDING WFA FOR NEW WINNERS")
print("=" * 116)

def fit_pred_cand(kind, tr_df, te_df):
    Xtr = tr_df[FEATS_PAT73 if kind == "pat73_555" else FEATS_CLEAN61].values
    Xte = te_df[FEATS_PAT73 if kind == "pat73_555" else FEATS_CLEAN61].values
    yt = label_tb(tr_df, 48)
    if kind in ("lgbm61_555", "pat73_555", "lgbm61_skipweak_535"):
        pr = sum(LGBMClassifier(**{**P_SFT, "random_state": sd}).fit(Xtr, yt).predict_proba(Xte) for sd in SEEDS5) / 5.0
        pb, ps, ph = pr[:, 1], pr[:, 2], pr[:, 0]
        if kind == "lgbm61_skipweak_535":
            wk = (te_df["ADX_14"].values < 18.0) | (te_df["Kaufman_ER_12"].values < 0.15)
            pb = np.where(wk, 0.0, pb); ps = np.where(wk, 0.0, ps)
        return pb, ps, ph
    elif kind == "et61_480":
        pr = sum(ExtraTreesClassifier(n_estimators=240, max_depth=8, min_samples_leaf=80, max_features=0.45, random_state=sd, n_jobs=-1)
                 .fit(Xtr, yt).predict_proba(Xte) for sd in (11, 42, 77)) / 3.0
        return pr[:, 1], pr[:, 2], pr[:, 0]
    elif kind == "inmodel_545":
        ax = tr_df["ADX_14"].values; ex = tr_df["Kaufman_ER_12"].values
        wk = (ax < 18.0) | (ex < 0.15); vd = (ax < 18.0) & (ex < 0.15)
        yi = np.where(vd, 0, yt); wi = np.where(wk & (yi == 0), 1.8, 1.0)
        pr = sum(LGBMClassifier(**{**P_SFT, "random_state": sd}).fit(Xtr, yi, sample_weight=wi).predict_proba(Xte) for sd in SEEDS5) / 5.0
        return pr[:, 1], pr[:, 2], pr[:, 0]
    elif kind == "lgbm_et_555":
        pl = sum(LGBMClassifier(**{**P_SFT, "random_state": sd}).fit(Xtr, yt).predict_proba(Xte) for sd in SEEDS5) / 5.0
        pe = sum(ExtraTreesClassifier(n_estimators=240, max_depth=8, min_samples_leaf=80, max_features=0.45, random_state=sd, n_jobs=-1)
                 .fit(Xtr, yt).predict_proba(Xte) for sd in (11, 42, 77)) / 3.0
        return 0.70*pl[:, 1] + 0.30*(pe[:, 1]+0.06), 0.70*pl[:, 2] + 0.30*(pe[:, 2]+0.06), 0.70*pl[:, 0] + 0.30*(pe[:, 0]-0.12)

NEW_CANDS = [
    ("AFML61_LGBM5_555",      "lgbm61_555",          0.555),
    ("PAT73_LGBM5_555",       "pat73_555",           0.555),
    ("ExtraTrees61_480",      "et61_480",            0.480),
    ("Blend_70LGBM_30ET_555", "lgbm_et_555",         0.555),
    ("InModel_Solved61_545",  "inmodel_545",         0.545),
    ("SkipWeak_61F_535",      "lgbm61_skipweak_535", 0.535),
]
WFA_SPLITS = [(11000, 14500), (14500, 18000), (18000, 21500), (21500, len(df_all))]

for nm, kind, th in NEW_CANDS:
    pb, ps, ph = fit_pred_cand(kind, train_df, oos_df)
    r35 = sim_pure(pb, ps, ph, oos_df, th=th, friction=0.35)
    r65 = sim_pure(pb, ps, ph, oos_df, th=th, friction=0.65)
    # 4-Fold Expanding WFA
    tot_tr = tot_w = posf = 0; tot_pnl = maxdd = 0.0; fp = []
    for cut, end_i in WFA_SPLITS:
        wtr = df_all.iloc[:cut]; wte = df_all.iloc[cut + BUFFER : end_i]
        wpb, wps, wph = fit_pred_cand(kind, wtr, wte)
        rw = sim_pure(wpb, wps, wph, wte, th=th, friction=0.35)
        tot_tr += rw["trades"]; tot_w += rw["win"]; tot_pnl += rw["pnl"]
        maxdd = max(maxdd, rw["dd"])
        if rw["pnl"] > 0: posf += 1
        fp.append(round(rw["pnl"], 1))
    wwr = tot_w / tot_tr * 100.0 if tot_tr else 0.0
    print(f"  {nm:23s} | OOS(0.35): {r35['trades']:2d}tr ({r35['win']}W/{r35['loss']}L WR={r35['wr']:5.1f}% PF={r35['pf']:4.2f} Net=${r35['pnl']:+6.2f} DD=${r35['dd']:5.2f} F.65=${r65['pnl']:+6.1f}) | WFA={posf}/4 {fp} Agg={tot_tr}tr WR={wwr:5.1f}% Net=${tot_pnl:+6.2f}")

print(f"\nCompleted Solving + Sealed Check in {time.time() - t0:.1f}s")

