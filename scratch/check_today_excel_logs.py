import sys, os
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import pandas as pd

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
f_sk = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx")
f_pro = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO.xlsx")

print("=== REKAP FORWARD TESTING SKRIPSI 65F HARI INI ===")
df_sk = pd.read_excel(f_sk, sheet_name=0)
print(df_sk[['Trade Ke-', 'Waktu Open', 'Tipe', 'Harga Entry', 'Harga Exit', 'Profit ($ USD)', 'Hasil']].tail(10).to_string())
print(f"Total PnL Skripsi Hari Ini: ${df_sk['Profit ($ USD)'].sum():.2f}")

print("\n=== REKAP FORWARD TESTING PRO 89F HARI INI ===")
df_pro = pd.read_excel(f_pro, sheet_name=0)
print(df_pro[['Trade Ke-', 'Waktu Open', 'Tipe', 'Harga Entry', 'Harga Exit', 'Profit ($ USD)', 'Hasil']].tail(10).to_string())
print(f"Total PnL PRO Hari Ini: ${df_pro['Profit ($ USD)'].sum():.2f}")
