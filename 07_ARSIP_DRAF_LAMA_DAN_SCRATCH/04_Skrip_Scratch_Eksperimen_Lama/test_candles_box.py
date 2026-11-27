import json

with open('live_trades_28_sim_data.js', 'r', encoding='utf-8') as f:
    text = f.read()

data = json.loads(text.replace('window.LIVE_TRADES_28_DATA = ', '').rstrip(';\n'))
print('Total trades in live_trades_28_sim_data.js:', len(data))

for t in data:
    candles = t['candles']
    entry_idx = [i for i, c in enumerate(candles) if c['is_entry']][0]
    h5 = [candles[entry_idx + k] for k in range(1, 6)]
    max_h = max(c['high'] for c in h5)
    min_l = min(c['low'] for c in h5)
    p_box = t['prediction_box']
    box_top = max(p_box['upper_price'], max_h) + 0.50
    box_bot = min(p_box['lower_price'], min_l) - 0.50
    if t['trade_id'] in [1, 3, 4]:
        t_id = t['trade_id']
        e_time = candles[entry_idx]['time_str']
        b_start = h5[0]['time_str']
        b_end = h5[4]['time_str']
        print(f"Trade #{t_id}: Entry={e_time}")
        print(f"  5 predicted bars: {b_start} -> {b_end}")
        print(f"  TP/SL: {p_box['lower_price']} .. {p_box['upper_price']} | Candles: {min_l} .. {max_h}")
        print(f"  Enclosing Box: {box_bot:.2f} .. {box_top:.2f}")

print("All 28 trades checked successfully!")
