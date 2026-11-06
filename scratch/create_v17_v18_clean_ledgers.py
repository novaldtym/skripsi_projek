import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
import os

header_fill = PatternFill(start_color="1F2937", end_color="1F2937", fill_type="solid")
header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
cell_font = Font(name="Calibri", size=11)
bold_font = Font(name="Calibri", size=11, bold=True)

def create_clean_ledger(filepath, model_id, model_name, role_name, sheet_prefix):
    wb = openpyxl.Workbook()
    ws_sum = wb.active
    ws_sum.title = f"Ringkasan_Statistik_{sheet_prefix}"
    
    ws_sum.column_dimensions['A'].width = 32
    ws_sum.column_dimensions['B'].width = 30
    
    ws_sum.append(["METRIK PERFORMA AKUN", "NILAI RIIL SISTEM"])
    ws_sum['A1'].fill = header_fill; ws_sum['A1'].font = header_font
    ws_sum['B1'].fill = header_fill; ws_sum['B1'].font = header_font
    
    metrics = [
        ("Model ID", model_id),
        ("Nama Model", model_name),
        ("Role / Arsitektur", role_name),
        ("Status Mesin", "AKTIF FORWARD TESTING (CLEAN SLATE V17/V18)"),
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
        ("Ukuran Lot Baku", "0.01 Fixed (Max Pos = 1)"),
        ("Target TP / SL Murni", "TP +$8.50 / SL -$6.50 (RRR 1.31:1)"),
        ("Horizon Waktu Maksimal", "8 Bar M15 (2 Jam)"),
        ("Penekanan Whipsaw In-Model", "1.6x Cost-Sensitive Penalty")
    ]
    
    for row_idx, (m, v) in enumerate(metrics, start=2):
        ws_sum.append([m, v])
        ws_sum[f'A{row_idx}'].font = bold_font
        ws_sum[f'B{row_idx}'].font = cell_font
        
    ws_trades = wb.create_sheet(title=f"Trade_History_{sheet_prefix}")
    headers = [
        "Trade Ke-", "Ticket Posisi", "Waktu Open", "Waktu Close", "Durasi",
        "Simbol", "Tipe", "Lot", "Harga Entry", "Stop Loss (SL)", "Take Profit (TP)",
        "Harga Exit", "Pips (P/L)", "Profit ($ USD)", "Saldo ($ USD)", "Hasil",
        "Close 75m ($)", "Validasi Model 75M", "Keterangan / Alasan Exit", "Model AI"
    ]
    ws_trades.append(headers)
    for col_num, h in enumerate(headers, start=1):
        cell = ws_trades.cell(row=1, column=col_num)
        cell.fill = header_fill
        cell.font = header_font
        ws_trades.column_dimensions[openpyxl.utils.get_column_letter(col_num)].width = 16
        
    wb.save(filepath)
    print(f"[OK] Clean Excel Ledger created: {filepath}")

# Create V17 Skripsi
p17 = r"d:\SKRIPSI INFORMATIKA\Laporan_Forward_Testing_Skripsi_65F_V17.xlsx"
create_clean_ledger(
    p17,
    "SKRIPSI-65F-V17",
    "Model Skripsi 65F Makro-Struktural (Ref 17 - Aligned Horizon & Whipsaw Suppression)",
    "Backbone Skripsi S1 (Magic: 123242)",
    "Skripsi"
)

# Create V18 PRO
p18 = r"d:\SKRIPSI INFORMATIKA\Laporan_Forward_Testing_PRO_73F_V18.xlsx"
create_clean_ledger(
    p18,
    "PRO-73F-V18",
    "Model PRO 73F Institutional Makro (Ref 18 - Slanted Breakout & Sweep Precision)",
    "Proprietary Master (Magic: 155701)",
    "PRO"
)
