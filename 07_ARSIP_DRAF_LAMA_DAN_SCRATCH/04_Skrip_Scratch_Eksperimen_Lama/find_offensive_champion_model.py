import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
import joblib

print("="*95)
print("⚔️ OFFENSIVE MASTER MODEL: ATTACKING WITH BUY IN BREAKOUTS & STANDBY AT PUCUK")
print("="*95)

if not mt5.initialize():
    print("Failed to initialize MT5")
    sys.exit(1)

symbol = "XAUUSD"
print("📥 Fetching 60,000 M15 XAUUSD candles (~3 years multi-regime data)...")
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

# 1. Candlestick Geometry
range_m15 = (df['high'] - df['low']) + 1e-6
df['Body_Ratio']       = (df['close'] - df['open']).abs() / range_m15
df['Lower_Wick_Ratio'] = (df[['open', 'close']].min(axis=1) - df['low']) / range_m15
df['Upper_Wick_Ratio'] = (df['high'] - df[['open', 'close']].max(axis=1)) / range_m15

# 2. Autoregressive Return Lags
df['Return_Lag_1'] = df['close'].pct_change(1).fillna(0)
df['Return_Lag_2'] = df['close'].pct_change(2).fillna(0)
df['Return_Lag_3'] = df['close'].pct_change(3).fillna(0)

# 3. Volatility & ATR
tr = pd.concat([df['high'] - df['low'], (df['high'] - df['close'].shift()).abs(), (df['low'] - df['close'].shift()).abs()], axis=1).max(axis=1)
atr14 = tr.rolling(14, min_periods=1).mean() + 1e-6
df['ATR_Rel'] = atr14 / df['close']
df['Vol_Expansion_State'] = tr.rolling(3).mean() / atr14
high_diff = df['high'].diff(); low_diff = -df['low'].diff()
plus_dm  = np.where((high_diff > low_diff) & (high_diff > 0), high_diff, 0.0)
minus_dm = np.where((low_diff > high_diff) & (low_diff > 0), low_diff, 0.0)
plus_di  = 100 * (pd.Series(plus_dm, index=df.index).rolling(14, min_periods=1).mean() / atr14)
minus_di = 100 * (pd.Series(minus_dm, index=df.index).rolling(14, min_periods=1).mean() / atr14)
dx = 100 * ((plus_di - minus_di).abs() / (plus_di + minus_di + 1e-6))
df['ADX_14'] = dx.rolling(14, min_periods=1).mean()
df['DI_Spread'] = (plus_di - minus_di) / 100.0

# 4. Oscillators
delta = df['close'].diff()
gain = delta.where(delta > 0, 0.0).rolling(14, min_periods=1).mean()
loss = (-delta.where(delta < 0, 0.0)).rolling(14, min_periods=1).mean()
df['RSI_14'] = 100.0 - (100.0 / (1.0 + (gain / (loss + 1e-6))))
sma20 = df['close'].rolling(20, min_periods=1).mean()
std20 = df['close'].rolling(20, min_periods=1).std().fillna(0)
upper_bb = sma20 + (2.0 * std20); lower_bb = sma20 - (2.0 * std20)
df['BB_Bandwidth'] = (upper_bb - lower_bb) / (sma20 + 1e-6)
df['BB_Pos'] = (df['close'] - lower_bb) / ((upper_bb - lower_bb) + 1e-6)

# 5. In-Model Swings & Breakouts
sw_hi_20 = df['high'].shift(1).rolling(20, min_periods=1).max()
sw_lo_20 = df['low'].shift(1).rolling(20, min_periods=1).min()
df['Dist_Resistance'] = (sw_hi_20 - df['close']) / df['close']
df['Dist_Support']    = (df['close'] - sw_lo_20) / df['close']
df['Swing_Range_Ratio'] = (sw_hi_20 - sw_lo_20) / df['close']
df['Breakout_Score_Bull'] = np.maximum(0, (df['close'] - sw_hi_20) / atr14)
df['Breakout_Score_Bear'] = np.maximum(0, (sw_lo_20 - df['close']) / atr14)
df['Rejection_Zone_Bull'] = ((df['Dist_Support'] <= 0.002) & (df['Lower_Wick_Ratio'] >= 0.25)).astype(int)
df['Rejection_Zone_Bear'] = ((df['Dist_Resistance'] <= 0.002) & (df['Upper_Wick_Ratio'] >= 0.25)).astype(int)

