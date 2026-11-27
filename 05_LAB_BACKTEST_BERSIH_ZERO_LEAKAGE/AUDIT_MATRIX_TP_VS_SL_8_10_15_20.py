# -*- coding: utf-8 -*-
"""
Zero-Leakage 4x4 First-Touch Matrix:
TP in [$8.5, $10.0, $15.0, $20.0] vs SL in [$8.5, $10.0, $15.0, $20.0] within H_MAX=48 bars (12 hours).
Tested on:
1) REF-29 PRO-LABA (20K OOS Jan-Nov 2026, 4 Folds sequential trades)
2) SKRIPSI-V27 Paper Snapshot (5.000 OOS, sequential trades & all 689 signal bars)
Conservative tie-breaking: SL checked before TP within each bar.
"""
import os, sys, warnings, importlib.util, time
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier

BASE_DIR  = r"d:\SKRIPSI INFORMATIKA"
AUDIT_DIR = os.path.join(BASE_DIR, "02_AUDIT_EKSPERIMEN_REF27")
DATA_DIR  = os.path.join(AUDIT_DIR, "DATASET_SNAPSHOT_RAW")

spec = importlib.util.spec_from_file_location("eng_audit", os.path.join(AUDIT_DIR, "ref25_ref26_engine.py"))
eng_audit = importlib.util.module_from_spec(spec)
sys.path.insert(0, AUDIT_DIR); spec.loader.exec_module(eng_audit); sys.path.pop(0)

# PART A: SKRIPSI-V27 Paper Snapshot (5000 OOS)
to_df = lambda p: pd.read_csv(p).assign(time=lambda x: pd.to_datetime(x["time"])).set_index("time")
df_m15_s = to_df(os.path.join(DATA_DIR, "XAUUSD_M15_snapshot.csv"))
df_dxy_s = to_df(os.path.join(DATA_DIR, "DXY_M15_snapshot.csv"))
df_m15_s = df_m15_s[df_m15_s.index >= max(df_m15_s.index[0], df_dxy_s.index[0])].copy()
mid_s = df_m15_s.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
df_b_s = df_m15_s.iloc[mid_s:]
oo_s = len(df_b_s) - 5000 - 48
cl_s = df_b_s["close"].values[oo_s:]; hi_s = df_b_s["high"].values[oo_s:]; lo_s = df_b_s["low"].values[oo_s:]
df_pred = pd.read_csv(os.path.join(AUDIT_DIR, "OOS_5000_PREDIKSI_DAN_TRANSAKSI_REF27.csv"))
pb_s = df_pred["proba_buy"].values; ps_s = df_pred["proba_sell"].values; gk_s = df_pred["gk_vol_ratio"].values
sig_s = np.where((pb_s-ps_s>=0.08)&(gk_s>=0.85), 1, np.where((ps_s-pb_s>=0.08)&(gk_s>=0.85), -1, 0))

TPS = [8.5, 10.0, 15.0, 20.0]
SLS = [8.5, 10.0, 15.0, 20.0]

def run_matrix(name, windows, cl_a, hi_a, lo_a, sequential=True):
    print(f"\n=== {name} ===", flush=True)
    print(f"  {'TP':>6s} | {'SL':>6s} | {'Tr':>5s} | {'TP Duluan':>14s} | {'SL Duluan':>14s} | {'TimeExit':>9s} | {'Net PnL':>9s} | {'PF':>5s}", flush=True)
    print("  " + "-"*86, flush=True)
    for tp_v in TPS:
        for sl_v in SLS:
            tp_c=0; sl_c=0; tm_c=0; nets=[]
            for sig_arr, idx_arr in windows:
                i = 0; n = len(sig_arr)
                while i < n:
                    s = int(sig_arr[i])
                    if s == 0: i += 1; continue
                    g_i = int(idx_arr[i]); en = float(cl_a[g_i])
                    ex = min(g_i + 48, len(cl_a) - 1)
                    rp = (cl_a[ex] - en) if s==1 else (en - cl_a[ex]); rsn = "TIME"
                    for j in range(g_i+1, min(g_i+49, len(cl_a))):
                        fav = (hi_a[j]-en) if s==1 else (en-lo_a[j])
                        adv = (lo_a[j]-en) if s==1 else (en-hi_a[j])
                        if adv <= -sl_v: rp = -sl_v; ex = j; rsn = "SL"; break
                        if fav >= tp_v:  rp =  tp_v; ex = j; rsn = "TP"; break
                    nets.append(rp - 0.35)
                    if rsn == "TP": tp_c += 1
                    elif rsn == "SL": sl_c += 1
                    else: tm_c += 1
                    if sequential:
                        i = (ex - int(idx_arr[0])) + 1
                    else:
                        i += 1
            tot = tp_c + sl_c + tm_c
            arr = np.array(nets, dtype=float)
            gw = float(arr[arr>0].sum()); gl = float(-arr[arr<=0].sum())
            pf = gw / max(gl, 1e-9)
            print(f"  ${tp_v:5.1f} | -${sl_v:4.1f} | {tot:5d} | {tp_c:4d} ({100*tp_c/tot:5.2f}%) | {sl_c:4d} ({100*sl_c/tot:5.2f}%) | {tm_c:3d} ({100*tm_c/tot:4.1f}%)| ${arr.sum():+8.2f} | {pf:5.2f}", flush=True)

