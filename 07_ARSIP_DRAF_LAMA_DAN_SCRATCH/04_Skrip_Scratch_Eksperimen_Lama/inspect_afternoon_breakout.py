import MetaTrader5 as mt5
import pandas as pd
import numpy as np
import joblib

mt5.initialize()
symbol = "XAUUSD"
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 500)
rates_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 200)
rates_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 100)
rates_d1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_D1, 0, 50)
rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 500)
mt5.shutdown()

import sys
sys.path.append(r"d:\SKRIPSI INFORMATIKA")
from Eksekusi_Otomatis_Trading_Bot import extract_50_features, FEATURES_65

df_m = pd.DataFrame(rates_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(rates_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(rates_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_d = pd.DataFrame(rates_d1); df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
df_x = pd.DataFrame(rates_dxy); df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

df_feats = extract_50_features(df_m, df_1, df_4, df_x, df_d)

model = joblib.load("model_m15_canonical_65.pkl")

# Bar-bar dari jam 16:00 sampai 18:30 WIB
print("=== PREDIKSI PROBABILITAS SETIAP BAR M15 SORE INI ===")
for i in range(-10, 0):
    row_time = df_feats.index[i]
    vec = df_feats[FEATURES_65].iloc[i:i+1]
    probs = model.predict_proba(vec)[0]
    c_p = df_feats['close'].iloc[i]
    rsi = df_feats['RSI_14'].iloc[i]
    bb_pos = df_feats['BB_Pos'].iloc[i]
    h1_t = df_feats['Trend_H1_Bull'].iloc[i]
    h4_t = df_feats['Trend_H4_Bull'].iloc[i]
    dist_res = df_feats['Dist_Resistance'].iloc[i]
    print(f"Bar: {row_time} | Close: {c_p:.2f} | RSI: {rsi:.1f} | BB_Pos: {bb_pos:.2f} | H1 Bull: {h1_t} H4 Bull: {h4_t} | Dist_Res: {dist_res:.5f}")
    print(f"   -> PROBS: Standby/Noise: {probs[0]*100:.1f}% | BUY: {probs[1]*100:.1f}% | SELL: {probs[2]*100:.1f}%")
