import MetaTrader5 as mt5
import pandas as pd
import numpy as np
import joblib

mt5.initialize()

# Get rates
rates_m15 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_M15, 0, 1000)
rates_h1 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H1, 0, 1000)
rates_h4 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H4, 0, 1000)
try: rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 1000)
except: rates_dxy = None

df_m = pd.DataFrame(rates_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(rates_h1) if rates_h1 is not None else None
if df_1 is not None: df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(rates_h4) if rates_h4 is not None else None
if df_4 is not None: df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_x = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_x is not None: df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

# Import feature extractor from bot
from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65, load_canonical_model

model = load_canonical_model()
df_feats = extract_65_features(df_m, df_1, df_4, df_x)

print("Checking candles around 2026-10-16 16:00 to 2026-10-16 23:00 (broker time vs local):")
print("Latest 20 candles in df_feats:")
sub = df_feats[['open', 'high', 'low', 'close', 'RSI_14', 'ATR_14', 'Trend_H1_Bull', 'Dist_Support', 'Dist_Resistance']].tail(25)
print(sub)

# Check model predictions on recent bars
preds = model.predict_proba(df_feats[FEATURES_65].tail(25))
for t, p, c in zip(sub.index, preds, sub['close']):
    print(f"{t} | Close: {c:.2f} | Buy: {p[1]*100:.1f}% | Sell: {p[0]*100:.1f}%")

mt5.shutdown()
