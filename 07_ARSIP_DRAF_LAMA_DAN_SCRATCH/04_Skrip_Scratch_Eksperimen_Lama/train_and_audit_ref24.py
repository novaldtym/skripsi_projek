import sys, os, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")

import MetaTrader5 as mt5
import pandas as pd
import numpy as np
import joblib
from lightgbm import LGBMClassifier
import real_macro_pipeline as rmp

print("="*115)
print("TRAINING & AUDITING MODEL REF 24 (QUANT-TRADER RUNAWAY MOMENTUM ENHANCED)")
print("Addressing the Runaway Parabolic Trend Weakness Purely In-Model (Zero External Filters)")
print("="*115)

# Fetch MT5 Data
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
mt5.shutdown()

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

# 1. Add Ref 23 features
close = df_feats['close'].values; high = df_feats['high'].values; low = df_feats['low'].values; open_p = df_feats['open'].values
s_high_40 = df_feats['high'].rolling(40, min_periods=20).max().values
s_low_40  = df_feats['low'].rolling(40, min_periods=20).min().values
s_range_40 = np.maximum(s_high_40 - s_low_40, 0.01)
pd_ratio = np.clip((close - s_low_40) / s_range_40, 0.0, 1.0)
df_feats['PD_Array_Ratio'] = pd_ratio

atr_14 = df_feats['ATR_14'].values if 'ATR_14' in df_feats.columns else np.maximum(high - low, 1.0)
candle_range = np.maximum(high - low, 0.01)
up_wick = np.maximum(0.0, high - np.maximum(open_p, close))
lo_wick = np.maximum(0.0, np.minimum(open_p, close) - low)
up_wick_ratio = up_wick / candle_range
lo_wick_ratio = lo_wick / candle_range

df_feats['Anti_FOMO_Exhaustion_Bull'] = np.where(close > open_p, np.maximum(0.0, (close - open_p) / (atr_14 + 1e-6) - 1.0), 0.0)
df_feats['Anti_FOMO_Exhaustion_Bear'] = np.where(close < open_p, np.maximum(0.0, (open_p - close) / (atr_14 + 1e-6) - 1.0), 0.0)
df_feats['Rejection_Wick_Floor'] = np.where(pd_ratio < 0.35, lo_wick_ratio, 0.0)
df_feats['Rejection_Wick_Ceiling'] = np.where(pd_ratio > 0.65, up_wick_ratio, 0.0)

s_high_10 = df_feats['high'].shift(1).rolling(10, min_periods=5).max().values
s_low_10  = df_feats['low'].shift(1).rolling(10, min_periods=5).min().values
sweep_bear = np.where((high > s_high_10) & (close < s_high_10) & (up_wick_ratio >= 0.30), 1.0, 0.0)
sweep_bull = np.where((low < s_low_10) & (close > s_low_10) & (lo_wick_ratio >= 0.30), 1.0, 0.0)
df_feats['Liquidity_Sweep_Signal'] = sweep_bull - sweep_bear

# 2. Add 2 New Features for Ref 24 (Runaway Momentum Expansion)
atr_ma = df_feats['ATR_14'].rolling(20, min_periods=5).mean().values
atr_expansion = np.where(atr_ma > 0, atr_14 / (atr_ma + 1e-6), 1.0)
df_feats['ATR_Expansion_Ratio'] = atr_expansion

roc_3 = (close - df_feats['close'].shift(3).values) / (df_feats['close'].shift(3).values + 1e-6)
h1_bull = df_feats['Trend_H1_Bull'].values if 'Trend_H1_Bull' in df_feats.columns else np.zeros(len(close))
h4_bull = df_feats['Trend_H4_Bull'].values if 'Trend_H4_Bull' in df_feats.columns else np.zeros(len(close))

runaway_bull = np.where((roc_3 > 0.002) & (atr_expansion > 1.15) & (h1_bull == 1) & (up_wick_ratio < 0.25), 1.0, 0.0)
runaway_bear = np.where((roc_3 < -0.002) & (atr_expansion > 1.15) & (h1_bull == 0) & (lo_wick_ratio < 0.25), 1.0, 0.0)

df_feats['Runaway_Momentum_Bull'] = runaway_bull
df_feats['Runaway_Momentum_Bear'] = runaway_bear

FEATS_REF_24 = rmp.FEATS_PRO_73 + [
    'PD_Array_Ratio', 'Anti_FOMO_Exhaustion_Bull', 'Anti_FOMO_Exhaustion_Bear',
    'Rejection_Wick_Floor', 'Rejection_Wick_Ceiling', 'Liquidity_Sweep_Signal',
    'ATR_Expansion_Ratio', 'Runaway_Momentum_Bull', 'Runaway_Momentum_Bear'
]

