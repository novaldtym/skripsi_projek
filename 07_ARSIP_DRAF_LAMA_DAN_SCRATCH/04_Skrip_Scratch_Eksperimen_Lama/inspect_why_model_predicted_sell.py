import os
import sys
sys.path.insert(0, r'd:\SKRIPSI INFORMATIKA')
import pandas as pd
import numpy as np
import joblib
import MetaTrader5 as mt5
from datetime import datetime, timedelta

from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65

mt5.initialize()
SYMBOL = "XAUUSD"

# Ambil rates M15, H1, H4, DXY, D1
rates_m15 = mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_M15, 0, 500)
rates_h1  = mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_H1, 0, 800)
rates_h4  = mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_H4, 0, 800)
rates_d1  = mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_D1, 0, 150)
rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 800)

df_m = pd.DataFrame(rates_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(rates_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(rates_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_d = pd.DataFrame(rates_d1); df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
df_x = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_x is not None: df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

df_feats = extract_65_features(df_m, df_1, df_4, df_x, df_d)
model = joblib.load('model_m15_zone_integrated_50.pkl')

# Ambil 59 trades dari Excel
excel_path = 'Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx'
df_trades = pd.read_excel(excel_path, sheet_name='Trade Log Skripsi 65F (v5.2)')

print("="*100)
print("BEDAH FORENSIK LENGKAP 10 TRADE TERAKHIR (TRADES 50 - 59)")
print("="*100)

results = []
for idx, row in df_trades.tail(10).iterrows():
    trade_no = row['Trade Ke-']
    ticket = row['Ticket Posisi']
    t_wib = pd.to_datetime(row['Waktu Open'])
    t_broker = t_wib - timedelta(hours=7)
    # The candle that closed and triggered this order:
    closed_time = t_broker - timedelta(minutes=15)
    
    # Cari candle terdekat
    closest_idx = df_feats.index.asof(closed_time)
    
    if closest_idx is not None:
        vec = df_feats.loc[[closest_idx], FEATURES_65]
        probs = model.predict_proba(vec)[0]
        p_noise = round(probs[0] * 100, 1)
        p_buy   = round(probs[1] * 100, 1)
        p_sell  = round(probs[2] * 100, 1)
        
        r = vec.iloc[0]
        results.append({
            'Trade': f"#{trade_no}",
            'Type': row['Tipe'],
            'Hasil': row['Hasil'],
            'Time_WIB': t_wib.strftime('%H:%M'),
            'Bar_Closed': closest_idx.strftime('%H:%M'),
            'Close_Price': round(df_m.loc[closest_idx, 'close'], 2),
            'P_Buy': p_buy,
            'P_Sell': p_sell,
            'P_Noise': p_noise,
            'Trend_H1': int(r.get('Trend_H1_Bull', 0)),
            'Trend_H4': int(r.get('Trend_H4_Bull', 0)),
            'RSI_14': round(r.get('RSI_14', 0), 1),
            'Stoch_K': round(r.get('Stoch_K', 0), 1),
            'Dist_Res': round(r.get('Dist_Resistance', 0), 4),
            'Dist_Sup': round(r.get('Dist_Support', 0), 4),
            'EMA_Trend': int(r.get('M15_EMA_Trend', 0)),
            'XAU_Ret_5': round(r.get('XAU_Return_5', 0), 4)
        })

df_res = pd.DataFrame(results)
print(df_res.to_string(index=False))

mt5.shutdown()
