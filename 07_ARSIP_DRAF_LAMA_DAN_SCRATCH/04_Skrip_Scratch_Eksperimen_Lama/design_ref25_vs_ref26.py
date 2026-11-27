"""
R&D Benchmark: Merancang REF 25 (SKRIPSI Base) vs Kandidat REF 26 (PRO Free Architecture)
Aturan Keras:
- 100% Zero Leakage (semua H1/H4/DXY causal closed-bar, OOF internal Stage-1 -> Stage-2)
- Evaluasi Apple-to-Apple pada rentang waktu OOS identik (~76.5 hari terakhir = 5000 bar M15) @0.01 lot & Risk-Normalized!
Kandidat:
  [REF25_BASE] XAUUSD M15 Pure LightGBM ZoneLGBM_DynRR (Base_ProxyMacro + Zone_SL_Pct + GK>=0.75)
  [PRO_A_M15_ENS] XAUUSD M15 Heterogeneous Ensemble (LightGBM + XGBoost + PyTorch MLP) DynRR
  [PRO_B_M15_BEP] Sama seperti PRO_A + Smart BEP (+0.15R lock setelah menyentuh +1.0R)
  [PRO_C_M30_ENS] XAUUSD M30 (2022-2026, ~53k bar) LGBM+XGB Ensemble + Causal M15 Intra-Bar Microstructure + DynRR
  [PRO_D_COMBO]   Portfolio M15 (PRO_A) + M30 (PRO_C) gabungan!
"""
import os, sys, time, itertools, warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE); sys.path.insert(0, os.path.join(BASE, "scratch"))

import numpy as np, pandas as pd, MetaTrader5 as mt5, torch, torch.nn as nn
from lightgbm import LGBMClassifier
from xgboost import XGBClassifier
from sklearn.preprocessing import StandardScaler
import real_macro_pipeline as rmp
import pov_and_dl_module as pdl

t0 = time.time()
torch.manual_seed(42); np.random.seed(42)
FRICTION = 0.35

assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
df_m15 = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 80000))
df_m30 = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M30, 0, 56000))
df_h1  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1,  0, 48000))
df_h4  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4,  0, 15000))
df_dxy_m15 = to_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 80000))
df_dxy_m30 = to_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M30, 0, 56000))
mt5.shutdown()

oos_start_ts = df_m15.index[-5000]
print(f"OOS Anchor (5000 M15 bars): {oos_start_ts} -> {df_m15.index[-2]}")

JUNK_7 = {"Session_Asia", "ATR_14", "Macro_Post_Event_Decay", "Struct_Trend_Score", "H1_EMA50_Slope", "BB_Bandwidth", "Overextension_EMA9", "BB_Pos"}

