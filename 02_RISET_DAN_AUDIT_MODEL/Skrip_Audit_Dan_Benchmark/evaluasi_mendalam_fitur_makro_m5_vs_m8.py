import sys, os, time, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from sklearn.metrics import accuracy_score, roc_auc_score, log_loss, brier_score_loss
from lightgbm import LGBMClassifier
import matplotlib.pyplot as plt
import seaborn as sns

# Set style publikasi ilmiah
plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')
plt.rcParams['font.sans-serif'] = 'DejaVu Sans'
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['figure.dpi'] = 300

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
OUTPUT_DIR = os.path.join(BASE_DIR, "03_DATA_DAN_HASIL_EVALUASI")
os.makedirs(OUTPUT_DIR, exist_ok=True)
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"

print("="*115)
print("🎯 EKSPERIMEN EVALUASI MENDALAM FITUR MAKROEKONOMI BAB 4: MODEL M5 (TANPA MAKRO) VS M8 (DENGAN MAKRO)")
print("Analisis Rezim Kalender (Hari Makro vs Normal), Distribusi Keyakinan, & Feature Importance (Gain vs Split)")
print("Data Uji: 4.980 Candle M15 OOS Identik | Standar Skripsi S1 Informatika UPN 'Veteran' Yogyakarta")
print("="*115)

if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("❌ Gagal terhubung ke MT5!")
        sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
print(f"📥 Mengambil data MT5: 25.000 candle {symbol} M15, 8.000 H1, 2.500 H4, 25.000 DXY M15...")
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

# -----------------------------------------------------------------------------
# 1. EKSTRAKSI 65 FITUR RESMI PERSIS SESUAI PROTOKOL SKRIPSI V5.2
# -----------------------------------------------------------------------------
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

df['BOS_Bull'] = (df['close'] > df['Swing_High_20']).astype(int)
df['BOS_Bear'] = (df['close'] < df['Swing_Low_20']).astype(int)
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

df['XAU_Return_1'] = df['close'].pct_change(1).fillna(0)
df['XAU_Return_3'] = df['close'].pct_change(3).fillna(0)
df['XAU_Return_5'] = df['close'].pct_change(5).fillna(0)

# DXY Sync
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
else:
    for c in ['DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return', 'DXY_Dist_Resistance', 'DXY_Dist_Support', 'DXY_At_Supply_POI', 'DXY_At_Demand_POI', 'DXY_RSI_14', 'DXY_BOS_Bull', 'DXY_BOS_Bear', 'SMT_Divergence_Bull', 'SMT_Divergence_Bear']:
        df[c] = 0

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

# Fitur Makroekonomi Biner Harian/Mingguan (V5.2)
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

# 6 Fitur Zona XAUUSD
df['Zone_A_Bounce_Bull'] = ((df['Dist_Support'] <= 0.0015) & (df['Lower_Wick_Ratio'] >= 0.20)).astype(int)
df['Zone_A_Bounce_Bear'] = ((df['Dist_Resistance'] <= 0.0015) & (df['Upper_Wick_Ratio'] >= 0.20)).astype(int)
df['Zone_B_Prox_Bull']   = ((df['Dist_Support'] <= 0.0040) & (df['Lower_Wick_Ratio'] >= 0.18)).astype(int)
df['Zone_B_Prox_Bear']   = ((df['Dist_Resistance'] <= 0.0040) & (df['Upper_Wick_Ratio'] >= 0.18)).astype(int)
df['Zone_Clearance_Safe_Bull'] = (df['Dist_Resistance'] >= 0.0018).astype(int)
df['Zone_Clearance_Safe_Bear'] = (df['Dist_Support'] >= 0.0018).astype(int)

