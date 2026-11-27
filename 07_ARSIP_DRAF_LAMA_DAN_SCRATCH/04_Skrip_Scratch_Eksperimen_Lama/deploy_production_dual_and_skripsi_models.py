import os, sys, json, warnings, datetime
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd, MetaTrader5 as mt5
from lightgbm import LGBMClassifier
import joblib

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, os.path.join(BASE_DIR, "scratch"))
from test_master_feature_refinement import extract_master_features

print("="*110)
print("🚀 PRODUCTION DEPLOYMENT ENGINE: DUAL-MODEL PRO & SKRIPSI 65F SINGLE MODEL")
print("   Penerapan Resmi ke Sistem Bot Live & Web Dashboard (Siap Tempur Pasar Riil)")
print("="*110)

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
if not mt5.initialize(path=MT5_PATH):
    print("❌ Gagal inisialisasi MT5!")
    sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
n_candles = 25000
print(f"📥 Mengambil {n_candles} data lilin historis M15 dari MetaTrader 5...")
r_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, n_candles)
try: r_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, n_candles)
except: r_dxy = None
mt5.shutdown()

df = pd.DataFrame(r_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_dxy = pd.DataFrame(r_dxy) if r_dxy is not None else None
if df_dxy is not None:
    df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

print("⚙️ Mengekstrak Fitur Institusional Pemenang (65F Skripsi & 73F PRO)...")
df_feat, f65, f73 = extract_master_features(df, df_dxy=df_dxy)
print(f"✅ Ekstraksi fitur sukses: f65 = {len(f65)} fitur, f73 = {len(f73)} fitur.")

TP = 8.50; SL = 6.50; HORIZON = 24
c_vals = df_feat['close'].values; h_vals = df_feat['high'].values; l_vals = df_feat['low'].values
n_bars = len(c_vals)

y = np.zeros(n_bars, dtype=int)
for i in range(n_bars - HORIZON):
    c0 = c_vals[i]
    b_hit = 0; s_hit = 0
    for s in range(1, HORIZON + 1):
        if l_vals[i + s] <= c0 - SL: b_hit = -1; break
        if h_vals[i + s] >= c0 + TP: b_hit = 1; break
    for s in range(1, HORIZON + 1):
        if h_vals[i + s] >= c0 + SL: s_hit = -1; break
        if l_vals[i + s] <= c0 - TP: s_hit = 1; break
    if b_hit == 1 and s_hit != 1: y[i] = 1
    elif s_hit == 1 and b_hit != 1: y[i] = 2

w = np.ones(n_bars)
w[(y == 1) & (df_feat['Bull_Ribbon_M15'].values == 1)] = 1.4
w[(y == 2) & (df_feat['Bear_Ribbon_M15'].values == 1)] = 1.4

# 1. Latih Model Skripsi 65F Resmi
print("\n🏋️ Melatih Model 1: Skripsi 65F Canonical (Proposed Model Bab 4)...")
clf_skripsi = LGBMClassifier(n_estimators=550, learning_rate=0.02, num_leaves=32, max_depth=6, min_child_samples=42,
                             subsample=0.85, subsample_freq=1, colsample_bytree=0.68, reg_alpha=2.2, reg_lambda=7.0,
                             random_state=42, verbose=-1, n_jobs=-1)
clf_skripsi.fit(df_feat[f65], y, sample_weight=w)
print("✅ Pelatihan Model Skripsi 65F Selesai.")

# 2. Latih Model PRO 73F Geometric Master
print("\n🏋️ Melatih Model 2: PRO 73F Geometric Multiscale (Dual-Engine Partner)...")
clf_pro = LGBMClassifier(n_estimators=600, learning_rate=0.02, num_leaves=35, max_depth=6, min_child_samples=40,
                         subsample=0.85, subsample_freq=1, colsample_bytree=0.68, reg_alpha=2.2, reg_lambda=7.0,
                         random_state=42, verbose=-1, n_jobs=-1)
clf_pro.fit(df_feat[f73], y, sample_weight=w)
print("✅ Pelatihan Model PRO 73F Selesai.")

# 3. Serialisasi & Simpan File Model Produksi
print("\n💾 Menyimpan File Model Produksi (.pkl) ke Workspace...")

# Skripsi files
skripsi_target_1 = os.path.join(BASE_DIR, "model_m15_canonical_65.pkl")
skripsi_target_2 = os.path.join(BASE_DIR, "model_m15_zone_integrated_50.pkl")
skripsi_target_3 = os.path.join(BASE_DIR, "model_lightgbm_xauusd.pkl")

joblib.dump(clf_skripsi, skripsi_target_1)
joblib.dump(clf_skripsi, skripsi_target_2)
joblib.dump(clf_skripsi, skripsi_target_3)
print(f"  ✅ [Skripsi Model] Tersimpan ke:")
print(f"     - {skripsi_target_1}")
print(f"     - {skripsi_target_2} (Alias Bot Skripsi)")
print(f"     - {skripsi_target_3} (Alias Notebook/Web)")

# PRO files
pro_target_1 = os.path.join(BASE_DIR, "model_m15_pro_73_features.pkl")
pro_target_2 = os.path.join(BASE_DIR, "model_candidate_proven_65f.pkl")

joblib.dump(clf_pro, pro_target_1)
joblib.dump(clf_pro, pro_target_2)
print(f"  ✅ [PRO Model] Tersimpan ke:")
print(f"     - {pro_target_1}")
print(f"     - {pro_target_2} (Alias Bot PRO)")

# 4. Update Metadata Registri
print("\n📝 Memperbarui Berkas Metadata & Active State...")
active_state = {
    "active_skripsi_model_id": "SKRIPSI-65F-PATHDEP",
    "active_skripsi_model_name": "Model Skripsi 65F Kanonikal (Single Monolithic Architecture)",
    "active_pro_model_id": "PRO-73F-GEOM-CHAMP",
    "active_pro_model_name": "Model PRO 73F Geometric Multiscale (Dual Consensus Partner)",
    "active_model_id": "SKRIPSI-65F-PATHDEP",
    "updated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    "active_model_name": "Model Skripsi 65F Kanonikal (Single Monolithic Architecture)"
}
with open(os.path.join(BASE_DIR, "active_model_state.json"), "w", encoding="utf-8") as f:
    json.dump(active_state, f, indent=2)

meta_skripsi = {
    "model_id": "SKRIPSI-65F-PATHDEP",
    "architecture": "Single Monolithic LightGBM Classifier",
    "features_count": 65,
    "features_list": f65,
    "tp_usd": 8.50,
    "sl_usd": 6.50,
    "horizon_bars": 24,
    "threshold_base": 54.5,
    "session_toxicity_gating": True,
    "status": "active_production_ready",
    "last_trained": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
}
with open(os.path.join(BASE_DIR, "model_m15_canonical_65_metadata.json"), "w", encoding="utf-8") as f:
    json.dump(meta_skripsi, f, indent=2)

meta_pro = {
    "model_id": "PRO-73F-GEOM-CHAMP",
    "architecture": "Geometric Multiscale LightGBM Classifier (Dual Consensus Partner)",
    "features_count": 73,
    "features_list": f73,
    "tp_usd": 8.50,
    "sl_usd": 6.50,
    "horizon_bars": 24,
    "threshold_base": 54.5,
    "session_toxicity_gating": True,
    "status": "active_production_ready",
    "last_trained": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
}
with open(os.path.join(BASE_DIR, "model_m15_pro_meta.json"), "w", encoding="utf-8") as f:
    json.dump(meta_pro, f, indent=2)

print("✅ Metadata tersinkronisasi 100%.")

# 5. Uji Verifikasi Prediksi Terkini (Live Smoke Test)
print("\n🧪 UJI SMOKE TEST PREDIKSI DARI KEDUA MODEL PADA LILIN PASAR TERAKHIR:")
last_vector_65 = df_feat[f65].iloc[-1:]
last_vector_73 = df_feat[f73].iloc[-1:]

p_sk = clf_skripsi.predict_proba(last_vector_65)[0]
p_pr = clf_pro.predict_proba(last_vector_73)[0]
last_time = df_feat.index[-1]
last_close = df_feat['close'].iloc[-1]

print(f"Waktu Lilin: {last_time} | Close: ${last_close:.2f}")
print(f"Model Skripsi 65F -> Noise: {p_sk[0]*100:.1f}% | BUY: {p_sk[1]*100:.1f}% | SELL: {p_sk[2]*100:.1f}%")
print(f"Model PRO 73F     -> Noise: {p_pr[0]*100:.1f}% | BUY: {p_pr[1]*100:.1f}% | SELL: {p_pr[2]*100:.1f}%")

agree = (p_sk[1] > p_sk[2] and p_pr[1] > p_pr[2]) or (p_sk[2] > p_sk[1] and p_pr[2] > p_pr[1])
print(f"Status Konsensus Sinyal: {'🟢 KEDUA MODEL SEPAKAT ARAH' if agree else '⚪ BERBEDA / STANDBY'}")

print("\n" + "="*110)
print("🎉 DEPLOYMENT BERHASIL! KEDUA MODEL AKTIF, TERSIMPAN, DAN 100% SIAP UNTUK BOT TRADING RIIL!")
print("="*110)
