# -*- coding: utf-8 -*-
r"""
Re-eksekusi Master Eksperimen Terkunci REF-31 (Tahap 1 & Tahap 2):
  - Frozen Snapshot Pool: 2024-07-01 00:00:00 .. 2026-11-26 15:45:00 (M15, H1, H4, DXY)
  - Simulasi DSS Kausal Ketat (Sim C Resmi): Entry = Open[t+1], Biaya = Spread_Aktual[t+1]*0.001 + $0.20 Slippage
  - Sekaligus menyertakan referensi Sim A (Close[t] + $0.35) & Sim B (Open[t+1] + $0.35) untuk transparansi paritas
  - Pre-split Chronological Tuning Validation (di dalam 51.526 bar latih sebelum OOS)
  - Perbandingan 97F vs 67F pada kondisi identik
  - Controlled Permutation Null Test N=5.000 pada timestamp sinyal identik
  - Real Tree Trace dari model_skripsi_ref31_canonical_5k.pkl pada 2026-11-04 08:15:00
  - Menyimpan seluruh hasil terkunci ke scratch/locked_audit_results.json untuk disinkronkan ke DOCX, Excel, & ZIP.
"""
import os
import sys
import time
import json
import warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import joblib
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
from xgboost import XGBClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.dummy import DummyClassifier
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score, log_loss, confusion_matrix

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
import ref29_pro_engine as r29
import ref31_engine as r31
from scratch.design_and_benchmark_v30 import fetch_rates, mc_bootstrap, P_LGBM_M, H_MAX
from scratch.explain_dual_binary_mechanism import make_3class_b1
from scratch.audit_tahap1_diagnose import sim_dss


def eval_trade_pnl_sim_c(g_i, s, op, cl, hi, lo, sp_pts, sb, ss, atr_u, vr, mtf, gk, diff_abs=0.06, slip=0.20):
    sd = float(sb[g_i] if s == 1 else ss[g_i])
    tp_base = max(sd * 1.5, float(atr_u[g_i]))
    td = tp_base
    aligned = (s == 1 and mtf[g_i] > 0) or (s == -1 and mtf[g_i] < 0)
    if vr[g_i] >= 1.05 and aligned and diff_abs >= 0.08:
        td = max(tp_base, sd * 1.65)
    elif gk[g_i] < 0.70 and not aligned:
        td = min(tp_base, sd * 1.25)
    en_idx = g_i + 1
    en = float(op[en_idx])
    ex = min(g_i + H_MAX, len(cl) - 1)
    rp = (float(cl[ex]) - en) if s == 1 else (en - float(cl[ex]))
    for j in range(g_i + 1, min(g_i + H_MAX + 1, len(cl))):
        fav = (float(hi[j]) - en) if s == 1 else (en - float(lo[j]))
        adv = (float(lo[j]) - en) if s == 1 else (en - float(hi[j]))
        if adv <= -sd:
            rp = -sd; break
        if fav >= td:
            rp = td; break
    cost = float(sp_pts[en_idx]) * 0.001 + slip
    return rp - cost


def trace_tree(tree_node, x_row, feat_names):
    path = []
    node = tree_node
    while "leaf_value" not in node:
        f_idx = int(node["split_feature"])
        thr = float(node["threshold"])
        val = float(x_row[f_idx])
        go_left = (val <= thr) if not np.isnan(val) else bool(node.get("default_left", True))
        path.append(f"{feat_names[f_idx]} ({val:.4f}) {'<=' if go_left else '>'} {thr:.4f}")
        node = node["left_child"] if go_left else node["right_child"]
    return float(node["leaf_value"]), path


