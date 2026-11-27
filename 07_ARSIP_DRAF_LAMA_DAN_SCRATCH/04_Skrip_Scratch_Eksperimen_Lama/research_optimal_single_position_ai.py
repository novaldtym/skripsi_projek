import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd, MetaTrader5 as mt5
from lightgbm import LGBMClassifier
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA\scratch")
from test_master_feature_refinement import extract_master_features

# 1. Fetch 25,000 bars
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

# Add session features (London, NY, Asian)
hour_tr = train_df.index.hour.values
hour_te = test_df.index.hour.values

print("="*120)
print("RESEARCH: OPTIMIZING PURE SINGLE POSITION (max_pos = 1) ON 5,000 MT5 OOS CANDLES")
print("="*120)

# Test various RRR and Triple Barrier setups
experiments = [
    # (TP, SL, Horizon, name)
    (5.00, 2.50, 8, "Fast Scalp 5.0/2.5 (2:1)"),
    (6.00, 3.00, 10, "Scalp 6.0/3.0 (2:1)"),
    (7.00, 3.50, 12, "Intraday 7.0/3.5 (2:1)"),
    (8.00, 4.00, 14, "Intraday 8.0/4.0 (2:1)"),
    (9.00, 4.50, 16, "Swing-Day 9.0/4.5 (2:1)"),
    (10.00, 5.00, 18, "Swing-Day 10.0/5.0 (2:1)"),
    # Asymmetric favorable win rate
    (5.00, 3.50, 10, "High-WR Scalp 5.0/3.5 (1.43:1)"),
    (6.00, 4.00, 12, "High-WR Scalp 6.0/4.0 (1.5:1)"),
    (7.00, 4.50, 14, "High-WR Scalp 7.0/4.5 (1.55:1)"),
]

for tp, sl, horiz, label in experiments:
    # 1. Labeling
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

    # Train model
    clf = LGBMClassifier(n_estimators=450, learning_rate=0.03, num_leaves=32, max_depth=5, 
                         min_child_samples=40, subsample=0.85, colsample_bytree=0.75, 
                         reg_alpha=2.0, reg_lambda=5.0, random_state=42, verbose=-1, n_jobs=-1)
    clf.fit(train_df[f73], y_tr)
    probs = clf.predict_proba(test_df[f73].fillna(0))

    # Evaluate at multiple margin thresholds
    for margin_th in [15.0, 20.0, 25.0, 30.0, 35.0, 40.0]:
        act_bar = -1
        trades = []
        bal = 500.0; peak = 500.0; max_dd = 0.0

        for i in range(len(test_df) - horiz):
            if i <= act_bar:
                continue # STRICTLY max_pos = 1

            p = probs[i]
            pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
            diff = abs(pb - ps)
            
            sig = None
            if diff >= margin_th:
                if pb > ps and pb > pn * 0.85: sig = 'BUY'
                elif ps > pb and ps > pn * 0.85: sig = 'SELL'

            if sig is None:
                continue

            entry = c_te[i]
            res = None; pnl = 0.0

            for s in range(1, horiz + 1):
                ci = i + s
                if sig == 'BUY':
                    if l_te[ci] <= entry - sl: res = 'LOSS'; pnl = -sl - 0.35; act_bar = ci; break
                    if h_te[ci] >= entry + tp: res = 'WIN'; pnl = tp - 0.35; act_bar = ci; break
                else:
                    if h_te[ci] >= entry + sl: res = 'LOSS'; pnl = -sl - 0.35; act_bar = ci; break
                    if l_te[ci] <= entry - tp: res = 'WIN'; pnl = tp - 0.35; act_bar = ci; break

            if res is None:
                cx = c_te[i + horiz]
                diff_p = (cx - entry) if sig == 'BUY' else (entry - cx)
                pnl = diff_p - 0.35
                res = 'WIN' if pnl >= 1.00 else ('LOSS' if pnl <= -1.00 else 'BEP')
                act_bar = i + horiz

            bal += pnl
            if bal > peak: peak = bal
            if peak - bal > max_dd: max_dd = peak - bal
            trades.append((res, pnl))

        nt = len(trades)
        if nt < 40: continue
        wins = [t for t in trades if t[0] == 'WIN']
        losses = [t for t in trades if t[0] == 'LOSS']
        nw = len(wins); nl = len(losses)
        wr = nw / nt * 100 if nt > 0 else 0
        wrat = nw / nl if nl > 0 else 99.0
        tot_win = sum(t[1] for t in wins)
        tot_loss = abs(sum(t[1] for t in losses))
        pf = tot_win / tot_loss if tot_loss > 0 else 99.0
        pnl_tot = bal - 500.0
        p100 = (pnl_tot / nt) * 100 if nt > 0 else 0
        tpd = nt / 52.0

        if wr >= 55.0 or wrat >= 1.5:
            flag = "⭐" if (wr >= 66.7 and wrat >= 2.0) else ("✨" if wr >= 60.0 else "")
            print(f"{label:<30} | Margin={margin_th:4.1f}% | Trd={nt:4} ({tpd:4.1f}/d) | W/L={nw:3}/{nl:3} | WR={wr:5.1f}% | W/L={wrat:4.2f}x | PF={pf:4.2f} | PnL=${pnl_tot:+8.2f} | P100=${p100:+6.2f} | MaxDD=${max_dd:5.2f} {flag}")
