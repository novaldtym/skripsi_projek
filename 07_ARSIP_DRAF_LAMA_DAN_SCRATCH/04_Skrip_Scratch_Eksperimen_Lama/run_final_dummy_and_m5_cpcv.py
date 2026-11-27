"""
FINAL VERIFICATION (PART B): 15-PATH CPCV & 10-DUMMY STRESS TEST FOR M5_CUSUM_DL+LGBM+XGB_META & M15_ATR_1.8_1.1_POV
Fixes `dxy_time` index naming bug cleanly and evaluates locked models across all 10 Causal Dummy Scenarios.
"""
import os, sys, time, itertools, warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

BASE = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE)
sys.path.insert(0, os.path.join(BASE, "scratch"))

import numpy as np
import pandas as pd
import torch
torch.set_num_threads(min(6, os.cpu_count() or 4))
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
from xgboost import XGBClassifier
import real_macro_pipeline as rmp
import pov_and_dl_module as pdl

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
FRICTION = 0.35
SEEDS3 = (11, 42, 77)
t0 = time.time()

ok = mt5.initialize(path=MT5_PATH)
assert ok, f"MT5 init failed: {mt5.last_error()}"
sym = "XAUUSD" if mt5.symbol_info("XAUUSD") else "XAUUSDm"
mt5.symbol_select(sym, True)
mt5.symbol_select("DXY", True)
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
df_m15_80k = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 80000))
df_m5_80k  = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M5,  0, 80000))
df_h1      = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1,  0, 45000))
df_h4      = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4,  0, 13000))
df_dxy_m15 = to_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 80000))
df_dxy_m5  = to_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M5,  0, 80000))
mt5.shutdown()

oos_start_ts = df_m15_80k.index[-5000]
last_complete_m15 = df_m15_80k.index[-2]
df_m15_80k = df_m15_80k[df_m15_80k.index <= last_complete_m15].copy()
df_m5_80k  = df_m5_80k[df_m5_80k.index <= last_complete_m15 + pd.Timedelta(minutes=10)].copy()

JUNK_7 = {"Session_Asia", "ATR_14", "Macro_Post_Event_Decay", "Struct_Trend_Score",
          "H1_EMA50_Slope", "BB_Bandwidth", "Overextension_EMA9"}
FEATS_61 = [c for c in rmp.FEATS_SKRIPSI_65 if c not in JUNK_7] + ["VarRatio_4_16", "GK_Vol_Ratio", "MTF_Trend_Align", "VWAP_Session_Z"]
FEATS_61 = [c for c in FEATS_61 if c != "BB_Pos"] + ["Kaufman_ER_12"]
PRO_8 = list(rmp.PRO_INSTITUTIONAL_8)

