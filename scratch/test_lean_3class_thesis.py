# -*- coding: utf-8 -*-
"""
Lean 1-Model 3-Class Softmax LightGBM Audit for Thesis Focus:
Tests whether a simpler, leaner, 100%-on-title feature set (M15 Core + MTF H1/H4 + DXY + Macro)
with a SINGLE 3-Class Softmax LightGBM model matches or beats bloated 97F/117F across:
  - 20K OOS (4 Folds, Monthly Win Rate, Max Loss Streak, DD, PF, DirAUC, OvR-AUC, Macro F1)
  - Paper 5K, Unseen (20-26 Nov), 1.5x Wick Shock, MC 10,000x
  - LODO Ablation on the Lean winner (proving DXY, MTF, and Macro pillars drive performance).
"""
import sys, time, warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import MetaTrader5 as mt5
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.metrics import roc_auc_score, f1_score, log_loss

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
import real_macro_pipeline as rmp
import ref29_pro_engine as r29
import ref30_pro_engine as r30
from scratch.design_and_benchmark_v30 import fetch_rates, mc_bootstrap, P_LGBM_M, H_MAX
from scratch.compare_3class_vs_2bin_streaks import streak_stats
from scratch.explain_dual_binary_mechanism import make_3class_b1

def sim_3class_full(idx_arr, pb_arr, ps_arr, cl, hi, lo, hi_sh, lo_sh, sb, ss, atr_u, vr, mtf, gk, dt_idx,
                    em=0.05, tb=0.36, ts=0.35, cds=2, use_wick_shock=False):
    hi_u = hi_sh if use_wick_shock else hi
    lo_u = lo_sh if use_wick_shock else lo
    nets = []; times = []; n_tp = 0
    i = 0; n = len(idx_arr); st_d = 0; st_c = 0; last_l = -999
    while i < n - 1:
        g_i = int(idx_arr[i]); pb = float(pb_arr[i]); ps = float(ps_arr[i]); diff = pb - ps
        if diff >= em and pb >= tb: s = 1
        elif -diff >= em and ps >= ts: s = -1
        else: i += 1; continue
        if cds > 0 and s == st_d and st_c >= cds and (i - last_l) < 6: i += 1; continue

        sd = float(sb[g_i] if s == 1 else ss[g_i])
        td = max(sd * 1.5, float(atr_u[g_i]))
        aligned = (s == 1 and mtf[g_i] > 0) or (s == -1 and mtf[g_i] < 0)
        if vr[g_i] >= 1.05 and aligned and abs(diff) >= 0.08: td = max(td, sd * 1.65)
        elif gk[g_i] < 0.70 and not aligned: td = min(td, sd * 1.25)

        en = float(cl[g_i]); ex = min(g_i + H_MAX, len(cl) - 1)
        rp = (float(cl[ex]) - en) if s == 1 else (en - float(cl[ex])); rsn = "TIME"
        for j in range(g_i + 1, min(g_i + H_MAX + 1, len(cl))):
            fav = (float(hi_u[j]) - en) if s == 1 else (en - float(lo_u[j]))
            adv = (float(lo_u[j]) - en) if s == 1 else (en - float(hi_u[j]))
            if adv <= -sd: rp = -sd; ex = j; rsn = "SL"; break
            if fav >= td:  rp = td;  ex = j; rsn = "TP"; break

        net = rp - 0.35
        nets.append(net); times.append(dt_idx[g_i])
        if rsn == "TP": n_tp += 1
        if net <= 0: st_c = (st_c + 1) if st_d == s else 1; st_d = s; last_l = ex - int(idx_arr[0])
        else: st_d = 0; st_c = 0
        i = max((ex - int(idx_arr[0])) + 1, i + 1)

    arr = np.array(nets, dtype=float)
    if len(arr) == 0: return dict(Tr=0, WR=0.0, PnL=0.0, PF=0.0, DD=0.0, MaxL=0, WinM="0/0", nets=arr)
    gw = float(arr[arr > 0].sum()); gl = float(-arr[arr <= 0].sum())
    eq = np.cumsum(arr); pk = np.maximum(0.0, np.maximum.accumulate(eq))
    _, max_l, _ = streak_stats(arr)
    df_t = pd.DataFrame({"t": pd.to_datetime(times), "net": arr})
    df_t["ym"] = df_t["t"].dt.strftime("%Y-%m")
    mo = df_t.groupby("ym")["net"].sum()
    return dict(
        Tr=len(arr), WR=round(100.0 * np.mean(arr > 0), 2), PnL=round(float(arr.sum()), 2),
        PF=round(gw / max(gl, 1e-9), 2), DD=round(float(np.max(np.maximum(0.0, pk - eq))), 2),
        MaxL=max_l, WinM=f"{int((mo>0).sum())}/{len(mo)}", nets=arr
    )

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

    tb_b1 = np.maximum(sb_b1 * 1.5, atr_u); ts_b1 = np.maximum(ss_b1 * 1.5, atr_u)
    y3 = make_3class_b1(cl, hi, lo, sb_b1, ss_b1, tb_b1, ts_b1)

    # Pure On-Title Feature Subsets (checking existence in b.columns)
    m15_core = [
        "Body_Ratio", "Lower_Wick_Ratio", "Upper_Wick_Ratio", "ATR_Pct", "RSI_14",
        "EMA_21_Dist_ATR", "EMA_50_Dist_ATR", "XAU_Return_1", "XAU_Return_5", "Volume_Ratio",
    ]
    mtf_pilar = [
        "Trend_H1_Bull", "H1_Trend_Strength", "H1_Dist_EMA50", "Trend_H4_Bull", "H4_Dist_EMA50",
        "HTF_H4_H1_Concordance", "MTF_Trend_Align", "Range_24H_Ratio", "Dist_24H_High", "Dist_24H_Low",
        "Weekly_Range_Pos", "Dist_PDH", "Dist_PDL",
    ]
    dxy_pilar = list(r29.NEW_DXY_12_COLS) + ["DXY_XAU_BetaDiverg"]
    makro_pilar = [
        "Macro_Pre_Event_Tension", "Macro_Danger_Zone", "Macro_DXY_Shock_ZScore", "Macro_Volatility_Regime",
        "GK_Vol_Ratio", "VarRatio_4_16", "Hour_Sin", "Hour_Cos", "VWAP_Session_Z",
    ]
    or_4 = list(r30.PRO_V30_EXTRA_4_COLS)

    lean_36 = [c for c in (m15_core[:8] + mtf_pilar[:10] + dxy_pilar[:9] + makro_pilar[:8]) if c in b.columns]
    lean_45 = [c for c in list(dict.fromkeys(m15_core + mtf_pilar + dxy_pilar + makro_pilar)) if c in b.columns]
    lean_49_or = [c for c in list(dict.fromkeys(lean_45 + or_4)) if c in b.columns]

    # Clean-65F: FEATS_SKRIPSI_65 (cleaned non-DXY + upgraded DXY_12 + core MTF/Macro)
    core_65 = [c for c in list(dict.fromkeys(
        [x for x in rmp.FEATS_SKRIPSI_65 if x not in r29.JUNK_DROP_FEATURES and "DXY" not in x]
        + r29.NEW_DXY_12_COLS
        + ["GK_Vol_Ratio", "VarRatio_4_16", "MTF_Trend_Align", "HTF_H4_H1_Concordance", "VWAP_Session_Z", "Dist_PDH", "Dist_PDL", "ATR_Pct"]
    )) if c in b.columns]
    f97 = f117[:97]

    candidates = [
        (f"1. Lean-{len(lean_36)}F (Murni 3 Pilar Ringkas)", lean_36),
        (f"2. Focus-{len(lean_45)}F (M15+MTF+DXY+Makro)", lean_45),
        (f"3. Focus-{len(lean_49_or)}F (+Sesi OR LdnNY 4F)", lean_49_or),
        (f"4. Core-{len(core_65)}F (65F Upgrade DXY+GK)", core_65),
        (f"5. NewDXY-{len(f97)}F (3-Class B1)", f97),
        (f"6. Full-{len(f117)}F (3-Class B1)", f117),
    ]

    print("=== [PART 1] 1-MODEL 3-CLASS SOFTMAX LIGHTGBM: RAMPING (35F-67F) vs GEMUK (97F-117F) ===", flush=True)
    best_cols = None; best_lbl = ""
    for lbl, cols in candidates:
        Xm = b[cols].values.astype(float)
        i_l, pb_l, ps_l, p3_l, y_l, fp = [], [], [], [], [], []
        preds = {}
        for fn, fs, fe in folds:
            tr = np.arange(0, fs - 96); te = np.arange(fs, fe)
            clf = LGBMClassifier(**P_LGBM_M).fit(Xm[tr], y3[tr])
            pr = clf.predict_proba(Xm[te])
            i_l.append(te); pb_l.append(pr[:, 1]); ps_l.append(pr[:, 2]); p3_l.append(pr); y_l.append(y3[te])
            rf = sim_3class_full(te, pr[:, 1], pr[:, 2], cl, hi, lo, hi_sh, lo_sh, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index)
            fp.append(rf["PnL"])
            if fn == "F4":
                wu = np.arange(unseen_i, len(b) - 1)
                pru = clf.predict_proba(Xm[wu])
                preds["Unseen"] = (wu, pru[:, 1], pru[:, 2])

        trp = np.arange(0, aug30_i - 96); wp = np.arange(aug30_i, aug30_i + 5000)
        clfp = LGBMClassifier(**P_LGBM_M).fit(Xm[trp], y3[trp]); prp = clfp.predict_proba(Xm[wp])

        i20 = np.concatenate(i_l); pb20 = np.concatenate(pb_l); ps20 = np.concatenate(ps_l)
        p3_20 = np.vstack(p3_l); y20 = np.concatenate(y_l)
        msk = np.isin(y20, [1, 2])
        dir_auc = roc_auc_score((y20[msk] == 1).astype(int), pb20[msk] / np.maximum(pb20[msk] + ps20[msk], 1e-9))
        ovr_auc = roc_auc_score(y20, p3_20, multi_class="ovr")
        f1m = f1_score(y20, np.argmax(p3_20, axis=1), average="macro") * 100.0
        ll = log_loss(y20, p3_20)

        r20 = sim_3class_full(i20, pb20, ps20, cl, hi, lo, hi_sh, lo_sh, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index)
        rp  = sim_3class_full(wp, prp[:, 1], prp[:, 2], cl, hi, lo, hi_sh, lo_sh, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index)
        ru  = sim_3class_full(*preds["Unseen"], cl, hi, lo, hi_sh, lo_sh, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index)
        rw  = sim_3class_full(i20, pb20, ps20, cl, hi, lo, hi_sh, lo_sh, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index, use_wick_shock=True)
        mc  = mc_bootstrap(r20["nets"])
        fpos = sum(1 for x in fp if x > 0)
        print(f"  {lbl:38s} | DirAUC={dir_auc:.4f} OvR={ovr_auc:.4f} F1={f1m:.2f}% LL={ll:.4f}", flush=True)
        print(f"     20K: Tr={r20['Tr']} WR={r20['WR']}% PnL=${r20['PnL']:+8.2f} PF={r20['PF']} DD=${r20['DD']:.2f} MaxL={r20['MaxL']:2d}x WinM={r20['WinM']} F={fpos}/4 {[round(x,0) for x in fp]}", flush=True)
        print(f"     Pap=${rp['PnL']:+6.2f} (PF {rp['PF']}) | Uns=${ru['PnL']:+6.2f} | Wick=${rw['PnL']:+7.2f} | MC(WinQtr={mc['WinQtr']}%, Med=${mc['MedQtr']:+.2f}, Ruin500={mc['Ruin500']}%)", flush=True)

    # PART 2: LODO Ablation on Focus-49F (+OR) & Core-65F to verify 3 thesis pillars!
    for base_lbl, base_cols in [(f"Focus-{len(lean_49_or)}F", lean_49_or), (f"Core-{len(core_65)}F", core_65)]:
        print(f"\n=== [PART 2] LODO ABLATION 3 PILAR JUDUL PADA 1-MODEL 3-CLASS ({base_lbl}) ===", flush=True)
        doms = {
            "All_Features": [],
            "Tanpa Pilar DXY": [c for c in base_cols if "DXY" in c and not c.startswith("Macro_")],
            "Tanpa Pilar MTF_Range": [c for c in base_cols if any(k in c for k in ["H1_", "H4_", "MTF_", "HTF_", "Weekly_", "24H_", "Dist_PDH", "Dist_PDL"])],
            "Tanpa Pilar Makro_Sesi": [c for c in base_cols if any(k in c for k in ["Macro_", "GK_", "VarRatio", "Hour_", "VWAP_", "V30_Dist_"])],
        }
        for dn, dr in doms.items():
            sub = [c for c in base_cols if c not in set(dr)]
            Xm = b[sub].values.astype(float)
            i_l, pb_l, ps_l, p3_l, y_l = [], [], [], [], []
            for fn, fs, fe in folds:
                tr = np.arange(0, fs - 96); te = np.arange(fs, fe)
                clf = LGBMClassifier(**P_LGBM_M).fit(Xm[tr], y3[tr])
                pr = clf.predict_proba(Xm[te])
                i_l.append(te); pb_l.append(pr[:, 1]); ps_l.append(pr[:, 2]); p3_l.append(pr); y_l.append(y3[te])
            i20 = np.concatenate(i_l); pb20 = np.concatenate(pb_l); ps20 = np.concatenate(ps_l)
            p3_20 = np.vstack(p3_l); y20 = np.concatenate(y_l)
            msk = np.isin(y20, [1, 2])
            dauc = roc_auc_score((y20[msk] == 1).astype(int), pb20[msk] / np.maximum(pb20[msk] + ps20[msk], 1e-9))
            r = sim_3class_full(i20, pb20, ps20, cl, hi, lo, hi_sh, lo_sh, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index)
            print(f"  {dn:24s} ({len(sub):2d}F) | DirAUC={dauc:.4f} | Tr={r['Tr']} WR={r['WR']}% PnL=${r['PnL']:+8.2f} PF={r['PF']} DD=${r['DD']:.2f} MaxL={r['MaxL']}x WinM={r['WinM']}", flush=True)

    print(f"\nDone in {time.time()-t0:.1f}s.", flush=True)

if __name__ == "__main__":
    main()
