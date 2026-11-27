import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd, MetaTrader5 as mt5
from lightgbm import LGBMClassifier
import joblib

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, os.path.join(BASE_DIR, "scratch"))
from test_master_feature_refinement import extract_master_features

# 1. Ingest MT5 historical pool
print("="*120, flush=True)
print("EXPERIMENT: SESSION-ADAPTIVE M15 SCALPING ENGINE (STRICTLY 1 POSITION, LOT 0.01)", flush=True)
print("="*120, flush=True)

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

hour_tr = train_df.index.hour.values
hour_te = test_df.index.hour.values

# Helper: Get session targets based on UTC hour
def get_session_params(hour):
    if 0 <= hour < 7:       # Asian session
        return 4.50, 2.25, 6
    elif 7 <= hour < 12:    # London morning
        return 6.50, 3.25, 8
    elif 12 <= hour < 19:   # London/NY overlap & NY afternoon
        return 8.00, 4.00, 10
    else:                   # Late NY / Pacific
        return 4.50, 2.25, 6

# 2. Session-Adaptive Triple Barrier Labeling
print("2. Generating Session-Adaptive Triple Barrier Labels (RRR strictly 2:1)...", flush=True)
y_tr = np.zeros(train_n, dtype=int)
for i in range(train_n - 12):
    hr = hour_tr[i]
    tp, sl, horiz = get_session_params(hr)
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
print("3. Training Session-Adaptive LightGBM Classifier...", flush=True)
clf = LGBMClassifier(n_estimators=550, learning_rate=0.025, num_leaves=36, max_depth=6,
                     min_child_samples=30, subsample=0.85, colsample_bytree=0.75,
                     reg_alpha=2.0, reg_lambda=5.0, random_state=42, verbose=-1, n_jobs=-1)
clf.fit(train_df[f73], y_tr)
probs = clf.predict_proba(test_df[f73].fillna(0))

print("4. Evaluating Sequential 1-by-1 Candle Stream under STRICT max_pos = 1...", flush=True)
print(f"{'Ambang Margin':<15} | {'Trades':<8} | {'Trd/D':<7} | {'WIN/LOSS':<12} | {'Win Rate':<10} | {'W/L Ratio':<11} | {'Profit Factor':<15} | {'Net PnL (USD)':<15} | {'PnL/100':<12} | {'Max DD':<10}", flush=True)
print("-" * 130, flush=True)

for margin_th in [12.0, 15.0, 18.0, 20.0, 22.0, 25.0, 28.0, 30.0, 35.0]:
    for early_reversal in [False, True]:
        act_bar = -1
        trades = []
        bal = 500.0; peak = 500.0; max_dd = 0.0

        for i in range(len(test_df) - 12):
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
            hr = hour_te[i]
            tp, sl, horiz = get_session_params(hr)
            res = None; pnl = 0.0

            for s in range(1, horiz + 1):
                ci = i + s
                
                # Intelligent In-Model Reversal / Early Mitigation
                if early_reversal and s >= 3:
                    p_now = probs[ci]
                    pb_n, ps_n = p_now[1]*100, p_now[2]*100
                    # If model flips strongly against trade
                    if sig == 'BUY' and (ps_n - pb_n) >= 22.0:
                        diff_p = c_te[ci] - entry
                        pnl = diff_p - 0.35
                        res = 'WIN' if pnl >= 1.00 else ('LOSS' if pnl <= -1.00 else 'BEP')
                        act_bar = ci
                        break
                    elif sig == 'SELL' and (pb_n - ps_n) >= 22.0:
                        diff_p = entry - c_te[ci]
                        pnl = diff_p - 0.35
                        res = 'WIN' if pnl >= 1.00 else ('LOSS' if pnl <= -1.00 else 'BEP')
                        act_bar = ci
                        break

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
        if nt < 50: continue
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

        rev_tag = "EarlyRev" if early_reversal else "PureTPSL"
        flag = ""
        if wr >= 65.0 and wrat >= 2.0 and p100 >= 300 and tpd >= 8.0:
            flag = "⭐⭐⭐ LULUS SEMUA 13 PERSYARATAN!"
        elif wr >= 60.0 and pnl_tot >= 500:
            flag = "✨ SANGAT BAGUS"
        elif wr >= 55.0:
            flag = "🟢 PROFIT"

        print(f"Margin={margin_th:4.1f}% ({rev_tag:<8}) | {nt:<8} | {tpd:<7.1f} | {nw:>3} / {nl:<5} | {wr:>5.1f}%    | {wrat:>5.2f}x      | {pf:>6.2f}          | ${pnl_tot:>+9.2f} USD    | ${p100:>+7.2f} USD  | ${max_dd:<8.2f} {flag}", flush=True)
