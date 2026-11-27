"""
LOCKED SEALED VALIDATION & 10-DUMMY + 5-STABILITY BENCHMARK
Zero OOS Tuning: Candidates & thresholds locked from Train-Only Purged 5-Fold CV.
Tests:
  1. Sealed 5,000-bar OOS (Friction $0.35 & $0.65) + Nov 9-11 Replay
  2. Official 5 Stability Tests:
       T1: 4-Fold Expanding Walk-Forward Analysis (WFA)
       T2: Combinatorial Purged CV (CPCV N=6, k=2 -> 15 paths + PBO)
       T3: Friction / Slippage Sensitivity ($0.35, $0.50, $0.65, $0.85)
       T4: Threshold Plateau Stability (th-0.010, th, th+0.010 across WFA)
       T5: Single-Seed Dispersion Stability (5 independent seeds on OOS)
  3. 10 Synthetic Dummy Scenarios (Ordered Best Regime -> Worst Regime):
       D01 Strong Bull Trend | D02 Strong Bear Trend | D03 Calm Smooth Trend
       D04 Volatile Breakout | D05 Mixed Bootstrap s101 | D06 Mixed Bootstrap s202
       D07 Low-Liq Asia Chop | D08 Whipsaw Reversal Trap | D09 Spread/Wick Shock
       D10 Zero-Drift Brownian Walk #999 (Negative Control)
ZERO production files touched.
"""
import os, sys, time, itertools, warnings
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

TP = 8.50; SL = 6.50; FRICTION = 0.35
TEST_LEN = 5000; BUFFER = 96
t0_all = time.time()

# 1. Fetch Live MT5 Data
mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
sym = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
df_m15 = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 25032))
df_h1  = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1, 0, 8000))
df_h4  = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4, 0, 2500))
mt5.symbol_select("DXY", True)
df_dxy = to_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 25032))
mt5.shutdown()

# 2. Causal Feature Extractor (Base 65F + AFML Clean Extensions)
JUNK_7 = {"Session_Asia", "ATR_14", "Macro_Post_Event_Decay", "Struct_Trend_Score", "H1_EMA50_Slope", "BB_Bandwidth", "Overextension_EMA9"}
FEATS_65 = list(rmp.FEATS_SKRIPSI_65)
FEATS_CLEAN62 = [col for col in FEATS_65 if col not in JUNK_7] + ["VarRatio_4_16", "GK_Vol_Ratio", "MTF_Trend_Align", "VWAP_Session_Z"]
FEATS_CLEAN61 = [col for col in FEATS_CLEAN62 if col != "BB_Pos"]

def extract_all_features(m15, h1, h4, dxy):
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
    gk_16 = np.sqrt(gk_bar.rolling(16, min_periods=4).mean().fillna(gk_bar))
    gk_96 = np.sqrt(gk_bar.rolling(96, min_periods=16).mean().fillna(gk_16))
    base["GK_Vol_Ratio"] = np.clip(gk_16 / (gk_96 + 1e-9), 0.1, 6.0)
    base["MTF_Trend_Align"] = np.clip(base["H1_Trend_Strength"] * base["Trend_H4_Bull"], -6.0, 6.0)
    tp = (h + l + c) / 3.0
    vwap = pd.Series(tp * v, index=idx).groupby(idx.date).cumsum() / np.maximum(pd.Series(v, index=idx).groupby(idx.date).cumsum(), 1e-6)
    base["VWAP_Session_Z"] = np.clip((c - vwap) / atr_val, -8.0, 8.0)

    for col in set(FEATS_65) | set(FEATS_CLEAN62):
        base[col] = base[col].replace([np.inf, -np.inf], np.nan).fillna(0.0)
    return base

df_all = extract_all_features(df_m15, df_h1, df_h4, df_dxy)
train_df = df_all.iloc[: len(df_all) - TEST_LEN - BUFFER].copy()
oos_df   = df_all.iloc[len(df_all) - TEST_LEN :].copy()

print("=" * 118)
print(f"  LOCKED SEALED VALIDATION | Train={len(train_df)} ({train_df.index[0]} -> {train_df.index[-1]})")
print(f"                           | OOS  ={len(oos_df)} ({oos_df.index[0]} -> {oos_df.index[-1]})")
print("=" * 118)

