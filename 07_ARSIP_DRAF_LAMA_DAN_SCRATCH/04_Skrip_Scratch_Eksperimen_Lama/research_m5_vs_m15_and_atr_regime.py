"""
EXPERIMENT SUITE 1: M5 vs M15 EFFICIENCY, 3-YEAR DATA REGIME, ATR PHYSICS, & META-LABELING (ZERO LEAKAGE)
Strictly causal R&D inside scratch/ only. Zero edits to production files.
Apples-to-apples evaluation on exact same Sealed OOS calendar window (~Aug 27 - Nov 11, 2026).
Fixed 0.01 lot, max_pos=1, SL-first tie-break, $0.35/trade friction, ZERO trailing/BEP.
"""
import os, sys, time, warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

BASE = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE)

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
from sklearn.isotonic import IsotonicRegression
import real_macro_pipeline as rmp

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
FRICTION = 0.35
N_SPLITS = 5
SEEDS3 = (11, 42, 77)
t0 = time.time()

# ---------------------------------------------------------------------------
# 1. PULL LIVE MT5 DATA (XAUUSD & DXY ON M5, M15, H1, H4)
# ---------------------------------------------------------------------------
ok = mt5.initialize(path=MT5_PATH)
assert ok, f"MT5 init failed: {mt5.last_error()}"
sym = "XAUUSD" if mt5.symbol_info("XAUUSD") else "XAUUSDm"
mt5.symbol_select(sym, True)
mt5.symbol_select("DXY", True)
sym_info = mt5.symbol_info(sym)
live_spread = sym_info.spread * sym_info.point if sym_info else 0.20

to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
df_m15_80k = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 80000))
df_m5_80k  = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M5,  0, 80000))
df_h1      = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1,  0, 45000))
df_h4      = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4,  0, 13000))
df_dxy_m15 = to_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 80000))
df_dxy_m5  = to_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M5,  0, 80000))
mt5.shutdown()

# Exact Sealed OOS start aligned with last 5000 completed M15 bars
oos_start_ts = df_m15_80k.index[-5000]
# Drop currently forming partial last bar to keep M5 and M15 clean
last_complete_m15 = df_m15_80k.index[-2]
df_m15_80k = df_m15_80k[df_m15_80k.index <= last_complete_m15].copy()
df_m5_80k  = df_m5_80k[df_m5_80k.index <= last_complete_m15 + pd.Timedelta(minutes=10)].copy()

print(f"Live MT5 {sym} spread={live_spread:.3f} USD | OOS Window: {oos_start_ts} -> {df_m15_80k.index[-1]}")
print(f"Pulled bars | M15_80k: {len(df_m15_80k)} ({df_m15_80k.index[0]} -> {df_m15_80k.index[-1]})")
print(f"Pulled bars | M5_80k : {len(df_m5_80k)} ({df_m5_80k.index[0]} -> {df_m5_80k.index[-1]})")

# ---------------------------------------------------------------------------
# 2. CAUSAL FEATURE BUILDERS (SHARED 61F + VOLATILITY + MTF CAUSAL CONTEXT)
# ---------------------------------------------------------------------------
JUNK_7 = {"Session_Asia", "ATR_14", "Macro_Post_Event_Decay", "Struct_Trend_Score",
          "H1_EMA50_Slope", "BB_Bandwidth", "Overextension_EMA9"}
FEATS_65 = list(rmp.FEATS_SKRIPSI_65)
FEATS_61 = [c for c in FEATS_65 if c not in JUNK_7] + ["VarRatio_4_16", "GK_Vol_Ratio", "MTF_Trend_Align", "VWAP_Session_Z"]
FEATS_61 = [c for c in FEATS_61 if c != "BB_Pos"] + ["Kaufman_ER_12"]

