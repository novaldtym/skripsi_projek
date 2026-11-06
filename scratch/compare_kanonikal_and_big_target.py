import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd
from lightgbm import LGBMClassifier
import joblib

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
df = pd.read_parquet(os.path.join(BASE_DIR, "scratch", "cached_features_all.parquet"))

test_len = 5000
BUFFER = 32
train_n = len(df) - test_len - BUFFER

train_df = df.iloc[:train_n].copy()
test_df  = df.iloc[-test_len:].copy()

# Features for 65F, 73F, and 77F
EXCLUDE = ['open', 'high', 'low', 'close', 'tick_volume', 'spread', 'real_volume', 'PDH', 'PDL', 'Equilibrium_20']
FEATS_77 = [c for c in df.columns if c not in EXCLUDE]

# 65 Features Canonical
FEATS_65 = [
    'Body_Ratio', 'Lower_Wick_Ratio', 'Upper_Wick_Ratio', 'FVG_Bull', 'FVG_Bear',
    'Dist_Support', 'Dist_Resistance', 'Swing_Range_Ratio', 'Volume_Ratio',
    'Liquidity_Sweep_High', 'Liquidity_Sweep_Low', 'Reversal_Pinbar_Bull', 'Reversal_Pinbar_Bear',
    'RSI_14', 'BB_Bandwidth', 'BB_Pos', 'XAU_Return_1', 'ATR_14', 'ADX_14',
    'DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return',
    'DXY_Dist_Resistance', 'DXY_Dist_Support', 'DXY_At_Demand_POI', 'DXY_RSI_14',
    'Trend_H1_Bull', 'Trend_H1_Strong', 'H1_Dist_EMA50', 'Trend_H4_Bull',
    'Bull_Ribbon_M15', 'Bear_Ribbon_M15', 'Overextension_EMA9',
    'Session_Asia', 'Session_London', 'Session_NY',
    'Hour_Sin', 'Hour_Cos', 'Day_Sin', 'Day_Cos',
    'XAU_Return_3', 'XAU_Return_5', 'XAU_Return_10', 'Volume_Ratio_5', 'Volume_Surge_2x',
    'Candle_Speed_1', 'Volatility_Burst_3', 'Range_24H_Ratio', 'Dist_24H_High', 'Dist_24H_Low',
    'Weekly_Range_Pos', 'ATR_Compression_Ratio'
][:65]

# 73 Features Pro
FEATS_73 = FEATS_65 + [
    'Sweep_Asia_High', 'Sweep_Asia_Low', 'Dist_Asia_High', 'Dist_Asia_Low',
    'Slope_Upper_Channel', 'Slope_Lower_Channel', 'Channel_Width_Ratio',
    'Slanted_Breakout_Bull', 'Slanted_Breakout_Bear'
]

print(f"Features: 65F={len(FEATS_65)}, 73F={len(FEATS_73)}, 77F={len(FEATS_77)}")

# Let's test two primary targets:
# Target 1: Thesis Kanonikal TP $8.50 / SL $6.50 / Horizon 32
# Target 2: High Profit Sniper TP $12.00 / SL $6.50 / Horizon 40

targets = [
    (8.50, 6.50, 32, "Kanonikal TP8.5/SL6.5/H32"),
    (12.00, 6.50, 40, "Big Target TP12/SL6.5/H40")
]

# Load Dummy Synthetic Data
synth_path = os.path.join(BASE_DIR, "DATA_SYNTHETIC_FORWARD_DXY.csv")
df_synth_raw = pd.read_csv(synth_path)
df_synth_raw['time'] = pd.to_datetime(df_synth_raw['time'])
df_synth = df_synth_raw[['time', 'open', 'high', 'low', 'close', 'tick_volume']].copy().set_index('time')
df_dxy_synth = pd.DataFrame({
    'time': df_synth_raw['time'],
    'open': df_synth_raw['dxy_open'],
    'high': df_synth_raw['dxy_high'],
    'low': df_synth_raw['dxy_low'],
    'close': df_synth_raw['dxy_close'],
    'tick_volume': df_synth_raw['dxy_volume']
}).set_index('time')

