import MetaTrader5 as mt5
import pandas as pd
import datetime

mt5.initialize()
trades = [
    {'ticket': 2717017731, 'type': 'SELL', 'p0': 4123.326, 'time': '2026-10-21 03:52:07'},
    {'ticket': 2717158635, 'type': 'SELL', 'p0': 4130.238, 'time': '2026-10-21 05:30:00'},
    {'ticket': 2717240845, 'type': 'BUY',  'p0': 4118.738, 'time': '2026-10-21 06:15:01'},
    {'ticket': 2717378402, 'type': 'BUY',  'p0': 4117.222, 'time': '2026-10-21 07:15:00'},
    {'ticket': 2717523322, 'type': 'SELL', 'p0': 4116.045, 'time': '2026-10-21 08:00:01'},
    {'ticket': 2717646142, 'type': 'SELL', 'p0': 4108.974, 'time': '2026-10-21 08:15:01'},
    {'ticket': 2717731283, 'type': 'BUY',  'p0': 4117.598, 'time': '2026-10-21 08:30:01'},
    {'ticket': 2717810461, 'type': 'SELL', 'p0': 4117.558, 'time': '2026-10-21 08:45:01'},
    {'ticket': 2718093445, 'type': 'SELL', 'p0': 4117.299, 'time': '2026-10-21 10:00:00'},
    {'ticket': 2718161952, 'type': 'SELL', 'p0': 4116.650, 'time': '2026-10-21 10:15:00'},
    {'ticket': 2718283116, 'type': 'SELL', 'p0': 4121.014, 'time': '2026-10-21 10:45:00'},
]

for tp_target in [4.50, 5.50, 6.50, 7.50, 8.50]:
    tot = 0.0; w = 0; l = 0; h = 0
    for t in trades:
        t_dt = datetime.datetime.strptime(t['time'], '%Y-%m-%d %H:%M:%S')
        rates = mt5.copy_rates_from('XAUUSD', mt5.TIMEFRAME_M1, t_dt, 75)
        if rates is None or len(rates) == 0: continue
        p0 = t['p0']; is_buy = (t['type'] == 'BUY')
        tp = (p0 + tp_target) if is_buy else (p0 - tp_target)
        sl = (p0 - 6.50) if is_buy else (p0 + 6.50)
        pnl = 0.0
        for r in rates:
            hi, lo = r[2], r[3]
            if is_buy:
                if hi >= tp: pnl = tp_target; w += 1; break
                elif lo <= sl: pnl = -6.50; l += 1; break
            else:
                if lo <= tp: pnl = tp_target; w += 1; break
                elif hi >= sl: pnl = -6.50; l += 1; break
        else:
            pnl = (rates[-1][4] - p0) if is_buy else (p0 - rates[-1][4])
            h += 1
        tot += pnl
    print(f"Target TP ${tp_target:.2f} / SL $6.50 -> Net PnL: ${tot:+.2f} USD | Win: {w}, Loss: {l}, Horizon: {h}")
mt5.shutdown()
