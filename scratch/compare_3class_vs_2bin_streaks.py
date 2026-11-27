# -*- coding: utf-8 -*-
"""
Exact head-to-head stability, loss streak, monthly win rate, and equity curve audit:
  1. SKRIPSI-V27 (97F 3-Class Multiclass, Zone-SL R:R 1:2.0, em>=0.08, GK>=0.70)
  2. PRO-V29-LABA (113F Dual Binary 2x2-Class, B1 R:R 1.50 DynRR CD6)
  3. PRO-V30-117F (117F Dual Binary 2x2-Class, B1 R:R 1.50 DynRR CD6 + OR_LdnNY 4F)
  4. PRO-V30-117F Sym 1:1 (117F Dual Binary trained on 1:1 Target, em>=0.04, p>=0.50)
"""
import sys, time, warnings, json
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import MetaTrader5 as mt5
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
import ref29_pro_engine as r29
import ref30_pro_engine as r30
from scratch.design_and_benchmark_v30 import fetch_rates, make_sym_labels_v27, make_bin_labels, P_LGBM_M, P_BIN, H_MAX

def streak_stats(nets):
    max_w = max_l = cur_w = cur_l = 0
    cur_l_usd = worst_l_usd = 0.0
    for x in nets:
        if x > 0:
            cur_w += 1; max_w = max(max_w, cur_w)
            cur_l = 0; cur_l_usd = 0.0
        else:
            cur_l += 1; cur_l_usd += x
            max_l = max(max_l, cur_l)
            worst_l_usd = min(worst_l_usd, cur_l_usd)
            cur_w = 0
    return max_w, max_l, round(worst_l_usd, 2)