run_matrix("SKRIPSI-V27 PAPER 5K (Zero-Leak, Sekuensial Real Trading)", [(sig_s, np.arange(5000))], cl_s, hi_s, lo_s, sequential=True)
run_matrix("SKRIPSI-V27 PAPER 5K (Semua 689 Bar Sinyal Non-Sekuensial)", [(sig_s, np.arange(5000))], cl_s, hi_s, lo_s, sequential=False)

# PART B: REF-29 PRO-LABA (20K OOS Jan-Nov 2026)
assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
for s in ["XAUUSD", "DXY"]: mt5.symbol_select(s, True)
def fetch(sym, tf, cnt):
    for _ in range(5):
        r = mt5.copy_rates_from_pos(sym, tf, 0, cnt)
        if r is not None and len(r) > 0:
            return pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
        time.sleep(0.4)
    raise RuntimeError(sym)

m_m15 = fetch("XAUUSD", mt5.TIMEFRAME_M15, 75000)
m_h1  = fetch("XAUUSD", mt5.TIMEFRAME_H1,  35000)
m_h4  = fetch("XAUUSD", mt5.TIMEFRAME_H4,  12000)
m_dm15 = fetch("DXY",   mt5.TIMEFRAME_M15, 75000)
m_dh1  = fetch("DXY",   mt5.TIMEFRAME_H1,  35000)
m_dh4  = fetch("DXY",   mt5.TIMEFRAME_H4,  12000)
mt5.shutdown()

