import sys, os
sys.path.insert(0, '.')
from scratch.test_smart_exit_on_38_trades import configs, run_simulation

header = f"{'Konfigurasi Exit':<55} | {'W/L':<8} | {'WinRate':<8} | {'Net PnL':<10}"
print(header)
print("="*len(header))
for name, bep_trig, bep_l, trail_trig, trail_buf, tp, sl, max_b in configs:
    w, l, wr, r, pnl = run_simulation(bep_trig, bep_l, trail_trig, trail_buf, tp, sl, max_b)
    wl_str = f"{w}/{l}"
    print(f"{name:<55} | {wl_str:<8} | {wr:>6.1f}%  | ${pnl:>+8.2f}")
