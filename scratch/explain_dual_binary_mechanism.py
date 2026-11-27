# -*- coding: utf-8 -*-
"""
Controlled Apple-to-Apple Architecture Ablation on IDENTICAL 117F Features & B1 R:R 1.5 Barriers (20,000 OOS):
Isolates why 2x2-Class Dual Binary beats BOTH 1-Model 2-Class Biasa AND 1-Model 3-Class Softmax:
  1. Label geometry (% Double-Fail Chop vs Directional vs Both-Hit)
  2. Probability & Double-SL Trap Filtering (% of trades where BOTH Buy & Sell fail)
  3. Feature Specialization (Top Gain features in clf_buy vs clf_sell vs 3-Class)
  4. Full 20K OOS financial, streak, and AUC comparison on identical B1 R:R 1.5 execution.
"""
import sys, time, warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import MetaTrader5 as mt5
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.metrics import roc_auc_score

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
import ref30_pro_engine as r30
from scratch.design_and_benchmark_v30 import fetch_rates, make_bin_labels, P_BIN, P_LGBM_M, H_MAX
from scratch.compare_3class_vs_2bin_streaks import streak_stats

def make_3class_b1(cl, hi, lo, sb_arr, ss_arr, tb_arr, ts_arr):
    n = len(cl); y3 = np.zeros(n, dtype=int)
    for i in range(n - H_MAX):
        c0 = cl[i]; sb, ss, tb, ts = sb_arr[i], ss_arr[i], tb_arr[i], ts_arr[i]
        bh = 0; bk = 9999; sh = 0; sk = 9999
        for k in range(1, H_MAX + 1):
            if lo[i + k] <= c0 - sb: bh = -1; bk = k; break
            if hi[i + k] >= c0 + tb: bh = 1; bk = k; break
        for k in range(1, H_MAX + 1):
            if hi[i + k] >= c0 + ss: sh = -1; sk = k; break
            if lo[i + k] <= c0 - ts: sh = 1; sk = k; break
        if bh == 1 and sh != 1: y3[i] = 1
        elif sh == 1 and bh != 1: y3[i] = 2
        elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2
    return y3

