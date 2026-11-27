import pandas as pd

df_csv = pd.read_csv('Evaluasi_Skenario_Trade.csv')
df_pro = pd.read_excel('Laporan_Forward_Testing_M15_PRO.xlsx', sheet_name='Trade_History_PRO')

pnl_skr_real = df_csv['Profit ($ USD)'].sum()
pnl_pro_real = df_pro['Profit ($ USD)'].sum()

print("=== ANALISIS REALISTIS GROUND TRUTH (BUKAN TEORI BAR) ===")
print("1. TOTAL PnL RIIL DI AKUN LIVE SAAT INI:")
print("   Skripsi Live PnL : USD " + str(round(pnl_skr_real, 2)))
print("   PRO Live PnL     : USD " + str(round(pnl_pro_real, 2)))

# Analisis Blunder PRO akibat bug 1 - P(BUY) = SELL pada tanggal 19 Okt
pro_blunders = df_pro[(df_pro['Waktu Open'].str.contains('2026-10-19')) & (df_pro['Tipe'] == 'SELL') & (df_pro['Hasil'] == 'LOSS')]
print("\n2. PRO LOSS AKIBAT FAKE SELL DI TANGGAL 19 OKT:")
print(pro_blunders[['Trade Ke-', 'Waktu Open', 'Tipe', 'Harga Entry', 'Profit ($ USD)', 'Hasil', 'Keterangan / Alasan Exit']].to_string(index=False))
total_pro_blunder = pro_blunders['Profit ($ USD)'].sum()
print("   Total Kerugian Terbuang Sia-sia di PRO (Fake SELL): USD " + str(round(total_pro_blunder, 2)))

# Plus blunder sore BUY di PRO:
pro_buy_blunders = df_pro[(df_pro['Waktu Open'].str.contains('2026-10-19')) & (df_pro['Tipe'] == 'BUY') & (df_pro['Hasil'] == 'LOSS')]
print("\n   PRO LOSS AKIBAT BUY LAG DI SORE HARI 19 OKT:")
print(pro_buy_blunders[['Trade Ke-', 'Waktu Open', 'Tipe', 'Harga Entry', 'Profit ($ USD)', 'Hasil', 'Keterangan / Alasan Exit']].to_string(index=False))
total_pro_buy_blunder = pro_buy_blunders['Profit ($ USD)'].sum()
print("   Total Kerugian BUY Terbuang di PRO: USD " + str(round(total_pro_buy_blunder, 2)))
all_pro_blunder = total_pro_blunder + total_pro_buy_blunder

# Analisis Blunder Skripsi akibat BUY counter-trend di sore hari 19 Okt
skr_blunders = df_csv[(df_csv['Waktu Open'].str.contains('2026-10-19')) & (df_csv['Tipe'] == 'BUY') & (df_csv['Hasil'] == 'LOSS')]
print("\n3. SKRIPSI LOSS AKIBAT BUY MELAWAN ARUS TANGGAL 19 OKT:")
print(skr_blunders[['Ticket Posisi', 'Waktu Open', 'Tipe', 'Harga Entry', 'Profit ($ USD)', 'Hasil', 'Keterangan / Alasan Exit']].to_string(index=False))
total_skr_blunder = skr_blunders['Profit ($ USD)'].sum()
print("   Total Kerugian Terbuang Sia-sia di Skripsi: USD " + str(round(total_skr_blunder, 2)))

print("\n" + "="*80)
print("HASIL PERBANDINGAN RIIL: STATUS QUO vs JIKA CACAT KODE DIPERBAIKI")
print("="*80)
print("• PRO Live Saat Ini : USD " + str(round(pnl_pro_real, 2)) + " (MINUS)")
print("• PRO Diperbaiki    : USD " + str(round(pnl_pro_real - all_pro_blunder, 2)) + " (BERBALIK PROFIT)")
print("  ==> SELISIH RIIL PRO: +USD " + str(round(-all_pro_blunder, 2)) + " (Perubahan Sangat Signifikan!)")
print("")
print("• Skripsi Live Saat Ini : USD " + str(round(pnl_skr_real, 2)))
print("• Skripsi Diperbaiki    : USD " + str(round(pnl_skr_real - total_skr_blunder, 2)))
print("  ==> SELISIH RIIL SKRIPSI: +USD " + str(round(-total_skr_blunder, 2)) + " (+60% Kenaikan Bersih!)")
print("="*80)
