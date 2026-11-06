"""
=============================================================================
MESIN POI STATEFUL v2 — PERBAIKAN 4 MASALAH KRITIS
=============================================================================
Perbaikan:
  1. Dynamic TP di-cap realistis untuk horizon 5 bar (max $12 / 120 pips)
  2. POI Zone Detection diperbaiki: wajib ada KONFIRMASI pantulan 
     (wick rejection + trend H1 searah), bukan sekadar "dekat support"
  3. Baseline menggunakan model CANONICAL yang sudah terlatih (bukan fresh)
  4. Filter No-Man's Land dilonggarkan — izinkan entry di area 
     bersih (clearance) walau bukan zona POI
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
print("🏗️  MESIN POI STATEFUL v2 — PERBAIKAN 4 MASALAH KRITIS")
print("    FIX: TP Cap Realistis | POI Bounce Confirm | Model Canonical | NML Relaxed")
print("="*105)

# =============================================================================
# 1. DATA MT5
# =============================================================================
if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("❌ Gagal MT5!"); sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
print(f"\n📥 Mengambil data: 25.000 {symbol} M15, H1, H4, D1, DXY...")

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

print(f"✅ {len(df)} candle M15 | {df.index.min()} s/d {df.index.max()}")

# =============================================================================
# 2. EKSTRAKSI 65 FITUR (IDENTIK DENGAN BOT LIVE)
# =============================================================================
print("\n⚙️  Ekstraksi 65 Fitur Kanonikal...")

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
    dxy_loss_s = (-dxy_delta.where(dxy_delta < 0, 0.0)).rolling(14, min_periods=1).mean()
    df['DXY_RSI_14'] = 100.0 - (100.0 / (1.0 + (dxy_gain / (dxy_loss_s + 1e-6))))
    df['DXY_BOS_Bull'] = (dxy_m15 > dxy_sw_hi).astype(int)
    df['DXY_BOS_Bear'] = (dxy_m15 < dxy_sw_lo).astype(int)
    xau_ret3 = df['close'].pct_change(3).fillna(0)
    df['SMT_Divergence_Bull'] = ((xau_ret3 > 0) & (df['DXY_Return_3'] > 0)).astype(int)
    df['SMT_Divergence_Bear'] = ((xau_ret3 < 0) & (df['DXY_Return_3'] < 0)).astype(int)
else:
    for c in ['DXY_Return_1','DXY_Return_3','DXY_Trend','XAU_DXY_Ratio_Return','DXY_Dist_Resistance','DXY_Dist_Support','DXY_At_Supply_POI','DXY_At_Demand_POI','DXY_RSI_14','DXY_BOS_Bull','DXY_BOS_Bear','SMT_Divergence_Bull','SMT_Divergence_Bear']:
        df[c] = 0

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

d1_src = df_d1.shift(1)
d1_hi_20 = d1_src['high'].rolling(20, min_periods=1).max()
d1_lo_20 = d1_src['low'].rolling(20, min_periods=1).min()
d1_pos = (d1_src['close'] - d1_lo_20) / ((d1_hi_20 - d1_lo_20) + 1e-6)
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

FEATURES_65 = [
    'Body_Ratio', 'Lower_Wick_Ratio', 'Upper_Wick_Ratio',
    'FVG_Bull', 'FVG_Bear', 'Dist_Support', 'Dist_Resistance',
    'BOS_Bull', 'BOS_Bear', 'CHoCH_Bull', 'CHoCH_Bear',
    'Liquidity_Sweep_High', 'Liquidity_Sweep_Low',
    'Order_Block_Bull', 'Order_Block_Bear',
    'Fibo_Pos_100', 'Fibo_Dist_382', 'Fibo_Dist_500', 'Fibo_Dist_618',
    'RSI_14', 'BB_Bandwidth', 'BB_Pos', 'XAU_Return_1',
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
print(f"   65 fitur: {sum(1 for f in FEATURES_65 if f in df.columns)}/65 ✅")

# =============================================================================
# 3. ZONA POI v2: BOUNCE-CONFIRMED (BUKAN SEKADAR "DEKAT")
# =============================================================================
print("\n🗺️  [MODUL 1 v2] Pemetaan Zona POI Bounce-Confirmed...")

# Multi-skala swing
df['Swing_Low_96']   = df['low'].shift(1).rolling(96, min_periods=20).min()
df['Swing_High_96']  = df['high'].shift(1).rolling(96, min_periods=20).max()
df['Swing_Low_192']  = df['low'].shift(1).rolling(192, min_periods=40).min()
df['Swing_High_192'] = df['high'].shift(1).rolling(192, min_periods=40).max()

df['Dist_Demand_20']  = (df['close'] - df['Swing_Low_20']) / df['close']
df['Dist_Demand_96']  = (df['close'] - df['Swing_Low_96']) / df['close']
df['Dist_Supply_20']  = (df['Swing_High_20'] - df['close']) / df['close']
df['Dist_Supply_96']  = (df['Swing_High_96'] - df['close']) / df['close']

def classify_poi_v2(row):
    """
    POI v2: Harus ada KONFIRMASI PANTULAN, bukan sekadar "dekat zona".
    
    DEMAND_POI (Valid BUY Zone):
      - Harga dekat swing low (< 0.25%) DAN
      - Ada wick rejection bawah (lower wick >= 15%) ATAU candle bullish
      - PLUS tren H1 bullish (konfirmasi arah besar)
    
    SUPPLY_POI (Valid SELL Zone):
      - Harga dekat swing high (< 0.25%) DAN
      - Ada wick rejection atas (upper wick >= 15%) ATAU candle bearish
      - PLUS tren H1 bearish
    
    CLEARANCE (Area Bersih — Boleh Trade Arah Tren):
      - Jauh dari kedua zona (> 0.30%)
      - Ada ruang gerak cukup ke target terdekat
    
    NO_MANS_LAND:
      - Terjebak di tengah tanpa konfirmasi
    """
    # Skor demand (konfirmasi pantulan dari bawah)
    demand_ok = False
    near_demand = min(row.get('Dist_Demand_20', 1), row.get('Dist_Demand_96', 1))
    if near_demand <= 0.0025:  # Dekat support (< 0.25%)
        bounce_confirm = (
            row.get('Lower_Wick_Ratio', 0) >= 0.15 or   # Wick rejection
            row.get('Zone_A_Bounce_Bull', 0) == 1 or     # Zone bounce signal
            row.get('Pullback_EMA_Bull', 0) == 1 or      # EMA pullback
            (row.get('Body_Ratio', 0) >= 0.4 and row.get('XAU_Return_1', 0) > 0)  # Candle bullish besar
        )
        trend_confirm = row.get('Trend_H1_Bull', 0) == 1  # H1 bullish
        if bounce_confirm and trend_confirm:
            demand_ok = True
        elif bounce_confirm and near_demand <= 0.0010:
            demand_ok = True  # Sangat dekat demand = izinkan walau H1 belum balik
    
    # Skor supply (konfirmasi penolakan dari atas)
    supply_ok = False
    near_supply = min(row.get('Dist_Supply_20', 1), row.get('Dist_Supply_96', 1))
    if near_supply <= 0.0025:
        reject_confirm = (
            row.get('Upper_Wick_Ratio', 0) >= 0.15 or
            row.get('Zone_A_Bounce_Bear', 0) == 1 or
            row.get('Pullback_EMA_Bear', 0) == 1 or
            (row.get('Body_Ratio', 0) >= 0.4 and row.get('XAU_Return_1', 0) < 0)
        )
        trend_confirm = row.get('Trend_H1_Bull', 0) == 0  # H1 bearish
        if reject_confirm and trend_confirm:
            supply_ok = True
        elif reject_confirm and near_supply <= 0.0010:
            supply_ok = True
    
    if demand_ok and not supply_ok:
        return 'DEMAND_POI'
    elif supply_ok and not demand_ok:
        return 'SUPPLY_POI'
    
    # CLEARANCE: Jauh dari kedua zona, ada ruang trade
    if near_demand >= 0.0030 and near_supply >= 0.0030:
        return 'CLEARANCE'
    
    return 'NO_MANS_LAND'

df['POI_Zone_v2'] = df.apply(classify_poi_v2, axis=1)
poi_v2 = df['POI_Zone_v2'].value_counts()
print("   Distribusi POI v2:")
for z, c in poi_v2.items():
    print(f"   - {z}: {c:,} ({c/len(df)*100:.1f}%)")

# =============================================================================
# 4. DYNAMIC TP/SL v2 — REALISTIS UNTUK HORIZON 5 BAR (75 MENIT)
# =============================================================================
print("\n📐 [MODUL 2 v2] Dynamic TP/SL Realistis (capped untuk 75min horizon)...")

def calc_tp_sl_v2(row, signal):
    """
    TP/SL v2 — Realistis untuk horizon 5 bar M15 (75 menit):
    
    Prinsip:
    - TP TIDAK BOLEH melebihi 2.5x ATR (karena dalam 75 menit, pergerakan 
      rata-rata emas ~1 ATR. Target 2.5x ATR sudah sangat optimis)
    - SL berdasarkan zona invalidation ATAU 1.2x ATR (mana yang lebih kecil)
    - Min RRR: 1.0 (breakeven setelah friksi jika WR > 55%)
    
    Cap keras:
    - SL: $4.00 - $8.00 (40 - 80 pips)
    - TP: $4.00 - $12.00 (40 - 120 pips)
    """
    close = row['close']
    atr = row['ATR_14']
    
    # --- SL Calculation ---
    if signal == 'BUY':
        # SL di bawah swing low terdekat + buffer 1 pip
        struct_sl = close - row.get('Swing_Low_20', close - 6.50) + 1.0
        atr_sl = 1.2 * atr
    else:
        # SL di atas swing high terdekat + buffer 1 pip
        struct_sl = row.get('Swing_High_20', close + 6.50) - close + 1.0
        atr_sl = 1.2 * atr
    
    sl_dist = min(struct_sl, atr_sl)  # Pilih SL lebih ketat
    sl_dist = max(4.0, min(8.0, sl_dist))  # Clamp $4-$8
    
    # --- TP Calculation ---
    if signal == 'BUY':
        # TP ke swing high terdekat (resistance)
        struct_tp = row.get('Swing_High_20', close + 6.50) - close
        struct_tp_96 = row.get('Swing_High_96', close + 8.0) - close if 'Swing_High_96' in row.index else 8.0
    else:
        struct_tp = close - row.get('Swing_Low_20', close - 6.50)
        struct_tp_96 = close - row.get('Swing_Low_96', close - 8.0) if 'Swing_Low_96' in row.index else 8.0
    
    # ATR-based TP (realistis untuk 75 menit)
    atr_tp = 2.0 * atr  # 2x ATR = realistis untuk trend candle
    
    # Pilih TP: Target terkecil yang >= SL (jaminan RRR >= 1.0)
    tp_candidates = [t for t in [struct_tp, atr_tp] if t >= sl_dist]
    if tp_candidates:
        tp_dist = min(tp_candidates)
    else:
        tp_dist = max(sl_dist * 1.0, atr_tp)  # Fallback: minimal RRR 1:1
    
    tp_dist = max(4.0, min(12.0, tp_dist))  # Clamp $4-$12
    
    # Final RRR check
    rrr = tp_dist / (sl_dist + 1e-6)
    if rrr < 1.0:
        tp_dist = sl_dist  # Setidaknya RRR 1:1
    
    return round(sl_dist, 2), round(tp_dist, 2)

# =============================================================================
# 5. PREPARE DATA: LOAD MODEL CANONICAL + SPLIT
# =============================================================================
print("\n📊 Menyiapkan data dan model...")

# Coba load model canonical yang sudah terlatih (bukan fresh)
model_path = os.path.join(BASE_DIR, "model_m15_zone_integrated_50.pkl")
model_canonical = None
if os.path.exists(model_path):
    model_canonical = joblib.load(model_path)
    n_feat = model_canonical.n_features_in_
    print(f"   ✅ Model Canonical dimuat: {model_path} ({n_feat} fitur)")
else:
    print(f"   ⚠️ Model canonical tidak ditemukan, akan training fresh")

# Split
for f in FEATURES_65:
    if f not in df.columns:
        df[f] = 0

df_clean = df.dropna(subset=FEATURES_65).copy()
test_len = 5000
train_df = df_clean.iloc[:-test_len].copy()
test_df  = df_clean.iloc[-test_len:].copy()
print(f"   Train: {len(train_df):,} | OOS: {len(test_df):,} candle")
print(f"   Periode OOS: {test_df.index.min()} s/d {test_df.index.max()}")

# Train fresh 3-class model (untuk perbandingan juga)
print("   Training model fresh 3-Class Triple-Barrier...")
HORIZON = 5; TP_B = 6.50; SL_B = 6.50
target = pd.Series(0, index=df_clean.index, dtype=int)
for i in range(len(df_clean) - HORIZON):
    c_i = df_clean['close'].iloc[i]
    for s in range(1, HORIZON + 1):
        h_s = df_clean['high'].iloc[i + s]
        l_s = df_clean['low'].iloc[i + s]
        if h_s >= c_i + TP_B:
            target.iloc[i] = 1; break
        if l_s <= c_i - SL_B:
            target.iloc[i] = 2; break

df_clean['Target_3C'] = target
train_df['Target_3C'] = df_clean['Target_3C'].iloc[:-test_len]
test_df['Target_3C'] = df_clean['Target_3C'].iloc[-test_len:]

clf_fresh = LGBMClassifier(
    n_estimators=450, learning_rate=0.02, num_leaves=31,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
    class_weight=None, random_state=42, verbose=-1
)
clf_fresh.fit(train_df[FEATURES_65].values, train_df['Target_3C'].values)
print(f"   ✅ Fresh 3-Class: {clf_fresh.n_classes_} kelas")

# Tentukan model mana yang digunakan
if model_canonical is not None:
    # Check if it's 3-class
    try:
        test_probs = model_canonical.predict_proba(test_df[FEATURES_65].iloc[:1].values)
        n_classes = test_probs.shape[1]
        if n_classes == 3:
            clf_main = model_canonical
            model_label = "Canonical 3-Class"
        else:
            clf_main = clf_fresh
            model_label = "Fresh 3-Class"
    except:
        clf_main = clf_fresh
        model_label = "Fresh 3-Class"
else:
    clf_main = clf_fresh
    model_label = "Fresh 3-Class"

print(f"   📌 Model aktif: {model_label}")

# =============================================================================
# 6. SIMULASI ENGINE v2
# =============================================================================
FRICTION = 0.35
MAX_BARS = 5

def sim_baseline(clf, feats, td, thresh=56.0):
    """Baseline: TP/SL tetap $6.50, tanpa filter"""
    c = td['close'].values; h = td['high'].values; l = td['low'].values
    n = len(c)
    probs = clf.predict_proba(td[feats].values)
    bal = 500.0; peak = 500.0; dd = 0.0; act = -1; trades = []; eq = [bal]
    
    for i in range(n - MAX_BARS):
        if i <= act: continue
        p = probs[i]
        if len(p) == 3:
            pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
        else: continue
        
        sig = None; conf = 0
        if pb >= thresh and pb > ps and pb > pn: sig='BUY'; conf=pb
        elif ps >= thresh and ps > pb and ps > pn: sig='SELL'; conf=ps
        else: continue
        
        entry = c[i]; tp=6.50; sl=6.50
        res='TIME'; pnl=0
        for s in range(1, MAX_BARS+1):
            ci = i+s
            if sig=='BUY':
                if l[ci] <= entry-sl: res='LOSS'; pnl=-sl-FRICTION; act=ci; break
                if h[ci] >= entry+tp: res='WIN'; pnl=tp-FRICTION; act=ci; break
            else:
                if h[ci] >= entry+sl: res='LOSS'; pnl=-sl-FRICTION; act=ci; break
                if l[ci] <= entry-tp: res='WIN'; pnl=tp-FRICTION; act=ci; break
        if res=='TIME':
            cx = c[i+MAX_BARS]
            raw = (cx-entry) if sig=='BUY' else (entry-cx)
            pnl = raw-FRICTION; res='WIN' if pnl>0.05 else('LOSS' if pnl<-0.05 else 'BEP')
            act=i+MAX_BARS
        
        bal += pnl; eq.append(bal)
        if bal>peak: peak=bal
        d = peak-bal
        if d>dd: dd=d
        trades.append({'i':i,'time':td.index[i],'sig':sig,'conf':round(conf,1),'res':res,'pnl':round(pnl,2),'entry':entry,'tp':tp,'sl':sl})
    
    return trades, eq, dd

def sim_baseline_h1_filter(clf, feats, td, thresh=56.0):
    """Baseline + H1 Macro Guard: Blokir BUY jika H1 bearish, SELL jika H1 bullish"""
    c = td['close'].values; h = td['high'].values; l = td['low'].values
    h1_bull = td['Trend_H1_Bull'].values
    n = len(c)
    probs = clf.predict_proba(td[feats].values)
    bal = 500.0; peak = 500.0; dd = 0.0; act = -1; trades = []; eq = [bal]
    
    for i in range(n - MAX_BARS):
        if i <= act: continue
        p = probs[i]
        if len(p) == 3: pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
        else: continue
        
        sig = None; conf = 0
        if pb >= thresh and pb > ps and pb > pn: sig='BUY'; conf=pb
        elif ps >= thresh and ps > pb and ps > pn: sig='SELL'; conf=ps
        else: continue
        
        # H1 MACRO GUARD
        if sig == 'BUY' and h1_bull[i] == 0: continue   # BUY dibatalkan: H1 bearish
        if sig == 'SELL' and h1_bull[i] == 1: continue   # SELL dibatalkan: H1 bullish
        
        entry = c[i]; tp=6.50; sl=6.50
        res='TIME'; pnl=0
        for s in range(1, MAX_BARS+1):
            ci = i+s
            if sig=='BUY':
                if l[ci] <= entry-sl: res='LOSS'; pnl=-sl-FRICTION; act=ci; break
                if h[ci] >= entry+tp: res='WIN'; pnl=tp-FRICTION; act=ci; break
            else:
                if h[ci] >= entry+sl: res='LOSS'; pnl=-sl-FRICTION; act=ci; break
                if l[ci] <= entry-tp: res='WIN'; pnl=tp-FRICTION; act=ci; break
        if res=='TIME':
            cx = c[i+MAX_BARS]; raw = (cx-entry) if sig=='BUY' else (entry-cx)
            pnl = raw-FRICTION; res='WIN' if pnl>0.05 else('LOSS' if pnl<-0.05 else 'BEP')
            act=i+MAX_BARS
        
        bal += pnl; eq.append(bal)
        if bal>peak: peak=bal
        d = peak-bal; 
        if d>dd: dd=d
        trades.append({'i':i,'time':td.index[i],'sig':sig,'conf':round(conf,1),'res':res,'pnl':round(pnl,2),'entry':entry,'tp':tp,'sl':sl})
    
    return trades, eq, dd

def sim_poi_v2(clf, feats, td, thresh=56.0, mode='strict'):
    """
    POI v2 Engine:
    - mode='strict': Hanya DEMAND_POI/SUPPLY_POI
    - mode='relaxed': + CLEARANCE (arah tren) + High-Conf override
    """
    c = td['close'].values; h = td['high'].values; l = td['low'].values
    n = len(c)
    probs = clf.predict_proba(td[feats].values)
    poi_zones = td['POI_Zone_v2'].values
    h1_bull = td['Trend_H1_Bull'].values
    
    bal = 500.0; peak = 500.0; dd = 0.0; act = -1; trades = []; eq = [bal]
    
    # Anti-Revenge State
    demand_cd = 0; supply_cd = 0
    CD_BARS = 6  # Cooldown 6 bar = 1.5 jam
    last_sl_dir = None; last_sl_bar = -999; REVENGE_BARS = 4
    
    for i in range(n - MAX_BARS):
        if i <= act:
            if demand_cd > 0: demand_cd -= 1
            if supply_cd > 0: supply_cd -= 1
            continue
        if demand_cd > 0: demand_cd -= 1
        if supply_cd > 0: supply_cd -= 1
        
        p = probs[i]
        if len(p) == 3: pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
        else: continue
        
        sig = None; conf = 0
        if pb >= thresh and pb > ps and pb > pn: sig='BUY'; conf=pb
        elif ps >= thresh and ps > pb and ps > pn: sig='SELL'; conf=ps
        else: continue
        
        zone = poi_zones[i]
        
        # --- POI Filter ---
        ok = False
        if sig == 'BUY' and zone == 'DEMAND_POI':
            ok = True
        elif sig == 'SELL' and zone == 'SUPPLY_POI':
            ok = True
        elif mode == 'relaxed':
            # CLEARANCE: izinkan jika searah tren H1
            if zone == 'CLEARANCE':
                if sig == 'BUY' and h1_bull[i] == 1: ok = True
                elif sig == 'SELL' and h1_bull[i] == 0: ok = True
            # High-confidence override di NO_MANS_LAND
            if not ok and conf >= 62.0:
                # Tapi tetap harus searah H1
                if sig == 'BUY' and h1_bull[i] == 1: ok = True
                elif sig == 'SELL' and h1_bull[i] == 0: ok = True
        
        if not ok: continue
        
        # Anti-Revenge
        if sig == 'BUY' and demand_cd > 0: continue
        if sig == 'SELL' and supply_cd > 0: continue
        if last_sl_dir == sig and (i - last_sl_bar) < REVENGE_BARS: continue
        
        # Dynamic TP/SL v2
        row = td.iloc[i]
        sl, tp = calc_tp_sl_v2(row, sig)
        
        entry = c[i]; res='TIME'; pnl=0
        for s in range(1, MAX_BARS+1):
            ci = i+s
            if sig=='BUY':
                if l[ci] <= entry-sl:
                    res='LOSS'; pnl=-sl-FRICTION; act=ci
                    demand_cd=CD_BARS; last_sl_dir='BUY'; last_sl_bar=ci; break
                if h[ci] >= entry+tp:
                    res='WIN'; pnl=tp-FRICTION; act=ci; break
            else:
                if h[ci] >= entry+sl:
                    res='LOSS'; pnl=-sl-FRICTION; act=ci
                    supply_cd=CD_BARS; last_sl_dir='SELL'; last_sl_bar=ci; break
                if l[ci] <= entry-tp:
                    res='WIN'; pnl=tp-FRICTION; act=ci; break
        
        if res=='TIME':
            cx = c[i+MAX_BARS]; raw = (cx-entry) if sig=='BUY' else (entry-cx)
            pnl = raw-FRICTION; res='WIN' if pnl>0.05 else('LOSS' if pnl<-0.05 else 'BEP')
            act=i+MAX_BARS
        
        bal += pnl; eq.append(bal)
        if bal>peak: peak=bal
        d = peak-bal
        if d>dd: dd=d
        trades.append({'i':i,'time':td.index[i],'sig':sig,'conf':round(conf,1),'res':res,
                       'pnl':round(pnl,2),'entry':entry,'tp':tp,'sl':sl,'zone':zone})
    
    return trades, eq, dd


def sim_poi_v2_dynamic_tp_conservative(clf, feats, td, thresh=56.0):
    """
    POI v2 + Dynamic TP/SL KONSERVATIF:
    - TP/SL berdasarkan ATR tapi SANGAT KETAT
    - TP = 1.5 ATR (realistis 75 menit), SL = 1.0 ATR
    - H1 Macro Guard WAJIB
    - Anti-Revenge Memory aktif
    """
    c = td['close'].values; h = td['high'].values; l = td['low'].values
    n = len(c)
    probs = clf.predict_proba(td[feats].values)
    h1_bull = td['Trend_H1_Bull'].values
    atr_vals = td['ATR_14'].values
    
    bal = 500.0; peak = 500.0; dd = 0.0; act = -1; trades = []; eq = [bal]
    last_sl_dir = None; last_sl_bar = -999
    
    for i in range(n - MAX_BARS):
        if i <= act: continue
        p = probs[i]
        if len(p) == 3: pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
        else: continue
        
        sig = None; conf = 0
        if pb >= thresh and pb > ps and pb > pn: sig='BUY'; conf=pb
        elif ps >= thresh and ps > pb and ps > pn: sig='SELL'; conf=ps
        else: continue
        
        # H1 Macro Guard
        if sig == 'BUY' and h1_bull[i] == 0: continue
        if sig == 'SELL' and h1_bull[i] == 1: continue
        
        # Anti-Revenge (4 bar lockout)
        if last_sl_dir == sig and (i - last_sl_bar) < 4: continue
        
        # ATR-based TP/SL KONSERVATIF
        atr = atr_vals[i]
        sl = max(4.0, min(7.0, 1.0 * atr))   # SL = 1.0 ATR, cap $4-$7
        tp = max(5.0, min(10.0, 1.5 * atr))   # TP = 1.5 ATR, cap $5-$10
        
        entry = c[i]; res='TIME'; pnl=0
        for s in range(1, MAX_BARS+1):
            ci = i+s
            if sig=='BUY':
                if l[ci] <= entry-sl:
                    res='LOSS'; pnl=-sl-FRICTION; act=ci
                    last_sl_dir='BUY'; last_sl_bar=ci; break
                if h[ci] >= entry+tp: res='WIN'; pnl=tp-FRICTION; act=ci; break
            else:
                if h[ci] >= entry+sl:
                    res='LOSS'; pnl=-sl-FRICTION; act=ci
                    last_sl_dir='SELL'; last_sl_bar=ci; break
                if l[ci] <= entry-tp: res='WIN'; pnl=tp-FRICTION; act=ci; break
        
        if res=='TIME':
            cx = c[i+MAX_BARS]; raw = (cx-entry) if sig=='BUY' else (entry-cx)
            pnl = raw-FRICTION; res='WIN' if pnl>0.05 else('LOSS' if pnl<-0.05 else 'BEP')
            act=i+MAX_BARS
        
        bal += pnl; eq.append(bal)
        if bal>peak: peak=bal
        d = peak-bal
        if d>dd: dd=d
        trades.append({'i':i,'time':td.index[i],'sig':sig,'conf':round(conf,1),'res':res,
                       'pnl':round(pnl,2),'entry':entry,'tp':round(tp,2),'sl':round(sl,2)})
    
    return trades, eq, dd


def metrics(trades, dd, label):
    if not trades: return {'label': label, 'total_trades': 0}
    dt = pd.DataFrame(trades); n = len(dt)
    w = len(dt[dt['res']=='WIN']); lo = len(dt[dt['res']=='LOSS']); b = len(dt[dt['res']=='BEP'])
    pnl = dt['pnl'].sum()
    wr = (w/(w+lo)*100) if (w+lo)>0 else 0
    gp = dt[dt['pnl']>0]['pnl'].sum(); gl = abs(dt[dt['pnl']<0]['pnl'].sum())
    pf = (gp/gl) if gl>0 else 99.99
    aw = dt[dt['pnl']>0]['pnl'].mean() if w>0 else 0
    al = dt[dt['pnl']<0]['pnl'].mean() if lo>0 else 0
    exp = pnl/n if n>0 else 0
    return {'label':label,'n':n,'w':w,'l':lo,'b':b,'wr':round(wr,1),'pnl':round(pnl,2),
            'bal':round(500+pnl,2),'roc':round(pnl/5,1),'pf':round(pf,2),'dd':round(dd,2),
            'aw':round(aw,2),'al':round(al,2),'exp':round(exp,2)}

# =============================================================================
# 7. RUN ALL SCENARIOS
# =============================================================================
print("\n" + "="*110)
print("🚀 PENGUJIAN 6 SKENARIO PADA 5.000 CANDLE OOS")
print("="*110)

scenarios = {}

# A: BASELINE MURNI (tanpa filter apapun)
print("\n[1/6] A: Baseline Murni (TP/SL $6.50, tanpa filter)...")
t, e, d = sim_baseline(clf_main, FEATURES_65, test_df, 56.0)
scenarios['A'] = metrics(t, d, "A: Baseline Murni")

# B: BASELINE + H1 MACRO GUARD
print("[2/6] B: Baseline + H1 Macro Guard...")
t, e, d = sim_baseline_h1_filter(clf_main, FEATURES_65, test_df, 56.0)
scenarios['B'] = metrics(t, d, "B: + H1 Macro Guard")

# C: POI STRICT v2 (hanya zona POI, Dynamic TP/SL v2)
print("[3/6] C: POI Strict v2 (Bounce-Confirmed, Dynamic TP/SL capped)...")
t, e, d = sim_poi_v2(clf_main, FEATURES_65, test_df, 56.0, mode='strict')
scenarios['C'] = metrics(t, d, "C: POI Strict v2")

# D: POI RELAXED v2 (POI + CLEARANCE + High-Conf override)
print("[4/6] D: POI Relaxed v2 (POI + Clearance + HC Override)...")
t, e, d = sim_poi_v2(clf_main, FEATURES_65, test_df, 56.0, mode='relaxed')
scenarios['D'] = metrics(t, d, "D: POI Relaxed v2")

# E: H1 Guard + ATR Conservative (tanpa POI)
print("[5/6] E: H1 Guard + ATR Conservative TP/SL...")
t, e, d = sim_poi_v2_dynamic_tp_conservative(clf_main, FEATURES_65, test_df, 56.0)
scenarios['E'] = metrics(t, d, "E: H1 Guard + ATR Conserv")

# F: BASELINE dengan threshold tinggi (60%)
print("[6/6] F: Baseline Sniper (Threshold 60%)...")
t, e, d = sim_baseline_h1_filter(clf_main, FEATURES_65, test_df, 60.0)
scenarios['F'] = metrics(t, d, "F: Sniper 60% + H1 Guard")

# =============================================================================
# 8. CETAK LAPORAN
# =============================================================================
print("\n" + "="*130)
print(f"📊 LAPORAN KOMPREHENSIF v2 | OOS: {test_df.index.min()} → {test_df.index.max()} ({len(test_df):,} candle)")
print(f"   Model: {model_label} | Modal $500 | Lot 0.01 | Friksi $0.35/trade")
print("="*130)

hdr = f"{'Metrik':<25}"
for k in scenarios:
    m = scenarios[k]
    hdr += f" | {m['label']:>20}"
print(hdr)
print("-" * len(hdr))

rows = [
    ('Trades',     'n',   '{:>d}'),
    ('Win/Loss/BEP','',   ''),
    ('Win Rate',    'wr',  '{:>.1f}%'),
    ('Net PnL',     'pnl', '${:>+.2f}'),
    ('Saldo Akhir', 'bal', '${:>.2f}'),
    ('ROC %',       'roc', '{:>+.1f}%'),
    ('Profit Factor','pf', '{:>.2f}'),
    ('Max Drawdown', 'dd', '${:>.2f}'),
    ('Avg Win',      'aw', '${:>+.2f}'),
    ('Avg Loss',     'al', '${:>.2f}'),
    ('Expect/Trade', 'exp','${:>+.2f}'),
]

for label, key, fmt in rows:
    line = f"{label:<25}"
    for k in scenarios:
        m = scenarios[k]
        if label == 'Win/Loss/BEP':
            v = f"{m.get('w',0)}/{m.get('l',0)}/{m.get('b',0)}"
        elif key:
            v = fmt.format(m.get(key, 0))
        else:
            v = ''
        line += f" | {v:>20}"
    print(line)

print("="*130)

# Best scenario
best = max(scenarios.values(), key=lambda x: x.get('pnl', -9999))
worst = min(scenarios.values(), key=lambda x: x.get('pnl', 9999))
print(f"\n🏆 TERBAIK: {best['label']} → PnL ${best['pnl']:+.2f} | WR {best['wr']}% | PF {best['pf']} | {best['n']} trades")
print(f"💀 TERBURUK: {worst['label']} → PnL ${worst['pnl']:+.2f} | WR {worst['wr']}% | {worst['n']} trades")

# Delta analysis vs baseline A
base_pnl = scenarios['A'].get('pnl', 0)
base_wr = scenarios['A'].get('wr', 0)
print(f"\n📊 DELTA ANALISIS vs Baseline A (PnL ${base_pnl:+.2f}, WR {base_wr}%):")
for k in ['B','C','D','E','F']:
    m = scenarios[k]
    dp = m['pnl'] - base_pnl
    dw = m['wr'] - base_wr
    dn = scenarios['A']['n'] - m['n']
    print(f"   {m['label']}: ΔPnL ${dp:+.2f} | ΔWR {dw:+.1f}% | {dn:+d} fewer trades")

# Simpan
ts = datetime.now().strftime("%Y%m%d_%H%M%S")
summary = {'timestamp': ts, 'model': model_label, 'oos': len(test_df), 'scenarios': scenarios}
jp = os.path.join(OUTPUT_DIR, f"poi_v2_backtest_{ts}.json")
with open(jp, 'w') as f:
    json.dump(summary, f, indent=2, default=str)
print(f"\n💾 Disimpan: {jp}")
print("\n✅ PENGUJIAN v2 SELESAI!")
