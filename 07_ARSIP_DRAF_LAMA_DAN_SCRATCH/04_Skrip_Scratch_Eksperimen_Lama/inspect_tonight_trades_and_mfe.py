import sys, os, time, datetime
import MetaTrader5 as mt5
import pandas as pd
import numpy as np

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"

if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("Gagal koneksi MT5")
        sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"

# Ambil history deals hari ini
utc_from = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=12)
utc_to = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=2)

deals = mt5.history_deals_get(utc_from, utc_to)
print(f"Total deals dalam 12 jam terakhir: {len(deals) if deals else 0}")

deals_list = [d._asdict() for d in deals] if deals else []
df_deals = pd.DataFrame(deals_list)
if not df_deals.empty:
    df_deals['time_dt'] = pd.to_datetime(df_deals['time'], unit='s')
    print("\n--- DEALS TERAKHIR HARI INI ---")
    cols = ['time_dt', 'position_id', 'symbol', 'type', 'entry', 'volume', 'price', 'profit', 'comment']
    existing_cols = [c for c in cols if c in df_deals.columns]
    print(df_deals[existing_cols].tail(25).to_string())

# Ambil lilin M15 20 jam terakhir
rates = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 30)
df_rates = pd.DataFrame(rates)
df_rates['time_dt'] = pd.to_datetime(df_rates['time'], unit='s')
print("\n--- 15 LILIN M15 TERAKHIR ---")
for idx, r in df_rates.tail(15).iterrows():
    body = r['close'] - r['open']
    rng = r['high'] - r['low']
    print(f"{r['time_dt']} (MT5) | Open: {r['open']:.2f} | High: {r['high']:.2f} | Low: {r['low']:.2f} | Close: {r['close']:.2f} | Body: {body:+.2f} | Range: {rng:.2f}")

mt5.shutdown()
