"""
Skrip Pembangun Master Database Excel Multi-Tab:
Menyatukan seluruh data riil MT5 (Agustus - Oktober 2026) dan berkas laporan ke dalam 1 file master terpadu:
MASTER_DATABASE_FORWARD_TESTING.xlsx
"""

import os
import sys
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import datetime
import MetaTrader5 as mt5
import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
MASTER_FILE = os.path.join(BASE_DIR, "MASTER_DATABASE_FORWARD_TESTING.xlsx")

print("="*90)
print("🚀 MEMULAI KONSOLIDASI MASTER DATABASE EXCEL MULTI-TAB")
print("="*90)

# 1. Hubungkan ke MT5 untuk mengambil seluruh Deals Historis
if not mt5.initialize():
    print("❌ Gagal terhubung ke MT5!")
    sys.exit(1)

from_dt = datetime.datetime(2026, 8, 1, 0, 0, 0)
to_dt = datetime.datetime.now()

print(f"📥 Mengambil Deals dari MT5 ({from_dt.strftime('%Y-%m-%d')} s/d {to_dt.strftime('%Y-%m-%d %H:%M:%S')})...")
deals = mt5.history_deals_get(from_dt, to_dt)
orders = mt5.history_orders_get(from_dt, to_dt)

# Filter out closed positions (entry == 1 means exit deal in MT5 hedging/netting)
closed_deals = [d for d in deals if d.entry == 1] if deals else []
print(f"✅ Total Deals: {len(deals):,} | Closed Positions: {len(closed_deals):,}")

# Matching entry deals to exit deals
deal_dict = {d.ticket: d for d in deals}
pos_entries = {}
for d in deals:
    if d.entry == 0:  # In
        pos_entries[d.position_id] = d

master_rows = []
trade_no = 1
running_balance = 500.00  # Virtual baseline tracker

# Mapping Magic Numbers to Models
MAGIC_MAP = {
    123242: ("REF-MDL-11", "Skripsi 65F Kanonikal"),
    155701: ("REF-MDL-12", "PRO 73F Geometric Master"),
    123230: ("REF-MDL-09", "Skripsi 65F Legacy (v4.1)"),
    123236: ("REF-MDL-01", "M5 Scalper (v4.1)"),
    123235: ("REF-MDL-01", "M5 Scalper Legacy"),
}

for d in closed_deals:
    pos_id = d.position_id
    entry_deal = pos_entries.get(pos_id, None)
    
    entry_time = datetime.datetime.fromtimestamp(entry_deal.time) if entry_deal else datetime.datetime.fromtimestamp(d.time)
    exit_time = datetime.datetime.fromtimestamp(d.time)
    
    t_type = "SELL" if d.type == 0 else "BUY"  # d.type 0 is BUY deal closing a SELL, or vice versa
    if entry_deal:
        trade_type = "BUY" if entry_deal.type == 0 else "SELL"
        entry_price = entry_deal.price
    else:
        trade_type = "BUY" if d.type == 1 else "SELL"
        entry_price = d.price
        
    exit_price = d.price
    volume = d.volume
    profit = d.profit + d.commission + d.swap
    
    # Model Tag
    magic = d.magic
    ref_id, model_name = MAGIC_MAP.get(magic, ("REF-MDL-MANUAL", "Manual / Other Bot"))
    if "pro" in (d.comment or '').lower():
        ref_id, model_name = "REF-MDL-12", "PRO 73F Geometric"
    elif "skripsi" in (d.comment or '').lower() or "smc" in (d.comment or '').lower():
        ref_id, model_name = "REF-MDL-11", "Skripsi 65F Kanonikal"
        
    status = "WIN" if profit > 0.05 else ("LOSS" if profit < -0.05 else "BEP")
    
    # Alasan exit
    reason = "Take Profit (TP)" if (status == "WIN" and profit >= 7.0) else ("Stop Loss (SL)" if status == "LOSS" else "Trailing / Close")
    
    master_rows.append({
        "No": trade_no,
        "Ref Model": ref_id,
        "Nama Model": model_name,
        "Magic Number": magic,
        "Ticket Posisi": pos_id,
        "Ticket Exit": d.ticket,
        "Waktu Entry": entry_time.strftime("%Y-%m-%d %H:%M:%S"),
        "Waktu Exit": exit_time.strftime("%Y-%m-%d %H:%M:%S"),
        "Tipe": trade_type,
        "Lot": volume,
        "Harga Entry": round(entry_price, 3),
        "Harga Exit": round(exit_price, 3),
        "Gross Profit ($)": round(d.profit, 2),
        "Komisi + Swap ($)": round(d.commission + d.swap, 2),
        "Net Profit ($)": round(profit, 2),
        "Status": status,
        "Alasan Exit": reason,
        "Komentar": d.comment
    })
    trade_no += 1