def build_pov_features(df_base, df_h1_in, df_h4_in, df_dxy_in, extra_m15_df=None):
    dxy_aligned = pd.merge_asof(
        pd.DataFrame({"time": df_base.index}).sort_values("time"),
        df_dxy_in.rename_axis("dxy_time").reset_index().sort_values("dxy_time"),
        left_on="time", right_on="dxy_time", direction="backward"
    ).set_index("time")[["open", "high", "low", "close", "tick_volume"]]
    base = rmp.extract_real_macro_features(df_base, df_h1=df_h1_in, df_h4=df_h4_in, df_dxy=dxy_aligned).copy()
    if "Macro_Volatility_Regime" in base.columns:
        base["Macro_Volatility_Regime"] = base["Macro_Volatility_Regime"].ffill().fillna(1.0)
    c = base["close"].astype(float); o = base["open"].astype(float)
    h = base["high"].astype(float);  l = base["low"].astype(float)
    v = np.maximum(base["tick_volume"].astype(float), 1.0)
    idx = base.index
    atr_pct = np.maximum(base["ATR_Pct"].astype(float), 1e-6)
    atr_val = np.maximum(atr_pct * c, 1e-6)
    r1 = np.log(np.maximum(c / c.shift(1).fillna(c), 1e-6))
    r4 = np.log(np.maximum(c / c.shift(4).fillna(c), 1e-6))
    base["VarRatio_4_16"] = np.clip(
        r4.rolling(64, min_periods=16).var().fillna(4e-8) /
        (4.0 * np.maximum(r1.rolling(64, min_periods=16).var().fillna(1e-8), 1e-11)), 0.1, 4.0
    )
    log_hl = np.log(np.maximum(h / np.maximum(l, 1e-6), 1.0 + 1e-9))
    log_co = np.log(np.maximum(c / np.maximum(o, 1e-6), 1e-6))
    gk_bar = np.maximum(0.5 * (log_hl ** 2) - (2.0 * np.log(2.0) - 1.0) * (log_co ** 2), 1e-12)
    base["GK_Vol_Ratio"] = np.clip(
        np.sqrt(gk_bar.rolling(16, min_periods=4).mean().fillna(gk_bar)) /
        (np.sqrt(gk_bar.rolling(96, min_periods=16).mean().fillna(gk_bar)) + 1e-9), 0.1, 6.0
    )
    base["MTF_Trend_Align"] = np.clip(base["H1_Trend_Strength"] * base["Trend_H4_Bull"], -6.0, 6.0)
    tp_p = (h + l + c) / 3.0
    vwap = pd.Series(tp_p * v, index=idx).groupby(idx.date).cumsum() / np.maximum(pd.Series(v, index=idx).groupby(idx.date).cumsum(), 1e-6)
    base["VWAP_Session_Z"] = np.clip((c - vwap) / atr_val, -8.0, 8.0)
    abs_chg1 = c.diff().abs().fillna(0.0)
    base["Kaufman_ER_12"] = np.clip((c - c.shift(12).fillna(c)).abs() / (abs_chg1.rolling(12, min_periods=2).sum() + 1e-9), 0.0, 1.0)
    rng = np.maximum(h - l, 1e-6)
    base["ATR_14_Abs"] = base["ATR_14"].astype(float)
    prev5_lo = l.shift(1).rolling(6, min_periods=2).min(); prev5_hi = h.shift(1).rolling(6, min_periods=2).max()
    prev20_lo = l.shift(1).rolling(20, min_periods=5).min(); prev20_hi = h.shift(1).rolling(20, min_periods=5).max()
    base["Bull_Sweep_Rec6"] = np.clip((prev5_lo - l) / atr_val, -2.0, 4.0) * (c > prev5_lo).astype(float)
    base["Bear_Sweep_Rec6"] = np.clip((h - prev5_hi) / atr_val, -2.0, 4.0) * (c < prev5_hi).astype(float)
    base["Bull_Sweep_Rec20"] = np.clip((prev20_lo - l) / atr_val, -2.0, 4.0) * (c > prev20_lo).astype(float)
    base["Bear_Sweep_Rec20"] = np.clip((h - prev20_hi) / atr_val, -2.0, 4.0) * (c < prev20_hi).astype(float)
    base["Body_ATR_Signed"] = np.clip((c - o) / atr_val, -4.0, 4.0)
    base["LoWick_ATR"] = np.clip((np.minimum(o, c) - l) / atr_val, 0.0, 4.0)
    base["UpWick_ATR"] = np.clip((h - np.maximum(o, c)) / atr_val, 0.0, 4.0)
    base["Range_ATR"] = np.clip(rng / atr_val, 0.0, 5.0)
    base["Bull_Displacement"] = ((c - o) > 1.2 * (c.shift(1) - o.shift(1)).abs()).astype(float) * (c > o).astype(float)
    base["Bear_Displacement"] = ((o - c) > 1.2 * (c.shift(1) - o.shift(1)).abs()).astype(float) * (c < o).astype(float)
    dir_s = np.sign(c - o)
    base["Consec_Bars_3"] = dir_s + dir_s.shift(1).fillna(0.0) + dir_s.shift(2).fillna(0.0)
    base["Dist_EMA21_ATR"] = np.clip((c - c.ewm(span=21, adjust=False).mean()) / atr_val, -6.0, 6.0)
    base["Dist_EMA50_ATR"] = np.clip((c - c.ewm(span=50, adjust=False).mean()) / atr_val, -6.0, 6.0)
    base["Spread_ATR_Ratio"] = np.clip(FRICTION / np.maximum(base["ATR_14_Abs"], 0.05), 0.01, 1.0)
    micro_cols = ["Bull_Sweep_Rec6", "Bear_Sweep_Rec6", "Bull_Sweep_Rec20", "Bear_Sweep_Rec20",
                  "Body_ATR_Signed", "LoWick_ATR", "UpWick_ATR", "Range_ATR",
                  "Bull_Displacement", "Bear_Displacement", "Consec_Bars_3",
                  "Dist_EMA21_ATR", "Dist_EMA50_ATR", "Spread_ATR_Ratio"]
    base = pdl.add_human_trader_pov_features(base, sl_ref=6.50, tp_ref=8.50)
    m15_ctx_cols = []
    if extra_m15_df is not None:
        want_m15 = ["ATR_Pct", "RSI_14", "ADX_14", "EMA_21_Dist_ATR", "Fibo_Pos_100",
                    "Dist_Support", "Dist_Resistance", "Sweep_Rej_Bull_Score", "Sweep_Rej_Bear_Score",
                    "VWAP_Session_Z", "Buy_SL_Depth_Floor", "Sell_SL_Depth_Ceil", "Channel_MidAir_Trap"]
        want_m15 = [col for col in want_m15 if col in extra_m15_df.columns]
        m15_src = extra_m15_df[want_m15].copy(); m15_src.columns = ["M15_" + col for col in m15_src.columns]
        m15_src["avail_time"] = m15_src.index + pd.Timedelta(minutes=15)
        aligned_m15 = pd.merge_asof(
            pd.DataFrame({"m5_time": base.index}).sort_values("m5_time"),
            m15_src.sort_values("avail_time"),
            left_on="m5_time", right_on="avail_time", direction="backward"
        ).set_index("m5_time").drop(columns=["avail_time"])
        for col in aligned_m15.columns:
            base[col] = aligned_m15[col].fillna(0.0).values
        m15_ctx_cols = list(aligned_m15.columns)
    feat_pov = list(dict.fromkeys(list(FEATS_61) + PRO_8 + micro_cols + list(pdl.POV_EXTRA_COLS) + m15_ctx_cols))
    for col in feat_pov:
        base[col] = base[col].replace([np.inf, -np.inf], np.nan).fillna(0.0)
    return base, feat_pov

