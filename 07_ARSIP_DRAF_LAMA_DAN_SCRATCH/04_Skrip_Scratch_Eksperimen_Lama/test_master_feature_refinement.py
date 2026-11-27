import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd, MetaTrader5 as mt5
from lightgbm import LGBMClassifier
import joblib

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)

# Ingest MT5 data
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
mt5.initialize(path=MT5_PATH)
symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
n_candles = 25000
r_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, n_candles)
try: r_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, n_candles)
except: r_dxy = None
mt5.shutdown()

df = pd.DataFrame(r_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_dxy = pd.DataFrame(r_dxy) if r_dxy is not None else None
if df_dxy is not None:
    df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

print(f"Loaded MT5 data: {len(df)} bars.")

# Let's engineer the full institutional feature pipeline
def extract_master_features(df_m15, df_dxy=None):
    df = df_m15.copy()
    
    # 1. Candlestick geometry
    rng = (df['high'] - df['low']) + 1e-6
    bsz = (df['close'] - df['open']).abs()
    lw = df[['open', 'close']].min(axis=1) - df['low']
    uw = df['high'] - df[['open', 'close']].max(axis=1)
    
    df['Body_Ratio'] = bsz / rng
    df['Lower_Wick_Ratio'] = lw / rng
    df['Upper_Wick_Ratio'] = uw / rng
    df['Candle_Speed_1'] = bsz / rng
    df['Reversal_Pinbar_Bull'] = ((df['Lower_Wick_Ratio'] >= 0.55) & (df['Body_Ratio'] <= 0.30)).astype(int)
    df['Reversal_Pinbar_Bear'] = ((df['Upper_Wick_Ratio'] >= 0.55) & (df['Body_Ratio'] <= 0.30)).astype(int)

    # 2. Volatility & ATR
    tr = pd.concat([df['high'] - df['low'], (df['high'] - df['close'].shift()).abs(), (df['low'] - df['close'].shift()).abs()], axis=1).max(axis=1)
    df['ATR_14'] = tr.rolling(14, min_periods=1).mean() + 1e-6
    a96 = df['ATR_14'].rolling(96, min_periods=1).mean() + 1e-6
    df['ATR_Compression_Ratio'] = df['ATR_14'] / a96
    df['Volatility_Burst_3'] = df['ATR_14'] / (df['ATR_14'].shift(3) + 1e-6)

    # 3. Market Structure Swings (Shifted 1 to avoid lookahead)
    df['Swing_High_20'] = df['high'].shift(1).rolling(20, min_periods=1).max()
    df['Swing_Low_20']  = df['low'].shift(1).rolling(20, min_periods=1).min()
    df['Dist_Support']    = (df['close'] - df['Swing_Low_20']) / df['close']
    df['Dist_Resistance'] = (df['Swing_High_20'] - df['close']) / df['close']
    df['Swing_Range_Ratio'] = (df['Swing_High_20'] - df['Swing_Low_20']) / df['close']

    s_span = (df['Swing_High_20'] - df['Swing_Low_20']) + 1e-6
    eq20 = (df['close'] - df['Swing_Low_20']) / s_span
    df['In_Discount_Zone'] = (eq20 <= 0.40).astype(int)
    df['In_Premium_Zone']  = (eq20 >= 0.60).astype(int)

    # 4. FVG & Liquidity Sweeps
    df['FVG_Bull'] = (df['low'] > df['high'].shift(2)).astype(int)
    df['FVG_Bear'] = (df['high'] < df['low'].shift(2)).astype(int)
    df['Liquidity_Sweep_High'] = ((df['high'] > df['Swing_High_20']) & (df['close'] < df['Swing_High_20'])).astype(int)
    df['Liquidity_Sweep_Low']  = ((df['low'] < df['Swing_Low_20']) & (df['close'] > df['Swing_Low_20'])).astype(int)

    # 5. Volume & Flow
    vol_col = 'tick_volume' if 'tick_volume' in df.columns else 'volume'
    vm20 = df[vol_col].rolling(20, min_periods=1).mean() + 1e-6
    df['Volume_Ratio'] = df[vol_col] / vm20
    df['Volume_Surge_2x'] = (df['Volume_Ratio'] >= 2.0).astype(int)
    df['Volume_Ratio_5'] = df[vol_col] / (df[vol_col].rolling(5, min_periods=1).mean() + 1e-6)

    # 6. Oscillators
    delta15 = df['close'].diff()
    gain15 = delta15.where(delta15 > 0, 0.0).rolling(14, min_periods=1).mean()
    loss15 = (-delta15.where(delta15 < 0, 0.0)).rolling(14, min_periods=1).mean()
    df['RSI_14'] = 100.0 - (100.0 / (1.0 + (gain15 / (loss15 + 1e-6))))

    sma20 = df['close'].rolling(20, min_periods=1).mean()
    std20 = df['close'].rolling(20, min_periods=1).std().fillna(0)
    df['BB_Bandwidth'] = (4 * std20) / (sma20 + 1e-9)
    df['BB_Pos'] = (df['close'] - (sma20 - 2*std20)) / (4*std20 + 1e-6)
    df['XAU_Return_1'] = df['close'].pct_change(1).fillna(0)
    df['XAU_Return_3'] = df['close'].pct_change(3).fillna(0)
    df['XAU_Return_5'] = df['close'].pct_change(5).fillna(0)
    df['XAU_Return_10'] = df['close'].pct_change(10).fillna(0)

    hd = df['high'].diff(); ld = -df['low'].diff()
    pdm = np.where((hd > ld) & (hd > 0), hd, 0.0)
    mdm = np.where((ld > hd) & (ld > 0), ld, 0.0)
    pdi = 100 * (pd.Series(pdm, index=df.index).rolling(14, min_periods=1).mean() / df['ATR_14'])
    mdi = 100 * (pd.Series(mdm, index=df.index).rolling(14, min_periods=1).mean() / df['ATR_14'])
    dx = 100 * ((pdi - mdi).abs() / (pdi + mdi + 1e-6))
    df['ADX_14'] = dx.rolling(14, min_periods=1).mean()

    # 7. Multi-scale EMA System (Zero Lookahead Continuous)
    e9   = df['close'].ewm(span=9, adjust=False).mean()
    e21  = df['close'].ewm(span=21, adjust=False).mean()
    e50  = df['close'].ewm(span=50, adjust=False).mean()
    e200 = df['close'].ewm(span=200, adjust=False).mean()
    e800 = df['close'].ewm(span=800, adjust=False).mean()

    df['Bull_Ribbon_M15'] = ((e9 > e21) & (e21 > e50) & (e50 > e200)).astype(int)
    df['Bear_Ribbon_M15'] = ((e9 < e21) & (e21 < e50) & (e50 < e200)).astype(int)
    df['EMA_Spread']      = (e9 - e200) / (df['ATR_14'] + 1e-6)
    df['Overextension_EMA9'] = (df['close'] - e9) / df['ATR_14']
    df['Trend_H1_Bull']   = (df['close'] > e200).astype(int)
    df['Trend_H1_Strong'] = ((df['close'] > e200) & (e200 > e800)).astype(int)
    df['H1_Dist_EMA50']   = (df['close'] - e200) / (df['close'] + 1e-6)
    df['Trend_H4_Bull']   = (df['close'] > e800).astype(int)

    # 8. Asian Session Sweeps & Distances
    hours = df.index.hour
    is_a = (hours >= 0) & (hours < 7)
    a_hi = df['high'].where(is_a).groupby(df.index.date).transform('max').fillna(method='ffill')
    a_lo = df['low'].where(is_a).groupby(df.index.date).transform('min').fillna(method='ffill')
    df['Sweep_Asia_High'] = ((df['high'] > a_hi) & (df['close'] < a_hi)).astype(int)
    df['Sweep_Asia_Low']  = ((df['low'] < a_lo) & (df['close'] > a_lo)).astype(int)
    df['Dist_Asia_High']  = (a_hi - df['close']) / (df['ATR_14'] + 1e-6)
    df['Dist_Asia_Low']   = (df['close'] - a_lo) / (df['ATR_14'] + 1e-6)

    # 9. Previous Day High / Low Sweeps (Shifted 1 Day - Zero Leakage)
    d_hi = df['high'].groupby(df.index.date).max().shift(1)
    d_lo = df['low'].groupby(df.index.date).min().shift(1)
    d_dt = pd.Series(df.index.date, index=df.index)
    pdh = d_dt.map(d_hi).fillna(method='bfill')
    pdl = d_dt.map(d_lo).fillna(method='bfill')
    df['Sweep_PDH'] = ((df['high'] > pdh) & (df['close'] < pdh)).astype(int)
    df['Sweep_PDL'] = ((df['low'] < pdl) & (df['close'] > pdl)).astype(int)
    df['Dist_PDH']  = (pdh - df['close']) / (df['ATR_14'] + 1e-6)
    df['Dist_PDL']  = (df['close'] - pdl) / (df['ATR_14'] + 1e-6)

    # 10. Multi-Timeframe Highs/Lows
    s96_h = df['high'].shift(1).rolling(96, min_periods=1).max()
    s96_l = df['low'].shift(1).rolling(96, min_periods=1).min()
    df['Range_24H_Ratio'] = (s96_h - s96_l) / df['close']
    df['Dist_24H_High']   = (s96_h - df['close']) / df['close']
    df['Dist_24H_Low']    = (df['close'] - s96_l) / df['close']
    s480_h = df['high'].shift(1).rolling(480, min_periods=1).max()
    s480_l = df['low'].shift(1).rolling(480, min_periods=1).min()
    df['Weekly_Range_Pos'] = (df['close'] - s480_l) / ((s480_h - s480_l) + 1e-6)

    # 11. Sessions & Temporal Cyclical
    df['Hour_Sin'] = np.sin(2 * np.pi * hours / 24.0)
    df['Hour_Cos'] = np.cos(2 * np.pi * hours / 24.0)
    df['Day_Sin']  = np.sin(2 * np.pi * df.index.dayofweek / 7.0)
    df['Day_Cos']  = np.cos(2 * np.pi * df.index.dayofweek / 7.0)
    df['Session_Asia']   = ((hours >= 21) | (hours < 7)).astype(int)
    df['Session_London'] = ((hours >= 7) & (hours < 13)).astype(int)
    df['Session_NY']     = ((hours >= 13) & (hours < 21)).astype(int)

    # 12. DXY Intermarket Features
    if df_dxy is not None and len(df_dxy) > 0:
        dx_m = df_dxy['close'].reindex(df.index, method='ffill').fillna(method='bfill')
        df['DXY_Return_1'] = dx_m.pct_change(1).fillna(0)
        df['DXY_Return_3'] = dx_m.pct_change(3).fillna(0)
        dx_e = dx_m.ewm(span=20).mean()
        df['DXY_Trend'] = (dx_m > dx_e).astype(int)
        df['XAU_DXY_Ratio_Return'] = df['XAU_Return_1'] - df['DXY_Return_1']
        dx_h = dx_m.shift(1).rolling(20, min_periods=1).max()
        dx_l = dx_m.shift(1).rolling(20, min_periods=1).min()
        df['DXY_Dist_Resistance'] = (dx_h - dx_m) / (dx_m + 1e-6)
        df['DXY_Dist_Support']    = (dx_m - dx_l) / (dx_m + 1e-6)
        df['DXY_At_Demand_POI']   = (df['DXY_Dist_Support'] <= 0.0010).astype(int)
        df['DXY_RSI_14'] = 50.0
    else:
        for c in ['DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return',
                  'DXY_Dist_Resistance', 'DXY_Dist_Support', 'DXY_At_Demand_POI', 'DXY_RSI_14']:
            df[c] = 0.0

    # 13. Slanted Channel Geometry (For PRO 73F)
    rh20 = df['high'].shift(1).rolling(20, min_periods=1).max()
    rl20 = df['low'].shift(1).rolling(20, min_periods=1).min()
    df['Slope_Upper_Channel'] = (rh20 - rh20.shift(5)) / df['ATR_14']
    df['Slope_Lower_Channel'] = (rl20 - rl20.shift(5)) / df['ATR_14']
    df['Channel_Width_Ratio'] = (rh20 - rl20) / df['ATR_14']
    df['Slanted_Breakout_Bull'] = ((df['close'] > rh20) & (df['Slope_Upper_Channel'] > 0)).astype(int)
    df['Slanted_Breakout_Bear'] = ((df['close'] < rl20) & (df['Slope_Lower_Channel'] < 0)).astype(int)

    # 14. SMC Break of Structure (CHoCH / BOS)
    ema50_m15 = df['close'].ewm(span=50, adjust=False).mean()
    df['CHoCH_Bull'] = ((df['close'] > df['Swing_High_20']) & (df['close'].shift(5) < ema50_m15)).astype(int)
    df['CHoCH_Bear'] = ((df['close'] < df['Swing_Low_20']) & (df['close'].shift(5) > ema50_m15)).astype(int)
    df['BOS_Bull'] = ((df['close'] > df['Swing_High_20']) & (df['Volume_Ratio'] >= 1.2)).astype(int)
    df['BOS_Bear'] = ((df['close'] < df['Swing_Low_20']) & (df['Volume_Ratio'] >= 1.2)).astype(int)

    # 15. Order Blocks
    avg_body = bsz.rolling(20, min_periods=1).mean()
    imp_up = (df['close'] > df['open']) & (bsz > 1.5 * avg_body)
    imp_dn = (df['close'] < df['open']) & (bsz > 1.5 * avg_body)
    df['Order_Block_Bull'] = ((df['close'] < df['open']).shift(2).fillna(False) & imp_up.fillna(False)).astype(int)
    df['Order_Block_Bear'] = ((df['close'] > df['open']).shift(2).fillna(False) & imp_dn.fillna(False)).astype(int)

    # 16. Fibonacci Positions
    lookback_fibo = 100
    roll_high = df['high'].rolling(lookback_fibo, min_periods=1).max()
    roll_low  = df['low'].rolling(lookback_fibo, min_periods=1).min()
    roll_range = (roll_high - roll_low) + 1e-6
    df['Fibo_Pos_100'] = (df['close'] - roll_low) / roll_range
    df['Fibo_Dist_382'] = (df['close'] - (roll_high - roll_range * 0.382)) / df['close']

    df['Momentum_Continuation_Bull'] = ((df['close'] > df['open']) & (df['close'].shift(1) > df['open'].shift(1))).astype(int)
    df['Momentum_Continuation_Bear'] = ((df['close'] < df['open']) & (df['close'].shift(1) < df['open'].shift(1))).astype(int)

    # In-Model Confluence Features (SMC + Trend + Zone)
    df['Model_Confluence_Bull'] = (df['FVG_Bull'] + df['Liquidity_Sweep_Low'] + df['Bull_Ribbon_M15'] + df['In_Discount_Zone'] + df['Sweep_PDL'] + df['Sweep_Asia_Low']).astype(float)
    df['Model_Confluence_Bear'] = (df['FVG_Bear'] + df['Liquidity_Sweep_High'] + df['Bear_Ribbon_M15'] + df['In_Premium_Zone'] + df['Sweep_PDH'] + df['Sweep_Asia_High']).astype(float)

    # 65 Official Skripsi Features (Now includes Asian Sweeps & Distances!)
    FEATS_65_OFFICIAL = [
        'Body_Ratio', 'Lower_Wick_Ratio', 'Upper_Wick_Ratio', 'FVG_Bull', 'FVG_Bear',
        'Dist_Support', 'Dist_Resistance', 'Swing_Range_Ratio', 'Volume_Ratio',
        'CHoCH_Bull', 'CHoCH_Bear', 'BOS_Bull', 'BOS_Bear',
        'Liquidity_Sweep_High', 'Liquidity_Sweep_Low', 'Order_Block_Bull', 'Order_Block_Bear',
        'Fibo_Pos_100', 'Fibo_Dist_382',
        'RSI_14', 'BB_Bandwidth', 'BB_Pos', 'XAU_Return_1', 'ATR_14', 'ADX_14',
        'DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return',
        'DXY_Dist_Resistance', 'DXY_Dist_Support', 'DXY_At_Demand_POI', 'DXY_RSI_14',
        'Trend_H1_Bull', 'Trend_H1_Strong', 'H1_Dist_EMA50',
        'Trend_H4_Bull', 'Session_Asia', 'Session_London', 'Session_NY',
        'Hour_Sin', 'Hour_Cos', 'Day_Sin', 'Day_Cos',
        'Bull_Ribbon_M15', 'Bear_Ribbon_M15', 'EMA_Spread', 'In_Discount_Zone', 'In_Premium_Zone',
        'Sweep_Asia_High', 'Sweep_Asia_Low', 'Dist_Asia_High', 'Dist_Asia_Low',
        'XAU_Return_3', 'XAU_Return_5', 'XAU_Return_10', 'Volume_Ratio_5', 'Volume_Surge_2x',
        'Candle_Speed_1', 'Volatility_Burst_3', 'Reversal_Pinbar_Bull', 'Reversal_Pinbar_Bear',
        'Range_24H_Ratio', 'Dist_24H_High', 'Dist_24H_Low'
    ] # Exactly 65 features!

    # 73 Official PRO Features (65 + 8 advanced geometry & confluence)
    FEATS_73_OFFICIAL = FEATS_65_OFFICIAL + [
        'Weekly_Range_Pos', 'Overextension_EMA9',
        'Sweep_PDH', 'Sweep_PDL', 'Dist_PDH', 'Dist_PDL',
        'Slope_Upper_Channel', 'Slope_Lower_Channel'
    ] # Exactly 73 features!

    return df, FEATS_65_OFFICIAL, FEATS_73_OFFICIAL

df_feat, f65, f73 = extract_master_features(df, df_dxy=df_dxy)
print(f"Features engineered: f65={len(f65)}, f73={len(f73)}")

test_len = 5000
BUFFER = 32
train_n = len(df_feat) - test_len - BUFFER

train_df = df_feat.iloc[:train_n].copy()
test_df  = df_feat.iloc[-test_len:].copy()

c_tr = train_df['close'].values; h_tr = train_df['high'].values; l_tr = train_df['low'].values
c_te = test_df['close'].values;  h_te = test_df['high'].values;  l_te = test_df['low'].values

TP = 8.50; SL = 6.50; HORIZON = 32; FRICTION = 0.35
y_tr = np.zeros(train_n, dtype=int)
for i in range(train_n - HORIZON):
    c0 = c_tr[i]
    b_hit = 0; s_hit = 0
    for s in range(1, HORIZON + 1):
        if l_tr[i + s] <= c0 - SL: b_hit = -1; break
        if h_tr[i + s] >= c0 + TP: b_hit = 1; break
    for s in range(1, HORIZON + 1):
        if h_tr[i + s] >= c0 + SL: s_hit = -1; break
        if l_tr[i + s] <= c0 - TP: s_hit = 1; break
    if b_hit == 1 and s_hit != 1: y_tr[i] = 1
    elif s_hit == 1 and b_hit != 1: y_tr[i] = 2
    else: y_tr[i] = 0

w_tr = np.ones(train_n)
w_tr[(y_tr == 1) & (train_df['Bull_Ribbon_M15'].values == 1)] = 1.4
w_tr[(y_tr == 2) & (train_df['Bear_Ribbon_M15'].values == 1)] = 1.4

print("Training updated Skripsi 65F...")
clf_65 = LGBMClassifier(
    n_estimators=550, learning_rate=0.02, num_leaves=32, max_depth=6, min_child_samples=42,
    subsample=0.85, subsample_freq=1, colsample_bytree=0.68, reg_alpha=2.2, reg_lambda=7.0,
    random_state=42, verbose=-1, n_jobs=-1
)
clf_65.fit(train_df[f65], y_tr, sample_weight=w_tr)

print("Training updated PRO 73F...")
clf_73 = LGBMClassifier(
    n_estimators=600, learning_rate=0.02, num_leaves=35, max_depth=6, min_child_samples=40,
    subsample=0.85, subsample_freq=1, colsample_bytree=0.68, reg_alpha=2.2, reg_lambda=7.0,
    random_state=42, verbose=-1, n_jobs=-1
)
clf_73.fit(train_df[f73], y_tr, sample_weight=w_tr)

probs_65 = clf_65.predict_proba(test_df[f65])
probs_73 = clf_73.predict_proba(test_df[f73])

def test_sim(probs, c, h, l, mode, th):
    act = -1; trades = []; bal = 500.0; peak = 500.0; max_dd = 0.0
    n = len(c)
    for i in range(n - HORIZON):
        if i <= act: continue
        p = probs[i]
        pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
        sig = None
        if mode == 'Multiclass':
            if pb >= th and pb > ps and pb > pn: sig = 'BUY'
            elif ps >= th and ps > pb and ps > pn: sig = 'SELL'
        elif mode == 'Margin':
            if pb - ps >= th and pb > pn: sig = 'BUY'
            elif ps - pb >= th and ps > pn: sig = 'SELL'
        elif mode == 'Directional':
            dsum = pb + ps
            if dsum >= 1e-6:
                rb = pb / dsum * 100; rs = ps / dsum * 100
                if rb >= th and pb > pn: sig = 'BUY'
                elif rs >= th and ps > pn: sig = 'SELL'

        if sig is None: continue

        entry = c[i]; res = None; pnl = 0.0
        for s in range(1, HORIZON + 1):
            ci = i + s
            if sig == 'BUY':
                if l[ci] <= entry - SL: res = 'LOSS'; pnl = -SL - FRICTION; act = ci; break
                if h[ci] >= entry + TP: res = 'WIN'; pnl = TP - FRICTION; act = ci; break
            else:
                if h[ci] >= entry + SL: res = 'LOSS'; pnl = -SL - FRICTION; act = ci; break
                if l[ci] <= entry - TP: res = 'WIN'; pnl = TP - FRICTION; act = ci; break
        if res is None:
            cx = c[i + HORIZON]
            raw = (cx - entry) if sig == 'BUY' else (entry - cx)
            pnl = raw - FRICTION
            res = 'WIN' if pnl >= 1.50 else ('LOSS' if pnl <= -1.50 else 'BEP')
            act = i + HORIZON

        bal += pnl
        if bal > peak: peak = bal
        dd = peak - bal
        if dd > max_dd: max_dd = dd
        trades.append((res, pnl))

    nt = len(trades)
    wins = [t for t in trades if t[0] == 'WIN']
    losses = [t for t in trades if t[0] == 'LOSS']
    nw = len(wins); nl = len(losses)
    wr = (nw / nt * 100) if nt > 0 else 0
    w_rat = (nw / nl) if nl > 0 else 99.0
    pf = (sum(t[1] for t in wins) / abs(sum(t[1] for t in losses))) if losses and sum(t[1] for t in losses) != 0 else 99.0
    net_pnl = bal - 500.0
    pnl_100 = (net_pnl / nt) * 100 if nt > 0 else 0
    tpd = nt / 52.0
    return nt, tpd, nw, nl, wr, w_rat, pf, net_pnl, pnl_100, max_dd

print("\n" + "="*165)
print("HASIL EVALUASI DENGAN FEATURE REFINEMENT DI MT5 OOS (5.000 BAR):")
print(f"{'Model':<16} | {'Mode & Ambang':<22} | {'Trades':<7} | {'Trd/D':<6} | {'W / L':<10} | {'Win Rate':<9} | {'Win/Loss':<9} | {'PF':<6} | {'Net PnL (0.01)':<15} | {'PnL/100':<10} | {'Max DD':<7}")
print("-" * 165)

test_configs = [
    ("PRO 73F Master", probs_73, "Multiclass 60.0", 60.0, "Multiclass"),
    ("PRO 73F Master", probs_73, "Margin 30.0", 30.0, "Margin"),
    ("PRO 73F Master", probs_73, "Margin 35.0", 35.0, "Margin"),
    ("PRO 73F Master", probs_73, "Directional 58.0", 58.0, "Directional"),
    ("Skripsi 65F", probs_65, "Multiclass 58.0", 58.0, "Multiclass"),
    ("Skripsi 65F", probs_65, "Margin 30.0", 30.0, "Margin"),
    ("Skripsi 65F", probs_65, "Margin 35.0", 35.0, "Margin"),
    ("Skripsi 65F", probs_65, "Directional 58.0", 58.0, "Directional"),
]

for mdl_name, pr, m_str, th, mode in test_configs:
    nt, tpd, nw, nl, wr, w_rat, pf, net_pnl, pnl_100, max_dd = test_sim(pr, c_te, h_te, l_te, mode, th)
    wl = f"{nw}/{nl}"
    tag = "🟢 [LULUS REQ 1A, 5, 6]" if wr >= 65.0 and w_rat >= 2.0 else ""
    print(f"{mdl_name:<16} | {m_str:<22} | {nt:<7} | {tpd:>4.1f}   | {wl:<10} | {wr:>6.1f}%  | {w_rat:>5.2f}x Win | {pf:>4.2f}x | ${net_pnl:>+10.2f} USD | ${pnl_100:>+8.2f}  | ${max_dd:>5.2f} {tag}")
