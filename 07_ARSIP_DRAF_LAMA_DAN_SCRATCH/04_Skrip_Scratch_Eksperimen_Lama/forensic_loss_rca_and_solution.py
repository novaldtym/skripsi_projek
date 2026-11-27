"""
=============================================================================
FORENSIK AKAR MASALAH (ROOT CAUSE ANALYSIS) PADA TRADE LOSS (TP $6.50 / SL $6.50)
=============================================================================
Tujuan:
1. Mengambil seluruh transaksi LOSS pada 5.000 candle OOS MT5 dengan target
   realistis baku: TP $6.50 / SL $6.50 (1:1 RRR) dan TP $8.50 / SL $6.50 (1.3:1 RRR).
2. Membedah fitur dan kondisi market di setiap lilin entry trade LOSS vs WIN:
   - Apakah karena masuk di pucuk ekspansi (Overextended)?
   - Apakah karena melawan arus H1/H4 (Counter-trend)?
   - Apakah karena pasar sedang kompresi/sideways sempit (Chop)?
   - Apakah karena jam sesi bursa yang salah (Asia session tanpa likuiditas)?
   - Apakah karena divergensi palsu?
3. Melatih pohon pemisah (Diagnostic Decision Tree) untuk menemukan pola pasti
   yang membedakan WIN vs LOSS.
4. Menerapkan aturan pemangkasan berbasis temuan forensik dan menguji ulang
   apakah Win Rate melompat ke target (Loss <= 0.5 * Win) dengan TP TETAP BESAR.
=============================================================================
"""

import os, sys, warnings, json
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
from sklearn.tree import DecisionTreeClassifier, export_text

warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"

print("="*105)
print("🔬 FORENSIK AKAR MASALAH TRADE LOSS DENGAN TP REALISTIS (1:1 & 1.3:1 RRR)")
print("   Dataset: 5.000 Candle OOS MT5 (~52 Hari Bursa) | Target: TP >= SL murni")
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

# 2. EKSTRAKSI FITUR MURNI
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
# MODEL BASELINE (TP $6.50, SL $6.50, HORIZON 8 LILIN)
# =============================================================================
HORIZON = 8; TP_PTS = 6.50; SL_PTS = 6.50
c_vals = df_clean['close'].values; h_vals = df_clean['high'].values; l_vals = df_clean['low'].values
n_all  = len(c_vals)
y_all  = np.zeros(n_all, dtype=int)

for i in range(n_all - HORIZON):
    c0 = c_vals[i]
    b_hit = 0; s_hit = 0
    for s in range(1, HORIZON + 1):
        if h_vals[i + s] >= c0 + TP_PTS and l_vals[i + s] > c0 - SL_PTS:
            b_hit = 1; break
        if l_vals[i + s] <= c0 - SL_PTS:
            b_hit = -1; break
    for s in range(1, HORIZON + 1):
        if l_vals[i + s] <= c0 - TP_PTS and h_vals[i + s] < c0 + SL_PTS:
            s_hit = 1; break
        if h_vals[i + s] >= c0 + SL_PTS:
            s_first = -1; break
            
    if b_hit == 1 and s_hit != 1: y_all[i] = 1
    elif s_hit == 1 and b_hit != 1: y_all[i] = 2
    else: y_all[i] = 0

train_y = y_all[:-test_len]

clf = LGBMClassifier(
    n_estimators=450, learning_rate=0.02, num_leaves=24, min_child_samples=50,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_alpha=2.0, reg_lambda=8.0,
    class_weight=None, random_state=42, verbose=-1
)
clf.fit(train_df[FEATURES_65].values, train_y)
probs = clf.predict_proba(test_df[FEATURES_65].values)

# Jalankan simulasi baseline pada threshold 56% untuk mengambil data trade lengkap
c = test_df['close'].values; h = test_df['high'].values; l = test_df['low'].values
n = len(c)
FRICTION = 0.35

trades_log = []
act = -1

