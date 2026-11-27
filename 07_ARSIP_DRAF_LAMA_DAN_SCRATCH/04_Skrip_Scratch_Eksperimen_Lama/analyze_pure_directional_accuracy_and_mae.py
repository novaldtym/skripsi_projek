# -*- coding: utf-8 -*-
"""
Analisis Murni Prediksi Arah (Pure Directional Accuracy) & Analisis MAE/MFE (Drawdown vs Profit)
Pada 5.000 Bar OOS Resmi Kanonikal REF-27 (5.048 Bar Extended, Bebas Lookahead).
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

# Load OOS predictions from canonical CSV
oos_pred_csv = os.path.join(AUDIT_DIR, "OOS_5000_PREDIKSI_DAN_TRANSAKSI_REF27.csv")
df_pred = pd.read_csv(oos_pred_csv)
p_buy = df_pred["proba_buy"].values
p_sell = df_pred["proba_sell"].values
p_noise = df_pred["proba_noise"].values
gk_oos = df_pred["gk_vol_ratio"].values
actual_labels = df_pred["actual_label_y3"].values # 0=Noise, 1=Buy, 2=Sell

c_ext = df_prices_extended["close"].values
h_ext = df_prices_extended["high"].values
l_ext = df_prices_extended["low"].values
o_ext = df_prices_extended["open"].values
n_p = len(c_ext)
n_sig = len(df_oos)

print(f"Dataset siap. OOS bars: {n_sig}, Extended bars: {n_p}")

# ==============================================================================
# BAGIAN 1: PURE DIRECTIONAL ACCURACY ANALYSIS (BENAR/SALAH ARAH TANPA TP/SL)
# ==============================================================================
print("\n" + "="*85)
print("BAGIAN 1: ANALISIS AKURASI ARAH MURNI (PURE DIRECTIONAL ACCURACY)")
print("Mengukur apakah prediksi AI benar searah harga TANPA dipengaruhi kena SL duluan")
print("="*85)

def evaluate_pure_direction(margin_thr=0.08, gk_thr=0.85):
    # Filter sinyal
    sig = np.where((p_buy - p_sell >= margin_thr) & (gk_oos >= gk_thr), 1,
          np.where((p_sell - p_buy >= margin_thr) & (gk_oos >= gk_thr), -1, 0))
    
    indices = np.where(sig != 0)[0]
    n_signals = len(indices)
    if n_signals == 0:
        return {}
        
    mfe_list = []
    mae_list = []
    ret48_list = []
    ret24_list = []
    ret12_list = []
    mfe_gt_mae = 0
    dir_win_48 = 0
    dir_win_24 = 0
    dir_win_12 = 0
    label_match = 0
    
    records = []
    
    for i in indices:
        s = int(sig[i])
        en_p = c_ext[i] # entry close
        
        # Cek ke depan 48 bar
        future_highs = h_ext[i + 1 : i + 49]
        future_lows  = l_ext[i + 1 : i + 49]
        future_closes = c_ext[i + 1 : i + 49]
        
        if s == 1: # BUY
            mfe = float(np.max(future_highs) - en_p)
            mae = float(en_p - np.min(future_lows))
            r48 = float(future_closes[-1] - en_p)
            r24 = float(future_closes[min(23, len(future_closes)-1)] - en_p)
            r12 = float(future_closes[min(11, len(future_closes)-1)] - en_p)
            true_label = 1
        else: # SELL
            mfe = float(en_p - np.min(future_lows))
            mae = float(np.max(future_highs) - en_p)
            r48 = float(en_p - future_closes[-1])
            r24 = float(en_p - future_closes[min(23, len(future_closes)-1)])
            r12 = float(en_p - future_closes[min(11, len(future_closes)-1)])
            true_label = 2
            
        mfe_list.append(mfe)
        mae_list.append(mae)
        ret48_list.append(r48)
        ret24_list.append(r24)
        ret12_list.append(r12)
        
        if mfe > mae: mfe_gt_mae += 1
        if r48 > 0: dir_win_48 += 1
        if r24 > 0: dir_win_24 += 1
        if r12 > 0: dir_win_12 += 1
        if actual_labels[i] == true_label: label_match += 1
        
        records.append({
            "bar_idx": int(i),
            "side": "BUY" if s == 1 else "SELL",
            "entry_p": en_p,
            "mfe": mfe,
            "mae": mae,
            "r48": r48,
            "actual_label": int(actual_labels[i])
        })
        
    mfe_arr = np.array(mfe_list)
    mae_arr = np.array(mae_list)
    ret48_arr = np.array(ret48_list)
    
    return {
        "n_signals": n_signals,
        "label_match_pct": round(100.0 * label_match / n_signals, 2),
        "dir_win_48_pct": round(100.0 * dir_win_48 / n_signals, 2),
        "dir_win_24_pct": round(100.0 * dir_win_24 / n_signals, 2),
        "dir_win_12_pct": round(100.0 * dir_win_12 / n_signals, 2),
        "mfe_gt_mae_pct": round(100.0 * mfe_gt_mae / n_signals, 2),
        "mean_mfe": round(float(np.mean(mfe_arr)), 2),
        "median_mfe": round(float(np.median(mfe_arr)), 2),
        "mean_mae": round(float(np.mean(mae_arr)), 2),
        "median_mae": round(float(np.median(mae_arr)), 2),
        "mean_return_48": round(float(np.mean(ret48_arr)), 2),
        "records": records
    }

for name, m, g in [
    ("Standar Disiplin Skripsi (Margin >= 0.08, GK >= 0.85)", 0.08, 0.85),
    ("Agresif Aktif (Margin >= 0.04, GK >= 0.75)",            0.04, 0.75),
    ("Moderat (Margin >= 0.06, GK >= 0.80)",                  0.06, 0.80),
    ("Sniper Ketat (Margin >= 0.12, GK >= 0.85)",             0.12, 0.85),
]:
    res = evaluate_pure_direction(m, g)
    print(f"\n[{name}] -> Total Sinyal: {res['n_signals']}")
    print(f"  * Kecocokan Label Triple Barrier Asli : {res['label_match_pct']}%")
    print(f"  * Arah Benar di Bar 48 (Return > 0)   : {res['dir_win_48_pct']}% (Rata-rata Return: ${res['mean_return_48']:+.2f})")
    print(f"  * Arah Benar di Bar 24 (6 Jam)        : {res['dir_win_24_pct']}%")
    print(f"  * Dominasi MFE > MAE (Lari > Tarik)   : {res['mfe_gt_mae_pct']}%")
    print(f"  * Potensi Lari Untung (MFE)            : Rata-rata ${res['mean_mfe']} | Median ${res['median_mfe']}")
    print(f"  * Tarikan Drawdown Lawan (MAE)         : Rata-rata ${res['mean_mae']} | Median ${res['median_mae']}")

# ==============================================================================
# BAGIAN 2: FORENSIK KENAPA BISA KENA SL DULUAN (DISTRIBUSI MAE)
# ==============================================================================
print("\n" + "="*85)
print("BAGIAN 2: BEDAH FORENSIK KENAPA KENA SL DULUAN (WICK-OUT DEPTH)")
print("="*85)

# Ambil data sinyal standar skripsi
res_std = evaluate_pure_direction(0.08, 0.85)
records = res_std["records"]

# Filter trade yang ARAHNYA BENAR (MFE >= $8.50 atau Return48 > 0)
right_direction = [r for r in records if r["mfe"] >= 8.50]
n_right = len(right_direction)
print(f"Dari {len(records)} sinyal, sebanyak {n_right} ({n_right/len(records)*100:.1f}%) BERHASIL LARI >= $8.50 searah prediksi!")

# Cek berapa kedalaman tarikan (drawdown MAE) sebelum/saat lari
mae_vals = [r["mae"] for r in right_direction]
mae_arr = np.array(mae_vals)

print("\nDistribusi Kedalaman Drawdown (MAE) pada Sinyal yang Arahnya BENAR:")
print(f"  * Tarikan <= $4.50 (Aman untuk SL ketat)    : {(mae_arr <= 4.50).sum()} ({ (mae_arr <= 4.50).sum()/n_right*100:.1f}% )")
print(f"  * Tarikan <= $6.50 (SL $6.50 lama)          : {(mae_arr <= 6.50).sum()} ({ (mae_arr <= 6.50).sum()/n_right*100:.1f}% )")
print(f"  * Tarikan antara $6.50 s/d $10.00 (KORBAN WICK-OUT): {((mae_arr > 6.50) & (mae_arr <= 10.00)).sum()} ({ ((mae_arr > 6.50) & (mae_arr <= 10.00)).sum()/n_right*100:.1f}% )")
print(f"  * Tarikan antara $10.00 s/d $14.00          : {((mae_arr > 10.00) & (mae_arr <= 14.00)).sum()} ({ ((mae_arr > 10.00) & (mae_arr <= 14.00)).sum()/n_right*100:.1f}% )")
print(f"  * Tarikan > $14.00                          : {(mae_arr > 14.00).sum()} ({ (mae_arr > 14.00).sum()/n_right*100:.1f}% )")

# ==============================================================================
# BAGIAN 3: UJI SOLUSI AGAR TIDAK KENA SL DULUAN (OPTIMAL SL/TP MATRIKS)
# ==============================================================================
print("\n" + "="*85)
print("BAGIAN 3: UJI SOLUSI MATEMATIS AGAR TIDAK KENA SL DULUAN")
print("Menguji kombinasi SL yang memberi ruang napas bagi volatilitas XAUUSD")
print("="*85)

def run_custom_simulation(sl_usd, tp_usd, margin_thr=0.08, gk_thr=0.85, friction=0.35, max_bars=48):
    sig = np.where((p_buy - p_sell >= margin_thr) & (gk_oos >= gk_thr), 1,
          np.where((p_sell - p_buy >= margin_thr) & (gk_oos >= gk_thr), -1, 0))
    trades = []
    holding_until = -1
    
    for i in range(n_sig):
        if i <= holding_until: continue
        s = int(sig[i])
        if s == 0: continue
        
        en_p = c_ext[i]
        sl_p = en_p - sl_usd if s == 1 else en_p + sl_usd
        tp_p = en_p + tp_usd if s == 1 else en_p - tp_usd
        
        exit_bar = min(i + max_bars, n_p - 1)
        raw_res = (c_ext[exit_bar] - en_p) if s == 1 else (en_p - c_ext[exit_bar])
        reason = "Time Exit"
        
        for k in range(i + 1, min(i + max_bars + 1, n_p)):
            if s == 1:
                if l_ext[k] <= sl_p: raw_res = -sl_usd; exit_bar = k; reason = "Hit SL"; break
                if h_ext[k] >= tp_p: raw_res =  tp_usd; exit_bar = k; reason = "Hit TP"; break
            else:
                if h_ext[k] >= sl_p: raw_res = -sl_usd; exit_bar = k; reason = "Hit SL"; break
                if l_ext[k] <= tp_p: raw_res =  tp_usd; exit_bar = k; reason = "Hit TP"; break
                
        pnl = raw_res - friction
        holding_until = exit_bar
        trades.append({"pnl": pnl, "res": "WIN" if pnl > 0 else "LOSS"})
        
    df_t = pd.DataFrame(trades)
    if len(df_t) == 0: return {}
    w = (df_t["res"] == "WIN").sum(); l = (df_t["res"] == "LOSS").sum()
    net_p = df_t["pnl"].values
    eq = np.cumsum(net_p); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    dd = float(np.max(np.maximum(0.0, pk - eq)))
    ws = float(net_p[net_p > 0].sum()); ls = float(-net_p[net_p <= 0].sum())
    pf = round(ws / ls, 2) if ls > 1e-9 else 99.0
    return {
        "trades": len(df_t), "win": w, "loss": l,
        "wr": round(100.0 * w / len(df_t), 2),
        "pnl": round(float(net_p.sum()), 2),
        "pf": pf, "dd": round(dd, 2)
    }

sol_table = []
for sl_v, tp_v in [
    (6.50, 8.50),   # SL Ketat Lama (Rentan wick-out)
    (8.00, 10.00),  # SL Sedang
    (10.00, 10.00), # R:R 1:1 Ruang Napas $10
    (10.00, 15.00), # R:R 1:1.5 Ruang Napas $10
    (11.00, 14.00), # R:R 1:1.27 Anti Wick-Out
    (12.00, 16.00), # R:R 1:1.33 Proteksi Tebal
    (12.00, 18.00), # R:R 1:1.5
    (14.00, 20.00), # R:R 1:1.43
]:
    r = run_custom_simulation(sl_v, tp_v, margin_thr=0.08, gk_thr=0.85)
    sol_table.append({"sl": sl_v, "tp": tp_v, **r})
    print(f"SL ${sl_v:4.1f} | TP ${tp_v:4.1f} -> Trades: {r['trades']:3d} | {r['win']}W / {r['loss']}L | Win Rate: {r['wr']:5.2f}% | Net PnL: ${r['pnl']:+7.2f} | PF: {r['pf']:4.2f} | DD: ${r['dd']:6.2f}")

# Simpan hasil ke JSON
with open(os.path.join(BASE_DIR, "scratch", "forensic_pure_direction_and_solutions.json"), "w") as f:
    json.dump({"direction_eval": res_std, "solution_matrix": sol_table}, f, indent=2)

print("\nForensik selesai! Data lengkap disimpan di scratch/forensic_pure_direction_and_solutions.json")
