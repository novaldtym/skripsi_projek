"""
FINAL VERIFICATION SUITE: 4-FOLD WFA, 15-PATH CPCV (PBO), 10 CAUSAL DUMMY REGIMES (incl. BROWNIAN),
& FEATURE GAIN ATTRIBUTION FOR TOP CAUSAL CHAMPIONS FROM SUITES 1 & 2.
Zero production file edits. All execution strictly inside scratch/.
"""
import os, sys, time, itertools, warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

BASE = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE)
sys.path.insert(0, os.path.join(BASE, "scratch"))

import numpy as np
import pandas as pd
import torch
torch.set_num_threads(min(6, os.cpu_count() or 4))
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
from xgboost import XGBClassifier
import real_macro_pipeline as rmp
import pov_and_dl_module as pdl

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
FRICTION = 0.35
SEEDS3 = (11, 42, 77)
t0 = time.time()

ok = mt5.initialize(path=MT5_PATH)
assert ok, f"MT5 init failed: {mt5.last_error()}"
sym = "XAUUSD" if mt5.symbol_info("XAUUSD") else "XAUUSDm"
mt5.symbol_select(sym, True)
mt5.symbol_select("DXY", True)
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
df_m15_80k = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 80000))
df_m5_80k  = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M5,  0, 80000))
df_h1      = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1,  0, 45000))
df_h4      = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4,  0, 13000))
df_dxy_m15 = to_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 80000))
df_dxy_m5  = to_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M5,  0, 80000))
mt5.shutdown()

oos_start_ts = df_m15_80k.index[-5000]
last_complete_m15 = df_m15_80k.index[-2]
df_m15_80k = df_m15_80k[df_m15_80k.index <= last_complete_m15].copy()
df_m5_80k  = df_m5_80k[df_m5_80k.index <= last_complete_m15 + pd.Timedelta(minutes=10)].copy()

JUNK_7 = {"Session_Asia", "ATR_14", "Macro_Post_Event_Decay", "Struct_Trend_Score",
          "H1_EMA50_Slope", "BB_Bandwidth", "Overextension_EMA9"}
FEATS_61 = [c for c in rmp.FEATS_SKRIPSI_65 if c not in JUNK_7] + ["VarRatio_4_16", "GK_Vol_Ratio", "MTF_Trend_Align", "VWAP_Session_Z"]
FEATS_61 = [c for c in FEATS_61 if c != "BB_Pos"] + ["Kaufman_ER_12"]
PRO_8 = list(rmp.PRO_INSTITUTIONAL_8)

def build_pov_features(df_base, df_h1_in, df_h4_in, df_dxy_in, extra_m15_df=None):
    dxy_aligned = pd.merge_asof(
        pd.DataFrame({"time": df_base.index}).sort_values("time"),
        df_dxy_in.reset_index().rename(columns={"time": "dxy_time"}).sort_values("dxy_time"),
        left_on="time", right_on="dxy_time", direction="backward"
    ).set_index("time")[["open", "high", "low", "close", "tick_volume"]]
    base = rmp.extract_real_macro_features(df_base, df_h1=df_h1_in, df_h4=df_h4_in, df_dxy=dxy_aligned).copy()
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
    rng = np.maximum(h - l, 1e-6)
    base["ATR_14_Abs"] = base["ATR_14"].astype(float)
    prev5_lo = l.shift(1).rolling(6, min_periods=2).min(); prev5_hi = h.shift(1).rolling(6, min_periods=2).max()
    prev20_lo = l.shift(1).rolling(20, min_periods=5).min(); prev20_hi = h.shift(1).rolling(20, min_periods=5).max()
    base["Bull_Sweep_Rec6"] = np.clip((prev5_lo - l) / atr_val, -2.0, 4.0) * (c > prev5_lo).astype(float)
    base["Bear_Sweep_Rec6"] = np.clip((h - prev5_hi) / atr_val, -2.0, 4.0) * (c < prev5_hi).astype(float)
    base["Bull_Sweep_Rec20"] = np.clip((prev20_lo - l) / atr_val, -2.0, 4.0) * (c > prev20_lo).astype(float)
    base["Bear_Sweep_Rec20"] = np.clip((h - prev20_hi) / atr_val, -2.0, 4.0) * (c < prev20_hi).astype(float)
    base["Body_ATR_Signed"] = np.clip((c - o) / atr_val, -4.0, 4.0)
    base["LoWick_ATR"] = np.clip((np.minimum(o, c) - l) / atr_val, 0.0, 4.0)
    base["UpWick_ATR"] = np.clip((h - np.maximum(o, c)) / atr_val, 0.0, 4.0)
    base["Range_ATR"] = np.clip(rng / atr_val, 0.0, 5.0)
    base["Bull_Displacement"] = ((c - o) > 1.2 * (c.shift(1) - o.shift(1)).abs()).astype(float) * (c > o).astype(float)
    base["Bear_Displacement"] = ((o - c) > 1.2 * (c.shift(1) - o.shift(1)).abs()).astype(float) * (c < o).astype(float)
    dir_s = np.sign(c - o)
    base["Consec_Bars_3"] = dir_s + dir_s.shift(1).fillna(0.0) + dir_s.shift(2).fillna(0.0)
    base["Dist_EMA21_ATR"] = np.clip((c - c.ewm(span=21, adjust=False).mean()) / atr_val, -6.0, 6.0)
    base["Dist_EMA50_ATR"] = np.clip((c - c.ewm(span=50, adjust=False).mean()) / atr_val, -6.0, 6.0)
    base["Spread_ATR_Ratio"] = np.clip(FRICTION / np.maximum(base["ATR_14_Abs"], 0.05), 0.01, 1.0)
    micro_cols = ["Bull_Sweep_Rec6", "Bear_Sweep_Rec6", "Bull_Sweep_Rec20", "Bear_Sweep_Rec20",
                  "Body_ATR_Signed", "LoWick_ATR", "UpWick_ATR", "Range_ATR",
                  "Bull_Displacement", "Bear_Displacement", "Consec_Bars_3",
                  "Dist_EMA21_ATR", "Dist_EMA50_ATR", "Spread_ATR_Ratio"]
    base = pdl.add_human_trader_pov_features(base, sl_ref=6.50, tp_ref=8.50)
    m15_ctx_cols = []
    if extra_m15_df is not None:
        want_m15 = ["ATR_Pct", "RSI_14", "ADX_14", "EMA_21_Dist_ATR", "Fibo_Pos_100",
                    "Dist_Support", "Dist_Resistance", "Sweep_Rej_Bull_Score", "Sweep_Rej_Bear_Score",
                    "VWAP_Session_Z", "Buy_SL_Depth_Floor", "Sell_SL_Depth_Ceil", "Channel_MidAir_Trap"]
        want_m15 = [col for col in want_m15 if col in extra_m15_df.columns]
        m15_src = extra_m15_df[want_m15].copy(); m15_src.columns = ["M15_" + col for col in m15_src.columns]
        m15_src["avail_time"] = m15_src.index + pd.Timedelta(minutes=15)
        aligned_m15 = pd.merge_asof(
            pd.DataFrame({"m5_time": base.index}).sort_values("m5_time"),
            m15_src.sort_values("avail_time"),
            left_on="m5_time", right_on="avail_time", direction="backward"
        ).set_index("m5_time").drop(columns=["avail_time"])
        for col in aligned_m15.columns:
            base[col] = aligned_m15[col].fillna(0.0).values
        m15_ctx_cols = list(aligned_m15.columns)
    feat_pov = list(dict.fromkeys(list(FEATS_61) + PRO_8 + micro_cols + list(pdl.POV_EXTRA_COLS) + m15_ctx_cols))
    for col in feat_pov:
        base[col] = base[col].replace([np.inf, -np.inf], np.nan).fillna(0.0)
    return base, feat_pov

