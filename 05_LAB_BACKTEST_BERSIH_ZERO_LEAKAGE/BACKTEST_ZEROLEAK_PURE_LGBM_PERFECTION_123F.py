# -*- coding: utf-8 -*-
"""
Zero-Leakage Perfection Study (100% Pure LightGBM Binary BUY/SELL, Strict 0.01 lot):
Part 1: Exact Criteria Clarification & Excursion Telemetry:
  - Strict TP-First Criterion: How deep are SL sweeps when SL hits?
  - Fixed 48-Bar Time-Only Criterion (NO SL): How wild is price excursion (MAE_48 / MFE_48 / Close48)?
Part 2: Perfection on 123 Causal Features (113F + 10 Exhaustion/Volatility-Z/H1-Rejection features)
  + Clean-Path Sample Weighting + Dynamic Regime-Adjusted RR (1.30 chop / 1.65 trend)
  + Fine Threshold & Tolerance Grid around SL=$11-$24 aiming WR >= 50% & >+$600/5K across ALL 4 Folds + Paper + Unseen!
"""
import os, sys, warnings, importlib.util
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier

BASE_DIR  = r"d:\SKRIPSI INFORMATIKA"
AUDIT_DIR = os.path.join(BASE_DIR, "02_AUDIT_EKSPERIMEN_REF27")

spec = importlib.util.spec_from_file_location("eng_audit", os.path.join(AUDIT_DIR, "ref25_ref26_engine.py"))
eng_audit = importlib.util.module_from_spec(spec)
sys.path.insert(0, AUDIT_DIR)
spec.loader.exec_module(eng_audit)
sys.path.pop(0)

assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
m_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
m_m15 = m_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 75000))
m_h1  = m_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1,  0, 35000))
m_h4  = m_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4,  0, 12000))
m_dm15 = m_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 75000))
m_dh1  = m_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_H1,  0, 35000))
m_dh4  = m_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_H4,  0, 12000))
mt5.shutdown()

