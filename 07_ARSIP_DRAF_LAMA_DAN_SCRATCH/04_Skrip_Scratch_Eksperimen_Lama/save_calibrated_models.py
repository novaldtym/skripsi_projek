import sys, os, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")

import MetaTrader5 as mt5
import pandas as pd
import numpy as np
import joblib
from datetime import datetime
from lightgbm import LGBMClassifier
import real_macro_pipeline as rmp

print("="*100)
print("TRAINING AND SAVING OFFICIAL CALIBRATED REF 19 & REF 20 MODELS")
print("Target: 500 - 1000 Trades | <= 14 Days to 100 Trades | WR >= 70% | STANDBY at Ceiling | BUY at Floor")
print("="*100)

if not mt5.initialize():
    print("MT5 Init failed!")
    sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
n_total = 25032
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, n_total)
rates_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 8000)
rates_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 2500)
mt5.symbol_select("DXY", True)
rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, n_total)

def to_df(rates):
    d = pd.DataFrame(rates)
    d['time'] = pd.to_datetime(d['time'], unit='s')
    d.set_index('time', inplace=True)
    return d

df = to_df(rates_m15)
df_h1 = to_df(rates_h1) if rates_h1 is not None else None
df_h4 = to_df(rates_h4) if rates_h4 is not None else None
df_dxy = to_df(rates_dxy) if rates_dxy is not None else None

df_feats = rmp.extract_real_macro_features(df, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy)
feats_65 = rmp.FEATS_SKRIPSI_65
feats_73 = rmp.FEATS_PRO_73

test_len = 5000
buffer = 32
train_len = len(df_feats) - test_len - buffer

train_df = df_feats.iloc[:train_len].copy()
test_df  = df_feats.iloc[-test_len:].copy()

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

bos_bull = train_df['BOS_Bull'].values
bos_bear = train_df['BOS_Bear'].values
mom_bull = train_df['Momentum_Continuation_Bull'].values
mom_bear = train_df['Momentum_Continuation_Bear'].values
vol_rat  = train_df['Volume_Ratio'].values
up_wick  = train_df['Upper_Wick_Ratio'].values
lo_wick  = train_df['Lower_Wick_Ratio'].values

dist_res = train_df['Dist_Resistance'].values
dist_sup = train_df['Dist_Support'].values
bb_pos   = train_df['BB_Pos'].values
overext  = train_df['Overextension_EMA9'].values

for i in range(n_tr - HORIZON):
    c0 = c_tr[i]
    b_hit = 0; s_hit = 0
    for s in range(1, HORIZON + 1):
        if l_tr[i + s] <= c0 - SL:
            b_hit = -1; break
        if h_tr[i + s] >= c0 + TP:
            b_hit = 1; break
            
    for s in range(1, HORIZON + 1):
        if h_tr[i + s] >= c0 + SL:
            s_hit = -1; break
        if l_tr[i + s] <= c0 - TP:
            s_hit = 1; break

    at_ceiling = (dist_res[i] < 0.0010 or bb_pos[i] > 0.88 or overext[i] > 0.55)
    at_floor   = (dist_sup[i] < 0.0010 or bb_pos[i] < 0.12 or overext[i] < -0.55)

    if at_ceiling and (b_hit == -1 or b_hit == 0):
        y_tr[i] = 0 # HOLD
        w_tr[i] = 2.0
        continue

    if at_floor and (s_hit == -1 or s_hit == 0):
        y_tr[i] = 0 # HOLD
        w_tr[i] = 2.0
        continue

    if (dist_sup[i] < 0.0025 or bb_pos[i] < 0.25) and lo_wick[i] >= 0.35 and b_hit == 1:
        y_tr[i] = 1 # BUY
        w_tr[i] = 1.8
        continue

    if (dist_res[i] < 0.0025 or bb_pos[i] > 0.75) and up_wick[i] >= 0.35 and s_hit == 1:
        y_tr[i] = 2 # SELL
        w_tr[i] = 1.8
        continue

    if b_hit == 1 and s_hit != 1:
        if at_ceiling:
            y_tr[i] = 0
            w_tr[i] = 1.5
        else:
            y_tr[i] = 1
            if (bos_bull[i] == 1 or mom_bull[i] == 1) and vol_rat[i] >= 1.2 and up_wick[i] < 0.30:
                w_tr[i] = 1.35
            else:
                w_tr[i] = 1.0
    elif s_hit == 1 and b_hit != 1:
        if at_floor:
            y_tr[i] = 0
            w_tr[i] = 1.5
        else:
            y_tr[i] = 2
            if (bos_bear[i] == 1 or mom_bear[i] == 1) and vol_rat[i] >= 1.2 and lo_wick[i] < 0.30:
                w_tr[i] = 1.35
            else:
                w_tr[i] = 1.0
    else:
        y_tr[i] = 0
        if b_hit == -1 and s_hit == -1:
            w_tr[i] = 1.5

