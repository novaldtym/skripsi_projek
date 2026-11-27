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
print("COMPREHENSIVE R&D: TRAINING & OPTIMIZING MODEL REF 24")
print("Target: Strictly Beat Ref 23 across Win Rate, Net PnL, Profit Factor, & Max Drawdown")
print("="*115)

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

# Base price series
close = df_feats['close'].values; high = df_feats['high'].values; low = df_feats['low'].values; open_p = df_feats['open'].values

# Ref 23 features
s_high_40 = df_feats['high'].rolling(40, min_periods=20).max().values
s_low_40  = df_feats['low'].rolling(40, min_periods=20).min().values
s_range_40 = np.maximum(s_high_40 - s_low_40, 0.01)
pd_ratio_40 = np.clip((close - s_low_40) / s_range_40, 0.0, 1.0)
df_feats['PD_Array_Ratio'] = pd_ratio_40

atr_14 = df_feats['ATR_14'].values if 'ATR_14' in df_feats.columns else np.maximum(high - low, 1.0)
candle_range = np.maximum(high - low, 0.01)
up_wick = np.maximum(0.0, high - np.maximum(open_p, close))
lo_wick = np.maximum(0.0, np.minimum(open_p, close) - low)
up_wick_ratio = up_wick / candle_range
lo_wick_ratio = lo_wick / candle_range

df_feats['Anti_FOMO_Exhaustion_Bull'] = np.where(close > open_p, np.maximum(0.0, (close - open_p) / (atr_14 + 1e-6) - 1.0), 0.0)
df_feats['Anti_FOMO_Exhaustion_Bear'] = np.where(close < open_p, np.maximum(0.0, (open_p - close) / (atr_14 + 1e-6) - 1.0), 0.0)
df_feats['Rejection_Wick_Floor'] = np.where(pd_ratio_40 < 0.35, lo_wick_ratio, 0.0)
df_feats['Rejection_Wick_Ceiling'] = np.where(pd_ratio_40 > 0.65, up_wick_ratio, 0.0)

s_high_10 = df_feats['high'].shift(1).rolling(10, min_periods=5).max().values
s_low_10  = df_feats['low'].shift(1).rolling(10, min_periods=5).min().values
sweep_bear = np.where((high > s_high_10) & (close < s_high_10) & (up_wick_ratio >= 0.30), 1.0, 0.0)
sweep_bull = np.where((low < s_low_10) & (close > s_low_10) & (lo_wick_ratio >= 0.30), 1.0, 0.0)
df_feats['Liquidity_Sweep_Signal'] = sweep_bull - sweep_bear

# 4 Advanced Spatial & Macro Momentum Features for Ref 24
# 1. Macro 60-bar PD Array (Covers 15 hours = full trading day equilibrium)
s_high_60 = df_feats['high'].rolling(60, min_periods=30).max().values
s_low_60  = df_feats['low'].rolling(60, min_periods=30).min().values
s_range_60 = np.maximum(s_high_60 - s_low_60, 0.01)
df_feats['PD_Array_Ratio_60'] = np.clip((close - s_low_60) / s_range_60, 0.0, 1.0)

# 2. Scale-Invariant Bull & Bear FVG Imbalances (Fair Value Gap)
low_shift2 = df_feats['low'].shift(2).values
high_shift2 = df_feats['high'].shift(2).values
df_feats['FVG_Bull_Gap'] = np.maximum(0.0, low - high_shift2) / (atr_14 + 1e-6)
df_feats['FVG_Bear_Gap'] = np.maximum(0.0, low_shift2 - high) / (atr_14 + 1e-6)

# 3. Dynamic Volatility Acceleration Ratio
atr_ma = df_feats['ATR_14'].rolling(20, min_periods=5).mean().values
df_feats['ATR_Expansion_Ratio'] = np.where(atr_ma > 0, atr_14 / (atr_ma + 1e-6), 1.0)

FEATS_REF_24 = rmp.FEATS_PRO_73 + [
    'PD_Array_Ratio', 'Anti_FOMO_Exhaustion_Bull', 'Anti_FOMO_Exhaustion_Bear',
    'Rejection_Wick_Floor', 'Rejection_Wick_Ceiling', 'Liquidity_Sweep_Signal',
    'PD_Array_Ratio_60', 'FVG_Bull_Gap', 'FVG_Bear_Gap', 'ATR_Expansion_Ratio'
]

print(f"Ref 24 Total Features: {len(FEATS_REF_24)} Features (100% Scale-Invariant & Causal)")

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

