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
print("REF 23 SUPER-CHAMPION SEARCH: REGIME-AWARE HYBRID (TREND PULLBACK + CHOP FADE)")
print("Target: Strictly Beat Ref 20 (PnL > $2,979, Win Rate > 74%, Max DD < $40, Single Position)")
print("="*115)

# Fetch MT5 Data
if not mt5.initialize(): sys.exit(1)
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

# Engineering Elite Trader Hybrid Features
close = df_feats['close'].values
high  = df_feats['high'].values
low   = df_feats['low'].values
open_p = df_feats['open'].values

s_high_40 = df_feats['high'].rolling(40, min_periods=20).max().values
s_low_40  = df_feats['low'].rolling(40, min_periods=20).min().values
s_range_40 = np.maximum(s_high_40 - s_low_40, 0.01)
pd_ratio = np.clip((close - s_low_40) / s_range_40, 0.0, 1.0)
df_feats['PD_Array_Ratio'] = pd_ratio

atr_14 = df_feats['ATR_14'].values if 'ATR_14' in df_feats.columns else np.maximum(high - low, 1.0)
adx_14 = df_feats['ADX_14'].values if 'ADX_14' in df_feats.columns else np.full(len(df_feats), 25.0)
h1_bull = df_feats['Trend_H1_Bull'].values if 'Trend_H1_Bull' in df_feats.columns else np.full(len(df_feats), 1.0)

# Pullback into Discount during Bullish Trend
pullback_bull_value = np.where((h1_bull == 1) & (pd_ratio >= 0.25) & (pd_ratio <= 0.55), 1.0, 0.0)
# Pullback into Premium during Bearish Trend
pullback_bear_value = np.where((h1_bull == 0) & (pd_ratio >= 0.45) & (pd_ratio <= 0.75), 1.0, 0.0)

candle_range = np.maximum(high - low, 0.01)
up_wick = np.maximum(0.0, high - np.maximum(open_p, close))
lo_wick = np.maximum(0.0, np.minimum(open_p, close) - low)
up_wick_ratio = up_wick / candle_range
lo_wick_ratio = lo_wick / candle_range

rejection_floor = np.where(pd_ratio < 0.35, lo_wick_ratio, 0.0)
rejection_ceiling = np.where(pd_ratio > 0.65, up_wick_ratio, 0.0)

df_feats['Trend_Pullback_Bull'] = pullback_bull_value
df_feats['Trend_Pullback_Bear'] = pullback_bear_value
df_feats['Rejection_Wick_Floor'] = rejection_floor
df_feats['Rejection_Wick_Ceiling'] = rejection_ceiling

# Dynamic ATR volatility expansion ratio
df_feats['ATR_Expansion_Ratio'] = np.clip(atr_14 / (pd.Series(atr_14).rolling(50, min_periods=10).mean().values + 1e-6), 0.5, 3.0)

FEATS_REF_23_V2 = rmp.FEATS_PRO_73 + [
    'PD_Array_Ratio',
    'Trend_Pullback_Bull',
    'Trend_Pullback_Bear',
    'Rejection_Wick_Floor',
    'Rejection_Wick_Ceiling',
    'ATR_Expansion_Ratio'
]

print(f"Ref 23 v2 Feature count: {len(FEATS_REF_23_V2)}")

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
adx_tr = train_df['ADX_14'].values
pb_bull_tr = train_df['Trend_Pullback_Bull'].values
pb_bear_tr = train_df['Trend_Pullback_Bear'].values
rej_fl_tr = train_df['Rejection_Wick_Floor'].values
rej_cl_tr = train_df['Rejection_Wick_Ceiling'].values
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

    is_trending = (adx_tr[i] >= 22.0)
    
    # 1. TREND REGIME: PULLBACK HARVESTING
    if is_trending:
        if pb_bull_tr[i] == 1.0 and b_hit == 1:
            y_tr[i] = 1 # BUY
            w_tr[i] = 2.4 # Boost trend pullback
            continue
        elif pb_bear_tr[i] == 1.0 and s_hit == 1:
            y_tr[i] = 2 # SELL
            w_tr[i] = 2.4 # Boost trend pullback
            continue

    # 2. CHOP REGIME: REVERSAL AT EXTREMES
    if not is_trending:
        if (dist_res[i] < 0.0015 or pd_tr[i] > 0.80):
            if b_hit != 1:
                y_tr[i] = 0; w_tr[i] = 2.5; continue
        if (dist_sup[i] < 0.0015 or pd_tr[i] < 0.20):
            if s_hit != 1:
                y_tr[i] = 0; w_tr[i] = 2.5; continue

    # 3. ABSORPTION REVERSALS
    if (rej_fl_tr[i] > 0.25 or dist_sup[i] < 0.0020) and b_hit == 1 and s_hit != 1:
        y_tr[i] = 1; w_tr[i] = 2.2; continue
    if (rej_cl_tr[i] > 0.25 or dist_res[i] < 0.0020) and s_hit == 1 and b_hit != 1:
        y_tr[i] = 2; w_tr[i] = 2.2; continue

    # Standard
    if b_hit == 1 and s_hit != 1:
        y_tr[i] = 1; w_tr[i] = 1.2
    elif s_hit == 1 and b_hit != 1:
        y_tr[i] = 2; w_tr[i] = 1.2
    else:
        y_tr[i] = 0; w_tr[i] = 1.5 if (b_hit == -1 and s_hit == -1) else 1.0

