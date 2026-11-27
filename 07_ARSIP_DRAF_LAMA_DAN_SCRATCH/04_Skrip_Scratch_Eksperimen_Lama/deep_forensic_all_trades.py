import sys
import os
BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import MetaTrader5 as mt5
import pandas as pd
import numpy as np
import datetime

def analyze_all_trades():
    if not mt5.initialize():
        print("MT5 init failed")
        return

    from_dt = datetime.datetime(2026, 11, 5, 0, 0)
    to_dt   = datetime.datetime(2026, 11, 7, 23, 59)
    deals = mt5.history_deals_get(from_dt, to_dt)
    
    positions = {}
    for d in deals:
        if d.position_id == 0: continue
        if d.magic in [123242, 155701]:
            if d.position_id not in positions:
                positions[d.position_id] = {'in': None, 'out': None}
            if d.entry == 0:
                positions[d.position_id]['in'] = d
            elif d.entry in [1, 2]:
                positions[d.position_id]['out'] = d

    print(f"Total positions captured: {len(positions)}")

    # Ambil bar M15 untuk cross-reference
    sym = 'XAUUSD' if mt5.symbol_info('XAUUSD') else 'XAUUSDm'
    rates = mt5.copy_rates_range(sym, mt5.TIMEFRAME_M15, datetime.datetime(2026, 11, 4, 0, 0), datetime.datetime(2026, 11, 7, 4, 0))
    df_bars = pd.DataFrame(rates)
    df_bars['bar_time'] = pd.to_datetime(df_bars['time'], unit='s')
    df_bars.set_index('bar_time', inplace=True)

    mt5.shutdown()

    trade_list = []
    for pid, p in positions.items():
        din = p['in']
        dout = p['out']
        if not din: continue
        t_open = datetime.datetime.fromtimestamp(din.time)
        t_close = datetime.datetime.fromtimestamp(dout.time) if dout else None
        pnl = dout.profit if dout else 0.0
        trade_type = "BUY" if din.type == 0 else "SELL"
        bot_label = "SKRIPSI (123242)" if din.magic == 123242 else "PRO (155701)"
        
        trade_list.append({
            'pos_id': pid,
            'bot': bot_label,
            'open_time': t_open,
            'close_time': t_close,
            'type': trade_type,
            'open_p': din.price,
            'close_p': dout.price if dout else None,
            'pnl': pnl,
            'cmt_in': din.comment,
            'cmt_out': dout.comment if dout else ''
        })

    df_trades = pd.DataFrame(trade_list)
    df_trades.sort_values(by='open_time', inplace=True)

    print("\n" + "="*80)
    print("DETAIL SEMUA TRADE THURSDAY (5 NOV) & FRIDAY (6 NOV)")
    print("="*80)
    for idx, r in df_trades.iterrows():
        res = "WIN" if r['pnl'] > 0.5 else ("LOSS" if r['pnl'] < -0.5 else "BEP")
        print(f"[{r['bot']}] {r['type']} @ ${r['open_p']:.2f} ({r['open_time']}) -> Exit @ ${r['close_p']:.2f} ({r['close_time']}) | PnL: ${r['pnl']:+.2f} [{res}] | {r['cmt_out']}")

if __name__ == '__main__':
    analyze_all_trades()

