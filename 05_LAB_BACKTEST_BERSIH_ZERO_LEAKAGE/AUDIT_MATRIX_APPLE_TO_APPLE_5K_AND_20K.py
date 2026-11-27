# -*- coding: utf-8 -*-
"""
100% Apple-to-Apple 4x4 Fixed SL/TP First-Touch Matrix:
SKRIPSI-V27 (Canonical 97F) vs REF-29 PRO-LABA (Binary 113F)
evaluated on:
1) IDENTICAL 5.000 OOS (Paper 5K: 2026-08-30 .. 2026-11-13)
2) IDENTICAL 20.000 OOS (4 Folds: Jan-Nov 2026)
"""
import os, sys, warnings, importlib.util, time
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier

BASE_DIR  = r"d:\SKRIPSI INFORMATIKA"
AUDIT_DIR = os.path.join(BASE_DIR, "02_AUDIT_EKSPERIMEN_REF27")
spec = importlib.util.spec_from_file_location("eng_audit", os.path.join(AUDIT_DIR, "ref25_ref26_engine.py"))
eng_audit = importlib.util.module_from_spec(spec)
sys.path.insert(0, AUDIT_DIR); spec.loader.exec_module(eng_audit); sys.path.pop(0)

assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
for s in ["XAUUSD", "DXY"]: mt5.symbol_select(s, True)
def fetch(sym, tf, cnt):
    for _ in range(5):
        r = mt5.copy_rates_from_pos(sym, tf, 0, cnt)
        if r is not None and len(r) > 0:
            return pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
        time.sleep(0.4)
    raise RuntimeError(sym)

m_m15  = fetch("XAUUSD", mt5.TIMEFRAME_M15, 75000)
m_h1   = fetch("XAUUSD", mt5.TIMEFRAME_H1,  35000)
m_h4   = fetch("XAUUSD", mt5.TIMEFRAME_H4,  12000)
m_dm15 = fetch("DXY",    mt5.TIMEFRAME_M15, 75000)
m_dh1  = fetch("DXY",    mt5.TIMEFRAME_H1,  35000)
m_dh4  = fetch("DXY",    mt5.TIMEFRAME_H4,  12000)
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
X97 = b[f97].values.astype(float); X113 = b[f113].values.astype(float)
gk_arr = b["GK_Vol_Ratio"].values.astype(float)
H_MAX = 48; n_total = len(b)

aug30_i = b.index.get_indexer([pd.Timestamp("2026-08-30 22:30:00")], method="bfill")[0]
sep06_i = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
folds = [("F1", sep06_i-15000, sep06_i-10000), ("F2", sep06_i-10000, sep06_i-5000), ("F3", sep06_i-5000, sep06_i), ("F4", sep06_i, sep06_i+5000)]

# Labels
tb3 = np.maximum(zb * 2.0, 1.0 * atr_u); ts3 = np.maximum(zs * 2.0, 1.0 * atr_u)
y3 = np.zeros(n_total, dtype=int)
for i in range(n_total - H_MAX):
    c0 = cl[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
    for k in range(1, H_MAX+1):
        if lo[i+k] <= c0-zb[i]: bh=-1; bk=k; break
        if hi[i+k] >= c0+tb3[i]: bh=1; bk=k; break
    for k in range(1, H_MAX+1):
        if hi[i+k] >= c0+zs[i]: sh=-1; sk=k; break
        if lo[i+k] <= c0-ts3[i]: sh=1; sk=k; break
    if bh==1 and sh!=1: y3[i]=1
    elif sh==1 and bh!=1: y3[i]=2
    elif bh==1 and sh==1: y3[i]=1 if bk<=sk else 2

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

P_MC = dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025, max_depth=4, num_leaves=16,
            min_child_samples=70, subsample=0.8, subsample_freq=1, colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0,
            min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)
P_BN = dict(objective="binary", n_estimators=240, learning_rate=0.025, max_depth=4, num_leaves=16,
            min_child_samples=70, subsample=0.8, subsample_freq=1, colsample_bytree=0.55, reg_alpha=2.0, reg_lambda=6.0,
            min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)

# Generate signals for both on Paper 5K & 20K OOS
w27_20k = []; w29_20k = []
for fn, fs, fe in folds:
    tr_f = np.arange(0, fs-96); te_f = np.arange(fs, fe)
    p27 = LGBMClassifier(**P_MC).fit(X97[tr_f], y3[tr_f]).predict_proba(X97[te_f])
    s27 = np.where((p27[:,1]-p27[:,2]>=0.08)&(gk_arr[te_f]>=0.85)&(p27[:,1]>p27[:,0]), 1,
          np.where((p27[:,2]-p27[:,1]>=0.08)&(gk_arr[te_f]>=0.85)&(p27[:,2]>p27[:,0]), -1, 0))
    w27_20k.append((s27, te_f))

    pb = LGBMClassifier(**P_BN).fit(X113[tr_f], yb[tr_f]).predict_proba(X113[te_f])[:,1]
    ps = LGBMClassifier(**P_BN).fit(X113[tr_f], ys[tr_f]).predict_proba(X113[te_f])[:,1]
    s29 = np.where((pb-ps>=0.05)&(pb>=0.36), 1, np.where((ps-pb>=0.05)&(ps>=0.35), -1, 0))
    w29_20k.append((s29, te_f))