def build_features(df_main, df_dxy_src, is_m30=False, df_m15_sub=None):
    df_m = df_main[df_main.index <= df_main.index[-2]].copy()
    df_m = df_m[df_m.index >= max(df_m.index[0], df_dxy_src.index[0])]
    dxy_al = pd.merge_asof(pd.DataFrame({"time": df_m.index}).sort_values("time"),
                           df_dxy_src.rename_axis("dt").reset_index().sort_values("dt"),
                           left_on="time", right_on="dt", direction="backward").set_index("time")[["open","high","low","close","tick_volume"]]
    b = rmp.extract_real_macro_features(df_m, df_h1=df_h1, df_h4=df_h4, df_dxy=dxy_al).copy()
    c = b["close"].astype(float); o = b["open"].astype(float); h = b["high"].astype(float); l = b["low"].astype(float)
    v = np.maximum(b["tick_volume"].astype(float), 1.0); idx = b.index
    atr_v = np.maximum(b["ATR_Pct"].astype(float) * c, 1e-6)
    r1 = np.log(np.maximum(c / c.shift(1).fillna(c), 1e-6)); r4 = np.log(np.maximum(c / c.shift(4).fillna(c), 1e-6))
    b["VarRatio_4_16"] = np.clip(r4.rolling(64, min_periods=16).var().fillna(4e-8) / (4.0 * np.maximum(r1.rolling(64, min_periods=16).var().fillna(1e-8), 1e-11)), 0.1, 4.0)
    log_hl = np.log(np.maximum(h / np.maximum(l, 1e-6), 1.0 + 1e-9)); log_co = np.log(np.maximum(c / np.maximum(o, 1e-6), 1e-6))
    gk_bar = np.maximum(0.5 * (log_hl ** 2) - (2.0 * np.log(2.0) - 1.0) * (log_co ** 2), 1e-12)
    b["GK_Vol_Ratio"] = np.clip(np.sqrt(gk_bar.rolling(16, min_periods=4).mean().fillna(gk_bar)) / (np.sqrt(gk_bar.rolling(96, min_periods=16).mean().fillna(gk_bar)) + 1e-9), 0.1, 6.0)
    b["MTF_Trend_Align"] = np.clip(b["H1_Trend_Strength"] * b["Trend_H4_Bull"], -6.0, 6.0)
    tp_p = (h + l + c) / 3.0
    vwap = pd.Series(tp_p * v, index=idx).groupby(idx.date).cumsum() / np.maximum(pd.Series(v, index=idx).groupby(idx.date).cumsum(), 1e-6)
    b["VWAP_Session_Z"] = np.clip((c - vwap) / atr_v, -8.0, 8.0)
    abs_chg1 = c.diff().abs().fillna(0.0)
    b["Kaufman_ER_12"] = np.clip((c - c.shift(12).fillna(c)).abs() / (abs_chg1.rolling(12, min_periods=2).sum() + 1e-9), 0.0, 1.0)
    sw_lo8 = l.rolling(8, min_periods=1).min(); sw_hi8 = h.rolling(8, min_periods=1).max()
    sw_lo20 = l.rolling(20, min_periods=1).min(); sw_hi20 = h.rolling(20, min_periods=1).max()
    sl_min = 3.5 if is_m30 else 2.5
    zsl_b = np.clip((c - sw_lo8) + 0.30 * atr_v, np.maximum(0.80 * atr_v, sl_min), 2.2 * atr_v)
    zsl_s = np.clip((sw_hi8 - c) + 0.30 * atr_v, np.maximum(0.80 * atr_v, sl_min), 2.2 * atr_v)
    # Scale-free Zone_SL_Pct sebagai fitur (bebas drift nominal emas!), sementara USD dipakai untuk eksekusi bar!
    b["Zone_SL_Pct_B"] = np.clip(zsl_b / c * 100.0, 0.01, 5.0)
    b["Zone_SL_Pct_S"] = np.clip(zsl_s / c * 100.0, 0.01, 5.0)
    b["Zone_Clearance_Buy"]  = np.clip((sw_hi20 - c) / np.maximum(zsl_b, 0.5), 0.0, 6.0)
    b["Zone_Clearance_Sell"] = np.clip((c - sw_lo20) / np.maximum(zsl_s, 0.5), 0.0, 6.0)
    prev5_lo = l.shift(1).rolling(6, min_periods=2).min(); prev5_hi = h.shift(1).rolling(6, min_periods=2).max()
    prev20_lo = l.shift(1).rolling(20, min_periods=5).min(); prev20_hi = h.shift(1).rolling(20, min_periods=5).max()
    b["Bull_Sweep_Rec6"]  = np.clip((prev5_lo - l) / atr_v, -2.0, 4.0) * (c > prev5_lo).astype(float)
    b["Bear_Sweep_Rec6"]  = np.clip((h - prev5_hi) / atr_v, -2.0, 4.0) * (c < prev5_hi).astype(float)
    b["Bull_Sweep_Rec20"] = np.clip((prev20_lo - l) / atr_v, -2.0, 4.0) * (c > prev20_lo).astype(float)
    b["Bear_Sweep_Rec20"] = np.clip((h - prev20_hi) / atr_v, -2.0, 4.0) * (c < prev20_hi).astype(float)
    b["Body_ATR_Signed"] = np.clip((c - o) / atr_v, -4.0, 4.0)
    b["LoWick_ATR"] = np.clip((np.minimum(o, c) - l) / atr_v, 0.0, 4.0)
    b["UpWick_ATR"] = np.clip((h - np.maximum(o, c)) / atr_v, 0.0, 4.0)
    b = pdl.add_human_trader_pov_features(b)
    b["DXY_XAU_BetaDiverg"] = np.clip((b["XAU_Return_1"] + b["DXY_Return_1"]) * 100.0, -3.0, 3.0) if "DXY_Return_1" in b.columns else 0.0

    extra_m30 = []
    if is_m30 and df_m15_sub is not None:
        # 4 Fitur Struktur Intra-M30 kausal dari 2 bar M15 yang membentuk bar M30 tertutup!
        m15 = df_m15_sub.copy()
        m15["m30_bin"] = m15.index.floor("30min")
        m15["body"] = m15["close"] - m15["open"]
        m15["pos"] = m15.groupby("m30_bin").cumcount()
        g0 = m15[m15["pos"] == 0].set_index("m30_bin")
        g1 = m15[m15["pos"] == 1].set_index("m30_bin")
        acc = (g1["body"] - g0["body"]).reindex(b.index).fillna(0.0) / atr_v
        vol_skew = (g1["tick_volume"] / np.maximum(g0["tick_volume"] + g1["tick_volume"], 1.0)).reindex(b.index).fillna(0.5)
        lw_late = ((np.minimum(g1["open"], g1["close"]) - g1["low"]).reindex(b.index).fillna(0.0)) / atr_v
        uw_late = ((g1["high"] - np.maximum(g1["open"], g1["close"])).reindex(b.index).fillna(0.0)) / atr_v
        b["M15_Sub_Accel"] = np.clip(acc, -4.0, 4.0)
        b["M15_Sub_VolSkew"] = np.clip(vol_skew, 0.0, 1.0)
        b["M15_Sub_LateLoWick"] = np.clip(lw_late, 0.0, 4.0)
        b["M15_Sub_LateUpWick"] = np.clip(uw_late, 0.0, 4.0)
        extra_m30 = ["M15_Sub_Accel", "M15_Sub_VolSkew", "M15_Sub_LateLoWick", "M15_Sub_LateUpWick"]

    fcols = [col for col in list(dict.fromkeys(
        [col for col in rmp.FEATS_SKRIPSI_65 if col not in JUNK_7] + ["VarRatio_4_16", "GK_Vol_Ratio", "MTF_Trend_Align", "VWAP_Session_Z", "Kaufman_ER_12"] +
        list(rmp.PRO_INSTITUTIONAL_8) + pdl.POV_EXTRA_COLS + ["ATR_Pct", "DXY_XAU_BetaDiverg", "Zone_SL_Pct_B", "Zone_SL_Pct_S",
        "Zone_Clearance_Buy", "Zone_Clearance_Sell", "Bull_Sweep_Rec6", "Bear_Sweep_Rec6", "Bull_Sweep_Rec20",
        "Bear_Sweep_Rec20", "Body_ATR_Signed", "LoWick_ATR", "UpWick_ATR", "Dist_Projected_Upper", "Dist_Projected_Lower", "Slanted_Position"] + extra_m30
    )) if col in b.columns]
    for col in fcols:
        b[col] = b[col].replace([np.inf, -np.inf], np.nan).fillna(0.0)
    return b, fcols, zsl_b.values, zsl_s.values, atr_v.values

