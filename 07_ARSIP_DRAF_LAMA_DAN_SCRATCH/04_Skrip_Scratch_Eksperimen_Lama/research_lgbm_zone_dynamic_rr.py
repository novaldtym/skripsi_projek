"""
PURE LIGHTGBM (NO DL / NO XGBOOST) — ZONE-BASED DYNAMIC SL/TP & MODEL-SELECTED R:R (1:1, 1:1.5, 1:2)
Zero-leakage test on M15 (25k & 75k) and M5 CUSUM (80k) to answer User Q2, Q4, Q5, Q6 honestly:
- Tests Fixed ($8.50/$6.50) vs Zone-Anchored Structural SL + Dynamic R:R (1:1, 1:1.5, 1:2) vs LightGBM EV-Selector
- Reports Sealed OOS (76.5d), 4-Fold Expanding WFA, 15-Path CPCV (PBO), and lot-size scaling check ($200-300/mo).
"""
import os, sys, time, itertools, warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"): sys.stderr.reconfigure(encoding="utf-8", errors="replace")

BASE = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE)
sys.path.insert(0, os.path.join(BASE, "scratch"))

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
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

def build_pov_zone_features(df_base, df_h1_in, df_h4_in, df_dxy_in, extra_m15_df=None):
    dxy_aligned = pd.merge_asof(
        pd.DataFrame({"time": df_base.index}).sort_values("time"),
        df_dxy_in.rename_axis("dxy_time").reset_index().sort_values("dxy_time"),
        left_on="time", right_on="dxy_time", direction="backward"
    ).set_index("time")[["open", "high", "low", "close", "tick_volume"]]
    base = rmp.extract_real_macro_features(df_base, df_h1=df_h1_in, df_h4=df_h4_in, df_dxy=dxy_aligned).copy()
    if "Macro_Volatility_Regime" in base.columns:
        base["Macro_Volatility_Regime"] = base["Macro_Volatility_Regime"].ffill().fillna(1.0)
    c = base["close"].astype(float); o = base["open"].astype(float)
    h = base["high"].astype(float);  l = base["low"].astype(float)
    v = np.maximum(base["tick_volume"].astype(float), 1.0)
    idx = base.index
    atr_val = np.maximum(base["ATR_Pct"].astype(float) * c, 1e-6)
    r1 = np.log(np.maximum(c / c.shift(1).fillna(c), 1e-6))
    r4 = np.log(np.maximum(c / c.shift(4).fillna(c), 1e-6))
    base["VarRatio_4_16"] = np.clip(r4.rolling(64, min_periods=16).var().fillna(4e-8) / (4.0 * np.maximum(r1.rolling(64, min_periods=16).var().fillna(1e-8), 1e-11)), 0.1, 4.0)
    log_hl = np.log(np.maximum(h / np.maximum(l, 1e-6), 1.0 + 1e-9))
    log_co = np.log(np.maximum(c / np.maximum(o, 1e-6), 1e-6))
    gk_bar = np.maximum(0.5 * (log_hl ** 2) - (2.0 * np.log(2.0) - 1.0) * (log_co ** 2), 1e-12)
    base["GK_Vol_Ratio"] = np.clip(np.sqrt(gk_bar.rolling(16, min_periods=4).mean().fillna(gk_bar)) / (np.sqrt(gk_bar.rolling(96, min_periods=16).mean().fillna(gk_bar)) + 1e-9), 0.1, 6.0)
    base["MTF_Trend_Align"] = np.clip(base["H1_Trend_Strength"] * base["Trend_H4_Bull"], -6.0, 6.0)
    tp_p = (h + l + c) / 3.0
    vwap = pd.Series(tp_p * v, index=idx).groupby(idx.date).cumsum() / np.maximum(pd.Series(v, index=idx).groupby(idx.date).cumsum(), 1e-6)
    base["VWAP_Session_Z"] = np.clip((c - vwap) / atr_val, -8.0, 8.0)
    abs_chg1 = c.diff().abs().fillna(0.0)
    base["Kaufman_ER_12"] = np.clip((c - c.shift(12).fillna(c)).abs() / (abs_chg1.rolling(12, min_periods=2).sum() + 1e-9), 0.0, 1.0)
    base["ATR_14_Abs"] = base["ATR_14"].astype(float)

    # Structural Zone Floors & Ceilings (Strictly Causal: uses closed bar & rolling past swing!)
    sw_lo8  = l.rolling(8, min_periods=1).min()
    sw_hi8  = h.rolling(8, min_periods=1).max()
    sw_lo20 = l.rolling(20, min_periods=1).min()
    sw_hi20 = h.rolling(20, min_periods=1).max()
    # Zone-based SL distance: place SL just outside local structure + 0.30*ATR buffer, bounded realistically
    zone_sl_buy  = np.clip((c - sw_lo8) + 0.30 * atr_val, np.maximum(0.75 * atr_val, 3.5), np.maximum(2.0 * atr_val, 14.0))
    zone_sl_sell = np.clip((sw_hi8 - c) + 0.30 * atr_val, np.maximum(0.75 * atr_val, 3.5), np.maximum(2.0 * atr_val, 14.0))
    base["Zone_SL_Buy"]  = zone_sl_buy
    base["Zone_SL_Sell"] = zone_sl_sell
    base["Zone_Clearance_Buy"]  = np.clip((sw_hi20 - c) / np.maximum(zone_sl_buy, 1.0), 0.0, 6.0)
    base["Zone_Clearance_Sell"] = np.clip((c - sw_lo20) / np.maximum(zone_sl_sell, 1.0), 0.0, 6.0)

    # Standard POV columns
    prev5_lo = l.shift(1).rolling(6, min_periods=2).min(); prev5_hi = h.shift(1).rolling(6, min_periods=2).max()
    prev20_lo = l.shift(1).rolling(20, min_periods=5).min(); prev20_hi = h.shift(1).rolling(20, min_periods=5).max()
    base["Bull_Sweep_Rec6"] = np.clip((prev5_lo - l) / atr_val, -2.0, 4.0) * (c > prev5_lo).astype(float)
    base["Bear_Sweep_Rec6"] = np.clip((h - prev5_hi) / atr_val, -2.0, 4.0) * (c < prev5_hi).astype(float)
    base["Bull_Sweep_Rec20"] = np.clip((prev20_lo - l) / atr_val, -2.0, 4.0) * (c > prev20_lo).astype(float)
    base["Bear_Sweep_Rec20"] = np.clip((h - prev20_hi) / atr_val, -2.0, 4.0) * (c < prev20_hi).astype(float)
    base["Body_ATR_Signed"] = np.clip((c - o) / atr_val, -4.0, 4.0)
    base["LoWick_ATR"] = np.clip((np.minimum(o, c) - l) / atr_val, 0.0, 4.0)
    base["UpWick_ATR"] = np.clip((h - np.maximum(o, c)) / atr_val, 0.0, 4.0)
    spread_pts = base["spread"].astype(float) if "spread" in base.columns else pd.Series(20.0, index=idx)
    base["Spread_ATR_Ratio"] = np.clip((spread_pts * 0.01) / atr_val, 0.0, 1.0)
    base = pdl.add_human_trader_pov_features(base)
    if "DXY_Return_1" in base.columns and "XAU_Return_1" in base.columns:
        base["DXY_XAU_BetaDiverg"] = np.clip((base["XAU_Return_1"] + base["DXY_Return_1"]) * 100.0, -3.0, 3.0)
    else:
        base["DXY_XAU_BetaDiverg"] = 0.0

    feat_cols = list(dict.fromkeys(
        FEATS_61 + PRO_8 + pdl.POV_EXTRA_COLS +
        ["ATR_Pct", "Spread_ATR_Ratio", "DXY_XAU_BetaDiverg", "Zone_SL_Buy", "Zone_SL_Sell", "Zone_Clearance_Buy", "Zone_Clearance_Sell",
         "Bull_Sweep_Rec6", "Bear_Sweep_Rec6", "Bull_Sweep_Rec20", "Bear_Sweep_Rec20", "Body_ATR_Signed", "LoWick_ATR", "UpWick_ATR",
         "Dist_Projected_Upper", "Dist_Projected_Lower", "Slanted_Position"]
    ))
    if extra_m15_df is not None:
        m15_keep = ["RSI_14", "ADX_14", "ATR_Pct", "H1_Trend_Strength", "Trend_H4_Bull", "Sweep_Rej_Bull_Score", "Sweep_Rej_Bear_Score", "Buy_TP_Headroom", "Sell_TP_Headroom"]
        ren = extra_m15_df[m15_keep].rename(columns={col: f"M15_{col}" for col in m15_keep}).reset_index().rename(columns={"index": "m15_time", "time": "m15_time"})
        if "m15_time" not in ren.columns: ren = ren.rename(columns={ren.columns[0]: "m15_time"})
        ren["m15_time"] = ren["m15_time"] + pd.Timedelta(minutes=15)  # strictly completed M15 bar!
        merged = pd.merge_asof(pd.DataFrame({"time": base.index}).sort_values("time"), ren.sort_values("m15_time"),
                               left_on="time", right_on="m15_time", direction="backward").set_index("time")
        for col in [f"M15_{m}" for m in m15_keep]:
            base[col] = merged[col].fillna(0.0).values
            if col not in feat_cols: feat_cols.append(col)
    feat_cols = [col for col in feat_cols if col in base.columns]
    for col in feat_cols:
        base[col] = base[col].replace([np.inf, -np.inf], np.nan).fillna(0.0)
    return base, feat_cols