def build_labels(df, h, tp_val=8.50, sl_val=6.50, atr_tp_mult=None, atr_sl_mult=None, floor_tp=6.0, floor_sl=5.0):
    n = len(df); hi = df["high"].values.astype(float); lo = df["low"].values.astype(float); cl = df["close"].values.astype(float)
    atr = df["ATR_14_Abs"].values.astype(float)
    y = np.zeros(n, dtype=np.int32)
    tp_arr = np.clip(atr * atr_tp_mult, floor_tp, 22.0) if atr_tp_mult else np.full(n, tp_val, dtype=float)
    sl_arr = np.clip(atr * atr_sl_mult, floor_sl, 16.0) if atr_sl_mult else np.full(n, sl_val, dtype=float)
    bw = np.zeros(n, dtype=bool); sw = np.zeros(n, dtype=bool)
    for i in range(n - 2):
        entry = cl[i]; td = tp_arr[i]; sd = sl_arr[i]; end = min(n - 1, i + h)
        b_ok = False
        for j in range(i + 1, end + 1):
            if lo[j] <= entry - sd: break
            if hi[j] >= entry + td: b_ok = True; break
        s_ok = False
        for j in range(i + 1, end + 1):
            if hi[j] >= entry + sd: break
            if lo[j] <= entry - td: s_ok = True; break
        bw[i] = b_ok; sw[i] = s_ok
        if b_ok and not s_ok: y[i] = 1
        elif s_ok and not b_ok: y[i] = 2
    return y, tp_arr, sl_arr, bw, sw

def eval_signals(df, sig_arr, h, tp_arr, sl_arr, friction=FRICTION):
    cl = df["close"].values.astype(float); hi = df["high"].values.astype(float); lo = df["low"].values.astype(float)
    n = len(df); pnls = []; i = 0
    while i < n - 2:
        s = sig_arr[i]
        if s == 0: i += 1; continue
        entry = cl[i]; td = tp_arr[i]; sd = sl_arr[i]; end = min(n - 1, i + h); ex = end
        raw_pnl = (cl[end] - entry) if s == 1 else (entry - cl[end])
        for j in range(i + 1, end + 1):
            if s == 1:
                if lo[j] <= entry - sd: raw_pnl = -sd; ex = j; break
                if hi[j] >= entry + td: raw_pnl =  td; ex = j; break
            else:
                if hi[j] >= entry + sd: raw_pnl = -sd; ex = j; break
                if lo[j] <= entry - td: raw_pnl =  td; ex = j; break
        pnls.append(raw_pnl - friction); i = ex + 1
    if not pnls:
        return dict(trades=0, wins=0, wr=0.0, pnl=0.0, pf=0.0, dd=0.0)
    a = np.array(pnls); eq = np.cumsum(a); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    gp = float(a[a > 0].sum()); gl = float(-a[a < 0].sum())
    return dict(trades=len(a), wins=int((a > 0).sum()), wr=100.0 * float((a > 0).mean()),
                pnl=float(a.sum()), pf=gp / gl if gl > 1e-9 else 99.0, dd=float(np.max(np.maximum(0.0, pk - eq))))

def cusum_events(df, k_atr=1.2):
    cl = df["close"].values.astype(float); atr = df["ATR_14_Abs"].values.astype(float)
    n = len(cl); ev = np.zeros(n, dtype=bool); sp = 0.0; sn = 0.0
    for i in range(1, n):
        th = max(atr[i] * k_atr, 1.5); d = cl[i] - cl[i - 1]
        sp = max(0.0, sp + d); sn = min(0.0, sn + d)
        if sp > th: sp = 0.0; ev[i] = True
        elif sn < -th: sn = 0.0; ev[i] = True
    return ev

