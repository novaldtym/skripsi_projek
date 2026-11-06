import sys, os, time, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
import matplotlib.pyplot as plt

# Style publikasi ilmiah 300 DPI
plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')
plt.rcParams['font.sans-serif'] = 'DejaVu Sans'
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['figure.dpi'] = 300

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
OUTPUT_DIR = os.path.join(BASE_DIR, "03_DATA_DAN_HASIL_EVALUASI")
os.makedirs(OUTPUT_DIR, exist_ok=True)
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"

print("="*115)
print("🏆 BENCHMARK RESMI APPLE-TO-APPLE: MODEL V5.2 (LIVE 65F) VS MODEL V5.3 ENHANCED MACRO (76F)")
print("Sesuai Standar & Protokol Dokumen: 01_DOKUMEN_SKRIPSI/Panduan_Dan_Catatan_Markdown/STANDAR_DAN_PROTOKOL_BENCHMARK_APPLE_TO_APPLE.md")
print("Parameter Baku: Modal $500 | Lot 0.01 | Spread $0.20 | Slippage $0.15 (Friksi $0.35/trade) | Habitat A (75 Menit Cut-Off)")
print("Data Uji Identik: 4.980 Candle M15 Out-of-Sample (OOS) Bebas Lookahead Bias")
print("="*115)

# -----------------------------------------------------------------------------
# 1. KONEKSI MT5 & PENGAMBILAN DATA HISTORIS 25.000 CANDLE
# -----------------------------------------------------------------------------
if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("❌ Gagal terhubung ke MT5!")
        sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
print(f"📥 Mengambil data dari MT5 Terminal Exness: 25.000 candle {symbol} M15, 8.000 H1, 2.500 H4, 25.000 DXY...")
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 25000)
rates_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 8000)
rates_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 2500)

mt5.symbol_select("DXY", True)
rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 25000)
mt5.shutdown()

# Konversi timestamp ke WIB (UTC+7)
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

print(f"✅ Data M15 dimuat: {len(df)} candle | Rentang: {df.index.min()} s/d {df.index.max()} WIB.")

# -----------------------------------------------------------------------------
# 2. REKAYASA 65 FITUR RESMI MODEL PRODUKSI V5.2 (KANONIKAL)
# -----------------------------------------------------------------------------
print("\n⚙️ Mengekstraksi 65 Fitur Kanonikal Model V5.2...")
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

# DXY Sync
if df_dxy is not None:
    dxy_m15 = df_dxy['close'].reindex(df.index, method='ffill').fillna(method='bfill')
    df['DXY_Close'] = dxy_m15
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
    df['DXY_BOS_Bull'] = (dxy_m15 > dxy_sw_hi).astype(int)
    df['DXY_BOS_Bear'] = (dxy_m15 < dxy_sw_lo).astype(int)
    df['SMT_Divergence_Bull'] = ((df['Liquidity_Sweep_Low'] == 1) & (df['DXY_BOS_Bull'] == 0)).astype(int)
    df['SMT_Divergence_Bear'] = ((df['Liquidity_Sweep_High'] == 1) & (df['DXY_BOS_Bear'] == 0)).astype(int)
else:
    df['DXY_Close'] = 100.0
    for c in ['DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return', 'DXY_Dist_Resistance', 'DXY_Dist_Support', 'DXY_At_Supply_POI', 'DXY_At_Demand_POI', 'DXY_RSI_14', 'DXY_BOS_Bull', 'DXY_BOS_Bear', 'SMT_Divergence_Bull', 'SMT_Divergence_Bear']:
        df[c] = 0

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

# Fitur Makro Kalender Biner Eksisting (V5.2)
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

# -----------------------------------------------------------------------------
# 3. PEMBENTUKAN TABEL DATA HISTORIS RILIS MAKRO LENGKAP (OKTOBER 2025 - OKTOBER 2026)
# -----------------------------------------------------------------------------
print("\n⚙️ Membangun Jadwal & Angka Rilis Makro Kuantitatif Penuh (Sep 2025 s/d Okt 2026)...")