mt5.shutdown()
df_master_all = pd.DataFrame(master_rows)
print(f"📊 Total Transaksi Global Terkumpul: {len(df_master_all):,} baris.")

# 2. Buat Workbook Baru
wb = openpyxl.Workbook()
# Hapus default sheet
wb.remove(wb.active)

# Helper Styling
header_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
header_font = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")
data_font = Font(name="Segoe UI", size=9)
win_fill = PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid")
win_font = Font(name="Segoe UI", size=9, bold=True, color="166534")
loss_fill = PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid")
loss_font = Font(name="Segoe UI", size=9, bold=True, color="991B1B")
thin_border = Border(
    left=Side(style='thin', color='CBD5E1'),
    right=Side(style='thin', color='CBD5E1'),
    top=Side(style='thin', color='CBD5E1'),
    bottom=Side(style='thin', color='CBD5E1')
)

def apply_sheet_style(ws, df_data):
    for col_num, col_name in enumerate(df_data.columns, 1):
        cell = ws.cell(row=1, column=col_num, value=col_name)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
    
    for row_idx, row_val in enumerate(df_data.itertuples(index=False), 2):
        for col_idx, val in enumerate(row_val, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.font = data_font
            cell.border = thin_border
            cell.alignment = Alignment(horizontal="center" if col_idx in [1, 2, 4, 5, 6, 7, 8, 9, 16] else "right")
            
            # Highlight Win/Loss
            if str(val) == "WIN":
                cell.fill = win_fill
                cell.font = win_font
            elif str(val) == "LOSS":
                cell.fill = loss_fill
                cell.font = loss_font
                
    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = get_column_letter(col[0].column)
        ws.column_dimensions[col_letter].width = max(max_len + 3, 11)

# TAB 1: REKAP_GLOBAL_SEMUA_TRADE
print("📝 Membuat Tab 1: REKAP_GLOBAL_SEMUA_TRADE...")
ws1 = wb.create_sheet(title="REKAP_GLOBAL_SEMUA_TRADE")
apply_sheet_style(ws1, df_master_all)

# Helper untuk menyalin tab dari file excel yang sudah ada
def copy_existing_excel_sheet(source_path, target_sheet_name, default_cols=None):
    print(f"📝 Mengimpor Tab '{target_sheet_name}' dari {os.path.basename(source_path)}...")
    ws = wb.create_sheet(title=target_sheet_name)
    if os.path.exists(source_path):
        try:
            df_existing = pd.read_excel(source_path)
            apply_sheet_style(ws, df_existing)
            print(f"   ✅ Berhasil memuat {len(df_existing)} baris.")
            return df_existing
        except Exception as e:
            print(f"   ⚠️ Gagal membaca {source_path}: {e}")
    if default_cols:
        df_empty = pd.DataFrame(columns=default_cols)
        apply_sheet_style(ws, df_empty)
    return pd.DataFrame()

# TAB 2: SKRIPSI_65F_LIVE_AKTIF
path_sk_live = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx")
df_sk_live = copy_existing_excel_sheet(path_sk_live, "SKRIPSI_65F_LIVE_AKTIF", 
    ["No", "Waktu_Entry", "Tipe", "Lot", "Harga_Entry", "SL", "TP", "Waktu_Exit", "Harga_Exit", "Gross_Profit", "Net_Profit", "Saldo", "Status", "Alasan_Exit", "Model"])

# TAB 3: PRO_73F_CHAMPION_LIVE
path_pro_live = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO_Master_73F.xlsx")
df_pro_live = copy_existing_excel_sheet(path_pro_live, "PRO_73F_CHAMPION_LIVE",
    ["No", "Waktu_Entry", "Tipe", "Lot", "Harga_Entry", "SL", "TP", "Waktu_Exit", "Harga_Exit", "Gross_Profit", "Net_Profit", "Saldo", "Status", "Alasan_Exit", "Model"])

# TAB 4: ARSIP_SKRIPSI_74_TRADES
path_sk_74 = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Model_Terbaru_SMC_Arsip_74_Trades.xlsx")
df_sk_74 = copy_existing_excel_sheet(path_sk_74, "ARSIP_SKRIPSI_74_TRADES")

# TAB 5: ARSIP_PRO_62_TRADES
path_pro_62 = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO.xlsx")
df_pro_62 = copy_existing_excel_sheet(path_pro_62, "ARSIP_PRO_62_TRADES")

# TAB 6: ARSIP_PRO_54F_CLEAN
path_pro_54 = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO_Causal_Clean.xlsx")
df_pro_54 = copy_existing_excel_sheet(path_pro_54, "ARSIP_PRO_54F_CLEAN")

# TAB 7: KOMPARASI_STATISTIK_MODEL
print("📝 Membuat Tab 7: KOMPARASI_STATISTIK_MODEL...")
ws7 = wb.create_sheet(title="KOMPARASI_STATISTIK_MODEL")

def calc_stats(df, name):
    if df.empty or len(df) == 0:
        return {"Nama Model / Tab": name, "Total Trade": 0, "Win": 0, "Loss": 0, "Win Rate (%)": "0.0%", "Net PnL ($)": "$0.00"}
    
    # Check Net Profit col
    pnl_col = None
    for c in ["Net Profit ($)", "Net_Profit", "Profit ($)", "Profit_USD"]:
        if c in df.columns: pnl_col = c; break
    
    status_col = None
    for c in ["Status", "Hasil", "Result"]:
        if c in df.columns: status_col = c; break
        
    wins = len(df[df[status_col].astype(str).str.upper() == "WIN"]) if status_col else 0
    losses = len(df[df[status_col].astype(str).str.upper() == "LOSS"]) if status_col else 0
    total = wins + losses
    wr = (wins / total * 100) if total > 0 else 0.0
    net_pnl = df[pnl_col].sum() if pnl_col else 0.0
    
    return {
        "Nama Model / Tab": name,
        "Total Trade": len(df),
        "Win": wins,
        "Loss": losses,
        "Win Rate (%)": f"{wr:.1f}%",
        "Net PnL ($)": f"${net_pnl:+,.2f}"
    }

stats_list = [
    calc_stats(df_master_all, "REKAP GLOBAL SEMUA TRADE (Agustus - Oktober 2026)"),
    calc_stats(df_sk_live, "SKRIPSI 65F LIVE AKTIF (Fresh Cutoff 29 Okt)"),
    calc_stats(df_pro_live, "PRO 73F CHAMPION LIVE (Fresh Cutoff 29 Okt)"),
    calc_stats(df_sk_74, "ARSIP SKRIPSI 74 TRADES (32W / 42L)"),
    calc_stats(df_pro_62, "ARSIP PRO 62 TRADES"),
    calc_stats(df_pro_54, "ARSIP PRO 54F CAUSAL CLEAN (20 Trades)")
]
df_stats = pd.DataFrame(stats_list)
apply_sheet_style(ws7, df_stats)

# Simpan Workbook
wb.save(MASTER_FILE)
print("="*90)
print(f"🎉 MASTER DATABASE BERHASIL DISERIALISASI KE:\n  -> {MASTER_FILE}")
print("   Ukuran:", round(os.path.getsize(MASTER_FILE) / 1024, 1), "KB")
print("   Total Sheets:", len(wb.sheetnames), "Sheets ->", wb.sheetnames)
print("="*90)
