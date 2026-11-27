import openpyxl

wb = openpyxl.load_workbook('Laporan_Forward_Testing_PRO_79F_V23.xlsx')
ws = wb['Trade_History_PRO']

# Read all rows
headers = [ws.cell(1, c).value for c in range(1, ws.max_column + 1)]
rows_to_keep = []

for r in range(2, ws.max_row + 1):
    vals = [ws.cell(r, c).value for c in range(1, ws.max_column + 1)]
    row_dict = dict(zip(headers, vals))
    pnl = row_dict.get('Profit ($ USD)')
    try:
        pnl_val = float(pnl)
    except Exception:
        pnl_val = 0.0
    
    # Check if this is a trailing/BEP trade (pnl between 0 and 5, exactly 0.4, 2.0, 4.0)
    # Pure triple barrier trades are ~ +8.50 or -6.50
    if pnl_val in [0.4, 2.0, 4.0]:
        print(f"Removing Trailing/BEP trade: Row {r-1}, Ticket {row_dict.get('Ticket Posisi')}, PnL: {pnl_val}")
    else:
        rows_to_keep.append(vals)

# Clear existing rows in sheet
for r in range(ws.max_row, 1, -1):
    ws.delete_rows(r)

# Re-insert clean rows with updated numbering and balance
balance = 500.00
for i, vals in enumerate(rows_to_keep, 1):
    vals[0] = i # Trade Ke-
    pnl = float(vals[headers.index('Profit ($ USD)')])
    balance += pnl
    if 'Saldo ($ USD)' in headers:
        vals[headers.index('Saldo ($ USD)')] = round(balance, 2)
    ws.append(vals)

# Update Summary Sheet
if 'Ringkasan_Statistik_PRO' in wb.sheetnames:
    ws_sum = wb['Ringkasan_Statistik_PRO']
    # Total trades
    total_tr = len(rows_to_keep)
    wins = sum(1 for v in rows_to_keep if float(v[headers.index('Profit ($ USD)')]) > 0)
    losses = total_tr - wins
    wr = (wins / total_tr * 100) if total_tr > 0 else 0.0
    
    for r in range(1, ws_sum.max_row + 1):
        lbl = str(ws_sum.cell(r, 1).value or '')
        if 'Total Transaksi' in lbl:
            ws_sum.cell(r, 2).value = total_tr
        elif 'Trade Menang (Win)' in lbl:
            ws_sum.cell(r, 2).value = wins
        elif 'Trade Kalah (Loss)' in lbl:
            ws_sum.cell(r, 2).value = losses
        elif 'Win Rate' in lbl:
            ws_sum.cell(r, 2).value = f"{wr:.1f}%"
        elif 'Saldo Akhir' in lbl:
            ws_sum.cell(r, 2).value = f"${balance:.2f}"
        elif 'Trade BEP' in lbl:
            ws_sum.cell(r, 2).value = 0

wb.save('Laporan_Forward_Testing_PRO_79F_V23.xlsx')
print(f"Cleaned PRO V23: Total pure trades = {len(rows_to_keep)}, Wins = {wins}, Losses = {losses}, Balance = ${balance:.2f}")

