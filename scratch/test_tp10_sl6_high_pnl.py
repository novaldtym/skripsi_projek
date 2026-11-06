import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd, MetaTrader5 as mt5
from lightgbm import LGBMClassifier
import joblib

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)

from canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features
from pro_73_features import PRO_73_FEATS, extract_73_pro_features

# 1. Ingest MT5 training data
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

df_73 = extract_73_pro_features(df, df_x=df_dxy)
df_clean = df_73.dropna(subset=PRO_73_FEATS).copy()

test_len = 5000
BUFFER = 36
train_n = len(df_clean) - test_len - BUFFER

train_df = df_clean.iloc[:train_n].copy()
test_df  = df_clean.iloc[-test_len:].copy()

c_tr = train_df['close'].values; h_tr = train_df['high'].values; l_tr = train_df['low'].values
c_te = test_df['close'].values;  h_te = test_df['high'].values;  l_te = test_df['low'].values

# Optimized Target: TP $10.00 / SL $6.00 / Horizon 36 bars
TP = 10.00; SL = 6.00; HORIZON = 36; FRICTION = 0.35
y_tr = np.zeros(train_n, dtype=int)
for i in range(train_n - HORIZON):
    c0 = c_tr[i]
    b_hit = 0; s_hit = 0
    for s in range(1, HORIZON + 1):
        if l_tr[i + s] <= c0 - SL: b_hit = -1; break
        if h_tr[i + s] >= c0 + TP: b_hit = 1; break
    for s in range(1, HORIZON + 1):
        if h_tr[i + s] >= c0 + SL: s_hit = -1; break
        if l_tr[i + s] <= c0 - TP: s_hit = 1; break
    if b_hit == 1 and s_hit != 1: y_tr[i] = 1
    elif s_hit == 1 and b_hit != 1: y_tr[i] = 2
    else: y_tr[i] = 0

w_tr = np.ones(train_n)
w_tr[(y_tr == 1) & (train_df['Bull_Ribbon_M15'].values == 1)] = 1.4
w_tr[(y_tr == 2) & (train_df['Bear_Ribbon_M15'].values == 1)] = 1.4

print("Training PRO 73F & Skripsi 65F on TP $10 / SL $6 / H36...")
clf_73 = LGBMClassifier(
    n_estimators=600, learning_rate=0.02, num_leaves=35, max_depth=6, min_child_samples=40,
    subsample=0.85, subsample_freq=1, colsample_bytree=0.70, reg_alpha=2.0, reg_lambda=6.0,
    random_state=42, verbose=-1, n_jobs=-1
)
clf_73.fit(train_df[PRO_73_FEATS], y_tr, sample_weight=w_tr)

clf_65 = LGBMClassifier(
    n_estimators=550, learning_rate=0.02, num_leaves=30, max_depth=5, min_child_samples=45,
    subsample=0.85, subsample_freq=1, colsample_bytree=0.70, reg_alpha=2.0, reg_lambda=6.0,
    random_state=42, verbose=-1, n_jobs=-1
)
clf_65.fit(train_df[CANONICAL_65], y_tr, sample_weight=w_tr)

probs_73_mt5 = clf_73.predict_proba(test_df[PRO_73_FEATS])
probs_65_mt5 = clf_65.predict_proba(test_df[CANONICAL_65])

