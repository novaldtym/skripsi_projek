# -*- coding: utf-8 -*-
"""
Tests 4-Fold Zero-Leakage Walk-Forward (20,000 OOS bars):
Audit/Paper feature formulas (02_AUDIT_EKSPERIMEN_REF27) vs Root (20 Nov modified) feature formulas!
"""
import os, sys, warnings, importlib.util
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier

BASE_DIR  = r"d:\SKRIPSI INFORMATIKA"
AUDIT_DIR = os.path.join(BASE_DIR, "02_AUDIT_EKSPERIMEN_REF27")

def load_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, os.path.dirname(path))
    spec.loader.exec_module(mod)
    sys.path.pop(0)
    return mod

eng_audit = load_mod("eng_audit", os.path.join(AUDIT_DIR, "ref25_ref26_engine.py"))
sys.modules.pop("real_macro_pipeline", None)
eng_root  = load_mod("eng_root",  os.path.join(BASE_DIR, "ref25_ref26_engine.py"))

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

P_LGBM = dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025,
              max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1,
              colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)
H_MAX = 48

for eng_name, eng_mod in [("AUDIT_FORMULA_ORIGINAL", eng_audit), ("ROOT_FORMULA_NOV20", eng_root)]:
    b_all, fcols, zb_all, zs_all, atr_all = eng_mod.extract_ref27_ref28_features(
        df_m15, df_h1=m_h1, df_h4=m_h4, df_dxy=dxy_al, df_dxy_h1=m_dh1, df_dxy_h4=m_dh4
    )
    mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
    b = b_all.iloc[mid24_i:].copy()
    zb = zb_all[mid24_i:]; zs = zs_all[mid24_i:]; atr_u = atr_all[mid24_i:]
    cl = b["close"].values.astype(float); hi = b["high"].values.astype(float); lo = b["low"].values.astype(float)
    Xmat = b[fcols].values.astype(float)
    n_total = len(b)
    tb20 = np.maximum(zb * 2.0, 1.0 * atr_u); ts20 = np.maximum(zs * 2.0, 1.0 * atr_u)
    y3 = np.zeros(n_total, dtype=int)
    for i in range(n_total - H_MAX):
        c0 = cl[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
        for k in range(1, H_MAX + 1):
            if lo[i + k] <= c0 - zb[i]: bh = -1; bk = k; break
            if hi[i + k] >= c0 + tb20[i]: bh =  1; bk = k; break
        for k in range(1, H_MAX + 1):
            if hi[i + k] >= c0 + zs[i]: sh = -1; sk = k; break
            if lo[i + k] <= c0 - ts20[i]: sh =  1; sk = k; break
        if bh == 1 and sh != 1: y3[i] = 1
        elif sh == 1 and bh != 1: y3[i] = 2
        elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2

    oos_start_idx = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
    unseen_start_idx = b.index.get_indexer([pd.Timestamp("2026-11-20 11:15:00")], method="bfill")[0]
    folds = [
        ("Fold1", oos_start_idx - 15000, oos_start_idx - 10000),
        ("Fold2", oos_start_idx - 10000, oos_start_idx - 5000),
        ("Fold3", oos_start_idx - 5000,  oos_start_idx),
        ("Fold4_Sep_Nov", oos_start_idx, oos_start_idx + 5000),
    ]
    print(f"\n================ {eng_name} ================")
    tot_pnl = 0.0; tot_tr = 0; tot_w = 0; pos_f = 0; worst_dd = 0.0
    for fn, fs, fe in folds:
        tr_f = np.arange(0, fs - 96); te_f = np.arange(fs, fe)
        c1 = LGBMClassifier(**P_LGBM).fit(Xmat[tr_f], y3[tr_f])
        p3 = c1.predict_proba(Xmat[te_f])
        trades = []; i = 0; n = len(te_f)
        while i < n - 1:
            g_i = te_f[i]; pb, ps = p3[i, 1], p3[i, 2]
            if abs(pb - ps) < 0.07: i += 1; continue
            s = 1 if pb > ps else -1
            sd = float(zb[g_i] if s == 1 else zs[g_i]); td = sd * 2.2
            en = cl[g_i]; ex = min(g_i + H_MAX, len(cl) - 1)
            rp = (cl[ex] - en) if s == 1 else (en - cl[ex])
            for j in range(g_i + 1, min(g_i + H_MAX + 1, len(cl))):
                if s == 1:
                    if lo[j] <= en - sd: rp = -sd; ex = j; break
                    if hi[j] >= en + td: rp =  td; ex = j; break
                else:
                    if hi[j] >= en + sd: rp = -sd; ex = j; break
                    if lo[j] <= en - td: rp =  td; ex = j; break
            trades.append(rp - 0.35); i = (ex - te_f[0]) + 1
        arr = np.array(trades)
        w = int((arr > 0).sum()); eq = np.cumsum(arr); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
        dd = float(np.max(np.maximum(0.0, pk - eq)))
        pnl = float(arr.sum())
        tot_pnl += pnl; tot_tr += len(arr); tot_w += w
        if pnl > 0: pos_f += 1
        worst_dd = max(worst_dd, dd)
        print(f"  {fn:15s}: N={len(arr):3d} ({w}W/{len(arr)-w}L WR={100*w/len(arr):5.2f}%) | NetPnL={pnl:+7.2f} | DD={dd:.2f}")
    print(f"  TOTAL 20K OOS: N={tot_tr} WR={100*tot_w/tot_tr:.2f}% | TotalPnL={tot_pnl:+.2f} | PosFolds={pos_f}/4 | WorstDD={worst_dd:.2f}")
