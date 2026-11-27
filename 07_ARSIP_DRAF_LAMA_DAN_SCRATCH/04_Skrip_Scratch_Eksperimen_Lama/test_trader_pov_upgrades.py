import os
import sys
import time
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

print("1. Ekstraksi Fitur Model Eksisting (65F)...")
df_base = extract_50_features(df_m, df_1, df_4, df_x, df_d)

# -------------------------------------------------------------
# 2. IMPLEMENTASI 4 KEPUTUSAN TRADER-POV KE DALAM FITUR BARU
# -------------------------------------------------------------
print("2. Merancang 4 Keputusan Trader-POV...")
df_trader = df_base.copy()

# A. UPGRADE 1: Multi-Scale Jarak Pandang (24 Jam & 1 Minggu)
sw_hi_96 = df_trader['high'].shift(1).rolling(96, min_periods=1).max()
sw_lo_96 = df_trader['low'].shift(1).rolling(96, min_periods=1).min()
sw_range_96 = (sw_hi_96 - sw_lo_96) + 1e-6
df_trader['Range_24H_Ratio']  = sw_range_96 / df_trader['close']
df_trader['Dist_24H_High']    = (sw_hi_96 - df_trader['close']) / df_trader['close']
df_trader['Dist_24H_Low']     = (df_trader['close'] - sw_lo_96) / df_trader['close']

sw_hi_480 = df_trader['high'].shift(1).rolling(480, min_periods=1).max()
sw_lo_480 = df_trader['low'].shift(1).rolling(480, min_periods=1).min()
df_trader['Weekly_Range_Pos'] = (df_trader['close'] - sw_lo_480) / ((sw_hi_480 - sw_lo_480) + 1e-6)

# B. UPGRADE 2: Anti-Chasing Filter (Mencegah Masuk di Pucuk Lilin Telat)
ema9 = df_trader['close'].ewm(span=9, adjust=False).mean()
atr  = df_trader['ATR_14'] + 1e-6
df_trader['Overextension_EMA9']     = (df_trader['close'] - ema9) / atr
df_trader['Candle_Shock_Expansion'] = (df_trader['high'] - df_trader['low']) / atr

# C. UPGRADE 3: True Structural Divergence (Pola Divergen Ayunan Nyata)
# Bandingkan swing low harga vs swing low RSI dalam 20 bar
c_s = df_trader['close']
rsi = df_trader['RSI_14']
c_min_10 = c_s.shift(1).rolling(10, min_periods=1).min()
c_min_prev = c_s.shift(11).rolling(10, min_periods=1).min()
rsi_min_10 = rsi.shift(1).rolling(10, min_periods=1).min()
rsi_min_prev = rsi.shift(11).rolling(10, min_periods=1).min()

c_max_10 = c_s.shift(1).rolling(10, min_periods=1).max()
c_max_prev = c_s.shift(11).rolling(10, min_periods=1).max()
rsi_max_10 = rsi.shift(1).rolling(10, min_periods=1).max()
rsi_max_prev = rsi.shift(11).rolling(10, min_periods=1).max()

# Bullish Divergence: Price Lower Low tapi RSI Higher Low
df_trader['RSI_Divergence_Bull'] = ((c_min_10 < c_min_prev) & (rsi_min_10 > rsi_min_prev) & (rsi < 40)).astype(int)
# Bearish Divergence: Price Higher High tapi RSI Lower High
df_trader['RSI_Divergence_Bear'] = ((c_max_10 > c_max_prev) & (rsi_max_10 < rsi_max_prev) & (rsi > 60)).astype(int)

# D. UPGRADE 4: Compression / Dead-Zone Filter (Mendeteksi Pasar Sideways Mati)
atr_mean_24h = atr.rolling(96, min_periods=1).mean()
df_trader['ATR_Compression_Ratio'] = atr / (atr_mean_24h + 1e-6)
df_trader['Box_Range_20_Points']   = (df_trader['Swing_High_20'] - df_trader['Swing_Low_20'])

# -------------------------------------------------------------
# DAFTAR 65 FITUR TRADER-POV ENHANCED (Persis 65 Fitur)
# -------------------------------------------------------------
# Menggantikan 10 fitur biner usang/jarang aktif dengan 10 fitur Trader POV nyata
REPLACED_OLD_10 = [
    'Fibo_Dist_500', 'Fibo_Dist_618',
    'SMT_Divergence_Bull', 'SMT_Divergence_Bear',
    'Spread_EMA_9_26',
    'Zone_Clearance_Safe_Bull', 'Zone_Clearance_Safe_Bear',
    'Pullback_EMA_Bull', 'Pullback_EMA_Bear',
    'DXY_At_Supply_POI'
]

NEW_TRADER_10 = [
    'Range_24H_Ratio', 'Dist_24H_High', 'Dist_24H_Low', 'Weekly_Range_Pos',
    'Overextension_EMA9', 'Candle_Shock_Expansion',
    'RSI_Divergence_Bull', 'RSI_Divergence_Bear',
    'ATR_Compression_Ratio', 'Box_Range_20_Points'
]

FEATURES_65_TRADER = [f for f in FEATURES_65 if f not in REPLACED_OLD_10] + NEW_TRADER_10
assert len(FEATURES_65_TRADER) == 65, f"Expected 65, got {len(FEATURES_65_TRADER)}"

# -------------------------------------------------------------
# TARGET TRIPLE-BARRIER (Horizon 5 Bars / 75 Menit)
# -------------------------------------------------------------
c = df_base['close'].values; h = df_base['high'].values; l = df_base['low'].values
n = len(c); y = np.zeros(n, dtype=int); tp_v = 6.50; sl_v = 6.50; horizon = 5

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