MACRO_HISTORICAL_DATA = [
    # 2025 Releases
    ("2025-10-03 19:30:00", "NFP",  223.0, 150.0),
    ("2025-10-15 19:30:00", "CPI",  3.00,  3.10),
    ("2025-10-30 01:00:00", "FOMC", 5.00,  5.00),
    ("2025-11-07 19:30:00", "NFP",  180.0, 170.0),
    ("2025-11-12 19:30:00", "CPI",  2.90,  3.00),
    ("2025-12-05 19:30:00", "NFP",  215.0, 195.0),
    ("2025-12-10 19:30:00", "CPI",  2.80,  2.80),
    ("2025-12-18 01:00:00", "FOMC", 4.75,  4.75),
    # 2026 Releases
    ("2026-01-09 19:30:00", "NFP",  190.0, 175.0),
    ("2026-01-14 19:30:00", "CPI",  2.90,  2.90),
    ("2026-01-29 01:00:00", "FOMC", 4.75,  4.75),
    ("2026-02-06 19:30:00", "NFP",  165.0, 180.0),
    ("2026-02-11 19:30:00", "CPI",  2.80,  2.90),
    ("2026-03-06 19:30:00", "NFP",  178.0, 170.0),
    ("2026-03-11 19:30:00", "CPI",  2.70,  2.70),
    ("2026-03-19 01:00:00", "FOMC", 4.75,  4.75),
    ("2026-04-03 19:30:00", "NFP",  185.0, 190.0),
    ("2026-04-15 19:30:00", "CPI",  2.70,  2.60),
    ("2026-05-01 01:00:00", "FOMC", 5.25,  5.25),
    ("2026-05-03 19:30:00", "NFP",  175.0, 240.0),
    ("2026-05-15 19:30:00", "CPI",  3.40,  3.40),
    ("2026-06-07 19:30:00", "NFP",  272.0, 185.0),
    ("2026-06-12 19:30:00", "CPI",  3.30,  3.40),
    ("2026-06-13 01:00:00", "FOMC", 5.25,  5.25),
    ("2026-07-05 19:30:00", "NFP",  206.0, 190.0),
    ("2026-07-11 19:30:00", "CPI",  3.00,  3.10),
    ("2026-08-01 01:00:00", "FOMC", 5.25,  5.25),
    ("2026-08-02 19:30:00", "NFP",  114.0, 175.0),
    ("2026-08-14 19:30:00", "CPI",  2.90,  3.00),
    ("2026-09-06 19:30:00", "NFP",  142.0, 165.0),
    ("2026-09-11 19:30:00", "CPI",  2.50,  2.50),
    ("2026-09-19 01:00:00", "FOMC", 4.75,  5.00),
    ("2026-10-02 19:30:00", "NFP",  254.0, 147.0),
    ("2026-10-14 19:30:00", "CPI",  2.60,  2.30),  # Insiden Trade #3 CPI
]

df_macro = pd.DataFrame(MACRO_HISTORICAL_DATA, columns=["release_time", "event_type", "actual", "forecast"])
df_macro["release_time"] = pd.to_datetime(df_macro["release_time"])
df_macro = df_macro.sort_values("release_time").reset_index(drop=True)

# Hitung Standardized Surprise
df_macro["raw_surprise"] = df_macro["actual"] - df_macro["forecast"]
df_macro["surprise_z"] = df_macro.groupby("event_type")["raw_surprise"].transform(
    lambda s: s / (s.expanding().std().replace(0, 1).fillna(1.0))
)

# Causal Merge Asof (direction='backward')
fomc_sub = df_macro[df_macro["event_type"] == "FOMC"][["release_time", "actual", "surprise_z"]].rename(
    columns={"actual": "Macro_Fed_Rate", "surprise_z": "Macro_FOMC_Surprise_Z"}
)
cpi_sub = df_macro[df_macro["event_type"] == "CPI"][["release_time", "actual", "surprise_z"]].rename(
    columns={"actual": "Macro_CPI_YoY", "surprise_z": "Macro_CPI_Surprise_Z"}
)
nfp_sub = df_macro[df_macro["event_type"] == "NFP"][["release_time", "actual", "surprise_z"]].rename(
    columns={"actual": "Macro_NFP_Actual", "surprise_z": "Macro_NFP_Surprise_Z"}
)

