import sys, os, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np
import pandas as pd
import MetaTrader5 as mt5

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.append(BASE_DIR)
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"

print("="*95)
print("🔍 VERIFIKASI INTEGRITAS RUNTIME KEDUA BOT: SKRIPSI 65F & PRO 89F ENHANCED")
print("="*95)

if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("❌ Gagal terhubung ke MT5!")
        sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
print(f"📥 Mengambil snapshot live MT5 untuk pengujian inferensi {symbol}...")
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 350)
rates_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 600)
rates_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 600)
rates_d1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_D1, 0, 100)
try: rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 600)
except Exception: rates_dxy = None
mt5.shutdown()

df_m = pd.DataFrame(rates_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(rates_h1) if rates_h1 is not None else None
if df_1 is not None: df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(rates_h4) if rates_h4 is not None else None
if df_4 is not None: df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_d = pd.DataFrame(rates_d1) if rates_d1 is not None else None
if df_d is not None: df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
df_x = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_x is not None: df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

# 1. TEST BOT SKRIPSI 65F
print("\n--- 1. PENGUJIAN BOT SKRIPSI 65F SUBSTITUSI CERDAS ---")
from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65, load_canonical_model

m_skripsi = load_canonical_model()
print(f"✅ Model Skripsi Dimuat: n_features = {getattr(m_skripsi, 'n_features_in_', 0)}")
assert getattr(m_skripsi, 'n_features_in_', 0) == 65
assert len(FEATURES_65) == 65

df_feats_skripsi = extract_65_features(df_m, df_1, df_4, df_x, df_d)
vec_skripsi = df_feats_skripsi[FEATURES_65].iloc[-2:-1]
print(f"✅ Ekstraksi Fitur Skripsi Berhasil: Shape Vector = {vec_skripsi.shape}")
assert vec_skripsi.shape == (1, 65)

# Cek apakah ada NaN
n_nan_sk = vec_skripsi.isna().sum().sum()
print(f"✅ Cek Nilai Kosong (NaN) pada Vektor Skripsi: {n_nan_sk} NaN")
assert n_nan_sk == 0

probs_sk = m_skripsi.predict_proba(vec_skripsi)[0]
print(f"✅ Prediksi 3-Class AI Skripsi -> Noise: {probs_sk[0]*100:.1f}%, Buy: {probs_sk[1]*100:.1f}%, Sell: {probs_sk[2]*100:.1f}%")

# 2. TEST BOT PRO 89F ENHANCED
print("\n--- 2. PENGUJIAN BOT PRO 89F ENHANCED ---")
from Eksekusi_Otomatis_Trading_Bot_M15_PRO import extract_77_features, FEATURES_89, load_pro_model

m_pro = load_pro_model()
print(f"✅ Model PRO Dimuat: n_features = {getattr(m_pro, 'n_features_in_', 0)}")
assert getattr(m_pro, 'n_features_in_', 0) == 89
assert len(FEATURES_89) == 89

df_feats_pro = extract_77_features(df_m, df_1, df_4, df_x, df_d)
vec_pro = df_feats_pro[FEATURES_89].iloc[-2:-1]
print(f"✅ Ekstraksi Fitur PRO Berhasil: Shape Vector = {vec_pro.shape}")
assert vec_pro.shape == (1, 89)

# Cek apakah ada NaN
n_nan_pro = vec_pro.isna().sum().sum()
print(f"✅ Cek Nilai Kosong (NaN) pada Vektor PRO: {n_nan_pro} NaN")
assert n_nan_pro == 0

probs_pro = m_pro.predict_proba(vec_pro)[0]
print(f"✅ Prediksi 3-Class AI PRO -> Noise: {probs_pro[0]*100:.1f}%, Buy: {probs_pro[1]*100:.1f}%, Sell: {probs_pro[2]*100:.1f}%")

print("\n" + "="*95)
print("🎉 SEMUA TEST LOLOS 100%! KEDUA BOT SKRIPSI (65F) & PRO (89F) SEMPURNA!")
print("="*95)
