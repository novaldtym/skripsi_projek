import sys, os, time, warnings
warnings.filterwarnings('ignore')
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
import lightgbm as lgb
from lightgbm import LGBMClassifier
from xgboost import XGBClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, log_loss
)

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"

print("1. Menghubungkan ke MT5...")
if not mt5.initialize(path=MT5_PATH):
    print("MT5 Init Gagal")
    sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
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
df_dxy = pd.DataFrame(rates_dxy); df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

print("2. Menghitung 65 Fitur...")
# Candlestick
range_c = (df['high'] - df['low']) + 1e-6
df['Body_Ratio'] = (df['close'] - df['open']).abs() / range_c
df['Lower_Wick_Ratio'] = (df[['open', 'close']].min(axis=1) - df['low']) / range_c
df['Upper_Wick_Ratio'] = (df['high'] - df[['open', 'close']].max(axis=1)) / range_c

# SMC Imbalance
df['FVG_Bull'] = (df['low'] > df['high'].shift(2)).astype(int)
df['FVG_Bear'] = (df['high'] < df['low'].shift(2)).astype(int)

# Swings
sw_hi_20 = df['high'].shift(1).rolling(20, min_periods=1).max()
sw_lo_20 = df['low'].shift(1).rolling(20, min_periods=1).min()
df['Dist_Support']    = (df['close'] - sw_lo_20) / df['close']
df['Dist_Resistance'] = (sw_hi_20 - df['close']) / df['close']

# SMC Structure
df['BOS_Bull'] = (df['close'] > sw_hi_20).astype(int)
df['BOS_Bear'] = (df['close'] < sw_lo_20).astype(int)
trend_pct = df['close'].pct_change(20).fillna(0)
df['CHoCH_Bull'] = ((df['close'] > sw_hi_20) & (trend_pct < 0)).astype(int)
df['CHoCH_Bear'] = ((df['close'] < sw_lo_20) & (trend_pct > 0)).astype(int)

# Liquidity Sweeps
df['Liquidity_Sweep_High'] = ((df['high'] > sw_hi_20) & (df['close'] < sw_hi_20)).astype(int)
df['Liquidity_Sweep_Low']  = ((df['low'] < sw_lo_20) & (df['close'] > sw_lo_20)).astype(int)

# Order Blocks
ob_bull_cand = (df['close'].shift(1) < df['open'].shift(1)) & (df['close'] > df['open']) & (df['close'] > df['high'].shift(1))
ob_bear_cand = (df['close'].shift(1) > df['open'].shift(1)) & (df['close'] < df['open']) & (df['close'] < df['low'].shift(1))
df['Order_Block_Bull'] = ob_bull_cand.shift(1).fillna(0).astype(int)
df['Order_Block_Bear'] = ob_bear_cand.shift(1).fillna(0).astype(int)

# Fibonacci
sw_span = (sw_hi_20 - sw_lo_20) + 1e-6
df['Fibo_Pos_100'] = (df['close'] - sw_lo_20) / sw_span
df['Fibo_Dist_382'] = ((sw_lo_20 + 0.382 * sw_span) - df['close']).abs() / df['close']
df['Fibo_Dist_500'] = ((sw_lo_20 + 0.500 * sw_span) - df['close']).abs() / df['close']
df['Fibo_Dist_618'] = ((sw_lo_20 + 0.618 * sw_span) - df['close']).abs() / df['close']

# Volatility & Bollinger
delta = df['close'].diff()
gain = (delta.where(delta > 0, 0)).rolling(14, min_periods=1).mean()
loss = (-delta.where(delta < 0, 0)).rolling(14, min_periods=1).mean()
df['RSI_14'] = 100.0 - (100.0 / (1.0 + (gain / (loss + 1e-6))))

