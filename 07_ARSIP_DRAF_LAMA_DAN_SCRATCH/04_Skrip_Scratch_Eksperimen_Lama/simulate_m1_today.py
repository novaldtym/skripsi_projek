import MetaTrader5 as mt5
import pandas as pd
from datetime import datetime, timedelta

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

print("=== SIMULASI M1 (1-MINUTE TICKS): REALISASI JIKA FIXED TP $8.50 / SL $6.50 (NO PREMATURE CHOKING) ===")

tot_pnl_live = -11.83
tot_pnl_fixed = 0.0

for t in trades:
    t_dt = datetime.strptime(t['time'], "%Y-%m-%d %H:%M:%S")
    # Ambil bar M1 selama 75 menit (Thesis horizon)
    rates = mt5.copy_rates_from('XAUUSD', mt5.TIMEFRAME_M1, t_dt, 75)
    if rates is None or len(rates) == 0:
        continue
    
    p0 = t['p0']
    is_buy = (t['type'] == 'BUY')
    tp = (p0 + 8.50) if is_buy else (p0 - 8.50)
    sl = (p0 - 6.50) if is_buy else (p0 + 6.50)
    
    outcome = "HORIZON"
    pnl = 0.0
    exit_p = rates[-1][4] # close of bar 75
    
    for r in rates:
        m1_hi = r[2]
        m1_lo = r[3]
        if is_buy:
            if m1_hi >= tp and m1_lo <= sl:
                # Keduanya kena di bar yg sama, anggap SL
                outcome = "SL"
                pnl = -6.50
                break
            elif m1_hi >= tp:
                outcome = "TP"
                pnl = +8.50
                break
            elif m1_lo <= sl:
                outcome = "SL"
                pnl = -6.50
                break
        else:
            if m1_lo <= tp and m1_hi >= sl:
                outcome = "SL"
                pnl = -6.50
                break
            elif m1_lo <= tp:
                outcome = "TP"
                pnl = +8.50
                break
            elif m1_hi >= sl:
                outcome = "SL"
                pnl = -6.50
                break
    else:
        # Horizon close
        pnl = (exit_p - p0) if is_buy else (p0 - exit_p)
        outcome = f"HORIZON ({pnl:+.2f})"
        
    tot_pnl_fixed += pnl
    print(f"Ticket #{t['ticket']} ({t['type']}) -> M1 Replay: {outcome} | PnL: ${pnl:+.2f}")

print("-" * 60)
print(f"TOTAL PnL DILAPORKAN LIVE (Dengan Cekikan Trailing): ${tot_pnl_live:+.2f} USD")
print(f"TOTAL PnL ASLI JIKA MURNI FIXED TP/SL (Tanpa Cekikan): ${tot_pnl_fixed:+.2f} USD")
mt5.shutdown()
