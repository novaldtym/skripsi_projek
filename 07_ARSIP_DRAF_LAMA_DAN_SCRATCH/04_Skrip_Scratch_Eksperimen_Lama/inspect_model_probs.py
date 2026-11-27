import os, sys
BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
os.chdir(BASE_DIR)

import joblib, json
import pandas as pd
import numpy as np
import MetaTrader5 as mt5
import ref25_ref26_engine as eng

m = joblib.load('model_m15_pro_v27.pkl')

assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x['time'], unit='s')).set_index('time')
df_m15 = to_df(mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_M15, 0, 500))
df_h1  = to_df(mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H1,  0, 200))
df_h4  = to_df(mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H4,  0, 100))
df_dxy = to_df(mt5.copy_rates_from_pos('DXY',    mt5.TIMEFRAME_M15, 0, 500))
df_dxy_h1 = to_df(mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_H1,  0, 200))
df_dxy_h4 = to_df(mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_H4,  0, 100))
mt5.shutdown()

b_all, fcols, zb_all, zs_all, atr_all = eng.extract_ref27_ref28_features(
    df_m15, df_h1=df_h1, df_h4=df_h4,
    df_dxy=df_dxy, df_dxy_h1=df_dxy_h1, df_dxy_h4=df_dxy_h4
)

print("=== PROBABILITAS & SINYAL MODEL PADA 25 LILIN TERAKHIR ===")
for idx in b_all.index[-25:]:
    row = b_all.loc[[idx]]
    dec = m.decide_trade(row, row_idx=0)
    sig = dec['signal']
    b_pct = dec['buy_pct']
    s_pct = dec['sell_pct']
    n_pct = dec['noise_pct']
    c_px = row['close'].values[0]
    reason = dec['reason']
    print(f"{idx} | Signal: {sig:7s} | Buy: {b_pct:4.1f}% | Sell: {s_pct:4.1f}% | Noise: {n_pct:4.1f}% | Close: {c_px:.2f} | Reason: {reason[:65]}")
