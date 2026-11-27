"""
EXPERIMENT SUITE 2: DEEP LEARNING (1D-CNN + BiGRU + ATTENTION + TABULAR FUSION)
                    vs TREE ENSEMBLES + CAUSAL HUMAN TRADER POV FEATURES
Strictly causal R&D inside scratch/ only. Zero edits to production files.
Exact same Sealed OOS Window (~Aug 27 - Nov 11, 2026), fixed 0.01 lot, max_pos=1, $0.35 friction, ZERO BEP/trailing.
"""
import os, sys, time, warnings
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
from sklearn.ensemble import ExtraTreesClassifier
import real_macro_pipeline as rmp
import pov_and_dl_module as pdl

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
FRICTION = 0.35
N_SPLITS = 5
SEEDS3 = (11, 42, 77)
t0 = time.time()

# ---------------------------------------------------------------------------
# 1. PULL LIVE MT5 DATA (SAME CALENDAR ALIGNMENT)
# ---------------------------------------------------------------------------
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
        df_dxy_in.reset_index().rename(columns={"time": "dxy_time"}).sort_values("dxy_time"),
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
    prev5_lo = l.shift(1).rolling(6, min_periods=2).min()
    prev5_hi = h.shift(1).rolling(6, min_periods=2).max()
    prev20_lo = l.shift(1).rolling(20, min_periods=5).min()
    prev20_hi = h.shift(1).rolling(20, min_periods=5).max()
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

    micro_cols = [
        "Bull_Sweep_Rec6", "Bear_Sweep_Rec6", "Bull_Sweep_Rec20", "Bear_Sweep_Rec20",
        "Body_ATR_Signed", "LoWick_ATR", "UpWick_ATR", "Range_ATR",
        "Bull_Displacement", "Bear_Displacement", "Consec_Bars_3",
        "Dist_EMA21_ATR", "Dist_EMA50_ATR", "Spread_ATR_Ratio",
    ]
    # Add Human Trader POV structural shield features!
    base = pdl.add_human_trader_pov_features(base, sl_ref=6.50, tp_ref=8.50)

    m15_ctx_cols = []
    if extra_m15_df is not None:
        want_m15 = ["ATR_Pct", "RSI_14", "ADX_14", "EMA_21_Dist_ATR", "Fibo_Pos_100",
                    "Dist_Support", "Dist_Resistance", "Sweep_Rej_Bull_Score", "Sweep_Rej_Bear_Score",
                    "VWAP_Session_Z", "Buy_SL_Depth_Floor", "Sell_SL_Depth_Ceil", "Channel_MidAir_Trap"]
        want_m15 = [col for col in want_m15 if col in extra_m15_df.columns]
        m15_src = extra_m15_df[want_m15].copy()
        m15_src.columns = ["M15_" + col for col in m15_src.columns]
        m15_src["avail_time"] = m15_src.index + pd.Timedelta(minutes=15)
        aligned_m15 = pd.merge_asof(
            pd.DataFrame({"m5_time": base.index}).sort_values("m5_time"),
            m15_src.sort_values("avail_time"),
            left_on="m5_time", right_on="avail_time", direction="backward"
        ).set_index("m5_time").drop(columns=["avail_time"])
        for col in aligned_m15.columns:
            base[col] = aligned_m15[col].fillna(0.0).values
        m15_ctx_cols = list(aligned_m15.columns)

    feat_pov = list(FEATS_61) + PRO_8 + micro_cols + list(pdl.POV_EXTRA_COLS) + m15_ctx_cols
    # deduplicate preserving order
    feat_pov = list(dict.fromkeys(feat_pov))
    for col in feat_pov:
        base[col] = base[col].replace([np.inf, -np.inf], np.nan).fillna(0.0)
    return base, feat_pov

print(f"Pull & Feature Engineering starting... OOS={oos_start_ts} -> {df_m15_80k.index[-1]}")
m15_start_dxy = max(df_m15_80k.index[0], df_dxy_m15.index[0])
df_m15_feat, M15_POV_FEATS = build_pov_features(df_m15_80k[df_m15_80k.index >= m15_start_dxy], df_h1, df_h4, df_dxy_m15)
seq_m15_full = pdl.build_causal_sequence_tensor(df_m15_feat, seq_len=24)

m5_start_dxy = max(df_m5_80k.index[0], df_dxy_m5.index[0], pd.Timestamp("2025-10-21"))
df_m5_feat, M5_POV_FEATS = build_pov_features(df_m5_80k[df_m5_80k.index >= m5_start_dxy], df_h1, df_h4, df_dxy_m5, extra_m15_df=df_m15_feat)
seq_m5_full = pdl.build_causal_sequence_tensor(df_m5_feat, seq_len=24)

