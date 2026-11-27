# -*- coding: utf-8 -*-
"""
Audit Empiris Seragam (100% Zero-Leakage Causal):
1. Perbandingan Apple-to-Apple: REF-19, REF-20, REF-21, REF-23, REF-24 vs REF-25 & REF-26
   pada dataset & standar uji IDENTIK (Mid_2024..Now, OOS = 5.000 bar, 4-Fold WFA).
2. Audit Lengkap 5 Tes Kestabilan Resmi untuk REF-25 & REF-26 (+ pembanding REF-19, 23, 24).
"""
import os, sys, json, time, warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE)

import joblib
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from itertools import combinations
from lightgbm import LGBMClassifier
from xgboost import XGBClassifier
import torch
import torch.nn as nn
from sklearn.preprocessing import StandardScaler

import real_macro_pipeline as rmp
import ref25_ref26_engine as eng

t0 = time.time()
np.random.seed(42)
torch.manual_seed(42)

# ==============================================================================
# 1. TARIK DATA MT5 IDENTIK
# ==============================================================================
assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
df_m15 = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 80000))
df_h1  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1,  0, 48000))
df_h4  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4,  0, 15000))
df_dxy = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_M15, 0, 80000))
si_xau = mt5.symbol_info("XAUUSD")
pt_val = si_xau.point if si_xau else 0.01
mt5.shutdown()

