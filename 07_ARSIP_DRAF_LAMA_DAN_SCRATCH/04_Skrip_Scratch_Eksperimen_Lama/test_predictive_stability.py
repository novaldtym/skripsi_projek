import sys
import os
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.append(BASE_DIR)

from Eksekusi_Otomatis_Trading_Bot import extract_50_features, FEATURES_65

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
mt5.initialize(path=MT5_PATH)
r_m15 = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 25000)
r_h1  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1, 0, 8000)
r_h4  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4, 0, 2500)
r_d1  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_D1, 0, 600)
r_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 25000)
mt5.shutdown()

df_m = pd.DataFrame(r_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(r_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(r_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_d = pd.DataFrame(r_d1); df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
df_x = pd.DataFrame(r_dxy); df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

df_base = extract_50_features(df_m, df_1, df_4, df_x, df_d)
df = df_base.copy()

# Tambahkan 8 Fitur Trader-POV & Fitur Waktu Siklus (Tanpa filter if-else)
sw_hi_96 = df['high'].shift(1).rolling(96, min_periods=1).max()
sw_lo_96 = df['low'].shift(1).rolling(96, min_periods=1).min()
sw_range_96 = (sw_hi_96 - sw_lo_96) + 1e-6
df['Range_24H_Ratio']  = sw_range_96 / df['close']
df['Dist_24H_High']    = (sw_hi_96 - df['close']) / df['close']
df['Dist_24H_Low']     = (df['close'] - sw_lo_96) / df['close']

sw_hi_480 = df['high'].shift(1).rolling(480, min_periods=1).max()
sw_lo_480 = df['low'].shift(1).rolling(480, min_periods=1).min()
df['Weekly_Range_Pos'] = (df['close'] - sw_lo_480) / ((sw_hi_480 - sw_lo_480) + 1e-6)

ema9 = df['close'].ewm(span=9, adjust=False).mean()
atr  = df['ATR_14'] + 1e-6
df['Overextension_EMA9']     = (df['close'] - ema9) / atr
df['Candle_Shock_Expansion'] = (df['high'] - df['low']) / atr

atr_mean_24h = atr.rolling(96, min_periods=1).mean()
df['ATR_Compression_Ratio'] = atr / (atr_mean_24h + 1e-6)
df['Box_Range_20_Points']   = (df['Swing_High_20'] - df['Swing_Low_20'])

# Siklus Jam Murni (Pembelajaran Waktu AI, BUKAN Aturan If-Else!)
hours = df.index.hour
df['Hour_Sin'] = np.sin(2 * np.pi * hours / 24.0)
df['Hour_Cos'] = np.cos(2 * np.pi * hours / 24.0)
df['Session_Liquidity_Ratio'] = df['Volume_Ratio'] * (atr / (atr_mean_24h + 1e-6))

# Gantikan 8 fitur biner bising yang terbukti 0 split
DEAD_8 = [
    'Fibo_Dist_382', 'Fibo_Dist_500', 'Fibo_Dist_618',
    'SMT_Divergence_Bull', 'SMT_Divergence_Bear',
    'Zone_Clearance_Safe_Bull', 'Zone_Clearance_Safe_Bear',
    'DXY_At_Supply_POI'
]
NEW_8 = [
    'Range_24H_Ratio', 'Dist_24H_High', 'Dist_24H_Low', 'Weekly_Range_Pos',
    'Overextension_EMA9', 'Candle_Shock_Expansion',
    'ATR_Compression_Ratio', 'Box_Range_20_Points'
]
FEATURES_MODEL = [f for f in FEATURES_65 if f not in DEAD_8] + NEW_8 + ['Hour_Sin', 'Hour_Cos', 'Session_Liquidity_Ratio']

c = df['close'].values; h = df['high'].values; l = df['low'].values
n = len(c); horizon = 5; tp_v = 6.50; sl_v = 6.50
y = np.zeros(n, dtype=int)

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

train_mask = np.arange(n) < (n - 5000)
test_mask  = np.arange(n) >= (n - 5000)

test_df = df.iloc[test_mask].copy()
test_c = c[test_mask]; test_h = h[test_mask]; test_l = l[test_mask]

lgb_params = dict(
    n_estimators=300, learning_rate=0.03, num_leaves=24, min_child_samples=50,
    subsample=0.8, colsample_bytree=0.7, reg_alpha=1.0, reg_lambda=5.0,
    random_state=42, verbose=-1, objective='multiclass', num_class=3
)

model = LGBMClassifier(**lgb_params)
model.fit(df[FEATURES_MODEL].values[train_mask], y[train_mask])
probs = model.predict_proba(df[FEATURES_MODEL].values[test_mask])

# Evaluasi Stabilitas per Bulan (Data Uji 5.000 Candle dibagi per Periode 1.666 Candle ~17 Hari Bursa)
def simulate_stability(conf_t=0.575):
    in_pos = False; pos_type = 0; entry_p = 0.0; entry_idx = 0
    trades = []; trade_times = []
    
    for t in range(len(test_c) - horizon):
        if in_pos:
            cur_h = test_h[t]; cur_l = test_l[t]; bars_held = t - entry_idx
            closed = False; pnl = 0.0
            
            if pos_type == 1:
                if cur_h >= entry_p + tp_v: pnl = tp_v - 0.35; closed = True
                elif cur_l <= entry_p - sl_v: pnl = -sl_v - 0.35; closed = True
                elif bars_held >= horizon: pnl = (test_c[t] - entry_p) - 0.35; closed = True
            elif pos_type == 2:
                if cur_l <= entry_p - tp_v: pnl = tp_v - 0.35; closed = True
                elif cur_h >= entry_p + sl_v: pnl = -sl_v - 0.35; closed = True
                elif bars_held >= horizon: pnl = (entry_p - test_c[t]) - 0.35; closed = True
                
            if closed:
                trades.append(pnl)
                trade_times.append(test_df.index[t])
                in_pos = False
        else:
            pn, pb, ps = probs[t, 0], probs[t, 1], probs[t, 2]
            if pb >= conf_t and pb > ps and pb > pn:
                in_pos = True; pos_type = 1; entry_p = test_c[t]; entry_idx = t
            elif ps >= conf_t and ps > pb and ps > pn:
                in_pos = True; pos_type = 2; entry_p = test_c[t]; entry_idx = t
                
    df_res = pd.DataFrame({'time': trade_times, 'pnl': trades})
    if len(df_res) == 0: return None
    df_res['month'] = df_res['time'].dt.to_period('M')
    return df_res

print("="*85)
print("EVALUASI KONSISTENSI & KESTABILAN MODEL PADA 0.01 LOT (ZERO FILTER EXTERNAL)")
print("="*85)

for conf in [0.56, 0.575, 0.60]:
    df_res = simulate_stability(conf)
    if df_res is None: continue
    
    tot_t = len(df_res)
    tot_w = (df_res['pnl'] > 0).sum()
    tot_wr = tot_w / tot_t * 100
    tot_pnl = df_res['pnl'].sum()
    eq = df_res['pnl'].cumsum()
    max_dd = (eq.cummax() - eq).max()
    
    print(f"\n[Ambang Batas Keyakinan >= {conf*100:.1f}%] - TOTAL: {tot_t} Trade | WR: {tot_wr:.1f}% | Net PnL: ${tot_pnl:+.2f} | Max DD: ${max_dd:.2f}")
    print("  Perincian Konsistensi Per Bulan:")
    for m, grp in df_res.groupby('month'):
        m_t = len(grp)
        m_w = (grp['pnl'] > 0).sum()
        m_wr = m_w / m_t * 100
        m_pnl = grp['pnl'].sum()
        print(f"    Bulan {m} : {m_t:2d} Trade | Win Rate: {m_wr:4.1f}% | Net PnL: ${m_pnl:+6.2f} USD")
