import sys
import os
import time
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.append(BASE_DIR)

from Eksekusi_Otomatis_Trading_Bot import extract_50_features, FEATURES_65
from Eksekusi_Otomatis_Trading_Bot_M15_PRO import extract_77_features, FEATURES_89

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
mt5.initialize(path=MT5_PATH)
symbol = "XAUUSD"
print("Mengambil 25.000 candle MT5 untuk komparasi Skripsi & PRO...")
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

print("1. Ekstraksi Fitur Skripsi & PRO...")
df_skripsi = extract_50_features(df_m, df_1, df_4, df_x, df_d)
df_pro = extract_77_features(df_m, df_1, df_4, df_x, df_d)

# -------------------------------------------------------------
# 2. FITUR TRADER-POV KONTINU (8 FITUR BARU)
# -------------------------------------------------------------
NEW_TRADER_8 = [
    'Range_24H_Ratio', 'Dist_24H_High', 'Dist_24H_Low', 'Weekly_Range_Pos',
    'Overextension_EMA9', 'Candle_Shock_Expansion',
    'ATR_Compression_Ratio', 'Box_Range_20_Points'
]

def add_trader_features(df_target):
    df = df_target.copy()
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
    return df

df_skripsi_enhanced = add_trader_features(df_skripsi)
df_pro_enhanced     = add_trader_features(df_pro)

# SKRIPSI: 3 Varian
DEAD_8_SKRIPSI = [
    'Fibo_Dist_382', 'Fibo_Dist_500', 'Fibo_Dist_618',
    'SMT_Divergence_Bull', 'SMT_Divergence_Bear',
    'Zone_Clearance_Safe_Bull', 'Zone_Clearance_Safe_Bear',
    'DXY_At_Supply_POI'
]
FEATURES_SKRIPSI_BASE     = FEATURES_65                                             # 65 Fitur
FEATURES_SKRIPSI_SUBST    = [f for f in FEATURES_65 if f not in DEAD_8_SKRIPSI] + NEW_TRADER_8  # 65 Fitur
FEATURES_SKRIPSI_ADDITIVE = FEATURES_65 + NEW_TRADER_8                              # 73 Fitur

# PRO: 3 Varian
DEAD_8_PRO = [
    'Fibo_Dist_382', 'Fibo_Dist_500', 'Fibo_Dist_618',
    'SMT_Divergence_Bull', 'SMT_Divergence_Bear',
    'Zone_Clearance_Safe_Bull', 'Zone_Clearance_Safe_Bear',
    'DXY_At_Supply_POI'
]
FEATURES_PRO_BASE     = FEATURES_89                                             # 89 Fitur
FEATURES_PRO_SUBST    = [f for f in FEATURES_89 if f not in DEAD_8_PRO] + NEW_TRADER_8       # 89 Fitur
FEATURES_PRO_ADDITIVE = FEATURES_89 + NEW_TRADER_8                              # 97 Fitur

print(f"Skripsi Fitur -> Base: {len(FEATURES_SKRIPSI_BASE)}, Subst: {len(FEATURES_SKRIPSI_SUBST)}, Additive: {len(FEATURES_SKRIPSI_ADDITIVE)}")
print(f"PRO Fitur     -> Base: {len(FEATURES_PRO_BASE)}, Subst: {len(FEATURES_PRO_SUBST)}, Additive: {len(FEATURES_PRO_ADDITIVE)}")

# -------------------------------------------------------------
# 3. DATA SPLIT (20.000 Train, 5.000 Out-of-Sample Test)
# -------------------------------------------------------------
c = df_skripsi['close'].values; h = df_skripsi['high'].values; l = df_skripsi['low'].values
n = len(c); horizon = 5
train_mask = np.arange(n) < (n - 5000)
test_mask  = np.arange(n) >= (n - 5000)

test_c = c[test_mask]; test_h = h[test_mask]; test_l = l[test_mask]
test_atr = df_skripsi['ATR_14'].values[test_mask]

# Target Standar Fixed $6.50
y_fixed = np.zeros(n, dtype=int); tp_v = 6.50; sl_v = 6.50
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
    if b_hit == 1 and s_hit != 1: y_fixed[i] = 1
    elif s_hit == 1 and b_hit != 1: y_fixed[i] = 2
    else: y_fixed[i] = 0

y_train_fixed = y_fixed[train_mask]