# 3. Labeler & Simulator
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

def sim_pure(p_buy, p_sell, p_hold, df_eval, th=0.545, friction=FRICTION):
    c = df_eval["close"].values; h = df_eval["high"].values; l = df_eval["low"].values
    idx = df_eval.index; n = len(c); in_pos = False; pt = 0; ep = 0.0; ei = 0
    trades = []; eq = 500.0; eqs = [eq]; consec = 0; max_consec = 0
    for i in range(n):
        if in_pos:
            if pt == 1:
                if l[i] <= ep - SL:
                    pnl = -SL - friction; eq += pnl; trades.append((idx[ei], idx[i], "BUY", ep, pnl, -1))
                    consec += 1; max_consec = max(max_consec, consec); in_pos = False
                elif h[i] >= ep + TP:
                    pnl = TP - friction; eq += pnl; trades.append((idx[ei], idx[i], "BUY", ep, pnl, 1))
                    consec = 0; in_pos = False
            else:
                if h[i] >= ep + SL:
                    pnl = -SL - friction; eq += pnl; trades.append((idx[ei], idx[i], "SELL", ep, pnl, -1))
                    consec += 1; max_consec = max(max_consec, consec); in_pos = False
                elif l[i] <= ep - TP:
                    pnl = TP - friction; eq += pnl; trades.append((idx[ei], idx[i], "SELL", ep, pnl, 1))
                    consec = 0; in_pos = False
        if not in_pos and i < n - 1:
            pb = float(p_buy[i]); ps = float(p_sell[i]); pn = float(p_hold[i]) if p_hold is not None else 0.0
            if pb >= th and pb > ps and pb > pn: in_pos = True; pt = 1; ep = c[i]; ei = i
            elif ps >= th and ps > pb and ps > pn: in_pos = True; pt = 2; ep = c[i]; ei = i
        eqs.append(eq)
    nt = len(trades)
    if nt == 0:
        return dict(trades=0, win=0, loss=0, wr=0.0, pf=0.0, pnl=0.0, dd=0.0, max_cl=0, details=[])
    w = sum(1 for t in trades if t[5] == 1)
    gw = sum(t[4] for t in trades if t[4] > 0)
    gl = abs(sum(t[4] for t in trades if t[4] <= 0))
    arr = np.array(eqs)
    return dict(
        trades=nt, win=w, loss=nt - w, wr=w / nt * 100.0,
        pf=(gw / gl if gl > 0 else 99.0), pnl=sum(t[4] for t in trades),
        dd=float(np.max(np.maximum.accumulate(arr) - arr)), max_cl=max_consec, details=trades
    )

P_SFT = dict(objective="multiclass", num_class=3, n_estimators=360, learning_rate=0.018,
             max_depth=4, num_leaves=12, min_child_samples=120, subsample=0.75, subsample_freq=1,
             colsample_bytree=0.55, reg_alpha=2.0, reg_lambda=10.0, min_split_gain=0.02, n_jobs=-1, verbose=-1)
P_XGB = dict(objective="multi:softprob", num_class=3, n_estimators=320, learning_rate=0.018,
             max_depth=3, min_child_weight=100, subsample=0.75, colsample_bytree=0.50,
             reg_alpha=2.5, reg_lambda=12.0, tree_method="hist", n_jobs=-1, eval_metric="mlogloss")
SEEDS5 = (11, 22, 33, 42, 77)
SEEDS3 = (11, 42, 77)

CANDIDATES = [
    ("BASE_65F_H48Bag5_555",  "h48_bag5", FEATS_65,      0.555),
    ("BASE_65F_DualH_535",    "dual_h",   FEATS_65,      0.535),
    ("AFML_61F_H48Bag5_545",  "h48_bag5", FEATS_CLEAN61, 0.545),
    ("AFML_62F_H48Bag5_555",  "h48_bag5", FEATS_CLEAN62, 0.555),
    ("AFML_62F_H48LX25_545",  "h48_lx25", FEATS_CLEAN62, 0.545),
]

