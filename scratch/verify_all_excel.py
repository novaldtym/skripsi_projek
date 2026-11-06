import openpyxl, os

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"

files = [
    ("Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx", "Trade_History_Skripsi", 12),
    ("Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx", "Trade_History_PRO", 13),
    ("Laporan_Forward_Testing_Skripsi_65F_RealMacro.xlsx", "Trade_History_Skripsi", 1),
    ("Laporan_Forward_Testing_PRO_73F_RealMacro.xlsx", "Trade_History_PRO", 1),
]

for fname, sname, exp_rows in files:
    path = os.path.join(BASE_DIR, fname)
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb[sname]
    print(f"File: {fname}")
    print(f"  Sheet '{sname}' rows: {ws.max_row} (Expected: {exp_rows})")
    if ws.max_row > 1:
        last_trade_num = ws.cell(ws.max_row, 1).value
        last_ticket = ws.cell(ws.max_row, 2).value
        last_profit = ws.cell(ws.max_row, 14).value
        last_bal = ws.cell(ws.max_row, 15).value
        print(f"  Last row -> Trade #{last_trade_num}, Ticket {last_ticket}, Profit {last_profit}, Saldo ${last_bal}")
    else:
        print("  Clean fresh table (0 trades). Ready for live forward testing!")
    print()

