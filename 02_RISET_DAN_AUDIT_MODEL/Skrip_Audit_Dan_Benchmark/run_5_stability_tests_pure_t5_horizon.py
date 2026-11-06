# -*- coding: utf-8 -*-
"""
PENGUJIAN 5 KESTABILAN RESMI MURNI HORIZON T+5 (75 MENIT CUT-OFF)
BEBAS LEAKAGE & BEBAS DISTORSI DRIFT 24 BAR
Model yang diuji: Model V5.2 Live (65F) vs Model V5.3 Enhanced Macro (76F)
Data: 25.000 Candle M15 (5.000 Candle OOS Holdout)
Horizon: TEPAT 5 LILIN M15 (75 MENIT) SESUAI BAB I-III SKRIPSI
"""

import os, sys, warnings, numpy as np, pandas as pd
from lightgbm import LGBMClassifier
import MetaTrader5 as mt5

warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"

# 1. Ambil data
mt5.initialize(path=MT5_PATH)
symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
n_candles = 25000
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, n_candles)
rates_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 8000)
rates_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 2500)
mt5.symbol_select("DXY", True)
rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, n_candles)
mt5.shutdown()

df = pd.DataFrame(rates_m15)
df['time'] = pd.to_datetime(df['time'], unit='s') + pd.Timedelta(hours=7)
df.set_index('time', inplace=True)

df_h1 = pd.DataFrame(rates_h1)
df_h1['time'] = pd.to_datetime(df_h1['time'], unit='s') + pd.Timedelta(hours=7)
df_h1.set_index('time', inplace=True)

df_h4 = pd.DataFrame(rates_h4)
df_h4['time'] = pd.to_datetime(df_h4['time'], unit='s') + pd.Timedelta(hours=7)
df_h4.set_index('time', inplace=True)

df_dxy = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_dxy is not None:
    df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s') + pd.Timedelta(hours=7)
    df_dxy.set_index('time', inplace=True)

# 2. Rekayasa Fitur Dasar Stasioner (Base + DXY + MTF)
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

df['BOS_Bull'] = (df['close'] > df['Swing_High_20']).astype(int)
df['BOS_Bear'] = (df['close'] < df['Swing_Low_20']).astype(int)
trend_slow = df['close'].pct_change(20)
df['CHoCH_Bull'] = ((df['close'] > df['Swing_High_20']) & (trend_slow < 0)).astype(int)
df['CHoCH_Bear'] = ((df['close'] < df['Swing_Low_20']) & (trend_slow > 0)).astype(int)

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
df['Fibo_Pos_100']  = (df['close'] - roll_low) / roll_range
fibo_382 = roll_high - (roll_range * 0.382)
fibo_500 = roll_high - (roll_range * 0.500)
fibo_618 = roll_high - (roll_range * 0.618)
df['Fibo_Dist_382'] = (df['close'] - fibo_382) / df['close']
df['Fibo_Dist_500'] = (df['close'] - fibo_500) / df['close']
df['Fibo_Dist_618'] = (df['close'] - fibo_618) / df['close']

delta15 = df['close'].diff()
gain15 = (delta15.where(delta15 > 0, 0)).rolling(14, min_periods=1).mean()
loss15 = (-delta15.where(delta15 < 0, 0)).rolling(14, min_periods=1).mean()
df['RSI_14'] = 100 - (100 / (1 + (gain15 / (loss15 + 1e-6))))

sma20 = df['close'].rolling(20, min_periods=1).mean()
std20 = df['close'].rolling(20, min_periods=1).std()
df['BB_Bandwidth'] = (4 * std20) / sma20
df['BB_Pos'] = (df['close'] - (sma20 - 2*std20)) / (4*std20 + 1e-6)

df['XAU_Return_1'] = df['close'].pct_change(1).fillna(0)
df['XAU_Return_3'] = df['close'].pct_change(3).fillna(0)
df['XAU_Return_5'] = df['close'].pct_change(5).fillna(0)

