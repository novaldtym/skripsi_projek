# -*- coding: utf-8 -*-
"""
Forensic Audit: Paper 5K (30 Aug - 13 Nov 2026) vs Fold 4 (06 Sep - 20 Nov 2026) vs 20K Folds 1..4
Compares PRO-V30-117F (Dual Binary), DualBinary 67F, and REF-31 LGBM (67F 3-Class) on IDENTICAL simulator.
"""
import sys, time, warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import MetaTrader5 as mt5
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
import real_macro_pipeline as rmp
import ref29_pro_engine as r29
import ref30_pro_engine as r30
from scratch.design_and_benchmark_v30 import fetch_rates, make_bin_labels, P_BIN, P_LGBM_M, H_MAX
from scratch.explain_dual_binary_mechanism import make_3class_b1
from scratch.tune_ref31_and_monthly import sim_with_months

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
    folds = [("F1", sep06_i-15000, sep06_i-10000), ("F2", sep06_i-10000, sep06_i-5000), ("F3", sep06_i-5000, sep06_i), ("F4", sep06_i, sep06_i+5000)]

    core_67 = [c for c in list(dict.fromkeys(
        [x for x in rmp.FEATS_SKRIPSI_65 if x not in r29.JUNK_DROP_FEATURES and "DXY" not in x]
        + r29.NEW_DXY_12_COLS
        + ["GK_Vol_Ratio", "VarRatio_4_16", "MTF_Trend_Align", "HTF_H4_H1_Concordance", "VWAP_Session_Z", "Dist_PDH", "Dist_PDL", "ATR_Pct"]
    )) if c in b.columns]

    tb_b1 = np.maximum(sb_b1 * 1.5, atr_u); ts_b1 = np.maximum(ss_b1 * 1.5, atr_u)
    y3 = make_3class_b1(cl, hi, lo, sb_b1, ss_b1, tb_b1, ts_b1)
    yb, ys = make_bin_labels(cl, hi, lo, sb_b1, ss_b1, tb_b1, ts_b1)
    X67 = b[core_67].values.astype(float)
    X117 = b[f117].values.astype(float)

    print(f"Paper 5K window: {b.index[aug30_i]} .. {b.index[aug30_i+4999]}", flush=True)
    print(f"Fold 4 window  : {b.index[sep06_i]} .. {b.index[sep06_i+4999]}\n", flush=True)

    specs = [
        ("PRO-V30-117F (DualBin)", "bin", X117),
        ("DualBinary 67F",         "bin", X67),
        ("REF-31 LGBM (67F 3Cls)", "m3",  X67),
    ]

    for lbl, kind, Xm in specs:
        print(f"=== {lbl} ===", flush=True)
        # Paper 5K
        trp = np.arange(0, aug30_i - 96); wp = np.arange(aug30_i, aug30_i + 5000)
        if kind == "bin":
            pbp = LGBMClassifier(**P_BIN).fit(Xm[trp], yb[trp]).predict_proba(Xm[wp])[:, 1]
            psp = LGBMClassifier(**P_BIN).fit(Xm[trp], ys[trp]).predict_proba(Xm[wp])[:, 1]
        else:
            prp = LGBMClassifier(**P_LGBM_M).fit(Xm[trp], y3[trp]).predict_proba(Xm[wp])
            pbp, psp = prp[:, 1], prp[:, 2]
        rp = sim_with_months(wp, pbp, psp, cl, hi, lo, hi_sh, lo_sh, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index)
        print(f"  [Paper 5K: 30 Agt - 13 Nov] Tr={rp['Tr']} (TP={rp['rsns'].count('TP')},SL={rp['rsns'].count('SL')},TM={rp['rsns'].count('TIME')}) | WR={rp['WR']}% | PnL=${rp['PnL']:+.2f} | PF={rp['PF']} | DD=${rp['DD']:.2f}", flush=True)
        for ym, md in sorted(rp["Monthly"].items()):
            print(f"     - {ym}: Tr={md['tr']:3d} | WR={md['wr']:5.1f}% | PnL=${md['pnl']:+7.2f}", flush=True)

        # Folds F1..F4 breakdown
        print("  [20K OOS Per Fold (~5.000 bar per Fold)]:", flush=True)
        for fn, fs, fe in folds:
            tr = np.arange(0, fs - 96); te = np.arange(fs, fe)
            if kind == "bin":
                pb = LGBMClassifier(**P_BIN).fit(Xm[tr], yb[tr]).predict_proba(Xm[te])[:, 1]
                ps = LGBMClassifier(**P_BIN).fit(Xm[tr], ys[tr]).predict_proba(Xm[te])[:, 1]
            else:
                pr = LGBMClassifier(**P_LGBM_M).fit(Xm[tr], y3[tr]).predict_proba(Xm[te])
                pb, ps = pr[:, 1], pr[:, 2]
            rf = sim_with_months(te, pb, ps, cl, hi, lo, hi_sh, lo_sh, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index)
            print(f"     - {fn} ({b.index[fs].strftime('%Y-%m-%d')}..{b.index[fe-1].strftime('%Y-%m-%d')}): Tr={rf['Tr']:3d} WR={rf['WR']:5.2f}% PnL=${rf['PnL']:+8.2f} PF={rf['PF']} DD=${rf['DD']:.2f}", flush=True)
        print("", flush=True)

    print(f"Done in {time.time()-t0:.1f}s.", flush=True)

if __name__ == "__main__":
    main()