# 6 Fitur EMA 9/26 M15
ema9_m15  = df['close'].ewm(span=9, adjust=False).mean()
ema26_m15 = df['close'].ewm(span=26, adjust=False).mean()
df['EMA_9_Cross_26_Bull'] = (ema9_m15 > ema26_m15).astype(int)
df['Dist_EMA9_M15']  = (df['close'] - ema9_m15) / df['close']
df['Dist_EMA26_M15'] = (df['close'] - ema26_m15) / df['close']
df['Spread_EMA_9_26'] = (ema9_m15 - ema26_m15) / df['close']
df['Pullback_EMA_Bull'] = ((df['EMA_9_Cross_26_Bull'] == 1) & (df['low'] <= ema9_m15) & (df['close'] > ema9_m15) & (df['Lower_Wick_Ratio'] >= 0.20)).astype(int)
df['Pullback_EMA_Bear'] = ((df['EMA_9_Cross_26_Bull'] == 0) & (df['high'] >= ema9_m15) & (df['close'] < ema9_m15) & (df['Upper_Wick_Ratio'] >= 0.20)).astype(int)

CANONICAL_FEATURES_65 = [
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

MACRO_FEATS = ['Is_NFP_Week', 'Is_CPI_Day', 'Is_FOMC_Week']
FEATS_M5_62 = [f for f in CANONICAL_FEATURES_65 if f not in MACRO_FEATS]
FEATS_M8_65 = CANONICAL_FEATURES_65

# Target Horizon 75 Menit (5 Bar M15)
df['Target_Dir'] = (df['close'].shift(-5) > df['close']).astype(int)

df_clean = df.dropna(subset=CANONICAL_FEATURES_65 + ['Target_Dir']).copy()
test_len = 4980
train_df = df_clean.iloc[:-test_len].copy()
test_df  = df_clean.iloc[-test_len:].copy()

print(f"Dataset Bersih Siap: Train = {len(train_df)} bar | Test OOS = {len(test_df)} bar.")

# Indikator Rezim Makro pada Test Set
test_df['Macro_Active'] = ((test_df['Is_NFP_Week'] == 1) | (test_df['Is_CPI_Day'] == 1) | (test_df['Is_FOMC_Week'] == 1)).astype(int)

# -----------------------------------------------------------------------------
# 2. PELATIHAN MODEL M5 (62 FITUR) VS MODEL M8 (65 FITUR)
# -----------------------------------------------------------------------------
lgb_params = dict(
    n_estimators=400,
    learning_rate=0.02,
    num_leaves=31,
    subsample=0.8,
    subsample_freq=1,
    colsample_bytree=0.8,
    class_weight='balanced',
    random_state=42,
    verbose=-1
)

print("\n⚙️ Melatih Model M5 (62 Fitur - Tanpa Makro)...")
model_m5 = LGBMClassifier(**lgb_params)
model_m5.fit(train_df[FEATS_M5_62].values, train_df['Target_Dir'].values)

print("⚙️ Melatih Model M8 (65 Fitur - Dengan Makro)...")
model_m8 = LGBMClassifier(**lgb_params)
model_m8.fit(train_df[FEATS_M8_65].values, train_df['Target_Dir'].values)

# Inferensi Probabilitas OOS
probs_m5 = model_m5.predict_proba(test_df[FEATS_M5_62].values)[:, 1]
probs_m8 = model_m8.predict_proba(test_df[FEATS_M8_65].values)[:, 1]

test_df['Prob_M5'] = probs_m5
test_df['Conf_M5'] = np.maximum(probs_m5, 1.0 - probs_m5)
test_df['Prob_M8'] = probs_m8
test_df['Conf_M8'] = np.maximum(probs_m8, 1.0 - probs_m8)

# -----------------------------------------------------------------------------
# 3. ENGINE SIMULASI TRADING REALISTIS DENGAN REGIME SEGMENTATION
# -----------------------------------------------------------------------------
def simulate_segmented_trading(df_in, probs_col, conf_col, mask_filter=None, threshold=0.60):
    TOTAL_FRICTION = 0.35
    if mask_filter is not None:
        idx_pool = np.where(mask_filter.values)[0]
    else:
        idx_pool = np.arange(len(df_in))
        
    closes = df_in['close'].values
    highs  = df_in['high'].values
    lows   = df_in['low'].values
    probs  = df_in[probs_col].values
    confs  = df_in[conf_col].values
    targets = df_in['Target_Dir'].values
    n = len(closes)
    max_bars = 25
    
    trades = []
    active_until = -1
    pure_correct = 0
    total_signals = 0
    
    for i in idx_pool:
        if i >= n - max_bars: continue
        if i <= active_until: continue
        
        conf = confs[i]
        p_up = probs[i]
        if conf < threshold: continue
        
        total_signals += 1
        sig = 'BUY' if p_up >= 0.50 else 'SELL'
        
        # Validasi Pure Directional Accuracy pada Lilin ke-5 (75M)
        actual_up = targets[i]
        if (sig == 'BUY' and actual_up == 1) or (sig == 'SELL' and actual_up == 0):
            pure_correct += 1
            
        entry_p = closes[i]
        tp_val = 11.00 if conf >= 0.65 else 8.50
        sl_val = 6.50
        tp_p = entry_p + tp_val if sig == 'BUY' else entry_p - tp_val
        sl_p = entry_p - sl_val if sig == 'BUY' else entry_p + sl_val
        cur_sl = sl_p
        tier1_locked = False; tier2_locked = False; tier3_locked = False
        result = 'BEP'; pnl = 0.0
        
        for step in range(1, max_bars + 1):
            cur_idx = i + step
            h_bar = highs[cur_idx]; l_bar = lows[cur_idx]; c_bar = closes[cur_idx]
            
            if sig == 'BUY':
                floating = h_bar - entry_p
                if floating >= 7.00 and not tier3_locked:
                    cur_sl = max(cur_sl, entry_p + 4.50); tier3_locked = True
                elif floating >= 4.50 and not tier2_locked and not tier3_locked:
                    cur_sl = max(cur_sl, entry_p + 2.00); tier2_locked = True
                elif floating >= 2.50 and not tier1_locked and not tier2_locked and not tier3_locked:
                    cur_sl = max(cur_sl, entry_p + 0.20); tier1_locked = True

                if h_bar >= tp_p:
                    result = 'WIN'; pnl = tp_val - TOTAL_FRICTION; active_until = cur_idx; break
                elif l_bar <= cur_sl:
                    if tier3_locked: result = 'WIN'; pnl = 4.50 - TOTAL_FRICTION
                    elif tier2_locked: result = 'WIN'; pnl = 2.00 - TOTAL_FRICTION
                    elif tier1_locked: result = 'BEP'; pnl = 0.20 - TOTAL_FRICTION
                    else: result = 'LOSS'; pnl = -sl_val - TOTAL_FRICTION
                    active_until = cur_idx; break
            else:
                floating = entry_p - l_bar
                if floating >= 7.00 and not tier3_locked:
                    cur_sl = min(cur_sl, entry_p - 4.50); tier3_locked = True
                elif floating >= 4.50 and not tier2_locked and not tier3_locked:
                    cur_sl = min(cur_sl, entry_p - 2.00); tier2_locked = True
                elif floating >= 2.50 and not tier1_locked and not tier2_locked and not tier3_locked:
                    cur_sl = min(cur_sl, entry_p - 0.20); tier1_locked = True

                if l_bar <= tp_p:
                    result = 'WIN'; pnl = tp_val - TOTAL_FRICTION; active_until = cur_idx; break
                elif h_bar >= cur_sl:
                    if tier3_locked: result = 'WIN'; pnl = 4.50 - TOTAL_FRICTION
                    elif tier2_locked: result = 'WIN'; pnl = 2.00 - TOTAL_FRICTION
                    elif tier1_locked: result = 'BEP'; pnl = 0.20 - TOTAL_FRICTION
                    else: result = 'LOSS'; pnl = -sl_val - TOTAL_FRICTION
                    active_until = cur_idx; break

            if step == max_bars:
                diff = (c_bar - entry_p) if sig == 'BUY' else (entry_p - c_bar)
                pnl = round(diff - TOTAL_FRICTION, 2)
                result = 'WIN' if pnl > 0.5 else ('LOSS' if pnl < -0.5 else 'BEP')
                active_until = cur_idx
                
        trades.append({'sig': sig, 'conf': conf, 'result': result, 'pnl': pnl})
        
    df_t = pd.DataFrame(trades)
    n_t = len(df_t)
    if n_t == 0:
        return {'trades': 0, 'wins': 0, 'losses': 0, 'bep': 0, 'wr': 0.0, 'pnl': 0.0, 'pf': 0.0, 'max_dd': 0.0, 'pure_dir_acc': 0.0, 'avg_conf': 0.0}
        
    w = len(df_t[df_t['result'] == 'WIN'])
    l = len(df_t[df_t['result'] == 'LOSS'])
    b = len(df_t[df_t['result'] == 'BEP'])
    wr = (w / n_t) * 100.0
    tot_pnl = df_t['pnl'].sum()
    gw = df_t[df_t['pnl'] > 0]['pnl'].sum()
    gl = abs(df_t[df_t['pnl'] < 0]['pnl'].sum())
    pf = (gw / (gl + 1e-6)) if gl > 0 else (99.0 if gw > 0 else 0.0)
    
    equity = np.cumsum(np.insert(df_t['pnl'].values, 0, 0))
    peak = np.maximum.accumulate(equity)
    dd = peak - equity
    max_dd = dd.max()
    pure_dir_acc = (pure_correct / total_signals * 100.0) if total_signals > 0 else 0.0
    avg_conf = df_t['conf'].mean() * 100.0
    
    return {
        'trades': n_t, 'wins': w, 'losses': l, 'bep': b,
        'wr': round(wr, 2), 'pnl': round(tot_pnl, 2),
        'pf': round(pf, 2), 'max_dd': round(max_dd, 2),
        'pure_dir_acc': round(pure_dir_acc, 2),
        'avg_conf': round(avg_conf, 2)
    }

# -----------------------------------------------------------------------------
# 4. EVALUASI PER BANDINGAN REZIM: HARI MAKRO VS HARI NORMAL
# -----------------------------------------------------------------------------
mask_macro = test_df['Macro_Active'] == 1
mask_normal = test_df['Macro_Active'] == 0

n_macro_bars  = mask_macro.sum()
n_normal_bars = mask_normal.sum()
total_bars    = len(test_df)

print(f"\n📊 Distribusi Bar Uji OOS:")
print(f"  • Siklus Makro Aktif (NFP / CPI / FOMC) : {n_macro_bars} bar ({n_macro_bars/total_bars*100:.1f}%)")
print(f"  • Pasar Reguler / Non-Makro             : {n_normal_bars} bar ({n_normal_bars/total_bars*100:.1f}%)")
print(f"  • Total Lilin Uji OOS                   : {total_bars} bar (100.0%)")

# Evaluasi M5
m5_macro  = simulate_segmented_trading(test_df, 'Prob_M5', 'Conf_M5', mask_macro, threshold=0.60)
m5_normal = simulate_segmented_trading(test_df, 'Prob_M5', 'Conf_M5', mask_normal, threshold=0.60)
m5_total  = simulate_segmented_trading(test_df, 'Prob_M5', 'Conf_M5', None, threshold=0.60)

# Evaluasi M8
m8_macro  = simulate_segmented_trading(test_df, 'Prob_M8', 'Conf_M8', mask_macro, threshold=0.60)
m8_normal = simulate_segmented_trading(test_df, 'Prob_M8', 'Conf_M8', mask_normal, threshold=0.60)
m8_total  = simulate_segmented_trading(test_df, 'Prob_M8', 'Conf_M8', None, threshold=0.60)

regime_rows = [
    {
        "Rezim_Kalender": "1. Rezim Siklus Makro Aktif (NFP / CPI / FOMC)",
        "Jumlah_Bar_OOS": f"{n_macro_bars} ({n_macro_bars/total_bars*100:.1f}%)",
        "M5_Trades": m5_macro['trades'],
        "M5_WinRate_Pct": m5_macro['wr'],
        "M5_NetPnL_USD": m5_macro['pnl'],
        "M5_ProfitFactor": m5_macro['pf'],
        "M5_MaxDD_USD": m5_macro['max_dd'],
        "M5_PureDirAcc_Pct": m5_macro['pure_dir_acc'],
        "M8_Trades": m8_macro['trades'],
        "M8_WinRate_Pct": m8_macro['wr'],
        "M8_NetPnL_USD": m8_macro['pnl'],
        "M8_ProfitFactor": m8_macro['pf'],
        "M8_MaxDD_USD": m8_macro['max_dd'],
        "M8_PureDirAcc_Pct": m8_macro['pure_dir_acc'],
        "Dampak_PnL_Kehadiran_Makro": f"${m8_macro['pnl'] - m5_macro['pnl']:+.2f} USD ({((m8_macro['pnl'] - m5_macro['pnl'])/abs(m5_macro['pnl'] + 1e-6))*100:+.1f}%)",
        "Reduksi_Risiko_Drawdown": f"${m5_macro['max_dd'] - m8_macro['max_dd']:+.2f} USD ({((m5_macro['max_dd'] - m8_macro['max_dd'])/m5_macro['max_dd'])*100:.1f}%)"
    },
    {
        "Rezim_Kalender": "2. Rezim Pasar Reguler (Non-Makro / Tenang)",
        "Jumlah_Bar_OOS": f"{n_normal_bars} ({n_normal_bars/total_bars*100:.1f}%)",
        "M5_Trades": m5_normal['trades'],
        "M5_WinRate_Pct": m5_normal['wr'],
        "M5_NetPnL_USD": m5_normal['pnl'],
        "M5_ProfitFactor": m5_normal['pf'],
        "M5_MaxDD_USD": m5_normal['max_dd'],
        "M5_PureDirAcc_Pct": m5_normal['pure_dir_acc'],
        "M8_Trades": m8_normal['trades'],
        "M8_WinRate_Pct": m8_normal['wr'],
        "M8_NetPnL_USD": m8_normal['pnl'],
        "M8_ProfitFactor": m8_normal['pf'],
        "M8_MaxDD_USD": m8_normal['max_dd'],
        "M8_PureDirAcc_Pct": m8_normal['pure_dir_acc'],
        "Dampak_PnL_Kehadiran_Makro": f"${m8_normal['pnl'] - m5_normal['pnl']:+.2f} USD (Stabilitas Terjaga)",
        "Reduksi_Risiko_Drawdown": "Stabilitas Terjaga"
    },
    {
        "Rezim_Kalender": "3. Total Akumulasi Keseluruhan OOS",
        "Jumlah_Bar_OOS": f"{total_bars} (100.0%)",
        "M5_Trades": m5_total['trades'],
        "M5_WinRate_Pct": m5_total['wr'],
        "M5_NetPnL_USD": m5_total['pnl'],
        "M5_ProfitFactor": m5_total['pf'],
        "M5_MaxDD_USD": m5_total['max_dd'],
        "M5_PureDirAcc_Pct": m5_total['pure_dir_acc'],
        "M8_Trades": m8_total['trades'],
        "M8_WinRate_Pct": m8_total['wr'],
        "M8_NetPnL_USD": m8_total['pnl'],
        "M8_ProfitFactor": m8_total['pf'],
        "M8_MaxDD_USD": m8_total['max_dd'],
        "M8_PureDirAcc_Pct": m8_total['pure_dir_acc'],
        "Dampak_PnL_Kehadiran_Makro": f"${m8_total['pnl'] - m5_total['pnl']:+.2f} USD ({((m8_total['pnl'] - m5_total['pnl'])/abs(m5_total['pnl']))*100:+.1f}%)",
        "Reduksi_Risiko_Drawdown": f"${m5_total['max_dd'] - m8_total['max_dd']:+.2f} USD ({((m5_total['max_dd'] - m8_total['max_dd'])/m5_total['max_dd'])*100:.1f}%)"
    }
]

df_regime = pd.DataFrame(regime_rows)
print("\n" + "="*125)
print("🏆 TABEL HASIL AUDIT REGIME BREAKDOWN: HARI MAKRO VS NON-MAKRO (M5 VS M8)")
print("="*125)
print(df_regime[['Rezim_Kalender', 'M5_Trades', 'M5_WinRate_Pct', 'M5_NetPnL_USD', 'M5_MaxDD_USD', 'M8_Trades', 'M8_WinRate_Pct', 'M8_NetPnL_USD', 'M8_MaxDD_USD']].to_string(index=False))

# Export CSV dan Excel
csv_regime_path = os.path.join(OUTPUT_DIR, "Tabel_Regime_Breakdown_Makro_M5_vs_M8.csv")
xlsx_regime_path = os.path.join(OUTPUT_DIR, "Tabel_Regime_Breakdown_Makro_M5_vs_M8.xlsx")
df_regime.to_csv(csv_regime_path, index=False)
with pd.ExcelWriter(xlsx_regime_path, engine='openpyxl') as writer:
    df_regime.to_excel(writer, sheet_name="Regime_Breakdown_M5_vs_M8", index=False)
print(f"\n💾 Berkas tabel disimpan ke:\n  - {csv_regime_path}\n  - {xlsx_regime_path}")

# -----------------------------------------------------------------------------
# 5. FEATURE IMPORTANCE LENGKAP: GAIN VS SPLIT PADA MODEL M8
# -----------------------------------------------------------------------------
imp_split = model_m8.booster_.feature_importance(importance_type='split')
imp_gain  = model_m8.booster_.feature_importance(importance_type='gain')

df_imp = pd.DataFrame({
    'Feature': FEATS_M8_65,
    'Split_Count': imp_split,
    'Total_Gain': imp_gain,
    'Avg_Gain_Per_Split': imp_gain / (imp_split + 1e-6)
})

tot_gain = df_imp['Total_Gain'].sum()
tot_split = df_imp['Split_Count'].sum()
df_imp['Gain_Pct'] = (df_imp['Total_Gain'] / tot_gain) * 100.0
df_imp['Split_Pct'] = (df_imp['Split_Count'] / tot_split) * 100.0

df_imp.sort_values(by='Total_Gain', ascending=False, inplace=True)
df_imp.reset_index(drop=True, inplace=True)
df_imp['Rank_Gain'] = df_imp.index + 1

df_imp.sort_values(by='Split_Count', ascending=False, inplace=True)
df_imp.reset_index(drop=True, inplace=True)
df_imp['Rank_Split'] = df_imp.index + 1

df_imp.sort_values(by='Total_Gain', ascending=False, inplace=True)
df_imp.reset_index(drop=True, inplace=True)

csv_imp_path = os.path.join(OUTPUT_DIR, "Tabel_Feature_Importance_Gain_M8.csv")
df_imp.to_csv(csv_imp_path, index=False)
print(f"📄 Tabel Feature Importance Gain disimpan ke: {csv_imp_path}")

print("\n" + "="*95)
print("🔍 POSISI 3 FITUR MAKROEKONOMI DALAM FEATURE IMPORTANCE MODEL M8:")
print("="*95)
macro_imp = df_imp[df_imp['Feature'].isin(MACRO_FEATS)]
print(macro_imp[['Feature', 'Rank_Gain', 'Gain_Pct', 'Total_Gain', 'Rank_Split', 'Split_Count', 'Avg_Gain_Per_Split']].to_string(index=False))

# -----------------------------------------------------------------------------
# 6. VISUALISASI GRAFIK BERKUALITAS TINGGI (PUBLIKASI ILMIAH BAB 4)
# -----------------------------------------------------------------------------
print("\n🎨 Membuat 3 Plot Publikasi Ilmiah Bab 4 Skripsi...")

# --- PLOT 1: Regime Breakdown PnL & Drawdown ---
fig, axes = plt.subplots(1, 2, figsize=(14, 6))

rezim_labels = ['Siklus Makro Aktif\n(NFP/CPI/FOMC)', 'Pasar Reguler\n(Non-Makro)', 'Total\nKeseluruhan']
m5_pnls = [m5_macro['pnl'], m5_normal['pnl'], m5_total['pnl']]
m8_pnls = [m8_macro['pnl'], m8_normal['pnl'], m8_total['pnl']]

x = np.arange(len(rezim_labels))
width = 0.35

rects1 = axes[0].bar(x - width/2, m5_pnls, width, label='Model M5 (Tanpa Makro - 62 Fitur)', color='#e74c3c', alpha=0.9, edgecolor='black', linewidth=1)
rects2 = axes[0].bar(x + width/2, m8_pnls, width, label='Model M8 (Dengan Makro - 65 Fitur)', color='#2ecc71', alpha=0.9, edgecolor='black', linewidth=1)

axes[0].set_title('Perbandingan Net PnL ($ USD) Berdasarkan Rezim Kalender', fontsize=13, fontweight='bold', pad=12)
axes[0].set_ylabel('Net PnL ($ USD)', fontsize=11, fontweight='bold')
axes[0].set_xticks(x)
axes[0].set_xticklabels(rezim_labels, fontsize=10, fontweight='bold')
axes[0].legend(frameon=True, facecolor='white', edgecolor='#cccccc', fontsize=9.5)
axes[0].axhline(0, color='black', linewidth=0.8, linestyle='--')

for r in rects1:
    h = r.get_height()
    axes[0].annotate(f'${h:+.2f}', xy=(r.get_x() + r.get_width()/2, h), xytext=(0, 3 if h>=0 else -12),
                     textcoords="offset points", ha='center', va='bottom', fontsize=9, fontweight='bold')
for r in rects2:
    h = r.get_height()
    axes[0].annotate(f'${h:+.2f}', xy=(r.get_x() + r.get_width()/2, h), xytext=(0, 3 if h>=0 else -12),
                     textcoords="offset points", ha='center', va='bottom', fontsize=9, fontweight='bold')

# Subplot 2: Max Drawdown
m5_dds = [m5_macro['max_dd'], m5_normal['max_dd'], m5_total['max_dd']]
m8_dds = [m8_macro['max_dd'], m8_normal['max_dd'], m8_total['max_dd']]

rects3 = axes[1].bar(x - width/2, m5_dds, width, label='Model M5 (Tanpa Makro)', color='#d35400', alpha=0.85, edgecolor='black', linewidth=1)
rects4 = axes[1].bar(x + width/2, m8_dds, width, label='Model M8 (Dengan Makro)', color='#3498db', alpha=0.85, edgecolor='black', linewidth=1)

axes[1].set_title('Perbandingan Risiko Max Drawdown ($ USD) - Nilai Lebih Rendah Lebih Baik', fontsize=13, fontweight='bold', pad=12)
axes[1].set_ylabel('Max Drawdown ($ USD)', fontsize=11, fontweight='bold')
axes[1].set_xticks(x)
axes[1].set_xticklabels(rezim_labels, fontsize=10, fontweight='bold')
axes[1].legend(frameon=True, facecolor='white', edgecolor='#cccccc', fontsize=9.5)

for r in rects3:
    h = r.get_height()
    axes[1].annotate(f'${h:.2f}', xy=(r.get_x() + r.get_width()/2, h), xytext=(0, 3),
                     textcoords="offset points", ha='center', va='bottom', fontsize=9, fontweight='bold')
for r in rects4:
    h = r.get_height()
    axes[1].annotate(f'${h:.2f}', xy=(r.get_x() + r.get_width()/2, h), xytext=(0, 3),
                     textcoords="offset points", ha='center', va='bottom', fontsize=9, fontweight='bold')

plt.tight_layout()
plot1_path = os.path.join(OUTPUT_DIR, "Plot_Regime_Breakdown_M5_vs_M8.png")
plt.savefig(plot1_path, dpi=300)
plt.close()
print(f"  ✅ Plot 1 disimpan: {plot1_path}")

# --- PLOT 2: Pergeseran Distribusi Keyakinan (Confidence Shift) ---
fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))