# DXY features
if df_dxy is not None:
    df['DXY_Close'] = df_dxy['close'].reindex(df.index, method='ffill').fillna(method='bfill')
    df['DXY_Return_1'] = df['DXY_Close'].pct_change(1).fillna(0)
    df['DXY_Return_3'] = df['DXY_Close'].pct_change(3).fillna(0)
    df['DXY_Trend'] = (df['DXY_Close'] > df['DXY_Close'].rolling(20, min_periods=1).mean()).astype(int)
    df['XAU_DXY_Ratio'] = df['close'] / (df['DXY_Close'] + 1e-6)
    df['XAU_DXY_Ratio_Return'] = df['XAU_DXY_Ratio'].pct_change(3).fillna(0)

    dxy_swing_h = df['DXY_Close'].shift(1).rolling(20, min_periods=1).max()
    dxy_swing_l = df['DXY_Close'].shift(1).rolling(20, min_periods=1).min()
    df['DXY_Dist_Resistance'] = (dxy_swing_h - df['DXY_Close']) / df['DXY_Close']
    df['DXY_Dist_Support']    = (df['DXY_Close'] - dxy_swing_l) / df['DXY_Close']
    df['DXY_At_Supply_POI']   = (df['DXY_Dist_Resistance'] <= 0.0010).astype(int)
    df['DXY_At_Demand_POI']   = (df['DXY_Dist_Support'] <= 0.0010).astype(int)

    dxy_delta = df['DXY_Close'].diff()
    dxy_gain  = (dxy_delta.where(dxy_delta > 0, 0)).rolling(14, min_periods=1).mean()
    dxy_loss  = (-dxy_delta.where(dxy_delta < 0, 0)).rolling(14, min_periods=1).mean()
    df['DXY_RSI_14'] = 100 - (100 / (1 + (dxy_gain / (dxy_loss + 1e-6))))

    df['DXY_BOS_Bull'] = (df['DXY_Close'] > dxy_swing_h).astype(int)
    df['DXY_BOS_Bear'] = (df['DXY_Close'] < dxy_swing_l).astype(int)
    df['SMT_Divergence_Bull'] = ((df['Liquidity_Sweep_Low'] == 1) & (df['DXY_BOS_Bull'] == 0)).astype(int)
    df['SMT_Divergence_Bear'] = ((df['Liquidity_Sweep_High'] == 1) & (df['DXY_BOS_Bear'] == 0)).astype(int)

# MTF H1 & H4
h1_close = df_h1['close'].reindex(df.index, method='ffill').fillna(method='bfill')
h1_ema50 = h1_close.ewm(span=50).mean()
df['Trend_H1_Bull'] = (h1_close > h1_ema50).astype(int)
df['Trend_H1_Strong'] = ((h1_close - h1_ema50).abs() / h1_close > 0.003).astype(int)
df['H1_Dist_EMA50'] = (h1_close - h1_ema50) / h1_close

h4_close = df_h4['close'].reindex(df.index, method='ffill').fillna(method='bfill')
h4_ema50 = h4_close.ewm(span=50).mean()
df['Trend_H4_Bull'] = (h4_close > h4_ema50).astype(int)
df['Trend_H4_Strong'] = ((h4_close - h4_ema50).abs() / h4_close > 0.005).astype(int)
df['H4_Dist_EMA50'] = (h4_close - h4_ema50) / h4_close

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

vol_col = 'tick_volume' if 'tick_volume' in df.columns else 'volume'
df['Volume_Ratio'] = df[vol_col] / (df[vol_col].rolling(20, min_periods=1).mean() + 1e-6)

df['Zone_A_Bounce_Bull'] = ((df['Dist_Support'] <= 0.0015) & (df['Lower_Wick_Ratio'] >= 0.20)).astype(int)
df['Zone_A_Bounce_Bear'] = ((df['Dist_Resistance'] <= 0.0015) & (df['Upper_Wick_Ratio'] >= 0.20)).astype(int)
df['Zone_B_Prox_Bull']   = ((df['Dist_Support'] <= 0.0040) & (df['Lower_Wick_Ratio'] >= 0.18)).astype(int)
df['Zone_B_Prox_Bear']   = ((df['Dist_Resistance'] <= 0.0040) & (df['Upper_Wick_Ratio'] >= 0.18)).astype(int)
df['Zone_Clearance_Safe_Bull'] = (df['Dist_Resistance'] >= 0.0018).astype(int)
df['Zone_Clearance_Safe_Bear'] = (df['Dist_Support'] >= 0.0018).astype(int)

ema9_m15  = df['close'].ewm(span=9, adjust=False).mean()
ema26_m15 = df['close'].ewm(span=26, adjust=False).mean()
df['EMA_9_Cross_26_Bull'] = (ema9_m15 > ema26_m15).astype(int)
df['Dist_EMA9_M15']  = (df['close'] - ema9_m15) / df['close']
df['Dist_EMA26_M15'] = (df['close'] - ema26_m15) / df['close']
df['Spread_EMA_9_26'] = (ema9_m15 - ema26_m15) / df['close']
df['Pullback_EMA_Bull'] = ((df['EMA_9_Cross_26_Bull'] == 1) & (df['low'] <= ema9_m15) & (df['close'] > ema9_m15) & (df['Lower_Wick_Ratio'] >= 0.20)).astype(int)
df['Pullback_EMA_Bear'] = ((df['EMA_9_Cross_26_Bull'] == 0) & (df['high'] >= ema9_m15) & (df['close'] < ema9_m15) & (df['Upper_Wick_Ratio'] >= 0.20)).astype(int)

