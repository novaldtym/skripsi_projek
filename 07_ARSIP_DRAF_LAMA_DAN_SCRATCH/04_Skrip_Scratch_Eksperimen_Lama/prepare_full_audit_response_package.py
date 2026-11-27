# -*- coding: utf-8 -*-
"""
Script to prepare the complete audit response package:
1. Export raw data snapshots: XAUUSD (M15, H1, H4) and DXY (M15, H1, H4)
2. Train clean Pre-OOS model (clf_27) on tr_oos (strictly before OOS)
3. Compute predictions, metrics, and trades on OOS 5,000 bars
4. Generate OOS_PREDICTIONS_AND_TRADES_REF27.csv
5. Save model_m15_skripsi_v27_oos_eval.pkl (pre-OOS clean model)
6. Fix taxonomy JSON definitions (DXY_ATR_Impulse_6, DXY_Sweep_High_Rec12, DXY_Sweep_Low_Rec12)
7. Re-pack PAKET_AUDIT_EKSPERIMEN_REF27.zip with all requested materials including real_macro_pipeline.py
"""
import sys, os, time, json, zipfile, warnings, joblib
warnings.filterwarnings("ignore")

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score, log_loss

import ref25_ref26_engine as eng

print("=== [1/6] AKUISISI DATA MT5 & EKSPOR DATA SNAPSHOT ===")
assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")

df_m15_raw = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 80000))
df_h1_raw  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1,  0, 48000))
df_h4_raw  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4,  0, 15000))
df_dxy_m15 = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_M15, 0, 80000))
df_dxy_h1  = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_H1,  0, 48000))
df_dxy_h4  = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_H4,  0, 15000))
mt5.shutdown()

AUDIT_DIR = os.path.join(BASE_DIR, "02_AUDIT_EKSPERIMEN_REF27")
DATA_DIR = os.path.join(AUDIT_DIR, "DATASET_SNAPSHOT_RAW")
os.makedirs(DATA_DIR, exist_ok=True)

# Simpan snapshot data mentah (CSV ringkas untuk reproduktibilitas independen)
# Simpan 60.000 bar M15 terakhir untuk XAUUSD & DXY
print("Menyimpan snapshot data mentah ke folder DATASET_SNAPSHOT_RAW...")
df_m15_raw.tail(60000).to_csv(os.path.join(DATA_DIR, "XAUUSD_M15_snapshot.csv"))
df_h1_raw.tail(20000).to_csv(os.path.join(DATA_DIR, "XAUUSD_H1_snapshot.csv"))
df_h4_raw.tail(8000).to_csv(os.path.join(DATA_DIR, "XAUUSD_H4_snapshot.csv"))
df_dxy_m15.tail(60000).to_csv(os.path.join(DATA_DIR, "DXY_M15_snapshot.csv"))
df_dxy_h1.tail(20000).to_csv(os.path.join(DATA_DIR, "DXY_H1_snapshot.csv"))
df_dxy_h4.tail(8000).to_csv(os.path.join(DATA_DIR, "DXY_H4_snapshot.csv"))
print("Snapshot data mentah selesai disimpan.")

print("\n=== [2/6] EKSTRAKSI 97 FITUR & PELABELAN TRIPLE BARRIER ===")
df_m15 = df_m15_raw[df_m15_raw.index <= df_m15_raw.index[-2]].copy()
df_m15 = df_m15[df_m15.index >= max(df_m15.index[0], df_dxy_m15.index[0])]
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
atr_u = atr_all[mid24_i:].copy()

n_total = len(b)
oo_i = n_total - 5000
tr_oos = np.arange(0, oo_i - 96)
te_oos = np.arange(oo_i, n_total)
df_oos = b.iloc[te_oos].copy()

cl_all = b["close"].values.astype(float)
hi_all = b["high"].values.astype(float)
lo_all = b["low"].values.astype(float)
gk_oos = b["GK_Vol_Ratio"].values[te_oos]

H_MAX = 48
tb = np.maximum(zb * 2.0, 1.0 * atr_u)
ts = np.maximum(zs * 2.0, 1.0 * atr_u)

# Labeling Triple Barrier
y3 = np.zeros(n_total, dtype=int)
for i in range(n_total - H_MAX):
    c0 = cl_all[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
    for k in range(1, H_MAX + 1):
        if lo_all[i + k] <= c0 - zb[i]: bh = -1; bk = k; break
        if hi_all[i + k] >= c0 + tb[i]: bh =  1; bk = k; break
    for k in range(1, H_MAX + 1):
        if hi_all[i + k] >= c0 + zs[i]: sh = -1; sk = k; break
        if lo_all[i + k] <= c0 - ts[i]: sh =  1; sk = k; break
    if bh == 1 and sh != 1: y3[i] = 1
    elif sh == 1 and bh != 1: y3[i] = 2
    elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2

print(f"Total bar: {n_total}, Train: {len(tr_oos)}, Purge: 96, OOS: {len(te_oos)}")

print("\n=== [3/6] PELATIHAN MODEL PRE-OOS BERSIH (TANPA KONTAMINASI OOS) ===")
P_LGBM_M = dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025,
                max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1,
                colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)

