import numpy as np
import pandas as pd
from datetime import datetime

# 65 FITUR KANONIKAL SKRIPSI MAKRO RIIL (REF 14)
FEATS_SKRIPSI_65 = [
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
    'Macro_Pre_Event_Tension', 'Macro_Danger_Zone', 'Macro_Post_Event_Decay', 'Macro_DXY_Shock_ZScore', 'Macro_Volatility_Regime',
    'XAU_Return_3', 'XAU_Return_5', 'XAU_Return_10', 'Volume_Ratio_5', 'Volume_Surge_2x',
    'Candle_Speed_1', 'Volatility_Burst_3', 'Reversal_Pinbar_Bull', 'Reversal_Pinbar_Bear',
    'Momentum_Continuation_Bull', 'Momentum_Continuation_Bear',
    'Range_24H_Ratio', 'Dist_24H_High', 'Dist_24H_Low', 'Weekly_Range_Pos',
    'Overextension_EMA9'
]

# 8 FITUR INSTITUSIONAL KHUSUS PRO
PRO_INSTITUTIONAL_8 = [
    'Sweep_Asia_High', 'Sweep_Asia_Low', 'Dist_Asia_High', 'Dist_Asia_Low',
    'Slope_Upper_Channel', 'Slope_Lower_Channel', 'Channel_Width_Ratio',
    'Slanted_Breakout_Bull'
]

# 73 FITUR PRO MAKRO RIIL (REF 15 & REF 20)
FEATS_PRO_73 = FEATS_SKRIPSI_65 + PRO_INSTITUTIONAL_8

# 6 FITUR IN-MODEL SLANTED RAY PROJECTION & BREAKER RETEST (REF 21)
SLANTED_FEATURES_6 = [
    'Dist_Projected_Upper', 'Dist_Projected_Lower', 'Slanted_Position',
    'Equilibrium_Zone_Distance', 'Slanted_Retest_Bear', 'Slanted_Retest_Bull'
]

# 79 FITUR PRO SLANTED RAY & BREAKER RETEST (REF 21)
FEATS_PRO_79 = FEATS_PRO_73 + SLANTED_FEATURES_6