m15_start_dxy = max(df_m15_80k.index[0], df_dxy_m15.index[0])
df_m15_feat, M15_POV_FEATS = build_pov_features(df_m15_80k[df_m15_80k.index >= m15_start_dxy], df_h1, df_h4, df_dxy_m15)
m5_start_dxy = max(df_m5_80k.index[0], df_dxy_m5.index[0], pd.Timestamp("2025-10-21"))
df_m5_feat, M5_POV_FEATS = build_pov_features(df_m5_80k[df_m5_80k.index >= m5_start_dxy], df_h1, df_h4, df_dxy_m5, extra_m15_df=df_m15_feat)
seq_m5_full = pdl.build_causal_sequence_tensor(df_m5_feat, seq_len=24)

m15_oo_idx = df_m15_feat.index.get_indexer([oos_start_ts], method="bfill")[0]
df_m15_75_tr = df_m15_feat.iloc[: m15_oo_idx - 96].copy()
df_m15_oo    = df_m15_feat.iloc[m15_oo_idx:].copy()

m5_oo_idx = df_m5_feat.index.get_indexer([oos_start_ts], method="bfill")[0]
df_m5_tr_all = df_m5_feat.iloc[: m5_oo_idx - 288].copy()
df_m5_oo_all = df_m5_feat.iloc[m5_oo_idx:].copy()

P_LGBM_MED = dict(objective="multiclass", num_class=3, n_estimators=420, learning_rate=0.025,
                  max_depth=5, num_leaves=22, min_child_samples=65, subsample=0.80, subsample_freq=1,
                  colsample_bytree=0.60, reg_alpha=1.2, reg_lambda=6.0, min_split_gain=0.01, n_jobs=-1, verbose=-1)
P_XGB = dict(objective="multi:softprob", num_class=3, n_estimators=380, learning_rate=0.025,
             max_depth=5, min_child_weight=50, subsample=0.80, colsample_bytree=0.60,
             reg_alpha=1.5, reg_lambda=8.0, tree_method="hist", n_jobs=-1, verbosity=0)

# ---------------------------------------------------------------------------
# 1. COMPLETE POV GAIN AUDIT + MISSING WFA CHECKS FOR ATR_1.8/1.1 & ATR_1.5/1.1
# ---------------------------------------------------------------------------
print("\n" + "=" * 100)
print("1. POV FEATURE CONTRIBUTION & MISSING WFA THRESHOLDS (M15_75k ATR_1.8_1.1 & ATR_1.5_1.1)")
print("=" * 100)
n75 = len(df_m15_feat) - 5000
wfa_cuts = [int(n75 * r) for r in (0.45, 0.62, 0.79, 0.96)]
for atp, asl, label, checks in [
    (1.80, 1.10, "ATR_1.8_1.1_POV", [("Raw>=0.48", "raw", 0.48), ("Raw>=0.51", "raw", 0.51), ("DirSc>=0.34", "dirsc", 0.34)]),
    (1.50, 1.10, "ATR_1.5_1.1_POV", [("Raw>=0.51", "raw", 0.51), ("Raw>=0.53", "raw", 0.53), ("DirSc>=0.34", "dirsc", 0.34), ("DirSc>=0.38", "dirsc", 0.38)]),
]:
    folds_res = []
    for idx_f, cut in enumerate(wfa_cuts):
        end_i = wfa_cuts[idx_f + 1] if idx_f + 1 < len(wfa_cuts) else len(df_m15_feat)
        wtr = df_m15_feat.iloc[:cut]; wte = df_m15_feat.iloc[cut + 96 : end_i]
        yw, _, _, _, _ = build_labels(wtr, 48, atr_tp_mult=atp, atr_sl_mult=asl, floor_tp=6.0, floor_sl=5.0)
        _, tpe, sle, _, _ = build_labels(wte, 48, atr_tp_mult=atp, atr_sl_mult=asl, floor_tp=6.0, floor_sl=5.0)
        Xw_tr = wtr[M15_POV_FEATS].values.astype(float); Xw_te = wte[M15_POV_FEATS].values.astype(float)
        pl = sum(LGBMClassifier(**P_LGBM_MED, random_state=sd).fit(Xw_tr, yw).predict_proba(Xw_te) for sd in SEEDS3) / 3.0
        px = sum(XGBClassifier(**P_XGB, random_state=sd).fit(Xw_tr, yw).predict_proba(Xw_te) for sd in SEEDS3) / 3.0
        folds_res.append((wte, 0.55 * pl + 0.45 * px, tpe, sle))
    for gname, md, th in checks:
        fp = []; tot_t = tot_w = pos_f = 0; tot_p = 0.0
        for wte, pb, tpe, sle in folds_res:
            p0, p1, p2 = pb[:, 0], pb[:, 1], pb[:, 2]
            if md == "raw": sig = np.where((p1 >= th) & (p1 > p2), 1, np.where((p2 >= th) & (p2 > p1), -1, 0))
            else: sb = p1 - 0.5*p2; ss = p2 - 0.5*p1; sig = np.where((sb >= th) & (sb > ss), 1, np.where((ss >= th) & (ss > sb), -1, 0))
            rw = eval_signals(wte, sig, 48, tpe, sle)
            tot_t += rw["trades"]; tot_w += rw["wins"]; tot_p += rw["pnl"]
            if rw["pnl"] > 0: pos_f += 1
            fp.append(round(rw["pnl"], 1))
        print(f"  {label} {gname:11s} | WFA={pos_f}/4 {fp} | Agg={tot_t}tr WR={100*tot_w/tot_t if tot_t else 0:5.1f}% Net=${tot_p:+7.2f}")

