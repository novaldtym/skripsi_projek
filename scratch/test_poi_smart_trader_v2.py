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
symbol = "XAUUSD"
print("Mengambil 25.000 candle MT5 untuk Kalibrasi 100 Trade POI Smart Trader...")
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

# Pemetaan Zona POI M15 Struktural: Swing 16 bars (~4 jam)
poi_dem_16 = lows.shift(1).rolling(16, min_periods=1).min()
poi_sup_16 = highs.shift(1).rolling(16, min_periods=1).max()

# Swing 48 bars (~12 jam) untuk target likuiditas lanjutan
poi_dem_48 = lows.shift(1).rolling(48, min_periods=1).min()
poi_sup_48 = highs.shift(1).rolling(48, min_periods=1).max()

dist_dem_atr = (closes - poi_dem_16) / atr
dist_sup_atr = (poi_sup_16 - closes) / atr

df['Dist_Demand_ATR'] = dist_dem_atr
df['Dist_Supply_ATR'] = dist_sup_atr

# Definisi Zona Interaksi:
# Harga dianggap berada di POI Demand jika berada dalam toleransi 1.2 ATR dari swing low
# Harga dianggap berada di POI Supply jika berada dalam toleransi 1.2 ATR dari swing high
df['At_Demand_POI'] = (dist_dem_atr <= 1.2).astype(int)
df['At_Supply_POI'] = (dist_sup_atr <= 1.2).astype(int)

# Konfirmasi Penolakan Zona (Rejection Candlestick)
df['Demand_Rejection_Score'] = df['At_Demand_POI'] * df['Lower_Wick_Ratio'] * df['Volume_Ratio']
df['Supply_Rejection_Score'] = df['At_Supply_POI'] * df['Upper_Wick_Ratio'] * df['Volume_Ratio']

# Multi-Scale 24H Context
sw_hi_96 = highs.shift(1).rolling(96, min_periods=1).max()
sw_lo_96 = lows.shift(1).rolling(96, min_periods=1).min()
df['Range_24H_Ratio'] = (sw_hi_96 - sw_lo_96) / closes
df['Dist_24H_High']   = (sw_hi_96 - closes) / closes
df['Dist_24H_Low']    = (closes - sw_lo_96) / closes

ema9 = closes.ewm(span=9, adjust=False).mean()
df['Overextension_EMA9'] = (closes - ema9) / atr
df['Candle_Shock_Expansion'] = (highs - lows) / atr
atr_mean_24h = atr.rolling(96, min_periods=1).mean()
df['ATR_Compression_Ratio'] = atr / (atr_mean_24h + 1e-6)

# Waktu Siklus (Pembelajaran Mandiri AI Tanpa Filter Jam)
hours = df.index.hour
df['Hour_Sin'] = np.sin(2 * np.pi * hours / 24.0)
df['Hour_Cos'] = np.cos(2 * np.pi * hours / 24.0)
df['Session_Liquidity_Ratio'] = df['Volume_Ratio'] * (atr / (atr_mean_24h + 1e-6))

FEATURES_POI_SMART = [
    # POI Features
    'Dist_Demand_ATR', 'Dist_Supply_ATR', 'At_Demand_POI', 'At_Supply_POI',
    'Demand_Rejection_Score', 'Supply_Rejection_Score',
    # Candle Structure
    'Body_Ratio', 'Lower_Wick_Ratio', 'Upper_Wick_Ratio',
    # MTF Trend
    'Trend_H1_Bull', 'Trend_H1_Strong', 'H1_Dist_EMA50',
    'Trend_H4_Bull', 'Trend_H4_Strong', 'H4_Dist_EMA50',
    'Macro_D1_Pos', 'Dist_Macro_D1_Resistance', 'Dist_Macro_D1_Support',
    # Volatility & Momentum
    'RSI_14', 'BB_Bandwidth', 'BB_Pos', 'ATR_14', 'ADX_14', 'Volume_Ratio',
    'EMA_9_Cross_26_Bull', 'Dist_EMA9_M15', 'Dist_EMA26_M15', 'Spread_EMA_9_26',
    'DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return',
    # 24H Context & Anti-Chasing
    'Range_24H_Ratio', 'Dist_24H_High', 'Dist_24H_Low',
    'Overextension_EMA9', 'Candle_Shock_Expansion', 'ATR_Compression_Ratio',
    'Hour_Sin', 'Hour_Cos', 'Session_Liquidity_Ratio'
]

