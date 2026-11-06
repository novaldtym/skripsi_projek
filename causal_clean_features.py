"""
Definisi Baku 54 Fitur Clean Causal (100% Bebas Data Leakage / Bebas Lookahead)
Semua indikator multi-timeframe (H1, H4, D1, DXY) dan swing/geometri di-shift(1)
sebelum direindex agar HANYA lilin yang SUDAH TUTUP yang dapat dibaca model.
"""

import numpy as np, pandas as pd

CLEAN_CAUSAL_FEATS = [
    'Body_Ratio', 'Lower_Wick_Ratio', 'Upper_Wick_Ratio', 'FVG_Bull', 'FVG_Bear',
    'Dist_Support', 'Dist_Resistance', 'Swing_Range_Ratio', 'Volume_Ratio',
    'CHoCH_Bull', 'CHoCH_Bear', 'BOS_Bull', 'BOS_Bear',
    'Liquidity_Sweep_High', 'Liquidity_Sweep_Low', 'Order_Block_Bull', 'Order_Block_Bear',
    'Fibo_Pos_100', 'Fibo_Dist_382', 'Fibo_Dist_500', 'Fibo_Dist_618',
    'RSI_14', 'BB_Bandwidth', 'BB_Pos', 'XAU_Return_1', 'XAU_Return_3', 'XAU_Return_5',
    'ATR_14', 'ADX_14',
    'DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return',
    'DXY_Dist_Resistance', 'DXY_Dist_Support', 'DXY_At_Demand_POI',
    'Trend_H1_Bull', 'Trend_H1_Strong', 'H1_Dist_EMA50',
    'Trend_H4_Bull', 'H4_Dist_EMA50',
    'Slope_Upper_Channel', 'Slope_Lower_Channel', 'Channel_Convergence',
    'Slanted_Channel_Pos', 'Dist_Slanted_Support', 'Dist_Slanted_Resistance',
    'Is_Ascending_Channel', 'Is_Descending_Channel', 'Is_Falling_Wedge', 'Is_Rising_Wedge',
    'Absorption_Supply_Score', 'Absorption_Demand_Score', 'Macro_D1_Pos'
]

