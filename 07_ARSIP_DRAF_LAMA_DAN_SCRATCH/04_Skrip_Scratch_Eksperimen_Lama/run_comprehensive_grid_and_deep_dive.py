# -*- coding: utf-8 -*-
"""
COMPREHENSIVE FORENSIC GRID SWEEP & DEEP DIVE:
1. Memetakan zona batas SL minimum dan maksimum (Danger Zone wick vs Reversal Zone).
2. Mengecek performa Mode Limit Order vs Market Order pada rentang SL [$8 s/d $20] dan TP [$8 s/d $20].
3. Mengecek performa variasi konfiansi AI (Margin 0.08, 0.10, 0.12, 0.15).
4. Menyaring kombinasi terbaik yang memenuhi:
   - Win Rate tinggi (Win >= 2x Loss atau mendekatinya)
   - Rasio seimbang / TP >= SL (agar kekalahan tidak menguras saldo)
   - PnL optimal pada lot 0.01
   - Drawdown rendah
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

n_total = len(b)
H_MAX = 48
oo_i = n_total - 5000 - H_MAX
te_oos = np.arange(oo_i, oo_i + 5000)
df_oos = b.iloc[te_oos].copy()
df_prices_extended = b.iloc[oo_i : n_total].copy()

oos_pred_csv = os.path.join(AUDIT_DIR, "OOS_5000_PREDIKSI_DAN_TRANSAKSI_REF27.csv")
df_pred = pd.read_csv(oos_pred_csv)
p_buy = df_pred["proba_buy"].values
p_sell = df_pred["proba_sell"].values
gk_oos = df_pred["gk_vol_ratio"].values

c_ext = df_prices_extended["close"].values
h_ext = df_prices_extended["high"].values
l_ext = df_prices_extended["low"].values
n_p = len(c_ext)
atr_usd_oos = (df_oos["ATR_Pct"].values * df_oos["close"].values) if "ATR_Pct" in df_oos.columns else df_oos["ATR_14"].values

def run_sim(mode="market", sl=10.0, tp=10.0, mg=0.08, gk=0.85, pb_atr=0.35, max_wait=3):
    sig = np.where((p_buy - p_sell >= mg) & (gk_oos >= gk), 1,
          np.where((p_sell - p_buy >= mg) & (gk_oos >= gk), -1, 0))
    sig_idx = np.where(sig != 0)[0]
    trades = []
    holding_until = -1
    for i in sig_idx:
        if i <= holding_until: continue
        s = int(sig[i])
        c_i = c_ext[i]
        cur_atr = max(float(atr_usd_oos[i]), 2.50)
        if mode == "market":
            en_p = c_i; fill_b = i
        else:
            pb_d = max(1.50, min(round(pb_atr * cur_atr, 2), 8.00))
            limit_p = c_i - pb_d if s == 1 else c_i + pb_d
            is_f = False; fill_b = -1
            for w in range(1, max_wait + 1):
                if i + w >= n_p: break
                if s == 1 and l_ext[i + w] <= limit_p: is_f = True; fill_b = i + w; break
                elif s == -1 and h_ext[i + w] >= limit_p: is_f = True; fill_b = i + w; break
            if not is_f: continue
            en_p = limit_p
        sl_p = en_p - sl if s == 1 else en_p + sl
        tp_p = en_p + tp if s == 1 else en_p - tp
        exit_bar = min(fill_b + 48, n_p - 1)
        raw_res = (c_ext[exit_bar] - en_p) if s == 1 else (en_p - c_ext[exit_bar])
        reason = "Time Exit"
        for k in range(fill_b + 1, min(fill_b + 49, n_p)):
            if s == 1:
                if l_ext[k] <= sl_p: raw_res = -sl; exit_bar = k; reason = "Hit SL"; break
                if h_ext[k] >= tp_p: raw_res =  tp; exit_bar = k; reason = "Hit TP"; break
            else:
                if h_ext[k] >= sl_p: raw_res = -sl; exit_bar = k; reason = "Hit SL"; break
                if l_ext[k] <= tp_p: raw_res =  tp; exit_bar = k; reason = "Hit TP"; break
        pnl = raw_res - 0.35
        holding_until = exit_bar
        trades.append({"pnl": pnl, "win": pnl > 0, "reason": reason, "raw": raw_res})
    if not trades: return None
    n_t = len(trades)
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
    
    avg_win = float(pnl_arr[pnl_arr > 0].mean()) if n_w > 0 else 0.0
    avg_loss = float(pnl_arr[pnl_arr <= 0].mean()) if n_l > 0 else 0.0
    
    return {
        "mode": mode, "sl": sl, "tp": tp, "mg": mg, "trades": n_t, "w": n_w, "l": n_l,
        "wr": round(wr, 1), "ratio": round(ratio, 2), "pnl": round(tot_pnl, 2),
        "pf": pf, "dd": round(dd, 2), "avg_w": round(avg_win, 2), "avg_l": round(avg_loss, 2)
    }

# Eksekusi Grid
all_results = []
for m in ["market", "pullback"]:
    for sl in [8.0, 10.0, 12.0, 14.0, 16.0, 18.0, 20.0]:
        for tp in [8.0, 10.0, 12.0, 14.0, 16.0, 18.0, 20.0]:
            r = run_sim(mode=m, sl=sl, tp=tp, mg=0.08, gk=0.85)
            if r: all_results.append(r)

df = pd.DataFrame(all_results)

print("="*105)
print("1. TOP KANDIDAT: WIN RATE >= 65% (WIN MINIMAL ~2X DARI LOSS) DENGAN PROFIT POSITIF")
print("="*105)
top_wr = df[(df["wr"] >= 65.0) & (df["pnl"] > 0)].sort_values(["wr", "pnl"], ascending=[False, False])
print(top_wr[["mode", "sl", "tp", "trades", "w", "l", "ratio", "wr", "pnl", "pf", "dd", "avg_w", "avg_l"]].to_string(index=False))

print("\n" + "="*105)
print("2. TOP KANDIDAT: RASIO SEIMBANG ATAU TP >= SL (R:R >= 1.0) DENGAN PnL TERTINGGI")
print("="*105)
top_rr = df[(df["tp"] >= df["sl"]) & (df["pnl"] > 150)].sort_values("pnl", ascending=False)
print(top_rr[["mode", "sl", "tp", "trades", "w", "l", "ratio", "wr", "pnl", "pf", "dd", "avg_w", "avg_l"]].to_string(index=False))

print("\n" + "="*105)
print("3. UJI VARIASI KONFIANSI AI (MARGIN AMBANG BATAS: 0.08, 0.10, 0.12, 0.14)")
print("Melihat apakah saat AI sangat yakin, Win Rate melonjak tinggi pada TP >= SL")
print("="*105)
conviction_results = []
for mg_th in [0.08, 0.10, 0.12, 0.14]:
    for m in ["market", "pullback"]:
        for sl, tp in [(10.0, 10.0), (12.0, 12.0), (10.0, 12.0), (12.0, 15.0), (16.0, 12.0), (20.0, 10.0), (20.0, 12.0)]:
            r = run_sim(mode=m, sl=sl, tp=tp, mg=mg_th, gk=0.85)
            if r: conviction_results.append(r)

df_c = pd.DataFrame(conviction_results)
print(df_c[df_c["wr"] >= 60.0].sort_values(["wr", "pnl"], ascending=[False, False])[["mg", "mode", "sl", "tp", "trades", "w", "l", "ratio", "wr", "pnl", "pf", "dd"]].to_string(index=False))
