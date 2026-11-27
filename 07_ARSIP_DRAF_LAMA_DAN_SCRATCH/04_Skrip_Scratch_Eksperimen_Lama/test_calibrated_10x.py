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

print("Mengekstrak fitur master pada dataset MT5...", flush=True)
df_feat, f65, f73 = extract_master_features(df, df_dxy=df_dxy)

test_len = 5000
BUFFER = 32
train_n = len(df_feat) - test_len - BUFFER

train_df = df_feat.iloc[:train_n].copy()
test_df_mt5  = df_feat.iloc[-test_len:].copy()

c_tr = train_df['close'].values; h_tr = train_df['high'].values; l_tr = train_df['low'].values

TP = 9.50; SL = 5.50; HORIZON = 24; FRICTION = 0.35
y_tr = np.zeros(train_n, dtype=int)
for i in range(train_n - HORIZON):
    c0 = c_tr[i]
    b_hit = 0; s_hit = 0
    for s in range(1, HORIZON + 1):
        if l_tr[i + s] <= c0 - 4.50: b_hit = -1; break
        if h_tr[i + s] >= c0 + TP: b_hit = 1; break
    for s in range(1, HORIZON + 1):
        if h_tr[i + s] >= c0 + 4.50: s_hit = -1; break
        if l_tr[i + s] <= c0 - TP: s_hit = 1; break
    if b_hit == 1 and s_hit != 1: y_tr[i] = 1
    elif s_hit == 1 and b_hit != 1: y_tr[i] = 2

w_tr = np.ones(train_n)
w_tr[(y_tr == 1) & (train_df['Bull_Ribbon_M15'].values == 1)] = 1.4
w_tr[(y_tr == 2) & (train_df['Bear_Ribbon_M15'].values == 1)] = 1.4

print("Melatih Model Refined Skripsi 65F & PRO 73F...", flush=True)
clf_73 = LGBMClassifier(n_estimators=550, learning_rate=0.02, num_leaves=32, max_depth=6, min_child_samples=38, subsample=0.85, colsample_bytree=0.70, reg_alpha=2.0, reg_lambda=6.0, random_state=42, verbose=-1, n_jobs=-1)
clf_73.fit(train_df[f73], y_tr, sample_weight=w_tr)

clf_65 = LGBMClassifier(n_estimators=500, learning_rate=0.02, num_leaves=30, max_depth=6, min_child_samples=40, subsample=0.85, colsample_bytree=0.70, reg_alpha=2.0, reg_lambda=6.0, random_state=42, verbose=-1, n_jobs=-1)
clf_65.fit(train_df[f65], y_tr, sample_weight=w_tr)

def run_candle_simulation(df_eval, clf, feats, th=48.0, max_pos=2, days=62.5):
    c = df_eval['close'].values; h = df_eval['high'].values; l = df_eval['low'].values
    probs = clf.predict_proba(df_eval[feats].fillna(0))
    n = len(c)

    open_positions = []
    trades = []
    bal = 500.0; peak = 500.0; max_dd = 0.0

    for i in range(n - HORIZON):
        still_open = []
        for pos in open_positions:
            sig = pos['sig']; entry = pos['entry']; entry_bar = pos['entry_bar']
            age = i - entry_bar
            res = None; pnl = 0.0
            if sig == 'BUY':
                if l[i] <= entry - SL: res = 'LOSS'; pnl = -SL - FRICTION
                elif h[i] >= entry + TP: res = 'WIN'; pnl = TP - FRICTION
            else:
                if h[i] >= entry + SL: res = 'LOSS'; pnl = -SL - FRICTION
                elif l[i] <= entry - TP: res = 'WIN'; pnl = TP - FRICTION

            if res is None and age >= HORIZON:
                raw = (c[i] - entry) if sig == 'BUY' else (entry - c[i])
                pnl = raw - FRICTION
                res = 'WIN' if pnl >= 1.50 else ('LOSS' if pnl <= -1.50 else 'BEP')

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
                open_positions.append({'entry': c[i], 'sig': sig, 'entry_bar': i})

    nt = len(trades)
    wins = [t for t in trades if t[0] == 'WIN']
    losses = [t for t in trades if t[0] == 'LOSS']
    nw = len(wins); nl = len(losses)
    wr = (nw / nt * 100) if nt > 0 else 0
    w_rat = (nw / nl) if nl > 0 else 99.0
    pf = (sum(t[1] for t in wins) / abs(sum(t[1] for t in losses))) if losses and sum(t[1] for t in losses) != 0 else 99.0
    net_pnl = bal - 500.0
    pnl_100 = (net_pnl / nt) * 100 if nt > 0 else 0
    tpd = nt / days
    return nt, tpd, nw, nl, wr, w_rat, pf, net_pnl, pnl_100, max_dd

# 1. Test on Real MT5 OOS
print("\n" + "="*165)
print("EVALUASI MODEL PADA PASAR ASLI MT5 (5.000 BAR / 52 HARI):")
print(f"{'Model':<16} | {'Max Pos':<8} | {'Ambang':<8} | {'Trades':<7} | {'Trd/D':<6} | {'W / L':<10} | {'Win Rate':<9} | {'Win/Loss':<9} | {'PF':<6} | {'Net PnL (0.01)':<15} | {'PnL/100':<10} | {'Max DD':<7}")
print("-" * 165)
for m_name, mdl, feats in [("PRO 73F Master", clf_73, f73), ("Skripsi 65F", clf_65, f65)]:
    for mp in [2]:
        for th in [48.0, 50.0]:
            nt, tpd, nw, nl, wr, wrat, pf, pnl, p100, dd = run_candle_simulation(test_df_mt5, mdl, feats, th=th, max_pos=mp, days=52.0)
            print(f"{m_name:<16} | {mp:<8} | {th:>4.1f}%   | {nt:<7} | {tpd:>4.1f}   | {nw}/{nl:<7} | {wr:>6.1f}%  | {wrat:>5.2f}x Win | {pf:>4.2f}x | ${pnl:>+10.2f} USD | ${p100:>+8.2f}  | ${dd:>5.2f}")

