import json

with open('scratch/pro_search_results_ref27.json') as f:
    res = json.load(f)

limit_res = [r for r in res if r['mode'] == 'LIMIT']
print(f"Total Limit configs: {len(limit_res)}")
top_limit = sorted(limit_res, key=lambda x: x['net_pnl'], reverse=True)[:10]
print("\n=== TOP 10 LIMIT CONFIGS BY PNL ===")
for r in top_limit:
    print(f"Mg:{r['mg']} GK:{r['gk']} | SL:{r['sl']} TP:{r['tp']} (MinPB:{r['min_pb']}) | Trades:{r['trades']} (W:{r['win']} L:{r['loss']} WR:{r['wr']}% Ratio:{r['ratio']:.2f}x) | PnL:+{r['net_pnl']} USD | PF:{r['pf']} | DD:{r['dd']}")

top_limit_wr = sorted([r for r in limit_res if r['trades'] >= 180], key=lambda x: x['ratio'], reverse=True)[:10]
print("\n=== TOP 10 LIMIT CONFIGS BY RATIO (Trades >= 180) ===")
for r in top_limit_wr:
    print(f"Mg:{r['mg']} GK:{r['gk']} | SL:{r['sl']} TP:{r['tp']} (MinPB:{r['min_pb']}) | Trades:{r['trades']} (W:{r['win']} L:{r['loss']} WR:{r['wr']}% Ratio:{r['ratio']:.2f}x) | PnL:+{r['net_pnl']} USD | PF:{r['pf']} | DD:{r['dd']}")