def sim_b1_with_diag(idx_arr, pb_arr, ps_arr, cl, hi, lo, sb, ss, atr_u, vr, mtf, gk, yb, ys,
                     em=0.05, tb=0.36, ts=0.35, cds=2):
    nets = []; n_tp = 0; n_chop_trap = 0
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
            fav = (float(hi[j]) - en) if s == 1 else (en - float(lo[j]))
            adv = (float(lo[j]) - en) if s == 1 else (en - float(hi[j]))
            if adv <= -sd: rp = -sd; ex = j; rsn = "SL"; break
            if fav >= td:  rp = td;  ex = j; rsn = "TP"; break

        net = rp - 0.35
        nets.append(net)
        if rsn == "TP": n_tp += 1
        if yb[g_i] == 0 and ys[g_i] == 0: n_chop_trap += 1
        if net <= 0: st_c = (st_c + 1) if st_d == s else 1; st_d = s; last_l = ex - int(idx_arr[0])
        else: st_d = 0; st_c = 0
        i = max((ex - int(idx_arr[0])) + 1, i + 1)

    arr = np.array(nets, dtype=float)
    if len(arr) == 0: return dict(Tr=0)
    gw = float(arr[arr > 0].sum()); gl = float(-arr[arr <= 0].sum())
    eq = np.cumsum(arr); pk = np.maximum(0.0, np.maximum.accumulate(eq))
    _, max_l, worst_l = streak_stats(arr)
    return dict(
        Tr=len(arr),
        WR_TP=round(100.0 * n_tp / len(arr), 2),
        WR_Net=round(100.0 * np.mean(arr > 0), 2),
        PnL=round(float(arr.sum()), 2),
        PF=round(gw / max(gl, 1e-9), 2),
        DD=round(float(np.max(np.maximum(0.0, pk - eq))), 2),
        MaxLossStreak=max_l,
        ChopTrapPct=round(100.0 * n_chop_trap / len(arr), 2),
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
    cl = b["close"].values.astype(float); hi = b["high"].values.astype(float); lo = b["low"].values.astype(float)
    X = b[f117].values.astype(float)

    sep06_i = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
    folds = [("F1", sep06_i-15000, sep06_i-10000), ("F2", sep06_i-10000, sep06_i-5000), ("F3", sep06_i-5000, sep06_i), ("F4", sep06_i, sep06_i+5000)]

    tb_b1 = np.maximum(sb_b1 * 1.5, atr_u); ts_b1 = np.maximum(ss_b1 * 1.5, atr_u)
    yb, ys = make_bin_labels(cl, hi, lo, sb_b1, ss_b1, tb_b1, ts_b1)
    y3 = make_3class_b1(cl, hi, lo, sb_b1, ss_b1, tb_b1, ts_b1)
    y_up48 = np.zeros(len(cl), dtype=int)
    y_up48[:-H_MAX] = (cl[H_MAX:] > cl[:-H_MAX]).astype(int)

    # 1. Label Geometry across full dataset (0 .. sep06_i+5000-H_MAX)
    valid = np.arange(0, sep06_i + 5000 - H_MAX)
    n_v = len(valid)
    only_b = int(np.sum((yb[valid] == 1) & (ys[valid] == 0)))
    only_s = int(np.sum((yb[valid] == 0) & (ys[valid] == 1)))
    both_tp = int(np.sum((yb[valid] == 1) & (ys[valid] == 1)))
    both_fail = int(np.sum((yb[valid] == 0) & (ys[valid] == 0)))
    print("=== [1] STRUKTUR LABEL REAL DI PASAR XAUUSD M15 (B1 R:R 1.5) ===", flush=True)
    print(f"  Total bar: {n_v} | Only Buy TP: {only_b} ({100*only_b/n_v:.2f}%) | Only Sell TP: {only_s} ({100*only_s/n_v:.2f}%)", flush=True)
    print(f"  BOTH Hit TP (Whipsaw): {both_tp} ({100*both_tp/n_v:.2f}%) | BOTH Fail / Chop Trap: {both_fail} ({100*both_fail/n_v:.2f}%)", flush=True)
    print(f"  y3 (3-Class) dist: Class0(Noise)={np.mean(y3[valid]==0)*100:.2f}%, Class1(Buy)={np.mean(y3[valid]==1)*100:.2f}%, Class2(Sell)={np.mean(y3[valid]==2)*100:.2f}%", flush=True)
    print(f"  yb=1 rate: {np.mean(yb[valid]==1)*100:.2f}% | ys=1 rate: {np.mean(ys[valid]==1)*100:.2f}%", flush=True)

    # 2. Run all 4 formulations across identical 20K OOS on 117F & B1 R:R 1.5
    i_l = []
    pb_up, ps_up = [], []
    pb_dir, ps_dir = [], []
    pb_m3, ps_m3, p0_m3 = [], [], []
    pb_db, ps_db = [], []
    last_models = {}

    for fn, fs, fe in folds:
        tr = np.arange(0, fs - 96); te = np.arange(fs, fe)
        i_l.append(te)

        # A. 2-Class Biasa (Horizon Close Up vs Down)
        c_up = LGBMClassifier(**P_BIN).fit(X[tr], y_up48[tr])
        p_u = c_up.predict_proba(X[te])[:, 1]
        pb_up.append(p_u); ps_up.append(1.0 - p_u)

        # B. 2-Class Biasa (Filtered only directional bars yb != ys: 1=Buy, 0=Sell)
        dir_tr = tr[yb[tr] != ys[tr]]
        y_dir = (yb[dir_tr] == 1).astype(int)
        c_dir = LGBMClassifier(**P_BIN).fit(X[dir_tr], y_dir)
        p_d = c_dir.predict_proba(X[te])[:, 1]
        pb_dir.append(p_d); ps_dir.append(1.0 - p_d)

        # C. 3-Class Monolithic Softmax (same 117F & B1 targets)
        c_m3 = LGBMClassifier(**P_LGBM_M).fit(X[tr], y3[tr])
        pm3 = c_m3.predict_proba(X[te])
        p0_m3.append(pm3[:, 0]); pb_m3.append(pm3[:, 1]); ps_m3.append(pm3[:, 2])

        # D. 2x2-Class Dual Binary (PRO-V30-117F)
        cb = LGBMClassifier(**P_BIN).fit(X[tr], yb[tr])
        cs = LGBMClassifier(**P_BIN).fit(X[tr], ys[tr])
        pb_db.append(cb.predict_proba(X[te])[:, 1])
        ps_db.append(cs.predict_proba(X[te])[:, 1])

        if fn == "F4":
            last_models = {"dir": c_dir, "m3": c_m3, "buy": cb, "sell": cs}

    i20 = np.concatenate(i_l)
    yb20, ys20, y3_20 = yb[i20], ys[i20], y3[i20]
    dir_msk = np.isin(y3_20, [1, 2])
    y_dir_gt = (y3_20[dir_msk] == 1).astype(int)

    print("\n=== [2] PERBANDINGAN APPLE-TO-APPLE (SEMUA PAKAI 117F + B1 R:R 1.5 DI 20K OOS) ===", flush=True)
    configs = [
        ("1A. 2-Class Biasa (Close Up/Down, edge>=0.05)", pb_up, ps_up, 0.05, 0.0, 0.0),
        ("1B. 2-Class Biasa (Buy vs Sell TP, edge>=0.05)", pb_dir, ps_dir, 0.05, 0.0, 0.0),
        ("1C. 2-Class Biasa (Buy vs Sell TP, edge>=0.12)", pb_dir, ps_dir, 0.12, 0.0, 0.0),
        ("2A. 3-Class Softmax (117F B1, edge>=0.05)",     pb_m3, ps_m3, 0.05, 0.0, 0.0),
        ("2B. 3-Class Softmax (117F B1, edge>=0.05+p>=.35)", pb_m3, ps_m3, 0.05, 0.36, 0.35),
        ("3.  2x2-Class Dual Binary (PRO-V30-117F)",       pb_db, ps_db, 0.05, 0.36, 0.35),
    ]
    for name, pb_l, ps_l, em_v, tb_v, ts_v in configs:
        pb_a = np.concatenate(pb_l); ps_a = np.concatenate(ps_l)
        d_auc = roc_auc_score(y_dir_gt, pb_a[dir_msk] / np.maximum(pb_a[dir_msk] + ps_a[dir_msk], 1e-9))
        r = sim_b1_with_diag(i20, pb_a, ps_a, cl, hi, lo, sb_b1, ss_b1, atr_u, vr, mtf, gk, yb, ys, em=em_v, tb=tb_v, ts=ts_v, cds=2)
        print(f"  {name:48s} | DirAUC={d_auc:.4f} | Tr={r['Tr']:4d} | WR={r['WR_Net']:5.2f}% | PnL=${r['PnL']:+8.2f} | PF={r['PF']:4.2f} | DD=${r['DD']:6.2f} | MaxL={r['MaxLossStreak']:2d}x | ChopTrap={r['ChopTrapPct']:5.2f}%", flush=True)

    pb_m3a = np.concatenate(pb_m3); ps_m3a = np.concatenate(ps_m3); p0_m3a = np.concatenate(p0_m3)
    pb_dba = np.concatenate(pb_db); ps_dba = np.concatenate(ps_db)
    print("\n=== [3] ANATOMI PROBABILITAS & FILTERING CHOP PADA 20K BAR OOS ===", flush=True)
    print(f"  3-Class Softmax mean proba: P(Noise)={p0_m3a.mean()*100:.2f}%, P(Buy)={pb_m3a.mean()*100:.2f}%, P(Sell)={ps_m3a.mean()*100:.2f}% | Sum(B+S)={(pb_m3a+ps_m3a).mean()*100:.2f}%", flush=True)
    print(f"  Dual Binary AUC_Buy={roc_auc_score(yb20, pb_dba):.4f}, AUC_Sell={roc_auc_score(ys20, ps_dba):.4f}", flush=True)
    print(f"  Dual Binary mean proba: P(Buy)={pb_dba.mean()*100:.2f}%, P(Sell)={ps_dba.mean()*100:.2f}% | % bar disaring karena kedua prob rendah (P_B<.36 & P_S<.35): {np.mean((pb_dba<0.36)&(ps_dba<0.35))*100:.2f}%", flush=True)
    dead_chop = (yb20 == 0) & (ys20 == 0)
    print(f"  Di zona Dead Chop nyata (yb=0 & ys=0): Dual Binary Avg(P_B+P_S)={(pb_dba[dead_chop]+ps_dba[dead_chop]).mean()*100:.2f}% vs Non-Chop={(pb_dba[~dead_chop]+ps_dba[~dead_chop]).mean()*100:.2f}%", flush=True)

    print("\n=== [4] SPESIALISASI FITUR (TOP-7 GAIN FOLD 4: MODEL BUY vs MODEL SELL vs 3-CLASS) ===", flush=True)
    for lbl, clf in [("Dual Binary: clf_buy", last_models["buy"]), ("Dual Binary: clf_sell", last_models["sell"]), ("3-Class Softmax", last_models["m3"])]:
        imp = clf.booster_.feature_importance(importance_type="gain")
        pct = 100.0 * imp / max(imp.sum(), 1e-9)
        top_idx = np.argsort(pct)[::-1][:7]
        top_str = ", ".join([f"{f117[k]} ({pct[k]:.1f}%)" for k in top_idx])
        print(f"  {lbl:22s}: {top_str}", flush=True)

    print(f"\nDone in {time.time()-t0:.1f}s.", flush=True)

if __name__ == "__main__":
    main()
