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

TP = 8.50; SL = 5.00; HORIZON = 20; FRICTION = 0.35
y_tr = np.zeros(train_n, dtype=int)
for i in range(train_n - HORIZON):
    c0 = c_tr[i]
    b_hit = 0; s_hit = 0
    for s in range(1, HORIZON + 1):
        if l_tr[i + s] <= c0 - 4.00: b_hit = -1; break
        if h_tr[i + s] >= c0 + TP: b_hit = 1; break
    for s in range(1, HORIZON + 1):
        if h_tr[i + s] >= c0 + 4.00: s_hit = -1; break
        if l_tr[i + s] <= c0 - TP: s_hit = 1; break
    if b_hit == 1 and s_hit != 1: y_tr[i] = 1
    elif s_hit == 1 and b_hit != 1: y_tr[i] = 2

w_tr = np.ones(train_n)
w_tr[(y_tr == 1) & (train_df['Bull_Ribbon_M15'].values == 1)] = 1.4
w_tr[(y_tr == 2) & (train_df['Bear_Ribbon_M15'].values == 1)] = 1.4

clf_73 = LGBMClassifier(n_estimators=550, learning_rate=0.02, num_leaves=32, max_depth=6, min_child_samples=38, subsample=0.85, colsample_bytree=0.70, reg_alpha=2.0, reg_lambda=6.0, random_state=42, verbose=-1, n_jobs=-1)
clf_73.fit(train_df[f73], y_tr, sample_weight=w_tr)
probs_73 = clf_73.predict_proba(test_df_mt5[f73])

clf_65 = LGBMClassifier(n_estimators=500, learning_rate=0.02, num_leaves=30, max_depth=6, min_child_samples=40, subsample=0.85, colsample_bytree=0.70, reg_alpha=2.0, reg_lambda=6.0, random_state=42, verbose=-1, n_jobs=-1)
clf_65.fit(train_df[f65], y_tr, sample_weight=w_tr)
probs_65 = clf_65.predict_proba(test_df_mt5[f65])

# Simulation testing BEP Lock trigger (+ $4.50 peak -> lock at + $0.50)
def sim_be_lock(probs, max_pos=2, th=48.0, be_trigger=4.50, be_lock=0.50):
    open_positions = []
    trades = []
    bal = 500.0; peak = 500.0; max_dd = 0.0
    n = len(c_te)

    for i in range(n - HORIZON):
        still_open = []
        for pos in open_positions:
            sig = pos['sig']; entry = pos['entry']; entry_bar = pos['entry_bar']
            cur_sl = pos['sl']; cur_peak = pos['peak']
            age = i - entry_bar
            
            # Check price excursion on this bar
            if sig == 'BUY':
                bar_high = h_te[i]; bar_low = l_te[i]
                if bar_high - entry > cur_peak:
                    cur_peak = bar_high - entry
                    pos['peak'] = cur_peak
                if cur_peak >= be_trigger and cur_sl < entry + be_lock:
                    cur_sl = entry + be_lock
                    pos['sl'] = cur_sl

                res = None; pnl = 0.0
                if bar_low <= cur_sl:
                    pnl = (cur_sl - entry) - FRICTION
                    res = 'WIN' if pnl > 0 else 'LOSS'
                elif bar_high >= entry + TP:
                    pnl = TP - FRICTION
                    res = 'WIN'
            else:
                bar_high = h_te[i]; bar_low = l_te[i]
                if entry - bar_low > cur_peak:
                    cur_peak = entry - bar_low
                    pos['peak'] = cur_peak
                if cur_peak >= be_trigger and cur_sl > entry - be_lock:
                    cur_sl = entry - be_lock
                    pos['sl'] = cur_sl

                res = None; pnl = 0.0
                if bar_high >= cur_sl:
                    pnl = (entry - cur_sl) - FRICTION
                    res = 'WIN' if pnl > 0 else 'LOSS'
                elif bar_low <= entry - TP:
                    pnl = TP - FRICTION
                    res = 'WIN'

            if res is None and age >= HORIZON:
                raw = (c_te[i] - entry) if sig == 'BUY' else (entry - c_te[i])
                pnl = raw - FRICTION
                res = 'WIN' if pnl >= 1.00 else ('LOSS' if pnl <= -1.00 else 'BEP')

            if res is not None:
                bal += pnl
                if bal > peak: peak = bal
                dd = peak - bal
                if dd > max_dd: max_dd = dd
                trades.append((res, pnl))
            else:
                still_open.append(pos)
        open_positions = still_open

        if len(open_positions) < max_pos:
            p = probs[i]
            pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
            sig = None
            if pb >= th and pb > ps and pb > pn * 0.90: sig = 'BUY'
            elif ps >= th and ps > pb and ps > pn * 0.90: sig = 'SELL'

            if sig is not None:
                initial_sl = (c_te[i] - SL) if sig == 'BUY' else (c_te[i] + SL)
                open_positions.append({'entry': c_te[i], 'sig': sig, 'entry_bar': i, 'sl': initial_sl, 'peak': 0.0})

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
    return nt, tpd, nw, nl, wr, w_rat, pf, net_pnl, pnl_100, max_dd

print("\n" + "="*165)
print("AUDIT BEP LOCK & TRAILING FOR 2x WIN/LOSS RATIO AND >=10 TRADES/DAY:")
print(f"{'Model':<16} | {'Max Pos':<8} | {'Ambang':<8} | {'BE Trigger':<10} | {'Trades':<7} | {'Trd/D':<6} | {'W / L':<10} | {'Win Rate':<9} | {'Win/Loss':<9} | {'PF':<6} | {'Net PnL (0.01)':<15} | {'PnL/100':<10} | {'Max DD':<7}")
print("-" * 165)

for m_name, probs in [("PRO 73F Master", probs_73), ("Skripsi 65F", probs_65)]:
    for mp in [2, 3]:
        for th in [46.0, 48.0, 50.0]:
            for bet in [4.50, 4.00, 3.50]:
                nt, tpd, nw, nl, wr, w_rat, pf, net_pnl, pnl_100, max_dd = sim_be_lock(probs, max_pos=mp, th=th, be_trigger=bet, be_lock=0.50)
                tag = "🟢 [LULUS SEMUA TARGET!]" if (wr >= 65.0 and w_rat >= 2.0 and tpd >= 9.5 and net_pnl >= 1000.0) else ""
                print(f"{m_name:<16} | {mp:<8} | {th:>4.1f}%   | ${bet:>4.2f}     | {nt:<7} | {tpd:>4.1f}   | {nw}/{nl:<7} | {wr:>6.1f}%  | {w_rat:>5.2f}x Win | {pf:>4.2f}x | ${net_pnl:>+10.2f} USD | ${pnl_100:>+8.2f}  | ${max_dd:>5.2f} {tag}")
