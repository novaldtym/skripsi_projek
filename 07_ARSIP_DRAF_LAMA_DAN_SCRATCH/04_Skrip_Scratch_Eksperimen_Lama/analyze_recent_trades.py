import MetaTrader5 as mt5
from datetime import datetime, timedelta
import pandas as pd

if not mt5.initialize():
    print("MT5 init failed")
    exit()

from_date = datetime(2026, 11, 16)
to_date = datetime.now() + timedelta(days=1)
deals = mt5.history_deals_get(from_date, to_date)
print(f"Total deals: {len(deals)}")

data = []
for d in deals:
    data.append({
        'ticket': d.ticket,
        'order': d.order,
        'time': datetime.fromtimestamp(d.time),
        'type': 'BUY' if d.type == 0 else ('SELL' if d.type == 1 else str(d.type)),
        'entry': 'IN' if d.entry == 0 else ('OUT' if d.entry == 1 else str(d.entry)),
        'vol': d.volume,
        'price': d.price,
        'profit': d.profit,
        'magic': d.magic,
        'comment': d.comment
    })

df = pd.DataFrame(data)

def analyze_magic(magic_id, label):
    sub = df[df['magic'] == magic_id]
    print(f"\n==================== {label} (Magic {magic_id}) ====================")
    ins = sub[sub['entry'] == 'IN'].sort_values('time')
    outs = sub[sub['entry'] == 'OUT'].sort_values('time')
    print(f"Total IN: {len(ins)}, Total OUT: {len(outs)}")
    
    # Match trades by order/position
    trades = []
    for _, out_row in outs.iterrows():
        # find matching in_row
        in_row = ins[ins['order'] == out_row['order']]
        if len(in_row) == 0:
            # try finding preceding IN
            prev_ins = ins[ins['time'] <= out_row['time']]
            if len(prev_ins) > 0:
                in_row = prev_ins.iloc[[-1]]
        
        in_time = in_row.iloc[0]['time'] if len(in_row) > 0 else "UNKNOWN"
        in_type = in_row.iloc[0]['type'] if len(in_row) > 0 else "UNKNOWN"
        in_price = in_row.iloc[0]['price'] if len(in_row) > 0 else 0.0
        
        trades.append({
            'in_time': in_time,
            'out_time': out_row['time'],
            'action': in_type,
            'entry_price': in_price,
            'exit_price': out_row['price'],
            'profit': out_row['profit'],
            'comment': out_row['comment']
        })
    
    tdf = pd.DataFrame(trades)
    if len(tdf) > 0:
        tdf['win'] = tdf['profit'] > 0
        total_pnl = tdf['profit'].sum()
        wins = tdf['win'].sum()
        losses = len(tdf) - wins
        wr = (wins / len(tdf)) * 100
        print(f"Completed Trades: {len(tdf)} | Wins: {wins} | Losses: {losses} | Win Rate: {wr:.1f}% | Total PnL: ${total_pnl:.2f}")
        for i, r in tdf.iterrows():
            w_str = "WIN " if r['profit'] > 0 else "LOSS"
            print(f"[{w_str}] {r['in_time']} -> {r['out_time']} | {r['action']} @ {r['entry_price']:.2f} -> {r['exit_price']:.2f} | PnL: ${r['profit']:+.2f} | {r['comment']}")
    else:
        print("No completed trades.")

analyze_magic(123242, "MODEL SKRIPSI V27")
analyze_magic(155701, "MODEL PRO V27 / V28")

print("\n--- OPEN POSITIONS ---")
pos = mt5.positions_get()
for p in pos:
    m_label = "SKRIPSI" if p.magic == 123242 else ("PRO" if p.magic == 155701 else str(p.magic))
    print(f"[{m_label}] {p.ticket} | Time: {datetime.fromtimestamp(p.time)} | {'BUY' if p.type==0 else 'SELL'} @ {p.price_open} | SL: {p.sl} | TP: {p.tp} | Current: {p.price_current} | Floating PnL: ${p.profit:+.2f}")

mt5.shutdown()