print(f"Total Fitur POI Smart: {len(FEATURES_POI_SMART)} Fitur.")

# -------------------------------------------------------------------------
# TARGET TRAINING: TARGET ASIMETRIS RRR 1.8:1 (Horizon 10 Lilin = 2.5 Jam)
# -------------------------------------------------------------------------
c_arr = closes.values; h_arr = highs.values; l_arr = lows.values; atr_arr = atr.values
dem_arr = poi_dem_16.values; sup_arr = poi_sup_16.values
n = len(c_arr); horizon = 10
y = np.zeros(n, dtype=int)

tp_pts = 8.50 # +85 pips target keuntungan
sl_pts = 4.80 # -48 pips batas resiko ketat (RRR 1.77:1)

for i in range(n - horizon):
    p0 = c_arr[i]
    b_tp = p0 + tp_pts; b_sl = p0 - sl_pts
    s_tp = p0 - tp_pts; s_sl = p0 + sl_pts
    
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

print(f"Target Latih: Noise={(y[train_mask]==0).sum()}, Buy={(y[train_mask]==1).sum()}, Sell={(y[train_mask]==2).sum()}")

lgb_params = dict(
    n_estimators=320, learning_rate=0.03, num_leaves=24, min_child_samples=45,
    subsample=0.8, colsample_bytree=0.7, reg_alpha=1.0, reg_lambda=5.0,
    random_state=42, verbose=-1, objective='multiclass', num_class=3
)

print("Melatih Model POI-Smart V2...")
model = LGBMClassifier(**lgb_params).fit(df[FEATURES_POI_SMART].values[train_mask], y[train_mask])
probs = model.predict_proba(df[FEATURES_POI_SMART].values[test_mask])

# -------------------------------------------------------------------------
# SIMULASI DENGAN DISIPLIN POI: WAIT & SEE DI NO-MAN'S LAND
# -------------------------------------------------------------------------
test_c = c_arr[test_mask]; test_h = h_arr[test_mask]; test_l = l_arr[test_mask]
test_dem = dem_arr[test_mask]; test_sup = sup_arr[test_mask]; test_atr = atr_arr[test_mask]
test_at_dem = df['At_Demand_POI'].values[test_mask]
test_at_sup = df['At_Supply_POI'].values[test_mask]
test_df = df.iloc[test_mask]

