# -*- coding: utf-8 -*-
"""
Completes Canonical 5K OOS (te4: 06 Sep - 20 Nov 2026) tables for REF-31 (67F 1-Model 3-Class):
  - Spread Broker descriptive stats on b_sub
  - Selective Gate Sweep on Canonical 5K (te4)
  - Top-15 Feature Gain on Fold 4 (tr4)
  - LODO Ablation on Canonical 5K (te4)
  - Exact index numbers (n_train, n_purge, n_oos, n_buffer, total, exact timestamps)
"""
import sys, time, warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import MetaTrader5 as mt5
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.metrics import roc_auc_score, f1_score, log_loss, accuracy_score, brier_score_loss

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
import real_macro_pipeline as rmp
import ref29_pro_engine as r29
import ref30_pro_engine as r30
from scratch.design_and_benchmark_v30 import fetch_rates, P_LGBM_M, H_MAX
from scratch.explain_dual_binary_mechanism import make_3class_b1
from scratch.forensic_fold1_and_ref31_master import sim_trace

def main():
    t0 = time.time()
    assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
    for s in ["XAUUSD", "DXY"]: mt5.symbol_select(s, True)
    m_m15 = fetch_rates("XAUUSD", mt5.TIMEFRAME_M15, 75000)
    m_h1  = fetch_rates("XAUUSD", mt5.TIMEFRAME_H1, 35000)
    m_h4  = fetch_rates("XAUUSD", mt5.TIMEFRAME_H4, 12000)
    m_dm15 = fetch_rates("DXY", mt5.TIMEFRAME_M15, 75000)
    m_dh1  = fetch_rates("DXY", mt5.TIMEFRAME_H1, 35000)
    m_dh4  = fetch_rates("DXY", mt5.TIMEFRAME_H4, 12000)
    mt5.shutdown()

    df_m15 = m_m15[m_m15.index <= m_m15.index[-2]].copy()
    df_m15 = df_m15[df_m15.index >= max(df_m15.index[0], m_dm15.index[0])]
    dxy_al = pd.merge_asof(
        pd.DataFrame({"time": df_m15.index}).sort_values("time"),
        m_dm15.rename_axis("dt").reset_index().sort_values("dt"),
        left_on="time", right_on="dt", direction="backward",
    ).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

    b_all, f117, sb_all, ss_all, atr_all = r30.extract_ref30_117_features(
        df_m15, df_h1=m_h1, df_h4=m_h4, df_dxy=dxy_al, df_dxy_h1=m_dh1, df_dxy_h4=m_dh4
    )
    std_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
    b = b_all.iloc[std_i:].copy()
    sb_b1 = sb_all[std_i:].astype(float); ss_b1 = ss_all[std_i:].astype(float); atr_u = atr_all[std_i:].astype(float)
    vr = b["VarRatio_4_16"].values.astype(float); mtf = b["MTF_Trend_Align"].values.astype(float); gk = b["GK_Vol_Ratio"].values.astype(float)
    cl = b["close"].values.astype(float); op = b["open"].values.astype(float)
    hi = b["high"].values.astype(float); lo = b["low"].values.astype(float)
    hi_sh = np.maximum(op, cl) + 1.5 * np.maximum(0.0, hi - np.maximum(op, cl))
    lo_sh = np.minimum(op, cl) - 1.5 * np.maximum(0.0, np.minimum(op, cl) - lo)

    sep06_i = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
    fs4 = sep06_i; fe4 = sep06_i + 5000
    tr4 = np.arange(0, fs4 - 96); te4 = np.arange(fs4, fe4)

    core_67 = [c for c in list(dict.fromkeys(
        [x for x in rmp.FEATS_SKRIPSI_65 if x not in r29.JUNK_DROP_FEATURES and "DXY" not in x]
        + r29.NEW_DXY_12_COLS
        + ["GK_Vol_Ratio", "VarRatio_4_16", "MTF_Trend_Align", "HTF_H4_H1_Concordance", "VWAP_Session_Z", "Dist_PDH", "Dist_PDL", "ATR_Pct"]
    )) if c in b.columns]

    tb_b1 = np.maximum(sb_b1 * 1.5, atr_u); ts_b1 = np.maximum(ss_b1 * 1.5, atr_u)
    y3 = make_3class_b1(cl, hi, lo, sb_b1, ss_b1, tb_b1, ts_b1)
    X67 = b[core_67].values.astype(float)

    print("=== [EXACT PARTITION NUMBERS] ===", flush=True)
    print(f"  Train: idx 0..{fs4-97} (n={len(tr4)}, {b.index[0]} .. {b.index[fs4-97]})", flush=True)
    print(f"  Purge: idx {fs4-96}..{fs4-1} (n=96, {b.index[fs4-96]} .. {b.index[fs4-1]})", flush=True)
    print(f"  OOS 5K: idx {fs4}..{fe4-1} (n={len(te4)}, {b.index[fs4]} .. {b.index[fe4-1]})", flush=True)
    print(f"  Forward Buffer: idx {fe4}..{fe4+47} (n=48, {b.index[fe4]} .. {b.index[fe4+47]})", flush=True)
    print(f"  Total Canonical Snapshot = {fe4+48} bars | Full Live Closed Pool = {len(b)} bars ({b.index[0]} .. {b.index[-1]})", flush=True)

    # Spread stats
    sp = df_m15["spread"].iloc[std_i:std_i+fe4].astype(float) / 100.0  # points -> USD/oz? Check raw spread units!
    sp_raw = df_m15["spread"].iloc[std_i:std_i+fe4].astype(float)
    print(f"  Spread raw (points): Mean={sp_raw.mean():.2f} Std={sp_raw.std():.2f} Min={sp_raw.min():.2f} Max={sp_raw.max():.2f} Kurt={sp_raw.kurt():.2f} Skew={sp_raw.skew():.2f}", flush=True)

    # Train REF-31 canonical
    clf = LGBMClassifier(**P_LGBM_M).fit(X67[tr4], y3[tr4])
    pr = clf.predict_proba(X67[te4])
    pb4, ps4 = pr[:, 1], pr[:, 2]

    print("\n=== [SELECTIVE GATE SWEEP ON CANONICAL 5K OOS (te4)] ===", flush=True)
    for lbl, em_v, p_v in [
        ("Tanpa Gate (em>=0.00, p>=0.00)", 0.00, 0.00),
        ("Gate Longgar (em>=0.03, p>=0.33)", 0.03, 0.33),
        ("REF-31 Resmi (em>=0.05, p>=0.36/0.35)", 0.05, 0.36),
        ("Gate Ketat (em>=0.08, p>=0.38)", 0.08, 0.38),
        ("Gate Ekstrem (em>=0.12, p>=0.40)", 0.12, 0.40),
    ]:
        ts_v = p_v - 0.01 if p_v == 0.36 else p_v
        # Coverage = % of 5,000 bars passing gate condition before position blocking
        cov_bars = int(np.sum(((pb4 - ps4 >= em_v) & (pb4 >= p_v)) | ((ps4 - pb4 >= em_v) & (ps4 >= ts_v))))
        r5 = sim_trace(te4, pb4, ps4, cl, hi, lo, hi_sh, lo_sh, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index, em=em_v, tb=p_v, ts=ts_v)
        print(f"  {lbl:38s}: CovBars={cov_bars:4d}/5000 ({100*cov_bars/5000:5.1f}%) | Tr={r5['Tr']:3d} WR={r5['WR']:5.2f}% PnL=${r5['PnL']:+7.2f} PF={r5['PF']} DD=${r5['DD']:.2f} MaxL={r5['MaxL']}x", flush=True)

    print("\n=== [TOP-15 FEATURE GAIN REF-31 (CANONICAL TRAIN tr4)] ===", flush=True)
    imp = clf.booster_.feature_importance(importance_type="gain")
    pct = 100.0 * imp / max(imp.sum(), 1e-9)
    cum = 0.0
    for rk, k in enumerate(np.argsort(pct)[::-1][:15], 1):
        cum += pct[k]
        print(f"  #{rk:2d} {core_67[k]:26s}: {pct[k]:5.2f}% (Cum={cum:5.2f}%)", flush=True)

    print("\n=== [LODO ABLATION ON CANONICAL 5K OOS (te4)] ===", flush=True)
    doms = {
        "All_Features (67F)": [],
        "Tanpa Pilar DXY (55F)": [c for c in core_67 if "DXY" in c and not c.startswith("Macro_")],
        "Tanpa Pilar MTF_Range (54F)": [c for c in core_67 if any(k in c for k in ["H1_", "H4_", "MTF_", "HTF_", "Weekly_", "24H_", "Dist_PDH", "Dist_PDL"])],
        "Tanpa Pilar Makro_Sesi (57F)": [c for c in core_67 if any(k in c for k in ["Macro_", "GK_", "VarRatio", "Hour_", "Day_", "VWAP_"])],
        "Tanpa Pilar M15_SMC (35F)": [c for c in core_67 if not ("DXY" in c and not c.startswith("Macro_")) and not any(k in c for k in ["H1_", "H4_", "MTF_", "HTF_", "Weekly_", "24H_", "Dist_PDH", "Dist_PDL", "Macro_", "GK_", "VarRatio", "Hour_", "Day_", "VWAP_"])],
    }
    msk = np.isin(y3[te4], [1, 2])
    for dn, dr in doms.items():
        sub = [c for c in core_67 if c not in set(dr)]
        Xm = b[sub].values.astype(float)
        c_ab = LGBMClassifier(**P_LGBM_M).fit(Xm[tr4], y3[tr4])
        pra = c_ab.predict_proba(Xm[te4])
        ovr = roc_auc_score(y3[te4], pra, multi_class="ovr")
        dauc = roc_auc_score((y3[te4][msk] == 1).astype(int), pra[msk, 1] / np.maximum(pra[msk, 1] + pra[msk, 2], 1e-9))
        f1m = f1_score(y3[te4], np.argmax(pra, axis=1), average="macro") * 100.0
        ll = log_loss(y3[te4], pra)
        r5 = sim_trace(te4, pra[:, 1], pra[:, 2], cl, hi, lo, hi_sh, lo_sh, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index)
        print(f"  {dn:30s} ({len(sub):2d}F) | OvR={ovr:.4f} Dir={dauc:.4f} F1={f1m:.2f}% LL={ll:.4f} | Tr={r5['Tr']:3d} WR={r5['WR']:5.2f}% PnL=${r5['PnL']:+7.2f} PF={r5['PF']} DD=${r5['DD']:.2f}", flush=True)

    print(f"\nDone in {time.time()-t0:.1f}s.", flush=True)

if __name__ == "__main__":
    main()
