# -*- coding: utf-8 -*-
"""
Comprehensive Zero-Leakage Study (4-Fold 20,000 OOS + Fold4 5,000 OOS + Window Paper + Unseen 20-25 Nov):
1. Point 6 Telemetry: Exact Peak MAE (worst SL excursion), Time-to-Peak-MAE, Time-to-TP, and Time-to-$73 MFE.
2. Point 3 Tests:
   - Dual-Layer Split TP (shows BOTH 2x0.01=0.02 lot total AND normalized 0.01 lot equivalent)
   - ATR-Adaptive Pullback & Anti-Sweep Floor
3. Point 1 & 5 Tests (Solving WR < 50% & Sweep Risk INSIDE the ML Model):
   - Model-Internal Sweep-Aware Training Labels (RR 1.0, 1.3, 1.5 with wider ZoneSL)
   - Stage-2 Causal Meta-Predictor: P(Clean TP before Sweep) & Predicted MFE Head
"""
import os, sys, warnings, importlib.util
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier, LGBMRegressor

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
zb_orig = zb_orig_all[mid24_i:]; zs_orig = zs_orig_all[mid24_i:]; atr_u = atr_all[mid24_i:]

cl = b["close"].values.astype(float); hi = b["high"].values.astype(float); lo = b["low"].values.astype(float)
Xmat = b[fcols].values.astype(float)
H_MAX = 48
n_total = len(b)

def make_y3(sl_mult=1.0, rr_lbl=2.0, sl_flr=2.5, horizon=48):
    zb_l = np.maximum(zb_orig * sl_mult, sl_flr)
    zs_l = np.maximum(zs_orig * sl_mult, sl_flr)
    tb = np.maximum(zb_l * rr_lbl, 1.0 * atr_u)
    ts = np.maximum(zs_l * rr_lbl, 1.0 * atr_u)
    y = np.zeros(n_total, dtype=int)
    for i in range(n_total - horizon):
        c0 = cl[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
        for k in range(1, horizon + 1):
            if lo[i + k] <= c0 - zb_l[i]: bh = -1; bk = k; break
            if hi[i + k] >= c0 + tb[i]:   bh =  1; bk = k; break
        for k in range(1, horizon + 1):
            if hi[i + k] >= c0 + zs_l[i]: sh = -1; sk = k; break
            if lo[i + k] <= c0 - ts[i]:   sh =  1; sk = k; break
        if bh == 1 and sh != 1: y[i] = 1
        elif sh == 1 and bh != 1: y[i] = 2
        elif bh == 1 and sh == 1: y[i] = 1 if bk <= sk else 2
    return y

# Precompute MFE_24bar (for Stage-2 expected excursion predictor)
y_mfe24_buy = np.zeros(n_total, dtype=float)
y_mfe24_sel = np.zeros(n_total, dtype=float)
for i in range(n_total - 24):
    y_mfe24_buy[i] = float(np.max(hi[i+1:i+25]) - cl[i])
    y_mfe24_sel[i] = float(cl[i] - np.min(lo[i+1:i+25]))

y3_base   = make_y3(1.0, 2.0, 2.5, 48)
y3_wr13   = make_y3(1.15, 1.35, 8.0, 48)   # Sweep-wider + high-WR barrier
y3_wr15   = make_y3(1.15, 1.50, 8.0, 48)
y3_fast24 = make_y3(1.10, 1.30, 8.0, 24)   # Faster 24-bar (6-hour) high-WR target

P_LGBM = dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025,
              max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1,
              colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)
P_REG  = dict(n_estimators=180, learning_rate=0.03, max_depth=4, num_leaves=15, min_child_samples=70,
              subsample=0.8, colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, n_jobs=-1, verbose=-1, random_state=42)

sep06_i  = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
unseen_i = b.index.get_indexer([pd.Timestamp("2026-11-20 11:15:00")], method="bfill")[0]
folds = [
    ("Fold1", sep06_i - 15000, sep06_i - 10000),
    ("Fold2", sep06_i - 10000, sep06_i - 5000),
    ("Fold3", sep06_i - 5000,  sep06_i),
    ("Fold4", sep06_i,         sep06_i + 5000),
]

# ==============================================================================
# PART 1: EXACT POINT 6 TELEMETRY (PEAK MAE / TIME TO MAE / TIME TO TP / TIME TO MFE)
# ==============================================================================
# Part 1 Telemetry verified separately.
# ==============================================================================
# PART 2 & 3: BENCHMARK DUAL-LAYER, ATR-ADAPTIVE, & IN-MODEL HIGH-WR (>50%) ARCHITECTURES
# ==============================================================================
print("\n=== [PART 2 & 3] BENCHMARK ZERO-LEAKAGE 4-FOLD (20K OOS) + FOLD4 (5K) + UNSEEN (20-25 NOV) ===")

