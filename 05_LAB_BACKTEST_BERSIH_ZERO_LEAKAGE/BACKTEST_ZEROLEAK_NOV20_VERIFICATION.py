# -*- coding: utf-8 -*-
"""
Full Verification Lab:
1. Exact 5,000 OOS Comparison: Original Paper vs New Directional+SL$16 (Skripsi & PRO)
2. Extreme Black Swan Stress Test (18-20 Nov 2026 & Highest Volatility Periods)
3. Micro-Analysis of 20 Nov 2026 Morning Candles (All in WIB)
"""
import os, sys, time, json
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
import joblib

AUDIT_DIR = r"d:\SKRIPSI INFORMATIKA\02_AUDIT_EKSPERIMEN_REF27"
DATA_DIR  = os.path.join(AUDIT_DIR, "DATASET_SNAPSHOT_RAW")
BASE_DIR  = r"d:\SKRIPSI INFORMATIKA"

sys.path.insert(0, AUDIT_DIR)
sys.path.insert(0, BASE_DIR)

import ref25_ref26_engine as eng

print("[1] Loading Snapshot Data for 5,000 OOS Benchmark...")
to_df = lambda p: pd.read_csv(p).assign(time=lambda x: pd.to_datetime(x["time"])).set_index("time")
df_m15_raw = to_df(os.path.join(DATA_DIR, "XAUUSD_M15_snapshot.csv"))
df_h1_raw  = to_df(os.path.join(DATA_DIR, "XAUUSD_H1_snapshot.csv"))
df_h4_raw  = to_df(os.path.join(DATA_DIR, "XAUUSD_H4_snapshot.csv"))
df_dxy_m15 = to_df(os.path.join(DATA_DIR, "DXY_M15_snapshot.csv"))
df_dxy_h1  = to_df(os.path.join(DATA_DIR, "DXY_H1_snapshot.csv"))
df_dxy_h4  = to_df(os.path.join(DATA_DIR, "DXY_H4_snapshot.csv"))

