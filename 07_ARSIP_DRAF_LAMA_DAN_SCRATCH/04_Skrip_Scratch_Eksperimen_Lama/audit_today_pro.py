import MetaTrader5 as mt5
import pandas as pd
import datetime

mt5.initialize()
pro_trades = [
    {'ticket': 2717301893, 'type': 'SELL', 'p0': 4114.73, 'time': '2026-10-21 06:45:01'},
    {'ticket': 2717523047, 'type': 'SELL', 'p0': 4116.966, 'time': '2026-10-21 08:00:00'},
    {'ticket': 2717646195, 'type': 'SELL', 'p0': 4108.851, 'time': '2026-10-21 08:15:01'},
    {'ticket': 2718093524, 'type': 'SELL', 'p0': 4117.31, 'time': '2026-10-21 10:00:00'},
    {'ticket': 2718216552, 'type': 'SELL', 'p0': 4121.221, 'time': '2026-10-21 10:30:00'},
]

print("=== AUDIT MAKSIMUM FLOATING TIAP TRADE PRO HARI INI ===")
for t in pro_trades:
    t_dt = datetime.datetime.strptime(t['time'], '%Y-%m-%d %H:%M:%S')
    rates = mt5.copy_rates_from('XAUUSD', mt5.TIMEFRAME_M15, t_dt, 8)
    if rates is not None and len(rates) > 0:
        highs = [r[2] for r in rates]
        lows = [r[3] for r in rates]
        max_favorable = t['p0'] - min(lows)
        max_adverse = max(highs) - t['p0']
        print(f"PRO #{t['ticket']} (SELL @ {t['p0']:.2f}) -> Max Untung Sempat: +${max_favorable:.2f} (+{max_favorable*10:.0f} pips) | Max Floating Rugi: -${max_adverse:.2f}")

for tp_target in [4.50, 6.50, 7.50]:
    tot = 0.0; w = 0; l = 0; h = 0
    for t in pro_trades:
        t_dt = datetime.datetime.strptime(t['time'], '%Y-%m-%d %H:%M:%S')
        rates = mt5.copy_rates_from('XAUUSD', mt5.TIMEFRAME_M1, t_dt, 75)
        if rates is None or len(rates) == 0: continue
        p0 = t['p0']; tp = p0 - tp_target; sl = p0 + 6.50
        pnl = 0.0
        for r in rates:
            hi, lo = r[2], r[3]
            if lo <= tp: pnl = tp_target; w += 1; break
            elif hi >= sl: pnl = -6.50; l += 1; break
        else:
            pnl = p0 - rates[-1][4]
            h += 1
        tot += pnl
    print(f"PRO Target TP ${tp_target:.2f} / SL $6.50 -> Net PnL: ${tot:+.2f} USD | Win: {w}, Loss: {l}, Horizon: {h}")

mt5.shutdown()