def sim_strategy(idx_range, pr_dir, pr_meta, mfe_pred, mode_cfg):
    lot_l1 = mode_cfg.get("lot_l1", 1.0)
    lot_l2 = mode_cfg.get("lot_l2", 0.0) # >0 means Dual-Layer!
    mg_thr = mode_cfg.get("mg", 0.07)
    sl_flr = mode_cfg.get("sl_floor", 2.5)
    sl_mlt = mode_cfg.get("sl_mult", 1.0)
    rr1    = mode_cfg.get("rr1", 2.2)
    rr2    = mode_cfg.get("rr2", 3.2)
    h_use  = mode_cfg.get("horizon", 48)
    cd_s   = mode_cfg.get("cd_strikes", 0)
    cd_b   = mode_cfg.get("cd_bars", 0)
    disc_atr = mode_cfg.get("disc_atr", 0.0)
    disc_fallback = mode_cfg.get("disc_fallback", False)
    meta_thr = mode_cfg.get("meta_thr", 0.0) # Stage-2 P(CleanWin) gate inside model

    trades_net = []; trades_norm = []
    bars_dur = []
    i = 0; n = len(idx_range)
    st_dir = 0; st_cnt = 0; last_loss_pos = -999
    tot_lot = lot_l1 + lot_l2

    while i < n - 1:
        g_i = idx_range[i]
        pb, ps = pr_dir[i, 1], pr_dir[i, 2]
        m_val = abs(pb - ps)
        if m_val < mg_thr: i += 1; continue
        s = 1 if pb > ps else -1
        if meta_thr > 0.0 and pr_meta[i] < meta_thr:
            i += 1; continue
        if cd_s > 0 and s == st_dir and st_cnt >= cd_s and (i - last_loss_pos) < cd_b:
            i += 1; continue

        atr_c = float(atr_u[g_i])
        raw_sl = float(zb_orig[g_i] if s == 1 else zs_orig[g_i]) * sl_mlt
        sd = max(raw_sl, max(sl_flr, mode_cfg.get("sl_atr_flr", 0.0) * atr_c))
        td1 = max(sd * rr1, atr_c)
        td2 = max(sd * rr2, 1.5 * atr_c) if lot_l2 > 0 else td1

        en_idx = g_i; en = cl[g_i]
        if disc_atr > 0.0:
            disc_d = disc_atr * atr_c
            lim_p = en - disc_d if s == 1 else en + disc_d
            filled = False
            for k in range(1, min(3, len(cl) - g_i)):
                if (s == 1 and lo[g_i + k] <= lim_p) or (s == -1 and hi[g_i + k] >= lim_p):
                    en = lim_p; en_idx = g_i + k; filled = True; break
            if not filled:
                if disc_fallback and (g_i + 2 < len(cl)):
                    en_idx = g_i + 2; en = cl[en_idx]
                else:
                    i += 1; continue

        # Simulate Layer 1 & Layer 2 simultaneously
        ex1 = min(en_idx + h_use, len(cl) - 1)
        rp1 = (cl[ex1] - en) if s == 1 else (en - cl[ex1])
        done1 = False
        ex2 = ex1; rp2 = rp1; done2 = (lot_l2 <= 0)
        sl2_cur = -sd

        for j in range(en_idx + 1, min(en_idx + h_use + 1, len(cl))):
            fav = (hi[j] - en) if s == 1 else (en - lo[j])
            adv = (lo[j] - en) if s == 1 else (en - hi[j])
            if not done1:
                if adv <= -sd: rp1 = -sd; ex1 = j; done1 = True
                elif fav >= td1: rp1 = td1; ex1 = j; done1 = True
            if not done2:
                if adv <= sl2_cur: rp2 = sl2_cur; ex2 = j; done2 = True
                elif fav >= td2: rp2 = td2; ex2 = j; done2 = True
                # When L1 hits TP, optionally lock L2 at BEP (+0.50) if configured
                if done1 and rp1 > 0 and mode_cfg.get("l2_bep_after_l1", False):
                    sl2_cur = max(sl2_cur, 0.50)
            if done1 and done2:
                break

        net_total = lot_l1 * (rp1 - 0.35) + lot_l2 * (rp2 - 0.35)
        net_per001 = net_total / tot_lot
        trades_net.append(net_total)
        trades_norm.append(net_per001)
        ex_max = ex1 if lot_l2 <= 0 else max(ex1, ex2)
        bars_dur.append(ex_max - en_idx)

        if net_total <= 0:
            st_cnt = (st_cnt + 1) if st_dir == s else 1; st_dir = s; last_loss_pos = (ex_max - idx_range[0])
        else:
            st_dir = 0; st_cnt = 0
        i = (ex_max - idx_range[0]) + 1

    arr = np.array(trades_net, dtype=float)
    if len(arr) == 0:
        return dict(tr=0, w=0, l=0, wr=0.0, pnl=0.0, pnl01=0.0, pf=0.0, dd=0.0, avg_b=0.0)
    w = int((arr > 0).sum()); l = int((arr <= 0).sum())
    gw = float(arr[arr > 0].sum()); gl = float(-arr[arr <= 0].sum())
    eq = np.cumsum(arr); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    return dict(
        tr=len(arr), w=w, l=l, wr=round(100*w/len(arr), 2),
        pnl=round(float(arr.sum()), 2),
        pnl01=round(float(np.sum(trades_norm)), 2),
        pf=round(gw/max(gl, 1e-9), 2),
        dd=round(float(np.max(np.maximum(0.0, pk - eq))), 2),
        avg_b=round(float(np.mean(bars_dur)), 1)
    )

