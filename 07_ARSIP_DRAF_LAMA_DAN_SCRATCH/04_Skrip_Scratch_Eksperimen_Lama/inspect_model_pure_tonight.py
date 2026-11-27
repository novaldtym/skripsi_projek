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

# Muat kedua model disk aktif
model_sk = joblib.load(os.path.join(BASE_DIR, "model_m15_zone_integrated_50.pkl"))
model_pro = joblib.load(os.path.join(BASE_DIR, "model_m15_pro_pattern_aware.pkl"))

if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("Gagal MT5")
        sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"

rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 100)
rates_h1 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 200)
rates_h4 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 200)
try: rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 200)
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

print("="*90)
print("AUDIT PREDIKSI MURNI MODEL PADA CANDLE MALAM INI (TANPA GUARD APAPUN)")
print("="*90)

for i in range(len(df_m)-12, len(df_m)):
    t = df_m.index[i]
    o = df_m['open'].iloc[i]
    c = df_m['close'].iloc[i]
    h = df_m['high'].iloc[i]
    l = df_m['low'].iloc[i]
    
    vec_sk = df_feats_sk[FEATURES_65].iloc[i:i+1]
    prob_sk = model_sk.predict_proba(vec_sk)[0]
    
    feats_pro = FEATURES_89 if getattr(model_pro, 'n_features_in_', 0) == 89 else FEATURES_89[:getattr(model_pro, 'n_features_in_', 89)]
    vec_pro = df_feats_pro[feats_pro].iloc[i:i+1]
    prob_pro = model_pro.predict_proba(vec_pro)[0]
    
    print(f"Candle {t} | O: {o:.2f} C: {c:.2f} H: {h:.2f} L: {l:.2f}")
    print(f"   [SKRIPSI 65F] Noise: {prob_sk[0]*100:.1f}% | BUY: {prob_sk[1]*100:.1f}% | SELL: {prob_sk[2]*100:.1f}%")
    print(f"   [PRO 89F]     Noise: {prob_pro[0]*100:.1f}% | BUY: {prob_pro[1]*100:.1f}% | SELL: {prob_pro[2]*100:.1f}%")
