# -*- coding: utf-8 -*-
"""Quick final check for PRO-V30 Champion candidates: 117F (OR_LdnNY) & 118F (OR_LdnNY + WkRet) with full Stress Tests."""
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
import ref29_pro_engine as r29
from scratch.design_and_benchmark_v30 import (
    fetch_rates, extract_v30_extra_12, make_bin_labels, sim_window, mc_bootstrap, P_BIN
)
from scratch.v30_clean_ablation import sim_clean_risk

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

or_cols = ["V30_Dist_LDN_OR_Hi", "V30_Dist_LDN_OR_Lo", "V30_Dist_NY_OR_Hi", "V30_Dist_NY_OR_Lo"]
wk_col  = ["V30_Weekly_Ret_ATR"]

for cname, cols, use_dyn in [
    ("PRO-V30-117F (OR_LdnNY 4F) [0.01 lot]",       f113 + or_cols, False),
    ("PRO-V30-117F (OR_LdnNY 4F) [Risk $20/tr]",    f113 + or_cols, True),
    ("PRO-V30-118F (OR_LdnNY + WkRet) [0.01 lot]",  f113 + or_cols + wk_col, False),
    ("PRO-V30-118F (OR_LdnNY + WkRet) [Risk $20/tr]", f113 + or_cols + wk_col, True),
]:
    Xm = b[cols].values.astype(float)
    preds = {}
    for fn, fs, fe in folds:
        tr = np.arange(0, fs - 96); te = np.arange(fs, fe)
        cb = LGBMClassifier(**P_BIN).fit(Xm[tr], yb[tr]); cs = LGBMClassifier(**P_BIN).fit(Xm[tr], ys[tr])
        preds[fn] = (te, cb.predict_proba(Xm[te])[:, 1], cs.predict_proba(Xm[te])[:, 1])
        if fn == "F4":
            wu = np.arange(unseen_i, len(b) - 1)
            preds["Unseen"] = (wu, cb.predict_proba(Xm[wu])[:, 1], cs.predict_proba(Xm[wu])[:, 1])
    trp = np.arange(0, aug30_i - 96); wp = np.arange(aug30_i, aug30_i + 5000)
    cbp = LGBMClassifier(**P_BIN).fit(Xm[trp], yb[trp]); csp = LGBMClassifier(**P_BIN).fit(Xm[trp], ys[trp])
    preds["Paper"] = (wp, cbp.predict_proba(Xm[wp])[:, 1], csp.predict_proba(Xm[wp])[:, 1])

    fn_call = sim_clean_risk if use_dyn else sim_window
    fp, nets = [], []; tot_tr = tot_tp = 0
    for fn in ["F1", "F2", "F3", "F4"]:
        r = fn_call(*preds[fn], cl, hi, lo, hi_sh, lo_sh, zb_v27, zs_v27, atr_u, vr_arr, mtf_arr, gk_arr, b.index)
        fp.append(r["PnL"]); nets.append(r["nets"]); tot_tr += r["Tr"]; tot_tp += round(r["Tr"]*r["WR"]/100.0)
    cat = np.concatenate(nets); eq = np.cumsum(cat); pk = np.maximum(0.0, np.maximum.accumulate(eq))
    dd = float(np.max(np.maximum(0.0, pk - eq)))
    gw = float(cat[cat > 0].sum()); gl = float(-cat[cat <= 0].sum())
    pf = round(gw / max(gl, 1e-9), 2); wr = round(100.0 * tot_tp / max(tot_tr, 1), 2)
    rp = fn_call(*preds["Paper"], cl, hi, lo, hi_sh, lo_sh, zb_v27, zs_v27, atr_u, vr_arr, mtf_arr, gk_arr, b.index)
    ru = fn_call(*preds["Unseen"], cl, hi, lo, hi_sh, lo_sh, zb_v27, zs_v27, atr_u, vr_arr, mtf_arr, gk_arr, b.index)
    mc = mc_bootstrap(cat, start_cap=2000.0 if use_dyn else 500.0)
    idx20 = np.concatenate([preds[f][0] for f in ["F1","F2","F3","F4"]])
    pb20  = np.concatenate([preds[f][1] for f in ["F1","F2","F3","F4"]])
    ps20  = np.concatenate([preds[f][2] for f in ["F1","F2","F3","F4"]])
    rw = fn_call(idx20, pb20, ps20, cl, hi, lo, hi_sh, lo_sh, zb_v27, zs_v27, atr_u, vr_arr, mtf_arr, gk_arr, b.index, use_wick_shock=True)
    rf = fn_call(idx20, pb20, ps20, cl, hi, lo, hi_sh, lo_sh, zb_v27, zs_v27, atr_u, vr_arr, mtf_arr, gk_arr, b.index, friction=1.00)
    print(f"\n[{cname}]", flush=True)
    print(f"  20K OOS: Tr={tot_tr} | WR={wr}% | PnL=${cat.sum():+.2f} | PF={pf} | DD=${dd:.2f} | Folds={sum(1 for x in fp if x>0)}/4 {[round(x,2) for x in fp]}", flush=True)
    print(f"  Paper5K: Tr={rp['Tr']} WR={rp['WR']}% PnL=${rp['PnL']:+.2f} PF={rp['PF']} DD=${rp['DD']:.2f} | Unseen(20-26 Nov): Tr={ru['Tr']} WR={ru['WR']}% PnL=${ru['PnL']:+.2f}", flush=True)
    print(f"  Stress : MC10K(MedQtr=${mc['MedQtr']:+.2f}, WinQtr={mc['WinQtr']}%, P95_DD=${mc['P95_QtrDD']:.2f}, Ruin={mc['Ruin500']}%) | 1.5xWick=${rw['PnL']:+.2f} (PF {rw['PF']}) | Fric$1=${rf['PnL']:+.2f} (PF {rf['PF']})", flush=True)

print(f"\nDone in {time.time()-t0:.1f}s.", flush=True)
