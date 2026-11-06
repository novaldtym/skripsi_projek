import sys
sys.path.append(r'd:\SKRIPSI INFORMATIKA')
from scratch.investigasi_realistis_pnl_dan_lot import simulate_engine, test_89, p_pro, test_65, p_sk

print('=== PRO 89F REALISTIC TP ===')
for tp in [3.0, 3.5, 4.0, 4.5, 5.0]:
    res = simulate_engine(test_89, p_pro, mode='trailing', tp_val=tp, sl_val=6.5, max_bars=10, lot=0.01)
    print(f'PRO Trailing TP ${tp}: Trades={res["trades"]} WR={res["wr"]:.1f}% PnL=${res["tot_pnl"]:.2f} Pips=+{res["net_pips"]:.1f} PF={res["pf"]:.2f}')

print('\n=== SKRIPSI 65F WITH DIFFERENT MAX BARS ===')
for mb in [3, 5, 8, 10]:
    res = simulate_engine(test_65, p_sk, mode='5bar', tp_val=4.5, sl_val=6.5, max_bars=mb, lot=0.01)
    print(f'Skripsi mb={mb}: Trades={res["trades"]} WR={res["wr"]:.1f}% PnL=${res["tot_pnl"]:.2f} Pips=+{res["net_pips"]:.1f} PF={res["pf"]:.2f}')
