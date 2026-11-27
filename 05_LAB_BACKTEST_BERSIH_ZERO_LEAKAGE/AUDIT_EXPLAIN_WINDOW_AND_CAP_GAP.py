# -*- coding: utf-8 -*-
"""
Explains exact empirical gap between:
- Clean OOS 30 Aug - 13 Nov (+$631.92)
- Clean OOS  6 Sep - 20 Nov (+$164.66 .. +$193.73)
Separates: (1) SL Cap $16 effect vs Uncapped, and (2) Week shift (30 Aug-6 Sep vs 13 Nov-20 Nov).
"""
import os, sys, warnings, joblib
BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
AUDIT_DIR = os.path.join(BASE_DIR, "02_AUDIT_EKSPERIMEN_REF27")
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier

sys.path.insert(0, BASE_DIR)
import ref25_ref26_engine as eng_root

assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
df_m15_raw = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 70000))
df_h1_raw  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1,  0, 35000))
df_h4_raw  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4,  0, 12000))
df_dxy_m15 = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_M15, 0, 70000))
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

b_all, fcols, zb_cap, zs_cap, atr_all = eng_root.extract_ref27_ref28_features(
    df_m15, df_h1=df_h1_raw, df_h4=df_h4_raw,
    df_dxy=dxy_al, df_dxy_h1=df_dxy_h1, df_dxy_h4=df_dxy_h4
)
mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
b = b_all.iloc[mid24_i:].copy()
zb_cap = zb_cap[mid24_i:]; zs_cap = zs_cap[mid24_i:]; atr_u = atr_all[mid24_i:]

# Also compute UNCAPPED Zone-SL (like Audit Paper engine)
c_arr = b["close"].values.astype(float)
sw_lo8 = b["low"].rolling(8, min_periods=1).min().values.astype(float)
sw_hi8 = b["high"].rolling(8, min_periods=1).max().values.astype(float)
lower = np.maximum(0.75 * atr_u, 2.5)
upper_uncap = np.maximum(1.50 * atr_u, lower)
zb_uncap = np.clip((c_arr - sw_lo8) + 0.30 * atr_u, lower, upper_uncap)
zs_uncap = np.clip((sw_hi8 - c_arr) + 0.30 * atr_u, lower, upper_uncap)

cl = b["close"].values.astype(float); hi = b["high"].values.astype(float); lo = b["low"].values.astype(float)
Xmat = b[fcols].values.astype(float)
H_MAX = 48

# Train strictly pre-Aug 27 (matching Paper OOS eval)
aug30_i = b.index.get_indexer([pd.Timestamp("2026-08-30 22:30:00")], method="bfill")[0]
nov13_i = b.index.get_indexer([pd.Timestamp("2026-11-13 09:45:00")], method="bfill")[0]
sep06_i = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
nov20_i = b.index.get_indexer([pd.Timestamp("2026-11-20 11:00:00")], method="bfill")[0]

# Run using official Paper OOS model (Zero-Leakage pre-Aug 27) and pre-Sep 06 model
clf_paper = joblib.load(os.path.join(AUDIT_DIR, "model_m15_skripsi_v27_oos_eval.pkl"))

# Also train pre-Sep06 model with CAPPED labels vs UNCAPPED labels
def sim_window(s_idx, e_idx, probs, zb_v, zs_v):
    trades = []
    times = []
    i = 0; n = e_idx - s_idx + 1
    while i < n - 1:
        g_i = s_idx + i
        pb, ps = probs[i, 1], probs[i, 2]
        mg = abs(pb - ps)
        if mg < 0.07:
            i += 1; continue
        s = 1 if pb > ps else -1
        sd = float(zb_v[g_i] if s == 1 else zs_v[g_i])
        td = sd * 2.2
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
        trades.append((str(b.index[g_i]), s, round(sd,2), round(net,2)))
        i = (ex - s_idx) + 1
    arr = np.array([t[3] for t in trades])
    w = int((arr > 0).sum()); l = int((arr <= 0).sum())
    gw = float(arr[arr > 0].sum()); gl = float(-arr[arr <= 0].sum())
    eq = np.cumsum(arr); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    dd = float(np.max(np.maximum(0.0, pk - eq)))
    print(f"  Trades={len(arr)} ({w}W/{l}L WR={100*w/len(arr):.2f}%) | NetPnL={arr.sum():+.2f} | PF={gw/gl:.2f} | DD={dd:.2f}")
    return trades

print("[1] Model Paper (<27 Agt) di Jendela Paper (30 Agt .. 13 Nov) | SL UNCAPPED:")
t1 = sim_window(aug30_i, nov13_i, clf_paper.predict_proba(Xmat[aug30_i:nov13_i+1]), zb_uncap, zs_uncap)

print("[2] Model Paper (<27 Agt) di Jendela Paper (30 Agt .. 13 Nov) | SL CAP $16:")
t2 = sim_window(aug30_i, nov13_i, clf_paper.predict_proba(Xmat[aug30_i:nov13_i+1]), zb_cap, zs_cap)

print("[3] Model Paper (<27 Agt) di Jendela MT5 (6 Sep .. 20 Nov) | SL CAP $16:")
t3 = sim_window(sep06_i, nov20_i, clf_paper.predict_proba(Xmat[sep06_i:nov20_i+1]), zb_cap, zs_cap)

print("[4] Model Paper (<27 Agt) di Jendela MT5 (6 Sep .. 20 Nov) | SL UNCAPPED:")
t4 = sim_window(sep06_i, nov20_i, clf_paper.predict_proba(Xmat[sep06_i:nov20_i+1]), zb_uncap, zs_uncap)

# Compare weekly breakdown on t2 (Aug30..Nov13) and t3 (Sep06..Nov20)
for label, tlist in [("t2 (30 Agt - 13 Nov, Cap $16)", t2), ("t3 (6 Sep - 20 Nov, Cap $16)", t3)]:
    df_t = pd.DataFrame(tlist, columns=["time", "dir", "sl", "pnl"])
    df_t["time"] = pd.to_datetime(df_t["time"])
    df_t["week"] = df_t["time"].dt.to_period("W").astype(str)
    print(f"\nWeekly breakdown {label}:")
    print(df_t.groupby("week").agg(tr=("pnl","count"), wins=("pnl", lambda x:(x>0).sum()), pnl=("pnl","sum")).to_string())
