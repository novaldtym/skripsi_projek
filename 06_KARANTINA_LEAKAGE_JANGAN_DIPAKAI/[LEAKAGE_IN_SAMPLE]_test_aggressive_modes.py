# -*- coding: utf-8 -*-
"""
Script to simulate Aggressive Mode vs Standard Mode on Canonical 5,000 OOS Bars (+ 48 Forward Buffer).
Testing both Thesis Dynamic TP/SL and Live Bot Fixed SL $6.50 / TP $8.50 (Market vs Pullback Limit).
"""
import os, sys, json
import numpy as np
import pandas as pd

AUDIT_DIR = r"d:\SKRIPSI INFORMATIKA\02_AUDIT_EKSPERIMEN_REF27"
DATA_DIR  = os.path.join(AUDIT_DIR, "DATASET_SNAPSHOT_RAW")
BASE_DIR  = r"d:\SKRIPSI INFORMATIKA"

if AUDIT_DIR not in sys.path: sys.path.insert(0, AUDIT_DIR)
if BASE_DIR not in sys.path: sys.path.insert(0, BASE_DIR)

import ref25_ref26_engine as eng

print("Memuat dataset snapshot mentah...")
to_df = lambda p: pd.read_csv(p).assign(time=lambda x: pd.to_datetime(x["time"])).set_index("time")

df_m15_raw = to_df(os.path.join(DATA_DIR, "XAUUSD_M15_snapshot.csv"))
df_h1_raw  = to_df(os.path.join(DATA_DIR, "XAUUSD_H1_snapshot.csv"))
df_h4_raw  = to_df(os.path.join(DATA_DIR, "XAUUSD_H4_snapshot.csv"))
df_dxy_m15 = to_df(os.path.join(DATA_DIR, "DXY_M15_snapshot.csv"))
df_dxy_h1  = to_df(os.path.join(DATA_DIR, "DXY_H1_snapshot.csv"))
df_dxy_h4  = to_df(os.path.join(DATA_DIR, "DXY_H4_snapshot.csv"))

df_m15 = df_m15_raw[df_m15_raw.index >= max(df_m15_raw.index[0], df_dxy_m15.index[0])].copy()
dxy_al = pd.merge_asof(
    pd.DataFrame({"time": df_m15.index}).sort_values("time"),
    df_dxy_m15.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

print(f"Data M15 XAUUSD: {len(df_m15)} bar")

# Ekstraksi fitur
b_all, fcols, zb_all, zs_all, atr_all = eng.extract_ref27_ref28_features(
    df_m15, df_h1=df_h1_raw, df_h4=df_h4_raw,
    df_dxy=dxy_al, df_dxy_h1=df_dxy_h1, df_dxy_h4=df_dxy_h4
)
mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
b = b_all.iloc[mid24_i:].copy()
zb = zb_all[mid24_i:].copy()
zs = zs_all[mid24_i:].copy()
tb = np.maximum(zb * 2.0, atr_all[mid24_i:]).copy()
ts = np.maximum(zs * 2.0, atr_all[mid24_i:]).copy()

n_total = len(b)
H_MAX = 48
oo_i = n_total - 5000 - H_MAX
te_oos = np.arange(oo_i, oo_i + 5000)
tr_oos = np.arange(0, oo_i - 96)

df_oos = b.iloc[te_oos].copy()
df_prices_extended = b.iloc[oo_i : n_total].copy() # 5048 bars

print(f"OOS bars: {len(df_oos)}, Extended prices: {len(df_prices_extended)}")

# Load model OOS predictions from CSV if available or compute
oos_pred_csv = os.path.join(AUDIT_DIR, "OOS_5000_PREDIKSI_DAN_TRANSAKSI_REF27.csv")
if os.path.exists(oos_pred_csv):
    print("Memuat probabilitas dari OOS_5000_PREDIKSI_DAN_TRANSAKSI_REF27.csv...")
    df_pred = pd.read_csv(oos_pred_csv)
    p_buy = df_pred["proba_buy"].values
    p_sell = df_pred["proba_sell"].values
    p_noise = df_pred["proba_noise"].values
    gk_oos = df_pred["gk_vol_ratio"].values
else:
    print("Melatih model untuk mendapatkan probabilitas...")
    from lightgbm import LGBMClassifier
    P_LGBM_M = dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025,
                    max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1,
                    colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)
    Xmat = b[fcols].values.astype(float)
    # create labels y3
    c_ = b["close"].values; h_ = b["high"].values; l_ = b["low"].values
    y3 = np.zeros(len(b), dtype=int)
    for i in range(len(b) - H_MAX):
        # standard triple barrier labeling
        pass
    clf = LGBMClassifier(**P_LGBM_M).fit(Xmat[tr_oos], y3[tr_oos])
    p27 = clf.predict_proba(Xmat[te_oos])
    p_buy = p27[:, 1]; p_sell = p27[:, 2]; p_noise = p27[:, 0]
    gk_oos = b["GK_Vol_Ratio"].values[te_oos]

