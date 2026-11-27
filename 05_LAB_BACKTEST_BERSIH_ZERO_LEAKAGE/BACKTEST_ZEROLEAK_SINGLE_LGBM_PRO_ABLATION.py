# -*- coding: utf-8 -*-
"""
Zero-Leakage Ablation & Sweet-Spot Search (Strict 0.01 lot, Strict TP <= 48 bar = WIN, TimeExit & SL = LOSS):
1. Respects Occam's Razor (REF-27): Directly compares Single 3-Class LightGBM vs Dual-Model Ensemble!
2. Tests Adaptive Volatility SL Tolerance + Regime-Shaped TP derived from Table A-C findings:
   - Avoids SL < $10 (81-91% swept) and avoids fixed $30+ dead-zone TP in normal volatility
   - Tests Uncertainty Standby (Margin + P(Noise) + Chaos ATR) + ATR Pullback
   - Reports exact Strict_TP / Total (W/L counts & WR%) per Fold1..Fold4, Paper5K, and Unseen!
"""
import os, sys, warnings, importlib.util
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
from xgboost import XGBClassifier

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

# +16 causal PRO microstructure & anti-sweep features
c_s = b["close"].astype(float); h_s = b["high"].astype(float); l_s = b["low"].astype(float); o_s = b["open"].astype(float)
atr_s = pd.Series(atr_u, index=b.index).clip(lower=1e-6)
rng = (h_s - l_s).clip(lower=1e-6)
prev_lo8 = l_s.shift(1).rolling(8, min_periods=1).min()
prev_hi8 = h_s.shift(1).rolling(8, min_periods=1).max()
tr = pd.concat([h_s - l_s, (h_s - c_s.shift(1)).abs(), (l_s - c_s.shift(1)).abs()], axis=1).max(axis=1)
atr5  = tr.rolling(5, min_periods=1).mean()
atr50 = tr.rolling(50, min_periods=1).mean().clip(lower=1e-6)
hr = b.index.hour.astype(float) + b.index.minute.astype(float) / 60.0

pro_feats = {
    "PRO_Spring_Bull_1b":   ((l_s < prev_lo8) & (c_s > prev_lo8)).astype(float) * ((c_s - l_s) / rng),
    "PRO_Upthrust_Bear_1b": ((h_s > prev_hi8) & (c_s < prev_hi8)).astype(float) * ((h_s - c_s) / rng),
    "PRO_ATR5_50_Ratio":    (atr5 / atr50).clip(0.2, 4.0),
    "PRO_Efficiency_6":     ((c_s - c_s.shift(6)).abs() / rng.rolling(6, min_periods=1).sum().clip(lower=1e-6)).fillna(0.0),
    "PRO_Efficiency_16":    ((c_s - c_s.shift(16)).abs() / rng.rolling(16, min_periods=1).sum().clip(lower=1e-6)).fillna(0.0),
    "PRO_Dist_Hi20_ATR":    ((h_s.rolling(20, min_periods=1).max() - c_s) / atr_s).clip(0.0, 8.0),
    "PRO_Dist_Lo20_ATR":    ((c_s - l_s.rolling(20, min_periods=1).min()) / atr_s).clip(0.0, 8.0),
    "PRO_Hour_Sin":         np.sin(2.0 * np.pi * hr / 24.0),
    "PRO_Hour_Cos":         np.cos(2.0 * np.pi * hr / 24.0),
    "PRO_LDN_Session":      ((b.index.hour >= 6) & (b.index.hour <= 11)).astype(float),
    "PRO_NY_Session":       ((b.index.hour >= 12) & (b.index.hour <= 17)).astype(float),
    "PRO_Ret2_ATR":         ((c_s - c_s.shift(2)) / atr_s).fillna(0.0).clip(-5.0, 5.0),
    "PRO_Ret6_ATR":         ((c_s - c_s.shift(6)) / atr_s).fillna(0.0).clip(-6.0, 6.0),
    "PRO_Wick_Asym":        (((c_s - o_s).abs() / rng) * np.sign(c_s - o_s)).fillna(0.0),
}
pro_feats["PRO_Spring_Bull_3b"]   = pd.Series(pro_feats["PRO_Spring_Bull_1b"], index=b.index).rolling(3, min_periods=1).max()
pro_feats["PRO_Upthrust_Bear_3b"] = pd.Series(pro_feats["PRO_Upthrust_Bear_1b"], index=b.index).rolling(3, min_periods=1).max()
for k, v in pro_feats.items():
    b[k] = np.nan_to_num(np.asarray(v, dtype=float), nan=0.0, posinf=0.0, neginf=0.0)
