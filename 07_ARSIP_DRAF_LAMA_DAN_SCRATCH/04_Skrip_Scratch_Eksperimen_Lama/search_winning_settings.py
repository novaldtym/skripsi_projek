import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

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
test_df_mt5  = df_feat.iloc[-test_len:].copy()

c_tr = train_df['close'].values; h_tr = train_df['high'].values; l_tr = train_df['low'].values
c_te = test_df_mt5['close'].values; h_te = test_df_mt5['high'].values; l_te = test_df_mt5['low'].values

TP = 9.50
SL = 5.50
HORIZON = 24
FRICTION = 0.35

# Build clean hazard training labels
y_tr = np.zeros(train_n, dtype=int)
for i in range(train_n - HORIZON):
    c0 = c_tr[i]
    b_hit = 0; s_hit = 0
    # Clean barrier: if price drops > $4.50, don't label as win
    for s in range(1, HORIZON + 1):
        if l_tr[i + s] <= c0 - 4.50: b_hit = -1; break
        if h_tr[i + s] >= c0 + TP: b_hit = 1; break
    for s in range(1, HORIZON + 1):
        if h_tr[i + s] >= c0 + 4.50: s_hit = -1; break
        if l_tr[i + s] <= c0 - TP: s_hit = 1; break
    if b_hit == 1 and s_hit != 1: y_tr[i] = 1
    elif s_hit == 1 and b_hit != 1: y_tr[i] = 2
    else: y_tr[i] = 0

w_tr = np.ones(train_n)
w_tr[(y_tr == 1) & (train_df['Bull_Ribbon_M15'].values == 1)] = 1.5
w_tr[(y_tr == 2) & (train_df['Bear_Ribbon_M15'].values == 1)] = 1.5

print("Training candidate models...", flush=True)
clf_73 = LGBMClassifier(
    n_estimators=550, learning_rate=0.02, num_leaves=32, max_depth=6, min_child_samples=40,
    subsample=0.85, subsample_freq=1, colsample_bytree=0.70, reg_alpha=2.2, reg_lambda=6.5,
    random_state=42, verbose=-1, n_jobs=-1
)
clf_73.fit(train_df[f73], y_tr, sample_weight=w_tr)
probs_73 = clf_73.predict_proba(test_df_mt5[f73])

clf_65 = LGBMClassifier(
    n_estimators=500, learning_rate=0.02, num_leaves=30, max_depth=6, min_child_samples=42,
    subsample=0.85, subsample_freq=1, colsample_bytree=0.70, reg_alpha=2.2, reg_lambda=6.5,
    random_state=42, verbose=-1, n_jobs=-1
)
clf_65.fit(train_df[f65], y_tr, sample_weight=w_tr)
probs_65 = clf_65.predict_proba(test_df_mt5[f65])

