# -*- coding: utf-8 -*-
"""
4-Fold Rolling Zero-Leakage Walk-Forward Benchmark (20,000 OOS bars total across 4 folds)
+ True Unseen Live (20-25 Nov) + Full Forward (18-25 Nov).
Zero-leakage guarantee: Each fold trains STRICTLY < fold_start - 96 bars.
"""
import os, sys, warnings
BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
os.chdir(BASE_DIR)
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
import ref25_ref26_engine as eng

assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
df_m15_raw = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 75000))
df_h1_raw  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1,  0, 35000))
df_h4_raw  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4,  0, 12000))
df_dxy_m15 = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_M15, 0, 75000))
df_dxy_h1  = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_H1,  0, 35000))
df_dxy_h4  = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_H4,  0, 12000))
mt5.shutdown()

df_m15 = df_m15_raw[df_m15_raw.index <= df_m15_raw.index[-2]].copy()
df_m15 = df_m15[df_m15.index >= max(df_m15.index[0], df_dxy_m15.index[0])]
dxy_al = pd.merge_asof(
    pd.DataFrame({"time": df_m15.index}).sort_values("time"),
    df_dxy_m15.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

b_all, fcols, zb_all, zs_all, atr_all = eng.extract_ref27_ref28_features(
    df_m15, df_h1=df_h1_raw, df_h4=df_h4_raw,
    df_dxy=dxy_al, df_dxy_h1=df_dxy_h1, df_dxy_h4=df_dxy_h4
)
mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
b = b_all.iloc[mid24_i:].copy()
zb = zb_all[mid24_i:].copy()
zs = zs_all[mid24_i:].copy()
atr_u = atr_all[mid24_i:].copy()

cl = b["close"].values.astype(float)
hi = b["high"].values.astype(float)
lo = b["low"].values.astype(float)
Xmat = b[fcols].values.astype(float)
vr_arr  = b["VarRatio_4_16"].values.astype(float)
gk_arr  = b["GK_Vol_Ratio"].values.astype(float)
mtf_arr = b["MTF_Trend_Align"].values.astype(float)

H_MAX = 48
n_total = len(b)
tb20 = np.maximum(zb * 2.0, 1.0 * atr_u)
ts20 = np.maximum(zs * 2.0, 1.0 * atr_u)
y3 = np.zeros(n_total, dtype=int)
for i in range(n_total - H_MAX):
    c0 = cl[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
    for k in range(1, H_MAX + 1):
        if lo[i + k] <= c0 - zb[i]: bh = -1; bk = k; break
        if hi[i + k] >= c0 + tb20[i]: bh =  1; bk = k; break
    for k in range(1, H_MAX + 1):
        if hi[i + k] >= c0 + zs[i]: sh = -1; sk = k; break
        if lo[i + k] <= c0 - ts20[i]: sh =  1; sk = k; break
    if bh == 1 and sh != 1: y3[i] = 1
    elif sh == 1 and bh != 1: y3[i] = 2
    elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2

P_LGBM = dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025,
              max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1,
              colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)
P_LGBM_B = dict(P_LGBM, max_depth=5, num_leaves=20, n_estimators=260, random_state=99)

oos_start_idx = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
unseen_start_idx = b.index.get_indexer([pd.Timestamp("2026-11-20 11:15:00")], method="bfill")[0]
nov18_idx = b.index.get_indexer([pd.Timestamp("2026-11-17 17:00:00")], method="bfill")[0]

# Build 4 contiguous 5,000-bar OOS folds ending at oos_start_idx+5000 (so Fold 4 IS the exact canonical 5k OOS window!)
fold_defs = [
    ("Fold1", oos_start_idx - 15000, oos_start_idx - 10000),
    ("Fold2", oos_start_idx - 10000, oos_start_idx - 5000),
    ("Fold3", oos_start_idx - 5000,  oos_start_idx),
    ("Fold4_OOS5K", oos_start_idx,   oos_start_idx + 5000),
]

def run_sim(idx_range, probs, mode_cfg):
    sl_floor = mode_cfg["sl_floor"]
    sl_cap = mode_cfg["sl_cap"]
    sl_atr_mult = mode_cfg["sl_atr_mult"]
    mg_thr = mode_cfg["mg_thr"]
    rr_low, rr_mid, rr_hi = mode_cfg["rrs"]
    adapt = mode_cfg["adapt"]
    cd_strikes = mode_cfg["cd_strikes"]
    cd_bars = mode_cfg["cd_bars"]

    trades = []
    i = 0
    n = len(idx_range)
    st_dir = 0; st_cnt = 0; last_loss_pos = -999
    while i < n - 1:
        g_i = idx_range[i]
        pb, ps = probs[i, 1], probs[i, 2]
        mg = abs(pb - ps)
        if mg < mg_thr:
            i += 1; continue
        s = 1 if pb > ps else -1

        if cd_strikes > 0 and s == st_dir and st_cnt >= cd_strikes and (i - last_loss_pos) < cd_bars:
            i += 1; continue

        gk = gk_arr[g_i]; vr = vr_arr[g_i]; mtf = mtf_arr[g_i]
        aligned = (s == 1 and mtf > 0) or (s == -1 and mtf < 0)

        if not adapt:
            rr = rr_mid
        else:
            if (vr >= 1.10 and aligned and gk >= 0.70) or mg >= 0.13:
                rr = rr_hi
            elif gk < 0.65 and not aligned:
                rr = rr_low
            else:
                rr = rr_mid

        atr_c = float(atr_u[g_i])
        raw_sl = float(zb[g_i]) if s == 1 else float(zs[g_i])
        if sl_floor > 3.0:
            sd = float(np.clip(max(raw_sl, sl_atr_mult * atr_c), sl_floor, sl_cap))
        else:
            sd = raw_sl
        td = max(sd * rr, atr_c)

        en = cl[g_i]
        ex = min(g_i + H_MAX, len(cl) - 1)
        rp = (cl[ex] - en) if s == 1 else (en - cl[ex])
        for j in range(g_i + 1, min(g_i + H_MAX + 1, len(cl))):
            if s == 1:
                if lo[j] <= en - sd: rp = -sd; ex = j; break
                if hi[j] >= en + td: rp =  td; ex = j; break
            else:
                if hi[j] >= en + sd: rp = -sd; ex = j; break
                if lo[j] <= en - td: rp =  td; ex = j; break
        net = rp - 0.35
        trades.append(net)
        if net <= 0:
            st_cnt = (st_cnt + 1) if st_dir == s else 1
            st_dir = s
            last_loss_pos = (ex - idx_range[0])
        else:
            st_dir = 0; st_cnt = 0
        i = (ex - idx_range[0]) + 1

    arr = np.array(trades, dtype=float)
    if len(arr) == 0:
        return dict(tr=0, w=0, wr=0.0, pnl=0.0, pf=0.0, dd=0.0, avg_w=0.0)
    w = int((arr > 0).sum())
    gw = float(arr[arr > 0].sum()); gl = float(-arr[arr <= 0].sum())
    eq = np.cumsum(arr); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    dd = float(np.max(np.maximum(0.0, pk - eq)))
    return dict(
        tr=len(arr), w=w, wr=round(100*w/len(arr), 2),
        pnl=round(float(arr.sum()), 2), pf=round(gw/max(gl, 1e-9), 2), dd=round(dd, 2),
        avg_w=round(float(arr[arr>0].mean()) if w>0 else 0.0, 2)
    )

strategies = [
    ("0B_PRO_Honest",       "unw",   dict(sl_floor=2.5,  sl_cap=16.0, sl_atr_mult=0.75, mg_thr=0.07, adapt=False, rrs=(2.2,2.2,2.2), cd_strikes=0, cd_bars=0)),
    ("A_AntiWick_Pure2.2",  "unw",   dict(sl_floor=10.0, sl_cap=16.0, sl_atr_mult=1.10, mg_thr=0.07, adapt=False, rrs=(2.2,2.2,2.2), cd_strikes=0, cd_bars=0)),
    ("B_AntiWick_Adapt",    "unw",   dict(sl_floor=10.0, sl_cap=16.0, sl_atr_mult=1.10, mg_thr=0.07, adapt=True,  rrs=(1.6,2.2,2.7), cd_strikes=0, cd_bars=0)),
    ("C_AntiWick_2StrikeCD","unw",   dict(sl_floor=10.0, sl_cap=16.0, sl_atr_mult=1.10, mg_thr=0.07, adapt=True,  rrs=(1.6,2.2,2.7), cd_strikes=2, cd_bars=6)),
    ("D_Blend3_AntiWick",   "blend", dict(sl_floor=10.0, sl_cap=16.0, sl_atr_mult=1.10, mg_thr=0.07, adapt=False, rrs=(2.2,2.2,2.2), cd_strikes=0, cd_bars=0)),
    ("E_Blend3_Adapt_CD",   "blend", dict(sl_floor=10.0, sl_cap=16.0, sl_atr_mult=1.10, mg_thr=0.07, adapt=True,  rrs=(1.6,2.2,2.8), cd_strikes=2, cd_bars=6)),
    ("F_Blend3_Floor8_CD",  "blend", dict(sl_floor=8.0,  sl_cap=16.0, sl_atr_mult=1.00, mg_thr=0.07, adapt=True,  rrs=(1.6,2.2,2.8), cd_strikes=2, cd_bars=6)),
]

all_rows = []
for f_name, f_start, f_end in fold_defs:
    tr_f = np.arange(0, f_start - 96)
    te_f = np.arange(f_start, f_end)
    assert tr_f.max() <= te_f.min() - 97
    c1 = LGBMClassifier(**P_LGBM).fit(Xmat[tr_f], y3[tr_f])
    c2 = LGBMClassifier(**P_LGBM).fit(Xmat[tr_f], y3[tr_f], sample_weight=np.linspace(0.65, 1.35, len(tr_f)))
    c3 = LGBMClassifier(**P_LGBM_B).fit(Xmat[tr_f], y3[tr_f])
    p_unw = c1.predict_proba(Xmat[te_f])
    p_bld = 0.45 * p_unw + 0.30 * c2.predict_proba(Xmat[te_f]) + 0.25 * c3.predict_proba(Xmat[te_f])

    print(f"\n--- {f_name}: {b.index[te_f[0]]} .. {b.index[te_f[-1]]} (Train bars={len(tr_f)}) ---")
    f_rows = []
    for s_name, pmode, cfg in strategies:
        probs = p_unw if pmode == "unw" else p_bld
        r = run_sim(te_f, probs, cfg)
        r["strategy"] = s_name
        r["fold"] = f_name
        f_rows.append(r)
        all_rows.append(r)
    print(pd.DataFrame(f_rows)[["strategy", "tr", "w", "wr", "pnl", "avg_w", "pf", "dd"]].to_string(index=False))

    # For Fold4 model (trained pre-Sep 6), also evaluate True Unseen Live (20-25 Nov) & Full Week (18-25 Nov)
    if f_name == "Fold4_OOS5K":
        for wlabel, w_idx in [("TRUE_UNSEEN_20_25_NOV", np.arange(unseen_start_idx, len(b)-1)),
                              ("FULL_FWD_18_25_NOV", np.arange(nov18_idx, len(b)-1))]:
            pu_w = c1.predict_proba(Xmat[w_idx])
            pb_w = 0.45 * pu_w + 0.30 * c2.predict_proba(Xmat[w_idx]) + 0.25 * c3.predict_proba(Xmat[w_idx])
            w_rows = []
            for s_name, pmode, cfg in strategies:
                r = run_sim(w_idx, pu_w if pmode=="unw" else pb_w, cfg)
                r["strategy"] = s_name
                w_rows.append(r)
            print(f"\n--- {wlabel} ({b.index[w_idx[0]]} .. {b.index[w_idx[-1]]}) ---")
            print(pd.DataFrame(w_rows)[["strategy", "tr", "w", "wr", "pnl", "avg_w", "pf", "dd"]].to_string(index=False))

df_all = pd.DataFrame(all_rows)
print("\n=== SUMMARY AGGREGATE ACROSS ALL 4 OOS FOLDS (20,000 OOS BARS TOTAL) ===")
agg = df_all.groupby("strategy", as_index=False).agg(
    total_trades=("tr", "sum"),
    total_wins=("w", "sum"),
    total_pnl=("pnl", "sum"),
    worst_dd=("dd", "max"),
    avg_pf=("pf", "mean"),
    pos_folds=("pnl", lambda s: int((s > 0).sum())),
)
agg["agg_wr"] = (100.0 * agg["total_wins"] / agg["total_trades"]).round(2)
print(agg.sort_values("total_pnl", ascending=False).to_string(index=False))
