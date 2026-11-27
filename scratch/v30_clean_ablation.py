# -*- coding: utf-8 -*-
"""
Fast Clean Ablation of each Video Input on top of exact PRO-V29-LABA (ref29_pro_engine.py 113F):
Isolates what helps vs hurts among: Seasonality, Fibo Golden Zone, LDN/NY OR, Weekly Ret,
Rolling Walk-Forward alone, SL Cap $20, and Dynamic 1% Risk Sizing ($20/trade on $2k).
"""
import os, sys, time, warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from zoneinfo import ZoneInfo
import MetaTrader5 as mt5
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
import ref29_pro_engine as r29
from scratch.design_and_benchmark_v30 import (
    fetch_rates, extract_v30_extra_12, make_bin_labels, sim_window, mc_bootstrap, P_BIN, H_MAX
)

def sim_clean_risk(idx_arr, pb_arr, ps_arr, cl, hi, lo, hi_sh, lo_sh, zb, zs, atr_u, vr_arr, mtf_arr, gk_arr, dt_idx,
                   risk_usd=20.0, sl_cap=None, friction=0.35, use_wick_shock=False):
    hi_u = hi_sh if use_wick_shock else hi
    lo_u = lo_sh if use_wick_shock else lo
    nets = []; n_tp = 0; i = 0; n = len(idx_arr); st_d = 0; st_c = 0; last_l = -999
    while i < n - 1:
        g_i = int(idx_arr[i]); pb = float(pb_arr[i]); ps = float(ps_arr[i]); diff = pb - ps
        if diff >= 0.05 and pb >= 0.36: s = 1
        elif -diff >= 0.05 and ps >= 0.35: s = -1
        else: i += 1; continue
        if s == st_d and st_c >= 2 and (i - last_l) < 6: i += 1; continue

        sd = max(1.2 * float(zb[g_i] if s == 1 else zs[g_i]), 10.0)
        if sl_cap is not None: sd = min(sd, float(sl_cap))
        td = max(sd * 1.5, float(atr_u[g_i]))
        if sl_cap is not None: td = min(td, sd * 1.65)
        aligned = (s == 1 and mtf_arr[g_i] > 0) or (s == -1 and mtf_arr[g_i] < 0)
        if vr_arr[g_i] >= 1.05 and aligned and abs(diff) >= 0.08: td = max(td, sd * 1.65)
        elif gk_arr[g_i] < 0.70 and not aligned: td = min(td, sd * 1.25)

        en = float(cl[g_i]); ex = min(g_i + H_MAX, len(cl) - 1)
        rp = (float(cl[ex]) - en) if s == 1 else (en - float(cl[ex])); rsn = "TIME"
        for j in range(g_i + 1, min(g_i + H_MAX + 1, len(cl))):
            fav = (float(hi_u[j]) - en) if s == 1 else (en - float(lo_u[j]))
            adv = (float(lo_u[j]) - en) if s == 1 else (en - float(hi_u[j]))
            if adv <= -sd: rp = -sd; ex = j; rsn = "SL"; break
            if fav >= td:  rp = td;  ex = j; rsn = "TP"; break

        # Correct dynamic lot sizing: 0.01 lot = $1 per $1 price move -> lot = risk_usd / (sd * 100)
        lot = float(np.clip(round(risk_usd / (sd * 100.0), 2), 0.01, 0.03))
        lot_mult = lot / 0.01
        net = (rp - friction) * lot_mult
        nets.append(net)
        if rsn == "TP": n_tp += 1
        if net <= 0: st_c = (st_c + 1) if st_d == s else 1; st_d = s; last_l = ex - int(idx_arr[0])
        else: st_d = 0; st_c = 0
        i = max((ex - int(idx_arr[0])) + 1, i + 1)

    arr = np.array(nets, dtype=float)
    gw = float(arr[arr > 0].sum()); gl = float(-arr[arr <= 0].sum())
    eq = np.cumsum(arr); pk = np.maximum(0.0, np.maximum.accumulate(eq))
    return dict(Tr=len(arr), WR=round(100.0 * n_tp / max(len(arr), 1), 2), PnL=round(float(arr.sum()), 2),
                PF=round(gw / max(gl, 1e-9), 2), DD=round(float(np.max(np.maximum(0.0, pk - eq))), 2), nets=arr)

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

    b_all, f113, sb_all, ss_all, atr_all = r29.extract_ref29_113_features(
        df_m15, df_h1=m_h1, df_h4=m_h4, df_dxy=dxy_al, df_dxy_h1=m_dh1, df_dxy_h4=m_dh4
    )
    v30 = extract_v30_extra_12(b_all)
    for k, v in v30.items():
        b_all[k] = np.nan_to_num(np.asarray(v, dtype=float), nan=0.0, posinf=0.0, neginf=0.0)

    std_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
    b = b_all.iloc[std_i:].copy()
    sb_b1 = sb_all[std_i:].astype(float); ss_b1 = ss_all[std_i:].astype(float); atr_u = atr_all[std_i:].astype(float)
    aug30_i  = b.index.get_indexer([pd.Timestamp("2026-08-30 22:30:00")], method="bfill")[0]
    sep06_i  = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
    unseen_i = b.index.get_indexer([pd.Timestamp("2026-11-20 11:15:00")], method="bfill")[0]
    folds = [("F1", sep06_i-15000, sep06_i-10000), ("F2", sep06_i-10000, sep06_i-5000), ("F3", sep06_i-5000, sep06_i), ("F4", sep06_i, sep06_i+5000)]

    cl = b["close"].values.astype(float); op = b["open"].values.astype(float)
    hi = b["high"].values.astype(float); lo = b["low"].values.astype(float)
    hi_sh = np.maximum(op, cl) + 1.5 * np.maximum(0.0, hi - np.maximum(op, cl))
    lo_sh = np.minimum(op, cl) - 1.5 * np.maximum(0.0, np.minimum(op, cl) - lo)
    zb_v27 = b["Zone_SL_Buy_USD_V27"].values.astype(float); zs_v27 = b["Zone_SL_Sell_USD_V27"].values.astype(float)
    vr_arr = b["VarRatio_4_16"].values.astype(float); mtf_arr = b["MTF_Trend_Align"].values.astype(float); gk_arr = b["GK_Vol_Ratio"].values.astype(float)

    tb_b1 = np.maximum(sb_b1 * 1.5, atr_u); ts_b1 = np.maximum(ss_b1 * 1.5, atr_u)
    yb, ys = make_bin_labels(cl, hi, lo, sb_b1, ss_b1, tb_b1, ts_b1)

    groups = {
        "Season(3F)": ["V30_Is_Winter", "V30_Month_Sin", "V30_Month_Cos"],
        "FiboGZ(4F)": ["V30_Fibo_GZ_Bull", "V30_Fibo_GZ_Bear", "V30_Fibo_786_Head_B", "V30_Fibo_786_Head_S"],
        "OR_LdnNY(4F)": ["V30_Dist_LDN_OR_Hi", "V30_Dist_LDN_OR_Lo", "V30_Dist_NY_OR_Hi", "V30_Dist_NY_OR_Lo"],
        "WkRet(1F)": ["V30_Weekly_Ret_ATR"],
    }

    def eval_feats(lbl, cols, sl_cap=None, risk_usd=None):
        Xm = b[cols].values.astype(float)
        preds = {}
        for fn, fs, fe in folds:
            tr = np.arange(0, fs - 96); te = np.arange(fs, fe)
            cb = LGBMClassifier(**P_BIN).fit(Xm[tr], yb[tr])
            cs = LGBMClassifier(**P_BIN).fit(Xm[tr], ys[tr])
            preds[fn] = (te, cb.predict_proba(Xm[te])[:, 1], cs.predict_proba(Xm[te])[:, 1])
            if fn == "F4":
                wu = np.arange(unseen_i, len(b) - 1)
                preds["Unseen"] = (wu, cb.predict_proba(Xm[wu])[:, 1], cs.predict_proba(Xm[wu])[:, 1])
        trp = np.arange(0, aug30_i - 96); wp = np.arange(aug30_i, aug30_i + 5000)
        cbp = LGBMClassifier(**P_BIN).fit(Xm[trp], yb[trp]); csp = LGBMClassifier(**P_BIN).fit(Xm[trp], ys[trp])
        preds["Paper"] = (wp, cbp.predict_proba(Xm[wp])[:, 1], csp.predict_proba(Xm[wp])[:, 1])

        fp, nets = [], []
        tot_tr = tot_tp = 0
        for fn in ["F1", "F2", "F3", "F4"]:
            if risk_usd is None:
                r = sim_window(*preds[fn], cl, hi, lo, hi_sh, lo_sh, zb_v27, zs_v27, atr_u, vr_arr, mtf_arr, gk_arr, b.index, sl_cap=sl_cap)
            else:
                r = sim_clean_risk(*preds[fn], cl, hi, lo, hi_sh, lo_sh, zb_v27, zs_v27, atr_u, vr_arr, mtf_arr, gk_arr, b.index, risk_usd=risk_usd, sl_cap=sl_cap)
            fp.append(r["PnL"]); nets.append(r["nets"]); tot_tr += r["Tr"]; tot_tp += round(r["Tr"]*r["WR"]/100.0)
        cat = np.concatenate(nets)
        eq = np.cumsum(cat); pk = np.maximum(0.0, np.maximum.accumulate(eq))
        dd = float(np.max(np.maximum(0.0, pk - eq)))
        gw = float(cat[cat > 0].sum()); gl = float(-cat[cat <= 0].sum())
        pf = round(gw / max(gl, 1e-9), 2); wr = round(100.0 * tot_tp / max(tot_tr, 1), 2)
        fpos = sum(1 for x in fp if x > 0)
        rp = sim_window(*preds["Paper"], cl, hi, lo, hi_sh, lo_sh, zb_v27, zs_v27, atr_u, vr_arr, mtf_arr, gk_arr, b.index, sl_cap=sl_cap) if risk_usd is None else sim_clean_risk(*preds["Paper"], cl, hi, lo, hi_sh, lo_sh, zb_v27, zs_v27, atr_u, vr_arr, mtf_arr, gk_arr, b.index, risk_usd=risk_usd, sl_cap=sl_cap)
        ru = sim_window(*preds["Unseen"], cl, hi, lo, hi_sh, lo_sh, zb_v27, zs_v27, atr_u, vr_arr, mtf_arr, gk_arr, b.index, sl_cap=sl_cap) if risk_usd is None else sim_clean_risk(*preds["Unseen"], cl, hi, lo, hi_sh, lo_sh, zb_v27, zs_v27, atr_u, vr_arr, mtf_arr, gk_arr, b.index, risk_usd=risk_usd, sl_cap=sl_cap)
        idx20 = np.concatenate([preds[f][0] for f in ["F1","F2","F3","F4"]])
        pb20  = np.concatenate([preds[f][1] for f in ["F1","F2","F3","F4"]])
        ps20  = np.concatenate([preds[f][2] for f in ["F1","F2","F3","F4"]])
        rw = sim_window(idx20, pb20, ps20, cl, hi, lo, hi_sh, lo_sh, zb_v27, zs_v27, atr_u, vr_arr, mtf_arr, gk_arr, b.index, sl_cap=sl_cap, use_wick_shock=True) if risk_usd is None else sim_clean_risk(idx20, pb20, ps20, cl, hi, lo, hi_sh, lo_sh, zb_v27, zs_v27, atr_u, vr_arr, mtf_arr, gk_arr, b.index, risk_usd=risk_usd, sl_cap=sl_cap, use_wick_shock=True)
        print(f"{lbl:40s} | 20K: Tr={tot_tr:4d} WR={wr:5.2f}% PnL=${cat.sum():+8.2f} PF={pf:4.2f} DD=${dd:6.2f} F={fpos}/4 {[round(x,0) for x in fp]} | Pap=${rp['PnL']:+6.2f} | Uns=${ru['PnL']:+6.2f} | Wick=${rw['PnL']:+7.2f}", flush=True)

    eval_feats("V29 Baseline (113F)", f113)
    eval_feats("V29 + ONLY Season(3F) = 116F", f113 + groups["Season(3F)"])
    eval_feats("V29 + ONLY FiboGZ(4F) = 117F", f113 + groups["FiboGZ(4F)"])
    eval_feats("V29 + ONLY OR_LdnNY(4F) = 117F", f113 + groups["OR_LdnNY(4F)"])
    eval_feats("V29 + ONLY WkRet(1F) = 114F", f113 + groups["WkRet(1F)"])
    eval_feats("V30-Clean (FiboGZ+OR_LdnNY = 121F)", f113 + groups["FiboGZ(4F)"] + groups["OR_LdnNY(4F)"])
    eval_feats("V30-Clean (121F) + SL Cap $20", f113 + groups["FiboGZ(4F)"] + groups["OR_LdnNY(4F)"], sl_cap=20.0)
    eval_feats("V29 (113F) + SL Cap $20", f113, sl_cap=20.0)
    eval_feats("V29 (113F) + Risk$20/tr ($2k 1%,0.01-0.03)", f113, risk_usd=20.0)
    eval_feats("V30-Clean (121F)+Risk$20+Cap20", f113 + groups["FiboGZ(4F)"] + groups["OR_LdnNY(4F)"], sl_cap=20.0, risk_usd=20.0)
    print(f"Done in {time.time()-t0:.1f}s.", flush=True)

if __name__ == "__main__":
    main()
