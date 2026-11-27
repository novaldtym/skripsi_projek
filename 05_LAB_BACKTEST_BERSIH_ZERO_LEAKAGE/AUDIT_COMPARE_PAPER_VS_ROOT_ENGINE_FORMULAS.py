# -*- coding: utf-8 -*-
"""
Pinpoints exact cause of +$631.92 vs +$144.33 / +$164..$193 between:
A) Snapshot CSV + 02_AUDIT engine
B) Snapshot CSV + Root engine
C) MT5 copy_rates + 02_AUDIT engine
D) MT5 copy_rates + Root engine
"""
import os, sys, warnings, joblib
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import MetaTrader5 as mt5

BASE_DIR  = r"d:\SKRIPSI INFORMATIKA"
AUDIT_DIR = os.path.join(BASE_DIR, "02_AUDIT_EKSPERIMEN_REF27")
DATA_DIR  = os.path.join(AUDIT_DIR, "DATASET_SNAPSHOT_RAW")

# Load Snapshot CSVs
to_df = lambda p: pd.read_csv(p).assign(time=lambda x: pd.to_datetime(x["time"])).set_index("time")
s_m15 = to_df(os.path.join(DATA_DIR, "XAUUSD_M15_snapshot.csv"))
s_h1  = to_df(os.path.join(DATA_DIR, "XAUUSD_H1_snapshot.csv"))
s_h4  = to_df(os.path.join(DATA_DIR, "XAUUSD_H4_snapshot.csv"))
s_dm15 = to_df(os.path.join(DATA_DIR, "DXY_M15_snapshot.csv"))
s_dh1  = to_df(os.path.join(DATA_DIR, "DXY_H1_snapshot.csv"))
s_dh4  = to_df(os.path.join(DATA_DIR, "DXY_H4_snapshot.csv"))

# Load MT5 data
assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
m_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
m_m15 = m_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 70000))
m_h1  = m_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1,  0, 35000))
m_h4  = m_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4,  0, 12000))
m_dm15 = m_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 70000))
m_dh1  = m_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_H1,  0, 35000))
m_dh4  = m_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_H4,  0, 12000))
mt5.shutdown()

print("Snapshot XAU M15:", s_m15.index[0], "..", s_m15.index[-1], "len=", len(s_m15))
print("MT5      XAU M15:", m_m15.index[0], "..", m_m15.index[-1], "len=", len(m_m15))
print("Snapshot DXY M15:", s_dm15.index[0], "..", s_dm15.index[-1], "len=", len(s_dm15), "close med:", round(s_dm15['close'].median(), 3))
print("MT5      DXY M15:", m_dm15.index[0], "..", m_dm15.index[-1], "len=", len(m_dm15), "close med:", round(m_dm15['close'].median(), 3))

# Check overlapping window close diffs
common_idx = s_m15.index.intersection(m_m15.index)
print("Common XAU timestamps:", len(common_idx), "| Max close abs diff:", np.max(np.abs(s_m15.loc[common_idx, "close"] - m_m15.loc[common_idx, "close"])))
common_dxy = s_dm15.index.intersection(m_dm15.index)
print("Common DXY timestamps:", len(common_dxy), "| Max close abs diff:", np.max(np.abs(s_dm15.loc[common_dxy, "close"] - m_dm15.loc[common_dxy, "close"])))

import importlib.util
def load_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, os.path.dirname(path))
    spec.loader.exec_module(mod)
    sys.path.pop(0)
    return mod

eng_audit = load_mod("eng_audit", os.path.join(AUDIT_DIR, "ref25_ref26_engine.py"))
# Also clear real_macro_pipeline from sys.modules before loading root engine!
sys.modules.pop("real_macro_pipeline", None)
eng_root  = load_mod("eng_root",  os.path.join(BASE_DIR, "ref25_ref26_engine.py"))

clf_paper = joblib.load(os.path.join(AUDIT_DIR, "model_m15_skripsi_v27_oos_eval.pkl"))

