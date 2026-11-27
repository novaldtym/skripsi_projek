import sys, os
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import MetaTrader5 as mt5
import pandas as pd
import numpy as np

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("Gagal MT5")
        sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"

# Ambil 4 bar H1 dan 16 bar M15
rates_h1 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 1, 5)
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 1, 20)
mt5.shutdown()

df_h1 = pd.DataFrame(rates_h1); df_h1['time_dt'] = pd.to_datetime(df_h1['time'], unit='s'); df_h1.set_index('time_dt', inplace=True)
df_m15 = pd.DataFrame(rates_m15); df_m15['time_dt'] = pd.to_datetime(df_m15['time'], unit='s'); df_m15.set_index('time_dt', inplace=True)

print("--- H1 BARS ---")
for idx, r in df_h1.iterrows():
    print(f"H1 Bar: {idx} | Open: {r['open']} | Close: {r['close']}")

print("\n--- REINDEXING H1 TO M15 (METHOD FFIILL) ---")
h1_reindexed = df_h1['close'].reindex(df_m15.index, method='ffill')

df_check = pd.DataFrame({
    'M15_Close': df_m15['close'],
    'H1_Close_Leaked': h1_reindexed
})
print(df_check.head(10).to_string())

