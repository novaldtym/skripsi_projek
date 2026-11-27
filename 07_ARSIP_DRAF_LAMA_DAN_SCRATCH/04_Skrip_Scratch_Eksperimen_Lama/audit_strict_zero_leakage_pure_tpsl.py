"""
========================================================================================
AUDIT KETAT 100% ZERO-LEAKAGE CAUSAL & PURE TP $8.50 / SL $6.50 (TANPA BEP / TANPA TRAILING)
========================================================================================
Tujuan:
1. Memastikan 100% TIDAK ADA LEAKAGE (Lookahead) di seluruh fitur:
   - H1 di-shift(1) sebelum reindex (hanya lilin H1 yang sudah tutup sempurna)
   - H4 di-shift(1) sebelum reindex
   - D1 di-shift(1) sebelum reindex
   - DXY di-shift(1) sebelum reindex
   - Swing High/Low di-shift(1)
   - Zero shift(-N) pada feature matrix!
2. Memastikan simulasi 100% PURE FIXED TP/SL:
   - TIDAK ADA BEP (+ $0.50)
   - TIDAK ADA Trailing Stop (+ $2.00 / + $4.50)
   - TIDAK ADA 5-bar artificial cutoff (asal profit > $0.25 dicap WIN)
   - Murni: Hit TP $8.50 (+ $8.15 net) atau Hit SL $6.50 (- $6.85 net)!
3. Menguji pada dataset OOS 5.000 candle MT5 (~2.5 bulan) dan melihat Win Rate & PnL aslinya!
========================================================================================
"""

import os, sys, warnings, numpy as np, pandas as pd, MetaTrader5 as mt5
from lightgbm import LGBMClassifier
import joblib

warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

sys.path.insert(0, os.path.abspath('.'))

# 1. Pull 25,000 candles from MT5
print("📥 Mengambil 25.000 candle M15, 8.000 H1, 2.500 H4, 600 D1, 25.000 DXY...")
if not mt5.initialize():
    print("Gagal koneksi MT5")
    sys.exit(1)

sym = "XAUUSD" if mt5.symbol_info("XAUUSD") else "XAUUSDm"
r15 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 25000)
rh1 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1, 0, 8000)
rh4 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4, 0, 2500)
rd1 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_D1, 0, 600)
try: rx = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 25000)
except: rx = None
mt5.shutdown()