print(f"Done in {time.time()-t0:.1f}s | M15: {len(df_m15_feat)} ({len(M15_POV_FEATS)}F) seq={seq_m15_full.shape} | M5: {len(df_m5_feat)} ({len(M5_POV_FEATS)}F) seq={seq_m5_full.shape}")

# ---------------------------------------------------------------------------
# 2. SHARED CAUSAL LABELING, BAR-BY-BAR SIMULATOR & CROSS-MODEL RUNNERS
# ---------------------------------------------------------------------------
def build_labels(df, h, tp_val=8.50, sl_val=6.50, atr_tp_mult=None, atr_sl_mult=None, floor_tp=5.0, floor_sl=4.5):
    n = len(df)
    hi = df["high"].values.astype(float)
    lo = df["low"].values.astype(float)
    cl = df["close"].values.astype(float)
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
        pnls.append(raw_pnl - friction)
        i = ex + 1
    if not pnls:
        return dict(trades=0, wins=0, wr=0.0, pnl=0.0, pf=0.0, dd=0.0, avg_w=0.0, avg_l=0.0)
    a = np.array(pnls)
    eq = np.cumsum(a); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    dd = float(np.max(np.maximum(0.0, pk - eq)))
    gp = float(a[a > 0].sum()); gl = float(-a[a < 0].sum())
    return dict(trades=len(a), wins=int((a > 0).sum()), wr=100.0*float((a > 0).mean()),
                pnl=float(a.sum()), pf=gp/gl if gl > 1e-9 else 99.0, dd=dd,
                avg_w=float(a[a>0].mean()) if (a>0).any() else 0.0,
                avg_l=float(a[a<=0].mean()) if (a<=0).any() else 0.0)

def probs_to_sigs(probs, mode, th):
    p0, p1, p2 = probs[:, 0], probs[:, 1], probs[:, 2]
    if mode == "raw":
        return np.where((p1 >= th) & (p1 > p2), 1, np.where((p2 >= th) & (p2 > p1), -1, 0))
    elif mode == "marg":  # th = (margin, amin)
        m_min, a_min = th
        act = p1 + p2; dif = p1 - p2
        return np.where((act >= a_min) & (dif >= m_min), 1, np.where((act >= a_min) & (-dif >= m_min), -1, 0))
    else:  # dirsc
        sb = p1 - 0.5 * p2; ss = p2 - 0.5 * p1
        return np.where((sb >= th) & (sb > ss), 1, np.where((ss >= th) & (ss > sb), -1, 0))

def report_policies(name, df_tr, oof_p, tp_tr, sl_tr, df_oo, oos_p, tp_oo, sl_oo, h, oos_days):
    policies = [
        ("Raw>=0.48", "raw", 0.48), ("Raw>=0.51", "raw", 0.51), ("Raw>=0.53", "raw", 0.53), ("Raw>=0.545", "raw", 0.545),
        ("Marg.22/.68", "marg", (0.22, 0.68)), ("Marg.26/.72", "marg", (0.26, 0.72)), ("Marg.30/.75", "marg", (0.30, 0.75)),
        ("DirSc>=0.30", "dirsc", 0.30), ("DirSc>=0.34", "dirsc", 0.34), ("DirSc>=0.38", "dirsc", 0.38),
    ]
    print(f"\n--- {name} ---")
    for pname, md, th in policies:
        r_tr = eval_signals(df_tr, probs_to_sigs(oof_p, md, th), h, tp_tr, sl_tr)
        r_oo = eval_signals(df_oo, probs_to_sigs(oos_p, md, th), h, tp_oo, sl_oo)
        eta = f"{(100.0/max(r_oo['trades'],0.1))*oos_days/7.0:5.1f}w" if r_oo['trades'] else "  inf "
        print(f"  {pname:13s} | TR:{r_tr['trades']:5d}tr WR={r_tr['wr']:4.1f}% PnL={r_tr['pnl']:+7.1f} PF={r_tr['pf']:4.2f} | "
              f"OOS:{r_oo['trades']:4d}tr ({eta}) WR={r_oo['wr']:4.1f}% PnL={r_oo['pnl']:+7.2f} PF={r_oo['pf']:4.2f} DD={r_oo['dd']:5.1f} (+{r_oo['avg_w']:.1f}/{r_oo['avg_l']:.1f})")