sma_20 = df['close'].rolling(20, min_periods=1).mean()
r_std_20 = df['close'].rolling(20, min_periods=1).std().fillna(0)
bb_hi = sma_20 + 2 * r_std_20
bb_lo = sma_20 - 2 * r_std_20
df['BB_Bandwidth'] = (bb_hi - bb_lo) / (sma_20 + 1e-6)
df['BB_Pos'] = (df['close'] - bb_lo) / ((bb_hi - bb_lo) + 1e-6)
df['XAU_Return_1'] = df['close'].pct_change(1).fillna(0)

# ATR & ADX
prev_c = df['close'].shift(1)
tr = pd.concat([(df['high'] - df['low']), (df['high'] - prev_c).abs(), (df['low'] - prev_c).abs()], axis=1).max(axis=1)
df['ATR_14'] = tr.rolling(14, min_periods=1).mean() / df['close']

up_m = df['high'] - df['high'].shift(1)
dn_m = df['low'].shift(1) - df['low']
p_dm = pd.Series(np.where((up_m > dn_m) & (up_m > 0), up_m, 0.0), index=df.index)
m_dm = pd.Series(np.where((dn_m > up_m) & (dn_m > 0), dn_m, 0.0), index=df.index)
tr_smooth = tr.rolling(14, min_periods=1).mean() + 1e-6
p_di = 100 * (p_dm.rolling(14, min_periods=1).mean() / tr_smooth)
m_di = 100 * (m_dm.rolling(14, min_periods=1).mean() / tr_smooth)
dx = 100 * ((p_di - m_di).abs() / ((p_di + m_di) + 1e-6))
df['ADX_14'] = dx.rolling(14, min_periods=1).mean()

vol_roll = df['tick_volume'].rolling(20, min_periods=1).mean() + 1e-6
df['Volume_Ratio'] = df['tick_volume'] / vol_roll
df['Swing_Range_Ratio'] = sw_span / df['close']

# In-Model Zones
df['Zone_A_Bounce_Bull'] = ((df['Dist_Support'] <= 0.0015) & (df['Lower_Wick_Ratio'] >= 0.20)).astype(int)
df['Zone_A_Bounce_Bear'] = ((df['Dist_Resistance'] <= 0.0015) & (df['Upper_Wick_Ratio'] >= 0.20)).astype(int)
df['Zone_B_Prox_Bull']   = ((df['Dist_Support'] > 0.0015) & (df['Dist_Support'] <= 0.0040)).astype(int)
df['Zone_B_Prox_Bear']   = ((df['Dist_Resistance'] > 0.0015) & (df['Dist_Resistance'] <= 0.0040)).astype(int)
df['Zone_Clearance_Safe_Bull'] = (df['Dist_Resistance'] > 0.0018).astype(int)
df['Zone_Clearance_Safe_Bear'] = (df['Dist_Support'] > 0.0018).astype(int)

# EMA 9/26
ema_9 = df['close'].ewm(span=9, adjust=False).mean()
ema_26 = df['close'].ewm(span=26, adjust=False).mean()
df['EMA_9_Cross_26_Bull'] = (ema_9 > ema_26).astype(int)
df['Dist_EMA9_M15']  = (df['close'] - ema_9) / df['close']
df['Dist_EMA26_M15'] = (df['close'] - ema_26) / df['close']
df['Spread_EMA_9_26'] = (ema_9 - ema_26) / df['close']
df['Pullback_EMA_Bull'] = ((df['low'] <= ema_9) & (df['close'] > ema_9)).astype(int)
df['Pullback_EMA_Bear'] = ((df['high'] >= ema_9) & (df['close'] < ema_9)).astype(int)

# DXY Features
dxy_sync = df_dxy.reindex(df.index, method='ffill').bfill()
dxy_c = dxy_sync['close']; dxy_h = dxy_sync['high']; dxy_l = dxy_sync['low']
df['DXY_Return_1'] = dxy_c.pct_change(1).fillna(0)
df['DXY_Return_3'] = dxy_c.pct_change(3).fillna(0)
df['DXY_Trend'] = (dxy_c > dxy_c.rolling(20, min_periods=1).mean()).astype(int)
df['XAU_DXY_Ratio_Return'] = (df['close'] / (dxy_c + 1e-6)).pct_change(3).fillna(0)

