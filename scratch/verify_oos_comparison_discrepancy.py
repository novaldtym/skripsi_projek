import os, sys, warnings, joblib
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.append(BASE_DIR)

import numpy as np, pandas as pd, MetaTrader5 as mt5

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
if not mt5.initialize(path=MT5_PATH):
    mt5.initialize()

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"

r_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 10000)
r_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 4000)
r_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 1500)
try: r_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 10000)
except Exception: r_dxy = None
mt5.shutdown()

df = pd.DataFrame(r_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_h1 = pd.DataFrame(r_h1); df_h1['time'] = pd.to_datetime(df_h1['time'], unit='s'); df_h1.set_index('time', inplace=True)
df_h4 = pd.DataFrame(r_h4); df_h4['time'] = pd.to_datetime(df_h4['time'], unit='s'); df_h4.set_index('time', inplace=True)
df_dxy = pd.DataFrame(r_dxy) if r_dxy is not None else None
if df_dxy is not None: df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65
df_65 = extract_65_features(df, df_h1, df_h4, df_dxy)

model_path = r"d:\SKRIPSI INFORMATIKA\model_m15_zone_integrated_50.pkl"
model = joblib.load(model_path)
print(f"Model loaded: {model_path}")

datasets = [
    ("5000 Lilin OOS (~2.5 Bulan / Ags - Okt 2026)", 5000),
    ("3555 Lilin OOS (~1.8 Bulan / Sep - Okt 2026)", 3555)
]

for label, n_bars in datasets:
    sub = df_65.iloc[-n_bars:].copy()
    probs = model.predict_proba(sub[FEATURES_65].values)
    closes = sub['close'].values
    highs = sub['high'].values
    lows = sub['low'].values
    n = len(closes)
    
    print("\n" + "="*95)
    print(f"DATASET: {label} ({n} lilin M15 dari {sub.index[0]} s/d {sub.index[-1]})")
    print("="*95)
    print(f"{'Threshold':<25} | {'Trades':<7} | {'WIN':<5} | {'LOSS':<5} | {'Win Rate':<9} | {'Rasio L/W':<10} | {'Net Profit':<12}")
    print("-"*95)
    
    print("\n>>> METODE 1: RAW MULTICLASS THRESHOLD")
    for th in [50.0, 55.0, 58.0, 60.0, 62.0, 65.0]:
        trades = []; i = 0
        while i < n - 48:
            pb, ps, pn = probs[i][1]*100, probs[i][2]*100, probs[i][0]*100
            sig = None
            if pb >= th and pb > ps and pb > pn: sig = 'BUY'
            elif ps >= th and ps > pb and ps > pn: sig = 'SELL'
            if not sig: i += 1; continue
            entry = closes[i]; res = None; pnl = 0.0; held = 0
            for s in range(1, 49):
                held = s; h, l = highs[i+s], lows[i+s]
                if sig == 'BUY':
                    if l <= entry - 6.50: res = 'LOSS'; pnl = -6.50 - 0.35; break
                    if h >= entry + 8.50: res = 'WIN'; pnl = 8.50 - 0.35; break
                else:
                    if h >= entry + 6.50: res = 'LOSS'; pnl = -6.50 - 0.35; break
                    if l <= entry - 8.50: res = 'WIN'; pnl = 8.50 - 0.35; break
            if not res:
                cx = closes[i+48]; diff = (cx - entry) if sig == 'BUY' else (entry - cx)
                pnl = diff - 0.35; res = 'WIN' if pnl > 0 else 'LOSS'; held = 48
            trades.append({'res': res, 'pnl': pnl})
            i += max(1, held)
        tdf = pd.DataFrame(trades)
        if len(tdf) == 0: continue
        w = len(tdf[tdf['res'] == 'WIN']); l = len(tdf[tdf['res'] == 'LOSS'])
        wr = (w / len(tdf)) * 100; l_ratio = l / w if w > 0 else 99.0; tot_pnl = tdf['pnl'].sum()
        print(f"Raw Multiclass {th:>4.1f}%       | {len(tdf):<7} | {w:<5} | {l:<5} | {wr:>5.1f}%   | {l_ratio:>5.2f}x      | ${tot_pnl:>+8.2f} USD")

    print("\n>>> METODE 2: DIRECTIONAL CONVICTION RATIO (Pb / (Pb + Ps))")
    for th in [58.0, 60.0, 62.0, 64.0, 66.0]:
        trades = []; i = 0
        while i < n - 48:
            pb, ps, pn = probs[i][1]*100, probs[i][2]*100, probs[i][0]*100
            d_sum = pb + ps
            if d_sum < 1e-6: i += 1; continue
            rb = pb / d_sum * 100; rs = ps / d_sum * 100
            sig = None
            if rb >= th and pb > pn: sig = 'BUY'
            elif rs >= th and ps > pn: sig = 'SELL'
            if not sig: i += 1; continue
            entry = closes[i]; res = None; pnl = 0.0; held = 0
            for s in range(1, 49):
                held = s; h, l = highs[i+s], lows[i+s]
                if sig == 'BUY':
                    if l <= entry - 6.50: res = 'LOSS'; pnl = -6.50 - 0.35; break
                    if h >= entry + 8.50: res = 'WIN'; pnl = 8.50 - 0.35; break
                else:
                    if h >= entry + 6.50: res = 'LOSS'; pnl = -6.50 - 0.35; break
                    if l <= entry - 8.50: res = 'WIN'; pnl = 8.50 - 0.35; break
            if not res:
                cx = closes[i+48]; diff = (cx - entry) if sig == 'BUY' else (entry - cx)
                pnl = diff - 0.35; res = 'WIN' if pnl > 0 else 'LOSS'; held = 48
            trades.append({'res': res, 'pnl': pnl})
            i += max(1, held)
        tdf = pd.DataFrame(trades)
        if len(tdf) == 0: continue
        w = len(tdf[tdf['res'] == 'WIN']); l = len(tdf[tdf['res'] == 'LOSS'])
        wr = (w / len(tdf)) * 100; l_ratio = l / w if w > 0 else 99.0; tot_pnl = tdf['pnl'].sum()
        hit = " 🏆 (Loss <= 0.5x Win)" if l_ratio <= 0.50 else ""
        print(f"Directional {th:>4.1f}%          | {len(tdf):<7} | {w:<5} | {l:<5} | {wr:>5.1f}%   | {l_ratio:>5.2f}x      | ${tot_pnl:>+8.2f} USD{hit}")
print("="*95)
