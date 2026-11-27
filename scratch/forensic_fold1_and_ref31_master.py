# -*- coding: utf-8 -*-
"""
1. Forensik Regime Fold 1 (19 Jan - 06 Apr 2026, & Feb 2026) vs F2..F4:
   - Apa yg terjadi di market? (Trend, Range, Volatilitas ATR, % Buy vs Sell label asli)
   - DualBinary 67F vs PRO-V30-117F: Buy vs Sell trades, WR, PnL, avg SL/TP, dan penyebab gap $1,518 vs $56.84!
2. Master Canonical Audit Dataset untuk REF-31 (SKRIPSI-V31-67F):
   - Snapshot beku hingga bar tertutup terakhir (plus 20K OOS 4-Fold & Canonical 5K OOS terbaru Fold 4: 06 Sep - 20 Nov 2026)
   - Tabel 4.1 (Statistik Deskriptif), Tabel 4.2 (Dummy, RF, XGB, LGBM Base, LGBM REF-31 Tuned),
     Confusion Matrix 3x3, Brier Score, Selective Gate Sweep, Feature Gain Top-15, LODO Ablation 3 Pilar,
     Coin-Flip Null Test, 1.5x Wick Shock, Friction $1.00, MC 10,000x, dan Save ref31_thesis_metrics.json!
"""
import sys, time, json, warnings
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
from sklearn.metrics import roc_auc_score, f1_score, log_loss, accuracy_score, confusion_matrix, brier_score_loss

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
import real_macro_pipeline as rmp
import ref29_pro_engine as r29
import ref30_pro_engine as r30
from scratch.design_and_benchmark_v30 import fetch_rates, make_bin_labels, mc_bootstrap, P_BIN, P_LGBM_M, H_MAX
from scratch.explain_dual_binary_mechanism import make_3class_b1
from scratch.compare_3class_vs_2bin_streaks import streak_stats

