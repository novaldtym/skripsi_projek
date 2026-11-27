import sys, os, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")

import MetaTrader5 as mt5
import pandas as pd
import numpy as np
import joblib
import real_macro_pipeline as rmp

print("="*115)
print("TEST 1: REF 23 DUMMY DATA VALIDATION (5,000 BARS SYNTHETIC RANDOM WALK / BROWNIAN MOTION)")
print("="*115)

# Load Models
clf_19 = joblib.load('model_m15_skripsi_65f_real_macro_v19.pkl')
clf_20 = joblib.load('model_m15_pro_73f_real_macro_v20.pkl')
clf_23 = joblib.load('model_m15_pro_79f_quant_trader_v23.pkl')

FEATS_REF_23 = rmp.FEATS_PRO_73 + [
    'PD_Array_Ratio',
    'Anti_FOMO_Exhaustion_Bull',
    'Anti_FOMO_Exhaustion_Bear',
    'Rejection_Wick_Floor',
    'Rejection_Wick_Ceiling',
    'Liquidity_Sweep_Signal'
]

# Generate 5,000 bars Synthetic Geometric Brownian Motion (Dummy Data)
np.random.seed(999)
n_dummy = 5000
dt_rng = pd.date_range("2025-01-01", periods=n_dummy, freq="15min")

# Random walk returns: pure noise, zero edge
returns = np.random.normal(0, 0.0015, n_dummy)
price_path = 2700.0 * np.exp(np.cumsum(returns))

dummy_df = pd.DataFrame(index=dt_rng)
dummy_df['open'] = price_path
noise_h = np.random.exponential(1.5, n_dummy)
noise_l = np.random.exponential(1.5, n_dummy)
dummy_df['high'] = dummy_df['open'] + noise_h
dummy_df['low'] = dummy_df['open'] - noise_l
dummy_df['close'] = dummy_df['open'] + np.random.uniform(-1.0, 1.0, n_dummy)
dummy_df['tick_volume'] = np.random.randint(100, 3000, n_dummy)

# Extract features on dummy data
dummy_feats = rmp.extract_real_macro_features(dummy_df)

# Add 6 Quant-Trader features
close = dummy_feats['close'].values
high  = dummy_feats['high'].values
low   = dummy_feats['low'].values
open_p = dummy_feats['open'].values

s_high_40 = dummy_feats['high'].rolling(40, min_periods=20).max().values
s_low_40  = dummy_feats['low'].rolling(40, min_periods=20).min().values
s_range_40 = np.maximum(s_high_40 - s_low_40, 0.01)

pd_ratio = np.clip((close - s_low_40) / s_range_40, 0.0, 1.0)
dummy_feats['PD_Array_Ratio'] = pd_ratio

atr_14 = dummy_feats['ATR_14'].values if 'ATR_14' in dummy_feats.columns else np.maximum(high - low, 1.0)
candle_range = np.maximum(high - low, 0.01)
up_wick = np.maximum(0.0, high - np.maximum(open_p, close))
lo_wick = np.maximum(0.0, np.minimum(open_p, close) - low)
up_wick_ratio = up_wick / candle_range
lo_wick_ratio = lo_wick / candle_range

dummy_feats['Anti_FOMO_Exhaustion_Bull'] = np.where(close > open_p, np.maximum(0.0, (close - open_p) / (atr_14 + 1e-6) - 1.0), 0.0)
dummy_feats['Anti_FOMO_Exhaustion_Bear'] = np.where(close < open_p, np.maximum(0.0, (open_p - close) / (atr_14 + 1e-6) - 1.0), 0.0)
dummy_feats['Rejection_Wick_Floor'] = np.where(pd_ratio < 0.35, lo_wick_ratio, 0.0)
dummy_feats['Rejection_Wick_Ceiling'] = np.where(pd_ratio > 0.65, up_wick_ratio, 0.0)

s_high_10 = dummy_feats['high'].shift(1).rolling(10, min_periods=5).max().values
s_low_10  = dummy_feats['low'].shift(1).rolling(10, min_periods=5).min().values
sweep_bear = np.where((high > s_high_10) & (close < s_high_10) & (up_wick_ratio >= 0.30), 1.0, 0.0)
sweep_bull = np.where((low < s_low_10) & (close > s_low_10) & (lo_wick_ratio >= 0.30), 1.0, 0.0)
dummy_feats['Liquidity_Sweep_Signal'] = sweep_bull - sweep_bear

