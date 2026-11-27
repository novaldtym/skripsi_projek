import json, pandas as pd

with open("scratch/exact_counts_and_super_results.json") as f:
    d = json.load(f)

df = pd.DataFrame(d["super_candidates"])
print("TOP 20 KONFIGURASI PROFIT TERTINGGI PADA 0.01 LOT (PnL > $2000):")
print(df.sort_values("pnl", ascending=False).head(20)[["model", "sl", "tp", "mg", "gk", "trades", "w", "l", "ratio", "wr", "pnl", "pf", "dd"]].to_string(index=False))

print("\nTOP KONFIGURASI DENGAN WIN RATE TERTINGGI (WR >= 75%):")
print(df[df["wr"] >= 75.0].sort_values("pnl", ascending=False).head(10)[["model", "sl", "tp", "mg", "gk", "trades", "w", "l", "ratio", "wr", "pnl", "pf", "dd"]].to_string(index=False))