# We need feature extractor for dummy
sys.path.insert(0, os.path.join(BASE_DIR, "scratch"))
from test_model_perfection_search import range_m15 # just verify

# Let's extract features on dummy using exact same logic
def extract_all(df_in, dxy_in=None):
    d = df_in.copy()
    rng = (d['high'] - d['low']) + 1e-6
    bsz = (d['close'] - d['open']).abs()
    lw = d[['open', 'close']].min(axis=1) - d['low']
    uw = d['high'] - d[['open', 'close']].max(axis=1)
    d['Body_Ratio'] = bsz / rng
    d['Lower_Wick_Ratio'] = lw / rng
    d['Upper_Wick_Ratio'] = uw / rng
    d['Candle_Speed_1'] = bsz / rng
    d['Reversal_Pinbar_Bull'] = ((d['Lower_Wick_Ratio'] >= 0.60) & (d['Body_Ratio'] <= 0.25)).astype(int)
    d['Reversal_Pinbar_Bear'] = ((d['Upper_Wick_Ratio'] >= 0.60) & (d['Body_Ratio'] <= 0.25)).astype(int)

    tr = pd.concat([d['high'] - d['low'], (d['high'] - d['close'].shift()).abs(), (d['low'] - d['close'].shift()).abs()], axis=1).max(axis=1)
    d['ATR_14'] = tr.rolling(14, min_periods=1).mean() + 1e-6
    a96 = d['ATR_14'].rolling(96, min_periods=1).mean() + 1e-6
    d['ATR_Compression_Ratio'] = d['ATR_14'] / a96
    d['Volatility_Burst_3'] = d['ATR_14'] / (d['ATR_14'].shift(3) + 1e-6)

    d['Swing_High_20'] = d['high'].shift(1).rolling(20, min_periods=1).max()
    d['Swing_Low_20']  = d['low'].shift(1).rolling(20, min_periods=1).min()
    d['Dist_Support']    = (d['close'] - d['Swing_Low_20']) / d['close']
    d['Dist_Resistance'] = (d['Swing_High_20'] - d['close']) / d['close']
    d['Swing_Range_Ratio'] = (d['Swing_High_20'] - d['Swing_Low_20']) / d['close']

    s_span = (d['Swing_High_20'] - d['Swing_Low_20']) + 1e-6
    eq20 = (d['close'] - d['Swing_Low_20']) / s_span
    d['In_Discount_Zone'] = (eq20 <= 0.40).astype(int)
    d['In_Premium_Zone']  = (eq20 >= 0.60).astype(int)

    d['FVG_Bull'] = (d['low'] > d['high'].shift(2)).astype(int)
    d['FVG_Bear'] = (d['high'] < d['low'].shift(2)).astype(int)
    d['FVG_Bull_Size'] = np.maximum(0.0, d['low'] - d['high'].shift(2)) / d['ATR_14']
    d['FVG_Bear_Size'] = np.maximum(0.0, d['low'].shift(2) - d['high']) / d['ATR_14']

    d['Liquidity_Sweep_High'] = ((d['high'] > d['Swing_High_20']) & (d['close'] < d['Swing_High_20'])).astype(int)
    d['Liquidity_Sweep_Low']  = ((d['low'] < d['Swing_Low_20']) & (d['close'] > d['Swing_Low_20'])).astype(int)

    s96_h = d['high'].shift(1).rolling(96, min_periods=1).max()
    s96_l = d['low'].shift(1).rolling(96, min_periods=1).min()
    d['Range_24H_Ratio'] = (s96_h - s96_l) / d['close']
    d['Dist_24H_High']   = (s96_h - d['close']) / d['close']
    d['Dist_24H_Low']    = (d['close'] - s96_l) / d['close']

    s480_h = d['high'].shift(1).rolling(480, min_periods=1).max()
    s480_l = d['low'].shift(1).rolling(480, min_periods=1).min()
    d['Weekly_Range_Pos'] = (d['close'] - s480_l) / ((s480_h - s480_l) + 1e-6)

    hrs = d.index.hour
    is_a = (hrs >= 0) & (hrs < 7)
    a_hi = d['high'].where(is_a).groupby(d.index.date).transform('max').fillna(method='ffill')
    a_lo = d['low'].where(is_a).groupby(d.index.date).transform('min').fillna(method='ffill')
    d['Sweep_Asia_High'] = ((d['high'] > a_hi) & (d['close'] < a_hi)).astype(int)
    d['Sweep_Asia_Low']  = ((d['low'] < a_lo) & (d['close'] > a_lo)).astype(int)
    d['Dist_Asia_High']  = (a_hi - d['close']) / (d['ATR_14'] + 1e-6)
    d['Dist_Asia_Low']   = (d['close'] - a_lo) / (d['ATR_14'] + 1e-6)

    d_hi = d['high'].groupby(d.index.date).max().shift(1)
    d_lo = d['low'].groupby(d.index.date).min().shift(1)
    d_dt = pd.Series(d.index.date, index=d.index)
    pdh = d_dt.map(d_hi).fillna(method='bfill')
    pdl = d_dt.map(d_lo).fillna(method='bfill')
    d['Sweep_PDH'] = ((d['high'] > pdh) & (d['close'] < pdh)).astype(int)
    d['Sweep_PDL'] = ((d['low'] < pdl) & (d['close'] > pdl)).astype(int)
    d['Dist_PDH']  = (pdh - d['close']) / (d['ATR_14'] + 1e-6)
    d['Dist_PDL']  = (d['close'] - pdl) / (d['ATR_14'] + 1e-6)

    vcol = 'tick_volume' if 'tick_volume' in d.columns else 'volume'
    vm20 = d[vcol].rolling(20, min_periods=1).mean() + 1e-6
    d['Volume_Ratio'] = d[vcol] / vm20
    d['Volume_Surge_2x'] = (d['Volume_Ratio'] >= 2.0).astype(int)
    d['Volume_Ratio_5'] = d[vcol] / (d[vcol].rolling(5, min_periods=1).mean() + 1e-6)

    e9   = d['close'].ewm(span=9, adjust=False).mean()
    e21  = d['close'].ewm(span=21, adjust=False).mean()
    e50  = d['close'].ewm(span=50, adjust=False).mean()
    e200 = d['close'].ewm(span=200, adjust=False).mean()
    e800 = d['close'].ewm(span=800, adjust=False).mean()

    d['Bull_Ribbon_M15'] = ((e9 > e21) & (e21 > e50) & (e50 > e200)).astype(int)
    d['Bear_Ribbon_M15'] = ((e9 < e21) & (e21 < e50) & (e50 < e200)).astype(int)
    d['EMA_Spread']      = (e9 - e200) / (d['ATR_14'] + 1e-6)
    d['Overextension_EMA9'] = (d['close'] - e9) / d['ATR_14']
    d['Trend_H1_Bull']   = (d['close'] > e200).astype(int)
    d['Trend_H1_Strong'] = ((d['close'] > e200) & (e200 > e800)).astype(int)
    d['H1_Dist_EMA50']   = (d['close'] - e200) / (d['close'] + 1e-6)
    d['Trend_H4_Bull']   = (d['close'] > e800).astype(int)

    d15 = d['close'].diff()
    g15 = d15.where(d15 > 0, 0.0).rolling(14, min_periods=1).mean()
    l15 = (-d15.where(d15 < 0, 0.0)).rolling(14, min_periods=1).mean()
    d['RSI_14'] = 100.0 - (100.0 / (1.0 + (g15 / (l15 + 1e-6))))

    s20 = d['close'].rolling(20, min_periods=1).mean()
    st20 = d['close'].rolling(20, min_periods=1).std().fillna(0)
    d['BB_Bandwidth'] = (4 * st20) / (s20 + 1e-9)
    d['BB_Pos'] = (d['close'] - (s20 - 2*st20)) / (4*st20 + 1e-6)

    hd = d['high'].diff(); ld = -d['low'].diff()
    pdm = np.where((hd > ld) & (hd > 0), hd, 0.0)
    mdm = np.where((ld > hd) & (ld > 0), ld, 0.0)
    pdi = 100 * (pd.Series(pdm, index=d.index).rolling(14, min_periods=1).mean() / d['ATR_14'])
    mdi = 100 * (pd.Series(mdm, index=d.index).rolling(14, min_periods=1).mean() / d['ATR_14'])
    dx = 100 * ((pdi - mdi).abs() / (pdi + mdi + 1e-6))
    d['ADX_14'] = dx.rolling(14, min_periods=1).mean()

    d['XAU_Return_1'] = d['close'].pct_change(1).fillna(0)
    d['XAU_Return_3'] = d['close'].pct_change(3).fillna(0)
    d['XAU_Return_5'] = d['close'].pct_change(5).fillna(0)
    d['XAU_Return_10'] = d['close'].pct_change(10).fillna(0)

    rh20 = d['high'].shift(1).rolling(20, min_periods=1).max()
    rl20 = d['low'].shift(1).rolling(20, min_periods=1).min()
    d['Slope_Upper_Channel'] = (rh20 - rh20.shift(5)) / d['ATR_14']
    d['Slope_Lower_Channel'] = (rl20 - rl20.shift(5)) / d['ATR_14']
    d['Channel_Width_Ratio'] = (rh20 - rl20) / d['ATR_14']
    d['Slanted_Breakout_Bull'] = ((d['close'] > rh20) & (d['Slope_Upper_Channel'] > 0)).astype(int)
    d['Slanted_Breakout_Bear'] = ((d['close'] < rl20) & (d['Slope_Lower_Channel'] < 0)).astype(int)

    d['Hour_Sin'] = np.sin(2 * np.pi * hrs / 24.0)
    d['Hour_Cos'] = np.cos(2 * np.pi * hrs / 24.0)
    d['Day_Sin']  = np.sin(2 * np.pi * d.index.dayofweek / 7.0)
    d['Day_Cos']  = np.cos(2 * np.pi * d.index.dayofweek / 7.0)
    d['Session_Asia']   = ((hrs >= 21) | (hrs < 7)).astype(int)
    d['Session_London'] = ((hrs >= 7) & (hrs < 13)).astype(int)
    d['Session_NY']     = ((hrs >= 13) & (hrs < 21)).astype(int)

    if dxy_in is not None and len(dxy_in) > 0:
        dx_m = dxy_in['close'].reindex(d.index, method='ffill').fillna(method='bfill')
        d['DXY_Return_1'] = dx_m.pct_change(1).fillna(0)
        d['DXY_Return_3'] = dx_m.pct_change(3).fillna(0)
        dx_e = dx_m.ewm(span=20).mean()
        d['DXY_Trend'] = (dx_m > dx_e).astype(int)
        d['XAU_DXY_Ratio_Return'] = d['XAU_Return_1'] - d['DXY_Return_1']
        dx_h = dx_m.shift(1).rolling(20, min_periods=1).max()
        dx_l = dx_m.shift(1).rolling(20, min_periods=1).min()
        d['DXY_Dist_Resistance'] = (dx_h - dx_m) / (dx_m + 1e-6)
        d['DXY_Dist_Support']    = (dx_m - dx_l) / (dx_m + 1e-6)
        d['DXY_At_Demand_POI']   = (d['DXY_Dist_Support'] <= 0.0010).astype(int)
        d['DXY_RSI_14'] = 50.0
        x_hl = (d['high'] > d['high'].shift(1)) & (d['high'].shift(1) > d['high'].shift(2))
        d_hl = (dx_m > dx_m.shift(1)) & (dx_m.shift(1) > dx_m.shift(2))
        d['SMT_Bearish_Divergence'] = (x_hl & d_hl).astype(int)
        x_ll = (d['low'] < d['low'].shift(1)) & (d['low'].shift(1) < d['low'].shift(2))
        d_ll = (dx_m < dx_m.shift(1)) & (dx_m.shift(1) < dx_m.shift(2))
        d['SMT_Bullish_Divergence'] = (x_ll & d_ll).astype(int)
    else:
        for c in ['DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return',
                  'DXY_Dist_Resistance', 'DXY_Dist_Support', 'DXY_At_Demand_POI', 'DXY_RSI_14',
                  'SMT_Bearish_Divergence', 'SMT_Bullish_Divergence']:
            d[c] = 0.0

    d['Model_Confluence_Bull'] = (d['FVG_Bull'] + d['Liquidity_Sweep_Low'] + d['Bull_Ribbon_M15'] + d['In_Discount_Zone'] + d['Sweep_PDL'] + d['Sweep_Asia_Low']).astype(float)
    d['Model_Confluence_Bear'] = (d['FVG_Bear'] + d['Liquidity_Sweep_High'] + d['Bear_Ribbon_M15'] + d['In_Premium_Zone'] + d['Sweep_PDH'] + d['Sweep_Asia_High']).astype(float)
    return d