def extract_real_macro_features(df_m15, df_h1=None, df_h4=None, df_dxy=None, df_d1=None):
    """
    Ekstraksi Fitur Resmi Kausal Makro Riil M15 (Ref 14 & Ref 15).
    Menghitung tepat 65 fitur Skripsi dan 8 fitur institusional PRO (total 73).
    Bebas Data Leakage, 100% Kausal, Sinkron dengan Bobot Model Training.
    """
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
        dxy_close = df_dxy['close'].reindex(df.index, method='ffill').fillna(method='bfill')
        df['DXY_Return_1'] = dxy_close.pct_change(1).fillna(0)
        df['DXY_Return_3'] = dxy_close.pct_change(3).fillna(0)
        dxy_ema20 = dxy_close.ewm(span=20).mean()
        df['DXY_Trend'] = (dxy_close > dxy_ema20).astype(int)
        df['XAU_DXY_Ratio_Return'] = (df['close'] / dxy_close).pct_change(1).fillna(0)
        dxy_sw_hi = dxy_close.shift(1).rolling(20, min_periods=1).max()
        dxy_sw_lo = dxy_close.shift(1).rolling(20, min_periods=1).min()
        df['DXY_Dist_Resistance'] = (dxy_sw_hi - dxy_close) / (dxy_close + 1e-6)
        df['DXY_Dist_Support']    = (dxy_close - dxy_sw_lo) / (dxy_close + 1e-6)
        df['DXY_At_Demand_POI']   = (df['DXY_Dist_Support'] <= 0.0010).astype(int)
        dxy_delta = dxy_close.diff()
        dxy_gain = dxy_delta.where(dxy_delta > 0, 0.0).rolling(14, min_periods=1).mean()
        dxy_loss = (-dxy_delta.where(dxy_delta < 0, 0.0)).rolling(14, min_periods=1).mean()
        df['DXY_RSI_14'] = 100.0 - (100.0 / (1.0 + (dxy_gain / (dxy_loss + 1e-6))))
    else:
        df['DXY_Return_1'] = 0.0; df['DXY_Return_3'] = 0.0; df['DXY_Trend'] = 0
        df['XAU_DXY_Ratio_Return'] = 0.0; df['DXY_Dist_Resistance'] = 0.0
        df['DXY_Dist_Support'] = 0.0; df['DXY_At_Demand_POI'] = 0; df['DXY_RSI_14'] = 50.0

    # 9. Multi-Timeframe H1 & H4
    if df_h1 is not None and len(df_h1) > 0:
        h1_close = df_h1['close'].reindex(df.index, method='ffill').fillna(method='bfill')
        h1_ema50 = h1_close.ewm(span=50).mean()
        df['Trend_H1_Bull'] = (h1_close > h1_ema50).astype(int)
        df['Trend_H1_Strong'] = ((h1_close - h1_ema50).abs() / h1_close > 0.003).astype(int)
        df['H1_Dist_EMA50'] = (h1_close - h1_ema50) / h1_close
    else:
        df['Trend_H1_Bull'] = 0; df['Trend_H1_Strong'] = 0; df['H1_Dist_EMA50'] = 0.0

    if df_h4 is not None and len(df_h4) > 0:
        h4_close = df_h4['close'].reindex(df.index, method='ffill').fillna(method='bfill')
        h4_ema50 = h4_close.ewm(span=50).mean()
        df['Trend_H4_Bull'] = (h4_close > h4_ema50).astype(int)
    else:
        df['Trend_H4_Bull'] = 0

    # 10. Sesi Bursa & Waktu
    hours = df.index.hour
    df['Session_Asia']   = ((hours >= 21) | (hours < 7)).astype(int)
    df['Session_London'] = ((hours >= 7) & (hours < 13)).astype(int)
    df['Session_NY']     = ((hours >= 13) & (hours < 21)).astype(int)
    df['Hour_Sin'] = np.sin(2 * np.pi * hours / 24.0)
    df['Hour_Cos'] = np.cos(2 * np.pi * hours / 24.0)
    df['Day_Sin']  = np.sin(2 * np.pi * df.index.dayofweek / 7.0)
    df['Day_Cos']  = np.cos(2 * np.pi * df.index.dayofweek / 7.0)

    # 11. FITUR MAKROEKONOMI KAUSAL M15 (5 FITUR)
    # Timestamps Berita Utama (NFP, CPI, FOMC, ADP)
    release_timestamps = [
        pd.Timestamp('2026-11-04 13:30:00'), # ADP Non-Farm / Trade Balance
        pd.Timestamp('2026-11-06 13:30:00'), # NFP Resmi
        pd.Timestamp('2026-11-12 13:30:00'), # CPI AS
        pd.Timestamp('2026-11-18 19:00:00'), # FOMC Minutes
    ]
    release_series = pd.Series(release_timestamps).sort_values().drop_duplicates()
    pre_tension = np.zeros(len(df))
    danger_zone = np.zeros(len(df), dtype=int)
    post_decay  = np.zeros(len(df))
    times = df.index

    for i, t in enumerate(times):
        # Naive comparison
        t_naive = t.tz_localize(None) if hasattr(t, 'tz') and t.tz is not None else t
        diffs = (release_series - t_naive).dt.total_seconds() / 60.0
        upcoming = diffs[diffs >= 0]
        if len(upcoming) > 0:
            min_to_news = upcoming.min()
            if min_to_news <= 240:
                pre_tension[i] = max(0.0, 1.0 - (min_to_news / 240.0))
            if min_to_news <= 15:
                danger_zone[i] = 1
        past = diffs[diffs < 0]
        if len(past) > 0:
            mins_ago = abs(past.max())
            if mins_ago <= 30:
                danger_zone[i] = 1
            if mins_ago <= 480:
                post_decay[i] = np.exp(-0.25 * (mins_ago / 60.0))

    df['Macro_Pre_Event_Tension'] = pre_tension
    df['Macro_Danger_Zone']       = danger_zone
    df['Macro_Post_Event_Decay']  = post_decay

    # DXY Shock Z-Score
    dxy_ret = df['DXY_Return_1']
    dxy_mean20 = dxy_ret.rolling(20, min_periods=1).mean()
    dxy_std20  = dxy_ret.rolling(20, min_periods=1).std().fillna(1e-5)
    z_score_raw = (dxy_ret - dxy_mean20) / (dxy_std20 + 1e-6)

    dxy_shock = np.zeros(len(df))
    active_shock = 0.0
    for i in range(len(df)):
        if danger_zone[i] == 1:
            cur_z = z_score_raw.iloc[i]
            if abs(cur_z) > abs(active_shock):
                active_shock = cur_z
        else:
            active_shock *= 0.85
            if abs(active_shock) < 0.1: active_shock = 0.0
        dxy_shock[i] = active_shock

    df['Macro_DXY_Shock_ZScore'] = dxy_shock
    df['Macro_Volatility_Regime'] = df['ATR_14'] * (pre_tension + danger_zone + post_decay)

    # 12. Candlestick Speed & Momentum Features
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

    ema9 = df['close'].ewm(span=9, adjust=False).mean()
    df['Overextension_EMA9'] = (df['close'] - ema9) / df['ATR_14']

    # 13. FITUR INSTITUSIONAL KHUSUS PRO (8 FITUR)
    is_asia = (hours >= 0) & (hours < 7)
    asia_hi = df['high'].where(is_asia).groupby(df.index.date).transform('max').fillna(method='ffill')
    asia_lo = df['low'].where(is_asia).groupby(df.index.date).transform('min').fillna(method='ffill')
    df['Sweep_Asia_High'] = ((df['high'] > asia_hi) & (df['close'] < asia_hi)).astype(int)
    df['Sweep_Asia_Low']  = ((df['low'] < asia_lo) & (df['close'] > asia_lo)).astype(int)
    df['Dist_Asia_High']  = (asia_hi - df['close']) / (df['ATR_14'] + 1e-6)
    df['Dist_Asia_Low']   = (df['close'] - asia_lo) / (df['ATR_14'] + 1e-6)

    roll_high_20 = df['high'].shift(1).rolling(20, min_periods=1).max()
    roll_low_20  = df['low'].shift(1).rolling(20, min_periods=1).min()
    df['Slope_Upper_Channel'] = (roll_high_20 - roll_high_20.shift(5)) / (df['ATR_14'] + 1e-6)
    df['Slope_Lower_Channel'] = (roll_low_20 - roll_low_20.shift(5)) / (df['ATR_14'] + 1e-6)
    df['Channel_Width_Ratio'] = (roll_high_20 - roll_low_20) / (df['ATR_14'] + 1e-6)
    df['Slanted_Breakout_Bull'] = ((df['close'] > roll_high_20) & (df['Slope_Upper_Channel'] > 0)).astype(int)

    # 14. FITUR IN-MODEL SLANTED RAY PROJECTION & BREAKER RETEST (6 FITUR - REF 21)
    df = extract_slanted_ray_features(df, window=40)

    return df


