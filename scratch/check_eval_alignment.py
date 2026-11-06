import pandas as pd
import json

df_ev = pd.read_csv('Evaluasi_Skenario_Trade.csv')
with open('real_forward_testing_unified.json', 'r', encoding='utf-8') as f:
    d = json.load(f)
candles = d['candles']

for idx, row in df_ev.iterrows():
    w_open = str(row['Waktu Open'])
    ep = float(row['Harga Entry'])
    dt_wib = pd.to_datetime(w_open)
    dt_mt5 = dt_wib - pd.Timedelta(hours=7)
    dt_mt5_str = str(dt_mt5)[:16]
    
    c_match = [c for c in candles if c['time_str'] == dt_mt5_str]
    if c_match:
        c = c_match[0]
        in_range = (c['low'] <= ep <= c['high']) or (abs(c['open'] - ep) < 2.0)
        print(f"Trade #{idx+29} | WIB {w_open} -> MT5 {dt_mt5_str} | Candle O={c['open']} H={c['high']} L={c['low']} C={c['close']} | Entry={ep} (Match: {in_range})")
    else:
        # Check closest
        print(f"Trade #{idx+29} | WIB {w_open} -> MT5 {dt_mt5_str} | NO CANDLE")