lgb_params = dict(
    n_estimators=300, learning_rate=0.03, num_leaves=24, min_child_samples=50,
    subsample=0.8, colsample_bytree=0.7, reg_alpha=1.0, reg_lambda=5.0,
    random_state=42, verbose=-1, objective='multiclass', num_class=3
)

# -------------------------------------------------------------
# 4. TRAINING 6 MODEL
# -------------------------------------------------------------
print("\n🏋️ Melatih Model-Model Komparasi...")
# 1. Skripsi Base (65F)
m_skripsi_base = LGBMClassifier(**lgb_params).fit(df_skripsi[FEATURES_SKRIPSI_BASE].values[train_mask], y_train_fixed)
p_skripsi_base = m_skripsi_base.predict_proba(df_skripsi[FEATURES_SKRIPSI_BASE].values[test_mask])

# 2. Skripsi Subst (65F)
m_skripsi_subst = LGBMClassifier(**lgb_params).fit(df_skripsi_enhanced[FEATURES_SKRIPSI_SUBST].values[train_mask], y_train_fixed)
p_skripsi_subst = m_skripsi_subst.predict_proba(df_skripsi_enhanced[FEATURES_SKRIPSI_SUBST].values[test_mask])

# 3. Skripsi Additive (73F)
m_skripsi_add = LGBMClassifier(**lgb_params).fit(df_skripsi_enhanced[FEATURES_SKRIPSI_ADDITIVE].values[train_mask], y_train_fixed)
p_skripsi_add = m_skripsi_add.predict_proba(df_skripsi_enhanced[FEATURES_SKRIPSI_ADDITIVE].values[test_mask])

# 4. PRO Base (89F)
m_pro_base = LGBMClassifier(**lgb_params).fit(df_pro[FEATURES_PRO_BASE].values[train_mask], y_train_fixed)
p_pro_base = m_pro_base.predict_proba(df_pro[FEATURES_PRO_BASE].values[test_mask])

# 5. PRO Subst (89F)
m_pro_subst = LGBMClassifier(**lgb_params).fit(df_pro_enhanced[FEATURES_PRO_SUBST].values[train_mask], y_train_fixed)
p_pro_subst = m_pro_subst.predict_proba(df_pro_enhanced[FEATURES_PRO_SUBST].values[test_mask])

# 6. PRO Additive (97F)
m_pro_add = LGBMClassifier(**lgb_params).fit(df_pro_enhanced[FEATURES_PRO_ADDITIVE].values[train_mask], y_train_fixed)
p_pro_add = m_pro_add.predict_proba(df_pro_enhanced[FEATURES_PRO_ADDITIVE].values[test_mask])

# -------------------------------------------------------------
# 5. ENGINE SIMULASI EKSEKUSI (Bisa Fixed TP atau Dynamic Volatility TP)
# -------------------------------------------------------------
def simulate_trades(probs, conf_thresh=0.575, dynamic_tp=False, atr_tp_mult=1.5, atr_sl_mult=1.0):
    in_pos = False; pos_type = 0; entry_p = 0.0; entry_idx = 0; trades = []
    cur_tp = 6.50; cur_sl = 6.50
    
    for t in range(len(test_c) - horizon):
        if in_pos:
            cur_h = test_h[t]; cur_l = test_l[t]; bars_held = t - entry_idx
            closed = False; pnl = 0.0
            
            if pos_type == 1: # BUY
                if cur_h >= entry_p + cur_tp: pnl = cur_tp - 0.35; closed = True
                elif cur_l <= entry_p - cur_sl: pnl = -cur_sl - 0.35; closed = True
                elif bars_held >= horizon: pnl = (test_c[t] - entry_p) - 0.35; closed = True
            elif pos_type == 2: # SELL
                if cur_l <= entry_p - cur_tp: pnl = cur_tp - 0.35; closed = True
                elif cur_h >= entry_p + cur_sl: pnl = -cur_sl - 0.35; closed = True
                elif bars_held >= horizon: pnl = (entry_p - test_c[t]) - 0.35; closed = True
                
            if closed:
                trades.append(pnl)
                in_pos = False
        else:
            pn, pb, ps = probs[t, 0], probs[t, 1], probs[t, 2]
            if pb >= conf_thresh and pb > ps and pb > pn:
                in_pos = True; pos_type = 1; entry_p = test_c[t]; entry_idx = t
                if dynamic_tp:
                    cur_atr = test_atr[t]
                    cur_tp = max(4.0, min(22.0, cur_atr * atr_tp_mult))
                    cur_sl = max(3.5, min(14.0, cur_atr * atr_sl_mult))
                else:
                    cur_tp = 6.50; cur_sl = 6.50
            elif ps >= conf_thresh and ps > pb and ps > pn:
                in_pos = True; pos_type = 2; entry_p = test_c[t]; entry_idx = t
                if dynamic_tp:
                    cur_atr = test_atr[t]
                    cur_tp = max(4.0, min(22.0, cur_atr * atr_tp_mult))
                    cur_sl = max(3.5, min(14.0, cur_atr * atr_sl_mult))
                else:
                    cur_tp = 6.50; cur_sl = 6.50
                    
    trades = np.array(trades)
    n_t = len(trades)
    if n_t == 0: return {'trades': 0, 'wr': 0, 'pnl': 0, 'pf': 0, 'max_dd': 0}
    wr = (trades > 0).sum() / n_t * 100
    pnl = trades.sum()
    gw = trades[trades > 0].sum(); gl = abs(trades[trades < 0].sum())
    pf = gw / gl if gl > 0 else 99.0
    eq = np.cumsum(trades); dd = (np.maximum.accumulate(eq) - eq).max() if len(eq) > 0 else 0.0
    return {'trades': n_t, 'wr': wr, 'pnl': pnl, 'pf': pf, 'max_dd': dd}

