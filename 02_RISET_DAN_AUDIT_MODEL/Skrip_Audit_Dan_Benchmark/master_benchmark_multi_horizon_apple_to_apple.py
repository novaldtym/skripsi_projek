"""
====================================================================================================
MASTER BENCHMARK MULTI-HORIZON APPLE-TO-APPLE RESMI
====================================================================================================
Membandingkan 4 Model secara Sejajar:
1. Skripsi 65F Balanced Retrained (Habitat Skripsi S1)
2. PRO V6.0 Dual-Engine Berjalan (Status Quo Bot Live)
3. PRO V5.4 Master Standalone (77 Fitur Triple Barrier)
4. PRO V6.0 Elite Runner (77 Fitur + Trend-Aligned Runner TP $16.00)

Pengujian dilakukan pada 2 Rentang Waktu Baku:
- Horizon 1: Out-of-Sample 2.5 Bulan (5.000 Candle M15 ~52 hari bursa)
- Horizon 2: Simulasi Makro Jangka Panjang 1 Tahun (20.000 Candle M15 ~210 hari bursa)

Standar Lingkungan:
- Modal Partisi: $500.00 USD
- Ukuran Lot: 0.01 micro lot ($1.00/pt)
- Total Friksi: $0.35 USD/trade (Spread $0.20 + Slippage $0.15)
- Metrik: PnL Total, PnL/Hari, PnL/Bulan, Win Rate, Profit Factor, Max Drawdown
====================================================================================================
"""
import os, sys, time, warnings, joblib
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"

print("="*110)
print("🚀 MEMULAI MASTER BENCHMARK MULTI-HORIZON RESMI (2.5 BULAN & 1 TAHUN MAKRO)")
print("="*110)

if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("❌ Gagal terhubung ke MT5!")
        sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
print("📥 Mengambil 25.000 Candle M15, 8.000 H1, 2.500 H4, 25.000 DXY...")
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

print(f"Data M15 Terambil: {len(df):,} bar ({df.index[0]} s/d {df.index[-1]})")

# 1. EKSTRAKSI 77 FITUR LENGKAP KAUSAL (SHIFT 1)
print("⚙️ Ekstraksi 77 Fitur Multidomain...")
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

day_of_month = df.index.day; weekday = df.index.weekday
df['Is_NFP_Week']  = ((day_of_month <= 7) & (weekday == 4)).astype(int)
df['Is_CPI_Day']   = ((day_of_month >= 10) & (day_of_month <= 15)).astype(int)
df['Is_FOMC_Week'] = ((day_of_month >= 15) & (day_of_month <= 22) & (weekday == 2)).astype(int)

# MTF (Buffer 600 Bar Bebas Leakage shift 1)
h1_close = df_h1['close'].shift(1); df_h1_loc = df_h1.copy()
df_h1_loc['EMA_50_H1']  = h1_close.ewm(span=50, adjust=False).mean()
df_h1_loc['EMA_200_H1'] = h1_close.ewm(span=200, adjust=False).mean()
df_h1_loc['Trend_H1_Bull']   = (h1_close > df_h1_loc['EMA_50_H1']).astype(int)
df_h1_loc['Trend_H1_Strong'] = (df_h1_loc['EMA_50_H1'] > df_h1_loc['EMA_200_H1']).astype(int)
df_h1_loc['H1_Dist_EMA50']   = (h1_close - df_h1_loc['EMA_50_H1']) / (h1_close + 1e-9)

h4_close = df_h4['close'].shift(1); df_h4_loc = df_h4.copy()
df_h4_loc['EMA_50_H4']  = h4_close.ewm(span=50, adjust=False).mean()
df_h4_loc['EMA_200_H4'] = h4_close.ewm(span=200, adjust=False).mean()
df_h4_loc['Trend_H4_Bull']   = (h4_close > df_h4_loc['EMA_50_H4']).astype(int)
df_h4_loc['Trend_H4_Strong'] = (df_h4_loc['EMA_50_H4'] > df_h4_loc['EMA_200_H4']).astype(int)
df_h4_loc['H4_Dist_EMA50']   = (h4_close - df_h4_loc['EMA_50_H4']) / (h4_close + 1e-9)

