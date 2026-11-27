import openpyxl

wb = openpyxl.load_workbook('Laporan_Forward_Testing_PRO_79F_V21.xlsx', data_only=True)
ws = wb['Trade_History_PRO']
headers = [ws.cell(1, c).value for c in range(1, ws.max_column + 1)]
print('Headers:', headers)
for r in range(2, ws.max_row + 1):
    row_v = [ws.cell(r, c).value for c in range(1, ws.max_column + 1)]
    d = dict(zip(headers, row_v))
    print(f"Row {r}: Ticket={d.get('Ticket Posisi')}, Open={d.get('Harga Entry')}, Exit={d.get('Harga Exit')}, PnL={d.get('Profit ($ USD)')}, Close75m={d.get('Close 75m ($)')}, Validasi75m={d.get('Validasi Model 75M')}")

