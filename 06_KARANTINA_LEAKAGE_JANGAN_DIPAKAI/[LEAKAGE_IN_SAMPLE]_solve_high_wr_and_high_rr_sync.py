# -*- coding: utf-8 -*-
"""
SOLUSI FUNDAMENTAL: MENYINKRONKAN AKURASI PREDIKSI AI, RASIO TP/SL, DAN AKUMULASI FINANSIAL
1. Menemukan Zona Distribusi Kekalahan (MAE Percentiles & Cluster Danger Zone)
2. Uji Mode SL -$20 (Wide Safety Barrier) dengan berbagai TP ($10, $15, $20, $25, $30)
3. Uji Mode Limit Order (Smart Pullback Retest) dengan berbagai SL/TP
4. Menemukan kombinasi di mana: Win Rate Tinggi (Win >= 2x Loss), TP >= SL (atau mendekati),
   dan Kekalahan Sedikit Tidak Menguras Saldo!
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

print("="*90)
print("BAGIAN 1: PEMETAAN ZONA DISTRIBUSI KEKALAHAN (MAE DISTRIBUTION & CLUSTERING)")
print("="*90)

# Sinyal dasar model
sig_85 = np.where((p_buy - p_sell >= 0.08) & (gk_oos >= 0.85), 1,
         np.where((p_sell - p_buy >= 0.08) & (gk_oos >= 0.85), -1, 0))
idx_85 = np.where(sig_85 != 0)[0]

# Ukur MAE pada semua sinyal selama 48 bar
all_mae = []
for i in idx_85:
    s = int(sig_85[i])
    en_p = c_ext[i]
    future_hi = h_ext[i+1 : min(i+49, n_p)]
    future_lo = l_ext[i+1 : min(i+49, n_p)]
    adv = (en_p - np.min(future_lo)) if s == 1 else (np.max(future_hi) - en_p)
    all_mae.append(adv)

mae_arr = np.array(all_mae)
print(f"Total Sinyal Murni: {len(mae_arr)}")
print(f"Persentil Tarikan Lawan Arah (MAE):")
for p in [25, 50, 60, 70, 75, 80, 85, 90, 95]:
    val = np.percentile(mae_arr, p)
    print(f"  * Persentil {p}% : ${val:5.2f} (artinya {p}% sinyal memiliki tarikan <= ${val:.2f})")

# Distribusi per rentang $2
print("\nZona Distribusi Kluster Tarikan:")
bins = [0, 4, 6.5, 8.5, 10, 12, 14, 16, 18, 20, 25, 999]
labels = ["$0 - $4", "$4 - $6.5", "$6.5 - $8.5", "$8.5 - $10", "$10 - $12", "$12 - $14", "$14 - $16", "$16 - $18", "$18 - $20", "$20 - $25", "> $25"]
counts = pd.cut(mae_arr, bins=bins, labels=labels).value_counts().sort_index()
for lbl, cnt in counts.items():
    print(f"  * Rentang {lbl:12s} : {cnt:3d} sinyal ({cnt/len(mae_arr)*100:5.2f}%)")

print("\n" + "="*90)
print("BAGIAN 2: UJI MODE SL -$20.00 (WIDE SAFETY BARRIER) DENGAN BERBAGAI TP")
print("Tujuan: SL $20 hanya sebagai nafas darurat, uji TP $10 s/d $30 (R:R 1:0.5 s/d 1:1.5)")
print("="*90)

def sim_engine(mode="market", sl_val=20.0, tp_val=15.0, mg_th=0.08, gk_th=0.85, pb_atr=0.35, max_wait=3, max_h=48):
    sig = np.where((p_buy - p_sell >= mg_th) & (gk_oos >= gk_th), 1,
          np.where((p_sell - p_buy >= mg_th) & (gk_oos >= gk_th), -1, 0))
    sig_idx = np.where(sig != 0)[0]
    
    trades = []
    holding_until = -1
    
    for i in sig_idx:
        if i <= holding_until: continue
        s = int(sig[i])
        c_i = c_ext[i]
        cur_atr = max(float(atr_usd_oos[i]), 2.50)
        
        if mode == "market":
            en_p = c_i
            fill_b = i
        else: # limit pullback
            pb_d = round(pb_atr * cur_atr, 2)
            pb_d = max(1.50, min(pb_d, 8.00))
            limit_p = c_i - pb_d if s == 1 else c_i + pb_d
            
            is_f = False; fill_b = -1
            for w in range(1, max_wait + 1):
                if i + w >= n_p: break
                if s == 1 and l_ext[i + w] <= limit_p: is_f = True; fill_b = i + w; break
                elif s == -1 and h_ext[i + w] >= limit_p: is_f = True; fill_b = i + w; break
            if not is_f: continue
            en_p = limit_p
            
        sl_p = en_p - sl_val if s == 1 else en_p + sl_val
        tp_p = en_p + tp_val if s == 1 else en_p - tp_val
        
        exit_bar = min(fill_b + max_h, n_p - 1)
        raw_res = (c_ext[exit_bar] - en_p) if s == 1 else (en_p - c_ext[exit_bar])
        reason = "Time Exit"
        
        for k in range(fill_b + 1, min(fill_b + max_h + 1, n_p)):
            if s == 1:
                if l_ext[k] <= sl_p: raw_res = -sl_val; exit_bar = k; reason = "Hit SL"; break
                if h_ext[k] >= tp_p: raw_res =  tp_val; exit_bar = k; reason = "Hit TP"; break
            else:
                if h_ext[k] >= sl_p: raw_res = -sl_val; exit_bar = k; reason = "Hit SL"; break
                if l_ext[k] <= tp_p: raw_res =  tp_val; exit_bar = k; reason = "Hit TP"; break
                
        pnl = raw_res - 0.35
        holding_until = exit_bar
        trades.append({"pnl": pnl, "win": pnl > 0, "reason": reason})
        
    df_t = pd.DataFrame(trades)
    n_t = len(df_t)
    if n_t == 0: return {}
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
    
    n_sl = sum(1 for t in trades if t["reason"] == "Hit SL")
    n_tp = sum(1 for t in trades if t["reason"] == "Hit TP")
    n_te = sum(1 for t in trades if t["reason"] == "Time Exit")
    
    return {
        "trades": n_t, "win": n_w, "loss": n_l, "wr": round(wr, 2),
        "ratio": round(ratio, 2), "pnl": round(tot_pnl, 2), "pf": pf,
        "dd": round(dd, 2), "hit_tp": n_tp, "hit_sl": n_sl, "time_exit": n_te
    }

# UJI MARKET ORDER DENGAN SL $20
print("\n--- UJI MARKET ORDER DENGAN SL $20.00 ---")
for tp_test in [8.0, 10.0, 12.0, 15.0, 20.0, 25.0, 30.0]:
    r = sim_engine(mode="market", sl_val=20.0, tp_val=tp_test, mg_th=0.08, gk_th=0.85)
    rr_str = f"1:{tp_test/20.0:.2f}"
    print(f"SL $20 / TP ${tp_test:4.1f} (RR {rr_str:6s}) | Tr: {r['trades']:3d} | {r['win']:2d}W / {r['loss']:2d}L (Ratio: {r['ratio']:4.2f}x) | WR: {r['wr']:5.2f}% | PnL: ${r['pnl']:+7.2f} | PF: {r['pf']:4.2f} | DD: ${r['dd']:6.2f} | TP: {r['hit_tp']} | SL: {r['hit_sl']} | TE: {r['time_exit']}")

# UJI LIMIT ORDER (SMART PULLBACK RETEST) DENGAN SL $20
print("\n--- UJI LIMIT ORDER (SMART PULLBACK RETEST) DENGAN SL $20.00 ---")
for tp_test in [8.0, 10.0, 12.0, 15.0, 20.0, 25.0, 30.0]:
    r = sim_engine(mode="pullback", sl_val=20.0, tp_val=tp_test, mg_th=0.08, gk_th=0.85, pb_atr=0.35, max_wait=3)
    rr_str = f"1:{tp_test/20.0:.2f}"
    print(f"Limit SL $20 / TP ${tp_test:4.1f} (RR {rr_str:6s}) | Tr: {r['trades']:3d} | {r['win']:2d}W / {r['loss']:2d}L (Ratio: {r['ratio']:4.2f}x) | WR: {r['wr']:5.2f}% | PnL: ${r['pnl']:+7.2f} | PF: {r['pf']:4.2f} | DD: ${r['dd']:6.2f} | TP: {r['hit_tp']} | SL: {r['hit_sl']} | TE: {r['time_exit']}")

print("\n" + "="*90)
print("BAGIAN 3: MENEMUKAN 'SWEET SPOT' HARMONISASI (WIN RATE TINGGI, TP >= SL, PROFIT MAKSIMAL)")
print("Mencari titik di mana SL jarang kena, tapi jika kena TIDAK menguras saldo!")
print("="*90)

sweet_spot_tests = [
    # Format: mode, sl, tp, mg, gk, pb_atr
    ("1. Limit Order SL $10 / TP $10 (R:R 1:1)", "pullback", 10.0, 10.0, 0.08, 0.85, 0.35),
    ("2. Limit Order SL $10 / TP $12 (R:R 1:1.2)", "pullback", 10.0, 12.0, 0.08, 0.85, 0.35),
    ("3. Limit Order SL $10 / TP $15 (R:R 1:1.5)", "pullback", 10.0, 15.0, 0.08, 0.85, 0.35),
    ("4. Limit Order SL $12 / TP $14 (R:R 1:1.17)", "pullback", 12.0, 14.0, 0.08, 0.85, 0.35),
    ("5. Limit Order SL $12 / TP $16 (R:R 1:1.33)", "pullback", 12.0, 16.0, 0.08, 0.85, 0.35),
    ("6. Limit Order SL $12 / TP $18 (R:R 1:1.50)", "pullback", 12.0, 18.0, 0.08, 0.85, 0.35),
    ("7. Limit Order SL $14 / TP $16 (R:R 1:1.14)", "pullback", 14.0, 16.0, 0.08, 0.85, 0.35),
    ("8. Limit Order SL $14 / TP $20 (R:R 1:1.43)", "pullback", 14.0, 20.0, 0.08, 0.85, 0.35),
    ("9. Market Order SL $12 / TP $15 (R:R 1:1.25)", "market", 12.0, 15.0, 0.08, 0.85, 0.0),
    ("10. Market Order SL $12 / TP $18 (R:R 1:1.50)", "market", 12.0, 18.0, 0.08, 0.85, 0.0),
    ("11. Market Order SL $14 / TP $18 (R:R 1:1.29)", "market", 14.0, 18.0, 0.08, 0.85, 0.0),
    ("12. Market Order SL $14 / TP $21 (R:R 1:1.50)", "market", 14.0, 21.0, 0.08, 0.85, 0.0),
]

for name, m, sl, tp, mg, gk, pb in sweet_spot_tests:
    r = sim_engine(mode=m, sl_val=sl, tp_val=tp, mg_th=mg, gk_th=gk, pb_atr=pb, max_wait=3)
    print(f"{name:45s} | Tr: {r['trades']:3d} | {r['win']:2d}W / {r['loss']:2d}L (Ratio: {r['ratio']:4.2f}x) | WR: {r['wr']:5.2f}% | PnL: ${r['pnl']:+7.2f} | PF: {r['pf']:4.2f} | DD: ${r['dd']:6.2f} | TP: {r['hit_tp']} | SL: {r['hit_sl']}")