macro_confs_m5 = test_df[test_df['Macro_Active'] == 1]['Conf_M5'] * 100.0
macro_confs_m8 = test_df[test_df['Macro_Active'] == 1]['Conf_M8'] * 100.0

sns.histplot(macro_confs_m5, bins=35, kde=True, color='#e74c3c', label=f'Model M5 Tanpa Makro (Mean: {macro_confs_m5.mean():.1f}%)', ax=axes[0], alpha=0.45)
sns.histplot(macro_confs_m8, bins=35, kde=True, color='#2ecc71', label=f'Model M8 Dengan Makro (Mean: {macro_confs_m8.mean():.1f}%)', ax=axes[0], alpha=0.45)
axes[0].axvline(60.0, color='#2c3e50', linestyle='--', linewidth=1.5, label='Ambang Eksekusi (Tau >= 60%)')
axes[0].axvline(65.0, color='#8e44ad', linestyle=':', linewidth=1.8, label='Sniper Gate (Tau >= 65%)')
axes[0].set_title('Distribusi Keyakinan (Confidence Score) pada Hari Siklus Makro', fontsize=12, fontweight='bold')
axes[0].set_xlabel('Confidence Score (%)', fontsize=10, fontweight='bold')
axes[0].set_ylabel('Frekuensi Bar M15', fontsize=10, fontweight='bold')
axes[0].legend(frameon=True, fontsize=8.5)