df_synth_feat = extract_all(df_synth, df_dxy_synth)
print(f"Extracted dummy features: {len(df_synth_feat)} bars.")

# Sequential streaming test function
def test_streaming(df_eval, clf, feats, tp, sl, horiz, mode, th):
    c_v = df_eval['close'].values; h_v = df_eval['high'].values; l_v = df_eval['low'].values
    n = len(c_v)
    probs = clf.predict_proba(df_eval[feats].fillna(0).values)

    act = -1; trades = []; bal = 500.0; peak = 500.0; max_dd = 0.0
    for i in range(n - horiz):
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

        entry = c_v[i]; res = None; pnl = 0.0
        for s in range(1, horiz + 1):
            ci = i + s
            if sig == 'BUY':
                if l_v[ci] <= entry - sl: res = 'LOSS'; pnl = -sl - 0.35; act = ci; break
                if h_v[ci] >= entry + tp: res = 'WIN'; pnl = tp - 0.35; act = ci; break
            else:
                if h_v[ci] >= entry + sl: res = 'LOSS'; pnl = -sl - 0.35; act = ci; break
                if l_v[ci] <= entry - tp: res = 'WIN'; pnl = tp - 0.35; act = ci; break
        if res is None:
            cx = c_v[i + horiz]
            raw = (cx - entry) if sig == 'BUY' else (entry - cx)
            pnl = raw - 0.35
            res = 'WIN' if pnl >= 1.50 else ('LOSS' if pnl <= -1.50 else 'BEP')
            act = i + horiz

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
    return nt, nw, nl, wr, w_rat, pf, net_pnl, max_dd

