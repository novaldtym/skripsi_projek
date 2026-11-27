# -*- coding: utf-8 -*-
r"""
Diagnostik Komprehensif untuk Menjawab Audit 7,0/10 -> Siap Kunci 100%:
  1. Uji Anti-Leakage: Future Perturbation Test + Prefix Invariance + H1/H4/DXY Timestamp + Missing/Zero Audit
  2. Perbandingan Entry Sim A (close[t]) vs Sim B (open[t+1] kausal) vs Sim C (open[t+1] + spread aktual)
  3. Controlled Permutation Null Test (2.000 permutasi pada timestamp sinyal IDENTIK)
  4. Perbandingan Terkendali 97 Fitur (NewDXY-97F) vs 67 Fitur (REF-31) pada partisi & aturan identik
  5. Reconcile Unseen (2026-11-20 11:15 .. 2026-11-26 15:45) + Real Tree Trace dari model_skripsi_ref31_canonical_5k.pkl
"""
import os
import sys
import time
import warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import joblib
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score, log_loss

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
import ref29_pro_engine as r29
import ref31_engine as r31
from scratch.design_and_benchmark_v30 import fetch_rates, P_LGBM_M, H_MAX
from scratch.explain_dual_binary_mechanism import make_3class_b1
from scratch.compare_3class_vs_2bin_streaks import streak_stats


def sim_dss(idx_arr, pb_arr, ps_arr, op, cl, hi, lo, sp_pts, sb, ss, atr_u, vr, mtf, gk, dt_idx,
            entry_mode="close", friction_mode="fixed_035", slip_usd=0.20,
            em=0.05, tb=0.36, ts=0.35, cds=2):
    trades = []
    i = 0; n = len(idx_arr); st_d = 0; st_c = 0; last_l = -999
    while i < n - 1:
        g_i = int(idx_arr[i]); pb = float(pb_arr[i]); ps = float(ps_arr[i]); diff = pb - ps
        if diff >= em and pb >= tb: s = 1
        elif -diff >= em and ps >= ts: s = -1
        else: i += 1; continue
        if cds > 0 and s == st_d and st_c >= cds and (i - last_l) < 6: i += 1; continue
        if g_i + 1 >= len(cl): break

        sd = float(sb[g_i] if s == 1 else ss[g_i])
        tp_base = max(sd * 1.5, float(atr_u[g_i]))
        td = tp_base
        aligned = (s == 1 and mtf[g_i] > 0) or (s == -1 and mtf[g_i] < 0)
        tp_rule = "Base_1.5x"
        if vr[g_i] >= 1.05 and aligned and abs(diff) >= 0.08:
            td = max(tp_base, sd * 1.65)
            tp_rule = "TrendBoost_1.65x"
        elif gk[g_i] < 0.70 and not aligned:
            td = min(tp_base, sd * 1.25)
            tp_rule = "ChopLock_1.25x"

        en_idx = g_i if entry_mode == "close" else (g_i + 1)
        en = float(cl[g_i]) if entry_mode == "close" else float(op[g_i + 1])
        scan_start = g_i + 1  # both close[g_i] and open[g_i+1] evolve through bar g_i+1 .. g_i+H_MAX
        ex = min(g_i + H_MAX, len(cl) - 1)
        rp = (float(cl[ex]) - en) if s == 1 else (en - float(cl[ex]))
        rsn = "TIME"
        for j in range(scan_start, min(g_i + H_MAX + 1, len(cl))):
            fav = (float(hi[j]) - en) if s == 1 else (en - float(lo[j]))
            adv = (float(lo[j]) - en) if s == 1 else (en - float(hi[j]))
            if adv <= -sd:
                rp = -sd; ex = j; rsn = "SL"; break
            if fav >= td:
                rp = td; ex = j; rsn = "TP"; break

        if friction_mode == "fixed_035":
            cost = 0.35
        elif friction_mode == "spread_plus_slip":
            cost = float(sp_pts[en_idx]) * 0.001 + slip_usd
        else:
            cost = float(sp_pts[en_idx]) * 0.001

        net = rp - cost
        trades.append(dict(
            signal_idx=g_i, signal_time=str(dt_idx[g_i]),
            entry_idx=en_idx, entry_time=str(dt_idx[en_idx]),
            exit_idx=ex, exit_time=str(dt_idx[ex]),
            dir=("BUY" if s == 1 else "SELL"),
            entry_px=round(en, 3), exit_px=round(en + (rp if s == 1 else -rp), 3),
            sl_usd=round(sd, 3), tp_usd=round(td, 3), tp_rule=tp_rule,
            rsn=rsn, gross_usd=round(rp, 3), cost_usd=round(cost, 3), net=round(net, 3),
            ym=pd.Timestamp(dt_idx[g_i]).strftime("%Y-%m"),
        ))
        if net <= 0:
            st_c = (st_c + 1) if st_d == s else 1; st_d = s; last_l = ex - int(idx_arr[0])
        else:
            st_d = 0; st_c = 0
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


