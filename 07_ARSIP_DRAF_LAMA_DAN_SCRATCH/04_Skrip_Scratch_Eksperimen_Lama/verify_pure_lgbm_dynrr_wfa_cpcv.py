"""
Strict WFA (4-Fold), Purged CPCV (15-Path PBO), and Clean Zero-Overlap 10-Dummy Stress Test
for PURE LIGHTGBM ONLY (NO Deep Learning / NO XGBoost):
  1) M15_75k ZoneLGBM_DynRR (EV >= $0.40, EV >= $0.80)
  2) M15_25k ZoneSL_RR1.0 (Raw >= 0.545) & M15_25k ZoneLGBM_DynRR (EV >= $0.80)
Zero-leakage, zero-in-sample-bootstrap-overlap on Dummy D01..D10!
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
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
df_m15_80k = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 80000))
df_h1      = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1,  0, 45000))
df_h4      = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4,  0, 13000))
df_dxy_m15 = to_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 80000))
mt5.shutdown()

oos_start_ts = df_m15_80k.index[-5000]
last_complete = df_m15_80k.index[-2]
df_m15_80k = df_m15_80k[df_m15_80k.index <= last_complete].copy()
m15_s = max(df_m15_80k.index[0], df_dxy_m15.index[0])

JUNK_7 = {"Session_Asia", "ATR_14", "Macro_Post_Event_Decay", "Struct_Trend_Score",
          "H1_EMA50_Slope", "BB_Bandwidth", "Overextension_EMA9"}
FEATS_61 = [c for c in rmp.FEATS_SKRIPSI_65 if c not in JUNK_7] + ["VarRatio_4_16", "GK_Vol_Ratio", "MTF_Trend_Align", "VWAP_Session_Z"]
FEATS_61 = [c for c in FEATS_61 if c != "BB_Pos"] + ["Kaufman_ER_12"]

def build_features(df_base, df_h1_in, df_h4_in, df_dxy_in):
    dxy_al = pd.merge_asof(
        pd.DataFrame({"time": df_base.index}).sort_values("time"),
        df_dxy_in.rename_axis("dt").reset_index().sort_values("dt"),
        left_on="time", right_on="dt", direction="backward"
    ).set_index("time")[["open", "high", "low", "close", "tick_volume"]]
    base = rmp.extract_real_macro_features(df_base, df_h1=df_h1_in, df_h4=df_h4_in, df_dxy=dxy_al).copy()
    if "Macro_Volatility_Regime" in base.columns:
        base["Macro_Volatility_Regime"] = base["Macro_Volatility_Regime"].ffill().fillna(1.0)
    c = base["close"].astype(float); o = base["open"].astype(float); h = base["high"].astype(float); l = base["low"].astype(float)
    v = np.maximum(base["tick_volume"].astype(float), 1.0); idx = base.index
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

    sw_lo8  = l.rolling(8, min_periods=1).min(); sw_hi8  = h.rolling(8, min_periods=1).max()
    sw_lo20 = l.rolling(20, min_periods=1).min(); sw_hi20 = h.rolling(20, min_periods=1).max()
    zone_sl_buy  = np.clip((c - sw_lo8) + 0.30 * atr_val, np.maximum(0.75 * atr_val, 3.5), np.maximum(2.0 * atr_val, 14.0))
    zone_sl_sell = np.clip((sw_hi8 - c) + 0.30 * atr_val, np.maximum(0.75 * atr_val, 3.5), np.maximum(2.0 * atr_val, 14.0))
    base["Zone_SL_Buy"] = zone_sl_buy; base["Zone_SL_Sell"] = zone_sl_sell
    base["Zone_Clearance_Buy"]  = np.clip((sw_hi20 - c) / np.maximum(zone_sl_buy, 1.0), 0.0, 6.0)
    base["Zone_Clearance_Sell"] = np.clip((c - sw_lo20) / np.maximum(zone_sl_sell, 1.0), 0.0, 6.0)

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
    base["DXY_XAU_BetaDiverg"] = np.clip((base["XAU_Return_1"] + base["DXY_Return_1"]) * 100.0, -3.0, 3.0) if "DXY_Return_1" in base.columns else 0.0

    feat_cols = [col for col in list(dict.fromkeys(
        FEATS_61 + list(rmp.PRO_INSTITUTIONAL_8) + pdl.POV_EXTRA_COLS +
        ["ATR_Pct", "Spread_ATR_Ratio", "DXY_XAU_BetaDiverg", "Zone_SL_Buy", "Zone_SL_Sell", "Zone_Clearance_Buy", "Zone_Clearance_Sell",
         "Bull_Sweep_Rec6", "Bear_Sweep_Rec6", "Bull_Sweep_Rec20", "Bear_Sweep_Rec20", "Body_ATR_Signed", "LoWick_ATR", "UpWick_ATR",
         "Dist_Projected_Upper", "Dist_Projected_Lower", "Slanted_Position"]
    )) if col in base.columns]
    for col in feat_cols:
        base[col] = base[col].replace([np.inf, -np.inf], np.nan).fillna(0.0)
    return base, feat_cols

def build_outcomes(df, h=48, rr=1.5):
    cl = df["close"].values.astype(float); hi = df["high"].values.astype(float); lo = df["low"].values.astype(float)
    sb = df["Zone_SL_Buy"].values.astype(float); ss = df["Zone_SL_Sell"].values.astype(float)
    tb = np.maximum(sb * rr, 4.5); ts = np.maximum(ss * rr, 4.5)
    n = len(cl); y3 = np.zeros(n, dtype=int); bw = np.zeros(n, dtype=bool); sw = np.zeros(n, dtype=bool)
    for i in range(n - h):
        c0 = cl[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
        for k in range(1, h + 1):
            if lo[i + k] <= c0 - sb[i]: bh = -1; bk = k; break
            if hi[i + k] >= c0 + tb[i]: bh =  1; bk = k; break
        for k in range(1, h + 1):
            if hi[i + k] >= c0 + ss[i]: sh = -1; sk = k; break
            if lo[i + k] <= c0 - ts[i]: sh =  1; sk = k; break
        bw[i] = (bh == 1) if bh != 0 else ((cl[i + h] - c0 - FRICTION) > 0.0)
        sw[i] = (sh == 1) if sh != 0 else ((c0 - cl[i + h] - FRICTION) > 0.0)
        if bh == 1 and sh != 1: y3[i] = 1
        elif sh == 1 and bh != 1: y3[i] = 2
        elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2
    return y3, bw, sw, tb, sb, ts, ss

def eval_exec(df, sig, tp_b, sl_b, tp_s, sl_s, h=48, friction=FRICTION):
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
        pnls.append(rp - friction); i = ex + 1
    if not pnls: return dict(trades=0, wr=0.0, pnl=0.0, pf=0.0, dd=0.0)
    a = np.array(pnls); eq = np.cumsum(a); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    w_s = float(a[a > 0].sum()); l_s = float(-a[a <= 0].sum())
    return dict(trades=len(a), wr=100.0 * float((a > 0).mean()), pnl=float(a.sum()),
                pf=(w_s / l_s if l_s > 1e-9 else 99.0), dd=float(np.max(np.maximum(0.0, pk - eq))))

P_M = dict(objective="multiclass", num_class=3, n_estimators=320, learning_rate=0.025,
           max_depth=5, num_leaves=20, min_child_samples=65, subsample=0.8, subsample_freq=1,
           colsample_bytree=0.6, reg_alpha=1.5, reg_lambda=6.0, min_split_gain=0.02, n_jobs=4, verbose=-1)
P_B = dict(objective="binary", n_estimators=280, learning_rate=0.025,
           max_depth=4, num_leaves=15, min_child_samples=60, subsample=0.8, subsample_freq=1,
           colsample_bytree=0.6, reg_alpha=1.5, reg_lambda=6.0, min_split_gain=0.02, n_jobs=4, verbose=-1)

df_all, FEATS = build_features(df_m15_80k[df_m15_80k.index >= m15_s], df_h1, df_h4, df_dxy_m15)
oo_i = df_all.index.get_indexer([oos_start_ts], method="bfill")[0]
X_all = df_all[FEATS].values.astype(float)

rr_list = [1.0, 1.5, 2.0]
y3_map = {}; bw_map = {}; sw_map = {}; bar_map = {}
for rr in rr_list:
    y3_v, bw_v, sw_v, tb_v, sb_v, ts_v, ss_v = build_outcomes(df_all, 48, rr)
    y3_map[rr] = y3_v; bw_map[rr] = bw_v; sw_map[rr] = sw_v; bar_map[rr] = (tb_v, sb_v, ts_v, ss_v)

def run_dynrr_block(tr_idx, te_idx):
    Xtr = X_all[tr_idx]; Xte = X_all[te_idx]
    y15 = y3_map[1.5][tr_idx]
    ntr = len(tr_idx); fs = ntr // 5; oof = np.zeros((ntr, 3))
    for k in range(5):
        s, e = k * fs, (k + 1) * fs if k < 4 else ntr
        ti = [j for j in range(ntr) if j < max(0, s - 96) or j >= min(ntr, e + 96)]
        oof[s:e] = LGBMClassifier(**P_M, random_state=42).fit(Xtr[ti], y15[ti]).predict_proba(Xtr[s:e])
    p_te = sum(LGBMClassifier(**P_M, random_state=sd).fit(Xtr, y15).predict_proba(Xte) for sd in (11, 42)) / 2.0
    d_tr = np.where(oof[:, 1] - oof[:, 2] >= 0.08, 1, np.where(oof[:, 2] - oof[:, 1] >= 0.08, -1, 0))
    d_te = np.where(p_te[:, 1] - p_te[:, 2] >= 0.08, 1, np.where(p_te[:, 2] - p_te[:, 1] >= 0.08, -1, 0))
    Xmtr = np.column_stack([Xtr, oof, (d_tr == 1).astype(float)]); Xmte = np.column_stack([Xte, p_te, (d_te == 1).astype(float)])
    act = np.where(d_tr != 0)[0]
    ev_mat = np.zeros((len(te_idx), 3))
    tp_sel = {}; sl_sel = {}
    for ri, rr in enumerate(rr_list):
        ym = np.where(d_tr == 1, bw_map[rr][tr_idx].astype(int), np.where(d_tr == -1, sw_map[rr][tr_idx].astype(int), 0))
        pm = sum(LGBMClassifier(**P_B, random_state=sd).fit(Xmtr[act], ym[act]).predict_proba(Xmte)[:, 1] for sd in (11, 42)) / 2.0
        tb_e, sb_e, ts_e, ss_e = [arr[te_idx] for arr in bar_map[rr]]
        tpa = np.where(d_te == 1, tb_e, ts_e); sla = np.where(d_te == 1, sb_e, ss_e)
        tp_sel[ri] = tpa; sl_sel[ri] = sla
        ev_mat[:, ri] = pm * tpa - (1.0 - pm) * sla - FRICTION
    bri = np.argmax(ev_mat, axis=1); bev = np.max(ev_mat, axis=1)
    tp_dyn = np.choose(bri, [tp_sel[r] for r in range(3)])
    sl_dyn = np.choose(bri, [sl_sel[r] for r in range(3)])
    return d_te, bev, tp_dyn, sl_dyn, p_te, Xte

def audit_dataset(tag, start_i):
    tr_end = oo_i - 96
    print("=" * 104)
    print(f"[{tag}] TrainRange={df_all.index[start_i]} .. {df_all.index[tr_end]} ({tr_end-start_i} bars) | OOS={len(df_all)-oo_i} bars")
    print("=" * 104)

    # 1) 4-Fold Expanding WFA
    n_span = oo_i - start_i
    cuts = [start_i + int(n_span * r) for r in (0.45, 0.62, 0.79)] + [oo_i]
    wfa_dyn = {0.40: [], 0.80: []}; wfa_rr1 = []
    for fi, ci in enumerate(cuts):
        ei = cuts[fi + 1] if fi + 1 < len(cuts) else len(df_all)
        tr_i = np.arange(start_i, ci - 96); te_i = np.arange(ci, ei)
        d_te, bev, tp_d, sl_d, _, _ = run_dynrr_block(tr_i, te_i)
        sub_df = df_all.iloc[te_i]
        for eth in (0.40, 0.80):
            sig = np.where((d_te != 0) & (bev >= eth), d_te, 0)
            wfa_dyn[eth].append(eval_exec(sub_df, sig, tp_d, sl_d, tp_d, sl_d))
        # Also test RR1.0 raw>=0.545 directly for fair comparison
        m1 = LGBMClassifier(**P_M, random_state=42).fit(X_all[tr_i], y3_map[1.0][tr_i])
        p1 = m1.predict_proba(X_all[te_i])
        s1 = np.where((p1[:, 1] >= 0.545) & (p1[:, 1] > p1[:, 2]), 1, np.where((p1[:, 2] >= 0.545) & (p1[:, 2] > p1[:, 1]), -1, 0))
        tb1, sb1, ts1, ss1 = [a[te_i] for a in bar_map[1.0]]
        wfa_rr1.append(eval_exec(sub_df, s1, tb1, sb1, ts1, ss1))

    for eth in (0.40, 0.80):
        pnls = [round(r["pnl"], 1) for r in wfa_dyn[eth]]
        pos = sum(1 for x in pnls if x > 0)
        tot_tr = sum(r["trades"] for r in wfa_dyn[eth]); tot_net = sum(r["pnl"] for r in wfa_dyn[eth])
        print(f"  4-Fold WFA ZoneLGBM_DynRR EV>={eth:.2f}: {pos}/4+ folds={pnls} | Agg={tot_tr}tr Net=${tot_net:+.2f}")
    p_rr1 = [round(r["pnl"], 1) for r in wfa_rr1]
    print(f"  4-Fold WFA ZoneSL_RR1.0 Raw>=0.545: {sum(x>0 for x in p_rr1)}/4+ folds={p_rr1} | Agg={sum(r['trades'] for r in wfa_rr1)}tr Net=${sum(r['pnl'] for r in wfa_rr1):+.2f}")

    # 2) 15-Path Purged CPCV across train slice (6 blocks)
    g_sz = (oo_i - start_i) // 6
    groups = [(start_i + g * g_sz, start_i + (g + 1) * g_sz if g < 5 else oo_i) for g in range(6)]
    cp_pnls = {0.40: [], 0.80: [], "RR1": []}
    for c1, c2 in itertools.combinations(range(6), 2):
        g1s, g1e = groups[c1]; g2s, g2e = groups[c2]
        te_mask = np.zeros(len(df_all), dtype=bool); te_mask[g1s:g1e] = True; te_mask[g2s:g2e] = True
        tr_mask = np.zeros(len(df_all), dtype=bool); tr_mask[start_i:oo_i] = True
        tr_mask[max(start_i, g1s - 96):min(oo_i, g1e + 96)] = False
        tr_mask[max(start_i, g2s - 96):min(oo_i, g2e + 96)] = False
        tr_i = np.where(tr_mask)[0]
        # Evaluate contiguously per block to avoid gap jump distortion
        te_i_all = np.where(te_mask)[0]
        d_te, bev, tp_d, sl_d, _, _ = run_dynrr_block(tr_i, te_i_all)
        m1 = LGBMClassifier(**P_M, random_state=42).fit(X_all[tr_i], y3_map[1.0][tr_i])
        p1 = m1.predict_proba(X_all[te_i_all])
        s1_all = np.where((p1[:, 1] >= 0.545) & (p1[:, 1] > p1[:, 2]), 1, np.where((p1[:, 2] >= 0.545) & (p1[:, 2] > p1[:, 1]), -1, 0))
        # Map back into two contiguous test blocks and sum pnl
        pos_map = {idx_g: k for k, idx_g in enumerate(te_i_all)}
        for eth in (0.40, 0.80):
            s_net = 0.0
            for gs, ge in (groups[c1], groups[c2]):
                sl_idx = [pos_map[ix] for ix in range(gs, ge)]
                sig_blk = np.where((d_te[sl_idx] != 0) & (bev[sl_idx] >= eth), d_te[sl_idx], 0)
                s_net += eval_exec(df_all.iloc[gs:ge], sig_blk, tp_d[sl_idx], sl_d[sl_idx], tp_d[sl_idx], sl_d[sl_idx])["pnl"]
            cp_pnls[eth].append(s_net)
        s1_net = 0.0
        for gs, ge in (groups[c1], groups[c2]):
            sl_idx = [pos_map[ix] for ix in range(gs, ge)]
            tb1, sb1, ts1, ss1 = [a[gs:ge] for a in bar_map[1.0]]
            s1_net += eval_exec(df_all.iloc[gs:ge], s1_all[sl_idx], tb1, sb1, ts1, ss1)["pnl"]
        cp_pnls["RR1"].append(s1_net)

    for key, nm in [(0.40, "ZoneLGBM_DynRR EV>=0.40"), (0.80, "ZoneLGBM_DynRR EV>=0.80"), ("RR1", "ZoneSL_RR1.0 Raw>=0.545")]:
        arr = np.array(cp_pnls[key]); npos = int((arr > 0).sum())
        print(f"  15-Path CPCV {nm:26s}: {npos:2d}/15+ (PBO={(15-npos)/15*100:4.1f}%) | Mean=${arr.mean():+6.1f} Min=${arr.min():+6.1f} Max=${arr.max():+6.1f}")

    # 3) Fit final Train model once, then test CLEAN ZERO-OVERLAP 10-Dummy Stress Scenarios!
    tr_full = np.arange(start_i, oo_i - 96)
    oos_i = np.arange(oo_i, len(df_all))
    # Train Stage-1 & 3 Meta models once
    y15_f = y3_map[1.5][tr_full]; Xtf = X_all[tr_full]; ntf = len(tr_full); fs = ntf // 5; oof_f = np.zeros((ntf, 3))
    for k in range(5):
        s, e = k * fs, (k + 1) * fs if k < 4 else ntf
        ti = [j for j in range(ntf) if j < max(0, s - 96) or j >= min(ntf, e + 96)]
        oof_f[s:e] = LGBMClassifier(**P_M, random_state=42).fit(Xtf[ti], y15_f[ti]).predict_proba(Xtf[s:e])
    s1_mods = [LGBMClassifier(**P_M, random_state=sd).fit(Xtf, y15_f) for sd in SEEDS3]
    d_tr_f = np.where(oof_f[:, 1] - oof_f[:, 2] >= 0.08, 1, np.where(oof_f[:, 2] - oof_f[:, 1] >= 0.08, -1, 0))
    Xmtr_f = np.column_stack([Xtf, oof_f, (d_tr_f == 1).astype(float)]); act_f = np.where(d_tr_f != 0)[0]
    s2_mods = {}
    for rr in rr_list:
        ym_f = np.where(d_tr_f == 1, bw_map[rr][tr_full].astype(int), np.where(d_tr_f == -1, sw_map[rr][tr_full].astype(int), 0))
        s2_mods[rr] = [LGBMClassifier(**P_B, random_state=sd).fit(Xmtr_f[act_f], ym_f[act_f]) for sd in SEEDS3]
    rr1_mods = [LGBMClassifier(**P_M, random_state=sd).fit(Xtf, y3_map[1.0][tr_full]) for sd in SEEDS3]

    if tag == "M15_75k_3Year":
        print("\n  --- CLEAN ZERO-OVERLAP 10-DUMMY STRESS TEST (Strictly OOS-Only Bootstraps + Pure Synthetic Scenarios!) ---")
        df_oos_raw = df_m15_80k[df_m15_80k.index >= oos_start_ts].copy()
        dxy_oos = df_dxy_m15[df_dxy_m15.index >= oos_start_ts].copy()
        # Extract 12h (48-bar) OOS chunks strictly disjoint from training set!
        blk = 48; chunks = [df_oos_raw.iloc[j:j + blk].copy() for j in range(0, len(df_oos_raw) - blk, blk)]
        vol_med = float(np.median([float((ch["high"] - ch["low"]).mean()) for ch in chunks]))
        scenarios = []
        rng = np.random.default_rng(2026)

        def stitch_chunks(pool, seed, n_bars=4800, scale_vol=1.0, fric=FRICTION):
            r_gen = np.random.default_rng(seed)
            out = []; cur_p = float(pool[0]["open"].iloc[0])
            while len(out) * blk < n_bars:
                ch = pool[int(r_gen.integers(0, len(pool)))].copy()
                if scale_vol != 1.0:
                    c0 = float(ch["open"].iloc[0])
                    for col in ("open", "high", "low", "close"):
                        ch[col] = c0 + (ch[col] - c0) * scale_vol
                shift = cur_p - float(ch["open"].iloc[0])
                for col in ("open", "high", "low", "close"): ch[col] += shift
                cur_p = float(ch["close"].iloc[-1])
                out.append(ch)
            cat = pd.concat(out, ignore_index=True).iloc[:n_bars].copy()
            cat.index = pd.date_range("2027-01-04", periods=len(cat), freq="15min")
            return cat, fric

        lo_pool = [ch for ch in chunks if (ch["high"] - ch["low"]).mean() <= vol_med] or chunks
        hi_pool = [ch for ch in chunks if (ch["high"] - ch["low"]).mean() > vol_med] or chunks
        up_pool = [ch for ch in chunks if ch["close"].iloc[-1] > ch["open"].iloc[0]] or chunks
        dn_pool = [ch for ch in chunks if ch["close"].iloc[-1] < ch["open"].iloc[0]] or chunks

        # Pure GARCH(1,1)-like synthetic random walk OHLC (NO edge planted -> expects ~0 or slight friction loss, tests safety!)
        def make_synth_ohlc(seed, drift=0.0, garch=False, shock=0.0, rev=False, n_bars=4800):
            rg = np.random.default_rng(seed)
            cl_s = np.zeros(n_bars); op_s = np.zeros(n_bars); hi_s = np.zeros(n_bars); lo_s = np.zeros(n_bars); vo_s = np.zeros(n_bars)
            p = 4200.0; v = 4.2 ** 2; prev_r = 0.0
            for k in range(n_bars):
                if garch: v = 0.08 * (4.0 ** 2) + 0.80 * v + 0.12 * (prev_r ** 2)
                sig_k = np.sqrt(v) * (2.2 if (shock > 0 and rg.random() < 0.025) else 1.0)
                r = drift + (-0.28 * prev_r if rev else 0.0) + rg.normal(0.0, sig_k)
                op_s[k] = p; cl_s[k] = max(500.0, p + r)
                w1, w2 = abs(rg.normal(0, 0.45 * sig_k)), abs(rg.normal(0, 0.45 * sig_k))
                hi_s[k] = max(op_s[k], cl_s[k]) + w1; lo_s[k] = min(op_s[k], cl_s[k]) - w2
                vo_s[k] = float(rg.integers(600, 4500)); p = cl_s[k]; prev_r = r
            dfo = pd.DataFrame({"open": op_s, "high": hi_s, "low": lo_s, "close": cl_s, "tick_volume": vo_s},
                               index=pd.date_range("2027-01-04", periods=n_bars, freq="15min"))
            return dfo

        scenarios.append(("D01_OOS_Boot_Normal",  *stitch_chunks(chunks, 101, scale_vol=1.0, fric=0.35)))
        scenarios.append(("D02_OOS_LowVol_Chop",  *stitch_chunks(lo_pool, 102, scale_vol=0.75, fric=0.35)))
        scenarios.append(("D03_OOS_HighVol_1.4x", *stitch_chunks(hi_pool, 103, scale_vol=1.35, fric=0.40)))
        scenarios.append(("D04_OOS_BullBias",     *stitch_chunks(up_pool, 104, scale_vol=1.0, fric=0.35)))
        scenarios.append(("D05_OOS_BearCrash",    *stitch_chunks(dn_pool, 105, scale_vol=1.15, fric=0.40)))
        scenarios.append(("D06_OOS_WideSpread65", *stitch_chunks(chunks, 106, scale_vol=1.0, fric=0.65)))
        scenarios.append(("D07_Synth_GARCH_Jump", make_synth_ohlc(207, garch=True, shock=1.0), 0.35))
        scenarios.append(("D08_Synth_WhipsawRev", make_synth_ohlc(208, rev=True), 0.35))
        scenarios.append(("D09_Synth_MeltUp",     make_synth_ohlc(209, drift=0.18), 0.35))
        scenarios.append(("D10_PureRandomWalk",   make_synth_ohlc(210, drift=0.0), 0.35))

        for sname, df_s, s_fric in scenarios:
            dxy_s = make_synth_ohlc(999 + abs(hash(sname)) % 1000, drift=0.0, n_bars=len(df_s))
            dxy_s[["open", "high", "low", "close"]] = 100.0 + (dxy_s[["open", "high", "low", "close"]] - 4200.0) * 0.015
            # Synthesize compatible H1/H4 cleanly from df_s itself (100% causal closed bars!)
            h1_s = df_s.resample("1h").agg({"open": "first", "high": "max", "low": "min", "close": "last", "tick_volume": "sum"}).dropna()
            h4_s = df_s.resample("4h").agg({"open": "first", "high": "max", "low": "min", "close": "last", "tick_volume": "sum"}).dropna()
            df_sf, _ = build_features(df_s, h1_s, h4_s, dxy_s)
            df_sf = df_sf.iloc[120:].copy()
            Xs = df_sf[FEATS].values.astype(float)
            ps1 = sum(m.predict_proba(Xs) for m in s1_mods) / len(SEEDS3)
            ds = np.where(ps1[:, 1] - ps1[:, 2] >= 0.08, 1, np.where(ps1[:, 2] - ps1[:, 1] >= 0.08, -1, 0))
            Xms = np.column_stack([Xs, ps1, (ds == 1).astype(float)])
            evm = np.zeros((len(Xs), 3)); tpm = {}; slm = {}
            sb_s = df_sf["Zone_SL_Buy"].values; ss_s = df_sf["Zone_SL_Sell"].values
            for ri, rr in enumerate(rr_list):
                pm = sum(m.predict_proba(Xms)[:, 1] for m in s2_mods[rr]) / len(SEEDS3)
                tb_v = np.maximum(sb_s * rr, 4.5); ts_v = np.maximum(ss_s * rr, 4.5)
                tpa = np.where(ds == 1, tb_v, ts_v); sla = np.where(ds == 1, sb_s, ss_s)
                tpm[ri] = tpa; slm[ri] = sla
                evm[:, ri] = pm * tpa - (1.0 - pm) * sla - s_fric
            bri = np.argmax(evm, axis=1); bev = np.max(evm, axis=1)
            sig = np.where((ds != 0) & (bev >= 0.80), ds, 0)
            tpd = np.choose(bri, [tpm[r] for r in range(3)]); sld = np.choose(bri, [slm[r] for r in range(3)])
            rs = eval_exec(df_sf, sig, tpd, sld, tpd, sld, 48, s_fric)
            print(f"    {sname:22s}: {rs['trades']:3d}tr WR={rs['wr']:4.1f}% Net=${rs['pnl']:+6.2f} PF={rs['pf']:4.2f} DD=${rs['dd']:5.1f}")

start_25k = df_all.index.get_indexer([pd.Timestamp("2025-10-21")], method="bfill")[0]
audit_dataset("M15_25k_Recent", start_25k)
audit_dataset("M15_75k_3Year", 0)
print(f"\nCompleted in {time.time() - t0:.1f}s.")