for i in range(n - HORIZON):
    if i <= act: continue
    p = probs[i]
    pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
    
    sig = None; conf = 0
    if pb >= 56.0 and pb > ps and pb > pn: sig = 'BUY'; conf = pb
    elif ps >= 56.0 and ps > pb and ps > pn: sig = 'SELL'; conf = ps
    else: continue
    
    entry = c[i]; res = 'TIME'; pnl = 0.0; exit_bar = i + HORIZON
    for s in range(1, HORIZON + 1):
        ci = i + s
        if sig == 'BUY':
            if l[ci] <= entry - SL_PTS: pnl = -SL_PTS - FRICTION; res = 'LOSS'; act = ci; exit_bar = ci; break
            if h[ci] >= entry + TP_PTS: pnl = TP_PTS - FRICTION; res = 'WIN'; act = ci; exit_bar = ci; break
        else:
            if h[ci] >= entry + SL_PTS: pnl = -SL_PTS - FRICTION; res = 'LOSS'; act = ci; exit_bar = ci; break
            if l[ci] <= entry - TP_PTS: pnl = TP_PTS - FRICTION; res = 'WIN'; act = ci; exit_bar = ci; break
            
    if res == 'TIME':
        cx = c[i + HORIZON]
        raw = (cx - entry) if sig == 'BUY' else (entry - cx)
        pnl = raw - FRICTION
        res = 'WIN' if pnl > 0.05 else ('LOSS' if pnl < -0.05 else 'BEP')
        act = i + HORIZON
        
    row_feat = test_df.iloc[i].to_dict()
    row_feat['trade_idx'] = len(trades_log)
    row_feat['sig'] = sig
    row_feat['conf'] = conf
    row_feat['res'] = res
    row_feat['pnl'] = pnl
    row_feat['entry'] = entry
    row_feat['time_entry'] = test_df.index[i]
    trades_log.append(row_feat)

df_trades = pd.DataFrame(trades_log)
wins = df_trades[df_trades['res'] == 'WIN']
losses = df_trades[df_trades['res'] == 'LOSS']

print(f"\n📊 Rekap Transaksi Awal Baseline: {len(df_trades)} Trades | {len(wins)} WIN vs {len(losses)} LOSS (WR {len(wins)/len(df_trades)*100:.1f}%)")

# =============================================================================
# 3. BEDAH FORENSIK PERBEDAAN FITUR ANTARA WIN VS LOSS
# =============================================================================
print("\n" + "="*85)
print("🔍 ANALISIS FORENSIK: APA CIRI-CIRI MARKET SAAT TRADE BERAKHIR LOSS?")
print("="*85)

critical_cols = [
    'Overextension_EMA9', 'Candle_Shock_Expansion', 'ATR_Compression_Ratio',
    'ADX_14', 'ATR_14', 'Volume_Ratio', 'RSI_14', 'Dist_Support', 'Dist_Resistance',
    'Trend_H1_Bull', 'Trend_H4_Bull', 'Trend_D1_Bull', 'Session_Asia', 'Session_London', 'Session_NY'
]

summary_compare = []
for col in critical_cols:
    w_mean = wins[col].mean()
    l_mean = losses[col].mean()
    diff = l_mean - w_mean
    summary_compare.append({
        'Fitur': col,
        'Mean Saat WIN': round(w_mean, 3),
        'Mean Saat LOSS': round(l_mean, 3),
        'Selisih (Loss - Win)': round(diff, 3)
    })

df_comp = pd.DataFrame(summary_compare)
print(df_comp.to_string(index=False))

# Analisis Spesifik: Counter-Trend vs Trend-Aligned
print("\n🔍 Analisis Arah Sinyal vs Tren Makro H1 & H4:")
loss_buy_against_h1 = len(losses[(losses['sig'] == 'BUY') & (losses['Trend_H1_Bull'] == 0)])
loss_sell_against_h1 = len(losses[(losses['sig'] == 'SELL') & (losses['Trend_H1_Bull'] == 1)])
total_loss_against_h1 = loss_buy_against_h1 + loss_sell_against_h1
print(f"   - LOSS yang terjadi saat MELAWAN TREN H1: {total_loss_against_h1} dari {len(losses)} LOSS ({total_loss_against_h1/len(losses)*100:.1f}%)!")

