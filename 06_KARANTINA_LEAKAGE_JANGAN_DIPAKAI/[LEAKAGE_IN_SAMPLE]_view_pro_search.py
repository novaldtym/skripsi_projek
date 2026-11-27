import os, json

if os.path.exists('scratch/pro_search_results_ref27.json'):
    with open('scratch/pro_search_results_ref27.json') as f:
        res = json.load(f)
    print(f"Total results: {len(res)}")
    top_pnl = sorted(res, key=lambda x: x['net_pnl'], reverse=True)[:10]
    print("=== TOP 10 BY NET PNL ===")
    for r in top_pnl:
        print(f"{r['mode']} | Mg:{r['mg']} GK:{r['gk']} | SL:{r['sl']} TP:{r['tp']} (MinPB:{r.get('min_pb')}) | Trades:{r['trades']} (W:{r['win']} L:{r['loss']} WR:{r['wr']}% Ratio:{r['ratio']:.2f}x) | PnL:+{r['net_pnl']} USD | PF:{r['pf']} | DD:{r['dd']}")

    top_ratio = sorted([r for r in res if r['trades'] >= 200 and r['net_pnl'] > 2000], key=lambda x: x['ratio'], reverse=True)[:10]
    print("\n=== TOP 10 BALANCED (PnL > 2000 & Ratio Tertinggi) ===")
    for r in top_ratio:
        print(f"{r['mode']} | Mg:{r['mg']} GK:{r['gk']} | SL:{r['sl']} TP:{r['tp']} (MinPB:{r.get('min_pb')}) | Trades:{r['trades']} (W:{r['win']} L:{r['loss']} WR:{r['wr']}% Ratio:{r['ratio']:.2f}x) | PnL:+{r['net_pnl']} USD | PF:{r['pf']} | DD:{r['dd']}")
else:
    print("File not ready yet")
