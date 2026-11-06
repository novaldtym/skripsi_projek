import os, sys
import numpy as np
import pandas as pd
import MetaTrader5 as mt5

if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')

if not mt5.initialize():
    print("Failed MT5")
    sys.exit(1)

r_m15 = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 20000)
mt5.shutdown()

df = pd.DataFrame(r_m15)
c = df['close'].values; h = df['high'].values; l = df['low'].values
n = len(c)

tp_val = 8.50; sl_val = 6.50

for horiz in [5, 12, 20, 32]:
    y = np.zeros(n, dtype=int)
    for i in range(n - horiz):
        p0 = c[i]
        b_tp = p0 + tp_val; b_sl = p0 - sl_val
        s_tp = p0 - tp_val; s_sl = p0 + sl_val
        b_hit = 0; s_hit = 0
        for s in range(1, horiz + 1):
            if h[i+s] >= b_tp: b_hit = 1; break
            elif l[i+s] <= b_sl: b_hit = -1; break
        for s in range(1, horiz + 1):
            if l[i+s] <= s_tp: s_hit = 1; break
            elif h[i+s] >= s_sl: s_hit = -1; break
        if b_hit == 1 and s_hit != 1: y[i] = 1
        elif s_hit == 1 and b_hit != 1: y[i] = 2
        else: y[i] = 0
    u, counts = np.unique(y[:-horiz], return_counts=True)
    pcts = counts / len(y[:-horiz]) * 100
    print(f"Horizon {horiz:2d} bars: Noise (0): {pcts[0]:.1f}%, Buy (1): {pcts[1]:.1f}%, Sell (2): {pcts[2]:.1f}%")
