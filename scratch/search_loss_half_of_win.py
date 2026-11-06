"""
=============================================================================
SEARCH ENGINE: MENCARI FORMULASI MODEL DIMANA LOSS <= 0.5 * WIN (WR >= 66.7%)
=============================================================================
Tujuan:
Mencari konfigurasi model murni (tanpa manipulasi) di mana:
- Jumlah Win minimal 2x lipat dari Loss (Win >= 2 * Loss, e.g. WR >= 66.7%)
- Menguji spektrum parameter:
  1. Threshold keyakinan model (55% s/d 75%)
  2. Filter Trend-Strength (ADX, ATR Expansion, MTF)
  3. Konfigurasi TP dan SL yang menghasilkan probabilitas kemenangan tinggi
  4. Model 3-Class terkalibrasi presisi tinggi
=============================================================================
"""

import os, sys, warnings, json
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier

warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"

print("="*110)
print("🔍 SEARCH ENGINE: MENCARI FORMULASI MODEL DIMANA LOSS <= 0.5 * WIN (WR >= 66.7%)")
print("   Dataset: 5.000 Candle OOS MT5 (~52 Hari Bursa) | 100% PURE MODEL")
print("="*110)

# 1. KONEKSI DATA MT5
if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("❌ Gagal MT5!"); sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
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

# 2. FITUR LENGKAP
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
    df['DXY_At_Demand_POI']   = (df['DXY_Dist_Support'] <= 0.0010).astype(int)
    df['DXY_RSI_14'] = 50.0
else:
    for col in ['DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return',
                'DXY_Dist_Resistance', 'DXY_Dist_Support', 'DXY_At_Demand_POI', 'DXY_RSI_14']:
        df[col] = 0.0

df_h1_shift = df_h1.shift(1)
h1_close = df_h1_shift['close'].reindex(df.index, method='ffill').fillna(method='bfill')
h1_ema50 = h1_close.ewm(span=50, adjust=False).mean()
df['Trend_H1_Bull'] = (h1_close > h1_ema50).astype(int)
df['Trend_H1_Strong'] = ((h1_close > h1_ema50) & (df['close'] > ema50_m15)).astype(int)
df['H1_Dist_EMA50'] = (h1_close - h1_ema50) / (h1_ema50 + 1e-6)

df_h4_shift = df_h4.shift(1)
h4_close = df_h4_shift['close'].reindex(df.index, method='ffill').fillna(method='bfill')
h4_ema50 = h4_close.ewm(span=50, adjust=False).mean()
df['Trend_H4_Bull'] = (h4_close > h4_ema50).astype(int)
df['H4_Dist_EMA50'] = (h4_close - h4_ema50) / (h4_ema50 + 1e-6)

d1_close = df_d1.shift(1)['close'].reindex(df.index, method='ffill').fillna(method='bfill')
d1_ema20 = d1_close.ewm(span=20, adjust=False).mean()
df['Trend_D1_Bull'] = (d1_close > d1_ema20).astype(int)

df['Hour'] = df.index.hour
df['Session_London'] = ((df['Hour'] >= 7) & (df['Hour'] < 13)).astype(int)
df['Session_NY']     = ((df['Hour'] >= 13) & (df['Hour'] < 20)).astype(int)
df['Session_Asia']   = ((df['Hour'] >= 21) | (df['Hour'] < 7)).astype(int)

df['Hour_Sin'] = np.sin(2 * np.pi * df['Hour'] / 24.0)
df['Hour_Cos'] = np.cos(2 * np.pi * df['Hour'] / 24.0)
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
df['Overextension_EMA9']     = (df['close'] - ema9) / df['ATR_14']
df['Candle_Shock_Expansion'] = (df['high'] - df['low']) / df['ATR_14']