P_LGBM_MED = dict(objective="multiclass", num_class=3, n_estimators=420, learning_rate=0.025,
                  max_depth=5, num_leaves=22, min_child_samples=65, subsample=0.80, subsample_freq=1,
                  colsample_bytree=0.60, reg_alpha=1.2, reg_lambda=6.0, min_split_gain=0.01, n_jobs=-1, verbose=-1)
P_LGBM_SFT = dict(objective="multiclass", num_class=3, n_estimators=360, learning_rate=0.018,
                  max_depth=4, num_leaves=12, min_child_samples=120, subsample=0.75, subsample_freq=1,
                  colsample_bytree=0.55, reg_alpha=2.0, reg_lambda=10.0, min_split_gain=0.02, n_jobs=-1, verbose=-1)
P_XGB = dict(objective="multi:softprob", num_class=3, n_estimators=380, learning_rate=0.025,
             max_depth=5, min_child_weight=50, subsample=0.80, colsample_bytree=0.60,
             reg_alpha=1.5, reg_lambda=8.0, tree_method="hist", n_jobs=-1, verbosity=0)

def run_tree_cv(X_tr, y_tr, X_oo, model_type, params, purge_bars, sw=None):
    n = len(X_tr); fs = n // N_SPLITS
    oof = np.full((n, 3), np.nan)
    for k in range(N_SPLITS):
        s = k * fs; e = (k + 1) * fs if k < N_SPLITS - 1 else n
        tr_idx = [j for j in range(n) if j < max(0, s - purge_bars) or j >= min(n, e + purge_bars)]
        w = sw[tr_idx] if sw is not None else None
        p_sum = np.zeros((e - s, 3))
        for sd in SEEDS3:
            if model_type == "lgbm":
                m = LGBMClassifier(**params, random_state=sd)
                m.fit(X_tr[tr_idx], y_tr[tr_idx], sample_weight=w)
            elif model_type == "xgb":
                m = XGBClassifier(**params, random_state=sd)
                m.fit(X_tr[tr_idx], y_tr[tr_idx], sample_weight=w)
            p_sum += m.predict_proba(X_tr[s:e])
        oof[s:e] = p_sum / len(SEEDS3)
    oos_sum = np.zeros((len(X_oo), 3))
    full_mods = []
    for sd in SEEDS3:
        m = LGBMClassifier(**params, random_state=sd) if model_type == "lgbm" else XGBClassifier(**params, random_state=sd)
        m.fit(X_tr, y_tr, sample_weight=sw)
        full_mods.append(m)
        oos_sum += m.predict_proba(X_oo)
    return oof, oos_sum / len(SEEDS3), full_mods

def run_dl_cv(seq_tr, tab_tr, y_tr, seq_oo, tab_oo, purge_bars, sw=None, epochs=11):
    n = len(tab_tr); fs = n // N_SPLITS
    oof = np.full((n, 3), np.nan)
    oos_folds = []
    w_all = sw if sw is not None else np.ones(n, dtype=np.float32)
    for k in range(N_SPLITS):
        s = k * fs; e = (k + 1) * fs if k < N_SPLITS - 1 else n
        raw_tr = [j for j in range(n) if j < max(0, s - purge_bars) or j >= min(n, e + purge_bars)]
        # Carve strictly internal 12% tail of raw_tr (purged by purge_bars!) for early stopping ONLY
        es_cut = int(len(raw_tr) * 0.88)
        inner_tr = raw_tr[: max(100, es_cut - purge_bars)]
        inner_va = raw_tr[es_cut :]
        _, p_oo_k, vloss = pdl.train_eval_dl_fold(
            seq_tr[inner_tr], tab_tr[inner_tr], y_tr[inner_tr], w_all[inner_tr],
            seq_tr[inner_va], tab_tr[inner_va], y_tr[inner_va],
            seq_oo=np.concatenate([seq_tr[s:e], seq_oo], axis=0),
            tab_oo=np.concatenate([tab_tr[s:e], tab_oo], axis=0),
            epochs=epochs, seed=100 + k,
        )
        m_len = e - s
        oof[s:e] = p_oo_k[:m_len]
        oos_folds.append(p_oo_k[m_len:])
        print(f"    DL Fold {k+1}/{N_SPLITS} done (internal es loss={vloss:.4f})")
    return oof, sum(oos_folds) / len(oos_folds)

oos_days = (df_m15_feat.index[-1] - oos_start_ts).total_seconds() / 86400.0
m15_oo_idx = df_m15_feat.index.get_indexer([oos_start_ts], method="bfill")[0]
df_m15_oo = df_m15_feat.iloc[m15_oo_idx:].copy()
seq_m15_oo = seq_m15_full[m15_oo_idx:]