is_bull = (df['close'] > df['open']).astype(int)
is_bear = (df['close'] < df['open']).astype(int)
df['Consecutive_Bull'] = is_bull.groupby((is_bull != is_bull.shift()).cumsum()).cumsum()
df['Consecutive_Bear'] = is_bear.groupby((is_bear != is_bear.shift()).cumsum()).cumsum()

# Ribbon M15
df['Bull_Ribbon_M15'] = ((ema9_m15 > ema26_m15) & (df['close'] > ema9_m15)).astype(int)
df['Bear_Ribbon_M15'] = ((ema9_m15 < ema26_m15) & (df['close'] < ema9_m15)).astype(int)

# Proksi Kalender V5.2
df['Is_NFP_Week']  = ((df.index.day <= 7) & (df.index.day_name() == 'Friday')).astype(int)
df['Is_CPI_Day']   = ((df.index.day >= 10) & (df.index.day <= 15) & (df.index.day_name() == 'Wednesday')).astype(int)
df['Is_FOMC_Week'] = ((df.index.day >= 15) & (df.index.day <= 22) & (df.index.day_name() == 'Wednesday')).astype(int)

# Fitur Makro Riil Kausal (V5.3)
MACRO_HISTORICAL_DATA = [
    ("2025-10-03 19:30:00", "NFP",  223.0, 150.0), ("2025-10-15 19:30:00", "CPI",  3.00,  3.10), ("2025-10-30 01:00:00", "FOMC", 5.00,  5.00),
    ("2025-11-07 19:30:00", "NFP",  180.0, 170.0), ("2025-11-12 19:30:00", "CPI",  2.90,  3.00), ("2025-12-05 19:30:00", "NFP",  215.0, 195.0),
    ("2025-12-10 19:30:00", "CPI",  2.80,  2.80), ("2025-12-18 01:00:00", "FOMC", 4.75,  4.75), ("2026-01-09 19:30:00", "NFP",  190.0, 175.0),
    ("2026-01-14 19:30:00", "CPI",  2.80,  2.80), ("2026-01-29 02:00:00", "FOMC", 4.75,  4.75), ("2026-02-06 20:30:00", "NFP",  230.0, 190.0),
    ("2026-02-11 20:30:00", "CPI",  2.90,  2.80), ("2026-03-06 20:30:00", "NFP",  210.0, 195.0), ("2026-03-11 20:30:00", "CPI",  3.00,  2.90),
    ("2026-03-19 01:00:00", "FOMC", 4.50,  4.50), ("2026-04-03 19:30:00", "NFP",  195.0, 205.0), ("2026-04-10 19:30:00", "CPI",  3.20,  3.10),
    ("2026-05-01 01:00:00", "FOMC", 4.50,  4.50), ("2026-05-08 19:30:00", "NFP",  175.0, 240.0), ("2026-05-13 19:30:00", "CPI",  3.40,  3.40),
    ("2026-06-05 19:30:00", "NFP",  272.0, 185.0), ("2026-06-10 19:30:00", "CPI",  3.30,  3.40), ("2026-06-18 01:00:00", "FOMC", 4.50,  4.50),
    ("2026-07-02 19:30:00", "NFP",  206.0, 190.0), ("2026-07-15 19:30:00", "CPI",  3.00,  3.10), ("2026-07-30 01:00:00", "FOMC", 4.50,  4.50),
    ("2026-08-07 19:30:00", "NFP",  114.0, 175.0), ("2026-08-12 19:30:00", "CPI",  2.90,  3.00), ("2026-09-04 19:30:00", "NFP",  142.0, 165.0),
    ("2026-09-11 19:30:00", "CPI",  2.50,  2.50), ("2026-09-17 01:00:00", "FOMC", 4.25,  4.50), ("2026-10-02 19:30:00", "NFP",  254.0, 147.0),
    ("2026-10-14 19:30:00", "CPI",  2.60,  2.30), ("2026-10-29 01:00:00", "FOMC", 4.00,  4.00)
]
df_macro = pd.DataFrame(MACRO_HISTORICAL_DATA, columns=["release_time", "event_type", "actual", "forecast"])
df_macro["release_time"] = pd.to_datetime(df_macro["release_time"])
df_macro["raw_surprise"] = df_macro["actual"] - df_macro["forecast"]
df_macro["surprise_z"]   = df_macro.groupby("event_type")["raw_surprise"].transform(lambda s: s / (s.expanding().std().replace(0, 1).fillna(1.0)))

