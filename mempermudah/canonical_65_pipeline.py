import numpy as np
import pandas as pd

# 65 FITUR RESMI PEMENANG 100% IN-MODEL INTELLIGENCE (ZERO-LEAKAGE / 100% KAUSAL)
CANONICAL_65 = [
    'Body_Ratio', 'Lower_Wick_Ratio', 'Upper_Wick_Ratio', 'FVG_Bull', 'FVG_Bear',
    'Dist_Support', 'Dist_Resistance', 'Swing_Range_Ratio', 'Volume_Ratio',
    'CHoCH_Bull', 'CHoCH_Bear', 'BOS_Bull', 'BOS_Bear',
    'Liquidity_Sweep_High', 'Liquidity_Sweep_Low', 'Order_Block_Bull', 'Order_Block_Bear',
    'Fibo_Pos_100', 'Fibo_Dist_382',
    'RSI_14', 'BB_Bandwidth', 'BB_Pos', 'XAU_Return_1', 'ATR_14', 'ADX_14',
    'DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return',
    'DXY_Dist_Resistance', 'DXY_Dist_Support', 'DXY_At_Demand_POI', 'DXY_RSI_14',
    'Trend_H1_Bull', 'Trend_H1_Strong', 'H1_Dist_EMA50',
    'Trend_H4_Bull', 'Session_Asia', 'Session_London', 'Session_NY',
    'Hour_Sin', 'Hour_Cos', 'Day_Sin', 'Day_Cos',
    'Bull_Ribbon_M15', 'Bear_Ribbon_M15', 'EMA_Spread', 'In_Discount_Zone', 'In_Premium_Zone',
    'XAU_Return_3', 'XAU_Return_5', 'XAU_Return_10', 'Volume_Ratio_5', 'Volume_Surge_2x',
    'Candle_Speed_1', 'Volatility_Burst_3', 'Reversal_Pinbar_Bull', 'Reversal_Pinbar_Bear',
    'Momentum_Continuation_Bull', 'Momentum_Continuation_Bear',
    'Range_24H_Ratio', 'Dist_24H_High', 'Dist_24H_Low', 'Weekly_Range_Pos',
    'Overextension_EMA9'
]

