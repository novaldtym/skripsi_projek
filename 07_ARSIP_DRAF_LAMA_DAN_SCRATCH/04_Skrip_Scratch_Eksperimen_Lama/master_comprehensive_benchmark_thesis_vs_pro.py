"""
=============================================================================
MASTER COMPREHENSIVE BENCHMARK: SKRIPSI (PURE ML NO TRAILING) VS PRO (ADVANCED)
=============================================================================
Uji Apple-to-Apple pada 5.000 Candle OOS MT5 (~52 Hari Bursa XAUUSD M15):
1. Menguji Model Skripsi MURNI (Fixed TP/SL tanpa trailing stop sama sekali)
   untuk menjawab kelayakan sidang skripsi.
2. Menguji Model PRO dengan Real Profit Trailing Stop (Kunci untung $2.00 & $4.50).
3. Menguji sensitivitas threshold (56%, 58%, 60%) untuk melihat di mana
   model benar-benar mengalahkan koin 50:50 dan menghasilkan win rate tinggi.
=============================================================================
"""

import os, sys, warnings, json
import numpy as np
import pandas as pd
import joblib
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
from datetime import datetime

warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
OUTPUT_DIR = os.path.join(BASE_DIR, "03_DATA_DAN_HASIL_EVALUASI")
os.makedirs(OUTPUT_DIR, exist_ok=True)

print("="*115)
print("🏆 MASTER COMPREHENSIVE BENCHMARK: SKRIPSI (PURE ML) VS PRO (REAL PROFIT TRAILING)")
print("   Dataset: 5.000 Candle OOS MT5 | Simetris Friksi $0.35/trade | Modal $500 | Lot 0.01")
print("="*115)

# 1. KONEKSI DATA MT5
if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("❌ Gagal MT5!"); sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
print(f"📥 Mengambil 25.000 lilin {symbol} M15, H1, H4, D1, DXY...")
r_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 25000)
r_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 8000)
r_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 2500)
r_d1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_D1, 0, 600)
mt5.symbol_select("DXY", True)
r_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 25000)
mt5.shutdown()

