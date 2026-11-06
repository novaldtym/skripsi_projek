import openpyxl, os, sys
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import MetaTrader5 as mt5, pandas as pd
from datetime import datetime

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
if not mt5.initialize(path=MT5_PATH):
    print("Failed to init MT5")
    sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"

wb = openpyxl.load_workbook(r"d:\SKRIPSI INFORMATIKA\Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx", data_only=True)
ws = wb['Trade Log Skripsi 65F (v5.2)']
rows = list(ws.iter_rows(values_only=True))[1:]

print(f"Total baris Excel: {len(rows)}")
print("="*120)
header = f"{'ID':<3} | {'Tipe':<4} | {'Entry':<8} | {'TP':<8} | {'SL':<8} | {'Hasil':<5} | {'C5 Time':<16} | {'C5 Close':<8} | {'Diff 75m':<10} | {'Arah 75m':<14} | {'Kategori Ilmiah':<24}"
print(header)
print("="*120)

audit_results = []

for r in rows:
    t_id = r[0]
    ticket = r[1]
    waktu_open_str = str(r[2]).strip()
    tipe = str(r[6]).strip().upper()
    entry_p = float(r[8])
    sl_p = float(r[9])
    tp_p = float(r[10])
    exit_p = float(r[11])
    hasil = str(r[15]).strip().upper()
    excel_c75 = float(r[16]) if r[16] else 0.0
    excel_val = str(r[17]).strip() if r[17] else ''
    
    orders = mt5.history_orders_get(ticket=ticket)
    t_sec = orders[0].time_setup if orders else int(datetime.strptime(waktu_open_str, '%Y-%m-%d %H:%M:%S').timestamp())
    
    # pull candles
    rates = mt5.copy_rates_from(symbol, mt5.TIMEFRAME_M15, t_sec + 16 * 900, 36)
    df_c = pd.DataFrame(rates)
    df_c['dt'] = pd.to_datetime(df_c['time'], unit='s')
    
    entry_idx = -1
    for i, row_c in df_c.iterrows():
        c_time = int(row_c['time'])
        if c_time <= t_sec < c_time + 900:
            entry_idx = i; break
    if entry_idx == -1:
        entry_idx = int((df_c['time'] - t_sec).abs().idxmin())
        
    c5_idx = entry_idx + 5
    if c5_idx >= len(df_c): c5_idx = len(df_c) - 1
    
    c5_row = df_c.iloc[c5_idx]
    actual_c5_close = round(float(c5_row['close']), 2)
    c5_time_str = c5_row['dt'].strftime('%Y-%m-%d %H:%M')
    
    diff_75m = round(actual_c5_close - entry_p, 2)
    
    if tipe == 'BUY':
        is_selaras = (actual_c5_close > entry_p)
    else: # SELL
        is_selaras = (actual_c5_close < entry_p)
        
    if is_selaras and hasil == 'WIN':
        kategori = '🏆 WIN (ARAH SELARAS)'
        penjelasan = f"Model BUY/SELL benar. Harga di candle ke-5 bergerak searah (${diff_75m:+.2f}) dan posisi mencapai target TP penuh."
    elif is_selaras and hasil == 'LOSS':
        kategori = '⚡ LOSS SPIKE (ARAH 75M SELARAS)'
        penjelasan = f"Posisi tersentuh SL intrabar, namun pada candle ke-5 (75m) arah harga terbukti SELARAS (${diff_75m:+.2f}). Model forecasting benar."
    elif not is_selaras and hasil == 'WIN':
        kategori = '🎯 WIN TP (TAPI 75M PEMBALIKAN)'
        penjelasan = f"Posisi sempat menyentuh TP lebih awal, namun pada candle ke-5 (75m) harga berbalik arah (${diff_75m:+.2f}). Cuan finansial tapi arah 75m berbalik."
    else:
        kategori = '❌ LOSS (TIDAK SELARAS)'
        penjelasan = f"Model salah prediksi arah. Harga di candle ke-5 melawan posisi (${diff_75m:+.2f}) dan tersentuh Stop Loss."
        
    arah_str = "SELARAS" if is_selaras else "TIDAK SELARAS"
    row_str = f"{t_id:<3} | {tipe:<4} | {entry_p:<8.2f} | {tp_p:<8.2f} | {sl_p:<8.2f} | {hasil:<5} | {c5_time_str:<16} | {actual_c5_close:<8.2f} | {diff_75m:<+10.2f} | {arah_str:<14} | {kategori:<24}"
    print(row_str)
    
    audit_results.append({
        "t_id": t_id,
        "ticket": ticket,
        "entry_p": entry_p,
        "c5_close": actual_c5_close,
        "diff_75m": diff_75m,
        "hasil": hasil,
        "tipe": tipe,
        "is_selaras": is_selaras,
        "kategori": kategori,
        "penjelasan": penjelasan
    })

mt5.shutdown()

print("="*120)
selaras_count = sum(1 for a in audit_results if a['is_selaras'])
print(f"TOTAL ARAH PREDIKSI 75M MURNI SELARAS: {selaras_count} / {len(audit_results)} ({selaras_count/len(audit_results)*100:.2f}%)")
print(f"  - WIN & SELARAS: {sum(1 for a in audit_results if a['is_selaras'] and a['hasil']=='WIN')}")
print(f"  - LOSS SPIKE & SELARAS: {sum(1 for a in audit_results if a['is_selaras'] and a['hasil']=='LOSS')}")
print(f"  - WIN TP TAPI 75M BERBALIK: {sum(1 for a in audit_results if not a['is_selaras'] and a['hasil']=='WIN')}")
print(f"  - LOSS & TIDAK SELARAS: {sum(1 for a in audit_results if not a['is_selaras'] and a['hasil']=='LOSS')}")
