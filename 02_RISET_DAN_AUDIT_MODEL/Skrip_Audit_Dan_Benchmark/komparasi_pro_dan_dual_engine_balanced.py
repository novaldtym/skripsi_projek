"""
Tambahan benchmark untuk PRO dan Dual-Engine V6
"""
import os, sys, joblib
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"

# Load data dari run sebelumnya
import MetaTrader5 as mt5
mt5.initialize(r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 15000)
rates_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 5000)
rates_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 2000)
try: rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 15000)
except Exception: rates_dxy = None
mt5.shutdown()

df = pd.DataFrame(rates_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_h1 = pd.DataFrame(rates_h1); df_h1['time'] = pd.to_datetime(df_h1['time'], unit='s'); df_h1.set_index('time', inplace=True)
df_h4 = pd.DataFrame(rates_h4); df_h4['time'] = pd.to_datetime(df_h4['time'], unit='s'); df_h4.set_index('time', inplace=True)
df_dxy = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_dxy is not None: df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

# Fitur 65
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

# PRO 12 Fitur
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
df['Rejection_Resist_Index'] = df['Upper_Wick_Ratio'] * (1.0 / (df['Dist_Resistance'] + 1e-4))
df['Rejection_Support_Index'] = df['Lower_Wick_Ratio'] * (1.0 / (df['Dist_Support'] + 1e-4))

FEATURES_65 = [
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
FEATURES_77 = FEATURES_65 + [
    'Rejection_Resist_Index', 'Rejection_Support_Index',
    'Stoch_RSI_K', 'Stoch_RSI_D',
    'Stoch_RSI_Overbought', 'Stoch_RSI_Oversold',
    'Stoch_RSI_Cross_Bear', 'Stoch_RSI_Cross_Bull',
    'Shockwave_Crash_12', 'Shockwave_Pump_12',
    'Absorption_Supply_Bear', 'Absorption_Demand_Bull'
]

df['Target_Dir'] = (df['close'].shift(-5) > df['close']).astype(int)
df_clean = df.dropna(subset=FEATURES_77 + ['Target_Dir']).copy()

test_len = 5000
train_df = df_clean.iloc[:-test_len].copy()
test_df  = df_clean.iloc[-test_len:].copy()

# Latih PRO Balanced (77 Fitur)
model_pro_base = joblib.load(os.path.join(BASE_DIR, "model_m15_pro_77_features.pkl"))
model_pro_balanced = LGBMClassifier(
    n_estimators=650, learning_rate=0.018, max_depth=5, num_leaves=24,
    min_child_samples=40, subsample=0.8, colsample_bytree=0.75,
    reg_alpha=0.2, reg_lambda=1.2, class_weight='balanced',
    random_state=42, verbose=-1
)
model_pro_balanced.fit(train_df[FEATURES_77].values, train_df['Target_Dir'].values)

# Latih Skripsi Balanced (65 Fitur)
model_skripsi_balanced = LGBMClassifier(
    n_estimators=400, learning_rate=0.02, num_leaves=31,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
    class_weight='balanced', random_state=42, verbose=-1
)
model_skripsi_balanced.fit(train_df[FEATURES_65].values, train_df['Target_Dir'].values)

SPREAD_SLIPPAGE = 0.30

def test_engine_sim(clf_skripsi, clf_pro, mode="pro_base"):
    probs_sk = clf_skripsi.predict_proba(test_df[FEATURES_65].values)
    probs_pr = clf_pro.predict_proba(test_df[FEATURES_77].values)
    
    p_up_sk = probs_sk[:, 1] * 100.0; p_dn_sk = probs_sk[:, 0] * 100.0
    p_up_pr = probs_pr[:, 1] * 100.0; p_dn_pr = probs_pr[:, 0] * 100.0
    
    trades = []; active_pos = None; balance = 500.0; equity = [balance]
    bb_median = test_df['BB_Bandwidth'].median()
    
    for i in range(len(test_df) - 1):
        row = test_df.iloc[i]; next_row = test_df.iloc[i+1]
        h_price = next_row['high']; l_price = next_row['low']
        
        if active_pos is not None:
            active_pos['bars'] += 1
            pt = active_pos['type']; ep = active_pos['ep']; sl = active_pos['sl']; tp = active_pos['tp']
            cfg = active_pos['cfg']
            cfloat = (h_price - ep)*1.0 - SPREAD_SLIPPAGE if pt == 'BUY' else (ep - l_price)*1.0 - SPREAD_SLIPPAGE
            if cfloat > active_pos['peak']: active_pos['peak'] = cfloat
            
            if cfg == 'skripsi':
                if active_pos['peak'] >= 2.50: sl = max(sl, ep + 0.20) if pt == 'BUY' else min(sl, ep - 0.20)
                if active_pos['peak'] >= 4.50: sl = max(sl, ep + 2.00) if pt == 'BUY' else min(sl, ep - 2.00)
            else:
                if active_pos['peak'] >= 2.20: sl = max(sl, ep + 0.30) if pt == 'BUY' else min(sl, ep - 0.30)
                if active_pos['peak'] >= 5.50: sl = max(sl, ep + 3.00) if pt == 'BUY' else min(sl, ep - 3.00)
            active_pos['sl'] = sl
            
            closed = False; pnl = 0.0
            if pt == 'BUY':
                if h_price >= tp: closed = True; pnl = (tp - ep)*1.0 - SPREAD_SLIPPAGE
                elif l_price <= sl: closed = True; pnl = (sl - ep)*1.0 - SPREAD_SLIPPAGE
            else:
                if l_price <= tp: closed = True; pnl = (ep - tp)*1.0 - SPREAD_SLIPPAGE
                elif h_price >= sl: closed = True; pnl = (ep - sl)*1.0 - SPREAD_SLIPPAGE
            if not closed and active_pos['bars'] >= 5:
                closed = True; xp = next_row['close']
                pnl = (xp - ep)*1.0 - SPREAD_SLIPPAGE if pt == 'BUY' else (ep - xp)*1.0 - SPREAD_SLIPPAGE
            if closed:
                balance += pnl; equity.append(balance)
                trades.append({"pnl": pnl, "type": pt})
                active_pos = None; continue
                
        if active_pos is None:
            sig = None; cfg = 'pro'; sl_d = 5.0; tp_d = 9.5
            
            if mode == 'pro_base':
                pu = p_up_pr[i]; pd_ = p_dn_pr[i]
                if pu >= 60.0 and pu > pd_: sig = 'BUY'; tp_d = 12.5 if pu >= 65.0 else 9.5; sl_d = 5.0
                elif pd_ >= 60.0 and pd_ > pu: sig = 'SELL'; tp_d = 12.5 if pd_ >= 65.0 else 9.5; sl_d = 5.0
            elif mode == 'pro_balanced':
                pu = p_up_pr[i]; pd_ = p_dn_pr[i]
                if pu >= 60.0 and pu > pd_: sig = 'BUY'; tp_d = 12.5 if pu >= 65.0 else 9.5; sl_d = 5.0
                elif pd_ >= 60.0 and pd_ > pu: sig = 'SELL'; tp_d = 12.5 if pd_ >= 65.0 else 9.5; sl_d = 5.0
            elif mode == 'dual_v6_balanced':
                adx = row['ADX_14']; bb_w = row['BB_Bandwidth']; stoch_k = row['Stoch_RSI_K']
                is_trending = (adx >= 24.0) and (bb_w >= bb_median) and not (stoch_k >= 85.0 or stoch_k <= 15.0)
                is_reversal = (adx < 20.0) or (stoch_k >= 80.0) or (stoch_k <= 20.0)
                if is_trending:
                    pu = p_up_sk[i]; pd_ = p_dn_sk[i]; cfg = 'skripsi'
                    if pu >= 60.0 and pu > pd_: sig = 'BUY'; tp_d = 11.0 if pu >= 65.0 else 8.5; sl_d = 6.5
                    elif pd_ >= 60.0 and pd_ > pu: sig = 'SELL'; tp_d = 11.0 if pd_ >= 65.0 else 8.5; sl_d = 6.5
                elif is_reversal:
                    pu = p_up_pr[i]; pd_ = p_dn_pr[i]; cfg = 'pro'
                    if pu >= 60.0 and pu > pd_: sig = 'BUY'; tp_d = 12.5 if pu >= 65.0 else 9.5; sl_d = 5.0
                    elif pd_ >= 60.0 and pd_ > pu: sig = 'SELL'; tp_d = 12.5 if pd_ >= 65.0 else 9.5; sl_d = 5.0
                else:
                    max_sk = max(p_up_sk[i], p_dn_sk[i]); max_pr = max(p_up_pr[i], p_dn_pr[i])
                    if max_pr >= 65.0 and max_pr >= max_sk:
                        cfg = 'pro'; sig = 'BUY' if p_up_pr[i] > p_dn_pr[i] else 'SELL'; tp_d = 12.5; sl_d = 5.0
                    elif max_sk >= 65.0:
                        cfg = 'skripsi'; sig = 'BUY' if p_up_sk[i] > p_dn_sk[i] else 'SELL'; tp_d = 11.0; sl_d = 6.5
                        
            if sig is not None:
                ep = next_row['open']
                sl_p = ep - sl_d if sig == 'BUY' else ep + sl_d
                tp_p = ep + tp_d if sig == 'BUY' else ep - tp_d
                active_pos = {"type": sig, "cfg": cfg, "ep": ep, "sl": sl_p, "tp": tp_p, "bars": 0, "peak": 0.0}
                
    tdf = pd.DataFrame(trades)
    n_tr = len(tdf)
    wins = tdf[tdf['pnl'] > 0.25]; beps = tdf[(tdf['pnl'] >= 0.0) & (tdf['pnl'] <= 0.25)]; loss = tdf[tdf['pnl'] < 0.0]
    n_dec = len(wins) + len(loss)
    wr = len(wins) / n_dec * 100.0 if n_dec > 0 else 0.0
    tot_pnl = tdf['pnl'].sum()
    gw = wins['pnl'].sum() + beps['pnl'].sum()
    gl = abs(loss['pnl'].sum())
    pf = gw / gl if gl > 0 else 99.0
    eq = np.array(equity)
    pk = np.maximum.accumulate(eq)
    dd = abs((eq - pk).min())
    buy_tr = len(tdf[tdf['type'] == 'BUY'])
    sel_tr = len(tdf[tdf['type'] == 'SELL'])
    return {
        "pnl": round(tot_pnl, 2), "roc": round((tot_pnl / 500.0)*100, 2),
        "trades": n_tr, "wr": round(wr, 2), "pf": round(pf, 2), "dd": round(dd, 2),
        "buy_pct": round(buy_tr / n_tr * 100, 1), "sell_pct": round(sel_tr / n_tr * 100, 1)
    }

res_pro_base = test_engine_sim(model_skripsi_balanced, model_pro_base, mode='pro_base')
res_pro_bal  = test_engine_sim(model_skripsi_balanced, model_pro_balanced, mode='pro_balanced')
res_dual_bal = test_engine_sim(model_skripsi_balanced, model_pro_balanced, mode='dual_v6_balanced')

print("\nHASIL EVALUASI PRO & DUAL ENGINE BALANCED (5.000 CANDLE M15 OOS):")
print(f"PRO 77F Status Quo         | PnL: ${res_pro_base['pnl']:>7.2f} ({res_pro_base['roc']:>5.1f}%) | Tr: {res_pro_base['trades']:>4} | WR: {res_pro_base['wr']:>5.1f}% | PF: {res_pro_base['pf']:>4.2f} | MaxDD: ${res_pro_base['dd']:>6.2f} | BUY: {res_pro_base['buy_pct']}% / SELL: {res_pro_base['sell_pct']}%")
print(f"PRO 77F Balanced Retrained | PnL: ${res_pro_bal['pnl']:>7.2f} ({res_pro_bal['roc']:>5.1f}%) | Tr: {res_pro_bal['trades']:>4} | WR: {res_pro_bal['wr']:>5.1f}% | PF: {res_pro_bal['pf']:>4.2f} | MaxDD: ${res_pro_bal['dd']:>6.2f} | BUY: {res_pro_bal['buy_pct']}% / SELL: {res_pro_bal['sell_pct']}%")
print(f"Dual-Engine V6.0 Balanced  | PnL: ${res_dual_bal['pnl']:>7.2f} ({res_dual_bal['roc']:>5.1f}%) | Tr: {res_dual_bal['trades']:>4} | WR: {res_dual_bal['wr']:>5.1f}% | PF: {res_dual_bal['pf']:>4.2f} | MaxDD: ${res_dual_bal['dd']:>6.2f} | BUY: {res_dual_bal['buy_pct']}% / SELL: {res_dual_bal['sell_pct']}%")