def eval_streaming(probs, c, h, l, th=25.0, mode='Margin', days=52.0):
    act = -1; trades = []; bal = 500.0; peak = 500.0; max_dd = 0.0
    n = len(c)
    for i in range(n - HORIZON):
        if i <= act: continue
        p = probs[i]
        pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
        sig = None
        if mode == 'Margin':
            if pb - ps >= th and pb > pn: sig = 'BUY'
            elif ps - pb >= th and ps > pn: sig = 'SELL'
        elif mode == 'Multiclass':
            if pb >= th and pb > ps and pb > pn: sig = 'BUY'
            elif ps >= th and ps > pb and ps > pn: sig = 'SELL'
        elif mode == 'Directional':
            dsum = pb + ps
            if dsum >= 1e-6:
                rb = pb / dsum * 100; rs = ps / dsum * 100
                if rb >= th and pb > pn: sig = 'BUY'
                elif rs >= th and ps > pn: sig = 'SELL'

        if sig is None: continue

        entry = c[i]; res = None; pnl = 0.0
        for s in range(1, HORIZON + 1):
            ci = i + s
            if sig == 'BUY':
                if l[ci] <= entry - SL: res = 'LOSS'; pnl = -SL - FRICTION; act = ci; break
                if h[ci] >= entry + TP: res = 'WIN'; pnl = TP - FRICTION; act = ci; break
            else:
                if h[ci] >= entry + SL: res = 'LOSS'; pnl = -SL - FRICTION; act = ci; break
                if l[ci] <= entry - TP: res = 'WIN'; pnl = TP - FRICTION; act = ci; break
        if res is None:
            cx = c[i + HORIZON]
            raw = (cx - entry) if sig == 'BUY' else (entry - cx)
            pnl = raw - FRICTION
            res = 'WIN' if pnl >= 2.00 else ('LOSS' if pnl <= -2.00 else 'BEP')
            act = i + HORIZON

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
    loss_rat = (nl / nw) if nw > 0 else 99.0
    pf = (sum(t[1] for t in wins) / abs(sum(t[1] for t in losses))) if losses and sum(t[1] for t in losses) != 0 else 99.0
    net_pnl = bal - 500.0
    pnl_100 = (net_pnl / nt) * 100 if nt > 0 else 0
    tpd = nt / days
    # Proyeksi 3 bulan (62.5 hari)
    pnl_3m = (net_pnl / days) * 62.5
    return nt, tpd, nw, nl, wr, w_rat, pf, net_pnl, pnl_100, pnl_3m, max_dd

print("\n" + "="*165)
print("EVALUASI TP $10 / SL $6 / H36 PADA MT5 OOS (5.000 BAR / 52 HARI):")
print(f"{'Model':<16} | {'Mode & Ambang':<22} | {'Trades':<7} | {'Trd/D':<6} | {'W / L':<10} | {'Win Rate':<9} | {'Win/Loss':<9} | {'PF':<6} | {'Net PnL (0.01)':<15} | {'PnL/100':<10} | {'Proj 3M PnL':<12} | {'Max DD':<7}")
print("-" * 165)

configs = [
    ("PRO 73F Master", probs_73_mt5, "Margin 25.0", 25.0, "Margin"),
    ("PRO 73F Master", probs_73_mt5, "Margin 20.0", 20.0, "Margin"),
    ("PRO 73F Master", probs_73_mt5, "Multiclass 50.0", 50.0, "Multiclass"),
    ("PRO 73F Master", probs_73_mt5, "Multiclass 54.0", 54.0, "Multiclass"),
    ("PRO 73F Master", probs_73_mt5, "Directional 56.0", 56.0, "Directional"),
    ("Skripsi 65F", probs_65_mt5, "Margin 20.0", 20.0, "Margin"),
    ("Skripsi 65F", probs_65_mt5, "Multiclass 50.0", 50.0, "Multiclass"),
    ("Skripsi 65F", probs_65_mt5, "Directional 56.0", 56.0, "Directional"),
]

for mdl_name, pr, m_str, th, mode in configs:
    nt, tpd, nw, nl, wr, w_rat, pf, net_pnl, pnl_100, pnl_3m, max_dd = eval_streaming(pr, c_te, h_te, l_te, th, mode, days=52.0)
    wl = f"{nw}/{nl}"
    print(f"{mdl_name:<16} | {m_str:<22} | {nt:<7} | {tpd:>4.1f}   | {wl:<10} | {wr:>6.1f}%  | {w_rat:>5.2f}x Win | {pf:>4.2f}x | ${net_pnl:>+10.2f} USD | ${pnl_100:>+8.2f}  | ${pnl_3m:>+10.2f}  | ${max_dd:>5.2f}")
