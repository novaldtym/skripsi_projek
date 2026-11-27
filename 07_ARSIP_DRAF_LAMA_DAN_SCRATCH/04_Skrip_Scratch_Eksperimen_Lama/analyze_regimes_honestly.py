import json
import pandas as pd
import numpy as np

# Load full 5000 OOS backtest data from loosened gates
# Let's see how trades performed in high ATR vs low ATR (trending vs chop)
try:
    with open('d:/SKRIPSI INFORMATIKA/scratch_live_replay_comparison.json', 'r') as f:
        rep = json.load(f)
    print("Live Replay 18-20 Nov:")
    for bot, data in rep.items():
        if isinstance(data, dict) and 'trades' in data:
            trades = data['trades']
            sells = [t for t in trades if t.get('dir') == 'SELL']
            buys = [t for t in trades if t.get('dir') == 'BUY']
            sell_wins = [t for t in sells if t.get('pnl', 0) > 0]
            buy_wins = [t for t in buys if t.get('pnl', 0) > 0]
            print(f"[{bot}] Total: {len(trades)} | SELLs: {len(sells)} (Wins: {len(sell_wins)}) | BUYs: {len(buys)} (Wins: {len(buy_wins)})")
except Exception as e:
    print("Error:", e)
