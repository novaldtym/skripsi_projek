import sys
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

wb = openpyxl.Workbook()
ws_sum = wb.active
ws_sum.title = "Ringkasan_Statistik_PRO"

# Header styling
header_fill = PatternFill(start_color="1F2937", end_color="1F2937", fill_type="solid")
header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
cell_font = Font(name="Calibri", size=11)
bold_font = Font(name="Calibri", size=11, bold=True)

ws_sum.column_dimensions['A'].width = 30
ws_sum.column_dimensions['B'].width = 25

ws_sum.append(["METRIK PERFORMA PRO", "NILAI RIIL SISTEM"])
ws_sum['A1'].fill = header_fill; ws_sum['A1'].font = header_font
ws_sum['B1'].fill = header_fill; ws_sum['B1'].font = header_font

metrics = [
    ("Model ID", "PRO-54F-CAUSAL-CLEAN"),
    ("Nama Model", "Model PRO 54F Causal Clean (Zero-Leakage & Pure Fixed TP/SL)"),
    ("Status Mesin", "AKTIF FORWARD TESTING (CLEAN SLATE)"),
    ("Modal Awal ($ USD)", 500.00),
    ("Saldo Berjalan ($ USD)", 500.00),
    ("Total Transaksi Selesai", 0),
    ("Total Menang (WIN)", 0),
    ("Total Impas (BEP)", 0),
    ("Total Kalah (LOSS)", 0),
    ("Win Rate (%)", 0.0),
    ("Total Keuntungan Bersih ($ USD)", 0.00),
    ("Return on Capital (%)", 0.0),
    ("Rasio Loss / Win", 0.0),
    ("Profit Factor", 0.0),
    ("Ukuran Lot Baku", "0.01 Fixed"),
    ("Target TP / SL Murni", "TP +$8.50 / SL -$6.50 (RRR 1.31:1)")
]

for row_idx, (m, v) in enumerate(metrics, start=2):
    ws_sum.append([m, v])
    ws_sum[f'A{row_idx}'].font = bold_font
    ws_sum[f'B{row_idx}'].font = cell_font

# Sheet 2: Trade_History_PRO
ws_trades = wb.create_sheet(title="Trade_History_PRO")
headers = [
    "Trade Ke-", "Ticket MT5", "Waktu Open", "Waktu Close", "Durasi",
    "Tipe", "Lot", "Harga Open", "Harga Close", "SL ($)", "TP ($)",
    "Profit ($ USD)", "Pips", "Hasil", "Keterangan", "Alasan Entry / Confidence"
]
ws_trades.append(headers)
for col_num, h in enumerate(headers, start=1):
    cell = ws_trades.cell(row=1, column=col_num)
    cell.fill = header_fill
    cell.font = header_font
    ws_trades.column_dimensions[openpyxl.utils.get_column_letter(col_num)].width = 16

target_excel = "Laporan_Forward_Testing_M15_PRO_Causal_Clean.xlsx"
wb.save(target_excel)
print(f"✅ Berhasil membuat file Excel bersih terisolasi: {target_excel}")