def main():
    t0 = time.time()
    ok = mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe") or mt5.initialize()
    assert ok
    for s in ["XAUUSD", "DXY"]:
        mt5.symbol_select(s, True)
    m_m15 = fetch_rates("XAUUSD", mt5.TIMEFRAME_M15, 75000)
    m_h1 = fetch_rates("XAUUSD", mt5.TIMEFRAME_H1, 35000)
    m_h4 = fetch_rates("XAUUSD", mt5.TIMEFRAME_H4, 12000)
    m_dm15 = fetch_rates("DXY", mt5.TIMEFRAME_M15, 75000)
    m_dh1 = fetch_rates("DXY", mt5.TIMEFRAME_H1, 35000)
    m_dh4 = fetch_rates("DXY", mt5.TIMEFRAME_H4, 12000)
    mt5.shutdown()

    # Freeze exact pool up to 2026-11-26 15:45:00
    end_ts = pd.Timestamp("2026-11-26 15:45:00")
    df_m15 = m_m15[m_m15.index <= end_ts].copy()
    df_m15 = df_m15[df_m15.index >= max(df_m15.index[0], m_dm15.index[0])]
    dxy_al = pd.merge_asof(
        pd.DataFrame({"time": df_m15.index}).sort_values("time"),
        m_dm15.rename_axis("dt").reset_index().sort_values("dt"),
        left_on="time", right_on="dt", direction="backward",
    ).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

    b_all, f67, sb_all, ss_all, atr_all = r31.extract_ref31_67_features(
        df_m15, df_h1=m_h1, df_h4=m_h4, df_dxy=dxy_al, df_dxy_h1=m_dh1, df_dxy_h4=m_dh4
    )
    std_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01 00:00:00")], method="bfill")[0]
    b = b_all.iloc[std_i:].copy()
    df_sub = df_m15.iloc[std_i:].copy()
    sb_b1 = sb_all[std_i:].astype(float)
    ss_b1 = ss_all[std_i:].astype(float)
    atr_u = atr_all[std_i:].astype(float)
    cl = b["close"].values.astype(float); op = b["open"].values.astype(float)
    hi = b["high"].values.astype(float); lo = b["low"].values.astype(float)
    sp = df_sub["spread"].values.astype(float)
    vr = b["VarRatio_4_16"].values.astype(float)
    mtf = b["MTF_Trend_Align"].values.astype(float)
    gk = b["GK_Vol_Ratio"].values.astype(float)
    tb_b1 = np.maximum(sb_b1 * 1.5, atr_u)
    ts_b1 = np.maximum(ss_b1 * 1.5, atr_u)
    y3 = make_3class_b1(cl, hi, lo, sb_b1, ss_b1, tb_b1, ts_b1)
    X67 = b[f67].values.astype(float)

    sep06_i = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
    fs4, fe4 = sep06_i, sep06_i + 5000
    tr4 = np.arange(0, fs4 - 96)
    te4 = np.arange(fs4, fe4)
    n_snap = fe4 + 48
    un_after_oos = np.arange(fe4, len(b))        # 387 bars (2026-11-20 11:15 .. 2026-11-26 15:45)
    un_after_buf = np.arange(n_snap, len(b))     # 339 bars (2026-11-23 00:15 .. 2026-11-26 15:45)

    # 1. Pre-split chronological tuning validation (train 0..41429, purge 96, val 41526..51525)
    tr_val = np.arange(0, len(tr4) - 10096)
    va_val = np.arange(len(tr4) - 10000, len(tr4))
    clf_base_pv = LGBMClassifier(objective="multiclass", num_class=3, random_state=42, n_jobs=-1, verbose=-1).fit(X67[tr_val], y3[tr_val])
    clf_tune_pv = LGBMClassifier(**P_LGBM_M).fit(X67[tr_val], y3[tr_val])
    pr_b_pv = clf_base_pv.predict_proba(X67[va_val])
    pr_t_pv = clf_tune_pv.predict_proba(X67[va_val])
    oh_pv = np.eye(3)[y3[va_val]]
    presplit_val = {
        "train_n": len(tr_val), "purge_n": 96, "val_n": len(va_val),
        "val_range": f"{b.index[va_val[0]]} .. {b.index[va_val[-1]]}",
        "baseline_ll": round(log_loss(y3[va_val], pr_b_pv), 4),
        "baseline_brier": round(float(np.mean(np.sum((pr_b_pv - oh_pv) ** 2, axis=1))), 4),
        "baseline_ovr": round(roc_auc_score(y3[va_val], pr_b_pv, multi_class="ovr"), 4),
        "tuned_ll": round(log_loss(y3[va_val], pr_t_pv), 4),
        "tuned_brier": round(float(np.mean(np.sum((pr_t_pv - oh_pv) ** 2, axis=1))), 4),
        "tuned_ovr": round(roc_auc_score(y3[va_val], pr_t_pv, multi_class="ovr"), 4),
    }
    print("[PRE-SPLIT TUNING VAL]:", presplit_val)

    # 2. Benchmark 5K (Sim C resmi + Sim A ref) + 97F
    b97, f97, _, _, _ = r29.extract_ref27_ref28_features(
        df_m15, df_h1=m_h1, df_h4=m_h4, df_dxy=dxy_al, df_dxy_h1=m_dh1, df_dxy_h4=m_dh4
    )
    X97 = b97.iloc[std_i:][f97].values.astype(float)

    mdl_defs = [
        ("Dummy (Prior)", DummyClassifier(strategy="prior"), X67),
        ("Random Forest (120 Trees)", RandomForestClassifier(n_estimators=120, max_depth=7, min_samples_leaf=40, random_state=42, n_jobs=-1), X67),
        ("XGBoost (Depth 4, Hist)", XGBClassifier(n_estimators=220, max_depth=4, learning_rate=0.025, subsample=0.8, colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, tree_method="hist", eval_metric="mlogloss", random_state=42, n_jobs=-1), X67),
        ("LightGBM Baseline (Default)", LGBMClassifier(objective="multiclass", num_class=3, random_state=42, n_jobs=-1, verbose=-1), X67),
        ("LightGBM Tuned (97F Lama)", LGBMClassifier(**P_LGBM_M), X97),
        ("LightGBM Tuned REF-31 (67F)", LGBMClassifier(**P_LGBM_M), X67),
    ]
    bench = []
    msk5 = np.isin(y3[te4], [1, 2])
    oh5 = np.eye(3)[y3[te4]]
    clf67 = None; pr5_67 = None
    for nm, obj, Xm in mdl_defs:
        ts_s = time.time()
        c = obj.fit(Xm[tr4], y3[tr4])
        dt_s = round(time.time() - ts_s, 2)
        pr = c.predict_proba(Xm[te4])
        yp = np.argmax(pr, axis=1)
        rc = sim_dss(te4, pr[:, 1], pr[:, 2], op, cl, hi, lo, sp, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index, entry_mode="next_open", friction_mode="spread_plus_slip")
        ra = sim_dss(te4, pr[:, 1], pr[:, 2], op, cl, hi, lo, sp, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index, entry_mode="close", friction_mode="fixed_035")
        bench.append({
            "model": nm, "time_s": dt_s,
            "acc": round(accuracy_score(y3[te4], yp) * 100, 2),
            "f1": round(f1_score(y3[te4], yp, average="macro") * 100, 2),
            "ovr_auc": round(roc_auc_score(y3[te4], pr, multi_class="ovr"), 4),
            "dir_auc": round(roc_auc_score((y3[te4][msk5] == 1).astype(int), pr[msk5, 1] / np.maximum(pr[msk5, 1] + pr[msk5, 2], 1e-9)), 4),
            "logloss": round(log_loss(y3[te4], pr), 4),
            "brier": round(float(np.mean(np.sum((pr - oh5) ** 2, axis=1))), 4),
            "simC": {k: rc[k] for k in ["Tr", "WR", "PnL", "PF", "DD", "MaxL"]},
            "simA": {k: ra[k] for k in ["Tr", "WR", "PnL", "PF", "DD", "MaxL"]},
        })
        if "REF-31 (67F)" in nm:
            clf67 = c; pr5_67 = pr
    print("[BENCHMARK 5K]:")
    for row in bench:
        print(" ", row)

    # 3. 20K WFA & Monthly under Sim C
    folds = [("Fold_1", sep06_i - 15000, sep06_i - 10000), ("Fold_2", sep06_i - 10000, sep06_i - 5000),
             ("Fold_3", sep06_i - 5000, sep06_i), ("Fold_4_Canonical5K", sep06_i, sep06_i + 5000)]
    i_l, pb_l, ps_l, fold_res = [], [], [], []
    for fn, fs, fe in folds:
        trf = np.arange(0, fs - 96); tef = np.arange(fs, fe)
        prf = LGBMClassifier(**P_LGBM_M).fit(X67[trf], y3[trf]).predict_proba(X67[tef])
        rcf = sim_dss(tef, prf[:, 1], prf[:, 2], op, cl, hi, lo, sp, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index, entry_mode="next_open", friction_mode="spread_plus_slip")
        fold_res.append({"fold": fn, "start": str(b.index[fs]), "end": str(b.index[fe - 1]), "Tr": rcf["Tr"], "WR": rcf["WR"], "PnL": rcf["PnL"], "PF": rcf["PF"], "DD": rcf["DD"], "MaxL": rcf["MaxL"]})
        i_l.append(tef); pb_l.append(prf[:, 1]); ps_l.append(prf[:, 2])
    i20, pb20, ps20 = np.concatenate(i_l), np.concatenate(pb_l), np.concatenate(ps_l)
    r20c = sim_dss(i20, pb20, ps20, op, cl, hi, lo, sp, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index, entry_mode="next_open", friction_mode="spread_plus_slip")
    mo20 = r20c["df"].groupby("ym").agg(tr=("net", "count"), wr=("net", lambda s: round(100 * np.mean(s > 0), 2)), pnl=("net", lambda s: round(float(s.sum()), 2))).reset_index()
    print(f"[20K WFA Sim C]: Tr={r20c['Tr']} WR={r20c['WR']}% PnL=${r20c['PnL']:+.2f} PF={r20c['PF']} DD=${r20c['DD']:.2f} MaxL={r20c['MaxL']}x | WinMonths={int((mo20['pnl']>0).sum())}/{len(mo20)}")
    print("  Folds:", fold_res)
    print("  Months:", mo20.to_dict(orient="records"))

    # 4. Selective Gate Sweep under Sim C (5K & 20K)
    gate_res = []
    for lbl, em_v, p_v in [
        ("Tanpa Gate (em>=0.00, p>=0.00)", 0.00, 0.00),
        ("Gate Longgar (em>=0.03, p>=0.33)", 0.03, 0.33),
        ("REF-31 Resmi (em>=0.05, p>=0.36/0.35)", 0.05, 0.36),
        ("Gate Ketat (em>=0.08, p>=0.38)", 0.08, 0.38),
        ("Gate Ekstrem (em>=0.12, p>=0.40)", 0.12, 0.40),
    ]:
        ts_v = p_v - 0.01 if p_v == 0.36 else p_v
        cov5 = int(np.sum(((pr5_67[:, 1] - pr5_67[:, 2] >= em_v) & (pr5_67[:, 1] >= p_v)) | ((pr5_67[:, 2] - pr5_67[:, 1] >= em_v) & (pr5_67[:, 2] >= ts_v))))
        r5g = sim_dss(te4, pr5_67[:, 1], pr5_67[:, 2], op, cl, hi, lo, sp, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index, entry_mode="next_open", friction_mode="spread_plus_slip", em=em_v, tb=p_v, ts=ts_v)
        r20g = sim_dss(i20, pb20, ps20, op, cl, hi, lo, sp, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index, entry_mode="next_open", friction_mode="spread_plus_slip", em=em_v, tb=p_v, ts=ts_v)
        gate_res.append({"lbl": lbl, "cov5": cov5, "cov5_pct": round(100 * cov5 / 5000, 1),
                         "5k": {k: r5g[k] for k in ["Tr", "WR", "PnL", "PF", "DD"]},
                         "20k": {k: r20g[k] for k in ["Tr", "WR", "PnL", "PF", "DD", "MaxL"]}})
    print("[GATE SWEEP Sim C]:", gate_res)

    # 5. LODO Ablation on BOTH 5K & 20K under Sim C
    dom_mtf = [c for c in f67 if any(k in c for k in ["H1_", "H4_", "MTF_", "HTF_", "Weekly_", "24H_", "Dist_PDH", "Dist_PDL"])]
    dom_dxy = [c for c in f67 if "DXY" in c and not c.startswith("Macro_")]
    dom_mac = [c for c in f67 if any(k in c for k in ["Macro_", "GK_", "VarRatio", "Hour_", "Day_", "VWAP_"])]
    dom_m15 = [c for c in f67 if c not in set(dom_mtf + dom_dxy + dom_mac)]
    lodo_res = []
    for dn, dr in [("All_Features (67F)", []), ("Tanpa Pilar DXY (55F)", dom_dxy), ("Tanpa Pilar MTF & Rentang (52F)", dom_mtf), ("Tanpa Pilar Makro & Sesi (57F)", dom_mac), ("Tanpa Pilar M15 & SMC (35F)", dom_m15)]:
        sub = [c for c in f67 if c not in set(dr)]
        Xm = b[sub].values.astype(float)
        ca = LGBMClassifier(**P_LGBM_M).fit(Xm[tr4], y3[tr4])
        pra = ca.predict_proba(Xm[te4])
        r5a = sim_dss(te4, pra[:, 1], pra[:, 2], op, cl, hi, lo, sp, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index, entry_mode="next_open", friction_mode="spread_plus_slip")
        # 20K WFA for EVERY LODO variant including 35F
        i_a, pb_a, ps_a = [], [], []
        for _, fs, fe in folds:
            pa_f = LGBMClassifier(**P_LGBM_M).fit(Xm[np.arange(0, fs - 96)], y3[np.arange(0, fs - 96)]).predict_proba(Xm[np.arange(fs, fe)])
            i_a.append(np.arange(fs, fe)); pb_a.append(pa_f[:, 1]); ps_a.append(pa_f[:, 2])
        r20a = sim_dss(np.concatenate(i_a), np.concatenate(pb_a), np.concatenate(ps_a), op, cl, hi, lo, sp, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index, entry_mode="next_open", friction_mode="spread_plus_slip")
        moa = r20a["df"].groupby("ym")["net"].sum()
        lodo_res.append({
            "variant": dn, "n_feat": len(sub),
            "5k_ovr": round(roc_auc_score(y3[te4], pra, multi_class="ovr"), 4),
            "5k_f1": round(f1_score(y3[te4], np.argmax(pra, axis=1), average="macro") * 100, 2),
            "5k_ll": round(log_loss(y3[te4], pra), 4),
            "5k": {k: r5a[k] for k in ["Tr", "WR", "PnL", "PF", "DD"]},
            "20k": {**{k: r20a[k] for k in ["Tr", "WR", "PnL", "PF", "DD", "MaxL"]}, "win_m": f"{int((moa>0).sum())}/{len(moa)}"},
        })
    print("[LODO 5K & 20K Sim C]:", lodo_res)

    # 6. Controlled Permutation Null Test (N=5,000) under Sim C at identical timestamps
    df_t20 = r20c["df"]
    sig_idx = df_t20["signal_idx"].values.astype(int)
    orig_dirs = np.where(df_t20["dir"].values == "BUY", 1, -1)
    p_buy_arr = np.array([eval_trade_pnl_sim_c(g, 1, op, cl, hi, lo, sp, sb_b1, ss_b1, atr_u, vr, mtf, gk, 0.06) for g in sig_idx])
    p_sell_arr = np.array([eval_trade_pnl_sim_c(g, -1, op, cl, hi, lo, sp, sb_b1, ss_b1, atr_u, vr, mtf, gk, 0.06) for g in sig_idx])
    rng = np.random.default_rng(42)
    N_PERM = 5000
    perm_pnls = np.array([np.where(rng.permutation(orig_dirs) == 1, p_buy_arr, p_sell_arr).sum() for _ in range(N_PERM)])
    pval = round(float((np.sum(perm_pnls >= r20c["PnL"]) + 1) / (N_PERM + 1)), 5)
    ci95 = [round(float(x), 2) for x in np.percentile(perm_pnls, [2.5, 97.5])]
    beat_pct = round(100.0 * float(np.mean(perm_pnls >= r20c["PnL"])), 2)
    perm_summary = {"n_perm": N_PERM, "n_trades": len(sig_idx), "perm_mean": round(float(perm_pnls.mean()), 2), "perm_std": round(float(perm_pnls.std()), 2), "ci95": ci95, "max_perm": round(float(perm_pnls.max()), 2), "beat_pct": beat_pct, "p_value": pval}
    print("[PERMUTATION 5000 Sim C]:", perm_summary)

    # 7. Unseen BOTH definitions (387 after 5K OOS vs 339 after 48-bar buffer) under Sim C
    pr_un_387 = clf67.predict_proba(X67[un_after_oos])
    ru_387 = sim_dss(un_after_oos, pr_un_387[:, 1], pr_un_387[:, 2], op, cl, hi, lo, sp, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index, entry_mode="next_open", friction_mode="spread_plus_slip")
    pr_un_339 = clf67.predict_proba(X67[un_after_buf])
    ru_339 = sim_dss(un_after_buf, pr_un_339[:, 1], pr_un_339[:, 2], op, cl, hi, lo, sp, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index, entry_mode="next_open", friction_mode="spread_plus_slip")
    print(f"[UNSEEN Sim C] 387 bars (20-26 Nov): Tr={ru_387['Tr']} WR={ru_387['WR']}% PnL=${ru_387['PnL']:+.2f} PF={ru_387['PF']} DD=${ru_387['DD']:.2f}")
    print(f"[UNSEEN Sim C] 339 bars (23-26 Nov): Tr={ru_339['Tr']} WR={ru_339['WR']}% PnL=${ru_339['PnL']:+.2f} PF={ru_339['PF']} DD=${ru_339['DD']:.2f}")

    # 8. Stress tests (Wick Shock 1.5x, Friction $1.00, MC 10,000x) on Next-Open
    hi_sh = np.maximum(op, cl) + 1.5 * np.maximum(0.0, hi - np.maximum(op, cl))
    lo_sh = np.minimum(op, cl) - 1.5 * np.maximum(0.0, np.minimum(op, cl) - lo)
    r20_wick = sim_dss(i20, pb20, ps20, op, cl, hi_sh, lo_sh, sp, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index, entry_mode="next_open", friction_mode="spread_plus_slip")
    r20_fric = sim_dss(i20, pb20, ps20, op, cl, hi, lo, sp, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index, entry_mode="next_open", friction_mode="fixed_035")
    # Actually friction $1.00 total: slip=$0.865 -> use fixed $1.00 cleanly!
    nets_f1 = r20c["nets"] + r20c["df"]["cost_usd"].values - 1.00
    gw1 = float(nets_f1[nets_f1 > 0].sum()); gl1 = float(-nets_f1[nets_f1 <= 0].sum())
    eq1 = np.cumsum(nets_f1); pk1 = np.maximum(0.0, np.maximum.accumulate(eq1))
    mc = mc_bootstrap(r20c["nets"], start_cap=500.0)
    print(f"[STRESS Sim C] Wick1.5x: PnL=${r20_wick['PnL']:+.2f} WR={r20_wick['WR']}% PF={r20_wick['PF']} | Fric$1.00: PnL=${nets_f1.sum():+.2f} WR={100*np.mean(nets_f1>0):.2f}% PF={gw1/max(gl1,1e-9):.2f} DD=${np.max(pk1-eq1):.2f} | MC={mc}")

    # 9. REAL TREE TRACE from model_skripsi_ref31_canonical_5k.pkl on 2026-11-04 08:15:00
    can_obj = joblib.load(os.path.join(BASE_DIR, "demo_sempro", "model_skripsi_ref31_canonical_5k.pkl"))
    lgbm_c = can_obj["lgbm_clf"]
    dump = lgbm_c.booster_.dump_model()
    s_ts = pd.Timestamp("2026-11-04 08:15:00")
    s_loc = b.index.get_loc(s_ts)
    x_row = b[f67].iloc[s_loc].values.astype(float)
    raw_m = lgbm_c.booster_.predict(x_row.reshape(1, -1), raw_score=True)[0]
    soft_p = lgbm_c.predict_proba(x_row.reshape(1, -1))[0]
    # Trees 0,1,2 -> iter 0 (class 0,1,2); trees 3,4,5 -> iter 1 (class 0,1,2); trees 6,7,8 -> iter 2 (class 0,1,2)
    buy_trees = []
    for iter_i, t_idx in enumerate([1, 4, 7], 1):
        lv, path = trace_tree(dump["tree_info"][t_idx]["tree_structure"], x_row, f67)
        buy_trees.append({"iter": iter_i, "tree_index": t_idx, "leaf_val": round(lv, 6), "path": path})
    # Notice LightGBM leaf values in dump_model ALREADY include shrinkage (learning_rate), verify by summing class 1 leaves!
    sum_c1_leaves = sum(trace_tree(dump["tree_info"][ti]["tree_structure"], x_row, f67)[0] for ti in range(1, len(dump["tree_info"]), 3))
    print(f"[REAL TREE TRACE 2026-11-04 08:15] sum_c1_leaves={sum_c1_leaves:.6f} vs raw_m[1]={raw_m[1]:.6f} | raw_m={np.round(raw_m,6).tolist()} -> softmax={np.round(soft_p,6).tolist()}")
    for bt in buy_trees:
        print(" ", bt)

    out = {
        "presplit_val": presplit_val, "bench": bench, "folds_20k": fold_res,
        "wfa20k": {k: r20c[k] for k in ["Tr", "WR", "PnL", "PF", "DD", "MaxL"]},
        "mo20k": mo20.to_dict(orient="records"), "gate_sweep": gate_res, "lodo": lodo_res,
        "permutation": perm_summary,
        "unseen_387": {k: ru_387[k] for k in ["Tr", "WR", "PnL", "PF", "DD", "MaxL"]},
        "unseen_339": {k: ru_339[k] for k in ["Tr", "WR", "PnL", "PF", "DD", "MaxL"]},
        "stress": {
            "wick": {k: r20_wick[k] for k in ["Tr", "WR", "PnL", "PF", "DD"]},
            "fric1": {"PnL": round(float(nets_f1.sum()), 2), "WR": round(100 * float(np.mean(nets_f1 > 0)), 2), "PF": round(gw1 / max(gl1, 1e-9), 2), "DD": round(float(np.max(pk1 - eq1)), 2)},
            "mc": mc,
        },
        "real_trace": {
            "time": str(s_ts), "close": round(float(cl[s_loc]), 3),
            "init_bias_c1": round(float(raw_m[1] - sum_c1_leaves), 6),
            "sum_c1_leaves": round(float(sum_c1_leaves), 6),
            "raw_margins": [round(float(v), 6) for v in raw_m],
            "softmax": [round(float(v), 6) for v in soft_p],
            "buy_first3_trees": buy_trees,
        },
    }
    with open(os.path.join(BASE_DIR, "scratch", "locked_audit_results.json"), "w", encoding="utf-8") as fj:
        json.dump(out, fj, indent=2)
    print(f"Saved scratch/locked_audit_results.json in {time.time()-t0:.1f}s.")


if __name__ == "__main__":
    main()