def run_poi_v2_simulation(conf_t=0.54, only_at_poi=True, smart_lock=True):
    in_pos = False; pos_type = 0; entry_p = 0.0; entry_idx = 0
    peak_p = 0.0; trades = []; trade_times = []
    
    for t in range(len(test_c) - horizon):
        if in_pos:
            cur_h = test_h[t]; cur_l = test_l[t]; bars_held = t - entry_idx
            closed = False; pnl = 0.0
            
            if pos_type == 1: # BUY
                if cur_h > peak_p: peak_p = cur_h
                eff_sl = entry_p - sl_pts
                # Smart Profit Lock: Jika floating +$4.50 (+45 pips), kunci SL ke entry +$1.00
                if smart_lock and (peak_p - entry_p) >= 4.5:
                    eff_sl = max(eff_sl, entry_p + 1.0)
                    
                if cur_h >= entry_p + tp_pts:
                    pnl = tp_pts - 0.35; closed = True
                elif cur_l <= eff_sl:
                    pnl = (eff_sl - entry_p) - 0.35; closed = True
                elif bars_held >= horizon:
                    pnl = (test_c[t] - entry_p) - 0.35; closed = True
                    
            elif pos_type == 2: # SELL
                if cur_l < peak_p: peak_p = cur_l
                eff_sl = entry_p + sl_pts
                if smart_lock and (entry_p - peak_p) >= 4.5:
                    eff_sl = min(eff_sl, entry_p - 1.0)
                    
                if cur_l <= entry_p - tp_pts:
                    pnl = tp_pts - 0.35; closed = True
                elif cur_h >= eff_sl:
                    pnl = (entry_p - eff_sl) - 0.35; closed = True
                elif bars_held >= horizon:
                    pnl = (entry_p - test_c[t]) - 0.35; closed = True
                    
            if closed:
                trades.append(pnl)
                trade_times.append(test_df.index[t])
                in_pos = False
        else:
            # DISIPLIN POI: Jika only_at_poi=True, dilarang entry di no-man's land
            pn, pb, ps = probs[t, 0], probs[t, 1], probs[t, 2]
            
            # Sinyal BUY hanya valid jika berada di atau dekat POI Demand (Lantai/Support)
            if pb >= conf_t and pb > ps and pb > pn:
                if only_at_poi and test_at_dem[t] == 0:
                    continue # Disiplin: Jangan BUY di pucuk atau di tengah-tengah!
                in_pos = True; pos_type = 1; entry_p = test_c[t]; entry_idx = t; peak_p = entry_p
                
            # Sinyal SELL hanya valid jika berada di atau dekat POI Supply (Atap/Resistance)
            elif ps >= conf_t and ps > pb and ps > pn:
                if only_at_poi and test_at_sup[t] == 0:
                    continue # Disiplin: Jangan SELL di lantai atau di tengah-tengah!
                in_pos = True; pos_type = 2; entry_p = test_c[t]; entry_idx = t; peak_p = entry_p

    trades = np.array(trades)
    n_t = len(trades)
    if n_t == 0: return None
    wr = (trades > 0).sum() / n_t * 100
    pnl = trades.sum()
    gw = trades[trades > 0].sum(); gl = abs(trades[trades < 0].sum())
    pf = gw / gl if gl > 0 else 99.0
    eq = np.cumsum(trades); dd = (np.maximum.accumulate(eq) - eq).max() if len(eq) > 0 else 0.0
    avg_win = trades[trades > 0].mean() if len(trades[trades > 0]) > 0 else 0
    avg_loss = abs(trades[trades < 0].mean()) if len(trades[trades < 0]) > 0 else 0
    
    df_out = pd.DataFrame({'time': trade_times, 'pnl': trades})
    df_out['month'] = df_out['time'].dt.to_period('M')
    
    return {
        'trades': n_t, 'wr': wr, 'pnl': pnl, 'pf': pf, 'max_dd': dd,
        'avg_win': avg_win, 'avg_loss': avg_loss, 'df_monthly': df_out
    }

print("\n" + "="*85)
print("HASIL KOMPARASI: ENTRY ASAL JALAN (TANPA POI) VS ENTRY DISIPLIN POI (WAIT & SEE)")
print("   Data Uji 5.000 Candle OOS (~52 Hari Bursa) | Lot Tetap 0.01 | RRR 1.77:1")
print("="*85)

for conf in [0.52, 0.54, 0.55, 0.56]:
    r_no_poi = run_poi_v2_simulation(conf_t=conf, only_at_poi=False)
    r_poi    = run_poi_v2_simulation(conf_t=conf, only_at_poi=True)
    
    print(f"\n--- AMBANG BATAS KEYAKINAN >= {conf*100:.1f}% ---")
    print(f"  A. TANPA POI (Asal Jalan)   : {r_no_poi['trades']:3d} Trade | WR: {r_no_poi['wr']:4.1f}% | Net PnL: ${r_no_poi['pnl']:+7.2f} | PF: {r_no_poi['pf']:4.2f} | Max DD: ${r_no_poi['max_dd']:5.2f}")
    print(f"  B. DISIPLIN POI (Wait & See): {r_poi['trades']:3d} Trade | WR: {r_poi['wr']:4.1f}% | Net PnL: ${r_poi['pnl']:+7.2f} | PF: {r_poi['pf']:4.2f} | Max DD: ${r_poi['max_dd']:5.2f} 🏆")
    
    if r_poi and conf in [0.54, 0.55]:
        print(f"     -> Perincian Bulanan Disiplin POI:")
        for m, grp in r_poi['df_monthly'].groupby('month'):
            m_t = len(grp); m_w = (grp['pnl'] > 0).sum(); m_wr = m_w / m_t * 100; m_pnl = grp['pnl'].sum()
            print(f"        Bulan {m} : {m_t:2d} Trade | Win Rate: {m_wr:4.1f}% | Net PnL: ${m_pnl:+6.2f} USD")