# ---------------------------------------------------------------------------
# ARENA 1: M15_25k ($8.50/$6.50, H=48) — ABLATION: Base61 vs POV95 vs XGB vs PyTorch CNN-BiGRU + Fusion
# ---------------------------------------------------------------------------
print("\n" + "=" * 105)
print("ARENA 1: M15_25k ($8.50/$6.50, H48) — LGBM(61F vs POV) vs XGB(POV) vs PyTorch CNN-BiGRU vs FUSION")
print("=" * 105)
m15_25_mask = (df_m15_feat.index >= "2025-10-21") & (np.arange(len(df_m15_feat)) < m15_oo_idx - 96)
df_m15_25_tr = df_m15_feat[m15_25_mask].copy()
seq_m15_25_tr = seq_m15_full[m15_25_mask]

y1_tr, tp1_tr, sl1_tr, _, _ = build_labels(df_m15_25_tr, 48, 8.5, 6.5)
_,     tp1_oo, sl1_oo, _, _ = build_labels(df_m15_oo,    48, 8.5, 6.5)

X_b61_tr = df_m15_25_tr[FEATS_61].values.astype(float); X_b61_oo = df_m15_oo[FEATS_61].values.astype(float)
X_pov_tr = df_m15_25_tr[M15_POV_FEATS].values.astype(float); X_pov_oo = df_m15_oo[M15_POV_FEATS].values.astype(float)

oof_b61, oos_b61, _        = run_tree_cv(X_b61_tr, y1_tr, X_b61_oo, "lgbm", P_LGBM_SFT, 96)
oof_lpv, oos_lpv, lpv_mods = run_tree_cv(X_pov_tr, y1_tr, X_pov_oo, "lgbm", P_LGBM_SFT, 96)
oof_lmd, oos_lmd, _        = run_tree_cv(X_pov_tr, y1_tr, X_pov_oo, "lgbm", P_LGBM_MED, 96)
oof_xgb, oos_xgb, _        = run_tree_cv(X_pov_tr, y1_tr, X_pov_oo, "xgb",  P_XGB,      96)
oof_dl,  oos_dl            = run_dl_cv(seq_m15_25_tr, X_pov_tr, y1_tr, seq_m15_oo, X_pov_oo, 96, epochs=11)

oof_ens = 0.35 * oof_dl + 0.35 * oof_lpv + 0.30 * oof_xgb
oos_ens = 0.35 * oos_dl + 0.35 * oos_lpv + 0.30 * oos_xgb

report_policies("A1_LGBM_SFT_Base61F",           df_m15_25_tr, oof_b61, tp1_tr, sl1_tr, df_m15_oo, oos_b61, tp1_oo, sl1_oo, 48, oos_days)
report_policies("A1_LGBM_SFT_POV95F",          df_m15_25_tr, oof_lpv, tp1_tr, sl1_tr, df_m15_oo, oos_lpv, tp1_oo, sl1_oo, 48, oos_days)
report_policies("A1_LGBM_MED_POV95F",          df_m15_25_tr, oof_lmd, tp1_tr, sl1_tr, df_m15_oo, oos_lmd, tp1_oo, sl1_oo, 48, oos_days)
report_policies("A1_XGB_POV95F",               df_m15_25_tr, oof_xgb, tp1_tr, sl1_tr, df_m15_oo, oos_xgb, tp1_oo, sl1_oo, 48, oos_days)
report_policies("A1_PyTorch_CNN_BiGRU_POV95F", df_m15_25_tr, oof_dl,  tp1_tr, sl1_tr, df_m15_oo, oos_dl,  tp1_oo, sl1_oo, 48, oos_days)
report_policies("A1_Hybrid_Fusion_DL+LGBM+XGB",df_m15_25_tr, oof_ens, tp1_tr, sl1_tr, df_m15_oo, oos_ens, tp1_oo, sl1_oo, 48, oos_days)

# Feature Importance Gain Audit (Prove whether POV + PRO_8 + MTF + DXY + Macro are used!)
gains = np.mean([m.booster_.feature_importance(importance_type="gain") for m in lpv_mods], axis=0)
top_idx = np.argsort(gains)[::-1][:22]
print("\n  TOP 22 GAIN FEATURES IN LGBM_SFT_POV95F:")
tot_g = max(gains.sum(), 1e-9)
for rk, ix in enumerate(top_idx, 1):
    tag = "[POV]" if M15_POV_FEATS[ix] in pdl.POV_EXTRA_COLS else ("[PRO]" if M15_POV_FEATS[ix] in PRO_8 else "     ")
    print(f"    #{rk:2d} {tag} {M15_POV_FEATS[ix]:28s}: {100.0*gains[ix]/tot_g:5.2f}%")

