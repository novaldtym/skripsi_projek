# -*- coding: utf-8 -*-
import openpyxl, pandas as pd, numpy as np, joblib, MetaTrader5 as mt5, sys, os
from datetime import datetime, timedelta

sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
mt5.initialize(path=MT5_PATH)

wb = openpyxl.load_workbook("Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx", data_only=True)
sheet = wb.active
trade_times = []
for r in range(2, sheet.max_row + 1):
    t_str = sheet.cell(r, 3).value
    t_res = sheet.cell(r, 12).value
    t_entry = sheet.cell(r, 9).value
    trade_times.append((r-1, pd.to_datetime(t_str), t_entry, t_res))

rates_m15 = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 300)
rates_h1  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1, 0, 100)
rates_h4  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4, 0, 50)
mt5.symbol_select("DXY", True)
rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 300)
mt5.shutdown()

def to_df(rates):
    d = pd.DataFrame(rates)
    d['time'] = pd.to_datetime(d['time'], unit='s') + pd.Timedelta(hours=7)
    d.set_index('time', inplace=True)
    return d

df_m15 = to_df(rates_m15)
df_h1  = to_df(rates_h1)
df_h4  = to_df(rates_h4)
df_dxy = to_df(rates_dxy)

from canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features
from pro_73_features import extract_73_pro_features, PRO_73_FEATS

df_feat_65 = extract_canonical_65_features(df_m15.reset_index())
df_feat_73 = extract_73_pro_features(df_m15, df_h1, df_h4, df_dxy)

m_skripsi = joblib.load('model_m15_zone_integrated_50.pkl')
m_pro = joblib.load('model_m15_pro_73_features.pkl')

print("="*110)
print(f"{'No':<4} | {'Waktu Open':<20} | {'Entry':<8} | {'Hasil':<6} | {'Skripsi P(Sell)':<16} | {'PRO P(Sell)':<16} | {'Konsistensi Sinyal'}")
print("="*110)

for no, t_open, entry, res in trade_times:
    b65 = df_feat_65[df_feat_65.index <= t_open].iloc[-1:]
    b73 = df_feat_73[df_feat_73.index <= t_open].iloc[-1:]
    
    ps = m_skripsi.predict_proba(b65[CANONICAL_65])[0]
    pp = m_pro.predict_proba(b73[PRO_73_FEATS])[0]
    
    skr_sell = ps[2] * 100
    pro_sell = pp[2] * 100
    
    konsistensi = "KONSISTEN SELL" if (skr_sell >= 50 and pro_sell >= 50) else ("DIVERGEN" if (skr_sell >= 50 or pro_sell >= 50) else "STANDBY")
    print(f"{no:<4} | {str(t_open):<20} | {entry:<8.2f} | {res:<6} | {skr_sell:<15.1f}% | {pro_sell:<15.1f}% | {konsistensi}")
