# -*- coding: utf-8 -*-
"""
PRO V29 R&D Lab (Zero-Leakage, Strict 0.01 lot):
Goal: Beat Paper Skripsi REF-27 in BOTH Win Rate (> 45.45%) AND Net PnL (> +$568.96 on 30 Aug-13 Nov
and > +$257 on 6 Sep-20 Nov) + 4/4 Fold Consistency across Jan-Nov 2026!
PRO Additions (all strictly causal, zero leakage):
1. +16 New Causal Microstructure & Anti-Sweep Features (113F total):
   - Spring / Upthrust sweep rejection scores (after-sweep reversal!)
   - Body efficiency / chop ratio (6-bar, 12-bar)
   - ATR volatility expansion ratio (ATR_5 / ATR_50)
   - Cyclical session features (sin/cos hour, London Open interaction)
2. Separate Asymmetric Binary Models (Model_BUY & Model_SELL) using 60% LGBM + 40% XGBoost Ensemble
3. Anti-Sweep Wide Barrier Labels (RR 1.5 - 2.0) + ATR-Adaptive Pullback + 2-Strike Cooldown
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

# Engineer +16 purely causal PRO features (no shift(-k) anywhere!)
c_s = b["close"].astype(float); h_s = b["high"].astype(float); l_s = b["low"].astype(float); o_s = b["open"].astype(float)
atr_s = pd.Series(atr_u, index=b.index).clip(lower=1e-6)
rng = (h_s - l_s).clip(lower=1e-6)

pro_feats = {}
# 1. Anti-Sweep Rejection / Liquidity Trap (causal backward lookback)
prev_lo8 = l_s.shift(1).rolling(8, min_periods=1).min()
prev_hi8 = h_s.shift(1).rolling(8, min_periods=1).max()
pro_feats["PRO_Spring_Bull_1b"]   = ((l_s < prev_lo8) & (c_s > prev_lo8)).astype(float) * ((c_s - l_s) / rng)
pro_feats["PRO_Upthrust_Bear_1b"] = ((h_s > prev_hi8) & (c_s < prev_hi8)).astype(float) * ((h_s - c_s) / rng)
pro_feats["PRO_Spring_Bull_3b"]   = pd.Series(pro_feats["PRO_Spring_Bull_1b"], index=b.index).rolling(3, min_periods=1).max()
pro_feats["PRO_Upthrust_Bear_3b"] = pd.Series(pro_feats["PRO_Upthrust_Bear_1b"], index=b.index).rolling(3, min_periods=1).max()
# 2. Volatility Expansion & Efficiency Ratio (Chop vs Impulse)
tr = pd.concat([h_s - l_s, (h_s - c_s.shift(1)).abs(), (l_s - c_s.shift(1)).abs()], axis=1).max(axis=1)
atr5  = tr.rolling(5, min_periods=1).mean()
atr50 = tr.rolling(50, min_periods=1).mean().clip(lower=1e-6)
pro_feats["PRO_ATR5_50_Ratio"] = (atr5 / atr50).clip(0.2, 4.0)
pro_feats["PRO_Efficiency_6"]  = ((c_s - c_s.shift(6)).abs() / rng.rolling(6, min_periods=1).sum().clip(lower=1e-6)).fillna(0.0)
pro_feats["PRO_Efficiency_16"] = ((c_s - c_s.shift(16)).abs() / rng.rolling(16, min_periods=1).sum().clip(lower=1e-6)).fillna(0.0)
# 3. Distance to Recent Swing High/Low (Headroom!)
pro_feats["PRO_Dist_Hi20_ATR"] = ((h_s.rolling(20, min_periods=1).max() - c_s) / atr_s).clip(0.0, 8.0)
pro_feats["PRO_Dist_Lo20_ATR"] = ((c_s - l_s.rolling(20, min_periods=1).min()) / atr_s).clip(0.0, 8.0)
# 4. Cyclical Session Time & London Trap Awareness
hr = b.index.hour.astype(float) + b.index.minute.astype(float) / 60.0
pro_feats["PRO_Hour_Sin"] = np.sin(2.0 * np.pi * hr / 24.0)
pro_feats["PRO_Hour_Cos"] = np.cos(2.0 * np.pi * hr / 24.0)
pro_feats["PRO_LDN_Session"] = ((b.index.hour >= 6) & (b.index.hour <= 11)).astype(float)
pro_feats["PRO_NY_Session"]  = ((b.index.hour >= 12) & (b.index.hour <= 17)).astype(float)
# 5. Multi-horizon normalized impulse & wick balance
pro_feats["PRO_Ret2_ATR"]  = ((c_s - c_s.shift(2)) / atr_s).fillna(0.0).clip(-5.0, 5.0)
pro_feats["PRO_Ret6_ATR"]  = ((c_s - c_s.shift(6)) / atr_s).fillna(0.0).clip(-6.0, 6.0)
pro_feats["PRO_Wick_Asym"] = (((c_s - o_s).abs() / rng) * np.sign(c_s - o_s)).fillna(0.0)

for k, v in pro_feats.items():
    b[k] = np.nan_to_num(np.asarray(v, dtype=float), nan=0.0, posinf=0.0, neginf=0.0)
fcols_pro = list(fcols97) + list(pro_feats.keys())

cl = b["close"].values.astype(float); hi = b["high"].values.astype(float); lo = b["low"].values.astype(float)
X97  = b[fcols97].values.astype(float)
X113 = b[fcols_pro].values.astype(float)
H_MAX = 48; n_total = len(b)

def make_bin_labels(sl_fn, tp_fn):
    yb = np.zeros(n_total, dtype=int); ys = np.zeros(n_total, dtype=int)
    for i in range(n_total - H_MAX):
        c0 = cl[i]; sb, ss = sl_fn(i); tb, ts = tp_fn(i)
        for k in range(1, H_MAX + 1):
            if lo[i + k] <= c0 - sb: break
            if hi[i + k] >= c0 + tb: yb[i] = 1; break
        for k in range(1, H_MAX + 1):
            if hi[i + k] >= c0 + ss: break
            if lo[i + k] <= c0 - ts: ys[i] = 1; break
    return yb, ys

P_LGB_B = dict(objective="binary", n_estimators=240, learning_rate=0.025, max_depth=4, num_leaves=16,
               min_child_samples=70, subsample=0.8, subsample_freq=1, colsample_bytree=0.55,
               reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)
P_XGB_B = dict(objective="binary:logistic", n_estimators=200, learning_rate=0.025, max_depth=4,
               min_child_weight=50, subsample=0.8, colsample_bytree=0.55, reg_alpha=2.0, reg_lambda=6.0,
               tree_method="hist", n_jobs=-1, verbosity=0, random_state=42)

aug30_i  = b.index.get_indexer([pd.Timestamp("2026-08-30 22:30:00")], method="bfill")[0]
sep06_i  = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
unseen_i = b.index.get_indexer([pd.Timestamp("2026-11-20 11:15:00")], method="bfill")[0]
folds = [
    ("Fold1", sep06_i - 15000, sep06_i - 10000),
    ("Fold2", sep06_i - 10000, sep06_i - 5000),
    ("Fold3", sep06_i - 5000,  sep06_i),
    ("Fold4", sep06_i,         sep06_i + 5000),
]

# Define 2 promising Asymmetric / Anti-Sweep barrier setups
# Setup A: Anti-Sweep Wider SL max(1.2*ZoneSL, $10) vs RR 1.5 (WR high + good R:R!)
sl_A = lambda i: (max(1.2*zb_orig[i], 10.0), max(1.2*zs_orig[i], 10.0))
tp_A = lambda i: (max(max(1.2*zb_orig[i], 10.0)*1.5, atr_u[i]), max(max(1.2*zs_orig[i], 10.0)*1.5, atr_u[i]))

# Setup B: Balanced Anti-Sweep max(1.1*ZoneSL, $9) vs RR 1.75
sl_B = lambda i: (max(1.1*zb_orig[i], 9.0), max(1.1*zs_orig[i], 9.0))
tp_B = lambda i: (max(max(1.1*zb_orig[i], 9.0)*1.75, atr_u[i]), max(max(1.1*zs_orig[i], 9.0)*1.75, atr_u[i]))

# Setup C: Sweet-Spot Shaped SL [9..22] & RR 1.55 (avoids $30-$42 dead zone!)
sl_C = lambda i: (float(np.clip(1.15*zb_orig[i], 9.0, 18.0)), float(np.clip(1.15*zs_orig[i], 9.0, 18.0)))
tp_C = lambda i: (float(np.clip(1.15*zb_orig[i], 9.0, 18.0)*1.55), float(np.clip(1.15*zs_orig[i], 9.0, 18.0)*1.55))

def fit_predict_bin(tr_idx, test_idxs, Xuse, sl_fn, tp_fn, use_recency=False):
    yb, ys = make_bin_labels(sl_fn, tp_fn)
    sw = np.linspace(0.65, 1.35, len(tr_idx)) if use_recency else None
    cb_l = LGBMClassifier(**P_LGB_B).fit(Xuse[tr_idx], yb[tr_idx], sample_weight=sw)
    cs_l = LGBMClassifier(**P_LGB_B).fit(Xuse[tr_idx], ys[tr_idx], sample_weight=sw)
    cb_x = XGBClassifier(**P_XGB_B).fit(Xuse[tr_idx], yb[tr_idx], sample_weight=sw)
    cs_x = XGBClassifier(**P_XGB_B).fit(Xuse[tr_idx], ys[tr_idx], sample_weight=sw)
    out = {}
    for k, idxs in test_idxs.items():
        pb = 0.60 * cb_l.predict_proba(Xuse[idxs])[:, 1] + 0.40 * cb_x.predict_proba(Xuse[idxs])[:, 1]
        ps = 0.60 * cs_l.predict_proba(Xuse[idxs])[:, 1] + 0.40 * cs_x.predict_proba(Xuse[idxs])[:, 1]
        out[k] = (idxs, pb, ps)
    return out

def sim_bin(idx_range, pb_arr, ps_arr, sl_fn, tp_fn, thr_buy=0.38, thr_sell=0.36, edge_min=0.05, disc_atr=0.0, cd_s=0, cd_b=6):
    nets = []; n_tp = 0; n_sl = 0; n_tm = 0
    i = 0; n = len(idx_range); st_d = 0; st_c = 0; last_l = -999
    while i < n - 1:
        g_i = idx_range[i]
        pb, ps = pb_arr[i], ps_arr[i]
        diff = pb - ps
        if diff >= edge_min and pb >= thr_buy: s = 1
        elif -diff >= edge_min and ps >= thr_sell: s = -1
        else: i += 1; continue
        if cd_s > 0 and s == st_d and st_c >= cd_s and (i - last_l) < cd_b:
            i += 1; continue
        sb, ss = sl_fn(g_i); tb, ts = tp_fn(g_i)
        sd = sb if s == 1 else ss; td = tb if s == 1 else ts
        en_i = g_i; en = cl[g_i]
        if disc_atr > 0:
            atr_c = float(atr_u[g_i])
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
        net = rp - 0.35; nets.append(net)
        if reason == "TP": n_tp += 1
        elif reason == "SL": n_sl += 1
        else: n_tm += 1
        if net <= 0: st_c = (st_c + 1) if st_d == s else 1; st_d = s; last_l = ex - idx_range[0]
        else: st_d = 0; st_c = 0
        i = (ex - idx_range[0]) + 1
    arr = np.array(nets, dtype=float)
    if len(arr) == 0: return dict(Tr=0, TP=0, SL=0, Acc=0.0, WR=0.0, PnL=0.0, DD=0.0, PF=0.0)
    w = int((arr > 0).sum()); gw = float(arr[arr>0].sum()); gl = float(-arr[arr<=0].sum())
    eq = np.cumsum(arr); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    return dict(Tr=len(arr), TP=n_tp, SL=n_sl, Acc=round(100*n_tp/len(arr), 2),
                WR=round(100*w/len(arr), 2), PnL=round(float(arr.sum()), 2),
                PF=round(gw/max(gl,1e-9), 2), DD=round(float(np.max(np.maximum(0.0, pk - eq))), 2))

configs = [
    ("V29A_113F_RR1.50", X113, sl_A, tp_A, False),
    ("V29B_113F_RR1.75", X113, sl_B, tp_B, False),
    ("V29C_113F_Shaped_RR1.55", X113, sl_C, tp_C, True),
]

for cname, Xuse, sfn, tfn, rec in configs:
    print(f"\n==================== {cname} ====================", flush=True)
    cache = {}
    for fn, fs, fe in folds:
        tr_f = np.arange(0, fs - 96)
        tmap = {fn: np.arange(fs, fe)}
        if fn == "Fold4": tmap["Unseen"] = np.arange(unseen_i, len(b) - 1)
        res_f = fit_predict_bin(tr_f, tmap, Xuse, sfn, tfn, use_recency=rec)
        cache.update(res_f)
    res_p = fit_predict_bin(np.arange(0, aug30_i - 96), {"Paper": np.arange(aug30_i, aug30_i + 5000)}, Xuse, sfn, tfn, use_recency=rec)
    cache.update(res_p)

    for glbl, tb, ts, em, da, cds in [
        ("Instan_Mkt_eb05",          0.36, 0.35, 0.05, 0.00, 0),
        ("AsymBuy_CD6_eb06",         0.40, 0.35, 0.06, 0.00, 2),
        ("Pull0.18ATR_CD6_eb04",     0.35, 0.34, 0.04, 0.18, 2),
        ("Pull0.18ATR_NoCD_eb05",    0.36, 0.35, 0.05, 0.18, 0),
    ]:
        f_strs = []; tot_pnl = 0.0; tot_tp = 0; tot_tr = 0; pos_f = 0; wdd = 0.0
        for fn, _, _ in folds:
            r = sim_bin(*cache[fn], sfn, tfn, thr_buy=tb, thr_sell=ts, edge_min=em, disc_atr=da, cd_s=cds)
            f_strs.append(f"{fn}:{r['TP']}TP/{r['Tr']}({r['Acc']}%)={r['PnL']:+.1f}")
            tot_pnl += r["PnL"]; tot_tp += r["TP"]; tot_tr += r["Tr"]
            if r["PnL"] > 0: pos_f += 1
            wdd = max(wdd, r["DD"])
        rp = sim_bin(*cache["Paper"],  sfn, tfn, thr_buy=tb, thr_sell=ts, edge_min=em, disc_atr=da, cd_s=cds)
        ru = sim_bin(*cache["Unseen"], sfn, tfn, thr_buy=tb, thr_sell=ts, edge_min=em, disc_atr=da, cd_s=cds)
        print(f"  [{glbl:22s}] {' | '.join(f_strs)}", flush=True)
        print(f"     -> 20K_Acc={100*tot_tp/max(tot_tr,1):.2f}% Total20K={tot_pnl:+.2f} Pos={pos_f}/4 DD={wdd:.1f} || Paper5K={rp['TP']}TP/{rp['Tr']}({rp['Acc']}%)={rp['PnL']:+.2f} PF={rp['PF']} || Unseen={ru['TP']}TP/{ru['Tr']}={ru['PnL']:+.2f}", flush=True)
