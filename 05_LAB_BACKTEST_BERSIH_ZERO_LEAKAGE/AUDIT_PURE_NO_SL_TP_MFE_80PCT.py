# -*- coding: utf-8 -*-
"""
Zero-Leakage Audit: Pure Directional Performance WITHOUT SL & WITHOUT TP ("tanpa faktor keuangan")
Compares Random Coin-Flip vs SKRIPSI-V27 vs PRO-V27 Live vs REF-29 (PRO-LABA & PRO-PRESISI)
on identical 4-Fold 20K OOS (Jan-Nov 2026) and Paper 5K (30 Aug-13 Nov).
"""
import os, sys, warnings, importlib.util, time
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier

BASE_DIR  = r"d:\SKRIPSI INFORMATIKA"
AUDIT_DIR = os.path.join(BASE_DIR, "02_AUDIT_EKSPERIMEN_REF27")

def load_mod(name, path):
    d = os.path.dirname(path)
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, d); spec.loader.exec_module(mod); sys.path.pop(0)
    return mod

eng_audit = load_mod("eng_audit", os.path.join(AUDIT_DIR, "ref25_ref26_engine.py"))
eng_root  = load_mod("eng_root",  os.path.join(BASE_DIR,  "ref25_ref26_engine.py"))

assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
mt5.symbol_select("XAUUSD", True); mt5.symbol_select("DXY", True)
def fetch(sym, tf, cnt):
    for _ in range(5):
        r = mt5.copy_rates_from_pos(sym, tf, 0, cnt)
        if r is not None and len(r) > 0:
            return pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
        time.sleep(0.5)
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

b_aud_all, f97, zb_aud_all, zs_aud_all, atr_all = eng_audit.extract_ref27_ref28_features(
    df_m15, df_h1=m_h1, df_h4=m_h4, df_dxy=dxy_al, df_dxy_h1=m_dh1, df_dxy_h4=m_dh4
)
b_rot_all, _, zb_rot_all, zs_rot_all, _ = eng_root.extract_ref27_ref28_features(
    df_m15, df_h1=m_h1, df_h4=m_h4, df_dxy=dxy_al, df_dxy_h1=m_dh1, df_dxy_h4=m_dh4
)

mid24_i = b_aud_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
ba = b_aud_all.iloc[mid24_i:].copy(); zb_a = zb_aud_all[mid24_i:]; zs_a = zs_aud_all[mid24_i:]; atr_u = atr_all[mid24_i:]
br = b_rot_all.iloc[mid24_i:].copy(); zb_r = zb_rot_all[mid24_i:]; zs_r = zs_rot_all[mid24_i:]

c_s = ba["close"].astype(float); h_s = ba["high"].astype(float); l_s = ba["low"].astype(float); o_s = ba["open"].astype(float)
atr_s = pd.Series(atr_u, index=ba.index).clip(lower=1e-6); rng = (h_s - l_s).clip(lower=1e-6)
prev_lo8 = l_s.shift(1).rolling(8, min_periods=1).min(); prev_hi8 = h_s.shift(1).rolling(8, min_periods=1).max()
tr = pd.concat([h_s - l_s, (h_s - c_s.shift(1)).abs(), (l_s - c_s.shift(1)).abs()], axis=1).max(axis=1)
atr5 = tr.rolling(5, min_periods=1).mean(); atr50 = tr.rolling(50, min_periods=1).mean().clip(lower=1e-6)
hr = ba.index.hour.astype(float) + ba.index.minute.astype(float) / 60.0
extra_feats = {
    "PRO_Spring_Bull_1b":    ((l_s < prev_lo8) & (c_s > prev_lo8)).astype(float) * ((c_s - l_s) / rng),
    "PRO_Upthrust_Bear_1b":  ((h_s > prev_hi8) & (c_s < prev_hi8)).astype(float) * ((h_s - c_s) / rng),
    "PRO_ATR5_50_Ratio":     (atr5 / atr50).clip(0.2, 4.0),
    "PRO_Efficiency_6":      ((c_s - c_s.shift(6)).abs() / rng.rolling(6, min_periods=1).sum().clip(lower=1e-6)).fillna(0.0),
    "PRO_Efficiency_16":     ((c_s - c_s.shift(16)).abs() / rng.rolling(16, min_periods=1).sum().clip(lower=1e-6)).fillna(0.0),
    "PRO_Dist_Hi20_ATR":     ((h_s.rolling(20, min_periods=1).max() - c_s) / atr_s).clip(0.0, 8.0),
    "PRO_Dist_Lo20_ATR":     ((c_s - l_s.rolling(20, min_periods=1).min()) / atr_s).clip(0.0, 8.0),
    "PRO_Hour_Sin":          np.sin(2.0 * np.pi * hr / 24.0),
    "PRO_Hour_Cos":          np.cos(2.0 * np.pi * hr / 24.0),
    "PRO_LDN_Session":       ((ba.index.hour >= 6) & (ba.index.hour <= 11)).astype(float),
    "PRO_NY_Session":        ((ba.index.hour >= 12) & (ba.index.hour <= 17)).astype(float),
    "PRO_Ret2_ATR":          ((c_s - c_s.shift(2)) / atr_s).fillna(0.0).clip(-5.0, 5.0),
    "PRO_Ret6_ATR":          ((c_s - c_s.shift(6)) / atr_s).fillna(0.0).clip(-6.0, 6.0),
    "PRO_Wick_Asym":         (((c_s - o_s).abs() / rng) * np.sign(c_s - o_s)).fillna(0.0),
}
extra_feats["PRO_Spring_Bull_3b"]   = pd.Series(extra_feats["PRO_Spring_Bull_1b"], index=ba.index).rolling(3, min_periods=1).max()
extra_feats["PRO_Upthrust_Bear_3b"] = pd.Series(extra_feats["PRO_Upthrust_Bear_1b"], index=ba.index).rolling(3, min_periods=1).max()
for k, v in extra_feats.items():
    ba[k] = np.nan_to_num(np.asarray(v, dtype=float), nan=0.0, posinf=0.0, neginf=0.0)
