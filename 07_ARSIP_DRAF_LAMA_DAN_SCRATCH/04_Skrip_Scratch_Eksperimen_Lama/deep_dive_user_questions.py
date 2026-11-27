"""
DEEP-DIVE EMPIRICAL ANSWERS TO ALL USER QUESTIONS (STRICTLY CAUSAL, ZERO PRODUCTION EDITS)
Blocks:
  1. Feature Evolution Benchmark (H48 Bag5): 61F AFML vs 65F (Ref19) vs 73F (Ref20) vs 79F (Ref23)
     on Train Purged 5-Fold CV + Sealed 5,000 OOS + 4-Fold Expanding WFA.
  2. Rule-Based EAs ("ChatGPT If-Else Bot" / Classic EMA-RSI-ADX / SMC-MTF-DXY / Breakout-VWAP)
     vs Causal AI ML across Train, Sealed OOS, 4-Fold WFA, and 10 Dummy Regimes.
  3. Loss Forensic Anatomy ("Kejilat SL dulu" vs "Salah arah murni"),
     5-Candle (75m) vs 48-Candle (12h) Gold Excursion Reality Check,
     and Concrete Sample OOS Losing/Winning Trade Case Studies.
  4. Active Threshold Frontier + 10-Dummy + WFA Verification for InModel_Solved61 & Blend_70LGBM_30ET.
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

TP = 8.50; SL = 6.50; FRICTION = 0.35
TEST_LEN = 5000; BUFFER = 96; N_SPLITS = 5
SEEDS5 = (11, 22, 33, 42, 77)
SEEDS3 = (11, 42, 77)
P_SFT = dict(objective="multiclass", num_class=3, n_estimators=360, learning_rate=0.018,
             max_depth=4, num_leaves=12, min_child_samples=120, subsample=0.75, subsample_freq=1,
             colsample_bytree=0.55, reg_alpha=2.0, reg_lambda=10.0, min_split_gain=0.02, n_jobs=-1, verbose=-1)
t_start = time.time()

# ---------------------------------------------------------------------------
# 0. DATA & CAUSAL FEATURES
# ---------------------------------------------------------------------------
mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
sym = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
df_m15 = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 25032))
df_h1  = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1, 0, 8000))
df_h4  = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4, 0, 2500))
mt5.symbol_select("DXY", True)
df_dxy = to_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 25032))
mt5.shutdown()

JUNK_7 = {"Session_Asia", "ATR_14", "Macro_Post_Event_Decay", "Struct_Trend_Score", "H1_EMA50_Slope", "BB_Bandwidth", "Overextension_EMA9"}
FEATS_65 = list(rmp.FEATS_SKRIPSI_65)
FEATS_73 = list(rmp.FEATS_PRO_73)
FEATS_79 = list(rmp.FEATS_REF_23)
FEATS_CLEAN62 = [c for c in FEATS_65 if c not in JUNK_7] + ["VarRatio_4_16", "GK_Vol_Ratio", "MTF_Trend_Align", "VWAP_Session_Z"]
FEATS_CLEAN61 = [c for c in FEATS_CLEAN62 if c != "BB_Pos"]

def extract_all(m15, h1, h4, dxy):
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

    for col in set(FEATS_79) | set(FEATS_CLEAN61) | {"Kaufman_ER_12"}:
        if col in base.columns:
            base[col] = base[col].replace([np.inf, -np.inf], np.nan).fillna(0.0)
        else:
            base[col] = 0.0
    return base

df_all = extract_all(df_m15, df_h1, df_h4, df_dxy)
train_df = df_all.iloc[: len(df_all) - TEST_LEN - BUFFER].copy()
oos_df   = df_all.iloc[len(df_all) - TEST_LEN :].copy()
N_TR = len(train_df)

print("=" * 120)
print(f"  DEEP-DIVE EMPIRICAL LAB | sym={sym} | total={len(df_all)} | train={N_TR} ({train_df.index[0]}->{train_df.index[-1]})")
print(f"                         | sealed_oos={len(oos_df)} ({oos_df.index[0]}->{oos_df.index[-1]})")
print("=" * 120)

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

def sim_pure_detailed(p_buy, p_sell, p_hold, df_eval, th=0.545, friction=FRICTION):
    c = df_eval["close"].values; h = df_eval["high"].values; l = df_eval["low"].values
    idx = df_eval.index; n = len(c); in_pos = False; pt = 0; ep = 0.0; ei = 0
    trades = []; eq = 500.0; eqs = [eq]
    for i in range(n):
        if in_pos:
            if pt == 1:
                if l[i] <= ep - SL:
                    pnl = -SL - friction; eq += pnl
                    trades.append(dict(ei=ei, xi=i, et=idx[ei], xt=idx[i], side="BUY", ep=ep, xp=ep - SL,
                                       pnl=pnl, res=-1, pb=float(p_buy[ei]), ps=float(p_sell[ei]), ph=float(p_hold[ei]) if p_hold is not None else 0.0))
                    in_pos = False
                elif h[i] >= ep + TP:
                    pnl = TP - friction; eq += pnl
                    trades.append(dict(ei=ei, xi=i, et=idx[ei], xt=idx[i], side="BUY", ep=ep, xp=ep + TP,
                                       pnl=pnl, res=1, pb=float(p_buy[ei]), ps=float(p_sell[ei]), ph=float(p_hold[ei]) if p_hold is not None else 0.0))
                    in_pos = False
            else:
                if h[i] >= ep + SL:
                    pnl = -SL - friction; eq += pnl
                    trades.append(dict(ei=ei, xi=i, et=idx[ei], xt=idx[i], side="SELL", ep=ep, xp=ep + SL,
                                       pnl=pnl, res=-1, pb=float(p_buy[ei]), ps=float(p_sell[ei]), ph=float(p_hold[ei]) if p_hold is not None else 0.0))
                    in_pos = False
                elif l[i] <= ep - TP:
                    pnl = TP - friction; eq += pnl
                    trades.append(dict(ei=ei, xi=i, et=idx[ei], xt=idx[i], side="SELL", ep=ep, xp=ep - TP,
                                       pnl=pnl, res=1, pb=float(p_buy[ei]), ps=float(p_sell[ei]), ph=float(p_hold[ei]) if p_hold is not None else 0.0))
                    in_pos = False
        if not in_pos and i < n - 1:
            pb = float(p_buy[i]); ps = float(p_sell[i]); pn = float(p_hold[i]) if p_hold is not None else 0.0
            if pb >= th and pb > ps and pb > pn: in_pos = True; pt = 1; ep = c[i]; ei = i
            elif ps >= th and ps > pb and ps > pn: in_pos = True; pt = 2; ep = c[i]; ei = i
        eqs.append(eq)
    nt = len(trades)
    if nt == 0:
        return dict(trades=0, win=0, loss=0, wr=0.0, pf=0.0, pnl=0.0, dd=0.0, details=[])
    w = sum(1 for t in trades if t["res"] == 1)
    gw = sum(t["pnl"] for t in trades if t["pnl"] > 0)
    gl = abs(sum(t["pnl"] for t in trades if t["pnl"] <= 0))
    arr = np.array(eqs)
    return dict(trades=nt, win=w, loss=nt - w, wr=w / nt * 100.0,
                pf=(gw / gl if gl > 0 else 99.0), pnl=sum(t["pnl"] for t in trades),
                dd=float(np.max(np.maximum.accumulate(arr) - arr)), details=trades)

# Purged 5-Fold indices on train_df
fsz = N_TR // N_SPLITS
folds = []
for f in range(N_SPLITS):
    v0 = f * fsz; v1 = (f + 1) * fsz if f < N_SPLITS - 1 else N_TR
    parts = []
    if v0 - BUFFER > 0: parts.append(np.arange(0, v0 - BUFFER))
    if v1 + BUFFER < N_TR: parts.append(np.arange(v1 + BUFFER, N_TR))
    folds.append((np.concatenate(parts), v0, v1))
fold_slices = [(v0, v1) for _, v0, v1 in folds]
WFA_SPLITS = [(11000, 14500), (14500, 18000), (18000, 21500), (21500, len(df_all))]
y48_tr = label_tb(train_df, 48)

# ---------------------------------------------------------------------------
# BLOCK 1: FEATURE EVOLUTION BENCHMARK (61F AFML vs 65F Ref19 vs 73F Ref20 vs 79F Ref23)
# ---------------------------------------------------------------------------
print("\n[BLOCK 1] EXACT FEATURE EVOLUTION BENCHMARK (CAUSAL H48 BAG5: 61F vs 65F vs 73F vs 79F)")
print(f"  Dropped JUNK_8 ({len(FEATS_65) - (len(FEATS_CLEAN61) - 4)} cols): {sorted(list(JUNK_7 | {'BB_Pos'}))}")
print(f"  Added AFML_4   (4 cols): ['VarRatio_4_16', 'GK_Vol_Ratio', 'MTF_Trend_Align', 'VWAP_Session_Z']")
print(f"  Ref20 extra +8 : {rmp.PRO_INSTITUTIONAL_8}")
print(f"  Ref23 extra +6 : {rmp.QUANT_TRADER_FEATURES_6}")
print("-" * 120)

FEAT_SETS = [
    ("AFML_61F (Clean)",    FEATS_CLEAN61, [0.535, 0.545, 0.555]),
    ("Ref19_65F (Base65)",  FEATS_65,      [0.545, 0.555]),
    ("Ref20_73F (Pro73)",   FEATS_73,      [0.545, 0.555]),
    ("Ref23_79F (Quant79)", FEATS_79,      [0.545, 0.555]),
]

# Feature hygiene check on train_df
for name, cols, _ in FEAT_SETS:
    X_chk = train_df[cols]
    n_bin = sum(1 for c in cols if X_chk[c].nunique(dropna=True) <= 2)
    n_zero50 = sum(1 for c in cols if (X_chk[c] == 0).mean() > 0.50)
    corr = X_chk.corr().abs()
    np.fill_diagonal(corr.values, 0.0)
    n_col90 = int((corr.values >= 0.90).sum() // 2)
    print(f"  Hygiene {name:20s}: Cols={len(cols):2d} | Binary={n_bin:2d} | >50%Zero={n_zero50:2d} | Collinear(|r|>=0.90)={n_col90:2d}")
print("-" * 120)

b1_models_oos = {}
for name, cols, ths in FEAT_SETS:
    Xtr_all = train_df[cols].values
    Xoos_all = oos_df[cols].values
    pb_cv = np.zeros(N_TR); ps_cv = np.zeros(N_TR); ph_cv = np.zeros(N_TR)
    for tr_idx, v0, v1 in folds:
        pr = sum(LGBMClassifier(**{**P_SFT, "random_state": sd}).fit(Xtr_all[tr_idx], y48_tr[tr_idx]).predict_proba(Xtr_all[v0:v1]) for sd in SEEDS5) / 5.0
        ph_cv[v0:v1] = pr[:, 0]; pb_cv[v0:v1] = pr[:, 1]; ps_cv[v0:v1] = pr[:, 2]
    pr_oos = sum(LGBMClassifier(**{**P_SFT, "random_state": sd}).fit(Xtr_all, y48_tr).predict_proba(Xoos_all) for sd in SEEDS5) / 5.0
    pb_oos, ps_oos, ph_oos = pr_oos[:, 1], pr_oos[:, 2], pr_oos[:, 0]
    b1_models_oos[name] = (pb_oos, ps_oos, ph_oos, pb_cv, ps_cv, ph_cv)

    wfa_preds = []
    for cut, end_i in WFA_SPLITS:
        wtr = df_all.iloc[:cut]; wte = df_all.iloc[cut + BUFFER : end_i]
        yw = label_tb(wtr, 48)
        pw = sum(LGBMClassifier(**{**P_SFT, "random_state": sd}).fit(wtr[cols].values, yw).predict_proba(wte[cols].values) for sd in SEEDS5) / 5.0
        wfa_preds.append((pw[:, 1], pw[:, 2], pw[:, 0], wte))

    for th in ths:
        cv_tr = cv_w = cv_pos = 0; cv_pnl = 0.0; cv_fp = []
        for v0, v1 in fold_slices:
            rc = sim_pure_detailed(pb_cv[v0:v1], ps_cv[v0:v1], ph_cv[v0:v1], train_df.iloc[v0:v1], th=th)
            cv_tr += rc["trades"]; cv_w += rc["win"]; cv_pnl += rc["pnl"]
            if rc["pnl"] > 0: cv_pos += 1
            cv_fp.append(round(rc["pnl"], 1))
        cv_wr = cv_w / cv_tr * 100.0 if cv_tr else 0.0

        ro = sim_pure_detailed(pb_oos, ps_oos, ph_oos, oos_df, th=th, friction=0.35)
        ro65 = sim_pure_detailed(pb_oos, ps_oos, ph_oos, oos_df, th=th, friction=0.65)

        w_tr = w_w = w_pos = 0; w_pnl = 0.0; w_fp = []
        for wpb, wps, wph, wte in wfa_preds:
            rw = sim_pure_detailed(wpb, wps, wph, wte, th=th)
            w_tr += rw["trades"]; w_w += rw["win"]; w_pnl += rw["pnl"]
            if rw["pnl"] > 0: w_pos += 1
            w_fp.append(round(rw["pnl"], 1))
        w_wr = w_w / w_tr * 100.0 if w_tr else 0.0
        print(f"  {name:20s} th={th:.3f} | CV: {cv_tr:3d}tr WR={cv_wr:5.1f}% Net=${cv_pnl:+6.1f} F+={cv_pos}/5 | OOS: {ro['trades']:2d}tr WR={ro['wr']:5.1f}% PF={ro['pf']:4.2f} Net=${ro['pnl']:+6.2f} (F.65=${ro65['pnl']:+5.1f}) | WFA={w_pos}/4 {w_fp} WR={w_wr:5.1f}% Net=${w_pnl:+6.1f}")

# ---------------------------------------------------------------------------
# BLOCK 2: RULE-BASED EAs ("ChatGPT If-Else Bot") vs CAUSAL AI ML
# ---------------------------------------------------------------------------
print("\n[BLOCK 2] RULE-BASED EAs vs CAUSAL AI ML (PURE TP=$8.50 / SL=$6.50 / FRIC=$0.35)")
def gen_rule_probs(df_sub, rule_name):
    n = len(df_sub); pb = np.zeros(n); ps = np.zeros(n); ph = np.ones(n) * 0.5
    if rule_name == "RuleEA1_EMA_RSI_ADX":
        buy = (df_sub["EMA_21_Dist_ATR"] > 0.15) & (df_sub["EMA_50_Dist_ATR"] > 0.25) & (df_sub["RSI_14"] >= 38) & (df_sub["RSI_14"] <= 62) & (df_sub["ADX_14"] >= 20) & (df_sub["XAU_Return_1"] > 0)
        sell = (df_sub["EMA_21_Dist_ATR"] < -0.15) & (df_sub["EMA_50_Dist_ATR"] < -0.25) & (df_sub["RSI_14"] >= 38) & (df_sub["RSI_14"] <= 62) & (df_sub["ADX_14"] >= 20) & (df_sub["XAU_Return_1"] < 0)
    elif rule_name == "RuleEA2_SMC_MTF_DXY":
        buy = (df_sub["Trend_H4_Bull"] > 0) & (df_sub["H1_Trend_Strength"] > 0.15) & ((df_sub["Dist_Support"] < 1.3) | (df_sub["Dist_Active_OB_Bull"] < 1.5) | (df_sub["Sweep_Rej_Bull_Score"] > 0.25)) & (df_sub["DXY_Return_3"] <= 0.0) & (df_sub["ADX_14"] >= 18)
        sell = (df_sub["Trend_H4_Bull"] < 0) & (df_sub["H1_Trend_Strength"] < -0.15) & ((df_sub["Dist_Resistance"] < 1.3) | (df_sub["Dist_Active_OB_Bear"] < 1.5) | (df_sub["Sweep_Rej_Bear_Score"] > 0.25)) & (df_sub["DXY_Return_3"] >= 0.0) & (df_sub["ADX_14"] >= 18)
    elif rule_name == "RuleEA3_VWAP_Breakout":
        buy = (df_sub["VWAP_Session_Z"] > 0.8) & (df_sub["VWAP_Session_Z"] < 2.2) & (df_sub["Volume_Ratio"] > 1.2) & (df_sub["ADX_14"] >= 22) & (df_sub["Trend_H1_Bull"] > 0)
        sell = (df_sub["VWAP_Session_Z"] < -0.8) & (df_sub["VWAP_Session_Z"] > -2.2) & (df_sub["Volume_Ratio"] > 1.2) & (df_sub["ADX_14"] >= 22) & (df_sub["Trend_H1_Bull"] < 0)
    pb[buy.values] = 0.80; ps[buy.values] = 0.05; ph[buy.values] = 0.15
    ps[sell.values] = 0.80; pb[sell.values] = 0.05; ph[sell.values] = 0.15
    return pb, ps, ph

for rname in ["RuleEA1_EMA_RSI_ADX", "RuleEA2_SMC_MTF_DXY", "RuleEA3_VWAP_Breakout"]:
    # Evaluate across exact 5 train slices, Sealed OOS, and 4 WFA windows
    tr_tr = tr_w = tr_pos = 0; tr_pnl = 0.0
    for v0, v1 in fold_slices:
        sl_df = train_df.iloc[v0:v1]
        pb, ps, ph = gen_rule_probs(sl_df, rname)
        r = sim_pure_detailed(pb, ps, ph, sl_df, th=0.50)
        tr_tr += r["trades"]; tr_w += r["win"]; tr_pnl += r["pnl"]
        if r["pnl"] > 0: tr_pos += 1
    pbo, pso, pho = gen_rule_probs(oos_df, rname)
    ro = sim_pure_detailed(pbo, pso, pho, oos_df, th=0.50)
    w_tr = w_w = w_pos = 0; w_pnl = 0.0; w_fp = []
    for cut, end_i in WFA_SPLITS:
        wte = df_all.iloc[cut + BUFFER : end_i]
        wpb, wps, wph = gen_rule_probs(wte, rname)
        rw = sim_pure_detailed(wpb, wps, wph, wte, th=0.50)
        w_tr += rw["trades"]; w_w += rw["win"]; w_pnl += rw["pnl"]
        if rw["pnl"] > 0: w_pos += 1
        w_fp.append(round(rw["pnl"], 1))
    print(f"  {rname:22s} | Train5: {tr_tr:4d}tr WR={tr_w/tr_tr*100 if tr_tr else 0:5.1f}% Net=${tr_pnl:+7.1f} F+={tr_pos}/5 | OOS: {ro['trades']:3d}tr WR={ro['wr']:5.1f}% PF={ro['pf']:4.2f} Net=${ro['pnl']:+7.2f} DD=${ro['dd']:6.2f} | WFA={w_pos}/4 {w_fp} Net=${w_pnl:+7.1f}")

# ---------------------------------------------------------------------------
# BLOCK 3: EXCURSION REALITY CHECK (5-CANDLE vs 48-CANDLE) & LOSS FORENSICS
# ---------------------------------------------------------------------------
print("\n[BLOCK 3] GOLD M15 EXCURSION STATS + LOSS FORENSICS ('KEJILAT SL' vs 'SALAH ARAH') + SAMPLE TRADES")
c_all = df_all["close"].values; h_all = df_all["high"].values; l_all = df_all["low"].values
n_all = len(c_all)

def excursion_stats(hor):
    mfe_max = np.zeros(n_all - hor)
    buy_tp_first = 0; sell_tp_first = 0; either_touch_850 = 0
    for i in range(n_all - hor):
        c0 = c_all[i]
        hs = h_all[i+1 : i+1+hor]; ls = l_all[i+1 : i+1+hor]
        up_max = np.max(hs) - c0; dn_max = c0 - np.min(ls)
        mfe_max[i] = max(up_max, dn_max)
        if mfe_max[i] >= TP: either_touch_850 += 1
        # Check TP first vs SL first
        bh = 0
        for s in range(hor):
            if ls[s] <= c0 - SL: bh = -1; break
            if hs[s] >= c0 + TP: bh = 1; break
        sh = 0
        for s in range(hor):
            if hs[s] >= c0 + SL: sh = -1; break
            if ls[s] <= c0 - TP: sh = 1; break
        if bh == 1: buy_tp_first += 1
        if sh == 1: sell_tp_first += 1
    tot = n_all - hor
    print(f"  Horizon={hor:2d} bars ({hor*15:3d}m={hor*0.25:4.1f}h) | Med MaxMove=${np.median(mfe_max):.2f} | P75=${np.percentile(mfe_max,75):.2f} | P90=${np.percentile(mfe_max,90):.2f} | Touch >=$8.50 (any): {either_touch_850/tot*100:5.1f}% | Buy TP-first={buy_tp_first/tot*100:5.1f}% | Sell TP-first={sell_tp_first/tot*100:5.1f}% | Either Clean TP-first~={(buy_tp_first+sell_tp_first)/tot*100:5.1f}%")

excursion_stats(5)
excursion_stats(16)
excursion_stats(48)

# Forensic Loss Anatomy on AFML_61F at th=0.525 (Train CV & Sealed OOS) and th=0.545 (OOS)
pb_61_o, ps_61_o, ph_61_o, pb_61_cv, ps_61_cv, ph_61_cv = b1_models_oos["AFML_61F (Clean)"]

def audit_losses(df_eval, pb, ps, ph, th, tag):
    res = sim_pure_detailed(pb, ps, ph, df_eval, th=th, friction=0.35)
    c = df_eval["close"].values; h = df_eval["high"].values; l = df_eval["low"].values
    trades = res["details"]
    losses = [t for t in trades if t["res"] == -1]
    wins   = [t for t in trades if t["res"] == 1]
    swept_then_tp48 = 0; swept_then_tp96 = 0; true_wrong = 0; hold_bars_loss = []; hold_bars_win = []
    win_mae = []
    for t in wins:
        ei, xi, ep, side = t["ei"], t["xi"], t["ep"], t["side"]
        hold_bars_win.append(xi - ei)
        if side == "BUY": win_mae.append(ep - np.min(l[ei+1 : xi+1]))
        else: win_mae.append(np.max(h[ei+1 : xi+1]) - ep)
    enriched_losses = []
    for t in losses:
        ei, xi, ep, side = t["ei"], t["xi"], t["ep"], t["side"]
        hold_bars_loss.append(xi - ei)
        e48 = min(len(df_eval), ei + 49)
        e96 = min(len(df_eval), ei + 97)
        if side == "BUY":
            mfe48 = np.max(h[xi : e48]) - ep if xi < e48 else -SL
            mfe96 = np.max(h[xi : e96]) - ep if xi < e96 else -SL
        else:
            mfe48 = ep - np.min(l[xi : e48]) if xi < e48 else -SL
            mfe96 = ep - np.min(l[xi : e96]) if xi < e96 else -SL
        hit48 = mfe48 >= TP; hit96 = mfe96 >= TP
        if hit48: swept_then_tp48 += 1
        if hit96: swept_then_tp96 += 1
        else: true_wrong += 1
        enriched_losses.append((t, mfe48, mfe96, hit48, hit96))
    nl = len(losses)
    print(f"  {tag:24s} | Total={res['trades']} ({len(wins)}W/{nl}L WR={res['wr']:.1f}%) | AvgHold: Win={np.mean(hold_bars_win) if wins else 0:.1f}b Loss={np.mean(hold_bars_loss) if losses else 0:.1f}b | Win MAE Med=${np.median(win_mae) if wins else 0:.2f}")
    if nl:
        print(f"     -> Of {nl} Losses: Kejilat SL lalu akhirnya sentuh TP (+$8.50) dlm 12h (48b) = {swept_then_tp48} ({swept_then_tp48/nl*100:.1f}%), dlm 24h (96b) = {swept_then_tp96} ({swept_then_tp96/nl*100:.1f}%), Salah Arah Murni = {true_wrong} ({true_wrong/nl*100:.1f}%)")
    return res, wins, enriched_losses

print("-" * 120)
audit_losses(train_df, pb_61_cv, ps_61_cv, ph_61_cv, 0.525, "TrainCV_AFML61_525")
audit_losses(oos_df, pb_61_o, ps_61_o, ph_61_o, 0.525, "SealedOOS_AFML61_525")
res_oos545, wins545, losses545 = audit_losses(oos_df, pb_61_o, ps_61_o, ph_61_o, 0.545, "SealedOOS_AFML61_545")

# Print concrete Sample Real OOS Losing & Winning Trades
print("\n  CONCRETE OOS TRADE CASE STUDIES (AFML_61F th=0.545 — Real Features at Entry Bar):")
def show_trade_row(tag, t, mfe48=None):
    row = oos_df.iloc[t["ei"]]
    pr_val = t["pb"] if t["side"] == "BUY" else t["ps"]
    extra = f" | PostSL_MFE12h=${mfe48:+.2f}" if mfe48 is not None else ""
    print(f"    {tag:14s} | {str(t['et'])[:16]} -> {str(t['xt'])[:16]} ({t['xi']-t['ei']:2d}b) | {t['side']:4s} @ {t['ep']:7.2f} -> {t['xp']:7.2f} (${t['pnl']:+5.2f}) | p={pr_val:.3f} ADX={row['ADX_14']:4.1f} ER12={row['Kaufman_ER_12']:.2f} H4={row['Trend_H4_Bull']:+4.1f} H1={row['H1_Trend_Strength']:+5.2f} DXY3={row['DXY_Return_3']:+.4f} VWAP_Z={row['VWAP_Session_Z']:+5.2f} GK_Vol={row['GK_Vol_Ratio']:.2f}{extra}")

for idx_w, tw in enumerate(wins545[:3]):
    show_trade_row(f"WIN_SAMPLE_{idx_w+1}", tw)
for idx_l, (tl, m48, m96, h48, h96) in enumerate(losses545[:6]):
    kind_s = "SL_SWEEP_48b" if h48 else ("SL_SWEEP_96b" if h96 else "WRONG_DIR")
    show_trade_row(f"LOSS_{idx_l+1}({kind_s[:6]})", tl, m48)

# ---------------------------------------------------------------------------
# BLOCK 4: ACTIVE THRESHOLD FRONTIER + 10-DUMMY VERIFICATION (NO OOS TUNING!)
# ---------------------------------------------------------------------------
print("\n[BLOCK 4] ACTIVE THRESHOLD FRONTIER (InModel_Solved61 & Blend_70LGBM_30ET) + 10 DUMMY CHECK")
X61_tr = train_df[FEATS_CLEAN61].values
X61_oos = oos_df[FEATS_CLEAN61].values
ax_tr = train_df["ADX_14"].values; ex_tr = train_df["Kaufman_ER_12"].values
wk_tr = (ax_tr < 18.0) | (ex_tr < 0.15); vd_tr = (ax_tr < 18.0) & (ex_tr < 0.15)
y_ins_tr = np.where(vd_tr, 0, y48_tr)
w_ins_tr = np.where(wk_tr & (y_ins_tr == 0), 1.8, 1.0)

pb_in_cv = np.zeros(N_TR); ps_in_cv = np.zeros(N_TR); ph_in_cv = np.zeros(N_TR)
pb_bl_cv = np.zeros(N_TR); ps_bl_cv = np.zeros(N_TR); ph_bl_cv = np.zeros(N_TR)
for tr_idx, v0, v1 in folds:
    # InModel_Solved61
    pi = sum(LGBMClassifier(**{**P_SFT, "random_state": sd}).fit(X61_tr[tr_idx], y_ins_tr[tr_idx], sample_weight=w_ins_tr[tr_idx]).predict_proba(X61_tr[v0:v1]) for sd in SEEDS5) / 5.0
    ph_in_cv[v0:v1] = pi[:, 0]; pb_in_cv[v0:v1] = pi[:, 1]; ps_in_cv[v0:v1] = pi[:, 2]
    # ExtraTrees (LGBM already computed in pb_61_cv)
    pe = sum(ExtraTreesClassifier(n_estimators=240, max_depth=8, min_samples_leaf=80, max_features=0.45, random_state=sd, n_jobs=-1)
             .fit(X61_tr[tr_idx], y48_tr[tr_idx]).predict_proba(X61_tr[v0:v1]) for sd in SEEDS3) / 3.0
    pb_bl_cv[v0:v1] = 0.70 * pb_61_cv[v0:v1] + 0.30 * (pe[:, 1] + 0.06)
    ps_bl_cv[v0:v1] = 0.70 * ps_61_cv[v0:v1] + 0.30 * (pe[:, 2] + 0.06)
    ph_bl_cv[v0:v1] = 0.70 * ph_61_cv[v0:v1] + 0.30 * (pe[:, 0] - 0.12)

days_tr = (train_df.index[-1] - train_df.index[0]).total_seconds() / 86400.0
print(f"  Train CV Active Frontier (span={days_tr:.1f} days ~ {days_tr/30.4:.1f} mo; OOS span={(oos_df.index[-1]-oos_df.index[0]).total_seconds()/86400.0:.1f} days):")
for mtag, pbc, psc, phc in [
    ("AFML61_LGBM5",      pb_61_cv, ps_61_cv, ph_61_cv),
    ("InModel_Solved61",  pb_in_cv, ps_in_cv, ph_in_cv),
    ("Blend_70LGBM_30ET", pb_bl_cv, ps_bl_cv, ph_bl_cv),
]:
    for th in [0.515, 0.525, 0.535, 0.545, 0.555]:
        tr = w = posf = 0; pnl = 0.0; fp = []
        for v0, v1 in fold_slices:
            r = sim_pure_detailed(pbc[v0:v1], psc[v0:v1], phc[v0:v1], train_df.iloc[v0:v1], th=th)
            tr += r["trades"]; w += r["win"]; pnl += r["pnl"]
            if r["pnl"] > 0: posf += 1
            fp.append(round(r["pnl"], 0))
        wr = w / tr * 100.0 if tr else 0.0
        d100 = days_tr / tr * 100.0 if tr else 999.0
        print(f"    {mtag:18s} th={th:.3f} | CV={tr:3d}tr (100tr/{d100:5.1f}d) WR={wr:5.1f}% Net=${pnl:+6.1f} F+={posf}/5 {fp}")

# Fit Locked OOS & WFA & 10-Dummy for InModel_Solved61 and Blend_70LGBM_30ET at Active(0.515/0.535) & Sniper(0.545/0.555)
in_models = [LGBMClassifier(**{**P_SFT, "random_state": sd}).fit(X61_tr, y_ins_tr, sample_weight=w_ins_tr) for sd in SEEDS5]
lg_models = [LGBMClassifier(**{**P_SFT, "random_state": sd}).fit(X61_tr, y48_tr) for sd in SEEDS5]
et_models = [ExtraTreesClassifier(n_estimators=240, max_depth=8, min_samples_leaf=80, max_features=0.45, random_state=sd, n_jobs=-1).fit(X61_tr, y48_tr) for sd in SEEDS3]

def pred_locked(tag, df_t):
    X = df_t[FEATS_CLEAN61].values
    if tag == "InModel":
        p = sum(m.predict_proba(X) for m in in_models) / len(in_models)
        return p[:, 1], p[:, 2], p[:, 0]
    else:
        pl = sum(m.predict_proba(X) for m in lg_models) / len(lg_models)
        pe = sum(m.predict_proba(X) for m in et_models) / len(et_models)
        return 0.70 * pl[:, 1] + 0.30 * (pe[:, 1] + 0.06), 0.70 * pl[:, 2] + 0.30 * (pe[:, 2] + 0.06), 0.70 * pl[:, 0] + 0.30 * (pe[:, 0] - 0.12)

print("-" * 120)
print("  SEALED OOS & 4-FOLD WFA AT ACTIVE & SNIPER THRESHOLDS:")
# Precompute WFA probs once per model family
wfa_cache = {"InModel": [], "Blend": []}
for cut, end_i in WFA_SPLITS:
    wtr = df_all.iloc[:cut]; wte = df_all.iloc[cut + BUFFER : end_i]
    yw = label_tb(wtr, 48); Xw_tr = wtr[FEATS_CLEAN61].values; Xw_te = wte[FEATS_CLEAN61].values
    axw = wtr["ADX_14"].values; exw = wtr["Kaufman_ER_12"].values
    wkw = (axw < 18.0) | (exw < 0.15); vdw = (axw < 18.0) & (exw < 0.15)
    yiw = np.where(vdw, 0, yw); wiw = np.where(wkw & (yiw == 0), 1.8, 1.0)
    pi = sum(LGBMClassifier(**{**P_SFT, "random_state": sd}).fit(Xw_tr, yiw, sample_weight=wiw).predict_proba(Xw_te) for sd in SEEDS5) / 5.0
    pl = sum(LGBMClassifier(**{**P_SFT, "random_state": sd}).fit(Xw_tr, yw).predict_proba(Xw_te) for sd in SEEDS5) / 5.0
    pe = sum(ExtraTreesClassifier(n_estimators=240, max_depth=8, min_samples_leaf=80, max_features=0.45, random_state=sd, n_jobs=-1).fit(Xw_tr, yw).predict_proba(Xw_te) for sd in SEEDS3) / 3.0
    wfa_cache["InModel"].append((pi[:, 1], pi[:, 2], pi[:, 0], wte))
    wfa_cache["Blend"].append((0.70*pl[:, 1]+0.30*(pe[:, 1]+0.06), 0.70*pl[:, 2]+0.30*(pe[:, 2]+0.06), 0.70*pl[:, 0]+0.30*(pe[:, 0]-0.12), wte))

oos_days = (oos_df.index[-1] - oos_df.index[0]).total_seconds() / 86400.0
for fam, th_list in [("InModel", [0.515, 0.535, 0.545]), ("Blend", [0.515, 0.535, 0.555])]:
    pbo, pso, pho = pred_locked(fam, oos_df)
    for th in th_list:
        ro = sim_pure_detailed(pbo, pso, pho, oos_df, th=th, friction=0.35)
        d100 = oos_days / ro["trades"] * 100.0 if ro["trades"] else 999.0
        wt = ww = wpos = 0; wpnl = 0.0; wfp = []
        for wpb, wps, wph, wte in wfa_cache[fam]:
            rw = sim_pure_detailed(wpb, wps, wph, wte, th=th)
            wt += rw["trades"]; ww += rw["win"]; wpnl += rw["pnl"]
            if rw["pnl"] > 0: wpos += 1
            wfp.append(round(rw["pnl"], 1))
        print(f"    {fam:8s} th={th:.3f} | OOS: {ro['trades']:3d}tr (100tr/{d100:5.1f}d) {ro['win']}W/{ro['loss']}L WR={ro['wr']:5.1f}% PF={ro['pf']:4.2f} Net=${ro['pnl']:+6.2f} DD=${ro['dd']:5.2f} | WFA={wpos}/4 {wfp} Agg={wt}tr WR={ww/wt*100 if wt else 0:5.1f}% Net=${wpnl:+6.1f}")

# 10 Dummy Scenarios on InModel_Solved61_545, Blend_70LGBM_30ET_555, Blend_535, and RuleEA2_SMC_MTF_DXY
df_m15_tr = df_m15.loc[:train_df.index[-1]]
df_dxy_tr = df_dxy.loc[:train_df.index[-1]]

def make_dummy(scenario_id, seed, n_bars=5000):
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
        block = 48
        if scenario_id in ("D01_Best_StrongBull", "D02_Best_StrongBear", "D08_Hard_WhipsawTrap"):
            cand_starts = np.arange(1, n - block - 1, 12)
            scores = np.array([(c[st + block - 1] - c[st]) for st in cand_starts])
            abs_path = np.array([np.sum(np.abs(np.diff(c[st : st + block]))) for st in cand_starts])
            ers = np.abs(scores) / np.maximum(abs_path, 1e-6)
            if scenario_id == "D01_Best_StrongBull": pool = cand_starts[scores > np.percentile(scores, 68)]
            elif scenario_id == "D02_Best_StrongBear": pool = cand_starts[scores < np.percentile(scores, 32)]
            else: pool = cand_starts[ers < np.percentile(ers, 30)]
        else:
            pool = np.arange(1, n - block - 1)
        if scenario_id == "D03_Good_CalmSmoothTrend":    vol_mult, wick_mult, drift, fric, block = 0.80, 0.65, 0.08, 0.35, 64
        elif scenario_id == "D04_Good_VolatileBreakout": vol_mult, wick_mult, drift, fric, block = 1.25, 1.10, 0.00, 0.35, 48
        elif scenario_id == "D07_Hard_LowLiqAsiaChop":   vol_mult, wick_mult, drift, fric, block = 0.55, 0.70, 0.00, 0.40, 24
        elif scenario_id == "D08_Hard_WhipsawTrap":      vol_mult, wick_mult, drift, fric, block = 1.15, 1.65, 0.00, 0.45, 24
        elif scenario_id == "D09_Stress_SpreadWickShock":vol_mult, wick_mult, drift, fric, block = 1.10, 2.10, 0.00, 0.85, 48
        else: vol_mult, wick_mult, drift, fric = 1.00, 1.00, (0.06 if scenario_id=="D01_Best_StrongBull" else (-0.06 if scenario_id=="D02_Best_StrongBear" else 0.0)), 0.35
        starts = rng.choice(pool, size=n_bars // block + 2, replace=True)
        cur_p = float(c[starts[0] - 1]); cur_d = float(dc_s[starts[0] - 1])
        o_l, h_l, l_l, c_l, v_l, d_l = [], [], [], [], [], []
        for st in starts:
            for j in range(st, min(st + block, n - 1)):
                do = (o[j] - c[j-1]) * vol_mult; dc = (c[j] - o[j]) * vol_mult + drift
                dh = (h[j] - max(o[j], c[j])) * wick_mult; dl = (min(o[j], c[j]) - l[j]) * wick_mult
                no = cur_p + do; nc = max(1000.0, no + dc)
                nh = max(no, nc) + max(0.0, dh); nl = min(no, nc) - max(0.0, dl)
                o_l.append(no); h_l.append(nh); l_l.append(nl); c_l.append(nc); v_l.append(int(v[j]))
                cur_p = nc
                d_step = (dc_s[j] - dc_s[j-1]) - (0.004 * np.sign(drift) if drift != 0 else 0.0)
                cur_d = max(70.0, cur_d + d_step); d_l.append(cur_d)
        oo, hh, ll, cc, vv, dd = np.array(o_l[:n_bars]), np.array(h_l[:n_bars]), np.array(l_l[:n_bars]), np.array(c_l[:n_bars]), np.array(v_l[:n_bars]), np.array(d_l[:n_bars])
    idx = pd.date_range("2026-08-01 00:00:00", periods=n_bars, freq="15min")
    sm15 = pd.DataFrame({"open": oo, "high": hh, "low": ll, "close": cc, "tick_volume": vv, "spread": 20, "real_volume": 0}, index=idx)
    sh1  = sm15.resample("1h").agg({"open": "first", "high": "max", "low": "min", "close": "last", "tick_volume": "sum"}).dropna()
    sh4  = sm15.resample("4h").agg({"open": "first", "high": "max", "low": "min", "close": "last", "tick_volume": "sum"}).dropna()
    sdxy = pd.DataFrame({"open": dd, "high": dd, "low": dd, "close": dd, "tick_volume": 100}, index=idx)
    return extract_all(sm15, sh1, sh4, sdxy).iloc[-4000:], fric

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
dummy_cache = [(nm, *make_dummy(nm, sd)) for nm, sd in SCENARIOS]

print("\n  10 CAUSAL DUMMY REGIMES (RuleEA2 vs Blend_70LGBM_30ET vs InModel_Solved61):")
for model_lbl, mode, th in [
    ("RuleEA2_SMC_MTF_DXY",   "rule2",   0.500),
    ("InModel_Solved61_545",  "InModel", 0.545),
    ("Blend_70LGBM_30ET_555", "Blend",   0.555),
    ("Blend_70LGBM_30ET_535", "Blend",   0.535),
]:
    pos_r = 0; pnls_r = []; wrs_r = []; d10_r = None
    lines = []
    for sc_name, fdf, sc_fric in dummy_cache:
        if mode == "rule2": pb, ps, ph = gen_rule_probs(fdf, "RuleEA2_SMC_MTF_DXY")
        else: pb, ps, ph = pred_locked(mode, fdf)
        r = sim_pure_detailed(pb, ps, ph, fdf, th=th, friction=sc_fric)
        if sc_name == "D10_Worst_Brownian999":
            d10_r = r
        else:
            if r["pnl"] > 0: pos_r += 1
            pnls_r.append(r["pnl"]); wrs_r.append(r["wr"])
        lines.append(f"      {sc_name:28s}: {r['trades']:3d}tr WR={r['wr']:5.1f}% Net=${r['pnl']:+7.2f} DD=${r['dd']:5.2f}")
    print(f"    [{model_lbl}] => D01..D09: {pos_r}/9+ | AvgWR={np.mean(wrs_r):5.1f}% | MeanNet=${np.mean(pnls_r):+6.2f} | Worst=${min(pnls_r):+6.2f} | D10_Brownian={d10_r['trades']}tr ${d10_r['pnl']:+.2f}")
    for ln in lines:
        print(ln)

print(f"\nCOMPLETED DEEP-DIVE LAB IN {time.time() - t_start:.1f}s")