df_m15 = df_m15_raw[df_m15_raw.index >= max(df_m15_raw.index[0], df_dxy_m15.index[0])].copy()
dxy_al = pd.merge_asof(
    pd.DataFrame({"time": df_m15.index}).sort_values("time"),
    df_dxy_m15.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

# Extract with current engine (which has Directional MTF and SL Ceiling $16)
b_all, fcols, zb_all, zs_all, atr_all = eng.extract_ref27_ref28_features(
    df_m15, df_h1=df_h1_raw, df_h4=df_h4_raw,
    df_dxy=dxy_al, df_dxy_h1=df_dxy_h1, df_dxy_h4=df_dxy_h4
)
mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
b = b_all.iloc[mid24_i:].copy()

n_total = len(b)
H_MAX = 48
oo_i = n_total - 5000 - H_MAX
tr_oos = np.arange(0, oo_i - 96)
te_oos = np.arange(oo_i, oo_i + 5000)

df_oos = b.iloc[te_oos].copy()
df_ext = b.iloc[oo_i : oo_i + 5000 + H_MAX].copy()

c_ext = df_ext["close"].values.astype(float)
h_ext = df_ext["high"].values.astype(float)
l_ext = df_ext["low"].values.astype(float)

cl_all = b["close"].values.astype(float)
hi_all = b["high"].values.astype(float)
lo_all = b["low"].values.astype(float)
zb_u = zb_all[mid24_i:].copy()
zs_u = zs_all[mid24_i:].copy()
atr_u = atr_all[mid24_i:].copy()

# Labels R:R 1:2.0
tb_u = np.maximum(zb_u * 2.0, 1.0 * atr_u)
ts_u = np.maximum(zs_u * 2.0, 1.0 * atr_u)

y3 = np.zeros(n_total, dtype=int)
for i in range(n_total - H_MAX):
    c0 = cl_all[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
    for k in range(1, H_MAX + 1):
        if lo_all[i + k] <= c0 - zb_u[i]: bh = -1; bk = k; break
        if hi_all[i + k] >= c0 + tb_u[i]: bh =  1; bk = k; break
    for k in range(1, H_MAX + 1):
        if hi_all[i + k] >= c0 + zs_u[i]: sh = -1; sk = k; break
        if lo_all[i + k] <= c0 - ts_u[i]: sh =  1; sk = k; break
    if bh == 1 and sh != 1: y3[i] = 1
    elif sh == 1 and bh != 1: y3[i] = 2
    elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2

P_LGBM_M = dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025,
                max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1,
                colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)

Xmat = b[fcols].values.astype(float)
clf_new_oos = LGBMClassifier(**P_LGBM_M).fit(Xmat[tr_oos], y3[tr_oos])
p_oos = clf_new_oos.predict_proba(Xmat[te_oos])
pb_oos = p_oos[:, 1]
ps_oos = p_oos[:, 2]
gk_oos = df_oos["GK_Vol_Ratio"].values.astype(float)

def sim_oos_market(mg, gk, rr=2.0, sl_cap=16.0, friction=0.35):
    sig = np.where((pb_oos - ps_oos >= mg) & (gk_oos >= gk), 1,
          np.where((ps_oos - pb_oos >= mg) & (gk_oos >= gk), -1, 0))
    trades = []
    i = 0
    n = len(sig)
    while i < n:
        if sig[i] == 0:
            i += 1; continue
        s = int(sig[i])
        en = c_ext[i]
        sd = float(zb_u[te_oos[0] + i]) if s == 1 else float(zs_u[te_oos[0] + i])
        td = float(tb_u[te_oos[0] + i]) if s == 1 else float(ts_u[te_oos[0] + i])
        if rr != 2.0:
            td = max(sd * rr, float(atr_u[te_oos[0] + i]))
            
        ex = i + H_MAX
        rp = (c_ext[ex] - en) if s == 1 else (en - c_ext[ex])
        for j in range(i + 1, min(i + H_MAX + 1, len(c_ext))):
            if s == 1:
                if l_ext[j] <= en - sd: rp = -sd; ex = j; break
                if h_ext[j] >= en + td: rp =  td; ex = j; break
            else:
                if h_ext[j] >= en + sd: rp = -sd; ex = j; break
                if l_ext[j] <= en - td: rp =  td; ex = j; break
        trades.append(rp)
        i = ex + 1
        
    arr = np.array(trades, dtype=float)
    if len(arr) == 0: return dict(trades=0, win=0, loss=0, wr=0.0, pnl=0.0, pf=0.0, dd=0.0)
    a = arr - friction
    eq = np.cumsum(a)
    pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    w = int((a > 0).sum()); l = int((a <= 0).sum())
    ws = float(a[a > 0].sum()); ls = float(-a[a <= 0].sum())
    return dict(
        trades=len(a), win=w, loss=l,
        wr=round(100.0 * w / len(a), 2),
        ratio=round(w / max(l, 1), 2),
        pnl=round(float(a.sum()), 2),
        pf=round(ws / max(ls, 1e-9), 2),
        dd=round(float(np.max(np.maximum(0.0, pk - eq))), 2)
    )

print("\n[2] Hasil Komparasi Eksak pada 5.000 OOS:")
# Skenario 1: Skripsi Kanonikal Paper (Margin 0.08, GK 0.85, RR 1:2.0)
res_skripsi_kanonikal = sim_oos_market(mg=0.08, gk=0.85, rr=2.0)
# Skenario 2: Skripsi Loosened Gate Buku Besar [28.24] (Margin 0.08, GK 0.70, RR 1:2.0)
res_skripsi_loosened = sim_oos_market(mg=0.08, gk=0.70, rr=2.0)
# Skenario 3: PRO-V27 Alpha Buku Besar [28.24] (Margin 0.07, GK 0.00, RR 1:2.2)
res_pro_alpha = sim_oos_market(mg=0.07, gk=0.00, rr=2.2)
# Skenario 4: PRO Moderat (Margin 0.07, GK 0.65, RR 1:2.0)
res_pro_moderat = sim_oos_market(mg=0.07, gk=0.65, rr=2.0)

print("  Skripsi Kanonikal (0.08, GK 0.85, RR 2.0):", res_skripsi_kanonikal)
print("  Skripsi Loosened  (0.08, GK 0.70, RR 2.0):", res_skripsi_loosened)
print("  PRO-V27 Alpha     (0.07, GK 0.00, RR 2.2):", res_pro_alpha)
print("  PRO Moderat       (0.07, GK 0.65, RR 2.0):", res_pro_moderat)

out_benchmarks = {
    "skripsi_kanonikal": res_skripsi_kanonikal,
    "skripsi_loosened": res_skripsi_loosened,
    "pro_alpha": res_pro_alpha,
    "pro_moderat": res_pro_moderat
}
with open("scratch_5000_oos_comp.json", "w") as f:
    json.dump(out_benchmarks, f, indent=2)

print("\nBenchmark saved to scratch_5000_oos_comp.json")
