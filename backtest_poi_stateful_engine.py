"""
=============================================================================
MESIN POI STATEFUL TRADING PLAN & DYNAMIC STRUCTURAL TP/SL ENGINE
=============================================================================
Arsitektur 3-Modul:
  1. MODUL PEMETAAN ZONA POI (Demand, Supply, No-Man's Land)
  2. MODUL VALIDASI RENCANA (Risk/Reward Calculator Struktural)
  3. MODUL MEMORI TRANSISI STATUS (Anti-Revenge Lock Pasca-SL)

Pengujian: 5.000 Candle OOS M15 XAUUSD (~52 Hari Bursa)
Parameter: Modal $500 | Lot 0.01 | Spread+Slippage = $0.35/trade
=============================================================================
"""

import os, sys, time, warnings, json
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

print("="*105)
print("🏗️  MESIN POI STATEFUL TRADING PLAN & DYNAMIC STRUCTURAL TP/SL ENGINE")
print("    Arsitektur: POI Zone Mapping + RRR Plan Validation + Anti-Revenge Memory")
print("    Pengujian: 5.000 Candle OOS M15 XAUUSD (~52 Hari Bursa)")
print("="*105)

# =============================================================================
# 1. KONEKSI & AMBIL DATA MT5
# =============================================================================
if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("❌ Gagal terhubung ke MT5!")
        sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
print(f"\n📥 Mengambil data MT5: 25.000 candle {symbol} M15, H1, H4, D1, DXY...")

rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 25000)
rates_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 8000)
rates_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 2500)
rates_d1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_D1, 0, 600)

mt5.symbol_select("DXY", True)
rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 25000)
mt5.shutdown()

