import MetaTrader5 as mt5
import pandas as pd
import datetime

if not mt5.initialize():
    print("MT5 init failed")
    exit()

now = datetime.datetime.now()
from_date = now - datetime.timedelta(days=7)
deals = mt5.history_deals_get(from_date, now)
mt5.shutdown()

df = pd.DataFrame(list(deals), columns=deals[0]._asdict().keys())
df['time'] = pd.to_datetime(df['time'], unit='s')

# Filter deals that have non-zero profit (closing deals)
closed_deals = df[df['profit'] != 0].copy()
closed_deals = closed_deals[closed_deals['magic'].isin([123242, 155701])]

print(f"Total Closing Trades in last 7 days: {len(closed_deals)}")
wins = closed_deals[closed_deals['profit'] > 0]
losses = closed_deals[closed_deals['profit'] < 0]

print(f"Wins: {len(wins)} | Losses: {len(losses)} | Win Rate: {len(wins)/len(closed_deals)*100:.1f}%")
print(f"Total Profit: ${closed_deals['profit'].sum():.2f} USD")
print("\nDetail Deals Terakhir:")
for i, r in closed_deals.tail(15).iterrows():
    print(f"Time {r['time']} | Magic: {r['magic']} | Profit: ${r['profit']:+.2f} | Comment: {r['comment']}")