def make_labels(b, zsb, zss, atrv, h=48):
    cl = b["close"].values.astype(float); hi = b["high"].values.astype(float); lo = b["low"].values.astype(float)
    rr_list = [1.0, 1.5, 2.0]
    y3m, bwm, swm, bm = {}, {}, {}, {}
    for rr in rr_list:
        tb = np.maximum(zsb * rr, 1.0 * atrv); ts = np.maximum(zss * rr, 1.0 * atrv)
        n = len(cl); y3 = np.zeros(n, dtype=int); bw = np.zeros(n, dtype=bool); sw = np.zeros(n, dtype=bool)
        for i in range(n - h):
            c0 = cl[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
            for k in range(1, h + 1):
                if lo[i + k] <= c0 - zsb[i]: bh = -1; bk = k; break
                if hi[i + k] >= c0 + tb[i]:  bh =  1; bk = k; break
            for k in range(1, h + 1):
                if hi[i + k] >= c0 + zss[i]: sh = -1; sk = k; break
                if lo[i + k] <= c0 - ts[i]:  sh =  1; sk = k; break
            bw[i] = (bh == 1) if bh != 0 else ((cl[i + h] - c0 - FRICTION) > 0.0)
            sw[i] = (sh == 1) if sh != 0 else ((c0 - cl[i + h] - FRICTION) > 0.0)
            if bh == 1 and sh != 1: y3[i] = 1
            elif sh == 1 and bh != 1: y3[i] = 2
            elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2
        y3m[rr] = y3; bwm[rr] = bw; swm[rr] = sw; bm[rr] = (tb, zsb, ts, zss)
    return y3m, bwm, swm, bm

def eval_exec(df_s, sig, tp, sl, h=48, use_bep=False):
    c_ = df_s["close"].values; h_ = df_s["high"].values; l_ = df_s["low"].values; ts_ = df_s.index
    pnls = []; durs_bars = []; times_exit = []; i = 0; n = len(c_)
    while i < n - 1:
        s = sig[i]
        if s == 0: i += 1; continue
        en = c_[i]; td = tp[i]; sd = sl[i]; cur_sl = -sd; hit_1r = False
        end = min(n - 1, i + h); ex = end; rp = (c_[end] - en) if s == 1 else (en - c_[end])
        for j in range(i + 1, end + 1):
            if s == 1:
                if l_[j] <= en + cur_sl: rp = cur_sl; ex = j; break
                if h_[j] >= en + td: rp = td; ex = j; break
                if use_bep and (not hit_1r) and h_[j] >= en + sd:
                    cur_sl = 0.15 * sd; hit_1r = True
            else:
                if h_[j] >= en - cur_sl: rp = cur_sl; ex = j; break
                if l_[j] <= en - td: rp = td; ex = j; break
                if use_bep and (not hit_1r) and l_[j] <= en - sd:
                    cur_sl = 0.15 * sd; hit_1r = True
        pnls.append(rp - FRICTION); durs_bars.append(ex - i); times_exit.append(ts_[ex]); i = ex + 1
    if not pnls: return dict(trades=0, wr=0.0, pnl=0.0, pf=0.0, dd=0.0, pnls=[], exits=[])
    a = np.array(pnls); eq = np.cumsum(a); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    w_s = float(a[a > 0].sum()); l_s = float(-a[a <= 0].sum())
    return dict(trades=len(a), wr=100.0 * float((a > 0).mean()), pnl=float(a.sum()),
                pf=(w_s / l_s if l_s > 1e-9 else 99.0), dd=float(np.max(np.maximum(0.0, pk - eq))), pnls=pnls, exits=times_exit)

class TorchMLP(nn.Module):
    def __init__(self, d_in, d_out):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(d_in, 48), nn.BatchNorm1d(48), nn.SiLU(), nn.Dropout(0.30),
                                 nn.Linear(48, 24), nn.SiLU(), nn.Dropout(0.20), nn.Linear(24, d_out))
    def forward(self, x): return self.net(x)

