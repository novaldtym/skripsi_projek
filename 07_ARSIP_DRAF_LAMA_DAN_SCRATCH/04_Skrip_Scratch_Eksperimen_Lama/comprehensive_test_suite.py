import sys, os, glob, joblib, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")

import pandas as pd
import numpy as np
import MetaTrader5 as mt5
import real_macro_pipeline as rmp

print("="*115)
print("COMPREHENSIVE SCIENTIFIC AUDIT SUITE")
print("1. REF 23 ON 10 DUMMY DATASETS (SEED 101-110)")
print("2. REF 19: HORIZON 5 VS HORIZON 8 COMPARISON")
print("3. SINGLE-POSITION VS UNRESTRICTED MULTI-POSITION")
print("="*115)

clf_19 = joblib.load('model_m15_skripsi_65f_real_macro_v19.pkl')
clf_20 = joblib.load('model_m15_pro_73f_real_macro_v20.pkl')
clf_23 = joblib.load('model_m15_pro_79f_quant_trader_v23.pkl')

feats_19 = rmp.FEATS_SKRIPSI_65
feats_20 = rmp.FEATS_PRO_73
feats_23 = rmp.FEATS_PRO_73 + [
    'PD_Array_Ratio', 'Anti_FOMO_Exhaustion_Bull', 'Anti_FOMO_Exhaustion_Bear',
    'Rejection_Wick_Floor', 'Rejection_Wick_Ceiling', 'Liquidity_Sweep_Signal'
]

# Helper to enrich dataframe with Ref 23 features
def add_ref23_features(df_in):
    d = df_in.copy()
    c = d['close'].values; h = d['high'].values; l = d['low'].values; o = d['open'].values
    s_h40 = d['high'].rolling(40, min_periods=20).max().values
    s_l40 = d['low'].rolling(40, min_periods=20).min().values
    s_rng = np.maximum(s_h40 - s_l40, 0.01)
    pd_r = np.clip((c - s_l40) / s_rng, 0.0, 1.0)
    d['PD_Array_Ratio'] = pd_r
    
    atr = d['ATR_14'].values if 'ATR_14' in d.columns else np.maximum(h - l, 1.0)
    cr = np.maximum(h - l, 0.01)
    up_w = np.maximum(0.0, h - np.maximum(o, c))
    lo_w = np.maximum(0.0, np.minimum(o, c) - l)
    up_rat = up_w / cr
    lo_rat = lo_w / cr
    
    d['Anti_FOMO_Exhaustion_Bull'] = np.where(c > o, np.maximum(0.0, (c - o) / (atr + 1e-6) - 1.0), 0.0)
    d['Anti_FOMO_Exhaustion_Bear'] = np.where(c < o, np.maximum(0.0, (o - c) / (atr + 1e-6) - 1.0), 0.0)
    d['Rejection_Wick_Floor'] = np.where(pd_r < 0.35, lo_rat, 0.0)
    d['Rejection_Wick_Ceiling'] = np.where(pd_r > 0.65, up_rat, 0.0)
    
    s_h10 = d['high'].shift(1).rolling(10, min_periods=5).max().values
    s_l10 = d['low'].shift(1).rolling(10, min_periods=5).min().values
    sw_bear = np.where((h > s_h10) & (c < s_h10) & (up_rat >= 0.30), 1.0, 0.0)
    sw_bull = np.where((l < s_l10) & (c > s_l10) & (lo_rat >= 0.30), 1.0, 0.0)
    d['Liquidity_Sweep_Signal'] = sw_bull - sw_bear
    return d