def build_asymmetric_outcomes(df, h, tp_b, sl_b, tp_s, sl_s):
    cl = df["close"].values.astype(float); hi = df["high"].values.astype(float); lo = df["low"].values.astype(float)
    n = len(cl)
    bw = np.zeros(n, dtype=bool); sw = np.zeros(n, dtype=bool)
    yb = np.zeros(n, dtype=float); ys = np.zeros(n, dtype=float)  # realized pnl per bar
    y3 = np.zeros(n, dtype=int)
    for i in range(n - h):
        c0 = cl[i]; tb, sb = tp_b[i], sl_b[i]; ts, ss = tp_s[i], sl_s[i]
        bh = 0; bk = 9999; sh = 0; sk = 9999
        for k in range(1, h + 1):
            if lo[i + k] <= c0 - sb: bh = -1; bk = k; break
            if hi[i + k] >= c0 + tb: bh =  1; bk = k; break
        for k in range(1, h + 1):
            if hi[i + k] >= c0 + ss: sh = -1; sk = k; break
            if lo[i + k] <= c0 - ts: sh =  1; sk = k; break
        if bh == 0:
            yb[i] = (cl[i + h] - c0) - FRICTION; bw[i] = yb[i] > 0.0
        else:
            yb[i] = (tb if bh == 1 else -sb) - FRICTION; bw[i] = (bh == 1)
        if sh == 0:
            ys[i] = (c0 - cl[i + h]) - FRICTION; sw[i] = ys[i] > 0.0
        else:
            ys[i] = (ts if sh == 1 else -ss) - FRICTION; sw[i] = (sh == 1)
        if bh == 1 and sh != 1: y3[i] = 1
        elif sh == 1 and bh != 1: y3[i] = 2
        elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2
    return y3, bw, sw, yb, ys

