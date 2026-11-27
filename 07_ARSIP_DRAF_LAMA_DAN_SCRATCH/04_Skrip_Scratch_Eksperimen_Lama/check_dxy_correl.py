import MetaTrader5 as mt5
import pandas as pd
from datetime import datetime

if mt5.initialize():
    rates_xau = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1, 0, 72)
    rates_dxy = mt5.copy_rates_from_pos("USDX", mt5.TIMEFRAME_H1, 0, 72)
    if rates_dxy is None:
        rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_H1, 0, 72)
    
    if rates_xau is not None:
        df_xau = pd.DataFrame(rates_xau)
        df_xau['dt'] = pd.to_datetime(df_xau['time'], unit='s')
        print(f"XAU H1: from {df_xau['dt'].iloc[0]} to {df_xau['dt'].iloc[-1]}")
        print(f"XAU Range: Open={df_xau['open'].iloc[0]:.2f}, High={df_xau['high'].max():.2f}, Low={df_xau['low'].min():.2f}, Close={df_xau['close'].iloc[-1]:.2f}")
    
    if rates_dxy is not None:
        df_dxy = pd.DataFrame(rates_dxy)
        df_dxy['dt'] = pd.to_datetime(df_dxy['time'], unit='s')
        print(f"DXY H1: from {df_dxy['dt'].iloc[0]} to {df_dxy['dt'].iloc[-1]}")
        print(f"DXY Range: Open={df_dxy['open'].iloc[0]:.2f}, High={df_dxy['high'].max():.2f}, Low={df_dxy['low'].min():.2f}, Close={df_dxy['close'].iloc[-1]:.2f}")
    else:
        print("DXY symbol not directly on MT5 chart rates.")
    mt5.shutdown()