# ---------------------------------------------------------------------------
# ARENA 2: M15_75k ATR-ADAPTIVE (1.35/1.15 & 1.50/1.10 & 1.80/1.10) WITH POV FEATURES
# ---------------------------------------------------------------------------
print("\n" + "=" * 105)
print("ARENA 2: M15_75k (3-Year) ATR-ADAPTIVE + POV FEATURES (LGBM + XGB BLEND)")
print("=" * 105)
m15_75_tr = df_m15_feat.iloc[: m15_oo_idx - 96].copy()
X75_tr = m15_75_tr[M15_POV_FEATS].values.astype(float)
X75_oo = df_m15_oo[M15_POV_FEATS].values.astype(float)

best_a2_cache = {}
for tag, atp, asl in [("ATR_1.35_1.15", 1.35, 1.15), ("ATR_1.50_1.10", 1.50, 1.10), ("ATR_1.80_1.10", 1.80, 1.10)]:
    y_a, tp_a_tr, sl_a_tr, _, _ = build_labels(m15_75_tr, 48, atr_tp_mult=atp, atr_sl_mult=asl, floor_tp=6.0, floor_sl=5.0)
    _,   tp_a_oo, sl_a_oo, _, _ = build_labels(df_m15_oo, 48, atr_tp_mult=atp, atr_sl_mult=asl, floor_tp=6.0, floor_sl=5.0)
    oof_la, oos_la, _ = run_tree_cv(X75_tr, y_a, X75_oo, "lgbm", P_LGBM_MED, 96)
    oof_xa, oos_xa, _ = run_tree_cv(X75_tr, y_a, X75_oo, "xgb",  P_XGB,      96)
    oof_ba = 0.55 * oof_la + 0.45 * oof_xa
    oos_ba = 0.55 * oos_la + 0.45 * oos_xa
    report_policies(f"A2_{tag}_LGBM+XGB_POV", m15_75_tr, oof_ba, tp_a_tr, sl_a_tr, df_m15_oo, oos_ba, tp_a_oo, sl_a_oo, 48, oos_days)
    best_a2_cache[tag] = (atp, asl, oof_ba, oos_ba, tp_a_tr, sl_a_tr, tp_a_oo, sl_a_oo)

# ---------------------------------------------------------------------------
# ARENA 3: M5_CUSUM1.2 + CAUSAL M15/H1/H4/DXY + HUMAN POV + PYTORCH CNN-BiGRU + META-LABELING
# ---------------------------------------------------------------------------
print("\n" + "=" * 105)
print("ARENA 3: M5_CUSUM1.2 ($8.50/$6.50, H=96=8h) — PyTorch CNN-BiGRU + LGBM + XGB + META-LABELING")
print("=" * 105)
def cusum_events(df, k_atr=1.2):
    cl = df["close"].values.astype(float); atr = df["ATR_14_Abs"].values.astype(float)
    n = len(cl); ev = np.zeros(n, dtype=bool); sp = 0.0; sn = 0.0
    for i in range(1, n):
        th = max(atr[i] * k_atr, 1.5); d = cl[i] - cl[i - 1]
        sp = max(0.0, sp + d); sn = min(0.0, sn + d)
        if sp > th: sp = 0.0; ev[i] = True
        elif sn < -th: sn = 0.0; ev[i] = True
    return ev

m5_oo_idx = df_m5_feat.index.get_indexer([oos_start_ts], method="bfill")[0]
df_m5_tr_all = df_m5_feat.iloc[: m5_oo_idx - 288].copy()
df_m5_oo_all = df_m5_feat.iloc[m5_oo_idx:].copy()
seq_m5_tr_all = seq_m5_full[: m5_oo_idx - 288]
seq_m5_oo_all = seq_m5_full[m5_oo_idx:]

ev_m5_tr = cusum_events(df_m5_tr_all, 1.2)
ev_m5_oo = cusum_events(df_m5_oo_all, 1.2)
print(f"  M5 CUSUM 1.2 Event bars: Train={ev_m5_tr.sum()}/{len(df_m5_tr_all)} | OOS={ev_m5_oo.sum()}/{len(df_m5_oo_all)}")

# Labels & barriers on FULL M5 timeline (for accurate sequential bar-by-bar eval!), while training strictly on CUSUM event indices!
y_m5_full, tp_m5_tr, sl_m5_tr, bw_m5_tr, sw_m5_tr = build_labels(df_m5_tr_all, 96, 8.5, 6.5)
_,         tp_m5_oo, sl_m5_oo, _,        _        = build_labels(df_m5_oo_all, 96, 8.5, 6.5)

