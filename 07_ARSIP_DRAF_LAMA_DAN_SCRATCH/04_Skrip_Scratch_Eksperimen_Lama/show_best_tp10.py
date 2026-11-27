import json

d = json.load(open(r"d:\SKRIPSI INFORMATIKA\scratch\top_high_winrate_candidates.json"))
print("=== KONFIGURASI DENGAN TP >= $10 & WR >= 60% ===")
matching = [x for x in d if x["tp"] >= 10]
for x in matching[:20]:
    print(f"WR: {x['wr']:5.2f}% ({x['win']:2d}W/{x['loss']:2d}L, Ratio: {x['ratio']:4.2f}x) | PnL: ${x['pnl']:+7.2f} | PF: {x['pf']:4.2f} | DD: ${x['dd']:5.2f} | SL: ${x['sl']:2.0f} / TP: ${x['tp']:2.0f} | Mg: {x['margin']} | {x['session']} | {x['htf']}")