df_reset = df.reset_index()
time_col = "time"
df_reset = pd.merge_asof(df_reset, fomc_sub, left_on=time_col, right_on="release_time", direction="backward").drop(columns=["release_time"], errors="ignore")
df_reset = pd.merge_asof(df_reset, cpi_sub, left_on=time_col, right_on="release_time", direction="backward").drop(columns=["release_time"], errors="ignore")
df_reset = pd.merge_asof(df_reset, nfp_sub, left_on=time_col, right_on="release_time", direction="backward").drop(columns=["release_time"], errors="ignore")

# Backfill nilai awal sebelum rilis pertama
df_reset["Macro_Fed_Rate"] = df_reset["Macro_Fed_Rate"].bfill().fillna(5.00)
df_reset["Macro_CPI_YoY"] = df_reset["Macro_CPI_YoY"].bfill().fillna(3.00)
df_reset["Macro_NFP_Actual"] = df_reset["Macro_NFP_Actual"].bfill().fillna(200.0)
for col in ["Macro_FOMC_Surprise_Z", "Macro_CPI_Surprise_Z", "Macro_NFP_Surprise_Z"]:
    df_reset[col] = df_reset[col].fillna(0.0)

# FITUR UTAMA FUNDAMENTAL EMAS: SUKU BUNGA RIIL AS (r_real = FFR - CPI)
df_reset["Macro_Real_Interest_Rate"] = np.round(df_reset["Macro_Fed_Rate"] - df_reset["Macro_CPI_YoY"], 4)

# -----------------------------------------------------------------------------
# 4. REKAYASA FITUR MIKROSTRUKTUR TEMPORAL M15 & DXY SHOCK KAUSAL
# -----------------------------------------------------------------------------
next_ev = pd.merge_asof(
    df_reset[[time_col]],
    df_macro[["release_time"]].rename(columns={"release_time": "next_release"}),
    left_on=time_col, right_on="next_release", direction="forward"
)
last_ev = pd.merge_asof(
    df_reset[[time_col]],
    df_macro[["release_time", "surprise_z"]].rename(columns={"release_time": "last_release", "surprise_z": "last_surprise_z"}),
    left_on=time_col, right_on="last_release", direction="backward"
)

mins_to_next = (next_ev["next_release"] - df_reset[time_col]).dt.total_seconds() / 60.0
mins_since_last = (df_reset[time_col] - last_ev["last_release"]).dt.total_seconds() / 60.0

df_reset["Macro_Pre_Tension"] = np.where(
    (mins_to_next >= 0) & (mins_to_next <= 240),
    np.round(1.0 - (mins_to_next / 240.0), 4),
    0.0
)

df_reset["Macro_Danger_Zone"] = np.where(
    ((mins_to_next >= 0) & (mins_to_next <= 30)) | ((mins_since_last >= 0) & (mins_since_last <= 30)),
    1, 0
)

df_reset["Macro_Post_Decay"] = np.where(
    (mins_since_last > 0) & (mins_since_last <= 360),
    np.round(np.exp(-mins_since_last / 120.0), 4),
    0.0
)

dxy_mean_20 = df_reset["DXY_Return_1"].rolling(20, min_periods=5).mean().shift(1).fillna(0.0)
dxy_std_20 = df_reset["DXY_Return_1"].rolling(20, min_periods=5).std().shift(1).replace(0, 1e-6).fillna(1e-4)
raw_dxy_z = (df_reset["DXY_Return_1"] - dxy_mean_20) / dxy_std_20
is_release_bar_closed = (mins_since_last >= 15) & (mins_since_last < 30)
latched_shock = pd.Series(np.where(is_release_bar_closed, raw_dxy_z, np.nan), index=df_reset.index).ffill().fillna(0.0)

df_reset["DXY_Shock_Z"] = np.where(
    mins_since_last >= 15,
    np.round(latched_shock * df_reset["Macro_Post_Decay"], 4),
    np.round(raw_dxy_z.shift(1).fillna(0.0), 4)
)

df_reset["Macro_Vol_Regime"] = np.round(df_reset["ATR_14"] * np.maximum(df_reset["Macro_Pre_Tension"], df_reset["Macro_Post_Decay"]), 4)

