import sys, os, time
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import pandas as pd
import numpy as np

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"

excel_skripsi = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Model_Terbaru_SMC_Arsip_72_Trades_v42.xlsx")
excel_pro = os.path.join(BASE_DIR, "Laporan_Forward_Testing_M15_PRO_Arsip_v60.xlsx")
excel_eval = os.path.join(BASE_DIR, "Evaluasi_Skenario_Trade_Arsip_v42.xlsx")

print("--- EXCEL SKRIPSI ARSIP ---")
df_sk = pd.read_excel(excel_skripsi, sheet_name=0)
print("Columns:", df_sk.columns.tolist())
print(df_sk.head(3))
print("Total rows:", len(df_sk))

print("\n--- EXCEL PRO ARSIP ---")
df_pro = pd.read_excel(excel_pro, sheet_name=0)
print("Columns:", df_pro.columns.tolist())
print(df_pro.head(3))
print("Total rows:", len(df_pro))

print("\n--- EXCEL EVALUASI SKENARIO ---")
df_eval = pd.read_excel(excel_eval, sheet_name=1)
print("Columns:", df_eval.columns.tolist())
print(df_eval.head(3))
