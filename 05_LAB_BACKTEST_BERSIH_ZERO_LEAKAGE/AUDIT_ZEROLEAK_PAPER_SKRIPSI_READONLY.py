# -*- coding: utf-8 -*-
"""
Read-only Forensic Verification:
1. Verifies Paper Skripsi (02_AUDIT_EKSPERIMEN_REF27) uses 100% Zero-Leakage tr_oos (<96 bars before OOS).
2. Reproduces OOS_5000_PREDIKSI_DAN_TRANSAKSI_REF27.csv & Konvensi A/B trades from model_m15_skripsi_v27_oos_eval.pkl.
3. Compares test_market_order_loosened_gates configs on BOTH:
   - _oos_eval.pkl (Zero Leakage)
   - model_m15_skripsi_v27.pkl & model_m15_pro_v27.pkl (full_tr In-Sample Leakage)
4. Prints exact CreationTime / LastWriteTime of key files for forensic timeline.
"""
import os, sys, json, hashlib, joblib
from datetime import datetime
import numpy as np
import pandas as pd

AUDIT_DIR = r"d:\SKRIPSI INFORMATIKA\02_AUDIT_EKSPERIMEN_REF27"
DATA_DIR  = os.path.join(AUDIT_DIR, "DATASET_SNAPSHOT_RAW")
BASE_DIR  = r"d:\SKRIPSI INFORMATIKA"

sys.path.insert(0, AUDIT_DIR)
import ref25_ref26_engine as eng_audit

def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()

print("=== [1] FORENSIC TIMELINE EXACT TIMESTAMPS ===")
timeline_files = [
    r"d:\SKRIPSI INFORMATIKA\train_and_verify_ref27_ref28.py",
    os.path.join(AUDIT_DIR, "REPRODUCE_CANONICAL_REF27_EXPERIMENT.py"),
    os.path.join(AUDIT_DIR, "model_m15_skripsi_v27_oos_eval.pkl"),
    os.path.join(AUDIT_DIR, "05_KELUARAN_LOG_DAN_TABEL_BAB_IV.json"),
    r"d:\SKRIPSI INFORMATIKA\scratch\audit_strict_zero_lookahead_pnl.py",
    r"d:\SKRIPSI INFORMATIKA\scratch\auditor_certified_rigorous_test.py",
    r"d:\SKRIPSI INFORMATIKA\scratch\test_market_order_loosened_gates.py",
    r"d:\SKRIPSI INFORMATIKA\scratch\search_best_pro_method_ref27.py",
    r"d:\SKRIPSI INFORMATIKA\model_m15_pro_v27.pkl",
    r"d:\SKRIPSI INFORMATIKA\scratch\register_pro_v27.py",
    r"d:\SKRIPSI INFORMATIKA\model_m15_skripsi_v27.pkl",
    r"d:\SKRIPSI INFORMATIKA\scratch_full_verification.py",
    r"d:\SKRIPSI INFORMATIKA\scratch\run_production_scenarios_and_10dummy_stability.py",
    r"d:\SKRIPSI INFORMATIKA\scratch\benchmark_oos_apple_to_apple.py",
]
for fp in timeline_files:
    st = os.stat(fp)
    ctime = datetime.fromtimestamp(st.st_ctime).strftime("%Y-%m-%d %H:%M:%S")
    mtime = datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
    rel = os.path.relpath(fp, BASE_DIR)
    print(f"  {rel:65s} | Created: {ctime} | Modified: {mtime}")

print("\n=== [2] VERIFY MANIFEST SHA-256 OF PAPER SKRIPSI ===")
with open(os.path.join(AUDIT_DIR, "MANIFEST_DAN_CHECKSUM_SHA256.json"), "r", encoding="utf-8") as f:
    manifest = json.load(f)
oos_eval_path = os.path.join(AUDIT_DIR, "model_m15_skripsi_v27_oos_eval.pkl")
actual_sha = sha256_file(oos_eval_path)
expected_sha = manifest["model_m15_skripsi_v27_oos_eval.pkl"]["sha256"]
print(f"  oos_eval.pkl SHA256 match manifest: {actual_sha == expected_sha} ({actual_sha[:16]}...)")