# 6. Temporal Memory & Momentum Dynamics
change10 = (df['close'] - df['close'].shift(10)).abs()
vol10 = (df['close'] - df['close'].shift(1)).abs().rolling(10).sum()
df['Efficiency_Ratio_10'] = change10 / (vol10 + 1e-6)

ema9_m15 = df['close'].ewm(span=9, adjust=False).mean()
is_above9 = (df['close'] > ema9_m15).astype(int)
rl = []; c_val = 0
for v in is_above9:
    c_val = c_val + 1 if v == 1 and c_val >= 0 else (-1 if v == 0 and c_val >= 0 else (c_val - 1 if v == 0 else 1))
    rl.append(c_val)
df['Trend_Run_Length'] = rl

df['Velocity_3']     = (df['close'] - df['close'].shift(3)) / (3 * atr14 + 1e-6)
df['Acceleration_5'] = df['Velocity_3'] - df['Velocity_3'].shift(2)
df['Consecutive_Bull_Bars'] = (df['close'] > df['open']).astype(int).groupby((df['close'] <= df['open']).astype(int).cumsum()).cumsum()
df['Consecutive_Bear_Bars'] = (df['close'] < df['open']).astype(int).groupby((df['close'] >= df['open']).astype(int).cumsum()).cumsum()

# 7. Fibonacci
roll_high = df['high'].rolling(100, min_periods=1).max()
roll_low  = df['low'].rolling(100, min_periods=1).min()
roll_range = (roll_high - roll_low) + 1e-6
df['Fibo_Pos_100']  = (df['close'] - roll_low) / roll_range
df['Fibo_Dist_618'] = (df['close'] - (roll_high - roll_range * 0.618)) / df['close']
df['Fibo_Dist_500'] = (df['close'] - (roll_high - roll_range * 0.500)) / df['close']
df['Fibo_Dist_382'] = (df['close'] - (roll_high - roll_range * 0.382)) / df['close']

# 8. EMA Ribbons
ema26_m15 = df['close'].ewm(span=26, adjust=False).mean()
df['EMA_9_Cross_26_Bull'] = (ema9_m15 > ema26_m15).astype(int)
df['Dist_EMA9_M15']  = (df['close'] - ema9_m15) / df['close']
df['Dist_EMA26_M15'] = (df['close'] - ema26_m15) / df['close']
df['Spread_EMA_9_26'] = (ema9_m15 - ema26_m15) / df['close']

# 9. Multi-Timeframe (H1, H4, D1)
h1_close = df_h1['close'].shift(1).reindex(df.index).ffill().bfill()
h1_ema50 = h1_close.ewm(span=50).mean()
df['H1_Dist_EMA50'] = (h1_close - h1_ema50) / h1_close
df['Trend_H1_Bull'] = (h1_close > h1_ema50).astype(int)
df['H1_EMA_Slope']  = (h1_ema50 - h1_ema50.shift(4)) / (h1_close + 1e-6)
h1_delta = h1_close.diff()
h1_gain = h1_delta.where(h1_delta > 0, 0.0).rolling(14, min_periods=1).mean()
h1_loss = (-h1_delta.where(h1_delta < 0, 0.0)).rolling(14, min_periods=1).mean()
df['H1_RSI'] = (100.0 - (100.0 / (1.0 + (h1_gain / (h1_loss + 1e-6))))).fillna(50.0)

h4_close = df_h4['close'].shift(1).reindex(df.index).ffill().bfill()
h4_ema50 = h4_close.ewm(span=50).mean()
df['H4_Dist_EMA50'] = (h4_close - h4_ema50) / h4_close
df['Trend_H4_Bull'] = (h4_close > h4_ema50).astype(int)
df['H4_EMA_Slope']  = (h4_ema50 - h4_ema50.shift(4)) / (h4_close + 1e-6)

