import MetaTrader5 as mt5
import pandas as pd
from datetime import datetime

assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")

# Ambil history deals dari tanggal 18 Nov 2026
from_time = int(datetime(2026, 11, 17, 0, 0).timestamp())
to_time   = int(datetime(2026, 11, 25, 0, 0).timestamp())

deals = mt5.history_deals_get(from_time, to_time)
mt5.shutdown()

df_deals = pd.DataFrame(list(deals), columns=deals[0]._asdict().keys()) if deals else pd.DataFrame()
print(f"Total deals ditemukan: {len(df_deals)}")

# Kelompokkan berdasarkan position_id
positions = {}
for _, row in df_deals.iterrows():
    pos_id = row['position_id']
    if pos_id not in positions:
        positions[pos_id] = []
    positions[pos_id].append(row)

# Filter yang sudah ditutup (ada entry=0/IN dan entry=1/OUT)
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
            'time_in': deal_in['time'],
            'time_out': deal_out['time'],
            'profit': deal_out['profit'],
            'comment': deal_out['comment']
        })

print(f"Total closed positions: {len(closed_positions)}")
df_pos = pd.DataFrame(closed_positions)
print(df_pos.groupby('magic').size())
