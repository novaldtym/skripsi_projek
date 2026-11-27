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

# 1. Ingest MT5 data for training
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

print("Mengekstraksi fitur pelatihan MT5...", flush=True)
df_73 = extract_73_pro_features(df, df_x=df_dxy)
df_clean = df_73.dropna(subset=PRO_73_FEATS).copy()

test_len = 5000
BUFFER = 32
train_n = len(df_clean) - test_len - BUFFER

train_df = df_clean.iloc[:train_n].copy()
test_df_mt5 = df_clean.iloc[-test_len:].copy()

c_tr = train_df['close'].values; h_tr = train_df['high'].values; l_tr = train_df['low'].values

# Standard Target: TP $8.50 / SL $6.50 / Horizon 32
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
    else: y_tr[i] = 0

# Sample weights for clean causal alignment
w_tr = np.ones(train_n)
w_tr[(y_tr == 1) & (train_df['Bull_Ribbon_M15'].values == 1)] = 1.4
w_tr[(y_tr == 2) & (train_df['Bear_Ribbon_M15'].values == 1)] = 1.4

print("Melatih Model PRO 73F & Skripsi 65F...", flush=True)
clf_73 = LGBMClassifier(
    n_estimators=550, learning_rate=0.02, num_leaves=32, max_depth=6, min_child_samples=45,
    subsample=0.85, subsample_freq=1, colsample_bytree=0.65, reg_alpha=2.5, reg_lambda=8.0,
    random_state=42, verbose=-1, n_jobs=-1
)
clf_73.fit(train_df[PRO_73_FEATS], y_tr, sample_weight=w_tr)

clf_65 = LGBMClassifier(
    n_estimators=500, learning_rate=0.02, num_leaves=28, max_depth=5, min_child_samples=50,
    subsample=0.85, subsample_freq=1, colsample_bytree=0.65, reg_alpha=2.5, reg_lambda=8.0,
    random_state=42, verbose=-1, n_jobs=-1
)
clf_65.fit(train_df[CANONICAL_65], y_tr, sample_weight=w_tr)

# Simpan model
joblib.dump(clf_73, os.path.join(BASE_DIR, "model_m15_pro_73_features.pkl"))
joblib.dump(clf_65, os.path.join(BASE_DIR, "model_m15_canonical_65.pkl"))
print("✅ Model tersimpan di direktori kerja.")

# Evaluator streaming sekuensial lilin-per-lilin
def run_candle_streaming(df_eval, clf, feats, th, mode='Multiclass', days=62.5):
    c = df_eval['close'].values; h = df_eval['high'].values; l = df_eval['low'].values
    probs = clf.predict_proba(df_eval[feats].fillna(0))
    n = len(c)

    act = -1; trades = []; bal = 500.0; peak = 500.0; max_dd = 0.0
    for i in range(n - HORIZON):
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
    loss_rat = (nl / nw) if nw > 0 else 99.0
    pf = (sum(t[1] for t in wins) / abs(sum(t[1] for t in losses))) if losses and sum(t[1] for t in losses) != 0 else 99.0
    net_pnl = bal - 500.0
    pnl_100 = (net_pnl / nt) * 100 if nt > 0 else 0
    tpd = nt / days
    return nt, tpd, nw, nl, wr, w_rat, pf, net_pnl, pnl_100, max_dd

# Load 10 Synthetic Datasets
DATA_DIR = os.path.join(BASE_DIR, "data_synthetic_10x")
csv_files = sorted([f for f in os.listdir(DATA_DIR) if f.endswith(".csv")])

print(f"\nMemuat dan mengevaluasi {len(csv_files)} dataset sintetis 3 bulan...", flush=True)

# First evaluate on MT5 Real OOS (5.000 Bar)
print("\n" + "="*165)
print("HASIL EVALUASI PASAR ASLI MT5 (5.000 BAR OOS / ~52 HARI BURSA) - MURNI 0.01 LOT:")
print(f"{'Model':<16} | {'Mode & Ambang':<22} | {'Trades':<7} | {'Trd/D':<6} | {'W / L':<10} | {'Win Rate':<9} | {'Win/Loss':<9} | {'PF':<6} | {'Net PnL (0.01)':<15} | {'PnL/100':<10} | {'Max DD':<7}")
print("-" * 165)

