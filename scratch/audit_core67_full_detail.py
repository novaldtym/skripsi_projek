# -*- coding: utf-8 -*-
"""
Full Audit of Core-67F (1-Model 3-Class Softmax LightGBM):
  1. Exact 67 feature inventory grouped cleanly into domains (matching thesis title).
  2. Full Bab IV Benchmark on 20K OOS: Dummy, Random Forest, XGBoost, LGBM Baseline, LGBM Tuned (Core-67F).
  3. Core-67F (3-Class) Friction $1.00 stress + Core-67F (Dual Binary) comparison vs PRO-V30-117F.
"""
import sys, time, warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import MetaTrader5 as mt5
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from xgboost import XGBClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.dummy import DummyClassifier
from sklearn.metrics import roc_auc_score, f1_score, log_loss, accuracy_score

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
import real_macro_pipeline as rmp
import ref29_pro_engine as r29
import ref30_pro_engine as r30
from scratch.design_and_benchmark_v30 import fetch_rates, make_bin_labels, mc_bootstrap, P_LGBM_M, P_BIN, H_MAX
from scratch.explain_dual_binary_mechanism import make_3class_b1
from scratch.test_lean_3class_thesis import sim_3class_full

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

    aug30_i  = b.index.get_indexer([pd.Timestamp("2026-08-30 22:30:00")], method="bfill")[0]
    sep06_i  = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
    unseen_i = b.index.get_indexer([pd.Timestamp("2026-11-20 11:15:00")], method="bfill")[0]
    folds = [("F1", sep06_i-15000, sep06_i-10000), ("F2", sep06_i-10000, sep06_i-5000), ("F3", sep06_i-5000, sep06_i), ("F4", sep06_i, sep06_i+5000)]

    core_67 = [c for c in list(dict.fromkeys(
        [x for x in rmp.FEATS_SKRIPSI_65 if x not in r29.JUNK_DROP_FEATURES and "DXY" not in x]
        + r29.NEW_DXY_12_COLS
        + ["GK_Vol_Ratio", "VarRatio_4_16", "MTF_Trend_Align", "HTF_H4_H1_Concordance", "VWAP_Session_Z", "Dist_PDH", "Dist_PDL", "ATR_Pct"]
    )) if c in b.columns]

    # 1. Exact domain breakdown of Core-67F
    dxy_cols = [c for c in core_67 if "DXY" in c and not c.startswith("Macro_")]
    mtf_cols = [c for c in core_67 if any(k in c for k in ["H1_", "H4_", "MTF_", "HTF_", "Weekly_", "24H_", "Dist_PDH", "Dist_PDL"])]
    mak_cols = [c for c in core_67 if any(k in c for k in ["Macro_", "GK_", "VarRatio", "Hour_", "Day_", "VWAP_"])]
    m15_cols = [c for c in core_67 if c not in set(dxy_cols + mtf_cols + mak_cols)]

    print(f"=== [1] INVENTARIS LENGKAP CORE-67F ({len(core_67)} FITUR) ===", flush=True)
    print(f"  1. Mikrostruktur M15, SMC, & Momentum ({len(m15_cols)}F): {m15_cols}", flush=True)
    print(f"  2. Multi-Timeframe H1/H4 & Rentang ({len(mtf_cols)}F): {mtf_cols}", flush=True)
    print(f"  3. Intermarket DXY Kausal ({len(dxy_cols)}F): {dxy_cols}", flush=True)
    print(f"  4. Makroekonomi, Volatilitas GK, & Sesi ({len(mak_cols)}F): {mak_cols}", flush=True)

    tb_b1 = np.maximum(sb_b1 * 1.5, atr_u); ts_b1 = np.maximum(ss_b1 * 1.5, atr_u)
    y3 = make_3class_b1(cl, hi, lo, sb_b1, ss_b1, tb_b1, ts_b1)
    yb, ys = make_bin_labels(cl, hi, lo, sb_b1, ss_b1, tb_b1, ts_b1)
    X67 = b[core_67].values.astype(float)

    # 2. Full Bab IV Benchmark on Core-67F (20K OOS)
    print("\n=== [2] BENCHMARK BAB IV MODEL PEMBANDING PADA CORE-67F (20K OOS, 4 FOLD) ===", flush=True)
    models = {
        "1. Dummy (Prior)": lambda: DummyClassifier(strategy="prior"),
        "2. Random Forest (120 Trees)": lambda: RandomForestClassifier(n_estimators=120, max_depth=7, min_samples_leaf=40, random_state=42, n_jobs=-1),
        "3. XGBoost (Depth 4, Hist)": lambda: XGBClassifier(n_estimators=220, max_depth=4, learning_rate=0.025, subsample=0.8, colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, tree_method="hist", eval_metric="mlogloss", random_state=42, n_jobs=-1),
        "4. LightGBM Baseline (Default)": lambda: LGBMClassifier(objective="multiclass", num_class=3, random_state=42, n_jobs=-1, verbose=-1),
        "5. LightGBM Tuned Core-67F (Usulan)": lambda: LGBMClassifier(**P_LGBM_M),
    }

    r_tuned = None
    for mname, mfn in models.items():
        t_m = time.time()
        i_l, pb_l, ps_l, p3_l, y_l, fp = [], [], [], [], [], []
        for fn, fs, fe in folds:
            tr = np.arange(0, fs - 96); te = np.arange(fs, fe)
            clf = mfn().fit(X67[tr], y3[tr])
            pr = clf.predict_proba(X67[te])
            i_l.append(te); pb_l.append(pr[:, 1]); ps_l.append(pr[:, 2]); p3_l.append(pr); y_l.append(y3[te])
            rf = sim_3class_full(te, pr[:, 1], pr[:, 2], cl, hi, lo, hi_sh, lo_sh, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index)
            fp.append(rf["PnL"])

        i20 = np.concatenate(i_l); pb20 = np.concatenate(pb_l); ps20 = np.concatenate(ps_l)
        p3_20 = np.vstack(p3_l); y20 = np.concatenate(y_l)
        msk = np.isin(y20, [1, 2])
        acc = accuracy_score(y20, np.argmax(p3_20, axis=1)) * 100.0
        f1m = f1_score(y20, np.argmax(p3_20, axis=1), average="macro") * 100.0
        ovr = roc_auc_score(y20, p3_20, multi_class="ovr")
        dauc = roc_auc_score((y20[msk] == 1).astype(int), pb20[msk] / np.maximum(pb20[msk] + ps20[msk], 1e-9))
        ll = log_loss(y20, p3_20)
        r20 = sim_3class_full(i20, pb20, ps20, cl, hi, lo, hi_sh, lo_sh, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index)
        print(f"  {mname:36s} | Acc={acc:5.2f}% F1={f1m:5.2f}% OvR={ovr:.4f} DirAUC={dauc:.4f} LL={ll:.4f} | Tr={r20['Tr']:4d} WR={r20['WR']:5.2f}% PnL=${r20['PnL']:+8.2f} PF={r20['PF']:4.2f} DD=${r20['DD']:6.2f} MaxL={r20['MaxL']:2d}x ({time.time()-t_m:.1f}s)", flush=True)
        if "Usulan" in mname:
            r_tuned = (i20, pb20, ps20, r20)

    # 3. Top-10 Normalized Feature Gain + Friction $1.00 + Dual Binary 67F check
    clf_f4 = LGBMClassifier(**P_LGBM_M).fit(X67[np.arange(0, folds[-1][1]-96)], y3[np.arange(0, folds[-1][1]-96)])
    imp = clf_f4.booster_.feature_importance(importance_type="gain")
    pct = 100.0 * imp / max(imp.sum(), 1e-9)
    top10 = np.argsort(pct)[::-1][:10]
    print("\n=== [3] TOP-10 FEATURE GAIN CORE-67F (FOLD 4) ===", flush=True)
    for rk, k in enumerate(top10, 1):
        print(f"  #{rk:2d} {core_67[k]:24s}: {pct[k]:.2f}%", flush=True)

    # Friction $1.00 for Core-67F (3-Class)
    i20, pb20, ps20, r20 = r_tuned
    nets_f1 = r20["nets"] - 0.65  # original friction=0.35 -> total 1.00
    gw1 = float(nets_f1[nets_f1 > 0].sum()); gl1 = float(-nets_f1[nets_f1 <= 0].sum())
    print(f"\n=== [4] STRESS FRICTION $1.00 CORE-67F (3-CLASS) ===", flush=True)
    print(f"  Friction $1.00/tr: PnL=${nets_f1.sum():+.2f} | PF={gw1/max(gl1,1e-9):.2f}", flush=True)

    # Dual Binary 67F comparison (to see if 67F Dual Binary beats or trails 67F 3-Class & PRO-V30-117F)
    i_l, pb_l, ps_l, fp = [], [], [], []
    preds_db = {}
    for fn, fs, fe in folds:
        tr = np.arange(0, fs - 96); te = np.arange(fs, fe)
        cb = LGBMClassifier(**P_BIN).fit(X67[tr], yb[tr]); cs = LGBMClassifier(**P_BIN).fit(X67[tr], ys[tr])
        pb = cb.predict_proba(X67[te])[:, 1]; ps = cs.predict_proba(X67[te])[:, 1]
        i_l.append(te); pb_l.append(pb); ps_l.append(ps)
        fp.append(sim_3class_full(te, pb, ps, cl, hi, lo, hi_sh, lo_sh, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index)["PnL"])
        if fn == "F4":
            wu = np.arange(unseen_i, len(b) - 1)
            preds_db["Unseen"] = (wu, cb.predict_proba(X67[wu])[:, 1], cs.predict_proba(X67[wu])[:, 1])
    trp = np.arange(0, aug30_i - 96); wp = np.arange(aug30_i, aug30_i + 5000)
    cbp = LGBMClassifier(**P_BIN).fit(X67[trp], yb[trp]); csp = LGBMClassifier(**P_BIN).fit(X67[trp], ys[trp])
    r_db20 = sim_3class_full(np.concatenate(i_l), np.concatenate(pb_l), np.concatenate(ps_l), cl, hi, lo, hi_sh, lo_sh, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index)
    r_dbp  = sim_3class_full(wp, cbp.predict_proba(X67[wp])[:, 1], csp.predict_proba(X67[wp])[:, 1], cl, hi, lo, hi_sh, lo_sh, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index)
    r_dbu  = sim_3class_full(*preds_db["Unseen"], cl, hi, lo, hi_sh, lo_sh, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index)
    r_dbw  = sim_3class_full(np.concatenate(i_l), np.concatenate(pb_l), np.concatenate(ps_l), cl, hi, lo, hi_sh, lo_sh, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index, use_wick_shock=True)
    mc_db  = mc_bootstrap(r_db20["nets"])
    print(f"\n=== [5] CORE-67F JIKA DUAL BINARY (2x2-CLASS) VS 3-CLASS & PRO-V30-117F ===", flush=True)
    print(f"  Dual Binary 67F | 20K: Tr={r_db20['Tr']} WR={r_db20['WR']}% PnL=${r_db20['PnL']:+.2f} PF={r_db20['PF']} DD=${r_db20['DD']:.2f} MaxL={r_db20['MaxL']}x WinM={r_db20['WinM']} Folds={[round(x,0) for x in fp]}", flush=True)
    print(f"                  | Pap=${r_dbp['PnL']:+.2f} (PF {r_dbp['PF']}) | Uns=${r_dbu['PnL']:+.2f} | Wick=${r_dbw['PnL']:+.2f} | MC(WinQtr={mc_db['WinQtr']}%, Ruin500={mc_db['Ruin500']}%)", flush=True)
    print(f"\nDone in {time.time()-t0:.1f}s.", flush=True)

if __name__ == "__main__":
    main()