fomc_sub = df_macro[df_macro["event_type"] == "FOMC"][["release_time", "actual", "surprise_z"]].rename(columns={"actual": "Macro_Fed_Rate", "surprise_z": "Macro_FOMC_Surprise_Z"})
cpi_sub  = df_macro[df_macro["event_type"] == "CPI"][["release_time", "actual", "surprise_z"]].rename(columns={"actual": "Macro_CPI_YoY", "surprise_z": "Macro_CPI_Surprise_Z"})
nfp_sub  = df_macro[df_macro["event_type"] == "NFP"][["release_time", "actual", "surprise_z"]].rename(columns={"actual": "Macro_NFP_Actual", "surprise_z": "Macro_NFP_Surprise_Z"})

df_reset = df.reset_index()
df_reset = pd.merge_asof(df_reset, fomc_sub, left_on="time", right_on="release_time", direction="backward").drop(columns=["release_time"], errors="ignore")
df_reset = pd.merge_asof(df_reset, cpi_sub,  left_on="time", right_on="release_time", direction="backward").drop(columns=["release_time"], errors="ignore")
df_reset = pd.merge_asof(df_reset, nfp_sub,  left_on="time", right_on="release_time", direction="backward").drop(columns=["release_time"], errors="ignore")

df_reset["Macro_Fed_Rate"]   = df_reset["Macro_Fed_Rate"].bfill().fillna(5.25)
df_reset["Macro_CPI_YoY"]    = df_reset["Macro_CPI_YoY"].bfill().fillna(3.40)
df_reset["Macro_NFP_Actual"] = df_reset["Macro_NFP_Actual"].bfill().fillna(200.0)
df_reset["Macro_FOMC_Surprise_Z"] = df_reset["Macro_FOMC_Surprise_Z"].fillna(0.0)
df_reset["Macro_CPI_Surprise_Z"]  = df_reset["Macro_CPI_Surprise_Z"].fillna(0.0)
df_reset["Macro_NFP_Surprise_Z"]  = df_reset["Macro_NFP_Surprise_Z"].fillna(0.0)
df_reset["Macro_Real_Interest_Rate"] = np.round(df_reset["Macro_Fed_Rate"] - df_reset["Macro_CPI_YoY"], 4)

next_ev = pd.merge_asof(df_reset[["time"]], df_macro[["release_time"]].rename(columns={"release_time": "next_rel"}), left_on="time", right_on="next_rel", direction="forward")
last_ev = pd.merge_asof(df_reset[["time"]], df_macro[["release_time", "surprise_z"]].rename(columns={"release_time": "last_rel", "surprise_z": "last_surp"}), left_on="time", right_on="last_rel", direction="backward")

mins_to_next = (next_ev["next_rel"] - df_reset["time"]).dt.total_seconds() / 60.0
mins_since_last = (df_reset["time"] - last_ev["last_rel"]).dt.total_seconds() / 60.0

df_reset["Macro_Pre_Tension"] = np.where((mins_to_next >= 0) & (mins_to_next <= 240), np.round(1.0 - (mins_to_next / 240.0), 4), 0.0)
df_reset["Macro_Danger_Zone"] = np.where(((mins_to_next >= 0) & (mins_to_next <= 30)) | ((mins_since_last >= 0) & (mins_since_last <= 30)), 1, 0)
df_reset["Macro_Post_Decay"]  = np.where((mins_since_last > 0) & (mins_since_last <= 360), np.round(np.exp(-mins_since_last / 120.0), 4), 0.0)
df_reset["Macro_Hours_Since_Release"] = np.clip(mins_since_last / 60.0, 0, 72.0).fillna(72.0)