def build_features(df_base, df_h1_in, df_h4_in, df_dxy_in, bar_minutes=15, extra_m15_df=None):
    # Causally align DXY to base timestamps (same bar start or latest past bar, zero future!)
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

    # Extra causal Human Trader POV & Microstructure features (zero lookahead!)
    rng = np.maximum(h - l, 1e-6)
    atr14_abs = base["ATR_14"].astype(float)
    base["ATR_14_Abs"] = atr14_abs
    # Previous swing sweep (2-bar lookback strictly <= i-1, current bar closes back above prior low / below prior high)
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
    # Engulfing / Displacement impulse relative to prior bar
    base["Bull_Displacement"] = ((c - o) > 1.2 * (c.shift(1) - o.shift(1)).abs()).astype(float) * (c > o).astype(float)
    base["Bear_Displacement"] = ((o - c) > 1.2 * (c.shift(1) - o.shift(1)).abs()).astype(float) * (c < o).astype(float)
    # Consecutive directional streak & exhaustion
    dir_s = np.sign(c - o)
    base["Consec_Bars_3"] = dir_s + dir_s.shift(1).fillna(0.0) + dir_s.shift(2).fillna(0.0)
    base["Dist_EMA21_ATR"] = np.clip((c - c.ewm(span=21, adjust=False).mean()) / atr_val, -6.0, 6.0)
    base["Dist_EMA50_ATR"] = np.clip((c - c.ewm(span=50, adjust=False).mean()) / atr_val, -6.0, 6.0)
    base["Spread_ATR_Ratio"] = np.clip(FRICTION / np.maximum(atr14_abs, 0.05), 0.01, 1.0)

    extra_cols = [
        "Bull_Sweep_Rec6", "Bear_Sweep_Rec6", "Bull_Sweep_Rec20", "Bear_Sweep_Rec20",
        "Body_ATR_Signed", "LoWick_ATR", "UpWick_ATR", "Range_ATR",
        "Bull_Displacement", "Bear_Displacement", "Consec_Bars_3",
        "Dist_EMA21_ATR", "Dist_EMA50_ATR", "Spread_ATR_Ratio",
    ]

    # If M5, also strictly causally attach COMPLETED M15 bar context (+15m shift!)
    if extra_m15_df is not None:
        want_m15 = ["ATR_Pct", "RSI_14", "ADX_14", "EMA_21_Dist_ATR", "Fibo_Pos_100",
                    "Dist_Support", "Dist_Resistance", "Sweep_Rej_Bull_Score",
                    "Sweep_Rej_Bear_Score", "VWAP_Session_Z", "Bull_Sweep_Rec6",
                    "Bear_Sweep_Rec6", "XAU_Return_1"]
        want_m15 = [col for col in want_m15 if col in extra_m15_df.columns]
        m15_src = extra_m15_df[want_m15].copy()
        m15_src.columns = ["M15_" + col for col in m15_src.columns]
        # Bar open time + 15min = exact completion time; valid at M5 bar starting >= completion time
        m15_src["avail_time"] = m15_src.index + pd.Timedelta(minutes=15)
        aligned_m15 = pd.merge_asof(
            pd.DataFrame({"m5_time": base.index}).sort_values("m5_time"),
            m15_src.sort_values("avail_time"),
            left_on="m5_time", right_on="avail_time", direction="backward"
        ).set_index("m5_time").drop(columns=["avail_time"])
        for col in aligned_m15.columns:
            base[col] = aligned_m15[col].fillna(0.0).values
        extra_cols += list(aligned_m15.columns)

    feat_cols = list(FEATS_61) + extra_cols
    for col in feat_cols:
        base[col] = base[col].replace([np.inf, -np.inf], np.nan).fillna(0.0)
    return base, feat_cols

print("\nExtracting causal features (M15_80k & M5_80k aligned to >= 2023-08-22 / >= 2025-10-14)...")
t_ex = time.time()
m15_start_dxy = max(df_m15_80k.index[0], df_dxy_m15.index[0])
df_m15_full = df_m15_80k[df_m15_80k.index >= m15_start_dxy].copy()
df_m15_feat, M15_FEATS = build_features(df_m15_full, df_h1, df_h4, df_dxy_m15, bar_minutes=15)

m5_start_dxy = max(df_m5_80k.index[0], df_dxy_m5.index[0], pd.Timestamp("2025-10-21"))
df_m5_full = df_m5_80k[df_m5_80k.index >= m5_start_dxy].copy()
df_m5_feat, M5_FEATS = build_features(df_m5_full, df_h1, df_h4, df_dxy_m5, bar_minutes=5, extra_m15_df=df_m15_feat)
print(f"Extraction done in {time.time()-t_ex:.1f}s | M15 rows={len(df_m15_feat)} ({len(M15_FEATS)}F) | M5 rows={len(df_m5_feat)} ({len(M5_FEATS)}F)")