# Pre-train fold models for each target label set + Stage-2 Meta Classifier
fold_cache = {}
for fn, fs, fe in folds:
    tr_f = np.arange(0, fs - 96)
    te_f = np.arange(fs, fe)
    c_base = LGBMClassifier(**P_LGBM).fit(Xmat[tr_f], y3_base[tr_f])
    c_wr13 = LGBMClassifier(**P_LGBM).fit(Xmat[tr_f], y3_wr13[tr_f])
    c_wr15 = LGBMClassifier(**P_LGBM).fit(Xmat[tr_f], y3_wr15[tr_f])
    c_f24  = LGBMClassifier(**P_LGBM).fit(Xmat[tr_f], y3_fast24[tr_f])

    # Stage-2 Meta Model inside pre-OOS (time-split 75%/25% inside tr_f to prevent leakage!)
    sp_m = int(len(tr_f) * 0.75)
    tr_s1 = tr_f[:sp_m - 96]; tr_s2 = tr_f[sp_m:]
    c_s1_tmp = LGBMClassifier(**P_LGBM).fit(Xmat[tr_s1], y3_wr15[tr_s1])
    p_s2 = c_s1_tmp.predict_proba(Xmat[tr_s2])
    dir_s2 = np.where(p_s2[:,1] >= p_s2[:,2], 1, 2)
    y_meta_s2 = (y3_wr15[tr_s2] == dir_s2).astype(int)
    X_meta_tr = np.column_stack([Xmat[tr_s2], np.abs(p_s2[:,1] - p_s2[:,2]), p_s2[:,0]])
    c_meta = LGBMClassifier(n_estimators=120, learning_rate=0.03, max_depth=3, num_leaves=8, min_child_samples=80, n_jobs=-1, verbose=-1, random_state=42).fit(X_meta_tr, y_meta_s2)

    fold_cache[fn] = (c_base, c_wr13, c_wr15, c_f24, c_meta, te_f)

