# -*- coding: utf-8 -*-
"""
Apple-to-Apple Zero-Leakage Benchmark (0.01 lot):
1. Compares Paper REF-27 vs PRO REF-27 on IDENTICAL windows (30 Aug-13 Nov AND 6 Sep-20 Nov)
   using the Original Audit/Paper Feature Formulas.
2. Tests genuine zero-leakage production upgrades on 4-Fold 20,000 OOS + True Unseen (20-25 Nov):
   - Uncapped SL vs Floor $8/$10 (NO $16 cap!)
   - Pure RR 2.2 / 2.5 / Regime-Adaptive RR (1.8 / 2.3 / 3.0)
   - LGBM + XGB Blend (60/40)
   - BEP Lock (+$0.50 at >=1.2x SL) vs No BEP
   - Pullback Limit Entry ($1.50 discount) vs Market Order
   - 2-Strike Cooldown (same direction)
"""
import os, sys, warnings, importlib.util
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
from xgboost import XGBClassifier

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
atr_u   = atr_all[mid24_i:]

cl = b["close"].values.astype(float); hi = b["high"].values.astype(float); lo = b["low"].values.astype(float)
Xmat = b[fcols].values.astype(float)
vr_arr  = b["VarRatio_4_16"].values.astype(float)
gk_arr  = b["GK_Vol_Ratio"].values.astype(float)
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
P_XGB  = dict(objective="multi:softprob", num_class=3, n_estimators=180, learning_rate=0.03,
              max_depth=4, min_child_weight=50, subsample=0.8, colsample_bytree=0.6,
              reg_alpha=2.0, reg_lambda=6.0, tree_method="hist", n_jobs=-1, verbosity=0, random_state=42)

aug30_i = b.index.get_indexer([pd.Timestamp("2026-08-30 22:30:00")], method="bfill")[0]
nov13_i = b.index.get_indexer([pd.Timestamp("2026-11-13 09:45:00")], method="bfill")[0]
sep06_i = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
nov20_i = b.index.get_indexer([pd.Timestamp("2026-11-20 11:00:00")], method="bfill")[0]
unseen_i = b.index.get_indexer([pd.Timestamp("2026-11-20 11:15:00")], method="bfill")[0]

def sim_cfg(idx_range, probs, mg=0.07, gk_min=0.0, sl_floor=2.5, sl_cap=99.0, rr_cfg=(2.2,2.2,2.2), adapt=False, bep_mult=0.0, cd_strikes=0, cd_bars=0, limit_disc=0.0):
    trades = []; i = 0; n = len(idx_range)
    st_dir = 0; st_cnt = 0; last_loss_pos = -999
    while i < n - 1:
        g_i = idx_range[i]
        pb, ps = probs[i, 1], probs[i, 2]
        m_val = abs(pb - ps)
        gk = gk_arr[g_i]
        if m_val < mg or gk < gk_min:
            i += 1; continue
        s = 1 if pb > ps else -1
        if cd_strikes > 0 and s == st_dir and st_cnt >= cd_strikes and (i - last_loss_pos) < cd_bars:
            i += 1; continue

        vr = vr_arr[g_i]; mtf = mtf_arr[g_i]
        aligned = (s == 1 and mtf > 0) or (s == -1 and mtf < 0)
        if not adapt:
            rr = rr_cfg[1]
        else:
            if (vr >= 1.10 and aligned and gk >= 0.70) or m_val >= 0.13: rr = rr_cfg[2]
            elif gk < 0.65 and not aligned: rr = rr_cfg[0]
            else: rr = rr_cfg[1]

        atr_c = float(atr_u[g_i])
        raw_sl = float(zb_orig[g_i] if s == 1 else zs_orig[g_i])
        sd = float(np.clip(max(raw_sl, sl_floor), sl_floor, sl_cap))
        td = max(sd * rr, atr_c)

        # Optional Pullback Limit entry on next 2 bars
        en_idx = g_i
        en = cl[g_i]
        if limit_disc > 0.0:
            lim_p = en - limit_disc if s == 1 else en + limit_disc
            filled = False
            for k in range(1, min(3, len(cl) - g_i)):
                if (s == 1 and lo[g_i + k] <= lim_p) or (s == -1 and hi[g_i + k] >= lim_p):
                    en = lim_p; en_idx = g_i + k; filled = True; break
            if not filled:
                i += 1; continue

        ex = min(en_idx + H_MAX, len(cl) - 1)
        rp = (cl[ex] - en) if s == 1 else (en - cl[ex])
        cur_sl = -sd; peak_f = 0.0
        for j in range(en_idx + 1, min(en_idx + H_MAX + 1, len(cl))):
            fav = (hi[j] - en) if s == 1 else (en - lo[j])
            adv = (lo[j] - en) if s == 1 else (en - hi[j])
            if fav > peak_f: peak_f = fav
            if adv <= cur_sl: rp = cur_sl; ex = j; break
            if fav >= td: rp = td; ex = j; break
            if bep_mult > 0.0 and peak_f >= sd * bep_mult:
                cur_sl = max(cur_sl, 0.50)

        net = rp - 0.35; trades.append(net)
        if net <= 0:
            st_cnt = (st_cnt + 1) if st_dir == s else 1; st_dir = s; last_loss_pos = (ex - idx_range[0])
        else:
            st_dir = 0; st_cnt = 0
        i = (ex - idx_range[0]) + 1

    arr = np.array(trades, dtype=float)
    if len(arr) == 0: return dict(tr=0, w=0, wr=0.0, pnl=0.0, avg_w=0.0, pf=0.0, dd=0.0)
    w = int((arr > 0).sum()); gw = float(arr[arr > 0].sum()); gl = float(-arr[arr <= 0].sum())
    eq = np.cumsum(arr); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    return dict(tr=len(arr), w=w, wr=round(100*w/len(arr),2), pnl=round(float(arr.sum()),2),
                avg_w=round(float(arr[arr>0].mean()) if w>0 else 0,2),
                pf=round(gw/max(gl,1e-9),2), dd=round(float(np.max(np.maximum(0.0, pk - eq))),2))