df_m15 = df_m15[df_m15.index <= df_m15.index[-2]].copy()
df_m15 = df_m15[df_m15.index >= max(df_m15.index[0], df_dxy.index[0])]
dxy_al = pd.merge_asof(
    pd.DataFrame({"time": df_m15.index}).sort_values("time"),
    df_dxy.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

# Ekstraksi fitur pipeline lama yang sudah direfactor kausal (REF-19..24)
df_rmp_all = rmp.extract_real_macro_features(df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=dxy_al)
close = df_rmp_all["close"].values; high = df_rmp_all["high"].values
low = df_rmp_all["low"].values; open_p = df_rmp_all["open"].values
s_high_40 = df_rmp_all["high"].rolling(40, min_periods=20).max().values
s_low_40  = df_rmp_all["low"].rolling(40, min_periods=20).min().values
pd_40 = np.clip((close - s_low_40) / np.maximum(s_high_40 - s_low_40, 0.01), 0.0, 1.0)
atr_14 = df_rmp_all["ATR_14"].values
cr = np.maximum(high - low, 0.01)
uw = np.maximum(0.0, high - np.maximum(open_p, close)) / cr
lw = np.maximum(0.0, np.minimum(open_p, close) - low) / cr
df_rmp_all["PD_Array_Ratio"] = pd_40
df_rmp_all["Anti_FOMO_Exhaustion_Bull"] = np.where(close > open_p, np.maximum(0.0, (close - open_p) / (atr_14 + 1e-6) - 1.0), 0.0)
df_rmp_all["Anti_FOMO_Exhaustion_Bear"] = np.where(close < open_p, np.maximum(0.0, (open_p - close) / (atr_14 + 1e-6) - 1.0), 0.0)
df_rmp_all["Rejection_Wick_Floor"] = np.where(pd_40 < 0.35, lw, 0.0)
df_rmp_all["Rejection_Wick_Ceiling"] = np.where(pd_40 > 0.65, uw, 0.0)
sh10 = df_rmp_all["high"].shift(1).rolling(10, min_periods=5).max().values
sl10 = df_rmp_all["low"].shift(1).rolling(10, min_periods=5).min().values
df_rmp_all["Liquidity_Sweep_Signal"] = np.where((low < sl10) & (close > sl10) & (lw >= 0.30), 1.0, 0.0) - np.where((high > sh10) & (close < sh10) & (uw >= 0.30), 1.0, 0.0)
s_high_60 = df_rmp_all["high"].rolling(60, min_periods=30).max().values
s_low_60  = df_rmp_all["low"].rolling(60, min_periods=30).min().values
df_rmp_all["PD_Array_Ratio_60"] = np.clip((close - s_low_60) / np.maximum(s_high_60 - s_low_60, 0.01), 0.0, 1.0)
df_rmp_all["FVG_Bull_Gap"] = np.maximum(0.0, low - df_rmp_all["high"].shift(2).values) / (atr_14 + 1e-6)
df_rmp_all["FVG_Bear_Gap"] = np.maximum(0.0, df_rmp_all["low"].shift(2).values - high) / (atr_14 + 1e-6)
atr_ma = df_rmp_all["ATR_14"].rolling(20, min_periods=5).mean().values
df_rmp_all["ATR_Expansion_Ratio"] = np.where(atr_ma > 0, atr_14 / (atr_ma + 1e-6), 1.0)
FEATS_REF_24 = rmp.FEATS_PRO_73 + [
    "PD_Array_Ratio", "Anti_FOMO_Exhaustion_Bull", "Anti_FOMO_Exhaustion_Bear",
    "Rejection_Wick_Floor", "Rejection_Wick_Ceiling", "Liquidity_Sweep_Signal",
    "PD_Array_Ratio_60", "FVG_Bull_Gap", "FVG_Bear_Gap", "ATR_Expansion_Ratio"
]

# Ekstraksi fitur REF-25 & REF-26
b_all, fcols25, zsb_all, zss_all, atr_all = eng.extract_ref25_ref26_features(df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=dxy_al)
mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
b = b_all.iloc[mid24_i:].copy()
b_rmp = df_rmp_all.loc[b.index].copy()
zsb = zsb_all[mid24_i:]; zss = zss_all[mid24_i:]; atr_u = atr_all[mid24_i:]
oo_i = len(b) - 5000
n_total = len(b)
print(f"Dataset Identik Mid_2024..Now: {n_total} bars ({b.index[0]} -> {b.index[-1]}) | OOS={len(b)-oo_i} bars")

# ==============================================================================
# 2. UTILITAS SIMULATOR & 5 TES KESTABILAN IDENTIK
# ==============================================================================
def run_trades_raw(df_s, sig, tp, sl, h=None):
    c_ = df_s["close"].values; h_ = df_s["high"].values; l_ = df_s["low"].values
    ts_ = df_s.index; raw = []; bars = []
    i = 0; n = len(c_)
    while i < n - 1:
        s = int(sig[i])
        if s == 0:
            i += 1; continue
        en = c_[i]; td = float(tp[i]); sd = float(sl[i])
        end = (n - 1) if h is None else min(n - 1, i + h)
        ex = end; rp = (c_[end] - en) if s == 1 else (en - c_[end])
        for j in range(i + 1, end + 1):
            if s == 1:
                if l_[j] <= en - sd: rp = -sd; ex = j; break
                if h_[j] >= en + td: rp =  td; ex = j; break
            else:
                if h_[j] >= en + sd: rp = -sd; ex = j; break
                if l_[j] <= en - td: rp =  td; ex = j; break
        raw.append(rp); bars.append(i)
        i = ex + 1
    return np.array(raw, dtype=float), np.array(bars, dtype=int)

def summarize_raw(raw_pnls, friction=0.35):
    if len(raw_pnls) == 0:
        return dict(trades=0, wr=0.0, pnl=0.0, pf=0.0, dd=0.0)
    a = raw_pnls - friction
    eq = np.cumsum(a)
    pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    ws = float(a[a > 0].sum()); ls = float(-a[a <= 0].sum())
    return dict(
        trades=int(len(a)),
        wr=round(100.0 * float((a > 0).mean()), 2),
        pnl=round(float(a.sum()), 2),
        pf=round(ws / ls if ls > 1e-9 else 99.0, 2),
        dd=round(float(np.max(np.maximum(0.0, pk - eq))), 2),
    )

def monte_carlo_test(raw_pnls, friction=0.35, n_iter=10000, seed=42):
    if len(raw_pnls) < 5:
        return dict(med_pnl=0.0, p05_pnl=0.0, var95_dd=0.0, prob_pos=0.0, ror_250=100.0)
    rng = np.random.default_rng(seed)
    a = raw_pnls - friction
    n = len(a)
    idx = rng.integers(0, n, size=(n_iter, n))
    samples = a[idx]
    totals = samples.sum(axis=1)
    cum = np.cumsum(samples, axis=1)
    pks = np.maximum.accumulate(np.concatenate([np.zeros((n_iter, 1)), cum], axis=1), axis=1)[:, 1:]
    dds = np.max(np.maximum(0.0, pks - cum), axis=1)
    return dict(
        med_pnl=round(float(np.median(totals)), 2),
        p05_pnl=round(float(np.percentile(totals, 5)), 2),
        var95_dd=round(float(np.percentile(dds, 95)), 2),
        prob_pos=round(100.0 * float((totals > 0).mean()), 2),
        ror_250=round(100.0 * float((dds >= 250.0).mean()), 2),
    )

def regime_shift_test(df_s, raw_pnls, bars_idx, friction=0.35):
    if len(raw_pnls) == 0:
        return {}
    ema50 = df_s["close"].ewm(span=50, adjust=False).mean().values
    slope = (ema50 - pd.Series(ema50).shift(12).fillna(ema50[0]).values) / np.maximum(df_s["close"].values, 1.0)
    h_ = df_s["high"]; l_ = df_s["low"]; pc = df_s["close"].shift(1)
    tr = pd.concat([h_ - l_, (h_ - pc).abs(), (l_ - pc).abs()], axis=1).max(axis=1)
    atr_s = tr.ewm(alpha=1.0/14.0, adjust=False).mean().values
    atr_med = float(np.median(atr_s))
    reg_out = {}
    for rname in ["Bull", "Bear", "Chop"]:
        mask = np.zeros(len(bars_idx), dtype=bool)
        for k, bi in enumerate(bars_idx):
            slp = slope[bi]; atv = atr_s[bi]
            is_chop = (abs(slp) < 0.0010) or (atv < 0.85 * atr_med)
            if rname == "Chop": mask[k] = is_chop
            elif rname == "Bull": mask[k] = (not is_chop) and (slp >= 0.0010)
            else: mask[k] = (not is_chop) and (slp <= -0.0010)
        sub = raw_pnls[mask]
        reg_out[rname] = summarize_raw(sub, friction)
    return reg_out

# ==============================================================================
# 3. EVALUASI MODEL LAMA (.PKL DI DISK) & VERSI KAUSAL BERSIH PADA SPLIT SAMA
# ==============================================================================
te_oos = np.arange(oo_i, n_total)
tr_oos = np.arange(0, oo_i - 96)
df_oos = b.iloc[te_oos]

# Label TP=8.50 / SL=6.50 untuk REF-19..24 (kausal)
def make_fixed_labels(df_in, horizon=24, tp=8.50, sl=6.50):
    c = df_in["close"].values; h = df_in["high"].values; l = df_in["low"].values
    n = len(c); y = np.zeros(n, dtype=int)
    for i in range(n - horizon):
        c0 = c[i]; bh = 0; bb = 999; sh = 0; sb = 999
        for s in range(1, horizon + 1):
            if l[i + s] <= c0 - sl: bh = -1; bb = s; break
            if h[i + s] >= c0 + tp: bh =  1; bb = s; break
        for s in range(1, horizon + 1):
            if h[i + s] >= c0 + sl: sh = -1; sb = s; break
            if l[i + s] <= c0 - tp: sh =  1; sb = s; break
        if bh == 1 and sh != 1: y[i] = 1
        elif sh == 1 and bh != 1: y[i] = 2
        elif bh == 1 and sh == 1: y[i] = 1 if bb < sb else (2 if sb < bb else 0)
    return y

y_fix_h8  = make_fixed_labels(b, horizon=8, tp=8.50, sl=6.50)
y_fix_h24 = make_fixed_labels(b, horizon=24, tp=8.50, sl=6.50)

P_RMP = dict(
    objective="multiclass", num_class=3, n_estimators=320, learning_rate=0.020,
    max_depth=4, num_leaves=15, min_child_samples=80, subsample=0.80, subsample_freq=1,
    colsample_bytree=0.70, reg_alpha=3.0, reg_lambda=8.0, min_split_gain=0.05,
    random_state=42, n_jobs=-1, verbose=-1
)

# 4-Fold Expanding WFA splits identik dengan design_ref25_vs_ref26.py
wf_splits = [
    (0, int(n_total * 0.45), int(n_total * 0.60)),
    (0, int(n_total * 0.60), int(n_total * 0.75)),
    (0, int(n_total * 0.75), int(n_total * 0.90)),
    (0, oo_i, n_total),
]

def sig_fixed_probs(probs, hrs, th=0.545):
    n = len(probs); s = np.zeros(n, dtype=int)
    for i in range(n):
        eff = th + (0.05 if hrs[i] in (21, 22) else 0.0)
        p0, p1, p2 = probs[i]
        if p1 >= eff and p1 > p2 and p1 > p0: s[i] = 1
        elif p2 >= eff and p2 > p1 and p2 > p0: s[i] = -1
    return s

print("\n" + "="*100)
print("BAGIAN A: AUDIT KOMPARATIF APPLE-TO-APPLE REF-19..24 (CLEAN CAUSAL) VS REF-25 & REF-26")
print("Dataset & Split 100% Identik (Mid_2024..Now 56k bar | OOS 5.000 bar | Spread $0.35)")
print("="*100)

legacy_specs = [
    ("REF-19 Causal (65F, H24)", rmp.FEATS_SKRIPSI_65, y_fix_h24, 24),
    ("REF-20 Causal (73F, H8)",  rmp.FEATS_PRO_73,     y_fix_h8,   8),
    ("REF-21 Causal (79F Slanted, H8)", rmp.FEATS_PRO_79, y_fix_h8, 8),
    ("REF-23 Causal (79F Quant, H24)",  rmp.FEATS_REF_23, y_fix_h24, 24),
    ("REF-24 Causal (83F FVG+Mom, H8)", FEATS_REF_24,     y_fix_h8,   8),
]

legacy_results = {}
hrs_all = b.index.hour.values
tp85 = np.full(len(df_oos), 8.50); sl65 = np.full(len(df_oos), 6.50)

for name, fset, ylab, h_lim in legacy_specs:
    X_all_f = b_rmp[fset].values.astype(float)
    clf = LGBMClassifier(**P_RMP).fit(X_all_f[tr_oos], ylab[tr_oos])
    pr_oos = clf.predict_proba(X_all_f[te_oos])
    sg_oos = sig_fixed_probs(pr_oos, hrs_all[te_oos], 0.545)
    sg_oos50 = sig_fixed_probs(pr_oos, hrs_all[te_oos], 0.500)
    raw_h, bars_h = run_trades_raw(df_oos, sg_oos, tp85, sl65, h=h_lim)
    raw_ntc, _    = run_trades_raw(df_oos, sg_oos, tp85, sl65, h=None)
    raw_50, _     = run_trades_raw(df_oos, sg_oos50, tp85, sl65, h=h_lim)
    res_h   = summarize_raw(raw_h, 0.35)
    res_ntc = summarize_raw(raw_ntc, 0.35)
    res_50  = summarize_raw(raw_50, 0.35)
    # 4-Fold WFA
    wfa_pnls = []; wfa_pnls50 = []
    for ts_, te_, ve_ in wf_splits:
        tr_w = np.arange(ts_, te_ - 96); va_w = np.arange(te_, ve_)
        cm = LGBMClassifier(**P_RMP).fit(X_all_f[tr_w], ylab[tr_w])
        pw = cm.predict_proba(X_all_f[va_w])
        sw = sig_fixed_probs(pw, hrs_all[va_w], 0.545)
        sw50 = sig_fixed_probs(pw, hrs_all[va_w], 0.500)
        rw, _ = run_trades_raw(b.iloc[va_w], sw, np.full(len(va_w), 8.50), np.full(len(va_w), 6.50), h=h_lim)
        rw50, _ = run_trades_raw(b.iloc[va_w], sw50, np.full(len(va_w), 8.50), np.full(len(va_w), 6.50), h=h_lim)
        wfa_pnls.append(summarize_raw(rw, 0.35)["pnl"])
        wfa_pnls50.append(summarize_raw(rw50, 0.35)["pnl"])
    wfa_pos = sum(1 for x in wfa_pnls if x > 0)
    wfa_pos50 = sum(1 for x in wfa_pnls50 if x > 0)
    legacy_results[name] = {
        "oos_h": res_h, "oos_ntc": res_ntc, "oos_50": res_50,
        "wfa": wfa_pnls, "wfa_pos": wfa_pos, "wfa_sum": round(sum(wfa_pnls), 2),
        "wfa50": wfa_pnls50, "wfa_pos50": wfa_pos50, "wfa_sum50": round(sum(wfa_pnls50), 2),
        "raw_h": raw_h, "bars_h": bars_h, "X_all": X_all_f, "ylab": ylab, "h_lim": h_lim
    }
    print(f"  {name:<32} | @54.5%: {res_h['trades']:>3}tr WR {res_h['wr']:>5.1f}% ${res_h['pnl']:>+7.2f} PF {res_h['pf']:>4.2f} (WFA {wfa_pos}/4 {[round(x,1) for x in wfa_pnls]}) | @50%: {res_50['trades']:>3}tr WR {res_50['wr']:>5.1f}% ${res_50['pnl']:>+7.2f} PF {res_50['pf']:>4.2f} (WFA {wfa_pos50}/4)")

# Juga uji .pkl asli di disk (v19 causal, v23 causal, v20/21/24 pada window strict post-Nov-9 unseen)
print("\n[SAVED .PKL CHECK ON DISK]Strict Unseen Post-Nov-9 (2026-11-09 16:00 .. Terkini):")
post_nov9_mask = b.index >= pd.Timestamp("2026-11-09 16:00:00")
df_pn9 = b[post_nov9_mask]; rmp_pn9 = b_rmp[post_nov9_mask]
hrs_pn9 = df_pn9.index.hour.values
saved_specs = [
    ("Saved REF-19 Causal (11/11)", "model_m15_skripsi_65f_real_macro_v19.pkl", rmp.FEATS_SKRIPSI_65, 24),
    ("Saved REF-20 (11/05 Old)",    "model_m15_pro_73f_real_macro_v20.pkl",     rmp.FEATS_PRO_73,      8),
    ("Saved REF-21 (11/05 Old)",    "model_m15_pro_79f_slanted_v21.pkl",        rmp.FEATS_PRO_79,      8),
    ("Saved REF-23 Causal (11/11)", "model_m15_pro_79f_quant_trader_v23.pkl",   rmp.FEATS_REF_23,     24),
    ("Saved REF-24 83F (11/09 Old)","model_m15_pro_83f_quant_trader_v24.pkl",   FEATS_REF_24,          8),
]
for sname, pfile, fset, h_lim in saved_specs:
    mp = os.path.join(BASE, pfile)
    if not os.path.exists(mp): continue
    mdl = joblib.load(mp)
    pr = mdl.predict_proba(rmp_pn9[fset].values.astype(float))
    sg = sig_fixed_probs(pr, hrs_pn9, 0.545)
    raw_s, _ = run_trades_raw(df_pn9, sg, np.full(len(df_pn9), 8.50), np.full(len(df_pn9), 6.50), h=h_lim)
    rs = summarize_raw(raw_s, 0.35)
    print(f"  {sname:<28} ({len(df_pn9)} bars) -> {rs['trades']:>2}tr WR {rs['wr']:>5.1f}% Net ${rs['pnl']:>+7.2f} PF {rs['pf']:>4.2f} DD ${rs['dd']:>5.2f}")

# ==============================================================================
# 4. EVALUASI LENGKAP REF-25 & REF-26 PADA 5 TES KESTABILAN RESMI
# ==============================================================================
print("\n" + "="*100)
print("BAGIAN B: 5 TES KESTABILAN RESMI UNTUK REF-25 (SKRIPSI-V25) & REF-26 (PRO-V26)")
print("="*100)

rr_list = [1.0, 1.5, 2.0]
cl = b["close"].values.astype(float); hi = b["high"].values.astype(float); lo = b["low"].values.astype(float)
y3m, bwm, swm, bm = {}, {}, {}, {}
for rr in rr_list:
    tb = np.maximum(zsb * rr, 1.0 * atr_u); ts = np.maximum(zss * rr, 1.0 * atr_u)
    n = len(cl); y3 = np.zeros(n, dtype=int); bw = np.zeros(n, dtype=bool); sw = np.zeros(n, dtype=bool)
    for i in range(n - 48):
        c0 = cl[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
        for k in range(1, 49):
            if lo[i + k] <= c0 - zsb[i]: bh = -1; bk = k; break
            if hi[i + k] >= c0 + tb[i]:  bh =  1; bk = k; break
        for k in range(1, 49):
            if hi[i + k] >= c0 + zss[i]: sh = -1; sk = k; break
            if lo[i + k] <= c0 - ts[i]:  sh =  1; sk = k; break
        bw[i] = (bh == 1) if bh != 0 else ((cl[i + 48] - c0 - 0.35) > 0.0)
        sw[i] = (sh == 1) if sh != 0 else ((c0 - cl[i + 48] - 0.35) > 0.0)
        if bh == 1 and sh != 1: y3[i] = 1
        elif sh == 1 and bh != 1: y3[i] = 2
        elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2
    y3m[rr] = y3; bwm[rr] = bw; swm[rr] = sw; bm[rr] = (tb, zsb, ts, zss)

P_LGBM_M = dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025,
                max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1,
                colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1)
P_LGBM_B = dict(objective="binary", n_estimators=200, learning_rate=0.025,
                max_depth=4, num_leaves=14, min_child_samples=60, subsample=0.8, subsample_freq=1,
                colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1)
P_XGB_M  = dict(objective="multi:softprob", num_class=3, n_estimators=180, learning_rate=0.03,
                max_depth=4, min_child_weight=50, subsample=0.8, colsample_bytree=0.6,
                reg_alpha=2.0, reg_lambda=6.0, tree_method="hist", n_jobs=-1, verbosity=0, random_state=42)
P_XGB_B  = dict(objective="binary:logistic", n_estimators=160, learning_rate=0.03,
                max_depth=4, min_child_weight=45, subsample=0.8, colsample_bytree=0.6,
                reg_alpha=2.0, reg_lambda=6.0, tree_method="hist", n_jobs=-1, verbosity=0, random_state=42)

def train_mlp(Xtr, ytr, seed=42):
    torch.manual_seed(seed)
    sc = StandardScaler(); Xs = sc.fit_transform(Xtr)
    net = eng.TorchMLP(Xs.shape[1], 3)
    opt = torch.optim.AdamW(net.parameters(), lr=1.5e-3, weight_decay=2e-2)
    loss_fn = nn.CrossEntropyLoss()
    xt = torch.tensor(Xs, dtype=torch.float32); yt = torch.tensor(ytr, dtype=torch.long)
    bs = min(512, max(64, len(Xs) // 16))
    net.train()
    for _ in range(10):
        perm = torch.randperm(len(Xs))
        for p0 in range(0, len(Xs), bs):
            ib = perm[p0:p0 + bs]
            if len(ib) < 8: continue
            opt.zero_grad(); loss_fn(net(xt[ib]), yt[ib]).backward(); opt.step()
    net.eval()
    return net, sc

def pred_mlp(net, sc, X):
    with torch.no_grad():
        return torch.softmax(net(torch.tensor(sc.transform(X), dtype=torch.float32)), dim=1).numpy()

def fit_dual(Xmat, tr_i, te_i, is_pro=False, purge=96, y3_o=None, bw_o=None, sw_o=None):
    y3s = y3_o if y3_o is not None else y3m
    bws = bw_o if bw_o is not None else bwm
    sws = sw_o if sw_o is not None else swm
    Xtr = Xmat[tr_i]; Xte = Xmat[te_i]; y15 = y3s[1.5][tr_i]
    ntr = len(tr_i); fs = ntr // 4; oof = np.zeros((ntr, 3))
    for k in range(4):
        s, e = k * fs, (k + 1) * fs if k < 3 else ntr
        ti = [j for j in range(ntr) if j < max(0, s - purge) or j >= min(ntr, e + purge)]
        p1 = LGBMClassifier(**P_LGBM_M, random_state=42).fit(Xtr[ti], y15[ti]).predict_proba(Xtr[s:e])
        if is_pro:
            p2 = XGBClassifier(**P_XGB_M).fit(Xtr[ti], y15[ti]).predict_proba(Xtr[s:e])
            mn, ms = train_mlp(Xtr[ti], y15[ti])
            oof[s:e] = 0.50 * p1 + 0.35 * p2 + 0.15 * pred_mlp(mn, ms, Xtr[s:e])
        else:
            oof[s:e] = p1
    m1 = LGBMClassifier(**P_LGBM_M, random_state=42).fit(Xtr, y15)
    pt1 = m1.predict_proba(Xte)
    if is_pro:
        m2 = XGBClassifier(**P_XGB_M).fit(Xtr, y15); mn, ms = train_mlp(Xtr, y15)
        pte = 0.50 * pt1 + 0.35 * m2.predict_proba(Xte) + 0.15 * pred_mlp(mn, ms, Xte)
    else:
        pte = pt1
    dtr = np.where(oof[:, 1] - oof[:, 2] >= 0.08, 1, np.where(oof[:, 2] - oof[:, 1] >= 0.08, -1, 0))
    dte = np.where(pte[:, 1] - pte[:, 2] >= 0.08, 1, np.where(pte[:, 2] - pte[:, 1] >= 0.08, -1, 0))
    Xmtr = np.column_stack([Xtr, oof, (dtr == 1).astype(float)])
    Xmte = np.column_stack([Xte, pte, (dte == 1).astype(float)])
    act = np.where(dtr != 0)[0]
    evm = np.zeros((len(te_i), 3)); tps, sls = {}, {}
    for ri, rr in enumerate(rr_list):
        ym = np.where(dtr == 1, bws[rr][tr_i].astype(int), np.where(dtr == -1, sws[rr][tr_i].astype(int), 0))
        bl = LGBMClassifier(**P_LGBM_B, random_state=42).fit(Xmtr[act], ym[act])
        if is_pro:
            bx = XGBClassifier(**P_XGB_B).fit(Xmtr[act], ym[act])
            pm = 0.55 * bl.predict_proba(Xmte)[:, 1] + 0.45 * bx.predict_proba(Xmte)[:, 1]
        else:
            pm = bl.predict_proba(Xmte)[:, 1]
        tb_e, sb_e, ts_e, ss_e = [arr[te_i] for arr in bm[rr]]
        tpa = np.where(dte == 1, tb_e, ts_e); sla = np.where(dte == 1, sb_e, ss_e)
        tps[ri] = tpa; sls[ri] = sla
        evm[:, ri] = pm * tpa - (1.0 - pm) * sla - 0.35
    bri = np.argmax(evm, axis=1)
    return dte, np.max(evm, axis=1), np.choose(bri, [tps[r] for r in range(3)]), np.choose(bri, [sls[r] for r in range(3)])

X25 = b[fcols25].values.astype(float)
gk_all = b["GK_Vol_Ratio"].values
gk_oos = gk_all[te_oos]

def run_5_tests_multi(tag_family, is_pro, eval_configs):
    """eval_configs: list of (label, ev_thr, h_mode) evaluated on identical fitted models."""
    print(f"\n>>> AUDIT 5 TES KESTABILAN: {tag_family}")
    d_o, ev_o, tp_o, sl_o = fit_dual(X25, tr_oos, te_oos, is_pro=is_pro)

    # Precompute WFA splits once
    wfa_cache = []
    for ts_, te_, ve_ in wf_splits:
        tr_w = np.arange(ts_, te_ - 96); va_w = np.arange(te_, ve_)
        dw, evw, tpw, slw = fit_dual(X25, tr_w, va_w, is_pro=is_pro)
        wfa_cache.append((va_w, dw, evw, tpw, slw))

    # Precompute CPCV 15 paths once
    n_blk = 6; b_sz = n_total // n_blk
    blks = [np.arange(k * b_sz, (k + 1) * b_sz if k < 5 else n_total) for k in range(n_blk)]
    cp_cache = []
    for t1, t2 in combinations(range(6), 2):
        va_c = np.concatenate([blks[t1], blks[t2]])
        vmask = np.zeros(n_total, dtype=bool); vmask[va_c] = True
        exm = vmask.copy()
        for t in (t1, t2):
            s0 = max(0, blks[t][0] - 96); s1 = min(n_total, blks[t][-1] + 96)
            exm[s0:s1] = True
        tr_c = np.where(~exm)[0]
        dc, evc, tpc, slc = fit_dual(X25, tr_c, va_c, is_pro=is_pro)
        cp_cache.append((va_c, dc, evc, tpc, slc))

    # Precompute 10-Dummy once
    rng = np.random.default_rng(777)
    dum_cache = []
    for _ in range(10):
        sh = int(rng.integers(500, len(tr_oos) - 500))
        y3d = {1.5: np.zeros(n_total, dtype=int)}; y3d[1.5][tr_oos] = np.roll(y3m[1.5][tr_oos], sh)
        bwd = {rr: np.zeros(n_total, dtype=bool) for rr in rr_list}
        swd = {rr: np.zeros(n_total, dtype=bool) for rr in rr_list}
        for rr in rr_list:
            bwd[rr][tr_oos] = np.roll(bwm[rr][tr_oos], sh)
            swd[rr][tr_oos] = np.roll(swm[rr][tr_oos], sh)
        dd, ed, td, sd = fit_dual(X25, tr_oos, te_oos, is_pro=is_pro, y3_o=y3d, bw_o=bwd, sw_o=swd)
        dum_cache.append((dd, ed, td, sd))

    results = {}
    for label, ev_thr, h_mode in eval_configs:
        print(f"\n  --- Config: {label} (ev>={ev_thr:.2f}, h={h_mode}) ---")
        sg_o = np.where((d_o != 0) & (ev_o >= ev_thr) & (gk_oos >= 0.75), d_o, 0)
        raw_o, bars_o = run_trades_raw(df_oos, sg_o, tp_o, sl_o, h=h_mode)
        base = summarize_raw(raw_o, 0.35)
        print(f"    [OOS Base $0.35] {base}")

        mc = monte_carlo_test(raw_o, friction=0.35, n_iter=10000)
        print(f"    [Tes 1 - Monte Carlo 10k] {mc}")

        shocks = {f"${sp:.3f}": summarize_raw(raw_o, sp) for sp in [0.112, 0.35, 0.70, 1.05, 2.00]}
        print(f"    [Tes 2 - Spread Shock] " + " | ".join(f"{k}:{v['pnl']:+.2f}(PF {v['pf']})" for k, v in shocks.items()))

        wfa_list = []
        for va_w, dw, evw, tpw, slw in wfa_cache:
            sgw = np.where((dw != 0) & (evw >= ev_thr) & (gk_all[va_w] >= 0.75), dw, 0)
            rw, _ = run_trades_raw(b.iloc[va_w], sgw, tpw, slw, h=h_mode)
            wfa_list.append(summarize_raw(rw, 0.35)["pnl"])
        print(f"    [Tes 3 - WFA 4-Fold] {sum(1 for x in wfa_list if x > 0)}/4+ | {[round(x,1) for x in wfa_list]} | Sum=${sum(wfa_list):+.2f}")

        cp_pnls = []
        for va_c, dc, evc, tpc, slc in cp_cache:
            sgc = np.where((dc != 0) & (evc >= ev_thr) & (gk_all[va_c] >= 0.75), dc, 0)
            rc, _ = run_trades_raw(b.iloc[va_c], sgc, tpc, slc, h=h_mode)
            cp_pnls.append(summarize_raw(rc, 0.35)["pnl"])
        cpa = np.array(cp_pnls)
        pbo = round(100.0 * float((cpa <= 0).mean()), 1)
        print(f"    [Tes 4 - CPCV 15-Path] {int((cpa>0).sum())}/15+ | PBO={pbo}% | Mean=${cpa.mean():+.1f} | Min=${cpa.min():+.1f}")

        reg = regime_shift_test(df_oos, raw_o, bars_o, friction=0.35)
        print(f"    [Tes 5A - Regime Shift OOS] " + " | ".join(f"{k}:{v['trades']}tr WR {v['wr']}% ${v['pnl']:+.2f}(PF {v['pf']})" for k, v in reg.items()))

        dp = []
        for dd, ed, td, sd in dum_cache:
            sgd = np.where((dd != 0) & (ed >= ev_thr) & (gk_oos >= 0.75), dd, 0)
            rd, _ = run_trades_raw(df_oos, sgd, td, sd, h=h_mode)
            dp.append(summarize_raw(rd, 0.35)["pnl"])
        da = np.array(dp)
        print(f"    [Tes 5B - 10-Dummy] Beat={int((base['pnl'] > da).sum())}/10 (Dummy Mean=${da.mean():+.2f}, Min=${da.min():+.2f}, Max=${da.max():+.2f})")

        results[label] = dict(
            base=base, mc=mc, shocks=shocks,
            wfa=dict(pos=sum(1 for x in wfa_list if x > 0), list=[round(x, 2) for x in wfa_list], sum=round(sum(wfa_list), 2)),
            cpcv=dict(pos=int((cpa > 0).sum()), pbo=pbo, mean=round(float(cpa.mean()), 2), min=round(float(cpa.min()), 2)),
            regime=reg,
            dummy=dict(beat=int((base["pnl"] > da).sum()), mean=round(float(da.mean()), 2), min=round(float(da.min()), 2), max=round(float(da.max()), 2))
        )
    return results

# Jalankan 5 Tes Kestabilan juga untuk REF-19 Causal & REF-23 Causal & REF-24 Causal pada OOS (untuk komparasi tabel 5 tes!)
print("\n[Pembanding 5 Tes pada REF-19 / REF-23 / REF-24 Clean Causal (Tes 1, 2, 5A)]:")
for lname in ["REF-19 Causal (65F, H24)", "REF-23 Causal (79F Quant, H24)", "REF-24 Causal (83F FVG+Mom, H8)"]:
    lr = legacy_results[lname]
    mc_l = monte_carlo_test(lr["raw_h"], 0.35, 10000)
    sh_l = {f"${sp:.3f}": summarize_raw(lr["raw_h"], sp)["pnl"] for sp in [0.112, 0.35, 0.70, 2.00]}
    rg_l = regime_shift_test(df_oos, lr["raw_h"], lr["bars_h"], 0.35)
    print(f"  {lname:<32} | MC Med=${mc_l['med_pnl']:+.2f} VaR95DD=${mc_l['var95_dd']:.1f} P(>0)={mc_l['prob_pos']}% RoR={mc_l['ror_250']}% | Shock={sh_l} | Reg={ {k: v['pnl'] for k, v in rg_l.items()} }")

res_25 = run_5_tests_multi("REF-25 (SKRIPSI-V25 Pure LightGBM)", is_pro=False, eval_configs=[
    ("ref25_ev040", 0.40, 48),
    ("ref25_ev040_ntc", 0.40, None),
    ("ref25_ev080", 0.80, 48),
])
res_26 = run_5_tests_multi("REF-26 (PRO-V26 LGBM+XGB+MLP Ensemble)", is_pro=True, eval_configs=[
    ("ref26_h48", 0.80, 48),
    ("ref26_ntc", 0.80, None),
])

out_json = {
    "legacy_causal": {k: {"oos_h": v["oos_h"], "oos_ntc": v["oos_ntc"], "oos_50": v["oos_50"], "wfa": v["wfa"], "wfa_pos": v["wfa_pos"], "wfa_sum": v["wfa_sum"], "wfa50": v["wfa50"], "wfa_pos50": v["wfa_pos50"], "wfa_sum50": v["wfa_sum50"]} for k, v in legacy_results.items()},
    **res_25,
    **res_26,
}
with open(os.path.join(BASE, "scratch", "audit_5tests_ref19_to_26.json"), "w", encoding="utf-8") as f:
    json.dump(out_json, f, indent=2)
print(f"\nSelesai total dalam {time.time()-t0:.1f}s -> scratch/audit_5tests_ref19_to_26.json")

