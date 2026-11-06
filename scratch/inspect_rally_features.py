import os, sys
import pandas as pd, numpy as np
import MetaTrader5 as mt5

if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')

if not mt5.initialize(): sys.exit(1)

r_m15 = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 1000)
r_h1  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1, 0, 500)
r_h4  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4, 0, 200)
r_d1  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_D1, 0, 100)
r_dxy = mt5.copy_rates_from_pos("USDX", mt5.TIMEFRAME_M15, 0, 1000)
if r_dxy is None: r_dxy = mt5.copy_rates_from_pos("EURUSD", mt5.TIMEFRAME_M15, 0, 1000)
mt5.shutdown()

df = pd.DataFrame(r_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_h1 = pd.DataFrame(r_h1); df_h1['time'] = pd.to_datetime(df_h1['time'], unit='s'); df_h1.set_index('time', inplace=True)
df_h4 = pd.DataFrame(r_h4); df_h4['time'] = pd.to_datetime(df_h4['time'], unit='s'); df_h4.set_index('time', inplace=True)
df_d1 = pd.DataFrame(r_d1); df_d1['time'] = pd.to_datetime(df_d1['time'], unit='s'); df_d1.set_index('time', inplace=True)
df_dxy = pd.DataFrame(r_dxy); df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

sys.path.append(r"d:\SKRIPSI INFORMATIKA")
from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65
df_feats = extract_65_features(df, df_h1, df_h4, df_dxy, df_d1)

sub = df_feats.loc['2026-10-27 12:45:00':'2026-10-27 15:00:00']
print("Features around Oct 27 breakout:")
cols_to_check = [
    'close', 'RSI_14', 'BB_Pos', 'Dist_Resistance', 'Dist_Support', 
    'Breakout_Score_Bull', 'Trend_H1_Bull', 'Trend_H1_Strong', 'H1_Dist_EMA50',
    'Trend_H4_Bull', 'DXY_Trend', 'XAU_Return_3', 'XAU_Return_5'
]
cols_existing = [c for c in cols_to_check if c in sub.columns]
print(sub[cols_existing].to_string())