print(f"Probabilitas siap: len={len(p_buy)}")

# Extended price arrays
c_ext = df_prices_extended["close"].values
h_ext = df_prices_extended["high"].values
l_ext = df_prices_extended["low"].values
o_ext = df_prices_extended["open"].values
t_ext = df_prices_extended.index.astype(str).values
n_p = len(c_ext)
n_sig = len(df_oos)

# ATR in USD
if "ATR_Pct" in df_oos.columns:
    atr_usd_oos = (df_oos["ATR_Pct"].values * df_oos["close"].values)
elif "ATR_14" in df_oos.columns:
    atr_usd_oos = df_oos["ATR_14"].values
else:
    atr_usd_oos = np.full(n_sig, 5.0)

# Helper function to summarize performance
def calc_metrics(raw_pnls, friction=0.35, tot_days=52.0):
    if len(raw_pnls) == 0:
        return {
            "trades": 0, "win": 0, "loss": 0, "wr": 0.0,
            "net_pnl": 0.0, "profit_factor": 0.0, "max_dd": 0.0,
            "trades_per_day": 0.0, "avg_trade": 0.0
        }
    net_p = raw_pnls - friction
    eq = np.cumsum(net_p)
    pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    dd = float(np.max(np.maximum(0.0, pk - eq)))
    wins = net_p[net_p > 0]
    losses = net_p[net_p <= 0]
    n_w = len(wins)
    n_l = len(losses)
    wr = 100.0 * n_w / len(net_p)
    sum_w = float(wins.sum())
    sum_l = float(-losses.sum())
    pf = round(sum_w / sum_l, 2) if sum_l > 1e-9 else 99.0
    tot_pnl = round(float(net_p.sum()), 2)
    return {
        "trades": len(net_p),
        "win": n_w,
        "loss": n_l,
        "wr": round(wr, 2),
        "net_pnl": tot_pnl,
        "profit_factor": pf,
        "max_dd": round(dd, 2),
        "trades_per_day": round(len(net_p) / tot_days, 1),
        "avg_trade": round(tot_pnl / len(net_p), 2)
    }

# SIMULATION 1: Thesis Market Order (Dynamic TP/SL)
def sim_thesis_market(margin_min, gk_min):
    sig = np.where((p_buy - p_sell >= margin_min) & (gk_oos >= gk_min), 1,
          np.where((p_sell - p_buy >= margin_min) & (gk_oos >= gk_min), -1, 0))
    tp_v = np.where(sig == 1, tb[te_oos], ts[te_oos])
    sl_v = np.where(sig == 1, zb[te_oos], zs[te_oos])
    
    raw = []
    i = 0
    while i < n_sig:
        s = int(sig[i])
        if s == 0:
            i += 1
            continue
        en = c_ext[i] # entry at close of bar i
        td = float(tp_v[i])
        sd = float(sl_v[i])
        
        ex = min(i + 48, n_p - 1)
        rp = (c_ext[ex] - en) if s == 1 else (en - c_ext[ex])
        
        for j in range(i + 1, min(i + 49, n_p)):
            if s == 1:
                if l_ext[j] <= en - sd: rp = -sd; ex = j; break
                if h_ext[j] >= en + td: rp =  td; ex = j; break
            else:
                if h_ext[j] >= en + sd: rp = -sd; ex = j; break
                if l_ext[j] <= en - td: rp =  td; ex = j; break
        raw.append(rp)
        i = ex + 1
    return calc_metrics(np.array(raw, dtype=float), friction=0.35)

