import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd, MetaTrader5 as mt5
from lightgbm import LGBMClassifier

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
mt5.initialize(path=MT5_PATH)
symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
n_candles = 25000
r_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, n_candles)
try: r_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, n_candles)
except: r_dxy = None
mt5.shutdown()

df = pd.DataFrame(r_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_dxy = pd.DataFrame(r_dxy) if r_dxy is not None else None
if df_dxy is not None:
    df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

print(f"Data loaded: {len(df)} M15 bars, DXY: {len(df_dxy) if df_dxy is not None else 0}")

# Build comprehensive institutional feature set
# 1. Price action / Candlestick
range_m15 = (df['high'] - df['low']) + 1e-6
body_sz = (df['close'] - df['open']).abs()
lower_wick = df[['open', 'close']].min(axis=1) - df['low']
upper_wick = df['high'] - df[['open', 'close']].max(axis=1)

df['Body_Ratio'] = body_sz / range_m15
df['Lower_Wick_Ratio'] = lower_wick / range_m15
df['Upper_Wick_Ratio'] = upper_wick / range_m15
df['Candle_Speed_1'] = body_sz / range_m15
df['Reversal_Pinbar_Bull'] = ((df['Lower_Wick_Ratio'] >= 0.60) & (df['Body_Ratio'] <= 0.25)).astype(int)
df['Reversal_Pinbar_Bear'] = ((df['Upper_Wick_Ratio'] >= 0.60) & (df['Body_Ratio'] <= 0.25)).astype(int)

# 2. Volatility & ATR
tr = pd.concat([df['high'] - df['low'], (df['high'] - df['close'].shift()).abs(), (df['low'] - df['close'].shift()).abs()], axis=1).max(axis=1)
df['ATR_14'] = tr.rolling(14, min_periods=1).mean() + 1e-6
atr_96 = df['ATR_14'].rolling(96, min_periods=1).mean() + 1e-6
df['ATR_Compression_Ratio'] = df['ATR_14'] / atr_96
df['Volatility_Burst_3'] = df['ATR_14'] / (df['ATR_14'].shift(3) + 1e-6)

# 3. Market Structure / Swings (Shifted 1 to avoid lookahead)
df['Swing_High_20'] = df['high'].shift(1).rolling(20, min_periods=1).max()
df['Swing_Low_20']  = df['low'].shift(1).rolling(20, min_periods=1).min()
df['Dist_Support']    = (df['close'] - df['Swing_Low_20']) / df['close']
df['Dist_Resistance'] = (df['Swing_High_20'] - df['close']) / df['close']
df['Swing_Range_Ratio'] = (df['Swing_High_20'] - df['Swing_Low_20']) / df['close']

# Premium / Discount Zone within 20 bar swing
swing_span = (df['Swing_High_20'] - df['Swing_Low_20']) + 1e-6
df['Equilibrium_20'] = (df['close'] - df['Swing_Low_20']) / swing_span # 0 = bottom, 1 = top
df['In_Discount_Zone'] = (df['Equilibrium_20'] <= 0.40).astype(int)
df['In_Premium_Zone']  = (df['Equilibrium_20'] >= 0.60).astype(int)

# 4. Fair Value Gaps (FVG)
df['FVG_Bull'] = (df['low'] > df['high'].shift(2)).astype(int)
df['FVG_Bear'] = (df['high'] < df['low'].shift(2)).astype(int)
df['FVG_Bull_Size'] = np.maximum(0.0, df['low'] - df['high'].shift(2)) / df['ATR_14']
df['FVG_Bear_Size'] = np.maximum(0.0, df['low'].shift(2) - df['high']) / df['ATR_14']

# 5. Liquidity Sweeps (Shifted Swing Levels)
df['Liquidity_Sweep_High'] = ((df['high'] > df['Swing_High_20']) & (df['close'] < df['Swing_High_20'])).astype(int)
df['Liquidity_Sweep_Low']  = ((df['low'] < df['Swing_Low_20']) & (df['close'] > df['Swing_Low_20'])).astype(int)

# 6. Higher Timeframe Swings (24H = 96 bars, Weekly = 480 bars)
sw_hi_96 = df['high'].shift(1).rolling(96, min_periods=1).max()
sw_lo_96 = df['low'].shift(1).rolling(96, min_periods=1).min()
df['Range_24H_Ratio'] = (sw_hi_96 - sw_lo_96) / df['close']
df['Dist_24H_High']   = (sw_hi_96 - df['close']) / df['close']
df['Dist_24H_Low']    = (df['close'] - sw_lo_96) / df['close']

sw_hi_480 = df['high'].shift(1).rolling(480, min_periods=1).max()
sw_lo_480 = df['low'].shift(1).rolling(480, min_periods=1).min()
df['Weekly_Range_Pos'] = (df['close'] - sw_lo_480) / ((sw_hi_480 - sw_lo_480) + 1e-6)

# 7. Asian Session Liquidity Sweeps
hours = df.index.hour
is_asia = (hours >= 0) & (hours < 7)
asia_hi = df['high'].where(is_asia).groupby(df.index.date).transform('max').fillna(method='ffill')
asia_lo = df['low'].where(is_asia).groupby(df.index.date).transform('min').fillna(method='ffill')
df['Sweep_Asia_High'] = ((df['high'] > asia_hi) & (df['close'] < asia_hi)).astype(int)
df['Sweep_Asia_Low']  = ((df['low'] < asia_lo) & (df['close'] > asia_lo)).astype(int)
df['Dist_Asia_High']  = (asia_hi - df['close']) / (df['ATR_14'] + 1e-6)
df['Dist_Asia_Low']   = (df['close'] - asia_lo) / (df['ATR_14'] + 1e-6)

# 8. Previous Day High / Low (PDH / PDL) Sweeps (Shifted 1 Day - Zero Leakage)
daily_hi = df['high'].groupby(df.index.date).max().shift(1)
daily_lo = df['low'].groupby(df.index.date).min().shift(1)
df_date = pd.Series(df.index.date, index=df.index)
df['PDH'] = df_date.map(daily_hi).fillna(method='bfill')
df['PDL'] = df_date.map(daily_lo).fillna(method='bfill')
df['Sweep_PDH'] = ((df['high'] > df['PDH']) & (df['close'] < df['PDH'])).astype(int)
df['Sweep_PDL'] = ((df['low'] < df['PDL']) & (df['close'] > df['PDL'])).astype(int)
df['Dist_PDH']  = (df['PDH'] - df['close']) / (df['ATR_14'] + 1e-6)
df['Dist_PDL']  = (df['close'] - df['PDL']) / (df['ATR_14'] + 1e-6)

# 9. Volume & Displacement
vol_col = 'tick_volume' if 'tick_volume' in df.columns else 'volume'
vol_mean_20 = df[vol_col].rolling(20, min_periods=1).mean() + 1e-6
df['Volume_Ratio'] = df[vol_col] / vol_mean_20
df['Volume_Surge_2x'] = (df['Volume_Ratio'] >= 2.0).astype(int)
df['Volume_Ratio_5'] = df[vol_col] / (df[vol_col].rolling(5, min_periods=1).mean() + 1e-6)

# 10. Multi-scale EMA System (Continuous M15 representations of MTF)
ema9   = df['close'].ewm(span=9, adjust=False).mean()
ema21  = df['close'].ewm(span=21, adjust=False).mean()
ema50  = df['close'].ewm(span=50, adjust=False).mean()
ema200 = df['close'].ewm(span=200, adjust=False).mean()
ema800 = df['close'].ewm(span=800, adjust=False).mean()

df['Bull_Ribbon_M15'] = ((ema9 > ema21) & (ema21 > ema50) & (ema50 > ema200)).astype(int)
df['Bear_Ribbon_M15'] = ((ema9 < ema21) & (ema21 < ema50) & (ema50 < ema200)).astype(int)
df['EMA_Spread']      = (ema9 - ema200) / (df['ATR_14'] + 1e-6)
df['Overextension_EMA9'] = (df['close'] - ema9) / df['ATR_14']
df['Trend_H1_Bull']   = (df['close'] > ema200).astype(int)
df['Trend_H1_Strong'] = ((df['close'] > ema200) & (ema200 > ema800)).astype(int)
df['H1_Dist_EMA50']   = (df['close'] - ema200) / (df['close'] + 1e-6)
df['Trend_H4_Bull']   = (df['close'] > ema800).astype(int)

# 11. Momentum Oscillators & Technicals
delta15 = df['close'].diff()
gain15 = delta15.where(delta15 > 0, 0.0).rolling(14, min_periods=1).mean()
loss15 = (-delta15.where(delta15 < 0, 0.0)).rolling(14, min_periods=1).mean()
df['RSI_14'] = 100.0 - (100.0 / (1.0 + (gain15 / (loss15 + 1e-6))))

sma20 = df['close'].rolling(20, min_periods=1).mean()
std20 = df['close'].rolling(20, min_periods=1).std().fillna(0)
df['BB_Bandwidth'] = (4 * std20) / (sma20 + 1e-9)
df['BB_Pos'] = (df['close'] - (sma20 - 2*std20)) / (4*std20 + 1e-6)

high_diff = df['high'].diff(); low_diff = -df['low'].diff()
plus_dm  = np.where((high_diff > low_diff) & (high_diff > 0), high_diff, 0.0)
minus_dm = np.where((low_diff > high_diff) & (low_diff > 0), low_diff, 0.0)
plus_di  = 100 * (pd.Series(plus_dm, index=df.index).rolling(14, min_periods=1).mean() / df['ATR_14'])
minus_di = 100 * (pd.Series(minus_dm, index=df.index).rolling(14, min_periods=1).mean() / df['ATR_14'])
dx = 100 * ((plus_di - minus_di).abs() / (plus_di + minus_di + 1e-6))
df['ADX_14'] = dx.rolling(14, min_periods=1).mean()

# Returns
df['XAU_Return_1'] = df['close'].pct_change(1).fillna(0)
df['XAU_Return_3'] = df['close'].pct_change(3).fillna(0)
df['XAU_Return_5'] = df['close'].pct_change(5).fillna(0)
df['XAU_Return_10'] = df['close'].pct_change(10).fillna(0)

# Slanted Channel Features
roll_high_20 = df['high'].shift(1).rolling(20, min_periods=1).max()
roll_low_20  = df['low'].shift(1).rolling(20, min_periods=1).min()
df['Slope_Upper_Channel'] = (roll_high_20 - roll_high_20.shift(5)) / df['ATR_14']
df['Slope_Lower_Channel'] = (roll_low_20 - roll_low_20.shift(5)) / df['ATR_14']
df['Channel_Width_Ratio'] = (roll_high_20 - roll_low_20) / df['ATR_14']
df['Slanted_Breakout_Bull'] = ((df['close'] > roll_high_20) & (df['Slope_Upper_Channel'] > 0)).astype(int)
df['Slanted_Breakout_Bear'] = ((df['close'] < roll_low_20) & (df['Slope_Lower_Channel'] < 0)).astype(int)

# Sessions and Time
df['Hour_Sin'] = np.sin(2 * np.pi * hours / 24.0)
df['Hour_Cos'] = np.cos(2 * np.pi * hours / 24.0)
df['Day_Sin']  = np.sin(2 * np.pi * df.index.dayofweek / 7.0)
df['Day_Cos']  = np.cos(2 * np.pi * df.index.dayofweek / 7.0)
df['Session_Asia']   = ((hours >= 21) | (hours < 7)).astype(int)
df['Session_London'] = ((hours >= 7) & (hours < 13)).astype(int)
df['Session_NY']     = ((hours >= 13) & (hours < 21)).astype(int)

# DXY Intermarket Features
if df_dxy is not None and len(df_dxy) > 0:
    dxy_m15 = df_dxy['close'].reindex(df.index, method='ffill').fillna(method='bfill')
    df['DXY_Return_1'] = dxy_m15.pct_change(1).fillna(0)
    df['DXY_Return_3'] = dxy_m15.pct_change(3).fillna(0)
    dxy_ema20 = dxy_m15.ewm(span=20).mean()
    df['DXY_Trend'] = (dxy_m15 > dxy_ema20).astype(int)
    df['XAU_DXY_Ratio_Return'] = df['XAU_Return_1'] - df['DXY_Return_1']
    dxy_sw_hi = dxy_m15.shift(1).rolling(20, min_periods=1).max()
    dxy_sw_lo = dxy_m15.shift(1).rolling(20, min_periods=1).min()
    df['DXY_Dist_Resistance'] = (dxy_sw_hi - dxy_m15) / (dxy_m15 + 1e-6)
    df['DXY_Dist_Support']    = (dxy_m15 - dxy_sw_lo) / (dxy_m15 + 1e-6)
    df['DXY_At_Demand_POI']   = (df['DXY_Dist_Support'] <= 0.0010).astype(int)
    df['DXY_RSI_14'] = 50.0
    # SMT Divergence
    xau_hl = (df['high'] > df['high'].shift(1)) & (df['high'].shift(1) > df['high'].shift(2))
    dxy_hl = (dxy_m15 > dxy_m15.shift(1)) & (dxy_m15.shift(1) > dxy_m15.shift(2))
    df['SMT_Bearish_Divergence'] = (xau_hl & dxy_hl).astype(int) # Emas naik, DXY juga naik -> Anomali korelasi
    xau_ll = (df['low'] < df['low'].shift(1)) & (df['low'].shift(1) < df['low'].shift(2))
    dxy_ll = (dxy_m15 < dxy_m15.shift(1)) & (dxy_m15.shift(1) < dxy_m15.shift(2))
    df['SMT_Bullish_Divergence'] = (xau_ll & dxy_ll).astype(int) # Emas turun, DXY juga turun -> Anomali korelasi
else:
    for col in ['DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return',
                'DXY_Dist_Resistance', 'DXY_Dist_Support', 'DXY_At_Demand_POI', 'DXY_RSI_14',
                'SMT_Bearish_Divergence', 'SMT_Bullish_Divergence']:
        df[col] = 0.0

# In-Model Confluence Score (Direct model feature, not a rule filter!)
df['Model_Confluence_Bull'] = (df['FVG_Bull'] + df['Liquidity_Sweep_Low'] + df['Bull_Ribbon_M15'] + df['In_Discount_Zone'] + df['Sweep_PDL'] + df['Sweep_Asia_Low']).astype(float)
df['Model_Confluence_Bear'] = (df['FVG_Bear'] + df['Liquidity_Sweep_High'] + df['Bear_Ribbon_M15'] + df['In_Premium_Zone'] + df['Sweep_PDH'] + df['Sweep_Asia_High']).astype(float)

FEATURE_COLS = [c for c in df.columns if c not in ['open', 'high', 'low', 'close', 'tick_volume', 'spread', 'real_volume', 'PDH', 'PDL', 'Equilibrium_20']]
print(f"Total engineered features: {len(FEATURE_COLS)}")

# Split Train & Test (5000 OOS bars)
test_len = 5000
BUFFER = 32
train_n = len(df) - test_len - BUFFER

train_df = df.iloc[:train_n].copy()
test_df  = df.iloc[-test_len:].copy()

c_tr = train_df['close'].values; h_tr = train_df['high'].values; l_tr = train_df['low'].values
c_te = test_df['close'].values;  h_te = test_df['high'].values;  l_te = test_df['low'].values
n_te = len(c_te)

TP = 8.50
SL = 6.50
HORIZON = 32
FRICTION = 0.35

y_tr = np.zeros(train_n, dtype=int)
for i in range(train_n - HORIZON):
    c0 = c_tr[i]
    b_hit = 0; s_hit = 0
    for s in range(1, HORIZON + 1):
        if l_tr[i + s] <= c0 - SL: b_hit = -1; break
        if h_tr[i + s] >= c0 + TP: b_hit = 1; break
    for s in range(1, HORIZON + 1):
        if h_tr[i + s] >= c0 + SL: s_hit = -1; break
        if l_tr[i + s] <= c0 - TP: s_hit = 1; break
    if b_hit == 1 and s_hit != 1: y_tr[i] = 1
    elif s_hit == 1 and b_hit != 1: y_tr[i] = 2
    else: y_tr[i] = 0

print(f"Train labels: 0(Noise)={np.sum(y_tr==0)}, 1(Buy)={np.sum(y_tr==1)}, 2(Sell)={np.sum(y_tr==2)}")

# Save processed dataset for quick experimentation
df.to_parquet(r"d:\SKRIPSI INFORMATIKA\scratch\cached_features_all.parquet")
print("Features cached to parquet!")