def fit_pred_mlp(Xtr, ytr, Xte, n_cls=3):
    sc = StandardScaler()
    Xs = sc.fit_transform(Xtr); Xts = sc.transform(Xte)
    net = TorchMLP(Xs.shape[1], n_cls)
    opt = torch.optim.AdamW(net.parameters(), lr=1.5e-3, weight_decay=2e-2)
    loss_fn = nn.CrossEntropyLoss()
    xt = torch.tensor(Xs, dtype=torch.float32); yt = torch.tensor(ytr, dtype=torch.long)
    bs = min(512, max(64, len(Xs) // 16))
    net.train()
    for _ in range(10):
        perm = torch.randperm(len(Xs))
        for p0 in range(0, len(Xs), bs):
            idx_b = perm[p0:p0 + bs]
            if len(idx_b) < 8: continue
            opt.zero_grad(); loss_fn(net(xt[idx_b]), yt[idx_b]).backward(); opt.step()
    net.eval()
    with torch.no_grad():
        pr = torch.softmax(net(torch.tensor(Xts, dtype=torch.float32)), dim=1).numpy()
    return pr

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

def run_block(Xmat, tr_i, te_i, y3m, bwm, swm, bm, mode="lgbm_only", purge=96):
    Xtr, Xte = Xmat[tr_i], Xmat[te_i]; y15 = y3m[1.5][tr_i]
    ntr = len(tr_i); fs = ntr // 4; oof = np.zeros((ntr, 3))
    for k in range(4):
        s, e = k * fs, (k + 1) * fs if k < 3 else ntr
        ti = [j for j in range(ntr) if j < max(0, s - purge) or j >= min(ntr, e + purge)]
        p1 = LGBMClassifier(**P_LGBM_M, random_state=42).fit(Xtr[ti], y15[ti]).predict_proba(Xtr[s:e])
        if mode == "ens3":
            p2 = XGBClassifier(**P_XGB_M).fit(Xtr[ti], y15[ti]).predict_proba(Xtr[s:e])
            p3 = fit_pred_mlp(Xtr[ti], y15[ti], Xtr[s:e], 3)
            oof[s:e] = 0.50 * p1 + 0.35 * p2 + 0.15 * p3
        elif mode == "ens2":
            p2 = XGBClassifier(**P_XGB_M).fit(Xtr[ti], y15[ti]).predict_proba(Xtr[s:e])
            oof[s:e] = 0.55 * p1 + 0.45 * p2
        else:
            oof[s:e] = p1
    pt1 = LGBMClassifier(**P_LGBM_M, random_state=42).fit(Xtr, y15).predict_proba(Xte)
    if mode == "ens3":
        pt2 = XGBClassifier(**P_XGB_M).fit(Xtr, y15).predict_proba(Xte)
        pt3 = fit_pred_mlp(Xtr, y15, Xte, 3)
        p_te = 0.50 * pt1 + 0.35 * pt2 + 0.15 * pt3
    elif mode == "ens2":
        pt2 = XGBClassifier(**P_XGB_M).fit(Xtr, y15).predict_proba(Xte)
        p_te = 0.55 * pt1 + 0.45 * pt2
    else:
        p_te = pt1

    d_tr = np.where(oof[:, 1] - oof[:, 2] >= 0.08, 1, np.where(oof[:, 2] - oof[:, 1] >= 0.08, -1, 0))
    d_te = np.where(p_te[:, 1] - p_te[:, 2] >= 0.08, 1, np.where(p_te[:, 2] - p_te[:, 1] >= 0.08, -1, 0))
    Xmtr = np.column_stack([Xtr, oof, (d_tr == 1).astype(float)]); Xmte = np.column_stack([Xte, p_te, (d_te == 1).astype(float)])
    act = np.where(d_tr != 0)[0]
    ev_mat = np.zeros((len(te_i), 3)); tp_s, sl_s = {}, {}
    for ri, rr in enumerate([1.0, 1.5, 2.0]):
        ym = np.where(d_tr == 1, bwm[rr][tr_i].astype(int), np.where(d_tr == -1, swm[rr][tr_i].astype(int), 0))
        pm1 = LGBMClassifier(**P_LGBM_B, random_state=42).fit(Xmtr[act], ym[act]).predict_proba(Xmte)[:, 1]
        if mode in ("ens3", "ens2"):
            pm2 = XGBClassifier(**P_XGB_B).fit(Xmtr[act], ym[act]).predict_proba(Xmte)[:, 1]
            pm = 0.55 * pm1 + 0.45 * pm2
        else:
            pm = pm1
        tb_e, sb_e, ts_e, ss_e = [arr[te_i] for arr in bm[rr]]
        tpa = np.where(d_te == 1, tb_e, ts_e); sla = np.where(d_te == 1, sb_e, ss_e)
        tp_s[ri] = tpa; sl_s[ri] = sla
        ev_mat[:, ri] = pm * tpa - (1.0 - pm) * sla - FRICTION
    bri = np.argmax(ev_mat, axis=1); bev = np.max(ev_mat, axis=1)
    return d_te, bev, np.choose(bri, [tp_s[r] for r in range(3)]), np.choose(bri, [sl_s[r] for r in range(3)])

print("Menyiapkan fitur M15 & M30...")
b15, f15, sb15, ss15, atr15 = build_features(df_m15, df_dxy_m15, is_m30=False)
y3_15, bw_15, sw_15, bm_15 = make_labels(b15, sb15, ss15, atr15, h=48)
oo15 = b15.index.get_indexer([oos_start_ts], method="bfill")[0]
mid24_15 = b15.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]

b30, f30, sb30, ss30, atr30 = build_features(df_m30, df_dxy_m30, is_m30=True, df_m15_sub=df_m15)
y3_30, bw_30, sw_30, bm_30 = make_labels(b30, sb30, ss30, atr30, h=36)
oo30 = b30.index.get_indexer([oos_start_ts], method="bfill")[0]
mid24_30 = b30.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]