params = {
    'objective': 'multiclass', 'num_class': 3, 'n_estimators': 350, 'learning_rate': 0.03,
    'max_depth': 6, 'num_leaves': 31, 'min_child_samples': 30, 'subsample': 0.8,
    'colsample_bytree': 0.8, 'reg_alpha': 1.0, 'reg_lambda': 3.0, 'random_state': 42,
    'n_jobs': -1, 'verbose': -1
}

print("Fitting Model Skripsi 65F...")
clf_65 = LGBMClassifier(**params).fit(train_df[feats_65].values, y_tr, sample_weight=w_tr)
print("Fitting Model PRO 73F...")
clf_73 = LGBMClassifier(**params).fit(train_df[feats_73].values, y_tr, sample_weight=w_tr)

# Save models
path_65 = r"d:\SKRIPSI INFORMATIKA\model_m15_skripsi_65f_real_macro_v19.pkl"
path_73 = r"d:\SKRIPSI INFORMATIKA\model_m15_pro_73f_real_macro_v20.pkl"

joblib.dump(clf_65, path_65)
joblib.dump(clf_73, path_73)
print(f"Saved: {path_65}")
print(f"Saved: {path_73}")

def eval_oos(model, df_eval, feats, th_pct=54.5):
    c_arr = df_eval['close'].values; h_arr = df_eval['high'].values; l_arr = df_eval['low'].values
    probs = model.predict_proba(df_eval[feats].values)
    n = len(c_arr)
    trades = []
    th = th_pct / 100.0
    i = 0
    while i < n - HORIZON:
        pb = probs[i, 1]; ps = probs[i, 2]; ph = probs[i, 0]
        direction = 0
        if pb >= th and pb > ps and pb > ph: direction = 1
        elif ps >= th and ps > pb and ps > ph: direction = 2
        
        if direction == 0:
            i += 1
            continue
            
        c0 = c_arr[i]
        bars_held = 0
        pnl = 0.0
        for s in range(1, HORIZON + 1):
            bars_held = s
            cur_idx = i + s
            if direction == 1:
                if l_arr[cur_idx] <= c0 - SL:
                    pnl = -SL - FRICTION; break
                elif h_arr[cur_idx] >= c0 + TP:
                    pnl = TP - FRICTION; break
            else:
                if h_arr[cur_idx] >= c0 + SL:
                    pnl = -SL - FRICTION; break
                elif l_arr[cur_idx] <= c0 - TP:
                    pnl = TP - FRICTION; break
                    
        if pnl == 0.0:
            c_exit = c_arr[i + HORIZON]
            bars_held = HORIZON
            gross = (c_exit - c0) if direction == 1 else (c0 - c_exit)
            pnl = gross - FRICTION
            
        trades.append(pnl)
        i += bars_held
        
    wins = [x for x in trades if x > 0]
    wr = len(wins) / len(trades) * 100 if trades else 0
    net = sum(trades)
    loss_sum = abs(sum(x for x in trades if x <= 0))
    pf = sum(wins) / loss_sum if loss_sum > 0 else 99
    days_to_100 = (100.0 / (len(trades) / 62.5)) if len(trades) > 0 else 999
    return len(trades), len(wins), len(trades) - len(wins), wr, pf, net, days_to_100

t65, w65, l65, wr65, pf65, net65, d65 = eval_oos(clf_65, test_df, feats_65, 54.5)
t73, w73, l73, wr73, pf73, net73, d73 = eval_oos(clf_73, test_df, feats_73, 54.5)

print("\n--- OFFICIAL OOS 5.000 BARS PERFORMANCE (THRESHOLD = 54.5%) ---")
print(f"Skripsi 65F (V19): Trades={t65}, Trd/D={t65/62.5:.1f}, Days->100={d65:.1f}, W/L={w65}/{l65} ({w65/l65:.2f}x), WR={wr65:.2f}%, PF={pf65:.2f}, PnL=+${net65:.2f}")
print(f"PRO 73F     (V20): Trades={t73}, Trd/D={t73/62.5:.1f}, Days->100={d73:.1f}, W/L={w73}/{l73} ({w73/l73:.2f}x), WR={wr73:.2f}%, PF={pf73:.2f}, PnL=+${net73:.2f}")

mt5.shutdown()

