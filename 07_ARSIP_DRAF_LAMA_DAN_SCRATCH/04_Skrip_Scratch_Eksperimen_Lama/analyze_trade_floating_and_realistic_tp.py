import sys, os, time, datetime
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import pandas as pd
import numpy as np
import MetaTrader5 as mt5

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"

csv_path = os.path.join(BASE_DIR, "Evaluasi_Skenario_Trade_Arsip_v42.csv")
if not os.path.exists(csv_path):
    print("CSV tidak ditemukan!")
    sys.exit(1)

df_trades = pd.read_csv(csv_path)
print(f"Total baris riwayat trade: {len(df_trades)}")

if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("Gagal MT5")
        sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"

# Ambil data candle 1 menit (M1) untuk mengukur presisi MFE (titik floating profit tertinggi) setiap trade!
# Atau data tick / M1
print("📥 Menghubungkan ke MT5 untuk mengukur pergerakan intrabar setiap trade...")

trade_analysis = []

for idx, row in df_trades.iterrows():
    t_open_str = str(row['Waktu Open'])
    t_close_str = str(row['Waktu Close'])
    pos_type = str(row['Tipe']).upper()
    entry_p = float(row['Harga Entry'])
    actual_profit = float(row['Profit ($ USD)'])
    hasil_riil = str(row['Hasil'])
    
    try:
        t_open = pd.to_datetime(t_open_str)
        t_close = pd.to_datetime(t_close_str)
    except Exception:
        continue
    
    # Ambil data M1 dari t_open sampai t_close + 1 jam
    # Exness MT5 timezone biasanya UTC+2 / UTC+3
    # Mari kita ambil bar M1 di sekitar waktu tersebut
    utc_from = t_open - datetime.timedelta(minutes=5)
    utc_to = t_close + datetime.timedelta(minutes=5)
    
    rates_m1 = mt5.copy_rates_range(symbol, mt5.TIMEFRAME_M1, utc_from, utc_to)
    if rates_m1 is None or len(rates_m1) == 0:
        # Coba konversi waktu jika ada timezone offset
        continue
    
    df_m1 = pd.DataFrame(rates_m1)
    df_m1['time_dt'] = pd.to_datetime(df_m1['time'], unit='s')
    
    # Filter lilin saat posisi aktif
    active_m1 = df_m1[(df_m1['time_dt'] >= t_open) & (df_m1['time_dt'] <= t_close)]
    if active_m1.empty:
        active_m1 = df_m1
    
    if pos_type == "BUY":
        peak_price = active_m1['high'].max()
        trough_price = active_m1['low'].min()
        max_floating_profit = (peak_price - entry_p) # $ / 0.01 lot
        max_drawdown = (entry_p - trough_price)
    else:
        peak_price = active_m1['low'].min()
        trough_price = active_m1['high'].max()
        max_floating_profit = (entry_p - peak_price)
        max_drawdown = (trough_price - entry_p)
    
    trade_analysis.append({
        'ticket': row['Ticket Posisi'],
        'time_open': t_open_str,
        'type': pos_type,
        'entry': entry_p,
        'actual_pnl': actual_profit,
        'hasil': hasil_riil,
        'max_floating_profit': max_floating_profit,
        'max_drawdown': max_drawdown
    })

mt5.shutdown()

print(f"\nBerhasil menganalisis intrabar {len(trade_analysis)} trade dari arsip riil!")

df_res = pd.DataFrame(trade_analysis)

# Analisis statistik
print("\n" + "="*90)
print("🎯 STATISTIK PEAK FLOATING PROFIT (MFE) PADA RIWAYAT TRADE RIIL SKRIPSI")
print("="*90)

print(f"Rata-rata Floating Profit Tertinggi: ${df_res['max_floating_profit'].mean():.2f}")
print(f"Median Floating Profit Tertinggi   : ${df_res['max_floating_profit'].median():.2f}")
print(f"Standar Deviasi Floating           : ${df_res['max_floating_profit'].std():.2f}")

# Cek distribusi
levels = [1.50, 2.00, 2.50, 3.00, 3.50, 4.00, 4.50, 5.00, 6.00, 7.00, 8.50]
print(f"\n{'Target Profit':<16} | {'Jml Trade Tersentuh':<22} | {'Persentase (%)':<16} | {'Analisis Makna'}")
print("-" * 80)
total_tr = len(df_res)
for lvl in levels:
    cnt = len(df_res[df_res['max_floating_profit'] >= lvl])
    pct = (cnt / total_tr) * 100
    makna = ""
    if pct >= 80: makna = "Hampir SEMUA trade sempat melihat profit ini!"
    elif pct >= 65: makna = "SANGAT REALISTIS (Sebagian besar trade mencapainya)"
    elif pct >= 50: makna = "REALISTIS MENENGAH (50-50 tercapai)"
    elif pct >= 35: makna = "OPTIMIS (Hanya tercapai saat tren kuat)"
    else: makna = "GREEDY (Jarang sekali tercapai, rentan berbalik rugi)"
    print(f"+${lvl:<14.2f} | {cnt:<4} dari {total_tr:<13} | {pct:<14.1f}% | {makna}")

# Analisis khusus untuk trade yang berakhir LOSS & BEP
df_loss = df_res[df_res['hasil'].str.contains('LOSS|BEP', case=False, na=False)]
print("\n" + "="*90)
print(f"🚨 ANALISIS KHUSUS TRADE LOSS & BEP ({len(df_loss)} trade):")
print("Berapa banyak yang SEBENARNYA SUDAH PROFIT tapi berbalik jadi RUGI/BEP karena TP $8.50 kejauhan?")
print("="*90)
for lvl in [1.50, 2.00, 2.50, 3.00, 3.50, 4.00, 5.00]:
    cnt = len(df_loss[df_loss['max_floating_profit'] >= lvl])
    pct = (cnt / len(df_loss)) * 100
    print(f"Trade LOSS/BEP yang sempat floating +${lvl:.2f} : {cnt} trade ({pct:.1f}%)!")

