import json

with open("d:/SKRIPSI INFORMATIKA/scratch/production_stability_audit_results.json") as f:
    d = json.load(f)

print("=== 10 SEEDS DUMMY (METODE PRODUKSI CAP $16, RR 1:2.0 / 1:2.2) ===")
total_pnl_skripsi = 0
total_pnl_pro = 0
total_trades_skripsi = 0
total_trades_pro = 0
total_wins_skripsi = 0
total_wins_pro = 0

print(f"{'Seed':<10} | {'Trades Skr':<10} | {'WR Skr':<8} | {'PnL Skr':<12} | {'Trades PRO':<10} | {'WR PRO':<8} | {'PnL PRO':<12}")
print("-" * 80)
for i in range(10):
    sk = d['10_seeds_skripsi'][i]
    pr = d['10_seeds_pro'][i]
    total_pnl_skripsi += sk['pnl']
    total_pnl_pro += pr['pnl']
    total_trades_skripsi += sk['total_trades']
    total_trades_pro += pr['total_trades']
    total_wins_skripsi += sk['wins']
    total_wins_pro += pr['wins']
    print(f"Seed #{101+i:<4} | {sk['total_trades']:<10} | {sk['wr']:<7.1f}% | ${sk['pnl']:<11.2f} | {pr['total_trades']:<10} | {pr['wr']:<7.1f}% | ${pr['pnl']:<11.2f}")

print("-" * 80)
overall_wr_skr = (total_wins_skripsi / total_trades_skripsi) * 100 if total_trades_skripsi else 0
overall_wr_pro = (total_wins_pro / total_trades_pro) * 100 if total_trades_pro else 0
print(f"{'TOTAL':<10} | {total_trades_skripsi:<10} | {overall_wr_skr:<7.1f}% | ${total_pnl_skripsi:<11.2f} | {total_trades_pro:<10} | {overall_wr_pro:<7.1f}% | ${total_pnl_pro:<11.2f}")

print("\n=== 5 SKENARIO STRES EKSTRIM (3500 BAR PER SKENARIO) ===")
print(f"{'Skenario':<32} | {'Trades Skr':<10} | {'WR Skr':<8} | {'PnL Skr':<12} | {'Trades PRO':<10} | {'WR PRO':<8} | {'PnL PRO':<12}")
print("-" * 99)
for i in range(len(d['stress_skripsi'])):
    sk = d['stress_skripsi'][i]
    pr = d['stress_pro'][i]
    sc_name = sk.get('scenario', f'Scenario {i+1}')
    print(f"{sc_name:<32} | {sk['total_trades']:<10} | {sk['wr']:<7.1f}% | ${sk['pnl']:<11.2f} | {pr['total_trades']:<10} | {pr['wr']:<7.1f}% | ${pr['pnl']:<11.2f}")