configs = [
    ("A_Base_0.01_RR2.2",             "base", dict(mg=0.07, rr1=2.2)),
    ("B_DualLayer_0.02_L1(1.6)+L2(3.0)", "base", dict(mg=0.07, lot_l1=1.0, lot_l2=1.0, rr1=1.6, rr2=3.0, l2_bep_after_l1=False)),
    ("C_DualLayer_0.02_BEP_L1(1.5)+L2(3.0)", "base", dict(mg=0.07, lot_l1=1.0, lot_l2=1.0, rr1=1.5, rr2=3.0, l2_bep_after_l1=True)),
    ("D_DualLayer_CD6_Floor8",        "base", dict(mg=0.07, lot_l1=1.0, lot_l2=1.0, sl_floor=8.0, rr1=1.6, rr2=3.0, cd_strikes=2, cd_bars=6)),
    ("E_ATR_AdaptPull0.18_Flr0.85ATR", "base", dict(mg=0.06, disc_atr=0.18, disc_fallback=False, sl_atr_flr=0.85, rr1=2.2, cd_strikes=2, cd_bars=6)),
    ("F_ATR_Pull0.18_Fallback_CD6",   "base", dict(mg=0.06, disc_atr=0.18, disc_fallback=True,  sl_atr_flr=0.85, rr1=2.2, cd_strikes=2, cd_bars=6)),
    ("G_InModel_Sweep1.15_RR1.35_H48","wr13", dict(mg=0.06, sl_mult=1.15, sl_floor=8.0, rr1=1.35, horizon=48)),
    ("H_InModel_Sweep1.15_RR1.50_CD6","wr15", dict(mg=0.06, sl_mult=1.15, sl_floor=8.0, rr1=1.50, horizon=48, cd_strikes=2, cd_bars=6)),
    ("I_InModel_Fast24h_RR1.30_mg05", "f24",  dict(mg=0.05, sl_mult=1.10, sl_floor=8.0, rr1=1.30, horizon=24)),
    ("J_InModel_WR15_MetaFilter0.36", "wr15_m", dict(mg=0.04, sl_mult=1.15, sl_floor=8.0, rr1=1.50, horizon=48, meta_thr=0.36)),
    ("J2_InModel_WR15_Meta0.40_CD6",  "wr15_m", dict(mg=0.04, sl_mult=1.15, sl_floor=8.0, rr1=1.50, horizon=48, meta_thr=0.40, cd_strikes=2, cd_bars=6)),
    ("K_InModel_WR13_Pull0.15ATR",    "wr13",   dict(mg=0.05, disc_atr=0.15, sl_mult=1.15, sl_floor=8.0, rr1=1.35, horizon=48)),
    ("L_InModel_WR13_Pull0.25ATR_CD6","wr13",   dict(mg=0.05, disc_atr=0.25, sl_mult=1.15, sl_floor=8.0, rr1=1.35, horizon=48, cd_strikes=2, cd_bars=6)),
    ("M_InModel_WR15_Pull0.20ATR_CD6","wr15",   dict(mg=0.05, disc_atr=0.20, sl_mult=1.15, sl_floor=8.0, rr1=1.50, horizon=48, cd_strikes=2, cd_bars=6)),
]

wf = []; un = []
for fn, fs, fe in folds:
    c_base, c_wr13, c_wr15, c_f24, c_meta, te_f = fold_cache[fn]
    p_map = {
        "base": c_base.predict_proba(Xmat[te_f]),
        "wr13": c_wr13.predict_proba(Xmat[te_f]),
        "wr15": c_wr15.predict_proba(Xmat[te_f]),
        "f24":  c_f24.predict_proba(Xmat[te_f]),
    }
    pm_15 = p_map["wr15"]
    X_m_te = np.column_stack([Xmat[te_f], np.abs(pm_15[:,1] - pm_15[:,2]), pm_15[:,0]])
    pr_meta_te = c_meta.predict_proba(X_m_te)[:, 1]
    p_map["wr15_m"] = pm_15

    for cname, mkey, kw in configs:
        r = sim_strategy(te_f, p_map[mkey], pr_meta_te, None, kw)
        r["cand"] = cname; r["fold"] = fn; wf.append(r)

    if fn == "Fold4":
        wi = np.arange(unseen_i, len(b) - 1)
        pu_map = {
            "base": c_base.predict_proba(Xmat[wi]),
            "wr13": c_wr13.predict_proba(Xmat[wi]),
            "wr15": c_wr15.predict_proba(Xmat[wi]),
            "f24":  c_f24.predict_proba(Xmat[wi]),
        }
        pm_w = pu_map["wr15"]
        pr_meta_w = c_meta.predict_proba(np.column_stack([Xmat[wi], np.abs(pm_w[:,1] - pm_w[:,2]), pm_w[:,0]]))[:, 1]
        pu_map["wr15_m"] = pm_w
        for cname, mkey, kw in configs:
            r = sim_strategy(wi, pu_map[mkey], pr_meta_w, None, kw)
            r["cand"] = cname; un.append(r)

df = pd.DataFrame(wf)
piv = df.pivot(index="cand", columns="fold", values="pnl")[["Fold1","Fold2","Fold3","Fold4"]].round(2)
agg = df.groupby("cand", as_index=False).agg(tr=("tr","sum"), w=("w","sum"), l=("l","sum"), pnl_20k=("pnl","sum"), pnl01_20k=("pnl01","sum"), worst_dd=("dd","max"), avg_b=("avg_b","mean"), pos=("pnl", lambda s: int((s>0).sum())))
agg["wr"] = (100*agg["w"]/agg["tr"]).round(2)
agg["avg_b"] = agg["avg_b"].round(1)
df_u = pd.DataFrame(un)[["cand","tr","wr","pnl"]].rename(columns={"tr":"u_tr","wr":"u_wr","pnl":"u_pnl"})
out = agg.merge(piv, on="cand").merge(df_u, on="cand").sort_values("pnl01_20k", ascending=False)
print(out[["cand","tr","w","l","wr","Fold1","Fold2","Fold3","Fold4","pnl_20k","pnl01_20k","pos","worst_dd","avg_b","u_tr","u_wr","u_pnl"]].to_string(index=False))
