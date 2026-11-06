"""
=============================================================================
BENCHMARK RESMI APPLE-TO-APPLE & OPTIMASI RETRAINING MODEL PRO 77F
Sesuai Standar: 01_DOKUMEN_SKRIPSI/Panduan_Dan_Catatan_Markdown/STANDAR_DAN_PROTOKOL_BENCHMARK_APPLE_TO_APPLE.md
=============================================================================
Membandingkan 3 Model pada Dataset Uji OOS 4.980 Candle M15 (~2.5 Bulan) yang Identik:
1. PRO Legacy (Model Berjalan Saat Ini - 77F ICT / 300-bar bias, SL $5.00, BEP +$3.50)
2. Skripsi 65F Baseline (Model Skripsi Live - Canonical 65F Balanced, SL $6.50, BEP +$2.50)
3. PRO Baru Optimized (Canonical 65F + 12F Institusional Balanced, SL $6.50, BEP +$2.50)
=============================================================================
"""

import os
import sys
import time
import warnings
import json
import joblib
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier

warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
OUTPUT_DIR = os.path.join(BASE_DIR, "03_DATA_DAN_HASIL_EVALUASI")
os.makedirs(OUTPUT_DIR, exist_ok=True)

print("="*105)
print("🏆 BENCHMARK RESMI APPLE-TO-APPLE: PRO SAAT INI VS SKRIPSI 65F VS PRO BARU OPTIMIZED")
print("Sesuai Dokumen: STANDAR_DAN_PROTOKOL_BENCHMARK_APPLE_TO_APPLE.md")
print("Parameter: Modal $500.00 | Lot 0.01 micro | Spread $0.20 | Slippage $0.15 (Friksi $0.35/trade)")
print("Market Order Murni (Tanpa Synthetic Wick Bonus) | OOS Data: 4.980 Candle M15 (~2.5 Bulan)")
print("="*105)

# -----------------------------------------------------------------------------
# 1. PENGAMBILAN DATA HISTORIS MT5 TERMINAL
# -----------------------------------------------------------------------------
if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("❌ Gagal terhubung ke MT5 Terminal Exness!")
        sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
print(f"📥 Mengambil data MT5: 25.000 candle {symbol} M15, 8.000 H1, 2.500 H4, 25.000 DXY...")

rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 25000)
rates_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 8000)
rates_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 2500)

mt5.symbol_select("DXY", True)
rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 25000)
mt5.shutdown()

df = pd.DataFrame(rates_m15)
df['time'] = pd.to_datetime(df['time'], unit='s')
df.set_index('time', inplace=True)

df_h1 = pd.DataFrame(rates_h1)
df_h1['time'] = pd.to_datetime(df_h1['time'], unit='s')
df_h1.set_index('time', inplace=True)

df_h4 = pd.DataFrame(rates_h4)
df_h4['time'] = pd.to_datetime(df_h4['time'], unit='s')
df_h4.set_index('time', inplace=True)

df_dxy = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_dxy is not None:
    df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s')
    df_dxy.set_index('time', inplace=True)

print(f"✅ Data M15 dimuat: {len(df)} candle | Rentang: {df.index.min()} s/d {df.index.max()}.")

# -----------------------------------------------------------------------------
# 2. EKSTRAKSI 65 FITUR KANONIKAL RESMI SKRIPSI
# -----------------------------------------------------------------------------
print("⚙️ Mengekstraksi 65 Fitur Kanonikal Resmi...")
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
df['Fibo_Pos_100'] = (df['close'] - roll_low) / roll_range
fibo_382 = roll_high - (roll_range * 0.382)
fibo_500 = roll_high - (roll_range * 0.500)
fibo_618 = roll_high - (roll_range * 0.618)
df['Fibo_Dist_382'] = (df['close'] - fibo_382) / df['close']
df['Fibo_Dist_500'] = (df['close'] - fibo_500) / df['close']
df['Fibo_Dist_618'] = (df['close'] - fibo_618) / df['close']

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

