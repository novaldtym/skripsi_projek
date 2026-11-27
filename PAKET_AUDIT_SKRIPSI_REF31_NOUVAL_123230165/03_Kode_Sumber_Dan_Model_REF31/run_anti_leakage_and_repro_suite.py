# -*- coding: utf-8 -*-
r"""
Suite Reproduksibilitas Penuh & Sertifikasi Anti-Leakage Mandiri (100% Offline, Tanpa MT5).
Menggunakan data mentah XAUUSD (M15/H1/H4) & DXY (M15/H1/H4) di ../02_Data_Uji_Dan_Rekap_Performa/raw_data/
untuk mengekstrak ulang 67 fitur, memverifikasi anti-kebocoran, dan melatih ulang model REF-31.
"""
import os
import sys
import warnings
warnings.filterwarnings("ignore")

import joblib
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score, log_loss

CODE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(CODE_DIR)
DATA_DIR = os.path.join(ROOT_DIR, "02_Data_Uji_Dan_Rekap_Performa")
if CODE_DIR not in sys.path:
    sys.path.insert(0, CODE_DIR)

import ref31_engine as r31
import ref31_audit_core as ac


def main():
    print("[1/5] Memuat data mentah XAUUSD & DXY (M15/H1/H4) secara offline...")
    raw = ac.load_offline_raw_frames(DATA_DIR)
    df_m15, m_h1, m_h4, m_dm15, m_dh1, m_dh4 = raw["m15"], raw["h1"], raw["h4"], raw["dm15"], raw["dh1"], raw["dh4"]
    dxy_al = pd.merge_asof(
        pd.DataFrame({"time": df_m15.index}).sort_values("time"),
        m_dm15.rename_axis("dt").reset_index().sort_values("dt"),
        left_on="time", right_on="dt", direction="backward",
    ).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

    print("[2/5] Mengekstrak 67 fitur penuh & memverifikasi paritas vs Matriks 5K OOS tersimpan...")
    b_all, f67, sb_all, ss_all, atr_all = r31.extract_ref31_67_features(
        df_m15, df_h1=m_h1, df_h4=m_h4, df_dxy=dxy_al, df_dxy_h1=m_dh1, df_dxy_h4=m_dh4
    )
    std_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01 00:00:00")], method="bfill")[0]
    b = b_all.iloc[std_i:].copy()
    sep06_i = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
    fs4, fe4 = sep06_i, sep06_i + 5000
    tr4 = np.arange(0, fs4 - 96)
    te4 = np.arange(fs4, fe4)

    df_saved_5k = pd.read_csv(os.path.join(DATA_DIR, "feature_matrices", "04_Matriks_Fitur_67F_Canonical_5K_OOS.csv"))
    mat_diff = float(np.max(np.abs(b[f67].iloc[te4].values - df_saved_5k[f67].values)))
    print(f"  Exact 67F Matrix Reproduction Diff (5K OOS): {mat_diff:.3e}")
    assert mat_diff < 1e-9

    print("[3/5] Uji Anti-Leakage: Prefix Invariance & Future Perturbation (cutoff 2026-09-03 22:30:00)...")
    cutoff_ts = pd.Timestamp("2026-09-03 22:30:00")
    assert b.index[tr4[-1]] == cutoff_ts
    m15_cut = df_m15[df_m15.index <= cutoff_ts].copy()
    h1_cut = m_h1[m_h1.index <= cutoff_ts].copy()
    h4_cut = m_h4[m_h4.index <= cutoff_ts].copy()
    dm15_cut = m_dm15[m_dm15.index <= cutoff_ts].copy()
    dh1_cut = m_dh1[m_dh1.index <= cutoff_ts].copy()
    dh4_cut = m_dh4[m_dh4.index <= cutoff_ts].copy()
    dxy_cut = pd.merge_asof(
        pd.DataFrame({"time": m15_cut.index}).sort_values("time"),
        dm15_cut.rename_axis("dt").reset_index().sort_values("dt"),
        left_on="time", right_on="dt", direction="backward",
    ).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

    b_pref_all, _, _, _, _ = r31.extract_ref31_67_features(
        m15_cut, df_h1=h1_cut, df_h4=h4_cut, df_dxy=dxy_cut, df_dxy_h1=dh1_cut, df_dxy_h4=dh4_cut
    )
    b_pref = b_pref_all.iloc[b_pref_all.index.get_indexer([pd.Timestamp("2024-07-01 00:00:00")], method="bfill")[0]:]
    pref_diff = float(np.max(np.abs(b[f67].iloc[tr4].values - b_pref[f67].values)))

    # Perturb future bars > cutoff_ts strongly (2.5x XAU, 1.8x DXY)
    m15_pert = df_m15.copy(); h1_pert = m_h1.copy(); h4_pert = m_h4.copy()
    dxy_pert = dxy_al.copy(); dh1_pert = m_dh1.copy(); dh4_pert = m_dh4.copy()
    for frame, mult in [(m15_pert, 2.5), (h1_pert, 2.5), (h4_pert, 2.5), (dxy_pert, 1.8), (dh1_pert, 1.8), (dh4_pert, 1.8)]:
        msk = frame.index > cutoff_ts
        for col in ["open", "high", "low", "close"]:
            if col in frame.columns:
                frame.loc[msk, col] = frame.loc[msk, col] * mult
    b_pert_all, _, _, _, _ = r31.extract_ref31_67_features(
        m15_pert, df_h1=h1_pert, df_h4=h4_pert, df_dxy=dxy_pert, df_dxy_h1=dh1_pert, df_dxy_h4=dh4_pert
    )
    b_pert = b_pert_all.iloc[b_pert_all.index.get_indexer([pd.Timestamp("2024-07-01 00:00:00")], method="bfill")[0]:]
    pert_diff = float(np.max(np.abs(b[f67].iloc[tr4].values - b_pert[f67].iloc[tr4].values)))

    nan_cnt = int(np.isnan(b[f67].values).sum())
    inf_cnt = int(np.isinf(b[f67].values).sum())
    print(f"  Prefix Invariance Max Diff : {pref_diff:.3e}")
    print(f"  Future Perturb Max Diff    : {pert_diff:.3e}")
    print(f"  Missing/Inf Count          : NaN={nan_cnt}, Inf={inf_cnt}")
    assert pref_diff == 0.0 and pert_diff == 0.0 and nan_cnt == 0 and inf_cnt == 0

    print("[4/5] Uji Slice Parity 1.200 Bar & Pure NumPy PKL Parity...")
    b_live, _, _, _, _ = r31.extract_ref31_67_features(
        df_m15.iloc[-1200:].copy(), df_h1=m_h1, df_h4=m_h4,
        df_dxy=dxy_al.reindex(df_m15.iloc[-1200:].index), df_dxy_h1=m_dh1, df_dxy_h4=m_dh4
    )
    tail_idx = b.index.intersection(b_live.index)[-100:]
    slice_diff = float(np.max(np.abs(b.loc[tail_idx, f67].values - b_live.loc[tail_idx, f67].values)))

    # Retrain LGBMClassifier offline in exact float64 (matching training pipeline) and verify saved CSV & PKL parity
    df_tr_saved = pd.read_csv(os.path.join(DATA_DIR, "feature_matrices", "05_Matriks_Fitur_67F_Train_51526.csv.gz"))
    tr_csv_diff = float(np.max(np.abs(b[f67].iloc[tr4].values - df_tr_saved[f67].values)))
    cl_b = b["close"].values.astype(float)
    hi_b = b["high"].values.astype(float)
    lo_b = b["low"].values.astype(float)
    sb_b = sb_all[std_i:].astype(float)
    ss_b = ss_all[std_i:].astype(float)
    atr_b = atr_all[std_i:].astype(float)
    y3_repro = ac.make_3class_b1(cl_b, hi_b, lo_b, sb_b, ss_b, np.maximum(sb_b * 1.5, atr_b), np.maximum(ss_b * 1.5, atr_b))

    X_tr = b[f67].iloc[tr4].values.astype(float)
    y_tr = y3_repro[tr4]
    X_te = b[f67].iloc[te4].values.astype(float)
    y_te = df_saved_5k["y3_actual"].values.astype(int)

    clf = LGBMClassifier(**ac.P_LGBM_M).fit(X_tr, y_tr)
    pr_retrain = clf.predict_proba(X_te)
    can_obj = joblib.load(os.path.join(CODE_DIR, "model_skripsi_ref31_canonical_5k.pkl"))
    pr_lgbm_saved = can_obj["lgbm_clf"].predict_proba(X_te)
    pr_pkl = can_obj["bundle"].predict_proba(b[f67].iloc[te4])
    pkl_diff = float(np.max(np.abs(pr_retrain - pr_lgbm_saved)))
    numpy_diff = float(np.max(np.abs(pr_lgbm_saved - pr_pkl)))

    print(f"  Train 67F CSV Repro Diff   : {tr_csv_diff:.3e} (< 1e-12)")
    print(f"  Slice Parity 1.200 Bar     : {slice_diff:.3e} (< 1e-6)")
    print(f"  Offline Retrain vs PKL Diff: {pkl_diff:.3e}")
    print(f"  C++ LGBM vs Pure NumPy Diff: {numpy_diff:.3e}")
    assert tr_csv_diff < 1e-12 and slice_diff < 1e-6 and pkl_diff < 1e-12 and numpy_diff < 1e-12

    print("[5/5] Verifikasi Reproduksibilitas Label B1, Metrik 5K OOS & Purge Boundary Isolation...")
    assert np.array_equal(y3_repro[te4], y_te), "Reproduced Triple-Barrier y3 mismatch!"
    yp = np.argmax(pr_retrain, axis=1)
    acc = accuracy_score(y_te, yp) * 100.0
    f1m = f1_score(y_te, yp, average="macro") * 100.0
    ovr = roc_auc_score(y_te, pr_retrain, multi_class="ovr")
    ll = log_loss(y_te, pr_retrain)
    assert tr4[-1] + 96 + 1 == te4[0]  # Strict 96-bar purge isolation
    print(f"  Label B1 Repro Check (5K)  : Exact 5.000/5.000 match (PASS)")
    print(f"  Purge Gap Exact Check      : tr_end={tr4[-1]}, te_start={te4[0]}, gap={te4[0]-tr4[-1]-1} bars (PASS)")
    print(f"  Offline Retrain 5K OOS     : Acc={acc:.2f}% | F1={f1m:.2f}% | OvR={ovr:.4f} | LL={ll:.4f}")
    assert round(acc, 2) == 40.26 and round(f1m, 2) == 37.19 and round(ovr, 4) == 0.5489
    print("\nSELURUH SUITE ANTI-LEAKAGE & REPRODUKSIBILITAS OFFLINE LULUS 100%.")


if __name__ == "__main__":
    main()