# ---------------------------------------------------------------------------
# 3. FAST BARRIER SIMULATOR + VECTORIZED EXCURSION PHYSICS
# ---------------------------------------------------------------------------
def build_labels_fixed_or_atr(df, h, tp_val=8.50, sl_val=6.50, atr_tp_mult=None, atr_sl_mult=None, clean_mae_ratio=None):
    """
    Causal barrier labeling starting strictly at t+1 (entry = open[i+1] or close[i]).
    Uses close[i] entry approximation consistent across prior validation scripts (open[i+1] has ~0.05 difference, test both!).
    clean_mae_ratio: if set (e.g. 0.5), requires max adverse excursion <= -sl*ratio before hitting TP for CLEAN WIN class.
    """
    n = len(df)
    hi = df["high"].values.astype(float)
    lo = df["low"].values.astype(float)
    cl = df["close"].values.astype(float)
    atr = df["ATR_14_Abs"].values.astype(float) if "ATR_14_Abs" in df.columns else np.full(n, 4.0)

    y = np.zeros(n, dtype=np.int32)
    tp_arr = np.full(n, tp_val, dtype=float)
    sl_arr = np.full(n, sl_val, dtype=float)
    if atr_tp_mult is not None:
        tp_arr = np.clip(atr * atr_tp_mult, 2.50, 20.00)
        sl_arr = np.clip(atr * atr_sl_mult, 2.00, 14.00)

    buy_outcome = np.zeros(n, dtype=float)   # +tp / -sl / h_ret
    sell_outcome = np.zeros(n, dtype=float)
    buy_win = np.zeros(n, dtype=bool)
    sell_win = np.zeros(n, dtype=bool)

    for i in range(n - 2):
        entry = cl[i]
        tp_d = tp_arr[i]; sl_d = sl_arr[i]
        end = min(n - 1, i + h)
        # BUY simulation (SL checked first conservatively!)
        b_res = cl[end] - entry
        b_w = False
        b_mae = 0.0
        for j in range(i + 1, end + 1):
            b_mae = min(b_mae, lo[j] - entry)
            if lo[j] <= entry - sl_d:
                b_res = -sl_d; break
            if hi[j] >= entry + tp_d:
                b_res = tp_d; b_w = True; break
        # SELL simulation (SL checked first conservatively!)
        s_res = entry - cl[end]
        s_w = False
        s_mae = 0.0
        for j in range(i + 1, end + 1):
            s_mae = min(s_mae, entry - hi[j])
            if hi[j] >= entry + sl_d:
                s_res = -sl_d; break
            if lo[j] <= entry - tp_d:
                s_res = tp_d; s_w = True; break

        buy_outcome[i] = b_res; sell_outcome[i] = s_res
        buy_win[i] = b_w; sell_win[i] = s_w

        if clean_mae_ratio is not None:
            b_clean = b_w and (b_mae >= -sl_d * clean_mae_ratio)
            s_clean = s_w and (s_mae >= -sl_d * clean_mae_ratio)
            if b_clean and not s_clean: y[i] = 1
            elif s_clean and not b_clean: y[i] = 2
        else:
            if b_w and not s_w: y[i] = 1
            elif s_w and not b_w: y[i] = 2
    return y, tp_arr, sl_arr, buy_outcome, sell_outcome, buy_win, sell_win

def eval_signals(df, sig_arr, h, tp_arr, sl_arr, friction=FRICTION):
    """Non-overlapping sequential bar-by-bar execution, max_pos=1, pure TP/SL/Horizon."""
    cl = df["close"].values.astype(float)
    hi = df["high"].values.astype(float)
    lo = df["low"].values.astype(float)
    n = len(df)
    pnls = []
    bars_held = []
    i = 0
    while i < n - 2:
        s = sig_arr[i]
        if s == 0:
            i += 1; continue
        entry = cl[i]
        tp_d = tp_arr[i]; sl_d = sl_arr[i]
        end = min(n - 1, i + h)
        ex = end
        raw_pnl = (cl[end] - entry) if s == 1 else (entry - cl[end])
        for j in range(i + 1, end + 1):
            if s == 1:
                if lo[j] <= entry - sl_d: raw_pnl = -sl_d; ex = j; break
                if hi[j] >= entry + tp_d: raw_pnl =  tp_d; ex = j; break
            else:
                if hi[j] >= entry + sl_d: raw_pnl = -sl_d; ex = j; break
                if lo[j] <= entry - tp_d: raw_pnl =  tp_d; ex = j; break
        pnls.append(raw_pnl - friction)
        bars_held.append(ex - i)
        i = ex + 1

    if not pnls:
        return dict(trades=0, wins=0, wr=0.0, pnl=0.0, pf=0.0, dd=0.0, avg_w=0.0, avg_l=0.0, avg_hold=0.0)
    a = np.array(pnls)
    eq = np.cumsum(a)
    pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    dd = float(np.max(np.maximum(0.0, pk - eq)))
    gp = float(a[a > 0].sum()); gl = float(-a[a < 0].sum())
    return dict(
        trades=len(a), wins=int((a > 0).sum()), wr=100.0 * float((a > 0).mean()),
        pnl=float(a.sum()), pf=gp / gl if gl > 1e-9 else 99.0, dd=dd,
        avg_w=float(a[a > 0].mean()) if (a > 0).any() else 0.0,
        avg_l=float(a[a <= 0].mean()) if (a <= 0).any() else 0.0,
        avg_hold=float(np.mean(bars_held)),
    )

# ---------------------------------------------------------------------------
# PART 1: PHYSICS & EXCURSION REGIME DIAGNOSTICS (2023 vs 2025 vs OOS vs NOV)
# ---------------------------------------------------------------------------
print("\n" + "=" * 95)
print("PART 1: GOLD VOLATILITY REGIME & BARRIER PHYSICS (M15 vs M5, TRAIN vs OOS vs NOV 2-11)")
print("=" * 95)

