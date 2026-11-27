import openpyxl, os, json

fpath = 'Laporan_Forward_Testing_PRO_79F_V23.xlsx'
if os.path.exists(fpath):
    wb = openpyxl.load_workbook(fpath, data_only=True)
    print('Sheets in V23 xlsx:', wb.sheetnames)
    ws = wb['Trade_History_PRO']
    print('Total rows in Trade_History_PRO:', ws.max_row)
    headers = [str(ws.cell(1, c).value or '') for c in range(1, ws.max_column + 1)]
    for r in range(2, ws.max_row + 1):
        vals = [ws.cell(r, c).value for c in range(1, ws.max_column + 1)]
        row = dict(zip(headers, vals))
        pnl = row.get('Profit ($ USD)') or row.get('Profit ($)') or row.get('Profit')
        bal = row.get('Saldo ($ USD)') or row.get('Saldo ($)') or row.get('Saldo')
        print(f"#{row.get('Trade Ke-')} | Ticket: {row.get('Ticket Posisi')} | Date: {row.get('Waktu Open')} | PnL: {pnl} | Bal: {bal} | Res: {row.get('Hasil') or row.get('Status')} | Exit: {row.get('Alasan Exit')}")

with open('models_registry_full.json', 'r', encoding='utf-8') as f:
    d = json.load(f)
for m in d.get('models', []):
    if 'V23' in m.get('id', ''):
        print('Registry V23:', m['id'], 'trades:', m.get('total_trades'), 'balance:', m.get('current_balance'), 'trade_log len:', len(m.get('trade_log', [])))