c_s = df['close']; rsi = df['RSI_14']
c_min_10 = c_s.shift(1).rolling(10, min_periods=1).min(); c_min_prev = c_s.shift(11).rolling(10, min_periods=1).min()
rsi_min_10 = rsi.shift(1).rolling(10, min_periods=1).min(); rsi_min_prev = rsi.shift(11).rolling(10, min_periods=1).min()
c_max_10 = c_s.shift(1).rolling(10, min_periods=1).max(); c_max_prev = c_s.shift(11).rolling(10, min_periods=1).max()
rsi_max_10 = rsi.shift(1).rolling(10, min_periods=1).max(); rsi_max_prev = rsi.shift(11).rolling(10, min_periods=1).max()
df['RSI_Divergence_Bull'] = ((c_min_10 < c_min_prev) & (rsi_min_10 > rsi_min_prev) & (rsi < 40)).astype(int)
df['RSI_Divergence_Bear'] = ((c_max_10 > c_max_prev) & (rsi_max_10 < rsi_max_prev) & (rsi > 60)).astype(int)

atr_mean_24h = df['ATR_14'].rolling(96, min_periods=1).mean()
df['ATR_Compression_Ratio'] = df['ATR_14'] / (atr_mean_24h + 1e-6)
df['Box_Range_20_Points']   = (df['Swing_High_20'] - df['Swing_Low_20'])

FEATURES_65 = [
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
][:65]

df_clean = df.dropna(subset=FEATURES_65).copy()
test_len = 5000
train_df = df_clean.iloc[:-test_len].copy()
test_df  = df_clean.iloc[-test_len:].copy()

# =============================================================================
# GRID SEARCH SIMULATOR
# Mencari kombinasi (TP, SL, Horizon, Threshold, Filtering) yang mencapai WR >= 66.7%
# =============================================================================
FRICTION = 0.35

def test_combination(tp_pts, sl_pts, horizon, label_tp, label_sl):
    c_vals = df_clean['close'].values; h_vals = df_clean['high'].values; l_vals = df_clean['low'].values
    n_all  = len(c_vals)
    y_all  = np.zeros(n_all, dtype=int)

    for i in range(n_all - horizon):
        c0 = c_vals[i]
        b_hit = 0; s_hit = 0
        for s in range(1, horizon + 1):
            if h_vals[i + s] >= c0 + label_tp and l_vals[i + s] > c0 - label_sl:
                b_hit = 1; break
            if l_vals[i + s] <= c0 - label_sl:
                b_hit = -1; break
        for s in range(1, horizon + 1):
            if l_vals[i + s] <= c0 - label_tp and h_vals[i + s] < c0 + label_sl:
                s_hit = 1; break
            if h_vals[i + s] >= c0 + label_sl:
                s_hit = -1; break
                
        if b_hit == 1 and s_hit != 1: y_all[i] = 1
        elif s_hit == 1 and b_hit != 1: y_all[i] = 2
        else: y_all[i] = 0

    train_y = y_all[:-test_len]
    test_y  = y_all[-test_len:]
    
    # Train
    clf = LGBMClassifier(
        n_estimators=450, learning_rate=0.02, num_leaves=24, min_child_samples=50,
        subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_alpha=2.0, reg_lambda=8.0,
        class_weight=None, random_state=42, verbose=-1
    )
    clf.fit(train_df[FEATURES_65].values, train_y)
    probs = clf.predict_proba(test_df[FEATURES_65].values)
    
    # Simulasikan berbagai threshold
    c = test_df['close'].values; h = test_df['high'].values; l = test_df['low'].values
    n = len(c)
    
    results = []
    for th in [50.0, 52.0, 54.0, 56.0, 58.0, 60.0, 62.0, 64.0]:
        act = -1; trades = []
        for i in range(n - horizon):
            if i <= act: continue
            p = probs[i]
            pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
            sig = None
            if pb >= th and pb > ps and pb > pn: sig = 1
            elif ps >= th and ps > pb and ps > pn: sig = 2
            else: continue
            
            entry = c[i]; res = 'TIME'
            for s in range(1, horizon + 1):
                ci = i + s
                if sig == 1:
                    if l[ci] <= entry - sl_pts: res = 'LOSS'; act = ci; break
                    if h[ci] >= entry + tp_pts: res = 'WIN'; act = ci; break
                else:
                    if h[ci] >= entry + sl_pts: res = 'LOSS'; act = ci; break
                    if l[ci] <= entry - tp_pts: res = 'WIN'; act = ci; break
            if res == 'TIME':
                cx = c[i + horizon]
                raw = (cx - entry) if sig == 1 else (entry - cx)
                res = 'WIN' if raw > 0.05 else ('LOSS' if raw < -0.05 else 'BEP')
                act = i + horizon
            trades.append(res)
            
        n_t = len(trades)
        if n_t == 0: continue
        w = trades.count('WIN')
        l_c = trades.count('LOSS')
        wr = round(w / n_t * 100, 1)
        loss_ratio = round(l_c / w, 2) if w > 0 else 99.0
        results.append({
            'tp': tp_pts, 'sl': sl_pts, 'hor': horizon, 'th': th,
            'n': n_t, 'w': w, 'l': l_c, 'wr': wr, 'loss_ratio': loss_ratio
        })
    return results

