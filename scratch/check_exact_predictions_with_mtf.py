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
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 350)
rates_h1 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 600)
rates_h4 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 600)
try: rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 600)
except Exception: rates_dxy = None
mt5.shutdown()

df_m = pd.DataFrame(rates_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(rates_h1) if rates_h1 is not None else None
if df_1 is not None: df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(rates_h4) if rates_h4 is not None else None
if df_4 is not None: df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_x = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_x is not None: df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65
from Eksekusi_Otomatis_Trading_Bot_M15_PRO import extract_77_features, FEATURES_89

df_feats_sk = extract_65_features(df_m, df_1, df_4, df_x)
df_feats_pro = extract_77_features(df_m, df_1, df_4, df_x)

print("\n--- PREDIKSI TEPAT PADA BAR 14:15 (TUTUP DI $4152.61 / 21:30 WIB) LENGKAP DENGAN H1/H4/DXY ---")
p_sk_1415 = model_sk.predict_proba(df_feats_sk[FEATURES_65].loc[['2026-10-20 14:15:00']])[0]
p_pro_1415 = model_pro.predict_proba(df_feats_pro[FEATURES_89].loc[['2026-10-20 14:15:00']])[0]
print(f"SKRIPSI 65F: Noise {p_sk_1415[0]*100:.1f}% | BUY {p_sk_1415[1]*100:.1f}% | SELL {p_sk_1415[2]*100:.1f}%")
print(f"PRO 89F    : Noise {p_pro_1415[0]*100:.1f}% | BUY {p_pro_1415[1]*100:.1f}% | SELL {p_pro_1415[2]*100:.1f}%")

print("\n--- PREDIKSI TEPAT PADA BAR 14:30 (TUTUP DI $4149.73 / 21:45 WIB) ---")
p_sk_1430 = model_sk.predict_proba(df_feats_sk[FEATURES_65].loc[['2026-10-20 14:30:00']])[0]
p_pro_1430 = model_pro.predict_proba(df_feats_pro[FEATURES_89].loc[['2026-10-20 14:30:00']])[0]
print(f"SKRIPSI 65F: Noise {p_sk_1430[0]*100:.1f}% | BUY {p_sk_1430[1]*100:.1f}% | SELL {p_sk_1430[2]*100:.1f}%")
print(f"PRO 89F    : Noise {p_pro_1430[0]*100:.1f}% | BUY {p_pro_1430[1]*100:.1f}% | SELL {p_pro_1430[2]*100:.1f}%")

print("\n--- PREDIKSI TEPAT PADA BAR 14:45 (TUTUP DI $4142.87 / 22:00 WIB) ---")
p_sk_1445 = model_sk.predict_proba(df_feats_sk[FEATURES_65].loc[['2026-10-20 14:45:00']])[0]
p_pro_1445 = model_pro.predict_proba(df_feats_pro[FEATURES_89].loc[['2026-10-20 14:45:00']])[0]
print(f"SKRIPSI 65F: Noise {p_sk_1445[0]*100:.1f}% | BUY {p_sk_1445[1]*100:.1f}% | SELL {p_sk_1445[2]*100:.1f}%")
print(f"PRO 89F    : Noise {p_pro_1445[0]*100:.1f}% | BUY {p_pro_1445[1]*100:.1f}% | SELL {p_pro_1445[2]*100:.1f}%")
