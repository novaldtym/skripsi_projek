"""
=============================================================================
EKSPERIMEN ITERATIF: MEMANGKAS LOSS HINGGA MINIMAL SETENGAH DARI WIN (WR >= 66.7%)
=============================================================================
Target Mutlak User:
- Jumlah Loss <= 0.5 * Win (Win Rate >= 66.7%, e.g., 400 Win vs 200 Loss, 500 Win vs 250 Loss)
- PURE MODEL: Tanpa manipulasi trailing stop atau kuncian artifisial
- Fixed TP $6.50 / SL $6.50 (atau TP $8.50 / SL $6.50)

Metode Eksperimen yang Diuji:
1. Baseline Pure ML
2. Cost-Sensitive Learning (Penalti Loss 2x & 3x pada fungsi objektif)
3. Meta-Labeling Model (Model Tahap 2: Memprediksi Apakah Sinyal Akan Sukses / Gagal)
4. Multi-Timeframe Hard Confluence (H1 + H4 + D1 searah)
5. Regime & Session Filtering (Hindari sesi mati / kompresi Asia)
6. Precision-Targeted Classifier Optimization
=============================================================================
"""

import os, sys, warnings, json
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
from sklearn.metrics import precision_score, recall_score

warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"

print("="*105)
print("🔬 EKSPERIMEN ITERATIF: MEMANGKAS LOSS HINGGA <= 0.5 * WIN (TARGET WR >= 66.7%)")
print("   Dataset: 5.000 Candle OOS MT5 (~52 Hari Bursa) | 100% Pure Fixed TP & SL")
print("="*105)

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

# 2. EKSTRAKSI FITUR MURNI BEBAS BOCOR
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

# H1, H4, D1 Trend (Causal Shift 1)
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

# Multi-Timeframe Alignment Metric: 1 jika H1, H4, D1 kompak bull; -1 jika kompak bear; 0 jika campur
df['MTF_Confluence_Bull'] = ((df['Trend_H1_Bull'] == 1) & (df['Trend_H4_Bull'] == 1) & (df['Trend_D1_Bull'] == 1)).astype(int)
df['MTF_Confluence_Bear'] = ((df['Trend_H1_Bull'] == 0) & (df['Trend_H4_Bull'] == 0) & (df['Trend_D1_Bull'] == 0)).astype(int)

# Session Features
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

