import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
df = pd.read_parquet(os.path.join(BASE_DIR, "scratch", "cached_features_all.parquet"))

test_len = 5000
BUFFER = 32
train_n = len(df) - test_len - BUFFER

train_df = df.iloc[:train_n].copy()
test_df  = df.iloc[-test_len:].copy()

FEATS_65 = [
    'Body_Ratio', 'Lower_Wick_Ratio', 'Upper_Wick_Ratio', 'FVG_Bull', 'FVG_Bear',
    'Dist_Support', 'Dist_Resistance', 'Swing_Range_Ratio', 'Volume_Ratio',
    'Liquidity_Sweep_High', 'Liquidity_Sweep_Low', 'Reversal_Pinbar_Bull', 'Reversal_Pinbar_Bear',
    'RSI_14', 'BB_Bandwidth', 'BB_Pos', 'XAU_Return_1', 'ATR_14', 'ADX_14',
    'DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return',
    'DXY_Dist_Resistance', 'DXY_Dist_Support', 'DXY_At_Demand_POI', 'DXY_RSI_14',
    'Trend_H1_Bull', 'Trend_H1_Strong', 'H1_Dist_EMA50', 'Trend_H4_Bull',
    'Bull_Ribbon_M15', 'Bear_Ribbon_M15', 'Overextension_EMA9',
    'Session_Asia', 'Session_London', 'Session_NY',
    'Hour_Sin', 'Hour_Cos', 'Day_Sin', 'Day_Cos',
    'XAU_Return_3', 'XAU_Return_5', 'XAU_Return_10', 'Volume_Ratio_5', 'Volume_Surge_2x',
    'Candle_Speed_1', 'Volatility_Burst_3', 'Range_24H_Ratio', 'Dist_24H_High', 'Dist_24H_Low',
    'Weekly_Range_Pos', 'ATR_Compression_Ratio'
][:65]

FEATS_73 = FEATS_65 + [
    'Sweep_Asia_High', 'Sweep_Asia_Low', 'Dist_Asia_High', 'Dist_Asia_Low',
    'Slope_Upper_Channel', 'Slope_Lower_Channel', 'Channel_Width_Ratio',
    'Slanted_Breakout_Bull', 'Slanted_Breakout_Bear'
]

# Labels Kanonikal
y_tr = np.zeros(train_n, dtype=int)
c_tr = train_df['close'].values; h_tr = train_df['high'].values; l_tr = train_df['low'].values
for i in range(train_n - 32):
    c0 = c_tr[i]
    b_hit = 0; s_hit = 0
    for s in range(1, 33):
        if l_tr[i + s] <= c0 - 6.50: b_hit = -1; break
        if h_tr[i + s] >= c0 + 8.50: b_hit = 1; break
    for s in range(1, 33):
        if h_tr[i + s] >= c0 + 6.50: s_hit = -1; break
        if l_tr[i + s] <= c0 - 8.50: s_hit = 1; break
    if b_hit == 1 and s_hit != 1: y_tr[i] = 1
    elif s_hit == 1 and b_hit != 1: y_tr[i] = 2
    else: y_tr[i] = 0

clf73 = LGBMClassifier(n_estimators=550, learning_rate=0.02, num_leaves=32, max_depth=6, min_child_samples=45, reg_alpha=2.5, reg_lambda=8.0, random_state=42, verbose=-1, n_jobs=-1)
clf73.fit(train_df[FEATS_73].fillna(0).values, y_tr)

# Test on MT5
c_te = test_df['close'].values; h_te = test_df['high'].values; l_te = test_df['low'].values
probs = clf73.predict_proba(test_df[FEATS_73].fillna(0).values)

print(f"{'Mode':<12} | {'Thresh':<7} | {'Trades':<7} | {'Trd/D':<6} | {'W / L':<10} | {'Win Rate':<9} | {'Win/Loss':<9} | {'PF':<6} | {'Net PnL':<12} | {'PnL/100':<10} | {'Max DD':<7}")
print("-" * 120)

for mode in ['Multiclass', 'Margin', 'Directional']:
    thresh_list = np.arange(48.0, 64.0, 2.0) if mode != 'Margin' else np.arange(15.0, 36.0, 5.0)
    for th in thresh_list:
        act = -1; trades = []; bal = 500.0; peak = 500.0; max_dd = 0.0
        for i in range(len(c_te) - 32):
            if i <= act: continue
            p = probs[i]
            pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
            sig = None
            if mode == 'Multiclass':
                if pb >= th and pb > ps and pb > pn: sig = 'BUY'
                elif ps >= th and ps > pb and ps > pn: sig = 'SELL'
            elif mode == 'Margin':
                if pb - ps >= th and pb > pn: sig = 'BUY'
                elif ps - pb >= th and ps > pn: sig = 'SELL'
            elif mode == 'Directional':
                dsum = pb + ps
                if dsum >= 1e-6:
                    rb = pb / dsum * 100; rs = ps / dsum * 100
                    if rb >= th and pb > pn: sig = 'BUY'
                    elif rs >= th and ps > pn: sig = 'SELL'
            if sig is None: continue

            entry = c_te[i]; res = None; pnl = 0.0
            for s in range(1, 33):
                ci = i + s
                if sig == 'BUY':
                    if l_te[ci] <= entry - 6.50: res = 'LOSS'; pnl = -6.50 - 0.35; act = ci; break
                    if h_te[ci] >= entry + 8.50: res = 'WIN'; pnl = 8.50 - 0.35; act = ci; break
                else:
                    if h_te[ci] >= entry + 6.50: res = 'LOSS'; pnl = -6.50 - 0.35; act = ci; break
                    if l_te[ci] <= entry - 8.50: res = 'WIN'; pnl = 8.50 - 0.35; act = ci; break
            if res is None:
                cx = c_te[i + 32]
                raw = (cx - entry) if sig == 'BUY' else (entry - cx)
                pnl = raw - 0.35
                res = 'WIN' if pnl >= 1.50 else ('LOSS' if pnl <= -1.50 else 'BEP')
                act = i + 32

            bal += pnl
            if bal > peak: peak = bal
            dd = peak - bal
            if dd > max_dd: max_dd = dd
            trades.append((res, pnl))

        nt = len(trades)
        if nt == 0: continue
        wins = [t for t in trades if t[0] == 'WIN']
        losses = [t for t in trades if t[0] == 'LOSS']
        nw = len(wins); nl = len(losses)
        wr = nw / nt * 100
        win_rat = nw / nl if nl > 0 else 99.0
        net_pnl = bal - 500.0
        pnl_100 = (net_pnl / nt) * 100
        tpd = nt / 52.0
        pf = (sum(t[1] for t in wins) / abs(sum(t[1] for t in losses))) if losses and sum(t[1] for t in losses) != 0 else 99.0

        tag = "🟢 [LULUS REQ 5 & 6]" if wr >= 65.0 and win_rat >= 2.0 else ""
        print(f"{mode:<12} | {th:>5.1f}%  | {nt:<7} | {tpd:>4.1f}   | {nw:>4}/{nl:<4}  | {wr:>5.1f}%  | {win_rat:>4.2f}x Win | {pf:>4.2f}x | ${net_pnl:>+9.2f} | ${pnl_100:>+8.2f} | ${max_dd:>5.2f} {tag}")
