import sys, os, time
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import MetaTrader5 as mt5
import pandas as pd
import numpy as np
import joblib

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.append(BASE_DIR)
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"

model_sk = joblib.load(os.path.join(BASE_DIR, "model_m15_zone_integrated_50.pkl"))
model_pro = joblib.load(os.path.join(BASE_DIR, "model_m15_pro_pattern_aware.pkl"))

if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("Gagal MT5")
        sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 100)
mt5.shutdown()

df_m = pd.DataFrame(rates_m15)
df_m['time_dt'] = pd.to_datetime(df_m['time'], unit='s')

print("5 Bar Terakhir dari MT5:")
for idx, r in df_m.tail(5).iterrows():
    print(f"Index {idx} | {r['time_dt']} | O: {r['open']} C: {r['close']} H: {r['high']} L: {r['low']}")

# Periksa candle 14:00 dan 14:15
idx_1400 = df_m[df_m['time_dt'] == '2026-10-20 14:00:00'].index[0]
idx_1415 = df_m[df_m['time_dt'] == '2026-10-20 14:15:00'].index[0]
idx_1430 = df_m[df_m['time_dt'] == '2026-10-20 14:30:00'].index[0]

from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65
from Eksekusi_Otomatis_Trading_Bot_M15_PRO import extract_77_features, FEATURES_89

# Ekstraksi fitur sampai titik tersebut
df_m_indexed = df_m.copy()
df_m_indexed.set_index('time_dt', inplace=True)
df_feats_sk = extract_65_features(df_m_indexed, None, None, None)
df_feats_pro = extract_77_features(df_m_indexed, None, None, None)

print("\n--- PREDIKSI PADA BAR 14:00 (Close $4131.61) ---")
p_sk_1400 = model_sk.predict_proba(df_feats_sk[FEATURES_65].loc[['2026-10-20 14:00:00']])[0]
p_pro_1400 = model_pro.predict_proba(df_feats_pro[FEATURES_89].loc[['2026-10-20 14:00:00']])[0]
print(f"SKRIPSI: Noise {p_sk_1400[0]*100:.1f}% | BUY {p_sk_1400[1]*100:.1f}% | SELL {p_sk_1400[2]*100:.1f}%")
print(f"PRO    : Noise {p_pro_1400[0]*100:.1f}% | BUY {p_pro_1400[1]*100:.1f}% | SELL {p_pro_1400[2]*100:.1f}%")

print("\n--- PREDIKSI PADA BAR 14:15 (Close $4152.61) ---")
p_sk_1415 = model_sk.predict_proba(df_feats_sk[FEATURES_65].loc[['2026-10-20 14:15:00']])[0]
p_pro_1415 = model_pro.predict_proba(df_feats_pro[FEATURES_89].loc[['2026-10-20 14:15:00']])[0]
print(f"SKRIPSI: Noise {p_sk_1415[0]*100:.1f}% | BUY {p_sk_1415[1]*100:.1f}% | SELL {p_sk_1415[2]*100:.1f}%")
print(f"PRO    : Noise {p_pro_1415[0]*100:.1f}% | BUY {p_pro_1415[1]*100:.1f}% | SELL {p_pro_1415[2]*100:.1f}%")