def build_labels(df, h, tp_val=8.50, sl_val=6.50, atr_tp_mult=None, atr_sl_mult=None, floor_tp=6.0, floor_sl=5.0):
    n = len(df); hi = df["high"].values.astype(float); lo = df["low"].values.astype(float); cl = df["close"].values.astype(float)
    atr = df["ATR_14_Abs"].values.astype(float)
    y = np.zeros(n, dtype=np.int32)
    tp_arr = np.clip(atr * atr_tp_mult, floor_tp, 22.0) if atr_tp_mult else np.full(n, tp_val, dtype=float)
    sl_arr = np.clip(atr * atr_sl_mult, floor_sl, 16.0) if atr_sl_mult else np.full(n, sl_val, dtype=float)
    bw = np.zeros(n, dtype=bool); sw = np.zeros(n, dtype=bool)
    for i in range(n - 2):
        entry = cl[i]; td = tp_arr[i]; sd = sl_arr[i]; end = min(n - 1, i + h)
        b_ok = False
        for j in range(i + 1, end + 1):
            if lo[j] <= entry - sd: break
            if hi[j] >= entry + td: b_ok = True; break
        s_ok = False
        for j in range(i + 1, end + 1):
            if hi[j] >= entry + sd: break
            if lo[j] <= entry - td: s_ok = True; break
        bw[i] = b_ok; sw[i] = s_ok
        if b_ok and not s_ok: y[i] = 1
        elif s_ok and not b_ok: y[i] = 2
    return y, tp_arr, sl_arr, bw, sw

def eval_signals(df, sig_arr, h, tp_arr, sl_arr, friction=FRICTION):
    cl = df["close"].values.astype(float); hi = df["high"].values.astype(float); lo = df["low"].values.astype(float)
    n = len(df); pnls = []; i = 0
    while i < n - 2:
        s = sig_arr[i]
        if s == 0: i += 1; continue
        entry = cl[i]; td = tp_arr[i]; sd = sl_arr[i]; end = min(n - 1, i + h); ex = end
        raw_pnl = (cl[end] - entry) if s == 1 else (entry - cl[end])
        for j in range(i + 1, end + 1):
            if s == 1:
                if lo[j] <= entry - sd: raw_pnl = -sd; ex = j; break
                if hi[j] >= entry + td: raw_pnl =  td; ex = j; break
            else:
                if hi[j] >= entry + sd: raw_pnl = -sd; ex = j; break
                if lo[j] <= entry - td: raw_pnl =  td; ex = j; break
        pnls.append(raw_pnl - friction); i = ex + 1
    if not pnls:
        return dict(trades=0, wins=0, wr=0.0, pnl=0.0, pf=0.0, dd=0.0)
    a = np.array(pnls); eq = np.cumsum(a); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    gp = float(a[a > 0].sum()); gl = float(-a[a < 0].sum())
    return dict(trades=len(a), wins=int((a > 0).sum()), wr=100.0 * float((a > 0).mean()),
                pnl=float(a.sum()), pf=gp / gl if gl > 1e-9 else 99.0, dd=float(np.max(np.maximum(0.0, pk - eq))))

def cusum_events(df, k_atr=1.2):
    cl = df["close"].values.astype(float); atr = df["ATR_14_Abs"].values.astype(float)
    n = len(cl); ev = np.zeros(n, dtype=bool); sp = 0.0; sn = 0.0
    for i in range(1, n):
        th = max(atr[i] * k_atr, 1.5); d = cl[i] - cl[i - 1]
        sp = max(0.0, sp + d); sn = min(0.0, sn + d)
        if sp > th: sp = 0.0; ev[i] = True
        elif sn < -th: sn = 0.0; ev[i] = True
    return ev

m15_start_dxy = max(df_m15_80k.index[0], df_dxy_m15.index[0])
df_m15_feat, M15_POV_FEATS = build_pov_features(df_m15_80k[df_m15_80k.index >= m15_start_dxy], df_h1, df_h4, df_dxy_m15)
m5_start_dxy = max(df_m5_80k.index[0], df_dxy_m5.index[0], pd.Timestamp("2025-10-21"))
df_m5_feat, M5_POV_FEATS = build_pov_features(df_m5_80k[df_m5_80k.index >= m5_start_dxy], df_h1, df_h4, df_dxy_m5, extra_m15_df=df_m15_feat)
seq_m5_full = pdl.build_causal_sequence_tensor(df_m5_feat, seq_len=24)

m15_oo_idx = df_m15_feat.index.get_indexer([oos_start_ts], method="bfill")[0]
df_m15_75_tr = df_m15_feat.iloc[: m15_oo_idx - 96].copy()
m5_oo_idx = df_m5_feat.index.get_indexer([oos_start_ts], method="bfill")[0]
df_m5_tr_all = df_m5_feat.iloc[: m5_oo_idx - 288].copy()