tr_p = np.arange(0, aug30_i-96); wp = np.arange(aug30_i, aug30_i+5000)
p27_p = LGBMClassifier(**P_MC).fit(X97[tr_p], y3[tr_p]).predict_proba(X97[wp])
s27_p = np.where((p27_p[:,1]-p27_p[:,2]>=0.08)&(gk_arr[wp]>=0.85)&(p27_p[:,1]>p27_p[:,0]), 1,
        np.where((p27_p[:,2]-p27_p[:,1]>=0.08)&(gk_arr[wp]>=0.85)&(p27_p[:,2]>p27_p[:,0]), -1, 0))
pb_p = LGBMClassifier(**P_BN).fit(X113[tr_p], yb[tr_p]).predict_proba(X113[wp])[:,1]
ps_p = LGBMClassifier(**P_BN).fit(X113[tr_p], ys[tr_p]).predict_proba(X113[wp])[:,1]
s29_p = np.where((pb_p-ps_p>=0.05)&(pb_p>=0.36), 1, np.where((ps_p-pb_p>=0.05)&(ps_p>=0.35), -1, 0))

def sim_cell(windows, tp_v, sl_v, with_cd=False):
    tp_c=0; sl_c=0; tm_c=0; nets=[]
    for sig_arr, idx_arr in windows:
        i = 0; n = len(sig_arr); st_d=0; st_c=0; last_l=-999
        while i < n:
            s = int(sig_arr[i])
            if s == 0: i += 1; continue
            if with_cd and s==st_d and st_c>=2 and (i-last_l)<6: i += 1; continue
            g_i = int(idx_arr[i]); en = float(cl[g_i])
            ex = min(g_i+48, len(cl)-1); rp = (cl[ex]-en) if s==1 else (en-cl[ex]); rsn="TIME"
            for j in range(g_i+1, min(g_i+49, len(cl))):
                fav = (hi[j]-en) if s==1 else (en-lo[j]); adv = (lo[j]-en) if s==1 else (en-hi[j])
                if adv <= -sl_v: rp=-sl_v; ex=j; rsn="SL"; break
                if fav >= tp_v:  rp= tp_v; ex=j; rsn="TP"; break
            net = rp - 0.35; nets.append(net)
            if rsn=="TP": tp_c+=1
            elif rsn=="SL": sl_c+=1
            else: tm_c+=1
            if net<=0: st_c=(st_c+1) if st_d==s else 1; st_d=s; last_l=ex-int(idx_arr[0])
            else: st_d=0; st_c=0
            i = (ex - int(idx_arr[0])) + 1
    arr = np.array(nets, dtype=float); tot = len(arr)
    return dict(Tr=tot, WR=round(100*tp_c/max(tot,1),2), SLp=round(100*sl_c/max(tot,1),2), PnL=round(float(arr.sum()),2))

TPS = [8.5, 10.0, 15.0, 20.0]; SLS = [8.5, 10.0, 15.0, 20.0]

print("=== [A] APPLE-TO-APPLE 5.000 OOS IDENTIK (Paper 5K: 30 Agt - 13 Nov 2026) ===", flush=True)
print(f"  {'TP':>5s} | {'SL':>5s} || {'SKRIPSI-V27 (5K)':^32s} || {'REF-29 PRO-LABA (5K, CD6)':^32s}", flush=True)
print("  " + "-"*83, flush=True)
for tp_v in TPS:
    for sl_v in SLS:
        r27 = sim_cell([(s27_p, wp)], tp_v, sl_v, with_cd=False)
        r29 = sim_cell([(s29_p, wp)], tp_v, sl_v, with_cd=True)
        print(f"  ${tp_v:4.1f} | -${sl_v:4.1f} || {r27['Tr']:3d}tr WR={r27['WR']:5.2f}% SL={r27['SLp']:5.2f}% ${r27['PnL']:+7.2f} || {r29['Tr']:3d}tr WR={r29['WR']:5.2f}% SL={r29['SLp']:5.2f}% ${r29['PnL']:+7.2f}", flush=True)

print("\n=== [B] APPLE-TO-APPLE 20.000 OOS IDENTIK (4 Fold: Jan - Nov 2026) ===", flush=True)
print(f"  {'TP':>5s} | {'SL':>5s} || {'SKRIPSI-V27 (20K)':^32s} || {'REF-29 PRO-LABA (20K, CD6)':^32s}", flush=True)
print("  " + "-"*83, flush=True)
for tp_v in TPS:
    for sl_v in SLS:
        r27 = sim_cell(w27_20k, tp_v, sl_v, with_cd=False)
        r29 = sim_cell(w29_20k, tp_v, sl_v, with_cd=True)
        print(f"  ${tp_v:4.1f} | -${sl_v:4.1f} || {r27['Tr']:4d}tr WR={r27['WR']:5.2f}% SL={r27['SLp']:5.2f}% ${r27['PnL']:+7.2f} || {r29['Tr']:4d}tr WR={r29['WR']:5.2f}% SL={r29['SLp']:5.2f}% ${r29['PnL']:+7.2f}", flush=True)