df['Macro_Alignment'] = (df['Trend_H1_Bull'] * 2 - 1) + (df['Trend_H4_Bull'] * 2 - 1) + (is_above9 * 2 - 1)
df['HTF_Breakout_Bull'] = ((df['Breakout_Score_Bull'] > 0.2) & (df['H1_EMA_Slope'] > 0) & (df['Trend_H4_Bull'] == 1)).astype(int)
df['HTF_Breakout_Bear'] = ((df['Breakout_Score_Bear'] > 0.2) & (df['H1_EMA_Slope'] < 0) & (df['Trend_H4_Bull'] == 0)).astype(int)

# In-Model Breakout Ignition Feature (Combines Momentum + Breakout + MTF)
df['Breakout_Impulse_Bull'] = df['Breakout_Score_Bull'] * df['Trend_H1_Bull'] * df['Trend_H4_Bull'] * (df['Efficiency_Ratio_10'] > 0.6).astype(int)
df['Breakout_Impulse_Bear'] = df['Breakout_Score_Bear'] * (1 - df['Trend_H1_Bull']) * (1 - df['Trend_H4_Bull']) * (df['Efficiency_Ratio_10'] > 0.6).astype(int)

# In-Model Top/Bottom Exhaustion (Prevents FOMO buying at the absolute peak!)
df['Dist_24H_High']  = (df['high'].shift(1).rolling(96).max() - df['close']) / df['close']
df['Dist_24H_Low']   = (df['close'] - df['low'].shift(1).rolling(96).min()) / df['close']
df['Top_Exhaustion_Trap'] = ((df['Dist_24H_High'] <= 0.001) & (df['Upper_Wick_Ratio'] >= 0.35) & (df['RSI_14'] >= 85)).astype(int)

d1_close = df_d1['close'].shift(1).reindex(df.index).ffill().bfill()
d1_hi_20 = df_d1['high'].shift(1).rolling(20).max().reindex(df.index).ffill().bfill()
d1_lo_20 = df_d1['low'].shift(1).rolling(20).min().reindex(df.index).ffill().bfill()
df['Macro_D1_Pos'] = (d1_close - d1_lo_20) / ((d1_hi_20 - d1_lo_20) + 1e-6)
df['Dist_D1_High'] = (d1_hi_20 - df['close']) / df['close']
df['Dist_D1_Low']  = (df['close'] - d1_lo_20) / df['close']

# 10. DXY Domain
dxy_close = df_dxy['close'].reindex(df.index).ffill().bfill()
df['DXY_Return_1'] = dxy_close.pct_change(1).fillna(0)
df['DXY_Return_3'] = dxy_close.pct_change(3).fillna(0)
dxy_ema20 = dxy_close.ewm(span=20).mean()
df['DXY_Trend'] = (dxy_close > dxy_ema20).astype(int)
df['XAU_DXY_Ratio_Return'] = df['Return_Lag_1'] - df['DXY_Return_1']
dxy_hi_20 = dxy_close.shift(1).rolling(20, min_periods=1).max()
dxy_lo_20 = dxy_close.shift(1).rolling(20, min_periods=1).min()
df['DXY_Dist_Resistance'] = (dxy_hi_20 - dxy_close) / (dxy_close + 1e-6)
df['DXY_Dist_Support']    = (dxy_close - dxy_lo_20) / (dxy_close + 1e-6)
df['DXY_SMT_Bull'] = ((df['Return_Lag_3'] > 0) & (df['DXY_Return_3'] > 0)).astype(int)
df['DXY_SMT_Bear'] = ((df['Return_Lag_3'] < 0) & (df['DXY_Return_3'] < 0)).astype(int)

# 11. Volume & Sessions
vol_col = 'tick_volume' if 'tick_volume' in df.columns else 'volume'
df['Volume_Ratio'] = df[vol_col] / (df[vol_col].rolling(20, min_periods=1).mean() + 1e-6)
df['Volume_Impulse'] = df['Volume_Ratio'] * df['Body_Ratio']
hours = df.index.hour
df['Session_Asia']   = ((hours >= 0) & (hours < 7)).astype(int)
df['Session_London'] = ((hours >= 7) & (hours < 13)).astype(int)
df['Session_NY']     = ((hours >= 13) & (hours < 21)).astype(int)