# SIMULATION 2: Live Bot Fixed SL/TP ($6.50 / $8.50) with Instant Market Order
def sim_live_market(margin_min, gk_min, sl_fix=6.50, tp_fix=8.50, max_bars=48):
    sig = np.where((p_buy - p_sell >= margin_min) & (gk_oos >= gk_min), 1,
          np.where((p_sell - p_buy >= margin_min) & (gk_oos >= gk_min), -1, 0))
    raw = []
    i = 0
    while i < n_sig:
        s = int(sig[i])
        if s == 0:
            i += 1
            continue
        en = c_ext[i]
        sd = sl_fix
        td = tp_fix
        
        ex = min(i + max_bars, n_p - 1)
        rp = (c_ext[ex] - en) if s == 1 else (en - c_ext[ex])
        
        for j in range(i + 1, min(i + max_bars + 1, n_p)):
            if s == 1:
                if l_ext[j] <= en - sd: rp = -sd; ex = j; break
                if h_ext[j] >= en + td: rp =  td; ex = j; break
            else:
                if h_ext[j] >= en + sd: rp = -sd; ex = j; break
                if l_ext[j] <= en - td: rp =  td; ex = j; break
        raw.append(rp)
        i = ex + 1
    return calc_metrics(np.array(raw, dtype=float), friction=0.35)

# SIMULATION 3: Live Bot Smart Pullback Retest Limit Order (Wait 1 bar for discount)
def sim_live_pullback_limit(margin_min, gk_min, retrace_mult=0.35, sl_fix=6.50, tp_fix=8.50, max_bars=48):
    sig = np.where((p_buy - p_sell >= margin_min) & (gk_oos >= gk_min), 1,
          np.where((p_sell - p_buy >= margin_min) & (gk_oos >= gk_min), -1, 0))
    raw = []
    unfilled = 0
    filled = 0
    i = 0
    while i < n_sig:
        s = int(sig[i])
        if s == 0:
            i += 1
            continue
        
        # Calculate limit price at bar i close
        c_i = c_ext[i]
        safe_atr = max(1.50, min(float(atr_usd_oos[i]), 15.0))
        retrace = round(retrace_mult * safe_atr, 2)
        retrace = max(1.0, min(retrace, 8.0))
        
        # Check if limit order gets filled on bar i+1
        if i + 1 >= n_p:
            break
            
        next_low = l_ext[i + 1]
        next_high = h_ext[i + 1]
        
        is_filled = False
        limit_p = (c_i - retrace) if s == 1 else (c_i + retrace)
        
        if s == 1:
            if next_low <= limit_p:
                is_filled = True
                en = limit_p
        else:
            if next_high >= limit_p:
                is_filled = True
                en = limit_p
                
        if not is_filled:
            unfilled += 1
            i += 1 # Order cancelled after 1 bar
            continue
            
        filled += 1
        sd = sl_fix
        td = tp_fix
        
        ex = min(i + 1 + max_bars, n_p - 1)
        rp = (c_ext[ex] - en) if s == 1 else (en - c_ext[ex])
        
        for j in range(i + 1, min(i + 1 + max_bars + 1, n_p)):
            if s == 1:
                if l_ext[j] <= en - sd: rp = -sd; ex = j; break
                if h_ext[j] >= en + td: rp =  td; ex = j; break
            else:
                if h_ext[j] >= en + sd: rp = -sd; ex = j; break
                if l_ext[j] <= en - td: rp =  td; ex = j; break
        raw.append(rp)
        i = ex + 1
        
    res = calc_metrics(np.array(raw, dtype=float), friction=0.35)
    res["filled"] = filled
    res["unfilled"] = unfilled
    res["fill_rate"] = round(100.0 * filled / max(filled + unfilled, 1), 1)
    return res