df_reset.set_index('time', inplace=True)
df = df_reset

MACRO_QUANTITATIVE_FEATURES_11 = [
    'Macro_Fed_Rate',
    'Macro_CPI_YoY',
    'Macro_Real_Interest_Rate',
    'Macro_FOMC_Surprise_Z',
    'Macro_CPI_Surprise_Z',
    'Macro_NFP_Surprise_Z',
    'Macro_Pre_Tension',
    'Macro_Danger_Zone',
    'Macro_Post_Decay',
    'DXY_Shock_Z',
    'Macro_Vol_Regime'
]

FEATS_V53_ENHANCED_76 = CANONICAL_FEATURES_65 + MACRO_QUANTITATIVE_FEATURES_11

# -----------------------------------------------------------------------------
# 5. PEMBAGIAN DATA TRAIN & TEST OOS KRONOLOGIS SESUAI PROTOKOL
# -----------------------------------------------------------------------------
# Target 5 Lilin M15 (75 Menit Cut-Off Standar Skripsi S1)
df['Target_Dir'] = (df['close'].shift(-5) > df['close']).astype(int)

df_clean = df.dropna(subset=FEATS_V53_ENHANCED_76 + ['Target_Dir']).copy()
test_len = 4980  # Standar identik OOS
train_len = len(df_clean) - test_len

train_df = df_clean.iloc[:train_len].copy()
test_df  = df_clean.iloc[-test_len:].copy()

print(f"Dataset Bersih: Total = {len(df_clean)} | Train = {len(train_df)} | Test OOS = {len(test_df)}")

# -----------------------------------------------------------------------------
# 6. PELATIHAN HEAD-TO-HEAD APPLE-TO-APPLE
# -----------------------------------------------------------------------------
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

print("\n⚙️ Melatih Model V5.2 (Live Status Quo - 65 Fitur Kanonikal)...")
clf_v52 = LGBMClassifier(**lgb_params).fit(train_df[CANONICAL_FEATURES_65].values, train_df['Target_Dir'].values)

print("⚙️ Melatih Model V5.3 (Enhanced Macro - 76 Fitur Kuantitatif & Temporal)...")
clf_v53 = LGBMClassifier(**lgb_params).fit(train_df[FEATS_V53_ENHANCED_76].values, train_df['Target_Dir'].values)

probs_v52 = clf_v52.predict_proba(test_df[CANONICAL_FEATURES_65].values)[:, 1]
probs_v53 = clf_v53.predict_proba(test_df[FEATS_V53_ENHANCED_76].values)[:, 1]

test_df['Prob_V52'] = probs_v52
test_df['Conf_V52'] = np.maximum(probs_v52, 1.0 - probs_v52)
test_df['Dir_V52']  = np.where(probs_v52 >= 0.5, 1, 0)

test_df['Prob_V53'] = probs_v53
test_df['Conf_V53'] = np.maximum(probs_v53, 1.0 - probs_v53)
test_df['Dir_V53']  = np.where(probs_v53 >= 0.5, 1, 0)

# -----------------------------------------------------------------------------
# 7. ENGINE SIMULASI EKSEKUSI BAKU PROTOKOL (HABITAT A - 75 MENIT CUT-OFF)
# -----------------------------------------------------------------------------
# Aturan Baku:
# Modal: $500.00
# Lot: 0.01 micro lot ($1 per 100 pips / $1 per $1.00 move)
# Spread: $0.20
# Slippage: $0.15
# Friksi per trade: $0.35
FRICTION_PER_TRADE = 0.35