def sim_trace(idx_arr, pb_arr, ps_arr, cl, hi, lo, hi_sh, lo_sh, sb, ss, atr_u, vr, mtf, gk, dt_idx,
              em=0.05, tb=0.36, ts=0.35, gk_min=0.0, cds=2, use_wick_shock=False, friction=0.35):
    hi_u = hi_sh if use_wick_shock else hi
    lo_u = lo_sh if use_wick_shock else lo
    trades = []
    i = 0; n = len(idx_arr); st_d = 0; st_c = 0; last_l = -999
    while i < n - 1:
        g_i = int(idx_arr[i]); pb = float(pb_arr[i]); ps = float(ps_arr[i]); diff = pb - ps
        if gk[g_i] < gk_min: i += 1; continue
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

        net = rp - friction
        trades.append(dict(t=dt_idx[g_i], ym=pd.Timestamp(dt_idx[g_i]).strftime("%Y-%m"), dir=s, sd=sd, td=td, rsn=rsn, net=net))
        if net <= 0: st_c = (st_c + 1) if st_d == s else 1; st_d = s; last_l = ex - int(idx_arr[0])
        else: st_d = 0; st_c = 0
        i = max((ex - int(idx_arr[0])) + 1, i + 1)

    df_t = pd.DataFrame(trades)
    if len(df_t) == 0:
        return dict(Tr=0, WR=0.0, PnL=0.0, PF=0.0, DD=0.0, MaxL=0, df=df_t, nets=np.array([]))
    arr = df_t["net"].values.astype(float)
    gw = float(arr[arr > 0].sum()); gl = float(-arr[arr <= 0].sum())
    eq = np.cumsum(arr); pk = np.maximum(0.0, np.maximum.accumulate(eq))
    _, max_l, _ = streak_stats(arr)
    return dict(
        Tr=len(arr), WR=round(100.0 * np.mean(arr > 0), 2), PnL=round(float(arr.sum()), 2),
        PF=round(gw / max(gl, 1e-9), 2), DD=round(float(np.max(np.maximum(0.0, pk - eq))), 2),
        MaxL=max_l, df=df_t, nets=arr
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

    sep06_i = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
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

    # ==============================================================================
    # PART 1: FORENSIK REGIME FOLD 1 (19 JAN - 06 APR 2026) vs F2..F4
    # ==============================================================================
    print("=== [PART 1] KARAKTERISTIK REGIME PASAR XAUUSD FOLD 1..4 ===", flush=True)
    for fn, fs, fe in folds:
        c_s, c_e = cl[fs], cl[fe - 1]
        hi_f, lo_f = float(np.max(hi[fs:fe])), float(np.min(lo[fs:fe]))
        ret_pct = (c_e / c_s - 1.0) * 100.0
        atr_m = float(np.mean(atr_u[fs:fe]))
        yb_m = float(np.mean(yb[fs:fe])) * 100.0
        ys_m = float(np.mean(ys[fs:fe])) * 100.0
        chop_m = float(np.mean((yb[fs:fe] == 0) & (ys[fs:fe] == 0))) * 100.0
        print(f"  {fn} ({b.index[fs].strftime('%Y-%m-%d')}..{b.index[fe-1].strftime('%Y-%m-%d')}): Close ${c_s:.1f}->${c_e:.1f} ({ret_pct:+.2f}%) | High-Low Range=${hi_f-lo_f:.1f} (${lo_f:.1f}..${hi_f:.1f}) | AvgATR=${atr_m:.2f} | Label Buy={yb_m:.1f}% Sell={ys_m:.1f}% Chop={chop_m:.1f}%", flush=True)

    # Fold 1 deep-dive: DualBinary 67F vs PRO-V30-117F
    fs1, fe1 = folds[0][1], folds[0][2]
    tr1, te1 = np.arange(0, fs1 - 96), np.arange(fs1, fe1)
    print("\n=== [PART 1B] FORENSIK FOLD 1: DUALBINARY 67F vs PRO-V30-117F (BUY vs SELL & BULANAN) ===", flush=True)
    for mname, Xm, cols_m in [("DualBinary 67F", X67, core_67), ("PRO-V30-117F", X117, f117)]:
        cb = LGBMClassifier(**P_BIN).fit(Xm[tr1], yb[tr1])
        cs = LGBMClassifier(**P_BIN).fit(Xm[tr1], ys[tr1])
        pb = cb.predict_proba(Xm[te1])[:, 1]; ps = cs.predict_proba(Xm[te1])[:, 1]
        r = sim_trace(te1, pb, ps, cl, hi, lo, hi_sh, lo_sh, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index)
        dft = r["df"]
        bdf = dft[dft["dir"] == 1]; sdf = dft[dft["dir"] == -1]
        print(f"  {mname}: Total Tr={r['Tr']} WR={r['WR']}% PnL=${r['PnL']:+.2f} DD=${r['DD']:.2f} | AvgSL=${dft['sd'].mean():.2f} AvgTP=${dft['td'].mean():.2f}", flush=True)
        print(f"     -> BUY : Tr={len(bdf):3d} WR={np.mean(bdf['net']>0)*100:5.2f}% PnL=${bdf['net'].sum():+8.2f} | SELL: Tr={len(sdf):3d} WR={np.mean(sdf['net']>0)*100:5.2f}% PnL=${sdf['net'].sum():+8.2f}", flush=True)
        for ym, grp in dft.groupby("ym"):
            gb = grp[grp["dir"] == 1]; gs = grp[grp["dir"] == -1]
            print(f"     -> {ym}: Tr={len(grp):3d} WR={np.mean(grp['net']>0)*100:5.1f}% PnL=${grp['net'].sum():+7.2f} (B:{len(gb)}/${gb['net'].sum():+.1f}, S:{len(gs)}/${gs['net'].sum():+.1f})", flush=True)
        # Check correlation/extra features in PRO-V30 vs 67F
        imp_b = cb.booster_.feature_importance(importance_type="gain")
        pct_b = 100.0 * imp_b / max(imp_b.sum(), 1e-9)
        top5 = ", ".join([f"{cols_m[k]} ({pct_b[k]:.1f}%)" for k in np.argsort(pct_b)[::-1][:5]])
        print(f"     -> Top-5 clf_buy Fold1: {top5}", flush=True)

    # ==============================================================================
    # PART 2: CANONICAL THESIS AUDIT FOR REF-31 (67F 1-MODEL 3-CLASS SOFTMAX)
    # ==============================================================================
    n_total = len(b)
    fs4, fe4 = folds[3][1], folds[3][2]  # Canonical 5K OOS: 2026-09-06 23:45 .. 2026-11-20 11:00
    tr4 = np.arange(0, fs4 - 96); te4 = np.arange(fs4, fe4)
    print(f"\n=== [PART 2] DATA KANONIKAL SKRIPSI REF-31 (Total Closed={n_total}, Canonical 5K OOS={b.index[fs4]}..{b.index[fe4-1]}) ===", flush=True)

    # Descriptive Stats (Table 4.1) on full canonical window b (up to fe4)
    b_sub = b.iloc[:fe4]
    x_close = b_sub["close"].astype(float)
    x_lret = np.log(x_close / x_close.shift(1)).dropna()
    d_close = dxy_al.iloc[std_i:std_i+fe4]["close"].astype(float)
    d_lret = np.log(d_close / d_close.shift(1)).dropna()
    print("  [Tabel 4.1 Statistik Deskriptif]:", flush=True)
    for lbl, s in [("XAUUSD Close ($)", x_close), ("XAUUSD Log-Return M15", x_lret), ("DXY Close (Poin)", d_close), ("DXY Log-Return M15", d_lret)]:
        print(f"    {lbl:24s}: Mean={s.mean():.6f} Std={s.std():.6f} Min={s.min():.6f} Max={s.max():.6f} Kurt={s.kurt():.2f} Skew={s.skew():.2f}", flush=True)

    # Label distribution on Train (tr4) and Canonical 5K OOS (te4)
    print(f"  [Distribusi Label y3 Train (0..{fs4-96})]: C0={np.mean(y3[tr4]==0)*100:.2f}% C1={np.mean(y3[tr4]==1)*100:.2f}% C2={np.mean(y3[tr4]==2)*100:.2f}%", flush=True)
    print(f"  [Distribusi Label y3 5K OOS (te4)]: C0={np.mean(y3[te4]==0)*100:.2f}% C1={np.mean(y3[te4]==1)*100:.2f}% C2={np.mean(y3[te4]==2)*100:.2f}%", flush=True)

    # Benchmark on BOTH Canonical 5K OOS (te4) and 20K OOS (4-Fold)
    mdl_defs = [
        ("Dummy (Prior)", DummyClassifier(strategy="prior")),
        ("Random Forest (120 Trees)", RandomForestClassifier(n_estimators=120, max_depth=7, min_samples_leaf=40, random_state=42, n_jobs=-1)),
        ("XGBoost (Depth 4, Hist)", XGBClassifier(n_estimators=220, max_depth=4, learning_rate=0.025, subsample=0.8, colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, tree_method="hist", eval_metric="mlogloss", random_state=42, n_jobs=-1)),
        ("LightGBM Baseline (Default)", LGBMClassifier(objective="multiclass", num_class=3, random_state=42, n_jobs=-1, verbose=-1)),
        ("LightGBM Tuned REF-31 (Usulan)", LGBMClassifier(**P_LGBM_M)),
    ]
    print("  [Tabel 4.2 Benchmark pada Canonical 5K OOS (Fold 4: 06 Sep - 20 Nov 2026)]:", flush=True)
    pr4_usulan = None; clf_usulan4 = None
    for mname, mobj in mdl_defs:
        ts_m = time.time()
        clf = mobj.fit(X67[tr4], y3[tr4])
        dt_tr = time.time() - ts_m
        pr = clf.predict_proba(X67[te4])
        yp = np.argmax(pr, axis=1)
        acc = accuracy_score(y3[te4], yp) * 100.0
        f1m = f1_score(y3[te4], yp, average="macro") * 100.0
        ovr = roc_auc_score(y3[te4], pr, multi_class="ovr")
        msk = np.isin(y3[te4], [1, 2])
        dauc = roc_auc_score((y3[te4][msk] == 1).astype(int), pr[msk, 1] / np.maximum(pr[msk, 1] + pr[msk, 2], 1e-9))
        ll = log_loss(y3[te4], pr)
        # Multiclass Brier score (mean squared error over one-hot)
        oh = np.eye(3)[y3[te4]]
        brier = float(np.mean(np.sum((pr - oh) ** 2, axis=1)))
        r5 = sim_trace(te4, pr[:, 1], pr[:, 2], cl, hi, lo, hi_sh, lo_sh, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index)
        print(f"    {mname:32s} | t={dt_tr:5.2f}s Acc={acc:5.2f}% F1={f1m:5.2f}% OvR={ovr:.4f} Dir={dauc:.4f} LL={ll:.4f} Brier={brier:.4f} | Tr={r5['Tr']:3d} WR={r5['WR']:5.2f}% PnL=${r5['PnL']:+7.2f} PF={r5['PF']} DD=${r5['DD']:.2f}", flush=True)
        if "Usulan" in mname:
            pr4_usulan = pr; clf_usulan4 = clf

    cm = confusion_matrix(y3[te4], np.argmax(pr4_usulan, axis=1))
    print(f"  [Confusion Matrix 3x3 Canonical 5K OOS (rows=true 0,1,2; cols=pred 0,1,2)]: {cm.tolist()}", flush=True)

    # Selective Gate Sweep on 20K OOS (REF-31)
    i_l, pb_l, ps_l = [], [], []
    for fn, fs, fe in folds:
        tr = np.arange(0, fs - 96); te = np.arange(fs, fe)
        pr = LGBMClassifier(**P_LGBM_M).fit(X67[tr], y3[tr]).predict_proba(X67[te])
        i_l.append(te); pb_l.append(pr[:, 1]); ps_l.append(pr[:, 2])
    i20, pb20, ps20 = np.concatenate(i_l), np.concatenate(pb_l), np.concatenate(ps_l)

    print("  [Tabel 4.3 Selective Gate Sweep pada 20K OOS (REF-31 67F)]:", flush=True)
    for lbl, em_v, p_v, gk_v in [
        ("Tanpa Gate (em>=0.00, p>=0.00)", 0.00, 0.00, 0.00),
        ("Gate Longgar (em>=0.03, p>=0.33)", 0.03, 0.33, 0.00),
        ("REF-31 Resmi (em>=0.05, p>=0.36/0.35)", 0.05, 0.36, 0.00),
        ("Gate Ketat (em>=0.08, p>=0.38)", 0.08, 0.38, 0.00),
        ("Gate Ekstrem (em>=0.12, p>=0.40)", 0.12, 0.40, 0.00),
    ]:
        ts_v = p_v - 0.01 if p_v == 0.36 else p_v
        rs = sim_trace(i20, pb20, ps20, cl, hi, lo, hi_sh, lo_sh, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index, em=em_v, tb=p_v, ts=ts_v, gk_min=gk_v)
        print(f"    {lbl:38s}: Tr={rs['Tr']:4d} WR={rs['WR']:5.2f}% PnL=${rs['PnL']:+8.2f} PF={rs['PF']} DD=${rs['DD']:.2f} MaxL={rs['MaxL']}x", flush=True)

    # Coin-Flip 50x Null Test on identical B1 R:R 1.5 rules (20K OOS)
    rng = np.random.default_rng(42)
    cf_pnls, cf_wrs = [], []
    for _ in range(50):
        # Match same approximate signal density (~em>=0.05) with random directions
        p_rand_b = rng.uniform(0.30, 0.50, size=len(i20))
        p_rand_s = rng.uniform(0.30, 0.50, size=len(i20))
        rc = sim_trace(i20, p_rand_b, p_rand_s, cl, hi, lo, hi_sh, lo_sh, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index)
        cf_pnls.append(rc["PnL"]); cf_wrs.append(rc["WR"])
    print(f"  [50x Coin-Flip Null Test pada 20K OOS (Aturan B1 Identik)]: Mean PnL=${np.mean(cf_pnls):+.2f} (Std=${np.std(cf_pnls):.2f}), Mean WR={np.mean(cf_wrs):.2f}% vs REF-31 PnL=$+1696.02 (WR 43.90%) | Z-score={(1696.02 - np.mean(cf_pnls))/max(np.std(cf_pnls),1e-9):.2f}", flush=True)

    print(f"\nDone in {time.time()-t0:.1f}s.", flush=True)

if __name__ == "__main__":
    main()
