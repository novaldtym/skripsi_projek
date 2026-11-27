# -*- coding: utf-8 -*-
"""
REF-31 (Core-67F) Audit & Diagnostics:
  1. Clean LightGBM hyperparameter comparison on Core-67F 3-Class vs XGBoost (checking if LGBM beats XGB).
  2. Full 11-month (Jan-Nov 2026) monthly PnL & WR breakdown across:
     - REF-31 67F (3-Class LGBM Tuned & Best LGBM)
     - 67F 3-Class XGBoost
     - 67F Dual Binary
     - PRO-V30-117F Dual Binary
  3. Unseen (20-26 Nov 2026) forensic trade breakdown explaining why Dual Binary 67F was -$20.89 vs PRO-V30 +$100+.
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
from sklearn.metrics import roc_auc_score, f1_score, log_loss, accuracy_score

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
import real_macro_pipeline as rmp
import ref29_pro_engine as r29
import ref30_pro_engine as r30
from scratch.design_and_benchmark_v30 import fetch_rates, make_bin_labels, mc_bootstrap, P_BIN, H_MAX
from scratch.explain_dual_binary_mechanism import make_3class_b1
from scratch.compare_3class_vs_2bin_streaks import streak_stats

def sim_with_months(idx_arr, pb_arr, ps_arr, cl, hi, lo, hi_sh, lo_sh, sb, ss, atr_u, vr, mtf, gk, dt_idx,
                    em=0.05, tb=0.36, ts=0.35, cds=2, use_wick_shock=False):
    hi_u = hi_sh if use_wick_shock else hi
    lo_u = lo_sh if use_wick_shock else lo
    nets = []; times = []; rsns = []; dirs = []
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
        nets.append(net); times.append(dt_idx[g_i]); rsns.append(rsn); dirs.append(s)
        if net <= 0: st_c = (st_c + 1) if st_d == s else 1; st_d = s; last_l = ex - int(idx_arr[0])
        else: st_d = 0; st_c = 0
        i = max((ex - int(idx_arr[0])) + 1, i + 1)

    arr = np.array(nets, dtype=float)
    if len(arr) == 0:
        return dict(Tr=0, WR=0.0, PnL=0.0, PF=0.0, DD=0.0, MaxL=0, Monthly={}, nets=arr, rsns=rsns, dirs=dirs)
    gw = float(arr[arr > 0].sum()); gl = float(-arr[arr <= 0].sum())
    eq = np.cumsum(arr); pk = np.maximum(0.0, np.maximum.accumulate(eq))
    _, max_l, _ = streak_stats(arr)
    df_t = pd.DataFrame({"t": pd.to_datetime(times), "net": arr})
    df_t["ym"] = df_t["t"].dt.strftime("%Y-%m")
    mo = df_t.groupby("ym")["net"].agg(["count", lambda s: round(100.0 * np.mean(s > 0), 1), "sum"])
    mo.columns = ["tr", "wr", "pnl"]
    return dict(
        Tr=len(arr), WR=round(100.0 * np.mean(arr > 0), 2), PnL=round(float(arr.sum()), 2),
        PF=round(gw / max(gl, 1e-9), 2), DD=round(float(np.max(np.maximum(0.0, pk - eq))), 2),
        MaxL=max_l, Monthly=mo.round(2).to_dict(orient="index"),
        WinM=f"{int((mo['pnl']>0).sum())}/{len(mo)}", nets=arr, rsns=rsns, dirs=dirs, times=times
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

    print("=== [PART 1] TUNING LIGHTGBM REF-31 (67F 3-CLASS) VS XGBOOST ===", flush=True)
    lgb_cfgs = [
        ("XGBoost (Depth4 Hist)", "xgb", dict(n_estimators=220, max_depth=4, learning_rate=0.025, subsample=0.8, colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, tree_method="hist", eval_metric="mlogloss", random_state=42, n_jobs=-1)),
        ("LGBM Old P_LGBM_M (mg=0.02, cs=.6)", "lgb", dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025, max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1, colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)),
        ("LGBM T1 (mg=0.0, mc=40, cs=.7, l2=4)", "lgb", dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025, max_depth=4, num_leaves=15, min_child_samples=40, subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_alpha=1.0, reg_lambda=4.0, min_split_gain=0.0, n_jobs=-1, verbose=-1, random_state=42)),
        ("LGBM T2 (mg=0.0, mc=30, d5 l24, l2=3)", "lgb", dict(objective="multiclass", num_class=3, n_estimators=250, learning_rate=0.02, max_depth=5, num_leaves=24, min_child_samples=30, subsample=0.8, subsample_freq=1, colsample_bytree=0.65, reg_alpha=1.5, reg_lambda=3.0, min_split_gain=0.0, n_jobs=-1, verbose=-1, random_state=42)),
        ("LGBM T3 (mg=0.0, mc=50, d4 l15, n300)", "lgb", dict(objective="multiclass", num_class=3, n_estimators=300, learning_rate=0.02, max_depth=4, num_leaves=15, min_child_samples=50, subsample=0.8, subsample_freq=1, colsample_bytree=0.75, reg_alpha=1.0, reg_lambda=5.0, min_split_gain=0.0, n_jobs=-1, verbose=-1, random_state=42)),
        ("LGBM T4 (mg=0.0, mc=60, d3 l8, n280)", "lgb", dict(objective="multiclass", num_class=3, n_estimators=280, learning_rate=0.025, max_depth=3, num_leaves=8, min_child_samples=60, subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_alpha=1.5, reg_lambda=5.0, min_split_gain=0.0, n_jobs=-1, verbose=-1, random_state=42)),
    ]

    monthly_store = {}
    unseen_store = {}
    for cname, kind, params in lgb_cfgs:
        i_l, pb_l, ps_l, p3_l, y_l, fp = [], [], [], [], [], []
        u_pred = None
        for fn, fs, fe in folds:
            tr = np.arange(0, fs - 96); te = np.arange(fs, fe)
            clf = (XGBClassifier(**params) if kind == "xgb" else LGBMClassifier(**params)).fit(X67[tr], y3[tr])
            pr = clf.predict_proba(X67[te])
            i_l.append(te); pb_l.append(pr[:, 1]); ps_l.append(pr[:, 2]); p3_l.append(pr); y_l.append(y3[te])
            fp.append(sim_with_months(te, pr[:, 1], pr[:, 2], cl, hi, lo, hi_sh, lo_sh, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index)["PnL"])
            if fn == "F4":
                wu = np.arange(unseen_i, len(b) - 1)
                pru = clf.predict_proba(X67[wu])
                u_pred = (wu, pru[:, 1], pru[:, 2])

        trp = np.arange(0, aug30_i - 96); wp = np.arange(aug30_i, aug30_i + 5000)
        clfp = (XGBClassifier(**params) if kind == "xgb" else LGBMClassifier(**params)).fit(X67[trp], y3[trp])
        prp = clfp.predict_proba(X67[wp])

        i20 = np.concatenate(i_l); pb20 = np.concatenate(pb_l); ps20 = np.concatenate(ps_l)
        p3_20 = np.vstack(p3_l); y20 = np.concatenate(y_l)
        msk = np.isin(y20, [1, 2])
        ovr = roc_auc_score(y20, p3_20, multi_class="ovr")
        dauc = roc_auc_score((y20[msk] == 1).astype(int), pb20[msk] / np.maximum(pb20[msk] + ps20[msk], 1e-9))
        f1m = f1_score(y20, np.argmax(p3_20, axis=1), average="macro") * 100.0
        ll = log_loss(y20, p3_20)
        r20 = sim_with_months(i20, pb20, ps20, cl, hi, lo, hi_sh, lo_sh, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index)
        rp  = sim_with_months(wp, prp[:, 1], prp[:, 2], cl, hi, lo, hi_sh, lo_sh, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index)
        ru  = sim_with_months(*u_pred, cl, hi, lo, hi_sh, lo_sh, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index)
        rw  = sim_with_months(i20, pb20, ps20, cl, hi, lo, hi_sh, lo_sh, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index, use_wick_shock=True)
        mc  = mc_bootstrap(r20["nets"])
        print(f"  {cname:38s} | OvR={ovr:.4f} Dir={dauc:.4f} F1={f1m:.2f}% LL={ll:.4f} | Tr={r20['Tr']} WR={r20['WR']}% PnL=${r20['PnL']:+8.2f} PF={r20['PF']} DD=${r20['DD']:.2f} MaxL={r20['MaxL']:2d}x WinM={r20['WinM']} F={[round(x,0) for x in fp]} | Pap=${rp['PnL']:+6.2f} Uns=${ru['PnL']:+6.2f} Wick=${rw['PnL']:+6.2f} MC={mc['WinQtr']}%/R={mc['Ruin500']}%", flush=True)
        if kind == "xgb" or "Old P_LGBM_M" in cname or "T4" in cname or "T3" in cname or "T1" in cname:
            monthly_store[cname] = r20["Monthly"]
            unseen_store[cname] = ru

    # Also collect Dual Binary 67F and PRO-V30-117F monthly + unseen details
    for dname, Xm in [("DualBinary 67F", X67), ("PRO-V30 117F", X117)]:
        i_l, pb_l, ps_l = [], [], []
        u_pred = None
        for fn, fs, fe in folds:
            tr = np.arange(0, fs - 96); te = np.arange(fs, fe)
            cb = LGBMClassifier(**P_BIN).fit(Xm[tr], yb[tr]); cs = LGBMClassifier(**P_BIN).fit(Xm[tr], ys[tr])
            i_l.append(te); pb_l.append(cb.predict_proba(Xm[te])[:, 1]); ps_l.append(cs.predict_proba(Xm[te])[:, 1])
            if fn == "F4":
                wu = np.arange(unseen_i, len(b) - 1)
                u_pred = (wu, cb.predict_proba(Xm[wu])[:, 1], cs.predict_proba(Xm[wu])[:, 1])
        r20 = sim_with_months(np.concatenate(i_l), np.concatenate(pb_l), np.concatenate(ps_l), cl, hi, lo, hi_sh, lo_sh, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index)
        ru  = sim_with_months(*u_pred, cl, hi, lo, hi_sh, lo_sh, sb_b1, ss_b1, atr_u, vr, mtf, gk, b.index)
        monthly_store[dname] = r20["Monthly"]
        unseen_store[dname] = ru

    print("\n=== [PART 2] BREAKDOWN PNL BULANAN (11 BULAN 2026: JAN - NOV) ===", flush=True)
    months = sorted(monthly_store["PRO-V30 117F"].keys())
    show_keys = ["LGBM Old P_LGBM_M (mg=0.02, cs=.6)", "XGBoost (Depth4 Hist)", "DualBinary 67F", "PRO-V30 117F"]
    # Also include best tuned LGBM if different
    print(f"  {'Bulan':7s} | {'REF31-LGBM(Old)':>16s} | {'XGB-67F(3Cls)':>16s} | {'DualBin-67F':>16s} | {'PRO-V30-117F':>16s}", flush=True)
    for m in months:
        vals = []
        for k in show_keys:
            d = monthly_store[k].get(m, {"tr": 0, "wr": 0.0, "pnl": 0.0})
            vals.append(f"${d['pnl']:+7.2f}({d['wr']:4.1f}%)")
        print(f"  {m:7s} | {vals[0]:>16s} | {vals[1]:>16s} | {vals[2]:>16s} | {vals[3]:>16s}", flush=True)

    print("\n=== [PART 3] FORENSIK UNSEEN 20-26 NOV 2026 (KENAPA DUALBIN 67F -$20.89 VS PRO-V30 +$100?) ===", flush=True)
    for k in ["LGBM Old P_LGBM_M (mg=0.02, cs=.6)", "LGBM T1 (mg=0.0, mc=40, cs=.7, l2=4)", "LGBM T4 (mg=0.0, mc=60, d3 l8, n280)", "XGBoost (Depth4 Hist)", "DualBinary 67F", "PRO-V30 117F"]:
        ru = unseen_store[k]
        tp_c = ru["rsns"].count("TP"); sl_c = ru["rsns"].count("SL"); tm_c = ru["rsns"].count("TIME")
        b_c = ru["dirs"].count(1); s_c = ru["dirs"].count(-1)
        print(f"  {k:38s} | Tr={ru['Tr']:2d} (B={b_c},S={s_c} | TP={tp_c},SL={sl_c},TM={tm_c}) | WR={ru['WR']:5.2f}% | PnL=${ru['PnL']:+7.2f} | DD=${ru['DD']:6.2f}", flush=True)

    print(f"\nDone in {time.time()-t0:.1f}s.", flush=True)

if __name__ == "__main__":
    main()
