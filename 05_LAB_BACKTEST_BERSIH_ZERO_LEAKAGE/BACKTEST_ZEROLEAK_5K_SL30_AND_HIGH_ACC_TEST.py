# -*- coding: utf-8 -*-
"""
Zero-Leakage Empirical Test on 5,000 OOS Bars (Exact Dates & Counts):
Window 1 (Fold4): 2026-09-06 23:45 .. 2026-11-20 11:00 (5,000 M15 bars, ~2.5 months)
Window 2 (Paper): 2026-08-30 22:30 .. 2026-11-13 09:45 (5,000 M15 bars, ~2.5 months)
Strict IT Prediction Definition:
  - TRUE (Benar) = HIT TAKE PROFIT BEFORE SL WITHIN 48 BARS.
  - FALSE (Salah) = HIT SL OR TIME EXIT (failed to reach TP within 48 bars, even if floating +).

Tests:
1. Exact Reverse test stats (Avg SL, Avg TP, W/L strict vs PnL)
2. User Hypothesis Test: Setting SL = $25, $30, $35, 2.0*ATR with TP = $12, $15, $18, $20, $25
   both on Existing Model AND Retrained In-Model (trained specifically on wide SL vs target TP)!
3. High-Confidence Standby (mg & P(Noise)) + 2-Strike Cooldown to maximize BOTH Strict Accuracy (>60%) & PnL!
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

b_all, fcols, zb_orig_all, zs_orig_all, atr_all = eng_audit.extract_ref27_ref28_features(
    df_m15, df_h1=m_h1, df_h4=m_h4, df_dxy=dxy_al, df_dxy_h1=m_dh1, df_dxy_h4=m_dh4
)
mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
b = b_all.iloc[mid24_i:].copy()
zb_orig = zb_orig_all[mid24_i:]; zs_orig = zs_orig_all[mid24_i:]; atr_u = atr_all[mid24_i:]

cl = b["close"].values.astype(float); hi = b["high"].values.astype(float); lo = b["low"].values.astype(float)
Xmat = b[fcols].values.astype(float)
gk_arr = b["GK_Vol_Ratio"].values.astype(float)
H_MAX = 48
n_total = len(b)

aug30_i = b.index.get_indexer([pd.Timestamp("2026-08-30 22:30:00")], method="bfill")[0]
sep06_i = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]

w_fold4 = np.arange(sep06_i, sep06_i + 5000)
w_paper = np.arange(aug30_i, aug30_i + 5000)
tr_sep  = np.arange(0, sep06_i - 96)
tr_aug  = np.arange(0, aug30_i - 96)

print("=== [METADATA DATA UJI EKSAT] ===")
print(f"Window 1 (Fold4) : {b.index[w_fold4[0]]} .. {b.index[w_fold4[-1]]} ({len(w_fold4)} bar) | Train pre-OOS: {b.index[tr_sep[0]]} .. {b.index[tr_sep[-1]]} ({len(tr_sep)} bar, purge=96)")
print(f"Window 2 (Paper) : {b.index[w_paper[0]]} .. {b.index[w_paper[-1]]} ({len(w_paper)} bar) | Train pre-OOS: {b.index[tr_aug[0]]} .. {b.index[tr_aug[-1]]} ({len(tr_aug)} bar, purge=96)")

def make_y3_custom(sl_fn, tp_fn):
    y = np.zeros(n_total, dtype=int)
    for i in range(n_total - H_MAX):
        c0 = cl[i]; sl_b, sl_s = sl_fn(i); tp_b, tp_s = tp_fn(i)
        bh = 0; bk = 9999; sh = 0; sk = 9999
        for k in range(1, H_MAX + 1):
            if lo[i + k] <= c0 - sl_b: bh = -1; bk = k; break
            if hi[i + k] >= c0 + tp_b: bh =  1; bk = k; break
        for k in range(1, H_MAX + 1):
            if hi[i + k] >= c0 + sl_s: sh = -1; sk = k; break
            if lo[i + k] <= c0 - tp_s: sh =  1; sk = k; break
        if bh == 1 and sh != 1: y[i] = 1
        elif sh == 1 and bh != 1: y[i] = 2
        elif bh == 1 and sh == 1: y[i] = 1 if bk <= sk else 2
    return y

P_LGBM = dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025,
              max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1,
              colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)

def sim_strict(idx_range, probs, sl_mode="dyn", sl_val=30.0, tp_mode="rr", tp_val=20.0, rr=2.2, mg=0.07, gk_min=0.0, pnoise_max=1.0, cd_s=0, cd_b=0, reverse=False):
    nets = []; sl_used = []; tp_used = []
    n_tp = 0; n_sl = 0; n_time_pos = 0; n_time_neg = 0; n_sl_then_tp48 = 0
    i = 0; n = len(idx_range)
    st_dir = 0; st_cnt = 0; last_l = -999
    while i < n - 1:
        g_i = idx_range[i]; pn, pb, ps = probs[i]
        if abs(pb - ps) < mg or gk_arr[g_i] < gk_min or pn > pnoise_max:
            i += 1; continue
        s = 1 if pb > ps else -1
        if reverse: s = -s
        if cd_s > 0 and s == st_dir and st_cnt >= cd_s and (i - last_l) < cd_b:
            i += 1; continue

        atr_c = float(atr_u[g_i])
        if sl_mode == "fixed": sd = float(sl_val)
        elif sl_mode == "atr": sd = max(float(sl_val * atr_c), 8.0)
        else: sd = float(zb_orig[g_i] if s == 1 else zs_orig[g_i])

        if tp_mode == "fixed": td = float(tp_val)
        elif tp_mode == "atr": td = float(tp_val * atr_c)
        else: td = max(sd * rr, atr_c)

        en = cl[g_i]; ex = min(g_i + H_MAX, len(cl) - 1)
        rp = (cl[ex] - en) if s == 1 else (en - cl[ex])
        reason = "TIME"
        for j in range(g_i + 1, min(g_i + H_MAX + 1, len(cl))):
            fav = (hi[j] - en) if s == 1 else (en - lo[j])
            adv = (lo[j] - en) if s == 1 else (en - hi[j])
            if adv <= -sd: rp = -sd; ex = j; reason = "SL"; break
            if fav >= td:  rp =  td; ex = j; reason = "TP"; break

        net = rp - 0.35
        nets.append(net); sl_used.append(sd); tp_used.append(td)
        if reason == "TP":
            n_tp += 1
        elif reason == "SL":
            n_sl += 1
            end48 = min(g_i + H_MAX, len(cl) - 1)
            favs48 = (hi[g_i+1:end48+1] - en) if s == 1 else (en - lo[g_i+1:end48+1])
            if np.any(favs48 >= td): n_sl_then_tp48 += 1
        else:
            if net > 0: n_time_pos += 1
            else: n_time_neg += 1

        if net <= 0: st_cnt = (st_cnt+1) if st_dir==s else 1; st_dir=s; last_l=ex-idx_range[0]
        else: st_dir=0; st_cnt=0
        i = (ex - idx_range[0]) + 1

    arr = np.array(nets, dtype=float)
    tot = len(arr)
    if tot == 0:
        return dict(Tr=0, Strict_TP=0, Fail_SL=0, Fail_Time=0, Strict_Acc=0, WR_PnL=0, AvgSL=0, AvgTP=0, PnL=0, DD=0, PF=0, SweptTP=0)
    gw = float(arr[arr>0].sum()); gl = float(-arr[arr<=0].sum())
    eq = np.cumsum(arr); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    dd = float(np.max(np.maximum(0.0, pk - eq)))
    return dict(
        Tr=tot,
        Strict_TP=n_tp,
        Fail_SL=n_sl,
        Fail_Time=(n_time_pos + n_time_neg),
        Strict_Acc=round(100.0 * n_tp / tot, 2), # STRICT IT Accuracy: ONLY Hit TP <= 48 bar!
        WR_PnL=round(100.0 * (arr > 0).sum() / tot, 2),
        AvgSL=round(float(np.mean(sl_used)), 2),
        AvgTP=round(float(np.mean(tp_used)), 2),
        PnL=round(float(arr.sum()), 2),
        PF=round(gw/max(gl,1e-9), 2),
        DD=round(dd, 2),
        SweptTP=n_sl_then_tp48,
    )

# Base models
y_base = make_y3_custom(lambda i: (zb_orig[i], zs_orig[i]), lambda i: (max(zb_orig[i]*2.0, atr_u[i]), max(zs_orig[i]*2.0, atr_u[i])))
c_base_f4 = LGBMClassifier(**P_LGBM).fit(Xmat[tr_sep], y_base[tr_sep])
c_base_pp = LGBMClassifier(**P_LGBM).fit(Xmat[tr_aug], y_base[tr_aug])
pr_base_f4 = c_base_f4.predict_proba(Xmat[w_fold4])
pr_base_pp = c_base_pp.predict_proba(Xmat[w_paper])

print("\n=== [1] TABEL KETEPATAN PREDIKSI KETAT (STRICT TP <= 48 BAR = BENAR, TIME EXIT & SL = SALAH) + REVERSE SL/TP ===")
for lbl, idx_w, pr in [("Fold4 (6 Sep-20 Nov)", w_fold4, pr_base_f4), ("Paper (30 Agt-13 Nov)", w_paper, pr_base_pp)]:
    print(f"\n  [{lbl}]")
    for name, kw in [
        ("PRO Asli (ZoneSL, RR 2.2)", dict(sl_mode="dyn", tp_mode="rr", rr=2.2, mg=0.07)),
        ("DIBALIK BUY<->SELL (ZoneSL, RR 2.2)", dict(sl_mode="dyn", tp_mode="rr", rr=2.2, mg=0.07, reverse=True)),
        ("PRO Adil 1:1 (TP = ZoneSL)", dict(sl_mode="dyn", tp_mode="rr", rr=1.0, mg=0.07)),
        ("DIBALIK 1:1 (TP = ZoneSL)", dict(sl_mode="dyn", tp_mode="rr", rr=1.0, mg=0.07, reverse=True)),
    ]:
        print(f"    {name:35s} -> {sim_strict(idx_w, pr, **kw)}")

print("\n=== [2] UJI HIPOTESIS USER: SL = $25 / $30 / $35 / 2.5*ATR DENGAN BERBAGAI TP (PAKAI MODEL BASE) ===")
rows_u = []
for s_lbl, sm, sv, tm, tv in [
    ("SL=$30, TP=$15 (RR 0.5)", "fixed", 30.0, "fixed", 15.0),
    ("SL=$30, TP=$20 (RR 0.67)", "fixed", 30.0, "fixed", 20.0),
    ("SL=$30, TP=$25 (RR 0.83)", "fixed", 30.0, "fixed", 25.0),
    ("SL=$30, TP=$30 (RR 1.00)", "fixed", 30.0, "fixed", 30.0),
    ("SL=$30, TP=$40 (RR 1.33)", "fixed", 30.0, "fixed", 40.0),
    ("SL=$35, TP=$20 (RR 0.57)", "fixed", 35.0, "fixed", 20.0),
    ("SL=$25, TP=$20 (RR 0.80)", "fixed", 25.0, "fixed", 20.0),
    ("SL=$25, TP=$25 (RR 1.00)", "fixed", 25.0, "fixed", 25.0),
    ("SL=2.5*ATR, TP=1.8*ATR", "atr", 2.5, "atr", 1.8),
    ("SL=2.5*ATR, TP=2.2*ATR", "atr", 2.5, "atr", 2.2),
]:
    r4 = sim_strict(w_fold4, pr_base_f4, sl_mode=sm, sl_val=sv, tp_mode=tm, tp_val=tv, mg=0.07)
    rp = sim_strict(w_paper, pr_base_pp, sl_mode=sm, sl_val=sv, tp_mode=tm, tp_val=tv, mg=0.07)
    rows_u.append(dict(
        Setup=s_lbl,
        F4_Tr=r4["Tr"], F4_TrueTP=r4["Strict_TP"], F4_SL=r4["Fail_SL"], F4_Time=r4["Fail_Time"],
        F4_Acc=r4["Strict_Acc"], F4_AvgSL=r4["AvgSL"], F4_AvgTP=r4["AvgTP"], F4_PnL=r4["PnL"], F4_DD=r4["DD"],
        Pap_Acc=rp["Strict_Acc"], Pap_PnL=rp["PnL"]
    ))
print(pd.DataFrame(rows_u).to_string(index=False))

print("\n=== [3] RETRAIN MODEL KHUSUS SESUAI KONSEP USER (AI DILATIH LANGSUNG MEMPREDIKSI TP VS WIDE SL ANTI-SWEEP!) ===")
# Train specialized models for (Wide SL vs Achievable TP) so AI directly predicts that barrier!
specs = [
    ("ML_SL30_TP20", lambda i:(30.0,30.0), lambda i:(20.0,20.0), "fixed", 30.0, "fixed", 20.0),
    ("ML_SL30_TP25", lambda i:(30.0,30.0), lambda i:(25.0,25.0), "fixed", 30.0, "fixed", 25.0),
    ("ML_SL30_TP30", lambda i:(30.0,30.0), lambda i:(30.0,30.0), "fixed", 30.0, "fixed", 30.0),
    ("ML_SL22_TP22", lambda i:(22.0,22.0), lambda i:(22.0,22.0), "fixed", 22.0, "fixed", 22.0),
    ("ML_SL2.2ATR_TP1.8ATR", lambda i:(max(2.2*atr_u[i],10.0), max(2.2*atr_u[i],10.0)), lambda i:(1.8*atr_u[i], 1.8*atr_u[i]), "atr", 2.2, "atr", 1.8),
    ("ML_SL2.0ATR_TP2.2ATR", lambda i:(max(2.0*atr_u[i],10.0), max(2.0*atr_u[i],10.0)), lambda i:(2.2*atr_u[i], 2.2*atr_u[i]), "atr", 2.0, "atr", 2.2),
]

rows_ml = []
for sname, sl_fn, tp_fn, sm, sv, tm, tv in specs:
    y_sp = make_y3_custom(sl_fn, tp_fn)
    m4 = LGBMClassifier(**P_LGBM).fit(Xmat[tr_sep], y_sp[tr_sep])
    mp = LGBMClassifier(**P_LGBM).fit(Xmat[tr_aug], y_sp[tr_aug])
    p4 = m4.predict_proba(Xmat[w_fold4])
    pp = mp.predict_proba(Xmat[w_paper])
    for gate_lbl, mg_v, pn_v, cd_s_v in [
        ("mg0.06", 0.06, 1.0, 0),
        ("mg0.10_pN<0.40_CD6", 0.10, 0.40, 2),
        ("mg0.13_pN<0.36_CD6", 0.13, 0.36, 2),
    ]:
        r4 = sim_strict(w_fold4, p4, sl_mode=sm, sl_val=sv, tp_mode=tm, tp_val=tv, mg=mg_v, pnoise_max=pn_v, cd_s=cd_s_v, cd_b=6)
        rp = sim_strict(w_paper, pp, sl_mode=sm, sl_val=sv, tp_mode=tm, tp_val=tv, mg=mg_v, pnoise_max=pn_v, cd_s=cd_s_v, cd_b=6)
        rows_ml.append(dict(
            Model=f"{sname} [{gate_lbl}]",
            F4_Tr=r4["Tr"], F4_TrueTP=r4["Strict_TP"], F4_SL=r4["Fail_SL"], F4_Time=r4["Fail_Time"],
            F4_Acc=r4["Strict_Acc"], F4_AvgSL=r4["AvgSL"], F4_AvgTP=r4["AvgTP"], F4_PnL=r4["PnL"], F4_DD=r4["DD"],
            Pap_Tr=rp["Tr"], Pap_TrueTP=rp["Strict_TP"], Pap_Acc=rp["Strict_Acc"], Pap_PnL=rp["PnL"]
        ))
print(pd.DataFrame(rows_ml).sort_values("F4_PnL", ascending=False).to_string(index=False))
