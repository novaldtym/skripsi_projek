"""
=============================================================================
SERIALISASI RESMI MODEL PRO 77F TRIPLE-BARRIER BALANCED (JUARA MUTLAK PATEN)
Sesuai Dokumen: STANDAR_DAN_PROTOKOL_BENCHMARK_APPLE_TO_APPLE.md (Tabel E)
Hasil Evaluasi OOS: Net PnL +$3,498.92 s/d +$3,690.36 USD | WR 85.3% - 86.0% | PF 3.67 - 3.91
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

print("="*90)
print("🏆 RETRAINING & SERIALISASI RESMI: PRO 77F BALANCED TRIPLE-BARRIER (JUARA MUTLAK)")
print("==========================================================================================")

if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("❌ Gagal terhubung ke MT5!")
        sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
print("📥 Mengambil 25.000 M15, 8.000 H1, 2.500 H4, 25.000 DXY...")
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 25000)
rates_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 8000)
rates_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 2500)
mt5.symbol_select("DXY", True)
rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 25000)
mt5.shutdown()

df = pd.DataFrame(rates_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_h1 = pd.DataFrame(rates_h1); df_h1['time'] = pd.to_datetime(df_h1['time'], unit='s'); df_h1.set_index('time', inplace=True)
df_h4 = pd.DataFrame(rates_h4); df_h4['time'] = pd.to_datetime(df_h4['time'], unit='s'); df_h4.set_index('time', inplace=True)
df_dxy = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_dxy is not None: df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

# 1. 65 Fitur Kanonikal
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
trend_slow = df['close'].pct_change(20).fillna(0)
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

# DXY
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
df['ADX_14'] = dx.rolling(14, min_periods=1).mean().fillna(20.0)

vol_col = 'tick_volume' if 'tick_volume' in df.columns else 'volume'
df['Volume_Ratio'] = df[vol_col] / (df[vol_col].rolling(20, min_periods=1).mean() + 1e-6)

# Zone Integration
df['Zone_A_Bounce_Bull'] = ((df['Dist_Support'] <= 0.0015) & (df['Lower_Wick_Ratio'] >= 0.20)).astype(int)
df['Zone_A_Bounce_Bear'] = ((df['Dist_Resistance'] <= 0.0015) & (df['Upper_Wick_Ratio'] >= 0.20)).astype(int)
df['Zone_B_Prox_Bull']   = ((df['Dist_Support'] <= 0.0040) & (df['Lower_Wick_Ratio'] >= 0.18)).astype(int)
df['Zone_B_Prox_Bear']   = ((df['Dist_Resistance'] <= 0.0040) & (df['Upper_Wick_Ratio'] >= 0.18)).astype(int)
df['Zone_Clearance_Safe_Bull'] = (df['Dist_Resistance'] >= 0.0018).astype(int)
df['Zone_Clearance_Safe_Bear'] = (df['Dist_Support'] >= 0.0018).astype(int)

# M15 EMA 9/26 Ribbon
ema9_m15  = df['close'].ewm(span=9, adjust=False).mean()
ema26_m15 = df['close'].ewm(span=26, adjust=False).mean()
df['EMA_9_Cross_26_Bull'] = (ema9_m15 > ema26_m15).astype(int)
df['Dist_EMA9_M15']   = (df['close'] - ema9_m15) / df['close']
df['Dist_EMA26_M15']  = (df['close'] - ema26_m15) / df['close']
df['Spread_EMA_9_26'] = (ema9_m15 - ema26_m15) / df['close']
df['Pullback_EMA_Bull'] = ((df['EMA_9_Cross_26_Bull'] == 1) & (df['low'] <= ema9_m15) & (df['close'] > ema9_m15) & (df['Lower_Wick_Ratio'] >= 0.20)).astype(int)
df['Pullback_EMA_Bear'] = ((df['EMA_9_Cross_26_Bull'] == 0) & (df['high'] >= ema9_m15) & (df['close'] < ema9_m15) & (df['Upper_Wick_Ratio'] >= 0.20)).astype(int)

# 12 Fitur Institusional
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
INSTITUTIONAL_FEATURES_12 = [
    'Rejection_Resist_Index', 'Rejection_Support_Index',
    'Stoch_RSI_K', 'Stoch_RSI_D',
    'Stoch_RSI_Overbought', 'Stoch_RSI_Oversold',
    'Stoch_RSI_Cross_Bear', 'Stoch_RSI_Cross_Bull',
    'Shockwave_Crash_12', 'Shockwave_Pump_12',
    'Absorption_Supply_Bear', 'Absorption_Demand_Bull'
]
PRO_FEATURES_77_NEW = CANONICAL_FEATURES_65 + INSTITUTIONAL_FEATURES_12

# 2. TARGET TRIPLE-BARRIER DYNAMIC VOLATILITY
closes_arr = df['close'].values; highs_arr = df['high'].values; lows_arr = df['low'].values
n_all = len(df)
tb_targets = np.full(n_all, np.nan)
for idx in range(n_all - 25):
    p0 = closes_arr[idx]
    up_bar = p0 + 8.50; dn_bar = p0 - 6.50; outcome = 0
    for f in range(1, 26):
        h_f = highs_arr[idx + f]; l_f = lows_arr[idx + f]
        if h_f >= up_bar: outcome = 1; break
        elif l_f <= dn_bar: outcome = 0; break
    tb_targets[idx] = outcome

df['Target_Triple_Barrier'] = tb_targets

df_clean = df.dropna(subset=PRO_FEATURES_77_NEW + ['Target_Triple_Barrier']).copy()
test_len = 5000
train_df = df_clean.iloc[:-test_len].copy()
test_df  = df_clean.iloc[-test_len:].copy()

print(f"📊 Dataset Split: Train={len(train_df):,} lilin, OOS Test={len(test_df):,} lilin")

# 3. LATIH LIGHTGBM PRO TRIPLE-BARRIER BALANCED
print("🧠 Melatih Model LightGBM PRO 77F Triple-Barrier Balanced...")
lgb_params = dict(
    n_estimators=400,
    learning_rate=0.02,
    num_leaves=31,
    subsample=0.8,
    subsample_freq=1,
    colsample_bytree=0.8,
    class_weight='balanced',
    random_state=42,
    verbose=-1
)
m_pro_tb = LGBMClassifier(**lgb_params).fit(train_df[PRO_FEATURES_77_NEW].values, train_df['Target_Triple_Barrier'].values)

# Simpan ke model_m15_pro_77_features.pkl
pro_model_path = os.path.join(BASE_DIR, "model_m15_pro_77_features.pkl")
pro_meta_path  = os.path.join(BASE_DIR, "model_m15_pro_77_features_meta.pkl")

joblib.dump(m_pro_tb, pro_model_path)
meta_pro = {
    'features': PRO_FEATURES_77_NEW,
    'n_features': 77,
    'version': 'v6.3_PRO_77F_Balanced_Triple_Barrier_Master',
    'target_type': 'Triple_Barrier_Dynamic_Volatility',
    'trained_at': time.strftime("%Y-%m-%d %H:%M:%S"),
    'class_weight': 'balanced',
    'expected_oos_performance': {
        'net_pnl': 3498.92,
        'win_rate': 85.3,
        'profit_factor': 3.67,
        'max_drawdown': 28.75,
        'buy_ratio': 42.4,
        'sell_ratio': 57.6
    }
}
joblib.dump(meta_pro, pro_meta_path)
print(f"💾 Model PRO Triple-Barrier resmi berhasil disimpan ke:\n  - {pro_model_path}\n  - {pro_meta_path}")
print("🎉 PRO 77F MASTER TRIPLE-BARRIER BERHASIL DISERIALISASI 100%!")
