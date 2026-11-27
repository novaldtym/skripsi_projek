import MetaTrader5 as mt5
import pandas as pd
import datetime

if mt5.initialize():
    sym = 'XAUUSD' if mt5.symbol_info('XAUUSD') else 'XAUUSDm'
    rates = mt5.copy_rates_range(sym, mt5.TIMEFRAME_M15, datetime.datetime(2026, 11, 6, 8, 0), datetime.datetime(2026, 11, 6, 12, 0))
    df = pd.DataFrame(rates)
    df['broker_time'] = pd.to_datetime(df['time'], unit='s')
    df['wib_time'] = df['broker_time'] + pd.Timedelta(hours=5)
    for _, r in df.iterrows():
        print(f"Broker: {r['broker_time']} | WIB: {r['wib_time']} | Close: {r['close']}")
    mt5.shutdown()

