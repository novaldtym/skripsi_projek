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
print("LAB R&D: TRAINING & AUDITING MODEL REF 23 (QUANT-TRADER HYBRID INTELLIGENCE)")
print("Combining Machine Learning Multiclass Math with Elite Human Trader Spatial Awareness")
print("Zero External Heuristic Code Filters — 100% In-Model Feature & Cost-Sensitive Matrix")
print("="*115)

# 1. Fetch MT5 Data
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

print("Extracting baseline 73 features...")
df_feats = rmp.extract_real_macro_features(df, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy)

# 2. Add 6 Quant-Trader Spatial Awareness Features (Ref 23)
print("Engineering 6 Quant-Trader Spatial Awareness Features for Ref 23...")
close = df_feats['close'].values
high  = df_feats['high'].values
low   = df_feats['low'].values
open_p = df_feats['open'].values
n_bars = len(df_feats)

# 40-bar swing range for Premium/Discount valuation
s_high_40 = df_feats['high'].rolling(40, min_periods=20).max().values
s_low_40  = df_feats['low'].rolling(40, min_periods=20).min().values
s_range_40 = np.maximum(s_high_40 - s_low_40, 0.01)

# Feature 1: PD Array Ratio (0.0 = deep discount floor, 1.0 = deep premium ceiling)
pd_ratio = np.clip((close - s_low_40) / s_range_40, 0.0, 1.0)
df_feats['PD_Array_Ratio'] = pd_ratio

# ATR 14
atr_14 = df_feats['ATR_14'].values if 'ATR_14' in df_feats.columns else np.maximum(high - low, 1.0)

# Feature 2 & 3: Anti-FOMO Exhaustion Ratios
body = np.abs(close - open_p)
candle_range = np.maximum(high - low, 0.01)
up_wick = np.maximum(0.0, high - np.maximum(open_p, close))
lo_wick = np.maximum(0.0, np.minimum(open_p, close) - low)
up_wick_ratio = up_wick / candle_range
lo_wick_ratio = lo_wick / candle_range

exhaustion_bull = np.where(close > open_p, np.maximum(0.0, (close - open_p) / (atr_14 + 1e-6) - 1.0), 0.0)
exhaustion_bear = np.where(close < open_p, np.maximum(0.0, (open_p - close) / (atr_14 + 1e-6) - 1.0), 0.0)
df_feats['Anti_FOMO_Exhaustion_Bull'] = exhaustion_bull
df_feats['Anti_FOMO_Exhaustion_Bear'] = exhaustion_bear

# Feature 4 & 5: True Absorption Rejection Wicks at Extremes
rejection_floor = np.where(pd_ratio < 0.35, lo_wick_ratio, 0.0)
rejection_ceiling = np.where(pd_ratio > 0.65, up_wick_ratio, 0.0)
df_feats['Rejection_Wick_Floor'] = rejection_floor
df_feats['Rejection_Wick_Ceiling'] = rejection_ceiling

# Feature 6: Liquidity Sweep / Fakeout Reversal Indicator
# Swept 10-bar high/low but closed back inside
s_high_10 = df_feats['high'].shift(1).rolling(10, min_periods=5).max().values
s_low_10  = df_feats['low'].shift(1).rolling(10, min_periods=5).min().values

sweep_bear = np.where((high > s_high_10) & (close < s_high_10) & (up_wick_ratio >= 0.30), 1.0, 0.0)
sweep_bull = np.where((low < s_low_10) & (close > s_low_10) & (lo_wick_ratio >= 0.30), 1.0, 0.0)
df_feats['Liquidity_Sweep_Signal'] = sweep_bull - sweep_bear # +1 for bull sweep, -1 for bear sweep

FEATS_REF_23 = rmp.FEATS_PRO_73 + [
    'PD_Array_Ratio',
    'Anti_FOMO_Exhaustion_Bull',
    'Anti_FOMO_Exhaustion_Bear',
    'Rejection_Wick_Floor',
    'Rejection_Wick_Ceiling',
    'Liquidity_Sweep_Signal'
]

print(f"Ref 23 Total Features: {len(FEATS_REF_23)} Features")

# 3. Labeling with Quant-Trader Cost Matrix
test_len = 5000
buffer = 32
train_len = len(df_feats) - test_len - buffer

train_df = df_feats.iloc[:train_len].copy()
test_df  = df_feats.iloc[-test_len:].copy()