print("\n" + "="*88)
print("EXPERIMENT 1: SKRIPSI (Base 65F vs Subst 65F vs Additive 73F) - Fixed TP $6.50")
print("="*88)
for conf in [0.56, 0.575, 0.60]:
    r_base  = simulate_trades(p_skripsi_base, conf)
    r_subst = simulate_trades(p_skripsi_subst, conf)
    r_add   = simulate_trades(p_skripsi_add, conf)
    print(f"\n[Conf >= {conf*100:.1f}%]")
    print(f"  Skripsi Base (65F) : {r_base['trades']:3d} Trade | WR: {r_base['wr']:4.1f}% | Net PnL: ${r_base['pnl']:+7.2f} | PF: {r_base['pf']:4.2f} | Max DD: ${r_base['max_dd']:5.2f}")
    print(f"  Skripsi Subst(65F) : {r_subst['trades']:3d} Trade | WR: {r_subst['wr']:4.1f}% | Net PnL: ${r_subst['pnl']:+7.2f} | PF: {r_subst['pf']:4.2f} | Max DD: ${r_subst['max_dd']:5.2f}")
    print(f"  Skripsi Add  (73F) : {r_add['trades']:3d} Trade | WR: {r_add['wr']:4.1f}% | Net PnL: ${r_add['pnl']:+7.2f} | PF: {r_add['pf']:4.2f} | Max DD: ${r_add['max_dd']:5.2f}")

print("\n" + "="*88)
print("EXPERIMENT 2: PRO (Base 89F vs Subst 89F vs Additive 97F) - Fixed TP $6.50")
print("="*88)
for conf in [0.56, 0.575, 0.60]:
    r_base  = simulate_trades(p_pro_base, conf)
    r_subst = simulate_trades(p_pro_subst, conf)
    r_add   = simulate_trades(p_pro_add, conf)
    print(f"\n[Conf >= {conf*100:.1f}%]")
    print(f"  PRO Base (89F) : {r_base['trades']:3d} Trade | WR: {r_base['wr']:4.1f}% | Net PnL: ${r_base['pnl']:+7.2f} | PF: {r_base['pf']:4.2f} | Max DD: ${r_base['max_dd']:5.2f}")
    print(f"  PRO Subst(89F) : {r_subst['trades']:3d} Trade | WR: {r_subst['wr']:4.1f}% | Net PnL: ${r_subst['pnl']:+7.2f} | PF: {r_subst['pf']:4.2f} | Max DD: ${r_subst['max_dd']:5.2f}")
    print(f"  PRO Add  (97F) : {r_add['trades']:3d} Trade | WR: {r_add['wr']:4.1f}% | Net PnL: ${r_add['pnl']:+7.2f} | PF: {r_add['pf']:4.2f} | Max DD: ${r_add['max_dd']:5.2f}")

