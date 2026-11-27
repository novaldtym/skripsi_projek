# -*- coding: utf-8 -*-
"""
UJI FORENSIK PATH-DEPENDENT RIGOROUS:
Mengukur pergerakan SEBELUM kena target:
Berapa drawdown SEBELUM harga mencapai target +$8.50 atau +$10.00?
Berapa trade yang benar-benar mencapai target duluan sebelum kena drawdown tertentu?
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

# Ambil sinyal resmi
sig = np.where((p_buy - p_sell >= 0.08) & (gk_oos >= 0.85), 1,
      np.where((p_sell - p_buy >= 0.08) & (gk_oos >= 0.85), -1, 0))

indices = np.where(sig != 0)[0]
print(f"Total sinyal selektif yang dianalisis: {len(indices)}")

# UJI PATH PERGERAKAN NYATA:
# Untuk setiap target TP ($5, $7, $8.5, $10, $12, $15, $20):
# Cek berapa drawdown MAE yang terjadi SEBELUM target tersebut disentuh!
tp_targets = [5.0, 7.0, 8.5, 10.0, 12.0, 15.0, 20.0]

for target in tp_targets:
    hit_count = 0
    mae_before_hit = []
    
    for idx in indices:
        s = int(sig[idx])
        en_p = c_ext[idx]
        
        # Cari bar berapa pertama kali menyentuh target
        bar_hit = -1
        max_drawdown_so_far = 0.0
        
        for k in range(1, 49):
            j = idx + k
            if j >= n_p: break
            hi = h_ext[j]
            lo = l_ext[j]
            
            fav = (hi - en_p) if s == 1 else (en_p - lo)
            adv = (en_p - lo) if s == 1 else (hi - en_p)
            
            if adv > max_drawdown_so_far:
                max_drawdown_so_far = adv
                
            if fav >= target:
                bar_hit = k
                break
                
        if bar_hit != -1:
            hit_count += 1
            mae_before_hit.append(max_drawdown_so_far)
            
    mae_arr = np.array(mae_before_hit)
    hit_pct = hit_count / len(indices) * 100.0
    print(f"\nTarget TP +${target:4.1f}: Berhasil Disentuh oleh {hit_count} / {len(indices)} sinyal ({hit_pct:.1f}%)")
    print(f"  * Drawdown SEBELUM capai TP <= $3.00 : {(mae_arr <= 3.0).sum()} trade ({ (mae_arr <= 3.0).sum()/hit_count*100:.1f}%)")
    print(f"  * Drawdown SEBELUM capai TP <= $5.00 : {(mae_arr <= 5.0).sum()} trade ({ (mae_arr <= 5.0).sum()/hit_count*100:.1f}%)")
    print(f"  * Drawdown SEBELUM capai TP <= $7.00 : {(mae_arr <= 7.0).sum()} trade ({ (mae_arr <= 7.0).sum()/hit_count*100:.1f}%)")
    print(f"  * Drawdown SEBELUM capai TP <= $10.0 : {(mae_arr <= 10.0).sum()} trade ({ (mae_arr <= 10.0).sum()/hit_count*100:.1f}%)")
    print(f"  * Drawdown SEBELUM capai TP <= $12.0 : {(mae_arr <= 12.0).sum()} trade ({ (mae_arr <= 12.0).sum()/hit_count*100:.1f}%)")
    print(f"  * Median Drawdown sebelum TP        : ${np.median(mae_arr):.2f}")
    print(f"  * Rata-rata Drawdown sebelum TP      : ${np.mean(mae_arr):.2f}")
