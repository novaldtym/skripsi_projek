import MetaTrader5 as mt5
import pandas as pd
import datetime

mt5.initialize()

now = datetime.datetime.now()
from_date = now - datetime.timedelta(days=2)
deals = mt5.history_deals_get(from_date, now)

# Kumpulkan semua posisi
positions = {}
if deals:
    for d in deals:
        if d.magic == 155701:
            pos_id = d.position_id
            if pos_id not in positions:
                positions[pos_id] = {'entry_deal': None, 'exit_deal': None}
            if d.entry == mt5.DEAL_ENTRY_IN:
                positions[pos_id]['entry_deal'] = d
            elif d.entry == mt5.DEAL_ENTRY_OUT:
                positions[pos_id]['exit_deal'] = d

# Cek posisi aktif
active_pos = mt5.positions_get(symbol='XAUUSD')
active_dict = {}
if active_pos:
    for p in active_pos:
        if p.magic == 155701:
            active_dict[p.ticket] = p

print(f"Total closed positions in history: {len(positions)}")
print(f"Total active positions right now: {len(active_dict)}")

all_pos_list = []
for pid, pdata in sorted(positions.items(), key=lambda x: x[1]['entry_deal'].time if x[1]['entry_deal'] else 0):
    ed = pdata['entry_deal']
    xd = pdata['exit_deal']
    if ed:
        t_open = datetime.datetime.fromtimestamp(ed.time)
        t_type = 'BUY' if ed.type == 0 else 'SELL'
        xt_str = datetime.datetime.fromtimestamp(xd.time).strftime('%Y-%m-%d %H:%M:%S') if xd else 'STILL_OPEN'
        profit_mt5 = xd.profit if xd else 0.0
        comm_mt5 = xd.comment if xd else '-'
        all_pos_list.append({
            'ticket': pid,
            'type': t_type,
            'entry_price': ed.price,
            'open_time': t_open,
            'mt5_exit_time': xt_str,
            'mt5_profit': profit_mt5,
            'mt5_comment': comm_mt5
        })

for pid, p in active_dict.items():
    t_open = datetime.datetime.fromtimestamp(p.time)
    t_type = 'BUY' if p.type == 0 else 'SELL'
    all_pos_list.append({
        'ticket': pid,
        'type': t_type,
        'entry_price': p.price_open,
        'open_time': t_open,
        'mt5_exit_time': 'ACTIVE_NOW',
        'mt5_profit': p.profit,
        'mt5_comment': 'RUNNING'
    })

print("\n" + "="*80)
print("DAFTAR TRADE ASLI MT5 HARI INI (TOTAL ORDER YANG DIAMBIL BOT PRO)")
print("="*80)
for i, pos in enumerate(all_pos_list, 1):
    print(f"#{i:2d} | Tiket #{pos['ticket']} | {pos['type']} @ ${pos['entry_price']:.2f} | Open: {pos['open_time']} | MT5 PnL: ${pos['mt5_profit']:+5.2f} | MT5 Status: {pos['mt5_comment']}")

mt5.shutdown()