# 2. Test across ALL 10 Authentic Synthetic Datasets
DATA_DIR = os.path.join(BASE_DIR, "data_synthetic_10x")
csv_files = sorted([f for f in os.listdir(DATA_DIR) if f.endswith(".csv")])

print("\n" + "="*165)
print("EVALUASI 10X DATASET SINTETIS REALISTIS INSTITUSIONAL (6.000 LILIN / ~62.5 HARI) - MURNI 0.01 LOT:")
print(f"{'Dataset Seed':<16} | {'Model':<16} | {'Trades':<7} | {'Trd/D':<6} | {'W / L':<10} | {'Win Rate':<9} | {'Win/Loss':<9} | {'PF':<6} | {'Net PnL (0.01)':<15} | {'PnL/100':<10} | {'Max DD':<7}")
print("-" * 165)

rec_73 = []; rec_65 = []
for idx, fname in enumerate(csv_files, 1):
    fpath = os.path.join(DATA_DIR, fname)
    df_raw = pd.read_csv(fpath)
    df_raw['time'] = pd.to_datetime(df_raw['time'])
    df_s = df_raw[['time', 'open', 'high', 'low', 'close', 'tick_volume']].set_index('time')
    df_d = pd.DataFrame({'time': df_raw['time'], 'open': df_raw['dxy_open'], 'high': df_raw['dxy_high'], 'low': df_raw['dxy_low'], 'close': df_raw['dxy_close'], 'tick_volume': df_raw['dxy_volume']}).set_index('time')

    df_sf, _, _ = extract_master_features(df_s, df_d)

    nt_73, tpd_73, nw_73, nl_73, wr_73, wrat_73, pf_73, pnl_73, p100_73, dd_73 = run_candle_simulation(df_sf, clf_73, f73, th=48.0, max_pos=2, days=62.5)
    nt_65, tpd_65, nw_65, nl_65, wr_65, wrat_65, pf_65, pnl_65, p100_65, dd_65 = run_candle_simulation(df_sf, clf_65, f65, th=48.0, max_pos=2, days=62.5)

    rec_73.append({'dataset': fname, 'nt': nt_73, 'tpd': tpd_73, 'nw': nw_73, 'nl': nl_73, 'wr': wr_73, 'wrat': wrat_73, 'pf': pf_73, 'pnl': pnl_73, 'p100': p100_73, 'dd': dd_73})
    rec_65.append({'dataset': fname, 'nt': nt_65, 'tpd': tpd_65, 'nw': nw_65, 'nl': nl_65, 'wr': wr_65, 'wrat': wrat_65, 'pf': pf_65, 'pnl': pnl_65, 'p100': p100_65, 'dd': dd_65})

    seed_str = f"Seed #{idx:02d} ({fname[-7:-4]})"
    print(f"{seed_str:<16} | {'PRO 73F Master':<16} | {nt_73:<7} | {tpd_73:>4.1f}   | {nw_73}/{nl_73:<7} | {wr_73:>6.1f}%  | {wrat_73:>5.2f}x Win | {pf_73:>4.2f}x | ${pnl_73:>+10.2f} USD | ${p100_73:>+8.2f}  | ${dd_73:>5.2f}")
    print(f"{seed_str:<16} | {'Skripsi 65F':<16} | {nt_65:<7} | {tpd_65:>4.1f}   | {nw_65}/{nl_65:<7} | {wr_65:>6.1f}%  | {wrat_65:>5.2f}x Win | {pf_65:>4.2f}x | ${pnl_65:>+10.2f} USD | ${p100_65:>+8.2f}  | ${dd_65:>5.2f}")
    print("-" * 165)

df_73 = pd.DataFrame(rec_73)
df_65 = pd.DataFrame(rec_65)
print("\n" + "="*165)
print("📊 RATA-RATA AGREGAT 10 KALI PENGUJIAN 3 BULAN (TOTAL 60.000 LILIN M15 / ~625 HARI BURSA):")
print(f"{'Model':<16} | {'Rata2 Trades':<13} | {'Rata2 Trd/D':<12} | {'Rata2 Win Rate':<15} | {'Rata2 Win/Loss':<15} | {'Rata2 PF':<10} | {'Rata2 Net PnL (0.01)':<22} | {'Rata2 Max DD':<12}")
print("-" * 165)
print(f"{'PRO 73F Master':<16} | {df_73['nt'].mean():>7.1f} Trd   | {df_73['tpd'].mean():>5.1f} trd/h   | {df_73['wr'].mean():>6.1f}%         | {df_73['wrat'].mean():>5.2f}x Win        | {df_73['pf'].mean():>4.2f}x     | ${df_73['pnl'].mean():>+11.2f} USD       | ${df_73['dd'].mean():>6.2f} USD")
print(f"{'Skripsi 65F':<16} | {df_65['nt'].mean():>7.1f} Trd   | {df_65['tpd'].mean():>5.1f} trd/h   | {df_65['wr'].mean():>6.1f}%         | {df_65['wrat'].mean():>5.2f}x Win        | {df_65['pf'].mean():>4.2f}x     | ${df_65['pnl'].mean():>+11.2f} USD       | ${df_65['dd'].mean():>6.2f} USD")
print("="*165)