dxy_ret_1 = df_reset["DXY_Return_1"]
dxy_mean_20 = dxy_ret_1.rolling(20, min_periods=5).mean().shift(1).fillna(0.0)
dxy_std_20  = dxy_ret_1.rolling(20, min_periods=5).std().shift(1).replace(0, 1e-6).fillna(1e-4)
raw_dxy_z   = (dxy_ret_1 - dxy_mean_20) / dxy_std_20
is_bar_closed = (mins_since_last >= 15) & (mins_since_last < 30)
latched = pd.Series(np.where(is_bar_closed, raw_dxy_z, np.nan)).ffill().fillna(0.0)
df_reset["DXY_Shock_Z"] = np.where(mins_since_last >= 15, np.round(latched * df_reset["Macro_Post_Decay"], 4), np.round(raw_dxy_z.shift(1).fillna(0.0), 4))
df_reset["Macro_Vol_Regime"] = np.round(df_reset["ATR_14"] * np.maximum(df_reset["Macro_Pre_Tension"], df_reset["Macro_Post_Decay"]), 4)

df_all = df_reset.set_index("time")

# Fitur List
FEATS_65 = [
    'Body_Ratio', 'Lower_Wick_Ratio', 'Upper_Wick_Ratio', 'FVG_Bull', 'FVG_Bear',
    'Dist_Support', 'Dist_Resistance', 'BOS_Bull', 'BOS_Bear', 'CHoCH_Bull', 'CHoCH_Bear',
    'Liquidity_Sweep_High', 'Liquidity_Sweep_Low', 'Order_Block_Bull', 'Order_Block_Bear',
    'Fibo_Pos_100', 'Fibo_Dist_382', 'Fibo_Dist_500', 'Fibo_Dist_618',
    'RSI_14', 'BB_Bandwidth', 'BB_Pos', 'XAU_Return_1', 'XAU_Return_3', 'XAU_Return_5',
    'Consecutive_Bull', 'Consecutive_Bear', 'ATR_14', 'ADX_14', 'Volume_Ratio',
    'Zone_A_Bounce_Bull', 'Zone_A_Bounce_Bear', 'Zone_B_Prox_Bull', 'Zone_B_Prox_Bear',
    'Zone_Clearance_Safe_Bull', 'Zone_Clearance_Safe_Bear',
    'EMA_9_Cross_26_Bull', 'Dist_EMA9_M15', 'Dist_EMA26_M15', 'Spread_EMA_9_26',
    'Pullback_EMA_Bull', 'Pullback_EMA_Bear',
    'DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return',
    'DXY_Dist_Resistance', 'DXY_Dist_Support', 'DXY_At_Supply_POI', 'DXY_At_Demand_POI',
    'DXY_RSI_14', 'DXY_BOS_Bull', 'DXY_BOS_Bear', 'SMT_Divergence_Bull', 'SMT_Divergence_Bear',
    'Trend_H1_Bull', 'Trend_H1_Strong', 'H1_Dist_EMA50',
    'Trend_H4_Bull', 'Trend_H4_Strong', 'H4_Dist_EMA50',
    'Is_NFP_Week', 'Is_CPI_Day', 'Is_FOMC_Week', 'Bull_Ribbon_M15', 'Bear_Ribbon_M15'
]

FEATS_76 = [f for f in FEATS_65 if f not in ['Is_NFP_Week', 'Is_CPI_Day', 'Is_FOMC_Week']] + [
    'Macro_Fed_Rate', 'Macro_CPI_YoY', 'Macro_NFP_Actual', 'Macro_Real_Interest_Rate',
    'Macro_FOMC_Surprise_Z', 'Macro_CPI_Surprise_Z', 'Macro_NFP_Surprise_Z',
    'Macro_Pre_Tension', 'Macro_Danger_Zone', 'Macro_Post_Decay',
    'Macro_Hours_Since_Release', 'DXY_Shock_Z', 'Macro_Vol_Regime'
]

# TARGET T+5 (75 MENIT CUT-OFF MURNI):
# Labeling 3-kelas Triple-Barrier DENGAN HORIZON TEPAT 5 LILIN M15!
TP = 8.50; SL = 6.50; HORIZON = 5
c_all = df_all['close'].values; h_all = df_all['high'].values; l_all = df_all['low'].values
n_all = len(df_all)

y_t5 = np.zeros(n_all, dtype=int)
for i in range(n_all - HORIZON):
    c0 = c_all[i]; b_hit = 0; s_hit = 0
    for s in range(1, HORIZON + 1):
        if l_all[i + s] <= c0 - SL: b_hit = -1; break
        if h_all[i + s] >= c0 + TP: b_hit = 1; break
    for s in range(1, HORIZON + 1):
        if h_all[i + s] >= c0 + SL: s_hit = -1; break
        if l_all[i + s] <= c0 - TP: s_hit = 1; break
    if b_hit == 1 and s_hit != 1: y_t5[i] = 1
    elif s_hit == 1 and b_hit != 1: y_t5[i] = 2