dxy_sw_hi = dxy_h.shift(1).rolling(20, min_periods=1).max()
dxy_sw_lo = dxy_l.shift(1).rolling(20, min_periods=1).min()
df['DXY_Dist_Resistance'] = (dxy_sw_hi - dxy_c) / (dxy_c + 1e-6)
df['DXY_Dist_Support']    = (dxy_c - dxy_sw_lo) / (dxy_c + 1e-6)
df['DXY_At_Supply_POI']   = (df['DXY_Dist_Resistance'] <= 0.0010).astype(int)
df['DXY_At_Demand_POI']   = (df['DXY_Dist_Support'] <= 0.0010).astype(int)

dxy_delta = dxy_c.diff()
dxy_g = (dxy_delta.where(dxy_delta > 0, 0)).rolling(14, min_periods=1).mean()
dxy_l_avg = (-dxy_delta.where(dxy_delta < 0, 0)).rolling(14, min_periods=1).mean()
df['DXY_RSI_14'] = 100.0 - (100.0 / (1.0 + (dxy_g / (dxy_l_avg + 1e-6))))
df['DXY_BOS_Bull'] = (dxy_c > dxy_sw_hi).astype(int)
df['DXY_BOS_Bear'] = (dxy_c < dxy_sw_lo).astype(int)

xau_ll = df['low'] < df['low'].shift(1).rolling(10, min_periods=1).min()
dxy_fail_hh = dxy_h <= dxy_h.shift(1).rolling(10, min_periods=1).max()
df['SMT_Divergence_Bull'] = (xau_ll & dxy_fail_hh).astype(int)
xau_hh = df['high'] > df['high'].shift(1).rolling(10, min_periods=1).max()
dxy_fail_ll = dxy_l >= dxy_l.shift(1).rolling(10, min_periods=1).min()
df['SMT_Divergence_Bear'] = (xau_hh & dxy_fail_ll).astype(int)

# Multi-Timeframe H1 & H4
h1_c = df_h1['close'].shift(1)
ema_50_h1 = h1_c.ewm(span=50, adjust=False).mean()
ema_200_h1 = h1_c.ewm(span=200, adjust=False).mean()
df_h1_loc = pd.DataFrame(index=df_h1.index)
df_h1_loc['Trend_H1_Bull'] = (h1_c > ema_50_h1).astype(int)
df_h1_loc['Trend_H1_Strong'] = (ema_50_h1 > ema_200_h1).astype(int)
df_h1_loc['H1_Dist_EMA50'] = (h1_c - ema_50_h1) / (h1_c + 1e-6)

h4_c = df_h4['close'].shift(1)
ema_50_h4 = h4_c.ewm(span=50, adjust=False).mean()
ema_200_h4 = h4_c.ewm(span=200, adjust=False).mean()
df_h4_loc = pd.DataFrame(index=df_h4.index)
df_h4_loc['Trend_H4_Bull'] = (h4_c > ema_50_h4).astype(int)
df_h4_loc['Trend_H4_Strong'] = (ema_50_h4 > ema_200_h4).astype(int)
df_h4_loc['H4_Dist_EMA50'] = (h4_c - ema_50_h4) / (h4_c + 1e-6)

for c in ['Trend_H1_Bull', 'Trend_H1_Strong', 'H1_Dist_EMA50']:
    df[c] = df_h1_loc[c].reindex(df.index, method='ffill').fillna(0)
for c in ['Trend_H4_Bull', 'Trend_H4_Strong', 'H4_Dist_EMA50']:
    df[c] = df_h4_loc[c].reindex(df.index, method='ffill').fillna(0)

