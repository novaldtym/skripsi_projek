import os, sys, datetime
import pandas as pd
import numpy as np
import joblib
import MetaTrader5 as mt5

sys.path.append(r'd:\SKRIPSI INFORMATIKA')
from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65

mt5.initialize()

rates_m15 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_M15, 0, 1000)
rates_h1  = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H1, 0, 1000)
rates_h4  = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H4, 0, 1000)
rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 1000)

df_m = pd.DataFrame(rates_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(rates_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(rates_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_x = pd.DataFrame(rates_dxy); df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

df_feats = extract_65_features(df_m, df_1, df_4, df_x)
model = joblib.load(r'd:\SKRIPSI INFORMATIKA\model_m15_zone_integrated_50.pkl')

sub = df_feats[(df_feats.index >= '2026-10-15 12:00:00') & (df_feats.index <= '2026-10-15 16:00:00')]
for idx, row in sub.iterrows():
    vec = row[FEATURES_65].to_frame().T
    probs = model.predict_proba(vec)[0]
    raw_z = model.predict(vec, raw_score=True)[0]
    wib = idx + pd.Timedelta(hours=7)
    o = row['open']
    c = row['close']
    print(f"Server: {idx} | WIB: {wib} | O={o:.2f} C={c:.2f} | Buy: {probs[1]*100:.1f}%, Sell: {probs[0]*100:.1f}% | z: {raw_z:.4f}")

mt5.shutdown()