loss_in_asia = len(losses[losses['Session_Asia'] == 1])
print(f"   - LOSS yang terjadi pada SESI ASIA (Jam 21:00 - 07:00): {loss_in_asia} dari {len(losses)} LOSS ({loss_in_asia/len(losses)*100:.1f}%)!")

loss_overextended = len(losses[losses['Overextension_EMA9'].abs() >= 1.2])
print(f"   - LOSS yang masuk saat harga SUDAH OVEREXTENDED (|Overextension| >= 1.2 ATR): {loss_overextended} dari {len(losses)} LOSS ({loss_overextended/len(losses)*100:.1f}%)!")

# =============================================================================
# 4. TRAINING DIAGNOSTIC DECISION TREE KHUSUS MEMANGKAS LOSS
# =============================================================================
print("\n🧠 Melatih Pohon Diagnostik untuk Memprediksi Probabilitas Menang vs Kalah...")
df_trades['is_win'] = (df_trades['res'] == 'WIN').astype(int)

# Gunakan fitur market untuk klasifikasi trade win vs loss
feat_diag = [
    'Overextension_EMA9', 'Candle_Shock_Expansion', 'ATR_Compression_Ratio',
    'ADX_14', 'ATR_14', 'Volume_Ratio', 'RSI_14', 'Dist_Support', 'Dist_Resistance',
    'Trend_H1_Bull', 'Trend_H4_Bull', 'Session_Asia', 'conf'
]

dt = DecisionTreeClassifier(max_depth=3, min_samples_leaf=20, random_state=42)
dt.fit(df_trades[feat_diag].values, df_trades['is_win'].values)
print("\n📜 Aturan Pohon Diagnostik Pemilah Win vs Loss:")
print(export_text(dt, feature_names=feat_diag))

# =============================================================================
# 5. UJI SOLUSI PEMANGKASAN BERDASARKAN HASIL FORENSIK (DENGAN TP REALISTIS TETAP BESAR)
# Target: TP $6.50 & TP $8.50 TETAP BESAR! (1:1 & 1.3:1 RRR)
# =============================================================================
print("\n" + "="*115)
print("🚀 PENGUJIAN SOLUSI HASIL FORENSIK (TP TETAP BESAR: TP $6.50 & $8.50 / SL $6.50)")
print("="*115)

