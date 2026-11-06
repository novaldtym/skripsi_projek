import numpy as np
import pandas as pd
import MetaTrader5 as mt5
import joblib
from lightgbm import LGBMClassifier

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

import sys; sys.path.append(r"d:\SKRIPSI INFORMATIKA")
from Eksekusi_Otomatis_Trading_Bot import extract_50_features, FEATURES_65

df_feats = extract_50_features(df_m, df_1, df_4, df_x, df_d)
df_feats['Swing_Range_Ratio'] = (df_feats['Swing_High_20'] - df_feats['Swing_Low_20']) / df_feats['close']

FEATS_65_STATIONARY = [f if f != 'Swing_High_20' else 'Swing_Range_Ratio' for f in FEATURES_65]

# Target Triple-Barrier matched to 5 bars (75m exact bot horizon)
c = df_feats['close'].values; h = df_feats['high'].values; l = df_feats['low'].values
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

X_train = df_feats[FEATS_65_STATIONARY].values[train_mask]
y_train = y[train_mask]
X_test  = df_feats[FEATS_65_STATIONARY].values[test_mask]
y_test  = y[test_mask]
test_closes = c[test_mask]
test_highs  = h[test_mask]
test_lows   = l[test_mask]

# Train Models with different threshold / regularizations
print("=== TRAINING REGULARIZED STATIONARY MODEL ===")
model = LGBMClassifier(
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
model.fit(X_train, y_train)

probs_test = model.predict_proba(X_test)

# Simulate Sequential Trading on OOS Test Set (5,000 candles = ~52 days)
for conf_thresh in [0.50, 0.52, 0.54, 0.55, 0.56, 0.58, 0.60]:
    in_pos = False
    pos_type = 0 # 1=BUY, 2=SELL
    entry_p = 0.0
    entry_idx = 0
    trades = []
    
    for t in range(len(test_closes) - horizon):
        if in_pos:
            # Check exit
            cur_h = test_highs[t]
            cur_l = test_lows[t]
            bars_held = t - entry_idx
            
            pnl = 0.0
            closed = False
            
            if pos_type == 1: # BUY
                if cur_h >= entry_p + tp_v:
                    pnl = tp_v - 0.35 # 0.01 lot: $6.50 gain - $0.35 friction = $6.15 net
                    closed = True
                elif cur_l <= entry_p - sl_v:
                    pnl = -sl_v - 0.35 # -$6.50 loss - $0.35 friction = -$6.85 net
                    closed = True
                elif bars_held >= horizon:
                    pnl = (test_closes[t] - entry_p) - 0.35
                    closed = True
            elif pos_type == 2: # SELL
                if cur_l <= entry_p - tp_v:
                    pnl = tp_v - 0.35
                    closed = True
                elif cur_h >= entry_p + sl_v:
                    pnl = -sl_v - 0.35
                    closed = True
                elif bars_held >= horizon:
                    pnl = (entry_p - test_closes[t]) - 0.35
                    closed = True
            
            if closed:
                trades.append(pnl)
                in_pos = False
        else:
            p_noise = probs_test[t, 0]
            p_buy   = probs_test[t, 1]
            p_sell  = probs_test[t, 2]
            
            if p_buy >= conf_thresh and p_buy > p_sell and p_buy > p_noise:
                in_pos = True
                pos_type = 1
                entry_p = test_closes[t]
                entry_idx = t
            elif p_sell >= conf_thresh and p_sell > p_buy and p_sell > p_noise:
                in_pos = True
                pos_type = 2
                entry_p = test_closes[t]
                entry_idx = t
                
    if len(trades) > 0:
        trades = np.array(trades)
        wins = (trades > 0).sum()
        wr = wins / len(trades) * 100
        tot_pnl = trades.sum()
        gross_win = trades[trades > 0].sum()
        gross_loss = abs(trades[trades < 0].sum())
        pf = gross_win / gross_loss if gross_loss > 0 else 99.0
        
        # Max DD
        eq = np.cumsum(trades)
        peak = np.maximum.accumulate(eq)
        dd = peak - eq
        max_dd = dd.max() if len(dd) > 0 else 0.0
        
        print(f"Thresh {conf_thresh*100:.0f}% | Trades: {len(trades):3d} | WR: {wr:4.1f}% | Tot PnL: ${tot_pnl:+7.2f} | PF: {pf:4.2f} | Max DD: ${max_dd:5.2f}")
