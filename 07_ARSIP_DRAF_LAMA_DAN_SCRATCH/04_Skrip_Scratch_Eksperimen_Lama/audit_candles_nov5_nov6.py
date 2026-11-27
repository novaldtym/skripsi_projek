import MetaTrader5 as mt5
import pandas as pd
import numpy as np
import datetime
import real_macro_pipeline as rmp
from Eksekusi_Otomatis_Trading_Bot import NativeNumpyLGBMModel

mt5.initialize()

def get_df(tf, count=600):
    rates = mt5.copy_rates_from_pos('XAUUSD', tf, 0, count)
    df = pd.DataFrame(rates)
    df['time'] = pd.to_datetime(df['time'], unit='s')
    df.set_index('time', inplace=True)
    return df

df_m = get_df(mt5.TIMEFRAME_M15, 600)
df_1 = get_df(mt5.TIMEFRAME_H1, 200)
df_4 = get_df(mt5.TIMEFRAME_H4, 100)
df_d = get_df(mt5.TIMEFRAME_D1, 60)

df_feats = rmp.extract_real_macro_features(df_m, df_1, df_4, None, df_d)

df_feats['time_utc'] = df_feats.index
df_feats['time_wib'] = df_feats['time_utc'] + datetime.timedelta(hours=7)

model_skripsi = NativeNumpyLGBMModel('model_m15_skripsi_65f_real_macro_v19.npz')
model_pro = NativeNumpyLGBMModel('model_m15_pro_79f_slanted_v21.npz')

feats_65 = rmp.FEATS_SKRIPSI_65
feats_79 = rmp.FEATS_PRO_79

TOXIC_HOURS_WIB = [6, 9, 10, 13, 16, 19, 20, 21, 22]
MODERATE_HOURS_WIB = [8, 14, 17, 18]

# Filter from yesterday 18:00 WIB (2026-11-05 18:00 WIB) to now
subset = df_feats[df_feats['time_wib'] >= '2026-11-05 18:00:00'].copy()

results = []
for i in range(len(subset)):
    row = subset.iloc[i:i+1]
    t_wib = row['time_wib'].values[0]
    t_wib_dt = pd.to_datetime(t_wib)
    hr_wib = t_wib_dt.hour
    close_p = row['close'].values[0]
    
    # Skripsi
    vec_65 = row[feats_65]
    prob_s = model_skripsi.predict_proba(vec_65)[0]
    n_s, b_s, s_s = prob_s[0]*100, prob_s[1]*100, prob_s[2]*100
    pen_s = 12.0 if hr_wib in TOXIC_HOURS_WIB else (4.0 if hr_wib in MODERATE_HOURS_WIB else 0.0)
    th_s = 60.0 + pen_s
    sig_s = 'STANDBY'
    if b_s >= th_s and b_s > s_s and b_s > n_s:
        sig_s = 'BUY'
    elif s_s >= th_s and s_s > b_s and s_s > n_s:
        sig_s = 'SELL'
        
    # PRO
    vec_79 = row[feats_79]
    prob_p = model_pro.predict_proba(vec_79)[0]
    n_p, b_p, s_p = prob_p[0]*100, prob_p[1]*100, prob_p[2]*100
    th_p = 54.5
    sig_p = 'STANDBY'
    if b_p >= th_p and b_p > s_p and b_p > n_p:
        sig_p = 'BUY'
    elif s_p >= th_p and s_p > b_p and s_p > n_p:
        sig_p = 'SELL'
        
    results.append({
        'time_wib': t_wib_dt.strftime('%Y-%m-%d %H:%M'),
        'close': round(close_p, 2),
        's_sig': sig_s, 's_b': round(b_s, 1), 's_s': round(s_s, 1), 's_n': round(n_s, 1), 's_th': round(th_s, 1),
        'p_sig': sig_p, 'p_b': round(b_p, 1), 'p_s': round(s_p, 1), 'p_n': round(n_p, 1)
    })

res_df = pd.DataFrame(results)
print(f'Total M15 candles analyzed: {len(res_df)}')
print('='*100)
for idx, r in res_df.iterrows():
    s_flag = f'[{r["s_sig"]}]' if r['s_sig'] != 'STANDBY' else 'STANDBY'
    p_flag = f'[{r["p_sig"]}]' if r['p_sig'] != 'STANDBY' else 'STANDBY'
    marker = '*** SIGNAL ***' if (s_flag != 'STANDBY' or p_flag != 'STANDBY') else ''
    print(f"{r['time_wib']} | C: {r['close']} | Skripsi: {s_flag:9s} (B:{r['s_b']:4.1f}% S:{r['s_s']:4.1f}% N:{r['s_n']:4.1f}% Th:{r['s_th']}%) | PRO: {p_flag:9s} (B:{r['p_b']:4.1f}% S:{r['p_s']:4.1f}% N:{r['p_n']:4.1f}%) {marker}")

print('='*100)
mt5.shutdown()

