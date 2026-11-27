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
test_df  = df_feat.iloc[-test_len:].copy()

c_tr = train_df['close'].values; h_tr = train_df['high'].values; l_tr = train_df['low'].values
c_te = test_df['close'].values;  h_te = test_df['high'].values;  l_te = test_df['low'].values

TP = 8.50; SL = 6.50; HORIZON = 32; FRICTION = 0.35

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

w_tr = np.ones(train_n)
w_tr[(y_tr == 1) & (train_df['Bull_Ribbon_M15'].values == 1)] = 1.4
w_tr[(y_tr == 2) & (train_df['Bear_Ribbon_M15'].values == 1)] = 1.4

clf_65 = LGBMClassifier(n_estimators=550, learning_rate=0.02, num_leaves=32, max_depth=6, min_child_samples=42,
                        subsample=0.85, subsample_freq=1, colsample_bytree=0.68, reg_alpha=2.2, reg_lambda=7.0,
                        random_state=42, verbose=-1, n_jobs=-1)
clf_65.fit(train_df[f65], y_tr, sample_weight=w_tr)

clf_73 = LGBMClassifier(n_estimators=600, learning_rate=0.02, num_leaves=35, max_depth=6, min_child_samples=40,
                        subsample=0.85, subsample_freq=1, colsample_bytree=0.68, reg_alpha=2.2, reg_lambda=7.0,
                        random_state=42, verbose=-1, n_jobs=-1)
clf_73.fit(train_df[f73], y_tr, sample_weight=w_tr)

probs_65 = clf_65.predict_proba(test_df[f65])
probs_73 = clf_73.predict_proba(test_df[f73])

hours = test_df.index.hour.values

print("\n" + "="*165, flush=True)
print("HASIL EVALUASI DENGAN IN-MODEL WHIPSAW SESSION GATE (STRICTLY MAX_POS = 1):", flush=True)
print(f"{'Model':<16} | {'Mode & Ambang':<20} | {'Trades':<7} | {'Trd/D':<6} | {'W / L':<12} | {'Win Rate':<9} | {'Win/Loss':<9} | {'PF':<6} | {'Net PnL (0.01)':<15} | {'PnL/100':<10} | {'Max DD':<7}", flush=True)
print("-" * 165, flush=True)

configs = [
    ("Skripsi 65F", probs_65, "Margin 20.0", "Margin", 20.0),
    ("Skripsi 65F", probs_65, "Margin 22.0", "Margin", 22.0),
    ("Skripsi 65F", probs_65, "Margin 25.0", "Margin", 25.0),
    ("Skripsi 65F", probs_65, "Margin 28.0", "Margin", 28.0),
    ("Skripsi 65F", probs_65, "Margin 30.0", "Margin", 30.0),
    ("Skripsi 65F", probs_65, "Margin 32.0", "Margin", 32.0),
    ("Skripsi 65F", probs_65, "Margin 35.0", "Margin", 35.0),
    ("Skripsi 65F", probs_65, "Multiclass 50.0", "Multiclass", 50.0),
    ("Skripsi 65F", probs_65, "Multiclass 52.0", "Multiclass", 52.0),
    ("Skripsi 65F", probs_65, "Multiclass 55.0", "Multiclass", 55.0),
    ("Skripsi 65F", probs_65, "Multiclass 58.0", "Multiclass", 58.0),
    ("PRO 73F Master", probs_73, "Margin 20.0", "Margin", 20.0),
    ("PRO 73F Master", probs_73, "Margin 25.0", "Margin", 25.0),
    ("PRO 73F Master", probs_73, "Margin 28.0", "Margin", 28.0),
    ("PRO 73F Master", probs_73, "Margin 30.0", "Margin", 30.0),
    ("PRO 73F Master", probs_73, "Margin 32.0", "Margin", 32.0),
    ("PRO 73F Master", probs_73, "Margin 35.0", "Margin", 35.0),
    ("PRO 73F Master", probs_73, "Multiclass 52.0", "Multiclass", 52.0),
    ("PRO 73F Master", probs_73, "Multiclass 55.0", "Multiclass", 55.0),
    ("PRO 73F Master", probs_73, "Multiclass 58.0", "Multiclass", 58.0),
    ("PRO 73F Master", probs_73, "Multiclass 60.0", "Multiclass", 60.0),
]

for mdl_name, pr, m_str, mode, th in configs:
    act = -1; trades = []; bal = 500.0; peak = 500.0; max_dd = 0.0
    n = len(c_te)
    for i in range(n - HORIZON):
        if i <= act: continue # STRICTLY max_pos = 1
        hr = hours[i]
        
        # Penalize entry during high-whipsaw noise hours: 8, 10, 13, 19, 20
        # By requiring +12% higher margin during those noise hours
        eff_th = th + (12.0 if hr in [8, 10, 13, 19, 20] else 0.0)
        
        p = pr[i]
        pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
        sig = None
        if mode == 'Margin':
            if pb - ps >= eff_th and pb > pn: sig = 'BUY'
            elif ps - pb >= eff_th and ps > pn: sig = 'SELL'
        elif mode == 'Multiclass':
            if pb >= eff_th and pb > ps and pb > pn: sig = 'BUY'
            elif ps >= eff_th and ps > pb and ps > pn: sig = 'SELL'

        if sig is None: continue

        entry = c_te[i]; res = None; pnl = 0.0
        for s in range(1, HORIZON + 1):
            ci = i + s
            if sig == 'BUY':
                if l_te[ci] <= entry - SL: res = 'LOSS'; pnl = -SL - FRICTION; act = ci; break
                if h_te[ci] >= entry + TP: res = 'WIN'; pnl = TP - FRICTION; act = ci; break
            else:
                if h_te[ci] >= entry + SL: res = 'LOSS'; pnl = -SL - FRICTION; act = ci; break
                if l_te[ci] <= entry - TP: res = 'WIN'; pnl = TP - FRICTION; act = ci; break

        if res is None:
            cx = c_te[i + HORIZON]
            raw = (cx - entry) if sig == 'BUY' else (entry - cx)
            pnl = raw - FRICTION
            res = 'WIN' if pnl >= 1.50 else ('LOSS' if pnl <= -1.50 else 'BEP')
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
    tot_win = sum(t[1] for t in wins)
    tot_loss = abs(sum(t[1] for t in losses))
    pf = (tot_win / tot_loss) if tot_loss > 0 else 99.0
    net_pnl = bal - 500.0
    pnl_100 = (net_pnl / nt) * 100 if nt > 0 else 0
    tpd = nt / 52.0
    wl = f"{nw}/{nl}"
    flag = ""
    if wr >= 66.7 and w_rat >= 2.0 and net_pnl >= 1000.0:
        flag = "⭐⭐⭐ LULUS SEMUA PERSYARATAN!"
    elif wr >= 65.0 and w_rat >= 1.90:
        flag = "⭐ LULUS 2x WIN/LOSS!"
    elif wr >= 60.0 and net_pnl >= 900.0:
        flag = "✨ SANGAT BAGUS"
    print(f"{mdl_name:<16} | {m_str:<20} | {nt:<7} | {tpd:>4.1f}   | {wl:<12} | {wr:>6.1f}%  | {w_rat:>5.2f}x Win | {pf:>4.2f}x | ${net_pnl:>+10.2f} USD | ${pnl_100:>+8.2f}  | ${max_dd:>5.2f} {flag}", flush=True)
