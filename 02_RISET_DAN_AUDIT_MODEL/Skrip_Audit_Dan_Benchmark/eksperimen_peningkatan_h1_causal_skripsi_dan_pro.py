"""
====================================================================================================
EKSPERIMEN RISET RESMI: AUDIT & KOMPARASI MODEL BERJALAN VS MODEL ENHANCED (H1 CAUSAL ZERO-LEAKAGE)
====================================================================================================
Tujuan Ilmiah:
1. Menguji efektivitas penambahan fitur H1 Causal Responsive (Zero-Leakage) murni di dalam model:
   - H1_Bar_Return (arah & magnitudo lilin H1 tertutup shift(1))
   - H1_Dist_EMA9 (jarak harga ke EMA 9 H1 responsif)
   - Consecutive_Bear_H1 & Consecutive_Bull_H1 (dinamika lilin beruntun H1)
2. Membandingkan performa Apple-to-Apple pada Out-of-Sample 5.000 Candle M15:
   A. Model Skripsi 65 Fitur Berjalan vs Model Skripsi 68 Fitur Enhanced
   B. Model PRO 77 Fitur Berjalan vs Model PRO 80 Fitur Enhanced
   C. Dual-Engine V6 Berjalan vs Dual-Engine V6 Enhanced
3. Memeriksa rasio BUY vs SELL untuk membuktikan eliminasi 'tangkap pisau jatuh' saat bearish.
====================================================================================================
"""

import os, sys, time, joblib
try:
    if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if sys.stderr and hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
except Exception: pass
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
from sklearn.metrics import accuracy_score, roc_auc_score, f1_score

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
BASE_DIR = r"d:\SKRIPSI INFORMATIKA"

print("="*105)
print("🔬 MEMULAI BENCHMARK KOMPARASI: MODEL BERJALAN VS MODEL ENHANCED (H1 CAUSAL ZERO-LEAKAGE)")
print("="*105)

if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("❌ Gagal inisialisasi MT5!")
        sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
print(f"📥 Mengambil data MT5 identik: 15.000 candle M15 {symbol}, 5.000 H1, 2.000 H4, DXY M15...")
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 15000)
rates_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 5000)
rates_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 2000)
try: rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 15000)
except Exception: rates_dxy = None
mt5.shutdown()

