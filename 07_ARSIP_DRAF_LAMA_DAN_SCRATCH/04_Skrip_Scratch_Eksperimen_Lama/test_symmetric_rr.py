# -*- coding: utf-8 -*-
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA\scratch")
from run_comprehensive_grid_and_deep_dive import run_sim

print("=== SIMULASI SEKUENSIAL DENGAN RASIO SEIMBANG (TP == SL ATAU TP > SL) ===")
tests = [
    ("Market SL $8  / TP $8  (RR 1:1.0)", "market", 8.0, 8.0),
    ("Market SL $10 / TP $10 (RR 1:1.0)", "market", 10.0, 10.0),
    ("Market SL $12 / TP $12 (RR 1:1.0)", "market", 12.0, 12.0),
    ("Market SL $14 / TP $14 (RR 1:1.0)", "market", 14.0, 14.0),
    ("Market SL $16 / TP $16 (RR 1:1.0)", "market", 16.0, 16.0),
    ("Limit  SL $8  / TP $8  (RR 1:1.0)", "pullback", 8.0, 8.0),
    ("Limit  SL $10 / TP $10 (RR 1:1.0)", "pullback", 10.0, 10.0),
    ("Limit  SL $12 / TP $12 (RR 1:1.0)", "pullback", 12.0, 12.0),
    ("Limit  SL $14 / TP $14 (RR 1:1.0)", "pullback", 14.0, 14.0),
    ("Limit  SL $16 / TP $16 (RR 1:1.0)", "pullback", 16.0, 16.0),
    ("Limit  SL $10 / TP $12 (RR 1:1.2)", "pullback", 10.0, 12.0),
    ("Limit  SL $12 / TP $14 (RR 1:1.17)", "pullback", 12.0, 14.0),
    ("Limit  SL $12 / TP $16 (RR 1:1.33)", "pullback", 12.0, 16.0),
    ("Limit  SL $14 / TP $16 (RR 1:1.14)", "pullback", 14.0, 16.0),
    ("Limit  SL $14 / TP $18 (RR 1:1.29)", "pullback", 14.0, 18.0),
]

for name, m, sl, tp in tests:
    r = run_sim(mode=m, sl=sl, tp=tp, mg=0.08, gk=0.85, pb_atr=0.35, max_wait=3)
    if r:
        print(f"{name:35s} | Tr: {r['trades']:3d} | {r['w']:3d}W / {r['l']:2d}L (Ratio: {r['ratio']:4.2f}x) | WR: {r['wr']:4.1f}% | PnL: ${r['pnl']:+7.2f} | PF: {r['pf']:4.2f} | DD: ${r['dd']:6.2f}")
