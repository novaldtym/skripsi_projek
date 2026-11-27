"""
=============================================================================
PENGUJIAN SOLUSI AKAR MASALAH (ROOT CAUSE MITIGATION) DENGAN TP BESAR REALISTIS
=============================================================================
Target:
- TP $8.50 / SL $6.50 (1.3:1) dan TP $7.50 / SL $6.50 (1.15:1)
- TP LEBIH BESAR DARI SL (Bukan Scalping Asal Biru Close!)
- Menghilangkan Trade Loss yang terbukti disebabkan oleh:
  1. DXY Conflict (52.7% loss)
  2. H4 Counter-Trend (14.5% loss)
  3. Low Volume Exhaustion (18.2% loss)
  4. RSI Overextended (14.5% loss)
  5. Sesi Asia Tipis (41.7% loss)
=============================================================================
"""

import os, sys, warnings
import numpy as np, pandas as pd, MetaTrader5 as mt5
from lightgbm import LGBMClassifier

warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
mt5.initialize(path=MT5_PATH)
symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
r_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 25000)
r_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 8000)
r_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 2500)
mt5.symbol_select("DXY", True)
r_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 25000)
mt5.shutdown()

df = pd.DataFrame(r_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_h1 = pd.DataFrame(r_h1); df_h1['time'] = pd.to_datetime(df_h1['time'], unit='s'); df_h1.set_index('time', inplace=True)
df_h4 = pd.DataFrame(r_h4); df_h4['time'] = pd.to_datetime(df_h4['time'], unit='s'); df_h4.set_index('time', inplace=True)
df_dxy = pd.DataFrame(r_dxy) if r_dxy is not None else None
if df_dxy is not None: df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

# Ekstraksi fitur
range_m15 = (df['high'] - df['low']) + 1e-6
df['Body_Ratio'] = (df['close'] - df['open']).abs() / range_m15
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
body_sz = (df['close'] - df['open']).abs(); avg_body = body_sz.rolling(20, min_periods=1).mean()
imp_up = (df['close'] > df['open']) & (body_sz > 1.5 * avg_body)
imp_dn = (df['close'] < df['open']) & (body_sz > 1.5 * avg_body)
df['Order_Block_Bull'] = ((df['close'] < df['open']).shift(2).fillna(False) & imp_up.fillna(False)).astype(int)
df['Order_Block_Bear'] = ((df['close'] > df['open']).shift(2).fillna(False) & imp_dn.fillna(False)).astype(int)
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

# H1 & H4 Features
h1_m15 = df_h1['close'].reindex(df.index, method='ffill').fillna(method='bfill')
ema50_h1 = h1_m15.ewm(span=50, adjust=False).mean()
ema200_h1 = h1_m15.ewm(span=200, adjust=False).mean()
df['Trend_H1_Bull']   = (h1_m15 > ema50_h1).astype(int)
df['Trend_H1_Strong'] = ((h1_m15 > ema50_h1) & (ema50_h1 > ema200_h1)).astype(int)
df['H1_Dist_EMA50']   = (h1_m15 - ema50_h1) / (h1_m15 + 1e-6)

h4_m15 = df_h4['close'].reindex(df.index, method='ffill').fillna(method='bfill')
ema50_h4 = h4_m15.ewm(span=50, adjust=False).mean()
df['Trend_H4_Bull'] = (h4_m15 > ema50_h4).astype(int)

hours = df.index.hour
df['Hour_Sin'] = np.sin(2 * np.pi * hours / 24.0)
df['Hour_Cos'] = np.cos(2 * np.pi * hours / 24.0)
df['Day_Sin']  = np.sin(2 * np.pi * df.index.dayofweek / 7.0)
df['Day_Cos']  = np.cos(2 * np.pi * df.index.dayofweek / 7.0)

df['Session_Asia']   = ((hours >= 21) | (hours < 7)).astype(int)
df['Session_London'] = ((hours >= 7) & (hours < 13)).astype(int)
df['Session_NY']     = ((hours >= 13) & (hours < 21)).astype(int)

df['Event_NFP'] = 0; df['Event_CPI'] = 0; df['Event_FOMC'] = 0; df['Event_GDP'] = 0; df['News_Shock_Window'] = 0
df['XAU_Return_3'] = df['close'].pct_change(3).fillna(0)
df['XAU_Return_5'] = df['close'].pct_change(5).fillna(0)
df['XAU_Return_10'] = df['close'].pct_change(10).fillna(0)
df['Volume_Ratio_5'] = df[vol_col] / (df[vol_col].rolling(5, min_periods=1).mean() + 1e-6)
df['Volume_Surge_2x'] = (df['Volume_Ratio'] >= 2.0).astype(int)
df['Candle_Speed_1'] = (df['close'] - df['open']).abs() / (df['high'] - df['low'] + 1e-6)
df['Volatility_Burst_3'] = df['ATR_14'] / (df['ATR_14'].shift(3) + 1e-6)

lower_wick = df[['open', 'close']].min(axis=1) - df['low']
upper_wick = df['high'] - df[['open', 'close']].max(axis=1)
candle_range = (df['high'] - df['low']) + 1e-6
df['Reversal_Pinbar_Bull'] = ((lower_wick / candle_range >= 0.60) & (body_sz / candle_range <= 0.25)).astype(int)
df['Reversal_Pinbar_Bear'] = ((upper_wick / candle_range >= 0.60) & (body_sz / candle_range <= 0.25)).astype(int)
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

HORIZON = 8; TP_PTS = 8.50; SL_PTS = 6.50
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
            s_hit = -1; break
            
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

close_test = test_df['close'].values; high_test = test_df['high'].values; low_test = test_df['low'].values
h1_bull = test_df['Trend_H1_Bull'].values
h4_bull = test_df['Trend_H4_Bull'].values
shock = test_df['Candle_Shock_Expansion'].values
overext = test_df['Overextension_EMA9'].values
is_as = test_df['Session_Asia'].values
rsi_vals = test_df['RSI_14'].values
vol_ratios = test_df['Volume_Ratio'].values
dxy_trends = test_df['DXY_Trend'].values
adx_vals = test_df['ADX_14'].values

n = len(close_test)
FRICTION = 0.35

def evaluate_setup(tp_val, sl_val, thresh_val,
                   require_dxy=True, require_h4=True, require_vol=True, require_rsi=True,
                   use_bep_at=0.0): # 0.0 means PURE FIXED TP/SL (Thesis Model)
    act = -1; trades = []
    bal = 500.0; peak = 500.0; dd = 0.0
    
    for i in range(n - HORIZON):
        if i <= act: continue
        # 1. Skip Sesi Asia
        if is_as[i] == 1: continue
        # 2. Skip Shock / Overextension
        if shock[i] >= 1.30 or abs(overext[i]) >= 1.25: continue
        
        # 3. Solusi Forensik: Low Volume Filter
        if require_vol and vol_ratios[i] < 0.70: continue
        
        # 4. Solusi Forensik: RSI Overextended Filter
        if require_rsi:
            if rsi_vals[i] >= 68 or rsi_vals[i] <= 32: continue
            
        # 5. Model Conviction
        p = probs[i]
        pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
        
        sig = None
        if pb >= thresh_val and pb > ps and pb > pn: sig = 'BUY'
        elif ps >= thresh_val and ps > pb and ps > pn: sig = 'SELL'
        else: continue
        
        # 6. Solusi Forensik: H1 Alignment
        if sig == 'BUY' and h1_bull[i] == 0: continue
        if sig == 'SELL' and h1_bull[i] == 1: continue
        
        # 7. Solusi Forensik: H4 Trend Confirmation
        if require_h4:
            if sig == 'BUY' and h4_bull[i] == 0: continue
            if sig == 'SELL' and h4_bull[i] == 1: continue
            
        # 8. Solusi Forensik: DXY Macro Confirmation
        if require_dxy:
            if sig == 'BUY' and dxy_trends[i] == 1: continue # Jangan BUY jika DXY naik
            if sig == 'SELL' and dxy_trends[i] == 0: continue # Jangan SELL jika DXY turun
            
        entry = close_test[i]; pnl = 0.0; res = 'TIME'
        curr_sl = entry - sl_val if sig == 'BUY' else entry + sl_val
        bep_active = False
        
        for s in range(1, HORIZON + 1):
            ci = i + s
            if sig == 'BUY':
                # BEP Check jika diaktifkan (untuk PRO model)
                if use_bep_at > 0 and high_test[ci] >= entry + use_bep_at:
                    bep_active = True
                    curr_sl = entry + 0.10 # Lock modal
                    
                if low_test[ci] <= curr_sl:
                    if bep_active:
                        pnl = 0.10 - FRICTION; res = 'BEP'
                    else:
                        pnl = -sl_val - FRICTION; res = 'LOSS'
                    act = ci; break
                if high_test[ci] >= entry + tp_val:
                    pnl = tp_val - FRICTION; res = 'WIN'; act = ci; break
            else:
                if use_bep_at > 0 and low_test[ci] <= entry - use_bep_at:
                    bep_active = True
                    curr_sl = entry - 0.10
                    
                if high_test[ci] >= curr_sl:
                    if bep_active:
                        pnl = 0.10 - FRICTION; res = 'BEP'
                    else:
                        pnl = -sl_val - FRICTION; res = 'LOSS'
                    act = ci; break
                if low_test[ci] <= entry - tp_val:
                    pnl = tp_val - FRICTION; res = 'WIN'; act = ci; break
                    
        if res == 'TIME':
            cx = close_test[i + HORIZON]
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
    if n_t == 0: return 0, 0, 0, 0, 0.0, 0.0, 0.0, 0.0
    w = trades.count('WIN')
    l_c = trades.count('LOSS')
    b = trades.count('BEP')
    wr = round(w / n_t * 100, 1)
    loss_ratio = round(l_c / w, 2) if w > 0 else 99.0
    return n_t, w, l_c, b, wr, loss_ratio, round(bal - 500.0, 2), round(dd, 2)

print("\n" + "="*125)
print("🎯 UJI LENGKAP PENUMPAS LOSS BERBASIS AKAR MASALAH (TP BESAR REALISTIS: TP $8.50 & TP $7.50 / SL $6.50)")
print("="*125)
print(f"{'Skenario & Solusi':<45} | {'TP / SL':<11} | {'Thresh':<7} | {'Trades':<7} | {'W / L / B':<12} | {'Win Rate':<9} | {'Loss / Win':<11} | {'Net PnL':<10} | {'Max DD':<7}")
print("-" * 125)

grid = [
    # Baseline
    ("1. Baseline London & NY (Tanpa Solusi)", 8.50, 6.50, 57.0, False, False, False, False, 0.0),
    ("2. + DXY Macro Alignment (Cegah 52% Loss)", 8.50, 6.50, 57.0, True, False, False, False, 0.0),
    ("3. + DXY + H4 Trend (Cegah Conflict MTF)", 8.50, 6.50, 57.0, True, True, False, False, 0.0),
    ("4. + DXY + H4 + Volume & RSI Filter (PURE ML)", 8.50, 6.50, 57.0, True, True, True, True, 0.0),
    ("5. PURE ML (Thresh 58% - TP $8.50 / SL $6.50)", 8.50, 6.50, 58.0, True, True, True, True, 0.0),
    ("6. PURE ML (Thresh 60% - TP $8.50 / SL $6.50)", 8.50, 6.50, 60.0, True, True, True, True, 0.0),
    ("7. PURE ML (Thresh 62% - TP $8.50 / SL $6.50)", 8.50, 6.50, 62.0, True, True, True, True, 0.0),
    ("8. PURE ML (Thresh 57% - TP $7.50 / SL $6.50)", 7.50, 6.50, 57.0, True, True, True, True, 0.0),
    ("9. PURE ML (Thresh 58% - TP $7.50 / SL $6.50)", 7.50, 6.50, 58.0, True, True, True, True, 0.0),
    ("10. PURE ML (Thresh 60% - TP $7.50 / SL $6.50)", 7.50, 6.50, 60.0, True, True, True, True, 0.0),
    # PRO Model dengan BEP Protection saat floating profit +$4.50
    ("11. PRO MODEL (+BEP Lock @ +$4.50 TP $8.50)", 8.50, 6.50, 57.0, True, True, True, True, 4.50),
    ("12. PRO MODEL (+BEP Lock @ +$4.50 TP $8.50)", 8.50, 6.50, 58.0, True, True, True, True, 4.50),
    ("13. PRO MODEL (+BEP Lock @ +$4.00 TP $7.50)", 7.50, 6.50, 57.0, True, True, True, True, 4.00),
    ("14. PRO MODEL (+BEP Lock @ +$4.00 TP $7.50)", 7.50, 6.50, 58.0, True, True, True, True, 4.00),
]

for label, tp, sl, th, dxy_opt, h4_opt, vol_opt, rsi_opt, bep_opt in grid:
    n_t, w, l, b, wr, l_rat, pnl, dd = evaluate_setup(tp, sl, th, dxy_opt, h4_opt, vol_opt, rsi_opt, bep_opt)
    target_hit = "🏆 [LOSS <= 0.50 WIN]" if l_rat <= 0.50 else ""
    tpsl_str = f"${tp:.2f}/${sl:.2f}"
    wlb_str = f"{w}/{l}/{b}"
    print(f"{label:<45} | {tpsl_str:<11} | {th:>4.1f}%  | {n_t:<7} | {wlb_str:<12} | {wr:>6.1f}%  | {l_rat:>6.2f}x      | ${pnl:>+8.2f} | ${dd:>5.2f} {target_hit}")

print("="*125)