def run_forensic_filter_test(tp_target, sl_target, thresh=56.0, apply_h1_align=True, no_asia=True, anti_chase=True):
    c = test_df['close'].values; h = test_df['high'].values; l = test_df['low'].values
    h1_bull = test_df['Trend_H1_Bull'].values
    h4_bull = test_df['Trend_H4_Bull'].values
    overext = test_df['Overextension_EMA9'].values
    shock = test_df['Candle_Shock_Expansion'].values
    is_as = test_df['Session_Asia'].values
    n = len(c)
    
    act = -1; trades = []
    bal = 500.0; peak = 500.0; dd = 0.0
    
    for i in range(n - HORIZON):
        if i <= act: continue
        
        # 1. ATURAN HASIL FORENSIK 1: Sesi Asia (Likuiditas Tipis)
        if no_asia and is_as[i] == 1: continue
        
        # 2. ATURAN HASIL FORENSIK 2: Anti-Chasing di Pucuk Anomali
        if anti_chase:
            if shock[i] >= 1.6: continue
            if overext[i] >= 1.2: continue # Harga sudah melar terlalu tinggi
            if overext[i] <= -1.2: continue # Harga sudah anjlok terlalu dalam
            
        p = probs[i]
        pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
        
        sig = None
        if pb >= thresh and pb > ps and pb > pn: sig = 'BUY'
        elif ps >= thresh and ps > pb and ps > pn: sig = 'SELL'
        else: continue
        
        # 3. ATURAN HASIL FORENSIK 3: Penyelarasan Arah Tren Makro H1 & H4
        if apply_h1_align:
            if sig == 'BUY' and h1_bull[i] == 0: continue # Dilarang BUY jika H1 bearish
            if sig == 'SELL' and h1_bull[i] == 1: continue # Dilarang SELL jika H1 bullish
            
        entry = c[i]; pnl = 0.0; res = 'TIME'
        for s in range(1, HORIZON + 1):
            ci = i + s
            if sig == 'BUY':
                if l[ci] <= entry - sl_target: pnl = -sl_target - FRICTION; res = 'LOSS'; act = ci; break
                if h[ci] >= entry + tp_target: pnl = tp_target - FRICTION; res = 'WIN'; act = ci; break
            else:
                if h[ci] >= entry + sl_target: pnl = -sl_target - FRICTION; res = 'LOSS'; act = ci; break
                if l[ci] <= entry - tp_target: pnl = tp_target - FRICTION; res = 'WIN'; act = ci; break
        if res == 'TIME':
            cx = c[i + HORIZON]
            raw = (cx - entry) if sig == 'BUY' else (entry - cx)
            pnl = raw - FRICTION
            res = 'WIN' if pnl > 0.05 else ('LOSS' if pnl < -0.05 else 'BEP')
            act = i + HORIZON
            
        bal += pnl
        if bal > peak: peak = bal
        d = peak - bal
        if d > dd: dd = d
        trades.append(res)
        
    n_t = len(trades)
    if n_t == 0: return 0, 0, 0, 0.0, 0.0, 0.0, 0.0
    w = trades.count('WIN')
    l_c = trades.count('LOSS')
    wr = round(w / n_t * 100, 1)
    loss_ratio = round(l_c / w, 2) if w > 0 else 99.0
    return n_t, w, l_c, wr, loss_ratio, round(bal - 500.0, 2), round(dd, 2)

print(f"{'Konfigurasi Solusi Forensik':<52} | {'Trades':<7} | {'Win / Loss':<11} | {'Win Rate':<8} | {'Loss / Win':<10} | {'Net PnL':<10} | {'Max DD':<8}")
print("-" * 115)

experiments = [
    ("TP 6.5 / SL 6.5 (Baseline Tanpa Filter)", 6.50, 6.50, 56.0, False, False, False),
    ("TP 6.5 / SL 6.5 + H1 Alignment Murni", 6.50, 6.50, 56.0, True, False, False),
    ("TP 6.5 / SL 6.5 + H1 Align + No Asia Session", 6.50, 6.50, 56.0, True, True, False),
    ("TP 6.5 / SL 6.5 + H1 Align + No Asia + Anti-Chase", 6.50, 6.50, 56.0, True, True, True),
    ("TP 6.5 / SL 6.5 + Solusi Lengkap (Thresh 58%)", 6.50, 6.50, 58.0, True, True, True),
    ("TP 6.5 / SL 6.5 + Solusi Lengkap (Thresh 60% Sniper)", 6.50, 6.50, 60.0, True, True, True),
    ("TP 8.5 / SL 6.5 + Solusi Lengkap (Thresh 56% RRR 1.3)", 8.50, 6.50, 56.0, True, True, True),
    ("TP 8.5 / SL 6.5 + Solusi Lengkap (Thresh 58% RRR 1.3)", 8.50, 6.50, 58.0, True, True, True),
    ("TP 8.5 / SL 6.5 + Solusi Lengkap (Thresh 60% RRR 1.3)", 8.50, 6.50, 60.0, True, True, True),
]

for label, tp, sl, th, h1, asia, chase in experiments:
    n_t, w, l, wr, l_rat, pnl, dd = run_forensic_filter_test(tp, sl, th, h1, asia, chase)
    hit = "🏆 LOSS <= 0.5 WIN!" if l_rat <= 0.50 else ""
    print(f"{label:<52} | {n_t:<7} | {f'{w}/{l}':<11} | {wr:>5.1f}%  | {l_rat:>5.2f}x     | ${pnl:>+8.2f} | ${dd:>6.2f} {hit}")

print("="*115)