def eval_exec(df, sig, h, tp_b, sl_b, tp_s, sl_s):
    cl = df["close"].values.astype(float); hi = df["high"].values.astype(float); lo = df["low"].values.astype(float)
    n = len(cl); pnls = []; i = 0
    while i < n - 1:
        s = sig[i]
        if s == 0: i += 1; continue
        en = cl[i]; td = tp_b[i] if s == 1 else tp_s[i]; sd = sl_b[i] if s == 1 else sl_s[i]
        end = min(n - 1, i + h); ex = end
        rp = (cl[end] - en) if s == 1 else (en - cl[end])
        for j in range(i + 1, end + 1):
            if s == 1:
                if lo[j] <= en - sd: rp = -sd; ex = j; break
                if hi[j] >= en + td: rp =  td; ex = j; break
            else:
                if hi[j] >= en + sd: rp = -sd; ex = j; break
                if lo[j] <= en - td: rp =  td; ex = j; break
        pnls.append(rp - FRICTION); i = ex + 1
    if not pnls: return dict(trades=0, wins=0, wr=0.0, pnl=0.0, pf=0.0, dd=0.0, avg_w=0.0, avg_l=0.0)
    a = np.array(pnls); eq = np.cumsum(a); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    w_arr = a[a > 0]; l_arr = -a[a <= 0]
    return dict(
        trades=len(a), wins=int((a > 0).sum()), wr=100.0 * float((a > 0).mean()),
        pnl=float(a.sum()), pf=float(w_arr.sum()) / float(l_arr.sum()) if l_arr.sum() > 1e-9 else 99.0,
        dd=float(np.max(np.maximum(0.0, pk - eq))),
        avg_w=float(w_arr.mean()) if len(w_arr) else 0.0, avg_l=float(l_arr.mean()) if len(l_arr) else 0.0,
    )

