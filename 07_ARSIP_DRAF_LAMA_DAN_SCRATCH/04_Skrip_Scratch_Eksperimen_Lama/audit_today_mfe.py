import MetaTrader5 as mt5
import pandas as pd
from datetime import datetime

mt5.initialize()

# List of today's 11 trades on Skripsi
trades = [
    {"ticket": 2717017731, "type": "SELL", "p0": 4123.326, "sl": 4129.83, "tp": 4114.83, "time": "2026-10-21 03:52:07"},
    {"ticket": 2717158635, "type": "SELL", "p0": 4130.238, "sl": 4136.74, "tp": 4121.74, "time": "2026-10-21 05:30:00"},
    {"ticket": 2717240845, "type": "BUY",  "p0": 4118.738, "sl": 4112.24, "tp": 4127.24, "time": "2026-10-21 06:15:01"},
    {"ticket": 2717378402, "type": "BUY",  "p0": 4117.222, "sl": 4110.72, "tp": 4125.72, "time": "2026-10-21 07:15:00"},
    {"ticket": 2717523322, "type": "SELL", "p0": 4116.045, "sl": 4122.82, "tp": 4105.32, "time": "2026-10-21 08:00:01"},
    {"ticket": 2717646142, "type": "SELL", "p0": 4108.974, "sl": 4115.12, "tp": 4100.12, "time": "2026-10-21 08:15:01"},
    {"ticket": 2717731283, "type": "BUY",  "p0": 4117.598, "sl": 4111.24, "tp": 4126.24, "time": "2026-10-21 08:30:01"},
    {"ticket": 2717810461, "type": "SELL", "p0": 4117.558, "sl": 4124.06, "tp": 4109.06, "time": "2026-10-21 08:45:01"},
    {"ticket": 2718093445, "type": "SELL", "p0": 4117.299, "sl": 4123.80, "tp": 4108.80, "time": "2026-10-21 10:00:00"},
    {"ticket": 2718161952, "type": "SELL", "p0": 4116.650, "sl": 4123.22, "tp": 4108.22, "time": "2026-10-21 10:15:00"},
    {"ticket": 2718283116, "type": "SELL", "p0": 4121.014, "sl": 4127.51, "tp": 4112.51, "time": "2026-10-21 10:45:00"},
]

print("=== AUDIT MAKSIMUM FLOATING TIAP TRADE HARI INI ===")
for t in trades:
    # Ambil 10 lilin M15 sejak open
    t_dt = datetime.strptime(t['time'], "%Y-%m-%d %H:%M:%S")
    rates = mt5.copy_rates_from('XAUUSD', mt5.TIMEFRAME_M15, t_dt, 8)
    if rates is not None and len(rates) > 0:
        highs = [r[2] for r in rates]
        lows = [r[3] for r in rates]
        if t['type'] == 'BUY':
            max_favorable = max(highs) - t['p0']
            max_adverse = t['p0'] - min(lows)
        else:
            max_favorable = t['p0'] - min(lows)
            max_adverse = max(highs) - t['p0']
        
        print(f"Ticket #{t['ticket']} ({t['type']} @ {t['p0']:.2f}) -> Max Untung Sempat: +${max_favorable:.2f} (+{max_favorable*10:.0f} pips) | Max Floating Rugi: -${max_adverse:.2f}")

mt5.shutdown()