# Fit full Train LGBM models on ATR_1.8_1.1 & M5_CUSUM Meta to inspect exact POV feature ranks!
y_a18, tp_a18_tr, sl_a18_tr, _, _ = build_labels(df_m15_75_tr, 48, atr_tp_mult=1.80, atr_sl_mult=1.10, floor_tp=6.0, floor_sl=5.0)
_,     tp_a18_oo, sl_a18_oo, _, _ = build_labels(df_m15_oo,    48, atr_tp_mult=1.80, atr_sl_mult=1.10, floor_tp=6.0, floor_sl=5.0)
X75_tr = df_m15_75_tr[M15_POV_FEATS].values.astype(float)
m18_lg = [LGBMClassifier(**P_LGBM_MED, random_state=sd).fit(X75_tr, y_a18) for sd in SEEDS3]
m18_xg = [XGBClassifier(**P_XGB, random_state=sd).fit(X75_tr, y_a18) for sd in SEEDS3]
g18 = np.mean([m.booster_.feature_importance(importance_type="gain") for m in m18_lg], axis=0)
tot18 = max(g18.sum(), 1e-9); order18 = np.argsort(g18)[::-1]
rank18 = {M15_POV_FEATS[ix]: (rk + 1, 100.0 * g18[ix] / tot18) for rk, ix in enumerate(order18)}
print("\n  POV FEATURES RANKING IN M15_75k ATR_1.8_1.1 (Out of 96F):")
for col in pdl.POV_EXTRA_COLS:
    rk, pct = rank18[col]
    print(f"    Rank #{rk:2d}/96 | {col:24s}: {pct:4.2f}%")

# ---------------------------------------------------------------------------
# 2. 15-PATH CPCV (6 GROUPS, k=2 TEST) ON M15_75k ATR_1.8_1.1_POV Blend
# ---------------------------------------------------------------------------
print("\n" + "=" * 100)
print("2. 15-PATH CPCV (6 GROUPS, k=2 TEST) ON M15_75k ATR_1.8_1.1_POV (LGBM+XGB)")
print("=" * 100)
n_tr75 = len(df_m15_75_tr)
g_sz = n_tr75 // 6
groups = [(g * g_sz, (g + 1) * g_sz if g < 5 else n_tr75) for g in range(6)]
# Train 1 LGBM+XGB pair per held-out group combination (15 combinations, fast!)
cpcv_probs = []
for c1, c2 in itertools.combinations(range(6), 2):
    te_mask = np.zeros(n_tr75, dtype=bool)
    tr_mask = np.ones(n_tr75, dtype=bool)
    for g in (c1, c2):
        gs, ge = groups[g]
        te_mask[gs:ge] = True
        tr_mask[max(0, gs - 96) : min(n_tr75, ge + 96)] = False
    ml = LGBMClassifier(**P_LGBM_MED, random_state=42).fit(X75_tr[tr_mask], y_a18[tr_mask])
    mx = XGBClassifier(**P_XGB, random_state=42).fit(X75_tr[tr_mask], y_a18[tr_mask])
    p_comb = 0.55 * ml.predict_proba(X75_tr[te_mask]) + 0.45 * mx.predict_proba(X75_tr[te_mask])
    cpcv_probs.append((te_mask, p_comb))

for gname, md, th in [("Raw>=0.48", "raw", 0.48), ("Raw>=0.51", "raw", 0.51), ("DirSc>=0.34", "dirsc", 0.34)]:
    pos_paths = 0; path_pnls = []; path_wrs = []
    for te_mask, pb in cpcv_probs:
        p0, p1, p2 = pb[:, 0], pb[:, 1], pb[:, 2]
        sig = np.where((p1 >= th) & (p1 > p2), 1, np.where((p2 >= th) & (p2 > p1), -1, 0)) if md == "raw" else (
              np.where(((p1-0.5*p2)>=th)&((p1-0.5*p2)>(p2-0.5*p1)), 1, np.where(((p2-0.5*p1)>=th)&((p2-0.5*p1)>(p1-0.5*p2)), -1, 0)))
        r = eval_signals(df_m15_75_tr.iloc[te_mask], sig, 48, tp_a18_tr[te_mask], sl_a18_tr[te_mask])
        if r["pnl"] > 0: pos_paths += 1
        path_pnls.append(r["pnl"]); path_wrs.append(r["wr"])
    print(f"  CPCV ATR_1.8_1.1 {gname:11s} => {pos_paths}/15+ (PBO={(15-pos_paths)/15*100:4.1f}%) | "
          f"MeanPnL=${np.mean(path_pnls):+6.1f} Min=${min(path_pnls):+6.1f} Max=${max(path_pnls):+6.1f} AvgWR={np.mean(path_wrs):4.1f}%")