df_ev_tr = df_m5_tr_all[ev_m5_tr].copy(); y_ev_tr = y_m5_full[ev_m5_tr]
df_ev_oo = df_m5_oo_all[ev_m5_oo].copy()
X_ev_tr  = df_ev_tr[M5_POV_FEATS].values.astype(float); X_ev_oo = df_ev_oo[M5_POV_FEATS].values.astype(float)
seq_ev_tr = seq_m5_tr_all[ev_m5_tr]; seq_ev_oo = seq_m5_oo_all[ev_m5_oo]

# Purge in CUSUM-event index (~50 event bars ~= ~250 M5 bars > 96-bar horizon!)
oof_m5_lg, oos_m5_lg, _ = run_tree_cv(X_ev_tr, y_ev_tr, X_ev_oo, "lgbm", P_LGBM_MED, purge_bars=60)
oof_m5_xg, oos_m5_xg, _ = run_tree_cv(X_ev_tr, y_ev_tr, X_ev_oo, "xgb",  P_XGB,      purge_bars=60)
oof_m5_dl, oos_m5_dl    = run_dl_cv(seq_ev_tr, X_ev_tr, y_ev_tr, seq_ev_oo, X_ev_oo, purge_bars=60, epochs=11)

oof_m5_ens = 0.35 * oof_m5_dl + 0.35 * oof_m5_lg + 0.30 * oof_m5_xg
oos_m5_ens = 0.35 * oos_m5_dl + 0.35 * oos_m5_lg + 0.30 * oos_m5_xg

# Map event-bar signals back onto full M5 bar timeline so bar-by-bar execution (max_pos=1) is exact!
ev_tr_pos = np.where(ev_m5_tr)[0]
ev_oo_pos = np.where(ev_m5_oo)[0]

def map_and_eval_m5(name, p_tr_ev, p_oo_ev):
    print(f"\n--- {name} (Executed strictly on full M5 timeline, max_pos=1, H=96) ---")
    for pname, md, th in [
        ("Raw>=0.48", "raw", 0.48), ("Raw>=0.51", "raw", 0.51), ("Raw>=0.53", "raw", 0.53), ("Raw>=0.545", "raw", 0.545),
        ("Marg.22/.68", "marg", (0.22, 0.68)), ("Marg.26/.72", "marg", (0.26, 0.72)), ("Marg.30/.75", "marg", (0.30, 0.75)),
        ("DirSc>=0.30", "dirsc", 0.30), ("DirSc>=0.34", "dirsc", 0.34), ("DirSc>=0.38", "dirsc", 0.38),
    ]:
        sig_full_tr = np.zeros(len(df_m5_tr_all), dtype=int); sig_full_tr[ev_tr_pos] = probs_to_sigs(p_tr_ev, md, th)
        sig_full_oo = np.zeros(len(df_m5_oo_all), dtype=int); sig_full_oo[ev_oo_pos] = probs_to_sigs(p_oo_ev, md, th)
        r_tr = eval_signals(df_m5_tr_all, sig_full_tr, 96, tp_m5_tr, sl_m5_tr)
        r_oo = eval_signals(df_m5_oo_all, sig_full_oo, 96, tp_m5_oo, sl_m5_oo)
        eta = f"{(100.0/max(r_oo['trades'],0.1))*oos_days/7.0:5.1f}w" if r_oo['trades'] else "  inf "
        print(f"  {pname:13s} | TR:{r_tr['trades']:5d}tr WR={r_tr['wr']:4.1f}% PnL={r_tr['pnl']:+7.1f} PF={r_tr['pf']:4.2f} | "
              f"OOS:{r_oo['trades']:4d}tr ({eta}) WR={r_oo['wr']:4.1f}% PnL={r_oo['pnl']:+7.2f} PF={r_oo['pf']:4.2f} DD={r_oo['dd']:5.1f}")

map_and_eval_m5("A3_M5_CUSUM_LGBM_POV", oof_m5_lg, oos_m5_lg)
map_and_eval_m5("A3_M5_CUSUM_XGB_POV",  oof_m5_xg, oos_m5_xg)
map_and_eval_m5("A3_M5_CUSUM_PyTorch_CNN_BiGRU_POV", oof_m5_dl, oos_m5_dl)
map_and_eval_m5("A3_M5_CUSUM_Hybrid_DL+LGBM+XGB_POV", oof_m5_ens, oos_m5_ens)