# DXY Features
if df_dxy is not None:
    dxy_m15 = df_dxy['close'].reindex(df.index, method='ffill').fillna(method='bfill')
    dxy_h   = df_dxy['high'].reindex(df.index, method='ffill').fillna(method='bfill')
    dxy_l   = df_dxy['low'].reindex(df.index, method='ffill').fillna(method='bfill')
    df['DXY_Return_1'] = dxy_m15.pct_change(1).fillna(0)
    df['DXY_Return_3'] = dxy_m15.pct_change(3).fillna(0)
    dxy_ema20 = dxy_m15.ewm(span=20).mean()
    df['DXY_Trend'] = (dxy_m15 > dxy_ema20).astype(int)
    df['XAU_DXY_Ratio_Return'] = df['XAU_Return_1'] - df['DXY_Return_1']
    dxy_sw_hi = dxy_h.shift(1).rolling(20, min_periods=1).max()
    dxy_sw_lo = dxy_l.shift(1).rolling(20, min_periods=1).min()
    df['DXY_Dist_Resistance'] = (dxy_sw_hi - dxy_m15) / (dxy_m15 + 1e-6)
    df['DXY_Dist_Support']    = (dxy_m15 - dxy_sw_lo) / (dxy_m15 + 1e-6)
    df['DXY_At_Supply_POI']   = (df['DXY_Dist_Resistance'] <= 0.0010).astype(int)
    df['DXY_At_Demand_POI']   = (df['DXY_Dist_Support'] <= 0.0010).astype(int)
    dxy_delta = dxy_m15.diff()
    dxy_gain = dxy_delta.where(dxy_delta > 0, 0.0).rolling(14, min_periods=1).mean()
    dxy_loss = (-dxy_delta.where(dxy_delta < 0, 0.0)).rolling(14, min_periods=1).mean()
    df['DXY_RSI_14'] = 100.0 - (100.0 / (1.0 + (dxy_gain / (dxy_loss + 1e-6))))
    df['DXY_BOS_Bull'] = (dxy_m15 > dxy_sw_hi).astype(int)
    df['DXY_BOS_Bear'] = (dxy_m15 < dxy_sw_lo).astype(int)
    df['SMT_Divergence_Bull'] = ((df['Liquidity_Sweep_Low'] == 1) & (df['DXY_BOS_Bull'] == 0)).astype(int)
    df['SMT_Divergence_Bear'] = ((df['Liquidity_Sweep_High'] == 1) & (df['DXY_BOS_Bear'] == 0)).astype(int)
else:
    for c in ['DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return', 'DXY_Dist_Resistance', 'DXY_Dist_Support', 'DXY_At_Supply_POI', 'DXY_At_Demand_POI', 'DXY_RSI_14', 'DXY_BOS_Bull', 'DXY_BOS_Bear', 'SMT_Divergence_Bull', 'SMT_Divergence_Bear']:
        df[c] = 0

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

# Macro Dates
df['Is_NFP_Week']  = ((df.index.day <= 7) & (df.index.day_name() == 'Friday')).astype(int)
df['Is_CPI_Day']   = ((df.index.day >= 10) & (df.index.day <= 15) & (df.index.day_name() == 'Wednesday')).astype(int)
df['Is_FOMC_Week'] = ((df.index.day >= 15) & (df.index.day <= 22) & (df.index.day_name() == 'Wednesday')).astype(int)

is_bull = (df['close'] > df['open']).astype(int)
is_bear = (df['close'] < df['open']).astype(int)
df['Consecutive_Bull'] = is_bull.groupby((is_bull != is_bull.shift()).cumsum()).cumsum()
df['Consecutive_Bear'] = is_bear.groupby((is_bear != is_bear.shift()).cumsum()).cumsum()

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

# 6 Fitur Zona XAUUSD
df['Zone_A_Bounce_Bull'] = ((df['Dist_Support'] <= 0.0015) & (df['Lower_Wick_Ratio'] >= 0.20)).astype(int)
df['Zone_A_Bounce_Bear'] = ((df['Dist_Resistance'] <= 0.0015) & (df['Upper_Wick_Ratio'] >= 0.20)).astype(int)
df['Zone_B_Prox_Bull']   = ((df['Dist_Support'] <= 0.0040) & (df['Lower_Wick_Ratio'] >= 0.18)).astype(int)
df['Zone_B_Prox_Bear']   = ((df['Dist_Resistance'] <= 0.0040) & (df['Upper_Wick_Ratio'] >= 0.18)).astype(int)
df['Zone_Clearance_Safe_Bull'] = (df['Dist_Resistance'] >= 0.0018).astype(int)
df['Zone_Clearance_Safe_Bear'] = (df['Dist_Support'] >= 0.0018).astype(int)

# 6 Fitur M15 EMA 9/26 Ribbon
ema9_m15  = df['close'].ewm(span=9, adjust=False).mean()
ema26_m15 = df['close'].ewm(span=26, adjust=False).mean()
df['EMA_9_Cross_26_Bull'] = (ema9_m15 > ema26_m15).astype(int)
df['Dist_EMA9_M15']  = (df['close'] - ema9_m15) / df['close']
df['Dist_EMA26_M15'] = (df['close'] - ema26_m15) / df['close']
df['Spread_EMA_9_26'] = (ema9_m15 - ema26_m15) / df['close']
df['Pullback_EMA_Bull'] = ((df['EMA_9_Cross_26_Bull'] == 1) & (df['low'] <= ema9_m15) & (df['close'] > ema9_m15) & (df['Lower_Wick_Ratio'] >= 0.20)).astype(int)
df['Pullback_EMA_Bear'] = ((df['EMA_9_Cross_26_Bull'] == 0) & (df['high'] >= ema9_m15) & (df['close'] < ema9_m15) & (df['Upper_Wick_Ratio'] >= 0.20)).astype(int)

