"""
Fast Follow-Up Verification (~45s):
  1. Realistic scaled RuleEA2 (SMC + H1/H4 MTF + DXY) + RuleEA4 (Mean-Reversion BB+RSI+Sweep)
     across Train5, Sealed OOS, 4-Fold WFA, and 10 Causal Dummy Regimes.
  2. Print exact unrounded HTF & SMC features for WIN_SAMPLE_1 vs LOSS_2 pair.
  3. Complete 5-Stability checks (CPCV 15-path + Seed Dispersion + Friction Stress)
     for AFML_61F_545, InModel_Solved61 (0.535, 0.545), and Blend_70LGBM_30ET (0.535, 0.555).
ZERO production edits.
"""
import os, sys, time, itertools, warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE)

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
from sklearn.ensemble import ExtraTreesClassifier
import real_macro_pipeline as rmp

TP = 8.50; SL = 6.50; FRICTION = 0.35
TEST_LEN = 5000; BUFFER = 96
SEEDS5 = (11, 22, 33, 42, 77)
SEEDS3 = (11, 42, 77)
P_SFT = dict(objective="multiclass", num_class=3, n_estimators=360, learning_rate=0.018,
             max_depth=4, num_leaves=12, min_child_samples=120, subsample=0.75, subsample_freq=1,
             colsample_bytree=0.55, reg_alpha=2.0, reg_lambda=10.0, min_split_gain=0.02, n_jobs=-1, verbose=-1)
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

JUNK_7 = {"Session_Asia", "ATR_14", "Macro_Post_Event_Decay", "Struct_Trend_Score", "H1_EMA50_Slope", "BB_Bandwidth", "Overextension_EMA9"}
FEATS_65 = list(rmp.FEATS_SKRIPSI_65)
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
    for col in set(FEATS_65) | set(FEATS_CLEAN61) | {"Kaufman_ER_12"}:
        base[col] = base[col].replace([np.inf, -np.inf], np.nan).fillna(0.0)
    return base

df_all = extract_all(df_m15, df_h1, df_h4, df_dxy)
train_df = df_all.iloc[: len(df_all) - TEST_LEN - BUFFER].copy()
oos_df   = df_all.iloc[len(df_all) - TEST_LEN :].copy()

def sim_pure(p_buy, p_sell, p_hold, df_eval, th=0.545, friction=FRICTION):
    c = df_eval["close"].values; h = df_eval["high"].values; l = df_eval["low"].values
    n = len(c); in_pos = False; pt = 0; ep = 0.0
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
    if nt == 0: return dict(trades=0, win=0, loss=0, wr=0.0, pf=0.0, pnl=0.0, dd=0.0)
    w = sum(1 for t in trades if t[1] == 1)
    gw = sum(t[0] for t in trades if t[0] > 0); gl = abs(sum(t[0] for t in trades if t[0] <= 0))
    arr = np.array(eqs)
    return dict(trades=nt, win=w, loss=nt - w, wr=w / nt * 100.0, pf=(gw / gl if gl > 0 else 99.0),
                pnl=sum(t[0] for t in trades), dd=float(np.max(np.maximum.accumulate(arr) - arr)))

# 1. Inspect actual feature quantiles for SMC/MTF/DXY
print("[1] ACTUAL TRAIN FEATURE DISTRIBUTIONS (to calibrate realistic RuleEA2 thresholds):")
for col in ["Trend_H4_Bull", "H1_Trend_Strength", "Dist_Support", "Dist_Active_OB_Bull", "Sweep_Rej_Bull_Score", "DXY_Return_3"]:
    s = train_df[col]
    print(f"  {col:22s}: p10={s.quantile(0.10):+.5f} p25={s.quantile(0.25):+.5f} med={s.median():+.5f} p75={s.quantile(0.75):+.5f} p90={s.quantile(0.90):+.5f}")

