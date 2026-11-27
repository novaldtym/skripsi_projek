# -*- coding: utf-8 -*-
import os, sys, openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from datetime import datetime

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"

# 1. Fix start_date in Eksekusi_Otomatis_Trading_Bot_M15_PRO.py
bot_path = os.path.join(BASE_DIR, "Eksekusi_Otomatis_Trading_Bot_M15_PRO.py")
with open(bot_path, "r", encoding="utf-8") as f:
    text = f.read()

text = text.replace(
    '"start_date": datetime(2026, 11, 4, 23, 45, 0)',
    '"start_date": datetime(2026, 11, 5, 23, 20, 0)'
)

with open(bot_path, "w", encoding="utf-8") as f:
    f.write(text)

# 2. Reset Laporan_Forward_Testing_PRO_79F_V21.xlsx cleanly to 0 trades
excel_pro_v21 = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_79F_V21.xlsx")
wb = openpyxl.Workbook()
ws_trade = wb.active
ws_trade.title = "Trade_History_PRO"

headers = [
    "Trade Ke-", "Ticket Posisi", "Waktu Open", "Waktu Close", "Durasi",
    "Simbol", "Tipe", "Lot", "Harga Entry", "Stop Loss (SL)", "Take Profit (TP)",
    "Harga Exit", "Pips (P/L)", "Profit ($ USD)", "Saldo ($ USD)", "Hasil",
    "Close 75m ($)", "Validasi Model 75M", "Keterangan / Alasan Exit", "Model AI"
]
ws_trade.append(headers)

header_fill = PatternFill(start_color="1B4D3E", end_color="1B4D3E", fill_type="solid")
header_font = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")
for cell in ws_trade[1]:
    cell.fill = header_fill
    cell.font = header_font
    cell.alignment = Alignment(horizontal="center", vertical="center")

ws_sum = wb.create_sheet(title="Ringkasan_Statistik_PRO")
ws_sum.append(["Metrik Forward Testing", "Nilai Real-Time"])
metrics = [
    ["Model Engine", "Model PRO 79F In-Model Slanted Ray & Breaker Retest (Ref 21)"],
    ["Status Model", "AKTIF RUNNING (FORWARD TESTING RIIL)"],
    ["Target Baku", "Murni 100 Trades"],
    ["Total Trades Selesai", 0],
    ["Trades Menang (WIN)", 0],
    ["Trades Impas (BEP)", 0],
    ["Trades Kalah (LOSS)", 0],
    ["Win Rate Riil (%)", "0.00%"],
    ["Saldo Awal (USD)", 500.00],
    ["Saldo Saat Ini (USD)", 500.00],
    ["Total Profit/Loss (USD)", 0.00],
    ["Return on Investment (ROI %)", "0.00%"],
    ["Profit Factor", 0.00],
    ["Max Drawdown Terukur (USD)", 0.00],
    ["Ambang Batas Sniper (Threshold)", "62.0%"],
    ["Target TP / SL Baku", "TP +$8.50 | SL -$6.50 (RRR 1:1.31)"],
    ["Tanggal Peluncuran", "05 November 2026 23:25 WIB"]
]
for m in metrics:
    ws_sum.append(m)

for cell in ws_sum[1]:
    cell.fill = header_fill
    cell.font = header_font
    cell.alignment = Alignment(horizontal="center", vertical="center")

wb.save(excel_pro_v21)

# Mirror to mempermudah
import shutil
shutil.copy2(bot_path, os.path.join(BASE_DIR, "mempermudah", "Eksekusi_Otomatis_Trading_Bot_M15_PRO.py"))
shutil.copy2(excel_pro_v21, os.path.join(BASE_DIR, "mempermudah", "Laporan_Forward_Testing_PRO_79F_V21.xlsx"))

print("Clean reset V21 to 0 trades successfully completed!")

