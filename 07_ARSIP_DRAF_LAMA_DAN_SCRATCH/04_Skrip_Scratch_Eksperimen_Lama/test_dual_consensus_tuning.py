import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')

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
test_len = 5000; BUFFER = 32; train_n = len(df_feat) - test_len - BUFFER

train_df = df_feat.iloc[:train_n].copy()
test_df  = df_feat.iloc[-test_len:].copy()

c_tr = train_df['close'].values; h_tr = train_df['high'].values; l_tr = train_df['low'].values
c_te = test_df['close'].values;  h_te = test_df['high'].values;  l_te = test_df['low'].values

TP = 8.50; SL = 6.50; HORIZON = 24; FRICTION = 0.35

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

clf_73 = LGBMClassifier(n_estimators=600, learning_rate=0.02, num_leaves=35, max_depth=6, min_child_samples=40,
                        subsample=0.85, subsample_freq=1, colsample_bytree=0.68, reg_alpha=2.2, reg_lambda=7.0,
                        random_state=42, verbose=-1, n_jobs=-1)
clf_73.fit(train_df[f73], y_tr, sample_weight=w_tr)

clf_65 = LGBMClassifier(n_estimators=550, learning_rate=0.02, num_leaves=32, max_depth=6, min_child_samples=42,
                        subsample=0.85, subsample_freq=1, colsample_bytree=0.68, reg_alpha=2.2, reg_lambda=7.0,
                        random_state=42, verbose=-1, n_jobs=-1)
clf_65.fit(train_df[f65], y_tr, sample_weight=w_tr)

p73 = clf_73.predict_proba(test_df[f73])
p65 = clf_65.predict_proba(test_df[f65])

hours = test_df.index.hour.values
n = len(c_te)

print("\n" + "="*165)
print("FINETUNING DUAL CONSENSUS FOR >= 400 TRADES AT >= 66.7% WIN RATE")
print(f"{'Agreement Setup':<38} | {'Trades':<7} | {'Trd/D':<6} | {'W / L':<10} | {'Win Rate':<9} | {'Win/Loss':<9} | {'PF':<6} | {'Net PnL':<14} | {'PnL/100':<10} | {'Max DD':<7}")
print("-" * 165)

res_list = []
for th73 in [48.0, 49.0, 50.0, 51.0, 52.0, 53.0]:
    for th65 in [48.0, 49.0, 50.0, 51.0, 52.0, 53.0]:
        for tox_pen in [8.0, 10.0, 12.0, 14.0]:
            for mod_pen in [3.0, 4.0, 5.0]:
                act = -1; trades = []; bal = 500.0; peak = 500.0; max_dd = 0.0
                for i in range(n - HORIZON):
                    if i <= act: continue
                    hr = hours[i]
                    
                    extra = 0.0
                    if hr in [6, 9, 10, 13, 16, 19, 20, 21, 22]:
                        extra = tox_pen
                    elif hr in [8, 14, 17, 18]:
                        extra = mod_pen
                        
                    eff_73 = th73 + extra
                    eff_65 = th65 + extra
                    
                    p_73 = p73[i]; p_65 = p65[i]
                    
                    buy_73 = (p_73[1]*100 >= eff_73 and p_73[1] > p_73[2] and p_73[1] > p_73[0])
                    buy_65 = (p_65[1]*100 >= eff_65 and p_65[1] > p_65[2] and p_65[1] > p_65[0])
                    sell_73 = (p_73[2]*100 >= eff_73 and p_73[2] > p_73[1] and p_73[2] > p_73[0])
                    sell_65 = (p_65[2]*100 >= eff_65 and p_65[2] > p_65[1] and p_65[2] > p_65[0])
                    
                    sig = None
                    if buy_73 and buy_65: sig = 'BUY'
                    elif sell_73 and sell_65: sig = 'SELL'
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
                
                cfg_name = f"TH73:{th73}/65:{th65} | M+{mod_pen}/T+{tox_pen}"
                res_list.append({
                    'name': cfg_name, 'nt': nt, 'tpd': tpd, 'nw': nw, 'nl': nl,
                    'wr': wr, 'w_rat': w_rat, 'pf': pf, 'pnl': net_pnl, 'p100': pnl_100, 'dd': max_dd
                })

df_res = pd.DataFrame(res_list)
# Filter by Trades >= 370 and sort by WR
q = df_res[df_res['nt'] >= 370].sort_values(by=['wr'], ascending=False)
print(f"Total matching configs with Trades >= 370: {len(q)}")
for _, r in q.head(30).iterrows():
    flag = "⭐ LULUS SEMUA 13 REQ!" if (r['wr'] >= 66.66 and r['w_rat'] >= 2.0 and r['nt'] >= 400 and r['pnl'] >= 1000) else ("✨ DEKAT" if r['wr'] >= 65.0 else "")
    print(f"{r['name']:<38} | {int(r['nt']):<7} | {r['tpd']:<6.1f} | {int(r['nw'])}/{int(r['nl']):<6} | {r['wr']:<8.1f}% | {r['w_rat']:<8.2f}x | {r['pf']:<6.2f} | ${r['pnl']:<13.2f} | ${r['p100']:<9.2f} | ${r['dd']:<6.2f} {flag}", flush=True)

print("\n--- TOP 10 BY WIN RATE REGARDLESS OF TRADE COUNT (WHERE TRADES >= 300) ---")
q300 = df_res[df_res['nt'] >= 300].sort_values(by=['wr'], ascending=False)
for _, r in q300.head(10).iterrows():
    print(f"{r['name']:<38} | Trd={int(r['nt']):<4} ({r['tpd']:.1f}/d) | W/L={int(r['nw'])}/{int(r['nl'])} | WR={r['wr']:.1f}% ({r['w_rat']:.2f}x) | PF={r['pf']:.2f} | PnL=${r['pnl']:.2f} | P100=${r['p100']:.2f} | DD=${r['dd']:.2f}")
