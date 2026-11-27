import os, sys
sys.path.insert(0, os.path.abspath('.'))
import MetaTrader5 as mt5, pandas as pd, numpy as np, joblib
from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65

if mt5.initialize():
    sym = 'XAUUSD' if mt5.symbol_info('XAUUSD') else 'XAUUSDm'
    r15 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 100)
    rh1 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1, 0, 100)
    rh4 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4, 0, 100)
    rd1 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_D1, 0, 50)
    try: rx = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 100)
    except: rx = None
    mt5.shutdown()
    
    df_m = pd.DataFrame(r15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
    df_1 = pd.DataFrame(rh1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
    df_4 = pd.DataFrame(rh4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
    df_d = pd.DataFrame(rd1); df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
    df_x = pd.DataFrame(rx) if rx is not None else None
    if df_x is not None: df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)
    feats = extract_65_features(df_m, df_1, df_4, df_x, df_d)
    
    t_target = pd.to_datetime('2026-10-27 06:30:00')
    if t_target in feats.index:
        row = feats.loc[t_target]
        print('=== Fitur Kunci Candle 13:30 WIB (06:30 UTC) ===')
        print(f"Close: {row['close']}, High: {row['high']}, Low: {row['low']}")
        cols = ['Dist_Support', 'Dist_Resistance', 'Swing_Range_Ratio', 'RSI_14', 'BB_Pos', 'ATR_14', 
                'Trend_H1_Bull', 'Trend_H4_Bull', 'DXY_Trend', 'Lower_Wick_Ratio', 'Upper_Wick_Ratio', 
                'Body_Ratio', 'Fibo_Pos_100', 'Volume_Ratio']
        for col in cols:
            print(f"{col:<25}: {row[col]}")
            
        m = joblib.load('model_candidate_proven_65f.pkl')
        vec = feats.loc[t_target:t_target, FEATURES_65].values
        p = m.predict_proba(vec)[0]
        print(f"\nProbabilitas: Noise={p[0]*100:.1f}%, Buy={p[1]*100:.1f}%, Sell={p[2]*100:.1f}%")
