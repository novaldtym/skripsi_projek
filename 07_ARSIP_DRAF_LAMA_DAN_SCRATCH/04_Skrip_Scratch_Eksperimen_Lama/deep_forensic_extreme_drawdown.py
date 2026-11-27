# -*- coding: utf-8 -*-
"""
FORENSIK MENDALAM: BEDAH 305 TRADE TARIKAN EKSTREM (> $14.00)
Menganalisis urutan waktu (Path-Dependency) & mencari filter pembersih
agar hanya mengeksekusi trade bersih dengan Win Rate tinggi (Win 2x Loss).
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
t_ext = df_prices_extended.index
n_p = len(c_ext)
n_sig = len(df_oos)
atr_usd_oos = (df_oos["ATR_Pct"].values * df_oos["close"].values) if "ATR_Pct" in df_oos.columns else df_oos["ATR_14"].values

# Ambil sinyal dasar Margin >= 0.08 & GK >= 0.85
sig = np.where((p_buy - p_sell >= 0.08) & (gk_oos >= 0.85), 1,
      np.where((p_sell - p_buy >= 0.08) & (gk_oos >= 0.85), -1, 0))

indices = np.where(sig != 0)[0]
print(f"Total sinyal selektif yang dianalisis: {len(indices)}")

# BEDAH DETAIL TIAP SINYAL
records = []
for idx in indices:
    s = int(sig[idx])
    en_p = c_ext[idx]
    side = "BUY" if s == 1 else "SELL"
    
    # Track sequence of events across 48 bars
    first_hit_tp85 = -1
    first_hit_sl65 = -1
    first_hit_sl10 = -1
    first_hit_sl14 = -1
    
    cur_mfe = 0.0
    cur_mae = 0.0
    bar_mfe = 0
    bar_mae = 0
    
    for k in range(1, 49):
        j = idx + k
        if j >= n_p: break
        hi_k = h_ext[j]
        lo_k = l_ext[j]
        
        # Jarak fav & adv pada bar k
        fav_k = (hi_k - en_p) if s == 1 else (en_p - lo_k)
        adv_k = (en_p - lo_k) if s == 1 else (hi_k - en_p)
        
        if fav_k > cur_mfe:
            cur_mfe = fav_k
            bar_mfe = k
        if adv_k > cur_mae:
            cur_mae = adv_k
            bar_mae = k
            
        if first_hit_tp85 == -1 and fav_k >= 8.50:
            first_hit_tp85 = k
        if first_hit_sl65 == -1 and adv_k >= 6.50:
            first_hit_sl65 = k
        if first_hit_sl10 == -1 and adv_k >= 10.00:
            first_hit_sl10 = k
        if first_hit_sl14 == -1 and adv_k >= 14.00:
            first_hit_sl14 = k
            
    # Klasifikasi Path-Dependency
    # Apakah TP tersentuh SEBELUM tarikan SL?
    hit_tp_before_sl65 = (first_hit_tp85 != -1) and (first_hit_sl65 == -1 or first_hit_tp85 < first_hit_sl65)
    hit_tp_before_sl10 = (first_hit_tp85 != -1) and (first_hit_sl10 == -1 or first_hit_tp85 < first_hit_sl10)
    hit_tp_before_sl14 = (first_hit_tp85 != -1) and (first_hit_sl14 == -1 or first_hit_tp85 < first_hit_sl14)
    
    # Ambil nilai fitur kunci pada saat sinyal muncul
    row_feat = df_oos.iloc[idx]
    
    records.append({
        "idx": int(idx),
        "time": str(t_ext[idx]),
        "hour": int(pd.Timestamp(t_ext[idx]).hour),
        "dayofweek": int(pd.Timestamp(t_ext[idx]).dayofweek),
        "side": side,
        "entry_p": en_p,
        "mfe": cur_mfe,
        "mae": cur_mae,
        "bar_mfe": bar_mfe,
        "bar_mae": bar_mae,
        "first_tp85": first_hit_tp85,
        "first_sl65": first_hit_sl65,
        "first_sl10": first_hit_sl10,
        "first_sl14": first_hit_sl14,
        "tp_before_sl65": hit_tp_before_sl65,
        "tp_before_sl10": hit_tp_before_sl10,
        "tp_before_sl14": hit_tp_before_sl14,
        "prob_margin": float(abs(p_buy[idx] - p_sell[idx])),
        "prob_main": float(max(p_buy[idx], p_sell[idx])),
        "gk_vol": float(gk_oos[idx]),
        "atr_usd": float(atr_usd_oos[idx]),
        "trend_h1": float(row_feat["Trend_H1_Bull"]) if "Trend_H1_Bull" in row_feat else 0.0,
        "trend_h4": float(row_feat["Trend_H4_Bull"]) if "Trend_H4_Bull" in row_feat else 0.0,
        "dist_ema50": float(row_feat["Dist_EMA50"]) if "Dist_EMA50" in row_feat else 0.0,
        "dist_ema200": float(row_feat["Dist_EMA200"]) if "Dist_EMA200" in row_feat else 0.0,
        "dist_vwap": float(row_feat["Dist_VWAP"]) if "Dist_VWAP" in row_feat else 0.0,
        "rsi14": float(row_feat["RSI_14"]) if "RSI_14" in row_feat else 50.0,
        "is_extreme_trap": bool(cur_mae > 14.00),
        "is_clean_win": bool(hit_tp_before_sl65)
    })

df_rec = pd.DataFrame(records)

print("\n" + "="*85)
print("HASIL ANALISIS PATH-DEPENDENCY (URUTAN SENTUHAN HARGA)")
print("="*85)
total = len(df_rec)
tp_first_65 = df_rec["tp_before_sl65"].sum()
tp_first_10 = df_rec["tp_before_sl10"].sum()
tp_first_14 = df_rec["tp_before_sl14"].sum()

print(f"Total Sinyal Masuk: {total}")
print(f"1. Sentuh TP +$8.50 DULUAN sebelum kena SL -$6.50  : {tp_first_65} trade ({tp_first_65/total*100:.2f}%)")
print(f"2. Sentuh TP +$8.50 DULUAN sebelum kena SL -$10.00 : {tp_first_10} trade ({tp_first_10/total*100:.2f}%)")
print(f"3. Sentuh TP +$8.50 DULUAN sebelum kena SL -$14.00 : {tp_first_14} trade ({tp_first_14/total*100:.2f}%)")

print("\n" + "="*85)
print("BEDAH 305 TRADE TARIKAN EKSTREM (> $14.00) — MENGAPA MEREKA TERJEBAK?")
print("="*85)
df_traps = df_rec[df_rec["is_extreme_trap"]]
df_clean = df_rec[df_rec["is_clean_win"]]

print(f"Jumlah Sinyal Tarikan Ekstrem (> $14.00): {len(df_traps)} ({len(df_traps)/total*100:.1f}%)")
print(f"Jumlah Sinyal Clean Win (TP sebelum SL $6.50): {len(df_clean)} ({len(df_clean)/total*100:.1f}%)")

# Cek urutan bar terjadinya tarikan ekstrem
print("\nPada bar ke berapa tarikan ekstrem terjadi?")
print(f"  * Terjadi sangat cepat di Bar 1–6 (1.5 jam pertama) : {(df_traps['first_sl14'] <= 6).sum()} trade")
print(f"  * Terjadi di Bar 7–16 (1.5 – 4 jam)                : {((df_traps['first_sl14'] > 6) & (df_traps['first_sl14'] <= 16)).sum()} trade")
print(f"  * Terjadi di Bar > 16 (lebih dari 4 jam)          : {(df_traps['first_sl14'] > 16).sum()} trade")

# Komparasi Fitur antara Trap vs Clean Win
print("\nPerbandingan Rata-rata Fitur antara Clean Win vs Extreme Trap:")
features_to_compare = ["prob_margin", "prob_main", "gk_vol", "atr_usd", "trend_h1", "dist_ema50", "dist_ema200", "rsi14", "hour"]
for f in features_to_compare:
    v_clean = df_clean[f].mean() if f in df_clean else 0.0
    v_trap  = df_traps[f].mean() if f in df_traps else 0.0
    print(f"  * {f:15s} | Clean Win: {v_clean:8.2f} | Extreme Trap: {v_trap:8.2f}")

# Cek distribusi Jam (Hour) pada Extreme Trap
print("\nDistribusi Jam Masuk (WIB / UTC) pada Extreme Trap:")
hour_trap_counts = df_traps["hour"].value_counts().sort_index()
print(hour_trap_counts.to_dict())

# SIMULASI DENGAN FILTER ELIMINASI TRAP
print("\n" + "="*85)
print("PENCARIAN FILTER OPTIMAL: ELIMINASI TRAP UNTUK MENCAPAI WR >= 65% (WIN 2x LOSS)")
print("="*85)

def test_custom_filter(filter_name, mask_filter, sl_v=8.0, tp_v=12.0, friction=0.35):
    sub_df = df_rec[mask_filter].copy()
    if len(sub_df) == 0:
        return
    # Jalankan simulasi trade non-overlapping
    trades = []
    holding_until = -1
    for _, row in sub_df.iterrows():
        i = int(row["idx"])
        if i <= holding_until:
            continue
        s = 1 if row["side"] == "BUY" else -1
        en_p = row["entry_p"]
        sl_p = en_p - sl_v if s == 1 else en_p + sl_v
        tp_p = en_p + tp_v if s == 1 else en_p - tp_v
        
        exit_bar = min(i + 48, n_p - 1)
        raw_res = (c_ext[exit_bar] - en_p) if s == 1 else (en_p - c_ext[exit_bar])
        for k in range(i + 1, min(i + 49, n_p)):
            if s == 1:
                if l_ext[k] <= sl_p: raw_res = -sl_v; exit_bar = k; break
                if h_ext[k] >= tp_p: raw_res =  tp_v; exit_bar = k; break
            else:
                if h_ext[k] >= sl_p: raw_res = -sl_v; exit_bar = k; break
                if l_ext[k] <= tp_p: raw_res =  tp_v; exit_bar = k; break
        pnl = raw_res - friction
        holding_until = exit_bar
        trades.append({"pnl": pnl, "win": pnl > 0})
        
    df_t = pd.DataFrame(trades)
    n_t = len(df_t)
    if n_t == 0: return
    n_w = int(df_t["win"].sum())
    n_l = n_t - n_w
    wr = 100.0 * n_w / n_t
    pnl = df_t["pnl"].sum()
    net_p = df_t["pnl"].values
    eq = np.cumsum(net_p); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    dd = float(np.max(np.maximum(0.0, pk - eq)))
    ws = float(net_p[net_p > 0].sum()); ls = float(-net_p[net_p <= 0].sum())
    pf = round(ws / ls, 2) if ls > 1e-9 else 99.0
    ratio_wl = round(n_w / max(n_l, 1), 2)
    print(f"{filter_name:50s} | Tr: {n_t:3d} | {n_w:2d}W / {n_l:2d}L (Ratio: {ratio_wl}x) | WR: {wr:5.2f}% | PnL: ${pnl:+7.2f} | PF: {pf:4.2f} | DD: ${dd:6.2f}")

# Uji berbagai filter
test_custom_filter("1. Tanpa Filter Tambahan (SL $8, TP $12)", np.ones(len(df_rec), dtype=bool), sl_v=8.0, tp_v=12.0)
test_custom_filter("2. Tanpa Filter Tambahan (SL $10, TP $10)", np.ones(len(df_rec), dtype=bool), sl_v=10.0, tp_v=10.0)

# Filter A: HTF Alignment (Hanya Buy jika Trend H1 Bullish, Sell jika Trend H1 Bearish)
mask_htf = ((df_rec["side"] == "BUY") & (df_rec["trend_h1"] > 0)) | ((df_rec["side"] == "SELL") & (df_rec["trend_h1"] < 0))
test_custom_filter("3. Filter HTF H1 Selaras (SL $8, TP $12)", mask_htf, sl_v=8.0, tp_v=12.0)
test_custom_filter("4. Filter HTF H1 Selaras (SL $10, TP $10)", mask_htf, sl_v=10.0, tp_v=10.0)
test_custom_filter("5. Filter HTF H1 Selaras (SL $10, TP $15)", mask_htf, sl_v=10.0, tp_v=15.0)

# Filter B: Margin Probabilitas Tinggi (Sniper Conf >= 0.12)
mask_conf = (df_rec["prob_margin"] >= 0.12)
test_custom_filter("6. Sniper Margin >= 0.12 (SL $8, TP $12)", mask_conf, sl_v=8.0, tp_v=12.0)
test_custom_filter("7. Sniper Margin >= 0.12 (SL $10, TP $10)", mask_conf, sl_v=10.0, tp_v=10.0)
test_custom_filter("8. Sniper Margin >= 0.12 (SL $12, TP $16)", mask_conf, sl_v=12.0, tp_v=16.0)

# Filter C: HTF Alignment + Sniper Margin >= 0.10
mask_combo = mask_htf & (df_rec["prob_margin"] >= 0.10)
test_custom_filter("9. HTF Selaras + Margin >= 0.10 (SL $8, TP $12)", mask_combo, sl_v=8.0, tp_v=12.0)
test_custom_filter("10. HTF Selaras + Margin >= 0.10 (SL $10, TP $10)", mask_combo, sl_v=10.0, tp_v=10.0)
test_custom_filter("11. HTF Selaras + Margin >= 0.10 (SL $10, TP $15)", mask_combo, sl_v=10.0, tp_v=15.0)
test_custom_filter("12. HTF Selaras + Margin >= 0.10 (SL $12, TP $18)", mask_combo, sl_v=12.0, tp_v=18.0)

# Filter D: Hindari Jam Rollover / Illiquid (Jam 21, 22, 23 UTC) + HTF
mask_session = ~df_rec["hour"].isin([21, 22, 23])
mask_super = mask_htf & mask_session & (df_rec["prob_margin"] >= 0.08)
test_custom_filter("13. HTF + No Rollover + Margin >= 0.08 (SL $10, TP $10)", mask_super, sl_v=10.0, tp_v=10.0)
test_custom_filter("14. HTF + No Rollover + Margin >= 0.10 (SL $10, TP $10)", mask_super & (df_rec["prob_margin"] >= 0.10), sl_v=10.0, tp_v=10.0)
test_custom_filter("15. HTF + No Rollover + Margin >= 0.10 (SL $10, TP $14)", mask_super & (df_rec["prob_margin"] >= 0.10), sl_v=10.0, tp_v=14.0)

# Filter E: ATR-Adaptive Dynamic TP/SL pada Sinyal Selaras HTF
# Cek dengan rasio R:R 1:1.5 dengan SL = 1.5x ATR dan TP = 2.0x ATR