# Two-Stage Meta-Labeling on M5 CUSUM (Ensemble Dir + Binary Meta Gate!)
print("\n--- A3_M5_CUSUM Two-Stage Meta-Labeling (Dir = DL+LGBM+XGB Ensemble -> Binary LGBM+XGB Meta Gate) ---")
bw_ev_tr = bw_m5_tr[ev_m5_tr]; sw_ev_tr = sw_m5_tr[ev_m5_tr]
for d_min in [0.06, 0.12]:
    pdir_tr = np.where(oof_m5_ens[:, 1] - oof_m5_ens[:, 2] >= d_min, 1,
              np.where(oof_m5_ens[:, 2] - oof_m5_ens[:, 1] >= d_min, -1, 0))
    pdir_oo = np.where(oos_m5_ens[:, 1] - oos_m5_ens[:, 2] >= d_min, 1,
              np.where(oos_m5_ens[:, 2] - oos_m5_ens[:, 1] >= d_min, -1, 0))
    ym_tr = np.where(pdir_tr == 1, bw_ev_tr.astype(int), np.where(pdir_tr == -1, sw_ev_tr.astype(int), 0))
    act = (pdir_tr != 0)
    Xm_tr = np.column_stack([X_ev_tr, oof_m5_dl, oof_m5_lg, oof_m5_xg, (pdir_tr == 1).astype(float)])
    Xm_oo = np.column_stack([X_ev_oo, oos_m5_dl, oos_m5_lg, oos_m5_xg, (pdir_oo == 1).astype(float)])
    ne = len(Xm_tr); fse = ne // N_SPLITS; oof_pm = np.zeros(ne)
    for k in range(N_SPLITS):
        s = k * fse; e = (k + 1) * fse if k < N_SPLITS - 1 else ne
        ti = [j for j in range(ne) if (j < max(0, s - 60) or j >= min(ne, e + 60)) and act[j]]
        if len(ti) < 80: continue
        acc = np.zeros(e - s)
        for sd in SEEDS3:
            ml = LGBMClassifier(objective="binary", n_estimators=360, learning_rate=0.02, max_depth=5, num_leaves=18,
                                min_child_samples=55, subsample=0.8, colsample_bytree=0.6, reg_alpha=1.5, reg_lambda=6.0,
                                n_jobs=-1, verbose=-1, random_state=sd).fit(Xm_tr[ti], ym_tr[ti])
            mx = XGBClassifier(objective="binary:logistic", n_estimators=320, learning_rate=0.025, max_depth=4,
                               min_child_weight=50, subsample=0.8, colsample_bytree=0.6, reg_alpha=1.5, reg_lambda=8.0,
                               tree_method="hist", n_jobs=-1, verbosity=0, random_state=sd).fit(Xm_tr[ti], ym_tr[ti])
            acc += 0.55 * ml.predict_proba(Xm_tr[s:e])[:, 1] + 0.45 * mx.predict_proba(Xm_tr[s:e])[:, 1]
        oof_pm[s:e] = acc / len(SEEDS3)
    act_all = np.where(act)[0]
    oos_pm = np.zeros(len(Xm_oo))
    for sd in SEEDS3:
        ml = LGBMClassifier(objective="binary", n_estimators=360, learning_rate=0.02, max_depth=5, num_leaves=18,
                            min_child_samples=55, subsample=0.8, colsample_bytree=0.6, reg_alpha=1.5, reg_lambda=6.0,
                            n_jobs=-1, verbose=-1, random_state=sd).fit(Xm_tr[act_all], ym_tr[act_all])
        mx = XGBClassifier(objective="binary:logistic", n_estimators=320, learning_rate=0.025, max_depth=4,
                           min_child_weight=50, subsample=0.8, colsample_bytree=0.6, reg_alpha=1.5, reg_lambda=8.0,
                           tree_method="hist", n_jobs=-1, verbosity=0, random_state=sd).fit(Xm_tr[act_all], ym_tr[act_all])
        oos_pm += (0.55 * ml.predict_proba(Xm_oo)[:, 1] + 0.45 * mx.predict_proba(Xm_oo)[:, 1]) / len(SEEDS3)
    for pm in [0.50, 0.54, 0.57, 0.60, 0.63]:
        s_tr = np.zeros(len(df_m5_tr_all), dtype=int); s_tr[ev_tr_pos] = np.where((pdir_tr != 0) & (oof_pm >= pm), pdir_tr, 0)
        s_oo = np.zeros(len(df_m5_oo_all), dtype=int); s_oo[ev_oo_pos] = np.where((pdir_oo != 0) & (oos_pm >= pm), pdir_oo, 0)
        r_tr = eval_signals(df_m5_tr_all, s_tr, 96, tp_m5_tr, sl_m5_tr)
        r_oo = eval_signals(df_m5_oo_all, s_oo, 96, tp_m5_oo, sl_m5_oo)
        eta = f"{(100.0/max(r_oo['trades'],0.1))*oos_days/7.0:5.1f}w" if r_oo['trades'] else "  inf "
        print(f"  d>={d_min:.2f} meta>={pm:.2f} | TR:{r_tr['trades']:4d}tr WR={r_tr['wr']:4.1f}% {r_tr['pnl']:+7.1f} | "
              f"OOS:{r_oo['trades']:4d}tr ({eta}) WR={r_oo['wr']:4.1f}% PnL={r_oo['pnl']:+7.2f} PF={r_oo['pf']:.2f} DD={r_oo['dd']:.1f}")