print(f"M15 Mid_2024={len(b15)-mid24_15} bars (OOS={len(b15)-oo15}) | M30 Full={len(b30)} Mid_2024={len(b30)-mid24_30} (OOS={len(b30)-oo30})")

def run_suite(name, df_b, Xmat, st_i, oo_i, y3m, bwm, swm, bm, mode="lgbm_only", purge=96, h=48, ev_thr=0.80, use_bep=False, do_cpcv=True):
    n_span = oo_i - st_i
    cuts = [st_i + int(n_span * r) for r in (0.45, 0.62, 0.79)] + [oo_i]
    wfa_r = []; oos_res = None
    for fi, ci in enumerate(cuts):
        ei = cuts[fi + 1] if fi + 1 < len(cuts) else len(df_b)
        d_te, bev, tpd, sld = run_block(Xmat, np.arange(st_i, ci - purge), np.arange(ci, ei), y3m, bwm, swm, bm, mode=mode, purge=purge)
        gk = df_b["GK_Vol_Ratio"].values[ci:ei]
        res = eval_exec(df_b.iloc[ci:ei], np.where((d_te != 0) & (bev >= ev_thr) & (gk >= 0.75), d_te, 0), tpd, sld, h=h, use_bep=use_bep)
        wfa_r.append(round(res["pnl"], 1))
        if fi == len(cuts) - 1: oos_res = res
    cp_str = ""
    if do_cpcv:
        g_sz = (oo_i - st_i) // 6
        groups = [(st_i + g * g_sz, st_i + (g + 1) * g_sz if g < 5 else oo_i) for g in range(6)]
        cp = []
        for c1, c2 in itertools.combinations(range(6), 2):
            g1s, g1e = groups[c1]; g2s, g2e = groups[c2]
            tr_m = np.zeros(len(df_b), dtype=bool); tr_m[st_i:oo_i] = True
            tr_m[max(st_i, g1s-purge):min(oo_i, g1e+purge)] = False; tr_m[max(st_i, g2s-purge):min(oo_i, g2e+purge)] = False
            te_m = np.zeros(len(df_b), dtype=bool); te_m[g1s:g1e] = True; te_m[g2s:g2e] = True
            te_all = np.where(te_m)[0]
            d_te, bev, tpd, sld = run_block(Xmat, np.where(tr_m)[0], te_all, y3m, bwm, swm, bm, mode=mode, purge=purge)
            pm = {ix: k for k, ix in enumerate(te_all)}
            s_p = 0.0
            for gs, ge in (groups[c1], groups[c2]):
                si = [pm[ix] for ix in range(gs, ge)]; gk_g = df_b["GK_Vol_Ratio"].values[gs:ge]
                s_p += eval_exec(df_b.iloc[gs:ge], np.where((d_te[si]!=0)&(bev[si]>=ev_thr)&(gk_g>=0.75), d_te[si], 0), tpd[si], sld[si], h=h, use_bep=use_bep)["pnl"]
            cp.append(s_p)
        ca = np.array(cp); npos = int((ca > 0).sum())
        cp_str = f" | CPCV={npos}/15+ (PBO={(15-npos)/15*100:.1f}%, Mean=${ca.mean():+.1f}, Min=${ca.min():+.1f})"
    print(f"  [{name:28s}] WFA={sum(x>0 for x in wfa_r)}/4+ {wfa_r} Sum=${sum(wfa_r):+.1f} | OOS={oos_res['trades']}tr WR={oos_res['wr']:.1f}% ${oos_res['pnl']:+.2f} PF={oos_res['pf']:.2f} DD=${oos_res['dd']:.1f}{cp_str}")
    return oos_res

