import sys, os, joblib, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")
import MetaTrader5 as mt5
import pandas as pd
import numpy as np

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
mt5.initialize(path=MT5_PATH)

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

import pro_73_features as p73
df_p73 = p73.extract_73_pro_features(df_m, df_1, df_4, df_x)

# Model Ref 15:
m_ref15 = joblib.load('model_m15_pro_73f_real_macro.pkl')
cols_ref15 = m_ref15.booster_.feature_name()

# Calculate true macro features
df_macro_73 = df_p73.copy()
df_macro_73['Macro_Pre_Event_Tension'] = 0.0
df_macro_73['Macro_Danger_Zone']       = 0
df_macro_73['Macro_Post_Event_Decay']  = 0.0
df_macro_73['Macro_DXY_Shock_ZScore']  = 0.0
df_macro_73['Macro_Volatility_Regime'] = 0.0

print(f"{'Time (Server)':<20} | {'Close':<8} | {'Running PRO (Mismatched Feats)':<32} | {'Action':<6} | {'True Ref 15 Macro (Correct Feats)':<32}")
print("-" * 115)

for idx in range(len(df_p73) - 25, len(df_p73) - 1):
    t = df_p73.index[idx]
    c = df_p73['close'].iloc[idx]
    
    # 1. Running PRO Bot: passed df_p73[p73.PRO_73_FEATS]
    vec_run_pro = df_p73[p73.PRO_73_FEATS].iloc[idx:idx+1]
    p_run = m_ref15.predict_proba(vec_run_pro)[0]
    pb_r, ps_r, pn_r = p_run[1]*100, p_run[2]*100, p_run[0]*100
    
    act = 'WAIT'
    if ps_r >= 54.5 and ps_r > pb_r and ps_r > pn_r: act = 'SELL'
    elif pb_r >= 54.5 and pb_r > ps_r and pb_r > pn_r: act = 'BUY'
    
    # 2. True Ref 15 Macro with proper aligned features:
    vec_true_pro = df_macro_73[cols_ref15].iloc[idx:idx+1]
    p_true = m_ref15.predict_proba(vec_true_pro)[0]
    pb_t, ps_t, pn_t = p_true[1]*100, p_true[2]*100, p_true[0]*100
    
    print(f"{str(t):<20} | {c:<8.2f} | Buy: {pb_r:4.1f}% Sell: {ps_r:4.1f}% N: {pn_r:4.1f}% | {act:<6} | Buy: {pb_t:4.1f}% Sell: {ps_t:4.1f}% N: {pn_t:4.1f}%")

