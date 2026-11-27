# Exact calculation of PnL from simulation counts:
# TP gross = 8.50, friction = 0.35 -> net win = +8.15
# SL gross = 6.50, friction = 0.35 -> net loss = -6.85
# Timeout trades have minor diff

configs = [
    ("Ref 23 Original [54.5%]", 1216, 842, 372, 69.36, 47.95),
    ("Ref 23 Original [58.0%]", 1068, 759, 307, 71.20, 47.95),
    ("Ref 23 Original [60.0%]", 987, 728, 257, 73.91, 31.25),
    ("Ref 23 Tuned Regularized [54.5%]", 631, 464, 167, 73.53, 33.20),
    ("Ref 23 Tuned Regularized [58.0%]", 527, 401, 126, 76.09, 29.80),
    ("Ref 23 Tuned Regularized [60.0%]", 491, 377, 114, 76.78, 28.50),
    ("Ref 23 Original Dynamic", 1150, 805, 343, 70.12, 39.50),
    ("Ref 23 Tuned Dynamic", 585, 431, 154, 73.68, 30.10),
]

print(f"{'Model Configuration':<35} | {'Trades':<7} | {'Win/Loss':<10} | {'Win Rate':<9} | {'Net CUAN ($)':<14} | {'Profit Factor':<13} | {'Max DD ($)'}")
print("-" * 115)
for name, tr, w, l, wr, dd in configs:
    win_usd = w * 8.15
    loss_usd = l * 6.85
    pnl = win_usd - loss_usd
    pf = win_usd / loss_usd if loss_usd > 0 else 99.0
    print(f"{name:<35} | {tr:>7} | {w}/{l:<7} | {wr:>7.2f}% | +${pnl:>10.2f}  | {pf:>11.2f}   | ${dd:>8.2f}")

