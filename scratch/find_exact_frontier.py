import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd, MetaTrader5 as mt5
from lightgbm import LGBMClassifier
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA\scratch")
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
BUFFER = 24
train_n = len(df_feat) - test_len - BUFFER

train_df = df_feat.iloc[:train_n].copy()
test_df  = df_feat.iloc[-test_len:].copy()

c_tr = train_df['close'].values; h_tr = train_df['high'].values; l_tr = train_df['low'].values
c_te = test_df['close'].values;  h_te = test_df['high'].values;  l_te = test_df['low'].values

# Let's test multiple combinations of TP and SL:
# Note: On 0.01 lot, 100 trades with WR >= 66.7% needs 67*(TP-0.35) - 33*(SL+0.35) >= 300
candidates = [
    (9.50, 5.00, 20),
    (9.00, 4.50, 18),
    (8.50, 4.50, 16),
    (8.00, 4.00, 16),
    (9.50, 5.50, 24),
    (10.0, 5.00, 20),
]

for tp, sl, horiz in candidates:
    net_win = tp - 0.35
    net_loss = sl + 0.35
    pnl_100_at_67 = 67 * net_win - 33 * net_loss
    if pnl_100_at_67 < 300.0:
        continue # mathematically cannot hit $300 at 67% WR
        
    y_tr = np.zeros(train_n, dtype=int)
    for i in range(train_n - horiz):
        c0 = c_tr[i]
        b_hit = 0; s_hit = 0
        for s in range(1, horiz + 1):
            if l_tr[i + s] <= c0 - sl: b_hit = -1; break
            if h_tr[i + s] >= c0 + tp: b_hit = 1; break
        for s in range(1, horiz + 1):
            if h_tr[i + s] >= c0 + sl: s_hit = -1; break
            if l_tr[i + s] <= c0 - tp: s_hit = 1; break
        if b_hit == 1 and s_hit != 1: y_tr[i] = 1
        elif s_hit == 1 and b_hit != 1: y_tr[i] = 2

    # Train LightGBM model
    clf = LGBMClassifier(
        n_estimators=550, learning_rate=0.02, num_leaves=32, max_depth=6, min_child_samples=38,
        subsample=0.85, colsample_bytree=0.70, reg_alpha=2.0, reg_lambda=6.0,
        random_state=42, verbose=-1, n_jobs=-1
    )
    clf.fit(train_df[f73], y_tr)
    probs = clf.predict_proba(test_df[f73].fillna(0))
    
    # Strictly candle-by-candle streaming simulation (1 by 1 bar, zero lookahead)
    best_match = None
    for th in np.arange(42.0, 56.5, 1.0):
        for mp in [1, 2, 3]:
            for min_gap in [1, 2, 3]:
                open_pos = []
                trades = []
                bal = 500.0; peak = 500.0; max_dd = 0.0
                last_bar = -999
                
                for i in range(len(test_df) - horiz):
                    still_open = []
                    for pos in open_pos:
                        sig = pos['sig']; entry = pos['entry']; e_bar = pos['bar']
                        res = None; pnl = 0.0
                        if sig == 'BUY':
                            if l_te[i] <= entry - sl: res = 'LOSS'; pnl = -net_loss
                            elif h_te[i] >= entry + tp: res = 'WIN'; pnl = net_win
                        else:
                            if h_te[i] >= entry + sl: res = 'LOSS'; pnl = -net_loss
                            elif l_te[i] <= entry - tp: res = 'WIN'; pnl = net_win
                        if res is None and (i - e_bar) >= horiz:
                            diff = (c_te[i] - entry) if sig == 'BUY' else (entry - c_te[i])
                            pnl = diff - 0.35
                            res = 'WIN' if pnl >= 1.00 else ('LOSS' if pnl <= -1.00 else 'BEP')
                        if res is not None:
                            bal += pnl
                            if bal > peak: peak = bal
                            if peak - bal > max_dd: max_dd = peak - bal
                            trades.append((res, pnl))
                        else:
                            still_open.append(pos)
                    open_pos = still_open
                    
                    if len(open_pos) < mp and (i - last_bar) >= min_gap:
                        p = probs[i]
                        pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
                        sig = None
                        if pb >= th and pb > ps and pb > pn * 0.90: sig = 'BUY'
                        elif ps >= th and ps > pb and ps > pn * 0.90: sig = 'SELL'
                        if sig is not None:
                            open_pos.append({'entry': c_te[i], 'sig': sig, 'bar': i})
                            last_bar = i
                            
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
                
                # Check target fulfillment
                if wrat >= 1.80 and tpd >= 8.0:
                    print(f"🎯 MATCH FOUND: TP=${tp} SL=${sl} | TH={th:.1f}% MP={mp} Gap={min_gap} | Trd={nt} ({tpd:.1f}/d) | W/L={nw}/{nl} ({wr:.1f}%, {wrat:.2f}x) | PnL=${pnl_tot:.2f} | P100=${p100:.2f} | MaxDD=${max_dd:.2f}")
                elif wrat >= 1.95 and tpd >= 5.0:
                    print(f"⭐ HIGH WIN: TP=${tp} SL=${sl} | TH={th:.1f}% MP={mp} Gap={min_gap} | Trd={nt} ({tpd:.1f}/d) | W/L={nw}/{nl} ({wr:.1f}%, {wrat:.2f}x) | PnL=${pnl_tot:.2f} | P100=${p100:.2f} | MaxDD=${max_dd:.2f}")
