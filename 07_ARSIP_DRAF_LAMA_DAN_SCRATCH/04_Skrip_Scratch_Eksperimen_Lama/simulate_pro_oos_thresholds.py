import numpy as np
import pandas as pd
import MetaTrader5 as mt5
import joblib
from lightgbm import LGBMClassifier

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
mt5.initialize(path=MT5_PATH)
r_m15 = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 25000)
r_h1  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1, 0, 8000)
r_h4  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4, 0, 2500)
r_d1  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_D1, 0, 600)
r_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 25000)
mt5.shutdown()

df_m = pd.DataFrame(r_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(r_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(r_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_d = pd.DataFrame(r_d1); df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
df_x = pd.DataFrame(r_dxy); df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

import sys; sys.path.append(r"d:\SKRIPSI INFORMATIKA")
from Eksekusi_Otomatis_Trading_Bot_M15_PRO import extract_77_features, FEATURES_89

df_pro = extract_77_features(df_m, df_1, df_4, df_x)

# SMC Fixed
ema50_m15 = df_pro['close'].ewm(span=50, adjust=False).mean()
sw_hi = df_pro['Swing_High_20']; sw_lo = df_pro['Swing_Low_20']
df_pro['CHoCH_Bull'] = ((df_pro['close'] > sw_hi) & (df_pro['close'].shift(5) < ema50_m15)).astype(int)
df_pro['CHoCH_Bear'] = ((df_pro['close'] < sw_lo) & (df_pro['close'].shift(5) > ema50_m15)).astype(int)
df_pro['BOS_Bull']   = ((df_pro['close'] > sw_hi) & (df_pro['Volume_Ratio'] >= 1.2)).astype(int)
df_pro['BOS_Bear']   = ((df_pro['close'] < sw_lo) & (df_pro['Volume_Ratio'] >= 1.2)).astype(int)
df_pro['SMT_Divergence_Bull'] = ((df_pro['XAU_Return_3'] > 0) & (df_pro['DXY_Return_3'] > 0)).astype(int)
df_pro['SMT_Divergence_Bear'] = ((df_pro['XAU_Return_3'] < 0) & (df_pro['DXY_Return_3'] < 0)).astype(int)

# Macro D1/H4
d1_src = df_d.shift(1)
d1_hi_20 = d1_src['high'].rolling(20, min_periods=1).max()
d1_lo_20 = d1_src['low'].rolling(20, min_periods=1).min()
d1_pos   = (d1_src['close'] - d1_lo_20) / ((d1_hi_20 - d1_lo_20) + 1e-6)
df_pro['Macro_D1_Pos']             = d1_pos.reindex(df_m.index, method='ffill').fillna(0.5)
d1_hi_m15 = d1_hi_20.reindex(df_m.index, method='ffill').fillna(method='bfill')
d1_lo_m15 = d1_lo_20.reindex(df_m.index, method='ffill').fillna(method='bfill')
df_pro['Dist_Macro_D1_Resistance'] = (d1_hi_m15 - df_pro['close']) / (df_pro['close'] + 1e-6)
df_pro['Dist_Macro_D1_Support']    = (df_pro['close'] - d1_lo_m15) / (df_pro['close'] + 1e-6)

h4_src = df_4.shift(1)
h4_hi_20 = h4_src['high'].rolling(20, min_periods=1).max()
h4_lo_20 = h4_src['low'].rolling(20, min_periods=1).min()
df_pro['Macro_H4_Pos'] = ((h4_src['close'] - h4_lo_20) / ((h4_hi_20 - h4_lo_20) + 1e-6)).reindex(df_m.index, method='ffill').fillna(0.5)

sw_hi_400 = df_pro['high'].shift(1).rolling(400, min_periods=1).max()
sw_lo_400 = df_pro['low'].shift(1).rolling(400, min_periods=1).min()
df_pro['Channel_400_Pos'] = (df_pro['close'] - sw_lo_400) / ((sw_hi_400 - sw_lo_400) + 1e-6)

# Continuous institutional
df_pro['Absorption_Supply_Score'] = (df_pro['Volume_Ratio'] * (df_pro['Upper_Wick_Ratio'] ** 2)) / (df_pro['Dist_Resistance'] + 0.0005)
df_pro['Absorption_Demand_Score'] = (df_pro['Volume_Ratio'] * (df_pro['Lower_Wick_Ratio'] ** 2)) / (df_pro['Dist_Support'] + 0.0005)
df_pro['Candle_Shock_Ratio']      = (df_pro['high'] - df_pro['low']) / (df_pro['ATR_14'] + 1e-6)
df_pro['Channel_Convergence_Abs'] = df_pro['Channel_Convergence'].abs()
df_pro['Slanted_Breakout_Bull']   = np.maximum(0.0, df_pro['Dist_Slanted_Support'])
df_pro['Slanted_Breakout_Bear']   = np.maximum(0.0, df_pro['Dist_Slanted_Resistance'])
df_pro['D1_Trend_Slope']          = df_pro['Macro_D1_Pos'].diff(5).fillna(0)

# Replace Swing_High_20 with Swing_Range_Ratio
df_pro['Swing_Range_Ratio'] = (df_pro['Swing_High_20'] - df_pro['Swing_Low_20']) / df_pro['close']
FEATS_PRO_89_STATIONARY = [f if f != 'Swing_High_20' else 'Swing_Range_Ratio' for f in FEATURES_89]
assert len(FEATS_PRO_89_STATIONARY) == 89

# Target Triple-Barrier matched to 5 bars
c = df_pro['close'].values; h = df_pro['high'].values; l = df_pro['low'].values
n = len(c); y = np.zeros(n, dtype=int); tp_v = 6.50; sl_v = 6.50; horizon = 5

for i in range(n - horizon):
    p0 = c[i]; b_tp = p0 + tp_v; b_sl = p0 - sl_v; s_tp = p0 - tp_v; s_sl = p0 + sl_v
    b_hit = 0
    for s in range(1, horizon + 1):
        if h[i+s] >= b_tp: b_hit = 1; break
        elif l[i+s] <= b_sl: b_hit = -1; break
    s_hit = 0
    for s in range(1, horizon + 1):
        if l[i+s] <= s_tp: s_hit = 1; break
        elif h[i+s] >= s_sl: s_hit = -1; break
    if b_hit == 1 and s_hit != 1: y[i] = 1
    elif s_hit == 1 and b_hit != 1: y[i] = 2
    else: y[i] = 0

train_mask = np.arange(n) < (n - 5000)
test_mask  = np.arange(n) >= (n - 5000)

X_train = df_pro[FEATS_PRO_89_STATIONARY].values[train_mask]
y_train = y[train_mask]
X_test  = df_pro[FEATS_PRO_89_STATIONARY].values[test_mask]
test_closes = c[test_mask]
test_highs  = h[test_mask]
test_lows   = l[test_mask]

print("=== TRAINING REGULARIZED PRO 89F MODEL ===")
model_pro = LGBMClassifier(
    n_estimators=300,
    learning_rate=0.03,
    num_leaves=24,
    min_child_samples=50,
    subsample=0.8,
    colsample_bytree=0.7,
    reg_alpha=1.0,
    reg_lambda=5.0,
    class_weight=None,
    random_state=42,
    verbose=-1,
    objective='multiclass',
    num_class=3
)
model_pro.fit(X_train, y_train)

probs_test = model_pro.predict_proba(X_test)

for conf_thresh in [0.50, 0.52, 0.54, 0.55, 0.56, 0.58, 0.60]:
    in_pos = False
    pos_type = 0
    entry_p = 0.0
    entry_idx = 0
    trades = []
    
    for t in range(len(test_closes) - horizon):
        if in_pos:
            cur_h = test_highs[t]
            cur_l = test_lows[t]
            bars_held = t - entry_idx
            pnl = 0.0
            closed = False
            
            if pos_type == 1:
                if cur_h >= entry_p + tp_v:
                    pnl = tp_v - 0.35
                    closed = True
                elif cur_l <= entry_p - sl_v:
                    pnl = -sl_v - 0.35
                    closed = True
                elif bars_held >= horizon:
                    pnl = (test_closes[t] - entry_p) - 0.35
                    closed = True
            elif pos_type == 2:
                if cur_l <= entry_p - tp_v:
                    pnl = tp_v - 0.35
                    closed = True
                elif cur_h >= entry_p + sl_v:
                    pnl = -sl_v - 0.35
                    closed = True
                elif bars_held >= horizon:
                    pnl = (entry_p - test_closes[t]) - 0.35
                    closed = True
            
            if closed:
                trades.append(pnl)
                in_pos = False
        else:
            p_noise = probs_test[t, 0]
            p_buy   = probs_test[t, 1]
            p_sell  = probs_test[t, 2]
            
            if p_buy >= conf_thresh and p_buy > p_sell and p_buy > p_noise:
                in_pos = True
                pos_type = 1
                entry_p = test_closes[t]
                entry_idx = t
            elif p_sell >= conf_thresh and p_sell > p_buy and p_sell > p_noise:
                in_pos = True
                pos_type = 2
                entry_p = test_closes[t]
                entry_idx = t
                
    if len(trades) > 0:
        trades = np.array(trades)
        wins = (trades > 0).sum()
        wr = wins / len(trades) * 100
        tot_pnl = trades.sum()
        gross_win = trades[trades > 0].sum()
        gross_loss = abs(trades[trades < 0].sum())
        pf = gross_win / gross_loss if gross_loss > 0 else 99.0
        
        eq = np.cumsum(trades)
        peak = np.maximum.accumulate(eq)
        dd = peak - eq
        max_dd = dd.max() if len(dd) > 0 else 0.0
        
        print(f"PRO Thresh {conf_thresh*100:.0f}% | Trades: {len(trades):3d} | WR: {wr:4.1f}% | Tot PnL: ${tot_pnl:+7.2f} | PF: {pf:4.2f} | Max DD: ${max_dd:5.2f}")