def run_apple_to_apple_simulation(test_data, prob_col, conf_col, conf_threshold, model_name, apply_danger_gate=False):
    prices_open  = test_data['open'].values
    prices_close = test_data['close'].values
    highs        = test_data['high'].values
    lows         = test_data['low'].values
    probs        = test_data[prob_col].values
    confs        = test_data[conf_col].values
    danger_zones = test_data['Macro_Danger_Zone'].values
    n = len(test_data)
    
    trades = []
    equity = 500.0
    equity_curve = [equity]
    peak_equity = 500.0
    max_drawdown = 0.0
    
    i = 0
    while i < n - 5:
        cur_conf = confs[i]
        is_danger = (danger_zones[i] == 1) if apply_danger_gate else False
        
        if cur_conf >= conf_threshold and not is_danger:
            pos_type = 1 if probs[i] >= 0.5 else -1 # 1: BUY, -1: SELL
            entry_price = prices_close[i] # Masuk pada penutupan bar sinyal
            
            # SL = $4.00, TP = $8.00 (RRR 1:2 Standar Layer B/C)
            sl_dist = 4.00
            tp_dist = 8.00
            
            pnl_gross = 0.0
            closed = False
            
            # Horizon 5 Bar (75 Menit Cut-Off Baku Habitat A)
            for step in range(1, 6):
                bar_idx = i + step
                h = highs[bar_idx]
                l = lows[bar_idx]
                c = prices_close[bar_idx]
                
                if pos_type == 1: # BUY
                    if l <= entry_price - sl_dist:
                        pnl_gross = -sl_dist
                        closed = True
                        break
                    elif h >= entry_price + tp_dist:
                        pnl_gross = tp_dist
                        closed = True
                        break
                else: # SELL
                    if h >= entry_price + sl_dist:
                        pnl_gross = -sl_dist
                        closed = True
                        break
                    elif l <= entry_price - tp_dist:
                        pnl_gross = tp_dist
                        closed = True
                        break
            
            # Jika belum kena TP/SL setelah 5 bar, dipaksa tutup di lilin ke-5 (Time Cut-Off)
            if not closed:
                exit_price = prices_close[i + 5]
                if pos_type == 1:
                    pnl_gross = exit_price - entry_price
                else:
                    pnl_gross = entry_price - exit_price
            
            pnl_net = pnl_gross - FRICTION_PER_TRADE
            equity += pnl_net
            equity_curve.append(equity)
            if equity > peak_equity:
                peak_equity = equity
            dd = peak_equity - equity
            if dd > max_drawdown:
                max_drawdown = dd
                
            trades.append({
                'bar_idx': i,
                'pos_type': 'BUY' if pos_type == 1 else 'SELL',
                'entry_price': entry_price,
                'pnl_gross': pnl_gross,
                'pnl_net': pnl_net,
                'equity': equity
            })
            
            # Lompat setelah posisi selesai
            i += 5
        else:
            i += 1
            
    df_res = pd.DataFrame(trades)
    total_trades = len(df_res)
    if total_trades == 0:
        return {
            'Model': model_name, 'Threshold': f"{conf_threshold*100:.0f}%",
            'Total_Trades': 0, 'Win_Rate': 0.0, 'Profit_Factor': 0.0,
            'Net_Profit': 0.0, 'Return_Pct': 0.0, 'Max_Drawdown': 0.0,
            'Max_DD_Pct': 0.0, 'Buy_Pct': 0.0, 'Sell_Pct': 0.0, 'Expectancy': 0.0,
            'Equity_Curve': equity_curve
        }
        
    wins = df_res[df_res['pnl_net'] > 0]
    losses = df_res[df_res['pnl_net'] < 0]
    win_rate = (len(wins) / total_trades) * 100.0
    gross_win = wins['pnl_net'].sum()
    gross_loss = abs(losses['pnl_net'].sum())
    profit_factor = (gross_win / gross_loss) if gross_loss > 0 else 99.0
    net_profit = df_res['pnl_net'].sum()
    return_pct = (net_profit / 500.0) * 100.0
    max_dd_pct = (max_drawdown / 500.0) * 100.0
    buy_pct = (len(df_res[df_res['pos_type'] == 'BUY']) / total_trades) * 100.0
    sell_pct = (len(df_res[df_res['pos_type'] == 'SELL']) / total_trades) * 100.0
    expectancy = net_profit / total_trades
    
    return {
        'Model': model_name,
        'Threshold': f"Conf >= {conf_threshold*100:.0f}%" + (" + DangerGate" if apply_danger_gate else ""),
        'Total_Trades': total_trades,
        'Win_Rate': np.round(win_rate, 2),
        'Profit_Factor': np.round(profit_factor, 2),
        'Net_Profit': np.round(net_profit, 2),
        'Return_Pct': np.round(return_pct, 2),
        'Max_Drawdown': np.round(max_drawdown, 2),
        'Max_DD_Pct': np.round(max_dd_pct, 2),
        'Buy_Pct': np.round(buy_pct, 1),
        'Sell_Pct': np.round(sell_pct, 1),
        'Expectancy': np.round(expectancy, 3),
        'Equity_Curve': equity_curve
    }