def cusum_events(df, k_atr=1.2):
    cl = df["close"].values.astype(float); atr = df["ATR_14_Abs"].values.astype(float)
    n = len(cl); ev = np.zeros(n, dtype=bool); sp = 0.0; sn = 0.0
    for i in range(1, n):
        th = max(atr[i] * k_atr, 1.5); d = cl[i] - cl[i - 1]
        sp = max(0.0, sp + d); sn = min(0.0, sn + d)
        if sp > th: sp = 0.0; ev[i] = True
        elif sn < -th: sn = 0.0; ev[i] = True
    return ev

m15_s = max(df_m15_80k.index[0], df_dxy_m15.index[0])
df_m15_f, FEATS_M15 = build_pov_zone_features(df_m15_80k[df_m15_80k.index >= m15_s], df_h1, df_h4, df_dxy_m15)
m5_s = max(df_m5_80k.index[0], df_dxy_m5.index[0], pd.Timestamp("2025-10-21"))
df_m5_f, FEATS_M5   = build_pov_zone_features(df_m5_80k[df_m5_80k.index >= m5_s], df_h1, df_h4, df_dxy_m5, extra_m15_df=df_m15_f)

m15_oo_i = df_m15_f.index.get_indexer([oos_start_ts], method="bfill")[0]
df15_25_tr = df_m15_f[(df_m15_f.index >= "2025-10-21") & (np.arange(len(df_m15_f)) < m15_oo_i - 96)].copy()
df15_75_tr = df_m15_f.iloc[: m15_oo_i - 96].copy()
df15_oo    = df_m15_f.iloc[m15_oo_i:].copy()
oos_days   = (df15_oo.index[-1] - df15_oo.index[0]).total_seconds() / 86400.0

m5_oo_i    = df_m5_f.index.get_indexer([oos_start_ts], method="bfill")[0]
df5_tr     = df_m5_f.iloc[: m5_oo_i - 288].copy()
df5_oo     = df_m5_f.iloc[m5_oo_i:].copy()

P_LGBM_M = dict(objective="multiclass", num_class=3, n_estimators=360, learning_rate=0.022,
                max_depth=5, num_leaves=20, min_child_samples=65, subsample=0.8, subsample_freq=1,
                colsample_bytree=0.6, reg_alpha=1.5, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1)
P_LGBM_B = dict(objective="binary", n_estimators=320, learning_rate=0.022,
                max_depth=4, num_leaves=15, min_child_samples=60, subsample=0.8, subsample_freq=1,
                colsample_bytree=0.6, reg_alpha=1.5, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1)

# ---------------------------------------------------------------------------
# PART 1: PURE LIGHTGBM M15 — FIXED vs ZONE-BASED R:R (1:1, 1:1.5, 1:2, & MODEL-PICKED R:R)
# ---------------------------------------------------------------------------
print("=" * 110)
print("PART 1: PURE LIGHTGBM ONLY (M15_25k & M15_75k, H=48=12h) — ZONE-ANCHORED SL + R:R (1:1 / 1:1.5 / 1:2 / LGBM-EV)")
print("=" * 110)
def make_barriers(df_in, mode, rr=1.5):
    if mode == "fixed":
        n = len(df_in); a = np.full(n, 8.5); b = np.full(n, 6.5)
        return a, b, a.copy(), b.copy()
    slb = df_in["Zone_SL_Buy"].values; sls = df_in["Zone_SL_Sell"].values
    return np.maximum(slb * rr, 4.5), slb, np.maximum(sls * rr, 4.5), sls