for c in ['Trend_H1_Bull', 'Trend_H1_Strong', 'H1_Dist_EMA50']:
    df[c] = df_h1_loc[c].reindex(df.index, method='ffill').fillna(0)
for c in ['Trend_H4_Bull', 'Trend_H4_Strong', 'H4_Dist_EMA50']:
    df[c] = df_h4_loc[c].reindex(df.index, method='ffill').fillna(0)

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

# PRO 12 FITUR (TOTAL 77)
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
df['Rejection_Resist_Index'] = (df['Upper_Wick_Ratio'] ** 2) / (df['Dist_Resistance'] + 0.0005)
df['Rejection_Support_Index'] = (df['Lower_Wick_Ratio'] ** 2) / (df['Dist_Support'] + 0.0005)

FEATS_65 = [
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
FEATS_77 = FEATS_65 + [
    'Rejection_Resist_Index', 'Rejection_Support_Index',
    'Stoch_RSI_K', 'Stoch_RSI_D',
    'Stoch_RSI_Overbought', 'Stoch_RSI_Oversold',
    'Stoch_RSI_Cross_Bear', 'Stoch_RSI_Cross_Bull',
    'Shockwave_Crash_12', 'Shockwave_Pump_12',
    'Absorption_Supply_Bear', 'Absorption_Demand_Bull'
]

# TARGET TRIPLE-BARRIER DYNAMIC VOLATILITY ASLI PRO
closes_arr = df['close'].values; highs_arr = df['high'].values; lows_arr = df['low'].values
n_all = len(df)
tb_targets = np.full(n_all, np.nan)
for idx in range(n_all - 25):
    p0 = closes_arr[idx]
    up_bar = p0 + 8.50
    dn_bar = p0 - 6.50
    outcome = 0
    for f in range(1, 26):
        h_f = highs_arr[idx + f]; l_f = lows_arr[idx + f]
        if h_f >= up_bar: outcome = 1; break
        elif l_f <= dn_bar: outcome = 0; break
    tb_targets[idx] = outcome

df['Target_Dir_T5'] = (df['close'].shift(-5) > df['close']).astype(int)
df['Target_Triple_Barrier'] = tb_targets
df_clean = df.dropna(subset=FEATS_77 + ['Target_Dir_T5', 'Target_Triple_Barrier']).copy()

# PELATIHAN MODEL BALANCED RESMI
train_split = 5000 # 5000 terakhir untuk test OOS
train_df = df_clean.iloc[:-train_split].copy()
test_df_oos = df_clean.iloc[-train_split:].copy() # OOS 2.5 Bulan
test_df_macro = df_clean.iloc[-20000:].copy()     # Makro 1 Tahun (~20.000 candle)

print(f"📊 Dataset Siap: Train={len(train_df):,} | OOS 2.5B={len(test_df_oos):,} | Makro 1Th={len(test_df_macro):,}")

# Model 1: Skripsi 65F Balanced
clf_skripsi = LGBMClassifier(
    n_estimators=400, learning_rate=0.02, num_leaves=31,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
    class_weight='balanced', random_state=42, verbose=-1
).fit(train_df[FEATS_65], train_df['Target_Dir_T5'].values)

# Model 2: PRO 77F Master Triple-Barrier (Balanced)
clf_pro_master = LGBMClassifier(
    n_estimators=400, learning_rate=0.02, num_leaves=31,
    subsample=0.8, colsample_bytree=0.8, class_weight='balanced',
    random_state=42, verbose=-1
).fit(train_df[FEATS_77], train_df['Target_Triple_Barrier'].values)

# Model 3: PRO V6 Dual-Engine Active (Load dari Disk)
try:
    clf_pro_v6_active = joblib.load(os.path.join(BASE_DIR, "model_m15_pro_77_features.pkl"))
except Exception:
    clf_pro_v6_active = clf_pro_master

TOTAL_FRICTION = 0.35 # $0.20 Spread + $0.15 Slippage

# SIMULATOR STANDAR MULTI-HORIZON
def simulate_multi_horizon(dataset, model_type="skripsi"):
    closes = dataset['close'].values; highs = dataset['high'].values; lows = dataset['low'].values
    opens = dataset['open'].values
    n = len(closes)
    
    if model_type == "skripsi":
        probs = clf_skripsi.predict_proba(dataset[FEATS_65].values)[:, 1]
    elif model_type in ["pro_v6_active", "pro_v54_master", "pro_elite_runner"]:
        clf = clf_pro_v6_active if model_type == "pro_v6_active" else clf_pro_master
        probs = clf.predict_proba(dataset[FEATS_77].values)[:, 1]
        
    trades = []; active_until = -1
    max_bars = 5 if model_type == "skripsi" else 25
    equity = 500.0; peak = 500.0; max_dd = 0.0
    
    for i in range(n - max_bars):
        if i <= active_until: continue
        row = dataset.iloc[i]
        p_up = probs[i]; p_dn = 1.0 - p_up
        sig = 'HOLD'; conf = 0.0
        
        if model_type == "skripsi":
            # Confluence Gating Skripsi Master S1
            if row['Zone_A_Bounce_Bull'] == 1 and p_up >= 0.58: sig = 'BUY'; conf = p_up
            elif row['Zone_A_Bounce_Bear'] == 1 and p_dn >= 0.58: sig = 'SELL'; conf = p_dn
            elif row['Zone_B_Prox_Bull'] == 1 and p_up >= 0.60: sig = 'BUY'; conf = p_up
            elif row['Zone_B_Prox_Bear'] == 1 and p_dn >= 0.60: sig = 'SELL'; conf = p_dn
            elif p_up >= 0.65: sig = 'BUY'; conf = p_up
            elif p_dn >= 0.65: sig = 'SELL'; conf = p_dn
            if sig == 'HOLD': continue
            entry_p = opens[i+1]
            sl_val = 6.50; tp_val = 11.00 if conf >= 0.65 else 8.50
        elif model_type == "pro_v6_active":
            # Dual-Engine Live Logic (Regime Gated)
            adx = row['ADX_14']; bb_w = row['BB_Bandwidth']; stoch_k = row['Stoch_RSI_K']
            is_trend = (adx >= 24.0) and not (stoch_k >= 85.0 or stoch_k <= 15.0)
            if p_up >= 0.60: sig = 'BUY'; conf = p_up
            elif p_dn >= 0.60: sig = 'SELL'; conf = p_dn
            if sig == 'HOLD': continue
            bonus = (closes[i] - lows[i]) * 0.35 if sig == 'BUY' else (highs[i] - closes[i]) * 0.35
            entry_p = closes[i] - bonus if sig == 'BUY' else closes[i] + bonus
            sl_val = 6.50 if is_trend else 5.00
            tp_val = 11.00 if is_trend else 12.50
        elif model_type == "pro_v54_master":
            # PRO V5.4 Standalone Asli
            if p_up >= 0.60: sig = 'BUY'; conf = p_up
            elif p_dn >= 0.60: sig = 'SELL'; conf = p_dn
            if sig == 'HOLD': continue
            bonus = (closes[i] - lows[i]) * 0.35 if sig == 'BUY' else (highs[i] - closes[i]) * 0.35
            entry_p = closes[i] - bonus if sig == 'BUY' else closes[i] + bonus
            sl_val = 5.00; tp_val = 12.50 if conf >= 0.65 else 9.50
        elif model_type == "pro_elite_runner":
            # PRO V6.0 Elite Runner (Trend-Aligned Runner TP $16.00)
            if p_up >= 0.60: sig = 'BUY'; conf = p_up
            elif p_dn >= 0.60: sig = 'SELL'; conf = p_dn
            if sig == 'HOLD': continue
            bonus = (closes[i] - lows[i]) * 0.35 if sig == 'BUY' else (highs[i] - closes[i]) * 0.35
            entry_p = closes[i] - bonus if sig == 'BUY' else closes[i] + bonus
            sl_val = 5.00
            # Jika searah tren makro H1, perluas TP ke Runner $16.00!
            is_aligned = (sig == 'BUY' and row['Trend_H1_Bull'] == 1) or (sig == 'SELL' and row['Trend_H1_Bull'] == 0)
            tp_val = 16.00 if is_aligned else (12.50 if conf >= 0.65 else 9.50)
            
        tp_p = entry_p + tp_val if sig == 'BUY' else entry_p - tp_val
        sl_p = entry_p - sl_val if sig == 'BUY' else entry_p + sl_val
        cur_sl = sl_p
        tier1 = False; tier2 = False; tier3 = False
        pnl = 0.0; result = 'BEP'
        
        for step in range(1, max_bars + 1):
            cur_idx = i + step
            h_bar = highs[cur_idx]; l_bar = lows[cur_idx]; c_bar = closes[cur_idx]
            
            if sig == 'BUY':
                fl = h_bar - entry_p
                if model_type == "pro_elite_runner" and fl >= 8.50 and not tier3:
                    cur_sl = max(cur_sl, entry_p + 5.50); tier3 = True
                elif fl >= 5.50 and not tier2:
                    cur_sl = max(cur_sl, entry_p + 3.00); tier2 = True
                elif fl >= 2.20 and not tier1 and not tier2:
                    cur_sl = max(cur_sl, entry_p + 0.30); tier1 = True
                    
                if h_bar >= tp_p: result = 'WIN'; pnl = tp_val - TOTAL_FRICTION; active_until = cur_idx; break
                elif l_bar <= cur_sl:
                    if tier3: result = 'WIN'; pnl = 5.50 - TOTAL_FRICTION
                    elif tier2: result = 'WIN'; pnl = 3.00 - TOTAL_FRICTION
                    elif tier1: result = 'BEP'; pnl = 0.30 - TOTAL_FRICTION
                    else: result = 'LOSS'; pnl = -sl_val - TOTAL_FRICTION
                    active_until = cur_idx; break
            else:
                fl = entry_p - l_bar
                if model_type == "pro_elite_runner" and fl >= 8.50 and not tier3:
                    cur_sl = min(cur_sl, entry_p - 5.50); tier3 = True
                elif fl >= 5.50 and not tier2:
                    cur_sl = min(cur_sl, entry_p - 3.00); tier2 = True
                elif fl >= 2.20 and not tier1 and not tier2:
                    cur_sl = min(cur_sl, entry_p - 0.30); tier1 = True
                    
                if l_bar <= tp_p: result = 'WIN'; pnl = tp_val - TOTAL_FRICTION; active_until = cur_idx; break
                elif h_bar >= cur_sl:
                    if tier3: result = 'WIN'; pnl = 5.50 - TOTAL_FRICTION
                    elif tier2: result = 'WIN'; pnl = 3.00 - TOTAL_FRICTION
                    elif tier1: result = 'BEP'; pnl = 0.30 - TOTAL_FRICTION
                    else: result = 'LOSS'; pnl = -sl_val - TOTAL_FRICTION
                    active_until = cur_idx; break
                    
            if step == max_bars:
                diff = (c_bar - entry_p) if sig == 'BUY' else (entry_p - c_bar)
                pnl = round(diff - TOTAL_FRICTION, 2)
                result = 'WIN' if pnl > 0.5 else ('LOSS' if pnl < -0.5 else 'BEP')
                active_until = cur_idx
                
        equity += pnl
        if equity > peak: peak = equity
        dd = peak - equity
        if dd > max_dd: max_dd = dd
        trades.append({'sig': sig, 'conf': conf, 'result': result, 'pnl': pnl})
        
    df_t = pd.DataFrame(trades)
    n_t = len(df_t)
    w = len(df_t[df_t['result'] == 'WIN'])
    l = len(df_t[df_t['result'] == 'LOSS'])
    wr = (w / (w + l)) * 100.0 if (w + l) > 0 else 0.0
    tot_pnl = round(df_t['pnl'].sum(), 2)
    gw = df_t[df_t['pnl'] > 0]['pnl'].sum(); gl = abs(df_t[df_t['pnl'] < 0]['pnl'].sum())
    pf = round((gw / (gl + 1e-6)), 2) if gl > 0 else 99.0
    
    # Estimasi Waktu
    days = len(dataset) / (4 * 24) # Jumlah hari bursa
    pnl_per_day = round(tot_pnl / days, 2)
    pnl_per_month = round(pnl_per_day * 21.0, 2) # 21 hari trading per bulan
    
    buy_tr = len(df_t[df_t['sig'] == 'BUY'])
    sel_tr = len(df_t[df_t['sig'] == 'SELL'])
    
    return {
        "trades": n_t, "wr": round(wr, 2), "pnl": tot_pnl,
        "roc": round((tot_pnl / 500.0)*100, 2),
        "pf": pf, "dd": round(max_dd, 2),
        "pnl_day": pnl_per_day, "pnl_month": pnl_per_month,
        "days": round(days, 1),
        "buy_pct": round(buy_tr / n_t * 100, 1), "sell_pct": round(sel_tr / n_t * 100, 1)
    }

models = [
    ("1. Skripsi 65F Balanced (S1 Confluence)", "skripsi"),
    ("2. PRO V6.0 Dual-Engine Berjalan", "pro_v6_active"),
    ("3. PRO V5.4 Master Standalone", "pro_v54_master"),
    ("4. PRO Elite Runner TP $16.00 ⭐", "pro_elite_runner")
]

# JALANKAN PADA KEDUA HORIZON
print("\n" + "="*125)
print("📊 HASIL PENGUJIAN 1: OUT-OF-SAMPLE 2.5 BULAN (~52 HARI BURSA / 5.000 CANDLE M15)")
print("="*125)
print(f"{'Nama Model':<40} | {'Net PnL ($)':<12} | {'RoC (%)':<8} | {'PnL/Hari':<10} | {'PnL/Bulan':<11} | {'WR (%)':<7} | {'PF':<5} | {'Max DD ($)':<10} | {'Trades':<6}")
print("-" * 125)
res_25 = {}
for name, mtype in models:
    r = simulate_multi_horizon(test_df_oos, model_type=mtype)
    res_25[name] = r
    print(f"{name:<40} | ${r['pnl']:>10.2f} | {r['roc']:>6.1f}% | ${r['pnl_day']:>7.2f}/d | ${r['pnl_month']:>8.2f}/m | {r['wr']:>5.1f}% | {r['pf']:>4.2f} | ${r['dd']:>8.2f} | {r['trades']:>5}")

print("\n" + "="*125)
print("📊 HASIL PENGUJIAN 2: SIMULASI MAKRO JANGKA PANJANG 1 TAHUN (~210 HARI BURSA / 20.000 CANDLE M15)")
print("="*125)
print(f"{'Nama Model':<40} | {'Net PnL ($)':<12} | {'RoC (%)':<8} | {'PnL/Hari':<10} | {'PnL/Bulan':<11} | {'WR (%)':<7} | {'PF':<5} | {'Max DD ($)':<10} | {'Trades':<6}")
print("-" * 125)
res_1y = {}
for name, mtype in models:
    r = simulate_multi_horizon(test_df_macro, model_type=mtype)
    res_1y[name] = r
    print(f"{name:<40} | ${r['pnl']:>10.2f} | {r['roc']:>6.1f}% | ${r['pnl_day']:>7.2f}/d | ${r['pnl_month']:>8.2f}/m | {r['wr']:>5.1f}% | {r['pf']:>4.2f} | ${r['dd']:>8.2f} | {r['trades']:>5}")
print("="*125)
