import sys, os, time
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import pandas as pd
import numpy as np

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"

# Muat data hasil intrabar floating dari scratch/analyze_trade_floating_and_realistic_tp.py
from analyze_trade_floating_and_realistic_tp import trade_analysis

df = pd.DataFrame(trade_analysis)
print(f"Total trade arsip yang dianalisis: {len(df)}")

# Bandingkan performa:
# 1. Status Quo Asli (TP $8.50 / SL $6.50 dengan aturan lama)
# 2. Skenario TP $2.00 (Fixed Scalp)
# 3. Skenario TP $3.50 (Realistic Optimal A)
# 4. Skenario TP $4.00 (Realistic Optimal B)
# 5. Skenario TP $4.50 (Realistic Balanced)

scenarios = [
    ("1. Status Quo Riil (Hasil Asli)", None, None),
    ("2. Target Realistis $2.00 (+20 pip)", 2.00, 3.50),
    ("3. Target Realistis $3.00 (+30 pip)", 3.00, 4.50),
    ("4. Target Realistis $3.50 (+35 pip)", 3.50, 5.00),
    ("5. Target Realistis $4.00 (+40 pip)", 4.00, 5.50),
    ("6. Target Realistis $4.50 (+45 pip)", 4.50, 6.00),
]

print("\n" + "="*95)
print("🏆 SIMULASI PERBANDINGAN PERFORMA DENGAN TARGET PROFIT REALISTIS PADA RIWAYAT 66 TRADE RIIL")
print("="*95)
print(f"{'Skenario':<35} | {'Win':<5} | {'Loss':<5} | {'BEP':<5} | {'Win Rate':<10} | {'Total PnL ($)':<14} | {'PF':<8}")
print("-" * 95)

# 1. Status Quo
win_sq = len(df[df['actual_pnl'] > 0.5])
bep_sq = len(df[(df['actual_pnl'] >= 0.0) & (df['actual_pnl'] <= 0.5)])
loss_sq = len(df[df['actual_pnl'] < 0])
pnl_sq = df['actual_pnl'].sum()
gross_win_sq = df[df['actual_pnl'] > 0]['actual_pnl'].sum()
gross_loss_sq = abs(df[df['actual_pnl'] < 0]['actual_pnl'].sum())
pf_sq = gross_win_sq / gross_loss_sq if gross_loss_sq > 0 else 0
wr_sq = (win_sq / len(df)) * 100

print(f"{'1. Status Quo Riil (Hasil Asli)':<35} | {win_sq:<5} | {loss_sq:<5} | {bep_sq:<5} | {wr_sq:<9.1f}% | ${pnl_sq:<13.2f} | {pf_sq:<7.2f}")

for name, tp, sl in scenarios[1:]:
    wins = 0
    losses = 0
    beps = 0
    total_pnl = 0.0
    gross_w = 0.0
    gross_l = 0.0
    
    for idx, r in df.iterrows():
        mfe = r['max_floating_profit']
        mae = r['max_drawdown']
        
        # Logika eksekusi:
        # Jika mfe >= tp -> WIN (profit = tp)
        # Jika mae >= sl -> LOSS (loss = -sl)
        # Jika mfe >= 2.50 tapi < tp dan mae >= sl -> Terkena BEP Lock (+0.50)
        if mfe >= tp:
            wins += 1
            p = tp
            total_pnl += p
            gross_w += p
        elif mfe >= 2.50:
            # Selamat via BEP lock
            beps += 1
            p = 0.50
            total_pnl += p
            gross_w += p
        elif mae >= sl:
            losses += 1
            p = -sl
            total_pnl += p
            gross_l += abs(p)
        else:
            # Trade ditutup pada close/actual
            p = r['actual_pnl']
            total_pnl += p
            if p > 0: gross_w += p; wins += 1
            else: gross_l += abs(p); losses += 1
            
    tot = wins + losses + beps
    wr = (wins / tot) * 100 if tot > 0 else 0
    pf = (gross_w / gross_l) if gross_l > 0 else 0
    print(f"{name:<35} | {wins:<5} | {losses:<5} | {beps:<5} | {wr:<9.1f}% | +${total_pnl:<12.2f} | {pf:<7.2f}")