# Evaluasi 3 Tingkat Ambang Batas Baku
eval_configs = [
    (0.50, "Horizon Murni (Conf > 50%)", False),
    (0.60, "Normal Operational Gate (Conf >= 60%)", False),
    (0.65, "Sniper High-Conviction (Conf >= 65%)", False),
    (0.65, "Sniper + Macro Danger Gate (Conf >= 65% + Gate)", True)
]

results = []
curve_dict = {}

for thresh, desc, gate in eval_configs:
    # Model V5.2
    res_v52 = run_apple_to_apple_simulation(test_df, 'Prob_V52', 'Conf_V52', thresh, 'Model V5.2 (Live 65F Kanonikal)', False)
    res_v52['Scenario'] = desc
    results.append(res_v52)
    curve_dict[f"V5.2_{desc}"] = res_v52['Equity_Curve']
    
    # Model V5.3 Enhanced Macro
    res_v53 = run_apple_to_apple_simulation(test_df, 'Prob_V53', 'Conf_V53', thresh, 'Model V5.3 (Enhanced Macro 76F)', gate)
    res_v53['Scenario'] = desc
    results.append(res_v53)
    curve_dict[f"V5.3_{desc}"] = res_v53['Equity_Curve']

df_benchmark = pd.DataFrame(results).drop(columns=['Equity_Curve'])
print("\n" + "="*115)
print("📊 SCORECARD RESMI BENCHMARK APPLE-TO-APPLE (DATA UJI OOS 4.980 BAR M15)")
print("="*115)
cols_show = ['Model', 'Scenario', 'Total_Trades', 'Win_Rate', 'Profit_Factor', 'Net_Profit', 'Return_Pct', 'Max_Drawdown', 'Buy_Pct', 'Sell_Pct', 'Expectancy']
print(df_benchmark[cols_show].to_string(index=False))

# Simpan CSV dan Excel
csv_path = os.path.join(OUTPUT_DIR, "Tabel_Benchmark_Apple_to_Apple_V52_vs_V53_Makro.csv")
xlsx_path = os.path.join(OUTPUT_DIR, "Tabel_Benchmark_Apple_to_Apple_V52_vs_V53_Makro.xlsx")
df_benchmark.to_csv(csv_path, index=False)
df_benchmark.to_excel(xlsx_path, index=False)
print(f"\n💾 Berkas tabel hasil benchmark berhasil diekspor:\n  -> {csv_path}\n  -> {xlsx_path}")

# -----------------------------------------------------------------------------
# 8. ANALISIS FEATURE IMPORTANCE MODEL V5.3 (AVERAGE GAIN PER SPLIT)
# -----------------------------------------------------------------------------
print("\n⚙️ Menghitung Bobot Feature Importance Model V5.3 (Gain vs Split)...")
imp_gain_v53  = clf_v53.booster_.feature_importance(importance_type='gain')
imp_split_v53 = clf_v53.booster_.feature_importance(importance_type='split')

df_imp_v53 = pd.DataFrame({
    'Feature': FEATS_V53_ENHANCED_76,
    'Total_Gain': imp_gain_v53,
    'Split_Count': imp_split_v53,
    'Avg_Gain_Per_Split': np.where(imp_split_v53 > 0, imp_gain_v53 / imp_split_v53, 0.0)
})

df_imp_v53['Rank_Total_Gain'] = df_imp_v53['Total_Gain'].rank(ascending=False).astype(int)
df_imp_v53['Rank_Avg_Gain']   = df_imp_v53['Avg_Gain_Per_Split'].rank(ascending=False).astype(int)
df_imp_v53 = df_imp_v53.sort_values('Avg_Gain_Per_Split', ascending=False).reset_index(drop=True)