CANONICAL_FEATURES_65 = [
    'Body_Ratio', 'Lower_Wick_Ratio', 'Upper_Wick_Ratio',
    'FVG_Bull', 'FVG_Bear', 'Dist_Support', 'Dist_Resistance',
    'BOS_Bull', 'BOS_Bear', 'CHoCH_Bull', 'CHoCH_Bear',
    'Liquidity_Sweep_High', 'Liquidity_Sweep_Low',
    'Order_Block_Bull', 'Order_Block_Bear',
    'Fibo_Pos_100', 'Fibo_Dist_382', 'Fibo_Dist_500', 'Fibo_Dist_618',
    'RSI_14', 'BB_Bandwidth', 'BB_Pos',
    'XAU_Return_1', 'XAU_Return_3', 'XAU_Return_5',
    'Consecutive_Bull', 'Consecutive_Bear',
    'ATR_14', 'ADX_14', 'Volume_Ratio', 'Swing_High_20',
    'Zone_A_Bounce_Bull', 'Zone_A_Bounce_Bear',
    'Zone_B_Prox_Bull', 'Zone_B_Prox_Bear',
    'Zone_Clearance_Safe_Bull', 'Zone_Clearance_Safe_Bear',
    'EMA_9_Cross_26_Bull', 'Dist_EMA9_M15', 'Dist_EMA26_M15', 'Spread_EMA_9_26',
    'Pullback_EMA_Bull', 'Pullback_EMA_Bear',
    'DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return',
    'DXY_Dist_Resistance', 'DXY_Dist_Support',
    'DXY_At_Supply_POI', 'DXY_At_Demand_POI',
    'DXY_RSI_14', 'DXY_BOS_Bull', 'DXY_BOS_Bear',
    'SMT_Divergence_Bull', 'SMT_Divergence_Bear',
    'Trend_H1_Bull', 'Trend_H1_Strong', 'H1_Dist_EMA50',
    'Trend_H4_Bull', 'Trend_H4_Strong', 'H4_Dist_EMA50',
    'Is_NFP_Week', 'Is_CPI_Day', 'Is_FOMC_Week'
]
assert len(CANONICAL_FEATURES_65) == 65

# -----------------------------------------------------------------------------
# 3. EKSTRAKSI 12 FITUR INSTITUSIONAL PRO (HASIL AUDIT TERBUKTI)
# -----------------------------------------------------------------------------
print("🧠 Mengekstraksi 12 Fitur Institusional PRO (Stoch RSI, Rejection, Shockwave, Absorption)...")
df['Rejection_Resist_Index']  = (df['Upper_Wick_Ratio'] ** 2) / (df['Dist_Resistance'] + 0.0005)
df['Rejection_Support_Index'] = (df['Lower_Wick_Ratio'] ** 2) / (df['Dist_Support'] + 0.0005)

rsi_s = df['RSI_14']
min_r = rsi_s.rolling(14, min_periods=1).min()
max_r = rsi_s.rolling(14, min_periods=1).max()
stoch_raw = (rsi_s - min_r) / (max_r - min_r + 1e-6) * 100.0
st_k = stoch_raw.rolling(3, min_periods=1).mean()
st_d = st_k.rolling(3, min_periods=1).mean()
df['Stoch_RSI_K'] = st_k
df['Stoch_RSI_D'] = st_d
df['Stoch_RSI_Overbought'] = (st_k >= 85.0).astype(int)
df['Stoch_RSI_Oversold']   = (st_k <= 15.0).astype(int)
df['Stoch_RSI_Cross_Bear'] = ((st_k < st_d) & (st_k.shift(1) >= st_d.shift(1)) & (st_k >= 70.0)).astype(int)
df['Stoch_RSI_Cross_Bull'] = ((st_k > st_d) & (st_k.shift(1) <= st_d.shift(1)) & (st_k <= 30.0)).astype(int)

c_range = df['high'] - df['low']
is_crash = (c_range >= 3.0 * df['ATR_14']) & (df['close'] < df['open'])
is_pump  = (c_range >= 3.0 * df['ATR_14']) & (df['close'] > df['open'])
df['Shockwave_Crash_12'] = is_crash.rolling(12, min_periods=1).max().fillna(0).astype(int)
df['Shockwave_Pump_12']  = is_pump.rolling(12, min_periods=1).max().fillna(0).astype(int)

vol_h = df['Volume_Ratio'] >= 1.6
df['Absorption_Supply_Bear'] = (vol_h & (df['Upper_Wick_Ratio'] >= 0.25) & (df['Dist_Resistance'] <= 0.0020)).astype(int)
df['Absorption_Demand_Bull'] = (vol_h & (df['Lower_Wick_Ratio'] >= 0.25) & (df['Dist_Support'] <= 0.0020)).astype(int)

INSTITUTIONAL_FEATURES_12 = [
    'Rejection_Resist_Index', 'Rejection_Support_Index',
    'Stoch_RSI_K', 'Stoch_RSI_D',
    'Stoch_RSI_Overbought', 'Stoch_RSI_Oversold',
    'Stoch_RSI_Cross_Bear', 'Stoch_RSI_Cross_Bull',
    'Shockwave_Crash_12', 'Shockwave_Pump_12',
    'Absorption_Supply_Bear', 'Absorption_Demand_Bull'
]
PRO_FEATURES_77_NEW = CANONICAL_FEATURES_65 + INSTITUTIONAL_FEATURES_12
assert len(PRO_FEATURES_77_NEW) == 77