# Print pair WIN_SAMPLE_1 vs LOSS_2 unrounded features if timestamps exist in oos_df
print("\n[2] UNROUNDED FEATURE COMPARISON FOR IDENTICAL SETUP PAIR (2026-09-09 23:00 vs 2026-09-10 00:30):")
for ts_s in ["2026-09-09 23:00:00", "2026-09-10 00:30:00"]:
    ts = pd.Timestamp(ts_s)
    if ts in df_all.index:
        r = df_all.loc[ts]
        print(f"  {ts_s} | c={r['close']:.2f} ADX={r['ADX_14']:.1f} ER12={r['Kaufman_ER_12']:.3f} H4={r['Trend_H4_Bull']:+.5f} H1={r['H1_Trend_Strength']:+.5f} DistSup={r['Dist_Support']:.5f} DistRes={r['Dist_Resistance']:.5f} OB_Bear={r['Dist_Active_OB_Bear']:.3f} SweepBear={r['Sweep_Rej_Bear_Score']:.3f} VWAP_Z={r['VWAP_Session_Z']:+.3f} DXY3={r['DXY_Return_3']:+.5f}")

# 2. Realistic Well-Scaled RuleEAs
def rule_signals(df_sub, name):
    n = len(df_sub); pb = np.zeros(n); ps = np.zeros(n); ph = np.ones(n) * 0.5
    if name == "RuleEA2_SMC_MTF_DXY":
        # Trend H4 & H1 aligned (>0.0005 ~ $2 EMA20-50 spread), price pulled back near Support/OB or liquidity sweep, DXY opposing, ADX>=18
        buy = (df_sub["Trend_H4_Bull"] > 0.0003) & (df_sub["H1_Trend_Strength"] > 0.0002) & ((df_sub["Dist_Support"] < 0.0035) | (df_sub["Dist_Active_OB_Bull"] < 1.5) | (df_sub["Sweep_Rej_Bull_Score"] > 0.15)) & (df_sub["DXY_Return_3"] <= 0.0) & (df_sub["ADX_14"] >= 18.0)
        sell = (df_sub["Trend_H4_Bull"] < -0.0003) & (df_sub["H1_Trend_Strength"] < -0.0002) & ((df_sub["Dist_Resistance"] < 0.0035) | (df_sub["Dist_Active_OB_Bear"] < 1.5) | (df_sub["Sweep_Rej_Bear_Score"] > 0.15)) & (df_sub["DXY_Return_3"] >= 0.0) & (df_sub["ADX_14"] >= 18.0)
    elif name == "RuleEA2b_StrictSniper":
        buy = (df_sub["Trend_H4_Bull"] > 0.0010) & (df_sub["H1_Trend_Strength"] > 0.0008) & (df_sub["Dist_Active_OB_Bull"] < 1.2) & (df_sub["DXY_Return_3"] < -0.0002) & (df_sub["ADX_14"] >= 20.0) & (df_sub["RSI_14"] < 60.0)
        sell = (df_sub["Trend_H4_Bull"] < -0.0010) & (df_sub["H1_Trend_Strength"] < -0.0008) & (df_sub["Dist_Active_OB_Bear"] < 1.2) & (df_sub["DXY_Return_3"] > 0.0002) & (df_sub["ADX_14"] >= 20.0) & (df_sub["RSI_14"] > 40.0)
    elif name == "RuleEA4_BB_RSI_Rev":
        buy = (df_sub["BB_Pos"] < 0.15) & (df_sub["RSI_14"] < 35.0) & (df_sub["Dist_Support"] < 0.0025) & (df_sub["ADX_14"] < 28.0)
        sell = (df_sub["BB_Pos"] > 0.85) & (df_sub["RSI_14"] > 65.0) & (df_sub["Dist_Resistance"] < 0.0025) & (df_sub["ADX_14"] < 28.0)
    pb[buy.values] = 0.8; ps[buy.values] = 0.05; ph[buy.values] = 0.15
    ps[sell.values] = 0.8; pb[sell.values] = 0.05; ph[sell.values] = 0.15
    return pb, ps, ph

fsz = len(train_df) // 5
fold_slices = [(f * fsz, (f + 1) * fsz if f < 4 else len(train_df)) for f in range(5)]
WFA_SPLITS = [(11000, 14500), (14500, 18000), (18000, 21500), (21500, len(df_all))]