def sim_detailed(idx_arr, pb_arr, ps_arr, cl, hi, lo, zb, zs, sb, ss, atr_u, vr_arr, mtf_arr, gk_arr, dt_idx,
                 mode="v30", rr_override=None, em=0.05, tb=0.36, ts=0.35, gk_min=0.0, cds=2):
    nets = []; times = []; n_tp = 0; n_sl = 0; n_tm = 0
    i = 0; n = len(idx_arr); st_d = 0; st_c = 0; last_l = -999
    while i < n - 1:
        g_i = int(idx_arr[i]); pb = float(pb_arr[i]); ps = float(ps_arr[i]); diff = pb - ps
        if gk_arr[g_i] < gk_min: i += 1; continue
        if diff >= em and pb >= tb: s = 1
        elif -diff >= em and ps >= ts: s = -1
        else: i += 1; continue
        if cds > 0 and s == st_d and st_c >= cds and (i - last_l) < 6: i += 1; continue

        if mode == "v27":
            sd = float(zb[g_i] if s == 1 else zs[g_i])
            td = sd * (2.0 if rr_override is None else rr_override)
        else:
            sd = float(sb[g_i] if s == 1 else ss[g_i])
            if rr_override is not None:
                td = sd * rr_override
            else:
                td = max(sd * 1.5, float(atr_u[g_i]))
                aligned = (s == 1 and mtf_arr[g_i] > 0) or (s == -1 and mtf_arr[g_i] < 0)
                if vr_arr[g_i] >= 1.05 and aligned and abs(diff) >= 0.08:
                    td = max(td, sd * 1.65)
                elif gk_arr[g_i] < 0.70 and not aligned:
                    td = min(td, sd * 1.25)

        en = float(cl[g_i]); ex = min(g_i + H_MAX, len(cl) - 1)
        rp = (float(cl[ex]) - en) if s == 1 else (en - float(cl[ex])); rsn = "TIME"
        for j in range(g_i + 1, min(g_i + H_MAX + 1, len(cl))):
            fav = (float(hi[j]) - en) if s == 1 else (en - float(lo[j]))
            adv = (float(lo[j]) - en) if s == 1 else (en - float(hi[j]))
            if adv <= -sd: rp = -sd; ex = j; rsn = "SL"; break
            if fav >= td:  rp = td;  ex = j; rsn = "TP"; break

        net = rp - 0.35
        nets.append(net); times.append(dt_idx[g_i])
        if rsn == "TP": n_tp += 1
        elif rsn == "SL": n_sl += 1
        else: n_tm += 1

        if net <= 0: st_c = (st_c + 1) if st_d == s else 1; st_d = s; last_l = ex - int(idx_arr[0])
        else: st_d = 0; st_c = 0
        i = max((ex - int(idx_arr[0])) + 1, i + 1)

    arr = np.array(nets, dtype=float)
    wins = arr[arr > 0]; losses = arr[arr <= 0]
    gw = float(wins.sum()); gl = float(-losses.sum())
    eq = np.cumsum(arr); pk = np.maximum(0.0, np.maximum.accumulate(eq))
    dd = float(np.max(np.maximum(0.0, pk - eq)))
    max_w, max_l, worst_l_usd = streak_stats(arr)

    df_t = pd.DataFrame({"t": pd.to_datetime(times), "net": arr})
    df_t["ym"] = df_t["t"].dt.strftime("%Y-%m")
    monthly = df_t.groupby("ym")["net"].agg(["count", lambda s: round(100.0 * np.mean(s > 0), 1), "sum"])
    monthly.columns = ["tr", "wr", "pnl"]
    win_months = int((monthly["pnl"] > 0).sum())
    tot_months = len(monthly)

    # 21-point equity curve normalized over trade progress 0%..100%
    eq_with_0 = np.concatenate([[0.0], eq])
    pts_idx = np.linspace(0, len(eq_with_0) - 1, 21).astype(int)
    eq_21 = [round(float(eq_with_0[k]), 2) for k in pts_idx]

    return dict(
        Tr=len(arr), Wins=len(wins), Losses=len(losses),
        WR_TP=round(100.0 * n_tp / len(arr), 2),
        WR_Net=round(100.0 * len(wins) / len(arr), 2),
        Loss_Rate=round(100.0 * len(losses) / len(arr), 2),
        PnL=round(float(arr.sum()), 2),
        PF=round(gw / max(gl, 1e-9), 2),
        Exp=round(float(arr.mean()), 2),
        AvgWin=round(float(wins.mean()), 2) if len(wins) else 0.0,
        AvgLoss=round(float(losses.mean()), 2) if len(losses) else 0.0,
        Payoff=round(float(wins.mean() / max(-losses.mean(), 1e-9)), 2),
        DD=round(dd, 2),
        MaxWinStreak=max_w,
        MaxLossStreak=max_l,
        WorstStreakUSD=worst_l_usd,
        WinMonths=f"{win_months}/{tot_months}",
        Monthly=monthly.round(2).to_dict(orient="index"),
        Eq21=eq_21,
        n_tp=n_tp, n_sl=n_sl, n_tm=n_tm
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
    f97 = f117[:97]; f113 = f117[:113]
    std_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
    b = b_all.iloc[std_i:].copy()
    sb_b1 = sb_all[std_i:].astype(float); ss_b1 = ss_all[std_i:].astype(float); atr_u = atr_all[std_i:].astype(float)
    zb = b["Zone_SL_Buy_USD_V27"].values.astype(float); zs = b["Zone_SL_Sell_USD_V27"].values.astype(float)
    vr = b["VarRatio_4_16"].values.astype(float); mtf = b["MTF_Trend_Align"].values.astype(float); gk = b["GK_Vol_Ratio"].values.astype(float)
    cl = b["close"].values.astype(float); hi = b["high"].values.astype(float); lo = b["low"].values.astype(float)
    sep06_i = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
    folds = [("F1", sep06_i-15000, sep06_i-10000), ("F2", sep06_i-10000, sep06_i-5000), ("F3", sep06_i-5000, sep06_i), ("F4", sep06_i, sep06_i+5000)]

    y3_v27 = make_sym_labels_v27(cl, hi, lo, zb, zs, atr_u)
    tb_b1 = np.maximum(sb_b1 * 1.5, atr_u); ts_b1 = np.maximum(ss_b1 * 1.5, atr_u)
    yb_b1, ys_b1 = make_bin_labels(cl, hi, lo, sb_b1, ss_b1, tb_b1, ts_b1)
    yb_11, ys_11 = make_bin_labels(cl, hi, lo, sb_b1, ss_b1, sb_b1, ss_b1)

    def run_4fold_multi(cols, em, gk_min):
        Xm = b[cols].values.astype(float)
        i_l, pb_l, ps_l, fp = [], [], [], []
        for fn, fs, fe in folds:
            tr = np.arange(0, fs - 96); te = np.arange(fs, fe)
            clf = LGBMClassifier(**P_LGBM_M).fit(Xm[tr], y3_v27[tr])
            pr = clf.predict_proba(Xm[te])
            i_l.append(te); pb_l.append(pr[:, 1]); ps_l.append(pr[:, 2])
            rf = sim_detailed(te, pr[:, 1], pr[:, 2], cl, hi, lo, zb, zs, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index,
                              mode="v27", em=em, tb=0.0, ts=0.0, gk_min=gk_min, cds=0)
            fp.append(rf["PnL"])
        r20 = sim_detailed(np.concatenate(i_l), np.concatenate(pb_l), np.concatenate(ps_l), cl, hi, lo, zb, zs, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index,
                           mode="v27", em=em, tb=0.0, ts=0.0, gk_min=gk_min, cds=0)
        r20["FoldPnLs"] = fp
        return r20

    def run_4fold_bin(cols, yb, ys, rr_ov=None, em=0.05, tb=0.36, ts=0.35):
        Xm = b[cols].values.astype(float)
        i_l, pb_l, ps_l, fp = [], [], [], []
        for fn, fs, fe in folds:
            tr = np.arange(0, fs - 96); te = np.arange(fs, fe)
            cb = LGBMClassifier(**P_BIN).fit(Xm[tr], yb[tr]); cs = LGBMClassifier(**P_BIN).fit(Xm[tr], ys[tr])
            pb = cb.predict_proba(Xm[te])[:, 1]; ps = cs.predict_proba(Xm[te])[:, 1]
            i_l.append(te); pb_l.append(pb); ps_l.append(ps)
            rf = sim_detailed(te, pb, ps, cl, hi, lo, zb, zs, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index,
                              mode="bin", rr_override=rr_ov, em=em, tb=tb, ts=ts, gk_min=0.0, cds=2)
            fp.append(rf["PnL"])
        r20 = sim_detailed(np.concatenate(i_l), np.concatenate(pb_l), np.concatenate(ps_l), cl, hi, lo, zb, zs, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index,
                           mode="bin", rr_override=rr_ov, em=em, tb=tb, ts=ts, gk_min=0.0, cds=2)
        r20["FoldPnLs"] = fp
        return r20

    res = {
        "SKRIPSI-V27 (3-Class 97F, RR 1:2)": run_4fold_multi(f97, em=0.08, gk_min=0.70),
        "PRO-V29-LABA (2x2-Class 113F, B1 RR1.5)": run_4fold_bin(f113, yb_b1, ys_b1, rr_ov=None, em=0.05, tb=0.36, ts=0.35),
        "PRO-V30-117F (2x2-Class 117F, B1 RR1.5)": run_4fold_bin(f117, yb_b1, ys_b1, rr_ov=None, em=0.05, tb=0.36, ts=0.35),
        "PRO-V30-Sym1:1 (2x2-Class 117F, RR 1:1)": run_4fold_bin(f117, yb_11, ys_11, rr_ov=1.0, em=0.04, tb=0.50, ts=0.50),
    }

    print(f"Period: {b.index[folds[0][1]]} .. {b.index[folds[-1][2]-1]} (20,000 M15 bars = 4 Folds)\n", flush=True)
    for k, v in res.items():
        print(f"=== {k} ===", flush=True)
        print(f"  Trades={v['Tr']} (W={v['Wins']}, L={v['Losses']} | TP={v['n_tp']}, SL={v['n_sl']}, TIME={v['n_tm']})", flush=True)
        print(f"  WR_TP={v['WR_TP']}% | WR_Net={v['WR_Net']}% | LossRate={v['Loss_Rate']}%", flush=True)
        print(f"  PnL=${v['PnL']:+.2f} | PF={v['PF']} | DD=${v['DD']:.2f} | Exp=${v['Exp']:+.2f}/tr", flush=True)
        print(f"  AvgWin=${v['AvgWin']:+.2f} | AvgLoss=${v['AvgLoss']:.2f} | RealizedPayoff=1:{v['Payoff']}", flush=True)
        print(f"  MaxWinStreak={v['MaxWinStreak']}x | MaxLossStreak={v['MaxLossStreak']}x (WorstStreak=${v['WorstStreakUSD']:+.2f})", flush=True)
        print(f"  FoldPnLs={v['FoldPnLs']} | WinMonths={v['WinMonths']}", flush=True)
        print(f"  Eq21={v['Eq21']}", flush=True)
        print(f"  Monthly={json.dumps(v['Monthly'])}\n", flush=True)

    print(f"Done in {time.time()-t0:.1f}s.", flush=True)

if __name__ == "__main__":
    main()