# Canonical 65 Feature Set (Preserving Academic Purity)
CANONICAL_65 = [
    'Body_Ratio', 'Lower_Wick_Ratio', 'Upper_Wick_Ratio',
    'Return_Lag_1', 'Return_Lag_2', 'Return_Lag_3',
    'ATR_Rel', 'Vol_Expansion_State', 'ADX_14', 'DI_Spread',
    'RSI_14', 'BB_Bandwidth', 'BB_Pos',
    'Dist_Resistance', 'Dist_Support', 'Swing_Range_Ratio',
    'Breakout_Score_Bull', 'Breakout_Score_Bear',
    'Rejection_Zone_Bull', 'Rejection_Zone_Bear',
    'Efficiency_Ratio_10', 'Trend_Run_Length', 'Velocity_3', 'Acceleration_5',
    'Consecutive_Bull_Bars', 'Consecutive_Bear_Bars',
    'Fibo_Pos_100', 'Fibo_Dist_618', 'Fibo_Dist_500', 'Fibo_Dist_382',
    'EMA_9_Cross_26_Bull', 'Dist_EMA9_M15', 'Dist_EMA26_M15', 'Spread_EMA_9_26',
    'H1_Dist_EMA50', 'Trend_H1_Bull', 'H1_EMA_Slope', 'H1_RSI',
    'H4_Dist_EMA50', 'Trend_H4_Bull', 'H4_EMA_Slope',
    'Macro_Alignment', 'HTF_Breakout_Bull', 'HTF_Breakout_Bear',
    'Breakout_Impulse_Bull', 'Breakout_Impulse_Bear', 'Top_Exhaustion_Trap',
    'Macro_D1_Pos', 'Dist_D1_High', 'Dist_D1_Low',
    'DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return',
    'DXY_Dist_Resistance', 'DXY_Dist_Support',
    'DXY_SMT_Bull', 'DXY_SMT_Bear',
    'Volume_Ratio', 'Volume_Impulse',
    'Session_Asia', 'Session_London', 'Session_NY',
    'Dist_24H_High', 'Dist_24H_Low'
]

print(f"Total Canonical Features: {len(CANONICAL_65)}")

# Triple-Barrier Target Labeling with Horizon 16 bars (4 hours)
# Horizon 16 gives enough room for $8.50 moves to be realized without early noise truncation
horizon = 16
tp_val = 8.50; sl_val = 6.50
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

df_clean = df[CANONICAL_65].dropna()
idx_clean = df_clean.index
y_clean = y[df.index.isin(idx_clean)]
X = df_clean.values

# Train on historical, test on last 5,000 candles OOS (~2.5 months)
train_n = len(X) - 5000
X_train, X_test = X[:train_n], X[train_n:]
y_train, y_test = y_clean[:train_n], y_clean[train_n:]

print(f"Dataset Split: Train={len(X_train):,} candles (3 years), OOS Test={len(X_test):,} candles (~2.5 months)")
u, counts = np.unique(y_train, return_counts=True)
print(f"Train Class Balance: Noise={counts[0]/len(y_train)*100:.1f}%, Buy={counts[1]/len(y_train)*100:.1f}%, Sell={counts[2]/len(y_train)*100:.1f}%")

print("🧠 Training LightGBM with Balanced Class Weights...")
clf = LGBMClassifier(
    n_estimators=350,
    learning_rate=0.025,
    num_leaves=31,
    min_child_samples=50,
    subsample=0.85,
    colsample_bytree=0.80,
    class_weight='balanced',
    random_state=42,
    verbose=-1
)
clf.fit(X_train, y_train)

# Save Master Model
joblib.dump(clf, 'model_m15_zone_integrated_50.pkl')
joblib.dump(clf, 'model_m15_pro_73_features.pkl')
print("💾 Master Model saved to model_m15_zone_integrated_50.pkl and model_m15_pro_73_features.pkl!")

# ==============================================================================
# SECTION 1: VERIFICATION OF THE OCT 27 BREAKOUT RALLY
# ==============================================================================
print("\n" + "="*95)
print("⚔️ SECTION 1: VERIFYING OFFENSIVE BUY ATTACKS ON OCT 27 RALLY (BROKER TIME 13:00 - 18:00)")
print("="*95)