mt5_evals = [
    ("PRO 73F Master", clf_73, PRO_73_FEATS, "Margin 35% (Sniper)", 35.0, "Margin"),
    ("PRO 73F Master", clf_73, PRO_73_FEATS, "Multiclass 60% (Elite)", 60.0, "Multiclass"),
    ("PRO 73F Master", clf_73, PRO_73_FEATS, "Multiclass 58% (Sniper)", 58.0, "Multiclass"),
    ("PRO 73F Master", clf_73, PRO_73_FEATS, "Directional 58% (Flow)", 58.0, "Directional"),
    ("Skripsi 65F", clf_65, CANONICAL_65, "Directional 58% (Flow)", 58.0, "Directional"),
    ("Skripsi 65F", clf_65, CANONICAL_65, "Multiclass 54% (Balanced)", 54.0, "Multiclass"),
    ("Skripsi 65F", clf_65, CANONICAL_65, "Multiclass 60% (Elite)", 60.0, "Multiclass"),
]

for mdl_name, mdl, feats, m_lbl, th, mode in mt5_evals:
    nt, tpd, nw, nl, wr, w_rat, pf, net_pnl, pnl_100, max_dd = run_candle_streaming(test_df_mt5, mdl, feats, th, mode, days=52.0)
    wl = f"{nw}/{nl}"
    tag = "🟢 [LULUS SEMUA REQ]" if wr >= 65.0 and w_rat >= 2.0 else ""
    print(f"{mdl_name:<16} | {m_lbl:<22} | {nt:<7} | {tpd:>4.1f}   | {wl:<10} | {wr:>6.1f}%  | {w_rat:>5.2f}x Win | {pf:>4.2f}x | ${net_pnl:>+10.2f} USD | ${pnl_100:>+8.2f}  | ${max_dd:>5.2f} {tag}")

# Now evaluate on 10 Synthetic 3-Month Datasets
print("\n" + "="*165)
print("HASIL PENGUJIAN 10X DATASET SINTETIS 3 BULAN (6.000 LILIN M15 / ~62.5 HARI) - MURNI 0.01 LOT:")
print(f"{'Dataset Seed':<16} | {'Model':<15} | {'Trades':<7} | {'Trd/D':<6} | {'W / L':<10} | {'Win Rate':<9} | {'Win/Loss':<9} | {'PF':<6} | {'Net PnL (0.01)':<15} | {'PnL/100':<10} | {'Max DD':<7}")
print("-" * 165)

records_73 = []
records_65 = []