def eval_combo(label, df_m15_in, df_h1_in, df_h4_in, df_dm15_in, df_dh1_in, df_dh4_in, eng_mod):
    df_m15 = df_m15_in[df_m15_in.index >= max(df_m15_in.index[0], df_dm15_in.index[0])].copy()
    dxy_al = pd.merge_asof(
        pd.DataFrame({"time": df_m15.index}).sort_values("time"),
        df_dm15_in.rename_axis("dt").reset_index().sort_values("dt"),
        left_on="time", right_on="dt", direction="backward"
    ).set_index("time")[["open", "high", "low", "close", "tick_volume"]]
    b_all, fcols, zb_all, zs_all, atr_all = eng_mod.extract_ref27_ref28_features(
        df_m15, df_h1=df_h1_in, df_h4=df_h4_in,
        df_dxy=dxy_al, df_dxy_h1=df_dh1_in, df_dxy_h4=df_dh4_in
    )
    mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
    b = b_all.iloc[mid24_i:].copy()
    zb = zb_all[mid24_i:]; zs = zs_all[mid24_i:]
    s_i = b.index.get_indexer([pd.Timestamp("2026-08-30 22:30:00")], method="bfill")[0]
    e_i = b.index.get_indexer([pd.Timestamp("2026-11-13 09:45:00")], method="bfill")[0]
    X_w = b.iloc[s_i:e_i+1][fcols].values.astype(float)
    p3 = clf_paper.predict_proba(X_w)
    cl = b["close"].values; hi = b["high"].values; lo = b["low"].values
    trades = []; i = 0; n = e_i - s_i + 1
    while i < n:
        g_i = s_i + i
        pb, ps = p3[i, 1], p3[i, 2]
        if abs(pb - ps) < 0.07:
            i += 1; continue
        s = 1 if pb > ps else -1
        sd = float(zb[g_i] if s == 1 else zs[g_i])
        td = sd * 2.2
        en = cl[g_i]; ex = min(g_i + 48, len(cl) - 1)
        rp = (cl[ex] - en) if s == 1 else (en - cl[ex])
        for j in range(g_i + 1, min(g_i + 49, len(cl))):
            if s == 1:
                if lo[j] <= en - sd: rp = -sd; ex = j; break
                if hi[j] >= en + td: rp =  td; ex = j; break
            else:
                if hi[j] >= en + sd: rp = -sd; ex = j; break
                if lo[j] <= en - td: rp =  td; ex = j; break
        trades.append(rp - 0.35)
        i = (ex - s_i) + 1
    arr = np.array(trades)
    w = int((arr > 0).sum())
    print(f"  {label:38s}: N={len(arr):3d} ({w}W/{len(arr)-w}L WR={100*w/len(arr):5.2f}%) | NetPnL={arr.sum():+7.2f}")
    return b.iloc[s_i:e_i+1][fcols], p3

b_s_aud, p_s_aud = eval_combo("A) Snapshot + 02_AUDIT Engine", s_m15, s_h1, s_h4, s_dm15, s_dh1, s_dh4, eng_audit)
b_s_rot, p_s_rot = eval_combo("B) Snapshot + ROOT Engine",     s_m15, s_h1, s_h4, s_dm15, s_dh1, s_dh4, eng_root)
b_m_aud, p_m_aud = eval_combo("C) MT5      + 02_AUDIT Engine", m_m15, m_h1, m_h4, m_dm15, m_dh1, m_dh4, eng_audit)
b_m_rot, p_m_rot = eval_combo("D) MT5      + ROOT Engine",     m_m15, m_h1, m_h4, m_dm15, m_dh1, m_dh4, eng_root)

print("\nProb diff A vs C (same engine, Snapshot vs MT5):", np.max(np.abs(p_s_aud - p_m_aud)))
print("Prob diff A vs B (same data, AUDIT vs ROOT eng):", np.max(np.abs(p_s_aud - p_s_rot)))
for col in b_s_aud.columns:
    d_eng = np.max(np.abs(b_s_aud[col].values - b_s_rot[col].values))
    d_dat = np.max(np.abs(b_s_aud[col].values - b_m_aud[col].values))
    if d_eng > 1e-6 or d_dat > 1e-6:
        print(f"  Feature diff [{col:28s}]: engine_diff={d_eng:.4f} | snapshot_vs_mt5_diff={d_dat:.4f}")