y_train = y[train_mask]
y_test  = y[test_mask]
test_c = c[test_mask]; test_h = h[test_mask]; test_l = l[test_mask]

# Parameter LGBM Identik
lgb_params = dict(
    n_estimators=300,
    learning_rate=0.03,
    num_leaves=24,
    min_child_samples=50,
    subsample=0.8,
    colsample_bytree=0.7,
    reg_alpha=1.0,
    reg_lambda=5.0,
    class_weight=None,
    random_state=42,
    verbose=-1,
    objective='multiclass',
    num_class=3
)

# -------------------------------------------------------------
# MODEL A: BASELINE 65 FITUR
# -------------------------------------------------------------
print("\n🏋️ Melatih Model A (Baseline 65 Fitur Eksisting)...")
X_train_a = df_base[FEATURES_65].values[train_mask]
X_test_a  = df_base[FEATURES_65].values[test_mask]
model_a = LGBMClassifier(**lgb_params)
model_a.fit(X_train_a, y_train)
probs_a = model_a.predict_proba(X_test_a)

# -------------------------------------------------------------
# MODEL B: TRADER-POV ENHANCED 65 FITUR
# -------------------------------------------------------------
print("🏋️ Melatih Model B (Trader-POV Enhanced 65 Fitur)...")
X_train_b = df_trader[FEATURES_65_TRADER].values[train_mask]
X_test_b  = df_trader[FEATURES_65_TRADER].values[test_mask]
model_b = LGBMClassifier(**lgb_params)
model_b.fit(X_train_b, y_train)
probs_b = model_b.predict_proba(X_test_b)

# -------------------------------------------------------------
# FUNGSI SIMULASI EKSEKUSI PADA OOS 5.000 CANDLE
# -------------------------------------------------------------
def run_simulation(probs, test_c, test_h, test_l, conf_thresh=0.56):
    in_pos = False; pos_type = 0; entry_p = 0.0; entry_idx = 0; trades = []
    chasing_losses = 0
    tight_box_losses = 0
    
    for t in range(len(test_c) - horizon):
        if in_pos:
            cur_h = test_h[t]; cur_l = test_l[t]; bars_held = t - entry_idx
            closed = False; pnl = 0.0
            
            if pos_type == 1: # BUY
                if cur_h >= entry_p + tp_v: pnl = tp_v - 0.35; closed = True
                elif cur_l <= entry_p - sl_v: pnl = -sl_v - 0.35; closed = True
                elif bars_held >= horizon: pnl = (test_c[t] - entry_p) - 0.35; closed = True
            elif pos_type == 2: # SELL
                if cur_l <= entry_p - tp_v: pnl = tp_v - 0.35; closed = True
                elif cur_h >= entry_p + sl_v: pnl = -sl_v - 0.35; closed = True
                elif bars_held >= horizon: pnl = (entry_p - test_c[t]) - 0.35; closed = True
                
            if closed:
                trades.append(pnl)
                in_pos = False
        else:
            pn, pb, ps = probs[t, 0], probs[t, 1], probs[t, 2]
            if pb >= conf_thresh and pb > ps and pb > pn:
                in_pos = True; pos_type = 1; entry_p = test_c[t]; entry_idx = t
            elif ps >= conf_thresh and ps > pb and ps > pn:
                in_pos = True; pos_type = 2; entry_p = test_c[t]; entry_idx = t
                
    trades = np.array(trades)
    n_t = len(trades)
    if n_t == 0: return {}
    wins = (trades > 0).sum()
    wr = wins / n_t * 100
    tot_pnl = trades.sum()
    gross_w = trades[trades > 0].sum()
    gross_l = abs(trades[trades < 0].sum())
    pf = gross_w / gross_l if gross_l > 0 else 99.0
    eq = np.cumsum(trades); peak = np.maximum.accumulate(eq); dd = peak - eq
    max_dd = dd.max() if len(dd) > 0 else 0.0
    
    return {
        "trades": n_t, "wr": wr, "pnl": tot_pnl, "pf": pf, "max_dd": max_dd
    }

print("\n" + "="*85)
print("📊 HASIL KOMPARASI EMPIRIS DATA UJI OOS 5.000 CANDLE (~52 HARI BURSA)")
print("   Model A (Baseline Eksisting 65F) vs Model B (Trader-POV Enhanced 65F)")
print("="*85)

for thresh in [0.54, 0.55, 0.56, 0.58]:
    res_a = run_simulation(probs_a, test_c, test_h, test_l, conf_thresh=thresh)
    res_b = run_simulation(probs_b, test_c, test_h, test_l, conf_thresh=thresh)
    
    print(f"\n--- AMBANG BATAS KEYAKINAN (CONFIDENCE >= {thresh*100:.0f}%) ---")
    print(f"MODEL A (Eksisting) : {res_a['trades']:3d} Trade | WR: {res_a['wr']:4.1f}% | Net PnL: ${res_a['pnl']:+7.2f} | PF: {res_a['pf']:4.2f} | Max DD: ${res_a['max_dd']:5.2f}")
    print(f"MODEL B (Trader-POV): {res_b['trades']:3d} Trade | WR: {res_b['wr']:4.1f}% | Net PnL: ${res_b['pnl']:+7.2f} | PF: {res_b['pf']:4.2f} | Max DD: ${res_b['max_dd']:5.2f}")
    
    selisih_pnl = res_b['pnl'] - res_a['pnl']
    selisih_wr  = res_b['wr'] - res_a['wr']
    selisih_dd  = res_a['max_dd'] - res_b['max_dd']
    print(f"🔥 DELTA PERBAIKAN  : Win Rate {selisih_wr:+4.1f}% | PnL ${selisih_pnl:+7.2f} USD | Reduksi Drawdown ${selisih_dd:+5.2f} USD")