HORIZON = 8
TP = 8.50
SL = 6.50
FRICTION = 0.35

c_tr = train_df['close'].values
h_tr = train_df['high'].values
l_tr = train_df['low'].values
n_tr = len(c_tr)
y_tr = np.zeros(n_tr, dtype=int)
w_tr = np.ones(n_tr, dtype=float)

pd_tr = train_df['PD_Array_Ratio'].values
ex_bull_tr = train_df['Anti_FOMO_Exhaustion_Bull'].values
ex_bear_tr = train_df['Anti_FOMO_Exhaustion_Bear'].values
rej_fl_tr = train_df['Rejection_Wick_Floor'].values
rej_cl_tr = train_df['Rejection_Wick_Ceiling'].values
sweep_tr = train_df['Liquidity_Sweep_Signal'].values

dist_res = train_df['Dist_Resistance'].values
dist_sup = train_df['Dist_Support'].values
bb_pos   = train_df['BB_Pos'].values

for i in range(n_tr - HORIZON):
    c0 = c_tr[i]
    b_hit = 0; s_hit = 0
    
    # Check BUY path
    for s in range(1, HORIZON + 1):
        if l_tr[i + s] <= c0 - SL:
            b_hit = -1
            break
        if h_tr[i + s] >= c0 + TP:
            b_hit = 1
            break
            
    # Check SELL path
    for s in range(1, HORIZON + 1):
        if h_tr[i + s] >= c0 + SL:
            s_hit = -1
            break
        if l_tr[i + s] <= c0 - TP:
            s_hit = 1
            break

    # 1. QUANT-TRADER EXHAUSTION GATES (Anti-FOMO)
    # Never buy into exhaustion at premium
    if pd_tr[i] > 0.75 or ex_bull_tr[i] > 0.3 or dist_res[i] < 0.0015:
        if b_hit != 1 or s_hit == 1:
            y_tr[i] = 0 # HOLD
            w_tr[i] = 3.0 # Heavy In-Model penalty
            continue
        elif b_hit == 1:
            w_tr[i] = 0.5 # Downweight risky breakout
            
    # Never sell into exhaustion at discount
    if pd_tr[i] < 0.25 or ex_bear_tr[i] > 0.3 or dist_sup[i] < 0.0015:
        if s_hit != 1 or b_hit == 1:
            y_tr[i] = 0 # HOLD
            w_tr[i] = 3.0 # Heavy In-Model penalty
            continue
        elif s_hit == 1:
            w_tr[i] = 0.5 # Downweight risky breakdown

    # 2. ELITE ABSORPTION REVERSALS (Smart Money Sweep & Reject)
    if (rej_fl_tr[i] > 0.25 or sweep_tr[i] == 1.0 or pd_tr[i] < 0.30) and b_hit == 1 and s_hit != 1:
        y_tr[i] = 1 # BUY
        w_tr[i] = 2.6 # Strong Alpha Boost
        continue

    if (rej_cl_tr[i] > 0.25 or sweep_tr[i] == -1.0 or pd_tr[i] > 0.70) and s_hit == 1 and b_hit != 1:
        y_tr[i] = 2 # SELL
        w_tr[i] = 2.6 # Strong Alpha Boost
        continue

    # 3. OPEN SPACE MOMENTUM
    if b_hit == 1 and s_hit != 1:
        y_tr[i] = 1
        w_tr[i] = 1.2
    elif s_hit == 1 and b_hit != 1:
        y_tr[i] = 2
        w_tr[i] = 1.2
    else:
        y_tr[i] = 0
        w_tr[i] = 1.8 if (b_hit == -1 and s_hit == -1) else 1.0

print(f"Ref 23 Training Labels: HOLD={np.sum(y_tr==0)}, BUY={np.sum(y_tr==1)}, SELL={np.sum(y_tr==2)}")

# 4. Train Ref 23
params = {
    'objective': 'multiclass',
    'num_class': 3,
    'n_estimators': 280,
    'learning_rate': 0.03,
    'max_depth': 6,
    'num_leaves': 35,
    'min_child_samples': 40,
    'subsample': 0.8,
    'colsample_bytree': 0.8,
    'reg_alpha': 0.6,
    'reg_lambda': 2.0,
    'random_state': 42,
    'n_jobs': -1,
    'verbose': -1
}

print("Training Model Ref 23 (Quant-Trader Hybrid)...")
clf_23 = LGBMClassifier(**params)
clf_23.fit(train_df[FEATS_REF_23].values, y_tr, sample_weight=w_tr)