for data_tag, df_tr in [("M15_25k_Recent", df15_25_tr), ("M15_75k_3Year", df15_75_tr)]:
    print(f"\n  [{data_tag}] (Train={len(df_tr)} bars, OOS={len(df15_oo)} bars = {oos_days:.1f} days)")
    Xtr = df_tr[FEATS_M15].values.astype(float); Xoo = df15_oo[FEATS_M15].values.astype(float)

    # A) Single fixed or fixed-RR setups
    for name, mode, rr in [("Fixed_8.5/6.5", "fixed", 1.31), ("ZoneSL_RR_1:1.0", "zone", 1.0),
                           ("ZoneSL_RR_1:1.5", "zone", 1.5), ("ZoneSL_RR_1:2.0", "zone", 2.0)]:
        tb_tr, sb_tr, ts_tr, ss_tr = make_barriers(df_tr, mode, rr)
        tb_oo, sb_oo, ts_oo, ss_oo = make_barriers(df15_oo, mode, rr)
        y3, _, _, _, _ = build_asymmetric_outcomes(df_tr, 48, tb_tr, sb_tr, ts_tr, ss_tr)
        models = [LGBMClassifier(**P_LGBM_M, random_state=sd).fit(Xtr, y3) for sd in SEEDS3]
        poo = sum(m.predict_proba(Xoo) for m in models) / len(models)
        for th in [0.51, 0.545]:
            sig = np.where((poo[:, 1] >= th) & (poo[:, 1] > poo[:, 2]), 1, np.where((poo[:, 2] >= th) & (poo[:, 2] > poo[:, 1]), -1, 0))
            r = eval_exec(df15_oo, sig, 48, tb_oo, sb_oo, ts_oo, ss_oo)
            mo_pnl = r["pnl"] * (30.0 / oos_days)
            print(f"    {name:16s} Raw>={th:.3f} | OOS:{r['trades']:3d}tr WR={r['wr']:4.1f}% Net=${r['pnl']:+6.2f} (${mo_pnl:+5.1f}/mo @0.01) PF={r['pf']:4.2f} DD=${r['dd']:5.1f} (W:+${r['avg_w']:.2f}/L:-${r['avg_l']:.2f})")

    # B) MODEL-PICKED DYNAMIC R:R: Pure LightGBM chooses direction + best of {1:1.0, 1:1.5, 1:2.0} per bar by Expected Value!
    # Stage-1 LightGBM on Zone 1:1.5 predicts direction; 3 Binary LightGBM Meta classifiers (one per R:R 1.0/1.5/2.0) score win probability!
    tb15, sb15, ts15, ss15 = make_barriers(df_tr, "zone", 1.5)
    y3_15, _, _, _, _ = build_asymmetric_outcomes(df_tr, 48, tb15, sb15, ts15, ss15)
    n_tr = len(Xtr); fs = n_tr // 5; oof_s1 = np.zeros((n_tr, 3))
    for k in range(5):
        s, e = k * fs, (k + 1) * fs if k < 4 else n_tr
        ti = [j for j in range(n_tr) if j < max(0, s - 96) or j >= min(n_tr, e + 96)]
        oof_s1[s:e] = LGBMClassifier(**P_LGBM_M, random_state=42).fit(Xtr[ti], y3_15[ti]).predict_proba(Xtr[s:e])
    s1_full = [LGBMClassifier(**P_LGBM_M, random_state=sd).fit(Xtr, y3_15) for sd in SEEDS3]
    p_s1_oo = sum(m.predict_proba(Xoo) for m in s1_full) / len(s1_full)

    pdir_tr = np.where(oof_s1[:, 1] - oof_s1[:, 2] >= 0.08, 1, np.where(oof_s1[:, 2] - oof_s1[:, 1] >= 0.08, -1, 0))
    pdir_oo = np.where(p_s1_oo[:, 1] - p_s1_oo[:, 2] >= 0.08, 1, np.where(p_s1_oo[:, 2] - p_s1_oo[:, 1] >= 0.08, -1, 0))
    Xm_tr = np.column_stack([Xtr, oof_s1, (pdir_tr == 1).astype(float)])
    Xm_oo = np.column_stack([Xoo, p_s1_oo, (pdir_oo == 1).astype(float)])
    act = np.where(pdir_tr != 0)[0]

    rr_list = [1.0, 1.5, 2.0]
    ev_oo_mat = np.zeros((len(Xoo), len(rr_list)))
    tpb_map = {}; slb_map = {}; tps_map = {}; sls_map = {}
    for ri, rr in enumerate(rr_list):
        tb_t, sb_t, ts_t, ss_t = make_barriers(df_tr, "zone", rr)
        tb_o, sb_o, ts_o, ss_o = make_barriers(df15_oo, "zone", rr)
        tpb_map[ri], slb_map[ri], tps_map[ri], sls_map[ri] = tb_o, sb_o, ts_o, ss_o
        _, bw, sw, _, _ = build_asymmetric_outcomes(df_tr, 48, tb_t, sb_t, ts_t, ss_t)
        ym = np.where(pdir_tr == 1, bw.astype(int), np.where(pdir_tr == -1, sw.astype(int), 0))
        pm_oo = np.zeros(len(Xoo))
        for sd in SEEDS3:
            m2 = LGBMClassifier(**P_LGBM_B, random_state=sd).fit(Xm_tr[act], ym[act])
            pm_oo += m2.predict_proba(Xm_oo)[:, 1] / len(SEEDS3)
        tp_active_o = np.where(pdir_oo == 1, tb_o, ts_o)
        sl_active_o = np.where(pdir_oo == 1, sb_o, ss_o)
        ev_oo_mat[:, ri] = pm_oo * tp_active_o - (1.0 - pm_oo) * sl_active_o - FRICTION

    best_ri = np.argmax(ev_oo_mat, axis=1)
    best_ev = np.max(ev_oo_mat, axis=1)
    for ev_th in [0.40, 0.80, 1.20]:
        sig = np.where((pdir_oo != 0) & (best_ev >= ev_th), pdir_oo, 0)
        tp_dyn = np.choose(best_ri, [np.where(pdir_oo == 1, tpb_map[r], tps_map[r]) for r in range(3)])
        sl_dyn = np.choose(best_ri, [np.where(pdir_oo == 1, slb_map[r], sls_map[r]) for r in range(3)])
        r = eval_exec(df15_oo, sig, 48, tp_dyn, sl_dyn, tp_dyn, sl_dyn)
        picks = [int((best_ri[sig != 0] == rr_i).sum()) for rr_i in range(3)]
        mo_pnl = r["pnl"] * (30.0 / oos_days)
        print(f"    ZoneLGBM_DynRR EV>=${ev_th:.2f} | OOS:{r['trades']:3d}tr WR={r['wr']:4.1f}% Net=${r['pnl']:+6.2f} (${mo_pnl:+5.1f}/mo) PF={r['pf']:4.2f} DD=${r['dd']:5.1f} RRpicks(1/1.5/2)={picks}")

