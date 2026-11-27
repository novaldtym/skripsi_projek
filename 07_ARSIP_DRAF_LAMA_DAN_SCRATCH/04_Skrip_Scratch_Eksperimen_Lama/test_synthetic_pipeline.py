import os
import sys
sys.path.append("d:/SKRIPSI INFORMATIKA")
import pandas as pd
import numpy as np
import ref25_ref26_engine as r25
import joblib

path = r"d:\SKRIPSI INFORMATIKA\data_synthetic_10x\DATA_SYNTHETIC_QUARTER_3M_SEED_101.csv"
df = pd.read_csv(path)
df['time'] = pd.to_datetime(df['time'])
df = df.set_index('time')

# Resample H1 and H4
df_m = df[['open', 'high', 'low', 'close', 'tick_volume']].copy()
df_h1 = df_m.resample('1h').agg({
    'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'
}).dropna()

df_h4 = df_m.resample('4h').agg({
    'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'
}).dropna()

df_dxy = pd.DataFrame({
    'open': df['dxy_open'], 'high': df['dxy_high'], 'low': df['dxy_low'], 'close': df['dxy_close'], 'tick_volume': df['dxy_volume']
}, index=df.index)

df_dxy_h1 = df_dxy.resample('1h').agg({
    'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'
}).dropna()

df_dxy_h4 = df_dxy.resample('4h').agg({
    'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'
}).dropna()

print("Resampling complete. Testing feature extraction...")
b_all, fcols, zb_all, zs_all, atr_all = r25.extract_ref27_ref28_features(
    df_m, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy, df_dxy_h1=df_dxy_h1, df_dxy_h4=df_dxy_h4
)
print("Features extracted successfully! Shape:", b_all.shape)
print("Number of feature columns:", len(fcols))

# Load model and test predict
bundle_skripsi = joblib.load("d:/SKRIPSI INFORMATIKA/model_m15_skripsi_v27.pkl")
preds = bundle_skripsi.predict_proba(b_all[fcols].iloc[:100])
print("Prediction test success! Sample prediction:", preds[0])
