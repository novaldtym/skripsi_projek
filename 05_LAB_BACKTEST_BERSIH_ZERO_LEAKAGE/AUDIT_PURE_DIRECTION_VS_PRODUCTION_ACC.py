# -*- coding: utf-8 -*-
"""
Zero-Leakage Diagnostic:
1) Pure Directional Accuracy OUTSIDE TP/SL (close[i+h] vs close[i] for h=4,8,12,16,24,48 bars, plus 1:1 symmetric ATR accuracy)
   evaluated on:
   - Scenario A: B1_RR1.50 [eb05_DynRR_CD6] (Profit Max)
   - Scenario B: Tol12_24_RR1.35 [eb06_DynRR_CD6] & [eb07_CD6] (WR & Low-DD)
   - High-Confidence / Strict Gate sweep (eb=0.10, 0.12, 0.15) to test if >= 55% is reachable!
2) Dedicated Pure-Direction LightGBM (trained purely on close[i+48] > close[i] outside TP/SL, zero leakage)
   to see true ceiling of pure directional predictability on M15 XAUUSD (20K OOS & Paper 5K).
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
}
extra_feats["PRO_Spring_Bull_3b"]   = pd.Series(extra_feats["PRO_Spring_Bull_1b"], index=b.index).rolling(3, min_periods=1).max()
extra_feats["PRO_Upthrust_Bear_3b"] = pd.Series(extra_feats["PRO_Upthrust_Bear_1b"], index=b.index).rolling(3, min_periods=1).max()
for k, v in extra_feats.items():
    b[k] = np.nan_to_num(np.asarray(v, dtype=float), nan=0.0, posinf=0.0, neginf=0.0)
fcols113 = list(fcols97) + list(extra_feats.keys())

cl = b["close"].values.astype(float); hi = b["high"].values.astype(float); lo = b["low"].values.astype(float)
X113 = b[fcols113].values.astype(float)
vr_arr = b["VarRatio_4_16"].values.astype(float); mtf_arr = b["MTF_Trend_Align"].values.astype(float)
gk_arr = b["GK_Vol_Ratio"].values.astype(float)
H_MAX = 48; n_total = len(b)

def make_bin(sl_fn, tp_fn):
    yb = np.zeros(n_total, dtype=int); ys = np.zeros(n_total, dtype=int)
    for i in range(n_total - H_MAX):
        c0 = cl[i]; sb, ss = sl_fn(i); tb, ts = tp_fn(i)
        for k in range(1, H_MAX + 1):
            if lo[i+k] <= c0 - sb: break
            if hi[i+k] >= c0 + tb: yb[i] = 1; break
        for k in range(1, H_MAX + 1):
            if hi[i+k] >= c0 + ss: break
            if lo[i+k] <= c0 - ts: ys[i] = 1; break
    return yb, ys

P_LGB = dict(objective="binary", n_estimators=240, learning_rate=0.025, max_depth=4, num_leaves=16,
             min_child_samples=70, subsample=0.8, subsample_freq=1, colsample_bytree=0.55,
             reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)

aug30_i = b.index.get_indexer([pd.Timestamp("2026-08-30 22:30:00")], method="bfill")[0]
sep06_i = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
folds = [("F1", sep06_i-15000, sep06_i-10000), ("F2", sep06_i-10000, sep06_i-5000), ("F3", sep06_i-5000, sep06_i), ("F4", sep06_i, sep06_i+5000)]

sl_A = lambda i: (max(1.2*zb_orig[i], 10.0), max(1.2*zs_orig[i], 10.0))
tp_A = lambda i: (max(max(1.2*zb_orig[i], 10.0)*1.5, atr_u[i]), max(max(1.2*zs_orig[i], 10.0)*1.5, atr_u[i]))

sl_T = lambda i: (float(np.clip(1.5*atr_u[i], 12.0, 24.0)), float(np.clip(1.5*atr_u[i], 12.0, 24.0)))
tp_T = lambda i: (float(np.clip(1.5*atr_u[i], 12.0, 24.0)*1.35), float(np.clip(1.5*atr_u[i], 12.0, 24.0)*1.35))

sl_11 = lambda i: (float(np.clip(1.5*atr_u[i], 12.0, 24.0)), float(np.clip(1.5*atr_u[i], 12.0, 24.0)))
tp_11 = lambda i: (float(np.clip(1.5*atr_u[i], 12.0, 24.0)), float(np.clip(1.5*atr_u[i], 12.0, 24.0)))

def measure_direction(label, cache_dict, sl_fn, tp_fn, tb, ts, em, cds=2, dyn_rr=False):
    # Collect both sequential trade indices (production scenario) AND all signal bars
    seq_dirs = []; seq_g = []
    all_dirs = []; all_g = []
    seq_tp_res = []
    for fn, _, _ in folds:
        idx_range, pb_arr, ps_arr = cache_dict[fn]
        i = 0; n = len(idx_range); st_d = 0; st_c = 0; last_l = -999
        # All bars
        for k in range(n - 1):
            diff = pb_arr[k] - ps_arr[k]
            if diff >= em and pb_arr[k] >= tb: s = 1
            elif -diff >= em and ps_arr[k] >= ts: s = -1
            else: continue
            all_dirs.append(s); all_g.append(idx_range[k])
        # Sequential production simulation
        while i < n - 1:
            g_i = idx_range[i]; diff = pb_arr[i] - ps_arr[i]
            if diff >= em and pb_arr[i] >= tb: s = 1
            elif -diff >= em and ps_arr[i] >= ts: s = -1
            else: i += 1; continue
            if cds > 0 and s == st_d and st_c >= cds and (i - last_l) < 6: i += 1; continue
            seq_dirs.append(s); seq_g.append(g_i)
            sb, ss = sl_fn(g_i); tbv, tsv = tp_fn(g_i)
            sd = sb if s==1 else ss; td = tbv if s==1 else tsv
            if dyn_rr:
                aligned = (s==1 and mtf_arr[g_i]>0) or (s==-1 and mtf_arr[g_i]<0)
                if vr_arr[g_i] >= 1.05 and aligned and abs(diff) >= 0.08: td = max(td, sd * 1.65)
                elif gk_arr[g_i] < 0.70 and not aligned: td = min(td, sd * 1.25)
            en = cl[g_i]; ex = min(g_i + H_MAX, len(cl)-1); rp = (cl[ex]-en) if s==1 else (en-cl[ex]); reason="TIME"
            for j in range(g_i+1, min(g_i+H_MAX+1, len(cl))):
                fav = (hi[j]-en) if s==1 else (en-lo[j]); adv = (lo[j]-en) if s==1 else (en-hi[j])
                if adv <= -sd: rp=-sd; ex=j; reason="SL"; break
                if fav >= td:  rp=td;  ex=j; reason="TP"; break
            seq_tp_res.append(1 if reason=="TP" else 0)
            net = rp - 0.35
            if net <= 0: st_c=(st_c+1) if st_d==s else 1; st_d=s; last_l=ex-idx_range[0]
            else: st_d=0; st_c=0
            i = (ex - idx_range[0]) + 1

    def calc_stats(g_list, d_list):
        g_arr = np.array(g_list); d_arr = np.array(d_list)
        out = {}
        for h in [4, 8, 12, 16, 24, 48]:
            valid = (g_arr + h) < len(cl)
            gg = g_arr[valid]; dd = d_arr[valid]
            move = np.where(dd == 1, cl[gg + h] - cl[gg], cl[gg] - cl[gg + h])
            raw_acc = 100.0 * np.mean(move > 0.0)
            net_acc = 100.0 * np.mean((move - 0.35) > 0.0)
            out[h] = (raw_acc, net_acc, float(np.mean(move)))
        # Symmetric 1:1 barrier (+1*ATR vs -1*ATR within 48 bars) AND MFE > |MAE|
        sym_w = 0; sym_n = 0; mfe_gt_mae = 0
        for g_i, s in zip(g_arr, d_arr):
            end48 = min(g_i + 48, len(cl)-1)
            if end48 <= g_i: continue
            favs = (hi[g_i+1:end48+1] - cl[g_i]) if s==1 else (cl[g_i] - lo[g_i+1:end48+1])
            advs = (cl[g_i] - lo[g_i+1:end48+1]) if s==1 else (hi[g_i+1:end48+1] - cl[g_i])
            if np.max(favs) > np.max(advs): mfe_gt_mae += 1
            b11 = max(float(atr_u[g_i])*1.5, 10.0)
            hit11 = None
            for j in range(g_i+1, end48+1):
                fv = (hi[j]-cl[g_i]) if s==1 else (cl[g_i]-lo[j])
                av = (lo[j]-cl[g_i]) if s==1 else (cl[g_i]-hi[j])
                if av <= -b11: hit11 = 0; break
                if fv >= b11:  hit11 = 1; break
            if hit11 is not None:
                sym_n += 1; sym_w += hit11
        return len(g_arr), out, 100.0*mfe_gt_mae/max(len(g_arr),1), (100.0*sym_w/max(sym_n,1), sym_n)

    n_seq, st_seq, mfe_seq, (sym_seq, sym_sn) = calc_stats(seq_g, seq_dirs)
    n_all, st_all, mfe_all, (sym_all, sym_an) = calc_stats(all_g, all_dirs)
    tp_acc = 100.0 * np.mean(seq_tp_res) if len(seq_tp_res) else 0.0
    print(f"\n=== {label} (Strict TP-First={tp_acc:.2f}% on {n_seq} trades) ===", flush=True)
    print(f"  [Seq Trades N={n_seq}] MFE>|MAE|={mfe_seq:.2f}% | Sym 1:1 Hit={sym_seq:.2f}% (decided {sym_sn}/{n_seq})", flush=True)
    print("    Horizon  | Raw Dir >0 | Net (>$0.35) | Avg Move($)", flush=True)
    for h in [4, 8, 12, 16, 24, 48]:
        r, nt, mv = st_seq[h]
        print(f"    {h:2d} bar ({h*15/60:4.1f}j)|   {r:6.2f}%  |   {nt:6.2f}%    | {mv:+.2f}", flush=True)
    print(f"  [All Signal Bars N={n_all}] RawDir48={st_all[48][0]:.2f}% | Net48={st_all[48][1]:.2f}% | MFE>|MAE|={mfe_all:.2f}% | Sym1:1={sym_all:.2f}%", flush=True)

# 1) Cache B1_RR1.50 and Tol12_24_RR1.35
yb_A, ys_A = make_bin(sl_A, tp_A)
cache_A = {}
for fn, fs, fe in folds:
    tr_f = np.arange(0, fs-96); te_f = np.arange(fs, fe)
    cb = LGBMClassifier(**P_LGB).fit(X113[tr_f], yb_A[tr_f])
    cs = LGBMClassifier(**P_LGB).fit(X113[tr_f], ys_A[tr_f])
    cache_A[fn] = (te_f, cb.predict_proba(X113[te_f])[:,1], cs.predict_proba(X113[te_f])[:,1])

yb_T, ys_T = make_bin(sl_T, tp_T)
cache_T = {}
for fn, fs, fe in folds:
    tr_f = np.arange(0, fs-96); te_f = np.arange(fs, fe)
    cb = LGBMClassifier(**P_LGB).fit(X113[tr_f], yb_T[tr_f])
    cs = LGBMClassifier(**P_LGB).fit(X113[tr_f], ys_T[tr_f])
    cache_T[fn] = (te_f, cb.predict_proba(X113[te_f])[:,1], cs.predict_proba(X113[te_f])[:,1])

measure_direction("1. B1_RR1.50 [eb05_DynRR_CD6]", cache_A, sl_A, tp_A, tb=0.36, ts=0.35, em=0.05, dyn_rr=True)
measure_direction("2. Tol12_24_RR1.35 [eb06_DynRR_CD6]", cache_T, sl_T, tp_T, tb=0.37, ts=0.36, em=0.06, dyn_rr=True)
measure_direction("3. Tol12_24_RR1.35 [eb07_CD6]", cache_T, sl_T, tp_T, tb=0.39, ts=0.37, em=0.07, dyn_rr=False)
measure_direction("4. High-Confidence Test [eb12, pb>=0.44]", cache_T, sl_T, tp_T, tb=0.44, ts=0.42, em=0.12, dyn_rr=False)

# 2) Pure Direction LightGBM (trained purely on close[i+h] > close[i], NO TP/SL!)
print("\n=== [BONUS] MODEL KHUSUS ARAH MURNI (Dilatih TANPA TP/SL: close[i+h] > close[i]) ===", flush=True)
for h_dir in [16, 48]:
    yd = np.zeros(n_total, dtype=int)
    yd[:n_total-h_dir] = (cl[h_dir:] > cl[:-h_dir]).astype(int)
    all_p = []; all_y = []
    for fn, fs, fe in folds:
        tr_f = np.arange(0, fs - max(96, h_dir)); te_f = np.arange(fs, fe - h_dir)
        m_dir = LGBMClassifier(**P_LGB).fit(X113[tr_f], yd[tr_f])
        all_p.append(m_dir.predict_proba(X113[te_f])[:, 1])
        all_y.append(yd[te_f])
    p_cat = np.concatenate(all_p); y_cat = np.concatenate(all_y)
    acc50 = 100.0 * np.mean(((p_cat >= 0.5).astype(int) == y_cat))
    conf55 = (p_cat >= 0.55) | (p_cat <= 0.45)
    conf60 = (p_cat >= 0.60) | (p_cat <= 0.40)
    acc55 = 100.0 * np.mean(((p_cat[conf55] >= 0.5).astype(int) == y_cat[conf55])) if conf55.sum() else 0
    acc60 = 100.0 * np.mean(((p_cat[conf60] >= 0.5).astype(int) == y_cat[conf60])) if conf60.sum() else 0
    print(f"  Pure-Dir H={h_dir:2d} bar ({h_dir*15/60:.0f}j): All={acc50:.2f}% (N={len(y_cat)}) | Conf>=55%={acc55:.2f}% (N={int(conf55.sum())}) | Conf>=60%={acc60:.2f}% (N={int(conf60.sum())})", flush=True)