fcols113 = list(fcols97) + list(pro_feats.keys())

cl = b["close"].values.astype(float); hi = b["high"].values.astype(float); lo = b["low"].values.astype(float)
X97  = b[fcols97].values.astype(float)
X113 = b[fcols113].values.astype(float)
vr_arr  = b["VarRatio_4_16"].values.astype(float)
gk_arr  = b["GK_Vol_Ratio"].values.astype(float)
mtf_arr = b["MTF_Trend_Align"].values.astype(float)
H_MAX = 48; n_total = len(b)

def make_y3(sl_fn, tp_fn):
    y = np.zeros(n_total, dtype=int)
    for i in range(n_total - H_MAX):
        c0 = cl[i]; sb, ss = sl_fn(i); tb, ts = tp_fn(i)
        bh = 0; bk = 9999; sh = 0; sk = 9999
        for k in range(1, H_MAX + 1):
            if lo[i + k] <= c0 - sb: bh = -1; bk = k; break
            if hi[i + k] >= c0 + tb: bh =  1; bk = k; break
        for k in range(1, H_MAX + 1):
            if hi[i + k] >= c0 + ss: sh = -1; sk = k; break
            if lo[i + k] <= c0 - ts: sh =  1; sk = k; break
        if bh == 1 and sh != 1: y[i] = 1
        elif sh == 1 and bh != 1: y[i] = 2
        elif bh == 1 and sh == 1: y[i] = 1 if bk <= sk else 2
    return y

P_LGBM = dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025,
              max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1,
              colsample_bytree=0.55, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)
P_XGB  = dict(objective="multi:softprob", num_class=3, n_estimators=180, learning_rate=0.03,
              max_depth=4, min_child_weight=50, subsample=0.8, colsample_bytree=0.55,
              reg_alpha=2.0, reg_lambda=6.0, tree_method="hist", n_jobs=-1, verbosity=0, random_state=42)

aug30_i  = b.index.get_indexer([pd.Timestamp("2026-08-30 22:30:00")], method="bfill")[0]
sep06_i  = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
unseen_i = b.index.get_indexer([pd.Timestamp("2026-11-20 11:15:00")], method="bfill")[0]
folds = [
    ("F1", sep06_i - 15000, sep06_i - 10000),
    ("F2", sep06_i - 10000, sep06_i - 5000),
    ("F3", sep06_i - 5000,  sep06_i),
    ("F4", sep06_i,         sep06_i + 5000),
]

# Dynamic Barriers to test cleanly on Single 3-Class LightGBM (and compare vs LGBM+XGB)
# Barrier 1: V29A exact barrier: SL = max(1.2*ZoneSL, 10), TP = max(1.5*SL, ATR)
sl_b1 = lambda i: (max(1.2*zb_orig[i], 10.0), max(1.2*zs_orig[i], 10.0))
tp_b1 = lambda i: (max(max(1.2*zb_orig[i], 10.0)*1.5, atr_u[i]), max(max(1.2*zs_orig[i], 10.0)*1.5, atr_u[i]))

# Barrier 2: Adaptive Sweet-Spot SL = clip(1.4*ATR, 11, 24) vs TP = clip(1.85*ATR, 15, 29) (RR ~1.25-1.35, High-WR + avoids $30+ deadzone!)
sl_b2 = lambda i: (float(np.clip(1.45*atr_u[i], 11.0, 24.0)), float(np.clip(1.45*atr_u[i], 11.0, 24.0)))
tp_b2 = lambda i: (float(np.clip(1.85*atr_u[i], 15.0, 29.0)), float(np.clip(1.85*atr_u[i], 15.0, 29.0)))

