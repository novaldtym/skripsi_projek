import openpyxl

wb = openpyxl.load_workbook('Laporan_Forward_Testing_PRO_79F_V23.xlsx', data_only=True)
ws = wb['Trade_History_PRO']
headers = [str(ws.cell(1, c).value or '') for c in range(1, ws.max_column + 1)]
for r in range(2, ws.max_row + 1):
    vals = [ws.cell(r, c).value for c in range(1, ws.max_column + 1)]
    row = dict(zip(headers, vals))
    print(f"Row {r-1}: Ticket {row.get('Ticket Posisi')}, Time: {row.get('Waktu Open')}, PnL: {row.get('Profit ($ USD)')}, Exit: {row.get('Alasan Exit')}")

