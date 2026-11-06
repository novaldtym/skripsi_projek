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
print("EXPERIMENT: SOLVING THE PARADOX WITHOUT STRANGLING TRADE COUNT & VELOCITY")
print("Target: 600 - 1000 Trades | <= 14 Days to 100 Trades | PnL >= $3000 | WR >= 70%")
print("AND: STANDBY at Resistance Ceiling ($4048) & BUY at Support Floor ($4030)")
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

# Labeling parameters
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

    # Ceiling context: near the extreme upper ceiling
    at_ceiling = (dist_res[i] < 0.0010 or bb_pos[i] > 0.88 or overext[i] > 0.55)
    at_floor   = (dist_sup[i] < 0.0010 or bb_pos[i] < 0.12 or overext[i] < -0.55)

    # 1. CEILING TRAP: If at ceiling and hits SL or exhausts, label HOLD with moderate penalty
    if at_ceiling and (b_hit == -1 or b_hit == 0):
        y_tr[i] = 0 # HOLD
        w_tr[i] = 2.0
        continue

    # 2. FLOOR TRAP: If at floor and hits SL, label HOLD
    if at_floor and (s_hit == -1 or s_hit == 0):
        y_tr[i] = 0 # HOLD
        w_tr[i] = 2.0
        continue

    # 3. SUPPORT REVERSAL ALPHA: Support bounce with lower wick rejection
    if (dist_sup[i] < 0.0025 or bb_pos[i] < 0.25) and lo_wick[i] >= 0.35 and b_hit == 1:
        y_tr[i] = 1 # BUY
        w_tr[i] = 1.8
        continue

    # 4. RESISTANCE REVERSAL ALPHA: Resistance rejection with upper wick
    if (dist_res[i] < 0.0025 or bb_pos[i] > 0.75) and up_wick[i] >= 0.35 and s_hit == 1:
        y_tr[i] = 2 # SELL
        w_tr[i] = 1.8
        continue

    # 5. OPEN SPACE MOMENTUM (Must NOT be at ceiling!)
    if b_hit == 1 and s_hit != 1:
        if at_ceiling:
            y_tr[i] = 0 # HOLD at ceiling even if it eventually won, to prevent peak traps
            w_tr[i] = 1.5
        else:
            y_tr[i] = 1 # BUY
            if (bos_bull[i] == 1 or mom_bull[i] == 1) and vol_rat[i] >= 1.2 and up_wick[i] < 0.30:
                w_tr[i] = 1.35
            else:
                w_tr[i] = 1.0
    elif s_hit == 1 and b_hit != 1:
        if at_floor:
            y_tr[i] = 0 # HOLD at floor
            w_tr[i] = 1.5
        else:
            y_tr[i] = 2 # SELL
            if (bos_bear[i] == 1 or mom_bear[i] == 1) and vol_rat[i] >= 1.2 and lo_wick[i] < 0.30:
                w_tr[i] = 1.35
            else:
                w_tr[i] = 1.0
    else:
        y_tr[i] = 0 # HOLD
        if b_hit == -1 and s_hit == -1:
            w_tr[i] = 1.5

print(f"Labels: HOLD={np.sum(y_tr==0)}, BUY={np.sum(y_tr==1)}, SELL={np.sum(y_tr==2)}")

params = {
    'objective': 'multiclass', 'num_class': 3, 'n_estimators': 350, 'learning_rate': 0.03,
    'max_depth': 6, 'num_leaves': 31, 'min_child_samples': 30, 'subsample': 0.8,
    'colsample_bytree': 0.8, 'reg_alpha': 1.0, 'reg_lambda': 3.0, 'random_state': 42,
    'n_jobs': -1, 'verbose': -1
}

clf_test_65 = LGBMClassifier(**params).fit(train_df[feats_65].values, y_tr, sample_weight=w_tr)
clf_test_73 = LGBMClassifier(**params).fit(train_df[feats_73].values, y_tr, sample_weight=w_tr)

# Evaluate on different thresholds: 54.5%, 55.0%, 56.0%, 57.0%
def simulate_fast(model, df_eval, feats, th_pct):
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
    pf = sum(wins) / abs(sum(x for x in trades if x <= 0)) if (len(trades) - len(wins)) > 0 else 99
    days_to_100 = (100.0 / (len(trades) / 62.5)) if len(trades) > 0 else 999
    return len(trades), len(wins), len(trades) - len(wins), wr, pf, net, days_to_100

print("\n--- GRID TEST THRESHOLDS ON 5.000 OOS BARS ---")
print(f"{'Thresh':<8} | {'Trades':<8} | {'Trd/D':<6} | {'Days->100':<10} | {'WIN/LOSS':<12} | {'WR %':<8} | {'PF':<6} | {'Net PnL':<12}")
print("-" * 80)
for th in [52.0, 53.0, 54.0, 54.5, 55.0, 56.0, 58.0]:
    t, w, l, wr, pf, net, d100 = simulate_fast(clf_test_65, test_df, feats_65, th)
    trd_d = t / 62.5
    print(f"{th:<8.1f} | {t:<8} | {trd_d:<6.1f} | {d100:<10.1f} | {w:>4}/{l:<6} | {wr:>6.2f}% | {pf:>5.2f} | ${net:>+9.2f}")

# Re-evaluate challenge candles
rates_rec_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 100)
df_rec = to_df(rates_rec_m15)
f_rec = rmp.extract_real_macro_features(df_rec, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy)
f_rec['time_wib'] = f_rec.index + pd.Timedelta(hours=7)

print("\n--- CHALLENGE CANDLES EVALUATION ---")
for t_str, lbl in [("2026-11-04 22:15:00", "Lantai Support 22:15"), ("2026-11-04 22:30:00", "Lantai Support 22:30"), ("2026-11-04 22:45:00", "Pucuk Resistensi 22:45 (Tutup 23:00)")]:
    sub = f_rec[f_rec['time_wib'] == t_str]
    if not sub.empty:
        idx = sub.index[0]
        p65 = clf_test_65.predict_proba(f_rec[feats_65].loc[[idx]])[0]
        p73 = clf_test_73.predict_proba(f_rec[feats_73].loc[[idx]])[0]
        print(f"{lbl:<35} | Close: ${sub['close'].values[0]:.2f}")
        print(f"  Ref 19 (65F) -> HOLD: {p65[0]*100:.1f}%, BUY: {p65[1]*100:.1f}%, SELL: {p65[2]*100:.1f}%")
        print(f"  Ref 20 (73F) -> HOLD: {p73[0]*100:.1f}%, BUY: {p73[1]*100:.1f}%, SELL: {p73[2]*100:.1f}%")

mt5.shutdown()