def fit_predict(kind, feats, df_tr, df_te):
    Xtr = df_tr[feats].values; Xte = df_te[feats].values
    y48 = label_tb(df_tr, 48)
    seed_probs = []
    if kind == "h48_bag5":
        p_tot = np.zeros((len(Xte), 3))
        ms = []
        for sd in SEEDS5:
            m = LGBMClassifier(**{**P_SFT, "random_state": sd}).fit(Xtr, y48)
            pr = m.predict_proba(Xte)
            p_tot += pr / 5.0; seed_probs.append(pr); ms.append(m)
        bundle = (kind, feats, ms)
        return p_tot[:, 1], p_tot[:, 2], p_tot[:, 0], seed_probs, bundle
    elif kind == "dual_h":
        y24 = label_tb(df_tr, 24)
        p_tot = np.zeros((len(Xte), 3))
        m24 = []; m48 = []
        for sd in SEEDS5:
            m_a = LGBMClassifier(**{**P_SFT, "random_state": sd}).fit(Xtr, y24)
            m_b = LGBMClassifier(**{**P_SFT, "random_state": sd}).fit(Xtr, y48)
            pr = 0.5 * m_a.predict_proba(Xte) + 0.5 * m_b.predict_proba(Xte)
            p_tot += pr / 5.0; seed_probs.append(pr); m24.append(m_a); m48.append(m_b)
        bundle = (kind, feats, (m24, m48))
        return p_tot[:, 1], p_tot[:, 2], p_tot[:, 0], seed_probs, bundle
    elif kind == "h48_lx25":
        pl = np.zeros((len(Xte), 3)); ms = []
        for sd in SEEDS5:
            m = LGBMClassifier(**{**P_SFT, "random_state": sd}).fit(Xtr, y48)
            pr = m.predict_proba(Xte)
            pl += pr / 5.0; seed_probs.append(pr); ms.append(m)
        px = np.zeros((len(Xte), 3)); xs = []
        for sd in SEEDS3:
            xm = XGBClassifier(**{**P_XGB, "random_state": sd}).fit(Xtr, y48)
            px += xm.predict_proba(Xte) / 3.0; xs.append(xm)
        p_tot = 0.75 * pl + 0.25 * px
        bundle = (kind, feats, (ms, xs))
        return p_tot[:, 1], p_tot[:, 2], p_tot[:, 0], seed_probs, bundle

def score_bundle(bundle, df_te):
    kind, feats, payload = bundle
    X = df_te[feats].values
    if kind == "h48_bag5":
        pr = sum(m.predict_proba(X) for m in payload) / len(payload)
    elif kind == "dual_h":
        m24, m48 = payload
        pr = 0.5 * (sum(m.predict_proba(X) for m in m24) / len(m24)) + 0.5 * (sum(m.predict_proba(X) for m in m48) / len(m48))
    elif kind == "h48_lx25":
        ms, xs = payload
        pl = sum(m.predict_proba(X) for m in ms) / len(ms)
        px = sum(xm.predict_proba(X) for xm in xs) / len(xs)
        pr = 0.75 * pl + 0.25 * px
    return pr[:, 1], pr[:, 2], pr[:, 0]

# ---------------------------------------------------------------------------
# [1] SEALED 5,000 OOS + FRICTION SHOCK + SEED STABILITY + NOV 9-11
# ---------------------------------------------------------------------------
print("\n[1] SEALED 5,000-BAR REAL OOS + FRICTION STRESS + INDIVIDUAL SEED DISPERSION")
bundles = {}
oos_preds = {}
for nm, kind, feats, th in CANDIDATES:
    pb, ps, ph, s_probs, bundle = fit_predict(kind, feats, train_df, oos_df)
    bundles[nm] = (th, bundle)
    oos_preds[nm] = (pb, ps, ph, th)
    r35 = sim_pure(pb, ps, ph, oos_df, th=th, friction=0.35)
    r50 = sim_pure(pb, ps, ph, oos_df, th=th, friction=0.50)
    r65 = sim_pure(pb, ps, ph, oos_df, th=th, friction=0.65)
    r85 = sim_pure(pb, ps, ph, oos_df, th=th, friction=0.85)
    seed_pos = sum(1 for pr in s_probs if sim_pure(pr[:, 1], pr[:, 2], pr[:, 0], oos_df, th=th, friction=0.35)["pnl"] > 0)
    seed_pnls = [round(sim_pure(pr[:, 1], pr[:, 2], pr[:, 0], oos_df, th=th, friction=0.35)["pnl"], 1) for pr in s_probs]
    print(f"  {nm:23s} | OOS(0.35): {r35['trades']:3d}tr ({r35['win']}W/{r35['loss']}L) WR={r35['wr']:5.1f}% PF={r35['pf']:4.2f} Net=${r35['pnl']:+7.2f} DD=${r35['dd']:5.2f} CL={r35['max_cl']} | Fric.50=${r50['pnl']:+6.1f} .65=${r65['pnl']:+6.1f} .85=${r85['pnl']:+6.1f} | Seeds+={seed_pos}/5 {seed_pnls}")

