import sys
import os
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.append(BASE_DIR)

from Eksekusi_Otomatis_Trading_Bot import extract_50_features

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
mt5.initialize(path=MT5_PATH)
symbol = "XAUUSD"
print("Mengambil 25.000 candle MT5...")
r_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 25000)
r_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 8000)
r_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 2500)
r_d1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_D1, 0, 600)
r_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 25000)
mt5.shutdown()

df_m = pd.DataFrame(r_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(r_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(r_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_d = pd.DataFrame(r_d1); df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
df_x = pd.DataFrame(r_dxy); df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

df_base = extract_50_features(df_m, df_1, df_4, df_x, df_d)
df = df_base.copy()

highs  = df['high']
lows   = df['low']
closes = df['close']
atr    = df['ATR_14'] + 1e-6
ema9   = closes.ewm(span=9, adjust=False).mean()
ema26  = closes.ewm(span=26, adjust=False).mean()

# -------------------------------------------------------------------------
# PEMETAAN 3 KATEGORI POI REALISTIS TRADER MANUSIA:
# 1. POI Statis (Swing High / Swing Low 20-30 Bars)
# 2. POI Dinamis Tren (Pullback Retest ke EMA9 / EMA26 dengan Ekor Penolakan)
# 3. POI Retest Breakout (Bekas Resistance yang dijebol menjadi Support / Support dijebol jadi Resistance)
# -------------------------------------------------------------------------
sw_hi_20 = highs.shift(1).rolling(20, min_periods=1).max()
sw_lo_20 = lows.shift(1).rolling(20, min_periods=1).min()

# 1. Static POI (Di lantai atau atap rentang)
at_static_demand = ((closes - sw_lo_20) <= 1.5 * atr).astype(int)
at_static_supply = ((sw_hi_20 - closes) <= 1.5 * atr).astype(int)

# 2. Dynamic Trend POI (Pullback ke pita EMA dalam tren)
is_uptrend   = (ema9 > ema26)
is_downtrend = (ema9 < ema26)

pullback_demand = (is_uptrend & (lows <= ema9) & (closes >= ema9 - 0.5 * atr) & (df['Lower_Wick_Ratio'] >= 0.20)).astype(int)
pullback_supply = (is_downtrend & (highs >= ema9) & (closes <= ema9 + 0.5 * atr) & (df['Upper_Wick_Ratio'] >= 0.20)).astype(int)

# 3. Flipped POI (Bekas resistance kemarin yang kini dipijak sebagai lantai baru)
broken_hi_flipped = ((closes > sw_hi_20.shift(5)) & ((closes - sw_hi_20.shift(5)).abs() <= 1.0 * atr)).astype(int)
broken_lo_flipped = ((closes < sw_lo_20.shift(5)) & ((sw_lo_20.shift(5) - closes).abs() <= 1.0 * atr)).astype(int)

# GABUNGAN POI VALID:
df['Valid_Demand_POI'] = ((at_static_demand == 1) | (pullback_demand == 1) | (broken_hi_flipped == 1)).astype(int)
df['Valid_Supply_POI'] = ((at_static_supply == 1) | (pullback_supply == 1) | (broken_lo_flipped == 1)).astype(int)

# Multi-Scale 24H & Macro
sw_hi_96 = highs.shift(1).rolling(96, min_periods=1).max()
sw_lo_96 = lows.shift(1).rolling(96, min_periods=1).min()
df['Range_24H_Ratio'] = (sw_hi_96 - sw_lo_96) / closes
df['Dist_24H_High']   = (sw_hi_96 - closes) / closes
df['Dist_24H_Low']    = (closes - sw_lo_96) / closes

df['Overextension_EMA9']     = (closes - ema9) / atr
df['Candle_Shock_Expansion'] = (highs - lows) / atr
atr_mean_24h = atr.rolling(96, min_periods=1).mean()
df['ATR_Compression_Ratio'] = atr / (atr_mean_24h + 1e-6)

# Siklus Jam Murni
hours = df.index.hour
df['Hour_Sin'] = np.sin(2 * np.pi * hours / 24.0)
df['Hour_Cos'] = np.cos(2 * np.pi * hours / 24.0)

FEATURES_COMP_POI = [
    'Valid_Demand_POI', 'Valid_Supply_POI',
    'Body_Ratio', 'Lower_Wick_Ratio', 'Upper_Wick_Ratio',
    'Trend_H1_Bull', 'Trend_H1_Strong', 'H1_Dist_EMA50',
    'Trend_H4_Bull', 'Trend_H4_Strong', 'H4_Dist_EMA50',
    'Macro_D1_Pos', 'Dist_Macro_D1_Resistance', 'Dist_Macro_D1_Support',
    'RSI_14', 'BB_Bandwidth', 'BB_Pos', 'ATR_14', 'ADX_14', 'Volume_Ratio',
    'EMA_9_Cross_26_Bull', 'Dist_EMA9_M15', 'Dist_EMA26_M15', 'Spread_EMA_9_26',
    'DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return',
    'Range_24H_Ratio', 'Dist_24H_High', 'Dist_24H_Low',
    'Overextension_EMA9', 'Candle_Shock_Expansion', 'ATR_Compression_Ratio',
    'Hour_Sin', 'Hour_Cos'
]

# TARGET TRIPLE-BARRIER (RRR 1.6:1 -> SL $5.00, TP $8.00)
c_arr = closes.values; h_arr = highs.values; l_arr = lows.values
n = len(c_arr); horizon = 8
y = np.zeros(n, dtype=int)
tp_v = 8.00; sl_v = 5.00

for i in range(n - horizon):
    p0 = c_arr[i]; b_tp = p0 + tp_v; b_sl = p0 - sl_v; s_tp = p0 - tp_v; s_sl = p0 + sl_v
    b_hit = 0
    for s in range(1, horizon + 1):
        if h_arr[i+s] >= b_tp: b_hit = 1; break
        elif l_arr[i+s] <= b_sl: b_hit = -1; break
    s_hit = 0
    for s in range(1, horizon + 1):
        if l_arr[i+s] <= s_tp: s_hit = 1; break
        elif h_arr[i+s] >= s_sl: s_hit = -1; break
        
    if b_hit == 1 and s_hit != 1: y[i] = 1
    elif s_hit == 1 and b_hit != 1: y[i] = 2
    else: y[i] = 0

train_mask = np.arange(n) < (n - 5000)
test_mask  = np.arange(n) >= (n - 5000)

lgb_params = dict(
    n_estimators=300, learning_rate=0.03, num_leaves=24, min_child_samples=45,
    subsample=0.8, colsample_bytree=0.7, reg_alpha=1.0, reg_lambda=5.0,
    random_state=42, verbose=-1, objective='multiclass', num_class=3
)

model = LGBMClassifier(**lgb_params).fit(df[FEATURES_COMP_POI].values[train_mask], y[train_mask])
probs = model.predict_proba(df[FEATURES_COMP_POI].values[test_mask])

test_c = c_arr[test_mask]; test_h = h_arr[test_mask]; test_l = l_arr[test_mask]
test_dem = df['Valid_Demand_POI'].values[test_mask]
test_sup = df['Valid_Supply_POI'].values[test_mask]
test_df = df.iloc[test_mask]

def run_simulation(conf_t=0.53, poi_strict=True, smart_lock=True):
    in_pos = False; pos_type = 0; entry_p = 0.0; entry_idx = 0; peak_p = 0.0
    trades = []; trade_times = []
    
    for t in range(len(test_c) - horizon):
        if in_pos:
            cur_h = test_h[t]; cur_l = test_l[t]; bars_held = t - entry_idx
            closed = False; pnl = 0.0
            
            if pos_type == 1: # BUY
                if cur_h > peak_p: peak_p = cur_h
                eff_sl = entry_p - sl_v
                if smart_lock and (peak_p - entry_p) >= 4.0:
                    eff_sl = max(eff_sl, entry_p + 1.0)
                    
                if cur_h >= entry_p + tp_v:
                    pnl = tp_v - 0.35; closed = True
                elif cur_l <= eff_sl:
                    pnl = (eff_sl - entry_p) - 0.35; closed = True
                elif bars_held >= horizon:
                    pnl = (test_c[t] - entry_p) - 0.35; closed = True
                    
            elif pos_type == 2: # SELL
                if cur_l < peak_p: peak_p = cur_l
                eff_sl = entry_p + sl_v
                if smart_lock and (entry_p - peak_p) >= 4.0:
                    eff_sl = min(eff_sl, entry_p - 1.0)
                    
                if cur_l <= entry_p - tp_v:
                    pnl = tp_v - 0.35; closed = True
                elif cur_h >= eff_sl:
                    pnl = (entry_p - eff_sl) - 0.35; closed = True
                elif bars_held >= horizon:
                    pnl = (entry_p - test_c[t]) - 0.35; closed = True
                    
            if closed:
                trades.append(pnl)
                trade_times.append(test_df.index[t])
                in_pos = False
        else:
            pn, pb, ps = probs[t, 0], probs[t, 1], probs[t, 2]
            
            # BUY: Hanya valid jika berada di Demand POI (Statis / Pullback EMA / Flipped Support)
            if pb >= conf_t and pb > ps and pb > pn:
                if poi_strict and test_dem[t] == 0:
                    continue # Wait & see di no-man's land
                in_pos = True; pos_type = 1; entry_p = test_c[t]; entry_idx = t; peak_p = entry_p
                
            # SELL: Hanya valid jika berada di Supply POI (Statis / Pullback EMA / Flipped Resistance)
            elif ps >= conf_t and ps > pb and ps > pn:
                if poi_strict and test_sup[t] == 0:
                    continue # Wait & see di no-man's land
                in_pos = True; pos_type = 2; entry_p = test_c[t]; entry_idx = t; peak_p = entry_p

    trades = np.array(trades)
    n_t = len(trades)
    if n_t == 0: return {}
    wr = (trades > 0).sum() / n_t * 100
    pnl = trades.sum()
    gw = trades[trades > 0].sum(); gl = abs(trades[trades < 0].sum())
    pf = gw / gl if gl > 0 else 99.0
    eq = np.cumsum(trades); dd = (np.maximum.accumulate(eq) - eq).max() if len(eq) > 0 else 0.0
    
    df_out = pd.DataFrame({'time': trade_times, 'pnl': trades})
    df_out['month'] = df_out['time'].dt.to_period('M')
    return {'trades': n_t, 'wr': wr, 'pnl': pnl, 'pf': pf, 'max_dd': dd, 'df_m': df_out}

print("="*85)
print("HASIL PENGUJIAN 100 TRADE DISIPLIN POI CERDAS (STATIC + PULLBACK EMA + FLIPPED)")
print("   Lot Tetap 0.01 | RRR 1.6:1 (TP $8.00 / SL $5.00) | Smart Profit Lock")
print("="*85)

for conf in [0.52, 0.53, 0.54, 0.55]:
    r = run_simulation(conf_t=conf, poi_strict=True, smart_lock=True)
    if not r: continue
    print(f"\n[Ambang Keyakinan >= {conf*100:.1f}%]")
    print(f"  Total Trade  : {r['trades']} Trade (Rentang ~100 Trade)")
    print(f"  Win Rate     : {r['wr']:.1f}%")
    print(f"  Net PnL      : ${r['pnl']:+.2f} USD (0.01 Lot)")
    print(f"  Profit Factor: {r['pf']:.2f}")
    print(f"  Max Drawdown : ${r['max_dd']:.2f} USD")
    print("  Perincian Konsistensi Bulanan:")
    for m, grp in r['df_m'].groupby('month'):
        m_t = len(grp); m_w = (grp['pnl'] > 0).sum(); m_wr = m_w / m_t * 100; m_pnl = grp['pnl'].sum()
        print(f"    Bulan {m} : {m_t:2d} Trade | Win Rate: {m_wr:4.1f}% | Net PnL: ${m_pnl:+6.2f} USD")
