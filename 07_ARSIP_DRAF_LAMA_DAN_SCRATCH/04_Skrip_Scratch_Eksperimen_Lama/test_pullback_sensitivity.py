# -*- coding: utf-8 -*-
import os, sys, numpy as np, pandas as pd
from run_comprehensive_grid_and_deep_dive import run_sim

print("="*95)
print("UJI SENSITIVITAS DISKON LIMIT ORDER (PULLBACK ATR) & EXPIRATION CANDLE (SL $16, TP $10)")
print("="*95)

results = []
for pb in [0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.50]:
    for wait in [1, 2, 3, 4, 6]:
        r = run_sim(mode="pullback", sl=16.0, tp=10.0, mg=0.08, gk=0.85, pb_atr=pb, max_wait=wait)
        if r:
            results.append({
                "pb": pb, "wait": wait, "trades": r["trades"], "w": r["w"], "l": r["l"],
                "ratio": r["ratio"], "wr": r["wr"], "pnl": r["pnl"], "pf": r["pf"], "dd": r["dd"]
            })

df = pd.DataFrame(results)
print(df.sort_values("pnl", ascending=False).head(15).to_string(index=False))

print("\n" + "="*95)
print("UJI SENSITIVITAS DISKON LIMIT ORDER (SL $16, TP $12)")
print("="*95)
results_tp12 = []
for pb in [0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.50]:
    for wait in [1, 2, 3, 4, 6]:
        r = run_sim(mode="pullback", sl=16.0, tp=12.0, mg=0.08, gk=0.85, pb_atr=pb, max_wait=wait)
        if r:
            results_tp12.append({
                "pb": pb, "wait": wait, "trades": r["trades"], "w": r["w"], "l": r["l"],
                "ratio": r["ratio"], "wr": r["wr"], "pnl": r["pnl"], "pf": r["pf"], "dd": r["dd"]
            })

df_tp12 = pd.DataFrame(results_tp12)
print(df_tp12.sort_values("pnl", ascending=False).head(15).to_string(index=False))
