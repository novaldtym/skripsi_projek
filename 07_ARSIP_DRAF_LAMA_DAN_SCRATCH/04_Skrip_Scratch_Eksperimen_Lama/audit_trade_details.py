import pandas as pd

df_sk = pd.read_excel('Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx')
print('=== SKRIPSI (ALL 22 TRADES) ===')
for _, r in df_sk.iterrows():
    pnl = float(r['Profit ($ USD)'])
    saldo = float(r['Saldo ($ USD)'])
    print(f"#{int(r['Trade Ke-']):02d} | #{int(r['Ticket Posisi'])} | {r['Waktu Open']} -> {r['Waktu Close']} | {r['Tipe']} @ {r['Harga Entry']} -> {r['Harga Exit']} | PnL: {pnl:+6.2f} | Saldo: ${saldo:.2f} | {r['Hasil']}")

df_pro = pd.read_excel('Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx')
print('\n=== PRO (ALL 34 TRADES) ===')
for _, r in df_pro.iterrows():
    pnl = float(r['Profit ($ USD)'])
    saldo = float(r['Saldo ($ USD)'])
    print(f"#{int(r['Trade Ke-']):02d} | #{int(r['Ticket Posisi'])} | {r['Waktu Open']} -> {r['Waktu Close']} | {r['Tipe']} @ {r['Harga Entry']} -> {r['Harga Exit']} | PnL: {pnl:+6.2f} | Saldo: ${saldo:.2f} | {r['Hasil']}")