def extract_54_causal_clean_features(df_m15, df_h1=None, df_h4=None, df_dxy=None, df_d1=None):
    df = df_m15.copy()
    range_m15 = (df['high'] - df['low']) + 1e-6
    df['Body_Ratio']       = (df['close'] - df['open']).abs() / range_m15
    df['Lower_Wick_Ratio'] = (df[['open', 'close']].min(axis=1) - df['low']) / range_m15
    df['Upper_Wick_Ratio'] = (df['high'] - df[['open', 'close']].max(axis=1)) / range_m15

    df['FVG_Bull'] = (df['low'] > df['high'].shift(2)).astype(int)
    df['FVG_Bear'] = (df['high'] < df['low'].shift(2)).astype(int)

    df['Swing_High_20'] = df['high'].shift(1).rolling(20, min_periods=1).max()
    df['Swing_Low_20']  = df['low'].shift(1).rolling(20, min_periods=1).min()
    df['Dist_Support']    = (df['close'] - df['Swing_Low_20']) / df['close']
    df['Dist_Resistance'] = (df['Swing_High_20'] - df['close']) / df['close']
    df['Swing_Range_Ratio'] = (df['Swing_High_20'] - df['Swing_Low_20']) / df['close']

    vol_col = 'tick_volume' if 'tick_volume' in df.columns else 'volume'
    df['Volume_Ratio'] = df[vol_col] / (df[vol_col].rolling(20, min_periods=1).mean() + 1e-6)

    ema50_m15 = df['close'].ewm(span=50, adjust=False).mean()
    df['CHoCH_Bull'] = ((df['close'] > df['Swing_High_20']) & (df['close'].shift(5) < ema50_m15)).astype(int)
    df['CHoCH_Bear'] = ((df['close'] < df['Swing_Low_20']) & (df['close'].shift(5) > ema50_m15)).astype(int)
    df['BOS_Bull']   = ((df['close'] > df['Swing_High_20']) & (df['Volume_Ratio'] >= 1.2)).astype(int)
    df['BOS_Bear']   = ((df['close'] < df['Swing_Low_20']) & (df['Volume_Ratio'] >= 1.2)).astype(int)

    df['Liquidity_Sweep_High'] = ((df['high'] > df['Swing_High_20']) & (df['close'] < df['Swing_High_20'])).astype(int)
    df['Liquidity_Sweep_Low']  = ((df['low'] < df['Swing_Low_20']) & (df['close'] > df['Swing_Low_20'])).astype(int)

    is_bear_c = df['close'] < df['open']; is_bull_c = df['close'] > df['open']
    body_sz = (df['close'] - df['open']).abs(); avg_body = body_sz.rolling(20, min_periods=1).mean()
    imp_up = (df['close'] > df['open']) & (body_sz > 1.5 * avg_body)
    imp_dn = (df['close'] < df['open']) & (body_sz > 1.5 * avg_body)
    df['Order_Block_Bull'] = (is_bear_c.shift(2).fillna(False) & imp_up.fillna(False)).astype(int)
    df['Order_Block_Bear'] = (is_bull_c.shift(2).fillna(False) & imp_dn.fillna(False)).astype(int)

    lookback_fibo = 100
    roll_high = df['high'].rolling(lookback_fibo, min_periods=1).max()
    roll_low  = df['low'].rolling(lookback_fibo, min_periods=1).min()
    roll_range = (roll_high - roll_low) + 1e-6
    df['Fibo_Pos_100'] = (df['close'] - roll_low) / roll_range
    df['Fibo_Dist_382'] = (df['close'] - (roll_high - roll_range * 0.382)) / df['close']
    df['Fibo_Dist_500'] = (df['close'] - (roll_high - roll_range * 0.500)) / df['close']
    df['Fibo_Dist_618'] = (df['close'] - (roll_high - roll_range * 0.618)) / df['close']

    delta15 = df['close'].diff()
    gain15 = delta15.where(delta15 > 0, 0.0).rolling(14, min_periods=1).mean()
    loss15 = (-delta15.where(delta15 < 0, 0.0)).rolling(14, min_periods=1).mean()
    df['RSI_14'] = 100.0 - (100.0 / (1.0 + (gain15 / (loss15 + 1e-6))))

    sma20 = df['close'].rolling(20, min_periods=1).mean()
    std20 = df['close'].rolling(20, min_periods=1).std().fillna(0)
    upper_bb = sma20 + (2.0 * std20); lower_bb = sma20 - (2.0 * std20)
    df['BB_Bandwidth'] = (upper_bb - lower_bb) / (sma20 + 1e-6)
    df['BB_Pos'] = (df['close'] - lower_bb) / ((upper_bb - lower_bb) + 1e-6)

    df['XAU_Return_1'] = df['close'].pct_change(1).fillna(0)
    df['XAU_Return_3'] = df['close'].pct_change(3).fillna(0)
    df['XAU_Return_5'] = df['close'].pct_change(5).fillna(0)

    # Causal DXY
    if df_dxy is not None and len(df_dxy) > 0:
        dxy_m15 = df_dxy['close'].shift(1).reindex(df.index, method='ffill').fillna(method='bfill')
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
    else:
        for col in ['DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return',
                    'DXY_Dist_Resistance', 'DXY_Dist_Support', 'DXY_At_Demand_POI']:
            df[col] = 0.0

    # Causal H1 & H4
    if df_h1 is not None and len(df_h1) > 0:
        h1_closed = df_h1['close'].shift(1).reindex(df.index, method='ffill').fillna(method='bfill')
        h1_ema50 = h1_closed.ewm(span=50, adjust=False).mean()
        df['Trend_H1_Bull']   = (h1_closed > h1_ema50).astype(int)
        df['Trend_H1_Strong'] = ((h1_closed - h1_ema50).abs() / h1_closed > 0.003).astype(int)
        df['H1_Dist_EMA50']   = (h1_closed - h1_ema50) / (h1_closed + 1e-6)
    else:
        df['Trend_H1_Bull'] = 0; df['Trend_H1_Strong'] = 0; df['H1_Dist_EMA50'] = 0.0

    if df_h4 is not None and len(df_h4) > 0:
        h4_closed = df_h4['close'].shift(1).reindex(df.index, method='ffill').fillna(method='bfill')
        h4_ema50 = h4_closed.ewm(span=50, adjust=False).mean()
        df['Trend_H4_Bull'] = (h4_closed > h4_ema50).astype(int)
        df['H4_Dist_EMA50'] = (h4_closed - h4_ema50) / (h4_closed + 1e-6)
    else:
        df['Trend_H4_Bull'] = 0; df['H4_Dist_EMA50'] = 0.0

    # ATR & ADX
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

    # Slanted Channel Geometry (Shift 1 bar)
    lookback_pat = 30
    x_pat = np.arange(lookback_pat)
    x_m = np.mean(x_pat)
    denom_p = np.sum((x_pat - x_m) ** 2)
    w_p = (x_pat - x_m) / denom_p

    closes_np = df['close'].values; highs_np = df['high'].values; lows_np = df['low'].values
    s_high = pd.Series(highs_np, index=df.index).shift(1).rolling(lookback_pat).apply(lambda y: np.dot(y, w_p), raw=True).fillna(0).values
    s_low  = pd.Series(lows_np, index=df.index).shift(1).rolling(lookback_pat).apply(lambda y: np.dot(y, w_p), raw=True).fillna(0).values

    mean_h = pd.Series(highs_np, index=df.index).shift(1).rolling(lookback_pat).mean().fillna(0).values
    mean_l = pd.Series(lows_np, index=df.index).shift(1).rolling(lookback_pat).mean().fillna(0).values
    int_h  = mean_h - s_high * x_m
    int_l  = mean_l - s_low * x_m

    curr_x = lookback_pat - 1
    dyn_res = s_high * curr_x + int_h
    dyn_sup = s_low * curr_x + int_l

    df['Slope_Upper_Channel']     = s_high / (closes_np + 1e-6)
    df['Slope_Lower_Channel']     = s_low / (closes_np + 1e-6)
    df['Channel_Convergence']     = (s_low - s_high) / (closes_np + 1e-6) * 1000.0
    df['Slanted_Channel_Pos']     = np.clip((closes_np - dyn_sup) / (dyn_res - dyn_sup + 1e-6), -0.5, 1.5)
    df['Dist_Slanted_Support']    = (closes_np - dyn_sup) / (closes_np + 1e-6)
    df['Dist_Slanted_Resistance'] = (dyn_res - closes_np) / (closes_np + 1e-6)

    df['Is_Ascending_Channel']  = ((s_high > 0.05) & (s_low > 0.05) & (np.abs(s_high - s_low) <= 0.15)).astype(int)
    df['Is_Descending_Channel'] = ((s_high < -0.05) & (s_low < -0.05) & (np.abs(s_high - s_low) <= 0.15)).astype(int)
    df['Is_Falling_Wedge']      = ((s_high < -0.05) & (s_low < -0.05) & (s_high > s_low + 0.08)).astype(int)
    df['Is_Rising_Wedge']       = ((s_high > 0.05) & (s_low > 0.05) & (s_low > s_high + 0.08)).astype(int)

    df['Absorption_Supply_Score'] = (df['Volume_Ratio'] * (df['Upper_Wick_Ratio'] ** 2)) / (df['Dist_Resistance'] + 0.0005)
    df['Absorption_Demand_Score'] = (df['Volume_Ratio'] * (df['Lower_Wick_Ratio'] ** 2)) / (df['Dist_Support'] + 0.0005)

    if df_d1 is not None and len(df_d1) > 0:
        d1_closed = df_d1.shift(1)
        d1_hi_20 = d1_closed['high'].rolling(20, min_periods=1).max().reindex(df.index, method='ffill').fillna(method='bfill')
        d1_lo_20 = d1_closed['low'].rolling(20, min_periods=1).min().reindex(df.index, method='ffill').fillna(method='bfill')
        d1_c     = d1_closed['close'].reindex(df.index, method='ffill').fillna(method='bfill')
        df['Macro_D1_Pos'] = (d1_c - d1_lo_20) / ((d1_hi_20 - d1_lo_20) + 1e-6)
    else:
        df['Macro_D1_Pos'] = 0.5

    return df