df = pd.DataFrame(rates_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_h1 = pd.DataFrame(rates_h1); df_h1['time'] = pd.to_datetime(df_h1['time'], unit='s'); df_h1.set_index('time', inplace=True)
df_h4 = pd.DataFrame(rates_h4); df_h4['time'] = pd.to_datetime(df_h4['time'], unit='s'); df_h4.set_index('time', inplace=True)
df_dxy = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_dxy is not None: df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

print(f"Data M15: {len(df)} candle ({df.index[0]} s/d {df.index[-1]})")

# -----------------------------------------------------------------------------
# 1. REKAYASA FITUR BASELINE (65 FITUR SKRIPSI + 12 PRO)
# -----------------------------------------------------------------------------
print("⚙️ Menghitung 65 Fitur Skripsi & 12 Fitur Tambahan PRO...")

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

df['BOS_Bull']  = (df['close'] > df['Swing_High_20']).astype(int)
df['BOS_Bear']  = (df['close'] < df['Swing_Low_20']).astype(int)

trend_slow = df['close'].pct_change(20)
df['CHoCH_Bull'] = ((df['close'] > df['Swing_High_20']) & (trend_slow < 0)).astype(int)
df['CHoCH_Bear'] = ((df['close'] < df['Swing_Low_20']) & (trend_slow > 0)).astype(int)

df['Liquidity_Sweep_High'] = ((df['high'] > df['Swing_High_20']) & (df['close'] < df['Swing_High_20'])).astype(int)
df['Liquidity_Sweep_Low']  = ((df['low'] < df['Swing_Low_20']) & (df['close'] > df['Swing_Low_20'])).astype(int)

is_bear_c = df['close'] < df['open']
is_bull_c = df['close'] > df['open']
body_sz = (df['close'] - df['open']).abs()
avg_body = body_sz.rolling(20, min_periods=1).mean()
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
gain15 = (delta15.where(delta15 > 0, 0)).rolling(14, min_periods=1).mean()
loss15 = (-delta15.where(delta15 < 0, 0)).rolling(14, min_periods=1).mean()
df['RSI_14'] = 100 - (100 / (1 + (gain15 / (loss15 + 1e-6))))

sma20 = df['close'].rolling(20, min_periods=1).mean()
std20 = df['close'].rolling(20, min_periods=1).std()
df['BB_Bandwidth'] = (4 * std20) / (sma20 + 1e-9)
df['BB_Pos'] = (df['close'] - (sma20 - 2*std20)) / (4*std20 + 1e-6)

df['XAU_Return_1'] = df['close'].pct_change(1).fillna(0)
df['XAU_Return_3'] = df['close'].pct_change(3).fillna(0)
df['XAU_Return_5'] = df['close'].pct_change(5).fillna(0)

# DXY Sync
if df_dxy is not None and len(df_dxy) > 0:
    dxy_sync = df_dxy.reindex(df.index, method='ffill').bfill()
    dxy_c = dxy_sync['close']; dxy_h = dxy_sync['high']; dxy_l = dxy_sync['low']
else:
    dxy_c = df['close'] * 0 + 104.0; dxy_h = dxy_c; dxy_l = dxy_c

df['DXY_Return_1'] = dxy_c.pct_change(1).fillna(0)
df['DXY_Return_3'] = dxy_c.pct_change(3).fillna(0)
df['DXY_Trend'] = (dxy_c > dxy_c.rolling(20, min_periods=1).mean()).astype(int)
df['XAU_DXY_Ratio'] = df['close'] / (dxy_c + 1e-6)
df['XAU_DXY_Ratio_Return'] = df['XAU_DXY_Ratio'].pct_change(3).fillna(0)

dxy_swing_high = dxy_h.shift(1).rolling(20, min_periods=1).max()
dxy_swing_low  = dxy_l.shift(1).rolling(20, min_periods=1).min()
df['DXY_Dist_Resistance'] = (dxy_swing_high - dxy_c) / dxy_c
df['DXY_Dist_Support']    = (dxy_c - dxy_swing_low) / dxy_c
df['DXY_At_Supply_POI']   = (df['DXY_Dist_Resistance'] <= 0.0010).astype(int)
df['DXY_At_Demand_POI']   = (df['DXY_Dist_Support'] <= 0.0010).astype(int)

dxy_delta = dxy_c.diff()
dxy_gain  = (dxy_delta.where(dxy_delta > 0, 0)).rolling(14, min_periods=1).mean()
dxy_loss  = (-dxy_delta.where(dxy_delta < 0, 0)).rolling(14, min_periods=1).mean()
df['DXY_RSI_14'] = 100 - (100 / (1 + (dxy_gain / (dxy_loss + 1e-6))))

df['DXY_BOS_Bull'] = (dxy_c > dxy_swing_high).astype(int)
df['DXY_BOS_Bear'] = (dxy_c < dxy_swing_low).astype(int)

xau_ll = df['low'] < df['low'].shift(1).rolling(10, min_periods=1).min()
dxy_fail_hh = dxy_h <= dxy_h.shift(1).rolling(10, min_periods=1).max()
df['SMT_Divergence_Bull'] = (xau_ll & dxy_fail_hh).astype(int)

xau_hh = df['high'] > df['high'].shift(1).rolling(10, min_periods=1).max()
dxy_fail_ll = dxy_l >= dxy_l.shift(1).rolling(10, min_periods=1).min()
df['SMT_Divergence_Bear'] = (xau_hh & dxy_fail_ll).astype(int)

day_of_month = df.index.day
weekday = df.index.weekday
df['Is_NFP_Week']  = ((day_of_month <= 7) & (weekday == 4)).astype(int)
df['Is_CPI_Day']   = ((day_of_month >= 10) & (day_of_month <= 15)).astype(int)
df['Is_FOMC_Week'] = ((day_of_month >= 15) & (day_of_month <= 22) & (weekday == 2)).astype(int)

# MTF H1 & H4 Baseline (Shift 1 = Bebas Leakage)
h1_close = df_h1['close'].shift(1)
df_h1_loc = df_h1.copy()
df_h1_loc['EMA_50_H1']  = h1_close.ewm(span=50, adjust=False).mean()
df_h1_loc['EMA_200_H1'] = h1_close.ewm(span=200, adjust=False).mean()
df_h1_loc['Trend_H1_Bull']   = (h1_close > df_h1_loc['EMA_50_H1']).astype(int)
df_h1_loc['Trend_H1_Strong'] = (df_h1_loc['EMA_50_H1'] > df_h1_loc['EMA_200_H1']).astype(int)
df_h1_loc['H1_Dist_EMA50']   = (h1_close - df_h1_loc['EMA_50_H1']) / (h1_close + 1e-9)

h4_close = df_h4['close'].shift(1)
df_h4_loc = df_h4.copy()
df_h4_loc['EMA_50_H4']  = h4_close.ewm(span=50, adjust=False).mean()
df_h4_loc['EMA_200_H4'] = h4_close.ewm(span=200, adjust=False).mean()
df_h4_loc['Trend_H4_Bull']   = (h4_close > df_h4_loc['EMA_50_H4']).astype(int)
df_h4_loc['Trend_H4_Strong'] = (df_h4_loc['EMA_50_H4'] > df_h4_loc['EMA_200_H4']).astype(int)
df_h4_loc['H4_Dist_EMA50']   = (h4_close - df_h4_loc['EMA_50_H4']) / (h4_close + 1e-9)

for c in ['Trend_H1_Bull', 'Trend_H1_Strong', 'H1_Dist_EMA50']:
    df[c] = df_h1_loc[c].reindex(df.index, method='ffill').fillna(0)
for c in ['Trend_H4_Bull', 'Trend_H4_Strong', 'H4_Dist_EMA50']:
    df[c] = df_h4_loc[c].reindex(df.index, method='ffill').fillna(0)

# Candlestick Dynamics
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

# PRO 12 Fitur Tambahan
rsi_low  = df['RSI_14'].rolling(14, min_periods=1).min()
rsi_high = df['RSI_14'].rolling(14, min_periods=1).max()
stoch_rsi = (df['RSI_14'] - rsi_low) / (rsi_high - rsi_low + 1e-6)
df['Stoch_RSI_K'] = stoch_rsi.rolling(3, min_periods=1).mean() * 100.0
df['Stoch_RSI_D'] = df['Stoch_RSI_K'].rolling(3, min_periods=1).mean()
df['Stoch_RSI_Overbought'] = (df['Stoch_RSI_K'] >= 80.0).astype(int)
df['Stoch_RSI_Oversold']   = (df['Stoch_RSI_K'] <= 20.0).astype(int)
df['Stoch_RSI_Cross_Bear'] = ((df['Stoch_RSI_K'].shift(1) >= df['Stoch_RSI_D'].shift(1)) & (df['Stoch_RSI_K'] < df['Stoch_RSI_D']) & (df['Stoch_RSI_K'] >= 70.0)).astype(int)
df['Stoch_RSI_Cross_Bull'] = ((df['Stoch_RSI_K'].shift(1) <= df['Stoch_RSI_D'].shift(1)) & (df['Stoch_RSI_K'] > df['Stoch_RSI_D']) & (df['Stoch_RSI_K'] <= 30.0)).astype(int)

ret_12 = df['close'].pct_change(12)
vol_12 = ret_12.rolling(48, min_periods=1).std()
is_crash = ret_12 <= (-2.0 * vol_12)
is_pump  = ret_12 >= (2.0 * vol_12)
df['Shockwave_Crash_12'] = is_crash.rolling(12, min_periods=1).max().fillna(0).astype(int)
df['Shockwave_Pump_12']  = is_pump.rolling(12, min_periods=1).max().fillna(0).astype(int)

vol_h = df['Volume_Ratio'] >= 1.6
df['Absorption_Supply_Bear'] = (vol_h & (df['Upper_Wick_Ratio'] >= 0.25) & (df['Dist_Resistance'] <= 0.0020)).astype(int)
df['Absorption_Demand_Bull'] = (vol_h & (df['Lower_Wick_Ratio'] >= 0.25) & (df['Dist_Support'] <= 0.0020)).astype(int)
df['Rejection_Resist_Index'] = df['Upper_Wick_Ratio'] * (1.0 / (df['Dist_Resistance'] + 1e-4))
df['Rejection_Support_Index'] = df['Lower_Wick_Ratio'] * (1.0 / (df['Dist_Support'] + 1e-4))

# -----------------------------------------------------------------------------
# 2. FITUR ENHANCEMENT: H1 CAUSAL RESPONSIVENESS (100% BEBAS LEAKAGE)
# -----------------------------------------------------------------------------
print("🚀 Menghitung Fitur Tambahan Causal H1 Responsiveness (Zero-Leakage)...")
# WAJIB shift(1) pada H1 agar hanya membaca lilin H1 yang SUDAH TERTUTUP SEMPURNA!
h1_c_prev = df_h1['close'].shift(1)
h1_o_prev = df_h1['open'].shift(1)
df_h1_loc['H1_Bar_Return'] = (h1_c_prev - h1_o_prev) / (h1_o_prev + 1e-9)

ema9_h1 = h1_c_prev.ewm(span=9, adjust=False).mean()
df_h1_loc['H1_Dist_EMA9'] = (h1_c_prev - ema9_h1) / (h1_c_prev + 1e-9)

is_bear_h1 = (h1_c_prev < h1_o_prev).astype(int)
is_bull_h1 = (h1_c_prev > h1_o_prev).astype(int)
df_h1_loc['Consecutive_Bear_H1'] = is_bear_h1.groupby((is_bear_h1 != is_bear_h1.shift()).cumsum()).cumsum()
df_h1_loc['Consecutive_Bull_H1'] = is_bull_h1.groupby((is_bull_h1 != is_bull_h1.shift()).cumsum()).cumsum()

# Reindex ke M15 ffill (Kausal murni)
for c in ['H1_Bar_Return', 'H1_Dist_EMA9', 'Consecutive_Bear_H1', 'Consecutive_Bull_H1']:
    df[c] = df_h1_loc[c].reindex(df.index, method='ffill').fillna(0)

# DAFTAR FITUR
FEATURES_65 = [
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

NEW_H1_FEATS = ['H1_Bar_Return', 'H1_Dist_EMA9', 'Consecutive_Bear_H1', 'Consecutive_Bull_H1']
FEATURES_69_ENHANCED = FEATURES_65 + NEW_H1_FEATS

FEATURES_77 = FEATURES_65 + [
    'Rejection_Resist_Index', 'Rejection_Support_Index',
    'Stoch_RSI_K', 'Stoch_RSI_D',
    'Stoch_RSI_Overbought', 'Stoch_RSI_Oversold',
    'Stoch_RSI_Cross_Bear', 'Stoch_RSI_Cross_Bull',
    'Shockwave_Crash_12', 'Shockwave_Pump_12',
    'Absorption_Supply_Bear', 'Absorption_Demand_Bull'
]
FEATURES_81_ENHANCED = FEATURES_77 + NEW_H1_FEATS

print(f"Fitur: Baseline Skripsi={len(FEATURES_65)}, Enhanced Skripsi={len(FEATURES_69_ENHANCED)} | Baseline PRO={len(FEATURES_77)}, Enhanced PRO={len(FEATURES_81_ENHANCED)}")

# TARGET DAN DATASET SPLIT CHRONOLOGICAL BEBAS LEAKAGE
df['Target_Dir'] = (df['close'].shift(-5) > df['close']).astype(int)
df_clean = df.dropna(subset=FEATURES_81_ENHANCED + ['Target_Dir']).copy()

test_len = 5000
train_df = df_clean.iloc[:-test_len].copy()
test_df  = df_clean.iloc[-test_len:].copy()

print(f"📊 Dataset Split Identik: Train = {len(train_df):,} lilin | Test OOS = {len(test_df):,} lilin ({test_df.index[0]} s/d {test_df.index[-1]})")

# -----------------------------------------------------------------------------
# 3. LATIH MODEL ENHANCED (Dengan Bobot Seimbang / Class Balanced)
# -----------------------------------------------------------------------------
print("\n🧠 Melatih Model Skripsi Enhanced (69 Fitur) & Model PRO Enhanced (81 Fitur)...")

# Model Skripsi Enhanced
clf_skripsi_enh = LGBMClassifier(
    n_estimators=400,
    learning_rate=0.02,
    num_leaves=31,
    subsample=0.8,
    colsample_bytree=0.8,
    class_weight='balanced',
    random_state=42,
    verbose=-1
)
clf_skripsi_enh.fit(train_df[FEATURES_69_ENHANCED].values, train_df['Target_Dir'].values)

# Model PRO Enhanced
clf_pro_enh = LGBMClassifier(
    n_estimators=650,
    learning_rate=0.018,
    max_depth=5,
    num_leaves=24,
    min_child_samples=40,
    subsample=0.80,
    colsample_bytree=0.75,
    reg_alpha=0.2,
    reg_lambda=1.2,
    class_weight='balanced',
    random_state=42,
    verbose=-1
)
clf_pro_enh.fit(train_df[FEATURES_81_ENHANCED].values, train_df['Target_Dir'].values)

# Load Model Baseline yang sedang aktif berjalan
model_skripsi_base = joblib.load(os.path.join(BASE_DIR, "model_m15_zone_integrated_50.pkl"))
model_pro_base = joblib.load(os.path.join(BASE_DIR, "model_m15_pro_77_features.pkl"))

# Precompute Probabilitas untuk Seluruh 4 Model pada Dataset Test OOS
p_skripsi_base = model_skripsi_base.predict_proba(test_df[FEATURES_65].values)
p_skripsi_enh  = clf_skripsi_enh.predict_proba(test_df[FEATURES_69_ENHANCED].values)
p_pro_base     = model_pro_base.predict_proba(test_df[FEATURES_77].values)
p_pro_enh      = clf_pro_enh.predict_proba(test_df[FEATURES_81_ENHANCED].values)

test_df['p_up_sk_base'] = p_skripsi_base[:, 1] * 100.0
test_df['p_dn_sk_base'] = p_skripsi_base[:, 0] * 100.0

test_df['p_up_sk_enh']  = p_skripsi_enh[:, 1] * 100.0
test_df['p_dn_sk_enh']  = p_skripsi_enh[:, 0] * 100.0

test_df['p_up_pr_base'] = p_pro_base[:, 1] * 100.0
test_df['p_dn_pr_base'] = p_pro_base[:, 0] * 100.0

test_df['p_up_pr_enh']  = p_pro_enh[:, 1] * 100.0
test_df['p_dn_pr_enh']  = p_pro_enh[:, 0] * 100.0

# -----------------------------------------------------------------------------
# 4. SIMULASI FINANSIAL BAR-BY-BAR IDENTIK & REALISTIS
# -----------------------------------------------------------------------------
SPREAD_SLIPPAGE = 0.30

def run_simulation(strategy_name, mode="skripsi_base"):
    balance = 500.00
    equity_curve = [500.00]
    trades = []
    active_pos = None
    bb_median = test_df['BB_Bandwidth'].median()

    for i in range(len(test_df) - 1):
        row = test_df.iloc[i]
        next_row = test_df.iloc[i+1]
        c_price = row['close']
        h_price = next_row['high']
        l_price = next_row['low']

        # KELOLA POSISI AKTIF
        if active_pos is not None:
            active_pos['bars_held'] += 1
            pos_type = active_pos['type']
            entry_p = active_pos['entry_price']
            sl_p = active_pos['sl']
            tp_p = active_pos['tp']
            cfg = active_pos['cfg']

            cur_float = (h_price - entry_p)*1.0 - SPREAD_SLIPPAGE if pos_type == 'BUY' else (entry_p - l_price)*1.0 - SPREAD_SLIPPAGE
            if cur_float > active_pos['peak_float']:
                active_pos['peak_float'] = cur_float

            if cfg == 'skripsi':
                if active_pos['peak_float'] >= 2.50:
                    bep_sl = entry_p + 0.20 if pos_type == 'BUY' else entry_p - 0.20
                    sl_p = max(sl_p, bep_sl) if pos_type == 'BUY' else min(sl_p, bep_sl)
                if active_pos['peak_float'] >= 4.50:
                    t2_sl = entry_p + 2.00 if pos_type == 'BUY' else entry_p - 2.00
                    sl_p = max(sl_p, t2_sl) if pos_type == 'BUY' else min(sl_p, t2_sl)
                if active_pos['peak_float'] >= 7.00:
                    t3_sl = entry_p + 4.50 if pos_type == 'BUY' else entry_p - 4.50
                    sl_p = max(sl_p, t3_sl) if pos_type == 'BUY' else min(sl_p, t3_sl)
            elif cfg == 'pro':
                if active_pos['peak_float'] >= 2.20:
                    bep_sl = entry_p + 0.30 if pos_type == 'BUY' else entry_p - 0.30
                    sl_p = max(sl_p, bep_sl) if pos_type == 'BUY' else min(sl_p, bep_sl)
                if active_pos['peak_float'] >= 5.50:
                    t2_sl = entry_p + 3.00 if pos_type == 'BUY' else entry_p - 3.00
                    sl_p = max(sl_p, t2_sl) if pos_type == 'BUY' else min(sl_p, t2_sl)

            active_pos['sl'] = sl_p

            closed = False
            pnl = 0.0
            reason = ""

            if pos_type == 'BUY':
                if h_price >= tp_p:
                    closed = True; pnl = (tp_p - entry_p)*1.0 - SPREAD_SLIPPAGE; reason = "HIT_TP"
                elif l_price <= sl_p:
                    closed = True; pnl = (sl_p - entry_p)*1.0 - SPREAD_SLIPPAGE; reason = "HIT_SL"
            else:
                if l_price <= tp_p:
                    closed = True; pnl = (entry_p - tp_p)*1.0 - SPREAD_SLIPPAGE; reason = "HIT_TP"
                elif h_price >= sl_p:
                    closed = True; pnl = (entry_p - sl_p)*1.0 - SPREAD_SLIPPAGE; reason = "HIT_SL"

            if not closed and active_pos['bars_held'] >= 5:
                closed = True
                exit_p = next_row['close']
                pnl = (exit_p - entry_p)*1.0 - SPREAD_SLIPPAGE if pos_type == 'BUY' else (entry_p - exit_p)*1.0 - SPREAD_SLIPPAGE
                reason = "HORIZON_75M"

            if closed:
                balance += pnl
                equity_curve.append(balance)
                status = "WIN" if pnl > 0.25 else ("BEP" if pnl >= 0.0 else "LOSS")
                trades.append({
                    "pnl": pnl, "status": status, "reason": reason, "type": pos_type, "cfg": cfg
                })
                active_pos = None
                continue

        # LOGIKA SELEKSI ENTRY
        if active_pos is None:
            selected_action = None
            selected_cfg = None
            tp_dist = 8.50
            sl_dist = 6.50

            if mode == 'skripsi_base':
                selected_cfg = 'skripsi'
                pu = row['p_up_sk_base']; pd_ = row['p_dn_sk_base']
                if pu >= 60.0 and pu > pd_:
                    selected_action = 'BUY'; tp_dist = 11.00 if pu >= 65.0 else 8.50; sl_dist = 6.50
                elif pd_ >= 60.0 and pd_ > pu:
                    selected_action = 'SELL'; tp_dist = 11.00 if pd_ >= 65.0 else 8.50; sl_dist = 6.50

            elif mode == 'skripsi_enh':
                selected_cfg = 'skripsi'
                pu = row['p_up_sk_enh']; pd_ = row['p_dn_sk_enh']
                if pu >= 60.0 and pu > pd_:
                    selected_action = 'BUY'; tp_dist = 11.00 if pu >= 65.0 else 8.50; sl_dist = 6.50
                elif pd_ >= 60.0 and pd_ > pu:
                    selected_action = 'SELL'; tp_dist = 11.00 if pd_ >= 65.0 else 8.50; sl_dist = 6.50

            elif mode == 'pro_base':
                selected_cfg = 'pro'
                pu = row['p_up_pr_base']; pd_ = row['p_dn_pr_base']
                if pu >= 60.0 and pu > pd_:
                    selected_action = 'BUY'; tp_dist = 12.50 if pu >= 65.0 else 9.50; sl_dist = 5.00
                elif pd_ >= 60.0 and pd_ > pu:
                    selected_action = 'SELL'; tp_dist = 12.50 if pd_ >= 65.0 else 9.50; sl_dist = 5.00

            elif mode == 'pro_enh':
                selected_cfg = 'pro'
                pu = row['p_up_pr_enh']; pd_ = row['p_dn_pr_enh']
                if pu >= 60.0 and pu > pd_:
                    selected_action = 'BUY'; tp_dist = 12.50 if pu >= 65.0 else 9.50; sl_dist = 5.00
                elif pd_ >= 60.0 and pd_ > pu:
                    selected_action = 'SELL'; tp_dist = 12.50 if pd_ >= 65.0 else 9.50; sl_dist = 5.00

            elif mode == 'dual_v6_base':
                adx = row['ADX_14']; bb_w = row['BB_Bandwidth']; stoch_k = row['Stoch_RSI_K']
                is_trending = (adx >= 25.0) and (bb_w >= bb_median)
                is_reversal = (adx < 20.0) or (stoch_k >= 80.0) or (stoch_k <= 20.0)

                if is_trending:
                    pu = row['p_up_sk_base']; pd_ = row['p_dn_sk_base']; selected_cfg = 'skripsi'
                    if pu >= 60.0 and pu > pd_: selected_action = 'BUY'; tp_dist = 11.0 if pu >= 65.0 else 8.50; sl_dist = 6.50
                    elif pd_ >= 60.0 and pd_ > pu: selected_action = 'SELL'; tp_dist = 11.0 if pd_ >= 65.0 else 8.50; sl_dist = 6.50
                elif is_reversal:
                    pu = row['p_up_pr_base']; pd_ = row['p_dn_pr_base']; selected_cfg = 'pro'
                    if pu >= 60.0 and pu > pd_: selected_action = 'BUY'; tp_dist = 12.5 if pu >= 65.0 else 9.50; sl_dist = 5.00
                    elif pd_ >= 60.0 and pd_ > pu: selected_action = 'SELL'; tp_dist = 12.5 if pd_ >= 65.0 else 9.50; sl_dist = 5.00
                else:
                    pu_sk = row['p_up_sk_base']; pd_sk = row['p_dn_sk_base']
                    pu_pr = row['p_up_pr_base']; pd_pr = row['p_dn_pr_base']
                    max_sk = max(pu_sk, pd_sk); max_pr = max(pu_pr, pd_pr)
                    if max_pr >= 68.0 and max_pr >= max_sk:
                        selected_cfg = 'pro'; selected_action = 'BUY' if pu_pr > pd_pr else 'SELL'; tp_dist = 12.50; sl_dist = 5.00
                    elif max_sk >= 68.0:
                        selected_cfg = 'skripsi'; selected_action = 'BUY' if pu_sk > pd_sk else 'SELL'; tp_dist = 11.00; sl_dist = 6.50

            elif mode == 'dual_v6_enh':
                adx = row['ADX_14']; bb_w = row['BB_Bandwidth']; stoch_k = row['Stoch_RSI_K']
                is_trending = (adx >= 25.0) and (bb_w >= bb_median)
                is_reversal = (adx < 20.0) or (stoch_k >= 80.0) or (stoch_k <= 20.0)

                if is_trending:
                    pu = row['p_up_sk_enh']; pd_ = row['p_dn_sk_enh']; selected_cfg = 'skripsi'
                    if pu >= 60.0 and pu > pd_: selected_action = 'BUY'; tp_dist = 11.0 if pu >= 65.0 else 8.50; sl_dist = 6.50
                    elif pd_ >= 60.0 and pd_ > pu: selected_action = 'SELL'; tp_dist = 11.0 if pd_ >= 65.0 else 8.50; sl_dist = 6.50
                elif is_reversal:
                    pu = row['p_up_pr_enh']; pd_ = row['p_dn_pr_enh']; selected_cfg = 'pro'
                    if pu >= 60.0 and pu > pd_: selected_action = 'BUY'; tp_dist = 12.5 if pu >= 65.0 else 9.50; sl_dist = 5.00
                    elif pd_ >= 60.0 and pd_ > pu: selected_action = 'SELL'; tp_dist = 12.5 if pd_ >= 65.0 else 9.50; sl_dist = 5.00
                else:
                    pu_sk = row['p_up_sk_enh']; pd_sk = row['p_dn_sk_enh']
                    pu_pr = row['p_up_pr_enh']; pd_pr = row['p_dn_pr_enh']
                    max_sk = max(pu_sk, pd_sk); max_pr = max(pu_pr, pd_pr)
                    if max_pr >= 68.0 and max_pr >= max_sk:
                        selected_cfg = 'pro'; selected_action = 'BUY' if pu_pr > pd_pr else 'SELL'; tp_dist = 12.50; sl_dist = 5.00
                    elif max_sk >= 68.0:
                        selected_cfg = 'skripsi'; selected_action = 'BUY' if pu_sk > pd_sk else 'SELL'; tp_dist = 11.00; sl_dist = 6.50

            if selected_action is not None:
                entry_price = next_row['open']
                sl_price = entry_price - sl_dist if selected_action == 'BUY' else entry_price + sl_dist
                tp_price = entry_price + tp_dist if selected_action == 'BUY' else entry_price - tp_dist
                active_pos = {
                    "type": selected_action,
                    "entry_price": entry_price,
                    "sl": sl_price,
                    "tp": tp_price,
                    "cfg": selected_cfg,
                    "bars_held": 0,
                    "peak_float": -SPREAD_SLIPPAGE
                }

    df_t = pd.DataFrame(trades)
    if len(df_t) == 0:
        return {"name": strategy_name, "net_profit": 0, "total_trades": 0, "wr_murni": 0, "profit_factor": 0, "max_dd_usd": 0, "buy_count": 0, "sell_count": 0}

    wins = df_t[df_t['pnl'] > 0.25]
    beps = df_t[(df_t['pnl'] >= 0.0) & (df_t['pnl'] <= 0.25)]
    losses = df_t[df_t['pnl'] < 0.0]
    decided = len(wins) + len(losses)
    wr_murni = round(len(wins) / decided * 100.0, 2) if decided > 0 else 0.0
    total_profit = round(float(df_t['pnl'].sum()), 2)
    gw = float(wins['pnl'].sum() + beps['pnl'].sum())
    gl = abs(float(losses['pnl'].sum()))
    pf = round(gw / gl, 2) if gl > 0 else 99.0

    eq_arr = np.array(equity_curve)
    peak_arr = np.maximum.accumulate(eq_arr)
    dd_arr = peak_arr - eq_arr
    max_dd = round(float(dd_arr.max()), 2)

    buy_cnt = len(df_t[df_t['type'] == 'BUY'])
    sell_cnt = len(df_t[df_t['type'] == 'SELL'])

    return {
        "name": strategy_name,
        "net_profit": total_profit,
        "roc_pct": round(total_profit / 500.0 * 100.0, 2),
        "total_trades": len(df_t),
        "wins": len(wins),
        "beps": len(beps),
        "losses": len(losses),
        "wr_murni": wr_murni,
        "profit_factor": pf,
        "max_dd_usd": max_dd,
        "buy_count": buy_cnt,
        "sell_count": sell_cnt,
        "buy_ratio": round(buy_cnt / len(df_t) * 100.0, 1),
        "sell_ratio": round(sell_cnt / len(df_t) * 100.0, 1)
    }

# JALANKAN KEENAM SIMULASI
print("\n🚀 Menjalankan simulasi komparasi 6 model...")
r1 = run_simulation("1. Skripsi 65F Berjalan (Status Quo)", mode='skripsi_base')
r2 = run_simulation("2. Skripsi 69F Enhanced (H1 Causal Balanced)", mode='skripsi_enh')
r3 = run_simulation("3. PRO 77F Berjalan (Status Quo)", mode='pro_base')
r4 = run_simulation("4. PRO 81F Enhanced (H1 Causal Balanced)", mode='pro_enh')
r5 = run_simulation("5. Dual-Engine V6.0 Berjalan (Status Quo)", mode='dual_v6_base')
r6 = run_simulation("6. Dual-Engine V6.0 Enhanced (H1 Causal Balanced)", mode='dual_v6_enh')

results = [r1, r2, r3, r4, r5, r6]
df_res = pd.DataFrame(results)

print("\n" + "="*115)
print("🏆 TABEL HASIL AUDIT KOMPARASI: MODEL BERJALAN VS MODEL ENHANCED (RENTANG 5.000 CANDLE OOS)")
print("="*115)
for r in results:
    pnl_s = f"{'+$' if r['net_profit'] >= 0 else '-$'}{abs(r['net_profit']):.2f}"
    print(f"▶ {r['name']:<50} | PnL: {pnl_s:>9} | WR: {r['wr_murni']:>6.2f}% | PF: {r['profit_factor']:>4.2f} | MaxDD: ${r['max_dd_usd']:>6.2f} | Trades: {r['total_trades']:>4} (BUY: {r['buy_count']} [{r['buy_ratio']}%] / SELL: {r['sell_count']} [{r['sell_ratio']}%])")
print("="*115)

out_path = os.path.join(BASE_DIR, "03_DATA_DAN_HASIL_EVALUASI", "Hasil_Komparasi_Model_Berjalan_vs_Enhanced_H1_Causal.csv")
df_res.to_csv(out_path, index=False)
print(f"💾 File hasil tersimpan di: {out_path}")
