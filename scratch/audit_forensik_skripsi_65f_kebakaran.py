import os
import sys
import openpyxl
import pandas as pd
import numpy as np
import joblib
from datetime import datetime
import MetaTrader5 as mt5

# Load model
model = joblib.load('model_m15_zone_integrated_50.pkl')
print(f"Loaded Skripsi Model: {type(model)} with {model.n_features_in_} features")

# Load excel trades
excel_path = 'Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx'
df_trades = pd.read_excel(excel_path, sheet_name='Trade Log Skripsi 65F (v5.2)')
print(f"Total Live Trades Skripsi: {len(df_trades)}")

# Inspect last 15 trades
cols = ['Trade Ke-', 'Ticket Posisi', 'Waktu Open', 'Waktu Close', 'Tipe', 'Harga Entry', 'Harga Exit', 'Profit ($ USD)', 'Hasil']
print("\n--- 15 TRADE TERAKHIR SKRIPSI 65F ---")
print(df_trades.tail(15)[cols].to_string())

# Connect MT5 to fetch exact bars
mt5.initialize()
# Check the timestamps of trades 50 to 59
recent_trades = df_trades.tail(10)
print("\n--- ANALISIS SETIAP TRADE (50 - 59) ---")
for idx, row in recent_trades.iterrows():
    trade_no = row['Trade Ke-']
    ticket = row['Ticket Posisi']
    open_time = pd.to_datetime(row['Waktu Open'])
    t_type = row['Tipe']
    entry = row['Harga Entry']
    pnl = row['Profit ($ USD)']
    hasil = row['Hasil']
    print(f"Trade #{trade_no} | {t_type} @ {entry} | Open: {open_time} | Hasil: {hasil} ({pnl})")

mt5.shutdown()