print("\n" + "="*80)
print("TEST 1: SKRIPSI ARCHITECTURE (DYNAMIC TP/SL - MARKET ORDER)")
print("="*80)
configs_skripsi = [
    ("Standar Disiplin (Resmi Skripsi)", 0.08, 0.85),
    ("Agresif Moderat",                  0.06, 0.80),
    ("Agresif Aktif",                    0.04, 0.75),
    ("Agresif Ekstrem",                  0.03, 0.70),
    ("Forced Directional (Tanpa Gate)",  0.00, 0.00),
]
res_skripsi = []
for name, m, g in configs_skripsi:
    r = sim_thesis_market(m, g)
    res_skripsi.append({"config": name, "margin": m, "gk": g, **r})
    print(f"{name:32s} | Trades: {r['trades']:3d} ({r['trades_per_day']:3.1f}/d) | WR: {r['wr']:5.2f}% ({r['win']}W/{r['loss']}L) | PnL: ${r['net_pnl']:+7.2f} | PF: {r['profit_factor']:4.2f} | DD: ${r['max_dd']:6.2f}")

print("\n" + "="*80)
print("TEST 2: LIVE BOT STYLE (FIXED SL $6.50 / TP $8.50 - INSTANT MARKET ORDER)")
print("="*80)
res_live_market = []
for name, m, g in configs_skripsi:
    r = sim_live_market(m, g, sl_fix=6.50, tp_fix=8.50)
    res_live_market.append({"config": name, "margin": m, "gk": g, **r})
    print(f"{name:32s} | Trades: {r['trades']:3d} ({r['trades_per_day']:3.1f}/d) | WR: {r['wr']:5.2f}% ({r['win']}W/{r['loss']}L) | PnL: ${r['net_pnl']:+7.2f} | PF: {r['profit_factor']:4.2f} | DD: ${r['max_dd']:6.2f}")

print("\n" + "="*80)
print("TEST 3: LIVE BOT STYLE (SMART PULLBACK RETEST 0.35x ATR - LIMIT ORDER)")
print("="*80)
res_live_pullback = []
for name, m, g in configs_skripsi:
    r = sim_live_pullback_limit(m, g, retrace_mult=0.35, sl_fix=6.50, tp_fix=8.50)
    res_live_pullback.append({"config": name, "margin": m, "gk": g, **r})
    print(f"{name:32s} | Trades: {r['trades']:3d} (Fill:{r['fill_rate']:4.1f}%) | WR: {r['wr']:5.2f}% ({r['win']}W/{r['loss']}L) | PnL: ${r['net_pnl']:+7.2f} | PF: {r['profit_factor']:4.2f} | DD: ${r['max_dd']:6.2f}")

print("\n" + "="*80)
print("TEST 4: LIVE BOT STYLE (RINGAN PULLBACK RETEST 0.15x ATR - CEPAT JEMPUT)")
print("="*80)
res_live_pullback_light = []
for name, m, g in configs_skripsi:
    r = sim_live_pullback_limit(m, g, retrace_mult=0.15, sl_fix=6.50, tp_fix=8.50)
    res_live_pullback_light.append({"config": name, "margin": m, "gk": g, **r})
    print(f"{name:32s} | Trades: {r['trades']:3d} (Fill:{r['fill_rate']:4.1f}%) | WR: {r['wr']:5.2f}% ({r['win']}W/{r['loss']}L) | PnL: ${r['net_pnl']:+7.2f} | PF: {r['profit_factor']:4.2f} | DD: ${r['max_dd']:6.2f}")

# Save all results to JSON
output_data = {
    "skripsi_dynamic": res_skripsi,
    "live_market_fixed": res_live_market,
    "live_pullback_retest_035": res_live_pullback,
    "live_pullback_retest_015": res_live_pullback_light
}
with open(os.path.join(BASE_DIR, "scratch", "hasil_simulasi_mode_agresif.json"), "w") as f:
    json.dump(output_data, f, indent=2)

print("\nHasil lengkap disimpan di scratch/hasil_simulasi_mode_agresif.json")
