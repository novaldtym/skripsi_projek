import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd, MetaTrader5 as mt5

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, os.path.join(BASE_DIR, "scratch"))
from test_master_feature_refinement import extract_master_features
import joblib

# Load trained models
clf_73 = joblib.load(os.path.join(BASE_DIR, "model_m15_pro_73_features.pkl"))
clf_65 = joblib.load(os.path.join(BASE_DIR, "model_m15_canonical_65.pkl"))

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
mt5.initialize(path=MT5_PATH)
symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
n_candles = 25000
r_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, n_candles)
try: r_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, n_candles)
except: r_dxy = None
mt5.shutdown()

df = pd.DataFrame(r_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_dxy = pd.DataFrame(r_dxy) if r_dxy is not None else None
if df_dxy is not None:
    df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

df_feat, f65, f73 = extract_master_features(df, df_dxy=df_dxy)
test_len = 5000
test_df = df_feat.iloc[-test_len:].copy()

c = test_df['close'].values; h = test_df['high'].values; l = test_df['low'].values
probs_73 = clf_73.predict_proba(test_df[f73].fillna(0))
probs_65 = clf_65.predict_proba(test_df[f65].fillna(0))

print(f"Total OOS bars: {len(test_df)}")
print(f"Probabilities summary PRO 73F:")
print(f"Max Buy Prob: {probs_73[:, 1].max():.3f}, Mean: {probs_73[:, 1].mean():.3f}")
print(f"Max Sell Prob: {probs_73[:, 2].max():.3f}, Mean: {probs_73[:, 2].mean():.3f}")

# Let's inspect bar-by-bar what happens when we simulate strictly candle-by-candle
# Let's test different TP/SL structures and exit mechanics
for tp_val, sl_val in [(9.50, 5.50), (8.50, 4.50), (7.00, 3.50), (6.00, 3.00), (5.00, 2.50)]:
    print(f"\n==================== TP: ${tp_val:.2f} / SL: ${sl_val:.2f} ====================")
    # Check if we can achieve 2.0x Win/Loss ratio and how many trades
    for th in [40.0, 42.0, 45.0, 47.0, 50.0, 52.0]:
        for max_pos in [1, 2, 3]:
            open_pos = []
            trades = []
            bal = 500.0; peak = 500.0; max_dd = 0.0
            
            for i in range(len(test_df) - 24):
                # 1. Update open positions strictly on current candle i
                still_open = []
                for p in open_pos:
                    sig = p['sig']; entry = p['entry']; e_bar = p['bar']
                    res = None; pnl = 0.0
                    if sig == 'BUY':
                        if l[i] <= entry - sl_val: res = 'LOSS'; pnl = -sl_val - 0.35
                        elif h[i] >= entry + tp_val: res = 'WIN'; pnl = tp_val - 0.35
                    else:
                        if h[i] >= entry + sl_val: res = 'LOSS'; pnl = -sl_val - 0.35
                        elif l[i] <= entry - tp_val: res = 'WIN'; pnl = tp_val - 0.35
                        
                    if res is None and (i - e_bar) >= 24:
                        diff = (c[i] - entry) if sig == 'BUY' else (entry - c[i])
                        pnl = diff - 0.35
                        res = 'WIN' if pnl >= 1.50 else ('LOSS' if pnl <= -1.50 else 'BEP')
                        
                    if res is not None:
                        bal += pnl
                        if bal > peak: peak = bal
                        if peak - bal > max_dd: max_dd = peak - bal
                        trades.append((res, pnl))
                    else:
                        still_open.append(p)
                open_pos = still_open
                
                # 2. Check for entry at candle i
                if len(open_pos) < max_pos:
                    pr = probs_73[i]
                    pn, pb, ps = pr[0]*100, pr[1]*100, pr[2]*100
                    sig = None
                    if pb >= th and pb > ps and pb > pn * 0.90: sig = 'BUY'
                    elif ps >= th and ps > pb and ps > pn * 0.90: sig = 'SELL'
                    
                    if sig is not None:
                        open_pos.append({'entry': c[i], 'sig': sig, 'bar': i})
                        
            nt = len(trades)
            if nt < 50: continue
            wins = [t for t in trades if t[0] == 'WIN']
            losses = [t for t in trades if t[0] == 'LOSS']
            nw = len(wins); nl = len(losses)
            wr = nw / nt * 100 if nt > 0 else 0
            wrat = nw / nl if nl > 0 else 99.0
            pnl_tot = bal - 500.0
            p100 = (pnl_tot / nt) * 100 if nt > 0 else 0
            tpd = nt / 52.0
            
            if wr >= 60.0 or (tpd >= 8.0 and wr >= 55.0):
                print(f"TH={th:4.1f}% MP={max_pos} | Trades={nt:<4} ({tpd:4.1f}/d) | W/L={nw}/{nl:<4} | WR={wr:5.1f}% | Win/Loss={wrat:4.2f}x | PnL=${pnl_tot:+8.2f} | PnL/100=${p100:+6.2f} | MaxDD=${max_dd:5.2f}")