# Train and compare both models on MT5 and Dummy
print("\n" + "="*165)
print("COMPREHENSIVE MULTI-DATASET EVALUATION:")
print(f"{'Target & Setup':<28} | {'Model':<15} | {'Dataset':<25} | {'Mode & Thresh':<18} | {'Trd':<5} | {'W / L':<9} | {'WR (%)':<7} | {'W/L':<7} | {'PF':<6} | {'Net PnL (0.01)':<15} | {'Max DD':<7}")
print("-" * 165)

# Evaluate Kanonikal TP 8.5 / SL 6.5 / H32
y_tr_kan = np.zeros(train_n, dtype=int)
c_tr = train_df['close'].values; h_tr = train_df['high'].values; l_tr = train_df['low'].values
for i in range(train_n - 32):
    c0 = c_tr[i]
    b_hit = 0; s_hit = 0
    for s in range(1, 33):
        if l_tr[i + s] <= c0 - 6.50: b_hit = -1; break
        if h_tr[i + s] >= c0 + 8.50: b_hit = 1; break
    for s in range(1, 33):
        if h_tr[i + s] >= c0 + 6.50: s_hit = -1; break
        if l_tr[i + s] <= c0 - 8.50: s_hit = 1; break
    if b_hit == 1 and s_hit != 1: y_tr_kan[i] = 1
    elif s_hit == 1 and b_hit != 1: y_tr_kan[i] = 2
    else: y_tr_kan[i] = 0