print("\n" + "=" * 115)
print("BENCHMARK HEAD-TO-HEAD: REF 25 (SKRIPSI PURE LGBM) vs KANDIDAT REF 26 (PRO FREE ARCHITECTURE) @0.01 LOT")
print("=" * 115)
X15 = b15[f15].values.astype(float)
X30 = b30[f30].values.astype(float)

o_ref25 = run_suite("REF25_SKRIPSI_M15_PureLGBM", b15, X15, mid24_15, oo15, y3_15, bw_15, sw_15, bm_15, mode="lgbm_only", purge=96, h=48, ev_thr=0.80, use_bep=False, do_cpcv=True)
o_proA  = run_suite("PRO_A_M15_LGBM+XGB+MLP",     b15, X15, mid24_15, oo15, y3_15, bw_15, sw_15, bm_15, mode="ens3",      purge=96, h=48, ev_thr=0.80, use_bep=False, do_cpcv=True)
o_proB  = run_suite("PRO_B_M15_ENS3+BEP1R",       b15, X15, mid24_15, oo15, y3_15, bw_15, sw_15, bm_15, mode="ens3",      purge=96, h=48, ev_thr=0.80, use_bep=True,  do_cpcv=False)
o_proC1 = run_suite("PRO_C1_M30_Mid24_LGBM+XGB",  b30, X30, mid24_30, oo30, y3_30, bw_30, sw_30, bm_30, mode="ens2",      purge=48, h=36, ev_thr=1.00, use_bep=False, do_cpcv=True)
o_proC2 = run_suite("PRO_C2_M30_Full4Yr_LGBM+XGB",b30, X30, 0,        oo30, y3_30, bw_30, sw_30, bm_30, mode="ens2",      purge=48, h=36, ev_thr=1.00, use_bep=False, do_cpcv=True)

# Cek Portfolio Gabungan PRO_A (M15) + PRO_C (M30) pada OOS identik!
for lbl, o_m30 in [("M15_ENS3 + M30_Mid24", o_proC1), ("M15_ENS3 + M30_Full4Yr", o_proC2)]:
    comb = sorted(list(zip(o_proA["exits"], o_proA["pnls"])) + list(zip(o_m30["exits"], o_m30["pnls"])), key=lambda x: x[0])
    if comb:
        pa = np.array([x[1] for x in comb]); eq = np.cumsum(pa); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
        ws = float(pa[pa>0].sum()); ls = float(-pa[pa<=0].sum())
        print(f"  [PORTFOLIO {lbl:22s}] OOS={len(pa)}tr WR={(pa>0).mean()*100:.1f}% Net=${pa.sum():+.2f} PF={ws/ls if ls>1e-9 else 99:.2f} DD=${np.max(np.maximum(0.0, pk-eq)):.1f}")

print(f"\nCompleted in {time.time()-t0:.1f}s.")

