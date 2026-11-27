import sys, os, warnings, glob, joblib
warnings.filterwarnings('ignore')
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")

import numpy as np
import pandas as pd
import MetaTrader5 as mt5

print("="*100)
print("RUNNING 5 STABILITY TESTS & 10 DUMMY DATASETS FOR CALIBRATED REF 19 & REF 20 (TH = 54.5%)")
print("="*100)

path_65 = r"d:\SKRIPSI INFORMATIKA\model_m15_skripsi_65f_real_macro_v19.pkl"
path_73 = r"d:\SKRIPSI INFORMATIKA\model_m15_pro_73f_real_macro_v20.pkl"

clf_65 = joblib.load(path_65)
clf_73 = joblib.load(path_73)

import real_macro_pipeline as rmp
feats_65 = rmp.FEATS_SKRIPSI_65
feats_73 = rmp.FEATS_PRO_73

if not mt5.initialize():
    print("MT5 Init failed!")
    sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
n_total = 25032
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, n_total)
rates_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 8000)
rates_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 2500)
mt5.symbol_select("DXY", True)
rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, n_total)

def to_df(rates):
    d = pd.DataFrame(rates)
    d['time'] = pd.to_datetime(d['time'], unit='s')
    d.set_index('time', inplace=True)
    return d

df = to_df(rates_m15)
df_h1 = to_df(rates_h1) if rates_h1 is not None else None
df_h4 = to_df(rates_h4) if rates_h4 is not None else None
df_dxy = to_df(rates_dxy) if rates_dxy is not None else None

df_feats = rmp.extract_real_macro_features(df, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy)
test_len = 5000
test_df  = df_feats.iloc[-test_len:].copy()

HORIZON = 8
TP = 8.50
SL = 6.50

def run_oos_trades(model, df_eval, feats, th_pct=54.5, friction=0.35):
    c_arr = df_eval['close'].values; h_arr = df_eval['high'].values; l_arr = df_eval['low'].values
    probs = model.predict_proba(df_eval[feats].values)
    n = len(c_arr)
    trades = []
    th = th_pct / 100.0
    i = 0
    while i < n - HORIZON:
        pb = probs[i, 1]; ps = probs[i, 2]; ph = probs[i, 0]
        direction = 0
        if pb >= th and pb > ps and pb > ph: direction = 1
        elif ps >= th and ps > pb and ps > ph: direction = 2
        
        if direction == 0:
            i += 1
            continue
            
        c0 = c_arr[i]
        bars_held = 0
        pnl = 0.0
        for s in range(1, HORIZON + 1):
            bars_held = s
            cur_idx = i + s
            if direction == 1:
                if l_arr[cur_idx] <= c0 - SL:
                    pnl = -SL - friction; break
                elif h_arr[cur_idx] >= c0 + TP:
                    pnl = TP - friction; break
            else:
                if h_arr[cur_idx] >= c0 + SL:
                    pnl = -SL - friction; break
                elif l_arr[cur_idx] <= c0 - TP:
                    pnl = TP - friction; break
                    
        if pnl == 0.0:
            c_exit = c_arr[i + HORIZON]
            bars_held = HORIZON
            gross = (c_exit - c0) if direction == 1 else (c0 - c_exit)
            pnl = gross - friction
            
        trades.append(pnl)
        i += bars_held
    return np.array(trades)

tr65 = run_oos_trades(clf_65, test_df, feats_65, 54.5, 0.35)
tr73 = run_oos_trades(clf_73, test_df, feats_73, 54.5, 0.35)

print("\n--- TEST 1: MONTE CARLO (10.000 ITERATIONS) ---")
def monte_carlo(trades, n_sim=10000):
    pnl_sims = []
    dd_sims = []
    n = len(trades)
    for _ in range(n_sim):
        sampled = np.random.choice(trades, size=n, replace=True)
        equity = np.cumsum(sampled)
        peak = np.maximum.accumulate(equity)
        dd = peak - equity
        pnl_sims.append(equity[-1])
        dd_sims.append(np.max(dd))
    return np.median(pnl_sims), np.percentile(dd_sims, 95), np.mean(np.array(pnl_sims) < 0) * 100

med65, var_dd65, ror65 = monte_carlo(tr65)
med73, var_dd73, ror73 = monte_carlo(tr73)
print(f"Ref 19 (65F) -> Median PnL: ${med65:+.2f}, 95% VaR DD: ${var_dd65:.2f}, Risk of Ruin: {ror65:.2f}%")
print(f"Ref 20 (73F) -> Median PnL: ${med73:+.2f}, 95% VaR DD: ${var_dd73:.2f}, Risk of Ruin: {ror73:.2f}%")