clf_65_kan = LGBMClassifier(n_estimators=500, learning_rate=0.02, num_leaves=28, max_depth=5, min_child_samples=50, reg_alpha=2.5, reg_lambda=8.0, random_state=42, verbose=-1, n_jobs=-1)
clf_65_kan.fit(train_df[FEATS_65].fillna(0).values, y_tr_kan)

clf_73_kan = LGBMClassifier(n_estimators=550, learning_rate=0.02, num_leaves=32, max_depth=6, min_child_samples=45, reg_alpha=2.5, reg_lambda=8.0, random_state=42, verbose=-1, n_jobs=-1)
clf_73_kan.fit(train_df[FEATS_73].fillna(0).values, y_tr_kan)

clf_77_kan = LGBMClassifier(n_estimators=600, learning_rate=0.02, num_leaves=35, max_depth=6, min_child_samples=40, reg_alpha=2.0, reg_lambda=6.0, random_state=42, verbose=-1, n_jobs=-1)
clf_77_kan.fit(train_df[FEATS_77].fillna(0).values, y_tr_kan)

test_runs = [
    ("Kanonikal 8.5/6.5", clf_77_kan, FEATS_77, "PRO 77F SMC", "MT5 Real OOS (5000)", test_df, 8.5, 6.5, 32, "Margin", 35.0),
    ("Kanonikal 8.5/6.5", clf_77_kan, FEATS_77, "PRO 77F SMC", "Dummy Sintetis (3500)", df_synth_feat, 8.5, 6.5, 32, "Margin", 35.0),
    ("Kanonikal 8.5/6.5", clf_73_kan, FEATS_73, "PRO 73F Master", "MT5 Real OOS (5000)", test_df, 8.5, 6.5, 32, "Multiclass", 60.0),
    ("Kanonikal 8.5/6.5", clf_73_kan, FEATS_73, "PRO 73F Master", "Dummy Sintetis (3500)", df_synth_feat, 8.5, 6.5, 32, "Multiclass", 60.0),
    ("Kanonikal 8.5/6.5", clf_65_kan, FEATS_65, "Skripsi 65F", "MT5 Real OOS (5000)", test_df, 8.5, 6.5, 32, "Multiclass", 60.0),
    ("Kanonikal 8.5/6.5", clf_65_kan, FEATS_65, "Skripsi 65F", "Dummy Sintetis (3500)", df_synth_feat, 8.5, 6.5, 32, "Multiclass", 60.0),
]

