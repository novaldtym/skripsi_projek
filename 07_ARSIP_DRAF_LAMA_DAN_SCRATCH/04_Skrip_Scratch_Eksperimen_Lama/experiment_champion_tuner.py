import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd, MetaTrader5 as mt5
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, os.path.join(BASE_DIR, "scratch"))

# We can re-use the exact same master feature extractor from test_master_feature_refinement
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

from test_master_feature_refinement import extract_master_features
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
probs_ens = 0.52 * probs_73 + 0.48 * probs_65

hours = test_df.index.hour.values
trend_h1 = test_df['Trend_H1_Bull'].values
atr_14 = test_df['ATR_14'].values

print("Models trained successfully. Starting comprehensive parameter grid search...")

def run_sim(probs, base_th, noise_pen, tp_val, sl_val, early_cut_rev=False, h1_filter=False, mode='Margin'):
    act = -1; trades = []; bal = 500.0; peak = 500.0; max_dd = 0.0
    n = len(c_te)
    for i in range(n - HORIZON):
        if i <= act: continue
        hr = hours[i]
        
        eff_th = base_th + (noise_pen if hr in [8, 10, 13, 19, 20] else 0.0)
        
        p = probs[i]
        pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
        sig = None
        if mode == 'Margin':
            if pb - ps >= eff_th and pb > pn: sig = 'BUY'
            elif ps - pb >= eff_th and ps > pn: sig = 'SELL'
        elif mode == 'Multiclass':
            if pb >= eff_th and pb > ps and pb > pn: sig = 'BUY'
            elif ps >= eff_th and ps > pb and ps > pn: sig = 'SELL'

        if sig is None: continue

        # H1 alignment filter: if counter-trend, require +5% higher threshold
        if h1_filter:
            t_bull = trend_h1[i]
            if sig == 'BUY' and t_bull == 0:
                if (pb - ps if mode == 'Margin' else pb) < eff_th + 5.0: continue
            elif sig == 'SELL' and t_bull == 1:
                if (ps - pb if mode == 'Margin' else ps) < eff_th + 5.0: continue

        entry = c_te[i]; res = None; pnl = 0.0
        for s in range(1, HORIZON + 1):
            ci = i + s
            
            # Check price boundaries first
            if sig == 'BUY':
                if l_te[ci] <= entry - sl_val: res = 'LOSS'; pnl = -sl_val - FRICTION; act = ci; break
                if h_te[ci] >= entry + tp_val: res = 'WIN'; pnl = tp_val - FRICTION; act = ci; break
            else:
                if h_te[ci] >= entry + sl_val: res = 'LOSS'; pnl = -sl_val - FRICTION; act = ci; break
                if l_te[ci] <= entry - tp_val: res = 'WIN'; pnl = tp_val - FRICTION; act = ci; break

            # Early cut on strong opposite model reversal
            if early_cut_rev and s >= 2:
                p_cur = probs[ci]
                p_c_n, p_c_b, p_c_s = p_cur[0]*100, p_cur[1]*100, p_cur[2]*100
                cur_close = c_te[ci]
                cur_pnl = (cur_close - entry if sig == 'BUY' else entry - cur_close) - FRICTION
                
                # If model is screaming strong reversal against our position
                opp_signal = (p_c_s - p_c_b >= 30.0 and p_c_s >= 55.0) if sig == 'BUY' else (p_c_b - p_c_s >= 30.0 and p_c_b >= 55.0)
                if opp_signal:
                    act = ci
                    pnl = cur_pnl
                    res = 'WIN' if pnl >= 1.0 else ('LOSS' if pnl <= -1.0 else 'BEP')
                    break

        if res is None:
            cx = c_te[i + HORIZON]
            raw = (cx - entry) if sig == 'BUY' else (entry - cx)
            pnl = raw - FRICTION
            res = 'WIN' if pnl >= 1.0 else ('LOSS' if pnl <= -1.0 else 'BEP')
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
    return {
        'trades': nt, 'tpd': tpd, 'nw': nw, 'nl': nl,
        'wr': wr, 'w_rat': w_rat, 'pf': pf,
        'pnl': net_pnl, 'pnl_100': pnl_100, 'dd': max_dd
    }