def simulate_dataset(model, df_sub, feats, th_pct=54.5, horizon=8, tp=8.50, sl=6.50, friction=0.35, allow_multi=False):
    c_arr = df_sub['close'].values; h_arr = df_sub['high'].values; l_arr = df_sub['low'].values
    n = len(c_arr)
    probs = model.predict_proba(df_sub[feats].values)
    th = th_pct / 100.0
    
    trades = []
    
    if not allow_multi:
        # Single-Position Sequential
        i = 0
        while i < n:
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
            hit = False
            for s in range(1, horizon + 1):
                if i + s >= n: break
                bars_held = s
                cur_h = h_arr[i + s]; cur_l = l_arr[i + s]
                if direction == 1:
                    if cur_l <= c0 - sl: pnl = -sl - friction; hit = True; break
                    elif cur_h >= c0 + tp: pnl = tp - friction; hit = True; break
                else:
                    if cur_h >= c0 + sl: pnl = -sl - friction; hit = True; break
                    elif cur_l <= c0 - tp: pnl = tp - friction; hit = True; break
            if not hit:
                last_idx = min(i + horizon, n - 1)
                bars_held = last_idx - i
                diff = (c_arr[last_idx] - c0) if direction == 1 else (c0 - c_arr[last_idx])
                pnl = diff - friction
                
            trades.append(pnl)
            i += max(1, bars_held)
    else:
        # Multi-Position Unrestricted (Open on every signal candle)
        for i in range(n - horizon):
            pb = probs[i, 1]; ps = probs[i, 2]; ph = probs[i, 0]
            direction = 0
            if pb >= th and pb > ps and pb > ph: direction = 1
            elif ps >= th and ps > pb and ps > ph: direction = 2
            if direction == 0: continue
            
            c0 = c_arr[i]
            pnl = 0.0
            hit = False
            for s in range(1, horizon + 1):
                cur_h = h_arr[i + s]; cur_l = l_arr[i + s]
                if direction == 1:
                    if cur_l <= c0 - sl: pnl = -sl - friction; hit = True; break
                    elif cur_h >= c0 + tp: pnl = tp - friction; hit = True; break
                else:
                    if cur_h >= c0 + sl: pnl = -sl - friction; hit = True; break
                    elif cur_l <= c0 - tp: pnl = tp - friction; hit = True; break
            if not hit:
                last_idx = i + horizon
                diff = (c_arr[last_idx] - c0) if direction == 1 else (c0 - c_arr[last_idx])
                pnl = diff - friction
            trades.append(pnl)
            
    n_t = len(trades)
    if n_t == 0:
        return {'trades': 0, 'wr': 0.0, 'pnl': 0.0, 'pf': 0.0, 'max_dd': 0.0}
    wins = [p for p in trades if p > 0.25]
    losses = [p for p in trades if p < 0.0]
    wr = len(wins) / (len(wins) + len(losses)) * 100.0 if (len(wins) + len(losses)) > 0 else 0.0
    tot_w = sum(wins); tot_l = abs(sum(losses))
    pf = (tot_w / tot_l) if tot_l > 0 else 99.0
    eq = np.cumsum(trades)
    peak = np.maximum.accumulate(eq)
    max_dd = np.max(peak - eq) if len(eq) > 0 else 0.0
    return {'trades': n_t, 'win': len(wins), 'loss': len(losses), 'wr': wr, 'pnl': sum(trades), 'pf': pf, 'max_dd': max_dd}

# ==============================================================================
# TEST 1: REF 23 ON 10 DUMMY DATASETS
# ==============================================================================
print("\n" + "="*115)
print("TEST 1: MODEL REF 23 ON 10 DUMMY SYNTHETIC DATASETS (SEED 101 - 110, TH=54.5%, H=8)")
print("="*115)

dummy_dir = r"d:\SKRIPSI INFORMATIKA\data_synthetic_10x"
dummy_files = sorted(glob.glob(os.path.join(dummy_dir, "DATA_SYNTHETIC_QUARTER_3M_SEED_*.csv")))

results_19 = []
results_20 = []
results_23 = []

print(f"{'Seed':<10} | {'Trades 19':<10} | {'WR 19':<7} | {'PnL 19':<11} | {'Trades 20':<10} | {'WR 20':<7} | {'PnL 20':<11} | {'Trades 23':<10} | {'WR 23':<7} | {'PnL 23':<11}")
print("-" * 115)

for fpath in dummy_files:
    s_name = os.path.basename(fpath).replace("DATA_SYNTHETIC_QUARTER_3M_", "").replace(".csv", "")
    df_raw = pd.read_csv(fpath)
    df_f = rmp.extract_real_macro_features(df_raw)
    df_f23 = add_ref23_features(df_f)
    
    r19 = simulate_dataset(clf_19, df_f, feats_19, 54.5, 8)
    r20 = simulate_dataset(clf_20, df_f, feats_20, 54.5, 8)
    r23 = simulate_dataset(clf_23, df_f23, feats_23, 54.5, 8)
    
    results_19.append(r19); results_20.append(r20); results_23.append(r23)
    
    print(f"{s_name:<10} | {r19['trades']:<10} | {r19['wr']:>5.1f}% | ${r19['pnl']:>+9.2f} | {r20['trades']:<10} | {r20['wr']:>5.1f}% | ${r20['pnl']:>+9.2f} | {r23['trades']:<10} | {r23['wr']:>5.1f}% | ${r23['pnl']:>+9.2f}")