df_m15 = m_m15[m_m15.index <= m_m15.index[-2]].copy()
df_m15 = df_m15[df_m15.index >= max(df_m15.index[0], m_dm15.index[0])]
dxy_al = pd.merge_asof(
    pd.DataFrame({"time": df_m15.index}).sort_values("time"),
    m_dm15.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

b_all, f97, zb_all, zs_all, atr_all = eng_audit.extract_ref27_ref28_features(
    df_m15, df_h1=m_h1, df_h4=m_h4, df_dxy=dxy_al, df_dxy_h1=m_dh1, df_dxy_h4=m_dh4
)
mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
b = b_all.iloc[mid24_i:].copy(); zb = zb_all[mid24_i:]; zs = zs_all[mid24_i:]; atr_u = atr_all[mid24_i:]

c_s = b["close"].astype(float); h_s = b["high"].astype(float); l_s = b["low"].astype(float); o_s = b["open"].astype(float)
atr_s = pd.Series(atr_u, index=b.index).clip(lower=1e-6); rng = (h_s - l_s).clip(lower=1e-6)
prev_lo8 = l_s.shift(1).rolling(8, min_periods=1).min(); prev_hi8 = h_s.shift(1).rolling(8, min_periods=1).max()
tr = pd.concat([h_s - l_s, (h_s - c_s.shift(1)).abs(), (l_s - c_s.shift(1)).abs()], axis=1).max(axis=1)
atr5 = tr.rolling(5, min_periods=1).mean(); atr50 = tr.rolling(50, min_periods=1).mean().clip(lower=1e-6)
hr = b.index.hour.astype(float) + b.index.minute.astype(float) / 60.0
extra16 = {
    "PRO_Spring_Bull_1b":    ((l_s < prev_lo8) & (c_s > prev_lo8)).astype(float) * ((c_s - l_s) / rng),
    "PRO_Upthrust_Bear_1b":  ((h_s > prev_hi8) & (c_s < prev_hi8)).astype(float) * ((h_s - c_s) / rng),
    "PRO_ATR5_50_Ratio":     (atr5 / atr50).clip(0.2, 4.0),
    "PRO_Efficiency_6":      ((c_s - c_s.shift(6)).abs() / rng.rolling(6, min_periods=1).sum().clip(lower=1e-6)).fillna(0.0),
    "PRO_Efficiency_16":     ((c_s - c_s.shift(16)).abs() / rng.rolling(16, min_periods=1).sum().clip(lower=1e-6)).fillna(0.0),
    "PRO_Dist_Hi20_ATR":     ((h_s.rolling(20, min_periods=1).max() - c_s) / atr_s).clip(0.0, 8.0),
    "PRO_Dist_Lo20_ATR":     ((c_s - l_s.rolling(20, min_periods=1).min()) / atr_s).clip(0.0, 8.0),
    "PRO_Hour_Sin":          np.sin(2.0 * np.pi * hr / 24.0),
    "PRO_Hour_Cos":          np.cos(2.0 * np.pi * hr / 24.0),
    "PRO_LDN_Session":       ((b.index.hour >= 6) & (b.index.hour <= 11)).astype(float),
    "PRO_NY_Session":        ((b.index.hour >= 12) & (b.index.hour <= 17)).astype(float),
    "PRO_Ret2_ATR":          ((c_s - c_s.shift(2)) / atr_s).fillna(0.0).clip(-5.0, 5.0),
    "PRO_Ret6_ATR":          ((c_s - c_s.shift(6)) / atr_s).fillna(0.0).clip(-6.0, 6.0),
    "PRO_Wick_Asym":         (((c_s - o_s).abs() / rng) * np.sign(c_s - o_s)).fillna(0.0),
}
extra16["PRO_Spring_Bull_3b"]   = pd.Series(extra16["PRO_Spring_Bull_1b"], index=b.index).rolling(3, min_periods=1).max()
extra16["PRO_Upthrust_Bear_3b"] = pd.Series(extra16["PRO_Upthrust_Bear_1b"], index=b.index).rolling(3, min_periods=1).max()
for k, v in extra16.items():
    b[k] = np.nan_to_num(np.asarray(v, dtype=float), nan=0.0, posinf=0.0, neginf=0.0)
f113 = list(f97) + list(extra16.keys())

cl = b["close"].values.astype(float); hi = b["high"].values.astype(float); lo = b["low"].values.astype(float)
X113 = b[f113].values.astype(float); n_total = len(b); H_MAX = 48
sep06_i = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
folds = [("F1", sep06_i-15000, sep06_i-10000), ("F2", sep06_i-10000, sep06_i-5000), ("F3", sep06_i-5000, sep06_i), ("F4", sep06_i, sep06_i+5000)]

sl_B1 = lambda i: (max(1.2*zb[i], 10.0), max(1.2*zs[i], 10.0))
tp_B1 = lambda i: (max(max(1.2*zb[i], 10.0)*1.5, atr_u[i]), max(max(1.2*zs[i], 10.0)*1.5, atr_u[i]))
yb = np.zeros(n_total, dtype=int); ys = np.zeros(n_total, dtype=int)
for i in range(n_total - H_MAX):
    c0 = cl[i]; sb, ss = sl_B1(i); tbb, tss = tp_B1(i)
    for k in range(1, H_MAX+1):
        if lo[i+k] <= c0-sb: break
        if hi[i+k] >= c0+tbb: yb[i]=1; break
    for k in range(1, H_MAX+1):
        if hi[i+k] >= c0+ss: break
        if lo[i+k] <= c0-tss: ys[i]=1; break

P_BIN = dict(objective="binary", n_estimators=240, learning_rate=0.025, max_depth=4, num_leaves=16,
             min_child_samples=70, subsample=0.8, subsample_freq=1, colsample_bytree=0.55,
             reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)

windows_29 = []
for fn, fs, fe in folds:
    tr_f = np.arange(0, fs-96); te_f = np.arange(fs, fe)
    pb = LGBMClassifier(**P_BIN).fit(X113[tr_f], yb[tr_f]).predict_proba(X113[te_f])[:,1]
    ps = LGBMClassifier(**P_BIN).fit(X113[tr_f], ys[tr_f]).predict_proba(X113[te_f])[:,1]
    df_p = pb - ps
    sg = np.where((df_p>=0.05)&(pb>=0.36), 1, np.where((-df_p>=0.05)&(ps>=0.35), -1, 0))
    windows_29.append((sg, te_f))

run_matrix("REF-29 PRO-LABA (20K OOS Jan-Nov 2026, Sekuensial Real Trading)", windows_29, cl, hi, lo, sequential=True)
