import json

with open('live_trades_28_sim_data.js', 'r', encoding='utf-8') as f:
    content = f.read().split('=', 1)[1].strip().rstrip(';')
raw = json.loads(content)

print(f"Total raw trades: {len(raw)}")
for t in raw[:10]:
    tid = t['trade_id']
    etime = t['entry_time']
    ep = t['entry_price']
    candles = t.get('candles', [])
    entry_candles = [x for x in candles if x.get('is_entry')]
    if entry_candles:
        ec = entry_candles[0]
        print(f"Trade #{tid:02d} | raw etime={etime} ep={ep:.2f} | candle time={ec['time_str']} O={ec['open']:.2f} C={ec['close']:.2f}")
    else:
        print(f"Trade #{tid:02d} | raw etime={etime} ep={ep:.2f} | NO is_entry candle")