avg_tr19 = np.mean([r['trades'] for r in results_19]); avg_wr19 = np.mean([r['wr'] for r in results_19]); avg_pnl19 = np.mean([r['pnl'] for r in results_19])
avg_tr20 = np.mean([r['trades'] for r in results_20]); avg_wr20 = np.mean([r['wr'] for r in results_20]); avg_pnl20 = np.mean([r['pnl'] for r in results_20])
avg_tr23 = np.mean([r['trades'] for r in results_23]); avg_wr23 = np.mean([r['wr'] for r in results_23]); avg_pnl23 = np.mean([r['pnl'] for r in results_23])

print("-" * 115)
print(f"{'RATA-RATA':<10} | {avg_tr19:<10.0f} | {avg_wr19:>5.1f}% | ${avg_pnl19:>+9.2f} | {avg_tr20:<10.0f} | {avg_wr20:>5.1f}% | ${avg_pnl20:>+9.2f} | {avg_tr23:<10.0f} | {avg_wr23:>5.1f}% | ${avg_pnl23:>+9.2f}")
print("="*115)

# ==============================================================================
# TEST 2 & 3: REAL MT5 DATA (5,000 OOS BARS)
# - HORIZON 5 VS HORIZON 8 FOR REF 19
# - SINGLE-POSITION VS MULTI-POSITION
# ==============================================================================
if not mt5.initialize():
    print("MT5 Init failed!")
    sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 25032)
rates_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 8000)
rates_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 2500)
mt5.symbol_select("DXY", True)
rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 25032)
mt5.shutdown()

def to_df(r):
    d = pd.DataFrame(r); d['time'] = pd.to_datetime(d['time'], unit='s'); d.set_index('time', inplace=True); return d
df = to_df(rates_m15)
df_h1 = to_df(rates_h1) if rates_h1 is not None else None
df_h4 = to_df(rates_h4) if rates_h4 is not None else None
df_dxy = to_df(rates_dxy) if rates_dxy is not None else None

df_feats = rmp.extract_real_macro_features(df, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy)
df_feats23 = add_ref23_features(df_feats)
test_df19 = df_feats.iloc[-5000:].copy()
test_df23 = df_feats23.iloc[-5000:].copy()

print("\n" + "="*115)
print("TEST 2: HORIZON COMPARISON ON REF 19 (5 BARS / 75M VS 8 BARS / 120M) ON 5,000 OOS BARS")
print("="*115)
print(f"{'Model & Config':<32} | {'Horizon':<8} | {'Thresh':<7} | {'Trades':<7} | {'Win Rate':<9} | {'Net PnL ($)':<12} | {'PF':<6} | {'Max DD ($)'}")
print("-" * 105)

for th in [54.5, 60.0]:
    for h_val, h_lbl in [(5, "5 Bars (75m)"), (8, "8 Bars (120m)")]:
        res = simulate_dataset(clf_19, test_df19, feats_19, th, horizon=h_val, allow_multi=False)
        print(f"{'Ref 19 (Skripsi 65F)':<32} | {h_lbl:<8} | {th:>5.1f}% | {res['trades']:>7} | {res['wr']:>7.1f}% | ${res['pnl']:>+10.2f} | {res['pf']:>5.2f} | ${res['max_dd']:>8.2f}")
    print("-" * 105)

print("\n" + "="*115)
print("TEST 3: SINGLE-POSITION (MAX_POS=1) VS UNRESTRICTED MULTI-POSITION (5,000 OOS BARS)")
print("="*115)
print(f"{'Model':<25} | {'Mode':<18} | {'Thresh':<7} | {'Trades':<7} | {'Win Rate':<9} | {'Net PnL ($)':<12} | {'PF':<6} | {'Max DD ($)'}")
print("-" * 105)

for th in [54.5, 60.0]:
    for name, m, df_sub, f in [
        ("Ref 19 (Skripsi 65F)", clf_19, test_df19, feats_19),
        ("Ref 20 (PRO 73F)", clf_20, test_df19, feats_20),
        ("Ref 23 (Quant-Trader 79F)", clf_23, test_df23, feats_23)
    ]:
        r_single = simulate_dataset(m, df_sub, f, th, horizon=8, allow_multi=False)
        r_multi  = simulate_dataset(m, df_sub, f, th, horizon=8, allow_multi=True)
        print(f"{name:<25} | {'Single-Position':<18} | {th:>5.1f}% | {r_single['trades']:>7} | {r_single['wr']:>7.1f}% | ${r_single['pnl']:>+10.2f} | {r_single['pf']:>5.2f} | ${r_single['max_dd']:>8.2f}")
        print(f"{name:<25} | {'Multi-Position':<18} | {th:>5.1f}% | {r_multi['trades']:>7} | {r_multi['wr']:>7.1f}% | ${r_multi['pnl']:>+10.2f} | {r_multi['pf']:>5.2f} | ${r_multi['max_dd']:>8.2f}")
        print("-" * 105)

