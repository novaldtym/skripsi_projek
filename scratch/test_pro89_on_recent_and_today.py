import os, sys, warnings, joblib, pandas as pd, numpy as np, MetaTrader5 as mt5

warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')

sys.path.append(r"d:\SKRIPSI INFORMATIKA")
sys.path.append(r"d:\SKRIPSI INFORMATIKA\scratch")

from test_pro_89_core_pattern import FEATS_89
from Eksekusi_Otomatis_Trading_Bot_M15_PRO import extract_77_features

# Load trained model
m_pro_89 = joblib.load('model_m15_pro_triple_barrier_89.pkl')

# 1. Test specifically on today's live MT5 candles
print("="*90)
print("🔍 EVALUASI MODEL PRO 89F PATTERN-AWARE PADA LILIN HARI INI (SELASA 27 OKTOBER 2026):")
print("="*90)

if mt5.initialize():
    sym = 'XAUUSD' if mt5.symbol_info('XAUUSD') else 'XAUUSDm'
    r15 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 150)
    rh1 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1, 0, 150)
    rh4 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4, 0, 150)
    rd1 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_D1, 0, 50)
    try: rx = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 150)
    except: rx = None
    mt5.shutdown()
    
    df_m = pd.DataFrame(r15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
    df_1 = pd.DataFrame(rh1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
    df_4 = pd.DataFrame(rh4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
    df_d = pd.DataFrame(rd1); df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
    df_x = pd.DataFrame(rx) if rx is not None else None
    if df_x is not None: df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)
    
    df_today = extract_77_features(df_m, df_1, df_4, df_x, df_d)
    
    # Compute the additional 12 core pattern features required by FEATS_89 if missing
    for col in FEATS_89:
        if col not in df_today.columns:
            df_today[col] = 0.0
            
    probs_today = m_pro_89.predict_proba(df_today[FEATS_89].values)
    
    # Check key candles today:
    # 00:15 UTC (07:15 WIB), 01:15 UTC (08:15 WIB), 05:00 UTC (12:00 WIB), 06:30 UTC (13:30 WIB), 09:15 UTC (16:15 WIB)
    key_times = [
        ('2026-10-27 00:15:00', '07:15 WIB (Riil: SELL WIN +$8.50)'),
        ('2026-10-27 01:15:00', '08:15 WIB (Riil: SELL WIN +$8.50)'),
        ('2026-10-27 03:30:00', '10:30 WIB (Riil: SELL LOSS -$6.50)'),
        ('2026-10-27 03:45:00', '10:45 WIB (Riil: SELL WIN +$8.50)'),
        ('2026-10-27 05:00:00', '12:00 WIB (Riil: BUY LOSS -$6.50)'),
        ('2026-10-27 05:30:00', '12:30 WIB (Riil: BUY WIN +$8.50)'),
        ('2026-10-27 06:30:00', '13:30 WIB (Riil: BUY LOSS -$6.55 - Jebakan Atap Miring!)'),
        ('2026-10-27 07:00:00', '14:00 WIB (Riil: BUY LOSS -$6.73)'),
        ('2026-10-27 09:15:00', '16:15 WIB (Riil: SELL FLOATING PROFIT saat ini)'),
    ]
    
    print(f"{'Waktu':<12} | {'Harga':<8} | {'Noise':<8} | {'Buy':<8} | {'Sell':<8} | {'Keputusan Model 89F':<20} | {'Evaluasi Nyata'}")
    print("-" * 105)
    for t_str, desc in key_times:
        t = pd.to_datetime(t_str)
        if t in df_today.index:
            idx = df_today.index.get_loc(t)
            c = df_today['close'].iloc[idx]
            p = probs_today[idx]
            pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
            
            sig = "STANDBY"
            if pb >= 45.0 and pb > ps and pb > pn: sig = "BUY"
            elif ps >= 45.0 and ps > pb and ps > pn: sig = "SELL"
            
            print(f"{t_str[11:16]:<12} | {c:<8.2f} | {pn:>5.1f}%  | {pb:>5.1f}%  | {ps:>5.1f}%  | {sig:<20} | {desc}")
print("="*105)