for idx, fname in enumerate(csv_files, 1):
    fpath = os.path.join(DATA_DIR, fname)
    df_raw = pd.read_csv(fpath)
    df_raw['time'] = pd.to_datetime(df_raw['time'])
    df_s = df_raw[['time', 'open', 'high', 'low', 'close', 'tick_volume']].copy().set_index('time')
    df_d = pd.DataFrame({
        'time': df_raw['time'], 'open': df_raw['dxy_open'], 'high': df_raw['dxy_high'],
        'low': df_raw['dxy_low'], 'close': df_raw['dxy_close'], 'tick_volume': df_raw['dxy_volume']
    }).set_index('time')
    
    df_s_73 = extract_73_pro_features(df_s, df_x=df_d)
    
    # Run PRO 73F Master (Multiclass 58% - Sniper Flow)
    nt_73, tpd_73, nw_73, nl_73, wr_73, wrat_73, pf_73, pnl_73, p100_73, dd_73 = run_candle_streaming(df_s_73, clf_73, PRO_73_FEATS, 58.0, "Multiclass", days=62.5)
    # Run Skripsi 65F (Multiclass 54% - Flow)
    nt_65, tpd_65, nw_65, nl_65, wr_65, wrat_65, pf_65, pnl_65, p100_65, dd_65 = run_candle_streaming(df_s_73, clf_65, CANONICAL_65, 54.0, "Multiclass", days=62.5)
    
    records_73.append({'dataset': fname, 'nt': nt_73, 'tpd': tpd_73, 'nw': nw_73, 'nl': nl_73, 'wr': wr_73, 'wrat': wrat_73, 'pf': pf_73, 'pnl': pnl_73, 'p100': p100_73, 'dd': dd_73})
    records_65.append({'dataset': fname, 'nt': nt_65, 'tpd': tpd_65, 'nw': nw_65, 'nl': nl_65, 'wr': wr_65, 'wrat': wrat_65, 'pf': pf_65, 'pnl': pnl_65, 'p100': p100_65, 'dd': dd_65})
    
    seed_str = f"Seed #{idx:02d} ({fname[-7:-4]})"
    wl_73 = f"{nw_73}/{nl_73}"
    wl_65 = f"{nw_65}/{nl_65}"
    print(f"{seed_str:<16} | {'PRO 73F Master':<15} | {nt_73:<7} | {tpd_73:>4.1f}   | {wl_73:<10} | {wr_73:>6.1f}%  | {wrat_73:>5.2f}x Win | {pf_73:>4.2f}x | ${pnl_73:>+10.2f} USD | ${p100_73:>+8.2f}  | ${dd_73:>5.2f}")
    print(f"{seed_str:<16} | {'Skripsi 65F':<15} | {nt_65:<7} | {tpd_65:>4.1f}   | {wl_65:<10} | {wr_65:>6.1f}%  | {wrat_65:>5.2f}x Win | {pf_65:>4.2f}x | ${pnl_65:>+10.2f} USD | ${p100_65:>+8.2f}  | ${dd_65:>5.2f}")
    print("-" * 165)

# Calculate 10-Run Averages
df_rec_73 = pd.DataFrame(records_73)
df_rec_65 = pd.DataFrame(records_65)

print("\n" + "="*165)
print("📊 REKAP RATA-RATA AGREGAT 10 KALI PENGUJIAN 3 BULAN (TOTAL 60.000 LILIN M15 / ~625 HARI BURSA):")
print(f"{'Model Evaluasi':<20} | {'Rata2 Trades':<13} | {'Rata2 Trd/D':<12} | {'Rata2 Win Rate':<15} | {'Rata2 Win/Loss':<15} | {'Rata2 PF':<10} | {'Rata2 Net PnL (0.01)':<22} | {'Rata2 Max DD':<12}")
print("-" * 165)
print(f"{'PRO 73F Master':<20} | {df_rec_73['nt'].mean():>7.1f} Trd   | {df_rec_73['tpd'].mean():>5.1f} trd/h   | {df_rec_73['wr'].mean():>6.1f}%         | {df_rec_73['wrat'].mean():>5.2f}x Win        | {df_rec_73['pf'].mean():>4.2f}x     | ${df_rec_73['pnl'].mean():>+11.2f} USD       | ${df_rec_73['dd'].mean():>6.2f} USD")
print(f"{'Skripsi 65F':<20} | {df_rec_65['nt'].mean():>7.1f} Trd   | {df_rec_65['tpd'].mean():>5.1f} trd/h   | {df_rec_65['wr'].mean():>6.1f}%         | {df_rec_65['wrat'].mean():>5.2f}x Win        | {df_rec_65['pf'].mean():>4.2f}x     | ${df_rec_65['pnl'].mean():>+11.2f} USD       | ${df_rec_65['dd'].mean():>6.2f} USD")
print("="*165)

df_rec_73.to_csv(os.path.join(BASE_DIR, "scratch", "simulation_10x_results_pro73.csv"), index=False)
df_rec_65.to_csv(os.path.join(BASE_DIR, "scratch", "simulation_10x_results_skripsi65.csv"), index=False)
print("✅ Hasil 10x simulasi tersimpan rapi di scratch/!")