print("\n" + "="*88)
print("EXPERIMENT 3: PRO ADAPTIVE TARGET (DYNAMIC TP/SL BERBASIS VOLATILITAS ATR)")
print("   Apakah TP fleksibel mengikuti napas market lebih menguntungkan?")
print("="*88)
# Uji PRO Additive (97F) dengan Dynamic TP/SL
for conf in [0.56, 0.575, 0.60]:
    r_fixed   = simulate_trades(p_pro_add, conf, dynamic_tp=False)
    # Dynamic 1: RRR 1.5:1 (TP = 1.5 ATR, SL = 1.0 ATR)
    r_dyn_15  = simulate_trades(p_pro_add, conf, dynamic_tp=True, atr_tp_mult=1.5, atr_sl_mult=1.0)
    # Dynamic 2: RRR 1.8:1 (TP = 1.8 ATR, SL = 1.0 ATR) - Trader Run
    r_dyn_18  = simulate_trades(p_pro_add, conf, dynamic_tp=True, atr_tp_mult=1.8, atr_sl_mult=1.0)
    # Dynamic 3: RRR 2.0:1 (TP = 2.0 ATR, SL = 1.0 ATR) - Trend Rider
    r_dyn_20  = simulate_trades(p_pro_add, conf, dynamic_tp=True, atr_tp_mult=2.0, atr_sl_mult=1.0)
    
    print(f"\n[PRO Additive 97F - Conf >= {conf*100:.1f}%]")
    print(f"  Fixed TP $6.50 / SL $6.50 : {r_fixed['trades']:3d} Trade | WR: {r_fixed['wr']:4.1f}% | Net PnL: ${r_fixed['pnl']:+7.2f} | PF: {r_fixed['pf']:4.2f} | Max DD: ${r_fixed['max_dd']:5.2f}")
    print(f"  Dynamic TP 1.5x / SL 1.0x : {r_dyn_15['trades']:3d} Trade | WR: {r_dyn_15['wr']:4.1f}% | Net PnL: ${r_dyn_15['pnl']:+7.2f} | PF: {r_dyn_15['pf']:4.2f} | Max DD: ${r_dyn_15['max_dd']:5.2f}")
print("\n" + "="*88)
print("EXPERIMENT 4: PRO SUBST 89F ADAPTIVE TARGET (DYNAMIC TP/SL BERBASIS ATR)")
print("="*88)
for conf in [0.56, 0.575, 0.60]:
    rf   = simulate_trades(p_pro_subst, conf, dynamic_tp=False)
    rd15 = simulate_trades(p_pro_subst, conf, dynamic_tp=True, atr_tp_mult=1.5, atr_sl_mult=1.0)
    rd18 = simulate_trades(p_pro_subst, conf, dynamic_tp=True, atr_tp_mult=1.8, atr_sl_mult=1.0)
    rd20 = simulate_trades(p_pro_subst, conf, dynamic_tp=True, atr_tp_mult=2.0, atr_sl_mult=1.0)
    
    print(f"\n[PRO Subst 89F - Conf >= {conf*100:.1f}%]")
    print(f"  Fixed TP $6.50 / SL $6.50 : {rf['trades']:3d} Trade | WR: {rf['wr']:4.1f}% | Net PnL: ${rf['pnl']:+7.2f} | PF: {rf['pf']:4.2f} | Max DD: ${rf['max_dd']:5.2f}")
    print(f"  Dynamic TP 1.5x / SL 1.0x : {rd15['trades']:3d} Trade | WR: {rd15['wr']:4.1f}% | Net PnL: ${rd15['pnl']:+7.2f} | PF: {rd15['pf']:4.2f} | Max DD: ${rd15['max_dd']:5.2f}")
    print(f"  Dynamic TP 1.8x / SL 1.0x : {rd18['trades']:3d} Trade | WR: {rd18['wr']:4.1f}% | Net PnL: ${rd18['pnl']:+7.2f} | PF: {rd18['pf']:4.2f} | Max DD: ${rd18['max_dd']:5.2f}")
    print(f"  Dynamic TP 2.0x / SL 1.0x : {rd20['trades']:3d} Trade | WR: {rd20['wr']:4.1f}% | Net PnL: ${rd20['pnl']:+7.2f} | PF: {rd20['pf']:4.2f} | Max DD: ${rd20['max_dd']:5.2f}")