# Nov 9-11 exact replay
print("\n  [Nov 9-11 2026 Live Replay Breakdown (from Sealed OOS)]")
for nm, (pb, ps, ph, th) in oos_preds.items():
    r = sim_pure(pb, ps, ph, oos_df, th=th, friction=0.35)
    n911 = [t for t in r["details"] if t[0] >= pd.Timestamp("2026-11-09 00:00:00")]
    wn = sum(1 for t in n911 if t[5] == 1)
    pn = sum(t[4] for t in n911)
    print(f"    {nm:23s} | Nov9-11: {len(n911):2d}tr ({wn}W/{len(n911)-wn}L) Net=${pn:+6.2f}")

# ---------------------------------------------------------------------------
# [2] TEST 1: 4-FOLD EXPANDING WALK-FORWARD ANALYSIS (WFA) + THRESHOLD PLATEAU
# ---------------------------------------------------------------------------
print("\n[2] TEST 1 (WFA 4-FOLD EXPANDING) & TEST 4 (THRESHOLD PLATEAU ROBUSTNESS)")
WFA_SPLITS = [(11000, 14500), (14500, 18000), (18000, 21500), (21500, len(df_all))]
for nm, kind, feats, th in CANDIDATES:
    wfa_cache = []
    for cut, end_i in WFA_SPLITS:
        tr_w = df_all.iloc[:cut]; te_w = df_all.iloc[cut + BUFFER : end_i]
        pb, ps, ph, _, _ = fit_predict(kind, feats, tr_w, te_w)
        wfa_cache.append((pb, ps, ph, te_w))
    for delta, tag in [(-0.010, "th-0.010"), (0.0, "LOCKED  "), (+0.010, "th+0.010")]:
        t_use = th + delta
        tot_tr = tot_w = pos_f = 0; tot_pnl = max_dd = 0.0; f_pnls = []
        for pb, ps, ph, te_w in wfa_cache:
            r = sim_pure(pb, ps, ph, te_w, th=t_use, friction=0.35)
            tot_tr += r["trades"]; tot_w += r["win"]; tot_pnl += r["pnl"]
            max_dd = max(max_dd, r["dd"])
            if r["pnl"] > 0: pos_f += 1
            f_pnls.append(round(r["pnl"], 1))
        wr = tot_w / tot_tr * 100.0 if tot_tr else 0.0
        gw = tot_w * (TP - FRICTION); gl = (tot_tr - tot_w) * (SL + FRICTION)
        pf = gw / gl if gl > 0 else 0.0
        print(f"  {nm:23s} [{tag} {t_use:.3f}] | WFA={pos_f}/4 {f_pnls} | Agg: {tot_tr:3d}tr WR={wr:5.1f}% PF={pf:4.2f} Net=${tot_pnl:+7.2f} MaxDD=${max_dd:5.2f}")

# ---------------------------------------------------------------------------
# [3] TEST 2: COMBINATORIAL PURGED CV (CPCV N=6, k=2 -> 15 PATHS & PBO)
# ---------------------------------------------------------------------------
print("\n[3] TEST 2: CPCV (N=6, k=2 -> 15 COMBINATORIAL VALIDATION PATHS ON TRAIN) & PBO")
N_CP = 6; K_CP = 2
grp_sz = len(train_df) // N_CP
grp_bounds = [(g * grp_sz, (g + 1) * grp_sz if g < N_CP - 1 else len(train_df)) for g in range(N_CP)]
combos = list(itertools.combinations(range(N_CP), K_CP))  # 15 combinations
y48_full = label_tb(train_df, 48)
y24_full = label_tb(train_df, 24)

