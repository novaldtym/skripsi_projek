# -*- coding: utf-8 -*-
"""
Official Trainer, Ablation Auditor & Verifier untuk:
  - [REF-25] SKRIPSI-V25 -> model_m15_skripsi_v25.pkl (+ ref25_thesis_metrics.json untuk Bab IV)
  - [REF-26] PRO-V26     -> model_m15_pro_v26.pkl
"""
import os, sys, json, time, warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)

import joblib
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
import torch
import torch.nn as nn
from lightgbm import LGBMClassifier
from xgboost import XGBClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.dummy import DummyClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score, log_loss

import ref25_ref26_engine as eng

t0 = time.time()
torch.manual_seed(42)
np.random.seed(42)
FRICTION = 0.35

# ==============================================================================
# 1. TARIK DATA MT5 & BANGUN FITUR MID_2024..TERKINI
# ==============================================================================
assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
df_m15 = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 80000))
df_h1  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1,  0, 48000))
df_h4  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4,  0, 15000))
df_dxy = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_M15, 0, 80000))
si_xau = mt5.symbol_info("XAUUSD")
pt_val = si_xau.point if si_xau else 0.01
mt5.shutdown()

df_m15 = df_m15[df_m15.index <= df_m15.index[-2]].copy()
df_m15 = df_m15[df_m15.index >= max(df_m15.index[0], df_dxy.index[0])]
dxy_al = pd.merge_asof(
    pd.DataFrame({"time": df_m15.index}).sort_values("time"),
    df_dxy.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

b_all, fcols, zsb_all, zss_all, atr_all = eng.extract_ref25_ref26_features(df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=dxy_al)
mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
b = b_all.iloc[mid24_i:].copy()
zsb = zsb_all[mid24_i:]; zss = zss_all[mid24_i:]; atr_u = atr_all[mid24_i:]
oo_i = len(b) - 5000
print(f"Dataset Mid_2024..Now: {len(b)} bars ({b.index[0]} -> {b.index[-1]}) | OOS={len(b)-oo_i} bars | Features={len(fcols)}")

# Statistika Deskriptif (Tabel 4.1)
def desc_row(s, name):
    return {
        "name": name, "mean": round(float(s.mean()), 6), "std": round(float(s.std()), 6),
        "min": round(float(s.min()), 6), "max": round(float(s.max()), 6),
        "kurt": round(float(s.kurtosis()), 2), "skew": round(float(s.skew()), 2),
    }

xau_ret = np.log(b["close"] / b["close"].shift(1)).dropna()
dxy_close = dxy_al.loc[b.index, "close"]
dxy_ret = np.log(dxy_close / dxy_close.shift(1)).dropna()
sp_pips = b["spread"].astype(float) * 0.1  # spread points -> pips (0.01pt -> 1 pip = 10pts? Exness XAU 1pt=$0.01 -> 10pts=$0.1=1pip)
# Cek satuan spread MT5 aktual:
med_sp_usd = float(np.median(b["spread"].values) * pt_val)
print(f"Observed median Exness spread: ${med_sp_usd:.3f} ({np.median(b['spread'].values):.1f} pts)")

tabel_4_1 = [
    desc_row(b["close"], "XAUUSD Close ($)"),
    desc_row(xau_ret, "XAUUSD Log-Return M15"),
    desc_row(dxy_close, "DXY Close (Poin)"),
    desc_row(dxy_ret, "DXY Log-Return M15"),
    desc_row(b["spread"].astype(float) * pt_val, "Spread Broker ($/oz)"),
]

# Label Generation
rr_list = [1.0, 1.5, 2.0]
cl = b["close"].values.astype(float); hi = b["high"].values.astype(float); lo = b["low"].values.astype(float)
y3m, bwm, swm, bm = {}, {}, {}, {}
for rr in rr_list:
    tb = np.maximum(zsb * rr, 1.0 * atr_u); ts = np.maximum(zss * rr, 1.0 * atr_u)
    n = len(cl); y3 = np.zeros(n, dtype=int); bw = np.zeros(n, dtype=bool); sw = np.zeros(n, dtype=bool)
    for i in range(n - 48):
        c0 = cl[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
        for k in range(1, 49):
            if lo[i + k] <= c0 - zsb[i]: bh = -1; bk = k; break
            if hi[i + k] >= c0 + tb[i]:  bh =  1; bk = k; break
        for k in range(1, 49):
            if hi[i + k] >= c0 + zss[i]: sh = -1; sk = k; break
            if lo[i + k] <= c0 - ts[i]:  sh =  1; sk = k; break
        bw[i] = (bh == 1) if bh != 0 else ((cl[i + 48] - c0 - FRICTION) > 0.0)
        sw[i] = (sh == 1) if sh != 0 else ((c0 - cl[i + 48] - FRICTION) > 0.0)
        if bh == 1 and sh != 1: y3[i] = 1
        elif sh == 1 and bh != 1: y3[i] = 2
        elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2
    y3m[rr] = y3; bwm[rr] = bw; swm[rr] = sw; bm[rr] = (tb, zsb, ts, zss)

def eval_exec(df_s, sig, tp, sl, h=48):
    c_ = df_s["close"].values; h_ = df_s["high"].values; l_ = df_s["low"].values
    pnls = []; i = 0; n = len(c_)
    while i < n - 1:
        s = sig[i]
        if s == 0: i += 1; continue
        en = c_[i]; td = tp[i]; sd = sl[i]
        end = (n - 1) if h is None else min(n - 1, i + h)
        ex = end; rp = (c_[end] - en) if s == 1 else (en - c_[end])
        for j in range(i + 1, end + 1):
            if s == 1:
                if l_[j] <= en - sd: rp = -sd; ex = j; break
                if h_[j] >= en + td: rp =  td; ex = j; break
            else:
                if h_[j] >= en + sd: rp = -sd; ex = j; break
                if l_[j] <= en - td: rp =  td; ex = j; break
        pnls.append(rp - FRICTION); i = ex + 1
    if not pnls: return dict(trades=0, wr=0.0, pnl=0.0, pf=0.0, dd=0.0)
    a = np.array(pnls); eq = np.cumsum(a); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    ws = float(a[a > 0].sum()); ls = float(-a[a <= 0].sum())
    return dict(trades=len(a), wr=round(100.0 * float((a > 0).mean()), 2), pnl=round(float(a.sum()), 2),
                pf=round(ws / ls if ls > 1e-9 else 99.0, 2), dd=round(float(np.max(np.maximum(0.0, pk - eq))), 2))

def train_mlp(Xtr, ytr, seed=42):
    torch.manual_seed(seed)
    sc = StandardScaler(); Xs = sc.fit_transform(Xtr)
    net = eng.TorchMLP(Xs.shape[1], 3)
    opt = torch.optim.AdamW(net.parameters(), lr=1.5e-3, weight_decay=2e-2)
    loss_fn = nn.CrossEntropyLoss()
    xt = torch.tensor(Xs, dtype=torch.float32); yt = torch.tensor(ytr, dtype=torch.long)
    bs = min(512, max(64, len(Xs) // 16))
    net.train()
    for _ in range(10):
        perm = torch.randperm(len(Xs))
        for p0 in range(0, len(Xs), bs):
            ib = perm[p0:p0 + bs]
            if len(ib) < 8: continue
            opt.zero_grad(); loss_fn(net(xt[ib]), yt[ib]).backward(); opt.step()
    net.eval()
    return net, sc

def pred_mlp(net, sc, X):
    with torch.no_grad():
        return torch.softmax(net(torch.tensor(sc.transform(X), dtype=torch.float32)), dim=1).numpy()

P_LGBM_M = dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025,
                max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1,
                colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1)
P_LGBM_B = dict(objective="binary", n_estimators=200, learning_rate=0.025,
                max_depth=4, num_leaves=14, min_child_samples=60, subsample=0.8, subsample_freq=1,
                colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1)
P_XGB_M  = dict(objective="multi:softprob", num_class=3, n_estimators=180, learning_rate=0.03,
                max_depth=4, min_child_weight=50, subsample=0.8, colsample_bytree=0.6,
                reg_alpha=2.0, reg_lambda=6.0, tree_method="hist", n_jobs=-1, verbosity=0, random_state=42)
P_XGB_B  = dict(objective="binary:logistic", n_estimators=160, learning_rate=0.03,
                max_depth=4, min_child_weight=45, subsample=0.8, colsample_bytree=0.6,
                reg_alpha=2.0, reg_lambda=6.0, tree_method="hist", n_jobs=-1, verbosity=0, random_state=42)

def fit_dual_stage(Xmat, tr_i, te_i, is_pro=False, purge=96, y3_override=None, bw_override=None, sw_override=None):
    y3src = y3_override if y3_override is not None else y3m
    bwsrc = bw_override if bw_override is not None else bwm
    swsrc = sw_override if sw_override is not None else swm
    Xtr = Xmat[tr_i]; Xte = Xmat[te_i]; y15 = y3src[1.5][tr_i]
    ntr = len(tr_i); fs = ntr // 4; oof = np.zeros((ntr, 3))
    for k in range(4):
        s, e = k * fs, (k + 1) * fs if k < 3 else ntr
        ti = [j for j in range(ntr) if j < max(0, s - purge) or j >= min(ntr, e + purge)]
        p1 = LGBMClassifier(**P_LGBM_M, random_state=42).fit(Xtr[ti], y15[ti]).predict_proba(Xtr[s:e])
        if is_pro:
            p2 = XGBClassifier(**P_XGB_M).fit(Xtr[ti], y15[ti]).predict_proba(Xtr[s:e])
            mn, ms = train_mlp(Xtr[ti], y15[ti])
            p3 = pred_mlp(mn, ms, Xtr[s:e])
            oof[s:e] = 0.50 * p1 + 0.35 * p2 + 0.15 * p3
        else:
            oof[s:e] = p1
    m1 = LGBMClassifier(**P_LGBM_M, random_state=42).fit(Xtr, y15)
    pt1 = m1.predict_proba(Xte) if len(te_i) > 0 else np.zeros((0, 3))
    m2, m3_n, m3_s = None, None, None
    if is_pro:
        m2 = XGBClassifier(**P_XGB_M).fit(Xtr, y15)
        m3_n, m3_s = train_mlp(Xtr, y15)
        p_te = (0.50 * pt1 + 0.35 * m2.predict_proba(Xte) + 0.15 * pred_mlp(m3_n, m3_s, Xte)) if len(te_i) > 0 else np.zeros((0, 3))
    else:
        p_te = pt1

    d_tr = np.where(oof[:, 1] - oof[:, 2] >= 0.08, 1, np.where(oof[:, 2] - oof[:, 1] >= 0.08, -1, 0))
    d_te = np.where(p_te[:, 1] - p_te[:, 2] >= 0.08, 1, np.where(p_te[:, 2] - p_te[:, 1] >= 0.08, -1, 0)) if len(te_i) > 0 else np.zeros(0, dtype=int)
    Xmtr = np.column_stack([Xtr, oof, (d_tr == 1).astype(float)])
    Xmte = np.column_stack([Xte, p_te, (d_te == 1).astype(float)]) if len(te_i) > 0 else np.zeros((0, Xmtr.shape[1]))
    act = np.where(d_tr != 0)[0]

    s2_lgb, s2_xgb = {}, {}
    ev_mat = np.zeros((len(te_i), 3)); tp_s, sl_s = {}, {}
    for ri, rr in enumerate(rr_list):
        ym = np.where(d_tr == 1, bwsrc[rr][tr_i].astype(int), np.where(d_tr == -1, swsrc[rr][tr_i].astype(int), 0))
        bl = LGBMClassifier(**P_LGBM_B, random_state=42).fit(Xmtr[act], ym[act])
        s2_lgb[rr] = bl
        if is_pro:
            bx = XGBClassifier(**P_XGB_B).fit(Xmtr[act], ym[act])
            s2_xgb[rr] = bx
            pm = (0.55 * bl.predict_proba(Xmte)[:, 1] + 0.45 * bx.predict_proba(Xmte)[:, 1]) if len(te_i) > 0 else np.zeros(0)
        else:
            pm = bl.predict_proba(Xmte)[:, 1] if len(te_i) > 0 else np.zeros(0)
        if len(te_i) > 0:
            tb_e, sb_e, ts_e, ss_e = [arr[te_i] for arr in bm[rr]]
            tpa = np.where(d_te == 1, tb_e, ts_e); sla = np.where(d_te == 1, sb_e, ss_e)
            tp_s[ri] = tpa; sl_s[ri] = sla
            ev_mat[:, ri] = pm * tpa - (1.0 - pm) * sla - FRICTION

    if len(te_i) > 0:
        bri = np.argmax(ev_mat, axis=1); bev = np.max(ev_mat, axis=1)
        tpd = np.choose(bri, [tp_s[r] for r in range(3)]); sld = np.choose(bri, [sl_s[r] for r in range(3)])
    else:
        bev = tpd = sld = np.zeros(0)
    mods = (m1, m2, m3_n, m3_s, s2_lgb, s2_xgb)
    return p_te, d_te, bev, tpd, sld, mods

# ==============================================================================
# 2. AUDIT OOS HELD-OUT (5.000 BAR TERAKHIR) & METRIK BAB IV SKRIPSI
# ==============================================================================
Xmat = b[fcols].values.astype(float)
tr_oos = np.arange(0, oo_i - 96)
te_oos = np.arange(oo_i, len(b))
y_oos = y3m[1.5][te_oos]
gk_oos = b["GK_Vol_Ratio"].values[te_oos]

print("\n[AUDIT 1] Menilai REF-25 (SKRIPSI Base Pure LGBM) & REF-26 (PRO Ensemble) pada OOS 5000 bar...")
p25, d25, ev25, tp25, sl25, mods25 = fit_dual_stage(Xmat, tr_oos, te_oos, is_pro=False)
p26, d26, ev26, tp26, sl26, mods26 = fit_dual_stage(Xmat, tr_oos, te_oos, is_pro=True)

r25_h48 = eval_exec(b.iloc[te_oos], np.where((d25!=0)&(ev25>=0.80)&(gk_oos>=0.75), d25, 0), tp25, sl25, h=48)
r25_ntc = eval_exec(b.iloc[te_oos], np.where((d25!=0)&(ev25>=0.80)&(gk_oos>=0.75), d25, 0), tp25, sl25, h=None)
r26_h48 = eval_exec(b.iloc[te_oos], np.where((d26!=0)&(ev26>=0.80)&(gk_oos>=0.75), d26, 0), tp26, sl26, h=48)
r26_ntc = eval_exec(b.iloc[te_oos], np.where((d26!=0)&(ev26>=0.80)&(gk_oos>=0.75), d26, 0), tp26, sl26, h=None)
print(f"  REF-25 OOS: h=48 -> {r25_h48} | NoTimeCut -> {r25_ntc}")
print(f"  REF-26 OOS: h=48 -> {r26_h48} | NoTimeCut -> {r26_ntc}")

# 10-Dummy Zero-Overlap Verification untuk REF-25 & REF-26
def run_10dummy(real_pnl, is_pro):
    rng = np.random.default_rng(777); dp = []
    for _ in range(10):
        sh = int(rng.integers(500, len(tr_oos) - 500))
        y3d = {1.5: np.zeros(len(b), dtype=int)}; y3d[1.5][tr_oos] = np.roll(y3m[1.5][tr_oos], sh)
        bwd = {rr: np.zeros(len(b), dtype=bool) for rr in rr_list}
        swd = {rr: np.zeros(len(b), dtype=bool) for rr in rr_list}
        for rr in rr_list:
            bwd[rr][tr_oos] = np.roll(bwm[rr][tr_oos], sh)
            swd[rr][tr_oos] = np.roll(swm[rr][tr_oos], sh)
        _, dd, ed, td, sd, _ = fit_dual_stage(Xmat, tr_oos, te_oos, is_pro=is_pro, y3_override=y3d, bw_override=bwd, sw_override=swd)
        dp.append(eval_exec(b.iloc[te_oos], np.where((dd!=0)&(ed>=0.80)&(gk_oos>=0.75), dd, 0), td, sd, h=48)["pnl"])
    da = np.array(dp)
    return dict(beat=int((real_pnl > da).sum()), mean=round(float(da.mean()), 2), min=round(float(da.min()), 2), max=round(float(da.max()), 2))

dum25 = run_10dummy(r25_h48["pnl"], False)
dum26 = run_10dummy(r26_h48["pnl"], True)
print(f"  10-Dummy REF-25: Beat={dum25['beat']}/10 (Mean=${dum25['mean']:+.2f}, Min=${dum25['min']:+.2f}, Max=${dum25['max']:+.2f})")
print(f"  10-Dummy REF-26: Beat={dum26['beat']}/10 (Mean=${dum26['mean']:+.2f}, Min=${dum26['min']:+.2f}, Max=${dum26['max']:+.2f})")

# Tabel 4.2: Komparasi Algoritma OOS (3-Class + Directional Buy vs Sell AUC)
def cls_metrics(name, pr3):
    yp = np.argmax(pr3, axis=1)
    acc = accuracy_score(y_oos, yp) * 100.0
    mf1 = f1_score(y_oos, yp, average="macro") * 100.0
    ll  = log_loss(y_oos, np.clip(pr3, 1e-6, 1.0 - 1e-6))
    # Directional Buy-vs-Sell AUC di sampel terarah (y_oos in {1, 2})
    msk = np.isin(y_oos, [1, 2])
    y_dir = (y_oos[msk] == 1).astype(int)
    p_dir = pr3[msk, 1] / np.maximum(pr3[msk, 1] + pr3[msk, 2], 1e-9)
    auc_dir = roc_auc_score(y_dir, p_dir)
    # Multi-class OvR AUC
    auc_ovr = roc_auc_score(y_oos, pr3, multi_class="ovr", average="macro")
    return dict(name=name, acc=round(acc, 2), macro_f1=round(mf1, 2), auc_ovr=round(auc_ovr, 4), auc_dir=round(auc_dir, 4), log_loss=round(ll, 4))

Xtr_o, ytr_o, Xte_o = Xmat[tr_oos], y3m[1.5][tr_oos], Xmat[te_oos]
p_dum = DummyClassifier(strategy="most_frequent").fit(Xtr_o, ytr_o).predict_proba(Xte_o)
p_lgb_def = LGBMClassifier(objective="multiclass", num_class=3, n_jobs=-1, verbose=-1, random_state=42).fit(Xtr_o, ytr_o).predict_proba(Xte_o)
p_rf = RandomForestClassifier(n_estimators=120, max_depth=8, min_samples_leaf=50, n_jobs=-1, random_state=42).fit(Xtr_o, ytr_o).predict_proba(Xte_o)
p_xgb = XGBClassifier(**P_XGB_M).fit(Xtr_o, ytr_o).predict_proba(Xte_o)

tabel_4_2 = [
    cls_metrics("Dummy (Majority Class)", p_dum),
    cls_metrics("LightGBM Baseline (Default)", p_lgb_def),
    cls_metrics("Random Forest (120 Trees)", p_rf),
    cls_metrics("XGBoost (Depth 4, Hist)", p_xgb),
    cls_metrics("LightGBM Tuned REF-25 (Usulan Skripsi)", p25),
    cls_metrics("PRO-V26 Ensemble (LGBM+XGB+MLP)", p26),
]

# Tabel 4.3: Selective Thresholding EV Trade-off (REF-25)
tabel_4_3 = []
for thr_name, ev_t, use_gk in [
    ("Tanpa Filter EV (Semua Arah)", -99.0, False),
    ("EV >= \$0,00 (Break-Even Teoritis)", 0.0, True),
    ("EV >= +\$0,40 (Moderat)", 0.40, True),
    ("EV >= +\$0,80 + GK>=0,75 (Rekomendasi REF-25)", 0.80, True),
    ("EV >= +\$1,20 + GK>=0,75 (Ketat/Sniper)", 1.20, True),
]:
    mask_gk = (gk_oos >= 0.75) if use_gk else np.ones(len(d25), dtype=bool)
    sg = np.where((d25 != 0) & (ev25 >= ev_t) & mask_gk, d25, 0)
    res_t = eval_exec(b.iloc[te_oos], sg, tp25, sl25, h=48)
    cov_pct = round(100.0 * float((sg != 0).sum()) / len(sg), 2)
    tabel_4_3.append({"threshold": thr_name, "cov_pct": cov_pct, **res_t})

# Tabel 4.4: Top 15 Feature Gain Stage-1 REF-25
gn = mods25[0].booster_.feature_importance(importance_type="gain")
tot_g = float(np.sum(gn)) + 1e-9
top15_raw = sorted([(fcols[i], round(float(gn[i]) / tot_g * 100.0, 2)) for i in range(len(fcols))], key=lambda x: -x[1])[:15]
acc_g = 0.0; tabel_4_4 = []
for rank, (fn, gp) in enumerate(top15_raw, 1):
    acc_g = round(acc_g + gp, 2)
    tabel_4_4.append({"rank": rank, "feature": fn, "gain_pct": gp, "cum_pct": acc_g})

# Tabel 4.5: Leave-One-Domain-Out Ablation (REF-25 OOS)
dxy_cols  = {col for col in fcols if "DXY" in col}
mtf_cols  = {col for col in fcols if ("H1_" in col or "H4_" in col or "MTF_" in col or "HTF_" in col)}
mac_cols  = {col for col in fcols if ("Macro_" in col or "Session_" in col or "Is_London" in col or "Is_NY" in col)}
smc_cols  = {col for col in fcols if any(k in col for k in ["FVG", "OB_", "Sweep", "Zone_", "Swing_", "Slanted", "Projected", "Floor", "Ceil", "Pullback", "MidAir", "Headroom"])}

tabel_4_5 = []
for ab_name, drop_set in [
    ("Model Penuh REF-25 (All Domains)", set()),
    ("Ablasi Domain Intermarket DXY", dxy_cols),
    ("Ablasi Multi-Timeframe H1/H4", mtf_cols),
    ("Ablasi Makroekonomi & Sesi", mac_cols),
    ("Ablasi SMC & Geometri Zona", smc_cols),
]:
    keep_cols = [col for col in fcols if col not in drop_set]
    Xk = b[keep_cols].values.astype(float)
    pk, dk, ek, tk, sk, _ = fit_dual_stage(Xk, tr_oos, te_oos, is_pro=False)
    cm = cls_metrics(ab_name, pk)
    trm = eval_exec(b.iloc[te_oos], np.where((dk != 0) & (ek >= 0.80) & (gk_oos >= 0.75), dk, 0), tk, sk, h=48)
    tabel_4_5.append({"config": ab_name, "n_feats": len(keep_cols), **cm, **trm})

metrics_out = {
    "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    "n_bars_mid24": len(b), "oos_bars": len(te_oos),
    "period_start": str(b.index[0]), "period_end": str(b.index[-1]),
    "oos_start": str(b.index[oo_i]), "oos_end": str(b.index[-1]),
    "median_spread_usd": round(med_sp_usd, 3),
    "ref25_oos_h48": r25_h48, "ref25_oos_ntc": r25_ntc, "ref25_dummy": dum25,
    "ref26_oos_h48": r26_h48, "ref26_oos_ntc": r26_ntc, "ref26_dummy": dum26,
    "tabel_4_1": tabel_4_1, "tabel_4_2": tabel_4_2, "tabel_4_3": tabel_4_3,
    "tabel_4_4": tabel_4_4, "tabel_4_5": tabel_4_5,
}
with open(os.path.join(BASE_DIR, "ref25_thesis_metrics.json"), "w", encoding="utf-8") as f:
    json.dump(metrics_out, f, indent=2)
print("\n[SAVED] ref25_thesis_metrics.json selesai!")

# ==============================================================================
# 3. LATIH ULANG PRODUKSI FINAL PADA SEMUA BAR MID_2024..TERKINI & SIMPAN BUNDLE
# ==============================================================================
print("\n[TRAIN FINAL] Melatih model produksi penuh pada seluruh data Mid_2024..Terkini...")
full_tr = np.arange(0, len(b) - 48)
_, _, _, _, _, fm25 = fit_dual_stage(Xmat, full_tr, np.zeros(0, dtype=int), is_pro=False)
bundle_25 = eng.DualStageDynRRBundle(
    model_id="SKRIPSI-V25", ref_id="REF-25", feature_cols=fcols,
    stage1_lgbm=fm25[0], stage2_lgbm_dict=fm25[4],
    rr_list=[1.0, 1.5, 2.0], margin_thr=0.08, ev_thr=0.80, gk_min=0.75, friction=0.35,
    weights_s1=(1.0, 0.0, 0.0), weights_s2=(1.0, 0.0), metadata=metrics_out
)
p25_path = os.path.join(BASE_DIR, "model_m15_skripsi_v25.pkl")
joblib.dump(bundle_25, p25_path, compress=3)

_, _, _, _, _, fm26 = fit_dual_stage(Xmat, full_tr, np.zeros(0, dtype=int), is_pro=True)
bundle_26 = eng.DualStageDynRRBundle(
    model_id="PRO-V26", ref_id="REF-26", feature_cols=fcols,
    stage1_lgbm=fm26[0], stage2_lgbm_dict=fm26[4],
    rr_list=[1.0, 1.5, 2.0], margin_thr=0.08, ev_thr=0.80, gk_min=0.75, friction=0.35,
    stage1_xgb=fm26[1], stage1_mlp_state=fm26[2].state_dict(), stage1_mlp_scaler=fm26[3],
    stage2_xgb_dict=fm26[5], weights_s1=(0.50, 0.35, 0.15), weights_s2=(0.55, 0.45),
    metadata=metrics_out
)
p26_path = os.path.join(BASE_DIR, "model_m15_pro_v26.pkl")
joblib.dump(bundle_26, p26_path, compress=3)

# Smoke-test reload & decision inference on real latest closed candle
b25_loaded = joblib.load(p25_path)
b26_loaded = joblib.load(p26_path)
t_inf = time.time()
dec25 = b25_loaded.decide_trade(b, row_idx=-2)
dec26 = b26_loaded.decide_trade(b, row_idx=-2)
ms_inf = (time.time() - t_inf) * 1000.0
print(f"[VERIFIED] Reload & Inference OK ({ms_inf:.1f} ms)")
print(f"  REF-25 latest bar decision: {dec25['reason']}")
print(f"  REF-26 latest bar decision: {dec26['reason']}")
print(f"\nCompleted in {time.time()-t0:.1f}s.")

