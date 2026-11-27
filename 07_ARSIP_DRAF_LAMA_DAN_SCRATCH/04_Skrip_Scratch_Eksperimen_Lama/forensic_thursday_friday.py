import sys
import os

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import MetaTrader5 as mt5
import pandas as pd
import numpy as np
import datetime
import real_macro_pipeline as rmp

def analyze_candles():
    if not mt5.initialize():
        print("MT5 failed")
        return

    sym = 'XAUUSD' if mt5.symbol_info('XAUUSD') else 'XAUUSDm'
    
    # Ambil data M15, H1, H4, D1, DXY dari 4 Nov s/d 7 Nov
    rates_m15 = mt5.copy_rates_range(sym, mt5.TIMEFRAME_M15, datetime.datetime(2026, 11, 3, 0, 0), datetime.datetime(2026, 11, 7, 4, 0))
    rates_h1  = mt5.copy_rates_range(sym, mt5.TIMEFRAME_H1,  datetime.datetime(2026, 10, 20, 0, 0), datetime.datetime(2026, 11, 7, 4, 0))
    rates_h4  = mt5.copy_rates_range(sym, mt5.TIMEFRAME_H4,  datetime.datetime(2026, 9, 1, 0, 0), datetime.datetime(2026, 11, 7, 4, 0))
    rates_d1  = mt5.copy_rates_range(sym, mt5.TIMEFRAME_D1,  datetime.datetime(2026, 5, 1, 0, 0), datetime.datetime(2026, 11, 7, 4, 0))
    try:
        rates_dxy = mt5.copy_rates_range('DXY', mt5.TIMEFRAME_M15, datetime.datetime(2026, 10, 20, 0, 0), datetime.datetime(2026, 11, 7, 4, 0))
    except Exception:
        rates_dxy = None

    mt5.shutdown()

    df_m = pd.DataFrame(rates_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
    df_1 = pd.DataFrame(rates_h1);  df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
    df_4 = pd.DataFrame(rates_h4);  df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
    df_d = pd.DataFrame(rates_d1);  df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
    df_x = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
    if df_x is not None: df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

    print("Extracting features...")
    df_feats = rmp.extract_real_macro_features(df_m, df_1, df_4, df_x, df_d)

    # Load Model Ref 19 (65F) and Ref 20 (73F)
    # Ref 19
    from Eksekusi_Otomatis_Trading_Bot import NativeNumpyLGBMModel
    m19_path = os.path.join(BASE_DIR, "model_m15_skripsi_65f_real_macro_v19.npz")
    m19 = NativeNumpyLGBMModel(m19_path)

    # Filter to Nov 5 and Nov 6
    sub_df = df_feats[(df_feats.index >= '2026-11-05 00:00:00') & (df_feats.index <= '2026-11-07 00:00:00')].copy()
    print(f"Candles to inspect: {len(sub_df)}")

    X_19 = sub_df[rmp.FEATS_SKRIPSI_65].values
    probs_19 = m19.predict_proba(pd.DataFrame(X_19, columns=rmp.FEATS_SKRIPSI_65))

    sub_df['p_noise_19'] = probs_19[:, 0] * 100.0
    sub_df['p_buy_19']   = probs_19[:, 1] * 100.0
    sub_df['p_sell_19']  = probs_19[:, 2] * 100.0

    print("\n--- RINGKASAN REF 19 (SKRIPSI 65F) PADA KAMIS (5 NOV) vs JUMAT (6 NOV) ---")
    d5 = sub_df[sub_df.index.day == 5]
    d6 = sub_df[sub_df.index.day == 6]

    print(f"Kamis 5 Nov: Total Candle = {len(d5)}")
    print(f"  Rata-rata Noise: {d5['p_noise_19'].mean():.1f}%")
    print(f"  Rata-rata Prob Buy: {d5['p_buy_19'].mean():.1f}%")
    print(f"  Rata-rata Prob Sell: {d5['p_sell_19'].mean():.1f}%")
    print(f"  Candle lolos Th >= 54.5%: {len(d5[(d5['p_buy_19'] >= 54.5) | (d5['p_sell_19'] >= 54.5)])}")
    print(f"  Candle lolos Th >= 60.0%: {len(d5[(d5['p_buy_19'] >= 60.0) | (d5['p_sell_19'] >= 60.0)])}")

    print(f"\nJumat 6 Nov: Total Candle = {len(d6)}")
    print(f"  Rata-rata Noise: {d6['p_noise_19'].mean():.1f}%")
    print(f"  Rata-rata Prob Buy: {d6['p_buy_19'].mean():.1f}%")
    print(f"  Rata-rata Prob Sell: {d6['p_sell_19'].mean():.1f}%")
    print(f"  Candle lolos Th >= 54.5%: {len(d6[(d6['p_buy_19'] >= 54.5) | (d6['p_sell_19'] >= 54.5)])}")
    print(f"  Candle lolos Th >= 60.0%: {len(d6[(d6['p_buy_19'] >= 60.0) | (d6['p_sell_19'] >= 60.0)])}")

    # Cek candle Jumat yang lolos threshold
    print("\nDetail Candle Jumat yang lolos threshold:")
    cand_jumat = d6[(d6['p_buy_19'] >= 54.5) | (d6['p_sell_19'] >= 54.5)]
    for idx, row in cand_jumat.iterrows():
        print(f"  {idx} | Close: {row['close']:.2f} | Buy: {row['p_buy_19']:.1f}% | Sell: {row['p_sell_19']:.1f}% | Noise: {row['p_noise_19']:.1f}%")

if __name__ == '__main__':
    analyze_candles()