def regime_stats(df, label, tp, sl, h, step_mins=15):
    hi = df["high"].values; lo = df["low"].values; cl = df["close"].values; op = df["open"].values
    atr = df["ATR_14_Abs"].values
    rng = hi - lo
    up_w = hi - np.maximum(op, cl)
    lo_w = np.minimum(op, cl) - lo
    max_w = np.maximum(up_w, lo_w)
    spread_pct = 100.0 * np.median(FRICTION / np.maximum(atr, 0.05))
    _, _, _, _, _, bw, sw = build_labels_fixed_or_atr(df, h, tp_val=tp, sl_val=sl)
    # Also compute both-hit vs single-hit
    clean_b = (bw & ~sw).mean() * 100
    clean_s = (sw & ~bw).mean() * 100
    both_b  = bw.mean() * 100
    both_s  = sw.mean() * 100
    no_hit  = (~bw & ~sw).mean() * 100
    days = (df.index[-1] - df.index[0]).total_seconds() / 86400.0
    print(f"  {label:30s} | Bars={len(df):6d} ({days:5.1f}d) | PriceMed=${np.median(cl):7.1f} | "
          f"ATR14Med=${np.median(atr):5.2f} (p90=${np.percentile(atr,90):5.2f}) | "
          f"MaxWickMed=${np.median(max_w):4.2f} | Cost/ATR={spread_pct:4.1f}% | "
          f"H{h}({h*step_mins:3d}m) TP/SL={tp:.1f}/{sl:.1f}: Buy={both_b:4.1f}% Sell={both_s:4.1f}% PureB/S={clean_b:4.1f}/{clean_s:4.1f}% Hold={no_hit:4.1f}%")

m15_23_24 = df_m15_feat[df_m15_feat.index < "2025-10-21"]
m15_25_26 = df_m15_feat[(df_m15_feat.index >= "2025-10-21") & (df_m15_feat.index < oos_start_ts)]
m15_oos   = df_m15_feat[df_m15_feat.index >= oos_start_ts]
m15_nov   = df_m15_feat[df_m15_feat.index >= "2026-11-02"]

print("--- M15 REGIMES ($8.50/$6.50, H=48 bars = 12h) ---")
regime_stats(m15_23_24, "M15 Train 2023-2025", 8.5, 6.5, 48, 15)
regime_stats(m15_25_26, "M15 Train 2025-Aug26", 8.5, 6.5, 48, 15)
regime_stats(m15_oos,   "M15 Sealed OOS Aug27-Nov11", 8.5, 6.5, 48, 15)
regime_stats(m15_nov,   "M15 Recent Nov 2-11", 8.5, 6.5, 48, 15)
regime_stats(m15_oos,   "M15 OOS H5 (75m!) $8.5/$6.5", 8.5, 6.5, 5, 15)
regime_stats(m15_oos,   "M15 OOS H16 (4h) $8.5/$6.5", 8.5, 6.5, 16, 15)

m5_tr  = df_m5_feat[(df_m5_feat.index >= "2025-10-21") & (df_m5_feat.index < oos_start_ts)]
m5_oos = df_m5_feat[df_m5_feat.index >= oos_start_ts]
m5_nov = df_m5_feat[df_m5_feat.index >= "2026-11-02"]
print("\n--- M5 REGIMES (25m / 2h / 4h / 12h across different TP/SL) ---")
regime_stats(m5_tr,  "M5 Train 2025-Aug26 $8.5/$6.5", 8.5, 6.5, 144, 5)
regime_stats(m5_oos, "M5 OOS H144(12h) $8.5/$6.5",    8.5, 6.5, 144, 5)
regime_stats(m5_oos, "M5 OOS H48 (4h)  $8.5/$6.5",    8.5, 6.5, 48, 5)
regime_stats(m5_oos, "M5 OOS H24 (2h)  $5.5/$4.0",    5.5, 4.0, 24, 5)
regime_stats(m5_oos, "M5 OOS H12 (1h)  $4.5/$3.5",    4.5, 3.5, 12, 5)
regime_stats(m5_oos, "M5 OOS H6  (30m) $4.5/$3.5",    4.5, 3.5, 6, 5)
regime_stats(m5_nov, "M5 Nov2-11 (2h) $5.5/$4.0",     5.5, 4.0, 24, 5)

# ---------------------------------------------------------------------------
# PART 2: CAUSAL MODEL EXPERIMENTS (PROPER PURGED 5-FOLD CV -> OOS -> 4-FOLD WFA)
# ---------------------------------------------------------------------------
P_SFT = dict(objective="multiclass", num_class=3, n_estimators=360, learning_rate=0.018,
             max_depth=4, num_leaves=12, min_child_samples=120, subsample=0.75, subsample_freq=1,
             colsample_bytree=0.55, reg_alpha=2.0, reg_lambda=10.0, min_split_gain=0.02, n_jobs=-1, verbose=-1)
P_MED = dict(objective="multiclass", num_class=3, n_estimators=450, learning_rate=0.025,
             max_depth=6, num_leaves=28, min_child_samples=55, subsample=0.80, subsample_freq=1,
             colsample_bytree=0.65, reg_alpha=0.8, reg_lambda=4.0, min_split_gain=0.005, n_jobs=-1, verbose=-1)
P_BIN = dict(objective="binary", n_estimators=420, learning_rate=0.022,
             max_depth=5, num_leaves=20, min_child_samples=60, subsample=0.80, subsample_freq=1,
             colsample_bytree=0.65, reg_alpha=1.0, reg_lambda=5.0, min_split_gain=0.005, n_jobs=-1, verbose=-1)

