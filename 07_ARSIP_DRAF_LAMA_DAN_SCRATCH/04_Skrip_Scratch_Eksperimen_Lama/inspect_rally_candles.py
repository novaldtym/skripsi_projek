import sys, os, joblib, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")
import MetaTrader5 as mt5
import pandas as pd
import numpy as np

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
mt5.initialize(path=MT5_PATH)

from canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features

# Let's get rates up to 2026-11-04 08:00 server (14:00 WIB)
rates_m15 = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 100)
rates_h1  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1, 0, 100)
rates_h4  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4, 0, 50)
rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 100)
mt5.shutdown()

def to_df(r):
    d = pd.DataFrame(r); d['time'] = pd.to_datetime(d['time'], unit='s'); d.set_index('time', inplace=True)
    return d

df_m = to_df(rates_m15)
df_1 = to_df(rates_h1)
df_4 = to_df(rates_h4)
df_x = to_df(rates_dxy)

df_can = extract_canonical_65_features(df_m, df_1, df_4, df_x)

# Model that was running in Eksekusi_Otomatis_Trading_Bot.py:
m_running = joblib.load('model_m15_zone_integrated_50.pkl')
# Model that was SUPPOSED to run:
m_ref14 = joblib.load('model_m15_skripsi_65f_real_macro.pkl')
cols_ref14 = m_ref14.booster_.feature_name()

print(f"{'Time (Server)':<20} | {'Close':<8} | {'Running Bot (pb, ps, pn)':<30} | {'Action':<6} | {'Ref14 Macro (pb, ps, pn)':<30}")
print("-" * 110)

for idx in range(len(df_can) - 25, len(df_can) - 1):
    t = df_can.index[idx]
    c = df_can['close'].iloc[idx]
    
    vec_run = df_can[CANONICAL_65].iloc[idx:idx+1]
    p_run = m_running.predict_proba(vec_run)[0]
    pb_r, ps_r, pn_r = p_run[1]*100, p_run[2]*100, p_run[0]*100
    
    act = 'WAIT'
    if ps_r >= 54.5 and ps_r > pb_r and ps_r > pn_r: act = 'SELL'
    elif pb_r >= 54.5 and pb_r > ps_r and pb_r > pn_r: act = 'BUY'
    
    # Ref 14 features
    # Fill missing macro features with 0 for inspection
    vec_ref14 = vec_run.copy()
    for col in cols_ref14:
        if col not in vec_ref14.columns:
            vec_ref14[col] = 0.0
    vec_ref14 = vec_ref14[cols_ref14]
    p_ref14 = m_ref14.predict_proba(vec_ref14)[0]
    pb_14, ps_14, pn_14 = p_ref14[1]*100, p_ref14[2]*100, p_ref14[0]*100
    
    print(f"{str(t):<20} | {c:<8.2f} | Buy: {pb_r:4.1f}% Sell: {ps_r:4.1f}% N: {pn_r:4.1f}% | {act:<6} | Buy: {pb_14:4.1f}% Sell: {ps_14:4.1f}% N: {pn_14:4.1f}%")