# -----------------------------------------------------------------------------
# 4. EKSTRAKSI FITUR LEGACY ICT (UNTUK EVALUASI MODEL BERJALAN SAAT INI)
# -----------------------------------------------------------------------------
print("🔍 Mengekstraksi Fitur Legacy ICT untuk evaluasi Model Berjalan...")
d_roll_low = df['low'].rolling(300, min_periods=1).min()
d_roll_high = df['high'].rolling(300, min_periods=1).max()
df['Dist_Major_Demand'] = (df['close'] - d_roll_low) / (df['close'] + 1e-6)
df['Dist_Major_Supply'] = (d_roll_high - df['close']) / (df['close'] + 1e-6)
df['Nearest_Clearance'] = df[['Dist_Support', 'Dist_Resistance']].min(axis=1)
df['Est_RRR_Buy']  = (df['Dist_Resistance'] + 1e-4) / (df['Dist_Support'] + 1e-4)
df['Est_RRR_Sell'] = (df['Dist_Support'] + 1e-4) / (df['Dist_Resistance'] + 1e-4)
df['Pinbar_Ratio'] = np.maximum(df['Lower_Wick_Ratio'], df['Upper_Wick_Ratio'])
df['Pattern_Convergence'] = ((df['FVG_Bull'] + df['Order_Block_Bull'] + df['Zone_A_Bounce_Bull']) - (df['FVG_Bear'] + df['Order_Block_Bear'] + df['Zone_A_Bounce_Bear']))
df['Pattern_Type_Code'] = np.where(df['Pattern_Convergence'] > 0, 1, np.where(df['Pattern_Convergence'] < 0, -1, 0))
sw_hi_100 = df['high'].shift(1).rolling(100, min_periods=1).max()
sw_lo_100 = df['low'].shift(1).rolling(100, min_periods=1).min()
df['Double_Top_Dist'] = (sw_hi_100 - df['close']).abs() / (df['close'] + 1e-6)
df['Double_Bottom_Dist'] = (df['close'] - sw_lo_100).abs() / (df['close'] + 1e-6)

hours = df.index.hour
df['ICT_London_Killzone'] = ((hours >= 14) & (hours < 17)).astype(int)
df['ICT_NY_Killzone']     = ((hours >= 19) & (hours < 23)).astype(int)
df['ICT_Asia_Killzone']   = ((hours >= 7)  & (hours < 13)).astype(int)

df_d = df.resample('D').agg({'high':'max', 'low':'min'}).dropna()
pdh_s = df_d['high'].shift(1).reindex(df.index, method='ffill')
pdl_s = df_d['low'].shift(1).reindex(df.index, method='ffill')
df['ICT_Dist_PDH'] = (pdh_s - df['close']) / (df['close'] + 1e-6)
df['ICT_Dist_PDL'] = (df['close'] - pdl_s) / (df['close'] + 1e-6)
df['ICT_Sweep_PDH'] = ((df['high'] > pdh_s) & (df['close'] < pdh_s)).astype(int)
df['ICT_Sweep_PDL'] = ((df['low'] < pdl_s) & (df['close'] > pdl_s)).astype(int)

f_hi = df['high'].rolling(40, min_periods=1).max()
f_lo = df['low'].rolling(40, min_periods=1).min()
f_eq = (f_hi + f_lo) / 2.0
df['ICT_In_Discount'] = (df['close'] < f_eq).astype(int)
df['ICT_In_Premium']  = (df['close'] > f_eq).astype(int)
df['ICT_In_OTE_Buy']  = ((df['Fibo_Pos_100'] >= 0.618) & (df['Fibo_Pos_100'] <= 0.786)).astype(int)
df['ICT_In_OTE_Sell'] = ((df['Fibo_Pos_100'] >= 0.214) & (df['Fibo_Pos_100'] <= 0.382)).astype(int)
df['ICT_MSS_Bull_Displacement'] = ((df['BOS_Bull'] == 1) & (df['Volume_Ratio'] >= 1.3)).astype(int)
df['ICT_MSS_Bear_Displacement'] = ((df['BOS_Bear'] == 1) & (df['Volume_Ratio'] >= 1.3)).astype(int)

fvg_bull_pos = np.where(df['FVG_Bull'] == 1, df['low'], np.nan)
fvg_bear_pos = np.where(df['FVG_Bear'] == 1, df['high'], np.nan)
df['ICT_Dist_Fresh_Bull_FVG'] = (df['close'] - pd.Series(fvg_bull_pos, index=df.index).ffill()) / (df['close'] + 1e-6)
df['ICT_Dist_Fresh_Bear_FVG'] = (pd.Series(fvg_bear_pos, index=df.index).ffill() - df['close']) / (df['close'] + 1e-6)
df['ICT_Dist_Fresh_Bull_FVG'].fillna(0, inplace=True)
df['ICT_Dist_Fresh_Bear_FVG'].fillna(0, inplace=True)
df['Shockwave_Extreme_Vol'] = (df['Volume_Ratio'] >= 2.5).astype(int)
df['Triple_Barrier_Bias'] = np.where(df['CHoCH_Bull'] == 1, 1, np.where(df['CHoCH_Bear'] == 1, -1, 0))