df_m15 = m_m15[m_m15.index <= m_m15.index[-2]].copy()
df_m15 = df_m15[df_m15.index >= max(df_m15.index[0], m_dm15.index[0])]
dxy_al = pd.merge_asof(
    pd.DataFrame({"time": df_m15.index}).sort_values("time"),
    m_dm15.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

b_all, fcols97, zb_orig_all, zs_orig_all, atr_all = eng_audit.extract_ref27_ref28_features(
    df_m15, df_h1=m_h1, df_h4=m_h4, df_dxy=dxy_al, df_dxy_h1=m_dh1, df_dxy_h4=m_dh4
)
mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
b = b_all.iloc[mid24_i:].copy()
zb_orig = zb_orig_all[mid24_i:]; zs_orig = zs_orig_all[mid24_i:]; atr_u = atr_all[mid24_i:]

c_s = b["close"].astype(float); h_s = b["high"].astype(float); l_s = b["low"].astype(float); o_s = b["open"].astype(float)
atr_s = pd.Series(atr_u, index=b.index).clip(lower=1e-6); rng = (h_s - l_s).clip(lower=1e-6)
prev_lo8 = l_s.shift(1).rolling(8, min_periods=1).min(); prev_hi8 = h_s.shift(1).rolling(8, min_periods=1).max()
tr = pd.concat([h_s - l_s, (h_s - c_s.shift(1)).abs(), (l_s - c_s.shift(1)).abs()], axis=1).max(axis=1)
atr5 = tr.rolling(5, min_periods=1).mean(); atr50 = tr.rolling(50, min_periods=1).mean().clip(lower=1e-6)
hr = b.index.hour.astype(float) + b.index.minute.astype(float) / 60.0

# 16 existing PRO features + 10 NEW Exhaustion / Vol-Z / H1-Wick-Rejection causal features = 123F!
h1_c = m_h1.copy()
h1_rng = (h1_c["high"] - h1_c["low"]).clip(lower=1e-6)
h1_c["H1_Wick_Up_Prev"] = ((h1_c["high"] - np.maximum(h1_c["open"], h1_c["close"])) / h1_rng).shift(1).fillna(0.0)
h1_c["H1_Wick_Dn_Prev"] = ((np.minimum(h1_c["open"], h1_c["close"]) - h1_c["low"]) / h1_rng).shift(1).fillna(0.0)
h1_al = pd.merge_asof(
    pd.DataFrame({"time": b.index}).sort_values("time"),
    h1_c[["H1_Wick_Up_Prev", "H1_Wick_Dn_Prev"]].rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time")

atr_m96 = atr_s.rolling(96, min_periods=16).mean(); atr_s96 = atr_s.rolling(96, min_periods=16).std().clip(lower=1e-6)
body_s = (c_s - o_s).astype(float)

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
    "PRO_LDN_Session":       ((b.index.hour >= 6) & (b.index.hour <= 11)).astype(float),
    "PRO_NY_Session":        ((b.index.hour >= 12) & (b.index.hour <= 17)).astype(float),
    "PRO_Ret2_ATR":          ((c_s - c_s.shift(2)) / atr_s).fillna(0.0).clip(-5.0, 5.0),
    "PRO_Ret6_ATR":          ((c_s - c_s.shift(6)) / atr_s).fillna(0.0).clip(-6.0, 6.0),
    "PRO_Wick_Asym":         (((c_s - o_s).abs() / rng) * np.sign(c_s - o_s)).fillna(0.0),
    # 10 New causal features (113 -> 123F)
    "PRO2_ATR_Z96":          ((atr_s - atr_m96) / atr_s96).fillna(0.0).clip(-4.0, 4.0),
    "PRO2_BarRange_ATR":     (rng / atr_s).clip(0.0, 6.0),
    "PRO2_Exhaust_3b_ATR":   ((c_s - c_s.shift(3)) / atr_s).fillna(0.0).clip(-5.0, 5.0),
    "PRO2_Consec_Dir_3":     (np.sign(body_s) + np.sign(body_s.shift(1)) + np.sign(body_s.shift(2))).fillna(0.0),
    "PRO2_Efficiency_32":    ((c_s - c_s.shift(32)).abs() / rng.rolling(32, min_periods=1).sum().clip(lower=1e-6)).fillna(0.0),
    "PRO2_Dist_EMA50_Ratio": ((c_s - c_s.ewm(span=50, adjust=False).mean()) / atr_s).clip(-8.0, 8.0),
    "PRO2_H1_Wick_Up":       h1_al["H1_Wick_Up_Prev"].values,
    "PRO2_H1_Wick_Dn":       h1_al["H1_Wick_Dn_Prev"].values,
    "PRO2_Range_Mean4_ATR":  (rng.rolling(4, min_periods=1).mean() / atr_s).clip(0.0, 4.0),
}
extra_feats["PRO_Spring_Bull_3b"]   = pd.Series(extra_feats["PRO_Spring_Bull_1b"], index=b.index).rolling(3, min_periods=1).max()
extra_feats["PRO_Upthrust_Bear_3b"] = pd.Series(extra_feats["PRO_Upthrust_Bear_1b"], index=b.index).rolling(3, min_periods=1).max()

for k, v in extra_feats.items():
    b[k] = np.nan_to_num(np.asarray(v, dtype=float), nan=0.0, posinf=0.0, neginf=0.0)
fcols113 = list(fcols97) + [k for k in extra_feats if not k.startswith("PRO2_")]
fcols123 = list(fcols97) + list(extra_feats.keys())

cl = b["close"].values.astype(float); hi = b["high"].values.astype(float); lo = b["low"].values.astype(float)
X113 = b[fcols113].values.astype(float); X123 = b[fcols123].values.astype(float)
vr_arr = b["VarRatio_4_16"].values.astype(float); mtf_arr = b["MTF_Trend_Align"].values.astype(float)
gk_arr = b["GK_Vol_Ratio"].values.astype(float)
H_MAX = 48; n_total = len(b)

def make_bin_and_weights(sl_fn, tp_fn):
    yb = np.zeros(n_total, dtype=int); ys = np.zeros(n_total, dtype=int)
    wb = np.ones(n_total, dtype=float); ws = np.ones(n_total, dtype=float)
    for i in range(n_total - H_MAX):
        c0 = cl[i]; sb, ss = sl_fn(i); tb, ts = tp_fn(i)
        # Buy label + clean-path weight (faster/low-MAE wins get 1.35x!)
        min_adv_b = 0.0
        for k in range(1, H_MAX + 1):
            min_adv_b = min(min_adv_b, lo[i + k] - c0)
            if lo[i + k] <= c0 - sb: break
            if hi[i + k] >= c0 + tb:
                yb[i] = 1
                if (-min_adv_b) <= 0.4 * sb and k <= 16: wb[i] = 1.35
                break
        min_adv_s = 0.0
        for k in range(1, H_MAX + 1):
            min_adv_s = min(min_adv_s, c0 - hi[i + k])
            if hi[i + k] >= c0 + ss: break
            if lo[i + k] <= c0 - ts:
                ys[i] = 1
                if (-min_adv_s) <= 0.4 * ss and k <= 16: ws[i] = 1.35
                break
    return yb, ys, wb, ws

P_LGB_B = dict(objective="binary", n_estimators=240, learning_rate=0.025, max_depth=4, num_leaves=16,
               min_child_samples=70, subsample=0.8, subsample_freq=1, colsample_bytree=0.55,
               reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)

aug30_i  = b.index.get_indexer([pd.Timestamp("2026-08-30 22:30:00")], method="bfill")[0]
sep06_i  = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
unseen_i = b.index.get_indexer([pd.Timestamp("2026-11-20 11:15:00")], method="bfill")[0]
folds = [("F1", sep06_i-15000, sep06_i-10000), ("F2", sep06_i-10000, sep06_i-5000), ("F3", sep06_i-5000, sep06_i), ("F4", sep06_i, sep06_i+5000)]

sl_A = lambda i: (max(1.2*zb_orig[i], 10.0), max(1.2*zs_orig[i], 10.0))
tp_A = lambda i: (max(max(1.2*zb_orig[i], 10.0)*1.5, atr_u[i]), max(max(1.2*zs_orig[i], 10.0)*1.5, atr_u[i]))

sl_T = lambda i: (float(np.clip(1.5*atr_u[i], 12.0, 24.0)), float(np.clip(1.5*atr_u[i], 12.0, 24.0)))
tp_T = lambda i: (float(np.clip(1.5*atr_u[i], 12.0, 24.0)*1.35), float(np.clip(1.5*atr_u[i], 12.0, 24.0)*1.35))

sl_T2 = lambda i: (float(np.clip(1.4*atr_u[i], 11.0, 24.0)), float(np.clip(1.4*atr_u[i], 11.0, 24.0)))
tp_T2 = lambda i: (float(np.clip(1.4*atr_u[i], 11.0, 24.0)*1.45), float(np.clip(1.4*atr_u[i], 11.0, 24.0)*1.45))

# ==============================================================================
# PART 1: EXACT 48-BAR WILDNESS & SL-SWEEP EXCURSION TELEMETRY
# ==============================================================================
print("=== [PART 1] TELEMETRI KE-LIAR-AN ZONA WAKTU 48 BAR (12 JAM) & KEDALAMAN SWEEP SL ===", flush=True)
yb_A, ys_A, _, _ = make_bin_and_weights(sl_A, tp_A)
mae48_all = []; mfe48_all = []; close48_pnl = []; sl_sweep_depth = []
for fn, fs, fe in folds:
    tr_f = np.arange(0, fs-96); te_f = np.arange(fs, fe)
    cb = LGBMClassifier(**P_LGB_B).fit(X113[tr_f], yb_A[tr_f])
    cs = LGBMClassifier(**P_LGB_B).fit(X113[tr_f], ys_A[tr_f])
    pb_a = cb.predict_proba(X113[te_f])[:,1]; ps_a = cs.predict_proba(X113[te_f])[:,1]
    i = 0; n = len(te_f); st_d=0; st_c=0; last_l=-999
    while i < n - 1:
        g_i = te_f[i]; pb, ps = pb_a[i], ps_a[i]
        diff = pb - ps
        if diff >= 0.05 and pb >= 0.36: s = 1
        elif -diff >= 0.05 and ps >= 0.35: s = -1
        else: i += 1; continue
        if s == st_d and st_c >= 2 and (i - last_l) < 6: i += 1; continue
        sb, ss = sl_A(g_i); tbv, tsv = tp_A(g_i)
        sd = sb if s==1 else ss; td = tbv if s==1 else tsv
        en = cl[g_i]; end48 = min(g_i + H_MAX, len(cl) - 1)
        favs = (hi[g_i+1:end48+1] - en) if s==1 else (en - lo[g_i+1:end48+1])
        advs = (lo[g_i+1:end48+1] - en) if s==1 else (en - hi[g_i+1:end48+1])
        mae48_all.append(float(-np.min(advs)) if len(advs) else 0.0)
        mfe48_all.append(float(np.max(favs)) if len(favs) else 0.0)
        c48 = (cl[end48] - en) if s==1 else (en - cl[end48])
        close48_pnl.append(float(c48) - 0.35)

        ex = end48; rp = c48; reason = "TIME"
        for j in range(g_i+1, end48+1):
            fav = (hi[j]-en) if s==1 else (en-lo[j]); adv = (lo[j]-en) if s==1 else (en-hi[j])
            if adv <= -sd: rp=-sd; ex=j; reason="SL"; break
            if fav >= td:  rp= td; ex=j; reason="TP"; break
        if reason == "SL":
            sl_sweep_depth.append(float(-np.min(advs)) if len(advs) else sd)
        net = rp - 0.35
        if net <= 0: st_c=(st_c+1) if st_d==s else 1; st_d=s; last_l=ex-te_f[0]
        else: st_d=0; st_c=0
        i = (ex - te_f[0]) + 1

a_mae = np.array(mae48_all); a_mfe = np.array(mfe48_all); a_c48 = np.array(close48_pnl); a_swp = np.array(sl_sweep_depth)
print(f"  Total Trade PureLGB_113F_B1_CD6 (20K OOS): {len(a_mae)}")
print(f"  [ZONA WAKTU 48 BAR TANPA SL]:")
print(f"    - Keliaran Lawan Arah (MAE 48-Bar): Med=-${np.median(a_mae):.2f} | Mean=-${np.mean(a_mae):.2f} | P75=-${np.percentile(a_mae,75):.2f} | P90=-${np.percentile(a_mae,90):.2f} | Max=-${np.max(a_mae):.2f}")
print(f"    - Gerak Searah (MFE 48-Bar)       : Med=+${np.median(a_mfe):.2f} | Mean=+${np.mean(a_mfe):.2f} | P75=+${np.percentile(a_mfe,75):.2f} | P90=+${np.percentile(a_mfe,90):.2f} | Max=+${np.max(a_mfe):.2f}")
print(f"    - Jika DI-HOLD hingga Bar ke-48   : Close48 > 0 = {int((a_c48>0).sum())}/{len(a_c48)} ({100*(a_c48>0).mean():.2f}%), Total Close48 PnL = ${a_c48.sum():+.2f}")
print(f"  [JIKA PAKAI SL (TP-First)]: Pada {len(a_swp)} trade yg kena SL, seberapa dalam harga terus melawan dlm 48 bar?")
print(f"    - Kedalaman Sweep (48-Bar pd SL)  : Med=-${np.median(a_swp):.2f} | Mean=-${np.mean(a_swp):.2f} | P75=-${np.percentile(a_swp,75):.2f} | P90=-${np.percentile(a_swp,90):.2f} | Max=-${np.max(a_swp):.2f}")

# ==============================================================================
# PART 2: PERFECTION EXPERIMENTS ON PURE LIGHTGBM (113F vs 123F, Clean Weights, Dynamic Regime RR)
# ==============================================================================
print("\n=== [PART 2] PENYEMPURNAAN LAB PURE LIGHTGBM (4 FOLD 20K + FOLD4 + PAPER 5K + UNSEEN) ===", flush=True)
def sim_pro(idx_range, pb_arr, ps_arr, sl_fn, tp_fn, tb=0.36, ts=0.35, em=0.05, da=0.0, cds=2, dyn_rr=False, exhaust_cut=99.0):
    nets=[]; n_tp=0; n_sl=0; sls=[]; tps=[]
    i=0; n=len(idx_range); st_d=0; st_c=0; last_l=-999
    ex_arr = b["PRO2_Exhaust_3b_ATR"].values
    while i < n - 1:
        g_i = idx_range[i]; pb, ps = pb_arr[i], ps_arr[i]
        diff = pb - ps
        if diff >= em and pb >= tb: s = 1
        elif -diff >= em and ps >= ts: s = -1
        else: i += 1; continue
        if cds > 0 and s == st_d and st_c >= cds and (i - last_l) < 6: i += 1; continue
        # Exhaustion guard inside signal: avoid buying right after extreme +exhaust spike
        if exhaust_cut < 90.0:
            if (s == 1 and ex_arr[g_i] > exhaust_cut) or (s == -1 and ex_arr[g_i] < -exhaust_cut):
                i += 1; continue

        sb, ss = sl_fn(g_i); tbv, tsv = tp_fn(g_i)
        sd = sb if s==1 else ss; td = tbv if s==1 else tsv
        if dyn_rr:
            aligned = (s==1 and mtf_arr[g_i]>0) or (s==-1 and mtf_arr[g_i]<0)
            if vr_arr[g_i] >= 1.05 and aligned and abs(diff) >= 0.08:
                td = sd * 1.65
            elif gk_arr[g_i] < 0.70 and not aligned:
                td = sd * 1.25

        en_i = g_i; en = cl[g_i]
        if da > 0:
            atr_c = float(atr_u[g_i]); lp = en - da*atr_c if s==1 else en + da*atr_c; ok = False
            for k in range(1, min(3, len(cl)-g_i)):
                if (s==1 and lo[g_i+k]<=lp) or (s==-1 and hi[g_i+k]>=lp): en=lp; en_i=g_i+k; ok=True; break
            if not ok: i += 1; continue
        ex = min(en_i + H_MAX, len(cl) - 1); rp = (cl[ex]-en) if s==1 else (en-cl[ex]); reason="TIME"
        for j in range(en_i+1, min(en_i+H_MAX+1, len(cl))):
            fav = (hi[j]-en) if s==1 else (en-lo[j]); adv = (lo[j]-en) if s==1 else (en-hi[j])
            if adv <= -sd: rp=-sd; ex=j; reason="SL"; break
            if fav >= td:  rp=td;  ex=j; reason="TP"; break
        net = rp - 0.35; nets.append(net); sls.append(sd); tps.append(td)
        if reason=="TP": n_tp+=1
        elif reason=="SL": n_sl+=1
        if net <= 0: st_c=(st_c+1) if st_d==s else 1; st_d=s; last_l=ex-idx_range[0]
        else: st_d=0; st_c=0
        i = (ex - idx_range[0]) + 1
    arr = np.array(nets, dtype=float)
    if len(arr)==0: return dict(Tr=0,TP=0,Acc=0,PnL=0,DD=0,PF=0,ASL=0,ATP=0)
    gw = float(arr[arr>0].sum()); gl = float(-arr[arr<=0].sum())
    eq = np.cumsum(arr); pk = np.maximum.accumulate(np.insert(eq,0,0.0))[1:]
    return dict(Tr=len(arr), TP=n_tp, Acc=round(100*n_tp/len(arr),2), PnL=round(float(arr.sum()),2),
                PF=round(gw/max(gl,1e-9),2), DD=round(float(np.max(np.maximum(0.0, pk-eq))),2),
                ASL=round(float(np.mean(sls)),2), ATP=round(float(np.mean(tps)),2))

suites = [
    ("S1_113F_Tol12_24_RR1.35",        X113, sl_T,  tp_T,  False),
    ("S2_123F_Tol12_24_RR1.35_Wgt",    X123, sl_T,  tp_T,  True),
    ("S3_123F_Tol11_24_RR1.45_Wgt",    X123, sl_T2, tp_T2, True),
    ("S4_123F_B1_RR1.50_Wgt",          X123, sl_A,  tp_A,  True),
]

for sname, Xuse, sfn, tfn, use_w in suites:
    yb, ys, wb, ws = make_bin_and_weights(sfn, tfn)
    if not use_w: wb = None; ws = None
    print(f"\n--- {sname} ---", flush=True)
    cache = {}
    for fn, fs, fe in folds:
        tr_f = np.arange(0, fs-96); te_f = np.arange(fs, fe)
        cb = LGBMClassifier(**P_LGB_B).fit(Xuse[tr_f], yb[tr_f], sample_weight=(wb[tr_f] if wb is not None else None))
        cs = LGBMClassifier(**P_LGB_B).fit(Xuse[tr_f], ys[tr_f], sample_weight=(ws[tr_f] if ws is not None else None))
        cache[fn] = (te_f, cb.predict_proba(Xuse[te_f])[:,1], cs.predict_proba(Xuse[te_f])[:,1])
        if fn=="F4":
            wu = np.arange(unseen_i, len(b)-1)
            cache["Unseen"] = (wu, cb.predict_proba(Xuse[wu])[:,1], cs.predict_proba(Xuse[wu])[:,1])
    tr_p = np.arange(0, aug30_i-96); wp = np.arange(aug30_i, aug30_i+5000)
    cbp = LGBMClassifier(**P_LGB_B).fit(Xuse[tr_p], yb[tr_p], sample_weight=(wb[tr_p] if wb is not None else None))
    csp = LGBMClassifier(**P_LGB_B).fit(Xuse[tr_p], ys[tr_p], sample_weight=(ws[tr_p] if ws is not None else None))
    cache["Paper"] = (wp, cbp.predict_proba(Xuse[wp])[:,1], csp.predict_proba(Xuse[wp])[:,1])

    for glbl, tb, ts, em, da, cds, drr, exc in [
        ("eb05_CD6",              0.36, 0.35, 0.05, 0.00, 2, False, 99.0),
        ("eb07_CD6",              0.39, 0.37, 0.07, 0.00, 2, False, 99.0),
        ("eb06_DynRR_CD6",        0.37, 0.36, 0.06, 0.00, 2, True,  99.0),
        ("eb06_ExhCut2.2_CD6",    0.37, 0.36, 0.06, 0.00, 2, False, 2.2),
        ("eb06_Pull0.12_DynRR",   0.36, 0.35, 0.06, 0.12, 2, True,  99.0),
    ]:
        fs_s=[]; tp_t=0; tr_t=0; pnl_t=0.0; pf_c=0; wdd=0.0
        for fn,_,_ in folds:
            r = sim_pro(*cache[fn], sfn, tfn, tb=tb, ts=ts, em=em, da=da, cds=cds, dyn_rr=drr, exhaust_cut=exc)
            fs_s.append(f"{fn}:{r['TP']}/{r['Tr']}({r['Acc']}%)={r['PnL']:+.0f}")
            tp_t+=r["TP"]; tr_t+=r["Tr"]; pnl_t+=r["PnL"]
            if r["PnL"]>0: pf_c+=1
            wdd = max(wdd, r["DD"])
        rp = sim_pro(*cache["Paper"],  sfn, tfn, tb=tb, ts=ts, em=em, da=da, cds=cds, dyn_rr=drr, exhaust_cut=exc)
        ru = sim_pro(*cache["Unseen"], sfn, tfn, tb=tb, ts=ts, em=em, da=da, cds=cds, dyn_rr=drr, exhaust_cut=exc)
        print(f"  [{glbl:20s}] {' | '.join(fs_s)}", flush=True)
        print(f"     -> 20K_Acc={100*tp_t/max(tr_t,1):.2f}% PnL20K={pnl_t:+.2f} Pos={pf_c}/4 DD={wdd:.0f} || Pap5K={rp['TP']}/{rp['Tr']}({rp['Acc']}%)={rp['PnL']:+.2f} PF={rp['PF']} || Unseen={ru['TP']}/{ru['Tr']}={ru['PnL']:+.2f}", flush=True)