print("=== [1] APPLE-TO-APPLE ON IDENTICAL WINDOWS (Original Paper Formulas, Zero-Leakage) ===")
# Model trained pre Aug 30 for Paper window
tr_aug = np.arange(0, aug30_i - 96)
c_lgb_aug = LGBMClassifier(**P_LGBM).fit(Xmat[tr_aug], y3[tr_aug])
p_aug_paper = c_lgb_aug.predict_proba(Xmat[aug30_i:nov13_i+1])

# Model trained pre Sep 06 for Sep06-Nov20 window
tr_sep = np.arange(0, sep06_i - 96)
c_lgb_sep = LGBMClassifier(**P_LGBM).fit(Xmat[tr_sep], y3[tr_sep])
p_sep_win = c_lgb_sep.predict_proba(Xmat[sep06_i:nov20_i+1])

for wname, idx_r, pr in [
    ("30 Agt - 13 Nov (Window Paper)", np.arange(aug30_i, nov13_i+1), p_aug_paper),
    (" 6 Sep - 20 Nov (Window Fold4)", np.arange(sep06_i, nov20_i+1), p_sep_win),
]:
    r_skripsi = sim_cfg(idx_r, pr, mg=0.08, gk_min=0.85, rr_cfg=(2.0,2.0,2.0))
    r_pro     = sim_cfg(idx_r, pr, mg=0.07, gk_min=0.00, rr_cfg=(2.2,2.2,2.2))
    print(f"  {wname}:")
    print(f"    Paper REF-27 (mg0.08, gk0.85, RR2.0): {r_skripsi}")
    print(f"    PRO Original (mg0.07, gk0.00, RR2.2): {r_pro}")

print("\n=== [2] 4-FOLD WALK-FORWARD (20,000 OOS BARS) + UNSEEN LIVE: FINDING TRUE CEILING ON ORIGINAL FORMULAS ===")
folds = [
    ("Fold1", sep06_i - 15000, sep06_i - 10000),
    ("Fold2", sep06_i - 10000, sep06_i - 5000),
    ("Fold3", sep06_i - 5000,  sep06_i),
    ("Fold4", sep06_i,         sep06_i + 5000),
]