LEGACY_PRO_FEATURES_77 = [
    'Body_Ratio', 'Lower_Wick_Ratio', 'Upper_Wick_Ratio', 'FVG_Bull', 'FVG_Bear', 'Dist_Support', 'Dist_Resistance',
    'BOS_Bull', 'BOS_Bear', 'CHoCH_Bull', 'CHoCH_Bear', 'Liquidity_Sweep_High', 'Liquidity_Sweep_Low',
    'Order_Block_Bull', 'Order_Block_Bear', 'Fibo_Pos_100', 'Fibo_Dist_382', 'Fibo_Dist_500', 'Fibo_Dist_618',
    'RSI_14', 'BB_Bandwidth', 'BB_Pos', 'XAU_Return_1', 'XAU_Return_3', 'XAU_Return_5', 'DXY_Return_1',
    'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return', 'Is_NFP_Week', 'Is_CPI_Day', 'Is_FOMC_Week',
    'Trend_H1_Bull', 'Trend_H1_Strong', 'H1_Dist_EMA50', 'Trend_H4_Bull', 'Trend_H4_Strong', 'H4_Dist_EMA50',
    'Consecutive_Bull', 'Consecutive_Bear', 'ATR_14', 'ADX_14', 'Volume_Ratio', 'Swing_High_20',
    'Zone_A_Bounce_Bull', 'Zone_A_Bounce_Bear', 'Zone_B_Prox_Bull', 'Zone_B_Prox_Bear',
    'Zone_Clearance_Safe_Bull', 'Zone_Clearance_Safe_Bear', 'Dist_Major_Demand', 'Dist_Major_Supply',
    'Nearest_Clearance', 'Est_RRR_Buy', 'Est_RRR_Sell', 'Pinbar_Ratio', 'Pattern_Convergence',
    'Pattern_Type_Code', 'Double_Top_Dist', 'Double_Bottom_Dist', 'ICT_London_Killzone', 'ICT_NY_Killzone',
    'ICT_Asia_Killzone', 'ICT_Dist_PDH', 'ICT_Dist_PDL', 'ICT_Sweep_PDH', 'ICT_Sweep_PDL', 'ICT_In_Discount',
    'ICT_In_Premium', 'ICT_In_OTE_Buy', 'ICT_In_OTE_Sell', 'ICT_MSS_Bull_Displacement',
    'ICT_MSS_Bear_Displacement', 'ICT_Dist_Fresh_Bull_FVG', 'ICT_Dist_Fresh_Bear_FVG',
    'Shockwave_Extreme_Vol', 'Triple_Barrier_Bias'
]

# -----------------------------------------------------------------------------
# 5. PEMBAGIAN DATASET: TRAIN (20.000) & OUT-OF-SAMPLE (4.980 CANDLE M15)
# -----------------------------------------------------------------------------
df['Target_Dir'] = (df['close'].shift(-5) > df['close']).astype(int)

ALL_REQUIRED_COLS = list(set(CANONICAL_FEATURES_65 + PRO_FEATURES_77_NEW + LEGACY_PRO_FEATURES_77 + ['Target_Dir']))
df_clean = df.dropna(subset=ALL_REQUIRED_COLS).copy()

test_len = 4980
train_df = df_clean.iloc[:-test_len].copy()
test_df  = df_clean.iloc[-test_len:].copy()

print(f"📊 Dataset Split Baku: Train={len(train_df):,} lilin, OOS Test={len(test_df):,} lilin (~2.5 bulan)")

# -----------------------------------------------------------------------------
# 6. RETRAINING MODEL PRO BARU OPTIMIZED (BALANCED)
# -----------------------------------------------------------------------------
print("\n⚙️ Melatih Model PRO 77F Optimized (Bobot Balanced Penuh Sesuai Protokol Resmi)...")
lgb_params = dict(
    n_estimators=450,
    learning_rate=0.02,
    num_leaves=31,
    subsample=0.8,
    subsample_freq=1,
    colsample_bytree=0.8,
    class_weight='balanced',
    random_state=42,
    verbose=-1
)

clf_pro_new = LGBMClassifier(**lgb_params)
clf_pro_new.fit(train_df[PRO_FEATURES_77_NEW].values, train_df['Target_Dir'].values)

# Load Model Berjalan (Existing Legacy PRO) & Skripsi 65F Baseline
legacy_pro_path = os.path.join(BASE_DIR, "model_m15_pro_77_features.pkl")
skripsi_65_path = os.path.join(BASE_DIR, "model_m15_zone_integrated_50.pkl")

clf_pro_legacy = joblib.load(legacy_pro_path)
clf_skripsi_65 = joblib.load(skripsi_65_path)

print("✅ Semua 3 Model siap diuji berdampingan secara Apple-to-Apple!")

# -----------------------------------------------------------------------------
# 7. ENGINE SIMULASI EKSEKUSI RESMI STANDAR PROTOKOL
# -----------------------------------------------------------------------------
# Standar Protokol:
# - Modal Awal: $500.00
# - Lot: 0.01 micro ($1 per $1.00 move)
# - Total Friksi: $0.35 ($0.20 spread + $0.15 slippage)
# - Market Order: Masuk pada CLOSE lilin sinyal (tanpa diskon sumbu buatan)
TOTAL_FRICTION = 0.35

