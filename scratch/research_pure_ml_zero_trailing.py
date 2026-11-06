"""
=============================================================================
RISET PENYEMPURNAAN MODEL PREDIKTIF MURNI (ZERO TRAILING STOP)
=============================================================================
Tujuan:
1. Menghapus 100% trailing stop (Fixed TP/SL murni untuk sidang skripsi).
2. Memperbaiki fungsi objektif model prediktif agar membuang 33.2% WHIPSAW ke Class 0.
3. Menguji apakah model prediktif murni bisa menghasilkan Net Profit positif
   dan Win Rate > 55-60% tanpa bantuan trailing stop sama sekali.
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

print("="*105)
print("🎯 RISET MODEL PREDIKTIF MURNI SKRIPSI (ZERO TRAILING STOP)")
print("   Dataset: 5.000 Candle OOS MT5 | Fixed TP & Fixed SL Murni | Friksi $0.35/trade")
print("="*105)

# 1. KONEKSI & AMBIL DATA MT5
if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("❌ Gagal MT5!"); sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 25000)
rates_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 8000)
mt5.symbol_select("DXY", True)
rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 25000)
mt5.shutdown()

df = pd.DataFrame(rates_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_h1 = pd.DataFrame(rates_h1); df_h1['time'] = pd.to_datetime(df_h1['time'], unit='s'); df_h1.set_index('time', inplace=True)
df_dxy = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_dxy is not None: df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

# 2. FITUR LENGKAP BEBAS BOCOR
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
df['Momentum_Continuation_Bull'] = ((df['close'] > df['open']) & (df['close'].shift(1) > df['open'].shift(1))).astype(int)
df['Momentum_Continuation_Bear'] = ((df['close'] < df['open']) & (df['close'].shift(1) < df['open'].shift(1))).astype(int)

# Multi-Scale & Anti-Chasing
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

# 3. PERBAIKAN FORMULASI TARGET: TRIPLE-BARRIER SEJATI (MEMBUANG WHIPSAW KE KELAS 0)
HORIZON = 8; TP_PTS = 6.50; SL_PTS = 6.50 # Horizon 8 lilin (2 jam) memberikan ruang nafas wajar
c_vals = df_clean['close'].values; h_vals = df_clean['high'].values; l_vals = df_clean['low'].values
n_all  = len(c_vals)
target_pure = np.zeros(n_all, dtype=int)

for i in range(n_all - HORIZON):
    c0 = c_vals[i]
    # Jalur BUY
    b_first = 0
    for s in range(1, HORIZON + 1):
        if h_vals[i + s] >= c0 + TP_PTS and l_vals[i + s] > c0 - SL_PTS:
            b_first = 1; break
        if l_vals[i + s] <= c0 - SL_PTS:
            b_first = -1; break
            
    # Jalur SELL
    s_first = 0
    for s in range(1, HORIZON + 1):
        if l_vals[i + s] <= c0 - TP_PTS and h_vals[i + s] < c0 + SL_PTS:
            s_first = 1; break
        if h_vals[i + s] >= c0 + SL_PTS:
            s_first = -1; break
            
    # Labeling yang ketat: HANYA jika satu sisi menang telak dan sisi lain TIDAK menyentuh batas bahaya
    if b_first == 1 and s_first != 1:
        target_pure[i] = 1 # BUY Murni
    elif s_first == 1 and b_first != 1:
        target_pure[i] = 2 # SELL Murni
    else:
        target_pure[i] = 0 # NOISE / WHIPSAW / STAGNANT

train_y = target_pure[:-test_len]
test_y  = target_pure[-test_len:]

dist = pd.Series(train_y).value_counts(normalize=True)
print(f"📊 Distribusi Target Latih: Class 0 (Noise)={dist.get(0,0)*100:.1f}% | Class 1 (BUY)={dist.get(1,0)*100:.1f}% | Class 2 (SELL)={dist.get(2,0)*100:.1f}%")

# 4. TRAINING MODEL DENGAN REGULARISASI ANTI-OVERFITTING
clf_pure = LGBMClassifier(
    n_estimators=500, learning_rate=0.02, num_leaves=20, min_child_samples=60,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_alpha=2.0, reg_lambda=8.0,
    class_weight=None, random_state=42, verbose=-1
)
clf_pure.fit(train_df[FEATURES_65].values, train_y)
probs = clf_pure.predict_proba(test_df[FEATURES_65].values)

# 5. SIMULATOR PURE FIXED TP/SL (ZERO TRAILING STOP)
FRICTION = 0.35

def sim_pure_fixed(thresh=56.0, tp=6.50, sl=6.50, max_bars=8):
    c = test_df['close'].values; h = test_df['high'].values; l = test_df['low'].values
    n = len(c)
    bal = 500.0; peak = 500.0; dd = 0.0; act = -1; trades = []
    
    for i in range(n - max_bars):
        if i <= act: continue
        p = probs[i]
        pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
        
        sig = None
        # Syarat masuk: Keyakinan melampaui threshold DAN melampaui probabilitas Noise
        if pb >= thresh and pb > ps and pb > pn: sig = 'BUY'
        elif ps >= thresh and ps > pb and ps > pn: sig = 'SELL'
        else: continue
        
        entry = c[i]; pnl = 0; res = 'TIME'
        for s in range(1, max_bars + 1):
            ci = i + s
            if sig == 'BUY':
                if l[ci] <= entry - sl: pnl = -sl - FRICTION; res = 'LOSS'; act = ci; break
                if h[ci] >= entry + tp: pnl = tp - FRICTION; res = 'WIN'; act = ci; break
            else:
                if h[ci] >= entry + sl: pnl = -sl - FRICTION; res = 'LOSS'; act = ci; break
                if l[ci] <= entry - tp: pnl = tp - FRICTION; res = 'WIN'; act = ci; break
                
        if res == 'TIME':
            cx = c[i + max_bars]
            raw = (cx - entry) if sig == 'BUY' else (entry - cx)
            pnl = raw - FRICTION
            res = 'WIN' if pnl > 0.05 else ('LOSS' if pnl < -0.05 else 'BEP')
            act = i + max_bars
            
        bal += pnl
        if bal > peak: peak = bal
        d = peak - bal
        if d > dd: dd = d
        trades.append({'pnl': pnl, 'res': res})
        
    n_t = len(trades)
    if n_t == 0: return 0, 0, 0, 0, 0, 0, 0
    w = sum(1 for t in trades if t['res'] == 'WIN')
    l_c = sum(1 for t in trades if t['res'] == 'LOSS')
    wr = round(w / n_t * 100, 1)
    tot_pnl = round(sum(t['pnl'] for t in trades), 2)
    wins = [t['pnl'] for t in trades if t['pnl'] > 0]
    losses = [abs(t['pnl']) for t in trades if t['pnl'] < 0]
    gw = sum(wins); gl = sum(losses)
    pf = round(gw / gl, 2) if gl > 0 else 99.0
    return n_t, w, l_c, wr, tot_pnl, pf, round(dd, 2)

print("\n" + "="*95)
print(f"{'Konfigurasi Pure Fixed':<40} | {'Trades':<7} | {'W / L':<9} | {'Win Rate':<8} | {'Net PnL':<10} | {'PF':<6} | {'Max DD':<7}")
print("="*95)

tests = [
    ("TP 6.5 / SL 6.5 (Thresh 50%)", 50.0, 6.50, 6.50, 8),
    ("TP 6.5 / SL 6.5 (Thresh 52%)", 52.0, 6.50, 6.50, 8),
    ("TP 6.5 / SL 6.5 (Thresh 54%)", 54.0, 6.50, 6.50, 8),
    ("TP 6.5 / SL 6.5 (Thresh 56%)", 56.0, 6.50, 6.50, 8),
    ("TP 6.5 / SL 6.5 (Thresh 58%)", 58.0, 6.50, 6.50, 8),
    ("TP 6.5 / SL 6.5 (Thresh 60% Sniper)", 60.0, 6.50, 6.50, 8),
    ("TP 8.5 / SL 6.5 (Thresh 54% RRR 1.3)", 54.0, 8.50, 6.50, 8),
    ("TP 8.5 / SL 6.5 (Thresh 56% RRR 1.3)", 56.0, 8.50, 6.50, 8),
    ("TP 8.5 / SL 6.5 (Thresh 58% RRR 1.3)", 58.0, 8.50, 6.50, 8),
    ("TP 8.5 / SL 6.5 (Thresh 60% Sniper RRR 1.3)", 60.0, 8.50, 6.50, 8),
]

for label, th, tp, sl, bar in tests:
    n_t, w, l_c, wr, pnl, pf, dd = sim_pure_fixed(th, tp, sl, bar)
    print(f"{label:<40} | {n_t:<7} | {f'{w}/{l_c}':<9} | {wr:>5.1f}%  | ${pnl:>+8.2f} | {pf:>5.2f} | ${dd:>6.2f}")

print("="*95)