def eval_single_trade_path(g_i, s, entry_mode, op, cl, hi, lo, sp_pts, sb, ss, atr_u, vr, mtf, gk, diff_abs):
    sd = float(sb[g_i] if s == 1 else ss[g_i])
    tp_base = max(sd * 1.5, float(atr_u[g_i]))
    td = tp_base
    aligned = (s == 1 and mtf[g_i] > 0) or (s == -1 and mtf[g_i] < 0)
    if vr[g_i] >= 1.05 and aligned and diff_abs >= 0.08:
        td = max(tp_base, sd * 1.65)
    elif gk[g_i] < 0.70 and not aligned:
        td = min(tp_base, sd * 1.25)
    en_idx = g_i if entry_mode == "close" else (g_i + 1)
    en = float(cl[g_i]) if entry_mode == "close" else float(op[g_i + 1])
    ex = min(g_i + H_MAX, len(cl) - 1)
    rp = (float(cl[ex]) - en) if s == 1 else (en - float(cl[ex]))
    for j in range(g_i + 1, min(g_i + H_MAX + 1, len(cl))):
        fav = (float(hi[j]) - en) if s == 1 else (en - float(lo[j]))
        adv = (float(lo[j]) - en) if s == 1 else (en - float(hi[j]))
        if adv <= -sd: rp = -sd; break
        if fav >= td:  rp = td;  break
    return rp - 0.35