df = pd.DataFrame(rates_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_h1 = pd.DataFrame(rates_h1); df_h1['time'] = pd.to_datetime(df_h1['time'], unit='s'); df_h1.set_index('time', inplace=True)
df_h4 = pd.DataFrame(rates_h4); df_h4['time'] = pd.to_datetime(df_h4['time'], unit='s'); df_h4.set_index('time', inplace=True)
df_d1 = pd.DataFrame(rates_d1); df_d1['time'] = pd.to_datetime(df_d1['time'], unit='s'); df_d1.set_index('time', inplace=True)
df_dxy = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_dxy is not None: df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

print(f"✅ Data dimuat: {len(df)} candle M15 | Rentang: {df.index.min()} s/d {df.index.max()}")

# =============================================================================
# 2. EKSTRAKSI 65 FITUR KANONIKAL SKRIPSI (IDENTIK DENGAN BOT LIVE)
# =============================================================================
print("\n⚙️  Mengekstraksi 65 Fitur Kanonikal Resmi Skripsi...")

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

# DXY Features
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
    df['DXY_BOS_Bull'] = (dxy_m15 > dxy_sw_hi).astype(int)
    df['DXY_BOS_Bear'] = (dxy_m15 < dxy_sw_lo).astype(int)
    xau_ret3 = df['close'].pct_change(3).fillna(0)
    df['SMT_Divergence_Bull'] = ((xau_ret3 > 0) & (df['DXY_Return_3'] > 0)).astype(int)
    df['SMT_Divergence_Bear'] = ((xau_ret3 < 0) & (df['DXY_Return_3'] < 0)).astype(int)
else:
    for c in ['DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return', 'DXY_Dist_Resistance', 'DXY_Dist_Support', 'DXY_At_Supply_POI', 'DXY_At_Demand_POI', 'DXY_RSI_14', 'DXY_BOS_Bull', 'DXY_BOS_Bear', 'SMT_Divergence_Bull', 'SMT_Divergence_Bear']:
        df[c] = 0

# MTF H1 & H4
h1_src = df_h1['close'].shift(1)
h1_close = h1_src.reindex(df.index, method='ffill').fillna(method='bfill')
h1_ema50 = h1_close.ewm(span=50).mean()
df['Trend_H1_Bull'] = (h1_close > h1_ema50).astype(int)
df['Trend_H1_Strong'] = ((h1_close - h1_ema50).abs() / h1_close > 0.003).astype(int)
df['H1_Dist_EMA50'] = (h1_close - h1_ema50) / h1_close

h4_src = df_h4['close'].shift(1)
h4_close = h4_src.reindex(df.index, method='ffill').fillna(method='bfill')
h4_ema50 = h4_close.ewm(span=50).mean()
df['Trend_H4_Bull'] = (h4_close > h4_ema50).astype(int)
df['Trend_H4_Strong'] = ((h4_close - h4_ema50).abs() / h4_close > 0.005).astype(int)
df['H4_Dist_EMA50'] = (h4_close - h4_ema50) / h4_close

# 6 Zona XAUUSD
df['Zone_A_Bounce_Bull'] = ((df['Dist_Support'] <= 0.0015) & (df['Lower_Wick_Ratio'] >= 0.20)).astype(int)
df['Zone_A_Bounce_Bear'] = ((df['Dist_Resistance'] <= 0.0015) & (df['Upper_Wick_Ratio'] >= 0.20)).astype(int)
df['Zone_B_Prox_Bull']   = ((df['Dist_Support'] <= 0.0040) & (df['Lower_Wick_Ratio'] >= 0.18)).astype(int)
df['Zone_B_Prox_Bear']   = ((df['Dist_Resistance'] <= 0.0040) & (df['Upper_Wick_Ratio'] >= 0.18)).astype(int)
df['Zone_Clearance_Safe_Bull'] = (df['Dist_Resistance'] >= 0.0018).astype(int)
df['Zone_Clearance_Safe_Bear'] = (df['Dist_Support'] >= 0.0018).astype(int)

# 6 EMA 9/26 Ribbon
ema9_m15  = df['close'].ewm(span=9, adjust=False).mean()
ema26_m15 = df['close'].ewm(span=26, adjust=False).mean()
df['EMA_9_Cross_26_Bull'] = (ema9_m15 > ema26_m15).astype(int)
df['Dist_EMA9_M15']  = (df['close'] - ema9_m15) / df['close']
df['Dist_EMA26_M15'] = (df['close'] - ema26_m15) / df['close']
df['Spread_EMA_9_26'] = (ema9_m15 - ema26_m15) / df['close']
df['Pullback_EMA_Bull'] = ((df['EMA_9_Cross_26_Bull'] == 1) & (df['low'] <= ema9_m15) & (df['close'] > ema9_m15) & (df['Lower_Wick_Ratio'] >= 0.20)).astype(int)
df['Pullback_EMA_Bear'] = ((df['EMA_9_Cross_26_Bull'] == 0) & (df['high'] >= ema9_m15) & (df['close'] < ema9_m15) & (df['Upper_Wick_Ratio'] >= 0.20)).astype(int)

# 7 Fitur Top-Down Macro
d1_src = df_d1.shift(1)
d1_hi_20 = d1_src['high'].rolling(20, min_periods=1).max()
d1_lo_20 = d1_src['low'].rolling(20, min_periods=1).min()
d1_pos   = (d1_src['close'] - d1_lo_20) / ((d1_hi_20 - d1_lo_20) + 1e-6)
df['Macro_D1_Pos'] = d1_pos.reindex(df.index, method='ffill').fillna(0.5)
d1_hi_m15 = d1_hi_20.reindex(df.index, method='ffill').fillna(method='bfill')
d1_lo_m15 = d1_lo_20.reindex(df.index, method='ffill').fillna(method='bfill')
df['Dist_Macro_D1_Resistance'] = (d1_hi_m15 - df['close']) / (df['close'] + 1e-6)
df['Dist_Macro_D1_Support']    = (df['close'] - d1_lo_m15) / (df['close'] + 1e-6)

h4_hi_20 = df_h4['high'].shift(1).rolling(20, min_periods=1).max()
h4_lo_20 = df_h4['low'].shift(1).rolling(20, min_periods=1).min()
df['Macro_H4_Pos'] = ((df_h4['close'].shift(1) - h4_lo_20) / ((h4_hi_20 - h4_lo_20) + 1e-6)).reindex(df.index, method='ffill').fillna(0.5)

sw_hi_400 = df['high'].shift(1).rolling(400, min_periods=1).max()
sw_lo_400 = df['low'].shift(1).rolling(400, min_periods=1).min()
df['Channel_400_Pos'] = (df['close'] - sw_lo_400) / ((sw_hi_400 - sw_lo_400) + 1e-6)

stoch_raw = 100.0 * (df['RSI_14'] - df['RSI_14'].rolling(14, min_periods=1).min()) / ((df['RSI_14'].rolling(14, min_periods=1).max() - df['RSI_14'].rolling(14, min_periods=1).min()) + 1e-6)
df['Stoch_RSI_K'] = stoch_raw.rolling(3, min_periods=1).mean()
df['Stoch_RSI_D'] = df['Stoch_RSI_K'].rolling(3, min_periods=1).mean()

# Daftar 65 Fitur Resmi
FEATURES_65 = [
    'Body_Ratio', 'Lower_Wick_Ratio', 'Upper_Wick_Ratio',
    'FVG_Bull', 'FVG_Bear', 'Dist_Support', 'Dist_Resistance',
    'BOS_Bull', 'BOS_Bear', 'CHoCH_Bull', 'CHoCH_Bear',
    'Liquidity_Sweep_High', 'Liquidity_Sweep_Low',
    'Order_Block_Bull', 'Order_Block_Bear',
    'Fibo_Pos_100', 'Fibo_Dist_382', 'Fibo_Dist_500', 'Fibo_Dist_618',
    'RSI_14', 'BB_Bandwidth', 'BB_Pos',
    'XAU_Return_1',
    'ATR_14', 'ADX_14', 'Volume_Ratio', 'Swing_Range_Ratio',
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
    'Macro_D1_Pos', 'Dist_Macro_D1_Resistance', 'Dist_Macro_D1_Support',
    'Macro_H4_Pos', 'Channel_400_Pos', 'Stoch_RSI_K', 'Stoch_RSI_D'
]

print(f"   Fitur tersedia: {sum(1 for f in FEATURES_65 if f in df.columns)}/65")

# =============================================================================
# 3. KOMPUTASI ZONA POI STRUKTURAL (MULTI-SKALA)
# =============================================================================
print("\n🗺️  [MODUL 1] Pemetaan Zona POI Struktural Multi-Skala...")

# --- DEMAND ZONE: Area di mana harga memantul dari bawah ---
# Swing Low 96 bar (= 24 jam), 192 bar (= 48 jam), 400 bar (= ~1 minggu)
df['Swing_Low_96']  = df['low'].shift(1).rolling(96, min_periods=20).min()
df['Swing_Low_192'] = df['low'].shift(1).rolling(192, min_periods=40).min()
df['Swing_Low_400'] = df['low'].shift(1).rolling(400, min_periods=60).min()

# --- SUPPLY ZONE: Area di mana harga ditolak dari atas ---
df['Swing_High_96']  = df['high'].shift(1).rolling(96, min_periods=20).max()
df['Swing_High_192'] = df['high'].shift(1).rolling(192, min_periods=40).max()
df['Swing_High_400'] = df['high'].shift(1).rolling(400, min_periods=60).max()

# Jarak relatif ke zona multi-skala (stasioner)
df['Dist_Demand_96']  = (df['close'] - df['Swing_Low_96']) / df['close']
df['Dist_Demand_192'] = (df['close'] - df['Swing_Low_192']) / df['close']
df['Dist_Demand_400'] = (df['close'] - df['Swing_Low_400']) / df['close']

df['Dist_Supply_96']  = (df['Swing_High_96'] - df['close']) / df['close']
df['Dist_Supply_192'] = (df['Swing_High_192'] - df['close']) / df['close']
df['Dist_Supply_400'] = (df['Swing_High_400'] - df['close']) / df['close']

# Identifikasi zona POI
# THRESHOLD: Harga dianggap "di zona POI" jika jarak relatif <= 0.20% (20 pips di gold)
POI_PROXIMITY_THRESHOLD = 0.0020  # 0.20% dari harga (~$8.5 di XAUUSD $4250)
POI_DEEP_THRESHOLD      = 0.0010  # 0.10% (sangat dekat, ~$4.25)

def classify_poi_zone(row):
    """
    Mengklasifikasikan setiap candle ke salah satu dari 3 zona:
    - 'DEMAND_POI': Harga dekat dengan demand zone (support multi-skala)
    - 'SUPPLY_POI': Harga dekat dengan supply zone (resistance multi-skala)  
    - 'NO_MANS_LAND': Harga terjebak di tengah tanpa acuan zona jelas
    
    Prioritas: Zona yang lebih besar (400-bar) lebih diprioritaskan
    Konfirmasi: Perlu ada konfluensi dari minimal 2 timeframe
    """
    demand_score = 0
    supply_score = 0
    
    # Skor zona demand (dekat support)
    if row['Dist_Demand_400'] <= POI_PROXIMITY_THRESHOLD:
        demand_score += 3  # Bobot tinggi: demand mingguan
    if row['Dist_Demand_192'] <= POI_PROXIMITY_THRESHOLD:
        demand_score += 2  # Demand 48 jam
    if row['Dist_Demand_96'] <= POI_PROXIMITY_THRESHOLD:
        demand_score += 1  # Demand 24 jam
    
    # Skor zona supply (dekat resistance)
    if row['Dist_Supply_400'] <= POI_PROXIMITY_THRESHOLD:
        supply_score += 3
    if row['Dist_Supply_192'] <= POI_PROXIMITY_THRESHOLD:
        supply_score += 2
    if row['Dist_Supply_96'] <= POI_PROXIMITY_THRESHOLD:
        supply_score += 1
    
    # Konfirmasi wick rejection
    if row['Lower_Wick_Ratio'] >= 0.25:
        demand_score += 1  # Wick rejection dari bawah = konfirmasi demand
    if row['Upper_Wick_Ratio'] >= 0.25:
        supply_score += 1  # Wick rejection dari atas = konfirmasi supply
    
    # Klasifikasi
    if demand_score >= 2 and demand_score > supply_score:
        return 'DEMAND_POI'
    elif supply_score >= 2 and supply_score > demand_score:
        return 'SUPPLY_POI'
    else:
        return 'NO_MANS_LAND'

df['POI_Zone'] = df.apply(classify_poi_zone, axis=1)
poi_counts = df['POI_Zone'].value_counts()
print(f"   Distribusi POI Zone (seluruh data):")
for zone, count in poi_counts.items():
    print(f"   - {zone}: {count:,} candle ({count/len(df)*100:.1f}%)")

# =============================================================================
# 4. KOMPUTASI DYNAMIC STRUCTURAL TP/SL
# =============================================================================
print("\n📐 [MODUL 2] Kalkulasi Dynamic Structural TP/SL...")

def calculate_structural_tp_sl(row, signal):
    """
    Menghitung TP dan SL berdasarkan zona struktural, bukan angka tetap.
    
    Logika Trader Manusia:
    - BUY di Demand Zone: SL di bawah demand zone, TP ke supply zone terdekat
    - SELL di Supply Zone: SL di atas supply zone, TP ke demand zone terdekat
    - NO_MANS_LAND: Tetap gunakan default (tapi trade dihindari)
    
    Batasan:
    - Min SL: $4.00 (40 pips) -- terlalu ketat = tercekik noise
    - Max SL: $10.00 (100 pips) -- terlalu lebar = kerugian besar
    - Min TP: $5.00 (50 pips) -- target minimal viable
    - Max TP: $25.00 (250 pips) -- realistis untuk M15
    - Min RRR: 1.2:1 -- minimal layak trading
    """
    close = row['close']
    atr = row['ATR_14']
    
    # Default fallback
    default_sl = 6.50  # $6.50 (65 pips)
    default_tp = 6.50  # $6.50 (65 pips) RRR 1:1
    
    if signal == 'BUY':
        # SL = Di bawah swing low terdekat (demand zone invalidation)
        sl_candidates = []
        for col in ['Swing_Low_20', 'Swing_Low_96']:
            if col in row.index and not pd.isna(row[col]):
                sl_level = close - row[col]
                if 4.0 <= sl_level <= 10.0:
                    sl_candidates.append(sl_level)
        
        # ATR-based SL sebagai alternatif
        atr_sl = max(4.0, min(10.0, 1.5 * atr))
        sl_candidates.append(atr_sl)
        
        if sl_candidates:
            sl_dist = min(sl_candidates)  # Pilih SL terdekat (tight)
        else:
            sl_dist = default_sl
        
        # TP = Ke swing high terdekat (supply zone / liquidity target)
        tp_candidates = []
        for col in ['Swing_High_20', 'Swing_High_96']:
            if col in row.index and not pd.isna(row[col]):
                tp_level = row[col] - close
                if tp_level >= 5.0:
                    tp_candidates.append(tp_level)
        
        # ATR-based TP
        atr_tp = max(5.0, min(25.0, 2.0 * atr))
        tp_candidates.append(atr_tp)
        
        if tp_candidates:
            tp_dist = max(tp_candidates[:2])  # Ambil target terbesar dari 2 teratas
        else:
            tp_dist = default_tp
    
    elif signal == 'SELL':
        # SL = Di atas swing high terdekat (supply zone invalidation)
        sl_candidates = []
        for col in ['Swing_High_20', 'Swing_High_96']:
            if col in row.index and not pd.isna(row[col]):
                sl_level = row[col] - close
                if 4.0 <= sl_level <= 10.0:
                    sl_candidates.append(sl_level)
        
        atr_sl = max(4.0, min(10.0, 1.5 * atr))
        sl_candidates.append(atr_sl)
        
        if sl_candidates:
            sl_dist = min(sl_candidates)
        else:
            sl_dist = default_sl
        
        # TP = Ke swing low terdekat (demand zone / target likuiditas)
        tp_candidates = []
        for col in ['Swing_Low_20', 'Swing_Low_96']:
            if col in row.index and not pd.isna(row[col]):
                tp_level = close - row[col]
                if tp_level >= 5.0:
                    tp_candidates.append(tp_level)
        
        atr_tp = max(5.0, min(25.0, 2.0 * atr))
        tp_candidates.append(atr_tp)
        
        if tp_candidates:
            tp_dist = max(tp_candidates[:2])
        else:
            tp_dist = default_tp
    else:
        return default_sl, default_tp
    
    # Enforce RRR minimum 1.2:1
    rrr = tp_dist / (sl_dist + 1e-6)
    if rrr < 1.2:
        tp_dist = sl_dist * 1.2  # Boost TP agar minimal RRR 1.2:1
    
    # Clamp ke batas
    sl_dist = max(4.0, min(10.0, sl_dist))
    tp_dist = max(5.0, min(25.0, tp_dist))
    
    return round(sl_dist, 2), round(tp_dist, 2)

# =============================================================================
# 5. TRAINING & SPLIT
# =============================================================================
print("\n📊 Menyiapkan Dataset Train/OOS...")

# Triple-Barrier Target (untuk training baru)
HORIZON = 5
TP_BARRIER = 6.50
SL_BARRIER = 6.50

target = pd.Series(0, index=df.index, dtype=int)
for i in range(len(df) - HORIZON):
    close_i = df['close'].iloc[i]
    tp_hit = False; sl_hit = False
    for s in range(1, HORIZON + 1):
        h_s = df['high'].iloc[i + s]
        l_s = df['low'].iloc[i + s]
        if h_s >= close_i + TP_BARRIER and not sl_hit:
            tp_hit = True; break
        if l_s <= close_i - SL_BARRIER:
            sl_hit = True; break
    
    if tp_hit:
        target.iloc[i] = 1  # BUY ALPHA
    elif sl_hit:
        target.iloc[i] = 2  # SELL ALPHA
    # else 0 = NOISE

df['Target_3Class'] = target

# Bersihkan data
for f in FEATURES_65:
    if f not in df.columns:
        df[f] = 0
        print(f"   ⚠️ Fitur {f} tidak ada, diisi 0")

df_clean = df.dropna(subset=FEATURES_65).copy()

test_len = 5000
train_df = df_clean.iloc[:-test_len].copy()
test_df  = df_clean.iloc[-test_len:].copy()

print(f"   Train: {len(train_df):,} candle | OOS Test: {len(test_df):,} candle")
print(f"   Periode OOS: {test_df.index.min()} s/d {test_df.index.max()}")

# Train model segar dengan Triple-Barrier 3-Class
print("\n⚙️  Training model 65F Triple-Barrier 3-Class (Skripsi)...")
lgb_params = dict(
    n_estimators=450, learning_rate=0.02, num_leaves=31,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
    class_weight=None, random_state=42, verbose=-1
)
clf_65 = LGBMClassifier(**lgb_params)
clf_65.fit(train_df[FEATURES_65].values, train_df['Target_3Class'].values)
print(f"   ✅ Model Skripsi 65F 3-Class: {clf_65.n_features_in_} fitur, {clf_65.n_classes_} kelas")

# =============================================================================
# 6. ENGINE SIMULASI: BASELINE vs POI-STATEFUL
# =============================================================================
TOTAL_FRICTION = 0.35  # Spread $0.20 + Slippage $0.15
MAX_HORIZON_BARS = 5

def simulate_baseline(clf, features, test_data, conf_threshold=56.0, sl_fixed=6.50, tp_fixed=6.50):
    """Simulasi BASELINE: Masuk setiap sinyal >= threshold, TP/SL tetap, tanpa filter zona"""
    closes = test_data['close'].values
    highs  = test_data['high'].values
    lows   = test_data['low'].values
    n = len(closes)
    
    X_test = test_data[features].values
    probs = clf.predict_proba(X_test)
    
    balance = 500.0
    peak_balance = 500.0
    max_dd = 0.0
    active_until = -1
    trades = []
    equity_curve = [balance]
    
    for i in range(n - MAX_HORIZON_BARS):
        if i <= active_until:
            continue
        
        if len(probs[i]) == 3:
            p_noise, p_buy, p_sell = probs[i]
        else:
            continue
        
        p_buy_pct = p_buy * 100.0
        p_sell_pct = p_sell * 100.0
        p_noise_pct = p_noise * 100.0
        
        sig = None
        conf = 0.0
        if p_buy_pct >= conf_threshold and p_buy_pct > p_sell_pct and p_buy_pct > p_noise_pct:
            sig = 'BUY'; conf = p_buy_pct
        elif p_sell_pct >= conf_threshold and p_sell_pct > p_buy_pct and p_sell_pct > p_noise_pct:
            sig = 'SELL'; conf = p_sell_pct
        else:
            continue
        
        entry = closes[i]
        tp = tp_fixed
        sl = sl_fixed
        
        result = 'TIME_EXIT'
        pnl = 0.0
        
        for step in range(1, MAX_HORIZON_BARS + 1):
            ci = i + step
            h = highs[ci]; l = lows[ci]; c = closes[ci]
            
            if sig == 'BUY':
                if l <= entry - sl:
                    result = 'LOSS'; pnl = -sl - TOTAL_FRICTION; active_until = ci; break
                if h >= entry + tp:
                    result = 'WIN'; pnl = tp - TOTAL_FRICTION; active_until = ci; break
            else:
                if h >= entry + sl:
                    result = 'LOSS'; pnl = -sl - TOTAL_FRICTION; active_until = ci; break
                if l <= entry - tp:
                    result = 'WIN'; pnl = tp - TOTAL_FRICTION; active_until = ci; break
        
        if result == 'TIME_EXIT':
            c_exit = closes[i + MAX_HORIZON_BARS]
            raw = (c_exit - entry) if sig == 'BUY' else (entry - c_exit)
            pnl = raw - TOTAL_FRICTION
            result = 'WIN' if pnl > 0.05 else ('LOSS' if pnl < -0.05 else 'BEP')
            active_until = i + MAX_HORIZON_BARS
        
        balance += pnl
        equity_curve.append(balance)
        if balance > peak_balance: peak_balance = balance
        dd = peak_balance - balance
        if dd > max_dd: max_dd = dd
        
        trades.append({
            'bar_idx': i, 'time': test_data.index[i], 'type': sig,
            'conf': conf, 'result': result, 'pnl': round(pnl, 2),
            'entry': entry, 'tp_dist': tp, 'sl_dist': sl
        })
    
    return trades, equity_curve, max_dd

def simulate_poi_stateful(clf, features, test_data, conf_threshold=56.0):
    """
    Simulasi POI STATEFUL:
    - MODUL 1: Hanya entry di zona DEMAND/SUPPLY POI valid
    - MODUL 2: Dynamic Structural TP/SL berdasarkan zona
    - MODUL 3: Anti-Revenge Memory — melarang re-entry di zona yang baru jebol
    """
    closes = test_data['close'].values
    highs  = test_data['high'].values
    lows   = test_data['low'].values
    n = len(closes)
    
    X_test = test_data[features].values
    probs = clf.predict_proba(X_test)
    poi_zones = test_data['POI_Zone'].values
    
    balance = 500.0
    peak_balance = 500.0
    max_dd = 0.0
    active_until = -1
    trades = []
    equity_curve = [balance]
    
    # --- MODUL 3: Anti-Revenge Memory State Machine ---
    # Menyimpan zona yang baru terjebol (invalidated) dan cooldown period
    broken_demand_cooldown = 0   # Jumlah bar sisa cooldown setelah demand zone jebol
    broken_supply_cooldown = 0   # Jumlah bar sisa cooldown setelah supply zone jebol
    COOLDOWN_BARS = 8  # 8 bar M15 = 2 jam cooldown setelah zona jebol
    
    last_sl_direction = None     # Arah terakhir yang kena SL ('BUY' atau 'SELL')
    last_sl_bar = -999           # Bar index terakhir kena SL
    REVENGE_LOCKOUT_BARS = 6     # 6 bar (1.5 jam) dilarang masuk arah sama setelah SL
    
    for i in range(n - MAX_HORIZON_BARS):
        if i <= active_until:
            # Kurangi cooldown setiap bar
            if broken_demand_cooldown > 0: broken_demand_cooldown -= 1
            if broken_supply_cooldown > 0: broken_supply_cooldown -= 1
            continue
        
        # Kurangi cooldown
        if broken_demand_cooldown > 0: broken_demand_cooldown -= 1
        if broken_supply_cooldown > 0: broken_supply_cooldown -= 1
        
        if len(probs[i]) == 3:
            p_noise, p_buy, p_sell = probs[i]
        else:
            continue
        
        p_buy_pct = p_buy * 100.0
        p_sell_pct = p_sell * 100.0
        p_noise_pct = p_noise * 100.0
        
        sig = None
        conf = 0.0
        if p_buy_pct >= conf_threshold and p_buy_pct > p_sell_pct and p_buy_pct > p_noise_pct:
            sig = 'BUY'; conf = p_buy_pct
        elif p_sell_pct >= conf_threshold and p_sell_pct > p_buy_pct and p_sell_pct > p_noise_pct:
            sig = 'SELL'; conf = p_sell_pct
        else:
            continue
        
        current_zone = poi_zones[i]
        
        # --- MODUL 1: FILTER ZONA POI ---
        # BUY hanya valid di DEMAND_POI, SELL hanya valid di SUPPLY_POI
        poi_valid = False
        if sig == 'BUY' and current_zone == 'DEMAND_POI':
            poi_valid = True
        elif sig == 'SELL' and current_zone == 'SUPPLY_POI':
            poi_valid = True
        elif current_zone != 'NO_MANS_LAND':
            # Bonus: Izinkan entry jika konfiden sangat tinggi (>= 62%) walaupun bukan zona primer
            if conf >= 62.0:
                poi_valid = True
        
        if not poi_valid:
            continue
        
        # --- MODUL 3: ANTI-REVENGE CHECK ---
        # Blokir BUY jika demand zone baru saja jebol (bearish breakout)
        if sig == 'BUY' and broken_demand_cooldown > 0:
            continue
        # Blokir SELL jika supply zone baru saja jebol (bullish breakout)
        if sig == 'SELL' and broken_supply_cooldown > 0:
            continue
        # Blokir entry arah sama jika baru saja kena SL
        if last_sl_direction == sig and (i - last_sl_bar) < REVENGE_LOCKOUT_BARS:
            continue
        
        # --- MODUL 2: DYNAMIC STRUCTURAL TP/SL ---
        row = test_data.iloc[i]
        sl_dist, tp_dist = calculate_structural_tp_sl(row, sig)
        
        entry = closes[i]
        
        # Simulasi perjalanan trade
        result = 'TIME_EXIT'
        pnl = 0.0
        
        for step in range(1, MAX_HORIZON_BARS + 1):
            ci = i + step
            h = highs[ci]; l = lows[ci]; c = closes[ci]
            
            if sig == 'BUY':
                if l <= entry - sl_dist:
                    result = 'LOSS'; pnl = -sl_dist - TOTAL_FRICTION
                    active_until = ci
                    # MODUL 3: Tandai demand zone sebagai jebol
                    broken_demand_cooldown = COOLDOWN_BARS
                    last_sl_direction = 'BUY'
                    last_sl_bar = ci
                    break
                if h >= entry + tp_dist:
                    result = 'WIN'; pnl = tp_dist - TOTAL_FRICTION
                    active_until = ci; break
            else:
                if h >= entry + sl_dist:
                    result = 'LOSS'; pnl = -sl_dist - TOTAL_FRICTION
                    active_until = ci
                    broken_supply_cooldown = COOLDOWN_BARS
                    last_sl_direction = 'SELL'
                    last_sl_bar = ci
                    break
                if l <= entry - tp_dist:
                    result = 'WIN'; pnl = tp_dist - TOTAL_FRICTION
                    active_until = ci; break
        
        if result == 'TIME_EXIT':
            c_exit = closes[i + MAX_HORIZON_BARS]
            raw = (c_exit - entry) if sig == 'BUY' else (entry - c_exit)
            pnl = raw - TOTAL_FRICTION
            result = 'WIN' if pnl > 0.05 else ('LOSS' if pnl < -0.05 else 'BEP')
            active_until = i + MAX_HORIZON_BARS
        
        balance += pnl
        equity_curve.append(balance)
        if balance > peak_balance: peak_balance = balance
        dd = peak_balance - balance
        if dd > max_dd: max_dd = dd
        
        trades.append({
            'bar_idx': i, 'time': test_data.index[i], 'type': sig,
            'conf': conf, 'result': result, 'pnl': round(pnl, 2),
            'entry': entry, 'tp_dist': tp_dist, 'sl_dist': sl_dist,
            'poi_zone': current_zone
        })
    
    return trades, equity_curve, max_dd


def simulate_poi_relaxed(clf, features, test_data, conf_threshold=56.0):
    """
    Simulasi POI RELAXED:
    - MODUL 1 (RELAXED): Entry JUGA diizinkan di luar zona POI jika confidence >= 60%
                          tapi tetap DILARANG di NO_MANS_LAND murni (tanpa sinyal kuat)
    - MODUL 2: Dynamic Structural TP/SL berdasarkan zona
    - MODUL 3: Anti-Revenge Memory
    
    Ini versi "tengah" — tidak se-ketat POI strict, tapi tetap ada filter cerdas
    """
    closes = test_data['close'].values
    highs  = test_data['high'].values
    lows   = test_data['low'].values
    n = len(closes)
    
    X_test = test_data[features].values
    probs = clf.predict_proba(X_test)
    poi_zones = test_data['POI_Zone'].values
    
    balance = 500.0
    peak_balance = 500.0
    max_dd = 0.0
    active_until = -1
    trades = []
    equity_curve = [balance]
    
    broken_demand_cooldown = 0
    broken_supply_cooldown = 0
    COOLDOWN_BARS = 6
    
    last_sl_direction = None
    last_sl_bar = -999
    REVENGE_LOCKOUT_BARS = 4
    
    for i in range(n - MAX_HORIZON_BARS):
        if i <= active_until:
            if broken_demand_cooldown > 0: broken_demand_cooldown -= 1
            if broken_supply_cooldown > 0: broken_supply_cooldown -= 1
            continue
        
        if broken_demand_cooldown > 0: broken_demand_cooldown -= 1
        if broken_supply_cooldown > 0: broken_supply_cooldown -= 1
        
        if len(probs[i]) == 3:
            p_noise, p_buy, p_sell = probs[i]
        else:
            continue
        
        p_buy_pct = p_buy * 100.0
        p_sell_pct = p_sell * 100.0
        p_noise_pct = p_noise * 100.0
        
        sig = None
        conf = 0.0
        if p_buy_pct >= conf_threshold and p_buy_pct > p_sell_pct and p_buy_pct > p_noise_pct:
            sig = 'BUY'; conf = p_buy_pct
        elif p_sell_pct >= conf_threshold and p_sell_pct > p_buy_pct and p_sell_pct > p_noise_pct:
            sig = 'SELL'; conf = p_sell_pct
        else:
            continue
        
        current_zone = poi_zones[i]
        
        # --- RELAXED POI FILTER ---
        # 1. Zona POI cocok → SELALU izinkan
        # 2. Confidence >= 60% → Izinkan walaupun di NO_MANS_LAND
        # 3. Zona POI bertentangan (BUY di supply / SELL di demand) → BLOKIR
        poi_valid = False
        if sig == 'BUY' and current_zone == 'DEMAND_POI':
            poi_valid = True
        elif sig == 'SELL' and current_zone == 'SUPPLY_POI':
            poi_valid = True
        elif current_zone == 'NO_MANS_LAND' and conf >= 60.0:
            poi_valid = True  # High-confidence override
        elif sig == 'BUY' and current_zone == 'SUPPLY_POI':
            poi_valid = False  # BUY di supply zone = BERBAHAYA
        elif sig == 'SELL' and current_zone == 'DEMAND_POI':
            poi_valid = False  # SELL di demand zone = BERBAHAYA
        elif conf >= 62.0:
            poi_valid = True   # Ultra-high confidence override
        
        if not poi_valid:
            continue
        
        # Anti-Revenge
        if sig == 'BUY' and broken_demand_cooldown > 0:
            continue
        if sig == 'SELL' and broken_supply_cooldown > 0:
            continue
        if last_sl_direction == sig and (i - last_sl_bar) < REVENGE_LOCKOUT_BARS:
            continue
        
        # Dynamic TP/SL
        row = test_data.iloc[i]
        sl_dist, tp_dist = calculate_structural_tp_sl(row, sig)
        
        entry = closes[i]
        result = 'TIME_EXIT'
        pnl = 0.0
        
        for step in range(1, MAX_HORIZON_BARS + 1):
            ci = i + step
            h = highs[ci]; l = lows[ci]
            
            if sig == 'BUY':
                if l <= entry - sl_dist:
                    result = 'LOSS'; pnl = -sl_dist - TOTAL_FRICTION
                    active_until = ci
                    broken_demand_cooldown = COOLDOWN_BARS
                    last_sl_direction = 'BUY'; last_sl_bar = ci
                    break
                if h >= entry + tp_dist:
                    result = 'WIN'; pnl = tp_dist - TOTAL_FRICTION
                    active_until = ci; break
            else:
                if h >= entry + sl_dist:
                    result = 'LOSS'; pnl = -sl_dist - TOTAL_FRICTION
                    active_until = ci
                    broken_supply_cooldown = COOLDOWN_BARS
                    last_sl_direction = 'SELL'; last_sl_bar = ci
                    break
                if l <= entry - tp_dist:
                    result = 'WIN'; pnl = tp_dist - TOTAL_FRICTION
                    active_until = ci; break
        
        if result == 'TIME_EXIT':
            c_exit = closes[i + MAX_HORIZON_BARS]
            raw = (c_exit - entry) if sig == 'BUY' else (entry - c_exit)
            pnl = raw - TOTAL_FRICTION
            result = 'WIN' if pnl > 0.05 else ('LOSS' if pnl < -0.05 else 'BEP')
            active_until = i + MAX_HORIZON_BARS
        
        balance += pnl
        equity_curve.append(balance)
        if balance > peak_balance: peak_balance = balance
        dd = peak_balance - balance
        if dd > max_dd: max_dd = dd
        
        trades.append({
            'bar_idx': i, 'time': test_data.index[i], 'type': sig,
            'conf': conf, 'result': result, 'pnl': round(pnl, 2),
            'entry': entry, 'tp_dist': tp_dist, 'sl_dist': sl_dist,
            'poi_zone': current_zone
        })
    
    return trades, equity_curve, max_dd


def compute_metrics(trades, max_dd, label):
    """Menghitung metrik komprehensif dari daftar trade"""
    if not trades:
        return {'label': label, 'total_trades': 0}
    
    df_t = pd.DataFrame(trades)
    n = len(df_t)
    wins = len(df_t[df_t['result'] == 'WIN'])
    losses = len(df_t[df_t['result'] == 'LOSS'])
    beps = len(df_t[df_t['result'] == 'BEP'])
    
    net_pnl = df_t['pnl'].sum()
    wr_murni = (wins / (wins + losses) * 100) if (wins + losses) > 0 else 0
    wr_efektif = ((wins + beps) / n * 100) if n > 0 else 0
    
    gross_profit = df_t[df_t['pnl'] > 0]['pnl'].sum()
    gross_loss = abs(df_t[df_t['pnl'] < 0]['pnl'].sum())
    pf = (gross_profit / gross_loss) if gross_loss > 0 else 99.99
    
    avg_win = df_t[df_t['pnl'] > 0]['pnl'].mean() if wins > 0 else 0
    avg_loss = df_t[df_t['pnl'] < 0]['pnl'].mean() if losses > 0 else 0
    expectancy = net_pnl / n if n > 0 else 0
    
    return {
        'label': label,
        'total_trades': n,
        'wins': wins,
        'losses': losses,
        'beps': beps,
        'wr_murni': round(wr_murni, 1),
        'wr_efektif': round(wr_efektif, 1),
        'net_pnl': round(net_pnl, 2),
        'final_balance': round(500.0 + net_pnl, 2),
        'roc_pct': round(net_pnl / 500.0 * 100, 1),
        'profit_factor': round(pf, 2),
        'max_dd_usd': round(max_dd, 2),
        'avg_win': round(avg_win, 2),
        'avg_loss': round(avg_loss, 2),
        'expectancy': round(expectancy, 2),
    }

# =============================================================================
# 7. JALANKAN SEMUA SKENARIO
# =============================================================================
print("\n" + "="*105)
print("🚀 MEMULAI PENGUJIAN 3 SKENARIO PADA 5.000 CANDLE OOS M15")
print("="*105)

all_results = {}

# --- SKENARIO A: BASELINE (Tanpa POI, TP/SL Tetap) ---
print("\n[1/3] Skenario A: BASELINE (Tanpa Filter POI, TP/SL Tetap $6.50) ...")
trades_A, eq_A, dd_A = simulate_baseline(clf_65, FEATURES_65, test_df, conf_threshold=56.0, sl_fixed=6.50, tp_fixed=6.50)
metrics_A = compute_metrics(trades_A, dd_A, "A: Baseline 65F (TP/SL $6.50)")

# --- SKENARIO B: POI STRICT (Hanya entry di zona POI, Dynamic TP/SL, Anti-Revenge) ---
print("[2/3] Skenario B: POI STRICT (Hanya Zona POI + Dynamic TP/SL + Anti-Revenge) ...")
trades_B, eq_B, dd_B = simulate_poi_stateful(clf_65, FEATURES_65, test_df, conf_threshold=56.0)
metrics_B = compute_metrics(trades_B, dd_B, "B: POI Strict + Dynamic TP/SL + Anti-Revenge")

# --- SKENARIO C: POI RELAXED (Zona POI + Override Confidence, Dynamic TP/SL, Anti-Revenge) ---
print("[3/3] Skenario C: POI RELAXED (Zona + Confidence Override + Dynamic TP/SL + Anti-Revenge) ...")
trades_C, eq_C, dd_C = simulate_poi_relaxed(clf_65, FEATURES_65, test_df, conf_threshold=56.0)
metrics_C = compute_metrics(trades_C, dd_C, "C: POI Relaxed + Dynamic TP/SL + Anti-Revenge")

all_results = {'A': metrics_A, 'B': metrics_B, 'C': metrics_C}

# =============================================================================
# 8. CETAK LAPORAN KOMPREHENSIF
# =============================================================================
print("\n" + "="*105)
print("📊 LAPORAN HASIL PENGUJIAN KOMPREHENSIF")
print(f"   Periode OOS: {test_df.index.min()} s/d {test_df.index.max()} ({len(test_df):,} candle M15)")
print(f"   Parameter: Modal $500 | Lot 0.01 | Friksi $0.35/trade")
print("="*105)

header = f"{'Metrik':<30} | {'A: Baseline':>20} | {'B: POI Strict':>20} | {'C: POI Relaxed':>20}"
print(header)
print("-" * len(header))

rows = [
    ('Total Trades',      'total_trades', '{:>d}'),
    ('Win',               'wins',         '{:>d}'),
    ('Loss',              'losses',       '{:>d}'),
    ('BEP',               'beps',         '{:>d}'),
    ('Win Rate Murni',    'wr_murni',     '{:>.1f}%'),
    ('Win Rate Efektif',  'wr_efektif',   '{:>.1f}%'),
    ('Net PnL',           'net_pnl',      '${:>+.2f}'),
    ('Saldo Akhir',       'final_balance','${:>.2f}'),
    ('ROC',               'roc_pct',      '{:>+.1f}%'),
    ('Profit Factor',     'profit_factor','{:>.2f}'),
    ('Max Drawdown',      'max_dd_usd',   '${:>.2f}'),
    ('Avg Win',           'avg_win',      '${:>+.2f}'),
    ('Avg Loss',          'avg_loss',     '${:>.2f}'),
    ('Expectancy/Trade',  'expectancy',   '${:>+.2f}'),
]

for label, key, fmt in rows:
    vals = []
    for scenario in ['A', 'B', 'C']:
        m = all_results[scenario]
        v = m.get(key, 0)
        vals.append(fmt.format(v))
    print(f"{label:<30} | {vals[0]:>20} | {vals[1]:>20} | {vals[2]:>20}")

print("="*105)

# =============================================================================
# 9. ANALISIS DISTRIBUSI TRADE PER ZONA (SKENARIO C)
# =============================================================================
if trades_C:
    df_trades_C = pd.DataFrame(trades_C)
    print("\n📍 DISTRIBUSI TRADE PER ZONA POI (Skenario C: POI Relaxed):")
    for zone in ['DEMAND_POI', 'SUPPLY_POI', 'NO_MANS_LAND']:
        subset = df_trades_C[df_trades_C['poi_zone'] == zone]
        if len(subset) > 0:
            z_wins = len(subset[subset['result'] == 'WIN'])
            z_losses = len(subset[subset['result'] == 'LOSS'])
            z_wr = (z_wins / (z_wins + z_losses) * 100) if (z_wins + z_losses) > 0 else 0
            z_pnl = subset['pnl'].sum()
            z_avg_tp = subset['tp_dist'].mean()
            z_avg_sl = subset['sl_dist'].mean()
            print(f"   {zone:>15}: {len(subset):>3} trade | WR {z_wr:>5.1f}% | PnL ${z_pnl:>+8.2f} | Avg TP ${z_avg_tp:.1f} / SL ${z_avg_sl:.1f}")

# =============================================================================
# 10. SIMPAN HASIL & TRADE LOG
# =============================================================================
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

# Simpan trade log CSV
for scenario_key, trade_list, label in [('A', trades_A, 'baseline'), ('B', trades_B, 'poi_strict'), ('C', trades_C, 'poi_relaxed')]:
    if trade_list:
        df_t = pd.DataFrame(trade_list)
        csv_path = os.path.join(OUTPUT_DIR, f"poi_backtest_{label}_{timestamp}.csv")
        df_t.to_csv(csv_path, index=False)
        print(f"\n💾 Trade log {label} disimpan: {csv_path}")

# Simpan ringkasan JSON
summary = {
    'timestamp': timestamp,
    'oos_candles': len(test_df),
    'oos_period': f"{test_df.index.min()} to {test_df.index.max()}",
    'results': all_results
}
json_path = os.path.join(OUTPUT_DIR, f"poi_backtest_summary_{timestamp}.json")
with open(json_path, 'w') as f:
    json.dump(summary, f, indent=2, default=str)
print(f"💾 Ringkasan JSON disimpan: {json_path}")

# =============================================================================
# 11. REKOMENDASI KEPUTUSAN OTOMATIS
# =============================================================================
print("\n" + "="*105)
print("🎯 REKOMENDASI KEPUTUSAN OTOMATIS:")
print("="*105)

best = max(all_results.values(), key=lambda x: x.get('net_pnl', -9999))
print(f"\n🏆 SKENARIO TERBAIK: {best['label']}")
print(f"   Net PnL: ${best['net_pnl']:+.2f} | WR: {best['wr_murni']}% | PF: {best['profit_factor']} | DD: ${best['max_dd_usd']}")
print(f"   Total Trades: {best['total_trades']} | Expectancy: ${best['expectancy']:+.2f}/trade")

# Perbandingan improvement
if metrics_A['net_pnl'] != 0:
    for key, m in [('B', metrics_B), ('C', metrics_C)]:
        improvement = m['net_pnl'] - metrics_A['net_pnl']
        pct = (improvement / abs(metrics_A['net_pnl'])) * 100 if metrics_A['net_pnl'] != 0 else 0
        wr_diff = m['wr_murni'] - metrics_A['wr_murni']
        trade_reduction = metrics_A['total_trades'] - m['total_trades']
        print(f"\n   Skenario {key} vs Baseline A:")
        print(f"   - PnL: ${improvement:+.2f} ({pct:+.1f}%)")
        print(f"   - Win Rate: {wr_diff:+.1f}%")
        print(f"   - Trade Reduction: {trade_reduction} trade lebih sedikit (filter cerdas)")

print("\n✅ PENGUJIAN SELESAI!")
print("="*105)
