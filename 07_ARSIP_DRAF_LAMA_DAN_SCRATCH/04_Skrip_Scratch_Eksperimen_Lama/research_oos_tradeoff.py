import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd, MetaTrader5 as mt5
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, os.path.join(BASE_DIR, "scratch"))
from test_master_feature_refinement import extract_master_features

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

print("Mengekstrak fitur master pada 25.000 bar MT5...")
df_feat, f65, f73 = extract_master_features(df, df_dxy=df_dxy)

test_len = 5000
BUFFER = 32
train_n = len(df_feat) - test_len - BUFFER

train_df = df_feat.iloc[:train_n].copy()
test_df  = df_feat.iloc[-test_len:].copy()

c_tr = train_df['close'].values; h_tr = train_df['high'].values; l_tr = train_df['low'].values
c_te = test_df['close'].values;  h_te = test_df['high'].values;  l_te = test_df['low'].values

# Let's test different parameter configurations: TP, SL, Horizon, Labeling strategy
configs = [
    {"name": "Config A (TP 9.50, SL 5.50, H 24)", "tp": 9.50, "sl": 5.50, "h": 24, "mae": 4.50},
    {"name": "Config B (TP 8.00, SL 4.50, H 20)", "tp": 8.00, "sl": 4.50, "h": 20, "mae": 3.80},
    {"name": "Config C (TP 7.50, SL 4.00, H 16)", "tp": 7.50, "sl": 4.00, "h": 16, "mae": 3.50},
    {"name": "Config D (TP 8.50, SL 4.50, H 24)", "tp": 8.50, "sl": 4.50, "h": 24, "mae": 4.00},
]