f113 = list(f97) + list(extra_feats.keys())

cl = ba["close"].values.astype(float); hi = ba["high"].values.astype(float); lo = ba["low"].values.astype(float)
X97_a = ba[f97].values.astype(float); X97_r = br[f97].values.astype(float); X113 = ba[f113].values.astype(float)
gk_arr = ba["GK_Vol_Ratio"].values.astype(float)
H_MAX = 48; n_total = len(ba)

aug30_i = ba.index.get_indexer([pd.Timestamp("2026-08-30 22:30:00")], method="bfill")[0]
sep06_i = ba.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
folds = [("F1", sep06_i-15000, sep06_i-10000), ("F2", sep06_i-10000, sep06_i-5000), ("F3", sep06_i-5000, sep06_i), ("F4", sep06_i, sep06_i+5000)]

def eval_pure_nosltp(name, g_indices, dirs):
    c4=[]; c16=[]; c48=[]; mfe_gt_mae=[]; ev85=[]; ev15=[]; max_mfe=[]
    for g_i, s in zip(g_indices, dirs):
        if g_i + 48 >= len(cl): continue
        en = cl[g_i]
        favs = (hi[g_i+1:g_i+49]-en) if s==1 else (en-lo[g_i+1:g_i+49])
        advs = (en-lo[g_i+1:g_i+49]) if s==1 else (hi[g_i+1:g_i+49]-en)
        mfe = float(np.max(favs)); mae = float(np.max(advs))
        mfe_gt_mae.append(mfe > mae)
        ev85.append(mfe >= 8.5)
        ev15.append(mfe >= 15.0)
        max_mfe.append(mfe)
        c4.append(((cl[g_i+4]-en)*s) > 0)
        c16.append(((cl[g_i+16]-en)*s) > 0)
        c48.append(((cl[g_i+48]-en)*s) > 0)
    print(f"  {name:42s} | N={len(c48):5d} | C4={100*np.mean(c4):5.2f}% C16={100*np.mean(c16):5.2f}% C48={100*np.mean(c48):5.2f}% | MFE>|MAE|={100*np.mean(mfe_gt_mae):5.2f}% | Sentuh+$8.5={100*np.mean(ev85):5.2f}% | Sentuh+$15={100*np.mean(ev15):5.2f}%")

# 1. Random Coin-Flip baseline on 20K OOS
rng_np = np.random.default_rng(42)
idx_20k = np.concatenate([np.arange(fs, fe) for _, fs, fe in folds])
rand_dirs = rng_np.choice([-1, 1], size=len(idx_20k))

# Train 3-class audit & root + REF-29 binary
def make_y3(zb_v, zs_v):
    tb = np.maximum(zb_v * 2.0, 1.0 * atr_u); ts = np.maximum(zs_v * 2.0, 1.0 * atr_u)
    y3 = np.zeros(n_total, dtype=int)
    for i in range(n_total - H_MAX):
        c0 = cl[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
        for k in range(1, H_MAX + 1):
            if lo[i+k] <= c0 - zb_v[i]: bh = -1; bk = k; break
            if hi[i+k] >= c0 + tb[i]: bh =  1; bk = k; break
        for k in range(1, H_MAX + 1):
            if hi[i+k] >= c0 + zs_v[i]: sh = -1; sk = k; break
            if lo[i+k] <= c0 - ts[i]: sh =  1; sk = k; break
        if bh == 1 and sh != 1: y3[i] = 1
        elif sh == 1 and bh != 1: y3[i] = 2
        elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2
    return y3

y3_a = make_y3(zb_a, zs_a); y3_r = make_y3(zb_r, zs_r)
P_LGBM_M = dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025,
                max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1,
                colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)