def simulate(probs, feats_df, is_pro=True):
    results = []
    # Test margin thresholds and directional ratios
    threshold_tests = [
        # (name, mode, th, min_p, max_hold)
        ("Margin 18%", "Margin", 18.0, 36.0, 20),
        ("Margin 20%", "Margin", 20.0, 38.0, 20),
        ("Margin 22%", "Margin", 22.0, 38.0, 20),
        ("Margin 25%", "Margin", 25.0, 40.0, 20),
        ("DirConviction 58%", "DirConv", 58.0, 36.0, 20),
        ("DirConviction 60%", "DirConv", 60.0, 38.0, 20),
        ("DirConviction 62%", "DirConv", 62.0, 38.0, 20),
        ("Multiclass 50%", "Multiclass", 50.0, 50.0, 20),
        ("Multiclass 52%", "Multiclass", 52.0, 52.0, 20),
        ("Multiclass 54%", "Multiclass", 54.0, 54.0, 20),
    ]

    for name, mode, th, min_p, max_hold in threshold_tests:
        act = -1; trades = []; bal = 500.0; peak = 500.0; max_dd = 0.0
        n = len(c_te)
        for i in range(n - max_hold):
            if i <= act: continue
            p = probs[i]
            pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
            sig = None
            if mode == 'Margin':
                if pb - ps >= th and pb >= min_p: sig = 'BUY'
                elif ps - pb >= th and ps >= min_p: sig = 'SELL'
            elif mode == 'DirConv':
                dsum = pb + ps
                if dsum >= 1e-6:
                    rb = pb / dsum * 100; rs = ps / dsum * 100
                    if rb >= th and pb >= min_p and pb > pn * 0.75: sig = 'BUY'
                    elif rs >= th and ps >= min_p and ps > pn * 0.75: sig = 'SELL'
            elif mode == 'Multiclass':
                if pb >= th and pb > ps and pb > pn: sig = 'BUY'
                elif ps >= th and ps > pb and ps > pn: sig = 'SELL'

            if sig is None: continue

            entry = c_te[i]; res = None; pnl = 0.0
            for s in range(1, max_hold + 1):
                ci = i + s
                if sig == 'BUY':
                    if l_te[ci] <= entry - SL: res = 'LOSS'; pnl = -SL - FRICTION; act = ci; break
                    if h_te[ci] >= entry + TP: res = 'WIN'; pnl = TP - FRICTION; act = ci; break
                else:
                    if h_te[ci] >= entry + SL: res = 'LOSS'; pnl = -SL - FRICTION; act = ci; break
                    if l_te[ci] <= entry - TP: res = 'WIN'; pnl = TP - FRICTION; act = ci; break
            if res is None:
                cx = c_te[i + max_hold]
                raw = (cx - entry) if sig == 'BUY' else (entry - cx)
                pnl = raw - FRICTION
                res = 'WIN' if pnl >= 1.50 else ('LOSS' if pnl <= -1.50 else 'BEP')
                act = i + max_hold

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
        results.append((name, nt, tpd, nw, nl, wr, w_rat, pf, net_pnl, pnl_100, max_dd))
    return results

print("\n" + "="*160)
print("EVALUATION OF PRO 73F ON REAL MT5 OOS (5000 BARS / 52 DAYS):")
print(f"{'Config Name':<22} | {'Trades':<7} | {'Trd/D':<6} | {'W / L':<10} | {'Win Rate':<9} | {'Win/Loss':<9} | {'PF':<6} | {'Net PnL (0.01)':<15} | {'PnL/100':<10} | {'Max DD':<7}")
print("-" * 160)
for r in simulate(probs_73, test_df_mt5, is_pro=True):
    name, nt, tpd, nw, nl, wr, w_rat, pf, net_pnl, pnl_100, max_dd = r
    tag = "🟢 [LULUS TARGET]" if (wr >= 65.0 and w_rat >= 2.0 and tpd >= 9.0) else ""
    print(f"{name:<22} | {nt:<7} | {tpd:>4.1f}   | {nw}/{nl:<7} | {wr:>6.1f}%  | {w_rat:>5.2f}x Win | {pf:>4.2f}x | ${net_pnl:>+10.2f} USD | ${pnl_100:>+8.2f}  | ${max_dd:>5.2f} {tag}")

print("\n" + "="*160)
print("EVALUATION OF SKRIPSI 65F ON REAL MT5 OOS (5000 BARS / 52 DAYS):")
print(f"{'Config Name':<22} | {'Trades':<7} | {'Trd/D':<6} | {'W / L':<10} | {'Win Rate':<9} | {'Win/Loss':<9} | {'PF':<6} | {'Net PnL (0.01)':<15} | {'PnL/100':<10} | {'Max DD':<7}")
print("-" * 160)
for r in simulate(probs_65, test_df_mt5, is_pro=False):
    name, nt, tpd, nw, nl, wr, w_rat, pf, net_pnl, pnl_100, max_dd = r
    tag = "🟢 [LULUS TARGET]" if (wr >= 65.0 and w_rat >= 2.0 and tpd >= 9.0) else ""
    print(f"{name:<22} | {nt:<7} | {tpd:>4.1f}   | {nw}/{nl:<7} | {wr:>6.1f}%  | {w_rat:>5.2f}x Win | {pf:>4.2f}x | ${net_pnl:>+10.2f} USD | ${pnl_100:>+8.2f}  | ${max_dd:>5.2f} {tag}")