print(f"Ref 24 Total Features: {len(FEATS_REF_24)} Features")

# 3. Labeling with In-Model Runaway Momentum Logic
test_len = 5000
buffer = 32
train_len = len(df_feats) - test_len - buffer

train_df = df_feats.iloc[:train_len].copy()
test_df  = df_feats.iloc[-test_len:].copy()

HORIZON = 8
TP = 8.50
SL = 6.50
FRICTION = 0.35

c_tr = train_df['close'].values; h_tr = train_df['high'].values; l_tr = train_df['low'].values
n_tr = len(c_tr)
y_tr = np.zeros(n_tr, dtype=int)
w_tr = np.ones(n_tr, dtype=float)

pd_tr = train_df['PD_Array_Ratio'].values
ex_bull_tr = train_df['Anti_FOMO_Exhaustion_Bull'].values
ex_bear_tr = train_df['Anti_FOMO_Exhaustion_Bear'].values
rej_fl_tr = train_df['Rejection_Wick_Floor'].values
rej_cl_tr = train_df['Rejection_Wick_Ceiling'].values
sweep_tr = train_df['Liquidity_Sweep_Signal'].values
run_bull_tr = train_df['Runaway_Momentum_Bull'].values
run_bear_tr = train_df['Runaway_Momentum_Bear'].values

dist_res = train_df['Dist_Resistance'].values
dist_sup = train_df['Dist_Support'].values

for i in range(n_tr - HORIZON):
    c0 = c_tr[i]
    b_hit = 0; s_hit = 0
    for s in range(1, HORIZON + 1):
        if l_tr[i + s] <= c0 - SL: b_hit = -1; break
        if h_tr[i + s] >= c0 + TP: b_hit = 1; break
    for s in range(1, HORIZON + 1):
        if h_tr[i + s] >= c0 + SL: s_hit = -1; break
        if l_tr[i + s] <= c0 - TP: s_hit = 1; break

    # RUNAWAY MOMENTUM BREAKOUT (SOLVING THE PARABOLIC WEAKNESS)
    # If strong runaway momentum is confirmed, allow BUY even in Premium, or SELL even in Discount
    if run_bull_tr[i] == 1.0 and b_hit == 1 and s_hit != 1:
        y_tr[i] = 1
        w_tr[i] = 2.4 # Reward valid runaway continuation
        continue
    if run_bear_tr[i] == 1.0 and s_hit == 1 and b_hit != 1:
        y_tr[i] = 2
        w_tr[i] = 2.4 # Reward valid runaway continuation
        continue

    # NORMAL QUANT-TRADER EXHAUSTION GATES (Anti-FOMO without runaway momentum)
    if pd_tr[i] > 0.75 or ex_bull_tr[i] > 0.3 or dist_res[i] < 0.0015:
        if b_hit != 1 or s_hit == 1:
            y_tr[i] = 0; w_tr[i] = 3.0; continue
        elif b_hit == 1:
            w_tr[i] = 0.5
            
    if pd_tr[i] < 0.25 or ex_bear_tr[i] > 0.3 or dist_sup[i] < 0.0015:
        if s_hit != 1 or b_hit == 1:
            y_tr[i] = 0; w_tr[i] = 3.0; continue
        elif s_hit == 1:
            w_tr[i] = 0.5

    # ELITE ABSORPTION REVERSALS
    if (rej_fl_tr[i] > 0.25 or sweep_tr[i] == 1.0 or pd_tr[i] < 0.30) and b_hit == 1 and s_hit != 1:
        y_tr[i] = 1; w_tr[i] = 2.6; continue
    if (rej_cl_tr[i] > 0.25 or sweep_tr[i] == -1.0 or pd_tr[i] > 0.70) and s_hit == 1 and b_hit != 1:
        y_tr[i] = 2; w_tr[i] = 2.6; continue

    # OPEN SPACE MOMENTUM
    if b_hit == 1 and s_hit != 1: y_tr[i] = 1; w_tr[i] = 1.2
    elif s_hit == 1 and b_hit != 1: y_tr[i] = 2; w_tr[i] = 1.2
    else: y_tr[i] = 0; w_tr[i] = 1.8 if (b_hit == -1 and s_hit == -1) else 1.0

# 4. Train Ref 24
params = {
    'objective': 'multiclass', 'num_class': 3, 'n_estimators': 300,
    'learning_rate': 0.03, 'max_depth': 6, 'num_leaves': 35,
    'min_child_samples': 40, 'subsample': 0.8, 'colsample_bytree': 0.8,
    'reg_alpha': 0.6, 'reg_lambda': 2.0, 'random_state': 42,
    'n_jobs': -1, 'verbose': -1
}

