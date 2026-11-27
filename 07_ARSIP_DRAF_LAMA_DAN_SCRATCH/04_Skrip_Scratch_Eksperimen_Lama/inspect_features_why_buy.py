import sys, os
sys.path.insert(0, os.path.abspath('.'))
import MetaTrader5 as mt5
import pandas as pd
import numpy as np
import joblib
import real_macro_pipeline as rmp

if mt5.initialize():
    rates_m15 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_M15, 0, 300)
    rates_h1 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H1, 0, 100)
    rates_h4 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H4, 0, 50)
    rates_d1 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_D1, 0, 30)
    rates_dxy = mt5.copy_rates_from_pos('USDX', mt5.TIMEFRAME_M15, 0, 300)
    if rates_dxy is None or len(rates_dxy) == 0:
        rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 300)

    df_m15 = pd.DataFrame(rates_m15)
    df_h1 = pd.DataFrame(rates_h1) if rates_h1 is not None else None
    df_h4 = pd.DataFrame(rates_h4) if rates_h4 is not None else None
    df_d1 = pd.DataFrame(rates_d1) if rates_d1 is not None else None
    df_dxy = pd.DataFrame(rates_dxy) if rates_dxy is not None else None

    df_feat = rmp.extract_real_macro_features(df_m15, df_h1, df_h4, df_dxy, df_d1)
    df_feat['datetime'] = pd.to_datetime(df_feat['time'], unit='s')
    
    # Load Ref 17 & Ref 18
    clf_v17 = joblib.load('model_m15_skripsi_65f_real_macro_v17.pkl')
    clf_v18 = joblib.load('model_m15_pro_73f_real_macro_v18.pkl')
    
    sub = df_feat[(df_feat['datetime'] >= '2026-11-04 20:15:00') & (df_feat['datetime'] <= '2026-11-04 21:30:00')]
    for idx, row in sub.iterrows():
        X17 = row[rmp.FEATS_SKRIPSI_65].values.reshape(1, -1)
        probs17 = clf_v17.predict_proba(X17)[0]
        
        X18 = row[rmp.FEATS_PRO_73].values.reshape(1, -1)
        probs18 = clf_v18.predict_proba(X18)[0]
        
        print(f"\n=======================================================")
        print(f"Bar: {row['datetime']} | Open: {row['open']:.2f} | High: {row['high']:.2f} | Low: {row['low']:.2f} | Close: {row['close']:.2f}")
        print(f"Ref 17 (Skripsi) -> HOLD: {probs17[0]:.1%}, BUY: {probs17[1]:.1%}, SELL: {probs17[2]:.1%}")
        print(f"Ref 18 (PRO)     -> HOLD: {probs18[0]:.1%}, BUY: {probs18[1]:.1%}, SELL: {probs18[2]:.1%}")
        
        # Check key features
        print("Key Features for this bar:")
        for c in ['dist_high_20', 'dist_low_20', 'dist_high_50', 'dist_low_50', 'rsi_14', 'adx_14', 
                  'BOS', 'CHoCH', 'Volume_Ratio', 'atr_14', 'h1_trend', 'h4_trend', 'dxy_return_12',
                  'us10y_yield_pct', 'fvg_detected', 'liquidity_sweep_high', 'liquidity_sweep_low',
                  'upper_wick_ratio', 'lower_wick_ratio', 'body_size']:
            if c in row:
                val = row[c]
                print(f"   {c:22s}: {val}")
    mt5.shutdown()
