import sys, os
sys.path.insert(0, 'd:/SKRIPSI INFORMATIKA')
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import pandas as pd, numpy as np, MetaTrader5 as mt5
from lightgbm import LGBMClassifier
from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65

if not mt5.initialize(): sys.exit(1)
sym = 'XAUUSD' if mt5.symbol_info('XAUUSD') else 'XAUUSDm'
rates_m15 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 25000)
rates_h1 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1, 0, 8000)
rates_h4 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4, 0, 2500)
rates_d1 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_D1, 0, 600)
rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 25000)
mt5.shutdown()

df_m = pd.DataFrame(rates_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(rates_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(rates_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_d = pd.DataFrame(rates_d1); df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
df_x = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_x is not None: df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

df_feats = extract_65_features(df_m, df_1, df_4, df_x, df_d)
c, h, l = df_feats['close'].values, df_feats['high'].values, df_feats['low'].values
n = len(df_feats); y = np.zeros(n, dtype=int)
for i in range(n - 6):
    for step in range(1, 7):
        hi, lo = h[i+step] - c[i], c[i] - l[i+step]
        if hi >= 8.50 and lo < 6.50: y[i] = 1; break
        elif lo >= 8.50 and hi < 6.50: y[i] = 2; break
        elif hi >= 6.50 and lo >= 6.50: break

train_end = n - 5000 - 32
model3 = LGBMClassifier(n_estimators=150, learning_rate=0.03, max_depth=5, min_child_samples=75, colsample_bytree=0.7, subsample=0.8, reg_alpha=2.0, reg_lambda=10.0, random_state=42, verbosity=-1)
model3.fit(df_feats[FEATURES_65].iloc[:train_end], y[:train_end])

df_trades = pd.read_excel('Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx', sheet_name='Trade Log Skripsi 65F (v5.2)')
for t in [5, 6, 8, 13, 19, 24, 28, 29]:
    sub = df_trades[df_trades['Trade Ke-'] == t]
    if len(sub) == 0: continue
    r = sub.iloc[0]
    t_open = pd.to_datetime(r['Waktu Open'])
    cand_t = (t_open - pd.Timedelta(hours=7) - pd.Timedelta(seconds=1)).floor('15min')
    if cand_t in df_feats.index:
        idx_loc = df_feats.index.get_loc(cand_t)
        probs = model3.predict_proba(df_feats[FEATURES_65].iloc[idx_loc:idx_loc+1])[0]
        orig_t = r['Tipe']
        orig_h = r['Hasil']
        print(f"Trade #{t:02d}: Waktu={t_open} | Orig={orig_t} ({orig_h}) | P_Neut={probs[0]*100:.1f}%, P_Buy={probs[1]*100:.1f}%, P_Sell={probs[2]*100:.1f}%")
