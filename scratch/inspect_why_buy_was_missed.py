import os
import sys
import numpy as np
import pandas as pd
import MetaTrader5 as mt5

if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')

if not mt5.initialize():
    print("Failed to connect to MT5")
    sys.exit(1)

r_m15 = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 1000)
mt5.shutdown()

df = pd.DataFrame(r_m15)
df['time'] = pd.to_datetime(df['time'], unit='s')
df.set_index('time', inplace=True)

# Look at 2026-10-27 from 12:00 to 16:00 broker time
sub = df.loc['2026-10-27 12:00:00':'2026-10-27 16:00:00']
print("Candles on Oct 27 afternoon:")
for t, row in sub.iterrows():
    print(f"{t} | Open: {row['open']} | High: {row['high']} | Low: {row['low']} | Close: {row['close']}")