def run_simulation(model, df_eval, feats, threshold_pct, tp=8.50, sl=6.50, friction=0.35, max_horizon=8):
    c_arr = df_eval['close'].values
    h_arr = df_eval['high'].values
    l_arr = df_eval['low'].values
    n = len(c_arr)
    
    X = df_eval[feats].values
    probs = model.predict_proba(X)
    
    trades = []
    equity = 500.0
    eq_curve = [equity]
    
    in_pos = False
    pos_type = 0
    entry_p = 0.0
    entry_idx = 0
    th_dec = threshold_pct / 100.0
    
    for i in range(n):
        if not in_pos:
            p_hold = probs[i, 0]
            p_buy  = probs[i, 1]
            p_sell = probs[i, 2]
            
            if p_buy >= th_dec and p_buy > p_sell and p_buy > p_hold:
                in_pos = True
                pos_type = 1
                entry_p = c_arr[i]
                entry_idx = i
            elif p_sell >= th_dec and p_sell > p_buy and p_sell > p_hold:
                in_pos = True
                pos_type = 2
                entry_p = c_arr[i]
                entry_idx = i
        else:
            cur_h = h_arr[i]
            cur_l = l_arr[i]
            cur_c = c_arr[i]
            bars_held = i - entry_idx
            
            hit_exit = False
            real_pnl = 0.0
            
            if pos_type == 1:
                if cur_l <= entry_p - sl:
                    real_pnl = -sl - friction
                    hit_exit = True
                elif cur_h >= entry_p + tp:
                    real_pnl = tp - friction
                    hit_exit = True
                elif bars_held >= max_horizon:
                    diff = cur_c - entry_p
                    real_pnl = diff - friction
                    hit_exit = True
            elif pos_type == 2:
                if cur_h >= entry_p + sl:
                    real_pnl = -sl - friction
                    hit_exit = True
                elif cur_l <= entry_p - tp:
                    real_pnl = tp - friction
                    hit_exit = True
                elif bars_held >= max_horizon:
                    diff = entry_p - cur_c
                    real_pnl = diff - friction
                    hit_exit = True
                    
            if hit_exit:
                equity += real_pnl
                trades.append(real_pnl)
                in_pos = False
        eq_curve.append(equity)
        
    n_t = len(trades)
    if n_t == 0:
        return {'trades': 0, 'win': 0, 'loss': 0, 'wr': 0, 'pf': 0, 'pnl': 0, 'max_dd': 0}
        
    wins = [p for p in trades if p > 0.25]
    losses = [p for p in trades if p < 0.0]
    n_w = len(wins)
    n_l = len(losses)
    wr = (n_w / (n_w + n_l) * 100.0) if (n_w + n_l) > 0 else 0.0
    tot_win = sum(wins)
    tot_loss = abs(sum(losses))
    pf = (tot_win / tot_loss) if tot_loss > 0 else 99.0
    net_pnl = sum(trades)
    
    eq_arr = np.array(eq_curve)
    peak = np.maximum.accumulate(eq_arr)
    dd = peak - eq_arr
    max_dd = np.max(dd)
    
    return {'trades': n_t, 'win': n_w, 'loss': n_l, 'wr': wr, 'pf': pf, 'pnl': net_pnl, 'max_dd': max_dd}

print(f"{'Model':<28} | {'Thresh':<7} | {'Trades':<7} | {'Win/Loss':<10} | {'Win Rate':<9} | {'Net PnL':<12} | {'PF':<6} | {'Max DD':<9}")
print("-" * 105)
for th in [54.5, 58.0, 60.0]:
    for name, m, f in [
        ("Ref 19 (Skripsi 65F)", clf_19, rmp.FEATS_SKRIPSI_65),
        ("Ref 20 (PRO 73F)", clf_20, rmp.FEATS_PRO_73),
        ("Ref 23 (Quant-Trader 79F)", clf_23, FEATS_REF_23)
    ]:
        res = run_simulation(m, dummy_feats, f, th)
        wl = f"{res['win']}/{res['loss']}"
        print(f"{name:<28} | {th:>5.1f}% | {res['trades']:>7} | {wl:<10} | {res['wr']:>7.1f}% | ${res['pnl']:>+10.2f} | {res['pf']:>5.2f} | ${res['max_dd']:>7.2f}")
    print("-" * 105)