# Daily Macro & Channel 400
d1_c = df_d1['close'].shift(1)
d1_hi_20 = df_d1['high'].shift(1).rolling(20, min_periods=1).max()
d1_lo_20 = df_d1['low'].shift(1).rolling(20, min_periods=1).min()
d1_span = (d1_hi_20 - d1_lo_20) + 1e-6

df_d1_loc = pd.DataFrame(index=df_d1.index)
df_d1_loc['Macro_D1_Pos'] = (d1_c - d1_lo_20) / d1_span
df_d1_loc['Dist_Macro_D1_Resistance'] = (d1_hi_20 - d1_c) / (d1_c + 1e-6)
df_d1_loc['Dist_Macro_D1_Support']    = (d1_c - d1_lo_20) / (d1_c + 1e-6)

for c in ['Macro_D1_Pos', 'Dist_Macro_D1_Resistance', 'Dist_Macro_D1_Support']:
    df[c] = df_d1_loc[c].reindex(df.index, method='ffill').fillna(0.5)

h4_hi_20 = df_h4['high'].shift(1).rolling(20, min_periods=1).max()
h4_lo_20 = df_h4['low'].shift(1).rolling(20, min_periods=1).min()
df['Macro_H4_Pos'] = ((df_h4['close'].shift(1) - h4_lo_20) / ((h4_hi_20 - h4_lo_20) + 1e-6)).reindex(df.index, method='ffill').fillna(0.5)

sw_hi_400 = df['high'].shift(1).rolling(400, min_periods=1).max()
sw_lo_400 = df['low'].shift(1).rolling(400, min_periods=1).min()
df['Channel_400_Pos'] = (df['close'] - sw_lo_400) / ((sw_hi_400 - sw_lo_400) + 1e-6)

rsi_s = df['RSI_14']
rsi_lo = rsi_s.rolling(14, min_periods=1).min(); rsi_hi = rsi_s.rolling(14, min_periods=1).max()
stoch_raw = 100.0 * (rsi_s - rsi_lo) / ((rsi_hi - rsi_lo) + 1e-6)
df['Stoch_RSI_K'] = stoch_raw.rolling(3, min_periods=1).mean()
df['Stoch_RSI_D'] = df['Stoch_RSI_K'].rolling(3, min_periods=1).mean()