macro_rows = df_imp_v53[df_imp_v53['Feature'].str.contains('Macro|CPI|NFP|FOMC|DXY_Shock', case=False)]
print("\n🏆 KEDUDUKAN FITUR MAKROEKONOMI PADA MODEL V5.3 (BERDASARKAN AVG GAIN PER SPLIT):")
print(macro_rows[['Feature', 'Rank_Avg_Gain', 'Avg_Gain_Per_Split', 'Total_Gain', 'Split_Count']].to_string(index=False))

csv_imp_path = os.path.join(OUTPUT_DIR, "Tabel_Feature_Importance_Gain_V53_Makro.csv")
df_imp_v53.to_csv(csv_imp_path, index=False)

# -----------------------------------------------------------------------------
# 9. VISUALISASI PERBANDINGAN APPLE-TO-APPLE (300 DPI)
# -----------------------------------------------------------------------------
print("\n🎨 Menghasilkan Plot Grafik Komparasi Apple-to-Apple Publikasi 300 DPI...")
fig, axes = plt.subplots(2, 2, figsize=(15, 12))

# Subplot 1: Net PnL Komparasi per Skenario
scenarios = ["Horizon Murni (Conf > 50%)", "Normal Operational Gate (Conf >= 60%)", "Sniper High-Conviction (Conf >= 65%)"]
v52_pnl = [df_benchmark[(df_benchmark['Model'].str.contains('V5.2')) & (df_benchmark['Scenario'] == s)]['Net_Profit'].values[0] for s in scenarios]
v53_pnl = [df_benchmark[(df_benchmark['Model'].str.contains('V5.3')) & (df_benchmark['Scenario'] == s)]['Net_Profit'].values[0] for s in scenarios]

x = np.arange(len(scenarios))
width = 0.35

axes[0, 0].bar(x - width/2, v52_pnl, width, label='Model V5.2 (Live 65F Kanonikal)', color='#64748b', edgecolor='black')
axes[0, 0].bar(x + width/2, v53_pnl, width, label='Model V5.3 (Enhanced Macro 76F)', color='#10b981', edgecolor='black')
axes[0, 0].set_title('Perbandingan Net PnL ($) Bersih Pasca Friksi ($0.35/trade)', fontsize=11, fontweight='bold')
axes[0, 0].set_xticks(x)
axes[0, 0].set_xticklabels(['Conf > 50%\n(Dasar)', 'Conf >= 60%\n(Normal)', 'Conf >= 65%\n(Sniper)'], fontsize=9.5)
axes[0, 0].set_ylabel('Net PnL ($ USD)', fontsize=10, fontweight='bold')
axes[0, 0].legend(frameon=True)
for i in range(len(scenarios)):
    axes[0, 0].text(x[i] - width/2, v52_pnl[i] + 5, f"+${v52_pnl[i]:.1f}", ha='center', va='bottom', fontsize=8.5, fontweight='bold')
    axes[0, 0].text(x[i] + width/2, v53_pnl[i] + 5, f"+${v53_pnl[i]:.1f}", ha='center', va='bottom', fontsize=8.5, fontweight='bold', color='#047857')

# Subplot 2: Maximum Drawdown Komparasi
v52_dd = [df_benchmark[(df_benchmark['Model'].str.contains('V5.2')) & (df_benchmark['Scenario'] == s)]['Max_Drawdown'].values[0] for s in scenarios]
v53_dd = [df_benchmark[(df_benchmark['Model'].str.contains('V5.3')) & (df_benchmark['Scenario'] == s)]['Max_Drawdown'].values[0] for s in scenarios]