# Barrier 3: Adaptive Tolerant High-WR SL = clip(1.6*ATR, 12, 26) vs TP = clip(1.8*ATR, 14, 28) (RR ~1.12, pushes WR > 50%!)
sl_b3 = lambda i: (float(np.clip(1.60*atr_u[i], 12.0, 26.0)), float(np.clip(1.60*atr_u[i], 12.0, 26.0)))
tp_b3 = lambda i: (float(np.clip(1.80*atr_u[i], 14.0, 28.0)), float(np.clip(1.80*atr_u[i], 14.0, 28.0)))

def sim_mc(idx_range, probs, sl_fn, tp_fn, mg=0.06, pnoise_max=1.0, gk_min=0.0, disc_atr=0.0, cd_s=0, cd_b=6, regime_tp=False):
    nets = []; n_tp = 0; n_sl = 0; n_tm = 0; sls = []; tps = []
    i = 0; n = len(idx_range); st_d = 0; st_c = 0; last_l = -999
    while i < n - 1:
        g_i = idx_range[i]; pn, pb, ps = probs[i]
        m_val = abs(pb - ps)
        if m_val < mg or pn > pnoise_max or gk_arr[g_i] < gk_min:
            i += 1; continue
        s = 1 if pb > ps else -1
        if cd_s > 0 and s == st_d and st_c >= cd_s and (i - last_l) < cd_b:
            i += 1; continue
        sb, ss = sl_fn(g_i); tb, ts = tp_fn(g_i)
        sd = sb if s == 1 else ss; td = tb if s == 1 else ts
        atr_c = float(atr_u[g_i])
        if regime_tp:
            aligned = (s == 1 and mtf_arr[g_i] > 0) or (s == -1 and mtf_arr[g_i] < 0)
            if (vr_arr[g_i] >= 1.05 and aligned and gk_arr[g_i] >= 0.70) or m_val >= 0.13:
                td = max(td * 1.35, sd * 1.85)
        en_i = g_i; en = cl[g_i]
        if disc_atr > 0:
            lim_p = en - disc_atr*atr_c if s == 1 else en + disc_atr*atr_c
            ok = False
            for k in range(1, min(3, len(cl) - g_i)):
                if (s == 1 and lo[g_i+k] <= lim_p) or (s == -1 and hi[g_i+k] >= lim_p):
                    en = lim_p; en_i = g_i + k; ok = True; break
            if not ok: i += 1; continue
        ex = min(en_i + H_MAX, len(cl) - 1)
        rp = (cl[ex] - en) if s == 1 else (en - cl[ex]); reason = "TIME"
        for j in range(en_i + 1, min(en_i + H_MAX + 1, len(cl))):
            fav = (hi[j] - en) if s == 1 else (en - lo[j])
            adv = (lo[j] - en) if s == 1 else (en - hi[j])
            if adv <= -sd: rp = -sd; ex = j; reason = "SL"; break
            if fav >= td:  rp =  td; ex = j; reason = "TP"; break
        net = rp - 0.35; nets.append(net); sls.append(sd); tps.append(td)
        if reason == "TP": n_tp += 1
        elif reason == "SL": n_sl += 1
        else: n_tm += 1
        if net <= 0: st_c = (st_c + 1) if st_d == s else 1; st_d = s; last_l = ex - idx_range[0]
        else: st_d = 0; st_c = 0
        i = (ex - idx_range[0]) + 1
    arr = np.array(nets, dtype=float)
    tot = len(arr)
    if tot == 0: return dict(Tr=0, TP=0, Fail=0, Acc=0.0, PnL=0.0, DD=0.0, PF=0.0, ASL=0.0, ATP=0.0)
    gw = float(arr[arr>0].sum()); gl = float(-arr[arr<=0].sum())
    eq = np.cumsum(arr); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    return dict(Tr=tot, TP=n_tp, Fail=tot-n_tp, Acc=round(100*n_tp/tot, 2),
                PnL=round(float(arr.sum()), 2), PF=round(gw/max(gl,1e-9), 2),
                DD=round(float(np.max(np.maximum(0.0, pk - eq))), 2),
                ASL=round(float(np.mean(sls)), 2), ATP=round(float(np.mean(tps)), 2))