print("Training Model Ref 24 (Quant-Trader Runaway Enhanced)...")
clf_24 = LGBMClassifier(**params)
clf_24.fit(train_df[FEATS_REF_24].values, y_tr, sample_weight=w_tr)

joblib.dump(clf_24, 'model_m15_pro_82f_quant_trader_v24.pkl')
print("Model Ref 24 saved to model_m15_pro_82f_quant_trader_v24.pkl")

# 5. Benchmark Ref 20 vs Ref 23 vs Ref 24
clf_20 = joblib.load('model_m15_pro_73f_real_macro_v20.pkl')
clf_23 = joblib.load('model_m15_pro_79f_quant_trader_v23.pkl')

FEATS_REF_23 = rmp.FEATS_PRO_73 + [
    'PD_Array_Ratio', 'Anti_FOMO_Exhaustion_Bull', 'Anti_FOMO_Exhaustion_Bear',
    'Rejection_Wick_Floor', 'Rejection_Wick_Ceiling', 'Liquidity_Sweep_Signal'
]

def sim_single(model, df_eval, feats, th_pct=54.5, horizon=8):
    c_arr = df_eval['close'].values; h_arr = df_eval['high'].values; l_arr = df_eval['low'].values
    n = len(c_arr)
    probs = model.predict_proba(df_eval[feats].values)
    th = th_pct / 100.0
    trades = []; i = 0
    while i < n:
        pb = probs[i, 1]; ps = probs[i, 2]; ph = probs[i, 0]
        direction = 0
        if pb >= th and pb > ps and pb > ph: direction = 1
        elif ps >= th and ps > pb and ps > ph: direction = 2
        if direction == 0: i += 1; continue
        c0 = c_arr[i]; bars_held = 0; pnl = 0.0; hit = False
        for s in range(1, horizon + 1):
            if i + s >= n: break
            bars_held = s
            cur_h = h_arr[i + s]; cur_l = l_arr[i + s]
            if direction == 1:
                if cur_l <= c0 - SL: pnl = -SL - FRICTION; hit = True; break
                elif cur_h >= c0 + TP: pnl = TP - FRICTION; hit = True; break
            else:
                if cur_h >= c0 + SL: pnl = -SL - FRICTION; hit = True; break
                elif cur_l <= c0 - TP: pnl = TP - FRICTION; hit = True; break
        if not hit:
            last_idx = min(i + horizon, n - 1)
            bars_held = last_idx - i
            diff = (c_arr[last_idx] - c0) if direction == 1 else (c0 - c_arr[last_idx])
            pnl = diff - FRICTION
        trades.append(pnl)
        i += max(1, bars_held)
    wins = [p for p in trades if p > 0.25]; losses = [p for p in trades if p < 0.0]
    wr = len(wins)/(len(wins)+len(losses))*100 if (len(wins)+len(losses))>0 else 0
    tot_w = sum(wins); tot_l = abs(sum(losses))
    pf = tot_w/tot_l if tot_l > 0 else 99.0
    eq = np.cumsum(trades); peak = np.maximum.accumulate(eq)
    max_dd = np.max(peak - eq) if len(eq) > 0 else 0
    return {'trades': len(trades), 'win': len(wins), 'loss': len(losses), 'wr': wr, 'pnl': sum(trades), 'pf': pf, 'max_dd': max_dd}

print("\n" + "="*125)
print("HEAD-TO-HEAD BENCHMARK: REF 20 VS REF 23 VS REF 24 (5,000 OOS BARS)")
print("="*125)
print(f"{'Model':<30} | {'Thresh':<7} | {'Trades':<7} | {'Win/Loss':<10} | {'Win Rate':<9} | {'Net PnL ($)':<12} | {'PF':<6} | {'Max DD ($)'}")
print("-" * 125)

for th in [54.5, 58.0, 60.0]:
    for name, m, f in [
        ("Ref 20 (PRO 73F Baseline)", clf_20, rmp.FEATS_PRO_73),
        ("Ref 23 (Quant-Trader 79F)", clf_23, FEATS_REF_23),
        ("Ref 24 (Runaway Momentum 82F)", clf_24, FEATS_REF_24)
    ]:
        res = sim_single(m, test_df, f, th, horizon=8)
        wl = f"{res['win']}/{res['loss']}"
        print(f"{name:<30} | {th:>5.1f}% | {res['trades']:>7} | {wl:<10} | {res['wr']:>7.1f}% | ${res['pnl']:>+10.2f} | {res['pf']:>5.2f} | ${res['max_dd']:>8.2f}")
    print("-" * 125)

