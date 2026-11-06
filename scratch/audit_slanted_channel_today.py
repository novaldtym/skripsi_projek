import MetaTrader5 as mt5
import pandas as pd
import numpy as np

if not mt5.initialize():
    print("MT5 init failed")
    exit()

rates = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_M15, 0, 100)
mt5.shutdown()

df = pd.DataFrame(rates)
df['time'] = pd.to_datetime(df['time'], unit='s')
lookback = 30
x = np.arange(lookback)
xm = x.mean()
xv = ((x - xm)**2).sum()
wp = (x - xm) / xv

s_high = df['high'].rolling(lookback).apply(lambda y: np.dot(y, wp), raw=True).values
s_low  = df['low'].rolling(lookback).apply(lambda y: np.dot(y, wp), raw=True).values
mean_h = df['high'].rolling(lookback).mean().values
mean_l = df['low'].rolling(lookback).mean().values
int_h = mean_h - s_high * xm
int_l = mean_l - s_low * xm
curr_x = lookback - 1
dyn_res = s_high * curr_x + int_h
dyn_sup = s_low * curr_x + int_l

df['slope_res'] = s_high
df['slope_sup'] = s_low
df['dyn_res'] = dyn_res
df['dyn_sup'] = dyn_sup
df['headroom'] = dyn_res - df['close']
df['channel_width'] = dyn_res - dyn_sup

# Check at 13:30 WIB (which is 06:30 server time)
target_bars = df[df['time'].dt.strftime('%H:%M').isin(['05:45', '06:00', '06:15', '06:30', '06:45', '07:00', '07:15', '07:30'])]
for i, r in target_bars.iterrows():
    wib_hour = (r['time'].hour + 7) % 24
    print(f"Server {r['time'].strftime('%H:%M')} (WIB {wib_hour:02d}:{r['time'].minute:02d}) | Close: ${r['close']:.2f} | Slope Atap: {r['slope_res']:.3f} | Atap Miring: ${r['dyn_res']:.2f} | Jarak ke Atap: ${r['headroom']:.2f} | Lebar Kanal: ${r['channel_width']:.2f}")