exps = [
    ("1_Abl_SingleLGBM_97F_B1_RR1.5",      X97,  sl_b1, tp_b1, False),
    ("2_Abl_SingleLGBM_113F_B1_RR1.5",     X113, sl_b1, tp_b1, False),
    ("3_Abl_EnsLGBM_XGB_113F_B1_RR1.5",    X113, sl_b1, tp_b1, True),
    ("4_SingleLGBM_113F_AdaptB2_RR1.28",   X113, sl_b2, tp_b2, False),
    ("5_SingleLGBM_113F_HighWR_B3_RR1.12", X113, sl_b3, tp_b3, False),
]

for ename, Xuse, sfn, tfn, use_ens in exps:
    y_m = make_y3(sfn, tfn)
    print(f"\n==================== {ename} ====================", flush=True)
    cache = {}
    for fn, fs, fe in folds:
        tr_f = np.arange(0, fs - 96); te_f = np.arange(fs, fe)
        cl_l = LGBMClassifier(**P_LGBM).fit(Xuse[tr_f], y_m[tr_f])
        pr = cl_l.predict_proba(Xuse[te_f])
        if use_ens:
            cl_x = XGBClassifier(**P_XGB).fit(Xuse[tr_f], y_m[tr_f])
            pr = 0.60 * pr + 0.40 * cl_x.predict_proba(Xuse[te_f])
        cache[fn] = (te_f, pr)
        if fn == "F4":
            wu = np.arange(unseen_i, len(b) - 1)
            pru = cl_l.predict_proba(Xuse[wu])
            if use_ens: pru = 0.60 * pru + 0.40 * cl_x.predict_proba(Xuse[wu])
            cache["Unseen"] = (wu, pru)
    tr_p = np.arange(0, aug30_i - 96); wp = np.arange(aug30_i, aug30_i + 5000)
    cl_lp = LGBMClassifier(**P_LGBM).fit(Xuse[tr_p], y_m[tr_p])
    prp = cl_lp.predict_proba(Xuse[wp])
    if use_ens:
        cl_xp = XGBClassifier(**P_XGB).fit(Xuse[tr_p], y_m[tr_p])
        prp = 0.60 * prp + 0.40 * cl_xp.predict_proba(Xuse[wp])
    cache["Paper"] = (wp, prp)

    for glbl, mg, pn, da, cds, rtp in [
        ("Instan_mg0.06",             0.06, 1.00, 0.00, 0, False),
        ("Instan_mg0.07_CD6",         0.07, 1.00, 0.00, 2, False),
        ("Standby_mg0.08_pN0.42_CD6", 0.08, 0.42, 0.00, 2, False),
        ("RegimeTP_mg0.07_CD6",       0.07, 1.00, 0.00, 2, True),
        ("Pull0.18ATR_mg0.05_CD6",    0.05, 1.00, 0.18, 2, False),
    ]:
        f_s = []; tp_tot = 0; tr_tot = 0; pnl_tot = 0.0; pos_f = 0; wdd = 0.0
        for fn, _, _ in folds:
            r = sim_mc(*cache[fn], sfn, tfn, mg=mg, pnoise_max=pn, disc_atr=da, cd_s=cds, regime_tp=rtp)
            f_s.append(f"{fn}:{r['TP']}/{r['Tr']}({r['Acc']}%)={r['PnL']:+.0f}")
            tp_tot += r["TP"]; tr_tot += r["Tr"]; pnl_tot += r["PnL"]
            if r["PnL"] > 0: pos_f += 1
            wdd = max(wdd, r["DD"])
        rp = sim_mc(*cache["Paper"],  sfn, tfn, mg=mg, pnoise_max=pn, disc_atr=da, cd_s=cds, regime_tp=rtp)
        ru = sim_mc(*cache["Unseen"], sfn, tfn, mg=mg, pnoise_max=pn, disc_atr=da, cd_s=cds, regime_tp=rtp)
        print(f"  [{glbl:26s}] {' | '.join(f_s)}", flush=True)
        print(f"     -> 20K_Acc={100*tp_tot/max(tr_tot,1):.2f}% PnL20K={pnl_tot:+.2f} Pos={pos_f}/4 DD={wdd:.0f} (SL${rp['ASL']}/TP${rp['ATP']}) || Pap5K={rp['TP']}/{rp['Tr']}({rp['Acc']}%)={rp['PnL']:+.2f} PF={rp['PF']} || Unseen={ru['TP']}/{ru['Tr']}={ru['PnL']:+.2f}", flush=True)