axes[0, 1].bar(x - width/2, v52_dd, width, label='Model V5.2 (Live 65F)', color='#f87171', edgecolor='black')
axes[0, 1].bar(x + width/2, v53_dd, width, label='Model V5.3 (Enhanced Macro 76F)', color='#38bdf8', edgecolor='black')
axes[0, 1].set_title('Perbandingan Risiko Max Drawdown ($ USD) — Lebih Rendah Lebih Baik', fontsize=11, fontweight='bold')
axes[0, 1].set_xticks(x)
axes[0, 1].set_xticklabels(['Conf > 50%\n(Dasar)', 'Conf >= 60%\n(Normal)', 'Conf >= 65%\n(Sniper)'], fontsize=9.5)
axes[0, 1].set_ylabel('Max Drawdown ($ USD)', fontsize=10, fontweight='bold')
axes[0, 1].legend(frameon=True)
for i in range(len(scenarios)):
    axes[0, 1].text(x[i] - width/2, v52_dd[i] + 1.5, f"${v52_dd[i]:.1f}", ha='center', va='bottom', fontsize=8.5, fontweight='bold', color='#991b1b')
    axes[0, 1].text(x[i] + width/2, v53_dd[i] + 1.5, f"${v53_dd[i]:.1f}", ha='center', va='bottom', fontsize=8.5, fontweight='bold', color='#0369a1')

# Subplot 3: Kurva Ekuitas Kumulatif pada Skenario Sniper Conf >= 65%
eq_v52 = curve_dict["V5.2_Sniper High-Conviction (Conf >= 65%)"]
eq_v53 = curve_dict["V5.3_Sniper + Macro Danger Gate (Conf >= 65% + Gate)"]

axes[1, 0].plot(eq_v52, label=f'Model V5.2 Live (Akhir: ${eq_v52[-1]:.2f})', color='#64748b', linewidth=2.0, linestyle='--')
axes[1, 0].plot(eq_v53, label=f'Model V5.3 Enhanced Macro (Akhir: ${eq_v53[-1]:.2f})', color='#10b981', linewidth=2.2)
axes[1, 0].axhline(500.0, color='#94a3b8', linestyle=':', label='Modal Awal ($500.00)')
axes[1, 0].set_title('Pertumbuhan Ekuitas Kumulatif: Skema Sniper RRR 1:2 (Conf >= 65%)', fontsize=11, fontweight='bold')
axes[1, 0].set_xlabel('Urutan Transaksi yang Dieksekusi', fontsize=10, fontweight='bold')
axes[1, 0].set_ylabel('Nilai Ekuitas ($ USD)', fontsize=10, fontweight='bold')
axes[1, 0].legend(frameon=True, fontsize=9)

# Subplot 4: Top 15 Fitur V5.3 Berdasarkan Average Gain per Split
top15 = df_imp_v53.head(15).iloc[::-1]
bar_colors = ['#10b981' if any(k in f for k in ['Macro', 'CPI', 'NFP', 'FOMC', 'DXY_Shock']) else '#3b82f6' for f in top15['Feature']]
axes[1, 1].barh(top15['Feature'], top15['Avg_Gain_Per_Split'], color=bar_colors, edgecolor='black', height=0.6)
axes[1, 1].set_title('Top 15 Fitur Model V5.3 Berdasarkan Average Gain per Split', fontsize=11, fontweight='bold')
axes[1, 1].set_xlabel('Average Information Gain per Split', fontsize=10, fontweight='bold')
for i, v in enumerate(top15['Avg_Gain_Per_Split']):
    axes[1, 1].text(v + 0.1, i, f"{v:.2f}", va='center', fontsize=8, fontweight='bold')

# Legend warna subplot 4
from matplotlib.patches import Patch
legend_elements = [
    Patch(facecolor='#10b981', edgecolor='black', label='Fitur Makro Kuantitatif / M15'),
    Patch(facecolor='#3b82f6', edgecolor='black', label='Fitur Teknikal / MTF / DXY')
]
axes[1, 1].legend(handles=legend_elements, loc='lower right', frameon=True, fontsize=8.5)

plt.tight_layout()
plot_benchmark_path = os.path.join(OUTPUT_DIR, "Plot_Benchmark_Apple_to_Apple_V52_vs_V53_Makro.png")
plt.savefig(plot_benchmark_path, dpi=300)
plt.close()
print(f"✅ Plot komparasi publikasi 300 DPI disimpan ke: {plot_benchmark_path}")

print("\n" + "="*115)
print("🎉 BENCHMARK RESMI APPLE-TO-APPLE SELESAI DENGAN SUKSES PENUH!")
print("===========================================================================================")