# ---------------------------------------------------------------------------
# 3. 4-FOLD WFA ON M5_CUSUM1.2 TWO-STAGE META-LABELING (DL+LGBM+XGB -> META)
# ---------------------------------------------------------------------------
print("\n" + "=" * 100)
print("3. 4-FOLD EXPANDING WFA ON M5_CUSUM1.2 ($8.50/$6.50, H=96) — LGBM+XGB vs DL+LGBM+XGB META")
print("=" * 100)
n5 = len(df_m5_feat) - 15000
wfa5_cuts = [int(n5 * r) for r in (0.45, 0.62, 0.79, 0.96)]
# Align final WFA fold cleanly with exact M5 OOS boundary!
wfa5_cuts[-1] = m5_oo_idx - 288
for use_dl in [False, True]:
    fp_54 = []; tot_t = tot_w = pos_f = 0; tot_p = 0.0
    fp_57 = []; tot_t57 = tot_w57 = pos_f57 = 0; tot_p57 = 0.0
    for idx_f, cut in enumerate(wfa5_cuts):
        end_i = wfa5_cuts[idx_f + 1] if idx_f + 1 < len(wfa5_cuts) else len(df_m5_feat)
        te_start = m5_oo_idx if idx_f == len(wfa5_cuts) - 1 else (cut + 288)
        wtr = df_m5_feat.iloc[:cut]; wte = df_m5_feat.iloc[te_start : end_i]
        ev_wtr = cusum_events(wtr, 1.2); ev_wte = cusum_events(wte, 1.2)
        yw, _, _, bww, sww = build_labels(wtr, 96, 8.5, 6.5)
        _, tpe, sle, _, _  = build_labels(wte, 96, 8.5, 6.5)
        Xtr_ev = wtr[M5_POV_FEATS].values.astype(float)[ev_wtr]
        Xte_ev = wte[M5_POV_FEATS].values.astype(float)[ev_wte]
        ytr_ev = yw[ev_wtr]; bw_ev = bww[ev_wtr]; sw_ev = sww[ev_wtr]

        # Build strict internal 5-fold OOF on train for stage-2 meta training (zero leakage!)
        n_e = len(Xtr_ev); fs_e = n_e // 5
        oof_s1 = np.zeros((n_e, 3)); oof_dl_e = np.zeros((n_e, 3))
        for kk in range(5):
            ss = kk * fs_e; ee = (kk + 1) * fs_e if kk < 4 else n_e
            ti = [j for j in range(n_e) if j < max(0, ss - 60) or j >= min(n_e, ee + 60)]
            pl = LGBMClassifier(**P_LGBM_MED, random_state=42).fit(Xtr_ev[ti], ytr_ev[ti]).predict_proba(Xtr_ev[ss:ee])
            px = XGBClassifier(**P_XGB, random_state=42).fit(Xtr_ev[ti], ytr_ev[ti]).predict_proba(Xtr_ev[ss:ee])
            oof_s1[ss:ee] = 0.55 * pl + 0.45 * px
        ml_full = [LGBMClassifier(**P_LGBM_MED, random_state=sd).fit(Xtr_ev, ytr_ev) for sd in SEEDS3]
        mx_full = [XGBClassifier(**P_XGB, random_state=sd).fit(Xtr_ev, ytr_ev) for sd in SEEDS3]
        p_te_lg = sum(m.predict_proba(Xte_ev) for m in ml_full) / 3.0
        p_te_xg = sum(m.predict_proba(Xte_ev) for m in mx_full) / 3.0

        if use_dl:
            seq_wtr_ev = seq_m5_full[:cut][ev_wtr]; seq_wte_ev = seq_m5_full[te_start : end_i][ev_wte]
            oof_dl_folds = []; te_dl_folds = []
            for kk in range(5):
                ss = kk * fs_e; ee = (kk + 1) * fs_e if kk < 4 else n_e
                rti = [j for j in range(n_e) if j < max(0, ss - 60) or j >= min(n_e, ee + 60)]
                ec = int(len(rti) * 0.88)
                _, pk, _ = pdl.train_eval_dl_fold(
                    seq_wtr_ev[rti[:max(80, ec-60)]], Xtr_ev[rti[:max(80, ec-60)]], ytr_ev[rti[:max(80, ec-60)]], np.ones(max(80, ec-60), dtype=np.float32),
                    seq_wtr_ev[rti[ec:]], Xtr_ev[rti[ec:]], ytr_ev[rti[ec:]],
                    seq_oo=np.concatenate([seq_wtr_ev[ss:ee], seq_wte_ev], axis=0),
                    tab_oo=np.concatenate([Xtr_ev[ss:ee], Xte_ev], axis=0),
                    epochs=9, seed=70 + kk,
                )
                oof_dl_e[ss:ee] = pk[: ee - ss]
                te_dl_folds.append(pk[ee - ss :])
            p_te_dl = sum(te_dl_folds) / len(te_dl_folds)
            p1_tr = 0.35 * oof_dl_e + 0.65 * oof_s1
            p1_te = 0.35 * p_te_dl + 0.35 * p_te_lg + 0.30 * p_te_xg
            Xm_tr = np.column_stack([Xtr_ev, oof_dl_e, oof_s1])
            Xm_te = np.column_stack([Xte_ev, p_te_dl, 0.55 * p_te_lg + 0.45 * p_te_xg])
        else:
            p1_tr = oof_s1; p1_te = 0.55 * p_te_lg + 0.45 * p_te_xg
            Xm_tr = np.column_stack([Xtr_ev, oof_s1]); Xm_te = np.column_stack([Xte_ev, p1_te])

        d_min = 0.06
        pdir_tr = np.where(p1_tr[:, 1] - p1_tr[:, 2] >= d_min, 1, np.where(p1_tr[:, 2] - p1_tr[:, 1] >= d_min, -1, 0))
        pdir_te = np.where(p1_te[:, 1] - p1_te[:, 2] >= d_min, 1, np.where(p1_te[:, 2] - p1_te[:, 1] >= d_min, -1, 0))
        ym_tr = np.where(pdir_tr == 1, bw_ev.astype(int), np.where(pdir_tr == -1, sw_ev.astype(int), 0))
        act_tr = np.where(pdir_tr != 0)[0]
        Xm_tr_f = np.column_stack([Xm_tr, (pdir_tr == 1).astype(float)])[act_tr]
        Xm_te_f = np.column_stack([Xm_te, (pdir_te == 1).astype(float)])
        pm_te = np.zeros(len(Xm_te_f))
        for sd in SEEDS3:
            ml2 = LGBMClassifier(objective="binary", n_estimators=360, learning_rate=0.02, max_depth=5, num_leaves=18,
                                 min_child_samples=55, subsample=0.8, colsample_bytree=0.6, reg_alpha=1.5, reg_lambda=6.0,
                                 n_jobs=-1, verbose=-1, random_state=sd).fit(Xm_tr_f, ym_tr[act_tr])
            mx2 = XGBClassifier(objective="binary:logistic", n_estimators=320, learning_rate=0.025, max_depth=4,
                                min_child_weight=50, subsample=0.8, colsample_bytree=0.6, reg_alpha=1.5, reg_lambda=8.0,
                                tree_method="hist", n_jobs=-1, verbosity=0, random_state=sd).fit(Xm_tr_f, ym_tr[act_tr])
            pm_te += (0.55 * ml2.predict_proba(Xm_te_f)[:, 1] + 0.45 * mx2.predict_proba(Xm_te_f)[:, 1]) / 3.0

        ev_pos_te = np.where(ev_wte)[0]
        for th_m, res_bag in [(0.54, ("f54")), (0.57, ("f57"))]:
            sig_full = np.zeros(len(wte), dtype=int)
            sig_full[ev_pos_te] = np.where((pdir_te != 0) & (pm_te >= th_m), pdir_te, 0)
            rw = eval_signals(wte, sig_full, 96, tpe, sle)
            if th_m == 0.54:
                tot_t += rw["trades"]; tot_w += rw["wins"]; tot_p += rw["pnl"]
                if rw["pnl"] > 0: pos_f += 1
                fp_54.append(round(rw["pnl"], 1))
            else:
                tot_t57 += rw["trades"]; tot_w57 += rw["wins"]; tot_p57 += rw["pnl"]
                if rw["pnl"] > 0: pos_f57 += 1
                fp_57.append(round(rw["pnl"], 1))
    tag_dl = "DL+LGBM+XGB_Meta" if use_dl else "LGBM+XGB_Meta   "
    print(f"  {tag_dl} d>=0.06 meta>=0.54 | WFA={pos_f}/4 {fp_54} | Agg={tot_t}tr WR={100*tot_w/tot_t if tot_t else 0:5.1f}% Net=${tot_p:+7.2f}")
    print(f"  {tag_dl} d>=0.06 meta>=0.57 | WFA={pos_f57}/4 {fp_57} | Agg={tot_t57}tr WR={100*tot_w57/tot_t57 if tot_t57 else 0:5.1f}% Net=${tot_p57:+7.2f}")