CANONICAL_FEATURES_65 = [
    'Body_Ratio', 'Lower_Wick_Ratio', 'Upper_Wick_Ratio',
    'FVG_Bull', 'FVG_Bear',
    'Dist_Support', 'Dist_Resistance',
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
assert len(CANONICAL_FEATURES_65) == 65
print(f"65 Fitur Valid!")

# 3. Target Triple-Barrier
print("3. Target Triple-Barrier...")
c = df['close'].values; h = df['high'].values; l = df['low'].values
n = len(c); y = np.zeros(n, dtype=int); tp_v = 8.50; sl_v = 6.50; horizon = 5

for i in range(n - horizon):
    p0 = c[i]; b_tp = p0 + tp_v; b_sl = p0 - sl_v; s_tp = p0 - tp_v; s_sl = p0 + sl_v
    b_hit = 0
    for s in range(1, horizon + 1):
        if h[i+s] >= b_tp: b_hit = 1; break
        elif l[i+s] <= b_sl: b_hit = -1; break
    s_hit = 0
    for s in range(1, horizon + 1):
        if l[i+s] <= s_tp: s_hit = 1; break
        elif h[i+s] >= s_sl: s_hit = -1; break
    if b_hit == 1 and s_hit != 1: y[i] = 1
    elif s_hit == 1 and b_hit != 1: y[i] = 2
    else: y[i] = 0

df['Target_Triple_Barrier'] = y

# FIX POINT 5: Slicing 5 bar terakhir agar tidak ada label 0 semu di ujung data
df_valid = df.iloc[:-horizon].copy()

# FIX POINT 5: Clean fill tanpa bfill() peeking forward
df_feat_clean = df_valid[CANONICAL_FEATURES_65].ffill().fillna(0.0)
X_all = np.nan_to_num(df_feat_clean.values, nan=0.0, posinf=0.0, neginf=0.0)
y_all = df_valid['Target_Triple_Barrier'].values

n_total = len(df_valid)
train_end = int(n_total * 0.70)
val_end   = int(n_total * 0.85)
PURGE_BUFFER = 32

X_train = X_all[:train_end - PURGE_BUFFER]
y_train = y_all[:train_end - PURGE_BUFFER]
X_val   = X_all[train_end:val_end - PURGE_BUFFER]
y_val   = y_all[train_end:val_end - PURGE_BUFFER]
X_test  = X_all[val_end:]
y_test  = y_all[val_end:]

print(f"Data split: Train={len(X_train)}, Val={len(X_val)}, Test={len(X_test)}")

# FIX POINT 2: Train with eval_set and early stopping on X_val, y_val
print("4. Melatih LightGBM Tuned dengan Early Stopping pada X_val...")
clf_lgb_tuned = LGBMClassifier(
    n_estimators=300, learning_rate=0.03, num_leaves=24, min_child_samples=50,
    subsample=0.8, colsample_bytree=0.7, reg_alpha=0.1, reg_lambda=1.0,
    objective='multiclass', num_class=3, class_weight=None, random_state=42, verbose=-1
)
t0 = time.time()
clf_lgb_tuned.fit(
    X_train, y_train,
    eval_set=[(X_val, y_val)],
    callbacks=[lgb.early_stopping(stopping_rounds=30, verbose=False)]
)
t_lgb = time.time() - t0
print(f"LightGBM Tuned selesai dalam {t_lgb:.3f}s (Best Iteration: {clf_lgb_tuned.best_iteration_})")

y_pred_lgb = clf_lgb_tuned.predict(X_test)
y_prob_lgb = clf_lgb_tuned.predict_proba(X_test)
acc_lgb = accuracy_score(y_test, y_pred_lgb) * 100
f1_lgb  = f1_score(y_test, y_pred_lgb, average='macro', zero_division=0) * 100
auc_lgb = roc_auc_score(y_test, y_prob_lgb, multi_class='ovr') * 100
print(f"Hasil Test LightGBM Tuned: Akurasi={acc_lgb:.2f}%, F1-Macro={f1_lgb:.2f}%, AUC={auc_lgb:.2f}%")

# FIX POINT 1: Test Selective Precision with labels=[1, 2]
print("\n5. Selective Prediction dengan labels=[1, 2]...")
p_buy = y_prob_lgb[:, 1]
p_sell = y_prob_lgb[:, 2]
for th in [0.45, 0.50, 0.55, 0.58, 0.60, 0.62, 0.65]:
    buy_mask = (p_buy >= th) & (p_buy > p_sell)
    sell_mask = (p_sell >= th) & (p_sell > p_buy)
    active = buy_mask | sell_mask
    n_act = int(active.sum())
    if n_act > 0:
        y_act = y_test[active]
        p_act = np.where(buy_mask[active], 1, 2)
        # BUG LAMA (tanpa labels=[1, 2]):
        prec_old = precision_score(y_act, p_act, average='macro', zero_division=0) * 100
        # BUG FIXED (dengan labels=[1, 2]):
        prec_new = precision_score(y_act, p_act, labels=[1, 2], average='macro', zero_division=0) * 100
        wr = (((buy_mask[active] & (y_act == 1)) | (sell_mask[active] & (y_act == 2))).sum() / n_act) * 100
        print(f"  θ={th*100:.0f}% | N={n_act:4d} | WR={wr:5.2f}% | Prec Lama={prec_old:5.2f}% | Prec Baru={prec_new:5.2f}%")