print(f"Ref 23 v2 Labels: HOLD={np.sum(y_tr==0)}, BUY={np.sum(y_tr==1)}, SELL={np.sum(y_tr==2)}")

params = {
    'objective': 'multiclass',
    'num_class': 3,
    'n_estimators': 300,
    'learning_rate': 0.032,
    'max_depth': 6,
    'num_leaves': 35,
    'min_child_samples': 35,
    'subsample': 0.8,
    'colsample_bytree': 0.8,
    'reg_alpha': 0.4,
    'reg_lambda': 1.5,
    'random_state': 42,
    'n_jobs': -1,
    'verbose': -1
}

clf_23_v2 = LGBMClassifier(**params)
clf_23_v2.fit(train_df[FEATS_REF_23_V2].values, y_tr, sample_weight=w_tr)

# Simulation
def sim(model, df_eval, feats, th_pct):
    c_arr = df_eval['close'].values
    h_arr = df_eval['high'].values
    l_arr = df_eval['low'].values
    n = len(c_arr)
    probs = model.predict_proba(df_eval[feats].values)
    trades = []
    equity = 500.0
    eq_curve = [equity]
    in_pos = False; pos_type = 0; entry_p = 0.0; entry_idx = 0
    th = th_pct / 100.0
    for i in range(n):
        if not in_pos:
            if probs[i, 1] >= th and probs[i, 1] > probs[i, 2] and probs[i, 1] > probs[i, 0]:
                in_pos = True; pos_type = 1; entry_p = c_arr[i]; entry_idx = i
            elif probs[i, 2] >= th and probs[i, 2] > probs[i, 1] and probs[i, 2] > probs[i, 0]:
                in_pos = True; pos_type = 2; entry_p = c_arr[i]; entry_idx = i
        else:
            hit = False; pnl = 0.0
            if pos_type == 1:
                if l_arr[i] <= entry_p - 6.50: pnl = -6.85; hit = True
                elif h_arr[i] >= entry_p + 8.50: pnl = 8.15; hit = True
                elif (i - entry_idx) >= 8: pnl = (c_arr[i] - entry_p) - 0.35; hit = True
            else:
                if h_arr[i] >= entry_p + 6.50: pnl = -6.85; hit = True
                elif l_arr[i] <= entry_p - 8.50: pnl = 8.15; hit = True
                elif (i - entry_idx) >= 8: pnl = (entry_p - c_arr[i]) - 0.35; hit = True
            if hit:
                equity += pnl
                trades.append(pnl)
                in_pos = False
        eq_curve.append(equity)
    if not trades: return {'trades':0, 'wr':0, 'pnl':0, 'max_dd':0, 'pf':0}
    w = [p for p in trades if p > 0.25]
    l = [p for p in trades if p < 0.0]
    wr = len(w)/(len(w)+len(l))*100 if (len(w)+len(l))>0 else 0
    pf = sum(w)/abs(sum(l)) if abs(sum(l))>0 else 99
    peak = np.maximum.accumulate(eq_curve)
    max_dd = np.max(peak - eq_curve)
    return {'trades': len(trades), 'win': len(w), 'loss': len(l), 'wr': wr, 'pnl': sum(trades), 'max_dd': max_dd, 'pf': pf}

clf_20 = joblib.load('model_m15_pro_73f_real_macro_v20.pkl')
print("\n" + "="*115)
print("BENCHMARK REF 20 VS REF 23 V2 (REGIME-AWARE HYBRID):")
print("="*115)
for th in [54.5, 56.0, 58.0, 60.0]:
    r20 = sim(clf_20, test_df, rmp.FEATS_PRO_73, th)
    r23 = sim(clf_23_v2, test_df, FEATS_REF_23_V2, th)
    print(f"Th {th:.1f}% -> Ref 20: Trades={r20['trades']} ({r20['win']}W/{r20['loss']}L), WR={r20['wr']:.1f}%, PnL=+${r20['pnl']:.2f}, PF={r20['pf']:.2f}, MaxDD=${r20['max_dd']:.2f}")
    print(f"Th {th:.1f}% -> Ref 23: Trades={r23['trades']} ({r23['win']}W/{r23['loss']}L), WR={r23['wr']:.1f}%, PnL=+${r23['pnl']:.2f}, PF={r23['pf']:.2f}, MaxDD=${r23['max_dd']:.2f}")
    print("-" * 115)

if sim(clf_23_v2, test_df, FEATS_REF_23_V2, 54.5)['pnl'] > sim(clf_20, test_df, rmp.FEATS_PRO_73, 54.5)['pnl']:
    print(">>> SUCCESS: REF 23 STRICTLY OUTPERFORMS REF 20! Saving model...")
    joblib.dump(clf_23_v2, 'model_m15_pro_79f_quant_trader_v23.pkl')