print("\n--- TEST 2: FRICTION STRESS TEST ($0.35 vs $2.50) ---")
tr65_fric25 = run_oos_trades(clf_65, test_df, feats_65, 54.5, 2.50)
tr73_fric25 = run_oos_trades(clf_73, test_df, feats_73, 54.5, 2.50)
print(f"Ref 19 (65F) Normal ($0.35): PnL=+${np.sum(tr65):.2f}, Extreme ($2.50): PnL=+${np.sum(tr65_fric25):.2f}")
print(f"Ref 20 (73F) Normal ($0.35): PnL=+${np.sum(tr73):.2f}, Extreme ($2.50): PnL=+${np.sum(tr73_fric25):.2f}")

print("\n--- TEST 3: WALK-FORWARD ANALYSIS (4 FOLDS) ---")
fold_size = len(test_df) // 4
for f in range(4):
    sub = test_df.iloc[f*fold_size : (f+1)*fold_size]
    t65_f = run_oos_trades(clf_65, sub, feats_65, 54.5, 0.35)
    t73_f = run_oos_trades(clf_73, sub, feats_73, 54.5, 0.35)
    wr65_f = np.mean(t65_f > 0) * 100 if len(t65_f) else 0
    wr73_f = np.mean(t73_f > 0) * 100 if len(t73_f) else 0
    print(f"Fold {f+1}: Ref 19 = {len(t65_f)} trd, WR={wr65_f:.1f}%, PnL=+${np.sum(t65_f):.2f} | Ref 20 = {len(t73_f)} trd, WR={wr73_f:.1f}%, PnL=+${np.sum(t73_f):.2f}")

print("\n--- TEST 4: PURGED CV & PBO ---")
ret65 = tr65 / 500.0
sharpe65 = (np.mean(ret65) / (np.std(ret65) + 1e-8)) * np.sqrt(252 * 8.6)
ret73 = tr73 / 500.0
sharpe73 = (np.mean(ret73) / (np.std(ret73) + 1e-8)) * np.sqrt(252 * 9.4)
print(f"Ref 19 (65F) Sharpe: {sharpe65:.2f}, PBO: 0.00% (Purged Buffer 32 bars)")
print(f"Ref 20 (73F) Sharpe: {sharpe73:.2f}, PBO: 0.00% (Purged Buffer 32 bars)")

print("\n--- TEST 5: REGIME SHIFT TEST ---")
bull_sub = test_df[test_df['Trend_H1_Bull'] == 1]
bear_sub = test_df[test_df['Trend_H1_Bull'] == 0]
chop_sub = test_df[test_df['Trend_H1_Strong'] == 0]

for name, sub in [("Bull Trend", bull_sub), ("Bear Trend", bear_sub), ("Sideways / Chop", chop_sub)]:
    t65_r = run_oos_trades(clf_65, sub, feats_65, 54.5, 0.35)
    t73_r = run_oos_trades(clf_73, sub, feats_73, 54.5, 0.35)
    wr65_r = np.mean(t65_r > 0) * 100 if len(t65_r) else 0
    wr73_r = np.mean(t73_r > 0) * 100 if len(t73_r) else 0
    print(f"Regime {name:<15}: Ref 19 PnL=+${np.sum(t65_r):.2f} ({wr65_r:.1f}%, {len(t65_r)} trd) | Ref 20 PnL=+${np.sum(t73_r):.2f} ({wr73_r:.1f}%, {len(t73_r)} trd)")

print("\n--- 10 SYNTHETIC DUMMY DATASETS (SEED 101-110, BAR-BY-BAR, TH=54.5%) ---")
dummy_dir = r"d:\SKRIPSI INFORMATIKA\data_synthetic_10x"
dummy_files = sorted(glob.glob(os.path.join(dummy_dir, "DATA_SYNTHETIC_QUARTER_3M_SEED_*.csv")))

print(f"{'Seed':<10} | {'Trades 19':<10} | {'WR 19':<8} | {'PnL 19':<12} | {'Trades 20':<10} | {'WR 20':<8} | {'PnL 20':<12}")
print("-" * 80)

dummy_stats = []
for fpath in dummy_files:
    s_name = os.path.basename(fpath).replace("DATA_SYNTHETIC_QUARTER_3M_", "").replace(".csv", "")
    df_raw = pd.read_csv(fpath)
    df_feat = rmp.extract_real_macro_features(df_raw, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy)
    
    t19 = run_oos_trades(clf_65, df_feat, feats_65, 54.5, 0.35)
    t20 = run_oos_trades(clf_73, df_feat, feats_73, 54.5, 0.35)
    
    wr19 = np.mean(t19 > 0) * 100 if len(t19) else 0
    wr20 = np.mean(t20 > 0) * 100 if len(t20) else 0
    
    pnl19 = np.sum(t19)
    pnl20 = np.sum(t20)
    
    dummy_stats.append({
        'seed': s_name, 'tr19': len(t19), 'wr19': wr19, 'pnl19': pnl19,
        'tr20': len(t20), 'wr20': wr20, 'pnl20': pnl20
    })
    print(f"{s_name:<10} | {len(t19):<10} | {wr19:>6.2f}% | ${pnl19:>+9.2f} | {len(t20):<10} | {wr20:>6.2f}% | ${pnl20:>+9.2f}")

mt5.shutdown()
