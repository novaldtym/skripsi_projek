import sys, os, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
import MetaTrader5 as mt5

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.append(BASE_DIR)
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"

if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("Gagal MT5")
        sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 20000)
rates_h1 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 6000)
rates_h4 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 2000)
rates_d1 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_D1, 0, 500)
try: rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 20000)
except Exception: rates_dxy = None
mt5.shutdown()

df = pd.DataFrame(rates_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_h1 = pd.DataFrame(rates_h1); df_h1['time'] = pd.to_datetime(df_h1['time'], unit='s'); df_h1.set_index('time', inplace=True)
df_h4 = pd.DataFrame(rates_h4); df_h4['time'] = pd.to_datetime(df_h4['time'], unit='s'); df_h4.set_index('time', inplace=True)
df_d1 = pd.DataFrame(rates_d1); df_d1['time'] = pd.to_datetime(df_d1['time'], unit='s'); df_d1.set_index('time', inplace=True)
df_dxy = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_dxy is not None: df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

from Eksekusi_Otomatis_Trading_Bot_M15_PRO import extract_77_features, FEATURES_89

df_pro = extract_77_features(df, df_h1, df_h4, df_dxy)

# SMC Fixed
ema50_m15 = df_pro['close'].ewm(span=50, adjust=False).mean()
sw_hi = df_pro['Swing_High_20']; sw_lo = df_pro['Swing_Low_20']
df_pro['CHoCH_Bull'] = ((df_pro['close'] > sw_hi) & (df_pro['close'].shift(5) < ema50_m15)).astype(int)
df_pro['CHoCH_Bear'] = ((df_pro['close'] < sw_lo) & (df_pro['close'].shift(5) > ema50_m15)).astype(int)
df_pro['BOS_Bull']   = ((df_pro['close'] > sw_hi) & (df_pro['Volume_Ratio'] >= 1.2)).astype(int)
df_pro['BOS_Bear']   = ((df_pro['close'] < sw_lo) & (df_pro['Volume_Ratio'] >= 1.2)).astype(int)
df_pro['SMT_Divergence_Bull'] = ((df_pro['XAU_Return_3'] > 0) & (df_pro['DXY_Return_3'] > 0)).astype(int)
df_pro['SMT_Divergence_Bear'] = ((df_pro['XAU_Return_3'] < 0) & (df_pro['DXY_Return_3'] < 0)).astype(int)

# Macro D1/H4
d1_src = df_d1.shift(1)
d1_hi_20 = d1_src['high'].rolling(20, min_periods=1).max()
d1_lo_20 = d1_src['low'].rolling(20, min_periods=1).min()
d1_pos   = (d1_src['close'] - d1_lo_20) / ((d1_hi_20 - d1_lo_20) + 1e-6)
df_pro['Macro_D1_Pos']             = d1_pos.reindex(df.index, method='ffill').fillna(0.5)
d1_hi_m15 = d1_hi_20.reindex(df.index, method='ffill').fillna(method='bfill')
d1_lo_m15 = d1_lo_20.reindex(df.index, method='ffill').fillna(method='bfill')
df_pro['Dist_Macro_D1_Resistance'] = (d1_hi_m15 - df_pro['close']) / (df_pro['close'] + 1e-6)
df_pro['Dist_Macro_D1_Support']    = (df_pro['close'] - d1_lo_m15) / (df_pro['close'] + 1e-6)

h4_src = df_h4.shift(1)
h4_hi_20 = h4_src['high'].rolling(20, min_periods=1).max()
h4_lo_20 = h4_src['low'].rolling(20, min_periods=1).min()
df_pro['Macro_H4_Pos'] = ((h4_src['close'] - h4_lo_20) / ((h4_hi_20 - h4_lo_20) + 1e-6)).reindex(df.index, method='ffill').fillna(0.5)

sw_hi_400 = df_pro['high'].shift(1).rolling(400, min_periods=1).max()
sw_lo_400 = df_pro['low'].shift(1).rolling(400, min_periods=1).min()
df_pro['Channel_400_Pos'] = (df_pro['close'] - sw_lo_400) / ((sw_hi_400 - sw_lo_400) + 1e-6)

# Continuous institutional
df_pro['Absorption_Supply_Score'] = (df_pro['Volume_Ratio'] * (df_pro['Upper_Wick_Ratio'] ** 2)) / (df_pro['Dist_Resistance'] + 0.0005)
df_pro['Absorption_Demand_Score'] = (df_pro['Volume_Ratio'] * (df_pro['Lower_Wick_Ratio'] ** 2)) / (df_pro['Dist_Support'] + 0.0005)
df_pro['Candle_Shock_Ratio']      = (df_pro['high'] - df_pro['low']) / (df_pro['ATR_14'] + 1e-6)
df_pro['Channel_Convergence_Abs'] = df_pro['Channel_Convergence'].abs()
df_pro['Slanted_Breakout_Bull']   = np.maximum(0.0, df_pro['Dist_Slanted_Support'])
df_pro['Slanted_Breakout_Bear']   = np.maximum(0.0, df_pro['Dist_Slanted_Resistance'])
df_pro['D1_Trend_Slope']          = df_pro['Macro_D1_Pos'].diff(5).fillna(0)

DEAD_OR_NOISY_12 = [
    'Is_NFP_Week', 'Is_CPI_Day', 'Is_FOMC_Week',
    'Stoch_RSI_Overbought', 'Stoch_RSI_Oversold',
    'Stoch_RSI_Cross_Bear', 'Stoch_RSI_Cross_Bull',
    'Shockwave_Crash_12', 'Shockwave_Pump_12',
    'Absorption_Supply_Bear', 'Absorption_Demand_Bull',
    'Is_Rising_Wedge'
]

REPLACEMENT_POWER_12 = [
    'Macro_D1_Pos', 'Dist_Macro_D1_Resistance', 'Dist_Macro_D1_Support',
    'Macro_H4_Pos', 'Channel_400_Pos',
    'Absorption_Supply_Score', 'Absorption_Demand_Score',
    'Candle_Shock_Ratio', 'Channel_Convergence_Abs',
    'Slanted_Breakout_Bull', 'Slanted_Breakout_Bear',
    'D1_Trend_Slope'
]

FEATS_PRO_89_ENHANCED = [f for f in FEATURES_89 if f not in DEAD_OR_NOISY_12] + REPLACEMENT_POWER_12

# Triple Barrier
c = df_pro['close'].values; h = df_pro['high'].values; l = df_pro['low'].values
n = len(c); y = np.zeros(n, dtype=int); tp_v = 6.50; sl_v = 6.50; horizon = 8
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

tr = df_pro.iloc[:-5000]; te = df_pro.iloc[-5000:]
y_tr = y[:-5000]; y_te = y[-5000:]

clf = LGBMClassifier(n_estimators=300, learning_rate=0.02, num_leaves=31, subsample=0.8, colsample_bytree=0.8, class_weight='balanced', random_state=42, verbose=-1, objective='multiclass', num_class=3)
clf.fit(tr[FEATS_PRO_89_ENHANCED].values, y_tr)

imp_split = clf.booster_.feature_importance(importance_type='split')
imp_gain = clf.booster_.feature_importance(importance_type='gain')

res_df = pd.DataFrame({
    'Feature': FEATS_PRO_89_ENHANCED,
    'Split': imp_split,
    'Gain': imp_gain
})
res_df['Gain_Pct'] = (res_df['Gain'] / res_df['Gain'].sum()) * 100.0
res_df.sort_values(by='Gain', ascending=False, inplace=True)

print("="*95)
print("TOP 20 FITUR PRO 89F ENHANCED (GAIN TERTINGGI):")
print("="*95)
print(res_df.head(20).to_string(index=False))

print("\n" + "="*95)
print("PERINGKAT 12 FITUR PENGGANTI BARU DALAM MODEL PRO 89F ENHANCED:")
print("="*95)
new_feats_rank = res_df[res_df['Feature'].isin(REPLACEMENT_POWER_12)].copy()
print(new_feats_rank.to_string(index=False))

# Periksa apakah ada fitur yang 0 split
dead_now = res_df[res_df['Split'] == 0]
print(f"\nJumlah Fitur yang 0 Split di PRO 89F Enhanced: {len(dead_now)}")
if len(dead_now) > 0:
    print(dead_now)