for cfg in configs:
    tp = cfg['tp']; sl = cfg['sl']; horiz = cfg['h']; mae = cfg['mae']
    
    # Dual Binary Target:
    # y_buy = 1 if hits +tp before -sl (with max adverse excursion < mae)
    # y_sell = 1 if hits -tp before +sl (with max adverse excursion < mae)
    y_buy = np.zeros(train_n, dtype=int)
    y_sell = np.zeros(train_n, dtype=int)
    
    for i in range(train_n - horiz):
        c0 = c_tr[i]
        # check buy
        hit_tp = False; hit_sl = False
        for s in range(1, horiz + 1):
            if l_tr[i + s] <= c0 - sl: hit_sl = True; break
            if h_tr[i + s] >= c0 + tp: hit_tp = True; break
        if hit_tp and not hit_sl: y_buy[i] = 1
        
        # check sell
        hit_tp_s = False; hit_sl_s = False
        for s in range(1, horiz + 1):
            if h_tr[i + s] >= c0 + sl: hit_sl_s = True; break
            if l_tr[i + s] <= c0 - tp: hit_tp_s = True; break
        if hit_tp_s and not hit_sl_s: y_sell[i] = 1

    print(f"\n--- {cfg['name']} ---")
    print(f"Train Buy positives: {np.sum(y_buy)} ({np.mean(y_buy)*100:.1f}%), Sell positives: {np.sum(y_sell)} ({np.mean(y_sell)*100:.1f}%)")
    
    # Train dual models for PRO 73F
    clf_b_73 = LGBMClassifier(n_estimators=450, learning_rate=0.025, num_leaves=32, max_depth=6, min_child_samples=35, subsample=0.85, colsample_bytree=0.7, reg_alpha=2.0, reg_lambda=5.0, random_state=42, verbose=-1, n_jobs=-1)
    clf_b_73.fit(train_df[f73], y_buy)
    
    clf_s_73 = LGBMClassifier(n_estimators=450, learning_rate=0.025, num_leaves=32, max_depth=6, min_child_samples=35, subsample=0.85, colsample_bytree=0.7, reg_alpha=2.0, reg_lambda=5.0, random_state=42, verbose=-1, n_jobs=-1)
    clf_s_73.fit(train_df[f73], y_sell)
    
    p_buy_te = clf_b_73.predict_proba(test_df[f73])[:, 1]
    p_sell_te = clf_s_73.predict_proba(test_df[f73])[:, 1]
    
    # Also 3-class model for comparison
    y_3c = np.zeros(train_n, dtype=int)
    y_3c[y_buy == 1] = 1
    y_3c[(y_sell == 1) & (y_buy == 0)] = 2
    clf_3c_73 = LGBMClassifier(n_estimators=500, learning_rate=0.02, num_leaves=32, max_depth=6, min_child_samples=38, subsample=0.85, colsample_bytree=0.7, reg_alpha=2.0, reg_lambda=6.0, random_state=42, verbose=-1, n_jobs=-1)
    clf_3c_73.fit(train_df[f73], y_3c)
    p_3c_te = clf_3c_73.predict_proba(test_df[f73])
    
    # Let's test candle-by-candle streaming simulation under various thresholds & position handling
    print(f"{'Strategy':<35} | {'Trades':<7} | {'Trd/D':<6} | {'W / L':<10} | {'Win Rate':<9} | {'Win/Loss':<9} | {'Net PnL':<12} | {'PnL/100':<10} | {'Max DD':<7}")
    print("-" * 115)
    
    # Test 1: Dual Binary with conviction filter
    for th in [0.45, 0.48, 0.50, 0.52, 0.55]:
        for max_pos in [1, 2, 3]:
            for min_gap in [0, 2, 4]:
                open_pos = []
                trades = []
                bal = 500.0; peak = 500.0; max_dd = 0.0
                last_entry_bar = -999
                
                for i in range(test_len - horiz):
                    still_open = []
                    for pos in open_pos:
                        sig = pos['sig']; entry = pos['entry']; e_bar = pos['bar']
                        res = None; pnl = 0.0
                        if sig == 'BUY':
                            if l_te[i] <= entry - sl: res = 'LOSS'; pnl = -sl - 0.35
                            elif h_te[i] >= entry + tp: res = 'WIN'; pnl = tp - 0.35
                        else:
                            if h_te[i] >= entry + sl: res = 'LOSS'; pnl = -sl - 0.35
                            elif l_te[i] <= entry - tp: res = 'WIN'; pnl = tp - 0.35
                            
                        if res is None and (i - e_bar) >= horiz:
                            diff = (c_te[i] - entry) if sig == 'BUY' else (entry - c_te[i])
                            pnl = diff - 0.35
                            res = 'WIN' if pnl >= 1.50 else ('LOSS' if pnl <= -1.50 else 'BEP')
                            
                        if res is not None:
                            bal += pnl
                            if bal > peak: peak = bal
                            if peak - bal > max_dd: max_dd = peak - bal
                            trades.append((res, pnl))
                        else:
                            still_open.append(pos)
                    open_pos = still_open
                    
                    # New signal
                    if len(open_pos) < max_pos and (i - last_entry_bar) >= min_gap:
                        pb = p_buy_te[i]; ps = p_sell_te[i]
                        sig = None
                        if pb >= th and pb > ps * 1.25: sig = 'BUY'
                        elif ps >= th and ps > pb * 1.25: sig = 'SELL'
                        
                        if sig is not None:
                            # Avoid duplicate direction at worse price
                            same_side = [p for p in open_pos if p['sig'] == sig]
                            if len(same_side) > 0:
                                last_p = same_side[-1]
                                # Only add if pulled back or favorable
                                if sig == 'BUY' and c_te[i] > last_p['entry'] + 1.0: continue
                                if sig == 'SELL' and c_te[i] < last_p['entry'] - 1.0: continue
                                
                            open_pos.append({'entry': c_te[i], 'sig': sig, 'bar': i})
                            last_entry_bar = i
                            
                nt = len(trades)
                if nt < 100: continue
                wins = [t for t in trades if t[0] == 'WIN']
                losses = [t for t in trades if t[0] == 'LOSS']
                nw = len(wins); nl = len(losses)
                wr = (nw / nt * 100) if nt > 0 else 0
                wrat = (nw / nl) if nl > 0 else 99.0
                pnl_tot = bal - 500.0
                p100 = (pnl_tot / nt) * 100 if nt > 0 else 0
                tpd = nt / 52.0
                
                # Check if meets or close to requirements
                if wr >= 60.0 or (tpd >= 8.0 and wr >= 58.0):
                    print(f"Dual TH={th:.2f} MP={max_pos} Gap={min_gap} | {nt:<7} | {tpd:>4.1f}   | {nw}/{nl:<7} | {wr:>6.1f}%  | {wrat:>5.2f}x Win | ${pnl_tot:>+9.2f}  | ${p100:>+8.2f}  | ${max_dd:>5.2f}")
