import MetaTrader5 as mt5
import pandas as pd
import numpy as np

if mt5.initialize():
    rates_h1 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H1, 0, 300)
    df_h1 = pd.DataFrame(rates_h1)
    df_h1['time'] = pd.to_datetime(df_h1['time'], unit='s')
    df_h1['ema50'] = df_h1['close'].ewm(span=50, adjust=False).mean()
    df_h1['ema200'] = df_h1['close'].ewm(span=200, adjust=False).mean()

    rates_h4 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H4, 0, 300)
    df_h4 = pd.DataFrame(rates_h4)
    df_h4['time'] = pd.to_datetime(df_h4['time'], unit='s')
    df_h4['ema50'] = df_h4['close'].ewm(span=50, adjust=False).mean()
    df_h4['ema200'] = df_h4['close'].ewm(span=200, adjust=False).mean()

    print("=== H1 EMA on 2 Nov 2026 ===")
    h1_sub = df_h1[df_h1['time'] >= '2026-11-02 00:00:00'].head(12)
    for _, r in h1_sub.iterrows():
        print(f"{r['time']} | Close: {r['close']:.2f} | EMA50: {r['ema50']:.2f} | EMA200: {r['ema200']:.2f} | Bullish: {r['close'] > r['ema50']}")

    print("\n=== H4 EMA on 2 Nov 2026 ===")
    h4_sub = df_h4[df_h4['time'] >= '2026-11-02 00:00:00'].head(5)
    for _, r in h4_sub.iterrows():
        print(f"{r['time']} | Close: {r['close']:.2f} | EMA50: {r['ema50']:.2f} | EMA200: {r['ema200']:.2f} | Bullish: {r['close'] > r['ema50']}")

    mt5.shutdown()
