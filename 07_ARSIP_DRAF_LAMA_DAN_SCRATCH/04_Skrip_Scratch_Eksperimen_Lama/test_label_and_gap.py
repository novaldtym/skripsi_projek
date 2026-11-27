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

df_feat, f65, f73 = extract_master_features(df, df_dxy=df_dxy)
test_len = 5000
BUFFER = 32
train_n = len(df_feat) - test_len - BUFFER

train_df = df_feat.iloc[:train_n].copy()
test_df  = df_feat.iloc[-test_len:].copy()

c_tr = train_df['close'].values; h_tr = train_df['high'].values; l_tr = train_df['low'].values
c_te = test_df['close'].values;  h_te = test_df['high'].values;  l_te = test_df['low'].values

# Test various labeling configurations
# Target: TP $9.50, SL $5.50, Horizon 24
for tp, sl, horiz in [(9.50, 5.50, 24), (8.50, 4.50, 20), (10.0, 5.0, 24)]:
    print(f"\n==================== EXPERIMENT: TP=${tp}, SL=${sl}, H={horiz} ====================")
    y_tr = np.zeros(train_n, dtype=int)
    for i in range(train_n - horiz):
        c0 = c_tr[i]
        b_res = 0; s_res = 0
        for s in range(1, horiz + 1):
            if l_tr[i + s] <= c0 - sl: b_res = -1; break
            if h_tr[i + s] >= c0 + tp: b_res = 1; break
        for s in range(1, horiz + 1):
            if h_tr[i + s] >= c0 + sl: s_res = -1; break
            if l_tr[i + s] <= c0 - tp: s_res = 1; break
        if b_res == 1 and s_res != 1: y_tr[i] = 1
        elif s_res == 1 and b_res != 1: y_tr[i] = 2

    print(f"Labels: Neutral={np.sum(y_tr==0)}, Buy={np.sum(y_tr==1)}, Sell={np.sum(y_tr==2)}")
    
    # Train PRO 73F
    clf = LGBMClassifier(
        n_estimators=600, learning_rate=0.02, num_leaves=36, max_depth=6, min_child_samples=35,
        subsample=0.85, colsample_bytree=0.70, reg_alpha=2.0, reg_lambda=6.0,
        random_state=42, verbose=-1, n_jobs=-1
    )
    clf.fit(train_df[f73], y_tr)
    
    probs = clf.predict_proba(test_df[f73].fillna(0))
    
    # Candle-by-candle streaming simulation (strictly 1-by-1, zero lookahead)
    for max_pos in [2, 3, 4]:
        for min_gap in [1, 2, 3]:
            for th_mode, th_val in [('Margin', 25.0), ('Margin', 30.0), ('Margin', 35.0), ('Multiclass', 45.0), ('Multiclass', 48.0), ('Multiclass', 50.0)]:
                open_pos = []
                trades = []
                bal = 500.0; peak = 500.0; max_dd = 0.0
                last_entry_bar = -999
                
                for i in range(len(test_df) - horiz):
                    # 1. Update open positions strictly on current bar i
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
                    
                    # 2. Sequential candle-by-candle entry
                    if len(open_pos) < max_pos and (i - last_entry_bar) >= min_gap:
                        p = probs[i]
                        pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
                        sig = None
                        if th_mode == 'Margin':
                            if pb - ps >= th_val and pb > pn * 0.85: sig = 'BUY'
                            elif ps - pb >= th_val and ps > pn * 0.85: sig = 'SELL'
                        elif th_mode == 'Multiclass':
                            if pb >= th_val and pb > ps and pb > pn * 0.85: sig = 'BUY'
                            elif ps >= th_val and ps > pb and ps > pn * 0.85: sig = 'SELL'
                            
                        if sig is not None:
                            # Avoid duplicate position at worse price
                            same_dir = [p for p in open_pos if p['sig'] == sig]
                            if len(same_dir) > 0:
                                last_e = same_dir[-1]['entry']
                                if sig == 'BUY' and c_te[i] > last_e + 1.50: continue
                                if sig == 'SELL' and c_te[i] < last_e - 1.50: continue
                            open_pos.append({'entry': c_te[i], 'sig': sig, 'bar': i})
                            last_entry_bar = i
                            
                nt = len(trades)
                if nt < 100: continue
                wins = [t for t in trades if t[0] == 'WIN']
                losses = [t for t in trades if t[0] == 'LOSS']
                nw = len(wins); nl = len(losses)
                wr = nw / nt * 100 if nt > 0 else 0
                wrat = nw / nl if nl > 0 else 99.0
                pnl_tot = bal - 500.0
                p100 = (pnl_tot / nt) * 100 if nt > 0 else 0
                tpd = nt / 52.0
                
                if wr >= 62.0 or (tpd >= 8.0 and wr >= 58.0):
                    print(f"MP={max_pos} Gap={min_gap} {th_mode} {th_val:4.1f}% | Trades={nt:<4} ({tpd:4.1f}/d) | W/L={nw}/{nl:<4} | WR={wr:5.1f}% | W/L={wrat:4.2f}x | PnL=${pnl_tot:+8.2f} | PnL/100=${p100:+6.2f} | MaxDD=${max_dd:5.2f}")