P_BIN = dict(objective="binary", n_estimators=240, learning_rate=0.025, max_depth=4, num_leaves=16,
             min_child_samples=70, subsample=0.8, subsample_freq=1, colsample_bytree=0.55,
             reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)

sl_B1 = lambda i: (max(1.2*zb_a[i], 10.0), max(1.2*zs_a[i], 10.0))
tp_B1 = lambda i: (max(max(1.2*zb_a[i], 10.0)*1.5, atr_u[i]), max(max(1.2*zs_a[i], 10.0)*1.5, atr_u[i]))
sl_T  = lambda i: (float(np.clip(1.5*atr_u[i], 12.0, 24.0)), float(np.clip(1.5*atr_u[i], 12.0, 24.0)))
tp_T  = lambda i: (float(np.clip(1.5*atr_u[i], 12.0, 24.0)*1.35), float(np.clip(1.5*atr_u[i], 12.0, 24.0)*1.35))

def make_bin(sl_fn, tp_fn):
    yb = np.zeros(n_total, dtype=int); ys = np.zeros(n_total, dtype=int)
    for i in range(n_total - H_MAX):
        c0 = cl[i]; sb, ss = sl_fn(i); tbb, tss = tp_fn(i)
        for k in range(1, H_MAX+1):
            if lo[i+k] <= c0-sb: break
            if hi[i+k] >= c0+tbb: yb[i]=1; break
        for k in range(1, H_MAX+1):
            if hi[i+k] >= c0+ss: break
            if lo[i+k] <= c0-tss: ys[i]=1; break
    return yb, ys

yb_B1, ys_B1 = make_bin(sl_B1, tp_B1)
yb_T,  ys_T  = make_bin(sl_T,  tp_T)

g_skr=[]; d_skr=[]; g_pro=[]; d_pro=[]; g_laba=[]; d_laba=[]; g_pres=[]; d_pres=[]
for fn, fs, fe in folds:
    tr_f = np.arange(0, fs-96); te_f = np.arange(fs, fe)
    pa = LGBMClassifier(**P_LGBM_M).fit(X97_a[tr_f], y3_a[tr_f]).predict_proba(X97_a[te_f])
    pr = LGBMClassifier(**P_LGBM_M).fit(X97_r[tr_f], y3_r[tr_f]).predict_proba(X97_r[te_f])
    pbl = LGBMClassifier(**P_BIN).fit(X113[tr_f], yb_B1[tr_f]).predict_proba(X113[te_f])[:,1]
    psl = LGBMClassifier(**P_BIN).fit(X113[tr_f], ys_B1[tr_f]).predict_proba(X113[te_f])[:,1]
    pbp = LGBMClassifier(**P_BIN).fit(X113[tr_f], yb_T[tr_f]).predict_proba(X113[te_f])[:,1]
    psp = LGBMClassifier(**P_BIN).fit(X113[tr_f], ys_T[tr_f]).predict_proba(X113[te_f])[:,1]
    for idx_l, gi in enumerate(te_f):
        pn, pb, ps = pa[idx_l]
        if abs(pb-ps)>=0.08 and gk_arr[gi]>=0.85 and (pb>pn or ps>pn):
            g_skr.append(gi); d_skr.append(1 if pb>ps else -1)
        pn, pb, ps = pr[idx_l]
        if abs(pb-ps)>=0.07 and (pb>pn or ps>pn):
            g_pro.append(gi); d_pro.append(1 if pb>ps else -1)
        df1 = pbl[idx_l]-psl[idx_l]
        if df1>=0.05 and pbl[idx_l]>=0.36: g_laba.append(gi); d_laba.append(1)
        elif -df1>=0.05 and psl[idx_l]>=0.35: g_laba.append(gi); d_laba.append(-1)
        df2 = pbp[idx_l]-psp[idx_l]
        if df2>=0.07 and pbp[idx_l]>=0.39: g_pres.append(gi); d_pres.append(1)
        elif -df2>=0.07 and psp[idx_l]>=0.37: g_pres.append(gi); d_pres.append(-1)

print("=== PREDIKSI MURNI TANPA SL & TANPA TP (SEMUA BAR SINYAL DI 20K OOS JAN-NOV 2026) ===", flush=True)
eval_pure_nosltp("0. RANDOM COIN-FLIP (Tebak Acak 50/50)", idx_20k, rand_dirs)
eval_pure_nosltp("1. SKRIPSI-V27 Kanonis (All Signal Bars)", g_skr, d_skr)
eval_pure_nosltp("2. PRO-V27 Live Saat Ini (All Signal Bars)", g_pro, d_pro)
eval_pure_nosltp("3. REF-29 PRO-LABA (All Signal Bars)", g_laba, d_laba)
eval_pure_nosltp("4. REF-29 PRO-PRESISI Ketat (All Bars)", g_pres, d_pres)
