import openpyxl
import pandas as pd

wb = openpyxl.load_workbook('Laporan_Forward_Testing_M15_PRO.xlsx', data_only=True)
df = pd.DataFrame(wb.worksheets[0].values)
df.columns = df.iloc[0]
df = df[1:].copy()

# Analyze PRO trades
# Trades that hit TP: 2, 14, 16, 26
# Trades that locked trailing: 4, 6, 11, 18, 20
# Trades that hit BEP (+0.50): 3, 9, 17, 23, 25 (These all reached at least +$3.50 floating because Tier 1 trigger is +$3.50!)
# Trade 8: Close_Master 75M Horizon (+0.91)
# Losing trades: 1, 5, 7, 10, 12, 13, 15, 19, 21, 22, 24, 27, 28

print("=== TOTAL PRO TRADES:", len(df))
actual_pnl = df['Profit ($ USD)'].sum()
print(f"Actual Total PnL (including news trade #28): ${actual_pnl:.2f}")

# Without news trade #28
df_clean = df.iloc[:-1].copy()
actual_clean_pnl = df_clean['Profit ($ USD)'].sum()
print(f"Actual Clean PnL (excluding news trade #28): ${actual_clean_pnl:.2f}")

for target_tp in [2.0, 3.0, 4.0]:
    # Under fixed target_tp:
    # Any trade that reached at least target_tp gets +target_tp
    # Big wins and trailing locks reached target_tp -> capped at target_tp
    # BEP trades reached +3.50, so for target_tp <= 3.50, they hit TP! For 4.0, maybe some hit, some didn't.
    pnl_sim = 0
    wins = 0
    losses = 0
    for idx, row in df_clean.iterrows():
        p = row['Profit ($ USD)']
        res = row['Hasil']
        ket = str(row['Keterangan / Alasan Exit'])
        
        if res == 'WIN':
            # Reached at least 3.49
            pnl_sim += min(p, target_tp) if p < target_tp else target_tp
            wins += 1
        elif res == 'BEP':
            # We know Tier 1 trigger in PRO is +$3.50 floating!
            # So if target_tp <= 3.50, it DEFINITELY hit target_tp before dropping!
            if target_tp <= 3.50:
                pnl_sim += target_tp
                wins += 1
            else:
                # for 4.0, conservative: keep 0.50
                pnl_sim += 0.50
        else: # LOSS
            # SL hit
            pnl_sim += p
            losses += 1
            
    print(f"\nScenario Fixed TP +${target_tp:.2f} (Clean 27 trades):")
    print(f"  Simulated PnL: ${pnl_sim:.2f} | Wins: {wins} | Losses: {losses} | Win Rate: {wins/(wins+losses)*100:.1f}%")