def get_purged_cv_probs_multiclass(X_tr, y_tr, params, purge_bars, sample_weight=None, seeds=SEEDS3):
    n = len(X_tr)
    fs = n // N_SPLITS
    oof = np.full((n, 3), np.nan)
    for k in range(N_SPLITS):
        s = k * fs; e = (k + 1) * fs if k < N_SPLITS - 1 else n
        tr_idx = [j for j in range(n) if j < max(0, s - purge_bars) or j >= min(n, e + purge_bars)]
        p_sum = np.zeros((e - s, 3))
        w = sample_weight[tr_idx] if sample_weight is not None else None
        for sd in seeds:
            m = LGBMClassifier(**params, random_state=sd)
            m.fit(X_tr[tr_idx], y_tr[tr_idx], sample_weight=w)
            p_sum += m.predict_proba(X_tr[s:e])
        oof[s:e] = p_sum / len(seeds)
    # Fit full model on all train
    full_w = sample_weight if sample_weight is not None else None
    mods = [LGBMClassifier(**params, random_state=sd).fit(X_tr, y_tr, sample_weight=full_w) for sd in seeds]
    return oof, mods

def run_gate_policies(df_tr, oof_p, tp_tr, sl_tr, df_oos, oos_p, tp_oos, sl_oos, h, label_prefix, oos_days):
    """Evaluate multiple probability / margin / EV decision policies strictly learned on OOF probs."""
    rows = []
    # Policy A: Raw Threshold
    for th in [0.46, 0.48, 0.50, 0.525, 0.545]:
        sig_tr = np.where((oof_p[:, 1] >= th) & (oof_p[:, 1] > oof_p[:, 2]), 1,
                 np.where((oof_p[:, 2] >= th) & (oof_p[:, 2] > oof_p[:, 1]), -1, 0))
        sig_oo = np.where((oos_p[:, 1] >= th) & (oos_p[:, 1] > oos_p[:, 2]), 1,
                 np.where((oos_p[:, 2] >= th) & (oos_p[:, 2] > oos_p[:, 1]), -1, 0))
        r_tr = eval_signals(df_tr, sig_tr, h, tp_tr, sl_tr)
        r_oo = eval_signals(df_oos, sig_oo, h, tp_oos, sl_oos)
        rows.append((f"{label_prefix} Raw>={th:.3f}", r_tr, r_oo, oos_days))

    # Policy B: Directional Margin (p_dir - p_opp >= margin) & Activity (p_buy + p_sell >= amin)
    for m_min, a_min in [(0.18, 0.65), (0.22, 0.68), (0.26, 0.72), (0.30, 0.75)]:
        act_tr = oof_p[:, 1] + oof_p[:, 2]
        dif_tr = oof_p[:, 1] - oof_p[:, 2]
        sig_tr = np.where((act_tr >= a_min) & (dif_tr >= m_min), 1,
                 np.where((act_tr >= a_min) & (-dif_tr >= m_min), -1, 0))
        act_oo = oos_p[:, 1] + oos_p[:, 2]
        dif_oo = oos_p[:, 1] - oos_p[:, 2]
        sig_oo = np.where((act_oo >= a_min) & (dif_oo >= m_min), 1,
                 np.where((act_oo >= a_min) & (-dif_oo >= m_min), -1, 0))
        r_tr = eval_signals(df_tr, sig_tr, h, tp_tr, sl_tr)
        r_oo = eval_signals(df_oos, sig_oo, h, tp_oos, sl_oos)
        rows.append((f"{label_prefix} Marg>={m_min:.2f}/A>={a_min:.2f}", r_tr, r_oo, oos_days))

    # Policy C: Directional Score (p_dir - 0.5 * p_opp) balancing margin over timeout/hold
    score_b_tr = oof_p[:, 1] - 0.5 * oof_p[:, 2]
    score_s_tr = oof_p[:, 2] - 0.5 * oof_p[:, 1]
    score_b_oo = oos_p[:, 1] - 0.5 * oos_p[:, 2]
    score_s_oo = oos_p[:, 2] - 0.5 * oos_p[:, 1]
    for s_min in [0.22, 0.26, 0.30, 0.34, 0.38]:
        sig_tr = np.where((score_b_tr >= s_min) & (score_b_tr > score_s_tr), 1,
                 np.where((score_s_tr >= s_min) & (score_s_tr > score_b_tr), -1, 0))
        sig_oo = np.where((score_b_oo >= s_min) & (score_b_oo > score_s_oo), 1,
                 np.where((score_s_oo >= s_min) & (score_s_oo > score_b_oo), -1, 0))
        r_tr = eval_signals(df_tr, sig_tr, h, tp_tr, sl_tr)
        r_oo = eval_signals(df_oos, sig_oo, h, tp_oos, sl_oos)
        rows.append((f"{label_prefix} DirSc>={s_min:.2f}", r_tr, r_oo, oos_days))
    return rows