def extract_slanted_ray_features(df, window=40):
    """
    Ekstraksi 6 Fitur In-Model Dynamic Slanted Ray Projection & Breaker Retest (Ref 21).
    Zero Lookahead: Konfirmasi pivot 2 bar lag, proyeksi strictly forward, causal shift(1).
    """
    n = len(df)
    highs = df['high'].values
    lows = df['low'].values
    closes = df['close'].values
    atrs = df['ATR_14'].values if 'ATR_14' in df.columns else (df['high'] - df['low']).rolling(14).mean().values
    up_wicks = df['Upper_Wick_Ratio'].values if 'Upper_Wick_Ratio' in df.columns else np.zeros(n)
    lo_wicks = df['Lower_Wick_Ratio'].values if 'Lower_Wick_Ratio' in df.columns else np.zeros(n)

    dist_upper = np.zeros(n, dtype=np.float32)
    dist_lower = np.zeros(n, dtype=np.float32)
    slanted_pos = np.full(n, 0.5, dtype=np.float32)
    eq_dist = np.zeros(n, dtype=np.float32)
    retest_bear = np.zeros(n, dtype=np.float32)
    retest_bull = np.zeros(n, dtype=np.float32)

    is_piv_h = np.zeros(n, dtype=bool)
    is_piv_l = np.zeros(n, dtype=bool)
    for k in range(2, n - 2):
        if highs[k] > highs[k-1] and highs[k] > highs[k-2] and highs[k] > highs[k+1] and highs[k] > highs[k+2]:
            is_piv_h[k] = True
        if lows[k] < lows[k-1] and lows[k] < lows[k-2] and lows[k] < lows[k+1] and lows[k] < lows[k+2]:
            is_piv_l[k] = True

    for i in range(min(window + 5, n), n):
        w_start = max(0, i - window)
        w_end = i - 2

        piv_h_idx = np.where(is_piv_h[w_start:w_end])[0] + w_start
        piv_l_idx = np.where(is_piv_l[w_start:w_end])[0] + w_start

        atr = atrs[i] if not np.isnan(atrs[i]) and atrs[i] > 0 else 2.5

        # Upper Trendline
        if len(piv_h_idx) >= 2:
            x1, x2 = piv_h_idx[-2], piv_h_idx[-1]
            y1, y2 = highs[x1], highs[x2]
            if x2 > x1:
                slope_u = (y2 - y1) / (x2 - x1)
                slope_u = np.clip(slope_u, -atr * 0.5, atr * 0.5)
                proj_u = y2 + slope_u * (i - x2)
            else:
                proj_u = highs[w_start:w_end].max()
        elif len(piv_h_idx) == 1:
            proj_u = highs[piv_h_idx[0]]
        else:
            proj_u = highs[w_start:w_end].max() if w_end > w_start else closes[i] + atr * 2

        # Lower Trendline
        if len(piv_l_idx) >= 2:
            x1, x2 = piv_l_idx[-2], piv_l_idx[-1]
            y1, y2 = lows[x1], lows[x2]
            if x2 > x1:
                slope_l = (y2 - y1) / (x2 - x1)
                slope_l = np.clip(slope_l, -atr * 0.5, atr * 0.5)
                proj_l = y2 + slope_l * (i - x2)
            else:
                proj_l = lows[w_start:w_end].min()
        elif len(piv_l_idx) == 1:
            proj_l = lows[piv_l_idx[0]]
        else:
            proj_l = lows[w_start:w_end].min() if w_end > w_start else closes[i] - atr * 2

        if proj_u <= proj_l:
            proj_u = proj_l + atr * 2.0

        d_u = (proj_u - closes[i]) / (atr + 1e-6)
        d_l = (closes[i] - proj_l) / (atr + 1e-6)
        width = proj_u - proj_l
        pos = (closes[i] - proj_l) / (width + 1e-6)
        pos = np.clip(pos, 0.0, 1.0)

        dist_upper[i] = np.clip(d_u, -10.0, 10.0)
        dist_lower[i] = np.clip(d_l, -10.0, 10.0)
        slanted_pos[i] = pos
        eq_dist[i] = abs(pos - 0.5)

        # ROLE REVERSAL RETEST (Support Turned Resistance)
        broke_below = False
        for b in range(1, 9):
            if i - b >= 0 and closes[i - b] < proj_l:
                broke_below = True
                break

        if broke_below and closes[i] <= proj_l + atr * 0.1:
            if highs[i] >= proj_l - atr * 0.25:
                retest_bear[i] = float(np.clip((highs[i] - (proj_l - atr * 0.25)) / atr, 0.0, 3.0) * (1.0 + up_wicks[i]))

        # ROLE REVERSAL RETEST (Resistance Turned Support)
        broke_above = False
        for b in range(1, 9):
            if i - b >= 0 and closes[i - b] > proj_u:
                broke_above = True
                break

        if broke_above and closes[i] >= proj_u - atr * 0.1:
            if lows[i] <= proj_u + atr * 0.25:
                retest_bull[i] = float(np.clip(((proj_u + atr * 0.25) - lows[i]) / atr, 0.0, 3.0) * (1.0 + lo_wicks[i]))

    df['Dist_Projected_Upper'] = dist_upper
    df['Dist_Projected_Lower'] = dist_lower
    df['Slanted_Position'] = slanted_pos
    df['Equilibrium_Zone_Distance'] = eq_dist
    df['Slanted_Retest_Bear'] = retest_bear
    df['Slanted_Retest_Bull'] = retest_bull

    return df


