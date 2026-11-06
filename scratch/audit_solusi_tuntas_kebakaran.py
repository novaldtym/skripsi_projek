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

# Ambil 59 live trades dari Excel
excel_path = 'Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx'
df_trades = pd.read_excel(excel_path, sheet_name='Trade Log Skripsi 65F (v5.2)')
print(f"Total Live Trades: {len(df_trades)}")

# Load model Skripsi 65F
model_sk = joblib.load('model_m15_zone_integrated_50.pkl')
# Load model PRO 73F
model_pro = joblib.load('model_m15_pro_73_features.pkl')

print("="*100)
print("AUDIT KOMPARASI 59 LIVE TRADES: APAKAH 2-CLASS ATAU 3-CLASS? DAN BAGAIMANA CARA MENCEGAH LOSS STREAK?")
print("="*100)

# Cek struktur probabilitas pada ke-59 live trades
rates_m15 = mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_M15, 0, 1500)
rates_h1  = mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_H1, 0, 2000)
rates_h4  = mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_H4, 0, 2000)
rates_d1  = mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_D1, 0, 300)
rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 2000)

df_m = pd.DataFrame(rates_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(rates_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(rates_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_d = pd.DataFrame(rates_d1); df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
df_x = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_x is not None: df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

df_feats = extract_65_features(df_m, df_1, df_4, df_x, df_d)

# Analisis: Jika dipasang Trend Directional Filter (H1/H4 Trend Alignment):
# Rule: DILARANG SELL jika Trend_H1_Bull == 1 AND Trend_H4_Bull == 1
#       DILARANG BUY jika Trend_H1_Bull == 0 AND Trend_H4_Bull == 0
results_raw = []
results_filtered = []

for idx, row in df_trades.iterrows():
    trade_no = row['Trade Ke-']
    ticket = row['Ticket Posisi']
    t_wib = pd.to_datetime(row['Waktu Open'])
    t_broker = t_wib - timedelta(hours=7)
    closed_time = t_broker - timedelta(minutes=15)
    
    closest_idx = df_feats.index.asof(closed_time)
    if closest_idx is not None:
        r = df_feats.loc[closest_idx]
        h1_bull = int(r.get('Trend_H1_Bull', 0))
        h4_bull = int(r.get('Trend_H4_Bull', 0))
        h1_dist_ema = r.get('H1_Dist_EMA50', 0)
        rsi = r.get('RSI_14', 50)
        
        t_type = row['Tipe']
        hasil = row['Hasil']
        pnl = row['Profit ($ USD)']
        
        # Cek apakah trade ini MELAWAN ARUS HTF?
        is_counter_trend = False
        if t_type == 'SELL' and (h1_bull == 1 and h4_bull == 1):
            is_counter_trend = True
        elif t_type == 'BUY' and (h1_bull == 0 and h4_bull == 0):
            is_counter_trend = True
            
        results_raw.append({
            'Trade': trade_no,
            'Type': t_type,
            'Hasil': hasil,
            'PnL': pnl,
            'H1_Bull': h1_bull,
            'H4_Bull': h4_bull,
            'Counter_Trend': is_counter_trend
        })

df_audit = pd.DataFrame(results_raw)
print("\n--- STATISTIK COUNTER-TREND PADA 59 LIVE TRADES ---")
print(f"Total Trade: {len(df_audit)}")
ct = df_audit[df_audit['Counter_Trend'] == True]
print(f"Total Trade Melawan Trend HTF (H1 & H4): {len(ct)}")
ct_w = len(ct[ct['Hasil'] == 'WIN'])
ct_l = len(ct[ct['Hasil'] == 'LOSS'])
ct_pnl = ct['PnL'].sum()
print(f"Hasil Trade Melawan Trend: {ct_w} Win / {ct_l} Loss | Net PnL: ${ct_pnl:.2f}")

wt = df_audit[df_audit['Counter_Trend'] == False]
print(f"\nTotal Trade SEARAH / NETRAL Trend HTF: {len(wt)}")
wt_w = len(wt[wt['Hasil'] == 'WIN'])
wt_l = len(wt[wt['Hasil'] == 'LOSS'])
wt_wr = (wt_w / (wt_w + wt_l) * 100) if (wt_w + wt_l) > 0 else 0
wt_pnl = wt['PnL'].sum()
print(f"Hasil Trade Searah Trend: {wt_w} Win / {wt_l} Loss | Win Rate: {wt_wr:.1f}% | Net PnL: +${wt_pnl:.2f}")

mt5.shutdown()