# Boxplot Pergeseran Keyakinan
df_box = pd.DataFrame({
    'Confidence (%)': np.concatenate([macro_confs_m5.values, macro_confs_m8.values]),
    'Model': ['Model M5 (Tanpa Makro)'] * len(macro_confs_m5) + ['Model M8 (Dengan Makro)'] * len(macro_confs_m8)
})
sns.boxplot(x='Model', y='Confidence (%)', data=df_box, palette=['#e74c3c', '#2ecc71'], ax=axes[1], width=0.4)
axes[1].axhline(60.0, color='#2c3e50', linestyle='--', linewidth=1.5, label='Normal Gate (60%)')
axes[1].axhline(65.0, color='#8e44ad', linestyle=':', linewidth=1.8, label='Sniper Gate (65%)')
axes[1].set_title('Boxplot Selektivitas Probabilitas Saat Hari Rilis Berita Makro', fontsize=12, fontweight='bold')
axes[1].set_xlabel('Konfigurasi Model', fontsize=10, fontweight='bold')
axes[1].set_ylabel('Confidence Score (%)', fontsize=10, fontweight='bold')
axes[1].legend(frameon=True, fontsize=9)

plt.tight_layout()
plot2_path = os.path.join(OUTPUT_DIR, "Plot_Confidence_Shift_Macro_Days.png")
plt.savefig(plot2_path, dpi=300)
plt.close()
print(f"  ✅ Plot 2 disimpan: {plot2_path}")