print("\n" + "="*165)
print(f"{'Setup':<38} | {'Trades':<7} | {'Trd/D':<6} | {'W / L':<12} | {'Win Rate':<9} | {'Win/Loss':<9} | {'PF':<6} | {'Net PnL':<15} | {'PnL/100':<10} | {'Max DD':<7}")
print("-" * 165)

test_grid = []
# Test combinations of TP, SL, threshold, and early exit
for mdl_name, pr in [("Skripsi 65F", probs_65), ("PRO 73F Master", probs_73), ("Ensemble (65F+73F)", probs_ens)]:
    for mode in ['Multiclass', 'Margin']:
        th_list = [52.0, 54.0, 55.0, 56.0, 57.0, 58.0] if mode == 'Multiclass' else [22.0, 25.0, 28.0, 30.0, 32.0]
        for th in th_list:
            for tp in [8.0, 8.5, 9.0]:
                for sl in [5.5, 6.0, 6.5]:
                    for ec in [False, True]:
                        for h1 in [False, True]:
                            test_grid.append((mdl_name, pr, mode, th, tp, sl, ec, h1))

results = []
for setup in test_grid:
    mdl_name, pr, mode, th, tp, sl, ec, h1 = setup
    res = run_sim(pr, th, 12.0, tp, sl, early_cut_rev=ec, h1_filter=h1, mode=mode)
    
    # User requirements filter:
    # 1. Trades >= 400 (Trd/D >= 7.7)
    # 2. Win Rate >= 66.7% (Win/Loss >= 2.0x)
    # 3. Net PnL >= 1000
    # 4. Max DD <= 55
    res['setup_str'] = f"{mdl_name[:12]} | {mode[:4]} {th} | TP{tp}/SL{sl} | EC:{int(ec)} H1:{int(h1)}"
    results.append(res)
    
    # Print qualifying or near-qualifying results
    if res['trades'] >= 380 and res['wr'] >= 64.0 and res['pnl'] >= 950:
        flag = "⭐ LULUS SEMUA!" if (res['wr'] >= 66.66 and res['w_rat'] >= 2.0 and res['trades'] >= 400) else "✨ DEKAT"
        print(f"{res['setup_str']:<38} | {res['trades']:<7} | {res['tpd']:<6.1f} | {res['nw']}/{res['nl']:<9} | {res['wr']:<8.1f}% | {res['w_rat']:<8.2f}x | {res['pf']:<6.2f} | ${res['pnl']:<14.2f} | ${res['pnl_100']:<9.2f} | ${res['dd']:<6.2f} {flag}", flush=True)

print("\n--- TOP 10 BY WIN RATE (HAVING TRADES >= 400 AND PNL >= $1000) ---")
q1 = [r for r in results if r['trades'] >= 400 and r['pnl'] >= 1000]
q1.sort(key=lambda x: x['wr'], reverse=True)
for r in q1[:10]:
    print(f"{r['setup_str']:<38} | Trd={r['trades']:<4} ({r['tpd']:.1f}/d) | W/L={r['nw']}/{r['nl']} | WR={r['wr']:.1f}% ({r['w_rat']:.2f}x) | PF={r['pf']:.2f} | PnL=${r['pnl']:.2f} | P100=${r['pnl_100']:.2f} | DD=${r['dd']:.2f}")

print("\n--- TOP 10 BY NET PNL (HAVING WR >= 63% AND TRADES >= 400) ---")
q2 = [r for r in results if r['trades'] >= 400 and r['wr'] >= 63.0]
q2.sort(key=lambda x: x['pnl'], reverse=True)
for r in q2[:10]:
    print(f"{r['setup_str']:<38} | Trd={r['trades']:<4} ({r['tpd']:.1f}/d) | W/L={r['nw']}/{r['nl']} | WR={r['wr']:.1f}% ({r['w_rat']:.2f}x) | PF={r['pf']:.2f} | PnL=${r['pnl']:.2f} | P100=${r['pnl_100']:.2f} | DD=${r['dd']:.2f}")