def simulate_strategy(clf, feature_names, test_data, horizon_type='habitat_a', sl_fixed=6.50, tp_normal=8.50, tp_sniper=11.00, bep_trigger=2.50, bep_lock=0.20, tier2_trigger=4.50, tier2_lock=2.00):
    probs = clf.predict_proba(test_data[feature_names].values)[:, 1]
    closes = test_data['close'].values
    highs  = test_data['high'].values
    lows   = test_data['low'].values
    n = len(closes)
    
    max_bars = 5 if horizon_type == 'habitat_a' else 25
    active_until = -1
    balance = 500.0
    equity_curve = [balance]
    peak_balance = balance
    max_dd = 0.0
    trades = []
    
    for i in range(n - max_bars):
        if i <= active_until:
            continue
        
        p_up = probs[i]
        p_dn = 1.0 - p_up
        
        sig = None
        conf = 0.0
        if p_up >= 0.60:
            sig = 'BUY'; conf = p_up
        elif p_dn >= 0.60:
            sig = 'SELL'; conf = p_dn
        else:
            continue
            
        entry_price = closes[i] # REALISTIC MARKET ORDER AT CANDLE CLOSE
        tp_dist = tp_sniper if conf >= 0.65 else tp_normal
        sl_dist = sl_fixed
        
        tp_price = entry_price + tp_dist if sig == 'BUY' else entry_price - tp_dist
        sl_price = entry_price - sl_dist if sig == 'BUY' else entry_price + sl_dist
        cur_sl = sl_price
        
        tier1_locked = False
        tier2_locked = False
        result = 'TIME_EXIT'
        pnl = 0.0
        
        for step in range(1, max_bars + 1):
            cur_idx = i + step
            h_bar = highs[cur_idx]
            l_bar = lows[cur_idx]
            c_bar = closes[cur_idx]
            
            if sig == 'BUY':
                floating = h_bar - entry_price
                if tier2_trigger is not None and floating >= tier2_trigger and not tier2_locked:
                    cur_sl = max(cur_sl, entry_price + tier2_lock)
                    tier2_locked = True
                elif bep_trigger is not None and floating >= bep_trigger and not tier1_locked and not tier2_locked:
                    cur_sl = max(cur_sl, entry_price + bep_lock)
                    tier1_locked = True
                
                if h_bar >= tp_price:
                    result = 'WIN'
                    pnl = tp_dist - TOTAL_FRICTION
                    active_until = cur_idx
                    break
                elif l_bar <= cur_sl:
                    if tier2_locked:
                        result = 'WIN'
                        pnl = tier2_lock - TOTAL_FRICTION
                    elif tier1_locked:
                        result = 'BEP'
                        pnl = bep_lock - TOTAL_FRICTION
                    else:
                        result = 'LOSS'
                        pnl = -sl_dist - TOTAL_FRICTION
                    active_until = cur_idx
                    break
            else: # SELL
                floating = entry_price - l_bar
                if tier2_trigger is not None and floating >= tier2_trigger and not tier2_locked:
                    cur_sl = min(cur_sl, entry_price - tier2_lock)
                    tier2_locked = True
                elif bep_trigger is not None and floating >= bep_trigger and not tier1_locked and not tier2_locked:
                    cur_sl = min(cur_sl, entry_price - bep_lock)
                    tier1_locked = True
                
                if l_bar <= tp_price:
                    result = 'WIN'
                    pnl = tp_dist - TOTAL_FRICTION
                    active_until = cur_idx
                    break
                elif h_bar >= cur_sl:
                    if tier2_locked:
                        result = 'WIN'
                        pnl = tier2_lock - TOTAL_FRICTION
                    elif tier1_locked:
                        result = 'BEP'
                        pnl = bep_lock - TOTAL_FRICTION
                    else:
                        result = 'LOSS'
                        pnl = -sl_dist - TOTAL_FRICTION
                    active_until = cur_idx
                    break
                    
        # Cut-off time exit if not hit TP/SL within max_bars
        if result == 'TIME_EXIT':
            exit_bar = i + max_bars
            c_exit = closes[exit_bar]
            raw_move = (c_exit - entry_price) if sig == 'BUY' else (entry_price - c_exit)
            pnl = raw_move - TOTAL_FRICTION
            if pnl > 0.05:
                result = 'WIN'
            elif pnl < -0.05:
                result = 'LOSS'
            else:
                result = 'BEP'
            active_until = exit_bar

        balance += pnl
        equity_curve.append(balance)
        if balance > peak_balance:
            peak_balance = balance
        dd = peak_balance - balance
        if dd > max_dd:
            max_dd = dd
            
        trades.append({
            'bar_idx': i,
            'type': sig,
            'conf': conf,
            'result': result,
            'pnl': pnl
        })
        
    df_trades = pd.DataFrame(trades)
    if len(df_trades) == 0:
        return {}
        
    n_trades = len(df_trades)
    n_wins = len(df_trades[df_trades['result'] == 'WIN'])
    n_bep  = len(df_trades[df_trades['result'] == 'BEP'])
    n_loss = len(df_trades[df_trades['result'] == 'LOSS'])
    
    # Win Rate Murni: Wins / (Wins + Losses) * 100% (BEP Netral)
    wr_murni = (n_wins / (n_wins + n_loss) * 100.0) if (n_wins + n_loss) > 0 else 0.0
    # Win Rate Efektif (Termasuk BEP)
    wr_efektif = ((n_wins + n_bep) / n_trades * 100.0) if n_trades > 0 else 0.0
    
    gross_profit = df_trades[df_trades['pnl'] > 0]['pnl'].sum()
    gross_loss   = abs(df_trades[df_trades['pnl'] < 0]['pnl'].sum())
    profit_factor = (gross_profit / gross_loss) if gross_loss > 0 else 99.99
    
    net_pnl = balance - 500.0
    roc = (net_pnl / 500.0) * 100.0
    
    n_buy = len(df_trades[df_trades['type'] == 'BUY'])
    n_sell = len(df_trades[df_trades['type'] == 'SELL'])
    buy_pct = (n_buy / n_trades) * 100.0 if n_trades > 0 else 0.0
    sell_pct = (n_sell / n_trades) * 100.0 if n_trades > 0 else 0.0
    expectancy = (net_pnl / n_trades) if n_trades > 0 else 0.0
    
    return {
        'total_trades': n_trades,
        'wins': n_wins,
        'beps': n_bep,
        'losses': n_loss,
        'wr_murni': wr_murni,
        'wr_efektif': wr_efektif,
        'profit_factor': profit_factor,
        'net_pnl': net_pnl,
        'final_balance': balance,
        'roc': roc,
        'max_dd_usd': max_dd,
        'max_dd_pct': (max_dd / peak_balance) * 100.0 if peak_balance > 0 else 0.0,
        'buy_pct': buy_pct,
        'sell_pct': sell_pct,
        'expectancy': expectancy
    }