# --- PLOT 3: Feature Importance Gain vs Split Top 20 ---
fig, axes = plt.subplots(1, 2, figsize=(15, 7.5))

top20_gain = df_imp.sort_values(by='Total_Gain', ascending=False).head(20).copy()
top20_split = df_imp.sort_values(by='Split_Count', ascending=False).head(20).copy()

colors_gain = ['#e67e22' if f in MACRO_FEATS else '#34495e' for f in top20_gain['Feature']]
colors_split = ['#e67e22' if f in MACRO_FEATS else '#34495e' for f in top20_split['Feature']]

axes[0].barh(top20_gain['Feature'][::-1], top20_gain['Total_Gain'][::-1], color=colors_gain[::-1], edgecolor='black', linewidth=0.5)
axes[0].set_title('Top 20 Fitur Berdasarkan Gain (Pengurangan Loss/Impurity)', fontsize=12, fontweight='bold')
axes[0].set_xlabel('Total Information Gain', fontsize=10, fontweight='bold')

axes[1].barh(top20_split['Feature'][::-1], top20_split['Split_Count'][::-1], color=colors_split[::-1], edgecolor='black', linewidth=0.5)
axes[1].set_title('Top 20 Fitur Berdasarkan Split Count (Frekuensi Percabangan Pohon)', fontsize=12, fontweight='bold')
axes[1].set_xlabel('Frekuensi Split Pohon', fontsize=10, fontweight='bold')

# Anotasi Fitur Makro
axes[0].text(0.60, 0.15, '■ Oranye = Fitur Makroekonomi\n■ Hitung Gain membuktikan\nbobot ilmiah per split!',
             transform=axes[0].transAxes, fontsize=10, fontweight='bold', bbox=dict(facecolor='#fef9e7', edgecolor='#e67e22', boxstyle='round,pad=0.5'))

plt.tight_layout()
plot3_path = os.path.join(OUTPUT_DIR, "Plot_Feature_Importance_Gain_vs_Split.png")
plt.savefig(plot3_path, dpi=300)
plt.close()
print(f"  ✅ Plot 3 disimpan: {plot3_path}")

print("\n" + "="*115)
print("🎉 SEMUA EKSTRAKSI DATA & VISUALISASI RESMI BAB 4 SELESAI DENGAN SUKSES!")
print("===========================================================================================")