print("\n[3] WELL-SCALED RULE-BASED EAs vs CAUSAL ML:")
for rname in ["RuleEA2_SMC_MTF_DXY", "RuleEA2b_StrictSniper", "RuleEA4_BB_RSI_Rev"]:
    tr_t = tr_w = tr_p = 0; tr_net = 0.0
    for v0, v1 in fold_slices:
        sl = train_df.iloc[v0:v1]
        pb, ps, ph = rule_signals(sl, rname)
        r = sim_pure(pb, ps, ph, sl, th=0.50)
        tr_t += r["trades"]; tr_w += r["win"]; tr_net += r["pnl"]
        if r["pnl"] > 0: tr_p += 1
    pbo, pso, pho = rule_signals(oos_df, rname)
    ro = sim_pure(pbo, pso, pho, oos_df, th=0.50)
    wt = ww = wp = 0; wn = 0.0; wfp = []
    for cut, end_i in WFA_SPLITS:
        wte = df_all.iloc[cut + BUFFER : end_i]
        wpb, wps, wph = rule_signals(wte, rname)
        rw = sim_pure(wpb, wps, wph, wte, th=0.50)
        wt += rw["trades"]; ww += rw["win"]; wn += rw["pnl"]
        if rw["pnl"] > 0: wp += 1
        wfp.append(round(rw["pnl"], 1))
    print(f"  {rname:22s} | Train5: {tr_t:4d}tr WR={tr_w/tr_t*100 if tr_t else 0:5.1f}% Net=${tr_net:+7.1f} F+={tr_p}/5 | OOS: {ro['trades']:3d}tr WR={ro['wr']:5.1f}% PF={ro['pf']:4.2f} Net=${ro['pnl']:+7.2f} DD=${ro['dd']:6.2f} | WFA={wp}/4 {wfp} Net=${wn:+7.1f}")

