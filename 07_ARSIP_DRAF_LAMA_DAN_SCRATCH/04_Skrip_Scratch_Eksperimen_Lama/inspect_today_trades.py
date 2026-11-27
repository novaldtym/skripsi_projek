import pandas as pd

df_skripsi = pd.read_excel('Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx', sheet_name='Trade Log Skripsi 65F (v5.2)')
print('=== SKRIPSI (65F) - TOTAL TRADES:', len(df_skripsi), '===')
for idx, r in df_skripsi.iterrows():
    profit = r['Profit ($ USD)']
    alasan = r.get('Keterangan / Alasan Exit', 'N/A')
    pips = r.get('Pips (P/L)', 'N/A')
    w_entry = str(r.get('Waktu Open', 'N/A'))[11:19]
    w_exit = str(r.get('Waktu Close', 'N/A'))[11:19]
    entry_p = r.get('Harga Entry')
    exit_p = r.get('Harga Exit')
    sl = r.get('Stop Loss (SL)')
    tp = r.get('Take Profit (TP)')
    print(f"Trade #{r['Trade Ke-']} ({r['Ticket Posisi']}) | {r['Tipe']} | In: {entry_p} Out: {exit_p} | SL: {sl} TP: {tp} | Profit: ${profit:+.2f} | Pips: {pips} | {r['Hasil']} | Reason: {alasan} ({w_entry} -> {w_exit})")

df_pro = pd.read_excel('Laporan_Forward_Testing_M15_PRO.xlsx', sheet_name='Trade_History_PRO')
print('\n=== PRO (89F) - TOTAL TRADES:', len(df_pro), '===')
for idx, r in df_pro.iterrows():
    profit = r['Profit ($ USD)']
    alasan = r.get('Keterangan / Alasan Exit', 'N/A')
    pips = r.get('Pips (P/L)', 'N/A')
    w_entry = str(r.get('Waktu Open', 'N/A'))[11:19]
    w_exit = str(r.get('Waktu Close', 'N/A'))[11:19]
    entry_p = r.get('Harga Entry')
    exit_p = r.get('Harga Exit')
    sl = r.get('Stop Loss (SL)')
    tp = r.get('Take Profit (TP)')
    print(f"Trade #{r['Trade Ke-']} ({r['Ticket Posisi']}) | {r['Tipe']} | In: {entry_p} Out: {exit_p} | SL: {sl} TP: {tp} | Profit: ${profit:+.2f} | Pips: {pips} | {r['Hasil']} | Reason: {alasan} ({w_entry} -> {w_exit})")