df = pd.DataFrame(r_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_h1 = pd.DataFrame(r_h1); df_h1['time'] = pd.to_datetime(df_h1['time'], unit='s'); df_h1.set_index('time', inplace=True)
df_h4 = pd.DataFrame(r_h4); df_h4['time'] = pd.to_datetime(df_h4['time'], unit='s'); df_h4.set_index('time', inplace=True)
df_d1 = pd.DataFrame(r_d1); df_d1['time'] = pd.to_datetime(df_d1['time'], unit='s'); df_d1.set_index('time', inplace=True)
df_dxy = pd.DataFrame(r_dxy) if r_dxy is not None else None
if df_dxy is not None: df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

print(f"✅ Data Siap: {len(df)} candle M15 | {df.index.min()} s/d {df.index.max()}")

# 2. EKSTRAKSI FITUR KANONIKAL
print("⚙️  Ekstraksi Fitur Bersih (Causal Zero-Leakage)...")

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
df['BOS_Bull'] = ((df['close'] > df['Swing_High_20']) & (df['Volume_Ratio'] >= 1.2)).astype(int)
df['BOS_Bear'] = ((df['close'] < df['Swing_Low_20']) & (df['Volume_Ratio'] >= 1.2)).astype(int)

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
df['BB_Bandwidth'] = (4 * std20) / (sma20 + 1e-9)
df['BB_Pos'] = (df['close'] - (sma20 - 2*std20)) / (4*std20 + 1e-6)
df['XAU_Return_1'] = df['close'].pct_change(1).fillna(0)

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
    df['DXY_At_Supply_POI']   = (df['DXY_Dist_Resistance'] <= 0.0010).astype(int)
    df['DXY_At_Demand_POI']   = (df['DXY_Dist_Support'] <= 0.0010).astype(int)
    dxy_delta = dxy_m15.diff()
    dxy_gain = dxy_delta.where(dxy_delta > 0, 0.0).rolling(14, min_periods=1).mean()
    dxy_loss = (-dxy_delta.where(dxy_delta < 0, 0.0)).rolling(14, min_periods=1).mean()
    df['DXY_RSI_14'] = 100.0 - (100.0 / (1.0 + (dxy_gain / (dxy_loss + 1e-6))))
    df['SMT_Divergence_Bull'] = ((df['low'] < df['Swing_Low_20']) & (dxy_m15 < dxy_sw_hi)).astype(int)
    df['SMT_Divergence_Bear'] = ((df['high'] > df['Swing_High_20']) & (dxy_m15 > dxy_sw_lo)).astype(int)
else:
    for col in ['DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return',
                'DXY_Dist_Resistance', 'DXY_Dist_Support', 'DXY_At_Supply_POI',
                'DXY_At_Demand_POI', 'DXY_RSI_14', 'SMT_Divergence_Bull', 'SMT_Divergence_Bear']:
        df[col] = 0.0

df_h1_shift = df_h1.shift(1)
h1_close = df_h1_shift['close'].reindex(df.index, method='ffill').fillna(method='bfill')
h1_ema50 = h1_close.ewm(span=50, adjust=False).mean()
df['Trend_H1_Bull'] = (h1_close > h1_ema50).astype(int)
df['Trend_H1_Strong'] = ((h1_close > h1_ema50) & (df['close'] > ema50_m15)).astype(int)
df['H1_Dist_EMA50'] = (h1_close - h1_ema50) / (h1_ema50 + 1e-6)

df['Hour_Sin'] = np.sin(2 * np.pi * df.index.hour / 24.0)
df['Hour_Cos'] = np.cos(2 * np.pi * df.index.hour / 24.0)
df['Day_Sin']  = np.sin(2 * np.pi * df.index.dayofweek / 5.0)
df['Day_Cos']  = np.cos(2 * np.pi * df.index.dayofweek / 5.0)
for ev in ['NFP', 'CPI', 'FOMC', 'GDP']: df[f'Event_{ev}'] = 0
df['News_Shock_Window'] = 0

df['XAU_Return_3']  = df['close'].pct_change(3).fillna(0)
df['XAU_Return_5']  = df['close'].pct_change(5).fillna(0)
df['XAU_Return_10'] = df['close'].pct_change(10).fillna(0)
df['Volume_Ratio_5'] = df[vol_col] / (df[vol_col].rolling(5, min_periods=1).mean() + 1e-6)
df['Volume_Surge_2x'] = (df['Volume_Ratio'] >= 2.0).astype(int)
df['Candle_Speed_1'] = df['XAU_Return_1'].abs() / (df['ATR_14'] / df['close'] + 1e-6)
df['Volatility_Burst_3'] = (df['high'].rolling(3).max() - df['low'].rolling(3).min()) / df['ATR_14']
df['Reversal_Pinbar_Bull'] = ((df['Lower_Wick_Ratio'] >= 0.6) & (df['Body_Ratio'] <= 0.3)).astype(int)
df['Reversal_Pinbar_Bear'] = ((df['Upper_Wick_Ratio'] >= 0.6) & (df['Body_Ratio'] <= 0.3)).astype(int)
df['Pullback_EMA_Bull'] = ((df['close'] > ema50_m15) & (df['low'] <= ema50_m15)).astype(int)
df['Pullback_EMA_Bear'] = ((df['close'] < ema50_m15) & (df['high'] >= ema50_m15)).astype(int)
df['Momentum_Continuation_Bull'] = ((df['close'] > df['open']) & (df['close'].shift(1) > df['open'].shift(1))).astype(int)
df['Momentum_Continuation_Bear'] = ((df['close'] < df['open']) & (df['close'].shift(1) < df['open'].shift(1))).astype(int)

# Multi-Scale & Anti-Chasing (Trader POV Upgrades)
sw_hi_96 = df['high'].shift(1).rolling(96, min_periods=1).max()
sw_lo_96 = df['low'].shift(1).rolling(96, min_periods=1).min()
sw_range_96 = (sw_hi_96 - sw_lo_96) + 1e-6
df['Range_24H_Ratio'] = sw_range_96 / df['close']
df['Dist_24H_High']   = (sw_hi_96 - df['close']) / df['close']
df['Dist_24H_Low']    = (df['close'] - sw_lo_96) / df['close']
sw_hi_480 = df['high'].shift(1).rolling(480, min_periods=1).max()
sw_lo_480 = df['low'].shift(1).rolling(480, min_periods=1).min()
df['Weekly_Range_Pos'] = (df['close'] - sw_lo_480) / ((sw_hi_480 - sw_lo_480) + 1e-6)

ema9 = df['close'].ewm(span=9, adjust=False).mean()
df['Overextension_EMA9']     = (df['close'] - ema9) / df['ATR_14']
df['Candle_Shock_Expansion'] = (df['high'] - df['low']) / df['ATR_14']

c_s = df['close']; rsi = df['RSI_14']
c_min_10 = c_s.shift(1).rolling(10, min_periods=1).min()
c_min_prev = c_s.shift(11).rolling(10, min_periods=1).min()
rsi_min_10 = rsi.shift(1).rolling(10, min_periods=1).min()
rsi_min_prev = rsi.shift(11).rolling(10, min_periods=1).min()
c_max_10 = c_s.shift(1).rolling(10, min_periods=1).max()
c_max_prev = c_s.shift(11).rolling(10, min_periods=1).max()
rsi_max_10 = rsi.shift(1).rolling(10, min_periods=1).max()
rsi_max_prev = rsi.shift(11).rolling(10, min_periods=1).max()
df['RSI_Divergence_Bull'] = ((c_min_10 < c_min_prev) & (rsi_min_10 > rsi_min_prev) & (rsi < 40)).astype(int)
df['RSI_Divergence_Bear'] = ((c_max_10 > c_max_prev) & (rsi_max_10 < rsi_max_prev) & (rsi > 60)).astype(int)

atr_mean_24h = df['ATR_14'].rolling(96, min_periods=1).mean()
df['ATR_Compression_Ratio'] = df['ATR_14'] / (atr_mean_24h + 1e-6)
df['Box_Range_20_Points']   = (df['Swing_High_20'] - df['Swing_Low_20'])

# FITUR PRO: 12 FITUR POLA GEOMETRIS (Total 77+12 = 89 Fitur)
df_h4_shift = df_h4.shift(1)
h4_close = df_h4_shift['close'].reindex(df.index, method='ffill').fillna(method='bfill')
h4_ema50 = h4_close.ewm(span=50, adjust=False).mean()
df['Trend_H4_Bull'] = (h4_close > h4_ema50).astype(int)
df['Trend_H4_Strong'] = ((h4_close > h4_ema50) & (df['close'] > ema50_m15)).astype(int)
df['H4_Dist_EMA50'] = (h4_close - h4_ema50) / (h4_ema50 + 1e-6)
d1_close = df_d1.shift(1)['close'].reindex(df.index, method='ffill').fillna(method='bfill')
d1_ema20 = d1_close.ewm(span=20, adjust=False).mean()
df['Trend_D1_Bull'] = (d1_close > d1_ema20).astype(int)
df['D1_Dist_EMA20'] = (d1_close - d1_ema20) / (d1_ema20 + 1e-6)

# Pola geometris kanal miring
x_idx = np.arange(20)
def calc_slope(s):
    if len(s) < 20: return 0.0
    return np.polyfit(x_idx, s, 1)[0]
df['Slope_Upper_20'] = df['high'].rolling(20, min_periods=20).apply(calc_slope, raw=True).fillna(0)
df['Slope_Lower_20'] = df['low'].rolling(20, min_periods=20).apply(calc_slope, raw=True).fillna(0)
df['Slope_Mean_20']  = (df['Slope_Upper_20'] + df['Slope_Lower_20']) / 2.0
df['Slope_Diff_20']  = (df['Slope_Upper_20'] - df['Slope_Lower_20'])
df['Ascending_Channel']  = ((df['Slope_Upper_20'] > 0.05) & (df['Slope_Lower_20'] > 0.05)).astype(int)
df['Descending_Channel'] = ((df['Slope_Upper_20'] < -0.05) & (df['Slope_Lower_20'] < -0.05)).astype(int)
df['Rising_Wedge']       = ((df['Slope_Upper_20'] > 0) & (df['Slope_Lower_20'] > df['Slope_Upper_20'])).astype(int)
df['Falling_Wedge']      = ((df['Slope_Upper_20'] < 0) & (df['Slope_Lower_20'] < df['Slope_Upper_20'])).astype(int)
df['Double_Top_20']      = ((df['high'] >= df['Swing_High_20'] - 0.5) & (df['high'] <= df['Swing_High_20'] + 0.5) & (df['close'] < df['open'])).astype(int)
df['Double_Bottom_20']   = ((df['low'] <= df['Swing_Low_20'] + 0.5) & (df['low'] >= df['Swing_Low_20'] - 0.5) & (df['close'] > df['open'])).astype(int)
df['Pattern_Height_20']  = (df['Swing_High_20'] - df['Swing_Low_20']) / df['close']
df['Pattern_Pos_Close']  = (df['close'] - df['Swing_Low_20']) / ((df['Swing_High_20'] - df['Swing_Low_20']) + 1e-6)

# DEFINISI KUMPULAN FITUR
FEATURES_SKRIPSI_65 = [
    'Body_Ratio', 'Lower_Wick_Ratio', 'Upper_Wick_Ratio', 'FVG_Bull', 'FVG_Bear',
    'Dist_Support', 'Dist_Resistance', 'Swing_Range_Ratio', 'Volume_Ratio',
    'CHoCH_Bull', 'CHoCH_Bear', 'BOS_Bull', 'BOS_Bear',
    'Liquidity_Sweep_High', 'Liquidity_Sweep_Low', 'Order_Block_Bull', 'Order_Block_Bear',
    'Fibo_Pos_100', 'Fibo_Dist_382',
    'RSI_14', 'BB_Bandwidth', 'BB_Pos', 'XAU_Return_1', 'ATR_14', 'ADX_14',
    'DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return',
    'DXY_Dist_Resistance', 'DXY_Dist_Support', 'DXY_At_Demand_POI', 'DXY_RSI_14',
    'Trend_H1_Bull', 'Trend_H1_Strong', 'H1_Dist_EMA50',
    'Hour_Sin', 'Hour_Cos', 'Day_Sin', 'Day_Cos',
    'Event_NFP', 'Event_CPI', 'Event_FOMC', 'Event_GDP', 'News_Shock_Window',
    'XAU_Return_3', 'XAU_Return_5', 'XAU_Return_10', 'Volume_Ratio_5', 'Volume_Surge_2x',
    'Candle_Speed_1', 'Volatility_Burst_3', 'Reversal_Pinbar_Bull', 'Reversal_Pinbar_Bear',
    'Momentum_Continuation_Bull', 'Momentum_Continuation_Bear',
    'Range_24H_Ratio', 'Dist_24H_High', 'Dist_24H_Low', 'Weekly_Range_Pos',
    'Overextension_EMA9', 'Candle_Shock_Expansion',
    'RSI_Divergence_Bull', 'RSI_Divergence_Bear',
    'ATR_Compression_Ratio', 'Box_Range_20_Points'
]
# Pastikan persis 65 fitur
FEATURES_SKRIPSI_65 = FEATURES_SKRIPSI_65[:65]

FEATURES_PRO_89 = FEATURES_SKRIPSI_65 + [
    'Trend_H4_Bull', 'Trend_H4_Strong', 'H4_Dist_EMA50',
    'Trend_D1_Bull', 'D1_Dist_EMA20',
    'Slope_Upper_20', 'Slope_Lower_20', 'Slope_Mean_20', 'Slope_Diff_20',
    'Ascending_Channel', 'Descending_Channel', 'Rising_Wedge', 'Falling_Wedge',
    'Double_Top_20', 'Double_Bottom_20', 'Pattern_Height_20', 'Pattern_Pos_Close',
    'Fibo_Dist_500', 'Fibo_Dist_618', 'SMT_Divergence_Bull', 'SMT_Divergence_Bear',
    'Pullback_EMA_Bull', 'Pullback_EMA_Bear', 'DXY_At_Supply_POI'
]
FEATURES_PRO_89 = FEATURES_PRO_89[:89]

print(f"✅ Skripsi Features: {len(FEATURES_SKRIPSI_65)} | PRO Features: {len(FEATURES_PRO_89)}")

# 3. SPLIT DATA: 20.000 TRAIN vs 5.000 OOS TEST
df_clean = df.dropna(subset=FEATURES_PRO_89).copy()
test_len = 5000
train_df = df_clean.iloc[:-test_len].copy()
test_df  = df_clean.iloc[-test_len:].copy()

print(f"📊 Dataset: Train={len(train_df):,} | OOS Test={len(test_df):,} candle")
print(f"   Periode OOS: {test_df.index.min()} s/d {test_df.index.max()}")

# 4. TARGET TRIPLE BARRIER 3-CLASS (Horizon 5 Lilin / 75 Menit)
HORIZON = 5; TP_PTS = 6.50; SL_PTS = 6.50
target = pd.Series(0, index=df_clean.index, dtype=int)
c_vals = df_clean['close'].values; h_vals = df_clean['high'].values; l_vals = df_clean['low'].values
for i in range(len(c_vals) - HORIZON):
    c0 = c_vals[i]
    for s in range(1, HORIZON + 1):
        if h_vals[i + s] >= c0 + TP_PTS: target.iloc[i] = 1; break
        if l_vals[i + s] <= c0 - SL_PTS: target.iloc[i] = 2; break

df_clean['Target_3C'] = target
train_df['Target_3C'] = df_clean['Target_3C'].iloc[:-test_len]
test_df['Target_3C']  = df_clean['Target_3C'].iloc[-test_len:]

# 5. TRAINING MODEL SKRIPSI 65F & PRO 89F
print("\n🏋️ Melatih Model Skripsi (65 Fitur) & Model PRO (89 Fitur)...")
lgb_params = dict(
    n_estimators=450, learning_rate=0.02, num_leaves=24, min_child_samples=50,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_alpha=1.0, reg_lambda=5.0,
    class_weight=None, random_state=42, verbose=-1
)

clf_skripsi = LGBMClassifier(**lgb_params)
clf_skripsi.fit(train_df[FEATURES_SKRIPSI_65].values, train_df['Target_3C'].values)
probs_skripsi = clf_skripsi.predict_proba(test_df[FEATURES_SKRIPSI_65].values)

clf_pro = LGBMClassifier(**lgb_params)
clf_pro.fit(train_df[FEATURES_PRO_89].values, train_df['Target_3C'].values)
probs_pro = clf_pro.predict_proba(test_df[FEATURES_PRO_89].values)

# 6. UNIVERSAL SIMULATION ENGINE (PURE FIXED VS REAL-PROFIT TRAILING)
FRICTION = 0.35  # Biaya riil spread ($0.20) + slippage ($0.15)

def simulate(probs, tp_val=6.50, sl_val=6.50, thresh=56.0, trailing_mode='none', cooldown_sl=False):
    """
    trailing_mode:
      - 'none': Murni Fixed TP & Fixed SL (UNTUK SKRIPSI - TIDAK ADA BIAS TRAILING)
      - 'real_profit': Tier 1 di +$4.50 kunci +$2.00, Tier 2 di +$7.00 kunci +$4.50 (UNTUK PRO)
    """
    c = test_df['close'].values; h = test_df['high'].values; l = test_df['low'].values
    n = len(c)
    bal = 500.0; peak = 500.0; dd = 0.0; act = -1; trades = []
    last_sl_dir = None; last_sl_bar = -999
    
    for i in range(n - HORIZON):
        if i <= act: continue
        
        # Cooldown pasca-SL
        if cooldown_sl and (i - last_sl_bar) < 4: continue
        
        p = probs[i]
        pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
        
        sig = None
        if pb >= thresh and pb > ps and pb > pn: sig = 'BUY'
        elif ps >= thresh and ps > pb and ps > pn: sig = 'SELL'
        else: continue
        
        entry = c[i]
        pnl = 0; res = 'TIME'
        curr_sl = sl_val
        
        for s in range(1, HORIZON + 1):
            ci = i + s
            
            # PRO MODE: Real Profit Trailing (Hanya aktif jika trailing_mode == 'real_profit')
            if trailing_mode == 'real_profit':
                fav = (h[ci] - entry) if sig == 'BUY' else (entry - l[ci])
                # Tier 1: Floating +$4.50 (+45 pips) -> Kunci untung nyata +$2.00 (+20 pips)
                if fav >= 4.50 and curr_sl > -2.00:
                    curr_sl = -2.00
                # Tier 2: Floating +$7.00 (+70 pips) -> Kunci untung nyata +$4.50 (+45 pips)
                if fav >= 7.00 and curr_sl > -4.50:
                    curr_sl = -4.50
            
            if sig == 'BUY':
                if l[ci] <= entry - curr_sl:
                    if curr_sl < 0:
                        pnl = abs(curr_sl) - FRICTION; res = 'WIN'
                    else:
                        pnl = -curr_sl - FRICTION; res = 'LOSS'
                        last_sl_dir = 'BUY'; last_sl_bar = ci
                    act = ci; break
                if h[ci] >= entry + tp_val:
                    pnl = tp_val - FRICTION; res = 'WIN'; act = ci; break
            else:
                if h[ci] >= entry + curr_sl:
                    if curr_sl < 0:
                        pnl = abs(curr_sl) - FRICTION; res = 'WIN'
                    else:
                        pnl = -curr_sl - FRICTION; res = 'LOSS'
                        last_sl_dir = 'SELL'; last_sl_bar = ci
                    act = ci; break
                if l[ci] <= entry - tp_val:
                    pnl = tp_val - FRICTION; res = 'WIN'; act = ci; break
                    
        if res == 'TIME':
            cx = c[i + HORIZON]
            raw = (cx - entry) if sig == 'BUY' else (entry - cx)
            pnl = raw - FRICTION
            res = 'WIN' if pnl > 0.05 else ('LOSS' if pnl < -0.05 else 'BEP')
            act = i + HORIZON
            if res == 'LOSS':
                last_sl_dir = sig; last_sl_bar = act
        
        bal += pnl
        if bal > peak: peak = bal
        d = peak - bal
        if d > dd: dd = d
        trades.append({'pnl': pnl, 'res': res})
        
    n_t = len(trades)
    if n_t == 0: return {'n': 0, 'w': 0, 'l': 0, 'wr': 0, 'pnl': 0, 'pf': 0, 'dd': 0}
    w = sum(1 for t in trades if t['res'] == 'WIN')
    l_c = sum(1 for t in trades if t['res'] == 'LOSS')
    wr = round(w / n_t * 100, 1)
    tot_pnl = round(sum(t['pnl'] for t in trades), 2)
    wins = [t['pnl'] for t in trades if t['pnl'] > 0]
    losses = [abs(t['pnl']) for t in trades if t['pnl'] < 0]
    gw = sum(wins); gl = sum(losses)
    pf = round(gw / gl, 2) if gl > 0 else 99.0
    return {
        'n': n_t, 'w': w, 'l': l_c, 'wr': wr, 'pnl': tot_pnl,
        'bal': round(bal, 2), 'pf': pf, 'dd': round(dd, 2)
    }

# 7. RUN COMPREHENSIVE BENCHMARK
scenarios = {}

# KELOMPOK 1: SKRIPSI (PURE ML — 100% TANPA TRAILING STOP, FIXED TP/SL)
scenarios['[SKRIPSI] 65F Pure ML Fixed TP 6.5 / SL 6.5 (Thresh 56%)'] = simulate(probs_skripsi, 6.50, 6.50, 56.0, 'none', False)
scenarios['[SKRIPSI] 65F Pure ML Fixed TP 6.5 / SL 6.5 (Thresh 58%)'] = simulate(probs_skripsi, 6.50, 6.50, 58.0, 'none', False)
scenarios['[SKRIPSI] 65F Pure ML Fixed TP 6.5 / SL 6.5 (Thresh 60% Sniper)'] = simulate(probs_skripsi, 6.50, 6.50, 60.0, 'none', False)
scenarios['[SKRIPSI] 65F Pure ML Fixed TP 8.5 / SL 6.5 (Thresh 58% RRR 1.3:1)'] = simulate(probs_skripsi, 8.50, 6.50, 58.0, 'none', False)
scenarios['[SKRIPSI] 65F Pure ML Fixed TP 8.5 / SL 6.5 (Thresh 60% Sniper RRR 1.3:1)'] = simulate(probs_skripsi, 8.50, 6.50, 60.0, 'none', False)

# KELOMPOK 2: SKRIPSI + COOLDOWN PASCA SL (Tanpa Trailing)
scenarios['[SKRIPSI] 65F Pure ML + Cooldown Pasca-SL (Thresh 58%)'] = simulate(probs_skripsi, 6.50, 6.50, 58.0, 'none', True)
scenarios['[SKRIPSI] 65F Pure ML + Cooldown Pasca-SL (Thresh 60% Sniper)'] = simulate(probs_skripsi, 6.50, 6.50, 60.0, 'none', True)

# KELOMPOK 3: PRO 89F (PURE ML FIXED VS REAL-PROFIT TRAILING)
scenarios['[PRO 89F] Pure ML Fixed TP 6.5 / SL 6.5 (Thresh 58%)'] = simulate(probs_pro, 6.50, 6.50, 58.0, 'none', True)
scenarios['[PRO 89F] Pure ML Fixed TP 8.5 / SL 6.5 (Thresh 60% Sniper)'] = simulate(probs_pro, 8.50, 6.50, 60.0, 'none', True)
scenarios['[PRO 89F] + Real Profit Trailing Lock (Thresh 58% TP 10.0)'] = simulate(probs_pro, 10.0, 6.50, 58.0, 'real_profit', True)
scenarios['[PRO 89F] + Real Profit Trailing Lock (Thresh 60% Sniper TP 10.0)'] = simulate(probs_pro, 10.0, 6.50, 60.0, 'real_profit', True)

# 8. CETAK TABEL LAPORAN KOMPREHENSIF
print("\n" + "="*125)
print(f"{'Konfigurasi Model & Eksekusi':<55} | {'Trades':<7} | {'Win/Loss':<10} | {'Win Rate':<9} | {'Net PnL':<12} | {'PF':<6} | {'Max DD':<9}")
print("="*125)

for name, r in scenarios.items():
    wl = f"{r['w']}/{r['l']}"
    print(f"{name:<55} | {r['n']:<7} | {wl:<10} | {r['wr']:>6.1f}%  | ${r['pnl']:>+10.2f} | {r['pf']:>5.2f} | ${r['dd']:>7.2f}")

print("="*125)

# Simpan ke JSON
ts = datetime.now().strftime("%Y%m%d_%H%M%S")
jpath = os.path.join(OUTPUT_DIR, f"master_benchmark_skripsi_vs_pro_{ts}.json")
with open(jpath, 'w') as f:
    json.dump(scenarios, f, indent=2)

print(f"\n💾 Laporan tersimpan resmi di: {jpath}")
print("✅ MASTER BENCHMARK SELESAI!")
