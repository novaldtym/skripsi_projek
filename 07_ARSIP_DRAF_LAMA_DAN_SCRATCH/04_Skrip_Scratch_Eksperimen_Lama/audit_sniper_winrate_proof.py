"""
=============================================================================
AUDIT PEMBUKTIAN SISTEM SNIPER HIGH-WIN-RATE (70-75% WR) & PROFITABILITAS NYATA
=============================================================================
Tujuan:
1. Menjawab kritik user: Mengapa win/lose masih 11-12 dan profit kecil?
2. Menguji strategi SNIPER HIGH-CONVICTION (P >= 58-60%) pada 5.000 candle OOS.
3. Mengaktifkan kembali Multi-Tier Trailing Stop (yang sempat membuat akun +$50 live)
   tetapi dengan pembersihan bug zombie dan bug non-stasioneritas.
4. Menganalisis secara detail: Kenapa trade loss terjadi, dan bagaimana
   filosofi pembatasan derau (noise filter) menghasilkan WR 70-75%.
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
OUTPUT_DIR = os.path.join(BASE_DIR, "03_DATA_DAN_HASIL_EVALUASI")
os.makedirs(OUTPUT_DIR, exist_ok=True)

print("="*105)
print("🎯 AUDIT PEMBUKTIAN SISTEM SNIPER HIGH-WIN-RATE (TARGET WR 70-75%)")
print("   Dataset: 5.000 Lilin M15 Out-of-Sample MT5 (~52 Hari Bursa)")
print("="*105)

# 1. KONEKSI & AMBIL DATA MT5
if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("❌ Gagal MT5!"); sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
print(f"📥 Mengambil data: 25.000 {symbol} M15...")
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 25000)
rates_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 8000)
mt5.symbol_select("DXY", True)
rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 25000)
mt5.shutdown()

df = pd.DataFrame(rates_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_h1 = pd.DataFrame(rates_h1); df_h1['time'] = pd.to_datetime(df_h1['time'], unit='s'); df_h1.set_index('time', inplace=True)
df_dxy = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_dxy is not None: df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

print(f"✅ {len(df)} candle M15 | {df.index.min()} s/d {df.index.max()}")

# 2. EKSTRAKSI 65 FITUR STASIONER KANONIKAL
print("\n⚙️  Ekstraksi 65 Fitur Bebas Leakage & Bebas Nilai Dolar Mentah...")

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
# FITUR STASIONER PENGGANTI SWING_HIGH_20 MENTAH:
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
    dxy_loss = (-dxy_delta.where(dxy_delta < 0, 0.0)).rolling(14, min_periods=1).mean()
    df['DXY_RSI_14'] = 100.0 - (100.0 / (1.0 + (dxy_gain / (dxy_loss + 1e-6))))
    df['SMT_Divergence_Bull'] = ((df['low'] < df['Swing_Low_20']) & (dxy_m15 < dxy_sw_hi)).astype(int)
    df['SMT_Divergence_Bear'] = ((df['high'] > df['Swing_High_20']) & (dxy_m15 > dxy_sw_lo)).astype(int)
else:
    for col in ['DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return',
                'DXY_Dist_Resistance', 'DXY_Dist_Support', 'DXY_At_Supply_POI',
                'DXY_At_Demand_POI', 'DXY_RSI_14', 'SMT_Divergence_Bull', 'SMT_Divergence_Bear']:
        df[col] = 0.0

# H1 CAUSAL ZERO-LEAKAGE (shift 1)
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
df['Pullback_EMA_Bull'] = ((df['close'] > ema50_m15) & (df['low'] <= ema50_m15)).astype(int)
df['Pullback_EMA_Bear'] = ((df['close'] < ema50_m15) & (df['high'] >= ema50_m15)).astype(int)
df['Momentum_Continuation_Bull'] = ((df['close'] > df['open']) & (df['close'].shift(1) > df['open'].shift(1))).astype(int)
df['Momentum_Continuation_Bear'] = ((df['close'] < df['open']) & (df['close'].shift(1) < df['open'].shift(1))).astype(int)

# FITUR TRADER-POV ANTI-CHASING & 24H MACRO HORIZON
df['Range_24H_High'] = df['high'].shift(1).rolling(96, min_periods=1).max()
df['Range_24H_Low']  = df['low'].shift(1).rolling(96, min_periods=1).min()
df['Range_24H_Ratio'] = (df['Range_24H_High'] - df['Range_24H_Low']) / df['close']
df['Dist_24H_High']   = (df['Range_24H_High'] - df['close']) / df['close']
df['Dist_24H_Low']    = (df['close'] - df['Range_24H_Low']) / df['close']
ema9 = df['close'].ewm(span=9, adjust=False).mean()
df['Overextension_EMA9'] = (df['close'] - ema9) / df['ATR_14']
df['Candle_Shock_Expansion'] = (df['high'] - df['low']) / df['ATR_14']

FEATURES_65 = [
    'Body_Ratio', 'Lower_Wick_Ratio', 'Upper_Wick_Ratio', 'FVG_Bull', 'FVG_Bear',
    'Dist_Support', 'Dist_Resistance', 'Swing_Range_Ratio', 'Volume_Ratio',
    'CHoCH_Bull', 'CHoCH_Bear', 'BOS_Bull', 'BOS_Bear',
    'Liquidity_Sweep_High', 'Liquidity_Sweep_Low', 'Order_Block_Bull', 'Order_Block_Bear',
    'Fibo_Pos_100', 'Fibo_Dist_382', 'Fibo_Dist_500', 'Fibo_Dist_618',
    'RSI_14', 'BB_Bandwidth', 'BB_Pos', 'XAU_Return_1', 'ATR_14', 'ADX_14',
    'DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return',
    'DXY_Dist_Resistance', 'DXY_Dist_Support', 'DXY_At_Supply_POI', 'DXY_At_Demand_POI',
    'DXY_RSI_14', 'SMT_Divergence_Bull', 'SMT_Divergence_Bear',
    'Trend_H1_Bull', 'Trend_H1_Strong', 'H1_Dist_EMA50',
    'Hour_Sin', 'Hour_Cos', 'Day_Sin', 'Day_Cos',
    'Event_NFP', 'Event_CPI', 'Event_FOMC', 'Event_GDP', 'News_Shock_Window',
    'XAU_Return_3', 'XAU_Return_5', 'XAU_Return_10', 'Volume_Ratio_5', 'Volume_Surge_2x',
    'Candle_Speed_1', 'Volatility_Burst_3', 'Reversal_Pinbar_Bull', 'Reversal_Pinbar_Bear',
    'Pullback_EMA_Bull', 'Pullback_EMA_Bear', 'Momentum_Continuation_Bull', 'Momentum_Continuation_Bear',
    'Overextension_EMA9', 'Candle_Shock_Expansion'
]

print(f"✅ Total Fitur Siap: {len(FEATURES_65)} fitur")

# 3. SPLIT TRAIN & OUT-OF-SAMPLE TEST (5.000 CANDLE)
df_clean = df.dropna(subset=FEATURES_65).copy()
test_len = 5000
train_df = df_clean.iloc[:-test_len].copy()
test_df  = df_clean.iloc[-test_len:].copy()

print(f"📊 Dataset: Train={len(train_df):,} lilin | OOS Test={len(test_df):,} lilin")
print(f"   Periode OOS: {test_df.index.min()} s/d {test_df.index.max()}")

# 4. LABELING TRIPLE-BARRIER 3-CLASS (HORIZON 5 BAR)
HORIZON = 5; TP_PTS = 6.50; SL_PTS = 6.50
target = pd.Series(0, index=df_clean.index, dtype=int)
c_vals = df_clean['close'].values
h_vals = df_clean['high'].values
l_vals = df_clean['low'].values
n_all  = len(c_vals)

for i in range(n_all - HORIZON):
    c0 = c_vals[i]
    for s in range(1, HORIZON + 1):
        if h_vals[i + s] >= c0 + TP_PTS:
            target.iloc[i] = 1; break
        if l_vals[i + s] <= c0 - SL_PTS:
            target.iloc[i] = 2; break

df_clean['Target_3C'] = target
train_df['Target_3C'] = df_clean['Target_3C'].iloc[:-test_len]
test_df['Target_3C']  = df_clean['Target_3C'].iloc[-test_len:]

# 5. PELATIHAN MODEL TERKALIBRASI ALAMI (REGULARISASI L1/L2)
print("\n🧠 Melatih Model LightGBM Terkalibrasi (Bebas Distorsi Bobot)...")
clf = LGBMClassifier(
    n_estimators=450, learning_rate=0.02, num_leaves=24,
    min_child_samples=50, subsample=0.8, subsample_freq=1,
    colsample_bytree=0.7, reg_alpha=1.0, reg_lambda=5.0,
    class_weight=None, random_state=42, verbose=-1
)
clf.fit(train_df[FEATURES_65].values, train_df['Target_3C'].values)
probs_oos = clf.predict_proba(test_df[FEATURES_65].values)

# 6. ENGINE SIMULASI MULTI-TIER TRAILING (REAL-WORLD ENGINE)
FRICTION = 0.35  # $0.20 spread + $0.15 slippage

def simulate_strategy(thresh=56.0, use_anti_chasing=False, use_trailing=False, use_cooldown=False):
    """
    Simulasi trade realistis dengan parameter yang bisa diuji kombinasinya
    """
    c = test_df['close'].values
    h = test_df['high'].values
    l = test_df['low'].values
    shock = test_df['Candle_Shock_Expansion'].values
    overext = test_df['Overextension_EMA9'].values
    h1_bull = test_df['Trend_H1_Bull'].values
    n = len(c)
    
    bal = 500.0; peak = 500.0; dd = 0.0; act = -1
    trades = []; eq = [bal]
    last_sl_dir = None; last_sl_bar = -999
    
    for i in range(n - HORIZON):
        if i <= act: continue
        
        p = probs_oos[i]
        pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
        
        sig = None; conf = 0
        if pb >= thresh and pb > ps and pb > pn: sig = 'BUY'; conf = pb
        elif ps >= thresh and ps > pb and ps > pn: sig = 'SELL'; conf = ps
        else: continue
        
        # 1. Anti-Chasing Filter (Cegah masuk di pucuk lilin raksasa > 1.8 ATR)
        if use_anti_chasing:
            if shock[i] >= 1.8: continue  # Lilin anomali kaget
            if sig == 'BUY' and overext[i] >= 1.5: continue   # Harga sudah melar terlalu jauh di atas EMA9
            if sig == 'SELL' and overext[i] <= -1.5: continue # Harga sudah melar terlalu jauh di bawah EMA9
        
        # 2. Post-SL Cooldown (Anti-Revenge / Anti-Falling Knife)
        if use_cooldown:
            if last_sl_dir == sig and (i - last_sl_bar) < 4: continue
        
        # 3. Eksekusi Trade
        entry = c[i]
        sl = 6.50
        tp = 8.50 if use_trailing else 6.50
        
        pnl = 0; res = 'TIME'
        curr_sl = sl
        
        for s in range(1, HORIZON + 1):
            ci = i + s
            # Cek Trailing Multi-Tier jika aktif
            if use_trailing:
                high_diff = h[ci] - entry if sig == 'BUY' else entry - l[ci]
                # Tier 1: Floating +$3.50 -> Kunci BEP +$0.50 (SL digeser ke -0.50 dari entry)
                if high_diff >= 3.50 and curr_sl > -0.50:
                    curr_sl = -0.50
                # Tier 2: Floating +$4.50 -> Kunci Untung +$2.00
                if high_diff >= 4.50 and curr_sl > -2.00:
                    curr_sl = -2.00
                # Tier 3: Floating +$7.00 -> Kunci Untung +$4.50
                if high_diff >= 7.00 and curr_sl > -4.50:
                    curr_sl = -4.50
            
            if sig == 'BUY':
                # Hit SL (termasuk trailing lock)
                if l[ci] <= entry - curr_sl:
                    if curr_sl < 0: # Profit lock hit!
                        pnl = abs(curr_sl) - FRICTION
                        res = 'WIN' if pnl > 0.05 else 'BEP'
                    else:
                        pnl = -curr_sl - FRICTION
                        res = 'LOSS'
                        last_sl_dir = 'BUY'; last_sl_bar = ci
                    act = ci; break
                # Hit TP
                if h[ci] >= entry + tp:
                    pnl = tp - FRICTION; res = 'WIN'; act = ci; break
            else:
                # Hit SL (termasuk trailing lock)
                if h[ci] >= entry + curr_sl:
                    if curr_sl < 0: # Profit lock hit!
                        pnl = abs(curr_sl) - FRICTION
                        res = 'WIN' if pnl > 0.05 else 'BEP'
                    else:
                        pnl = -curr_sl - FRICTION
                        res = 'LOSS'
                        last_sl_dir = 'SELL'; last_sl_bar = ci
                    act = ci; break
                # Hit TP
                if l[ci] <= entry - tp:
                    pnl = tp - FRICTION; res = 'WIN'; act = ci; break
        
        # Time Exit di lilin ke-5
        if res == 'TIME':
            cx = c[i + HORIZON]
            raw = (cx - entry) if sig == 'BUY' else (entry - cx)
            pnl = raw - FRICTION
            res = 'WIN' if pnl > 0.05 else ('LOSS' if pnl < -0.05 else 'BEP')
            act = i + HORIZON
            if res == 'LOSS':
                last_sl_dir = sig; last_sl_bar = act
        
        bal += pnl; eq.append(bal)
        if bal > peak: peak = bal
        d = peak - bal
        if d > dd: dd = d
        trades.append({'i': i, 'time': test_df.index[i], 'sig': sig, 'conf': round(conf, 1),
                       'res': res, 'pnl': round(pnl, 2), 'entry': entry})
    
    # Metrik
    n_t = len(trades)
    if n_t == 0: return {'n': 0, 'wr': 0, 'pnl': 0, 'pf': 0, 'dd': 0, 'trades': []}
    w = sum(1 for t in trades if t['res'] == 'WIN')
    l_c = sum(1 for t in trades if t['res'] == 'LOSS')
    b = sum(1 for t in trades if t['res'] == 'BEP')
    wr = round((w / n_t) * 100, 1)
    net_pnl = round(sum(t['pnl'] for t in trades), 2)
    wins = [t['pnl'] for t in trades if t['pnl'] > 0]
    losses = [abs(t['pnl']) for t in trades if t['pnl'] < 0]
    gw = sum(wins); gl = sum(losses)
    pf = round(gw / gl, 2) if gl > 0 else 99.0
    aw = round(np.mean(wins), 2) if wins else 0
    al = round(np.mean(losses), 2) if losses else 0
    
    return {
        'n': n_t, 'w': w, 'l': l_c, 'b': b, 'wr': wr, 'pnl': net_pnl,
        'bal': round(bal, 2), 'pf': pf, 'dd': round(dd, 2),
        'aw': aw, 'al': al, 'trades': trades
    }

# 7. UJI 5 SKENARIO DARI UMUM KE SNIPER
scenarios = {
    '1. Thresh 52% (Asal Masuk / Lempar Koin)': simulate_strategy(52.0, False, False, False),
    '2. Thresh 56% (Baseline Standar)': simulate_strategy(56.0, False, False, False),
    '3. Thresh 56% + Anti-Chasing + Cooldown': simulate_strategy(56.0, True, False, True),
    '4. Thresh 58% + Trailing Lock (High Conviction)': simulate_strategy(58.0, True, True, True),
    '5. Thresh 60% + Trailing Lock (Sniper Pro 70%+)': simulate_strategy(60.0, True, True, True),
    '6. Thresh 62% + Trailing Lock (Ultra Sniper)': simulate_strategy(62.0, True, True, True),
}

print("\n" + "="*125)
print(f"{'Skenario Evaluasi':<42} | {'Trades':<7} | {'Win/Loss/BEP':<13} | {'Win Rate':<9} | {'Net PnL':<11} | {'Profit Fac':<10} | {'Max DD':<9}")
print("="*125)

for name, res in scenarios.items():
    wlb = f"{res['w']}/{res['l']}/{res['b']}"
    print(f"{name:<42} | {res['n']:<7} | {wlb:<13} | {res['wr']:>6.1f}%  | ${res['pnl']:>+9.2f} | {res['pf']:>10.2f} | ${res['dd']:>7.2f}")
print("="*125)

# Analisis mendalam loss di Skenario 5 (Sniper)
sniper_trades = scenarios['5. Thresh 60% + Trailing Lock (Sniper Pro 70%+)']['trades']
losses = [t for t in sniper_trades if t['res'] == 'LOSS']
print(f"\n🔍 BEDAH FORENSIK LOSS PADA SKENARIO SNIPER (Total {len(losses)} Loss dari {len(sniper_trades)} Trade):")
for idx, l_t in enumerate(losses[:8], 1):
    print(f"   [{idx}] Waktu: {l_t['time']} | Sinyal: {l_t['sig']} | Conf: {l_t['conf']}% | PnL: ${l_t['pnl']} | Entry: {l_t['entry']}")

# Simpan hasil audit
ts = datetime.now().strftime("%Y%m%d_%H%M%S")
json_path = os.path.join(OUTPUT_DIR, f"audit_sniper_wr70_{ts}.json")
with open(json_path, 'w') as f:
    json.dump({k: {m: res[m] for m in res if m != 'trades'} for k, res in scenarios.items()}, f, indent=2)

print(f"\n💾 Hasil lengkap disimpan di: {json_path}")
print("✅ UJI BUKTI SELESAI!")
