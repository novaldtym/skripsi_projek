import urllib.request, json
import MetaTrader5 as mt5
import pandas as pd
import numpy as np

req = urllib.request.Request('http://192.168.0.169:5000/api/trades?bot_filter=pro_only', headers={'User-Agent': 'QuantLGB'})
with urllib.request.urlopen(req, timeout=10) as r:
    trades = json.loads(r.read().decode())

assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
rates = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 1500)
mt5.shutdown()
df = pd.DataFrame(rates)
df['dt'] = pd.to_datetime(df['time'], unit='s')

print("=== FORENSIK MFE/MAE TRANSAKSI LOSS PRO PADA FASE CHOP (23-24 NOV) ===")
for t in trades:
    if t['time_in'] >= '2026-11-23 00:00:00' and float(t['profit']) < 0:
        tin = pd.to_datetime(t['time_in'])
        tout = pd.to_datetime(t['time_out'])
        sub = df[(df['dt'] >= tin - pd.Timedelta(minutes=15)) & (df['dt'] <= tout + pd.Timedelta(minutes=15))]
        op = float(t['open_price'])
        side = t['type']
        pnl = float(t['profit'])
        ticket = t['ticket']
        
        if len(sub) > 0:
            if side == 'BUY':
                max_fav = sub['high'].max() - op
                max_adv = op - sub['low'].min()
            else:
                max_fav = op - sub['low'].min()
                max_adv = sub['high'].max() - op
            print(f"Ticket {ticket} | {side:4s} @ {op:.2f} | PnL: ${pnl:+6.2f} | MFE (Max Cuan Sempat Floating): +${max_fav:5.2f} | MAE: -${max_adv:5.2f} | Waktu: {tin.strftime('%d-%m %H:%M')}")
        else:
            print(f"Ticket {ticket} | No candle overlap")
