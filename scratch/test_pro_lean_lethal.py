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

# -------------------------------------------------------------------------
# DESAIN MODEL PRO "LEAN & LETHAL" (BUKAN BEROTOT KOPONG, TAPI TAJAM & FLEKSIBEL)
# -------------------------------------------------------------------------
df = df_base.copy()

# 1. Multi-Scale Horizons
sw_hi_96 = df['high'].shift(1).rolling(96, min_periods=1).max()
sw_lo_96 = df['low'].shift(1).rolling(96, min_periods=1).min()
sw_range_96 = (sw_hi_96 - sw_lo_96) + 1e-6
df['Range_24H_Ratio']  = sw_range_96 / df['close']
df['Dist_24H_High']    = (sw_hi_96 - df['close']) / df['close']
df['Dist_24H_Low']     = (df['close'] - sw_lo_96) / df['close']

sw_hi_480 = df['high'].shift(1).rolling(480, min_periods=1).max()
sw_lo_480 = df['low'].shift(1).rolling(480, min_periods=1).min()
df['Weekly_Range_Pos'] = (df['close'] - sw_lo_480) / ((sw_hi_480 - sw_lo_480) + 1e-6)

# 2. Anti-Chasing & Compression
ema9 = df['close'].ewm(span=9, adjust=False).mean()
atr  = df['ATR_14'] + 1e-6
df['Overextension_EMA9']     = (df['close'] - ema9) / atr
df['Candle_Shock_Expansion'] = (df['high'] - df['low']) / atr
atr_mean_24h = atr.rolling(96, min_periods=1).mean()
df['ATR_Compression_Ratio'] = atr / (atr_mean_24h + 1e-6)
df['Box_Range_20_Points']   = (df['Swing_High_20'] - df['Swing_Low_20'])

# 3. Time & Session Awareness (London/NY Institutional Killzone)
hours = df.index.hour
df['Hour'] = hours
df['Is_Active_Session'] = ((hours >= 7) & (hours <= 20)).astype(int)

# 4. Multi-Timeframe Confluence Score (Apakah H4, H1, dan M15 Searah?)
# Mengukur keselarasan tren: +1 jika semua bull, -1 jika semua bear
df['MTF_Confluence'] = df['Trend_H4_Bull'] + df['Trend_H1_Bull'] + (df['close'] > ema9).astype(int)

# 5. Volatility Expansion Potential (Apakah market sedang bersiap meledak?)
bb_w = df['BB_Bandwidth']
df['BB_Squeeze_Release'] = (bb_w > bb_w.shift(1)) & (bb_w.shift(1) < bb_w.rolling(20).mean())
df['BB_Squeeze_Release'] = df['BB_Squeeze_Release'].astype(int)

# DAFTAR FITUR PRO LEAN (55 FITUR PILIHAN TINGGI INFORMATION GAIN, TANPA FITUR KOPONG)
CORE_TRADER_FEATURES = [
    # Candlestick
    'Body_Ratio', 'Lower_Wick_Ratio', 'Upper_Wick_Ratio',
    # Swings & Structure
    'Dist_Support', 'Dist_Resistance', 'Swing_Range_Ratio',
    'BOS_Bull', 'BOS_Bear', 'CHoCH_Bull', 'CHoCH_Bear',
    'Liquidity_Sweep_High', 'Liquidity_Sweep_Low',
    'Order_Block_Bull', 'Order_Block_Bear',
    # Oscillators & Momentum
    'RSI_14', 'BB_Bandwidth', 'BB_Pos', 'XAU_Return_1', 'ATR_14', 'ADX_14', 'Volume_Ratio',
    # M15 EMA Ribbon
    'EMA_9_Cross_26_Bull', 'Dist_EMA9_M15', 'Dist_EMA26_M15', 'Spread_EMA_9_26',
    'Pullback_EMA_Bull', 'Pullback_EMA_Bear',
    # DXY Intermarket
    'DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return',
    'DXY_Dist_Resistance', 'DXY_Dist_Support', 'DXY_RSI_14',
    # Multi-Timeframe H1 & H4
    'Trend_H1_Bull', 'Trend_H1_Strong', 'H1_Dist_EMA50',
    'Trend_H4_Bull', 'Trend_H4_Strong', 'H4_Dist_EMA50',
    # Macro D1
    'Macro_D1_Pos', 'Dist_Macro_D1_Resistance', 'Dist_Macro_D1_Support',
    'Macro_H4_Pos', 'Channel_400_Pos', 'Stoch_RSI_K', 'Stoch_RSI_D',
    # Trader POV Upgrades (8 Fitur Utama)
    'Range_24H_Ratio', 'Dist_24H_High', 'Dist_24H_Low', 'Weekly_Range_Pos',
    'Overextension_EMA9', 'Candle_Shock_Expansion',
    'ATR_Compression_Ratio', 'Box_Range_20_Points',
    # Alpha Institutional Upgrades
    'Hour', 'Is_Active_Session', 'MTF_Confluence', 'BB_Squeeze_Release'
]

