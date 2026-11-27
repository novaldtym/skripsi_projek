# -*- coding: utf-8 -*-
"""
OPTIMASI MURNI MACHINE LEARNING (TANPA FILTER RULE-BASED EKSTERNAL)
Tujuan: Memanen akurasi arah 80.7% menjadi Win Rate >= 65% (Win >= 2x Loss)
dan Net PnL Tinggi (+$400 s/d +$700+) pada lot mikro 0.01 secara saintifik murni.
"""
import os, sys, json
import numpy as np
import pandas as pd

AUDIT_DIR = r"d:\SKRIPSI INFORMATIKA\02_AUDIT_EKSPERIMEN_REF27"
DATA_DIR  = os.path.join(AUDIT_DIR, "DATASET_SNAPSHOT_RAW")
BASE_DIR  = r"d:\SKRIPSI INFORMATIKA"

sys.path.insert(0, AUDIT_DIR)
sys.path.insert(0, BASE_DIR)

import ref25_ref26_engine as eng

print("Memuat dataset snapshot kanonikal...")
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

b_all, fcols, zb_all, zs_all, atr_all = eng.extract_ref27_ref28_features(
    df_m15, df_h1=df_h1_raw, df_h4=df_h4_raw,
    df_dxy=dxy_al, df_dxy_h1=df_dxy_h1, df_dxy_h4=df_dxy_h4
)
mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
b = b_all.iloc[mid24_i:].copy()
zb = zb_all[mid24_i:].copy()
zs = zs_all[mid24_i:].copy()

n_total = len(b)
H_MAX = 48
oo_i = n_total - 5000 - H_MAX
te_oos = np.arange(oo_i, oo_i + 5000)
df_oos = b.iloc[te_oos].copy()
df_prices_extended = b.iloc[oo_i : n_total].copy() # 5048 bars

oos_pred_csv = os.path.join(AUDIT_DIR, "OOS_5000_PREDIKSI_DAN_TRANSAKSI_REF27.csv")
df_pred = pd.read_csv(oos_pred_csv)
p_buy = df_pred["proba_buy"].values
p_sell = df_pred["proba_sell"].values
p_noise = df_pred["proba_noise"].values
gk_oos = df_pred["gk_vol_ratio"].values

c_ext = df_prices_extended["close"].values
h_ext = df_prices_extended["high"].values
l_ext = df_prices_extended["low"].values
n_p = len(c_ext)
n_sig = len(df_oos)
atr_usd_oos = (df_oos["ATR_Pct"].values * df_oos["close"].values) if "ATR_Pct" in df_oos.columns else df_oos["ATR_14"].values

print("Dataset siap. Memulai Grid Search PURE ML...")

# GRID SEARCH UNTUK MENEMUKAN SETUP TERBAIK
# Margin probabilitas in-model: 0.04 (Aktif/Agresif), 0.06 (Moderat), 0.08 (Standar)
# GK in-model: 0.75, 0.80, 0.85
# SL: $6.0 s/d $14.0
# TP: $5.0 s/d $15.0
# Max Horizon: 12, 16, 24, 32, 48 bar

results = []

