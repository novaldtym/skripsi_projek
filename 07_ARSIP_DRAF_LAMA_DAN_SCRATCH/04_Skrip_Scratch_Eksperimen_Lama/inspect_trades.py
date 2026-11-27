import openpyxl
import pandas as pd

for fn in ['Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx', 'Laporan_Forward_Testing_M15_PRO.xlsx']:
    wb = openpyxl.load_workbook(fn, data_only=True)
    sheet = wb.worksheets[0]
    data = list(sheet.values)
    headers = data[0]
    df = pd.DataFrame(data[1:], columns=headers)
    print('========================================')
    print('FILE:', fn)
    for idx, row in df.iterrows():
        print(f"{row['Trade Ke-']} | {row['Ticket Posisi']} | {row['Waktu Open']} | {row['Waktu Close']} | {row['Tipe']} | In: {row['Harga Entry']} | SL: {row['Stop Loss (SL)']} | TP: {row['Take Profit (TP)']} | Out: {row['Harga Exit']} | PnL: {row['Profit ($ USD)']} | Bal: {row['Saldo ($ USD)']} | Res: {row['Hasil']} | Ket: {row['Keterangan / Alasan Exit']}")