# 3. 10 Dummy Check for realistic RuleEA2_SMC_MTF_DXY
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
        rets = rng.normal(0.0, np.std(np.diff(c)), size=n_bars); dre = rng.normal(0.0, np.std(np.diff(dc_s)), size=n_bars)
        hl_s = np.abs(rng.normal(0.0, np.median(h - l), size=n_bars))
        oo[0] = float(c[-TEST_LEN]); cc[0] = oo[0] + rets[0]; hh[0] = max(oo[0], cc[0]) + hl_s[0]*0.3; ll[0] = min(oo[0], cc[0]) - hl_s[0]*0.3
        dd[0] = float(dc_s[-TEST_LEN]); vv[:] = int(np.median(v))
        for i in range(1, n_bars):
            oo[i] = cc[i-1]; cc[i] = oo[i] + rets[i]; hh[i] = max(oo[i], cc[i]) + hl_s[i]*0.35; ll[i] = min(oo[i], cc[i]) - hl_s[i]*0.35; dd[i] = max(70.0, dd[i-1] + dre[i])
        fric = 0.35
    else:
        block = 48
        if scenario_id in ("D01_Best_StrongBull", "D02_Best_StrongBear", "D08_Hard_WhipsawTrap"):
            cand_starts = np.arange(1, n - block - 1, 12)
            scores = np.array([(c[st + block - 1] - c[st]) for st in cand_starts])
            abs_path = np.array([np.sum(np.abs(np.diff(c[st : st + block]))) for st in cand_starts])
            ers = np.abs(scores) / np.maximum(abs_path, 1e-6)
            pool = cand_starts[scores > np.percentile(scores, 68)] if scenario_id == "D01_Best_StrongBull" else (cand_starts[scores < np.percentile(scores, 32)] if scenario_id == "D02_Best_StrongBear" else cand_starts[ers < np.percentile(ers, 30)])
        else:
            pool = np.arange(1, n - block - 1)
        if scenario_id == "D03_Good_CalmSmoothTrend":    vol_mult, wick_mult, drift, fric, block = 0.80, 0.65, 0.08, 0.35, 64
        elif scenario_id == "D04_Good_VolatileBreakout": vol_mult, wick_mult, drift, fric, block = 1.25, 1.10, 0.00, 0.35, 48
        elif scenario_id == "D07_Hard_LowLiqAsiaChop":   vol_mult, wick_mult, drift, fric, block = 0.55, 0.70, 0.00, 0.40, 24
        elif scenario_id == "D08_Hard_WhipsawTrap":      vol_mult, wick_mult, drift, fric, block = 1.15, 1.65, 0.00, 0.45, 24
        elif scenario_id == "D09_Stress_SpreadWickShock":vol_mult, wick_mult, drift, fric, block = 1.10, 2.10, 0.00, 0.85, 48
        else: vol_mult, wick_mult, drift, fric = 1.00, 1.00, (0.06 if scenario_id=="D01_Best_StrongBull" else (-0.06 if scenario_id=="D02_Best_StrongBear" else 0.0)), 0.35
        starts = rng.choice(pool, size=n_bars // block + 2, replace=True)
        cur_p = float(c[starts[0] - 1]); cur_d = float(dc_s[starts[0] - 1]); o_l, h_l, l_l, c_l, v_l, d_l = [], [], [], [], [], []
        for st in starts:
            for j in range(st, min(st + block, n - 1)):
                do = (o[j] - c[j-1]) * vol_mult; dc = (c[j] - o[j]) * vol_mult + drift
                dh = (h[j] - max(o[j], c[j])) * wick_mult; dl = (min(o[j], c[j]) - l[j]) * wick_mult
                no = cur_p + do; nc = max(1000.0, no + dc)
                o_l.append(no); h_l.append(max(no, nc) + max(0.0, dh)); l_l.append(min(no, nc) - max(0.0, dl)); c_l.append(nc); v_l.append(int(v[j]))
                cur_p = nc; cur_d = max(70.0, cur_d + (dc_s[j] - dc_s[j-1]) - (0.004 * np.sign(drift) if drift != 0 else 0.0)); d_l.append(cur_d)
        oo, hh, ll, cc, vv, dd = np.array(o_l[:n_bars]), np.array(h_l[:n_bars]), np.array(l_l[:n_bars]), np.array(c_l[:n_bars]), np.array(v_l[:n_bars]), np.array(d_l[:n_bars])
    idx = pd.date_range("2026-08-01 00:00:00", periods=n_bars, freq="15min")
    sm15 = pd.DataFrame({"open": oo, "high": hh, "low": ll, "close": cc, "tick_volume": vv, "spread": 20, "real_volume": 0}, index=idx)
    sh1  = sm15.resample("1h").agg({"open": "first", "high": "max", "low": "min", "close": "last", "tick_volume": "sum"}).dropna()
    sh4  = sm15.resample("4h").agg({"open": "first", "high": "max", "low": "min", "close": "last", "tick_volume": "sum"}).dropna()
    sdxy = pd.DataFrame({"open": dd, "high": dd, "low": dd, "close": dd, "tick_volume": 100}, index=idx)
    return extract_all(sm15, sh1, sh4, sdxy).iloc[-4000:], fric

SCENARIOS = [
    ("D01_Best_StrongBull", 101), ("D02_Best_StrongBear", 102), ("D03_Good_CalmSmoothTrend", 103),
    ("D04_Good_VolatileBreakout", 104), ("D05_Neutral_Bootstrap_s105", 105), ("D06_Neutral_Bootstrap_s206", 206),
    ("D07_Hard_LowLiqAsiaChop", 107), ("D08_Hard_WhipsawTrap", 108), ("D09_Stress_SpreadWickShock", 109), ("D10_Worst_Brownian999", 999),
]
print("\n[4] 10-DUMMY STRESS TEST ON WELL-SCALED RuleEA2_SMC_MTF_DXY:")
pos_r = 0; pnls_r = []; wrs_r = []
for sc_name, sd in SCENARIOS:
    fdf, fric = make_dummy(sc_name, sd)
    pb, ps, ph = rule_signals(fdf, "RuleEA2_SMC_MTF_DXY")
    r = sim_pure(pb, ps, ph, fdf, th=0.50, friction=fric)
    if sc_name != "D10_Worst_Brownian999":
        if r["pnl"] > 0: pos_r += 1
        pnls_r.append(r["pnl"]); wrs_r.append(r["wr"])
    print(f"  {sc_name:28s}: {r['trades']:3d}tr WR={r['wr']:5.1f}% Net=${r['pnl']:+7.2f} DD=${r['dd']:6.2f}")
print(f"  => RuleEA2 D01..D09 Summary: {pos_r}/9+ | AvgWR={np.mean(wrs_r):5.1f}% | MeanNet=${np.mean(pnls_r):+6.2f} | Worst=${min(pnls_r):+6.2f}")

# 4. CPCV (N=6 k=2 -> 15 paths) + Seed Dispersion + Friction Stress for InModel_Solved61 & Blend_70LGBM_30ET
print("\n[5] OFFICIAL STABILITY CHECK (CPCV 15-PATH + SEED DISPERSION + FRICTION STRESS):")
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

Xtr_full = train_df[FEATS_CLEAN61].values; Xoos_full = oos_df[FEATS_CLEAN61].values
y48_full = label_tb(train_df, 48)
ax_tr = train_df["ADX_14"].values; ex_tr = train_df["Kaufman_ER_12"].values
wk_tr = (ax_tr < 18.0) | (ex_tr < 0.15); vd_tr = (ax_tr < 18.0) & (ex_tr < 0.15)
y_ins_full = np.where(vd_tr, 0, y48_full); w_ins_full = np.where(wk_tr & (y_ins_full == 0), 1.8, 1.0)

# Friction + Seed dispersion
in_ms = [LGBMClassifier(**{**P_SFT, "random_state": sd}).fit(Xtr_full, y_ins_full, sample_weight=w_ins_full) for sd in SEEDS5]
lg_ms = [LGBMClassifier(**{**P_SFT, "random_state": sd}).fit(Xtr_full, y48_full) for sd in SEEDS5]
et_ms = [ExtraTreesClassifier(n_estimators=240, max_depth=8, min_samples_leaf=80, max_features=0.45, random_state=sd, n_jobs=-1).fit(Xtr_full, y48_full) for sd in SEEDS3]

for tag, pb, ps, ph, th in [
    ("AFML61_LGBM5_545",      sum(m.predict_proba(Xoos_full) for m in lg_ms)[:,1]/5, sum(m.predict_proba(Xoos_full) for m in lg_ms)[:,2]/5, sum(m.predict_proba(Xoos_full) for m in lg_ms)[:,0]/5, 0.545),
    ("InModel_Solved61_535",  sum(m.predict_proba(Xoos_full) for m in in_ms)[:,1]/5, sum(m.predict_proba(Xoos_full) for m in in_ms)[:,2]/5, sum(m.predict_proba(Xoos_full) for m in in_ms)[:,0]/5, 0.535),
    ("InModel_Solved61_545",  sum(m.predict_proba(Xoos_full) for m in in_ms)[:,1]/5, sum(m.predict_proba(Xoos_full) for m in in_ms)[:,2]/5, sum(m.predict_proba(Xoos_full) for m in in_ms)[:,0]/5, 0.545),
    ("Blend_70LGBM_30ET_535", 0.70*(sum(m.predict_proba(Xoos_full) for m in lg_ms)[:,1]/5)+0.30*(sum(m.predict_proba(Xoos_full) for m in et_ms)[:,1]/3+0.06),
                              0.70*(sum(m.predict_proba(Xoos_full) for m in lg_ms)[:,2]/5)+0.30*(sum(m.predict_proba(Xoos_full) for m in et_ms)[:,2]/3+0.06),
                              0.70*(sum(m.predict_proba(Xoos_full) for m in lg_ms)[:,0]/5)+0.30*(sum(m.predict_proba(Xoos_full) for m in et_ms)[:,0]/3-0.12), 0.535),
    ("Blend_70LGBM_30ET_555", 0.70*(sum(m.predict_proba(Xoos_full) for m in lg_ms)[:,1]/5)+0.30*(sum(m.predict_proba(Xoos_full) for m in et_ms)[:,1]/3+0.06),
                              0.70*(sum(m.predict_proba(Xoos_full) for m in lg_ms)[:,2]/5)+0.30*(sum(m.predict_proba(Xoos_full) for m in et_ms)[:,2]/3+0.06),
                              0.70*(sum(m.predict_proba(Xoos_full) for m in lg_ms)[:,0]/5)+0.30*(sum(m.predict_proba(Xoos_full) for m in et_ms)[:,0]/3-0.12), 0.555),
]:
    fr_str = " | ".join(f"${f:.2f}:${sim_pure(pb,ps,ph,oos_df,th=th,friction=f)['pnl']:+.1f}" for f in (0.35, 0.50, 0.65, 0.85))
    print(f"  Friction {tag:22s}: {fr_str}")

# Seed dispersion per seed on OOS
for tag, ms, th in [("InModel_Solved61_545", in_ms, 0.545), ("InModel_Solved61_535", in_ms, 0.535), ("AFML61_LGBM5_545", lg_ms, 0.545)]:
    sp = []; st = []
    for m in ms:
        pr = m.predict_proba(Xoos_full)
        r = sim_pure(pr[:, 1], pr[:, 2], pr[:, 0], oos_df, th=th, friction=0.35)
        sp.append(round(r["pnl"], 1)); st.append(r["trades"])
    print(f"  SeedDisp {tag:22s}: {sum(1 for x in sp if x>0)}/{len(sp)}+ | PnLs={sp} | Tr={st}")

for th_b in (0.535, 0.555):
    sp = []; st = []
    for idx_s in range(3):
        pl = lg_ms[idx_s].predict_proba(Xoos_full); pe = et_ms[idx_s].predict_proba(Xoos_full)
        r = sim_pure(0.7*pl[:,1]+0.3*(pe[:,1]+0.06), 0.7*pl[:,2]+0.3*(pe[:,2]+0.06), 0.7*pl[:,0]+0.3*(pe[:,0]-0.12), oos_df, th=th_b, friction=0.35)
        sp.append(round(r["pnl"], 1)); st.append(r["trades"])
    print(f"  SeedDisp Blend_3pair_{int(th_b*1000):3d}    : {sum(1 for x in sp if x>0)}/{len(sp)}+ | PnLs={sp} | Tr={st}")

# CPCV N=6 k=2 (15 paths)
N_CP = 6; K_CP = 2
gsz = len(train_df) // N_CP
gbs = [(g * gsz, (g + 1) * gsz if g < N_CP - 1 else len(train_df)) for g in range(N_CP)]
combos = list(itertools.combinations(range(N_CP), K_CP))
cpcv_res = {k: [] for k in ["AFML61_545", "InModel_535", "InModel_545", "Blend_535", "Blend_555"]}
for g1, g2 in combos:
    pm = np.zeros(len(train_df), dtype=bool)
    for g in (g1, g2):
        pm[max(0, gbs[g][0] - BUFFER):min(len(train_df), gbs[g][1] + BUFFER)] = True
    ti = np.where(~pm)[0]
    sa, ea = gbs[g1]; sb, eb = gbs[g2]
    tea = train_df.iloc[sa:ea]; teb = train_df.iloc[sb:eb]; Xab = np.vstack([Xtr_full[sa:ea], Xtr_full[sb:eb]]); na = len(tea)
    pl = sum(LGBMClassifier(**{**P_SFT, "random_state": sd}).fit(Xtr_full[ti], y48_full[ti]).predict_proba(Xab) for sd in SEEDS5) / 5.0
    pi = sum(LGBMClassifier(**{**P_SFT, "random_state": sd}).fit(Xtr_full[ti], y_ins_full[ti], sample_weight=w_ins_full[ti]).predict_proba(Xab) for sd in SEEDS5) / 5.0
    pe = sum(ExtraTreesClassifier(n_estimators=240, max_depth=8, min_samples_leaf=80, max_features=0.45, random_state=sd, n_jobs=-1).fit(Xtr_full[ti], y48_full[ti]).predict_proba(Xab) for sd in SEEDS3) / 3.0
    pb_b = 0.7*pl[:,1] + 0.3*(pe[:,1]+0.06); ps_b = 0.7*pl[:,2] + 0.3*(pe[:,2]+0.06); ph_b = 0.7*pl[:,0] + 0.3*(pe[:,0]-0.12)
    for key, (pa, pss, phh, th) in [
        ("AFML61_545", (pl[:,1], pl[:,2], pl[:,0], 0.545)),
        ("InModel_535",(pi[:,1], pi[:,2], pi[:,0], 0.535)),
        ("InModel_545",(pi[:,1], pi[:,2], pi[:,0], 0.545)),
        ("Blend_535",  (pb_b, ps_b, ph_b, 0.535)),
        ("Blend_555",  (pb_b, ps_b, ph_b, 0.555)),
    ]:
        ra = sim_pure(pa[:na], pss[:na], phh[:na], tea, th=th); rb = sim_pure(pa[na:], pss[na:], phh[na:], teb, th=th)
        cpcv_res[key].append((ra["pnl"] + rb["pnl"], ra["trades"] + rb["trades"], ra["win"] + rb["win"]))

for key, vals in cpcv_res.items():
    posp = sum(1 for p, _, _ in vals if p > 0)
    wrs = [w / t * 100.0 if t else 0.0 for _, t, w in vals]
    pnls = [p for p, _, _ in vals]
    print(f"  CPCV {key:14s}: {posp:2d}/15+ (PBO={(15-posp)/15*100:4.1f}%) | AvgTr={np.mean([t for _,t,_ in vals]):5.1f} | AvgWR={np.mean(wrs):5.1f}% | MedPnL=${np.median(pnls):+6.2f} | MeanPnL=${np.mean(pnls):+6.2f}")

print(f"\nCompleted Follow-up Verification in {time.time() - t0:.1f}s")