print("\n=== [3] REPRODUCE PAPER DATASET & VERIFY STRICT ZERO-LEAKAGE SPLIT ===")
to_df = lambda p: pd.read_csv(p).assign(time=lambda x: pd.to_datetime(x["time"])).set_index("time")
df_m15_raw = to_df(os.path.join(DATA_DIR, "XAUUSD_M15_snapshot.csv"))
df_h1_raw  = to_df(os.path.join(DATA_DIR, "XAUUSD_H1_snapshot.csv"))
df_h4_raw  = to_df(os.path.join(DATA_DIR, "XAUUSD_H4_snapshot.csv"))
df_dxy_m15 = to_df(os.path.join(DATA_DIR, "DXY_M15_snapshot.csv"))
df_dxy_h1  = to_df(os.path.join(DATA_DIR, "DXY_H1_snapshot.csv"))
df_dxy_h4  = to_df(os.path.join(DATA_DIR, "DXY_H4_snapshot.csv"))

df_m15 = df_m15_raw[df_m15_raw.index >= max(df_m15_raw.index[0], df_dxy_m15.index[0])].copy()
dxy_al = pd.merge_asof(
    pd.DataFrame({"time": df_m15.index}).sort_values("time"),
    df_dxy_m15.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

b_all, fcols, zb_all, zs_all, atr_all = eng_audit.extract_ref27_ref28_features(
    df_m15, df_h1=df_h1_raw, df_h4=df_h4_raw,
    df_dxy=dxy_al, df_dxy_h1=df_dxy_h1, df_dxy_h4=df_dxy_h4
)
mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
b = b_all.iloc[mid24_i:].copy()
n_total = len(b)
H_MAX = 48
oo_i = n_total - 5000 - H_MAX
tr_oos = np.arange(0, oo_i - 96)
te_oos = np.arange(oo_i, oo_i + 5000)

assert len(np.intersect1d(tr_oos, te_oos)) == 0
assert tr_oos.max() == oo_i - 97
print(f"  Total bars (>=2024-07-01): {n_total}")
print(f"  Train range : {b.index[tr_oos[0]]} .. {b.index[tr_oos[-1]]} ({len(tr_oos)} bars)")
print(f"  Purge gap   : {oo_i - 1 - tr_oos[-1]} bars")
print(f"  OOS range   : {b.index[te_oos[0]]} .. {b.index[te_oos[-1]]} ({len(te_oos)} bars)")

df_oos = b.iloc[te_oos].copy()
df_prices_ext = b.iloc[oo_i:n_total].copy()
X_oos = df_oos[fcols].values.astype(float)
gk_oos = df_oos["GK_Vol_Ratio"].values.astype(float)

clf_oos_eval = joblib.load(oos_eval_path)
p_eval = clf_oos_eval.predict_proba(X_oos)

pred_csv = pd.read_csv(os.path.join(AUDIT_DIR, "OOS_5000_PREDIKSI_DAN_TRANSAKSI_REF27.csv"))
diff_buy = np.max(np.abs(p_eval[:, 1] - pred_csv["proba_buy"].values))
diff_sell = np.max(np.abs(p_eval[:, 2] - pred_csv["proba_sell"].values))
print(f"  Max abs diff vs Paper CSV proba_buy={diff_buy:.2e}, proba_sell={diff_sell:.2e}")

def sim_audit(p3, mg, gk, sl_mode="dynamic_paper", sl_val=16.0, tp_val=20.0, rr=2.0, conv="B", friction=0.35):
    p_buy, p_sell = p3[:, 1], p3[:, 2]
    sig = np.where((p_buy - p_sell >= mg) & (gk_oos >= gk), 1,
          np.where((p_sell - p_buy >= mg) & (gk_oos >= gk), -1, 0))
    zb_oos = zb_all[mid24_i:][te_oos]
    zs_oos = zs_all[mid24_i:][te_oos]
    atr_oos = atr_all[mid24_i:][te_oos]
    tb_oos = np.maximum(zb_oos * rr, atr_oos)
    ts_oos = np.maximum(zs_oos * rr, atr_oos)
    c_ext = df_prices_ext["close"].values
    h_ext = df_prices_ext["high"].values
    l_ext = df_prices_ext["low"].values
    n_p = len(c_ext)
    raw = []
    i = 0
    while i < len(sig):
        s = int(sig[i])
        if s == 0:
            i += 1
            continue
        en = c_ext[i]
        if sl_mode == "dynamic_paper":
            sd = float(zb_oos[i] if s == 1 else zs_oos[i])
            td = float(tb_oos[i] if s == 1 else ts_oos[i])
        elif sl_mode == "fixed":
            sd, td = sl_val, tp_val
        else: # PRO dynamic RR
            sd = float(zb_oos[i] if s == 1 else zs_oos[i])
            td = float(sd * rr)
        ex = min(i + 48, n_p - 1)
        rp = (c_ext[ex] - en) if s == 1 else (en - c_ext[ex])
        for j in range(i + 1, min(i + 49, n_p)):
            if s == 1:
                if l_ext[j] <= en - sd: rp = -sd; ex = j; break
                if h_ext[j] >= en + td: rp = td; ex = j; break
            else:
                if h_ext[j] >= en + sd: rp = -sd; ex = j; break
                if l_ext[j] <= en - td: rp = td; ex = j; break
        raw.append(rp - friction)
        i = (ex + 1) if conv == "A" else ex
    arr = np.array(raw)
    w = int(np.sum(arr > 0)); l = int(np.sum(arr <= 0))
    gw = float(np.sum(arr[arr > 0])); gl = float(np.abs(np.sum(arr[arr <= 0])))
    eq = np.cumsum(arr)
    dd = float(np.max(np.maximum.accumulate(np.insert(eq, 0, 0.0)) - np.insert(eq, 0, 0.0))) if len(arr) else 0.0
    return dict(n=len(arr), w=w, l=l, wr=round(100*w/len(arr), 2) if len(arr) else 0,
                pnl=round(float(np.sum(arr)), 2), pf=round(gw/max(gl, 1e-9), 2), dd=round(dd, 2))

print("\n=== [4] PAPER SKRIPSI EXACT REPRODUCTION (ZERO LEAKAGE) ===")
print("  REF-27 Konvensi B (Canonical Paper):", sim_audit(p_eval, 0.08, 0.85, "dynamic_paper", conv="B"))
print("  REF-27 Konvensi A (Sensitivity)    :", sim_audit(p_eval, 0.08, 0.85, "dynamic_paper", conv="A"))

print("\n=== [5] SIDE-BY-SIDE PROOF: ZERO-LEAKAGE (_oos_eval.pkl) vs FULL_TR LEAKED (model_m15_skripsi_v27.pkl & pro_v27.pkl) ===")
m_skripsi_full = joblib.load(os.path.join(BASE_DIR, "model_m15_skripsi_v27.pkl"))
m_pro_full     = joblib.load(os.path.join(BASE_DIR, "model_m15_pro_v27.pkl"))
print("  model_m15_skripsi_v27.pkl metadata end:", m_skripsi_full.metadata["dataset"]["end"], "| train note: full_tr!")
print("  model_m15_pro_v27.pkl     metadata end:", m_pro_full.metadata["dataset"]["end"], "| train note: full_tr!")

p_skripsi_full = m_skripsi_full.predict_proba(X_oos)
p_pro_full     = m_pro_full.predict_proba(X_oos)

configs = [
    ("Skripsi Loosened (mg 0.08, gk 0.70, Dyn)", 0.08, 0.70, "dynamic_paper", 16.0, 20.0, 2.0),
    ("Skripsi Fixed $16/$20 (mg 0.05, gk 0.70)", 0.05, 0.70, "fixed",         16.0, 20.0, 2.0),
    ("PRO V27 Alpha (mg 0.07, gk 0.00, RR 2.2)", 0.07, 0.00, "pro_dyn",       16.0, 20.0, 2.2),
]
for label, mg, gk, mode, sv, tv, rr in configs:
    r_clean = sim_audit(p_eval, mg, gk, mode, sv, tv, rr, conv="A")
    r_leak_sk = sim_audit(p_skripsi_full, mg, gk, mode, sv, tv, rr, conv="A")
    r_leak_pr = sim_audit(p_pro_full, mg, gk, mode, sv, tv, rr, conv="A")
    print(f"  [{label}]")
    print(f"     ZERO-LEAK (_oos_eval.pkl)   : {r_clean}")
    print(f"     LEAKED (skripsi_v27.pkl)    : {r_leak_sk}")
    print(f"     LEAKED (pro_v27.pkl)        : {r_leak_pr}")