Xmat = b[fcols].values.astype(float)
clf_27_clean = LGBMClassifier(**P_LGBM_M).fit(Xmat[tr_oos], y3[tr_oos])
p27 = clf_27_clean.predict_proba(Xmat[te_oos])

# Simpan model evaluasi bersih khusus OOS (pre-OOS trained)
p27_eval_path = os.path.join(AUDIT_DIR, "model_m15_skripsi_v27_oos_eval.pkl")
joblib.dump(clf_27_clean, p27_eval_path, compress=3)
print(f"Model evaluasi bersih disimpan di: {p27_eval_path}")

print("\n=== [4/6] GENERATE PREDIKSI DETAIL OOS BAR-BY-BAR & SIMULASI TRANSAKSI ===")
# Hitung sinyal selektif
p_noise = p27[:, 0]
p_buy = p27[:, 1]
p_sell = p27[:, 2]
margin = np.abs(p_buy - p_sell)

sg = np.where((p_buy - p_sell >= 0.08) & (gk_oos >= 0.85), 1,
     np.where((p_sell - p_buy >= 0.08) & (gk_oos >= 0.85), -1, 0))

# Simulasi transaksi non-overlapping dengan time exit 48 bar
c_oos = df_oos["close"].values
h_oos = df_oos["high"].values
l_oos = df_oos["low"].values
tp_oos = np.where(sg == 1, tb[te_oos], ts[te_oos])
sl_oos = np.where(sg == 1, zb[te_oos], zs[te_oos])

n_oos = len(df_oos)
in_trade = np.zeros(n_oos, dtype=int)
trade_side = ["NONE"] * n_oos
entry_price = np.zeros(n_oos, dtype=float)
sl_price = np.zeros(n_oos, dtype=float)
tp_price = np.zeros(n_oos, dtype=float)
exit_price = np.zeros(n_oos, dtype=float)
exit_reason = [""] * n_oos
trade_pnl = np.zeros(n_oos, dtype=float)

# Eksekusi simulasi
trade_log = []
i = 0
friction = 0.35

while i < n_oos - 1:
    s = int(sg[i])
    if s == 0:
        i += 1
        continue
    
    side_str = "BUY" if s == 1 else "SELL"
    en = c_oos[i]
    sd = float(sl_oos[i])
    td = float(tp_oos[i])
    sl_p = (en - sd) if s == 1 else (en + sd)
    tp_p = (en + td) if s == 1 else (en - td)
    
    ex = min(i + H_MAX, n_oos - 1)
    rp = (c_oos[ex] - en) if s == 1 else (en - c_oos[ex])
    reason = "TIME_EXIT_BAR48"
    
    for j in range(i + 1, min(i + H_MAX + 1, n_oos)):
        in_trade[j] = 1
        if s == 1:
            if l_oos[j] <= en - sd:
                rp = -sd; ex = j; reason = "STOP_LOSS"; break
            if h_oos[j] >= en + td:
                rp = td; ex = j; reason = "TAKE_PROFIT"; break
        else:
            if h_oos[j] >= en + sd:
                rp = -sd; ex = j; reason = "STOP_LOSS"; break
            if l_oos[j] <= en - td:
                rp = td; ex = j; reason = "TAKE_PROFIT"; break
                
    net_pnl = rp - friction
    
    # Catat pada bar masuk
    in_trade[i] = 1
    trade_side[i] = side_str
    entry_price[i] = en
    sl_price[i] = sl_p
    tp_price[i] = tp_p
    exit_price[i] = c_oos[ex] if reason == "TIME_EXIT_BAR48" else (sl_p if reason == "STOP_LOSS" else tp_p)
    exit_reason[i] = reason
    trade_pnl[i] = net_pnl
    
    trade_log.append({
        "bar_index": i, "time": str(df_oos.index[i]), "side": side_str,
        "entry": en, "sl": sl_p, "tp": tp_p, "exit_bar": ex, "exit_time": str(df_oos.index[ex]),
        "exit_price": exit_price[i], "reason": reason, "raw_pnl": rp, "net_pnl": net_pnl,
        "duration_bars": ex - i
    })
    
    i = ex + 1