def print_frontier(rows, title):
    print("\n" + "=" * 115)
    print(title)
    print("=" * 115)
    print(f"{'Configuration':38s} | {'TR Tr':>5s} {'WR%':>5s} {'PnL$':>8s} {'PF':>4s} | "
          f"{'OOS Tr':>6s} {'100trETA':>8s} {'WR%':>5s} {'PnL$':>8s} {'PF':>4s} {'DD$':>6s} {'AvgW/L':>11s}")
    print("-" * 115)
    for name, tr, oo, days in rows:
        # Show rows that have >= 15 OOS trades or good CV
        eta = f"{(100.0 / max(oo['trades'], 0.1)) * days / 7.0:5.1f}w" if oo["trades"] > 0 else "  inf "
        awl = f"+{oo['avg_w']:.1f}/{oo['avg_l']:.1f}" if oo["trades"] > 0 else "-"
        print(f"{name:38s} | {tr['trades']:5d} {tr['wr']:5.1f} {tr['pnl']:+8.1f} {tr['pf']:4.2f} | "
              f"{oo['trades']:6d} {eta:>8s} {oo['wr']:5.1f} {oo['pnl']:+8.2f} {oo['pf']:4.2f} {oo['dd']:6.1f} {awl:>11s}")

oos_days = (df_m15_feat.index[-1] - oos_start_ts).total_seconds() / 86400.0

# ---------------------------------------------------------------------------
# EXPERIMENT A: M15_25k vs M15_75k (Does 3.4x History + Recency Weights + Medium Capacity Unlock Frequency & WR?)
# ---------------------------------------------------------------------------
m15_buf_idx = df_m15_feat.index.get_indexer([oos_start_ts], method="bfill")[0]
df_m15_oo = df_m15_feat.iloc[m15_buf_idx:].copy()
df_m15_75_tr = df_m15_feat.iloc[: m15_buf_idx - 96].copy()
df_m15_25_tr = df_m15_75_tr[df_m15_75_tr.index >= "2025-10-21"].copy()

X_m15_oo = df_m15_oo[M15_FEATS].values.astype(float)
_, tp_m15_oo, sl_m15_oo, _, _, _, _ = build_labels_fixed_or_atr(df_m15_oo, 48, 8.50, 6.50)

all_exp_a = []
for ds_name, df_tr_cur, p_cfg, use_recency in [
    ("M15_25k_SFT", df_m15_25_tr, P_SFT, False),
    ("M15_25k_MED", df_m15_25_tr, P_MED, False),
    ("M15_75k_SFT", df_m15_75_tr, P_SFT, False),
    ("M15_75k_MED", df_m15_75_tr, P_MED, False),
    ("M15_75k_MED_Recency", df_m15_75_tr, P_MED, True),
]:
    y_tr, tp_tr, sl_tr, _, _, _, _ = build_labels_fixed_or_atr(df_tr_cur, 48, 8.50, 6.50)
    sw = None
    if use_recency:
        days_ago = (df_tr_cur.index[-1] - df_tr_cur.index).total_seconds() / 86400.0
        sw = np.exp(-np.log(2.0) * days_ago / 180.0)  # 180-day half-life
    oof, mods = get_purged_cv_probs_multiclass(df_tr_cur[M15_FEATS].values.astype(float), y_tr, p_cfg, purge_bars=96, sample_weight=sw)
    oos_p = sum(m.predict_proba(X_m15_oo) for m in mods) / len(mods)
    rows = run_gate_policies(df_tr_cur, oof, tp_tr, sl_tr, df_m15_oo, oos_p, tp_m15_oo, sl_m15_oo, 48, ds_name, oos_days)
    all_exp_a.extend(rows)

print_frontier(all_exp_a, f"EXP A: M15_25k vs M15_75k (3-Year) | OOS={oos_days:.1f}d ({oos_start_ts} -> {df_m15_oo.index[-1]})")

# ---------------------------------------------------------------------------
# EXPERIMENT B: M15 ATR-ADAPTIVE & CLEAN-MAE LABELING (Addressing 68% "Kejilat SL lalu ke TP")
# ---------------------------------------------------------------------------
all_exp_b = []
for cfg_name, h_b, tp_v, sl_v, atp, asl, mae_r, d_use in [
    ("M15_75k_ATR_1.8_1.1_H48", 48, 8.5, 6.5, 1.8, 1.1, None, df_m15_75_tr),
    ("M15_75k_ATR_2.0_1.3_H48", 48, 8.5, 6.5, 2.0, 1.3, None, df_m15_75_tr),
    ("M15_75k_Fix10.5_8.0_H64", 64, 10.5, 8.0, None, None, None, df_m15_75_tr),
    ("M15_75k_CleanMAE60_H48",  48, 8.5, 6.5, None, None, 0.60, df_m15_75_tr),
    ("M15_25k_CleanMAE60_H48",  48, 8.5, 6.5, None, None, 0.60, df_m15_25_tr),
]:
    y_tr, tp_tr, sl_tr, _, _, _, _ = build_labels_fixed_or_atr(d_use, h_b, tp_v, sl_v, atp, asl, mae_r)
    _, tp_oo, sl_oo, _, _, _, _ = build_labels_fixed_or_atr(df_m15_oo, h_b, tp_v, sl_v, atp, asl, None)
    days_ago = (d_use.index[-1] - d_use.index).total_seconds() / 86400.0
    sw = np.exp(-np.log(2.0) * days_ago / 180.0) if len(d_use) > 40000 else None
    oof, mods = get_purged_cv_probs_multiclass(d_use[M15_FEATS].values.astype(float), y_tr, P_MED, purge_bars=h_b * 2, sample_weight=sw)
    oos_p = sum(m.predict_proba(X_m15_oo) for m in mods) / len(mods)
    rows = run_gate_policies(d_use, oof, tp_tr, sl_tr, df_m15_oo, oos_p, tp_oo, sl_oo, h_b, cfg_name, oos_days)
    all_exp_b.extend(rows)

