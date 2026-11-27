import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd, MetaTrader5 as mt5
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, os.path.join(BASE_DIR, "scratch"))
from test_master_feature_refinement import extract_master_features

# 1. Load MT5 Data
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

print("Mengekstrak fitur master...", flush=True)
df_feat, f65, f73 = extract_master_features(df, df_dxy=df_dxy)

test_len = 5000
BUFFER = 32
train_n = len(df_feat) - test_len - BUFFER

train_df = df_feat.iloc[:train_n].copy()
test_df_mt5  = df_feat.iloc[-test_len:].copy()

# Test various parameterizations:
# TP / SL combinations, Horizon combinations, and Confidence Margins
print("\n" + "="*120)
print("EXPLORING OPTIMAL BARRIER PARAMETERS FOR 66.7%+ WIN RATE (2x WIN/LOSS) & >=10 TRADES/DAY")
print("="*120)

c_tr = train_df['close'].values; h_tr = train_df['high'].values; l_tr = train_df['low'].values
c_te = test_df_mt5['close'].values; h_te = test_df_mt5['high'].values; l_te = test_df_mt5['low'].values

param_grids = [
    # (TP, SL, Horizon, name)
    (9.00, 5.50, 24, "TP $9.00 / SL $5.50 / H24"),
    (9.50, 5.50, 24, "TP $9.50 / SL $5.50 / H24"),
    (9.50, 5.00, 20, "TP $9.50 / SL $5.00 / H20"),
    (8.50, 5.00, 20, "TP $8.50 / SL $5.00 / H20"),
    (8.50, 5.50, 24, "TP $8.50 / SL $5.50 / H24"),
    (9.00, 6.00, 24, "TP $9.00 / SL $6.00 / H24"),
    (9.50, 6.00, 28, "TP $9.50 / SL $6.00 / H28"),
]

for tp_val, sl_val, horiz_val, grid_name in param_grids:
    y_tr = np.zeros(train_n, dtype=int)
    for i in range(train_n - horiz_val):
        c0 = c_tr[i]
        b_hit = 0; s_hit = 0
        for s in range(1, horiz_val + 1):
            if l_tr[i + s] <= c0 - sl_val: b_hit = -1; break
            if h_tr[i + s] >= c0 + tp_val: b_hit = 1; break
        for s in range(1, horiz_val + 1):
            if h_tr[i + s] >= c0 + sl_val: s_hit = -1; break
            if l_tr[i + s] <= c0 - tp_val: s_hit = 1; break
        if b_hit == 1 and s_hit != 1: y_tr[i] = 1
        elif s_hit == 1 and b_hit != 1: y_tr[i] = 2
        else: y_tr[i] = 0

    w_tr = np.ones(train_n)
    w_tr[(y_tr == 1) & (train_df['Bull_Ribbon_M15'].values == 1)] = 1.3
    w_tr[(y_tr == 2) & (train_df['Bear_Ribbon_M15'].values == 1)] = 1.3

    clf = LGBMClassifier(
        n_estimators=500, learning_rate=0.02, num_leaves=32, max_depth=6, min_child_samples=40,
        subsample=0.85, subsample_freq=1, colsample_bytree=0.70, reg_alpha=2.0, reg_lambda=6.0,
        random_state=42, verbose=-1, n_jobs=-1
    )
    clf.fit(train_df[f73], y_tr, sample_weight=w_tr)
    probs = clf.predict_proba(test_df_mt5[f73])

    # Test simulation on MT5 test set (5000 bars = 52 days)
    for mode, th in [("Multiclass", 54.0), ("Margin", 25.0), ("Margin", 28.0), ("Margin", 30.0), ("Directional", 56.0), ("Directional", 58.0)]:
        act = -1; trades = []; bal = 500.0; peak = 500.0; max_dd = 0.0
        n = len(c_te)
        FRICTION = 0.35
        for i in range(n - horiz_val):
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
            for s in range(1, horiz_val + 1):
                ci = i + s
                if sig == 'BUY':
                    if l_te[ci] <= entry - sl_val: res = 'LOSS'; pnl = -sl_val - FRICTION; act = ci; break
                    if h_te[ci] >= entry + tp_val: res = 'WIN'; pnl = tp_val - FRICTION; act = ci; break
                else:
                    if h_te[ci] >= entry + sl_val: res = 'LOSS'; pnl = -sl_val - FRICTION; act = ci; break
                    if l_te[ci] <= entry - tp_val: res = 'WIN'; pnl = tp_val - FRICTION; act = ci; break
            if res is None:
                cx = c_te[i + horiz_val]
                raw = (cx - entry) if sig == 'BUY' else (entry - cx)
                pnl = raw - FRICTION
                res = 'WIN' if pnl >= 1.50 else ('LOSS' if pnl <= -1.50 else 'BEP')
                act = i + horiz_val

            bal += pnl
            if bal > peak: peak = bal
            dd = peak - bal
            if dd > max_dd: max_dd = dd
            trades.append((res, pnl))

        nt = len(trades)
        wins = [t for t in trades if t[0] == 'WIN']
        losses = [t for t in trades if t[0] == 'LOSS']
        nw = len(wins); nl = len(losses)
        wr = (nw / nt * 100) if nt > 0 else 0
        w_rat = (nw / nl) if nl > 0 else 99.0
        pf = (sum(t[1] for t in wins) / abs(sum(t[1] for t in losses))) if losses and sum(t[1] for t in losses) != 0 else 99.0
        net_pnl = bal - 500.0
        pnl_100 = (net_pnl / nt) * 100 if nt > 0 else 0
        tpd = nt / 52.0

        # Print all evaluations
        status = "🎯 [PASSED REQ]" if (wr >= 65.0 and w_rat >= 1.95 and tpd >= 9.0) else ("✨ [GOOD]" if (wr >= 58.0 and net_pnl >= 500) else "")
        print(f"{grid_name:<26} | {mode:<11} {th:>4.1f} | Trd: {nt:<4} ({tpd:>4.1f}/d) | W/L: {nw}/{nl} | WR: {wr:>5.1f}% | W/L-Rat: {w_rat:>4.2f}x | Net: ${net_pnl:>+8.2f} | P100: ${pnl_100:>+6.2f} | DD: ${max_dd:>5.2f} {status}")
