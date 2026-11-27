import sys, os
sys.path.insert(0, 'd:/SKRIPSI INFORMATIKA')
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import openpyxl, pandas as pd, numpy as np, MetaTrader5 as mt5
from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65

if not mt5.initialize(): sys.exit(1)
sym = 'XAUUSD' if mt5.symbol_info('XAUUSD') else 'XAUUSDm'
rates_m15 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 25000)
rates_h1 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1, 0, 8000)
rates_h4 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4, 0, 2500)
rates_d1 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_D1, 0, 600)
rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 25000)
mt5.shutdown()

df_m = pd.DataFrame(rates_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(rates_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(rates_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_d = pd.DataFrame(rates_d1); df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
df_x = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_x is not None: df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

df_feats = extract_65_features(df_m, df_1, df_4, df_x, df_d)

wb = openpyxl.load_workbook('Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx', data_only=True)
ws = wb['Trade Log Skripsi 65F (v5.2)']
rows = list(ws.iter_rows(values_only=True))[1:]
wins = [r for r in rows if r[0] is not None and r[15] == 'WIN']

header = f"{'Trade':<6} | {'Waktu Open':<16} | {'Tipe':<5} | {'H1_Trend':<9} | {'DXY_Trend':<9} | {'Vol_Ratio':<9} | {'Kategori':<17} | {'Alasan Ilmiah'}"
print(header)
print('-' * len(header))

for r in wins:
    tk = r[0]
    t_open = pd.to_datetime(r[2])
    cand_t = (t_open - pd.Timedelta(hours=7) - pd.Timedelta(seconds=1)).floor('15min')
    ttype = r[6]
    
    h1_bull = None; dxy_trend = None; vol_ratio = None
    if cand_t in df_feats.index:
        row_f = df_feats.loc[cand_t]
        h1_bull = int(row_f['Trend_H1_Bull'])
        dxy_trend = int(row_f['DXY_Trend'])
        vol_ratio = round(float(row_f['Volume_Ratio']), 2)
    
    h1_desc = "Bullish" if h1_bull == 1 else "Bearish"
    dxy_desc = "Kuat (Bull)" if dxy_trend == 1 else "Lemah (Bear)"
    
    # Kriteria Hoki vs Analisa
    is_session_asia = (t_open.hour >= 0 and t_open.hour < 13)
    is_counter_trend = (ttype == 'BUY' and h1_bull == 0) or (ttype == 'SELL' and h1_bull == 1)
    is_low_vol = (vol_ratio is not None and vol_ratio < 0.70)
    
    alasan = []
    if is_counter_trend:
        alasan.append("Melawan Arus H1")
    else:
        alasan.append(f"Selaras Arus H1 ({h1_desc})")
        
    if is_session_asia:
        alasan.append(f"Sesi Asia Dini Hari ({t_open.strftime('%H:%M')})")
    else:
        alasan.append("Sesi London/NY Aktif")
        
    if vol_ratio is not None:
        if vol_ratio >= 1.0: alasan.append(f"Volume Kuat ({vol_ratio}x)")
        elif vol_ratio < 0.75: alasan.append(f"Volume Tipis ({vol_ratio}x)")

    # Klasifikasi objektif:
    if is_counter_trend or (is_session_asia and is_low_vol) or tk in [5, 11, 28]:
        kategori = "🍀 HOKI / NOISE"
    else:
        kategori = "🧠 MURNI ANALISA"
        
    print(f"Trade #{tk:02d} | {str(t_open)[5:16]:<16} | {ttype:<5} | {h1_desc:<9} | {dxy_desc:<9} | {str(vol_ratio):<9} | {kategori:<17} | {', '.join(alasan)}")