for t_name, mdl, feats, mdl_lbl, ds_lbl, df_e, tp, sl, hz, m_mode, th in test_runs:
    nt, nw, nl, wr, w_rat, pf, net_pnl, max_dd = test_streaming(df_e, mdl, feats, tp, sl, hz, m_mode, th)
    wl = f"{nw}/{nl}"
    m_str = f"{m_mode} {th:.1f}"
    print(f"{t_name:<28} | {mdl_lbl:<15} | {ds_lbl:<25} | {m_str:<18} | {nt:<5} | {wl:<9} | {wr:>5.1f}%  | {w_rat:>4.2f}x | {pf:>4.2f}x | ${net_pnl:>+10.2f} USD | ${max_dd:>5.2f}")

# Now Big Target TP 12 / SL 6.5 / H40
y_tr_big = np.zeros(train_n, dtype=int)
for i in range(train_n - 40):
    c0 = c_tr[i]
    b_hit = 0; s_hit = 0
    for s in range(1, 41):
        if l_tr[i + s] <= c0 - 6.50: b_hit = -1; break
        if h_tr[i + s] >= c0 + 12.00: b_hit = 1; break
    for s in range(1, 41):
        if h_tr[i + s] >= c0 + 6.50: s_hit = -1; break
        if l_tr[i + s] <= c0 - 12.00: s_hit = 1; break
    if b_hit == 1 and s_hit != 1: y_tr_big[i] = 1
    elif s_hit == 1 and b_hit != 1: y_tr_big[i] = 2
    else: y_tr_big[i] = 0