print_frontier(all_exp_b, "EXP B: M15 ATR-ADAPTIVE, WIDER $10.5/$8.0 & CLEAN-MAE ANTI-SWEEP LABELING")

# ---------------------------------------------------------------------------
# EXPERIMENT C: M5 HIGH-FREQUENCY CAUSAL SCALPING (+ Causal M15+H1+H4+DXY+Macro!)
# ---------------------------------------------------------------------------
m5_oos_idx = df_m5_feat.index.get_indexer([oos_start_ts], method="bfill")[0]
df_m5_oo = df_m5_feat.iloc[m5_oos_idx:].copy()
df_m5_tr = df_m5_feat.iloc[: m5_oos_idx - 288].copy()
X_m5_tr = df_m5_tr[M5_FEATS].values.astype(float)
X_m5_oo = df_m5_oo[M5_FEATS].values.astype(float)

all_exp_c = []
for cfg_name, h_b, tp_v, sl_v, atp, asl, p_cfg in [
    ("M5_Fix8.5_6.5_H96(8h)_MED",   96, 8.5, 6.5, None, None, P_MED),
    ("M5_Fix5.5_4.0_H36(3h)_MED",   36, 5.5, 4.0, None, None, P_MED),
    ("M5_Fix4.5_3.2_H24(2h)_MED",   24, 4.5, 3.2, None, None, P_MED),
    ("M5_ATR_1.8_1.1_H36_MED",      36, 5.5, 4.0, 1.8, 1.1, P_MED),
    ("M5_Fix8.5_6.5_H96(8h)_SFT",   96, 8.5, 6.5, None, None, P_SFT),
]:
    y_tr, tp_tr, sl_tr, _, _, _, _ = build_labels_fixed_or_atr(df_m5_tr, h_b, tp_v, sl_v, atp, asl)
    _, tp_oo, sl_oo, _, _, _, _ = build_labels_fixed_or_atr(df_m5_oo, h_b, tp_v, sl_v, atp, asl)
    oof, mods = get_purged_cv_probs_multiclass(X_m5_tr, y_tr, p_cfg, purge_bars=h_b * 2)
    oos_p = sum(m.predict_proba(X_m5_oo) for m in mods) / len(mods)
    rows = run_gate_policies(df_m5_tr, oof, tp_tr, sl_tr, df_m5_oo, oos_p, tp_oo, sl_oo, h_b, cfg_name, oos_days)
    all_exp_c.extend(rows)

print_frontier(all_exp_c, f"EXP C: M5 CAUSAL SCALPING (+M15+H1+H4+DXY) ON IDENTICAL OOS ({oos_days:.1f}d)")

# ---------------------------------------------------------------------------
# EXPERIMENT D: LOPEZ DE PRADO CUSUM EVENT FILTER + META-LABELING (M15 & M5)
# ---------------------------------------------------------------------------
def cusum_events(df, k_atr=1.2):
    """Strictly causal Symmetric CUSUM filter triggered on ATR-scaled price changes."""
    cl = df["close"].values.astype(float)
    atr = df["ATR_14_Abs"].values.astype(float)
    n = len(cl)
    events = np.zeros(n, dtype=bool)
    s_pos = 0.0; s_neg = 0.0
    for i in range(1, n):
        th = max(atr[i] * k_atr, 1.5)
        diff = cl[i] - cl[i - 1]
        s_pos = max(0.0, s_pos + diff)
        s_neg = min(0.0, s_neg + diff)
        if s_pos > th:
            s_pos = 0.0; events[i] = True
        elif s_neg < -th:
            s_neg = 0.0; events[i] = True
    return events

print("\n" + "=" * 95)
print("EXP D: LOPEZ DE PRADO CUSUM + TWO-STAGE META-LABELING (CAUSAL DIRECTION + BINARY QUALITY GATE)")
print("=" * 95)