# ---------------------------------------------------------------------------
# PART 2: PURE LIGHTGBM ONLY ON M5_CUSUM1.2 TWO-STAGE META (NO DL / NO XGB)
#         Compare Meta thresholds 0.52..0.58 + Dynamic Zone SL vs Fixed $8.50/$6.50
# ---------------------------------------------------------------------------
print("\n" + "=" * 110)
print("PART 2: PURE LIGHTGBM ONLY ON M5_CUSUM1.2 (2-Stage LGBM -> Meta-LGBM, NO Deep Learning / NO XGBoost)")
print("=" * 110)

def run_m5_pure_lgbm(mode_label, bar_mode="fixed", rr=1.31):
    ev5_tr = cusum_events(df5_tr, 1.2); ev5_oo = cusum_events(df5_oo, 1.2)
    tb_t, sb_t, ts_t, ss_t = make_barriers(df5_tr, bar_mode, rr)
    tb_o, sb_o, ts_o, ss_o = make_barriers(df5_oo, bar_mode, rr)
    y5_tr, _, _, _, _ = build_asymmetric_outcomes(df5_tr, 96, tb_t, sb_t, ts_t, ss_t)
    _, _, _, bw_t_raw, sw_t_raw = None, None, None, None, None
    _, bw5, sw5, _, _ = build_asymmetric_outcomes(df5_tr, 96, tb_t, sb_t, ts_t, ss_t)

    X5t = df5_tr[FEATS_M5].values.astype(float)[ev5_tr]; y5t = y5_tr[ev5_tr]
    X5o = df5_oo[FEATS_M5].values.astype(float)[ev5_oo]
    bw_ev = bw5[ev5_tr]; sw_ev = sw5[ev5_tr]
    ev_tr_pos = np.where(ev5_tr)[0]; ev_oo_pos = np.where(ev5_oo)[0]

    n_e = len(X5t); fs_e = n_e // 5; oof1 = np.zeros((n_e, 3))
    for k in range(5):
        s, e = k * fs_e, (k + 1) * fs_e if k < 4 else n_e
        ti = [j for j in range(n_e) if j < max(0, s - 60) or j >= min(n_e, e + 60)]
        oof1[s:e] = LGBMClassifier(**P_LGBM_M, random_state=42).fit(X5t[ti], y5t[ti]).predict_proba(X5t[s:e])
    s1_m = [LGBMClassifier(**P_LGBM_M, random_state=sd).fit(X5t, y5t) for sd in SEEDS3]
    p_s1_o = sum(m.predict_proba(X5o) for m in s1_m) / len(s1_m)

    pdir_t = np.where(oof1[:, 1] - oof1[:, 2] >= 0.06, 1, np.where(oof1[:, 2] - oof1[:, 1] >= 0.06, -1, 0))
    pdir_o = np.where(p_s1_o[:, 1] - p_s1_o[:, 2] >= 0.06, 1, np.where(p_s1_o[:, 2] - p_s1_o[:, 1] >= 0.06, -1, 0))
    ym_t = np.where(pdir_t == 1, bw_ev.astype(int), np.where(pdir_t == -1, sw_ev.astype(int), 0))
    Xm_t = np.column_stack([X5t, oof1, (pdir_t == 1).astype(float)])
    Xm_o = np.column_stack([X5o, p_s1_o, (pdir_o == 1).astype(float)])
    act = np.where(pdir_t != 0)[0]

    s2_m = [LGBMClassifier(**P_LGBM_B, random_state=sd).fit(Xm_t[act], ym_t[act]) for sd in SEEDS3]
    pm_o = sum(m.predict_proba(Xm_o)[:, 1] for m in s2_m) / len(s2_m)

    # Purged 15-path CPCV for Stage-2 Meta + Strict 4-Fold Expanding WFA!
    g_sz5 = len(df5_tr) // 6
    groups5 = [(g * g_sz5, (g + 1) * g_sz5 if g < 5 else len(df5_tr)) for g in range(6)]
    df5_all = pd.concat([df5_tr, df5_oo], axis=0)
    wfa_cuts = [int(len(df5_tr) * r) for r in (0.45, 0.62, 0.79)] + [len(df5_tr)]

    # Precompute WFA folds cleanly for Pure LightGBM
    wfa_fold_preds = []
    for fi, cut in enumerate(wfa_cuts):
        end_i = wfa_cuts[fi + 1] if fi + 1 < len(wfa_cuts) else len(df5_all)
        te_s = len(df5_tr) + 288 if fi == 3 else cut + 288
        wtr = df5_all.iloc[:cut]; wte = df5_all.iloc[te_s:end_i]
        ewtr = cusum_events(wtr, 1.2); ewte = cusum_events(wte, 1.2)
        tbt, sbt, tst, sst = make_barriers(wtr, bar_mode, rr)
        tbe, sbe, tse, sse = make_barriers(wte, bar_mode, rr)
        yw3, bww, sww, _, _ = build_asymmetric_outcomes(wtr, 96, tbt, sbt, tst, sst)
        Xwtr = wtr[FEATS_M5].values.astype(float)[ewtr]; ywtr = yw3[ewtr]
        Xwte = wte[FEATS_M5].values.astype(float)[ewte]
        ne_w = len(Xwtr); fs_w = ne_w // 5; oof_w = np.zeros((ne_w, 3))
        for kk in range(5):
            ss, ee = kk * fs_w, (kk + 1) * fs_w if kk < 4 else ne_w
            rti = [j for j in range(ne_w) if j < max(0, ss - 60) or j >= min(ne_w, ee + 60)]
            oof_w[ss:ee] = LGBMClassifier(**P_LGBM_M, random_state=42).fit(Xwtr[rti], ywtr[rti]).predict_proba(Xwtr[ss:ee])
        p_w1 = sum(LGBMClassifier(**P_LGBM_M, random_state=sd).fit(Xwtr, ywtr).predict_proba(Xwte) for sd in SEEDS3) / 3.0
        dt_w = np.where(oof_w[:, 1] - oof_w[:, 2] >= 0.06, 1, np.where(oof_w[:, 2] - oof_w[:, 1] >= 0.06, -1, 0))
        de_w = np.where(p_w1[:, 1] - p_w1[:, 2] >= 0.06, 1, np.where(p_w1[:, 2] - p_w1[:, 1] >= 0.06, -1, 0))
        ym_w = np.where(dt_w == 1, bww[ewtr].astype(int), np.where(dt_w == -1, sww[ewtr].astype(int), 0))
        Xmt_w = np.column_stack([Xwtr, oof_w, (dt_w == 1).astype(float)])[dt_w != 0]
        Xme_w = np.column_stack([Xwte, p_w1, (de_w == 1).astype(float)])
        pm_w = sum(LGBMClassifier(**P_LGBM_B, random_state=sd).fit(Xmt_w, ym_w[dt_w != 0]).predict_proba(Xme_w)[:, 1] for sd in SEEDS3) / 3.0
        wfa_fold_preds.append((wte, np.where(ewte)[0], de_w, pm_w, tbe, sbe, tse, sse))

    print(f"\n  [{mode_label}] (CUSUM TrainEv={n_e}, OOSEv={len(X5o)})")
    for mth in [0.52, 0.54, 0.56, 0.58]:
        sig_o = np.zeros(len(df5_oo), dtype=int)
        sig_o[ev_oo_pos] = np.where((pdir_o != 0) & (pm_o >= mth), pdir_o, 0)
        ro = eval_exec(df5_oo, sig_o, 96, tb_o, sb_o, ts_o, ss_o)

        # WFA check
        wfa_pos = 0; wfa_pnls = []; wfa_tr = 0; wfa_w = 0
        for wte, epos, de_w, pm_w, tbe, sbe, tse, sse in wfa_fold_preds:
            sf = np.zeros(len(wte), dtype=int); sf[epos] = np.where((de_w != 0) & (pm_w >= mth), de_w, 0)
            rw = eval_exec(wte, sf, 96, tbe, sbe, tse, sse)
            if rw["pnl"] > 0: wfa_pos += 1
            wfa_pnls.append(round(rw["pnl"], 1)); wfa_tr += rw["trades"]; wfa_w += rw["wins"]

        # CPCV check
        cp_pos = 0; cp_pnls = []
        for c1, c2 in itertools.combinations(range(6), 2):
            bar_te = np.zeros(len(df5_tr), dtype=bool); ev_tok = np.ones(n_e, dtype=bool); ev_eok = np.zeros(n_e, dtype=bool)
            for g in (c1, c2):
                gs, ge = groups5[g]; bar_te[gs:ge] = True
                for jx, bp in enumerate(ev_tr_pos):
                    if gs <= bp < ge: ev_eok[jx] = True
                    if gs - 288 <= bp < ge + 288: ev_tok[jx] = False
            act_c = np.where(ev_tok & (pdir_t != 0))[0]
            mc = LGBMClassifier(**P_LGBM_B, random_state=42).fit(Xm_t[act_c], ym_t[act_c])
            pmc = mc.predict_proba(Xm_t[ev_eok])[:, 1]
            sc = np.zeros(len(df5_tr), dtype=int); sc[ev_tr_pos[ev_eok]] = np.where((pdir_t[ev_eok] != 0) & (pmc >= mth), pdir_t[ev_eok], 0)
            rc = eval_exec(df5_tr.iloc[bar_te], sc[bar_te], 96, tb_t[bar_te], sb_t[bar_te], ts_t[bar_te], ss_t[bar_te])
            if rc["pnl"] > 0: cp_pos += 1
            cp_pnls.append(rc["pnl"])
        mo_01 = ro["pnl"] * (30.0 / oos_days)
        print(f"    Meta>={mth:.2f} | OOS: {ro['trades']:3d}tr WR={ro['wr']:4.1f}% Net=${ro['pnl']:+6.2f} (${mo_01:+5.1f}/mo @0.01 | ${mo_01*5:+6.1f}/mo @0.05) PF={ro['pf']:4.2f} DD=${ro['dd']:5.1f} | WFA={wfa_pos}/4 {wfa_pnls} | CPCV={cp_pos}/15+ PBO={(15-cp_pos)/15*100:4.1f}% Mean=${np.mean(cp_pnls):+5.1f}")

run_m5_pure_lgbm("M5_CUSUM1.2_PureLGBM_Fixed_8.5/6.5", "fixed", 1.31)
run_m5_pure_lgbm("M5_CUSUM1.2_PureLGBM_ZoneSL_RR1.5", "zone", 1.50)
run_m5_pure_lgbm("M5_CUSUM1.2_PureLGBM_ZoneSL_RR2.0", "zone", 2.00)

print(f"\nCompleted in {time.time()-t0:.1f}s.")
