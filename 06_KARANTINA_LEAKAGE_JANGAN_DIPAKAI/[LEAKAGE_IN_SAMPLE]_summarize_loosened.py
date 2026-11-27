import json

with open('scratch/market_order_loosened_results.json') as f:
    d = json.load(f)

print('=== TOP 5 DYNAMIC SL (ZONE SL) ===')
dyn = sorted(d['dynamic_sl_results'], key=lambda x: x['net_pnl'], reverse=True)
for r in dyn[:5]:
    print(f"Margin: {r['mg']}, GK: {r['gk']} | Trades: {r['trades']} (W:{r['win']} L:{r['loss']}, WR:{r['wr']}%, Ratio:{r['ratio']:.2f}x) | PnL: +${r['net_pnl']:.2f} | PF: {r['pf']} | DD: ${r['dd']:.2f}")

print('\n=== TOP 5 FIXED SL/TP BY PNL ===')
fixed = sorted(d['fixed_sl_results'], key=lambda x: x['net_pnl'], reverse=True)
for r in fixed[:5]:
    print(f"SL: ${r['sl']} / TP: ${r['tp']} | Mg: {r['mg']}, GK: {r['gk']} | Trades: {r['trades']} (W:{r['win']} L:{r['loss']}, WR:{r['wr']}%, Ratio:{r['ratio']:.2f}x) | PnL: +${r['net_pnl']:.2f} | PF: {r['pf']} | DD: ${r['dd']:.2f}")

print('\n=== TOP 5 FIXED SL/TP BY WIN/LOSS RATIO (Min 200 trades) ===')
fixed_high_wr = sorted([r for r in d['fixed_sl_results'] if r['trades'] >= 200], key=lambda x: x['ratio'], reverse=True)
for r in fixed_high_wr[:5]:
    print(f"SL: ${r['sl']} / TP: ${r['tp']} | Mg: {r['mg']}, GK: {r['gk']} | Trades: {r['trades']} (W:{r['win']} L:{r['loss']}, WR:{r['wr']}%, Ratio:{r['ratio']:.2f}x) | PnL: +${r['net_pnl']:.2f} | PF: {r['pf']} | DD: ${r['dd']:.2f}")

print('\n=== FIXED SL/TP WITH SL=16 AND RATIO >= 2.0x ===')
sl16 = [r for r in d['fixed_sl_results'] if r['sl'] == 16.0 and r['ratio'] >= 2.0]
sl16_sorted = sorted(sl16, key=lambda x: x['net_pnl'], reverse=True)
for r in sl16_sorted[:8]:
    print(f"SL: ${r['sl']} / TP: ${r['tp']} | Mg: {r['mg']}, GK: {r['gk']} | Trades: {r['trades']} (W:{r['win']} L:{r['loss']}, WR:{r['wr']}%, Ratio:{r['ratio']:.2f}x) | PnL: +${r['net_pnl']:.2f} | PF: {r['pf']} | DD: ${r['dd']:.2f}")