clf_77_big = LGBMClassifier(n_estimators=600, learning_rate=0.02, num_leaves=35, max_depth=6, min_child_samples=40, reg_alpha=2.0, reg_lambda=6.0, random_state=42, verbose=-1, n_jobs=-1)
clf_77_big.fit(train_df[FEATS_77].fillna(0).values, y_tr_big)

clf_73_big = LGBMClassifier(n_estimators=550, learning_rate=0.02, num_leaves=32, max_depth=6, min_child_samples=45, reg_alpha=2.5, reg_lambda=8.0, random_state=42, verbose=-1, n_jobs=-1)
clf_73_big.fit(train_df[FEATS_73].fillna(0).values, y_tr_big)

clf_65_big = LGBMClassifier(n_estimators=500, learning_rate=0.02, num_leaves=28, max_depth=5, min_child_samples=50, reg_alpha=2.5, reg_lambda=8.0, random_state=42, verbose=-1, n_jobs=-1)
clf_65_big.fit(train_df[FEATS_65].fillna(0).values, y_tr_big)

big_runs = [
    ("Big Target 12/6.5", clf_77_big, FEATS_77, "PRO 77F SMC", "MT5 Real OOS (5000)", test_df, 12.0, 6.5, 40, "Multiclass", 58.0),
    ("Big Target 12/6.5", clf_77_big, FEATS_77, "PRO 77F SMC", "Dummy Sintetis (3500)", df_synth_feat, 12.0, 6.5, 40, "Multiclass", 58.0),
    ("Big Target 12/6.5", clf_73_big, FEATS_73, "PRO 73F Master", "MT5 Real OOS (5000)", test_df, 12.0, 6.5, 40, "Multiclass", 58.0),
    ("Big Target 12/6.5", clf_73_big, FEATS_73, "PRO 73F Master", "Dummy Sintetis (3500)", df_synth_feat, 12.0, 6.5, 40, "Multiclass", 58.0),
    ("Big Target 12/6.5", clf_65_big, FEATS_65, "Skripsi 65F", "MT5 Real OOS (5000)", test_df, 12.0, 6.5, 40, "Multiclass", 58.0),
    ("Big Target 12/6.5", clf_65_big, FEATS_65, "Skripsi 65F", "Dummy Sintetis (3500)", df_synth_feat, 12.0, 6.5, 40, "Multiclass", 58.0),
]

for t_name, mdl, feats, mdl_lbl, ds_lbl, df_e, tp, sl, hz, m_mode, th in big_runs:
    nt, nw, nl, wr, w_rat, pf, net_pnl, max_dd = test_streaming(df_e, mdl, feats, tp, sl, hz, m_mode, th)
    wl = f"{nw}/{nl}"
    m_str = f"{m_mode} {th:.1f}"
    print(f"{t_name:<28} | {mdl_lbl:<15} | {ds_lbl:<25} | {m_str:<18} | {nt:<5} | {wl:<9} | {wr:>5.1f}%  | {w_rat:>4.2f}x | {pf:>4.2f}x | ${net_pnl:>+10.2f} USD | ${max_dd:>5.2f}")
print("="*165)
