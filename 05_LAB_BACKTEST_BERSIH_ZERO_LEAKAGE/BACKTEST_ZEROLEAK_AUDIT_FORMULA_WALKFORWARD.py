# -*- coding: utf-8 -*-
"""
Zero-Leakage 4-Fold Walk-Forward (20,000 OOS bars) + True Unseen (20-25 Nov)
using ORIGINAL Audit/Paper Feature Formulas (02_AUDIT_EKSPERIMEN_REF27)
vs Nov-20 Root Engine + AntiWick SL ($10-$16) + 2-Strike Cooldown!
"""
import os, sys, warnings, importlib.util
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier

BASE_DIR  = r"d:\SKRIPSI INFORMATIKA"
AUDIT_DIR = os.path.join(BASE_DIR, "02_AUDIT_EKSPERIMEN_REF27")

spec = importlib.util.spec_from_file_location("eng_audit", os.path.join(AUDIT_DIR, "ref25_ref26_engine.py"))
eng_audit = importlib.util.module_from_spec(spec)
sys.path.insert(0, AUDIT_DIR)
spec.loader.exec_module(eng_audit)
sys.path.pop(0)

assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
m_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
m_m15 = m_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 75000))
m_h1  = m_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1,  0, 35000))
m_h4  = m_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4,  0, 12000))
m_dm15 = m_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 75000))
m_dh1  = m_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_H1,  0, 35000))
m_dh4  = m_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_H4,  0, 12000))
mt5.shutdown()

