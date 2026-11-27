import MetaTrader5 as mt5
import pandas as pd
from datetime import datetime

mt5.initialize()

tickets = [
    (2807896025, '2026-11-06 01:30:03', 'SELL', 4102.323),
    (2808253682, '2026-11-06 03:15:01', 'SELL', 4107.279),
    (2810952223, '2026-11-06 13:00:07', 'BUY', 4043.448),
]

for t, t_str, t_type, open_p in tickets:
    deals = mt5.history_deals_get(position=t)
    open_ts = None
    if deals and len(deals) > 0:
        open_ts = deals[0].time

    if open_ts:
        dt_deal = datetime.fromtimestamp(open_ts)
        rates = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_M15, 0, 500)
        df_r = pd.DataFrame(rates)
        entry_bars = df_r[df_r['time'] <= open_ts]
        if len(entry_bars) > 0:
            entry_idx = entry_bars.index[-1]
            bar_5_idx = entry_idx + 5
            if bar_5_idx < len(df_r):
                bar_5 = df_r.iloc[bar_5_idx]
                c_75 = round(float(bar_5['close']), 2)
                pips = round((c_75 - open_p) * 10, 1) if t_type == 'BUY' else round((open_p - c_75) * 10, 1)
                is_selaras = (c_75 > open_p) if t_type == 'BUY' else (c_75 < open_p)
                status = 'BERHASIL (SELARAS)' if is_selaras else 'GAGAL (TIDAK SELARAS)'
                entry_time = datetime.fromtimestamp(df_r.iloc[entry_idx]['time'])
                bar5_time = datetime.fromtimestamp(bar_5['time'])
                print(f"Ticket {t} ({t_type}): Entry={entry_time}, Bar+5={bar5_time}, Close 75M={c_75}, Deviasi={pips} pips, Status={status}")
            else:
                print(f"Ticket {t}: Bar 5 not formed yet")

mt5.shutdown()