def extract_canonical_65_features(df_m15, df_h1=None, df_h4=None, df_dxy=None, df_d1=None):
    df = df_m15.copy()
    if 'time' in df.columns:
        df['time'] = pd.to_datetime(df['time'], unit='s' if pd.api.types.is_numeric_dtype(df['time']) else None)
        df.set_index('time', inplace=True)

    # 1. Candlestick Geometry
    range_m15 = (df['high'] - df['low']) + 1e-6
    df['Body_Ratio'] = (df['close'] - df['open']).abs() / range_m15
    df['Lower_Wick_Ratio'] = (df[['open', 'close']].min(axis=1) - df['low']) / range_m15
    df['Upper_Wick_Ratio'] = (df['high'] - df[['open', 'close']].max(axis=1)) / range_m15

    # 2. SMC Imbalances & Swings
    df['FVG_Bull'] = (df['low'] > df['high'].shift(2)).astype(int)
    df['FVG_Bear'] = (df['high'] < df['low'].shift(2)).astype(int)
    df['Swing_High_20'] = df['high'].shift(1).rolling(20, min_periods=1).max()
    df['Swing_Low_20']  = df['low'].shift(1).rolling(20, min_periods=1).min()
    df['Dist_Support']    = (df['close'] - df['Swing_Low_20']) / df['close']
    df['Dist_Resistance'] = (df['Swing_High_20'] - df['close']) / df['close']
    df['Swing_Range_Ratio'] = (df['Swing_High_20'] - df['Swing_Low_20']) / df['close']

    # Equilibrium & Zones
    swing_span = (df['Swing_High_20'] - df['Swing_Low_20']) + 1e-6
    eq20 = (df['close'] - df['Swing_Low_20']) / swing_span
    df['In_Discount_Zone'] = (eq20 <= 0.40).astype(int)
    df['In_Premium_Zone']  = (eq20 >= 0.60).astype(int)

    # 3. Volume & Flow
    vol_col = 'tick_volume' if 'tick_volume' in df.columns else 'volume'
    df['Volume_Ratio'] = df[vol_col] / (df[vol_col].rolling(20, min_periods=1).mean() + 1e-6)
    ema50_m15 = df['close'].ewm(span=50, adjust=False).mean()
    df['CHoCH_Bull'] = ((df['close'] > df['Swing_High_20']) & (df['close'].shift(5) < ema50_m15)).astype(int)
    df['CHoCH_Bear'] = ((df['close'] < df['Swing_Low_20']) & (df['close'].shift(5) > ema50_m15)).astype(int)
    df['BOS_Bull'] = ((df['close'] > df['Swing_High_20']) & (df['Volume_Ratio'] >= 1.2)).astype(int)
    df['BOS_Bear'] = ((df['close'] < df['Swing_Low_20']) & (df['Volume_Ratio'] >= 1.2)).astype(int)
    df['Liquidity_Sweep_High'] = ((df['high'] > df['Swing_High_20']) & (df['close'] < df['Swing_High_20'])).astype(int)
    df['Liquidity_Sweep_Low']  = ((df['low'] < df['Swing_Low_20']) & (df['close'] > df['Swing_Low_20'])).astype(int)

    # 4. Order Blocks
    body_sz = (df['close'] - df['open']).abs()
    avg_body = body_sz.rolling(20, min_periods=1).mean()
    imp_up = (df['close'] > df['open']) & (body_sz > 1.5 * avg_body)
    imp_dn = (df['close'] < df['open']) & (body_sz > 1.5 * avg_body)
    df['Order_Block_Bull'] = ((df['close'] < df['open']).shift(2).fillna(False) & imp_up.fillna(False)).astype(int)
    df['Order_Block_Bear'] = ((df['close'] > df['open']).shift(2).fillna(False) & imp_dn.fillna(False)).astype(int)

    # 5. Fibonacci
    lookback_fibo = 100
    roll_high = df['high'].rolling(lookback_fibo, min_periods=1).max()
    roll_low  = df['low'].rolling(lookback_fibo, min_periods=1).min()
    roll_range = (roll_high - roll_low) + 1e-6
    df['Fibo_Pos_100'] = (df['close'] - roll_low) / roll_range
    df['Fibo_Dist_382'] = (df['close'] - (roll_high - roll_range * 0.382)) / df['close']

    # 6. Oscillators & Volatilitas
    delta15 = df['close'].diff()
    gain15 = delta15.where(delta15 > 0, 0.0).rolling(14, min_periods=1).mean()
    loss15 = (-delta15.where(delta15 < 0, 0.0)).rolling(14, min_periods=1).mean()
    df['RSI_14'] = 100.0 - (100.0 / (1.0 + (gain15 / (loss15 + 1e-6))))
    sma20 = df['close'].rolling(20, min_periods=1).mean()
    std20 = df['close'].rolling(20, min_periods=1).std().fillna(0)
    df['BB_Bandwidth'] = (4 * std20) / (sma20 + 1e-9)
    df['BB_Pos'] = (df['close'] - (sma20 - 2*std20)) / (4*std20 + 1e-6)
    df['XAU_Return_1'] = df['close'].pct_change(1).fillna(0)

    # 7. ATR & ADX
    high_diff = df['high'].diff(); low_diff = -df['low'].diff()
    plus_dm  = np.where((high_diff > low_diff) & (high_diff > 0), high_diff, 0.0)
    minus_dm = np.where((low_diff > high_diff) & (low_diff > 0), low_diff, 0.0)
    tr = pd.concat([df['high'] - df['low'], (df['high'] - df['close'].shift()).abs(), (df['low'] - df['close'].shift()).abs()], axis=1).max(axis=1)
    atr14 = tr.rolling(14, min_periods=1).mean() + 1e-6
    df['ATR_14'] = atr14
    plus_di  = 100 * (pd.Series(plus_dm, index=df.index).rolling(14, min_periods=1).mean() / atr14)
    minus_di = 100 * (pd.Series(minus_dm, index=df.index).rolling(14, min_periods=1).mean() / atr14)
    dx = 100 * ((plus_di - minus_di).abs() / (plus_di + minus_di + 1e-6))
    df['ADX_14'] = dx.rolling(14, min_periods=1).mean()

    # 8. Intermarket DXY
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
    else:
        for col in ['DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return',
                    'DXY_Dist_Resistance', 'DXY_Dist_Support', 'DXY_At_Demand_POI', 'DXY_RSI_14']:
            df[col] = 0.0

    # 9. Multi-Timeframe Continuous M15 Macro (100% Causal, Zero-Lookahead)
    ema9_m15   = df['close'].ewm(span=9, adjust=False).mean()
    ema21_m15  = df['close'].ewm(span=21, adjust=False).mean()
    ema50_c    = df['close'].ewm(span=50, adjust=False).mean()
    ema200_m15 = df['close'].ewm(span=200, adjust=False).mean()
    ema800_m15 = df['close'].ewm(span=800, adjust=False).mean()
    
    df['Trend_H1_Bull']   = (df['close'] > ema200_m15).astype(int)
    df['Trend_H1_Strong'] = ((df['close'] > ema200_m15) & (ema200_m15 > ema800_m15)).astype(int)
    df['H1_Dist_EMA50']   = (df['close'] - ema200_m15) / (df['close'] + 1e-6)
    df['Trend_H4_Bull']   = (df['close'] > ema800_m15).astype(int)

    # 10. Multi-Scale EMA Ribbon & Spread
    df['Bull_Ribbon_M15'] = ((ema9_m15 > ema21_m15) & (ema21_m15 > ema50_c) & (ema50_c > ema200_m15)).astype(int)
    df['Bear_Ribbon_M15'] = ((ema9_m15 < ema21_m15) & (ema21_m15 < ema50_c) & (ema50_c < ema200_m15)).astype(int)
    df['EMA_Spread']      = (ema9_m15 - ema200_m15) / (df['ATR_14'] + 1e-6)

    # 11. Temporal Cyclical & Sesi Bursa
    hours = df.index.hour
    df['Hour_Sin'] = np.sin(2 * np.pi * hours / 24.0)
    df['Hour_Cos'] = np.cos(2 * np.pi * hours / 24.0)
    df['Day_Sin']  = np.sin(2 * np.pi * df.index.dayofweek / 7.0)
    df['Day_Cos']  = np.cos(2 * np.pi * df.index.dayofweek / 7.0)

    df['Session_Asia']   = ((hours >= 21) | (hours < 7)).astype(int)
    df['Session_London'] = ((hours >= 7) & (hours < 13)).astype(int)
    df['Session_NY']     = ((hours >= 13) & (hours < 21)).astype(int)

    # 12. Momentum & Volatilitas Tambahan
    df['XAU_Return_3'] = df['close'].pct_change(3).fillna(0)
    df['XAU_Return_5'] = df['close'].pct_change(5).fillna(0)
    df['XAU_Return_10'] = df['close'].pct_change(10).fillna(0)
    df['Volume_Ratio_5'] = df[vol_col] / (df[vol_col].rolling(5, min_periods=1).mean() + 1e-6)
    df['Volume_Surge_2x'] = (df['Volume_Ratio'] >= 2.0).astype(int)
    df['Candle_Speed_1'] = (df['close'] - df['open']).abs() / (df['high'] - df['low'] + 1e-6)
    df['Volatility_Burst_3'] = df['ATR_14'] / (df['ATR_14'].shift(3) + 1e-6)

    lower_wick = df[['open', 'close']].min(axis=1) - df['low']
    upper_wick = df['high'] - df[['open', 'close']].max(axis=1)
    candle_range = (df['high'] - df['low']) + 1e-6
    df['Reversal_Pinbar_Bull'] = ((lower_wick / candle_range >= 0.60) & (body_sz / candle_range <= 0.25)).astype(int)
    df['Reversal_Pinbar_Bear'] = ((upper_wick / candle_range >= 0.60) & (body_sz / candle_range <= 0.25)).astype(int)
    df['Momentum_Continuation_Bull'] = ((df['close'] > df['open']) & (df['close'].shift(1) > df['open'].shift(1))).astype(int)
    df['Momentum_Continuation_Bear'] = ((df['close'] < df['open']) & (df['close'].shift(1) < df['open'].shift(1))).astype(int)

    sw_hi_96 = df['high'].shift(1).rolling(96, min_periods=1).max()
    sw_lo_96 = df['low'].shift(1).rolling(96, min_periods=1).min()
    df['Range_24H_Ratio'] = (sw_hi_96 - sw_lo_96) / df['close']
    df['Dist_24H_High']   = (sw_hi_96 - df['close']) / df['close']
    df['Dist_24H_Low']    = (df['close'] - sw_lo_96) / df['close']
    sw_hi_480 = df['high'].shift(1).rolling(480, min_periods=1).max()
    sw_lo_480 = df['low'].shift(1).rolling(480, min_periods=1).min()
    df['Weekly_Range_Pos'] = (df['close'] - sw_lo_480) / ((sw_hi_480 - sw_lo_480) + 1e-6)

    df['Overextension_EMA9']     = (df['close'] - ema9_m15) / df['ATR_14']

    return df