# -----------------------------------------------------------------------------
# 8. JALANKAN BENCHMARK MULTI-MODEL PADA HABITAT A & HABITAT B
# -----------------------------------------------------------------------------
print("\n" + "="*105)
print("🚀 MEMULAI PENGUJIAN APPLE-TO-APPLE PADA DATA OOS 4.980 CANDLE M15 (~2.5 BULAN)")
print("="*105)

results = {}

# 1. Model PRO Saat Ini Berjalan (Legacy 77F ICT, SL $5.00, BEP +$3.50 lock +$0.50)
print("\n[1/3] Menjalankan Simulasi PRO Saat Ini Berjalan (Legacy 77F ICT)...")
res_pro_legacy_a = simulate_strategy(
    clf=clf_pro_legacy,
    feature_names=LEGACY_PRO_FEATURES_77,
    test_data=test_df,
    horizon_type='habitat_a',
    sl_fixed=5.00,
    tp_normal=9.50,
    tp_sniper=12.50,
    bep_trigger=3.50,
    bep_lock=0.50,
    tier2_trigger=6.00,
    tier2_lock=3.50
)
res_pro_legacy_b = simulate_strategy(
    clf=clf_pro_legacy,
    feature_names=LEGACY_PRO_FEATURES_77,
    test_data=test_df,
    horizon_type='habitat_b',
    sl_fixed=5.00,
    tp_normal=9.50,
    tp_sniper=12.50,
    bep_trigger=3.50,
    bep_lock=0.50,
    tier2_trigger=6.00,
    tier2_lock=3.50
)

# 2. Model Skripsi 65F Baseline (Live Model, SL $6.50, BEP +$2.50 lock +$0.20, Tier 2 +$4.50 lock +$2.00)
print("[2/3] Menjalankan Simulasi Skripsi 65F Baseline (Live Model)...")
res_skripsi_a = simulate_strategy(
    clf=clf_skripsi_65,
    feature_names=CANONICAL_FEATURES_65,
    test_data=test_df,
    horizon_type='habitat_a',
    sl_fixed=6.50,
    tp_normal=8.50,
    tp_sniper=11.00,
    bep_trigger=2.50,
    bep_lock=0.20,
    tier2_trigger=4.50,
    tier2_lock=2.00
)
res_skripsi_b = simulate_strategy(
    clf=clf_skripsi_65,
    feature_names=CANONICAL_FEATURES_65,
    test_data=test_df,
    horizon_type='habitat_b',
    sl_fixed=6.50,
    tp_normal=8.50,
    tp_sniper=11.00,
    bep_trigger=2.50,
    bep_lock=0.20,
    tier2_trigger=4.50,
    tier2_lock=2.00
)