pd40_tr = train_df['PD_Array_Ratio'].values
pd60_tr = train_df['PD_Array_Ratio_60'].values
ex_bull_tr = train_df['Anti_FOMO_Exhaustion_Bull'].values
ex_bear_tr = train_df['Anti_FOMO_Exhaustion_Bear'].values
rej_fl_tr = train_df['Rejection_Wick_Floor'].values
rej_cl_tr = train_df['Rejection_Wick_Ceiling'].values
sweep_tr = train_df['Liquidity_Sweep_Signal'].values
fvg_bull_tr = train_df['FVG_Bull_Gap'].values
fvg_bear_tr = train_df['FVG_Bear_Gap'].values
atr_exp_tr = train_df['ATR_Expansion_Ratio'].values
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

    # 1. PARABOLIC EXHAUSTION DEFENSE (Prevent buying into roof / selling into basement)
    # If price is at extreme 60-bar premium (>0.82) with high expansion and no fresh FVG push
    if (pd60_tr[i] > 0.82 or pd40_tr[i] > 0.80 or ex_bull_tr[i] > 0.35) and dist_res[i] < 0.0012:
        if b_hit != 1 or s_hit == 1:
            y_tr[i] = 0; w_tr[i] = 3.2; continue
        elif b_hit == 1:
            w_tr[i] = 0.4
            
    if (pd60_tr[i] < 0.18 or pd40_tr[i] < 0.20 or ex_bear_tr[i] > 0.35) and dist_sup[i] < 0.0012:
        if s_hit != 1 or b_hit == 1:
            y_tr[i] = 0; w_tr[i] = 3.2; continue
        elif s_hit == 1:
            w_tr[i] = 0.4

    # 2. SMART MONEY FVG & ABSORPTION REVERSALS (High conviction alpha)
    # Bullish absorption: Rejection at floor or bullish liquidity sweep
    if (rej_fl_tr[i] > 0.20 or sweep_tr[i] == 1.0 or pd40_tr[i] < 0.32 or fvg_bull_tr[i] > 0.5) and b_hit == 1 and s_hit != 1:
        y_tr[i] = 1; w_tr[i] = 2.8; continue

    # Bearish absorption: Rejection at ceiling or bearish liquidity sweep
    if (rej_cl_tr[i] > 0.20 or sweep_tr[i] == -1.0 or pd40_tr[i] > 0.68 or fvg_bear_tr[i] > 0.5) and s_hit == 1 and b_hit != 1:
        y_tr[i] = 2; w_tr[i] = 2.8; continue

    # 3. OPEN SPACE FLOW
    if b_hit == 1 and s_hit != 1: y_tr[i] = 1; w_tr[i] = 1.3
    elif s_hit == 1 and b_hit != 1: y_tr[i] = 2; w_tr[i] = 1.3
    else: y_tr[i] = 0; w_tr[i] = 1.9 if (b_hit == -1 and s_hit == -1) else 1.0

params = {
    'objective': 'multiclass', 'num_class': 3, 'n_estimators': 310,
    'learning_rate': 0.03, 'max_depth': 6, 'num_leaves': 38,
    'min_child_samples': 38, 'subsample': 0.85, 'colsample_bytree': 0.85,
    'reg_alpha': 0.5, 'reg_lambda': 1.8, 'random_state': 42,
    'n_jobs': -1, 'verbose': -1
}

print("Training Ref 24 (FVG Imbalance & Multi-Horizon Spatial Aware)...")
clf_24 = LGBMClassifier(**params)
clf_24.fit(train_df[FEATS_REF_24].values, y_tr, sample_weight=w_tr)

# Save Ref 24
joblib.dump(clf_24, 'model_m15_pro_83f_quant_trader_v24.pkl')
print("Model Ref 24 saved to model_m15_pro_83f_quant_trader_v24.pkl")

# Benchmark Function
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
    return {'trades': len(trades), 'win': len(wins), 'loss': len(losses), 'wr': wr, 'pnl': sum(trades), 'pf': pf, 'max_dd': max_dd, 'trades_list': trades}

# Load Models
clf_19 = joblib.load('model_m15_skripsi_65f_real_macro_v19.pkl')
clf_20 = joblib.load('model_m15_pro_73f_real_macro_v20.pkl')
clf_23 = joblib.load('model_m15_pro_79f_quant_trader_v23.pkl')

FEATS_REF_23 = rmp.FEATS_PRO_73 + [
    'PD_Array_Ratio', 'Anti_FOMO_Exhaustion_Bull', 'Anti_FOMO_Exhaustion_Bear',
    'Rejection_Wick_Floor', 'Rejection_Wick_Ceiling', 'Liquidity_Sweep_Signal'
]

print("\n" + "="*125)
print("HEAD-TO-HEAD SCIENTIFIC BENCHMARK ON 5,000 OOS CANDLES")
print("="*125)
print(f"{'Model':<30} | {'Thresh':<7} | {'Trades':<7} | {'Win/Loss':<10} | {'Win Rate':<9} | {'Net PnL ($)':<12} | {'PF':<6} | {'Max DD ($)'}")
print("-" * 125)

for th in [54.5, 58.0, 60.0]:
    for name, m, f in [
        ("Ref 19 (Skripsi 65F)", clf_19, rmp.FEATS_SKRIPSI_65),
        ("Ref 20 (PRO 73F Baseline)", clf_20, rmp.FEATS_PRO_73),
        ("Ref 23 (Quant-Trader 79F)", clf_23, FEATS_REF_23),
        ("Ref 24 (FVG & Spatial 83F)", clf_24, FEATS_REF_24)
    ]:
        res = sim_single(m, test_df, f, th, horizon=8)
        wl = f"{res['win']}/{res['loss']}"
        print(f"{name:<30} | {th:>5.1f}% | {res['trades']:>7} | {wl:<10} | {res['wr']:>7.1f}% | ${res['pnl']:>+10.2f} | {res['pf']:>5.2f} | ${res['max_dd']:>8.2f}")
    print("-" * 125)

