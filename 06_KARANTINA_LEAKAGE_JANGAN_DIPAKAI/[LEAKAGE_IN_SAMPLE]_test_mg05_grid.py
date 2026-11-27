# -*- coding: utf-8 -*-
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA\scratch")
from find_higher_pnl_and_exact_counts import sim_engine_high_pnl, p_buy_27, p_sell_27, p_buy_28, p_sell_28

print("=== GRID SENSITIVITAS CUAN & WIN RATE (mg=0.05, gk=0.75, pb_atr=0.35, wait=4) ===")
rows = []
for tp in [8.0, 10.0, 12.0, 14.0, 16.0, 18.0, 20.0]:
    for sl in [8.0, 10.0, 12.0, 14.0, 16.0]:
        r = sim_engine_high_pnl(p_buy_27, p_sell_27, mode="pullback", sl=sl, tp=tp, mg=0.05, gk=0.75, pb_atr=0.35, max_wait=4)
        if r:
            rows.append({
                "SL": f"${int(sl)}", "TP": f"${int(tp)}", "trades": r["trades"],
                "win": r["w"], "loss": r["l"], "ratio": r["ratio"], "wr": r["wr"],
                "pnl": r["pnl"], "pf": r["pf"], "dd": r["dd"]
            })

df = pd.DataFrame(rows)
print(df.sort_values("pnl", ascending=False).to_string(index=False))