df = pd.DataFrame(r15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_h1 = pd.DataFrame(rh1); df_h1['time'] = pd.to_datetime(df_h1['time'], unit='s'); df_h1.set_index('time', inplace=True)
df_h4 = pd.DataFrame(rh4); df_h4['time'] = pd.to_datetime(df_h4['time'], unit='s'); df_h4.set_index('time', inplace=True)
df_d1 = pd.DataFrame(rd1); df_d1['time'] = pd.to_datetime(df_d1['time'], unit='s'); df_d1.set_index('time', inplace=True)
df_dxy = pd.DataFrame(rx) if rx is not None else None
if df_dxy is not None: df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

# 2. Extract 100% Causal Zero-Leakage Features
print("⚙️ Ekstraksi Fitur 100% Causal (Zero Leakage Check)...")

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

# SMC Causal
ema50_m15 = df['close'].ewm(span=50, adjust=False).mean()
df['CHoCH_Bull'] = ((df['close'] > df['Swing_High_20']) & (df['close'].shift(5) < ema50_m15)).astype(int)
df['CHoCH_Bear'] = ((df['close'] < df['Swing_Low_20']) & (df['close'].shift(5) > ema50_m15)).astype(int)
df['BOS_Bull']   = ((df['close'] > df['Swing_High_20']) & (df['Volume_Ratio'] >= 1.2)).astype(int)
df['BOS_Bear']   = ((df['close'] < df['Swing_Low_20']) & (df['Volume_Ratio'] >= 1.2)).astype(int)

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
df['Fibo_Dist_500'] = (df['close'] - (roll_high - roll_range * 0.500)) / df['close']
df['Fibo_Dist_618'] = (df['close'] - (roll_high - roll_range * 0.618)) / df['close']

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

# Causal DXY (Shift 1 bar to prevent current bar leak)
if df_dxy is not None and len(df_dxy) > 0:
    dxy_m15 = df_dxy['close'].shift(1).reindex(df.index, method='ffill').fillna(method='bfill')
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

# STRICT CAUSAL H1 & H4: Shift 1 bar on higher timeframe so ONLY closed bars are reindexed!
h1_closed = df_h1['close'].shift(1).reindex(df.index, method='ffill').fillna(method='bfill')
h1_ema50 = h1_closed.ewm(span=50, adjust=False).mean()
df['Trend_H1_Bull']   = (h1_closed > h1_ema50).astype(int)
df['Trend_H1_Strong'] = ((h1_closed - h1_ema50).abs() / h1_closed > 0.003).astype(int)
df['H1_Dist_EMA50']   = (h1_closed - h1_ema50) / (h1_closed + 1e-6)

h4_closed = df_h4['close'].shift(1).reindex(df.index, method='ffill').fillna(method='bfill')
h4_ema50 = h4_closed.ewm(span=50, adjust=False).mean()
df['Trend_H4_Bull'] = (h4_closed > h4_ema50).astype(int)
df['H4_Dist_EMA50'] = (h4_closed - h4_ema50) / (h4_closed + 1e-6)

# Volatility & Momentum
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

# Slanted Geometry (Strict Causal: lookback 30 bars of closed prices)
lookback_pat = 30
x_pat = np.arange(lookback_pat)
x_m = np.mean(x_pat)
denom_p = np.sum((x_pat - x_m) ** 2)
w_p = (x_pat - x_m) / denom_p

closes_np = df['close'].values; highs_np = df['high'].values; lows_np = df['low'].values
# Gunakan shift(1) agar garis kanal dibentuk dari lilin SEBELUMNYA!
s_high = pd.Series(highs_np, index=df.index).shift(1).rolling(lookback_pat).apply(lambda y: np.dot(y, w_p), raw=True).fillna(0).values
s_low  = pd.Series(lows_np, index=df.index).shift(1).rolling(lookback_pat).apply(lambda y: np.dot(y, w_p), raw=True).fillna(0).values

mean_h = pd.Series(highs_np, index=df.index).shift(1).rolling(lookback_pat).mean().fillna(0).values
mean_l = pd.Series(lows_np, index=df.index).shift(1).rolling(lookback_pat).mean().fillna(0).values
int_h  = mean_h - s_high * x_m
int_l  = mean_l - s_low * x_m

curr_x = lookback_pat - 1
dyn_res = s_high * curr_x + int_h
dyn_sup = s_low * curr_x + int_l

df['Slope_Upper_Channel']     = s_high / (closes_np + 1e-6)
df['Slope_Lower_Channel']     = s_low / (closes_np + 1e-6)
df['Channel_Convergence']     = (s_low - s_high) / (closes_np + 1e-6) * 1000.0
df['Slanted_Channel_Pos']     = np.clip((closes_np - dyn_sup) / (dyn_res - dyn_sup + 1e-6), -0.5, 1.5)
df['Dist_Slanted_Support']    = (closes_np - dyn_sup) / (closes_np + 1e-6)
df['Dist_Slanted_Resistance'] = (dyn_res - closes_np) / (closes_np + 1e-6)

df['Is_Ascending_Channel']  = ((s_high > 0.05) & (s_low > 0.05) & (np.abs(s_high - s_low) <= 0.15)).astype(int)
df['Is_Descending_Channel'] = ((s_high < -0.05) & (s_low < -0.05) & (np.abs(s_high - s_low) <= 0.15)).astype(int)
df['Is_Falling_Wedge']      = ((s_high < -0.05) & (s_low < -0.05) & (s_high > s_low + 0.08)).astype(int)
df['Is_Rising_Wedge']       = ((s_high > 0.05) & (s_low > 0.05) & (s_low > s_high + 0.08)).astype(int)

# Continuous Alpha
df['Absorption_Supply_Score'] = (df['Volume_Ratio'] * (df['Upper_Wick_Ratio'] ** 2)) / (df['Dist_Resistance'] + 0.0005)
df['Absorption_Demand_Score'] = (df['Volume_Ratio'] * (df['Lower_Wick_Ratio'] ** 2)) / (df['Dist_Support'] + 0.0005)

# Macro D1 (Shift 1 bar)
if df_d1 is not None and len(df_d1) > 0:
    d1_closed = df_d1.shift(1)
    d1_hi_20 = d1_closed['high'].rolling(20, min_periods=1).max().reindex(df.index, method='ffill').fillna(method='bfill')
    d1_lo_20 = d1_closed['low'].rolling(20, min_periods=1).min().reindex(df.index, method='ffill').fillna(method='bfill')
    d1_c     = d1_closed['close'].reindex(df.index, method='ffill').fillna(method='bfill')
    df['Macro_D1_Pos'] = (d1_c - d1_lo_20) / ((d1_hi_20 - d1_lo_20) + 1e-6)
else:
    df['Macro_D1_Pos'] = 0.5

# List of 48 Clean Causal Core Features
CLEAN_CAUSAL_FEATS = [
    'Body_Ratio', 'Lower_Wick_Ratio', 'Upper_Wick_Ratio', 'FVG_Bull', 'FVG_Bear',
    'Dist_Support', 'Dist_Resistance', 'Swing_Range_Ratio', 'Volume_Ratio',
    'CHoCH_Bull', 'CHoCH_Bear', 'BOS_Bull', 'BOS_Bear',
    'Liquidity_Sweep_High', 'Liquidity_Sweep_Low', 'Order_Block_Bull', 'Order_Block_Bear',
    'Fibo_Pos_100', 'Fibo_Dist_382', 'Fibo_Dist_500', 'Fibo_Dist_618',
    'RSI_14', 'BB_Bandwidth', 'BB_Pos', 'XAU_Return_1', 'XAU_Return_3', 'XAU_Return_5',
    'ATR_14', 'ADX_14',
    'DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return',
    'DXY_Dist_Resistance', 'DXY_Dist_Support', 'DXY_At_Demand_POI',
    'Trend_H1_Bull', 'Trend_H1_Strong', 'H1_Dist_EMA50',
    'Trend_H4_Bull', 'H4_Dist_EMA50',
    'Slope_Upper_Channel', 'Slope_Lower_Channel', 'Channel_Convergence',
    'Slanted_Channel_Pos', 'Dist_Slanted_Support', 'Dist_Slanted_Resistance',
    'Is_Ascending_Channel', 'Is_Descending_Channel', 'Is_Falling_Wedge', 'Is_Rising_Wedge',
    'Absorption_Supply_Score', 'Absorption_Demand_Score', 'Macro_D1_Pos'
]

print(f"Total Fitur Clean Causal: {len(CLEAN_CAUSAL_FEATS)} Fitur")

# Partition: 20,000 Train, 5,000 Test OOS (32-bar Causal Purge Buffer)
df_clean = df.dropna(subset=CLEAN_CAUSAL_FEATS).copy()
test_len = 5000
BUFFER = 32

train_df = df_clean.iloc[:-(test_len + BUFFER)].copy()
test_df  = df_clean.iloc[-test_len:].copy()

print(f"Partisi Data: Train={len(train_df):,} lilin, OOS Test={len(test_df):,} lilin (2.5 Bulan)")

# Labeling: PATH DEPENDENT TRIPLE-BARRIER (Horizon 32 lilin / 8 Jam)
# TP $8.50 hit BEFORE SL $6.50
HORIZON = 32
TP_VAL = 8.50
SL_VAL = 6.50

c_tr = train_df['close'].values; h_tr = train_df['high'].values; l_tr = train_df['low'].values
n_tr = len(c_tr)
train_y = np.zeros(n_tr, dtype=int)

for i in range(n_tr - HORIZON):
    c0 = c_tr[i]
    b_hit = 0; s_hit = 0
    for s in range(1, HORIZON + 1):
        if l_tr[i + s] <= c0 - SL_VAL: b_hit = -1; break
        if h_tr[i + s] >= c0 + TP_VAL: b_hit = 1; break
    for s in range(1, HORIZON + 1):
        if h_tr[i + s] >= c0 + SL_VAL: s_hit = -1; break
        if l_tr[i + s] <= c0 - TP_VAL: s_hit = 1; break
        
    if b_hit == 1 and s_hit != 1: train_y[i] = 1 # BUY
    elif s_hit == 1 and b_hit != 1: train_y[i] = 2 # SELL
    else: train_y[i] = 0 # NOISE

print(f"Distribusi Target Train: Noise={(train_y==0).sum()}, Buy={(train_y==1).sum()}, Sell={(train_y==2).sum()}")

# Train Model Causal LightGBM
print("🧠 Melatih Model Causal Zero-Leakage (LightGBM Heavy Regularization)...")
clf = LGBMClassifier(
    n_estimators=450, learning_rate=0.02, num_leaves=31, max_depth=6, min_child_samples=40,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_alpha=2.0, reg_lambda=8.0,
    random_state=42, verbose=-1, objective='multiclass', num_class=3
)
clf.fit(train_df[CLEAN_CAUSAL_FEATS].values, train_y)

# PURE TP/SL SIMULATION (NO BEP, NO TRAILING, NO 5-BAR CUTOFF)
probs_oos = clf.predict_proba(test_df[CLEAN_CAUSAL_FEATS].values)
close_t = test_df['close'].values; high_t = test_df['high'].values; low_t = test_df['low'].values
n_t = len(close_t)

FRICTION = 0.35 # $0.35 spread & slippage riil
MAX_HOLD = 48   # Maksimal 12 jam

def run_pure_simulation(thresh_pct):
    act = -1; trades = []
    bal = 500.0; peak = 500.0; max_dd = 0.0
    
    for i in range(n_t - MAX_HOLD):
        if i <= act: continue
        p = probs_oos[i]
        pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
        
        sig = None
        if pb >= thresh_pct and pb > ps and pb > pn: sig = 'BUY'
        elif ps >= thresh_pct and ps > pb and ps > pn: sig = 'SELL'
        if sig is None: continue
        
        entry = close_t[i]; res = None; pnl = 0.0
        # MURNI: Cari apakah menyentuh Fixed TP (+8.50) atau Fixed SL (-6.50)
        # TIDAK ADA BEP (+0.50), TIDAK ADA TRAILING!
        for s in range(1, MAX_HOLD + 1):
            ci = i + s
            if sig == 'BUY':
                if low_t[ci] <= entry - SL_VAL:
                    res = 'LOSS'; pnl = -SL_VAL - FRICTION; act = ci; break
                if high_t[ci] >= entry + TP_VAL:
                    res = 'WIN'; pnl = TP_VAL - FRICTION; act = ci; break
            else:
                if high_t[ci] >= entry + SL_VAL:
                    res = 'LOSS'; pnl = -SL_VAL - FRICTION; act = ci; break
                if low_t[ci] <= entry - TP_VAL:
                    res = 'WIN'; pnl = TP_VAL - FRICTION; act = ci; break
                    
        # Jika dalam 48 bar belum menyentuh TP atau SL (sangat jarang):
        if res is None:
            cx = close_t[i + MAX_HOLD]
            raw = (cx - entry) if sig == 'BUY' else (entry - cx)
            pnl = raw - FRICTION
            res = 'WIN' if pnl > 0 else 'LOSS'
            act = i + MAX_HOLD
            
        bal += pnl
        if bal > peak: peak = bal
        dd = peak - bal
        if dd > max_dd: max_dd = dd
        trades.append((res, pnl))
        
    num_trades = len(trades)
    if num_trades == 0: return 0, 0, 0, 0.0, 0.0, 0.0, 0.0
    wins = [t for t in trades if t[0] == 'WIN']
    losses = [t for t in trades if t[0] == 'LOSS']
    w_cnt = len(wins); l_cnt = len(losses)
    wr = round(w_cnt / num_trades * 100, 1)
    loss_ratio = round(l_cnt / w_cnt, 2) if w_cnt > 0 else 99.0
    net_pnl = round(bal - 500.0, 2)
    gw = w_cnt * (TP_VAL - FRICTION)
    gl = l_cnt * (SL_VAL + FRICTION)
    pf = round(gw / gl, 2) if gl > 0 else 99.0
    trades_per_day = round(num_trades / 52.0, 1)
    return num_trades, w_cnt, l_cnt, wr, loss_ratio, net_pnl, pf, round(max_dd, 2), trades_per_day

print("\n" + "="*125)
print("🛡️ HASIL PENGUJIAN 100% CAUSAL ZERO-LEAKAGE (PURE FIXED TP $8.50 / SL $6.50 — NO BEP / NO TRAILING):")
print("="*125)
print(f"{'Threshold':<12} | {'Trades':<7} | {'Trades/Hari':<12} | {'W / L':<10} | {'Win Rate':<10} | {'Loss/Win':<10} | {'Net PnL (USD)':<15} | {'Profit Factor':<14} | {'Max DD':<8}")
print("-" * 125)

for th in [52.0, 54.0, 56.0, 58.0, 60.0, 62.0, 65.0]:
    n_tr, w, l, wr, lr, pnl, pf, dd, tpd = run_pure_simulation(th)
    hit = "🏆 [WIN > 2x LOSS]" if lr <= 0.50 else ""
    print(f"Conf >= {th:4.1f}% | {n_tr:<7} | {tpd:>4.1f} trd/h   | {w:<4}/{l:<4} | {wr:>6.1f}%   | {lr:>6.2f}x    | +${pnl:>9.2f} USD   | {pf:>6.2f}         | ${dd:>5.2f}  {hit}")

print("="*125)

# Save the zero-leakage verified model
joblib.dump(clf, 'model_m15_pro_causal_zero_leakage.pkl')
print("\n💾 Model 100% Zero-Leakage berhasil disimpan ke model_m15_pro_causal_zero_leakage.pkl")