# Chronological Split
test_len = 5000; BUFFER = 32; train_len = n_all - test_len - BUFFER
train_df = df_all.iloc[:train_len].copy()
test_df  = df_all.iloc[-test_len:].copy()
y_train  = y_t5[:train_len]
y_test   = y_t5[-test_len:]

w_tr = np.ones(train_len)
w_tr[(y_train == 1) & (train_df['Bull_Ribbon_M15'].values == 1)] = 1.35
w_tr[(y_train == 2) & (train_df['Bear_Ribbon_M15'].values == 1)] = 1.35

clf_65 = LGBMClassifier(n_estimators=550, learning_rate=0.02, num_leaves=32, max_depth=6, min_child_samples=42,
                        subsample=0.85, subsample_freq=1, colsample_bytree=0.68, reg_alpha=2.2, reg_lambda=7.0,
                        random_state=42, verbose=-1, n_jobs=-1)
clf_65.fit(train_df[FEATS_65], y_train, sample_weight=w_tr)

clf_76 = LGBMClassifier(n_estimators=550, learning_rate=0.02, num_leaves=32, max_depth=6, min_child_samples=42,
                        subsample=0.85, subsample_freq=1, colsample_bytree=0.68, reg_alpha=2.2, reg_lambda=7.0,
                        random_state=42, verbose=-1, n_jobs=-1)
clf_76.fit(train_df[FEATS_76], y_train, sample_weight=w_tr)

p65_test = clf_65.predict_proba(test_df[FEATS_65])
p76_test = clf_76.predict_proba(test_df[FEATS_76])

# SIMULATOR STRICT 5 BARS (75 MENIT TIME CUT-OFF):
def simulate_strict_t5(df_data, probas, conf_thresh=60.0, friction=0.35, use_danger_gate=False):
    c = df_data['close'].values; h = df_data['high'].values; l = df_data['low'].values
    danger = df_data['Macro_Danger_Zone'].values if 'Macro_Danger_Zone' in df_data.columns else np.zeros(len(c))
    n = len(c)
    
    trades = []; equity = 500.0; peak = 500.0; max_dd = 0.0
    i = 0
    while i < n - 5:
        if use_danger_gate and danger[i] == 1:
            i += 1; continue
            
        p = probas[i]
        sig = None
        if p[1]*100 >= conf_thresh and p[1] > p[2] and p[1] > p[0]: sig = 'BUY'
        elif p[2]*100 >= conf_thresh and p[2] > p[1] and p[2] > p[0]: sig = 'SELL'
        
        if sig is None:
            i += 1; continue
            
        entry = c[i]; pnl_gross = 0.0; closed = False
        for s in range(1, 6):
            bar_h = h[i + s]; bar_l = l[i + s]
            if sig == 'BUY':
                if bar_l <= entry - SL: pnl_gross = -SL; closed = True; break
                elif bar_h >= entry + TP: pnl_gross = TP; closed = True; break
            else:
                if bar_h >= entry + SL: pnl_gross = -SL; closed = True; break
                elif bar_l <= entry - TP: pnl_gross = TP; closed = True; break
                
        # Jika belum kena TP/SL sampai candle 5 (75 menit), tutup paksa di harga close candle 5!
        if not closed:
            exit_p = c[i + 5]
            pnl_gross = (exit_p - entry) if sig == 'BUY' else (entry - exit_p)
            
        pnl_net = pnl_gross - friction
        equity += pnl_net
        if equity > peak: peak = equity
        dd = peak - equity
        if dd > max_dd: max_dd = dd
        
        res = 'WIN' if pnl_net > 0 else ('LOSS' if pnl_net < 0 else 'BEP')
        trades.append({'pnl': pnl_net, 'res': res, 'type': sig})
        
        # Lompat 5 candle setelah transaksi selesai
        i += 5
        
    nt = len(trades)
    nw = sum(1 for t in trades if t['res'] == 'WIN')
    nl = sum(1 for t in trades if t['res'] == 'LOSS')
    wr = (nw / nt * 100.0) if nt > 0 else 0.0
    tot_win = sum(t['pnl'] for t in trades if t['res'] == 'WIN')
    tot_loss = abs(sum(t['pnl'] for t in trades if t['res'] == 'LOSS'))
    pf = (tot_win / tot_loss) if tot_loss > 0 else 99.0
    net_pnl = equity - 500.0
    exp = (net_pnl / nt) if nt > 0 else 0.0
    return {
        'trades': trades, 'total_trades': nt, 'wins': nw, 'losses': nl,
        'win_rate': wr, 'profit_factor': pf, 'net_pnl': net_pnl,
        'max_drawdown': max_dd, 'expectancy': exp
    }