# Save Model
joblib.dump(clf_23, 'model_m15_pro_79f_quant_trader_v23.pkl')
print("Model Ref 23 successfully saved to: model_m15_pro_79f_quant_trader_v23.pkl")

# Also save NPZ for lightweight server deployment
trees_json = clf_23.booster_.dump_model()
import json
with open('model_m15_pro_79f_quant_trader_v23.json', 'w') as jf:
    json.dump(trees_json, jf)

# 5. Benchmark against Ref 19, Ref 20, Ref 21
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
        return {'trades': 0, 'win': 0, 'loss': 0, 'wr': 0, 'pf': 0, 'pnl': 0, 'max_dd': 0, 'tr_per_day': 0, 'days_100': 999}
        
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
    
    trading_days = n / 96.0
    t_day = n_t / trading_days
    
    return {
        'trades': n_t,
        'win': n_w,
        'loss': n_l,
        'wr': wr,
        'pf': pf,
        'pnl': net_pnl,
        'max_dd': max_dd,
        'tr_per_day': t_day,
        'days_100': round(100.0 / t_day, 1) if t_day > 0 else 999.0,
        'trades_list': trades
    }

clf_19 = joblib.load('model_m15_skripsi_65f_real_macro_v19.pkl')
clf_20 = joblib.load('model_m15_pro_73f_real_macro_v20.pkl')
clf_21 = joblib.load('model_m15_pro_79f_slanted_v21.pkl')

print("\n" + "="*125)
print("HEAD-TO-HEAD SCIENTIFIC BENCHMARK ON 5,000 OOS CANDLES (SEQUENTIAL SINGLE-POSITION)")
print("="*125)
print(f"{'Model':<28} | {'Thresh':<7} | {'Trades':<7} | {'Win/Loss':<10} | {'Win Rate':<9} | {'Net PnL':<12} | {'PF':<6} | {'Max DD':<9} | {'Tr/Hari':<8} | {'Hari 100 Tr'}")
print("-" * 125)

for th in [54.5, 58.0, 60.0]:
    for name, m, f in [
        ("Ref 19 (Skripsi 65F)", clf_19, rmp.FEATS_SKRIPSI_65),
        ("Ref 20 (PRO 73F)", clf_20, rmp.FEATS_PRO_73),
        ("Ref 21 (PRO 79F Slanted)", clf_21, rmp.FEATS_PRO_79),
        ("Ref 23 (Quant-Trader 79F)", clf_23, FEATS_REF_23)
    ]:
        res = run_simulation(m, test_df, f, th)
        wl = f"{res['win']}/{res['loss']}"
        print(f"{name:<28} | {th:>5.1f}% | {res['trades']:>7} | {wl:<10} | {res['wr']:>7.1f}% | ${res['pnl']:>+10.2f} | {res['pf']:>5.2f} | ${res['max_dd']:>7.2f} | {res['tr_per_day']:>6.1f}/d | {res['days_100']:>5.1f} hari")
    print("-" * 125)

# 6. Monte Carlo 10,000 Iterations for Ref 23
print("\n>>> UJI 1: MONTE CARLO 10.000 ITERASI UNTUK REF 23 (Th 58.0%) <<<")
res_23 = run_simulation(clf_23, test_df, FEATS_REF_23, 58.0)
t_list = np.array(res_23['trades_list'])
np.random.seed(42)
mc_pnl = []
mc_dd = []
for _ in range(10000):
    shuffled = np.random.choice(t_list, size=len(t_list), replace=True)
    eq = 500.0 + np.cumsum(shuffled)
    mc_pnl.append(eq[-1] - 500.0)
    peak = np.maximum.accumulate(np.insert(eq, 0, 500.0))
    mc_dd.append(np.max(peak - np.insert(eq, 0, 500.0)))

print(f"Monte Carlo Median PnL: +${np.median(mc_pnl):.2f} USD")
print(f"Monte Carlo 5th Percentile PnL (Worst 5% Case): +${np.percentile(mc_pnl, 5):.2f} USD")
print(f"Monte Carlo Max Drawdown 95th Percentile: ${np.percentile(mc_dd, 95):.2f} USD")
print(f"Probability of Profit: {(np.array(mc_pnl) > 0).mean()*100:.2f}%")
print(f"Risk of Ruin: {(np.array(mc_pnl) < -250).mean()*100:.2f}%")


