import sys, os
sys.path.insert(0, os.path.abspath('.'))
sys.path.insert(0, 'd:/SKRIPSI INFORMATIKA')
sys.stdout.reconfigure(encoding='utf-8')

import pandas as pd, numpy as np
import MetaTrader5 as mt5, joblib
if not mt5.initialize(): sys.exit(1)
sym = 'XAUUSD' if mt5.symbol_info('XAUUSD') else 'XAUUSDm'
base_model = joblib.load('model_m15_zone_integrated_50.pkl')
from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65

df_trades = pd.read_excel('Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx', sheet_name='Trade Log Skripsi 65F (v5.2)')
rates_m15 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 1500)
rates_h1 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1, 0, 1500)
rates_h4 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4, 0, 1500)
rates_d1 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_D1, 0, 300)
rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 1500)
mt5.shutdown()

df_m = pd.DataFrame(rates_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(rates_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(rates_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_d = pd.DataFrame(rates_d1); df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
df_x = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_x is not None: df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

df_feats = extract_65_features(df_m, df_1, df_4, df_x, df_d)

cols_to_check = ['close', 'RSI_14', 'BB_Pos', 'Dist_Support', 'Dist_Resistance', 'Trend_H1_Bull', 'H1_Dist_EMA50', 'Trend_H4_Bull', 'ADX_14', 'Volume_Ratio', 'Weekly_Range_Pos']

print('=== INSPECTING BAD BUY TRADES ===')
for b in [2, 12, 23, 34, 35]:
    r = df_trades[df_trades['Trade Ke-'] == b].iloc[0]
    t_open = pd.to_datetime(r['Waktu Open']) - pd.Timedelta(hours=7) - pd.Timedelta(minutes=15)
    if t_open in df_feats.index:
        row = df_feats.loc[t_open, cols_to_check]
        print(f"Trade #{b} ({r['Waktu Open']}):")
        for k, v in row.items():
            print(f"   {k:20s}: {v}")

print('\n=== INSPECTING BAD SELL TRADES ===')
for s in [14, 20, 32, 33, 37, 38]:
    r = df_trades[df_trades['Trade Ke-'] == s].iloc[0]
    t_open = pd.to_datetime(r['Waktu Open']) - pd.Timedelta(hours=7) - pd.Timedelta(minutes=15)
    if t_open in df_feats.index:
        row = df_feats.loc[t_open, cols_to_check]
        print(f"Trade #{s} ({r['Waktu Open']}):")
        for k, v in row.items():
            print(f"   {k:20s}: {v}")
