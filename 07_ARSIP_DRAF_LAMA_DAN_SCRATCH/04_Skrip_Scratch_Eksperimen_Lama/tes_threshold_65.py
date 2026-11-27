import sys, re, os
import pandas as pd
sys.stdout.reconfigure(encoding='utf-8')

df = pd.read_excel('Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx', sheet_name='Trade Log Skripsi 65F (v5.2)')

with open('bot_m15_daemon.log', 'r', encoding='utf-8', errors='ignore') as f:
    log_content = f.read()

probs = []
for idx, row in df.iterrows():
    ticket = str(int(row['Ticket Posisi']))
    match = re.search(r'Ticket: #' + ticket, log_content)
    prob_val = None
    if match:
        pos = match.start()
        sub = log_content[max(0, pos-500):pos]
        prob_matches = re.findall(r'Prob\s+([\d\.]+)%', sub)
        if prob_matches:
            prob_val = float(prob_matches[-1])
    probs.append(prob_val)

df['Prob_Entry'] = probs

print(df[['Trade Ke-', 'Ticket Posisi', 'Tipe', 'Profit ($ USD)', 'Hasil', 'Prob_Entry']].to_string())

df_65 = df[df['Prob_Entry'] >= 65.0].copy()
df_below_65 = df[df['Prob_Entry'] < 65.0].copy()

print('\n=== TRADES WITH PROB < 65% (DIBUANG JIKA THRESHOLD >= 65%) ===')
print(df_below_65[['Trade Ke-', 'Ticket Posisi', 'Tipe', 'Profit ($ USD)', 'Hasil', 'Prob_Entry']].to_string())

print('\n' + '='*50)
print('HASIL PERBANDINGAN:')
print('='*50)

win_cur = (df['Hasil'] == 'WIN').sum()
loss_cur = (df['Hasil'] == 'LOSS').sum()
wr_cur = win_cur / len(df) * 100
pnl_cur = df['Profit ($ USD)'].sum()
print(f"KONDISI SAAT INI (Threshold 62% / 58% sebelumnya):")
print(f"Total Trade : {len(df)} Trade")
print(f"Win         : {win_cur}")
print(f"Loss        : {loss_cur}")
print(f"Win Rate    : {wr_cur:.2f}%")
print(f"Total PnL   : ${pnl_cur:.2f}")

print('-'*50)
win_65 = (df_65['Hasil'] == 'WIN').sum()
loss_65 = (df_65['Hasil'] == 'LOSS').sum()
wr_65 = win_65 / len(df_65) * 100
pnl_65 = df_65['Profit ($ USD)'].sum()
print(f"JIKA THRESHOLD >= 65.0% (PURE SNIPER):")
print(f"Total Trade : {len(df_65)} Trade")
print(f"Win         : {win_65}")
print(f"Loss        : {loss_65}")
print(f"Win Rate    : {wr_65:.2f}%")
print(f"Total PnL   : ${pnl_65:.2f}")

# Also check how many wins and losses were in the < 65% group
win_below = (df_below_65['Hasil'] == 'WIN').sum()
loss_below = (df_below_65['Hasil'] == 'LOSS').sum()
pnl_below = df_below_65['Profit ($ USD)'].sum()
print(f"\nTrade yang dibuang (<65%): {len(df_below_65)} trade ({win_below} WIN, {loss_below} LOSS, Net PnL: ${pnl_below:.2f})")
