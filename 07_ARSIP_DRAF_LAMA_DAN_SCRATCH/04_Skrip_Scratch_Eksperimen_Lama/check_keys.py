import json
with open('d:/SKRIPSI INFORMATIKA/scratch_live_replay_comparison.json', 'r') as f:
    d = json.load(f)

for k in ['skripsi', 'pro']:
    details = d[k]['details']
    sells = [t for t in details if t['dir'] == 'SELL']
    buys = [t for t in details if t['dir'] == 'BUY']
    sell_wins = [t for t in sells if t['pnl'] > 0]
    buy_wins = [t for t in buys if t['pnl'] > 0]
    print(f"\n=== {k.upper()} REPLAY DETAILS ===")
    print(f"Total: {len(details)} trades | PnL: +${d[k]['pnl']:.2f} USD")
    print(f"SELL: {len(sells)} trades -> {len(sell_wins)} Win / {len(sells)-len(sell_wins)} Loss | Win Rate: {len(sell_wins)/len(sells)*100:.1f}%")
    print(f"BUY : {len(buys)} trades -> {len(buy_wins)} Win / {len(buys)-len(buy_wins)} Loss | Win Rate: {len(buy_wins)/len(buys)*100 if buys else 0:.1f}%")
    for b in buys:
        print(f"   BUY @ {b.get('time')} | Entry: {b.get('entry')} | Exit: {b.get('exit')} | PnL: ${b.get('pnl'):.2f}")
