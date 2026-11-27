# -*- coding: utf-8 -*-
"""
FORENSIK KLASIFIKASI MFE & MAE PER SELISIH $2 UNTUK REF-27 DAN REF-28
PADA DATASET KANONIKAL 5.000 BAR OOS (+ 48 FORWARD BUFFER)

1. Menghitung distribusi capaian Take Profit per selisih $2 ($2, $4, $6, ..., $30).
2. Menghitung distribusi tarikan Stop Loss (MAE) per selisih $2 ($2, $4, $6, ..., $20, >$20).
3. Mengukur First-Touch Matrix (Win Rate murni: siapa yang kena duluan antara TP vs SL).
4. Membandingkan secara langsung performa REF-27 (LightGBM) vs REF-28 (Ensemble LGBM+XGB).
"""
import os, sys, json, joblib
import numpy as np
import pandas as pd

AUDIT_DIR = r"d:\SKRIPSI INFORMATIKA\02_AUDIT_EKSPERIMEN_REF27"
DATA_DIR  = os.path.join(AUDIT_DIR, "DATASET_SNAPSHOT_RAW")
BASE_DIR  = r"d:\SKRIPSI INFORMATIKA"

sys.path.insert(0, AUDIT_DIR)
sys.path.insert(0, BASE_DIR)

import ref25_ref26_engine as eng

# 1. Load Data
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

c_ext = df_prices_extended["close"].values
h_ext = df_prices_extended["high"].values
l_ext = df_prices_extended["low"].values
n_p = len(c_ext)
n_sig = len(df_oos)

# Load Models
m27 = joblib.load(os.path.join(BASE_DIR, "model_m15_skripsi_v27.pkl"))
m28 = joblib.load(os.path.join(BASE_DIR, "model_m15_pro_v28.pkl"))

X_oos = df_oos[m27.feature_cols].values.astype(float)
gk_oos = df_oos["GK_Vol_Ratio"].values.astype(float)

p27 = m27.predict_proba(X_oos)
p28 = m28.predict_proba(X_oos)

# Model 27 Signals
p_buy_27 = p27[:, 1]; p_sell_27 = p27[:, 2]
sig_27 = np.where((p_buy_27 - p_sell_27 >= 0.08) & (gk_oos >= 0.85), 1,
         np.where((p_sell_27 - p_buy_27 >= 0.08) & (gk_oos >= 0.85), -1, 0))

# Model 28 Signals
p_buy_28 = p28[:, 1]; p_sell_28 = p28[:, 2]
sig_28 = np.where((p_buy_28 - p_sell_28 >= 0.08) & (gk_oos >= 0.85), 1,
         np.where((p_sell_28 - p_buy_28 >= 0.08) & (gk_oos >= 0.85), -1, 0))

print(f"Total Bar OOS: {n_sig}")
print(f"Sinyal Selektif REF-27: {(sig_27 != 0).sum()} (Buy: {(sig_27 == 1).sum()}, Sell: {(sig_27 == -1).sum()})")
print(f"Sinyal Selektif REF-28: {(sig_28 != 0).sum()} (Buy: {(sig_28 == 1).sum()}, Sell: {(sig_28 == -1).sum()})")