# ---------------------------------------------------------------------------
# STABILITY GATE: 4-FOLD EXPANDING WFA ON TOP CAUSAL ARCHITECTURES
# ---------------------------------------------------------------------------
print("\n" + "=" * 105)
print("STABILITY CHECK: 4-FOLD EXPANDING WFA (M15_75k ATR_1.8_1.1 POV Blend & M15_75k ATR_1.5_1.1 POV Blend)")
print("=" * 105)
n75 = len(df_m15_feat) - 5000
wfa_cuts = [int(n75 * r) for r in (0.45, 0.62, 0.79, 0.96)]
wfa_cache_a2 = {}
for atp, asl in [(1.80, 1.10), (1.50, 1.10), (1.35, 1.15)]:
    folds_res = []
    for idx_f, cut in enumerate(wfa_cuts):
        end_i = wfa_cuts[idx_f + 1] if idx_f + 1 < len(wfa_cuts) else len(df_m15_feat)
        wtr = df_m15_feat.iloc[:cut]; wte = df_m15_feat.iloc[cut + 96 : end_i]
        yw, _, _, _, _ = build_labels(wtr, 48, atr_tp_mult=atp, atr_sl_mult=asl, floor_tp=6.0, floor_sl=5.0)
        _, tpe, sle, _, _ = build_labels(wte, 48, atr_tp_mult=atp, atr_sl_mult=asl, floor_tp=6.0, floor_sl=5.0)
        Xw_tr = wtr[M15_POV_FEATS].values.astype(float); Xw_te = wte[M15_POV_FEATS].values.astype(float)
        pl = sum(LGBMClassifier(**P_LGBM_MED, random_state=sd).fit(Xw_tr, yw).predict_proba(Xw_te) for sd in SEEDS3) / 3.0
        px = sum(XGBClassifier(**P_XGB, random_state=sd).fit(Xw_tr, yw).predict_proba(Xw_te) for sd in SEEDS3) / 3.0
        folds_res.append((wte, 0.55 * pl + 0.45 * px, tpe, sle))
    wfa_cache_a2[(atp, asl)] = folds_res

for wtag, atp, asl, gate_md, gate_th in [
    ("M15_75k_ATR_1.8_1.1_POV Raw>=0.51",   1.80, 1.10, "raw", 0.51),
    ("M15_75k_ATR_1.8_1.1_POV Raw>=0.53",   1.80, 1.10, "raw", 0.53),
    ("M15_75k_ATR_1.5_1.1_POV Raw>=0.51",   1.50, 1.10, "raw", 0.51),
    ("M15_75k_ATR_1.5_1.1_POV Marg.26/.72", 1.50, 1.10, "marg", (0.26, 0.72)),
    ("M15_75k_ATR_1.35_1.15_POV Raw>=0.51", 1.35, 1.15, "raw", 0.51),
    ("M15_75k_ATR_1.35_1.15_POV DirSc>=0.34",1.35, 1.15, "dirsc", 0.34),
]:
    fp = []; tot_t = tot_w = pos_f = 0; tot_p = 0.0
    for wte, pb, tpe, sle in wfa_cache_a2[(atp, asl)]:
        rw = eval_signals(wte, probs_to_sigs(pb, gate_md, gate_th), 48, tpe, sle)
        tot_t += rw["trades"]; tot_w += rw["wins"]; tot_p += rw["pnl"]
        if rw["pnl"] > 0: pos_f += 1
        fp.append(round(rw["pnl"], 1))
    print(f"  {wtag:40s} | WFA={pos_f}/4 {fp} | Agg={tot_t}tr WR={100*tot_w/tot_t if tot_t else 0:5.1f}% Net=${tot_p:+7.2f}")

print(f"\nSuite 2 completed cleanly in {time.time()-t0:.1f}s.")