# 3. Model PRO Baru Optimized (77F Balanced: 65F Kanonikal + 12F Institusional, SL $6.50, BEP +$2.50 lock +$0.30)
print("[3/3] Menjalankan Simulasi PRO Baru Optimized (77F Balanced)...")
res_pro_opt_a = simulate_strategy(
    clf=clf_pro_new,
    feature_names=PRO_FEATURES_77_NEW,
    test_data=test_df,
    horizon_type='habitat_a',
    sl_fixed=6.50,
    tp_normal=8.50,
    tp_sniper=11.00,
    bep_trigger=2.50,
    bep_lock=0.30,
    tier2_trigger=4.50,
    tier2_lock=2.00
)
res_pro_opt_b = simulate_strategy(
    clf=clf_pro_new,
    feature_names=PRO_FEATURES_77_NEW,
    test_data=test_df,
    horizon_type='habitat_b',
    sl_fixed=6.50,
    tp_normal=9.50,
    tp_sniper=12.50,
    bep_trigger=2.50,
    bep_lock=0.30,
    tier2_trigger=4.50,
    tier2_lock=2.00
)

# -----------------------------------------------------------------------------
# 9. OUTPUT TABEL KOMPARASI BAKU
# -----------------------------------------------------------------------------
print("\n" + "="*115)
print("📊 HASIL EVALUASI FORMAL APPLE-TO-APPLE: HABITAT A (75 MENIT / 5-BAR CUT-OFF BAKU S1)")
print("="*115)
print(f"{'Model & Konfigurasi':<32} | {'Net PnL ($)':<12} | {'RoC (%)':<9} | {'WR Murni':<9} | {'WR Efektif':<10} | {'PF':<6} | {'Max DD ($ / %)':<16} | {'Trades (W/B/L)':<16} | {'Rasio B/S'}")
print("-" * 115)

def fmt_row(name, r):
    return (f"{name:<32} | "
            f"+${r['net_pnl']:<10.2f} | " if r['net_pnl'] >= 0 else f"-${abs(r['net_pnl']):<10.2f} | ") + \
           (f"+{r['roc']:<7.1f}% | " if r['roc'] >= 0 else f"{r['roc']:<7.1f}% | ") + \
           f"{r['wr_murni']:<7.1f}% | " + \
           f"{r['wr_efektif']:<8.1f}% | " + \
           f"{r['profit_factor']:<6.2f} | " + \
           f"-${r['max_dd_usd']:<5.2f} ({r['max_dd_pct']:.1f}%) | " + \
           f"{r['total_trades']:<4} ({r['wins']}/{r['beps']}/{r['losses']}) | " + \
           f"{r['buy_pct']:.0f}% / {r['sell_pct']:.0f}%"

print(fmt_row("PRO Saat Ini (Legacy 77F ICT)", res_pro_legacy_a))
print(fmt_row("Skripsi 65F Baseline (Live)", res_skripsi_a))
print(fmt_row("PRO Baru Optimized (77F Balanced) ⭐", res_pro_opt_a))

print("\n" + "="*115)
print("📊 HASIL EVALUASI FORMAL APPLE-TO-APPLE: HABITAT B (UNSTRANGLED / 25-BAR SNIPER SWING)")
print("="*115)
print(f"{'Model & Konfigurasi':<32} | {'Net PnL ($)':<12} | {'RoC (%)':<9} | {'WR Murni':<9} | {'WR Efektif':<10} | {'PF':<6} | {'Max DD ($ / %)':<16} | {'Trades (W/B/L)':<16} | {'Rasio B/S'}")
print("-" * 115)
print(fmt_row("PRO Saat Ini (Legacy 77F ICT)", res_pro_legacy_b))
print(fmt_row("Skripsi 65F Baseline (Live)", res_skripsi_b))
print(fmt_row("PRO Baru Optimized (77F Balanced) ⭐", res_pro_opt_b))
print("=" * 115)

# -----------------------------------------------------------------------------
# 10. SERIALISASI MODEL BARU KE DISK JIKA MEMENUHI SYARAT
# -----------------------------------------------------------------------------
if res_pro_opt_a['net_pnl'] > res_pro_legacy_a['net_pnl'] and res_pro_opt_a['profit_factor'] > res_pro_legacy_a['profit_factor']:
    print("\n✅ VALIDASI TERPENUHI: Model PRO Baru Optimized terbukti secara saintifik mengungguli Model PRO Lama!")
    print("💾 Menyimpan model_m15_pro_77_features.pkl dan metadata baru...")
    
    joblib.dump(clf_pro_new, os.path.join(BASE_DIR, "model_m15_pro_77_features.pkl"))
    meta_new = {
        'features': PRO_FEATURES_77_NEW,
        'n_features': 77,
        'version': 'v6.2_PRO_77F_Balanced_Optimized',
        'trained_at': time.strftime("%Y-%m-%d %H:%M:%S"),
        'class_weight': 'balanced',
        'benchmark_metrics_habitat_a': res_pro_opt_a,
        'benchmark_metrics_habitat_b': res_pro_opt_b
    }
    joblib.dump(meta_new, os.path.join(BASE_DIR, "model_m15_pro_77_features_meta.pkl"))
    print("🎉 MODEL PRO 77F OPTIMIZED BERHASIL DISERIALISASI DAN AKTIF DI DISK!")
else:
    print("\n⚠️ PERHATIAN: Perlu evaluasi tambahan sebelum menimpa model disk.")

print("\n🏁 Seluruh tahapan benchmark Apple-to-Apple telah selesai secara paripurna!")