P_LGBM_MED = dict(objective="multiclass", num_class=3, n_estimators=420, learning_rate=0.025,
                  max_depth=5, num_leaves=22, min_child_samples=65, subsample=0.80, subsample_freq=1,
                  colsample_bytree=0.60, reg_alpha=1.2, reg_lambda=6.0, min_split_gain=0.01, n_jobs=-1, verbose=-1)
P_XGB = dict(objective="multi:softprob", num_class=3, n_estimators=380, learning_rate=0.025,
             max_depth=5, min_child_weight=50, subsample=0.80, colsample_bytree=0.60,
             reg_alpha=1.5, reg_lambda=8.0, tree_method="hist", n_jobs=-1, verbosity=0)

# ---------------------------------------------------------------------------
# A. 15-PATH CPCV (6 GROUPS, k=2 TEST) FOR M5_CUSUM1.2 DL+LGBM+XGB META
# ---------------------------------------------------------------------------
print("=" * 100)
print("A. 15-PATH CPCV (PBO) FOR M5_CUSUM1.2 ($8.50/$6.50, H=96) — DL+LGBM+XGB TWO-STAGE META")
print("=" * 100)
ev_m5_tr = cusum_events(df_m5_tr_all, 1.2)
ym5_tr, tp_m5_tr, sl_m5_tr, bw_m5_tr, sw_m5_tr = build_labels(df_m5_tr_all, 96, 8.5, 6.5)
X5_ev_tr = df_m5_tr_all[M5_POV_FEATS].values.astype(float)[ev_m5_tr]
y5_ev_tr = ym5_tr[ev_m5_tr]
bw5_ev_tr = bw_m5_tr[ev_m5_tr]; sw5_ev_tr = sw_m5_tr[ev_m5_tr]
seq5_ev_tr = seq_m5_full[: m5_oo_idx - 288][ev_m5_tr]

# Generate full Stage-1 5-fold Purged OOF probs once cleanly (DL + LGBM + XGB)
n_e = len(X5_ev_tr); fs_e = n_e // 5
oof_dl = np.zeros((n_e, 3)); oof_lg = np.zeros((n_e, 3)); oof_xg = np.zeros((n_e, 3))
for kk in range(5):
    ss = kk * fs_e; ee = (kk + 1) * fs_e if kk < 4 else n_e
    ti = [j for j in range(n_e) if j < max(0, ss - 60) or j >= min(n_e, ee + 60)]
    ec = int(len(ti) * 0.88)
    oof_lg[ss:ee] = sum(LGBMClassifier(**P_LGBM_MED, random_state=sd).fit(X5_ev_tr[ti], y5_ev_tr[ti]).predict_proba(X5_ev_tr[ss:ee]) for sd in SEEDS3) / 3.0
    oof_xg[ss:ee] = sum(XGBClassifier(**P_XGB, random_state=sd).fit(X5_ev_tr[ti], y5_ev_tr[ti]).predict_proba(X5_ev_tr[ss:ee]) for sd in SEEDS3) / 3.0
    _, p_dl_k, _ = pdl.train_eval_dl_fold(
        seq5_ev_tr[ti[:max(100, ec-60)]], X5_ev_tr[ti[:max(100, ec-60)]], y5_ev_tr[ti[:max(100, ec-60)]], np.ones(max(100, ec-60), dtype=np.float32),
        seq5_ev_tr[ti[ec:]], X5_ev_tr[ti[ec:]], y5_ev_tr[ti[ec:]],
        seq_oo=seq5_ev_tr[ss:ee], tab_oo=X5_ev_tr[ss:ee], epochs=10, seed=50 + kk,
    )
    oof_dl[ss:ee] = p_dl_k

oof_ens = 0.35 * oof_dl + 0.35 * oof_lg + 0.30 * oof_xg
pdir_5 = np.where(oof_ens[:, 1] - oof_ens[:, 2] >= 0.06, 1, np.where(oof_ens[:, 2] - oof_ens[:, 1] >= 0.06, -1, 0))
ym5_meta = np.where(pdir_5 == 1, bw5_ev_tr.astype(int), np.where(pdir_5 == -1, sw5_ev_tr.astype(int), 0))
Xm5_all = np.column_stack([X5_ev_tr, oof_dl, oof_lg, oof_xg, (pdir_5 == 1).astype(float)])

# 15-path CPCV (6 groups of M5 bar blocks, training Stage-2 meta ONLY on non-held-out active bars with purge=60 event bars)
ev_pos_tr = np.where(ev_m5_tr)[0]
g_sz5 = len(df_m5_tr_all) // 6
groups5 = [(g * g_sz5, (g + 1) * g_sz5 if g < 5 else len(df_m5_tr_all)) for g in range(6)]