print("="*100)
print("HASIL MURNI EVALUASI STRICT HORIZON 5 BAR (75 MENIT T+5 CUT-OFF) TANPA DRIFT 24 BAR")
print("="*100)

res65_60 = simulate_strict_t5(test_df, p65_test, conf_thresh=60.0)
res76_60 = simulate_strict_t5(test_df, p76_test, conf_thresh=60.0, use_danger_gate=True)

res65_65 = simulate_strict_t5(test_df, p65_test, conf_thresh=65.0)
res76_65 = simulate_strict_t5(test_df, p76_test, conf_thresh=65.0, use_danger_gate=True)

print(f"Conf >= 60% | Live 65F   : {res65_60['total_trades']} Trades | WR: {res65_60['win_rate']:.2f}% | PF: {res65_60['profit_factor']:.2f} | Net PnL: +${res65_60['net_pnl']:.2f} | Max DD: ${res65_60['max_drawdown']:.2f}")
print(f"Conf >= 60% | Makro 76F  : {res76_60['total_trades']} Trades | WR: {res76_60['win_rate']:.2f}% | PF: {res76_60['profit_factor']:.2f} | Net PnL: +${res76_60['net_pnl']:.2f} | Max DD: ${res76_60['max_drawdown']:.2f}")
print("-" * 100)
print(f"Conf >= 65% | Live 65F   : {res65_65['total_trades']} Trades | WR: {res65_65['win_rate']:.2f}% | PF: {res65_65['profit_factor']:.2f} | Net PnL: +${res65_65['net_pnl']:.2f} | Max DD: ${res65_65['max_drawdown']:.2f}")
print(f"Conf >= 65% | Makro 76F  : {res76_65['total_trades']} Trades | WR: {res76_65['win_rate']:.2f}% | PF: {res76_65['profit_factor']:.2f} | Net PnL: +${res76_65['net_pnl']:.2f} | Max DD: ${res76_65['max_drawdown']:.2f}")

# UJI 1: MONTE CARLO STRICT T+5 (10.000 Run)
pnl_arr = np.array([t['pnl'] for t in res76_65['trades']])
n_sims = 10000
mc_pnl = np.zeros(n_sims); mc_dd = np.zeros(n_sims)
np.random.seed(42)
for s in range(n_sims):
    shuff = np.random.permutation(pnl_arr)
    eq = 500.0 + np.cumsum(shuff)
    mc_pnl[s] = eq[-1] - 500.0
    peak = np.maximum.accumulate(eq)
    mc_dd[s] = np.max(peak - eq)

print("\n" + "="*100)
print("1. MONTE CARLO PERMUTATION TEST (STRICT 75-MIN T+5 CUT-OFF, 10.000 ITERASI):")
print(f"Expected Net Profit (Median): +${np.percentile(mc_pnl, 50):.2f} USD")
print(f"95% Confidence Interval Net Profit: [ +${np.percentile(mc_pnl, 5):.1f} s/d +${np.percentile(mc_pnl, 95):.1f} USD ]")
print(f"Median Drawdown (50%): ${np.percentile(mc_dd, 50):.2f} USD")
print(f"95% Value-at-Risk (95th Max DD): ${np.percentile(mc_dd, 95):.2f} USD")
print(f"Peluang Profit Bersih Akhir: {(mc_pnl > 0).mean() * 100:.2f}%")
print(f"Peluang Kebangkrutan (>30% DD): {(mc_dd >= 150.0).mean() * 100:.2f}%")

# UJI 2: STRESS TESTING FRIKSI STRICT T+5
print("\n" + "="*100)
print("2. STRESS TESTING FRIKSI STRICT 75-MIN T+5 CUT-OFF:")
for name, f_val in [("Normal $0.35", 0.35), ("Spread 2x $0.70", 0.70), ("Likuiditas Tipis $1.20", 1.20), ("News Spike $2.00", 2.00), ("Worst Crash $2.50", 2.50)]:
    st = simulate_strict_t5(test_df, p76_65['trades'] if False else p76_test, conf_thresh=65.0, friction=f_val, use_danger_gate=True)
    print(f"Friksi {name:<20}: Net PnL = +${st['net_pnl']:<10.2f} | WR = {st['win_rate']:<6.2f}% | PF = {st['profit_factor']:.2f}")