for nm, kind, feats, th in CANDIDATES:
    pos_paths = 0; path_pnls = []; path_wrs = []; path_trs = []
    X_full_f = train_df[feats].values
    for g1, g2 in combos:
        purge_mask = np.zeros(len(train_df), dtype=bool)
        for g in (g1, g2):
            s0, e0 = grp_bounds[g]
            p0 = max(0, s0 - BUFFER); p1 = min(len(train_df), e0 + BUFFER)
            purge_mask[p0:p1] = True
        tr_idx = np.where(~purge_mask)[0]
        s_a, e_a = grp_bounds[g1]; s_b, e_b = grp_bounds[g2]
        te_a = train_df.iloc[s_a:e_a]; te_b = train_df.iloc[s_b:e_b]
        Xtr = X_full_f[tr_idx]
        Xte_ab = np.vstack([te_a[feats].values, te_b[feats].values])
        if kind == "h48_bag5":
            pr_ab = sum(LGBMClassifier(**{**P_SFT, "random_state": sd}).fit(Xtr, y48_full[tr_idx]).predict_proba(Xte_ab) for sd in SEEDS5) / 5.0
        elif kind == "dual_h":
            p24 = sum(LGBMClassifier(**{**P_SFT, "random_state": sd}).fit(Xtr, y24_full[tr_idx]).predict_proba(Xte_ab) for sd in SEEDS5) / 5.0
            p48 = sum(LGBMClassifier(**{**P_SFT, "random_state": sd}).fit(Xtr, y48_full[tr_idx]).predict_proba(Xte_ab) for sd in SEEDS5) / 5.0
            pr_ab = 0.5 * p24 + 0.5 * p48
        elif kind == "h48_lx25":
            pl = sum(LGBMClassifier(**{**P_SFT, "random_state": sd}).fit(Xtr, y48_full[tr_idx]).predict_proba(Xte_ab) for sd in SEEDS5) / 5.0
            px = sum(XGBClassifier(**{**P_XGB, "random_state": sd}).fit(Xtr, y48_full[tr_idx]).predict_proba(Xte_ab) for sd in SEEDS3) / 3.0
            pr_ab = 0.75 * pl + 0.25 * px
        na = len(te_a)
        ra = sim_pure(pr_ab[:na, 1], pr_ab[:na, 2], pr_ab[:na, 0], te_a, th=th, friction=0.35)
        rb = sim_pure(pr_ab[na:, 1], pr_ab[na:, 2], pr_ab[na:, 0], te_b, th=th, friction=0.35)
        pnl_c = ra["pnl"] + rb["pnl"]; tr_c = ra["trades"] + rb["trades"]; w_c = ra["win"] + rb["win"]
        if pnl_c > 0: pos_paths += 1
        path_pnls.append(pnl_c); path_trs.append(tr_c); path_wrs.append(w_c / tr_c * 100.0 if tr_c else 0.0)
    pbo = (15 - pos_paths) / 15.0 * 100.0
    print(f"  {nm:23s} | CPCV={pos_paths:2d}/15+ (PBO_Loss={pbo:4.1f}%) | AvgTr={np.mean(path_trs):5.1f} | AvgWR={np.mean(path_wrs):5.1f}% | MedPnL=${np.median(path_pnls):+6.2f} | MeanPnL=${np.mean(path_pnls):+6.2f}")

# ---------------------------------------------------------------------------
# [4] 10 SYNTHETIC DUMMY SCENARIOS (BEST REGIME -> WORST REGIME, FIXED TRAINED MODELS)
# ---------------------------------------------------------------------------
print("\n[4] 10 CAUSAL DUMMY SCENARIOS (BEST REGIME -> WORST REGIME) WITH LOCKED TRAINED MODELS")
df_m15_tr = df_m15.loc[:train_df.index[-1]]
df_dxy_tr = df_dxy.loc[:train_df.index[-1]]