df_oos_export = pd.DataFrame({
    "timestamp": df_oos.index.astype(str),
    "close": c_oos,
    "high": h_oos,
    "low": l_oos,
    "actual_label_y3": y3[te_oos],
    "actual_label_name": [("Noise" if y == 0 else ("Buy" if y == 1 else "Sell")) for y in y3[te_oos]],
    "proba_noise": np.round(p_noise, 5),
    "proba_buy": np.round(p_buy, 5),
    "proba_sell": np.round(p_sell, 5),
    "prob_margin": np.round(margin, 5),
    "gk_vol_ratio": np.round(gk_oos, 4),
    "selective_signal": sg,
    "selective_signal_name": [("BUY" if s == 1 else ("SELL" if s == -1 else "STANDBY")) for s in sg],
    "is_in_trade": in_trade,
    "trade_side": trade_side,
    "entry_price": np.round(entry_price, 3),
    "sl_price": np.round(sl_price, 3),
    "tp_price": np.round(tp_price, 3),
    "exit_price": np.round(exit_price, 3),
    "exit_reason": exit_reason,
    "net_pnl_usd": np.round(trade_pnl, 2),
})

pred_csv_path = os.path.join(AUDIT_DIR, "OOS_5000_PREDIKSI_DAN_TRANSAKSI_REF27.csv")
df_oos_export.to_csv(pred_csv_path, index=False)
print(f"File prediksi & transaksi OOS berhasil disimpan di: {pred_csv_path}")

df_tl = pd.DataFrame(trade_log)
trades_csv_path = os.path.join(AUDIT_DIR, "OOS_155_DETAIL_EKSEKUSI_TRANSAKSI.csv")
df_tl.to_csv(trades_csv_path, index=False)
print(f"Detail log transaksi disimpan di: {trades_csv_path}")

print("\nRingkasan Transaksi OOS:")
print(f"Total Sinyal Muncul: {(sg != 0).sum()} (Coverage: {100.0 * (sg != 0).mean():.2f}%)")
print(f"Total Transaksi Tereksekusi (Non-Overlapping): {len(df_tl)}")
print(f"Menang: {(df_tl['net_pnl'] > 0).sum()}, Kalah: {(df_tl['net_pnl'] <= 0).sum()}")
print(f"Win Rate: {100.0 * (df_tl['net_pnl'] > 0).mean():.2f}%")
print(f"Net PnL: +${df_tl['net_pnl'].sum():.2f}")
print(f"Alasan Keluar: {df_tl['reason'].value_counts().to_dict()}")

print("\n=== [5/6] MEMPERBAIKI TAKSONOMI JSON DXY FITUR ===")
json_tax_path = os.path.join(AUDIT_DIR, "01_KONFIGURASI_EKSPERIMEN_DAN_DAFTAR_97_FITUR.json")
with open(json_tax_path, "r", encoding="utf-8") as f:
    tax_data = json.load(f)

for item in tax_data["feature_taxonomy_97"]:
    fn = item.get("feature_name", "")
    if fn == "DXY_ATR_Impulse_6":
        item["formula_definition"] = "Clip((Close_DXY - Close_DXY(t-6)) / ATR_DXY_14, -5.0, 5.0)"
        item["role_category"] = "Intermarket DXY: Impuls momentum perubahan harga Dolar AS 6-bar dinormalisasi ATR"
    elif fn == "DXY_Sweep_High_Rec12":
        item["formula_definition"] = "RollingMax_12((High_DXY > RollingHigh_DXY_20(t-1)) & (Close_DXY < RollingHigh_DXY_20(t-1)))"
        item["role_category"] = "Intermarket DXY: Deteksi sapuan likuiditas atas DXY terhadap swing high 20 bar dalam jendela 12 bar"
    elif fn == "DXY_Sweep_Low_Rec12":
        item["formula_definition"] = "RollingMax_12((Low_DXY < RollingLow_DXY_20(t-1)) & (Close_DXY > RollingLow_DXY_20(t-1)))"
        item["role_category"] = "Intermarket DXY: Deteksi sapuan likuiditas bawah DXY terhadap swing low 20 bar dalam jendela 12 bar"

with open(json_tax_path, "w", encoding="utf-8") as f:
    json.dump(tax_data, f, indent=2)
print("Taksonomi JSON berhasil diperbarui sesuai persamaan kode sumber aktual.")

print("\n=== [6/6] MEMBUAT ARSIP ZIP AUDIT LENGKAP TERBARUKAN ===")
zip_out_path = os.path.join(BASE_DIR, "PAKET_AUDIT_EKSPERIMEN_REF27.zip")
with zipfile.ZipFile(zip_out_path, "w", zipfile.ZIP_DEFLATED) as zipf:
    for root, dirs, files in os.walk(AUDIT_DIR):
        for file in files:
            full_p = os.path.join(root, file)
            rel_p = os.path.relpath(full_p, AUDIT_DIR)
            zipf.write(full_p, arcname=rel_p)

print(f"Arsip ZIP baru berhasil dibuat di: {zip_out_path} ({os.path.getsize(zip_out_path) / (1024*1024):.2f} MB)")
print("Semua berkas kelengkapan audit putaran 2 telah selesai disiapkan!")
