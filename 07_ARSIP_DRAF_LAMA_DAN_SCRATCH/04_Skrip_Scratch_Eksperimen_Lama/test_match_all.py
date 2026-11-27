import json
import pandas as pd

with open('live_trades_28_sim_data.js', 'r', encoding='utf-8') as f:
    content = f.read().split('=', 1)[1].strip().rstrip(';')
raw_28 = json.loads(content)

with open('real_forward_testing_unified.json', 'r', encoding='utf-8') as f:
    d = json.load(f)
candles = {c['time_str']: c for c in d['candles']}

print("=== CHECKING 28 TRADES WITH MT5 ENTRY TIME ===")
matches = 0
for t in raw_28:
    tid = t['trade_id']
    pb = t.get('prediction_box', {})
    mt5_entry = pb.get('entry_time_str')
    ep = t['entry_price']
    c = candles.get(mt5_entry)
    if not c:
        print(f"Trade #{tid:02d}: NO CANDLE for {mt5_entry}")
    else:
        in_candle = (c['low'] - 1.5 <= ep <= c['high'] + 1.5)
        diff = min(abs(c['open'] - ep), abs(c['close'] - ep))
        print(f"Trade #{tid:02d}: MT5={mt5_entry} ep={ep:.2f} Candle=[{c['low']:.2f}, {c['high']:.2f}] match={in_candle or diff < 2.5}")
        matches += 1

print(f"Total matched: {matches} / {len(raw_28)}")
