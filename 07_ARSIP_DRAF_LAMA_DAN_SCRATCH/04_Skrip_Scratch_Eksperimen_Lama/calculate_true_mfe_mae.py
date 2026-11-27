import MetaTrader5 as mt5
import pandas as pd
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
            'profit': deal_out['profit'],
            'comment': deal_out['comment']
        })

print("Menghitung ekskursi harga (MFE/MAE) murni berbasis ticks & M1...")
results = []
for pos in closed_positions:
    t_in = pos['t_in']
    t_out = pos['t_out']
    side = pos['type']
    op = pos['open_price']
    cl = pos['close_price']
    
    # Ambil ticks dari t_in sampai t_out
    ticks = mt5.copy_ticks_range(pos['symbol'], t_in, t_out, mt5.COPY_TICKS_ALL)
    if ticks is not None and len(ticks) > 0:
        df_t = pd.DataFrame(ticks)
        if side == 'BUY':
            # Untuk BUY: profit dihitung dari Bid (harga jual kita)
            mfe = df_t['bid'].max() - op
            mae = op - df_t['bid'].min()
        else:
            # Untuk SELL: profit dihitung dari Ask (harga beli balik kita)
            mfe = op - df_t['ask'].min()
            mae = df_t['ask'].max() - op
    else:
        # Fallback M1 candles
        rates = mt5.copy_rates_range(pos['symbol'], mt5.TIMEFRAME_M1, t_in, t_out)
        if rates is not None and len(rates) > 0:
            df_r = pd.DataFrame(rates)
            if side == 'BUY':
                mfe = df_r['high'].max() - op
                mae = op - df_r['low'].min()
            else:
                mfe = op - df_r['low'].min()
                mae = df_r['high'].max() - op
        else:
            mfe = 0.0
            mae = abs(cl - op)

    pos['mfe'] = round(mfe, 2)
    pos['mae'] = round(mae, 2)
    pos['dt_in'] = datetime.fromtimestamp(t_in).strftime('%Y-%m-%d %H:%M:%S')
    pos['dt_out'] = datetime.fromtimestamp(t_out).strftime('%Y-%m-%d %H:%M:%S')
    results.append(pos)

mt5.shutdown()

df_res = pd.DataFrame(results)

print("\n" + "="*85)
print("  AUDIT FORENSIK POSISI RIIL MT5: PRO (MAGIC 155701)")
print("="*85)
df_pro = df_res[df_res['magic'] == 155701].sort_values('t_in')
for i, r in df_pro.iterrows():
    stat = "WIN " if r['profit'] > 0 else "LOSS"
    print(f"Ticket {r['pos_id']} | {r['dt_in']} -> {r['dt_out']} | {r['type']:4s} @ {r['open_price']:.2f} -> {r['close_price']:.2f} | PnL: ${r['profit']:+6.2f} | {stat} | MFE: +${r['mfe']:5.2f} | MAE: -${r['mae']:5.2f}")

print("\n" + "="*85)
print("  AUDIT FORENSIK POSISI RIIL MT5: SKRIPSI (MAGIC 123242)")
print("="*85)
df_sk = df_res[df_res['magic'] == 123242].sort_values('t_in')
for i, r in df_sk.iterrows():
    stat = "WIN " if r['profit'] > 0 else "LOSS"
    print(f"Ticket {r['pos_id']} | {r['dt_in']} -> {r['dt_out']} | {r['type']:4s} @ {r['open_price']:.2f} -> {r['close_price']:.2f} | PnL: ${r['profit']:+6.2f} | {stat} | MFE: +${r['mfe']:5.2f} | MAE: -${r['mae']:5.2f}")