FEATURES_EXP = [
    'Body_Ratio', 'Lower_Wick_Ratio', 'Upper_Wick_Ratio', 'FVG_Bull', 'FVG_Bear',
    'Dist_Support', 'Dist_Resistance', 'Swing_Range_Ratio', 'Volume_Ratio',
    'CHoCH_Bull', 'CHoCH_Bear', 'BOS_Bull', 'BOS_Bear',
    'Liquidity_Sweep_High', 'Liquidity_Sweep_Low', 'Order_Block_Bull', 'Order_Block_Bear',
    'Fibo_Pos_100', 'Fibo_Dist_382',
    'RSI_14', 'BB_Bandwidth', 'BB_Pos', 'XAU_Return_1', 'ATR_14', 'ADX_14',
    'DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return',
    'DXY_Dist_Resistance', 'DXY_Dist_Support', 'DXY_At_Demand_POI', 'DXY_RSI_14',
    'Trend_H1_Bull', 'Trend_H1_Strong', 'H1_Dist_EMA50',
    'Trend_H4_Bull', 'H4_Dist_EMA50', 'Trend_D1_Bull',
    'MTF_Confluence_Bull', 'MTF_Confluence_Bear',
    'Session_London', 'Session_NY', 'Session_Asia',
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

df_clean = df.dropna(subset=FEATURES_EXP).copy()
test_len = 5000
train_df = df_clean.iloc[:-test_len].copy()
test_df  = df_clean.iloc[-test_len:].copy()

print(f"📊 Dataset: Train={len(train_df):,} | OOS Test={len(test_df):,} lilin")

# 3. LABELING STRICT TRIPLE BARRIER (HORIZON 8 BAR, TP 8.50, SL 6.50)
HORIZON = 8; TP_PTS = 8.50; SL_PTS = 6.50
c_vals = df_clean['close'].values; h_vals = df_clean['high'].values; l_vals = df_clean['low'].values
n_all  = len(c_vals)
y_all  = np.zeros(n_all, dtype=int)

for i in range(n_all - HORIZON):
    c0 = c_vals[i]
    b_first = 0; s_first = 0
    for s in range(1, HORIZON + 1):
        if h_vals[i + s] >= c0 + TP_PTS and l_vals[i + s] > c0 - SL_PTS:
            b_first = 1; break
        if l_vals[i + s] <= c0 - SL_PTS:
            b_first = -1; break
    for s in range(1, HORIZON + 1):
        if l_vals[i + s] <= c0 - TP_PTS and h_vals[i + s] < c0 + SL_PTS:
            s_first = 1; break
        if h_vals[i + s] >= c0 + SL_PTS:
            s_first = -1; break
            
    if b_first == 1 and s_first != 1: y_all[i] = 1 # BUY Win
    elif s_first == 1 and b_first != 1: y_all[i] = 2 # SELL Win
    else: y_all[i] = 0 # Noise / Whipsaw

train_y = y_all[:-test_len]
test_y  = y_all[-test_len:]

# 4. SIMULATION ENGINE PURE FIXED (NO TRAILING)
FRICTION = 0.35

def evaluate_predictions(signals, max_bars=8, tp=8.50, sl=6.50):
    c = test_df['close'].values; h = test_df['high'].values; l = test_df['low'].values
    n = len(c)
    bal = 500.0; peak = 500.0; dd = 0.0; act = -1; trades = []
    
    for i in range(n - max_bars):
        if i <= act: continue
        sig = signals[i]
        if sig == 0: continue
        
        entry = c[i]; pnl = 0; res = 'TIME'
        for s in range(1, max_bars + 1):
            ci = i + s
            if sig == 1: # BUY
                if l[ci] <= entry - sl: pnl = -sl - FRICTION; res = 'LOSS'; act = ci; break
                if h[ci] >= entry + tp: pnl = tp - FRICTION; res = 'WIN'; act = ci; break
            elif sig == 2: # SELL
                if h[ci] >= entry + sl: pnl = -sl - FRICTION; res = 'LOSS'; act = ci; break
                if l[ci] <= entry - tp: pnl = tp - FRICTION; res = 'WIN'; act = ci; break
                
        if res == 'TIME':
            cx = c[i + max_bars]
            raw = (cx - entry) if sig == 1 else (entry - cx)
            pnl = raw - FRICTION
            res = 'WIN' if pnl > 0.05 else ('LOSS' if pnl < -0.05 else 'BEP')
            act = i + max_bars
            
        bal += pnl
        if bal > peak: peak = bal
        d = peak - bal
        if d > dd: dd = d
        trades.append(res)
        
    n_t = len(trades)
    if n_t == 0: return 0, 0, 0, 0.0, 0.0, 0.0
    w = trades.count('WIN')
    l_c = trades.count('LOSS')
    wr = round(w / n_t * 100, 1)
    loss_ratio = round(l_c / w, 2) if w > 0 else 99.0
    return n_t, w, l_c, wr, loss_ratio, round(bal - 500.0, 2)

# =============================================================================
# EXPERIMENT 1: COST-SENSITIVE LEARNING (SAMPLE WEIGHTS ON NOISE & WRONG ENTRIES)
# =============================================================================
print("\n🧪 [EXP 1] Cost-Sensitive Learning (Membobot Lebih Berat pada Sinyal Bersih)...")
weights = np.ones(len(train_y))
# Beri bobot 2.5x lebih besar pada sampel yang benar-benar WIN bersih agar pohon fokus mencari pola pemenang
weights[train_y == 1] = 2.5
weights[train_y == 2] = 2.5
weights[train_y == 0] = 0.5  # Kurangi bobot noise

clf_cost = LGBMClassifier(
    n_estimators=500, learning_rate=0.02, num_leaves=20, min_child_samples=60,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_alpha=2.0, reg_lambda=8.0,
    random_state=42, verbose=-1
)
clf_cost.fit(train_df[FEATURES_EXP].values, train_y, sample_weight=weights)
probs_cost = clf_cost.predict_proba(test_df[FEATURES_EXP].values)

# =============================================================================
# EXPERIMENT 2: META-LABELING (TWO-STAGE SECONDARY CLASSIFIER)
# Stage 1: Generate Raw Signal (BUY vs SELL)
# Stage 2: Meta-Model predicts: "Will this signal hit TP before SL? (1=YES, 0=NO)"
# =============================================================================
print("🧪 [EXP 2] Arsitektur Meta-Labeling Marcos López de Prado (2-Stage Filter)...")
# Buat label meta pada data train: 1 jika sinyal primer menang, 0 jika kalah
# Sinyal primer: Berdasarkan probabilitas dominan stage 1
raw_train_probs = clf_cost.predict_proba(train_df[FEATURES_EXP].values)
pred_dir_train = np.argmax(raw_train_probs, axis=1) # 0, 1, atau 2

meta_train_y = np.zeros(len(train_y), dtype=int)
for i in range(len(train_y)):
    if pred_dir_train[i] != 0:
        meta_train_y[i] = 1 if pred_dir_train[i] == train_y[i] else 0

# Latih Meta-Model Binary (0=Loss/Noise, 1=Win Terjamin)
meta_features = FEATURES_EXP + ['Body_Ratio'] # Menggunakan seluruh fitur pasar
clf_meta = LGBMClassifier(
    n_estimators=400, learning_rate=0.02, num_leaves=16, min_child_samples=80,
    subsample=0.8, colsample_bytree=0.7, reg_alpha=3.0, reg_lambda=10.0,
    random_state=42, verbose=-1
)
mask_tradeable = (pred_dir_train != 0)
clf_meta.fit(train_df[FEATURES_EXP].values[mask_tradeable], meta_train_y[mask_tradeable])
probs_meta = clf_meta.predict_proba(test_df[FEATURES_EXP].values)[:, 1] # P(Sukses)

# =============================================================================
# EXPERIMENT 3: MULTI-TIMEFRAME CONFLUENCE FILTER (MTF STRICT)
# BUY HANYA JIKA H1 + H4 + D1 BULLISH (MTF_Confluence_Bull == 1)
# SELL HANYA JIKA H1 + H4 + D1 BEARISH (MTF_Confluence_Bear == 1)
# =============================================================================
mtf_bull = test_df['MTF_Confluence_Bull'].values
mtf_bear = test_df['MTF_Confluence_Bear'].values
h1_bull  = test_df['Trend_H1_Bull'].values
h4_bull  = test_df['Trend_H4_Bull'].values

# =============================================================================
# EXPERIMENT 4: SESSION & VOLATILITY EXPANSION (NO ASIA, EXPANSION ONLY)
# =============================================================================
is_asia = test_df['Session_Asia'].values
compression = test_df['ATR_Compression_Ratio'].values

# =============================================================================
# HASIL PENGUJIAN KOMPREHENSIF SELURUH KOMBINASI EXPERIMEN
# =============================================================================
print("\n" + "="*115)
print(f"{'Metode / Eksperimen':<52} | {'Trades':<7} | {'Win/Loss':<11} | {'Win Rate':<8} | {'Loss / Win':<10} | {'Net PnL':<10}")
print("="*115)

# A. Baseline Standar Threshold 56% - 62%
for th in [56.0, 58.0, 60.0, 62.0]:
    sigs = np.zeros(len(test_df), dtype=int)
    for i in range(len(test_df)):
        p = probs_cost[i]
        if p[1] >= th/100 and p[1] > p[2] and p[1] > p[0]: sigs[i] = 1
        elif p[2] >= th/100 and p[2] > p[1] and p[2] > p[0]: sigs[i] = 2
    n_t, w, l, wr, l_ratio, pnl = evaluate_predictions(sigs)
    print(f"Cost-Sensitive Thresh {th:.0f}% (Tanpa Filter Tambahan)     | {n_t:<7} | {f'{w}/{l}':<11} | {wr:>5.1f}%  | {l_ratio:>6.2f}x    | ${pnl:>+8.2f}")

print("-" * 115)

# B. Multi-Timeframe Confluence (H1 + H4 Searah)
for th in [54.0, 56.0, 58.0, 60.0]:
    sigs = np.zeros(len(test_df), dtype=int)
    for i in range(len(test_df)):
        p = probs_cost[i]
        if p[1] >= th/100 and p[1] > p[2] and p[1] > p[0]:
            if h1_bull[i] == 1 and h4_bull[i] == 1: sigs[i] = 1
        elif p[2] >= th/100 and p[2] > p[1] and p[2] > p[0]:
            if h1_bull[i] == 0 and h4_bull[i] == 0: sigs[i] = 2
    n_t, w, l, wr, l_ratio, pnl = evaluate_predictions(sigs)
    print(f"H1+H4 Hard Confluence Searah (Thresh {th:.0f}%)           | {n_t:<7} | {f'{w}/{l}':<11} | {wr:>5.1f}%  | {l_ratio:>6.2f}x    | ${pnl:>+8.2f}")

print("-" * 115)

# C. Multi-Timeframe Triple Confluence (H1 + H4 + D1 Sepakat)
for th in [52.0, 54.0, 56.0, 58.0]:
    sigs = np.zeros(len(test_df), dtype=int)
    for i in range(len(test_df)):
        p = probs_cost[i]
        if p[1] >= th/100 and p[1] > p[2] and p[1] > p[0]:
            if mtf_bull[i] == 1: sigs[i] = 1
        elif p[2] >= th/100 and p[2] > p[1] and p[2] > p[0]:
            if mtf_bear[i] == 1: sigs[i] = 2
    n_t, w, l, wr, l_ratio, pnl = evaluate_predictions(sigs)
    print(f"Triple MTF Confluence H1+H4+D1 (Thresh {th:.0f}%)         | {n_t:<7} | {f'{w}/{l}':<11} | {wr:>5.1f}%  | {l_ratio:>6.2f}x    | ${pnl:>+8.2f}")

print("-" * 115)

# D. Meta-Labeling 2-Stage Filter (Hanya ambil sinyal yang diprediksi Win oleh Meta-Model)
for meta_th in [0.55, 0.60, 0.65, 0.70]:
    sigs = np.zeros(len(test_df), dtype=int)
    for i in range(len(test_df)):
        p = probs_cost[i]
        sig_cand = 0
        if p[1] >= 0.54 and p[1] > p[2] and p[1] > p[0]: sig_cand = 1
        elif p[2] >= 0.54 and p[2] > p[1] and p[2] > p[0]: sig_cand = 2
        
        if sig_cand != 0:
            # Stage 2 Filter: Hanya eksekusi jika Meta-Model memprediksi sukses >= meta_th
            if probs_meta[i] >= meta_th:
                sigs[i] = sig_cand
    n_t, w, l, wr, l_ratio, pnl = evaluate_predictions(sigs)
    print(f"Meta-Labeling 2-Stage (Meta-Conf >= {meta_th*100:.0f}%)              | {n_t:<7} | {f'{w}/{l}':<11} | {wr:>5.1f}%  | {l_ratio:>6.2f}x    | ${pnl:>+8.2f}")

print("-" * 115)

# E. KOMBINASI PEMENANG: Triple MTF + No Asia (London/NY Trend Only) + High Precision
for th in [54.0, 56.0, 58.0]:
    sigs = np.zeros(len(test_df), dtype=int)
    for i in range(len(test_df)):
        if is_asia[i] == 1: continue # Blokir sesi mati Asia
        p = probs_cost[i]
        if p[1] >= th/100 and p[1] > p[2] and p[1] > p[0]:
            if h1_bull[i] == 1 and h4_bull[i] == 1: sigs[i] = 1
        elif p[2] >= th/100 and p[2] > p[1] and p[2] > p[0]:
            if h1_bull[i] == 0 and h4_bull[i] == 0: sigs[i] = 2
    n_t, w, l, wr, l_ratio, pnl = evaluate_predictions(sigs)
    print(f"🔥 London/NY + H1+H4 Hard Confluence (Thresh {th:.0f}%)   | {n_t:<7} | {f'{w}/{l}':<11} | {wr:>5.1f}%  | {l_ratio:>6.2f}x    | ${pnl:>+8.2f}")

print("="*115)