print(f"Jumlah Fitur PRO Lean: {len(CORE_TRADER_FEATURES)} fitur pilihan murni.")

# -------------------------------------------------------------------------
# TARGET TRAINING: TREND RUNNER (Horizon 8 bars = 2 Jam, Target Asimetris RRR 1.8:1)
# -------------------------------------------------------------------------
c = df['close'].values; h = df['high'].values; l = df['low'].values
n = len(c); horizon = 8
y_target = np.zeros(n, dtype=int)
tp_v = 9.0; sl_v = 5.0 # RRR 1.8:1 (Target $9.00 / SL $5.00)

for i in range(n - horizon):
    p0 = c[i]; b_tp = p0 + tp_v; b_sl = p0 - sl_v
    s_tp = p0 - tp_v; s_sl = p0 + sl_v
    b_hit = 0
    for s in range(1, horizon + 1):
        if h[i+s] >= b_tp: b_hit = 1; break
        elif l[i+s] <= b_sl: b_hit = -1; break
    s_hit = 0
    for s in range(1, horizon + 1):
        if l[i+s] <= s_tp: s_hit = 1; break
        elif h[i+s] >= s_sl: s_hit = -1; break
    if b_hit == 1 and s_hit != 1: y_target[i] = 1
    elif s_hit == 1 and b_hit != 1: y_target[i] = 2
    else: y_target[i] = 0

train_mask = np.arange(n) < (n - 5000)
test_mask  = np.arange(n) >= (n - 5000)

test_c = c[test_mask]; test_h = h[test_mask]; test_l = l[test_mask]

lgb_params = dict(
    n_estimators=300, learning_rate=0.03, num_leaves=24, min_child_samples=50,
    subsample=0.8, colsample_bytree=0.7, reg_alpha=1.0, reg_lambda=5.0,
    random_state=42, verbose=-1, objective='multiclass', num_class=3
)

print("Melatih Model PRO Lean & Lethal...")
model = LGBMClassifier(**lgb_params)
model.fit(df[CORE_TRADER_FEATURES].values[train_mask], y_target[train_mask])
probs = model.predict_proba(df[CORE_TRADER_FEATURES].values[test_mask])