for meta_th in [0.54, 0.57]:
    pos_p = 0; p_pnls = []; p_wrs = []
    for c1, c2 in itertools.combinations(range(6), 2):
        bar_te = np.zeros(len(df_m5_tr_all), dtype=bool)
        ev_tr_ok = np.ones(n_e, dtype=bool)
        ev_te_ok = np.zeros(n_e, dtype=bool)
        for g in (c1, c2):
            gs, ge = groups5[g]
            bar_te[gs:ge] = True
            for j_idx, bp in enumerate(ev_pos_tr):
                if gs <= bp < ge: ev_te_ok[j_idx] = True
                if gs - 288 <= bp < ge + 288: ev_tr_ok[j_idx] = False
        ti_act = np.where(ev_tr_ok & (pdir_5 != 0))[0]
        ml2 = LGBMClassifier(objective="binary", n_estimators=360, learning_rate=0.02, max_depth=5, num_leaves=18,
                             min_child_samples=55, subsample=0.8, colsample_bytree=0.6, reg_alpha=1.5, reg_lambda=6.0,
                             n_jobs=-1, verbose=-1, random_state=42).fit(Xm5_all[ti_act], ym5_meta[ti_act])
        mx2 = XGBClassifier(objective="binary:logistic", n_estimators=320, learning_rate=0.025, max_depth=4,
                            min_child_weight=50, subsample=0.8, colsample_bytree=0.6, reg_alpha=1.5, reg_lambda=8.0,
                            tree_method="hist", n_jobs=-1, verbosity=0, random_state=42).fit(Xm5_all[ti_act], ym5_meta[ti_act])
        pm = 0.55 * ml2.predict_proba(Xm5_all[ev_te_ok])[:, 1] + 0.45 * mx2.predict_proba(Xm5_all[ev_te_ok])[:, 1]
        sig_full = np.zeros(len(df_m5_tr_all), dtype=int)
        sig_full[ev_pos_tr[ev_te_ok]] = np.where((pdir_5[ev_te_ok] != 0) & (pm >= meta_th), pdir_5[ev_te_ok], 0)
        r = eval_signals(df_m5_tr_all.iloc[bar_te], sig_full[bar_te], 96, tp_m5_tr[bar_te], sl_m5_tr[bar_te])
        if r["pnl"] > 0: pos_p += 1
        p_pnls.append(r["pnl"]); p_wrs.append(r["wr"])
    print(f"  CPCV M5_CUSUM1.2 DL+LGBM+XGB Meta>={meta_th:.2f} => {pos_p}/15+ (PBO={(15-pos_p)/15*100:4.1f}%) | "
          f"MeanPnL=${np.mean(p_pnls):+6.1f} Min=${min(p_pnls):+6.1f} Max=${max(p_pnls):+6.1f} AvgWR={np.mean(p_wrs):4.1f}%")

# Top-18 Feature Gain of Stage-2 Meta Classifier
ti_all_act = np.where(pdir_5 != 0)[0]
meta_names = M5_POV_FEATS + ["DL_H", "DL_B", "DL_S", "LG_H", "LG_B", "LG_S", "XG_H", "XG_B", "XG_S", "IsBuyDir"]
m2_lg_full = LGBMClassifier(objective="binary", n_estimators=360, learning_rate=0.02, max_depth=5, num_leaves=18,
                            min_child_samples=55, subsample=0.8, colsample_bytree=0.6, reg_alpha=1.5, reg_lambda=6.0,
                            n_jobs=-1, verbose=-1, random_state=42).fit(Xm5_all[ti_all_act], ym5_meta[ti_all_act])
gm = m2_lg_full.booster_.feature_importance(importance_type="gain")
tidx = np.argsort(gm)[::-1][:20]
print("\n  TOP 20 GAIN FEATURES IN M5_CUSUM STAGE-2 META-CLASSIFIER:")
for rk, ix in enumerate(tidx, 1):
    print(f"    #{rk:2d} {meta_names[ix]:28s}: {100.0*gm[ix]/max(gm.sum(),1e-9):5.2f}%")

