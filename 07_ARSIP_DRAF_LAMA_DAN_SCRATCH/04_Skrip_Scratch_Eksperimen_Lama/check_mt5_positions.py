import MetaTrader5 as mt5
import psutil
import json
import os

print("=== CHECKING MT5 POSITIONS ===")
if mt5.initialize():
    positions = mt5.positions_get(symbol="XAUUSD")
    if positions:
        print(f"Total open positions: {len(positions)}")
        for p in positions:
            print(f"Ticket: {p.ticket} | Magic: {p.magic} | Type: {'BUY' if p.type==0 else 'SELL'} | Vol: {p.volume} | Open: {p.price_open} | Cur: {p.price_current} | SL: {p.sl} | TP: {p.tp} | PnL: ${p.profit:.2f}")
    else:
        print("No open positions on MT5.")
    
    account_info = mt5.account_info()
    if account_info:
        print(f"Account: {account_info.login} | Balance: ${account_info.balance:.2f} | Equity: ${account_info.equity:.2f}")
    mt5.shutdown()
else:
    print("Failed to initialize MT5")

print("\n=== CHECKING PYTHON PROCESSES ===")
for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
    try:
        cmdline = proc.info.get('cmdline')
        if cmdline and any('python' in c.lower() for c in cmdline):
            cmd_str = ' '.join(cmdline)
            if 'skripsi' in cmd_str.lower() or 'bot' in cmd_str.lower() or 'dashboard' in cmd_str.lower():
                print(f"PID: {proc.info['pid']} | Cmd: {cmd_str}")
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        pass
