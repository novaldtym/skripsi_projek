import MetaTrader5 as mt5
import pandas as pd
from datetime import datetime

assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
from_t = int(datetime(2026, 11, 17, 0, 0).timestamp())
to_t   = int(datetime(2026, 11, 26, 0, 0).timestamp())
deals = mt5.history_deals_get(from_t, to_t)
df = pd.DataFrame(list(deals), columns=deals[0]._asdict().keys()) if deals else pd.DataFrame()
mt5.shutdown()

positions = {}
for _, r in df.iterrows():
    positions.setdefault(r['position_id'], []).append(r)

for magic, name in [(155701, "PRO-V27"), (123242, "SKRIPSI-V27")]:
    rows = []
    for pid, dl in positions.items():
        din = next((d for d in dl if d['entry'] == 0), None)
        dout = next((d for d in dl if d['entry'] == 1), None)
        if din is not None and dout is not None and din['magic'] == magic:
            rows.append({
                'pid': pid,
                'time_in': datetime.fromtimestamp(din['time']).strftime('%m-%d %H:%M'),
                'time_out': datetime.fromtimestamp(dout['time']).strftime('%m-%d %H:%M'),
                'side': 'BUY' if din['type']==0 else 'SELL',
                'op': din['price'],
                'cp': dout['price'],
                'pnl': round(dout['profit'], 2),
                'comment': dout['comment']
            })
    dfr = pd.DataFrame(rows)
    if len(dfr) == 0:
        print(f"=== {name}: 0 trades ===")
        continue
    w = (dfr['pnl'] > 0).sum()
    l = (dfr['pnl'] <= 0).sum()
    print(f"\n=== {name} LIVE MT5 (18 - 25 Nov 2026): {len(dfr)} Trades | {w}W / {l}L (WR {w/len(dfr)*100:.1f}%) | Net PnL ${dfr['pnl'].sum():+.2f} ===")
    print(dfr.tail(15).to_string(index=False))
