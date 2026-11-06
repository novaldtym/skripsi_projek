"""
Inspeksi data trade riil forward test dari MT5 dan Excel Laporan
"""
import os, sys, warnings
import pandas as pd
import MetaTrader5 as mt5

warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
if mt5.initialize(path=MT5_PATH) or mt5.initialize():
    print("MT5 Connected.")
    # Ambil deals 7 hari terakhir
    from datetime import datetime, timedelta
    now = datetime.now()
    from_date = now - timedelta(days=7)
    deals = mt5.history_deals_get(from_date, now)
    mt5.shutdown()
    if deals:
        df_deals = pd.DataFrame(list(deals), columns=deals[0]._asdict().keys())
        print(f"Total deals 7 hari terakhir: {len(df_deals)}")
        # Filter trade XAUUSD
        df_deals['time'] = pd.to_datetime(df_deals['time'], unit='s')
        print(df_deals[['time', 'symbol', 'type', 'entry', 'volume', 'price', 'profit', 'comment']].tail(25).to_string())
    else:
        print("Tidak ada deals di MT5.")
else:
    print("Gagal connect MT5.")

# Cek juga file Excel Laporan Forward Testing
excel_path = r"d:\SKRIPSI INFORMATIKA\Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx"
if os.path.exists(excel_path):
    try:
        df_xl = pd.read_excel(excel_path)
        print(f"\nIsi Excel Skripsi ({excel_path}): {len(df_xl)} baris")
        print(df_xl.tail(15).to_string())
    except Exception as e:
        print(f"Error baca excel skripsi: {e}")

excel_pro = r"d:\SKRIPSI INFORMATIKA\Laporan_Forward_Testing_M15_PRO.xlsx"
if os.path.exists(excel_pro):
    try:
        df_pro = pd.read_excel(excel_pro)
        print(f"\nIsi Excel PRO ({excel_pro}): {len(df_pro)} baris")
        print(df_pro.tail(15).to_string())
    except Exception as e:
        print(f"Error baca excel PRO: {e}")