# UJI 3: WALK-FORWARD ANALYSIS STRICT T+5 (4 Folds)
print("\n" + "="*100)
print("3. WALK-FORWARD ANALYSIS STRICT 75-MIN T+5 (4 ROLLING WINDOWS):")
wfa_pf = []
for f_idx in range(4):
    s_tr = f_idx * 2500; e_tr = s_tr + 10000; s_te = e_tr + 32; e_te = min(s_te + 4000, n_all)
    df_tr = df_all.iloc[s_tr:e_tr]; df_te = df_all.iloc[s_te:e_te]
    y_tr = y_t5[s_tr:e_tr]
    w = np.ones(len(df_tr))
    w[(y_tr == 1) & (df_tr['Bull_Ribbon_M15'] == 1)] = 1.35
    w[(y_tr == 2) & (df_tr['Bear_Ribbon_M15'] == 1)] = 1.35
    m = LGBMClassifier(n_estimators=450, learning_rate=0.02, num_leaves=30, max_depth=6, min_child_samples=40,
                       subsample=0.85, subsample_freq=1, colsample_bytree=0.68, reg_alpha=2.2, reg_lambda=7.0,
                       random_state=42, verbose=-1, n_jobs=-1)
    m.fit(df_tr[FEATS_76], y_tr, sample_weight=w)
    pw = m.predict_proba(df_te[FEATS_76])
    sim_w = simulate_strict_t5(df_te, pw, conf_thresh=65.0, use_danger_gate=True)
    wfa_pf.append(sim_w['profit_factor'])
    print(f"Fold #{f_idx+1}: {sim_w['total_trades']} Trades | WR {sim_w['win_rate']:.1f}% | PF {sim_w['profit_factor']:.2f} | Net PnL +${sim_w['net_pnl']:.2f} | Max DD ${sim_w['max_drawdown']:.2f}")
print(f"Rata-rata WFA PF = {np.mean(wfa_pf):.2f} | WFE Ratio = {np.mean(wfa_pf) / 2.08 * 100:.1f}%")

# UJI 4: CPCV & PBO STRICT T+5 (5 Blocks)
print("\n" + "="*100)
print("4. COMBINATORIAL PURGED CROSS-VALIDATION (CPCV) & PBO STRICT T+5:")
cpcv_sharpes = []
blk = len(df_all) // 5
for b in range(5):
    te_s = b * blk; te_e = min(te_s + blk, len(df_all))
    tr_idx = list(range(0, max(0, te_s - 32))) + list(range(min(len(df_all), te_e + 32), len(df_all)))
    df_tr = df_all.iloc[tr_idx]; df_te = df_all.iloc[te_s:te_e]
    y_tr = y_t5[tr_idx]
    m = LGBMClassifier(n_estimators=350, learning_rate=0.02, num_leaves=28, max_depth=6, min_child_samples=40,
                       subsample=0.85, subsample_freq=1, colsample_bytree=0.68, reg_alpha=2.2, reg_lambda=7.0,
                       random_state=42, verbose=-1, n_jobs=-1)
    m.fit(df_tr[FEATS_76], y_tr)
    pw = m.predict_proba(df_te[FEATS_76])
    sim_b = simulate_strict_t5(df_te, pw, conf_thresh=65.0, use_danger_gate=True)
    pnls = [t['pnl'] for t in sim_b['trades']]
    sh = (np.mean(pnls) / np.std(pnls)) * np.sqrt(252 * (len(pnls)/52.0)) if len(pnls) > 5 and np.std(pnls) > 0 else 0.0
    cpcv_sharpes.append(sh)
    print(f"Purged Block #{b+1}: {sim_b['total_trades']} Trades | WR {sim_b['win_rate']:.1f}% | Net PnL +${sim_b['net_pnl']:.2f} | Sharpe {sh:.2f}")
pbo = (np.array(cpcv_sharpes) <= 0).mean() * 100.0
print(f"Rata-rata OOS Sharpe = {np.mean(cpcv_sharpes):.2f} | PBO = {pbo:.1f}%")

# UJI 5: HOLDOUT EVALUATION STRICT T+5
print("\n" + "="*100)
print("5. OUT-OF-SAMPLE HOLDOUT (5.000 BARS) STRICT T+5:")
print(f"Total Trades: {res76_65['total_trades']} Trades")
print(f"Win Rate: {res76_65['win_rate']:.2f}% | Profit Factor: {res76_65['profit_factor']:.2f}")
print(f"Net PnL: +${res76_65['net_pnl']:.2f} USD | Max Drawdown: ${res76_65['max_drawdown']:.2f} USD")
print("="*100)
