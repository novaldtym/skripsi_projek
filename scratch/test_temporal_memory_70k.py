import os
import sys
import time
import warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
from sklearn.metrics import log_loss, accuracy_score, f1_score

print("="*90)
print("EXPERIMENT: 70K CANDLE TRAINING WITH TEMPORAL MEMORY & REPLAY ON 59 SKRIPSI TRADES")
print("="*90)

if not mt5.initialize():
    print("❌ Failed to connect to MT5!")
    sys.exit(1)

symbol = "XAUUSD"
print("📥 Fetching 60,000 M15 XAUUSD candles (~2.5 years of data)...")
r_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 60000)
r_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 16000)
r_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 4500)
r_d1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_D1, 0, 1000)
r_dxy = mt5.copy_rates_from_pos('USDX', mt5.TIMEFRAME_M15, 0, 60000)
if r_dxy is None:
    r_dxy = mt5.copy_rates_from_pos('EURUSD', mt5.TIMEFRAME_M15, 0, 60000)
mt5.shutdown()

df = pd.DataFrame(r_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_h1 = pd.DataFrame(r_h1); df_h1['time'] = pd.to_datetime(df_h1['time'], unit='s'); df_h1.set_index('time', inplace=True)
df_h4 = pd.DataFrame(r_h4); df_h4['time'] = pd.to_datetime(df_h4['time'], unit='s'); df_h4.set_index('time', inplace=True)
df_d1 = pd.DataFrame(r_d1); df_d1['time'] = pd.to_datetime(df_d1['time'], unit='s'); df_d1.set_index('time', inplace=True)
df_dxy = pd.DataFrame(r_dxy); df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

print("⚙️ Extracting Clean Features with Temporal Memory & Institutional POI...")

# 1. Candlestick Ratios
range_m15 = (df['high'] - df['low']) + 1e-6
df['Body_Ratio']       = (df['close'] - df['open']).abs() / range_m15
df['Lower_Wick_Ratio'] = (df[['open', 'close']].min(axis=1) - df['low']) / range_m15
df['Upper_Wick_Ratio'] = (df['high'] - df[['open', 'close']].max(axis=1)) / range_m15

# 2. ATR & Volatility
tr = pd.concat([df['high'] - df['low'], (df['high'] - df['close'].shift()).abs(), (df['low'] - df['close'].shift()).abs()], axis=1).max(axis=1)
atr14 = tr.rolling(14, min_periods=1).mean() + 1e-6
df['ATR_Rel'] = atr14 / df['close']
df['Vol_Expansion_State'] = tr.rolling(3).mean() / atr14

# 3. Oscillators
delta = df['close'].diff()
gain = delta.where(delta > 0, 0.0).rolling(14, min_periods=1).mean()
loss = (-delta.where(delta < 0, 0.0)).rolling(14, min_periods=1).mean()
df['RSI_14'] = 100.0 - (100.0 / (1.0 + (gain / (loss + 1e-6))))

sma20 = df['close'].rolling(20, min_periods=1).mean()
std20 = df['close'].rolling(20, min_periods=1).std().fillna(0)
upper_bb = sma20 + (2.0 * std20); lower_bb = sma20 - (2.0 * std20)
df['BB_Bandwidth'] = (upper_bb - lower_bb) / (sma20 + 1e-6)
df['BB_Pos'] = (df['close'] - lower_bb) / ((upper_bb - lower_bb) + 1e-6)

# 4. Swings & In-Model Breakout Expansion
sw_hi = df['high'].shift(1).rolling(20, min_periods=1).max()
sw_lo = df['low'].shift(1).rolling(20, min_periods=1).min()
df['Dist_Resistance'] = (sw_hi - df['close']) / df['close']
df['Dist_Support']    = (df['close'] - sw_lo) / df['close']
df['Breakout_Expansion_High'] = (df['close'] - sw_hi) / atr14
df['Breakout_Expansion_Low']  = (sw_lo - df['close']) / atr14

# 5. TEMPORAL MEMORY FEATURES (The Model's Brain Memory)
# Memory 1: Kaufman Efficiency Ratio 10
change = (df['close'] - df['close'].shift(10)).abs()
volatility = (df['close'] - df['close'].shift(1)).abs().rolling(10).sum()
df['Efficiency_Ratio_10'] = change / (volatility + 1e-6)

# Memory 2: Trend Run Length (consecutive closes above/below EMA9)
ema9_m15 = df['close'].ewm(span=9, adjust=False).mean()
is_above = (df['close'] > ema9_m15).astype(int)
rl = []; c_val = 0
for v in is_above:
    c_val = c_val + 1 if v == 1 and c_val >= 0 else (-1 if v == 0 and c_val >= 0 else (c_val - 1 if v == 0 else 1))
    rl.append(c_val)
df['Trend_Run_Length'] = rl

# Memory 3: Momentum Velocity & Acceleration
df['Momentum_Velocity_3']     = (df['close'] - df['close'].shift(3)) / (3 * atr14 + 1e-6)
df['Momentum_Acceleration_5'] = df['Momentum_Velocity_3'] - df['Momentum_Velocity_3'].shift(2)

# Memory 4: Autoregressive Return Lags
df['Return_Lag_1'] = df['close'].pct_change(1).fillna(0)
df['Return_Lag_2'] = df['close'].pct_change(2).fillna(0)
df['Return_Lag_3'] = df['close'].pct_change(3).fillna(0)

# 6. Multi-Timeframe (H1, H4, D1)
h1_close = df_h1['close'].shift(1).reindex(df.index).ffill().bfill()
h1_ema50 = h1_close.ewm(span=50).mean()
df['H1_Dist_EMA50'] = (h1_close - h1_ema50) / h1_close
df['Trend_H1_Bull'] = (h1_close > h1_ema50).astype(int)
df['H1_EMA_Slope']  = (h1_ema50 - h1_ema50.shift(4)) / (h1_close + 1e-6)

h4_close = df_h4['close'].shift(1).reindex(df.index).ffill().bfill()
h4_ema50 = h4_close.ewm(span=50).mean()
df['H4_Dist_EMA50'] = (h4_close - h4_ema50) / h4_close
df['Trend_H4_Bull'] = (h4_close > h4_ema50).astype(int)
df['H4_EMA_Slope']  = (h4_ema50 - h4_ema50.shift(4)) / (h4_close + 1e-6)

df['Macro_Alignment'] = (df['Trend_H1_Bull'] * 2 - 1) + (df['Trend_H4_Bull'] * 2 - 1) + (is_above * 2 - 1)

# Daily Macro
d1_close = df_d1['close'].shift(1).reindex(df.index).ffill().bfill()
d1_hi_20 = df_d1['high'].shift(1).rolling(20).max().reindex(df.index).ffill().bfill()
d1_lo_20 = df_d1['low'].shift(1).rolling(20).min().reindex(df.index).ffill().bfill()
df['Macro_D1_Pos'] = (d1_close - d1_lo_20) / ((d1_hi_20 - d1_lo_20) + 1e-6)

# 7. Intermarket DXY
dxy_close = df_dxy['close'].reindex(df.index).ffill().bfill()
df['DXY_Return_1'] = dxy_close.pct_change(1).fillna(0)
df['DXY_Return_3'] = dxy_close.pct_change(3).fillna(0)
dxy_ema20 = dxy_close.ewm(span=20).mean()
df['DXY_Trend'] = (dxy_close > dxy_ema20).astype(int)
df['XAU_DXY_Ratio_Return'] = df['Return_Lag_1'] - df['DXY_Return_1']

# Fibonacci 100
roll_high = df['high'].rolling(100, min_periods=1).max()
roll_low  = df['low'].rolling(100, min_periods=1).min()
roll_range = (roll_high - roll_low) + 1e-6
df['Fibo_Pos_100'] = (df['close'] - roll_low) / roll_range
fibo_618 = roll_high - (roll_range * 0.618)
fibo_382 = roll_high - (roll_range * 0.382)
df['Fibo_Dist_618'] = (df['close'] - fibo_618) / df['close']
df['Fibo_Dist_382'] = (df['close'] - fibo_382) / df['close']

# Volume
vol_col = 'tick_volume' if 'tick_volume' in df.columns else 'volume'
df['Volume_Ratio'] = df[vol_col] / (df[vol_col].rolling(20, min_periods=1).mean() + 1e-6)

feature_list = [
    'Body_Ratio', 'Lower_Wick_Ratio', 'Upper_Wick_Ratio',
    'ATR_Rel', 'Vol_Expansion_State',
    'RSI_14', 'BB_Bandwidth', 'BB_Pos',
    'Dist_Resistance', 'Dist_Support',
    'Breakout_Expansion_High', 'Breakout_Expansion_Low',
    'Efficiency_Ratio_10', 'Trend_Run_Length',
    'Momentum_Velocity_3', 'Momentum_Acceleration_5',
    'Return_Lag_1', 'Return_Lag_2', 'Return_Lag_3',
    'H1_Dist_EMA50', 'Trend_H1_Bull', 'H1_EMA_Slope',
    'H4_Dist_EMA50', 'Trend_H4_Bull', 'H4_EMA_Slope',
    'Macro_Alignment', 'Macro_D1_Pos',
    'DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return',
    'Fibo_Pos_100', 'Fibo_Dist_618', 'Fibo_Dist_382',
    'Volume_Ratio'
]
print(f"📊 Feature set assembled: {len(feature_list)} high-impact continuous features.")

# Target Labeling: Triple Barrier (TP = +$8.50, SL = -$6.50, Horizon = 5 bars / 75m)
print("🎯 Labeling Triple-Barrier: TP +$8.50, SL -$6.50, Horizon 5 M15 bars...")
tp_val = 8.50; sl_val = 6.50; horizon = 5
c_vals = df['close'].values; h_vals = df['high'].values; l_vals = df['low'].values
n = len(c_vals); y = np.zeros(n, dtype=int)
for i in range(n - horizon):
    p0 = c_vals[i]
    b_tp = p0 + tp_val; b_sl = p0 - sl_val
    s_tp = p0 - tp_val; s_sl = p0 + sl_val
    b_hit = 0; s_hit = 0
    for s in range(1, horizon + 1):
        if h_vals[i+s] >= b_tp: b_hit = 1; break
        elif l_vals[i+s] <= b_sl: b_hit = -1; break
    for s in range(1, horizon + 1):
        if l_vals[i+s] <= s_tp: s_hit = 1; break
        elif h_vals[i+s] >= s_sl: s_hit = -1; break
    if b_hit == 1 and s_hit != 1: y[i] = 1
    elif s_hit == 1 and b_hit != 1: y[i] = 2
    else: y[i] = 0

df_clean = df[feature_list].dropna()
idx_clean = df_clean.index
y_clean = y[df.index.isin(idx_clean)]
X = df_clean.values

# Train / Test Split: Out of sample = last 5000 candles
train_n = len(X) - 5000
X_train, X_test = X[:train_n], X[train_n:]
y_train, y_test = y_clean[:train_n], y_clean[train_n:]

print(f"🧠 Training LightGBM on {len(X_train)} historical candles (from 2023)...")
model = LGBMClassifier(
    n_estimators=350,
    learning_rate=0.03,
    num_leaves=28,
    min_child_samples=60,
    subsample=0.85,
    colsample_bytree=0.75,
    reg_alpha=1.5,
    reg_lambda=5.0,
    random_state=42,
    verbose=-1
)
model.fit(X_train, y_train)

# Evaluate on 5,000 OOS
p_test = model.predict_proba(X_test)
loss_oos = log_loss(y_test, p_test)
print(f"✅ Training Done! OOS 5,000 Bars Log Loss: {loss_oos:.4f}")

# Selective Prediction on OOS
preds_test = np.argmax(p_test, axis=1)
confs_test = np.max(p_test, axis=1)
for th in [0.55, 0.58, 0.60]:
    mask = (preds_test > 0) & (confs_test >= th)
    if mask.sum() > 0:
        prec = (preds_test[mask] == y_test[mask]).mean() * 100
        print(f"   Selective Precision (Conf >= {th*100:.0f}%): {prec:.2f}% ({mask.sum()} signals)")

# =============================================================================
# REPLAY ON ALL 59 SKRIPSI FORWARD TEST TRADES
# =============================================================================
print("\n" + "="*90)
print("🔍 REPLAYING MODEL ON ALL 59 SKRIPSI FORWARD TESTING TRADES")
print("="*90)

df_trades = pd.read_excel('Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx')
df_trades['Waktu Open'] = pd.to_datetime(df_trades['Waktu Open'])

results_replay = []
for idx, row in df_trades.iterrows():
    trade_no = row['Trade Ke-']
    open_time = row['Waktu Open']
    orig_type = row['Tipe']
    orig_result = row['Hasil']
    orig_profit = row['Profit ($ USD)']
    entry_p = row['Harga Entry']
    
    # Find matching candle in df
    candle_time = open_time.floor('15min')
    if candle_time in df_clean.index:
        feat_vec = df_clean.loc[candle_time:candle_time].values
        probs = model.predict_proba(feat_vec)[0]
        p_noise = probs[0] * 100
        p_buy   = probs[1] * 100
        p_sell  = probs[2] * 100
        
        # New model decision with threshold 58%
        if p_buy >= 58.0 and p_buy > p_sell and p_buy > p_noise:
            new_pred = "BUY"
            new_conf = p_buy
        elif p_sell >= 58.0 and p_sell > p_buy and p_sell > p_noise:
            new_pred = "SELL"
            new_conf = p_sell
        else:
            new_pred = "STANDBY"
            new_conf = max(p_buy, p_sell, p_noise)
            
        results_replay.append({
            'Trade': trade_no,
            'Time': open_time,
            'Orig_Type': orig_type,
            'Orig_Result': orig_result,
            'Orig_Profit': orig_profit,
            'New_Pred': new_pred,
            'New_Conf': round(new_conf, 1),
            'P_Buy': round(p_buy, 1),
            'P_Sell': round(p_sell, 1),
            'P_Noise': round(p_noise, 1)
        })

df_rep = pd.DataFrame(results_replay)
print("\n--- REPLAY ON TRADES #52 - #59 (OCT 27 RUNAWAY BULL RALLY) ---")
runaway_rep = df_rep[df_rep['Trade'] >= 52]
print(runaway_rep[['Trade', 'Time', 'Orig_Type', 'Orig_Result', 'Orig_Profit', 'New_Pred', 'New_Conf', 'P_Buy', 'P_Sell']].to_string(index=False))

print("\n--- OVERALL IMPACT SUMMARY ON 59 TRADES ---")
print(f"Total Trades Evaluated: {len(df_rep)}")
# Check how many of the 8 losses in 52-59 were avoided
runaway_sells_avoided = (runaway_rep['New_Pred'] != 'SELL').sum()
runaway_buys_taken    = (runaway_rep['New_Pred'] == 'BUY').sum()
print(f"Runaway Sells Avoided: {runaway_sells_avoided} of 8")
print(f"Runaway Buys Triggered: {runaway_buys_taken} of 8")