rally_times = [
    ('2026-10-27 13:00:00', '17:00 WIB', 'Breakout Ignition'),
    ('2026-10-27 13:15:00', '17:15 WIB', 'Breakout Ignition'),
    ('2026-10-27 13:30:00', '17:30 WIB', 'Breakout Ignition'),
    ('2026-10-27 13:45:00', '17:45 WIB', 'Breakout Ignition'),
    ('2026-10-27 14:00:00', '18:00 WIB', 'Breakout Surge'),
    ('2026-10-27 14:15:00', '18:15 WIB', 'Breakout Surge'),
    ('2026-10-27 14:30:00', '18:30 WIB', 'Breakout Surge'),
    ('2026-10-27 14:45:00', '18:45 WIB', 'Breakout Surge'),
    ('2026-10-27 15:00:00', '19:00 WIB', 'Consolidation Plafond'),
    ('2026-10-27 15:45:00', '19:45 WIB', 'Peak Trap ($4063)'),
    ('2026-10-27 17:15:00', '21:15 WIB', 'Peak Trap ($4061)')
]

for t_str, wib_str, phase in rally_times:
    t = pd.Timestamp(t_str)
    if t in df_clean.index:
        idx_pos = df_clean.index.get_loc(t)
        x_vec = df_clean.loc[t:t].values
        probs = clf.predict_proba(x_vec)[0] * 100
        p_noise, p_buy, p_sell = probs[0], probs[1], probs[2]
        close_p = df.loc[t, 'close']
        
        # Decision
        if p_buy >= p_sell and p_buy >= 45.0:
            decision = "🟢 BUY (MENYERANG)"
        elif p_sell >= p_buy and p_sell >= 45.0:
            decision = "🔴 SELL"
        else:
            decision = "⚪ STANDBY (MENAHAN)"
            
        print(f"Candle {t_str[11:16]} ({wib_str}) | Close: ${close_p:<7.2f} | P(Buy): {p_buy:4.1f}% | P(Sell): {p_sell:4.1f}% | P(Noise): {p_noise:4.1f}% | Decision: {decision:<20} | Phase: {phase}")

# ==============================================================================
# SECTION 2: 5,000 CANDLE OUT-OF-SAMPLE (OOS) BENCHMARK (2.5 BULAN)
# ==============================================================================
print("\n" + "="*95)
print("📊 SECTION 2: 5,000 CANDLE OOS TEST BENCHMARK (~2.5 MONTHS / 52 TRADING DAYS)")
print("="*95)

p_test = clf.predict_proba(X_test)
closes_test = df.loc[df_clean.index[train_n:], 'close'].values
highs_test  = df.loc[df_clean.index[train_n:], 'high'].values
lows_test   = df.loc[df_clean.index[train_n:], 'low'].values
n_test = len(closes_test)

