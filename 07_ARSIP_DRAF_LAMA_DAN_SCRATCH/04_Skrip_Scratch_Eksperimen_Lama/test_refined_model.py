import sys, os
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")

import MetaTrader5 as mt5
import pandas as pd
import numpy as np
from lightgbm import LGBMClassifier
import real_macro_pipeline as rmp

if not mt5.initialize():
    print("MT5 Init failed")
    exit()

symbol = "XAUUSD"
n_total = 25032
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, n_total)
df = pd.DataFrame(rates_m15)
df['time'] = pd.to_datetime(df['time'], unit='s')
df.set_index('time', inplace=True)

print(f"Data fetched: {len(df)} M15 bars from {df.index[0]} to {df.index[-1]}")

# Extract features
df_feats = rmp.extract_real_macro_features(df)

feats_65 = rmp.FEATS_SKRIPSI_65
feats_73 = rmp.FEATS_PRO_73

test_len = 5000
buffer = 32
train_len = len(df_feats) - test_len - buffer

train_df = df_feats.iloc[:train_len].copy()
test_df  = df_feats.iloc[-test_len:].copy()

print(f"Train set: {len(train_df)} bars | Test set: {len(test_df)} bars")

# Labeling with aligned horizon: HORIZON = 8 (2 hours)
# TP = +$8.50, SL = -$6.50
HORIZON = 8
TP = 8.50
SL = 6.50
FRICTION = 0.35

c_tr = train_df['close'].values
h_tr = train_df['high'].values
l_tr = train_df['low'].values
n_tr = len(c_tr)
y_tr = np.zeros(n_tr, dtype=int)
w_tr = np.ones(n_tr, dtype=float)

for i in range(n_tr - HORIZON):
    c0 = c_tr[i]
    b_hit = 0; s_hit = 0
    # Check BUY path
    for s in range(1, HORIZON + 1):
        if l_tr[i + s] <= c0 - SL:
            b_hit = -1
            break
        if h_tr[i + s] >= c0 + TP:
            b_hit = 1
            break
    # Check SELL path
    for s in range(1, HORIZON + 1):
        if h_tr[i + s] >= c0 + SL:
            s_hit = -1
            break
        if l_tr[i + s] <= c0 - TP:
            s_hit = 1
            break
            
    if b_hit == 1 and s_hit != 1:
        y_tr[i] = 1 # BUY
        w_tr[i] = 1.0
    elif s_hit == 1 and b_hit != 1:
        y_tr[i] = 2 # SELL
        w_tr[i] = 1.0
    else:
        y_tr[i] = 0 # HOLD / NOISE
        # Give higher weight to HOLD when market is choppy (both hit SL or neither hit TP)
        if b_hit == -1 and s_hit == -1:
            w_tr[i] = 1.5 # Strong punishment for entering in whipsaw!

print(f"Label distribution: HOLD={np.sum(y_tr==0)}, BUY={np.sum(y_tr==1)}, SELL={np.sum(y_tr==2)}")

# Train Skripsi Ref 17 (65F)
lgb_params = dict(
    n_estimators=500, learning_rate=0.02, num_leaves=31, max_depth=6, min_child_samples=40,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_alpha=2.5, reg_lambda=8.0,
    random_state=42, verbose=-1, objective='multiclass', num_class=3
)

print("\nTraining Ref 17 Skripsi (65F)...")
clf_17 = LGBMClassifier(**lgb_params).fit(train_df[feats_65].values, y_tr, sample_weight=w_tr)

print("Training Ref 18 PRO (73F)...")
clf_18 = LGBMClassifier(**lgb_params).fit(train_df[feats_73].values, y_tr, sample_weight=w_tr)

# Now test on today's critical bars!
rates_recent = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 100)
df_rec = pd.DataFrame(rates_recent)
df_rec['time_utc'] = pd.to_datetime(df_rec['time'], unit='s')
df_rec['time_wib'] = df_rec['time_utc'] + pd.Timedelta(hours=7)
f_rec = rmp.extract_real_macro_features(df_rec)

test_bars = [
    ("12:30 WIB (Awal Rally Biru)", "2026-11-04 12:30:00"),
    ("12:45 WIB (Tengah Rally Biru)", "2026-11-04 12:45:00"),
    ("13:00 WIB (Puncak Rally Biru)", "2026-11-04 13:00:00"),
    ("18:15 WIB (Trade #1 Loss)", "2026-11-04 18:15:00"),
    ("18:30 WIB (Chop Range)", "2026-11-04 18:30:00"),
    ("19:00 WIB (Dumping Drop)", "2026-11-04 19:00:00"),
    ("19:15 WIB (Rebound Spike)", "2026-11-04 19:15:00"),
    ("19:30 WIB (Trade #2 Loss)", "2026-11-04 19:30:00"),
]

print("\n" + "="*95)
print("HASIL PENGUJIAN IN-MODEL PADA LILIN HARI INI (REF 17 & REF 18):")
print(f"{'Momen / Waktu':<30} | {'Model':<15} | {'HOLD %':<8} | {'BUY %':<8} | {'SELL %':<8} | {'Keputusan'}")
print("="*95)

for label, t_str in test_bars:
    m = df_rec[df_rec['time_wib'] == t_str]
    if m.empty: continue
    idx = m.index[0]
    
    # Ref 17
    X_17 = f_rec[feats_65].iloc[[idx]]
    p17 = clf_17.predict_proba(X_17)[0]
    hold17, buy17, sell17 = p17[0]*100, p17[1]*100, p17[2]*100
    dec17 = "BUY" if buy17 >= 54.5 else ("SELL" if sell17 >= 54.5 else "STANDBY / HOLD")
    print(f"{label:<30} | {'Ref 17 (Skripsi)':<15} | {hold17:>6.1f}%  | {buy17:>6.1f}%  | {sell17:>6.1f}%  | {dec17}")

    # Ref 18
    X_18 = f_rec[feats_73].iloc[[idx]]
    p18 = clf_18.predict_proba(X_18)[0]
    hold18, buy18, sell18 = p18[0]*100, p18[1]*100, p18[2]*100
    dec18 = "BUY" if buy18 >= 54.5 else ("SELL" if sell18 >= 54.5 else "STANDBY / HOLD")
    print(f"{label:<30} | {'Ref 18 (PRO)':<15} | {hold18:>6.1f}%  | {buy18:>6.1f}%  | {sell18:>6.1f}%  | {dec18}")
    print("-" * 95)

mt5.shutdown()