def main():
    t0 = time.time()
    ok = mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe") or mt5.initialize()
    assert ok
    for s in ["XAUUSD", "DXY"]: mt5.symbol_select(s, True)
    m_m15 = fetch_rates("XAUUSD", mt5.TIMEFRAME_M15, 75000)
    m_h1  = fetch_rates("XAUUSD", mt5.TIMEFRAME_H1, 35000)
    m_h4  = fetch_rates("XAUUSD", mt5.TIMEFRAME_H4, 12000)
    m_dm15 = fetch_rates("DXY", mt5.TIMEFRAME_M15, 75000)
    m_dh1  = fetch_rates("DXY", mt5.TIMEFRAME_H1, 35000)
    m_dh4  = fetch_rates("DXY", mt5.TIMEFRAME_H4, 12000)
    mt5.shutdown()

    # Kunci pool persis s.d. 2026-11-26 15:45:00 agar reproduktif 100%
    df_m15 = m_m15[m_m15.index <= pd.Timestamp("2026-11-26 15:45:00")].copy()
    df_m15 = df_m15[df_m15.index >= max(df_m15.index[0], m_dm15.index[0])]
    dxy_al = pd.merge_asof(
        pd.DataFrame({"time": df_m15.index}).sort_values("time"),
        m_dm15.rename_axis("dt").reset_index().sort_values("dt"),
        left_on="time", right_on="dt", direction="backward",
    ).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

    print("=== 1. ANTI-LEAKAGE TESTS (FUTURE PERTURBATION & PREFIX INVARIANCE) ===")
    b_full, f67, sb_all, ss_all, atr_all = r31.extract_ref31_67_features(
        df_m15, df_h1=m_h1, df_h4=m_h4, df_dxy=dxy_al, df_dxy_h1=m_dh1, df_dxy_h4=m_dh4
    )
    t_cut = pd.Timestamp("2026-09-03 22:30:00")
    # Prefix truncation
    df_pre = df_m15[df_m15.index <= t_cut].copy()
    dxy_pre = dxy_al[dxy_al.index <= t_cut].copy()
    h1_pre = m_h1[m_h1.index + pd.Timedelta(hours=1) <= t_cut].copy()
    h4_pre = m_h4[m_h4.index + pd.Timedelta(hours=4) <= t_cut].copy()
    dh1_pre = m_dh1[m_dh1.index <= t_cut].copy()
    dh4_pre = m_dh4[m_dh4.index <= t_cut].copy()
    b_pre, _, _, _, _ = r31.extract_ref31_67_features(
        df_pre, df_h1=h1_pre, df_h4=h4_pre, df_dxy=dxy_pre, df_dxy_h1=dh1_pre, df_dxy_h4=dh4_pre
    )
    std_ts = pd.Timestamp("2024-07-01 00:00:00")
    chk_idx = b_pre.index[b_pre.index >= std_ts]
    pref_diff = np.abs(b_full.loc[chk_idx, f67].values - b_pre.loc[chk_idx, f67].values)
    max_pref = float(np.max(pref_diff))
    pref_cols = [(f67[c], float(np.max(pref_diff[:, c]))) for c in range(len(f67)) if np.max(pref_diff[:, c]) > 1e-12]
    print(f"  Prefix Invariance (N={len(chk_idx)} bars <= {t_cut}): max_diff = {max_pref:.3e} | non-zero cols = {pref_cols}")

    # Future perturbation test
    df_pert = df_m15.copy()
    fut_m = df_pert.index > t_cut
    df_pert.loc[fut_m, ["open", "high", "low", "close"]] *= 2.5
    dxy_pert = dxy_al.copy()
    dxy_pert.loc[dxy_pert.index > t_cut, ["open", "high", "low", "close"]] *= 1.8
    h1_pert = m_h1.copy()
    h1_pert.loc[h1_pert.index + pd.Timedelta(hours=1) > t_cut, ["open", "high", "low", "close"]] *= 2.5
    h4_pert = m_h4.copy()
    h4_pert.loc[h4_pert.index + pd.Timedelta(hours=4) > t_cut, ["open", "high", "low", "close"]] *= 2.5
    dh1_pert = m_dh1.copy()
    dh1_pert.loc[dh1_pert.index > t_cut, ["open", "high", "low", "close"]] *= 1.8
    dh4_pert = m_dh4.copy()
    dh4_pert.loc[dh4_pert.index > t_cut, ["open", "high", "low", "close"]] *= 1.8

    b_pert, _, _, _, _ = r31.extract_ref31_67_features(
        df_pert, df_h1=h1_pert, df_h4=h4_pert, df_dxy=dxy_pert, df_dxy_h1=dh1_pert, df_dxy_h4=dh4_pert
    )
    pert_diff = np.abs(b_full.loc[chk_idx, f67].values - b_pert.loc[chk_idx, f67].values)
    max_pert = float(np.max(pert_diff))
    pert_cols = [(f67[c], float(np.max(pert_diff[:, c]))) for c in range(len(f67)) if np.max(pert_diff[:, c]) > 1e-12]
    print(f"  Future Perturbation (corrupt all bars > {t_cut}): max_diff = {max_pert:.3e} | leaked cols = {pert_cols}")

    # Missing/Zero Audit on 67F
    std_i = b_full.index.get_indexer([std_ts], method="bfill")[0]
    b = b_full.iloc[std_i:].copy()
    df_sub = df_m15.iloc[std_i:].copy()
    sb_b1 = sb_all[std_i:].astype(float); ss_b1 = ss_all[std_i:].astype(float); atr_u = atr_all[std_i:].astype(float)
    cl = b["close"].values.astype(float); op = b["open"].values.astype(float)
    hi = b["high"].values.astype(float); lo = b["low"].values.astype(float)
    sp = df_sub["spread"].values.astype(float)
    vr = b["VarRatio_4_16"].values.astype(float); mtf = b["MTF_Trend_Align"].values.astype(float); gk = b["GK_Vol_Ratio"].values.astype(float)
    tb_b1 = np.maximum(sb_b1 * 1.5, atr_u); ts_b1 = np.maximum(ss_b1 * 1.5, atr_u)
    y3 = make_3class_b1(cl, hi, lo, sb_b1, ss_b1, tb_b1, ts_b1)
    X67 = b[f67].values.astype(float)

    sep06_i = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
    fs4, fe4 = sep06_i, sep06_i + 5000
    tr4 = np.arange(0, fs4 - 96); te4 = np.arange(fs4, fe4)
    un_idx = np.arange(fe4, len(b))
    print(f"  Exact sizes: train={len(tr4)}, purge=96, 5k={len(te4)}, total_canon={fe4+48}, unseen={len(un_idx)} ({b.index[un_idx[0]]}..{b.index[un_idx[-1]]})")

    zero_pcts = [(c, round(100.0 * float(np.mean(b[c].values[:fe4] == 0.0)), 2)) for c in f67]
    top_zeros = sorted(zero_pcts, key=lambda x: -x[1])[:8]
    print(f"  NaN/Inf in X67: nan={int(np.isnan(X67).sum())}, inf={int(np.isinf(X67).sum())} | Top zero% features: {top_zeros}")

    print("\n=== 2. ENTRY MODE & COST COMPARISON (CLOSE[t] vs OPEN[t+1] CAUSAL) ===")
    clf67 = LGBMClassifier(**P_LGBM_M).fit(X67[tr4], y3[tr4])
    pr5 = clf67.predict_proba(X67[te4])
    pr_un = clf67.predict_proba(X67[un_idx])

    folds = [("F1", sep06_i - 15000, sep06_i - 10000), ("F2", sep06_i - 10000, sep06_i - 5000),
             ("F3", sep06_i - 5000, sep06_i), ("F4", sep06_i, sep06_i + 5000)]
    i_l, pb_l, ps_l = [], [], []
    for fn, fs, fe in folds:
        prf = LGBMClassifier(**P_LGBM_M).fit(X67[np.arange(0, fs - 96)], y3[np.arange(0, fs - 96)]).predict_proba(X67[np.arange(fs, fe)])
        i_l.append(np.arange(fs, fe)); pb_l.append(prf[:, 1]); ps_l.append(prf[:, 2])
    i20, pb20, ps20 = np.concatenate(i_l), np.concatenate(pb_l), np.concatenate(ps_l)

    for emode, fmode, lbl in [
        ("close", "fixed_035", "Sim A: Close[t] + Fixed $0.35"),
        ("next_open", "fixed_035", "Sim B: Next-Open[t+1] + Fixed $0.35"),
        ("next_open", "spread_plus_slip", "Sim C: Next-Open[t+1] + ActualSpread + $0.20 slip"),
    ]:
        r5 = sim_dss(te4, pr5[:, 1], pr5[:, 2], op, cl, hi, lo, sp, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index, entry_mode=emode, friction_mode=fmode)
        r20 = sim_dss(i20, pb20, ps20, op, cl, hi, lo, sp, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index, entry_mode=emode, friction_mode=fmode)
        ru = sim_dss(un_idx, pr_un[:, 1], pr_un[:, 2], op, cl, hi, lo, sp, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index, entry_mode=emode, friction_mode=fmode)
        avg_c = float(r5["df"]["cost_usd"].mean()) if len(r5["df"]) else 0.0
        print(f"  {lbl:48s} | 5K: Tr={r5['Tr']} WR={r5['WR']}% PnL=${r5['PnL']:+.2f} PF={r5['PF']} DD=${r5['DD']:.2f} (AvgCost=${avg_c:.3f})")
        print(f"    {'':48s} | 20K: Tr={r20['Tr']} WR={r20['WR']}% PnL=${r20['PnL']:+.2f} PF={r20['PF']} DD=${r20['DD']:.2f} | Unseen({len(un_idx)}): Tr={ru['Tr']} WR={ru['WR']}% PnL=${ru['PnL']:+.2f} DD=${ru['DD']:.2f}")

    print("\n=== 3. CONTROLLED PERMUTATION NULL TEST (2,000 SIMS AT IDENTICAL ENTRY TIMESTAMPS) ===")
    r20_base = sim_dss(i20, pb20, ps20, op, cl, hi, lo, sp, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index, entry_mode="next_open", friction_mode="fixed_035")
    df_t20 = r20_base["df"]
    sig_indices = df_t20["signal_idx"].values.astype(int)
    orig_dirs = np.where(df_t20["dir"].values == "BUY", 1, -1)
    # Precompute PnL for BOTH BUY (+1) and SELL (-1) at each exact signal timestamp
    pnl_buy_at_sig = np.array([eval_single_trade_path(g, 1, "next_open", op, cl, hi, lo, sp, sb_b1, ss_b1, atr_u, vr, mtf, gk, 0.06) for g in sig_indices])
    pnl_sell_at_sig = np.array([eval_single_trade_path(g, -1, "next_open", op, cl, hi, lo, sp, sb_b1, ss_b1, atr_u, vr, mtf, gk, 0.06) for g in sig_indices])

    rng = np.random.default_rng(42)
    N_PERM = 2000
    perm_pnls = np.empty(N_PERM)
    perm_wrs = np.empty(N_PERM)
    for k in range(N_PERM):
        shuffled_dirs = rng.permutation(orig_dirs)  # preserves exact BUY/SELL class ratio & exact timestamps
        p_arr = np.where(shuffled_dirs == 1, pnl_buy_at_sig, pnl_sell_at_sig)
        perm_pnls[k] = p_arr.sum()
        perm_wrs[k] = 100.0 * np.mean(p_arr > 0)
    pval = (np.sum(perm_pnls >= r20_base["PnL"]) + 1) / (N_PERM + 1)
    ci_lo, ci_hi = np.percentile(perm_pnls, [2.5, 97.5])
    print(f"  Identical {len(sig_indices)} timestamps, dir permutation N={N_PERM}:")
    print(f"    Perm Mean=${perm_pnls.mean():+.2f}, Std=${perm_pnls.std():.2f}, 95% CI=[${ci_lo:+.2f}, ${ci_hi:+.2f}], Max=${perm_pnls.max():+.2f}")
    print(f"    REF-31 NextOpen PnL=${r20_base['PnL']:+.2f} | Beat-rate={100*np.mean(perm_pnls >= r20_base['PnL']):.2f}% | p-value={pval:.5f}")

    print("\n=== 4. CONTROLLED 97F vs 67F BENCHMARK ON IDENTICAL SPLIT & LABELS ===")
    b97, f97, _, _, _ = r29.extract_ref27_ref28_features(
        df_m15, df_h1=m_h1, df_h4=m_h4, df_dxy=dxy_al, df_dxy_h1=m_dh1, df_dxy_h4=m_dh4
    )
    X97 = b97.iloc[std_i:][f97].values.astype(float)
    for nm, Xm in [("NewDXY-97F (Model Lama)", X97), ("REF-31-67F (Model Usulan)", X67)]:
        ts_0 = time.time()
        cm_m = LGBMClassifier(**P_LGBM_M).fit(Xm[tr4], y3[tr4])
        dt_tr = time.time() - ts_0
        prm = cm_m.predict_proba(Xm[te4])
        yp = np.argmax(prm, axis=1)
        msk = np.isin(y3[te4], [1, 2])
        oh = np.eye(3)[y3[te4]]
        acc = accuracy_score(y3[te4], yp) * 100.0
        f1m = f1_score(y3[te4], yp, average="macro") * 100.0
        ovr = roc_auc_score(y3[te4], prm, multi_class="ovr")
        dauc = roc_auc_score((y3[te4][msk] == 1).astype(int), prm[msk, 1] / np.maximum(prm[msk, 1] + prm[msk, 2], 1e-9))
        ll = log_loss(y3[te4], prm)
        brier = float(np.mean(np.sum((prm - oh) ** 2, axis=1)))
        rs = sim_dss(te4, prm[:, 1], prm[:, 2], op, cl, hi, lo, sp, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index, entry_mode="next_open")
        print(f"  {nm:28s}: t={dt_tr:.2f}s Acc={acc:.2f}% F1={f1m:.2f}% OvR={ovr:.4f} Dir={dauc:.4f} LL={ll:.4f} Brier={brier:.4f} | NextOpen5K: Tr={rs['Tr']} WR={rs['WR']}% PnL=${rs['PnL']:+.2f} DD=${rs['DD']:.2f}")

    print("\n=== 5. REAL MODEL DUMP LOGIT CHECK FOR 1 SAMPLE IN 5K OOS ===")
    can_obj = joblib.load(os.path.join(BASE_DIR, "demo_sempro", "model_skripsi_ref31_canonical_5k.pkl"))
    lgbm_pkl = can_obj["lgbm_clf"]
    # Pick bar 2026-11-04 08:15:00 (sample 01)
    s_ts = pd.Timestamp("2026-11-04 08:15:00")
    s_loc = b.index.get_loc(s_ts)
    x_row = b[f67].iloc[s_loc:s_loc+1].values.astype(float)
    raw_margins = lgbm_pkl.booster_.predict(x_row, raw_score=True)[0]
    probs_real = lgbm_pkl.predict_proba(x_row)[0]
    print(f"  Sample {s_ts} (idx={s_loc}): raw_margins={np.round(raw_margins, 6).tolist()} -> softmax={np.round(probs_real, 6).tolist()}")
    print(f"Done in {time.time()-t0:.1f}s.")


if __name__ == "__main__":
    main()