df_m15 = m_m15[m_m15.index <= m_m15.index[-2]].copy()
df_m15 = df_m15[df_m15.index >= max(df_m15.index[0], m_dm15.index[0])]
dxy_al = pd.merge_asof(
    pd.DataFrame({"time": df_m15.index}).sort_values("time"),
    m_dm15.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

b_all, fcols, zb_orig_all, zs_orig_all, atr_all = eng_audit.extract_ref27_ref28_features(
    df_m15, df_h1=m_h1, df_h4=m_h4, df_dxy=dxy_al, df_dxy_h1=m_dh1, df_dxy_h4=m_dh4
)
mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
b = b_all.iloc[mid24_i:].copy()
zb_orig = zb_orig_all[mid24_i:]
zs_orig = zs_orig_all[mid24_i:]
atr_u = atr_all[mid24_i:]

# Also prepare SL Cap $16 variant (same training labels or AntiWick execution)
zb_cap16 = np.minimum(zb_orig, 16.0)
zs_cap16 = np.minimum(zs_orig, 16.0)

cl = b["close"].values.astype(float); hi = b["high"].values.astype(float); lo = b["low"].values.astype(float)
Xmat = b[fcols].values.astype(float)
vr_arr = b["VarRatio_4_16"].values.astype(float)
gk_arr = b["GK_Vol_Ratio"].values.astype(float)
mtf_arr = b["MTF_Trend_Align"].values.astype(float)

H_MAX = 48
n_total = len(b)
tb20 = np.maximum(zb_orig * 2.0, 1.0 * atr_u); ts20 = np.maximum(zs_orig * 2.0, 1.0 * atr_u)
y3 = np.zeros(n_total, dtype=int)
for i in range(n_total - H_MAX):
    c0 = cl[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
    for k in range(1, H_MAX + 1):
        if lo[i + k] <= c0 - zb_orig[i]: bh = -1; bk = k; break
        if hi[i + k] >= c0 + tb20[i]: bh =  1; bk = k; break
    for k in range(1, H_MAX + 1):
        if hi[i + k] >= c0 + zs_orig[i]: sh = -1; sk = k; break
        if lo[i + k] <= c0 - ts20[i]: sh =  1; sk = k; break
    if bh == 1 and sh != 1: y3[i] = 1
    elif sh == 1 and bh != 1: y3[i] = 2
    elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2

P_LGBM = dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025,
              max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1,
              colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)

oos_start_idx = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
unseen_start_idx = b.index.get_indexer([pd.Timestamp("2026-11-20 11:15:00")], method="bfill")[0]
nov18_idx = b.index.get_indexer([pd.Timestamp("2026-11-17 17:00:00")], method="bfill")[0]
folds = [
    ("Fold1", oos_start_idx - 15000, oos_start_idx - 10000),
    ("Fold2", oos_start_idx - 10000, oos_start_idx - 5000),
    ("Fold3", oos_start_idx - 5000,  oos_start_idx),
    ("Fold4_OOS5K", oos_start_idx,   oos_start_idx + 5000),
]

def sim(idx_range, probs, sl_floor=2.5, sl_cap=99.0, sl_atr=0.75, rr_cfg=(2.2,2.2,2.2), adapt=False, cd_strikes=0, cd_bars=0, mg_thr=0.07):
    trades = []; i = 0; n = len(idx_range)
    st_dir = 0; st_cnt = 0; last_loss_pos = -999
    while i < n - 1:
        g_i = idx_range[i]
        pb, ps = probs[i, 1], probs[i, 2]
        mg = abs(pb - ps)
        if mg < mg_thr: i += 1; continue
        s = 1 if pb > ps else -1
        if cd_strikes > 0 and s == st_dir and st_cnt >= cd_strikes and (i - last_loss_pos) < cd_bars:
            i += 1; continue
        gk = gk_arr[g_i]; vr = vr_arr[g_i]; mtf = mtf_arr[g_i]
        aligned = (s == 1 and mtf > 0) or (s == -1 and mtf < 0)
        if not adapt:
            rr = rr_cfg[1]
        else:
            if (vr >= 1.10 and aligned and gk >= 0.70) or mg >= 0.13: rr = rr_cfg[2]
            elif gk < 0.65 and not aligned: rr = rr_cfg[0]
            else: rr = rr_cfg[1]
        atr_c = float(atr_u[g_i])
        raw_sl = float(zb_orig[g_i] if s == 1 else zs_orig[g_i])
        sd = float(np.clip(max(raw_sl, sl_atr * atr_c), sl_floor, sl_cap)) if sl_floor > 3.0 else float(np.minimum(raw_sl, sl_cap))
        td = max(sd * rr, atr_c)
        en = cl[g_i]; ex = min(g_i + H_MAX, len(cl) - 1)
        rp = (cl[ex] - en) if s == 1 else (en - cl[ex])
        for j in range(g_i + 1, min(g_i + H_MAX + 1, len(cl))):
            if s == 1:
                if lo[j] <= en - sd: rp = -sd; ex = j; break
                if hi[j] >= en + td: rp =  td; ex = j; break
            else:
                if hi[j] >= en + sd: rp = -sd; ex = j; break
                if lo[j] <= en - td: rp =  td; ex = j; break
        net = rp - 0.35; trades.append(net)
        if net <= 0:
            st_cnt = (st_cnt + 1) if st_dir == s else 1; st_dir = s; last_loss_pos = (ex - idx_range[0])
        else:
            st_dir = 0; st_cnt = 0
        i = (ex - idx_range[0]) + 1
    arr = np.array(trades, dtype=float)
    if len(arr) == 0: return dict(tr=0, w=0, wr=0.0, pnl=0.0, pf=0.0, dd=0.0)
    w = int((arr > 0).sum()); gw = float(arr[arr > 0].sum()); gl = float(-arr[arr <= 0].sum())
    eq = np.cumsum(arr); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    return dict(tr=len(arr), w=w, wr=round(100*w/len(arr),2), pnl=round(float(arr.sum()),2), pf=round(gw/max(gl,1e-9),2), dd=round(float(np.max(np.maximum(0.0, pk - eq))),2))

strats = [
    ("1_OrigPaper_Uncap_RR2.2",      dict(sl_floor=2.5,  sl_cap=99.0, sl_atr=0.75, rr_cfg=(2.2,2.2,2.2), adapt=False, cd_strikes=0, cd_bars=0)),
    ("2_OrigPaper_Cap16_RR2.2",      dict(sl_floor=2.5,  sl_cap=16.0, sl_atr=0.75, rr_cfg=(2.2,2.2,2.2), adapt=False, cd_strikes=0, cd_bars=0)),
    ("3_Orig_AntiWick10_16_Pure2.2", dict(sl_floor=10.0, sl_cap=16.0, sl_atr=1.10, rr_cfg=(2.2,2.2,2.2), adapt=False, cd_strikes=0, cd_bars=0)),
    ("4_Orig_AntiWick10_16_2StrCD",  dict(sl_floor=10.0, sl_cap=16.0, sl_atr=1.10, rr_cfg=(1.6,2.2,2.7), adapt=True,  cd_strikes=2, cd_bars=6)),
    ("5_Orig_AntiWick10_18_2StrCD",  dict(sl_floor=10.0, sl_cap=18.0, sl_atr=1.10, rr_cfg=(1.6,2.2,2.7), adapt=True,  cd_strikes=2, cd_bars=6)),
]

all_rows = []
for fn, fs, fe in folds:
    tr_f = np.arange(0, fs - 96); te_f = np.arange(fs, fe)
    c1 = LGBMClassifier(**P_LGBM).fit(Xmat[tr_f], y3[tr_f])
    p3 = c1.predict_proba(Xmat[te_f])
    rows = []
    for sn, kw in strats:
        r = sim(te_f, p3, **kw); r["strategy"] = sn; r["fold"] = fn; rows.append(r); all_rows.append(r)
    print(f"\n--- {fn} ---")
    print(pd.DataFrame(rows)[["strategy","tr","w","wr","pnl","pf","dd"]].to_string(index=False))
    if fn == "Fold4_OOS5K":
        for wn, wi in [("UNSEEN_20_25_NOV", np.arange(unseen_start_idx, len(b)-1)),
                       ("FULL_18_25_NOV", np.arange(nov18_idx, len(b)-1))]:
            pw = c1.predict_proba(Xmat[wi])
            wr = [dict(sim(wi, pw, **kw), strategy=sn) for sn, kw in strats]
            print(f"\n--- {wn} ---")
            print(pd.DataFrame(wr)[["strategy","tr","w","wr","pnl","pf","dd"]].to_string(index=False))

df = pd.DataFrame(all_rows)
agg = df.groupby("strategy", as_index=False).agg(tr=("tr","sum"), w=("w","sum"), pnl=("pnl","sum"), worst_dd=("dd","max"), pos_folds=("pnl", lambda s: int((s>0).sum())))
agg["wr"] = (100*agg["w"]/agg["tr"]).round(2)
print("\n=== AGGREGATE 20,000 OOS BARS (ORIGINAL AUDIT ENGINE FORMULAS, ZERO LEAKAGE) ===")
print(agg.sort_values("pnl", ascending=False).to_string(index=False))
