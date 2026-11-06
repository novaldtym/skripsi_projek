import sys, os
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")
import pandas as pd, joblib, warnings
warnings.filterwarnings('ignore')
import pro_73_features as p73
import real_macro_pipeline as rmp
from datetime import datetime
import MetaTrader5 as mt5

mt5.initialize(r'C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe')
rates_m15 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_M15, 0, 600)
rates_h1  = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H1, 0, 300)
rates_h4  = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H4, 0, 150)
rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 600)
mt5.shutdown()

def to_df(r):
    d = pd.DataFrame(r); d['dt'] = [datetime.fromtimestamp(t) for t in d['time']]; d.set_index('dt', inplace=True)
    return d

df_m = to_df(rates_m15); df_1 = to_df(rates_h1); df_4 = to_df(rates_h4); df_x = to_df(rates_dxy)
df_real_macro = rmp.extract_real_macro_features(df_m, df_1, df_4, df_x)
df_p73_old = p73.extract_73_pro_features(df_m, df_1, df_4, df_x)

m_pro_macro = joblib.load('model_m15_pro_73f_real_macro.pkl')
m_pro_old = joblib.load('model_m15_pro_73_features.pkl')

for attempt in range(5):
    try:
        df_pro = pd.read_excel('Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx')
        break
    except Exception:
        import time
        time.sleep(1)

print(f"{'No':<3} | {'Waktu Open':<16} | {'Hasil':<4} | {'Old PRO-73F Model':<28} | {'Macro Model + OldFeats':<28} | {'Macro Model + TrueFeats':<28}")
print("-" * 115)

for idx_row, r in df_pro.iterrows():
    trade_no = int(r['Trade Ke-'])
    open_t = pd.to_datetime(r['Waktu Open'])
    valid_bars = df_real_macro.index[df_real_macro.index <= open_t]
    bar_t = valid_bars[-1]
    loc_idx = df_real_macro.index.get_loc(bar_t)
    eval_idx = loc_idx - 1 if loc_idx > 0 else 0
    
    vec_old_model = df_p73_old[p73.PRO_73_FEATS].iloc[eval_idx:eval_idx+1]
    p_om = m_pro_old.predict_proba(vec_old_model)[0]
    
    p_mm = m_pro_macro.predict_proba(vec_old_model)[0]
    
    vec_true = df_real_macro[rmp.FEATS_PRO_73].iloc[eval_idx:eval_idx+1]
    p_true = m_pro_macro.predict_proba(vec_true)[0]
    
    print(f"#{trade_no:02d} | {str(open_t)[5:16]:<16} | {r['Hasil']:<4} | B:{p_om[1]*100:4.1f}% S:{p_om[2]*100:4.1f}% N:{p_om[0]*100:4.1f}% | B:{p_mm[1]*100:4.1f}% S:{p_mm[2]*100:4.1f}% N:{p_mm[0]*100:4.1f}% | B:{p_true[1]*100:4.1f}% S:{p_true[2]*100:4.1f}% N:{p_true[0]*100:4.1f}%")