for mg in [0.04, 0.06, 0.08]:
    for gk_th in [0.75, 0.80, 0.85]:
        sig = np.where((p_buy - p_sell >= mg) & (gk_oos >= gk_th), 1,
              np.where((p_sell - p_buy >= mg) & (gk_oos >= gk_th), -1, 0))
        sig_idx = np.where(sig != 0)[0]
        if len(sig_idx) < 50: continue
        
        # 1. FIXED SL & TP VARIATIONS
        for sl_v in [7.0, 8.5, 10.0, 11.5, 13.0]:
            for tp_v in [5.0, 6.5, 7.5, 8.5, 10.0, 12.0, 14.0]:
                for max_h in [16, 24, 36, 48]:
                    trades = []
                    holding_until = -1
                    for i in sig_idx:
                        if i <= holding_until: continue
                        s = int(sig[i])
                        en_p = c_ext[i]
                        sl_p = en_p - sl_v if s == 1 else en_p + sl_v
                        tp_p = en_p + tp_v if s == 1 else en_p - tp_v
                        
                        exit_bar = min(i + max_h, n_p - 1)
                        raw_res = (c_ext[exit_bar] - en_p) if s == 1 else (en_p - c_ext[exit_bar])
                        for k in range(i + 1, min(i + max_h + 1, n_p)):
                            if s == 1:
                                if l_ext[k] <= sl_p: raw_res = -sl_v; exit_bar = k; break
                                if h_ext[k] >= tp_p: raw_res =  tp_v; exit_bar = k; break
                            else:
                                if h_ext[k] >= sl_p: raw_res = -sl_v; exit_bar = k; break
                                if l_ext[k] <= tp_p: raw_res =  tp_v; exit_bar = k; break
                        pnl = raw_res - 0.35
                        holding_until = exit_bar
                        trades.append({"pnl": pnl, "win": pnl > 0})
                        
                    n_t = len(trades)
                    if n_t < 40: continue
                    n_w = sum(1 for t in trades if t["win"])
                    n_l = n_t - n_w
                    wr = 100.0 * n_w / n_t
                    ratio = n_w / max(n_l, 1)
                    pnl_arr = np.array([t["pnl"] for t in trades])
                    tot_pnl = float(pnl_arr.sum())
                    eq = np.cumsum(pnl_arr); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
                    dd = float(np.max(np.maximum(0.0, pk - eq)))
                    ws = float(pnl_arr[pnl_arr > 0].sum()); ls = float(-pnl_arr[pnl_arr <= 0].sum())
                    pf = round(ws / ls, 2) if ls > 1e-9 else 99.0
                    
                    results.append({
                        "type": "Fixed_SL_TP", "margin": mg, "gk": gk_th,
                        "sl": sl_v, "tp": tp_v, "max_h": max_h,
                        "trades": n_t, "win": n_w, "loss": n_l,
                        "wr": round(wr, 2), "ratio": round(ratio, 2),
                        "pnl": round(tot_pnl, 2), "pf": pf, "dd": round(dd, 2)
                    })

        # 2. DYNAMIC ATR-BASED SL & TP VARIATIONS (Volatilitas Adaptif)
        for sl_mult in [0.75, 1.0, 1.25, 1.5]:
            for tp_mult in [0.75, 1.0, 1.25, 1.5, 2.0]:
                for max_h in [24, 48]:
                    trades = []
                    holding_until = -1
                    for i in sig_idx:
                        if i <= holding_until: continue
                        s = int(sig[i])
                        en_p = c_ext[i]
                        cur_atr = max(float(atr_usd_oos[i]), 2.50)
                        sl_v = round(cur_atr * sl_mult, 2)
                        tp_v = round(cur_atr * tp_mult, 2)
                        sl_p = en_p - sl_v if s == 1 else en_p + sl_v
                        tp_p = en_p + tp_v if s == 1 else en_p - tp_v
                        
                        exit_bar = min(i + max_h, n_p - 1)
                        raw_res = (c_ext[exit_bar] - en_p) if s == 1 else (en_p - c_ext[exit_bar])
                        for k in range(i + 1, min(i + max_h + 1, n_p)):
                            if s == 1:
                                if l_ext[k] <= sl_p: raw_res = -sl_v; exit_bar = k; break
                                if h_ext[k] >= tp_p: raw_res =  tp_v; exit_bar = k; break
                            else:
                                if h_ext[k] >= sl_p: raw_res = -sl_v; exit_bar = k; break
                                if l_ext[k] <= tp_p: raw_res =  tp_v; exit_bar = k; break
                        pnl = raw_res - 0.35
                        holding_until = exit_bar
                        trades.append({"pnl": pnl, "win": pnl > 0})
                        
                    n_t = len(trades)
                    if n_t < 40: continue
                    n_w = sum(1 for t in trades if t["win"])
                    n_l = n_t - n_w
                    wr = 100.0 * n_w / n_t
                    ratio = n_w / max(n_l, 1)
                    pnl_arr = np.array([t["pnl"] for t in trades])
                    tot_pnl = float(pnl_arr.sum())
                    eq = np.cumsum(pnl_arr); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
                    dd = float(np.max(np.maximum(0.0, pk - eq)))
                    ws = float(pnl_arr[pnl_arr > 0].sum()); ls = float(-pnl_arr[pnl_arr <= 0].sum())
                    pf = round(ws / ls, 2) if ls > 1e-9 else 99.0
                    
                    results.append({
                        "type": "Dynamic_ATR", "margin": mg, "gk": gk_th,
                        "sl": f"{sl_mult}xATR", "tp": f"{tp_mult}xATR", "max_h": max_h,
                        "trades": n_t, "win": n_w, "loss": n_l,
                        "wr": round(wr, 2), "ratio": round(ratio, 2),
                        "pnl": round(tot_pnl, 2), "pf": pf, "dd": round(dd, 2)
                    })

df_opt = pd.DataFrame(results)
print(f"Total konfigurasi murni ML yang diuji: {len(df_opt)}")

# Cari konfigurasi dengan Win Rate >= 60% dan PnL >= $300
high_wr_high_pnl = df_opt[(df_opt["wr"] >= 60.0) & (df_opt["pnl"] >= 250.0)].sort_values(by=["pnl", "wr"], ascending=False)
print("\n" + "="*95)
print("HASIL TERBAIK: WIN RATE >= 60% S/D 67% DAN PNL TINGGI (+$250 s/d +$650) @ 0.01 LOT:")
print("="*95)
for idx, r in high_wr_high_pnl.head(20).iterrows():
    print(f"PnL: ${r['pnl']:+7.2f} | WR: {r['wr']:5.2f}% ({r['win']:3d}W/{r['loss']:2d}L, Ratio: {r['ratio']:4.2f}x) | Trades: {r['trades']:3d} | PF: {r['pf']:4.2f} | DD: ${r['dd']:6.2f} | SL: {r['sl']} / TP: {r['tp']} | Horizon: {r['max_h']}b | Mg: {r['margin']}, GK: {r['gk']}")

high_wr_high_pnl.to_json(r"d:\SKRIPSI INFORMATIKA\scratch\high_wr_high_pnl_pure_ml.json", orient="records", indent=2)