def make_dummy_scenario(scenario_id, seed, n_bars=5000):
    rng = np.random.default_rng(seed)
    o = df_m15_tr["open"].values; h = df_m15_tr["high"].values
    l = df_m15_tr["low"].values;  c = df_m15_tr["close"].values
    v = df_m15_tr["tick_volume"].values
    dc_s = df_dxy_tr["close"].reindex(df_m15_tr.index, method="ffill").bfill().values
    n = len(c)
    oo = np.zeros(n_bars); hh = np.zeros(n_bars); ll = np.zeros(n_bars); cc = np.zeros(n_bars)
    vv = np.zeros(n_bars); dd = np.zeros(n_bars)

    if scenario_id == "D10_Worst_Brownian999":
        rets = rng.normal(0.0, np.std(np.diff(c)), size=n_bars)
        dre  = rng.normal(0.0, np.std(np.diff(dc_s)), size=n_bars)
        hl_s = np.abs(rng.normal(0.0, np.median(h - l), size=n_bars))
        oo[0] = float(c[-TEST_LEN]); cc[0] = oo[0] + rets[0]; hh[0] = max(oo[0], cc[0]) + hl_s[0]*0.3; ll[0] = min(oo[0], cc[0]) - hl_s[0]*0.3
        dd[0] = float(dc_s[-TEST_LEN]); vv[:] = int(np.median(v))
        for i in range(1, n_bars):
            oo[i] = cc[i-1]; cc[i] = oo[i] + rets[i]
            hh[i] = max(oo[i], cc[i]) + hl_s[i]*0.35; ll[i] = min(oo[i], cc[i]) - hl_s[i]*0.35
            dd[i] = max(70.0, dd[i-1] + dre[i])
        fric = 0.35
    else:
        # Categorize 48-bar historical blocks by net return & efficiency
        block = 48
        if scenario_id in ("D01_Best_StrongBull", "D02_Best_StrongBear", "D08_Hard_WhipsawTrap"):
            # Score every candidate starting block cleanly inside train history
            cand_starts = np.arange(1, n - block - 1, 12)
            scores = np.array([(c[st + block - 1] - c[st]) for st in cand_starts])
            abs_path = np.array([np.sum(np.abs(np.diff(c[st : st + block]))) for st in cand_starts])
            ers = np.abs(scores) / np.maximum(abs_path, 1e-6)
            if scenario_id == "D01_Best_StrongBull":
                pool = cand_starts[scores > np.percentile(scores, 68)]
            elif scenario_id == "D02_Best_StrongBear":
                pool = cand_starts[scores < np.percentile(scores, 32)]
            else:
                pool = cand_starts[ers < np.percentile(ers, 30)]
        else:
            pool = np.arange(1, n - block - 1)

        if scenario_id == "D03_Good_CalmSmoothTrend":
            vol_mult = 0.80; wick_mult = 0.65; drift = 0.08; fric = 0.35; block = 64
        elif scenario_id == "D04_Good_VolatileBreakout":
            vol_mult = 1.25; wick_mult = 1.10; drift = 0.0;  fric = 0.35; block = 48
        elif scenario_id == "D07_Hard_LowLiqAsiaChop":
            vol_mult = 0.55; wick_mult = 0.70; drift = 0.0;  fric = 0.40; block = 24
        elif scenario_id == "D08_Hard_WhipsawTrap":
            vol_mult = 1.15; wick_mult = 1.65; drift = 0.0;  fric = 0.45; block = 24
        elif scenario_id == "D09_Stress_SpreadWickShock":
            vol_mult = 1.10; wick_mult = 2.10; drift = 0.0;  fric = 0.85; block = 48
        else:
            vol_mult = 1.00; wick_mult = 1.00; drift = (0.06 if scenario_id=="D01_Best_StrongBull" else (-0.06 if scenario_id=="D02_Best_StrongBear" else 0.0)); fric = 0.35

        starts = rng.choice(pool, size=n_bars // block + 2, replace=True)
        cur_p = float(c[starts[0] - 1]); cur_d = float(dc_s[starts[0] - 1])
        o_l, h_l, l_l, c_l, v_l, d_l = [], [], [], [], [], []
        for st in starts:
            for j in range(st, min(st + block, n - 1)):
                do = (o[j] - c[j-1]) * vol_mult
                dc = (c[j] - o[j]) * vol_mult + drift
                dh = (h[j] - max(o[j], c[j])) * wick_mult
                dl = (min(o[j], c[j]) - l[j]) * wick_mult
                no = cur_p + do; nc = max(1000.0, no + dc)
                nh = max(no, nc) + max(0.0, dh); nl = min(no, nc) - max(0.0, dl)
                o_l.append(no); h_l.append(nh); l_l.append(nl); c_l.append(nc); v_l.append(int(v[j]))
                cur_p = nc
                d_step = (dc_s[j] - dc_s[j-1]) - (0.004 * np.sign(drift) if drift != 0 else 0.0)
                cur_d = max(70.0, cur_d + d_step); d_l.append(cur_d)
        oo = np.array(o_l[:n_bars]); hh = np.array(h_l[:n_bars]); ll = np.array(l_l[:n_bars])
        cc = np.array(c_l[:n_bars]); vv = np.array(v_l[:n_bars]); dd = np.array(d_l[:n_bars])

    idx = pd.date_range("2026-08-01 00:00:00", periods=n_bars, freq="15min")
    sm15 = pd.DataFrame({"open": oo, "high": hh, "low": ll, "close": cc, "tick_volume": vv, "spread": 20, "real_volume": 0}, index=idx)
    sh1  = sm15.resample("1h").agg({"open": "first", "high": "max", "low": "min", "close": "last", "tick_volume": "sum"}).dropna()
    sh4  = sm15.resample("4h").agg({"open": "first", "high": "max", "low": "min", "close": "last", "tick_volume": "sum"}).dropna()
    sdxy = pd.DataFrame({"open": dd, "high": dd, "low": dd, "close": dd, "tick_volume": 100}, index=idx)
    feat = extract_all_features(sm15, sh1, sh4, sdxy)
    return feat.iloc[-4000:], fric

SCENARIOS = [
    ("D01_Best_StrongBull",        101),
    ("D02_Best_StrongBear",        102),
    ("D03_Good_CalmSmoothTrend",   103),
    ("D04_Good_VolatileBreakout",  104),
    ("D05_Neutral_Bootstrap_s105", 105),
    ("D06_Neutral_Bootstrap_s206", 206),
    ("D07_Hard_LowLiqAsiaChop",    107),
    ("D08_Hard_WhipsawTrap",       108),
    ("D09_Stress_SpreadWickShock", 109),
    ("D10_Worst_Brownian999",      999),
]

dummy_cache = []
for sc_name, sd in SCENARIOS:
    fdf, sc_fric = make_dummy_scenario(sc_name, sd, n_bars=5000)
    dummy_cache.append((sc_name, fdf, sc_fric))

for nm, (th, bundle) in bundles.items():
    print(f"\n  --- {nm} across 10 Dummy Regimes (Best -> Worst) ---")
    pos_real = 0; pnls_real = []; wrs_real = []
    for sc_name, fdf, sc_fric in dummy_cache:
        pb, ps, ph = score_bundle(bundle, fdf)
        r = sim_pure(pb, ps, ph, fdf, th=th, friction=sc_fric)
        is_rw = (sc_name == "D10_Worst_Brownian999")
        if not is_rw:
            if r["pnl"] > 0: pos_real += 1
            pnls_real.append(r["pnl"]); wrs_real.append(r["wr"])
        print(f"    {sc_name:28s} (fric=${sc_fric:.2f}) | {r['trades']:3d}tr ({r['win']}W/{r['loss']}L) WR={r['wr']:5.1f}% PF={r['pf']:4.2f} Net=${r['pnl']:+7.2f} DD=${r['dd']:5.2f}")
    print(f"    => Non-Brownian D01..D09 Summary: {pos_real}/9+ | AvgWR={np.mean(wrs_real):5.1f}% | MeanNet=${np.mean(pnls_real):+6.2f} | WorstStress=${min(pnls_real):+6.2f}")

print(f"\nCOMPLETED ALL SEALED VALIDATIONS IN {time.time() - t0_all:.1f}s")
