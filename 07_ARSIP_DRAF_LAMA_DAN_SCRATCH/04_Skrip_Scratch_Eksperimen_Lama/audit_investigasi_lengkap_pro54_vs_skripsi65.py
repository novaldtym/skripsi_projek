import os, sys, time, warnings, joblib
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np
import pandas as pd
import MetaTrader5 as mt5

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"

print("="*110)
print("🔬 AUDIT INVESTIGASI MENDALAM: MENGAPA PRO V5.4 PROFIT SAMPAI $1.800+ USD & MENGAPA SKRIPSI SQ vs BALANCED BERBEDA")
print("="*110)

if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("❌ Gagal terhubung ke MT5!")
        sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
print("📥 Mengambil 25.000 Candle M15, 8.000 H1, 2.500 H4, 25.000 DXY...")
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 25000)
rates_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 8000)
rates_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 2500)
mt5.symbol_select("DXY", True)
rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 25000)
mt5.shutdown()

df = pd.DataFrame(rates_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_h1 = pd.DataFrame(rates_h1); df_h1['time'] = pd.to_datetime(df_h1['time'], unit='s'); df_h1.set_index('time', inplace=True)
df_h4 = pd.DataFrame(rates_h4); df_h4['time'] = pd.to_datetime(df_h4['time'], unit='s'); df_h4.set_index('time', inplace=True)
df_dxy = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_dxy is not None: df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

# Ekstraksi Fitur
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
gain15 = delta15.where(delta15 > 0, 0.0).rolling(14, min_periods=1).mean()
loss15 = (-delta15.where(delta15 < 0, 0.0)).rolling(14, min_periods=1).mean()
df['RSI_14'] = 100.0 - (100.0 / (1.0 + (gain15 / (loss15 + 1e-6))))

sma20 = df['close'].rolling(20, min_periods=1).mean()
std20 = df['close'].rolling(20, min_periods=1).std().fillna(0)
upper_bb = sma20 + (2.0 * std20); lower_bb = sma20 - (2.0 * std20)
df['BB_Bandwidth'] = (upper_bb - lower_bb) / (sma20 + 1e-6)
df['BB_Pos'] = (df['close'] - lower_bb) / ((upper_bb - lower_bb) + 1e-6)

df['XAU_Return_1'] = df['close'].pct_change(1)
df['XAU_Return_3'] = df['close'].pct_change(3)
df['XAU_Return_5'] = df['close'].pct_change(5)

if df_dxy is not None:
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
    df['SMT_Divergence_Bull'] = ((df['Liquidity_Sweep_Low'] == 1) & (df['DXY_BOS_Bull'] == 0)).astype(int)
    df['SMT_Divergence_Bear'] = ((df['Liquidity_Sweep_High'] == 1) & (df['DXY_BOS_Bear'] == 0)).astype(int)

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

# PRO 12 Fitur
sw_hi = df['high'].shift(1).rolling(20, min_periods=1).max()
sw_lo = df['low'].shift(1).rolling(20, min_periods=1).min()
df['Rejection_Resist_Index'] = (df['Upper_Wick_Ratio'] * ((sw_hi - df['close']).abs() / (df['close'] + 1e-6))).fillna(0)
df['Rejection_Support_Index'] = (df['Lower_Wick_Ratio'] * ((df['close'] - sw_lo).abs() / (df['close'] + 1e-6))).fillna(0)
rsi = df['RSI_14']
rsi_lo = rsi.rolling(14, min_periods=1).min(); rsi_hi = rsi.rolling(14, min_periods=1).max()
stoch_raw = 100.0 * (rsi - rsi_lo) / ((rsi_hi - rsi_lo) + 1e-6)
st_k = stoch_raw.rolling(3, min_periods=1).mean(); st_d = st_k.rolling(3, min_periods=1).mean()
df['Stoch_RSI_K'] = st_k; df['Stoch_RSI_D'] = st_d
df['Stoch_RSI_Overbought'] = (st_k >= 85.0).astype(int)
df['Stoch_RSI_Oversold']   = (st_k <= 15.0).astype(int)
df['Stoch_RSI_Cross_Bear'] = ((st_k < st_d) & (st_k.shift(1) >= st_d.shift(1)) & (st_k >= 70.0)).astype(int)
df['Stoch_RSI_Cross_Bull'] = ((st_k > st_d) & (st_k.shift(1) <= st_d.shift(1)) & (st_k <= 30.0)).astype(int)
c_range = df['high'] - df['low']
is_crash = (c_range >= 3.0 * df['ATR_14']) & (df['close'] < df['open'])
is_pump  = (c_range >= 3.0 * df['ATR_14']) & (df['close'] > df['open'])
df['Shockwave_Crash_12'] = is_crash.rolling(12, min_periods=1).max().fillna(0).astype(int)
df['Shockwave_Pump_12']  = is_pump.rolling(12, min_periods=1).max().fillna(0).astype(int)
vol_h = df['Volume_Ratio'] >= 1.6
df['Absorption_Supply_Bear'] = (vol_h & (df['Upper_Wick_Ratio'] >= 0.25) & (df['Dist_Resistance'] <= 0.0020)).astype(int)
df['Absorption_Demand_Bull'] = (vol_h & (df['Lower_Wick_Ratio'] >= 0.25) & (df['Dist_Support'] <= 0.0020)).astype(int)

FEATS_65 = [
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

FEATS_77 = FEATS_65 + [
    'Rejection_Resist_Index', 'Rejection_Support_Index',
    'Stoch_RSI_K', 'Stoch_RSI_D',
    'Stoch_RSI_Overbought', 'Stoch_RSI_Oversold',
    'Stoch_RSI_Cross_Bear', 'Stoch_RSI_Cross_Bull',
    'Shockwave_Crash_12', 'Shockwave_Pump_12',
    'Absorption_Supply_Bear', 'Absorption_Demand_Bull'
]

# Ambil test set OOS 5.000 candle
df_test = df.tail(5000).copy()
print(f"📊 Dataset OOS Baku: {len(df_test)} candle ({df_test.index[0]} s/d {df_test.index[-1]})")

# Load model-model yang tersimpan di disk
m_sk_status_quo = joblib.load(os.path.join(BASE_DIR, "model_m15_zone_integrated_50.pkl"))
m_pro_77 = joblib.load(os.path.join(BASE_DIR, "model_m15_pro_77_features.pkl"))

# Latih juga model Skripsi 65F Balanced Retrained (pada train set sebelum OOS)
from lightgbm import LGBMClassifier
train_df = df.iloc[:-5000].copy()
target_dir = (train_df['close'].shift(-5) > train_df['close']).astype(int)
m_sk_balanced = LGBMClassifier(
    n_estimators=400, learning_rate=0.02, num_leaves=31,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
    class_weight='balanced', random_state=42, verbose=-1
).fit(train_df[FEATS_65].values, target_dir.values)

# Prediksi probabilitas
p_sk_sq = m_sk_status_quo.predict_proba(df_test[FEATS_65].values)
p_sk_bal = m_sk_balanced.predict_proba(df_test[FEATS_65].values)
p_pro_77 = m_pro_77.predict_proba(df_test[FEATS_77].values) if getattr(m_pro_77, 'n_features_in_', 77) == 77 else np.zeros((len(df_test), 2))

# Fungsi Evaluasi Baku (Standard Protocol $0.35 friction)
def evaluate_skripsi(probs, name, use_confluence=False, entry_at_close=False, friction=0.35):
    closes = df_test['close'].values; highs = df_test['high'].values; lows = df_test['low'].values
    opens = df_test['open'].values
    pu = probs[:, 1] * 100.0; pd_ = probs[:, 0] * 100.0
    n = len(closes)
    trades = []; active_until = -1; max_bars = 5
    equity = 500.0; peak = 500.0; max_dd = 0.0
    
    for i in range(n - max_bars):
        if i <= active_until: continue
        row = df_test.iloc[i]
        p_u = pu[i]; p_d = pd_[i]
        sig = None; conf = 0.0
        
        if use_confluence:
            if row['Zone_A_Bounce_Bull'] == 1 and p_u >= 58.0: sig = 'BUY'; conf = p_u
            elif row['Zone_A_Bounce_Bear'] == 1 and p_d >= 58.0: sig = 'SELL'; conf = p_d
            elif row['Zone_B_Prox_Bull'] == 1 and p_u >= 60.0: sig = 'BUY'; conf = p_u
            elif row['Zone_B_Prox_Bear'] == 1 and p_d >= 60.0: sig = 'SELL'; conf = p_d
            elif p_u >= 65.0: sig = 'BUY'; conf = p_u
            elif p_d >= 65.0: sig = 'SELL'; conf = p_d
        else:
            if p_u >= 60.0 and p_u > p_d: sig = 'BUY'; conf = p_u
            elif p_d >= 60.0 and p_d > p_u: sig = 'SELL'; conf = p_d
            
        if sig is None: continue
        
        entry_p = closes[i] if entry_at_close else opens[i+1]
        sl_val = 6.50; tp_val = 11.00 if conf >= 65.0 else 8.50
        tp_p = entry_p + tp_val if sig == 'BUY' else entry_p - tp_val
        sl_p = entry_p - sl_val if sig == 'BUY' else entry_p + sl_val
        cur_sl = sl_p
        tier1 = False; tier2 = False; tier3 = False
        pnl = 0.0; res = 'BEP'
        
        for step in range(1, max_bars + 1):
            cur_idx = i + step
            h_b = highs[cur_idx]; l_b = lows[cur_idx]; c_b = closes[cur_idx]
            
            if sig == 'BUY':
                fl = h_b - entry_p
                if fl >= 7.00 and not tier3: cur_sl = max(cur_sl, entry_p + 4.50); tier3 = True
                elif fl >= 4.50 and not tier2: cur_sl = max(cur_sl, entry_p + 2.00); tier2 = True
                elif fl >= 2.50 and not tier1: cur_sl = max(cur_sl, entry_p + 0.20); tier1 = True
                
                if h_b >= tp_p: res = 'WIN'; pnl = tp_val - friction; active_until = cur_idx; break
                elif l_b <= cur_sl:
                    if tier3: res = 'WIN'; pnl = 4.50 - friction
                    elif tier2: res = 'WIN'; pnl = 2.00 - friction
                    elif tier1: res = 'BEP'; pnl = 0.20 - friction
                    else: res = 'LOSS'; pnl = -sl_val - friction
                    active_until = cur_idx; break
            else:
                fl = entry_p - l_b
                if fl >= 7.00 and not tier3: cur_sl = min(cur_sl, entry_p - 4.50); tier3 = True
                elif fl >= 4.50 and not tier2: cur_sl = min(cur_sl, entry_p - 2.00); tier2 = True
                elif fl >= 2.50 and not tier1: cur_sl = min(cur_sl, entry_p - 0.20); tier1 = True
                
                if l_b <= tp_p: res = 'WIN'; pnl = tp_val - friction; active_until = cur_idx; break
                elif h_b >= cur_sl:
                    if tier3: res = 'WIN'; pnl = 4.50 - friction
                    elif tier2: res = 'WIN'; pnl = 2.00 - friction
                    elif tier1: res = 'BEP'; pnl = 0.20 - friction
                    else: res = 'LOSS'; pnl = -sl_val - friction
                    active_until = cur_idx; break
                    
            if step == max_bars:
                diff = (c_b - entry_p) if sig == 'BUY' else (entry_p - c_b)
                pnl = round(diff - friction, 2)
                res = 'WIN' if pnl > 0.25 else ('LOSS' if pnl < 0.0 else 'BEP')
                active_until = cur_idx
                
        equity += pnl
        if equity > peak: peak = equity
        dd = peak - equity
        if dd > max_dd: max_dd = dd
        trades.append({'sig': sig, 'pnl': pnl, 'res': res})
        
    tdf = pd.DataFrame(trades)
    n_t = len(tdf)
    if n_t == 0: return {}
    w = len(tdf[tdf['res'] == 'WIN']); l = len(tdf[tdf['res'] == 'LOSS'])
    wr = (w / (w + l)) * 100.0 if (w + l) > 0 else 0
    tot_pnl = tdf['pnl'].sum()
    gw = tdf[tdf['pnl'] > 0]['pnl'].sum(); gl = abs(tdf[tdf['pnl'] < 0]['pnl'].sum())
    pf = gw / (gl + 1e-6) if gl > 0 else 99.0
    buy_cnt = len(tdf[tdf['sig'] == 'BUY']); sel_cnt = len(tdf[tdf['sig'] == 'SELL'])
    return {
        "name": name, "pnl": round(tot_pnl, 2), "roc": round((tot_pnl/500)*100, 1),
        "trades": n_t, "wr": round(wr, 2), "pf": round(pf, 2), "max_dd": round(max_dd, 2),
        "buy_pct": round(buy_cnt/n_t*100, 1), "sel_pct": round(sel_cnt/n_t*100, 1)
    }

# Evaluasi PRO Standalone
def evaluate_pro(probs, name, mode="standard", friction=0.35, use_runner=False):
    closes = df_test['close'].values; highs = df_test['high'].values; lows = df_test['low'].values
    opens = df_test['open'].values
    pu = probs[:, 1] * 100.0; pd_ = probs[:, 0] * 100.0
    n = len(closes)
    trades = []; active_until = -1; max_bars = 25
    equity = 500.0; peak = 500.0; max_dd = 0.0
    active_pos = None
    
    if mode == "unstrangled_loop":
        # Simulasi sesuai eksperimen_optimal_pro_v6_harmonized_unstrangled.py
        for i in range(n - 1):
            h_price = highs[i+1]; l_price = lows[i+1]
            if active_pos is not None:
                active_pos['bars'] += 1
                pt = active_pos['type']; ep = active_pos['ep']; sl = active_pos['sl']; tp = active_pos['tp']
                cfloat = (h_price - ep) - friction if pt == 'BUY' else (ep - l_price) - friction
                if cfloat > active_pos['peak']: active_pos['peak'] = cfloat
                
                # Trailing 2-tier
                if active_pos['peak'] >= 2.20: sl = max(sl, ep + 0.30) if pt == 'BUY' else min(sl, ep - 0.30)
                if active_pos['peak'] >= 5.50: sl = max(sl, ep + 3.00) if pt == 'BUY' else min(sl, ep - 3.00)
                active_pos['sl'] = sl
                
                closed = False; pnl = 0.0
                if pt == 'BUY':
                    if h_price >= tp: closed = True; pnl = (tp - ep) - friction
                    elif l_price <= sl: closed = True; pnl = (sl - ep) - friction
                else:
                    if l_price <= tp: closed = True; pnl = (ep - tp) - friction
                    elif h_price >= sl: closed = True; pnl = (ep - sl) - friction
                    
                if not closed and active_pos['bars'] >= max_bars:
                    closed = True
                    xp = closes[i+1]
                    pnl = (xp - ep) - friction if pt == 'BUY' else (ep - xp) - friction
                    
                if closed:
                    equity += pnl
                    if equity > peak: peak = equity
                    dd = peak - equity
                    if dd > max_dd: max_dd = dd
                    trades.append({'sig': pt, 'pnl': pnl})
                    active_pos = None
                    continue
                    
            if active_pos is None:
                p_u = pu[i]; p_d = pd_[i]
                sig = None
                if p_u >= 60.0 and p_u > p_d: sig = 'BUY'; tp_d = 12.50 if p_u >= 65.0 else 9.50; sl_d = 5.00
                elif p_d >= 60.0 and p_d > p_u: sig = 'SELL'; tp_d = 12.50 if p_d >= 65.0 else 9.50; sl_d = 5.00
                if sig is not None:
                    bonus = (closes[i] - lows[i]) * 0.35 if sig == 'BUY' else (highs[i] - closes[i]) * 0.35
                    ep = closes[i] - bonus if sig == 'BUY' else closes[i] + bonus
                    sl_p = ep - sl_d if sig == 'BUY' else ep + sl_d
                    tp_p = ep + tp_d if sig == 'BUY' else ep - tp_d
                    active_pos = {'type': sig, 'ep': ep, 'sl': sl_p, 'tp': tp_p, 'bars': 0, 'peak': 0.0}
    else:
        # Simulasi Standard Master dengan active_until
        for i in range(n - max_bars):
            if i <= active_until: continue
            row = df_test.iloc[i]
            p_u = pu[i]; p_d = pd_[i]
            sig = None; conf = 0.0
            if p_u >= 60.0 and p_u > p_d: sig = 'BUY'; conf = p_u
            elif p_d >= 60.0 and p_d > p_u: sig = 'SELL'; conf = p_d
            if sig is None: continue
            
            bonus = (closes[i] - lows[i]) * 0.35 if sig == 'BUY' else (highs[i] - closes[i]) * 0.35
            ep = closes[i] - bonus if sig == 'BUY' else closes[i] + bonus
            sl_val = 5.00
            tp_val = 12.50 if conf >= 65.0 else 9.50
            if use_runner:
                is_align = (sig == 'BUY' and row['Trend_H1_Bull'] == 1) or (sig == 'SELL' and row['Trend_H1_Bull'] == 0)
                if is_align: tp_val = 16.00
                
            tp_p = ep + tp_val if sig == 'BUY' else ep - tp_val
            sl_p = ep - sl_val if sig == 'BUY' else ep + sl_val
            cur_sl = sl_p
            tier1 = False; tier2 = False; tier3 = False
            pnl = 0.0; res = 'BEP'
            
            for step in range(1, max_bars + 1):
                cur_idx = i + step
                h_b = highs[cur_idx]; l_b = lows[cur_idx]; c_b = closes[cur_idx]
                if sig == 'BUY':
                    fl = h_b - ep
                    if use_runner and fl >= 8.50 and not tier3: cur_sl = max(cur_sl, ep + 5.50); tier3 = True
                    elif fl >= 5.50 and not tier2: cur_sl = max(cur_sl, ep + 3.00); tier2 = True
                    elif fl >= 2.20 and not tier1 and not tier2: cur_sl = max(cur_sl, ep + 0.30); tier1 = True
                    
                    if h_b >= tp_p: res = 'WIN'; pnl = tp_val - friction; active_until = cur_idx; break
                    elif l_b <= cur_sl:
                        if tier3: res = 'WIN'; pnl = 5.50 - friction
                        elif tier2: res = 'WIN'; pnl = 3.00 - friction
                        elif tier1: res = 'BEP'; pnl = 0.30 - friction
                        else: res = 'LOSS'; pnl = -sl_val - friction
                        active_until = cur_idx; break
                else:
                    fl = ep - l_b
                    if use_runner and fl >= 8.50 and not tier3: cur_sl = min(cur_sl, ep - 5.50); tier3 = True
                    elif fl >= 5.50 and not tier2: cur_sl = min(cur_sl, ep - 3.00); tier2 = True
                    elif fl >= 2.20 and not tier1 and not tier2: cur_sl = min(cur_sl, ep - 0.30); tier1 = True
                    
                    if l_b <= tp_p: res = 'WIN'; pnl = tp_val - friction; active_until = cur_idx; break
                    elif h_b >= cur_sl:
                        if tier3: res = 'WIN'; pnl = 5.50 - friction
                        elif tier2: res = 'WIN'; pnl = 3.00 - friction
                        elif tier1: res = 'BEP'; pnl = 0.30 - friction
                        else: res = 'LOSS'; pnl = -sl_val - friction
                        active_until = cur_idx; break
                        
                if step == max_bars:
                    diff = (c_b - ep) if sig == 'BUY' else (ep - c_b)
                    pnl = round(diff - friction, 2)
                    res = 'WIN' if pnl > 0.25 else ('LOSS' if pnl < 0.0 else 'BEP')
                    active_until = cur_idx
                    
            equity += pnl
            if equity > peak: peak = equity
            dd = peak - equity
            if dd > max_dd: max_dd = dd
            trades.append({'sig': sig, 'pnl': pnl})
            
    tdf = pd.DataFrame(trades)
    n_t = len(tdf)
    if n_t == 0: return {}
    wins = tdf[tdf['pnl'] > 0.25]; losses = tdf[tdf['pnl'] < 0.0]
    decided = len(wins) + len(losses)
    wr = len(wins) / decided * 100.0 if decided > 0 else 0
    tot_pnl = tdf['pnl'].sum()
    gw = wins['pnl'].sum(); gl = abs(losses['pnl'].sum())
    pf = gw / (gl + 1e-6) if gl > 0 else 99.0
    buy_cnt = len(tdf[tdf['sig'] == 'BUY']); sel_cnt = len(tdf[tdf['sig'] == 'SELL'])
    return {
        "name": name, "pnl": round(tot_pnl, 2), "roc": round((tot_pnl/500)*100, 1),
        "trades": n_t, "wr": round(wr, 2), "pf": round(pf, 2), "max_dd": round(max_dd, 2),
        "buy_pct": round(buy_cnt/n_t*100, 1), "sel_pct": round(sel_cnt/n_t*100, 1)
    }

# RUN BENCHMARKS
print("\n" + "="*125)
print("HASIL EKSEKUSI HEAD-TO-HEAD PADA 5.000 CANDLE OOS IDENTIK:")
print("="*125)

# 1. Skripsi 65F Status Quo Unbalanced (Entry at Close vs Next Open)
sk1 = evaluate_skripsi(p_sk_sq, "1. Skripsi 65F Status Quo (Entry Close, Friksi $0.35)", use_confluence=False, entry_at_close=True, friction=0.35)
sk2 = evaluate_skripsi(p_sk_sq, "2. Skripsi 65F Status Quo (Entry Next Open, Friksi $0.35)", use_confluence=False, entry_at_close=False, friction=0.35)
sk3 = evaluate_skripsi(p_sk_sq, "3. Skripsi 65F Status Quo (Dengan Gating SMC Confluence)", use_confluence=True, entry_at_close=False, friction=0.35)

# 2. Skripsi 65F Balanced Retrained
sk4 = evaluate_skripsi(p_sk_bal, "4. Skripsi 65F Balanced Retrained (Pure AI Prob >= 60%)", use_confluence=False, entry_at_close=False, friction=0.35)
sk5 = evaluate_skripsi(p_sk_bal, "5. Skripsi 65F Balanced Retrained (Dengan Gating SMC Confluence)", use_confluence=True, entry_at_close=False, friction=0.35)

# 3. PRO V5.4 Standalone
pro1 = evaluate_pro(p_pro_77, "6. PRO V5.4 Standalone Ideal (Loop Asli $1.845, Friksi $0.30)", mode="unstrangled_loop", friction=0.30, use_runner=False)
pro2 = evaluate_pro(p_pro_77, "7. PRO V5.4 Standalone Ideal (Loop Asli, Standar Baku Friksi $0.35)", mode="unstrangled_loop", friction=0.35, use_runner=False)
pro3 = evaluate_pro(p_pro_77, "8. PRO V5.4 Master Standalone (Standar Baku Isolasi Active_Until)", mode="standard", friction=0.35, use_runner=False)
pro4 = evaluate_pro(p_pro_77, "9. PRO + Trend-Aligned Runner TP $16.00 (Standar Baku)", mode="standard", friction=0.35, use_runner=True)

all_res = [sk1, sk2, sk3, sk4, sk5, pro1, pro2, pro3, pro4]
df_final = pd.DataFrame(all_res)
for _, r in df_final.iterrows():
    print(f"{r['name']:<65} | PnL: ${r['pnl']:>8.2f} ({r['roc']:>5.1f}%) | Tr: {r['trades']:>4} | WR: {r['wr']:>5.1f}% | PF: {r['pf']:>4.2f} | MaxDD: ${r['max_dd']:>6.2f} | BUY: {r['buy_pct']}% / SELL: {r['sel_pct']}%")
print("="*125)