def run_meta_labeling(df_tr, df_oo, feats, h_b, tp_v, sl_v, name, k_atr=None):
    y3_tr, tp_tr, sl_tr, bo_tr, so_tr, bw_tr, sw_tr = build_labels_fixed_or_atr(df_tr, h_b, tp_v, sl_v)
    _,     tp_oo, sl_oo, _,     _,     _,     _     = build_labels_fixed_or_atr(df_oo, h_b, tp_v, sl_v)
    X_tr = df_tr[feats].values.astype(float)
    X_oo = df_oo[feats].values.astype(float)

    ev_tr = cusum_events(df_tr, k_atr) if k_atr else np.ones(len(df_tr), dtype=bool)
    ev_oo = cusum_events(df_oo, k_atr) if k_atr else np.ones(len(df_oo), dtype=bool)
    print(f"  {name}: Event bars Train={ev_tr.sum()}/{len(df_tr)} ({100*ev_tr.mean():.1f}%), OOS={ev_oo.sum()}/{len(df_oo)} ({100*ev_oo.mean():.1f}%)")

    # Stage 1: Primary directional probability from purged 5-fold CV
    oof_p3, dir_mods = get_purged_cv_probs_multiclass(X_tr, y3_tr, P_MED, purge_bars=h_b * 2)
    oos_p3 = sum(m.predict_proba(X_oo) for m in dir_mods) / len(dir_mods)

    # Primary direction = argmax(p_buy, p_sell) when ev is True and directional edge >= min_diff
    for min_diff in [0.04, 0.08, 0.14]:
        pdir_tr = np.where((ev_tr) & (oof_p3[:, 1] - oof_p3[:, 2] >= min_diff), 1,
                  np.where((ev_tr) & (oof_p3[:, 2] - oof_p3[:, 1] >= min_diff), -1, 0))
        pdir_oo = np.where((ev_oo) & (oos_p3[:, 1] - oos_p3[:, 2] >= min_diff), 1,
                  np.where((ev_oo) & (oos_p3[:, 2] - oos_p3[:, 1] >= min_diff), -1, 0))

        # Meta label: 1 if chosen side strictly hit TP before SL & before timeout!
        ym_tr = np.where(pdir_tr == 1, bw_tr.astype(int), np.where(pdir_tr == -1, sw_tr.astype(int), 0))
        act_mask_tr = (pdir_tr != 0)
        # Augment meta features with primary probs & confidence spread
        X_m_tr = np.column_stack([X_tr, oof_p3, np.abs(oof_p3[:, 1] - oof_p3[:, 2]), (pdir_tr == 1).astype(float)])
        X_m_oo = np.column_stack([X_oo, oos_p3, np.abs(oos_p3[:, 1] - oos_p3[:, 2]), (pdir_oo == 1).astype(float)])

        n = len(X_m_tr); fs = n // N_SPLITS
        oof_pm = np.zeros(n)
        for k in range(N_SPLITS):
            s = k * fs; e = (k + 1) * fs if k < N_SPLITS - 1 else n
            tr_i = [j for j in range(n) if (j < max(0, s - h_b * 2) or j >= min(n, e + h_b * 2)) and act_mask_tr[j]]
            if len(tr_i) < 100 or ym_tr[tr_i].sum() < 20: continue
            p_acc = np.zeros(e - s)
            for sd in SEEDS3:
                mm = LGBMClassifier(**P_BIN, random_state=sd).fit(X_m_tr[tr_i], ym_tr[tr_i])
                p_acc += mm.predict_proba(X_m_tr[s:e])[:, 1]
            oof_pm[s:e] = p_acc / len(SEEDS3)

        act_all = np.where(act_mask_tr)[0]
        m_mods = [LGBMClassifier(**P_BIN, random_state=sd).fit(X_m_tr[act_all], ym_tr[act_all]) for sd in SEEDS3]
        oos_pm = sum(m.predict_proba(X_m_oo)[:, 1] for m in m_mods) / len(m_mods)

        for pm_th in [0.52, 0.56, 0.60, 0.64]:
            sig_tr = np.where((pdir_tr != 0) & (oof_pm >= pm_th), pdir_tr, 0)
            sig_oo = np.where((pdir_oo != 0) & (oos_pm >= pm_th), pdir_oo, 0)
            r_tr = eval_signals(df_tr, sig_tr, h_b, tp_tr, sl_tr)
            r_oo = eval_signals(df_oo, sig_oo, h_b, tp_oo, sl_oo)
            if r_tr["trades"] >= 50 or r_oo["trades"] >= 15:
                eta = f"{(100.0 / max(r_oo['trades'], 0.1)) * oos_days / 7.0:5.1f}w" if r_oo["trades"] > 0 else "  inf "
                print(f"    {name} d>={min_diff:.2f} meta>={pm_th:.2f} | "
                      f"TR:{r_tr['trades']:4d}tr WR={r_tr['wr']:4.1f}% {r_tr['pnl']:+7.1f} | "
                      f"OOS:{r_oo['trades']:4d}tr ({eta}) WR={r_oo['wr']:4.1f}% PnL={r_oo['pnl']:+7.2f} PF={r_oo['pf']:.2f} DD={r_oo['dd']:.1f}")

run_meta_labeling(df_m15_75_tr, df_m15_oo, M15_FEATS, 48, 8.5, 6.5, "M15_75k_CUSUM1.0", k_atr=1.0)
run_meta_labeling(df_m15_75_tr, df_m15_oo, M15_FEATS, 48, 8.5, 6.5, "M15_75k_AllBar",   k_atr=None)
run_meta_labeling(df_m5_tr,     df_m5_oo,  M5_FEATS,  36, 5.5, 4.0, "M5_CUSUM1.0_5.5/4", k_atr=1.0)
run_meta_labeling(df_m5_tr,     df_m5_oo,  M5_FEATS,  96, 8.5, 6.5, "M5_CUSUM1.2_8.5/6.5", k_atr=1.2)

print(f"\nSuite 1 completed cleanly in {time.time()-t0:.1f}s.")