def analyze_signals_per_step(sig_arr, name="REF-27"):
    idx_list = np.where(sig_arr != 0)[0]
    n_signals = len(idx_list)
    
    # 1. Catat Max Favorable Excursion (MFE) dan Max Adverse Excursion (MAE) dalam 48 bar
    mfes = []
    maes = []
    
    for i in idx_list:
        s = int(sig_arr[i])
        en = c_ext[i]
        future_h = h_ext[i+1 : min(i+49, n_p)]
        future_l = l_ext[i+1 : min(i+49, n_p)]
        
        mfe = (np.max(future_h) - en) if s == 1 else (en - np.min(future_l))
        mae = (en - np.min(future_l)) if s == 1 else (np.max(future_h) - en)
        
        mfes.append(mfe)
        maes.append(mae)
        
    mfe_arr = np.array(mfes)
    mae_arr = np.array(maes)
    
    print("\n" + "="*95)
    print(f"ANALISIS FORENSIK PERGERAKAN HARGA MURNI: {name} ({n_signals} SINYAL)")
    print("="*95)
    
    # A. Klasifikasi Capaian TP per selisih $2 ($2 s/d $30)
    print("\n--- A. KLASIFIKASI CAPAIAN TAKE PROFIT (MFE) DALAM 48 BAR (75 MENIT - 12 JAM) ---")
    tp_steps = list(range(2, 32, 2))
    for tp in tp_steps:
        cnt = (mfe_arr >= tp).sum()
        pct = cnt / n_signals * 100.0
        print(f"Target +${tp:2d}.00 : Disentuh oleh {cnt:3d} dari {n_signals} sinyal ({pct:5.1f}%)")
        
    # B. Klasifikasi Tarikan Lawan Arah (MAE) per selisih $2
    print("\n--- B. KLASIFIKASI TARIKAN LAWAN ARAH MAKSIMUM (MAE) DALAM 48 BAR ---")
    mae_bins = [0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 999]
    mae_labels = ["$ 0 - $ 2", "$ 2 - $ 4", "$ 4 - $ 6", "$ 6 - $ 8", "$ 8 - $10", 
                  "$10 - $12", "$12 - $14", "$14 - $16", "$16 - $18", "$18 - $20", "> $20"]
    counts = pd.cut(mae_arr, bins=mae_bins, labels=mae_labels).value_counts().sort_index()
    cum_pct = 0.0
    for lbl, cnt in counts.items():
        pct = cnt / n_signals * 100.0
        cum_pct += pct
        print(f"Tarikan {lbl:10s} : {cnt:3d} sinyal ({pct:5.1f}%) | Kumulatif <= batas atas: {cum_pct:5.1f}%")
        
    # C. FIRST-TOUCH MATRIX (WIN RATE MURNI: SIAPA MENANG DULUAN ANTARA TP vs SL)
    print("\n--- C. FIRST-TOUCH WIN RATE MATRIX (PROBABILITAS TP TERSENTUH SEBELUM SL) ---")
    print("Matriks ini menjawab: Jika kita pasang SL $X dan TP $Y, berapa % trade yang MENANG DULUAN?")
    
    test_sls = [4.0, 6.0, 8.0, 10.0, 12.0, 14.0, 16.0, 18.0, 20.0]
    test_tps = [4.0, 6.0, 8.0, 10.0, 12.0, 14.0, 16.0, 18.0, 20.0]
    
    matrix = {}
    for sl in test_sls:
        matrix[sl] = {}
        for tp in test_tps:
            tp_first = 0
            sl_first = 0
            for i in idx_list:
                s = int(sig_arr[i])
                en = c_ext[i]
                hit = 0 # 1=tp, -1=sl
                for k in range(1, 49):
                    j = i + k
                    if j >= n_p: break
                    hi = h_ext[j]; lo = l_ext[j]
                    if s == 1:
                        if lo <= en - sl: hit = -1; break
                        if hi >= en + tp: hit =  1; break
                    else:
                        if hi >= en + sl: hit = -1; break
                        if lo <= en - tp: hit =  1; break
                if hit == 1: tp_first += 1
                elif hit == -1: sl_first += 1
            tot = tp_first + sl_first
            wr = (tp_first / tot * 100.0) if tot > 0 else 0.0
            matrix[sl][tp] = {"tp_cnt": tp_first, "sl_cnt": sl_first, "wr": round(wr, 1)}
            
    df_wr = pd.DataFrame({f"TP ${int(tp)}": [matrix[sl][tp]["wr"] for sl in test_sls] for tp in test_tps},
                         index=[f"SL ${int(sl)}" for sl in test_sls])
    print("\nTabel Persentase Win Rate First-Touch (%):")
    print(df_wr.to_string())
    
    return {"mfe": mfe_arr, "mae": mae_arr, "matrix": matrix}

res_27 = analyze_signals_per_step(sig_27, "REF-27 (LightGBM Usulan Skripsi)")
res_28 = analyze_signals_per_step(sig_28, "REF-28 (PRO-V28 Ensemble 60% LGBM + 40% XGB)")
