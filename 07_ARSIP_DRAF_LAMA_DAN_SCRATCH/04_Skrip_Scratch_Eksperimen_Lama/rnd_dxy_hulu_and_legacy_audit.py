# -*- coding: utf-8 -*-
"""
Combined Final R&D Audit & Upgrade Pipeline (Points 1-6):
  Module 1 (Point 1): Exact TP/SL USD breakdown on Normal vs Reverse A vs Reverse B
  Module 2 (Point 6): Forensic Causal Audit of legacy 44F/50F & 54F (PRO-54F-CAUSAL-CLEAN)
  Module 3 (Point 5): Upgraded Causal DXY Engineering + Purged-CV Ablation (No-DXY vs Old-DXY vs NewDXY)
  Module 4 (Point 2): Upstream "Hulu" Intelligence Upgrade across R:R 1:1.0, 1:1.25, 1:1.5, 1:2.0
                      (Horizon tuning, High-Margin/Prob selectivity, Extra Causal Interactions, & Purged OOF Meta-Filter)
  Module 5 (Points 3-4): Full 5-Stability-Test Showdown + 7-Day MT5 Replay on all top finalists.
Saves complete structured JSON -> scratch/rnd_dxy_hulu_legacy.json
"""
import os, sys, json, time, warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE)

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from itertools import combinations
from lightgbm import LGBMClassifier
from xgboost import XGBClassifier
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score, log_loss

import ref25_ref26_engine as eng
import causal_clean_features as ccf

t0 = time.time()
np.random.seed(42)

# ==============================================================================
# 1. LOAD MT5 DATA (IDENTICAL SPLIT TO PRIOR BENCHMARKS)
# ==============================================================================
assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
df_m15_raw = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 80000))
df_h1_raw  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1,  0, 48000))
df_h4_raw  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4,  0, 15000))
df_d1_raw  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_D1,  0,  3000))
df_dxy_m15 = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_M15, 0, 80000))
df_dxy_h1  = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_H1,  0, 48000))
df_dxy_h4  = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_H4,  0, 15000))
mt5.shutdown()