candidates = [
    ("1_Base_Uncap_RR2.2",         "lgb",   dict(mg=0.07, sl_floor=2.5,  sl_cap=99.0, rr_cfg=(2.2,2.2,2.2))),
    ("2_PaperGate_mg08_gk85",      "lgb",   dict(mg=0.08, gk_min=0.85, sl_floor=2.5, sl_cap=99.0, rr_cfg=(2.0,2.0,2.0))),
    ("3_Uncap_Floor8_RR2.2",       "lgb",   dict(mg=0.07, sl_floor=8.0,  sl_cap=99.0, rr_cfg=(2.2,2.2,2.2))),
    ("4_Uncap_Floor10_RR2.2",      "lgb",   dict(mg=0.07, sl_floor=10.0, sl_cap=99.0, rr_cfg=(2.2,2.2,2.2))),
    ("5_Uncap_RR2.5",              "lgb",   dict(mg=0.07, sl_floor=2.5,  sl_cap=99.0, rr_cfg=(2.5,2.5,2.5))),
    ("6_Uncap_Adapt_18_23_28",     "lgb",   dict(mg=0.07, sl_floor=2.5,  sl_cap=99.0, rr_cfg=(1.8,2.3,2.8), adapt=True)),
    ("7_Uncap_BEP1.2_RR2.4",       "lgb",   dict(mg=0.07, sl_floor=2.5,  sl_cap=99.0, rr_cfg=(2.4,2.4,2.4), bep_mult=1.2)),
    ("8_Uncap_2StrikeCD6",         "lgb",   dict(mg=0.07, sl_floor=2.5,  sl_cap=99.0, rr_cfg=(2.2,2.2,2.2), cd_strikes=2, cd_bars=6)),
    ("9_Blend_LGB60_XGB40_RR2.2",  "blend", dict(mg=0.07, sl_floor=2.5,  sl_cap=99.0, rr_cfg=(2.2,2.2,2.2))),
    ("10_Blend_Floor8_2StrCD_Adp", "blend", dict(mg=0.07, sl_floor=8.0,  sl_cap=99.0, rr_cfg=(1.8,2.3,2.8), adapt=True, cd_strikes=2, cd_bars=6)),
    ("11_Pullback_Disc1.5_RR2.2",  "lgb",   dict(mg=0.06, sl_floor=2.5,  sl_cap=99.0, rr_cfg=(2.2,2.2,2.2), limit_disc=1.5)),
]

wf_rows = []; unseen_rows = []
for fn, fs, fe in folds:
    tr_f = np.arange(0, fs - 96); te_f = np.arange(fs, fe)
    c_l = LGBMClassifier(**P_LGBM).fit(Xmat[tr_f], y3[tr_f])
    c_x = XGBClassifier(**P_XGB).fit(Xmat[tr_f], y3[tr_f])
    pl = c_l.predict_proba(Xmat[te_f]); px = c_x.predict_proba(Xmat[te_f])
    pb = 0.60 * pl + 0.40 * px
    for cname, pmode, kw in candidates:
        r = sim_cfg(te_f, pl if pmode == "lgb" else pb, **kw)
        r["cand"] = cname; r["fold"] = fn
        wf_rows.append(r)
    if fn == "Fold4":
        wi = np.arange(unseen_i, len(b) - 1)
        pl_w = c_l.predict_proba(Xmat[wi]); pb_w = 0.60 * pl_w + 0.40 * c_x.predict_proba(Xmat[wi])
        for cname, pmode, kw in candidates:
            r = sim_cfg(wi, pl_w if pmode == "lgb" else pb_w, **kw)
            r["cand"] = cname
            unseen_rows.append(r)

df_wf = pd.DataFrame(wf_rows)
piv = df_wf.pivot(index="cand", columns="fold", values="pnl")[["Fold1","Fold2","Fold3","Fold4"]].round(2)
agg = df_wf.groupby("cand", as_index=False).agg(tr=("tr","sum"), w=("w","sum"), pnl_20k=("pnl","sum"), worst_dd=("dd","max"), pos=("pnl", lambda s: int((s>0).sum())))
agg["wr"] = (100*agg["w"]/agg["tr"]).round(2)
df_u = pd.DataFrame(unseen_rows)[["cand","tr","wr","pnl","pf"]].rename(columns={"tr":"u_tr","wr":"u_wr","pnl":"u_pnl","pf":"u_pf"})
out = agg.merge(piv, on="cand").merge(df_u, on="cand").sort_values("pnl_20k", ascending=False)
print(out[["cand","tr","wr","Fold1","Fold2","Fold3","Fold4","pnl_20k","pos","worst_dd","u_tr","u_wr","u_pnl"]].to_string(index=False))