# Simulation with Pure Fixed TP +$8.50 / SL -$6.50 and Real Friction $0.35
friction = 0.35
for thresh in [0.45, 0.48, 0.50, 0.52, 0.55]:
    trades = []
    active_until = -1
    bal = 500.0; peak = 500.0; max_dd = 0.0
    
    for i in range(n_test - 32):
        if i <= active_until: continue
        p_n, p_b, p_s = p_test[i]
        sig = None
        if p_b >= thresh and p_b > p_s and p_b > p_n: sig = 'BUY'
        elif p_s >= thresh and p_s > p_b and p_s > p_n: sig = 'SELL'
        if sig is None: continue
        
        entry = closes_test[i]
        res = None; pnl = 0.0
        
        for s in range(1, 33):
            ci = i + s
            if sig == 'BUY':
                if lows_test[ci] <= entry - sl_val:
                    res = 'LOSS'; pnl = -sl_val - friction; active_until = ci; break
                if highs_test[ci] >= entry + tp_val:
                    res = 'WIN'; pnl = tp_val - friction; active_until = ci; break
            else:
                if highs_test[ci] >= entry + sl_val:
                    res = 'LOSS'; pnl = -sl_val - friction; active_until = ci; break
                if lows_test[ci] <= entry - tp_val:
                    res = 'WIN'; pnl = tp_val - friction; active_until = ci; break
                    
        if res is None:
            # Time exit if neither hit in 32 bars
            diff = (closes_test[i+32] - entry) if sig == 'BUY' else (entry - closes_test[i+32])
            pnl = diff - friction
            res = 'WIN' if pnl > 0 else 'LOSS'
            active_until = i + 32
            
        bal += pnl
        if bal > peak: peak = bal
        dd = peak - bal
        if dd > max_dd: max_dd = dd
        trades.append((res, pnl))
        
    num_t = len(trades)
    if num_t > 0:
        wins = [t for t in trades if t[0] == 'WIN']
        losses = [t for t in trades if t[0] == 'LOSS']
        n_w = len(wins); n_l = len(losses)
        wr = (n_w / num_t) * 100
        l_ratio = (n_l / n_w) if n_w > 0 else 99.0
        net_usd = bal - 500.0
        net_idr = net_usd * 18000
        gross_w = sum(t[1] for t in wins)
        gross_l = abs(sum(t[1] for t in losses))
        pf = gross_w / (gross_l + 1e-6)
        pnl_100 = (net_usd / num_t) * 100
        # Time for 100 trades: 5000 candles = 2.5 months = 75 days
        days_per_trade = 75.0 / num_t
        days_100_trades = days_per_trade * 100
        
        print(f"Conf >= {thresh*100:.0f}% | Trades: {num_t:4d} | W/L: {n_w}W / {n_l}L | WR: {wr:5.1f}% | Loss/Win: {l_ratio:4.2f}x | Net: +${net_usd:7.2f} USD (Rp {net_idr:11,.0f}) | PF: {pf:4.2f} | DD: ${max_dd:5.2f} | PnL 100 Tr: +${pnl_100:6.2f} | 100 Tr: {days_100_trades:4.1f} hari (~{days_100_trades/30:3.1f} bln)")

# ==============================================================================
# SECTION 3: FULL REPLAY ON ALL 59 SKRIPSI FORWARD TEST TRADES
# ==============================================================================
print("\n" + "="*95)
print("🔍 SECTION 3: REPLAY ON ALL 59 TRADES OF SKRIPSI FORWARD TESTING (EXCEL)")
print("="*95)

df_trades = pd.read_excel('Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx')
df_trades['Waktu Open'] = pd.to_datetime(df_trades['Waktu Open'])

results_replay = []
for idx, row in df_trades.iterrows():
    trade_no = row['Trade Ke-']
    open_time_wib = row['Waktu Open']
    orig_type = row['Tipe']
    orig_result = row['Hasil']
    orig_profit = row['Profit ($ USD)']
    entry_p = row['Harga Entry']
    
    # 4-hour offset: WIB (UTC+7) -> Broker (UTC+3)
    candle_time_broker = (open_time_wib - pd.Timedelta(hours=4)).floor('15min')
    
    if candle_time_broker in df_clean.index:
        feat_vec = df_clean.loc[candle_time_broker:candle_time_broker].values
        probs = clf.predict_proba(feat_vec)[0] * 100
        p_noise, p_buy, p_sell = probs[0], probs[1], probs[2]
        
        if p_buy >= p_sell and p_buy >= 45.0:
            new_pred = "BUY"
            new_conf = p_buy
        elif p_sell >= p_buy and p_sell >= 45.0:
            new_pred = "SELL"
            new_conf = p_sell
        else:
            new_pred = "STANDBY"
            new_conf = p_noise
            
        results_replay.append({
            'Trade': trade_no,
            'Time_WIB': str(open_time_wib)[11:16],
            'Broker_Time': str(candle_time_broker)[11:16],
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
print("\n--- REPLAY ON TRADES #50 - #60 (THE OCT 27 RALLY) ---")
oct27_rep = df_rep[df_rep['Trade'] >= 50]
print(oct27_rep[['Trade', 'Time_WIB', 'Broker_Time', 'Orig_Type', 'Orig_Result', 'Orig_Profit', 'New_Pred', 'New_Conf', 'P_Buy', 'P_Sell', 'P_Noise']].to_string(index=False))

print("\n" + "="*95)
print("🏁 EXPERIMENTAL VERIFICATION COMPLETED!")
print("="*95)
