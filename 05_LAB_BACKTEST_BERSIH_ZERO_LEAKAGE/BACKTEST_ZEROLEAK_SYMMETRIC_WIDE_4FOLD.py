# -*- coding: utf-8 -*-
"""
Zero-Leakage 4-Fold Walk-Forward + Paper 5K + Unseen (20-25 Nov) verification
for Symmetric Wide Anti-Sweep Models (SL == TP, Strict IT Accuracy = Hit TP <= 48 bar only!).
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
H_MAX = 48; n_total = len(b)

def make_y3(sl_fn, tp_fn):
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

aug30_i  = b.index.get_indexer([pd.Timestamp("2026-08-30 22:30:00")], method="bfill")[0]
sep06_i  = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
unseen_i = b.index.get_indexer([pd.Timestamp("2026-11-20 11:15:00")], method="bfill")[0]

folds = [
    ("Fold1", sep06_i - 15000, sep06_i - 10000),
    ("Fold2", sep06_i - 10000, sep06_i - 5000),
    ("Fold3", sep06_i - 5000,  sep06_i),
    ("Fold4", sep06_i,         sep06_i + 5000),
]

def sim_eval(idx_range, probs, sl_fn, tp_fn, mg=0.06, cd_s=0, cd_b=0):
    nets = []; n_tp = 0; n_sl = 0; n_time = 0
    i = 0; n = len(idx_range); st_d = 0; st_c = 0; last_l = -999
    while i < n - 1:
        g_i = idx_range[i]; _, pb, ps = probs[i]
        if abs(pb - ps) < mg: i += 1; continue
        s = 1 if pb > ps else -1
        if cd_s > 0 and s == st_d and st_c >= cd_s and (i - last_l) < cd_b:
            i += 1; continue
        sb, ss = sl_fn(g_i); tb, ts = tp_fn(g_i)
        sd = sb if s == 1 else ss; td = tb if s == 1 else ts
        en = cl[g_i]; ex = min(g_i + H_MAX, len(cl) - 1)
        rp = (cl[ex] - en) if s == 1 else (en - cl[ex]); reason = "TIME"
        for j in range(g_i + 1, min(g_i + H_MAX + 1, len(cl))):
            fav = (hi[j] - en) if s == 1 else (en - lo[j])
            adv = (lo[j] - en) if s == 1 else (en - hi[j])
            if adv <= -sd: rp = -sd; ex = j; reason = "SL"; break
            if fav >= td:  rp =  td; ex = j; reason = "TP"; break
        net = rp - 0.35; nets.append(net)
        if reason == "TP": n_tp += 1
        elif reason == "SL": n_sl += 1
        else: n_time += 1
        if net <= 0: st_c = (st_c + 1) if st_d == s else 1; st_d = s; last_l = ex - idx_range[0]
        else: st_d = 0; st_c = 0
        i = (ex - idx_range[0]) + 1
    arr = np.array(nets, dtype=float)
    tot = len(arr)
    if tot == 0: return dict(Tr=0, TP=0, SL=0, TM=0, Acc=0.0, PnL=0.0, DD=0.0)
    eq = np.cumsum(arr); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    return dict(Tr=tot, TP=n_tp, SL=n_sl, TM=n_time, Acc=round(100*n_tp/tot, 2),
                PnL=round(float(arr.sum()), 2), DD=round(float(np.max(np.maximum(0.0, pk - eq))), 2))

model_specs = [
    ("Sym_Fix_20_20",      lambda i:(20.0,20.0), lambda i:(20.0,20.0)),
    ("Sym_Fix_22_22",      lambda i:(22.0,22.0), lambda i:(22.0,22.0)),
    ("Sym_Fix_25_25",      lambda i:(25.0,25.0), lambda i:(25.0,25.0)),
    ("Sym_ATR2.2_Clip14_30", lambda i:(float(np.clip(2.2*atr_u[i],14,30)), float(np.clip(2.2*atr_u[i],14,30))),
                             lambda i:(float(np.clip(2.2*atr_u[i],14,30)), float(np.clip(2.2*atr_u[i],14,30)))),
    ("Dyn_ATR2.0SL_2.2ATR_TP", lambda i:(max(2.0*atr_u[i],10.0), max(2.0*atr_u[i],10.0)),
                               lambda i:(2.2*atr_u[i], 2.2*atr_u[i])),
]

for mname, sl_fn, tp_fn in model_specs:
    y_m = make_y3(sl_fn, tp_fn)
    print(f"\n=== MODEL: {mname} ===", flush=True)
    # Fit each fold ONCE and cache predictions
    cached = {}
    for fn, fs, fe in folds:
        tr_f = np.arange(0, fs - 96); te_f = np.arange(fs, fe)
        clf = LGBMClassifier(**P_LGBM).fit(Xmat[tr_f], y_m[tr_f])
        cached[fn] = (te_f, clf.predict_proba(Xmat[te_f]))
        if fn == "Fold4":
            cached["Unseen"] = (np.arange(unseen_i, len(b)-1), clf.predict_proba(Xmat[unseen_i:len(b)-1]))
    clf_p = LGBMClassifier(**P_LGBM).fit(Xmat[np.arange(0, aug30_i-96)], y_m[np.arange(0, aug30_i-96)])
    cached["Paper"] = (np.arange(aug30_i, aug30_i+5000), clf_p.predict_proba(Xmat[aug30_i:aug30_i+5000]))

    for gate_lbl, mg, cd_s in [("mg0.06", 0.06, 0), ("mg0.06_CD6", 0.06, 2), ("mg0.09_CD6", 0.09, 2)]:
        fold_res = []
        tot_tp = 0; tot_tr = 0; tot_pnl = 0.0; pos_f = 0; worst_dd = 0.0
        for fn, _, _ in folds:
            te_f, pr_f = cached[fn]
            r = sim_eval(te_f, pr_f, sl_fn, tp_fn, mg=mg, cd_s=cd_s, cd_b=6)
            fold_res.append(f"{fn}:{r['TP']}TP/{r['SL']}SL({r['Acc']}%)={r['PnL']:+.1f}")
            tot_tp += r["TP"]; tot_tr += r["Tr"]; tot_pnl += r["PnL"]
            if r["PnL"] > 0: pos_f += 1
            worst_dd = max(worst_dd, r["DD"])
        ru = sim_eval(*cached["Unseen"], sl_fn, tp_fn, mg=mg, cd_s=cd_s, cd_b=6)
        rp = sim_eval(*cached["Paper"],  sl_fn, tp_fn, mg=mg, cd_s=cd_s, cd_b=6)
        print(f"  [{gate_lbl:10s}] {' | '.join(fold_res)}", flush=True)
        print(f"      -> 20K_Acc={100*tot_tp/max(tot_tr,1):.2f}% Total20K={tot_pnl:+.2f} Pos={pos_f}/4 WorstDD={worst_dd:.2f} || Paper5K={rp['TP']}TP/{rp['SL']}SL({rp['Acc']}%)={rp['PnL']:+.2f} || Unseen={ru['TP']}TP/{ru['SL']}SL({ru['Acc']}%)={ru['PnL']:+.2f}", flush=True)
