import sys
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import MetaTrader5 as mt5
import pandas as pd
from datetime import datetime, timedelta

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
if not mt5.initialize(path=MT5_PATH):
    print("MT5 init failed")
    sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
dt_open = datetime.strptime("2026-10-22 19:47:45", "%Y-%m-%d %H:%M:%S")
dt_from = dt_open - timedelta(hours=6)
dt_to = dt_open + timedelta(hours=6)

rates = mt5.copy_rates_range(symbol, mt5.TIMEFRAME_M15, dt_from, dt_to)
df = pd.DataFrame(rates)
df['dt'] = pd.to_datetime(df['time'], unit='s')
print("Total rates:", len(df))
for i, r in df.iterrows():
    c_t = r['dt']
    if c_t <= dt_open < (c_t + timedelta(minutes=15)):
        print(f"Entry idx={i}, candle_time={c_t}")
        h_idx = i + 5
        print(f"Horizon idx={h_idx}, candle_time={df.iloc[h_idx]['dt']}")
        break
mt5.shutdown()