# ---------------------------------------------------------------------------
# 4. 10-DUMMY CAUSAL STRESS SCENARIOS (M15 ATR_1.8_1.1_POV & M5_CUSUM1.2_Meta)
# ---------------------------------------------------------------------------
print("\n" + "=" * 100)
print("4. 10 CAUSAL DUMMY REGIMES (D01..D09 + D10 WORST BROWNIAN WALK)")
print("=" * 100)
df_m15_raw_tr = df_m15_80k.loc[:df_m15_75_tr.index[-1]]
df_dxy_raw_tr = df_dxy_m15.loc[:df_m15_75_tr.index[-1]]

def make_dummy_bars(df_src, df_dxy_src, sc_id, seed, n_bars, freq_str, block=48):
    rng = np.random.default_rng(seed)
    o = df_src["open"].values; h = df_src["high"].values; l = df_src["low"].values; c = df_src["close"].values
    v = df_src["tick_volume"].values
    dc_s = df_dxy_src["close"].reindex(df_src.index, method="ffill").bfill().values
    n = len(c)
    if sc_id == "D10_Worst_Brownian999":
        rets = rng.normal(0.0, np.std(np.diff(c)), size=n_bars)
        dre  = rng.normal(0.0, np.std(np.diff(dc_s)), size=n_bars)
        hl_s = np.abs(rng.normal(0.0, np.median(h - l), size=n_bars))
        oo = np.zeros(n_bars); hh = np.zeros(n_bars); ll = np.zeros(n_bars); cc = np.zeros(n_bars); dd = np.zeros(n_bars)
        oo[0] = float(c[-5000]); cc[0] = oo[0] + rets[0]; hh[0] = max(oo[0], cc[0]) + hl_s[0]*0.3; ll[0] = min(oo[0], cc[0]) - hl_s[0]*0.3
        dd[0] = float(dc_s[-5000]); vv = np.full(n_bars, int(np.median(v)))
        for i in range(1, n_bars):
            oo[i] = cc[i - 1]; cc[i] = oo[i] + rets[i]
            hh[i] = max(oo[i], cc[i]) + hl_s[i] * 0.35; ll[i] = min(oo[i], cc[i]) - hl_s[i] * 0.35
            dd[i] = max(70.0, dd[i - 1] + dre[i])
        fric = 0.35
    else:
        cand = np.arange(1, n - block - 1, max(4, block // 4))
        scores = np.array([c[st + block - 1] - c[st] for st in cand])
        ers = np.abs(scores) / np.maximum([np.sum(np.abs(np.diff(c[st : st + block]))) for st in cand], 1e-6)
        if sc_id == "D01_Best_StrongBull": pool = cand[scores > np.percentile(scores, 68)]
        elif sc_id == "D02_Best_StrongBear": pool = cand[scores < np.percentile(scores, 32)]
        elif sc_id == "D08_Hard_WhipsawTrap": pool = cand[ers < np.percentile(ers, 30)]
        else: pool = np.arange(1, n - block - 1)
        cfg = {
            "D01_Best_StrongBull":        (1.00, 1.00, +0.05, 0.35, block),
            "D02_Best_StrongBear":        (1.00, 1.00, -0.05, 0.35, block),
            "D03_Good_CalmSmoothTrend":   (0.80, 0.65, +0.06, 0.35, int(block * 1.3)),
            "D04_Good_VolatileBreakout":  (1.25, 1.10,  0.00, 0.35, block),
            "D05_Neutral_Bootstrap_s105": (1.00, 1.00,  0.00, 0.35, block),
            "D06_Neutral_Bootstrap_s206": (1.00, 1.00,  0.00, 0.35, block),
            "D07_Hard_LowLiqAsiaChop":    (0.55, 0.70,  0.00, 0.40, max(16, block // 2)),
            "D08_Hard_WhipsawTrap":       (1.15, 1.65,  0.00, 0.45, max(16, block // 2)),
            "D09_Stress_SpreadWickShock": (1.10, 2.10,  0.00, 0.85, block),
        }[sc_id]
        vol_m, wick_m, drift, fric, blk = cfg
        starts = rng.choice(pool, size=n_bars // blk + 3, replace=True)
        cur_p = float(c[starts[0] - 1]); cur_d = float(dc_s[starts[0] - 1])
        o_l, h_l, l_l, c_l, v_l, d_l = [], [], [], [], [], []
        for st in starts:
            for j in range(st, min(st + blk, n - 1)):
                do = (o[j] - c[j - 1]) * vol_m; dc = (c[j] - o[j]) * vol_m + drift
                dh = (h[j] - max(o[j], c[j])) * wick_m; dl = (min(o[j], c[j]) - l[j]) * wick_m
                no = cur_p + do; nc = max(1000.0, no + dc)
                nh = max(no, nc) + max(0.0, dh); nl = min(no, nc) - max(0.0, dl)
                o_l.append(no); h_l.append(nh); l_l.append(nl); c_l.append(nc); v_l.append(int(v[j]))
                cur_p = nc; cur_d = max(70.0, cur_d + (dc_s[j] - dc_s[j - 1]))
                d_l.append(cur_d)
        oo, hh, ll, cc, vv, dd = np.array(o_l[:n_bars]), np.array(h_l[:n_bars]), np.array(l_l[:n_bars]), np.array(c_l[:n_bars]), np.array(v_l[:n_bars]), np.array(d_l[:n_bars])
    idx = pd.date_range("2026-08-01 00:00:00", periods=n_bars, freq=freq_str)
    sdb = pd.DataFrame({"open": oo, "high": hh, "low": ll, "close": cc, "tick_volume": vv, "spread": 20, "real_volume": 0}, index=idx)
    sh1 = sdb.resample("1h").agg({"open": "first", "high": "max", "low": "min", "close": "last", "tick_volume": "sum"}).dropna()
    sh4 = sdb.resample("4h").agg({"open": "first", "high": "max", "low": "min", "close": "last", "tick_volume": "sum"}).dropna()
    sdx = pd.DataFrame({"open": dd, "high": dd, "low": dd, "close": dd, "tick_volume": 100}, index=idx)
    return sdb, sh1, sh4, sdx, fric

SCENARIOS = [
    ("D01_Best_StrongBull", 101), ("D02_Best_StrongBear", 102), ("D03_Good_CalmSmoothTrend", 103),
    ("D04_Good_VolatileBreakout", 104), ("D05_Neutral_Bootstrap_s105", 105), ("D06_Neutral_Bootstrap_s206", 206),
    ("D07_Hard_LowLiqAsiaChop", 107), ("D08_Hard_WhipsawTrap", 108), ("D09_Stress_SpreadWickShock", 109),
    ("D10_Worst_Brownian999", 999),
]

# Test A: M15_75k ATR_1.8_1.1_POV (m18_lg + m18_xg locked from full train)
m15_dummies = []
for sc_id, sd in SCENARIOS:
    sdb, sh1, sh4, sdx, fric = make_dummy_bars(df_m15_raw_tr, df_dxy_raw_tr, sc_id, sd, 5000, "15min", block=48)
    fdf, _ = build_pov_features(sdb, sh1, sh4, sdx)
    m15_dummies.append((sc_id, fdf.iloc[-4000:], fric))

for tag, th in [("M15_ATR_1.8_1.1_POV Raw>=0.48", 0.48), ("M15_ATR_1.8_1.1_POV Raw>=0.51", 0.51)]:
    pos_r = 0; pnls_r = []; wrs_r = []; d10_r = None
    print(f"\n  [{tag}]")
    for sc_id, fdf, fric in m15_dummies:
        Xd = fdf[M15_POV_FEATS].values.astype(float)
        pl = sum(m.predict_proba(Xd) for m in m18_lg) / 3.0
        px = sum(m.predict_proba(Xd) for m in m18_xg) / 3.0
        pb = 0.55 * pl + 0.45 * px
        sig = np.where((pb[:, 1] >= th) & (pb[:, 1] > pb[:, 2]), 1, np.where((pb[:, 2] >= th) & (pb[:, 2] > pb[:, 1]), -1, 0))
        _, tpd, sld, _, _ = build_labels(fdf, 48, atr_tp_mult=1.80, atr_sl_mult=1.10, floor_tp=6.0, floor_sl=5.0)
        r = eval_signals(fdf, sig, 48, tpd, sld, friction=fric)
        if sc_id == "D10_Worst_Brownian999": d10_r = r
        else:
            if r["pnl"] > 0: pos_r += 1
            pnls_r.append(r["pnl"]); wrs_r.append(r["wr"])
        print(f"    {sc_id:28s}: {r['trades']:3d}tr WR={r['wr']:5.1f}% Net=${r['pnl']:+7.2f} PF={r['pf']:4.2f} DD=${r['dd']:5.1f}")
    print(f"    => D01..D09: {pos_r}/9+ | AvgWR={np.mean(wrs_r):5.1f}% | MeanNet=${np.mean(pnls_r):+6.2f} | Worst=${min(pnls_r):+6.2f} | D10_Brownian={d10_r['trades']}tr ${d10_r['pnl']:+.2f}")

# Test B: M5_CUSUM1.2 Meta (locked full-train LGBM+XGB Stage1 -> Stage2 Meta on M5 dummy!)
ev_m5_tr = cusum_events(df_m5_tr_all, 1.2)
ym5_tr, tp_m5_tr, sl_m5_tr, bw_m5_tr, sw_m5_tr = build_labels(df_m5_tr_all, 96, 8.5, 6.5)
X5_ev_tr = df_m5_tr_all[M5_POV_FEATS].values.astype(float)[ev_m5_tr]; y5_ev_tr = ym5_tr[ev_m5_tr]
# Build strict 5-fold OOF for stage-1 to train locked stage-2 meta cleanly!
ne = len(X5_ev_tr); fse = ne // 5; oof_5_s1 = np.zeros((ne, 3))
for kk in range(5):
    ss = kk * fse; ee = (kk + 1) * fse if kk < 4 else ne
    ti = [j for j in range(ne) if j < max(0, ss - 60) or j >= min(ne, ee + 60)]
    pl = LGBMClassifier(**P_LGBM_MED, random_state=42).fit(X5_ev_tr[ti], y5_ev_tr[ti]).predict_proba(X5_ev_tr[ss:ee])
    px = XGBClassifier(**P_XGB, random_state=42).fit(X5_ev_tr[ti], y5_ev_tr[ti]).predict_proba(X5_ev_tr[ss:ee])
    oof_5_s1[ss:ee] = 0.55 * pl + 0.45 * px
m5_s1_lg = [LGBMClassifier(**P_LGBM_MED, random_state=sd).fit(X5_ev_tr, y5_ev_tr) for sd in SEEDS3]
m5_s1_xg = [XGBClassifier(**P_XGB, random_state=sd).fit(X5_ev_tr, y5_ev_tr) for sd in SEEDS3]
pdir_5_tr = np.where(oof_5_s1[:, 1] - oof_5_s1[:, 2] >= 0.06, 1, np.where(oof_5_s1[:, 2] - oof_5_s1[:, 1] >= 0.06, -1, 0))
ym5_meta = np.where(pdir_5_tr == 1, bw_m5_tr[ev_m5_tr].astype(int), np.where(pdir_5_tr == -1, sw_m5_tr[ev_m5_tr].astype(int), 0))
act5 = np.where(pdir_5_tr != 0)[0]
Xm5_tr = np.column_stack([X5_ev_tr, oof_5_s1, (pdir_5_tr == 1).astype(float)])[act5]
m5_s2_lg = [LGBMClassifier(objective="binary", n_estimators=360, learning_rate=0.02, max_depth=5, num_leaves=18,
                           min_child_samples=55, subsample=0.8, colsample_bytree=0.6, reg_alpha=1.5, reg_lambda=6.0,
                           n_jobs=-1, verbose=-1, random_state=sd).fit(Xm5_tr, ym5_meta[act5]) for sd in SEEDS3]
m5_s2_xg = [XGBClassifier(objective="binary:logistic", n_estimators=320, learning_rate=0.025, max_depth=4,
                          min_child_weight=50, subsample=0.8, colsample_bytree=0.6, reg_alpha=1.5, reg_lambda=8.0,
                          tree_method="hist", n_jobs=-1, verbosity=0, random_state=sd).fit(Xm5_tr, ym5_meta[act5]) for sd in SEEDS3]

df_m5_raw_tr = df_m5_80k.loc[:df_m5_tr_all.index[-1]]
df_m5_raw_tr = df_m5_raw_tr[df_m5_raw_tr.index >= "2025-10-21"]
df_dxy5_raw_tr = df_dxy_m5.loc[:df_m5_tr_all.index[-1]]

print("\n  [M5_CUSUM1.2_LGBM+XGB_Meta d>=0.06 meta>=0.54]")
pos_5 = 0; pnls_5 = []; wrs_5 = []; d10_5 = None
for sc_id, sd in SCENARIOS:
    sdb, sh1, sh4, sdx, fric = make_dummy_bars(df_m5_raw_tr, df_dxy5_raw_tr, sc_id, sd, 15000, "5min", block=144)
    sm15 = sdb.resample("15min").agg({"open": "first", "high": "max", "low": "min", "close": "last", "tick_volume": "sum"}).dropna()
    f_m15, _ = build_pov_features(sm15, sh1, sh4, sdx)
    f_m5, _  = build_pov_features(sdb, sh1, sh4, sdx, extra_m15_df=f_m15)
    f_m5 = f_m5.iloc[-12000:]
    ev_d = cusum_events(f_m5, 1.2)
    Xd_ev = f_m5[M5_POV_FEATS].values.astype(float)[ev_d]
    p1 = 0.55 * (sum(m.predict_proba(Xd_ev) for m in m5_s1_lg) / 3.0) + 0.45 * (sum(m.predict_proba(Xd_ev) for m in m5_s1_xg) / 3.0)
    pdir = np.where(p1[:, 1] - p1[:, 2] >= 0.06, 1, np.where(p1[:, 2] - p1[:, 1] >= 0.06, -1, 0))
    Xm_d = np.column_stack([Xd_ev, p1, (pdir == 1).astype(float)])
    pm = 0.55 * (sum(m.predict_proba(Xm_d)[:, 1] for m in m5_s2_lg) / 3.0) + 0.45 * (sum(m.predict_proba(Xm_d)[:, 1] for m in m5_s2_xg) / 3.0)
    sig = np.zeros(len(f_m5), dtype=int); ev_pos = np.where(ev_d)[0]
    sig[ev_pos] = np.where((pdir != 0) & (pm >= 0.54), pdir, 0)
    _, tpd, sld, _, _ = build_labels(f_m5, 96, 8.5, 6.5)
    r = eval_signals(f_m5, sig, 96, tpd, sld, friction=fric)
    if sc_id == "D10_Worst_Brownian999": d10_5 = r
    else:
        if r["pnl"] > 0: pos_5 += 1
        pnls_5.append(r["pnl"]); wrs_5.append(r["wr"])
    print(f"    {sc_id:28s}: {r['trades']:3d}tr WR={r['wr']:5.1f}% Net=${r['pnl']:+7.2f} PF={r['pf']:4.2f} DD=${r['dd']:5.1f}")
print(f"    => D01..D09: {pos_5}/9+ | AvgWR={np.mean(wrs_5):5.1f}% | MeanNet=${np.mean(pnls_5):+6.2f} | Worst=${min(pnls_5):+6.2f} | D10_Brownian={d10_5['trades']}tr ${d10_5['pnl']:+.2f}")

print(f"\nFinal verification finished cleanly in {time.time()-t0:.1f}s.")