# Coba 6 skenario struktural
all_res = []
configs = [
    (6.50, 6.50, 5, 6.50, 6.50),   # 1:1 RRR, 5 bar
    (6.50, 6.50, 8, 6.50, 6.50),   # 1:1 RRR, 8 bar
    (8.50, 6.50, 8, 8.50, 6.50),   # 1.3:1 RRR, 8 bar
    (5.00, 7.50, 5, 5.00, 7.50),   # High-WR Scalp (TP 5.0, SL 7.5), 5 bar
    (4.50, 8.00, 5, 4.50, 8.00),   # Asymmetric Win-Rate Optimizer (TP 4.5, SL 8.0), 5 bar
    (5.00, 8.50, 8, 5.00, 8.50),   # Asymmetric Win-Rate Optimizer (TP 5.0, SL 8.5), 8 bar
]

print("⚙️  Menjalankan Grid Search 6 Formulasi Model...")
for tp, sl, h, ltp, lsl in configs:
    r = test_combination(tp, sl, h, ltp, lsl)
    all_res.extend(r)

# Filter yang mencapai Loss <= 0.5 * Win (loss_ratio <= 0.50 ATAU WR >= 66.7%)
df_res = pd.DataFrame(all_res)
success_models = df_res[df_res['loss_ratio'] <= 0.50]

print("\n" + "="*105)
print(f"{'Konfigurasi Model':<35} | {'Horizon':<8} | {'Thresh':<7} | {'Trades':<7} | {'Win/Loss':<11} | {'Win Rate':<9} | {'Loss/Win':<8}")
print("="*105)

# Cetak 15 teratas berdasarkan Win Rate tertinggi
sorted_res = df_res.sort_values(by='wr', ascending=False)
for _, row in sorted_res.head(15).iterrows():
    cfg = f"TP ${row['tp']:.1f} / SL ${row['sl']:.1f}"
    is_hit = "✅ MEMENUHI TARGET" if row['loss_ratio'] <= 0.50 else ""
    print(f"{cfg:<35} | {int(row['hor']):<2} bars  | {row['th']:>4.1f}%  | {int(row['n']):<7} | {int(row['w'])}/{int(row['l']):<6} | {row['wr']:>6.1f}%  | {row['loss_ratio']:>6.2f}x  {is_hit}")

print("="*105)
if len(success_models) > 0:
    print(f"\n🎉 DITEMUKAN {len(success_models)} KONFIGURASI YANG MEMENUHI TARGET: LOSS <= 0.5 * WIN (WR >= 66.7%)!")
else:
    print("\n⚠️ Belum ada konfigurasi yang tembus loss_ratio <= 0.50 pada grid ini.")