# ---------------------------------------------------------------------------
# B. 10 CAUSAL DUMMY REGIMES (D01..D09 + D10 BROWNIAN WALK)
# ---------------------------------------------------------------------------
print("\n" + "=" * 100)
print("B. 10 CAUSAL DUMMY REGIMES (D01..D09 + D10 RANDOM BROWNIAN WALK)")
print("=" * 100)
def make_dummy_bars(df_src, df_dxy_src, sc_id, seed, n_bars, freq_str, block=48):
    rng = np.random.default_rng(seed)
    o = df_src["open"].values; h = df_src["high"].values; l = df_src["low"].values; c = df_src["close"].values
    v = df_src["tick_volume"].values
    dc_s = df_dxy_src["close"].reindex(df_src.index, method="ffill").bfill().values
    n = len(c)
    if sc_id == "D10_Worst_Brownian999":
        rets = rng.normal(0.0, np.std(np.diff(c)), size=n_bars)
        dre  = rng.normal(0.0, np.std(np.diff(dc_s)), size=n_bars)
        hl_s = np.abs(rng.normal(0.0, np.median(h - l), size=n_bars))
        oo = np.zeros(n_bars); hh = np.zeros(n_bars); ll = np.zeros(n_bars); cc = np.zeros(n_bars); dd = np.zeros(n_bars)
        oo[0] = float(c[-5000]); cc[0] = oo[0] + rets[0]; hh[0] = max(oo[0], cc[0]) + hl_s[0]*0.3; ll[0] = min(oo[0], cc[0]) - hl_s[0]*0.3
        dd[0] = float(dc_s[-5000]); vv = np.full(n_bars, int(np.median(v)))
        for i in range(1, n_bars):
            oo[i] = cc[i - 1]; cc[i] = oo[i] + rets[i]
            hh[i] = max(oo[i], cc[i]) + hl_s[i] * 0.35; ll[i] = min(oo[i], cc[i]) - hl_s[i] * 0.35
            dd[i] = max(70.0, dd[i - 1] + dre[i])
        fric = 0.35
    else:
        cand = np.arange(1, n - block - 1, max(4, block // 4))
        scores = np.array([c[st + block - 1] - c[st] for st in cand])
        ers = np.abs(scores) / np.maximum([np.sum(np.abs(np.diff(c[st : st + block]))) for st in cand], 1e-6)
        if sc_id == "D01_Best_StrongBull": pool = cand[scores > np.percentile(scores, 68)]
        elif sc_id == "D02_Best_StrongBear": pool = cand[scores < np.percentile(scores, 32)]
        elif sc_id == "D08_Hard_WhipsawTrap": pool = cand[ers < np.percentile(ers, 30)]
        else: pool = np.arange(1, n - block - 1)
        cfg = {
            "D01_Best_StrongBull":        (1.00, 1.00, +0.05, 0.35, block),
            "D02_Best_StrongBear":        (1.00, 1.00, -0.05, 0.35, block),
            "D03_Good_CalmSmoothTrend":   (0.80, 0.65, +0.06, 0.35, int(block * 1.3)),
            "D04_Good_VolatileBreakout":  (1.25, 1.10,  0.00, 0.35, block),
            "D05_Neutral_Bootstrap_s105": (1.00, 1.00,  0.00, 0.35, block),
            "D06_Neutral_Bootstrap_s206": (1.00, 1.00,  0.00, 0.35, block),
            "D07_Hard_LowLiqAsiaChop":    (0.55, 0.70,  0.00, 0.40, max(16, block // 2)),
            "D08_Hard_WhipsawTrap":       (1.15, 1.65,  0.00, 0.45, max(16, block // 2)),
            "D09_Stress_SpreadWickShock": (1.10, 2.10,  0.00, 0.85, block),
        }[sc_id]
        vol_m, wick_m, drift, fric, blk = cfg
        starts = rng.choice(pool, size=n_bars // blk + 3, replace=True)
        cur_p = float(c[starts[0] - 1]); cur_d = float(dc_s[starts[0] - 1])
        o_l, h_l, l_l, c_l, v_l, d_l = [], [], [], [], [], []
        for st in starts:
            for j in range(st, min(st + blk, n - 1)):
                do = (o[j] - c[j - 1]) * vol_m; dc = (c[j] - o[j]) * vol_m + drift
                dh = (h[j] - max(o[j], c[j])) * wick_m; dl = (min(o[j], c[j]) - l[j]) * wick_m
                no = cur_p + do; nc = max(1000.0, no + dc)
                nh = max(no, nc) + max(0.0, dh); nl = min(no, nc) - max(0.0, dl)
                o_l.append(no); h_l.append(nh); l_l.append(nl); c_l.append(nc); v_l.append(int(v[j]))
                cur_p = nc; cur_d = max(70.0, cur_d + (dc_s[j] - dc_s[j - 1]))
                d_l.append(cur_d)
        oo, hh, ll, cc, vv, dd = np.array(o_l[:n_bars]), np.array(h_l[:n_bars]), np.array(l_l[:n_bars]), np.array(c_l[:n_bars]), np.array(v_l[:n_bars]), np.array(d_l[:n_bars])
    idx = pd.date_range("2026-08-01 00:00:00", periods=n_bars, freq=freq_str)
    sdb = pd.DataFrame({"open": oo, "high": hh, "low": ll, "close": cc, "tick_volume": vv, "spread": 20, "real_volume": 0}, index=idx)
    sh1 = sdb.resample("1h").agg({"open": "first", "high": "max", "low": "min", "close": "last", "tick_volume": "sum"}).dropna()
    sh4 = sdb.resample("4h").agg({"open": "first", "high": "max", "low": "min", "close": "last", "tick_volume": "sum"}).dropna()
    sdx = pd.DataFrame({"open": dd, "high": dd, "low": dd, "close": dd, "tick_volume": 100}, index=idx)
    return sdb, sh1, sh4, sdx, fric

SCENARIOS = [
    ("D01_Best_StrongBull", 101), ("D02_Best_StrongBear", 102), ("D03_Good_CalmSmoothTrend", 103),
    ("D04_Good_VolatileBreakout", 104), ("D05_Neutral_Bootstrap_s105", 105), ("D06_Neutral_Bootstrap_s206", 206),
    ("D07_Hard_LowLiqAsiaChop", 107), ("D08_Hard_WhipsawTrap", 108), ("D09_Stress_SpreadWickShock", 109),
    ("D10_Worst_Brownian999", 999),
]

# Locked models for M15 ATR_1.8_1.1
X75_tr = df_m15_75_tr[M15_POV_FEATS].values.astype(float)
y_a18, _, _, _, _ = build_labels(df_m15_75_tr, 48, atr_tp_mult=1.80, atr_sl_mult=1.10, floor_tp=6.0, floor_sl=5.0)
m18_lg = [LGBMClassifier(**P_LGBM_MED, random_state=sd).fit(X75_tr, y_a18) for sd in SEEDS3]
m18_xg = [XGBClassifier(**P_XGB, random_state=sd).fit(X75_tr, y_a18) for sd in SEEDS3]

df_m15_raw_tr = df_m15_80k.loc[:df_m15_75_tr.index[-1]]
df_dxy_raw_tr = df_dxy_m15.loc[:df_m15_75_tr.index[-1]]
m15_dummies = []
for sc_id, sd in SCENARIOS:
    sdb, sh1, sh4, sdx, fric = make_dummy_bars(df_m15_raw_tr, df_dxy_raw_tr, sc_id, sd, 5000, "15min", block=48)
    fdf, _ = build_pov_features(sdb, sh1, sh4, sdx)
    m15_dummies.append((sc_id, fdf.iloc[-4000:], fric))

for tag, th in [("M15_ATR_1.8_1.1_POV Raw>=0.51", 0.51), ("M15_ATR_1.8_1.1_POV Raw>=0.48", 0.48)]:
    pos_r = 0; pnls_r = []; wrs_r = []; d10_r = None
    print(f"\n  [{tag}]")
    for sc_id, fdf, fric in m15_dummies:
        Xd = fdf[M15_POV_FEATS].values.astype(float)
        pb = 0.55 * (sum(m.predict_proba(Xd) for m in m18_lg) / 3.0) + 0.45 * (sum(m.predict_proba(Xd) for m in m18_xg) / 3.0)
        sig = np.where((pb[:, 1] >= th) & (pb[:, 1] > pb[:, 2]), 1, np.where((pb[:, 2] >= th) & (pb[:, 2] > pb[:, 1]), -1, 0))
        _, tpd, sld, _, _ = build_labels(fdf, 48, atr_tp_mult=1.80, atr_sl_mult=1.10, floor_tp=6.0, floor_sl=5.0)
        r = eval_signals(fdf, sig, 48, tpd, sld, friction=fric)
        if sc_id == "D10_Worst_Brownian999": d10_r = r
        else:
            if r["pnl"] > 0: pos_r += 1
            pnls_r.append(r["pnl"]); wrs_r.append(r["wr"])
        print(f"    {sc_id:28s}: {r['trades']:3d}tr WR={r['wr']:5.1f}% Net=${r['pnl']:+7.2f} PF={r['pf']:4.2f} DD=${r['dd']:5.1f}")
    print(f"    => D01..D09: {pos_r}/9+ | AvgWR={np.mean(wrs_r):5.1f}% | MeanNet=${np.mean(pnls_r):+6.2f} | Worst=${min(pnls_r):+6.2f} | D10_Brownian={d10_r['trades']}tr ${d10_r['pnl']:+.2f}")

# Locked Stage-1 & Stage-2 models for M5_CUSUM1.2 DL+LGBM+XGB Meta!
m5_s1_lg = [LGBMClassifier(**P_LGBM_MED, random_state=sd).fit(X5_ev_tr, y5_ev_tr) for sd in SEEDS3]
m5_s1_xg = [XGBClassifier(**P_XGB, random_state=sd).fit(X5_ev_tr, y5_ev_tr) for sd in SEEDS3]
# Pre-build all 10 M5 dummies so we predict all 10 through DL folds efficiently!
df_m5_raw_tr = df_m5_80k.loc[:df_m5_tr_all.index[-1]]
df_m5_raw_tr = df_m5_raw_tr[df_m5_raw_tr.index >= "2025-10-21"]
df_dxy5_raw_tr = df_dxy_m5.loc[:df_m5_tr_all.index[-1]]

m5_dummies = []
for sc_id, sd in SCENARIOS:
    sdb, sh1, sh4, sdx, fric = make_dummy_bars(df_m5_raw_tr, df_dxy5_raw_tr, sc_id, sd, 15000, "5min", block=144)
    sm15 = sdb.resample("15min").agg({"open": "first", "high": "max", "low": "min", "close": "last", "tick_volume": "sum"}).dropna()
    f_m15, _ = build_pov_features(sm15, sh1, sh4, sdx)
    f_m5, _  = build_pov_features(sdb, sh1, sh4, sdx, extra_m15_df=f_m15)
    seq_d_full = pdl.build_causal_sequence_tensor(f_m5, seq_len=24)[-12000:]
    f_m5 = f_m5.iloc[-12000:]
    ev_d = cusum_events(f_m5, 1.2)
    m5_dummies.append((sc_id, f_m5, ev_d, f_m5[M5_POV_FEATS].values.astype(float)[ev_d], seq_d_full[ev_d], fric))

# Single bagged DL prediction pass over all dummy CUSUM arrays stacked cleanly!
d_lens = [len(item[3]) for item in m5_dummies]
d_X_cat = np.concatenate([item[3] for item in m5_dummies], axis=0)
d_S_cat = np.concatenate([item[4] for item in m5_dummies], axis=0)
dl_cat_sum = np.zeros((len(d_X_cat), 3))
for kk in range(5):
    ss = kk * fs_e; ee = (kk + 1) * fs_e if kk < 4 else n_e
    ti = [j for j in range(n_e) if j < max(0, ss - 60) or j >= min(n_e, ee + 60)]
    ec = int(len(ti) * 0.88)
    _, p_dk, _ = pdl.train_eval_dl_fold(
        seq5_ev_tr[ti[:max(100, ec-60)]], X5_ev_tr[ti[:max(100, ec-60)]], y5_ev_tr[ti[:max(100, ec-60)]], np.ones(max(100, ec-60), dtype=np.float32),
        seq5_ev_tr[ti[ec:]], X5_ev_tr[ti[ec:]], y5_ev_tr[ti[ec:]],
        seq_oo=d_S_cat, tab_oo=d_X_cat, epochs=10, seed=50 + kk,
    )
    dl_cat_sum += p_dk / 5.0

m5_s2_lg = [LGBMClassifier(objective="binary", n_estimators=360, learning_rate=0.02, max_depth=5, num_leaves=18,
                           min_child_samples=55, subsample=0.8, colsample_bytree=0.6, reg_alpha=1.5, reg_lambda=6.0,
                           n_jobs=-1, verbose=-1, random_state=sd).fit(Xm5_all[ti_all_act], ym5_meta[ti_all_act]) for sd in SEEDS3]
m5_s2_xg = [XGBClassifier(objective="binary:logistic", n_estimators=320, learning_rate=0.025, max_depth=4,
                          min_child_weight=50, subsample=0.8, colsample_bytree=0.6, reg_alpha=1.5, reg_lambda=8.0,
                          tree_method="hist", n_jobs=-1, verbosity=0, random_state=sd).fit(Xm5_all[ti_all_act], ym5_meta[ti_all_act]) for sd in SEEDS3]

for mth in [0.54, 0.57]:
    print(f"\n  [M5_CUSUM1.2 DL+LGBM+XGB Meta d>=0.06 meta>={mth:.2f}]")
    pos_5 = 0; pnls_5 = []; wrs_5 = []; d10_5 = None; offset = 0
    for idx_sc, (sc_id, f_m5, ev_d, Xd_ev, _, fric) in enumerate(m5_dummies):
        ln = d_lens[idx_sc]; p_dl_d = dl_cat_sum[offset : offset + ln]; offset += ln
        p_lg_d = sum(m.predict_proba(Xd_ev) for m in m5_s1_lg) / 3.0
        p_xg_d = sum(m.predict_proba(Xd_ev) for m in m5_s1_xg) / 3.0
        p1 = 0.35 * p_dl_d + 0.35 * p_lg_d + 0.30 * p_xg_d
        pdir = np.where(p1[:, 1] - p1[:, 2] >= 0.06, 1, np.where(p1[:, 2] - p1[:, 1] >= 0.06, -1, 0))
        Xm_d = np.column_stack([Xd_ev, p_dl_d, p_lg_d, p_xg_d, (pdir == 1).astype(float)])
        pm = 0.55 * (sum(m.predict_proba(Xm_d)[:, 1] for m in m5_s2_lg) / 3.0) + 0.45 * (sum(m.predict_proba(Xm_d)[:, 1] for m in m5_s2_xg) / 3.0)
        sig = np.zeros(len(f_m5), dtype=int); ev_pos = np.where(ev_d)[0]
        sig[ev_pos] = np.where((pdir != 0) & (pm >= mth), pdir, 0)
        _, tpd, sld, _, _ = build_labels(f_m5, 96, 8.5, 6.5)
        r = eval_signals(f_m5, sig, 96, tpd, sld, friction=fric)
        if sc_id == "D10_Worst_Brownian999": d10_5 = r
        else:
            if r["pnl"] > 0: pos_5 += 1
            pnls_5.append(r["pnl"]); wrs_5.append(r["wr"])
        print(f"    {sc_id:28s}: {r['trades']:3d}tr WR={r['wr']:5.1f}% Net=${r['pnl']:+7.2f} PF={r['pf']:4.2f} DD=${r['dd']:5.1f}")
    print(f"    => D01..D09: {pos_5}/9+ | AvgWR={np.mean(wrs_5):5.1f}% | MeanNet=${np.mean(pnls_5):+6.2f} | Worst=${min(pnls_5):+6.2f} | D10_Brownian={d10_5['trades']}tr ${d10_5['pnl']:+.2f}")

print(f"\nPart B verification completed cleanly in {time.time()-t0:.1f}s.")