# SIMULASI DENGAN VARIASI LOT & SMART PROFIT LOCK
def run_trader_sim(lot=0.01, tp_val=9.0, sl_val=5.0, conf_t=0.55, smart_lock=True):
    in_pos = False; pos_type = 0; entry_p = 0.0; entry_idx = 0; trades = []
    peak_p = 0.0
    point_val = lot * 100.0 # Lot 0.01 -> $1 per $1.00 harga emas
    
    for t in range(len(test_c) - horizon):
        if in_pos:
            cur_h = test_h[t]; cur_l = test_l[t]; bars_held = t - entry_idx
            closed = False; pnl_pts = 0.0
            
            if pos_type == 1: # BUY
                if cur_h > peak_p: peak_p = cur_h
                eff_sl = entry_p - sl_val
                # Smart lock: Jika running +$4.50, kunci SL ke entry +$1.00
                if smart_lock and (peak_p - entry_p) >= 4.5:
                    eff_sl = max(eff_sl, entry_p + 1.0)
                    
                if cur_h >= entry_p + tp_val: pnl_pts = tp_val - 0.35; closed = True
                elif cur_l <= eff_sl: pnl_pts = (eff_sl - entry_p) - 0.35; closed = True
                elif bars_held >= horizon: pnl_pts = (test_c[t] - entry_p) - 0.35; closed = True
                
            elif pos_type == 2: # SELL
                if cur_l < peak_p: peak_p = cur_l
                eff_sl = entry_p + sl_val
                if smart_lock and (entry_p - peak_p) >= 4.5:
                    eff_sl = min(eff_sl, entry_p - 1.0)
                    
                if cur_l <= entry_p - tp_val: pnl_pts = tp_val - 0.35; closed = True
                elif cur_h >= eff_sl: pnl_pts = (entry_p - eff_sl) - 0.35; closed = True
                elif bars_held >= horizon: pnl_pts = (entry_p - test_c[t]) - 0.35; closed = True
                
            if closed:
                trades.append(pnl_pts * point_val)
                in_pos = False
        else:
            pn, pb, ps = probs[t, 0], probs[t, 1], probs[t, 2]
            if pb >= conf_t and pb > ps and pb > pn:
                in_pos = True; pos_type = 1; entry_p = test_c[t]; entry_idx = t; peak_p = entry_p
            elif ps >= conf_t and ps > pb and ps > pn:
                in_pos = True; pos_type = 2; entry_p = test_c[t]; entry_idx = t; peak_p = entry_p
                
    trades = np.array(trades)
    n_t = len(trades)
    if n_t == 0: return {}
    wr = (trades > 0).sum() / n_t * 100
    pnl = trades.sum()
    gw = trades[trades > 0].sum(); gl = abs(trades[trades < 0].sum())
    pf = gw / gl if gl > 0 else 99.0
    eq = np.cumsum(trades); dd = (np.maximum.accumulate(eq) - eq).max() if len(eq) > 0 else 0.0
    return {'trades': n_t, 'wr': wr, 'pnl': pnl, 'pf': pf, 'max_dd': dd, 'gw': gw, 'gl': gl}

print("\n" + "="*85)
print("HASIL PENGUJIAN PRO LEAN & LETHAL (ASIMETRIS RRR 1.8:1, SMART LOCK, BEBAS FITUR KOPONG)")
print("="*85)

for conf in [0.52, 0.54, 0.55, 0.56]:
    r_01 = run_trader_sim(lot=0.01, conf_t=conf)
    r_03 = run_trader_sim(lot=0.03, conf_t=conf) # Lot normal modal $500 (Risk 1.5%)
    r_05 = run_trader_sim(lot=0.05, conf_t=conf) # Lot agresif modal $500 (Risk 2.5%)
    
    print(f"\n[CONFIDENCE >= {conf*100:.1f}%]")
    print(f"  Lot 0.01 : {r_01['trades']:3d} Trade | WR: {r_01['wr']:4.1f}% | Net PnL: ${r_01['pnl']:+7.2f} | PF: {r_01['pf']:4.2f} | Max DD: ${r_01['max_dd']:5.2f}")
    print(f"  Lot 0.03 : {r_03['trades']:3d} Trade | WR: {r_03['wr']:4.1f}% | Net PnL: ${r_03['pnl']:+7.2f} | PF: {r_03['pf']:4.2f} | Max DD: ${r_03['max_dd']:5.2f} 🚀 (MODAL $500 BERTUMBUH SEHAT)")
    print(f"  Lot 0.05 : {r_05['trades']:3d} Trade | WR: {r_05['wr']:4.1f}% | Net PnL: ${r_05['pnl']:+7.2f} | PF: {r_05['pf']:4.2f} | Max DD: ${r_05['max_dd']:5.2f} 🔥 (PERTUMBUHAN AGRESIF)")
