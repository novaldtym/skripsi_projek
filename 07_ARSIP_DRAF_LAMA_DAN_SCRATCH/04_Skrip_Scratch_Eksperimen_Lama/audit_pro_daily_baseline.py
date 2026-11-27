import MetaTrader5 as mt5
import pandas as pd
import numpy as np
from datetime import datetime

assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")

from_time = int(datetime(2026, 11, 17, 0, 0).timestamp())
to_time   = int(datetime(2026, 11, 25, 0, 0).timestamp())

deals = mt5.history_deals_get(from_time, to_time)
df_deals = pd.DataFrame(list(deals), columns=deals[0]._asdict().keys()) if deals else pd.DataFrame()

positions = {}
for _, row in df_deals.iterrows():
    pos_id = row['position_id']
    if pos_id not in positions:
        positions[pos_id] = []
    positions[pos_id].append(row)

closed_positions = []
for pos_id, dlist in positions.items():
    deal_in = next((d for d in dlist if d['entry'] == 0), None)
    deal_out = next((d for d in dlist if d['entry'] == 1), None)
    if deal_in is not None and deal_out is not None:
        closed_positions.append({
            'pos_id': pos_id,
            'magic': deal_in['magic'],
            'symbol': deal_in['symbol'],
            'type': 'BUY' if deal_in['type'] == 0 else 'SELL',
            'open_price': deal_in['price'],
            'close_price': deal_out['price'],
            't_in': deal_in['time'],
            't_out': deal_out['time'],
            'orig_pnl': deal_out['profit'],
            'comment': deal_out['comment']
        })

mt5.shutdown()

df_pro = [p for p in closed_positions if p['magic'] == 155701]
df_pro.sort(key=lambda x: x['t_in'])

for p in df_pro:
    dt = datetime.fromtimestamp(p['t_in'])
    p['date'] = dt.strftime('%Y-%m-%d')
    p['time_str'] = dt.strftime('%H:%M')

df_p = pd.DataFrame(df_pro)

print("=== PERFORMA HARIAN RIIL BASELINE BOT PRO (LIVE MT5 EXNESS) ===")
daily_summary = []
for d, grp in df_p.groupby('date'):
    n = len(grp)
    wins = len(grp[grp['orig_pnl'] > 0])
    losses = len(grp[grp['orig_pnl'] < 0])
    pnl = grp['orig_pnl'].sum()
    wr = wins / n * 100
    daily_summary.append({
        'Tanggal': d,
        'Total Trade': n,
        'Menang (W)': wins,
        'Kalah (L)': losses,
        'Win Rate (%)': round(wr, 1),
        'Net PnL ($ USD)': round(pnl, 2)
    })

df_daily = pd.DataFrame(daily_summary)
print(df_daily.to_string(index=False))

total_w = len(df_p[df_p['orig_pnl'] > 0])
total_l = len(df_p[df_p['orig_pnl'] < 0])
total_pnl = df_p['orig_pnl'].sum()
print("\nTOTAL AKUMULASI PRO (18 - 24 NOV):")
print(f"Total Trade: {len(df_p)} | Win Rate: {total_w/len(df_p)*100:.1f}% ({total_w}W / {total_l}L) | Net PnL: ${total_pnl:+.2f} USD")
