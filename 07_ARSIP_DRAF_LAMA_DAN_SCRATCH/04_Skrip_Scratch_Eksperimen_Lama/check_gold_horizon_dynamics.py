import os, sys, warnings
import numpy as np, pandas as pd, MetaTrader5 as mt5
from lightgbm import LGBMClassifier

warnings.filterwarnings('ignore')
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
mt5.initialize(path=MT5_PATH)
symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
r_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 25000)
mt5.shutdown()

df = pd.DataFrame(r_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
c = df['close'].values; h = df['high'].values; l = df['low'].values
n = len(c)

print(f"Total Candle: {n}")
# Cek berapa persen candle yang bisa mencapai $6.50 dalam 5 bar vs 8 bar vs 10 bar vs 12 bar
for hor in [5, 8, 10, 12, 16]:
    b_hit = 0; s_hit = 0; none_hit = 0; both_hit = 0
    tp = 6.50; sl = 6.50
    for i in range(n - hor):
        c0 = c[i]
        b_win = any(h[i+s] >= c0 + tp for s in range(1, hor+1))
        b_loss = any(l[i+s] <= c0 - sl for s in range(1, hor+1))
        if b_win and not b_loss: b_hit += 1
        elif b_loss and not b_win: s_hit += 1
        elif b_win and b_loss: both_hit += 1
        else: none_hit += 1
    tot = n - hor
    print(f"Horizon {hor:2d} bar ({hor*15:3d} min): Pure Win={b_hit/tot*100:.1f}% | Pure Loss={s_hit/tot*100:.1f}% | Whipsaw(Both)={both_hit/tot*100:.1f}% | Stagnant(None)={none_hit/tot*100:.1f}%")