df_m15 = df_m15_raw[df_m15_raw.index <= df_m15_raw.index[-2]].copy()
df_m15 = df_m15[df_m15.index >= max(df_m15.index[0], df_dxy_m15.index[0])]
dxy_al = pd.merge_asof(
    pd.DataFrame({"time": df_m15.index}).sort_values("time"),
    df_dxy_m15.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

b_all, fcols94, _, _, atr_all = eng.extract_ref25_ref26_features(df_m15, df_h1=df_h1_raw, df_h4=df_h4_raw, df_dxy=dxy_al)
mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
b = b_all.iloc[mid24_i:].copy()
atr_u = atr_all[mid24_i:]
n_total = len(b)
oo_i = n_total - 5000
tr_oos = np.arange(0, oo_i - 96)
te_oos = np.arange(oo_i, n_total)
df_oos = b.iloc[te_oos]
cl_all = b["close"].values.astype(float)
hi_all = b["high"].values.astype(float)
lo_all = b["low"].values.astype(float)
gk_all = b["GK_Vol_Ratio"].values
gk_oos = gk_all[te_oos]

OLD_DXY_FEATS = [c for c in fcols94 if "DXY" in c and not c.startswith("Macro_")]
NON_DXY_85    = [c for c in fcols94 if c not in OLD_DXY_FEATS]
print(f"Dataset: {n_total} bars ({b.index[0]} -> {b.index[-1]}) | OOS={len(te_oos)} bars (~2.55 bln) | Non-DXY={len(NON_DXY_85)}F, Old-DXY={len(OLD_DXY_FEATS)}F")

# ==============================================================================
# SHARED HELPERS
# ==============================================================================
sw_lo8 = b["low"].rolling(8, min_periods=1).min().values
sw_hi8 = b["high"].rolling(8, min_periods=1).max().values

def build_zone_sl(sl_cap_atr=1.50, sl_floor_atr=0.75, min_usd=2.5, max_usd=None, max_pct=None):
    upper = sl_cap_atr * atr_u
    if max_usd is not None:
        upper = np.minimum(upper, max_usd)
    if max_pct is not None:
        upper = np.minimum(upper, max_pct * cl_all)
    lower = np.maximum(sl_floor_atr * atr_u, min_usd)
    upper = np.maximum(upper, lower)
    zb = np.clip((cl_all - sw_lo8) + 0.30 * atr_u, lower, upper)
    zs = np.clip((sw_hi8 - cl_all) + 0.30 * atr_u, lower, upper)
    return zb, zs

def build_labels(zb, zs, rr=2.0, h=48):
    tb = np.maximum(zb * rr, 0.75 * rr * atr_u) if rr < 1.5 else np.maximum(zb * rr, 1.0 * atr_u)
    ts = np.maximum(zs * rr, 0.75 * rr * atr_u) if rr < 1.5 else np.maximum(zs * rr, 1.0 * atr_u)
    y3 = np.zeros(n_total, dtype=int)
    for i in range(n_total - h):
        c0 = cl_all[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
        for k in range(1, h + 1):
            if lo_all[i + k] <= c0 - zb[i]: bh = -1; bk = k; break
            if hi_all[i + k] >= c0 + tb[i]: bh =  1; bk = k; break
        for k in range(1, h + 1):
            if hi_all[i + k] >= c0 + zs[i]: sh = -1; sk = k; break
            if lo_all[i + k] <= c0 - ts[i]: sh =  1; sk = k; break
        if bh == 1 and sh != 1: y3[i] = 1
        elif sh == 1 and bh != 1: y3[i] = 2
        elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2
    return y3, tb, zb, ts, zs

def run_trades(df_s, sig, tp, sl, h=None):
    c_ = df_s["close"].values; h_ = df_s["high"].values; l_ = df_s["low"].values
    raw = []; bars = []; sides = []; outcomes = []; tps_used = []; sls_used = []
    i = 0; n = len(c_)
    while i < n - 1:
        s = int(sig[i])
        if s == 0: i += 1; continue
        en = c_[i]; td = float(tp[i]); sd = float(sl[i])
        end = (n - 1) if h is None else min(n - 1, i + h)
        ex = end; rp = (c_[end] - en) if s == 1 else (en - c_[end]); out = "TM"
        for j in range(i + 1, end + 1):
            if s == 1:
                if l_[j] <= en - sd: rp = -sd; ex = j; out = "SL"; break
                if h_[j] >= en + td: rp =  td; ex = j; out = "TP"; break
            else:
                if h_[j] >= en + sd: rp = -sd; ex = j; out = "SL"; break
                if l_[j] <= en - td: rp =  td; ex = j; out = "TP"; break
        raw.append(rp); bars.append(i); sides.append("BUY" if s == 1 else "SELL"); outcomes.append(out)
        tps_used.append(td); sls_used.append(sd)
        i = ex + 1
    return np.array(raw, dtype=float), np.array(bars, dtype=int), sides, outcomes, np.array(tps_used, dtype=float), np.array(sls_used, dtype=float)

def summ(raw, friction=0.35):
    if len(raw) == 0:
        return dict(trades=0, win=0, loss=0, wr=0.0, pnl=0.0, pf=0.0, dd=0.0, tr_mo=0.0)
    a = raw - friction
    eq = np.cumsum(a)
    pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    w = int((a > 0).sum()); l = int((a <= 0).sum())
    ws = float(a[a > 0].sum()); ls = float(-a[a <= 0].sum())
    return dict(
        trades=int(len(a)), win=w, loss=l,
        wr=round(100.0 * w / len(a), 2),
        pnl=round(float(a.sum()), 2),
        pf=round(ws / ls if ls > 1e-9 else 99.0, 2),
        dd=round(float(np.max(np.maximum(0.0, pk - eq))), 2),
        tr_mo=round(len(a) / 2.55, 1),
    )

def mc_test(raw, friction=0.35, n_iter=10000):
    if len(raw) < 5:
        return dict(med=0.0, var95=0.0, prob=0.0, ror250=100.0)
    rng = np.random.default_rng(42)
    a = raw - friction; n = len(a)
    idx = rng.integers(0, n, size=(n_iter, n))
    smp = a[idx]; tot = smp.sum(axis=1); cum = np.cumsum(smp, axis=1)
    pks = np.maximum.accumulate(np.concatenate([np.zeros((n_iter, 1)), cum], axis=1), axis=1)[:, 1:]
    dds = np.max(np.maximum(0.0, pks - cum), axis=1)
    return dict(
        med=round(float(np.median(tot)), 2),
        var95=round(float(np.percentile(dds, 95)), 2),
        prob=round(100.0 * float((tot > 0).mean()), 2),
        ror250=round(100.0 * float((dds >= 250.0).mean()), 2),
    )

def regime_test(df_s, raw, bars_idx, friction=0.35):
    if len(raw) == 0: return {}
    ema50 = df_s["close"].ewm(span=50, adjust=False).mean().values
    slope = (ema50 - pd.Series(ema50).shift(12).fillna(ema50[0]).values) / np.maximum(df_s["close"].values, 1.0)
    h_ = df_s["high"]; l_ = df_s["low"]; pc = df_s["close"].shift(1)
    atr_s = pd.concat([h_ - l_, (h_ - pc).abs(), (l_ - pc).abs()], axis=1).max(axis=1).ewm(alpha=1.0/14.0, adjust=False).mean().values
    atr_m = float(np.median(atr_s))
    out = {}
    for rn in ["Bull", "Bear", "Chop"]:
        msk = np.zeros(len(bars_idx), dtype=bool)
        for k, bi in enumerate(bars_idx):
            slp = slope[bi]; atv = atr_s[bi]
            chp = (abs(slp) < 0.0010) or (atv < 0.85 * atr_m)
            if rn == "Chop": msk[k] = chp
            elif rn == "Bull": msk[k] = (not chp) and (slp >= 0.0010)
            else: msk[k] = (not chp) and (slp <= -0.0010)
        out[rn] = summ(raw[msk], friction)["pnl"]
    return out

def ml_metrics(y_true, p3):
    yp = np.argmax(p3, axis=1)
    msk = np.isin(y_true, [1, 2])
    yd = (y_true[msk] == 1).astype(int)
    pd_ = p3[msk, 1] / np.maximum(p3[msk, 1] + p3[msk, 2], 1e-9)
    return dict(
        acc=round(accuracy_score(y_true, yp) * 100, 2),
        f1=round(f1_score(y_true, yp, average="macro") * 100, 2),
        ovr_auc=round(roc_auc_score(y_true, p3, multi_class="ovr", average="macro"), 4),
        dir_auc=round(roc_auc_score(yd, pd_), 4),
        ll=round(log_loss(y_true, np.clip(p3, 1e-6, 1 - 1e-6)), 4),
    )

P_LGBM_M = dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025,
                max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1,
                colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)
P_XGB_M  = dict(objective="multi:softprob", num_class=3, n_estimators=180, learning_rate=0.03,
                max_depth=4, min_child_weight=50, subsample=0.8, colsample_bytree=0.6,
                reg_alpha=2.0, reg_lambda=6.0, tree_method="hist", n_jobs=-1, verbosity=0, random_state=42)
P_LGBM_BIN = dict(objective="binary", n_estimators=180, learning_rate=0.025, max_depth=4, num_leaves=14,
                  min_child_samples=50, subsample=0.8, subsample_freq=1, colsample_bytree=0.7,
                  reg_alpha=2.0, reg_lambda=6.0, n_jobs=-1, verbose=-1, random_state=42)
wf_splits = [
    (0, int(n_total * 0.45), int(n_total * 0.60)),
    (0, int(n_total * 0.60), int(n_total * 0.75)),
    (0, int(n_total * 0.75), int(n_total * 0.90)),
    (0, oo_i, n_total),
]

# ==============================================================================
# MODULE 1 (POIN 1): EXACT TP/SL USD BREAKDOWN FOR NORMAL VS REVERSE A VS REVERSE B
# ==============================================================================
print("\n" + "="*105)
print("MODULE 1 (POIN 1): EXACT TP & SL USD DISTANCES ON NORMAL vs REVERSE A vs REVERSE B")
print("="*105)
zb_base, zs_base = build_zone_sl(sl_cap_atr=1.50, sl_floor_atr=0.75, min_usd=2.5)
y3_base, tb_base, sb_base, ts_base, ss_base = build_labels(zb_base, zs_base, rr=2.0, h=48)
X94 = b[fcols94].values.astype(float)
clf_base = LGBMClassifier(**P_LGBM_M).fit(X94[tr_oos], y3_base[tr_oos])
p_base = clf_base.predict_proba(X94[te_oos])

def dist_stats(arr):
    if len(arr) == 0: return dict(mean=0, median=0, min=0, max=0)
    return dict(mean=round(float(np.mean(arr)), 2), median=round(float(np.median(arr)), 2),
                min=round(float(np.min(arr)), 2), max=round(float(np.max(arr)), 2))

mod1_res = {}
for tag, mg_r, gk_r in [("HighFreq_mg004", 0.04, 0.75), ("Champion_mg008", 0.08, 0.85)]:
    sg_norm = np.where((p_base[:, 1] - p_base[:, 2] >= mg_r) & (gk_oos >= gk_r), 1,
                       np.where((p_base[:, 2] - p_base[:, 1] >= mg_r) & (gk_oos >= gk_r), -1, 0))
    tp_n = np.where(sg_norm == 1, tb_base[te_oos], ts_base[te_oos])
    sl_n = np.where(sg_norm == 1, sb_base[te_oos], ss_base[te_oos])
    rw_n, _, sd_n, out_n, tpu_n, slu_n = run_trades(df_oos, sg_norm, tp_n, sl_n, h=None)

    sg_rev = -sg_norm
    tp_ra = np.where(sg_rev == 1, tb_base[te_oos], ts_base[te_oos])
    sl_ra = np.where(sg_rev == 1, sb_base[te_oos], ss_base[te_oos])
    rw_ra, _, sd_ra, _, tpu_ra, slu_ra = run_trades(df_oos, sg_rev, tp_ra, sl_ra, h=None)

    # Reverse B: A->B, B->A, AND Swap TP<->SL
    tp_rb = np.where(sg_norm == 1, sb_base[te_oos], ss_base[te_oos])
    sl_rb = np.where(sg_norm == 1, tb_base[te_oos], ts_base[te_oos])
    rw_rb, _, sd_rb, _, tpu_rb, slu_rb = run_trades(df_oos, sg_rev, tp_rb, sl_rb, h=None)

    mod1_res[tag] = {
        "normal": {**summ(rw_n, 0.35), "n_buy": sd_n.count("BUY"), "n_sell": sd_n.count("SELL"), "tp_usd": dist_stats(tpu_n), "sl_usd": dist_stats(slu_n)},
        "reverse_a_rr12": {**summ(rw_ra, 0.35), "n_buy": sd_ra.count("BUY"), "n_sell": sd_ra.count("SELL"), "tp_usd": dist_stats(tpu_ra), "sl_usd": dist_stats(slu_ra)},
        "reverse_b_swapped": {**summ(rw_rb, 0.35), "n_buy": sd_rb.count("BUY"), "n_sell": sd_rb.count("SELL"), "tp_usd": dist_stats(tpu_rb), "sl_usd": dist_stats(slu_rb)},
    }
    for k_, v_ in mod1_res[tag].items():
        print(f"  [{tag}] {k_:<18}: {v_['trades']:>3}tr ({v_['n_buy']}B/{v_['n_sell']}S | {v_['win']}W/{v_['loss']}L) WR={v_['wr']}% Net=${v_['pnl']:>+7.2f} PF={v_['pf']} | TP mean=${v_['tp_usd']['mean']} med=${v_['tp_usd']['median']} | SL mean=${v_['sl_usd']['mean']} med=${v_['sl_usd']['median']}")

# ==============================================================================
# MODULE 2 (POIN 6): FORENSIC CAUSAL AUDIT OF LEGACY 44F/50F & 54F CAUSAL CLEAN
# ==============================================================================
print("\n" + "="*105)
print("MODULE 2 (POIN 6): AUDIT FORENSIK MODEL LAMA 44F/50F & 54F CAUSAL CLEAN DI DATA MT5 TERKINI")
print("="*105)

def extract_legacy_50f(df_src, h1_src, h4_src, dxy_src, strict_causal=True):
    df = df_src[["open", "high", "low", "close", "tick_volume"]].copy()
    rng = (df["high"] - df["low"]) + 1e-6
    df["Body_Ratio"] = (df["close"] - df["open"]).abs() / rng
    df["Lower_Wick_Ratio"] = (df[["open", "close"]].min(axis=1) - df["low"]) / rng
    df["Upper_Wick_Ratio"] = (df["high"] - df[["open", "close"]].max(axis=1)) / rng
    df["FVG_Bull"] = (df["low"] > df["high"].shift(2)).astype(int)
    df["FVG_Bear"] = (df["high"] < df["low"].shift(2)).astype(int)
    df["Swing_High_20"] = df["high"].shift(1).rolling(20).max()
    df["Swing_Low_20"]  = df["low"].shift(1).rolling(20).min()
    df["Dist_Support"]    = (df["close"] - df["Swing_Low_20"]) / df["close"]
    df["Dist_Resistance"] = (df["Swing_High_20"] - df["close"]) / df["close"]
    df["BOS_Bull"] = (df["close"] > df["Swing_High_20"]).astype(int)
    df["BOS_Bear"] = (df["close"] < df["Swing_Low_20"]).astype(int)
    trend_slow = df["close"].pct_change(20)
    df["CHoCH_Bull"] = ((df["close"] > df["Swing_High_20"]) & (trend_slow < 0)).astype(int)
    df["CHoCH_Bear"] = ((df["close"] < df["Swing_Low_20"]) & (trend_slow > 0)).astype(int)
    df["Liquidity_Sweep_High"] = ((df["high"] > df["Swing_High_20"]) & (df["close"] < df["Swing_High_20"])).astype(int)
    df["Liquidity_Sweep_Low"]  = ((df["low"] < df["Swing_Low_20"]) & (df["close"] > df["Swing_Low_20"])).astype(int)
    is_bear_c = df["close"] < df["open"]; is_bull_c = df["close"] > df["open"]
    body_sz = (df["close"] - df["open"]).abs(); avg_body = body_sz.rolling(20).mean()
    imp_up = (df["close"] > df["open"]) & (body_sz > 1.5 * avg_body)
    imp_dn = (df["close"] < df["open"]) & (body_sz > 1.5 * avg_body)
    df["Order_Block_Bull"] = (is_bear_c.shift(2).fillna(False) & imp_up.fillna(False)).astype(int)
    df["Order_Block_Bear"] = (is_bull_c.shift(2).fillna(False) & imp_dn.fillna(False)).astype(int)
    roll_high = df["high"].rolling(100).max(); roll_low = df["low"].rolling(100).min()
    if strict_causal:
        roll_high = df["high"].shift(1).rolling(100).max(); roll_low = df["low"].shift(1).rolling(100).min()
    rr_ = (roll_high - roll_low) + 1e-6
    df["Fibo_Pos_100"] = (df["close"] - roll_low) / rr_
    df["Fibo_Dist_382"] = (df["close"] - (roll_high - rr_ * 0.382)) / df["close"]
    df["Fibo_Dist_500"] = (df["close"] - (roll_high - rr_ * 0.500)) / df["close"]
    df["Fibo_Dist_618"] = (df["close"] - (roll_high - rr_ * 0.618)) / df["close"]
    d15 = df["close"].diff()
    g15 = d15.where(d15 > 0, 0).rolling(14).mean(); l15 = (-d15.where(d15 < 0, 0)).rolling(14).mean()
    df["RSI_14"] = 100 - (100 / (1 + g15 / (l15 + 1e-6)))
    sma20 = df["close"].rolling(20).mean(); std20 = df["close"].rolling(20).std()
    df["BB_Bandwidth"] = (4 * std20) / (sma20 + 1e-9)
    df["BB_Pos"] = (df["close"] - (sma20 - 2 * std20)) / (4 * std20 + 1e-6)
    df["XAU_Return_1"] = df["close"].pct_change(1)
    df["XAU_Return_3"] = df["close"].pct_change(3)
    df["XAU_Return_5"] = df["close"].pct_change(5)
    if strict_causal:
        dxy_c = dxy_src["close"].shift(1).reindex(df.index, method="ffill").ffill()
    else:
        dxy_c = dxy_src["close"].reindex(df.index, method="ffill").bfill()
    df["DXY_Close"] = dxy_c
    df["DXY_Return_1"] = df["DXY_Close"].pct_change(1).fillna(0)
    df["DXY_Return_3"] = df["DXY_Close"].pct_change(3).fillna(0)
    df["DXY_Trend"] = (df["DXY_Close"] > df["DXY_Close"].rolling(20).mean()).astype(int)
    df["XAU_DXY_Ratio"] = df["close"] / (df["DXY_Close"] + 1e-6)
    df["XAU_DXY_Ratio_Return"] = df["XAU_DXY_Ratio"].pct_change(3).fillna(0)
    dom = df.index.day; wd = df.index.weekday
    df["Is_NFP_Week"]  = ((dom <= 7) & (wd == 4)).astype(int)
    df["Is_CPI_Day"]   = ((dom >= 10) & (dom <= 15)).astype(int)
    df["Is_FOMC_Week"] = ((dom >= 15) & (dom <= 22) & (wd == 2)).astype(int)
    h1c = h1_src["close"].shift(1)
    e50_1 = h1c.ewm(span=50, adjust=False).mean(); e200_1 = h1c.ewm(span=200, adjust=False).mean()
    h1df = pd.DataFrame({"Trend_H1_Bull": (h1c > e50_1).astype(int), "Trend_H1_Strong": (e50_1 > e200_1).astype(int),
                         "H1_Dist_EMA50": (h1c - e50_1) / (h1c + 1e-9)}, index=h1_src.index)
    h4c = h4_src["close"].shift(1)
    e50_4 = h4c.ewm(span=50, adjust=False).mean(); e200_4 = h4c.ewm(span=200, adjust=False).mean()
    h4df = pd.DataFrame({"Trend_H4_Bull": (h4c > e50_4).astype(int), "Trend_H4_Strong": (e50_4 > e200_4).astype(int),
                         "H4_Dist_EMA50": (h4c - e50_4) / (h4c + 1e-9)}, index=h4_src.index)
    for col in h1df.columns: df[col] = h1df[col].reindex(df.index, method="ffill").fillna(0)
    for col in h4df.columns: df[col] = h4df[col].reindex(df.index, method="ffill").fillna(0)
    ib = (df["close"] > df["open"]).astype(int); ir = (df["close"] < df["open"]).astype(int)
    df["Consecutive_Bull"] = ib.groupby((ib != ib.shift()).cumsum()).cumsum()
    df["Consecutive_Bear"] = ir.groupby((ir != ir.shift()).cumsum()).cumsum()
    hd = df["high"].diff(); ld = -df["low"].diff()
    pdm = np.where((hd > ld) & (hd > 0), hd, 0.0); mdm = np.where((ld > hd) & (ld > 0), ld, 0.0)
    tr = pd.concat([df["high"] - df["low"], (df["high"] - df["close"].shift()).abs(), (df["low"] - df["close"].shift()).abs()], axis=1).max(axis=1)
    atr14 = tr.rolling(14).mean() + 1e-6; df["ATR_14"] = atr14
    pdi = 100 * (pd.Series(pdm, index=df.index).rolling(14).mean() / atr14)
    mdi = 100 * (pd.Series(mdm, index=df.index).rolling(14).mean() / atr14)
    df["ADX_14"] = (100 * ((pdi - mdi).abs() / (pdi + mdi + 1e-6))).rolling(14).mean()
    df["Volume_Ratio"] = df["tick_volume"] / (df["tick_volume"].rolling(20).mean() + 1e-6)
    df["Zone_A_Bounce_Bull"] = ((df["Dist_Support"] <= 0.0015) & (df["Lower_Wick_Ratio"] >= 0.20)).astype(int)
    df["Zone_A_Bounce_Bear"] = ((df["Dist_Resistance"] <= 0.0015) & (df["Upper_Wick_Ratio"] >= 0.20)).astype(int)
    df["Zone_B_Prox_Bull"]   = ((df["Dist_Support"] <= 0.0040) & (df["Lower_Wick_Ratio"] >= 0.18)).astype(int)
    df["Zone_B_Prox_Bear"]   = ((df["Dist_Resistance"] <= 0.0040) & (df["Upper_Wick_Ratio"] >= 0.18)).astype(int)
    df["Zone_Clearance_Safe_Bull"] = (df["Dist_Resistance"] >= 0.0018).astype(int)
    df["Zone_Clearance_Safe_Bear"] = (df["Dist_Support"] >= 0.0018).astype(int)
    feats = [
        "Body_Ratio", "Lower_Wick_Ratio", "Upper_Wick_Ratio", "FVG_Bull", "FVG_Bear",
        "Dist_Support", "Dist_Resistance", "BOS_Bull", "BOS_Bear", "CHoCH_Bull", "CHoCH_Bear",
        "Liquidity_Sweep_High", "Liquidity_Sweep_Low", "Order_Block_Bull", "Order_Block_Bear",
        "Fibo_Pos_100", "Fibo_Dist_382", "Fibo_Dist_500", "Fibo_Dist_618",
        "RSI_14", "BB_Bandwidth", "BB_Pos", "XAU_Return_1", "XAU_Return_3", "XAU_Return_5",
        "DXY_Return_1", "DXY_Return_3", "DXY_Trend", "XAU_DXY_Ratio_Return",
        "Is_NFP_Week", "Is_CPI_Day", "Is_FOMC_Week",
        "Trend_H1_Bull", "Trend_H1_Strong", "H1_Dist_EMA50",
        "Trend_H4_Bull", "Trend_H4_Strong", "H4_Dist_EMA50",
        "Consecutive_Bull", "Consecutive_Bear",
        "ATR_14", "ADX_14", "Volume_Ratio", "Swing_High_20",
        "Zone_A_Bounce_Bull", "Zone_A_Bounce_Bear", "Zone_B_Prox_Bull", "Zone_B_Prox_Bear",
        "Zone_Clearance_Safe_Bull", "Zone_Clearance_Safe_Bear"
    ]
    return df, feats

# Extract 50F (exact + causal-drop-SwingHigh20) & 54F (exact causal_clean_features)
df50_orig, FEATS50 = extract_legacy_50f(df_m15, df_h1_raw, df_h4_raw, dxy_al, strict_causal=False)
df50_caus, _       = extract_legacy_50f(df_m15, df_h1_raw, df_h4_raw, dxy_al, strict_causal=True)
FEATS49_NORAW = [c for c in FEATS50 if c != "Swing_High_20"]

df54_raw = ccf.extract_54_causal_clean_features(df_m15, df_h1=df_h1_raw, df_h4=df_h4_raw, df_dxy=dxy_al, df_d1=df_d1_raw)
FEATS54 = [c for c in ccf.CLEAN_CAUSAL_FEATS if c in df54_raw.columns]

# Align everything identically on b.index!
df50_o_b = df50_orig.reindex(b.index).ffill().fillna(0.0)
df50_c_b = df50_caus.reindex(b.index).ffill().fillna(0.0)
df54_b   = df54_raw.reindex(b.index).ffill().fillna(0.0)

mod2_legacy = {}

# Test 1: 50F original binary Close.shift(-5) > Close (at fixed TP 8.5 / SL 6.5 AND at Scale-Inv ZoneSL RR 1:2)
y_bin_t5 = (b["close"].shift(-5) > b["close"]).fillna(False).astype(int).values
X50o = df50_o_b[FEATS50].values.astype(float)
clf_50bin = LGBMClassifier(n_estimators=600, learning_rate=0.02, num_leaves=31, subsample=0.8, colsample_bytree=0.8, random_state=42, verbose=-1, n_jobs=-1)
clf_50bin.fit(X50o[tr_oos], y_bin_t5[tr_oos])
p50 = clf_50bin.predict_proba(X50o[te_oos])[:, 1]
for th in [0.55, 0.58]:
    sg50 = np.where(p50 >= th, 1, np.where(p50 <= 1.0 - th, -1, 0))
    # Old fixed $8.50 / $6.50
    rw50_fix, _, _, _, _, _ = run_trades(df_oos, sg50, np.full(len(te_oos), 8.5), np.full(len(te_oos), 6.5), h=None)
    # Modern ZoneSL Scale-Inv
    rw50_zn, _, _, _, _, _  = run_trades(df_oos, sg50, np.where(sg50==1, tb_base[te_oos], ts_base[te_oos]), np.where(sg50==1, sb_base[te_oos], ss_base[te_oos]), h=None)
    mod2_legacy[f"50F_OrigBinT5_th{int(th*100)}_Fix8.5_6.5"] = summ(rw50_fix, 0.35)
    mod2_legacy[f"50F_OrigBinT5_th{int(th*100)}_ZoneSL_RR12"] = summ(rw50_zn, 0.35)
    print(f"  [Legacy 50F Orig Bin T+5 th={th:.2f}] Fix $8.5/$6.5: {summ(rw50_fix, 0.35)} | ZoneSL 1:2: {summ(rw50_zn, 0.35)}")

# Test 2: 50F / 49F Strictly Causal trained on clean Triple-Barrier labels (y3_base)
X50c = df50_c_b[FEATS49_NORAW].values.astype(float)
cl50c = LGBMClassifier(**P_LGBM_M).fit(X50c[tr_oos], y3_base[tr_oos])
p50c = cl50c.predict_proba(X50c[te_oos])
ml50c = ml_metrics(y3_base[te_oos], p50c)
sg50c = np.where((p50c[:, 1] - p50c[:, 2] >= 0.08) & (gk_oos >= 0.85), 1, np.where((p50c[:, 2] - p50c[:, 1] >= 0.08) & (gk_oos >= 0.85), -1, 0))
rw50c, _, _, _, _, _ = run_trades(df_oos, sg50c, np.where(sg50c==1, tb_base[te_oos], ts_base[te_oos]), np.where(sg50c==1, sb_base[te_oos], ss_base[te_oos]), h=None)
mod2_legacy["50F_CausalNoRaw_ZoneSL_RR12"] = {"ml": ml50c, "oos": summ(rw50c, 0.35)}
print(f"  [Legacy 49F Causal NoRaw + ZoneSL RR 1:2] DirAUC={ml50c['dir_auc']} OOS={summ(rw50c, 0.35)}")

# Test 3: 54F Clean Causal (REF-07 PRO-54F-CAUSAL-CLEAN)
# A) Original Fixed $8.50 / $6.50 H=8/48 label @ Conf >= 0.54 & 0.58
y3_fix85, _, _, _, _ = build_labels(np.full(n_total, 6.5), np.full(n_total, 6.5), rr=8.5/6.5, h=16)
X54 = df54_b[FEATS54].values.astype(float)
cl54_fix = LGBMClassifier(**P_LGBM_M).fit(X54[tr_oos], y3_fix85[tr_oos])
p54_fix = cl54_fix.predict_proba(X54[te_oos])
for th in [0.54, 0.58]:
    sg54f = np.where((p54_fix[:, 1] >= th) & (p54_fix[:, 1] > p54_fix[:, 2]), 1,
                     np.where((p54_fix[:, 2] >= th) & (p54_fix[:, 2] > p54_fix[:, 1]), -1, 0))
    rw54f, _, _, _, _, _ = run_trades(df_oos, sg54f, np.full(len(te_oos), 8.5), np.full(len(te_oos), 6.5), h=None)
    mod2_legacy[f"54F_Clean_Fix8.5_6.5_conf{int(th*100)}"] = summ(rw54f, 0.35)
    print(f"  [Legacy 54F CleanCausal Fix $8.5/$6.5 Conf>={th:.2f}] OOS={summ(rw54f, 0.35)}")

# B) Modern Fair Comparison: 54F Clean Causal trained on IDENTICAL Zone-SL RR 1:2 (y3_base)
cl54_zn = LGBMClassifier(**P_LGBM_M).fit(X54[tr_oos], y3_base[tr_oos])
p54_zn = cl54_zn.predict_proba(X54[te_oos])
ml54z = ml_metrics(y3_base[te_oos], p54_zn)
sg54z = np.where((p54_zn[:, 1] - p54_zn[:, 2] >= 0.08) & (gk_oos >= 0.85), 1, np.where((p54_zn[:, 2] - p54_zn[:, 1] >= 0.08) & (gk_oos >= 0.85), -1, 0))
rw54z, _, _, _, _, _ = run_trades(df_oos, sg54z, np.where(sg54z==1, tb_base[te_oos], ts_base[te_oos]), np.where(sg54z==1, sb_base[te_oos], ss_base[te_oos]), h=None)
mod2_legacy["54F_Clean_ZoneSL_RR12"] = {"ml": ml54z, "oos": summ(rw54z, 0.35)}
print(f"  [Legacy 54F CleanCausal + ZoneSL RR 1:2] DirAUC={ml54z['dir_auc']} OOS={summ(rw54z, 0.35)}")

# ==============================================================================
# MODULE 3 (POIN 5): UPGRADED CAUSAL DXY ENGINEERING + ABLATION
# ==============================================================================
print("\n" + "="*105)
print("MODULE 3 (POIN 5): ENGINEER UPGRADED CAUSAL DXY FEATURES & BENCHMARK vs NO-DXY / OLD-DXY")
print("="*105)

def build_upgraded_dxy_frame(df_b, dxy_m15_al, dxy_h1, dxy_h4):
    idx = df_b.index
    dc = dxy_m15_al["close"].reindex(idx, method="ffill").ffill().astype(float)
    dh = dxy_m15_al["high"].reindex(idx, method="ffill").ffill().astype(float)
    dl = dxy_m15_al["low"].reindex(idx, method="ffill").ffill().astype(float)
    dpc = dc.shift(1).fillna(dc)
    dtr = pd.concat([dh - dl, (dh - dpc).abs(), (dl - dpc).abs()], axis=1).max(axis=1)
    datr = dtr.ewm(alpha=1.0/14.0, adjust=False).mean() + 1e-6

    out = pd.DataFrame(index=idx)
    # 1-4: Proven positive structural DXY features retained from 94F
    for col in ["DXY_Struct_Bias", "DXY_Dist_Support", "DXY_Dist_Resistance", "DXY_RSI_14"]:
        out[col] = df_b[col].values

    # 5-6: Causal H1 & H4 DXY Trend Z-Scores (completed higher-timeframe bars shifted by 1)
    def htf_dxy_z(htf_df, name):
        hc = htf_df["close"].shift(1)
        hh = htf_df["high"].shift(1); hl = htf_df["low"].shift(1); hpc = hc.shift(1)
        htr = pd.concat([hh - hl, (hh - hpc).abs(), (hl - hpc).abs()], axis=1).max(axis=1)
        hatr = htr.ewm(alpha=1.0/14.0, adjust=False).mean() + 1e-6
        hema = hc.ewm(span=20, adjust=False).mean()
        hz = ((hc - hema) / hatr).fillna(0.0)
        ms = pd.merge_asof(
            pd.DataFrame({"time": idx}).sort_values("time"),
            pd.DataFrame({"dt": htf_df.index, name: hz.values}).sort_values("dt"),
            left_on="time", right_on="dt", direction="backward"
        ).set_index("time")[name]
        return ms.reindex(idx).fillna(0.0).values

    out["DXY_H1_Trend_Z"] = htf_dxy_z(dxy_h1, "DXY_H1_Trend_Z")
    out["DXY_H4_Trend_Z"] = htf_dxy_z(dxy_h4, "DXY_H4_Trend_Z")

    # 7-8: Rolling XAU-DXY 24-bar correlation & 6-bar normalized decoupling impulse
    xret1 = df_b["close"].pct_change(1).fillna(0.0)
    dret1 = dc.pct_change(1).fillna(0.0)
    out["XAU_DXY_Corr24"] = xret1.rolling(24, min_periods=8).corr(dret1).fillna(-0.3).clip(-1.0, 1.0).values
    xret6 = df_b["close"].pct_change(6).fillna(0.0)
    dret6 = dc.pct_change(6).fillna(0.0)
    xvol6 = xret1.rolling(24, min_periods=8).std() * np.sqrt(6.0) + 1e-6
    dvol6 = dret1.rolling(24, min_periods=8).std() * np.sqrt(6.0) + 1e-6
    # Gold rises (+x/vol) WHILE USD also rises (+d/vol) => positive decoupling tension
    out["XAU_DXY_Decouple_Z"] = ((xret6 / xvol6) + (dret6 / dvol6)).clip(-5.0, 5.0).values

    # 9-11: ATR-normalized DXY 6-bar impulse & causal 20-bar DXY liquidity sweeps (12-bar memory)
    out["DXY_ATR_Impulse_6"] = ((dc - dc.shift(6).fillna(dc)) / datr).clip(-5.0, 5.0).values
    dsw_h = dh.shift(1).rolling(20, min_periods=5).max()
    dsw_l = dl.shift(1).rolling(20, min_periods=5).min()
    out["DXY_Sweep_High_Rec12"] = ((dh > dsw_h) & (dc < dsw_h)).astype(float).rolling(12, min_periods=1).max().fillna(0.0).values
    out["DXY_Sweep_Low_Rec12"]  = ((dl < dsw_l) & (dc > dsw_l)).astype(float).rolling(12, min_periods=1).max().fillna(0.0).values

    # 12: DXY Bollinger Band position (mean-reversion pressure on USD)
    dsma20 = dc.rolling(20, min_periods=5).mean()
    dstd20 = dc.rolling(20, min_periods=5).std() + 1e-6
    out["DXY_BB_Pos_20"] = ((dc - (dsma20 - 2.0 * dstd20)) / (4.0 * dstd20)).clip(-0.5, 1.5).fillna(0.5).values
    return out.fillna(0.0)

dxy_new_df = build_upgraded_dxy_frame(b, dxy_al, df_dxy_h1, df_dxy_h4)
NEW_DXY_COLS = list(dxy_new_df.columns)
b_ext = pd.concat([b[NON_DXY_85], dxy_new_df, b[["open", "high", "low", "close"]]], axis=1)
fcols_97_newdxy = NON_DXY_85 + NEW_DXY_COLS

# Purged 4-Fold CV permutation check specifically on the 12 NewDXY features inside b_ext!
X_ext97 = b_ext[fcols_97_newdxy].values.astype(float)
dxy_perm = {c: {"dll": [], "dauc": []} for c in NEW_DXY_COLS}
n_tr_oos = len(tr_oos); fold_sz = n_tr_oos // 4
rng_p = np.random.default_rng(123)
for fk in range(4):
    v0 = fk * fold_sz; v1 = (fk + 1) * fold_sz if fk < 3 else n_tr_oos
    va_i = np.arange(v0, v1)
    tr_i = np.array([ix for ix in tr_oos if ix < v0 - 96 or ix >= v1 + 96])
    cf = LGBMClassifier(**P_LGBM_M).fit(X_ext97[tr_i], y3_base[tr_i])
    Xv = X_ext97[va_i].copy(); yv = y3_base[va_i]
    pb_ = cf.predict_proba(Xv)
    base_ll = log_loss(yv, np.clip(pb_, 1e-6, 1 - 1e-6))
    mskd = np.isin(yv, [1, 2]); yd_ = (yv[mskd] == 1).astype(int)
    base_auc = roc_auc_score(yd_, pb_[mskd, 1] / np.maximum(pb_[mskd, 1] + pb_[mskd, 2], 1e-9))
    for col in NEW_DXY_COLS:
        ci = fcols_97_newdxy.index(col)
        orig = Xv[:, ci].copy()
        Xv[:, ci] = Xv[rng_p.permutation(len(va_i)), ci]
        pp_ = cf.predict_proba(Xv)
        dll = log_loss(yv, np.clip(pp_, 1e-6, 1 - 1e-6)) - base_ll
        dauc = base_auc - roc_auc_score(yd_, pp_[mskd, 1] / np.maximum(pp_[mskd, 1] + pp_[mskd, 2], 1e-9))
        dxy_perm[col]["dll"].append(dll); dxy_perm[col]["dauc"].append(dauc)
        Xv[:, ci] = orig

print("  Purged 4-Fold CV Audit 12 NewDXY Features:")
dxy_audit_rows = []
kept_new_dxy = []
for col in NEW_DXY_COLS:
    mdll = float(np.mean(dxy_perm[col]["dll"])) * 1e4
    mdau = float(np.mean(dxy_perm[col]["dauc"])) * 1e4
    keep = (mdll > 0) or (mdau > 0)
    if keep: kept_new_dxy.append(col)
    dxy_audit_rows.append(dict(feature=col, dll_1e4=round(mdll, 3), dauc_1e4=round(mdau, 3), keep=keep))
dxy_audit_rows.sort(key=lambda r: r["dll_1e4"] + r["dauc_1e4"], reverse=True)
for r in dxy_audit_rows:
    print(f"    {r['feature']:<24}: dLL={r['dll_1e4']:>+6.2f}e-4 | dAUC={r['dauc_1e4']:>+6.2f}e-4 | keep={r['keep']}")

fcols_pruned_newdxy = NON_DXY_85 + kept_new_dxy

def bench_feat_set(src_df, f_list, label):
    Xm = src_df[f_list].values.astype(float)
    cl = LGBMClassifier(**P_LGBM_M).fit(Xm[tr_oos], y3_base[tr_oos])
    po = cl.predict_proba(Xm[te_oos])
    ml_ = ml_metrics(y3_base[te_oos], po)
    sg = np.where((po[:, 1] - po[:, 2] >= 0.08) & (gk_oos >= 0.85), 1, np.where((po[:, 2] - po[:, 1] >= 0.08) & (gk_oos >= 0.85), -1, 0))
    rw, _, _, _, _, _ = run_trades(df_oos, sg, np.where(sg==1, tb_base[te_oos], ts_base[te_oos]), np.where(sg==1, sb_base[te_oos], ss_base[te_oos]), h=None)
    s_ = summ(rw, 0.35)
    wfa_ = []
    for ts_, te_, ve_ in wf_splits:
        cw = LGBMClassifier(**P_LGBM_M).fit(Xm[np.arange(ts_, te_ - 96)], y3_base[np.arange(ts_, te_ - 96)])
        pw = cw.predict_proba(Xm[np.arange(te_, ve_)])
        sw = np.where((pw[:, 1] - pw[:, 2] >= 0.08) & (gk_all[np.arange(te_, ve_)] >= 0.85), 1,
                      np.where((pw[:, 2] - pw[:, 1] >= 0.08) & (gk_all[np.arange(te_, ve_)] >= 0.85), -1, 0))
        rww, _, _, _, _, _ = run_trades(b.iloc[np.arange(te_, ve_)], sw, np.where(sw==1, tb_base[np.arange(te_, ve_)], ts_base[np.arange(te_, ve_)]),
                                        np.where(sw==1, sb_base[np.arange(te_, ve_)], ss_base[np.arange(te_, ve_)]), h=None)
        wfa_.append(summ(rww, 0.35)["pnl"])
    res = dict(n_feats=len(f_list), ml=ml_, oos=s_, wfa=[round(x, 1) for x in wfa_], wfa_pos=sum(x>0 for x in wfa_), wfa_sum=round(sum(wfa_), 1))
    print(f"  => {label:<28} ({len(f_list):>2}F) | DirAUC={ml_['dir_auc']} LL={ml_['ll']} | OOS {s_['trades']:>3}tr WR={s_['wr']}% Net=${s_['pnl']:>+7.2f} PF={s_['pf']} DD=${s_['dd']} | WFA {res['wfa_pos']}/4 Sum=${res['wfa_sum']:>+7.1f} {res['wfa']}")
    return res

dxy_bench = {
    "OldDXY_94F": bench_feat_set(b, fcols94, "Old-DXY (94F)"),
    "NoDXY_85F": bench_feat_set(b, NON_DXY_85, "No-DXY (85F)"),
    "NewDXY_All": bench_feat_set(b_ext, fcols_97_newdxy, f"NewDXY-All ({len(fcols_97_newdxy)}F)"),
    "NewDXY_Pruned": bench_feat_set(b_ext, fcols_pruned_newdxy, f"NewDXY-Pruned ({len(fcols_pruned_newdxy)}F)"),
}

# Pick winning DXY feature set strictly by combined OOS DirAUC, OOS PF, & WFA Sum/Pass
best_dxy_key = max(["OldDXY_94F", "NoDXY_85F", "NewDXY_All", "NewDXY_Pruned"],
                   key=lambda k: (dxy_bench[k]["wfa_pos"] >= 3, dxy_bench[k]["ml"]["dir_auc"], dxy_bench[k]["wfa_sum"], dxy_bench[k]["oos"]["pnl"]))
best_fcols = fcols_pruned_newdxy if best_dxy_key == "NewDXY_Pruned" else (fcols_97_newdxy if best_dxy_key == "NewDXY_All" else (NON_DXY_85 if best_dxy_key == "NoDXY_85F" else fcols94))
best_df_src = b_ext if "NewDXY" in best_dxy_key else b
print(f"  SELECTED FEATURE BASE: {best_dxy_key} ({len(best_fcols)}F)")

# Also inject 4 clean domain-interaction features to test if upstream ML edge rises further!
b_hulu = best_df_src.copy()
b_hulu["Interact_MTF_ATR_Body"] = b["MTF_Trend_Align"].values * b["Body_ATR_Signed"].values
b_hulu["Interact_DXY_Macro_Sync"] = dxy_new_df["DXY_H1_Trend_Z"].values * b["Macro_DXY_Shock_ZScore"].values
b_hulu["Interact_GK_VWAP_Tension"] = b["GK_Vol_Ratio"].values * b["VWAP_Session_Z"].values
b_hulu["Interact_MTF_Slanted"] = b["MTF_Trend_Align"].values * (b["Slanted_Position"].values - 0.5)
fcols_hulu = best_fcols + ["Interact_MTF_ATR_Body", "Interact_DXY_Macro_Sync", "Interact_GK_VWAP_Tension", "Interact_MTF_Slanted"]
dxy_bench["Best_Plus_Interactions"] = bench_feat_set(b_hulu, fcols_hulu, f"{best_dxy_key}+4Interact ({len(fcols_hulu)}F)")

if (dxy_bench["Best_Plus_Interactions"]["wfa_pos"] >= dxy_bench[best_dxy_key]["wfa_pos"] and
    dxy_bench["Best_Plus_Interactions"]["ml"]["dir_auc"] > dxy_bench[best_dxy_key]["ml"]["dir_auc"]):
    USE_DF, USE_FCOLS, USE_NAME = b_hulu, fcols_hulu, f"{best_dxy_key}+Int({len(fcols_hulu)}F)"
else:
    USE_DF, USE_FCOLS, USE_NAME = best_df_src, best_fcols, f"{best_dxy_key}({len(best_fcols)}F)"
print(f"  FINAL FEATURE SET FOR MODULES 4 & 5: {USE_NAME}")

# ==============================================================================
# MODULE 4 (POIN 2): UPSTREAM "HULU" PREDICTOR UPGRADE ACROSS R:R 1:1.0 .. 1:2.0
# ==============================================================================
print("\n" + "="*105)
print("MODULE 4 (POIN 2): UJI UPSTREAM HULU (MARGIN SELECTIVITY + PURGED STAGE-2 META-FILTER) DI RR 1:1.0..1:2.0")
print("="*105)
X_use = USE_DF[USE_FCOLS].values.astype(float)
zb_pct35, zs_pct35 = build_zone_sl(sl_cap_atr=1.50, sl_floor_atr=0.75, min_usd=2.5, max_pct=0.0035)

mod4_hulu = {}
for rr_t in [1.0, 1.25, 1.5, 2.0]:
    h_use = 32 if rr_t <= 1.25 else 48
    y_r, tb_r, sb_r, ts_r, ss_r = build_labels(zb_pct35, zs_pct35, rr=rr_t, h=h_use)

    # A) 1-Stage LGBM+XGB Blend Margin & Confidence Selectivity
    cl_lgb = LGBMClassifier(**P_LGBM_M).fit(X_use[tr_oos], y_r[tr_oos])
    cl_xgb = XGBClassifier(**P_XGB_M).fit(X_use[tr_oos], y_r[tr_oos])
    po_mix = 0.60 * cl_lgb.predict_proba(X_use[te_oos]) + 0.40 * cl_xgb.predict_proba(X_use[te_oos])
    ml_r = ml_metrics(y_r[te_oos], po_mix)

    sweep_list = []
    for mg_v, pmin_v in [(0.08, 0.0), (0.12, 0.42), (0.16, 0.46), (0.20, 0.50)]:
        pmax = np.maximum(po_mix[:, 1], po_mix[:, 2])
        sg_ = np.where((po_mix[:, 1] - po_mix[:, 2] >= mg_v) & (pmax >= pmin_v) & (gk_oos >= 0.85), 1,
                       np.where((po_mix[:, 2] - po_mix[:, 1] >= mg_v) & (pmax >= pmin_v) & (gk_oos >= 0.85), -1, 0))
        rw_, _, _, _, _, _ = run_trades(df_oos, sg_, np.where(sg_==1, tb_r[te_oos], ts_r[te_oos]), np.where(sg_==1, sb_r[te_oos], ss_r[te_oos]), h=None)
        s_ = summ(rw_, 0.35)
        sweep_list.append(dict(gate=f"mg>={mg_v}_p>={pmin_v}", **s_))
        print(f"  [RR 1:{rr_t:<4} h={h_use} DirAUC={ml_r['dir_auc']}] Gate(mg>={mg_v:.2f},p>={pmin_v:.2f}): {s_['trades']:>3}tr ({s_['win']}W/{s_['loss']}L, {s_['tr_mo']}/bln) WR={s_['wr']:>5.1f}% Net=${s_['pnl']:>+7.2f} PF={s_['pf']} DD=${s_['dd']}")

    # B) True Purged OOF Stage-2 Meta-Filter: P(Trade_Hits_TP_Before_SL | X, S1_Probs, Margin, GK)
    oof_p1 = np.zeros((n_tr_oos, 3), dtype=float)
    f4_sz = n_tr_oos // 4
    for fk in range(4):
        v0 = fk * f4_sz; v1 = (fk + 1) * f4_sz if fk < 3 else n_tr_oos
        va_f = tr_oos[v0:v1]
        tr_f = np.array([ix for ix in tr_oos if ix < tr_oos[v0] - 96 or ix > tr_oos[v1 - 1] + 96])
        c1a = LGBMClassifier(**P_LGBM_M).fit(X_use[tr_f], y_r[tr_f])
        c1b = XGBClassifier(**P_XGB_M).fit(X_use[tr_f], y_r[tr_f])
        oof_p1[v0:v1] = 0.60 * c1a.predict_proba(X_use[va_f]) + 0.40 * c1b.predict_proba(X_use[va_f])

    def build_meta_X(X_mat, p_mat, gk_vec, sl_b, sl_s):
        dir_side = np.where(p_mat[:, 1] >= p_mat[:, 2], 1.0, -1.0)
        p_win_s1 = np.maximum(p_mat[:, 1], p_mat[:, 2])
        p_los_s1 = np.minimum(p_mat[:, 1], p_mat[:, 2])
        mg_s1    = p_win_s1 - p_los_s1
        sl_sel   = np.where(dir_side > 0, sl_b, sl_s)
        return np.column_stack([X_mat, p_mat[:, 0], p_win_s1, p_los_s1, mg_s1, dir_side, gk_vec, sl_sel])

    cand_tr = (np.abs(oof_p1[:, 1] - oof_p1[:, 2]) >= 0.04) & (gk_all[tr_oos] >= 0.75)
    y_meta_tr = ((oof_p1[:, 1] >= oof_p1[:, 2]) & (y_r[tr_oos] == 1)) | ((oof_p1[:, 2] > oof_p1[:, 1]) & (y_r[tr_oos] == 2))
    Xm_tr = build_meta_X(X_use[tr_oos][cand_tr], oof_p1[cand_tr], gk_all[tr_oos][cand_tr], sb_r[tr_oos][cand_tr], ss_r[tr_oos][cand_tr])
    clf_meta = LGBMClassifier(**P_LGBM_BIN).fit(Xm_tr, y_meta_tr[cand_tr].astype(int))

    Xm_oo = build_meta_X(X_use[te_oos], po_mix, gk_oos, sb_r[te_oos], ss_r[te_oos])
    p_meta_oo = clf_meta.predict_proba(Xm_oo)[:, 1]

    meta_list = []
    tau_grid = [0.50, 0.54, 0.58] if rr_t <= 1.25 else ([0.44, 0.48, 0.52] if rr_t == 1.5 else [0.38, 0.42, 0.46])
    for tau in tau_grid:
        sgm = np.where((np.abs(po_mix[:, 1] - po_mix[:, 2]) >= 0.06) & (gk_oos >= 0.80) & (p_meta_oo >= tau),
                       np.where(po_mix[:, 1] >= po_mix[:, 2], 1, -1), 0)
        rwm, _, _, _, _, _ = run_trades(df_oos, sgm, np.where(sgm==1, tb_r[te_oos], ts_r[te_oos]), np.where(sgm==1, sb_r[te_oos], ss_r[te_oos]), h=None)
        sm = summ(rwm, 0.35)
        # Also quick 4-Fold WFA on any promising Meta filter (>= 35 trades & PF >= 1.15)
        wfa_m = []
        if sm["trades"] >= 30 and sm["pf"] >= 1.10:
            for ts_, te_, ve_ in wf_splits:
                tr_w = np.arange(ts_, te_ - 96); va_w = np.arange(te_, ve_)
                # Nested purged split inside tr_w for meta
                nw = len(tr_w); fw = nw // 3; oof_w = np.zeros((nw, 3))
                for fkk in range(3):
                    a0 = fkk * fw; a1 = (fkk + 1) * fw if fkk < 2 else nw
                    tw_ = np.array([ix for ix in tr_w if ix < tr_w[a0] - 96 or ix > tr_w[a1 - 1] + 96])
                    cw1 = LGBMClassifier(**P_LGBM_M).fit(X_use[tw_], y_r[tw_])
                    cw2 = XGBClassifier(**P_XGB_M).fit(X_use[tw_], y_r[tw_])
                    oof_w[a0:a1] = 0.60 * cw1.predict_proba(X_use[tr_w[a0:a1]]) + 0.40 * cw2.predict_proba(X_use[tr_w[a0:a1]])
                cw_f1 = LGBMClassifier(**P_LGBM_M).fit(X_use[tr_w], y_r[tr_w])
                cw_f2 = XGBClassifier(**P_XGB_M).fit(X_use[tr_w], y_r[tr_w])
                pw_v = 0.60 * cw_f1.predict_proba(X_use[va_w]) + 0.40 * cw_f2.predict_proba(X_use[va_w])
                cw_c = (np.abs(oof_w[:, 1] - oof_w[:, 2]) >= 0.04) & (gk_all[tr_w] >= 0.75)
                ym_w = (((oof_w[:, 1] >= oof_w[:, 2]) & (y_r[tr_w] == 1)) | ((oof_w[:, 2] > oof_w[:, 1]) & (y_r[tr_w] == 2))).astype(int)
                Xmw_tr = build_meta_X(X_use[tr_w][cw_c], oof_w[cw_c], gk_all[tr_w][cw_c], sb_r[tr_w][cw_c], ss_r[tr_w][cw_c])
                cm_w = LGBMClassifier(**P_LGBM_BIN).fit(Xmw_tr, ym_w[cw_c])
                pm_v = cm_w.predict_proba(build_meta_X(X_use[va_w], pw_v, gk_all[va_w], sb_r[va_w], ss_r[va_w]))[:, 1]
                swm = np.where((np.abs(pw_v[:, 1] - pw_v[:, 2]) >= 0.06) & (gk_all[va_w] >= 0.80) & (pm_v >= tau),
                               np.where(pw_v[:, 1] >= pw_v[:, 2], 1, -1), 0)
                rww, _, _, _, _, _ = run_trades(b.iloc[va_w], swm, np.where(swm==1, tb_r[va_w], ts_r[va_w]), np.where(swm==1, sb_r[va_w], ss_r[va_w]), h=None)
                wfa_m.append(summ(rww, 0.35)["pnl"])
        meta_list.append(dict(tau=tau, **sm, wfa=[round(x, 1) for x in wfa_m], wfa_pos=sum(x>0 for x in wfa_m)))
        print(f"    -> Meta-Filter tau>={tau:.2f}: {sm['trades']:>3}tr ({sm['win']}W/{sm['loss']}L, {sm['tr_mo']}/bln) WR={sm['wr']:>5.1f}% Net=${sm['pnl']:>+7.2f} PF={sm['pf']} DD=${sm['dd']}" + (f" | WFA {sum(x>0 for x in wfa_m)}/4 {[round(x,0) for x in wfa_m]}" if wfa_m else ""))

    mod4_hulu[str(rr_t)] = dict(h=h_use, ml=ml_r, margin_sweep=sweep_list, meta_sweep=meta_list)

# ==============================================================================
# MODULE 5 (POIN 3 & 4): FULL 5-STABILITY-TEST SHOWDOWN + 7-DAY MT5 REPLAY
# ==============================================================================
print("\n" + "="*105)
print("MODULE 5 (POIN 3-4): FULL 5 TES KESTABILAN + 7-HARI REPLAY PADA KANDIDAT JUARA")
print("="*105)

def run_full_5_tests(tag, src_df, fcols_use, max_usd=None, max_pct=None, rr=2.0, mg=0.08, gk_t=0.85, is_pro=False):
    zb, zs = build_zone_sl(sl_cap_atr=1.50, sl_floor_atr=0.75, min_usd=2.5, max_usd=max_usd, max_pct=max_pct)
    y3, tb, sb, ts, ss = build_labels(zb, zs, rr=rr, h=48)
    X_ = src_df[fcols_use].values.astype(float)

    def fit_pred(tr_ix, va_ix, y_src=y3):
        c1 = LGBMClassifier(**P_LGBM_M).fit(X_[tr_ix], y_src[tr_ix])
        p1 = c1.predict_proba(X_[va_ix])
        if not is_pro:
            return p1
        c2 = XGBClassifier(**P_XGB_M).fit(X_[tr_ix], y_src[tr_ix])
        return 0.60 * p1 + 0.40 * c2.predict_proba(X_[va_ix])

    po = fit_pred(tr_oos, te_oos)
    mlo = ml_metrics(y3[te_oos], po)
    sg = np.where((po[:, 1] - po[:, 2] >= mg) & (gk_oos >= gk_t), 1,
                  np.where((po[:, 2] - po[:, 1] >= mg) & (gk_oos >= gk_t), -1, 0))
    rw, brs, sds, _, tpu, slu = run_trades(df_oos, sg, np.where(sg==1, tb[te_oos], ts[te_oos]), np.where(sg==1, sb[te_oos], ss[te_oos]), h=None)
    base = summ(rw, 0.35)
    base["avg_tp_usd"] = round(float(np.mean(tpu)), 2) if len(tpu) else 0.0
    base["avg_sl_usd"] = round(float(np.mean(slu)), 2) if len(slu) else 0.0
    mc = mc_test(rw, 0.35, 10000)
    shocks = {f"${sp:.3f}": summ(rw, sp) for sp in [0.35, 0.70, 1.00, 1.50, 2.00]}

    wfa = []
    for ts_, te_, ve_ in wf_splits:
        va_w = np.arange(te_, ve_)
        pw = fit_pred(np.arange(ts_, te_ - 96), va_w)
        sw = np.where((pw[:, 1] - pw[:, 2] >= mg) & (gk_all[va_w] >= gk_t), 1,
                      np.where((pw[:, 2] - pw[:, 1] >= mg) & (gk_all[va_w] >= gk_t), -1, 0))
        rww, _, _, _, _, _ = run_trades(b.iloc[va_w], sw, np.where(sw==1, tb[va_w], ts[va_w]), np.where(sw==1, sb[va_w], ss[va_w]), h=None)
        wfa.append(summ(rww, 0.35)["pnl"])

    blk = n_total // 6
    blks = [np.arange(k * blk, (k + 1) * blk if k < 5 else n_total) for k in range(6)]
    cp_pnls = []
    for t1, t2 in combinations(range(6), 2):
        va_c = np.concatenate([blks[t1], blks[t2]])
        exm = np.zeros(n_total, dtype=bool); exm[va_c] = True
        for t in (t1, t2): exm[max(0, blks[t][0] - 96):min(n_total, blks[t][-1] + 96)] = True
        pc = fit_pred(np.where(~exm)[0], va_c)
        sc_ = np.where((pc[:, 1] - pc[:, 2] >= mg) & (gk_all[va_c] >= gk_t), 1,
                       np.where((pc[:, 2] - pc[:, 1] >= mg) & (gk_all[va_c] >= gk_t), -1, 0))
        rc, _, _, _, _, _ = run_trades(b.iloc[va_c], sc_, np.where(sc_==1, tb[va_c], ts[va_c]), np.where(sc_==1, sb[va_c], ss[va_c]), h=None)
        cp_pnls.append(summ(rc, 0.35)["pnl"])
    cpa = np.array(cp_pnls); pbo = round(100.0 * float((cpa <= 0).mean()), 1)

    reg = regime_test(df_oos, rw, brs, 0.35)
    rng_d = np.random.default_rng(777); dp = []
    for _ in range(10):
        sh = int(rng_d.integers(500, len(tr_oos) - 500))
        yd = np.zeros(n_total, dtype=int); yd[tr_oos] = np.roll(y3[tr_oos], sh)
        pdm = fit_pred(tr_oos, te_oos, y_src=yd)
        sdm = np.where((pdm[:, 1] - pdm[:, 2] >= mg) & (gk_oos >= gk_t), 1,
                       np.where((pdm[:, 2] - pdm[:, 1] >= mg) & (gk_oos >= gk_t), -1, 0))
        rdm, _, _, _, _, _ = run_trades(df_oos, sdm, np.where(sdm==1, tb[te_oos], ts[te_oos]), np.where(sdm==1, sb[te_oos], ss[te_oos]), h=None)
        dp.append(summ(rdm, 0.35)["pnl"])
    da = np.array(dp)

    last7_dt = b.index[-1] - pd.Timedelta(days=7)
    mask7 = b.index[te_oos] >= last7_dt
    df_7d = df_oos[mask7]; sg7 = sg[mask7]
    rw7, _, _, _, _, _ = run_trades(df_7d, sg7, np.where(sg7==1, tb[te_oos][mask7], ts[te_oos][mask7]),
                                    np.where(sg7==1, sb[te_oos][mask7], ss[te_oos][mask7]), h=None)
    s7 = summ(rw7, 0.35)

    print(f"\n[{tag}] ({len(fcols_use)}F)")
    print(f"  ML OOS: DirAUC={mlo['dir_auc']} LL={mlo['ll']} | OOS: {base['trades']}tr ({base['win']}W/{base['loss']}L, {base['tr_mo']}/bln) WR={base['wr']}% Net=${base['pnl']:+.2f} PF={base['pf']} DD=${base['dd']} (AvgTP=${base['avg_tp_usd']} SL=${base['avg_sl_usd']})")
    print(f"  Tes1 MC: Med=${mc['med']:+.2f} P(>0)={mc['prob']}% VaR95=${mc['var95']} RoR250={mc['ror250']}% | Tes2 Shock$2: ${shocks['$2.000']['pnl']:+.2f} (PF {shocks['$2.000']['pf']})")
    print(f"  Tes3 WFA: {sum(x>0 for x in wfa)}/4+ {[round(x,1) for x in wfa]} Sum=${sum(wfa):+.1f} | Tes4 CPCV: {int((cpa>0).sum())}/15+ PBO={pbo}% Min=${cpa.min():+.1f}")
    print(f"  Tes5 Reg: {reg} | 10-Dummy={int((base['pnl']>da).sum())}/10 | 7-Hari MT5: {s7['trades']}tr ({s7['win']}W/{s7['loss']}L) WR={s7['wr']}% Net=${s7['pnl']:+.2f}")

    return dict(
        n_feats=len(fcols_use), ml=mlo, base=base, mc=mc, shocks=shocks,
        wfa=dict(pos=sum(x>0 for x in wfa), list=[round(x,2) for x in wfa], sum=round(sum(wfa),2)),
        cpcv=dict(pos=int((cpa>0).sum()), pbo=pbo, mean=round(float(cpa.mean()),2), min=round(float(cpa.min()),2)),
        regime=reg, dummy=dict(beat=int((base["pnl"]>da).sum()), mean=round(float(da.mean()),2)),
        last7d=s7
    )

finalists = {}
finalists["Skripsi_UseDF_Opsi1_ScaleInv"]   = run_full_5_tests(f"Skripsi {USE_NAME} | Opsi 1 Scale-Inv",   USE_DF, USE_FCOLS, max_usd=None, max_pct=None,   is_pro=False)
finalists["Skripsi_UseDF_Opsi2_Max12"]      = run_full_5_tests(f"Skripsi {USE_NAME} | Opsi 2 Tight $12", USE_DF, USE_FCOLS, max_usd=12.0, max_pct=None,   is_pro=False)
finalists["Skripsi_UseDF_Opsi3_Pct035"]     = run_full_5_tests(f"Skripsi {USE_NAME} | Opsi 3 Pct 0.35%", USE_DF, USE_FCOLS, max_usd=None, max_pct=0.0035, is_pro=False)
finalists["Skripsi_UseDF_Opsi3_Pct040"]     = run_full_5_tests(f"Skripsi {USE_NAME} | Opsi 3 Pct 0.40%", USE_DF, USE_FCOLS, max_usd=None, max_pct=0.0040, is_pro=False)

finalists["PRO_UseDF_Opsi1_ScaleInv"]       = run_full_5_tests(f"PRO-V26 {USE_NAME} | Opsi 1 Scale-Inv",   USE_DF, USE_FCOLS, max_usd=None, max_pct=None,   is_pro=True)
finalists["PRO_UseDF_Opsi2_Max12"]          = run_full_5_tests(f"PRO-V26 {USE_NAME} | Opsi 2 Tight $12", USE_DF, USE_FCOLS, max_usd=12.0, max_pct=None,   is_pro=True)
finalists["PRO_UseDF_Opsi3_Pct035"]         = run_full_5_tests(f"PRO-V26 {USE_NAME} | Opsi 3 Pct 0.35%", USE_DF, USE_FCOLS, max_usd=None, max_pct=0.0035, is_pro=True)
finalists["PRO_UseDF_Opsi3_Pct040"]         = run_full_5_tests(f"PRO-V26 {USE_NAME} | Opsi 3 Pct 0.40%", USE_DF, USE_FCOLS, max_usd=None, max_pct=0.0040, is_pro=True)

out_json = os.path.join(BASE, "scratch", "rnd_dxy_hulu_legacy.json")
with open(out_json, "w", encoding="utf-8") as f:
    json.dump({
        "dataset": dict(n_total=n_total, start=str(b.index[0]), end=str(b.index[-1]), oos_start=str(b.index[oo_i]), oos_bars=len(te_oos)),
        "module1_reverse_tpsl": mod1_res,
        "module2_legacy_audit": mod2_legacy,
        "module3_dxy_audit": {"perm_12_newdxy": dxy_audit_rows, "kept_new_dxy": kept_new_dxy, "benchmarks": dxy_bench, "selected_name": USE_NAME, "selected_cols": USE_FCOLS},
        "module4_hulu_rr": mod4_hulu,
        "module5_finalists": finalists,
    }, f, indent=2)

print(f"\nSELESAI SEMUA 5 MODULE dalam {time.time()-t0:.1f}s -> {out_json}")

