import MetaTrader5 as mt5
from datetime import datetime, timedelta

if mt5.initialize():
    from_date = datetime.now() - timedelta(hours=12)
    to_date = datetime.now() + timedelta(hours=1)
    deals = mt5.history_deals_get(from_date, to_date)
    print(f"Total deals in last 12 hours: {len(deals) if deals else 0}")
    if deals:
        for d in deals[-6:]:
            print(f"Deal: {d.ticket} | Order: {d.order} | Pos: {d.position_id} | Magic: {d.magic} | Type: {'BUY' if d.type==0 else 'SELL'} | Entry: {d.entry} (0=In, 1=Out) | Price: {d.price} | Profit: ${d.profit:.2f} | Time: {datetime.fromtimestamp(d.time).strftime('%Y-%m-%d %H:%M:%S')} | Comment: {d.comment}")
    mt5.shutdown()
