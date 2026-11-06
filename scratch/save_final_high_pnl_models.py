import sys, os, warnings, joblib
warnings.filterwarnings('ignore')
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
import real_macro_pipeline as rmp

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
train_len = len(df_feats) - test_len - 32

train_df = df_feats.iloc[:train_len].copy()
test_df  = df_feats.iloc[-test_len:].copy()

HORIZON = 8
TP = 8.50
SL = 6.50
FRICTION = 0.35

c_tr = train_df['close'].values; h_tr = train_df['high'].values; l_tr = train_df['low'].values
n_tr = len(c_tr)

bos_bull = train_df['BOS_Bull'].values; bos_bear = train_df['BOS_Bear'].values
mom_bull = train_df['Momentum_Continuation_Bull'].values; mom_bear = train_df['Momentum_Continuation_Bear'].values
vol_rat  = train_df['Volume_Ratio'].values
up_wick  = train_df['Upper_Wick_Ratio'].values; lo_wick  = train_df['Lower_Wick_Ratio'].values
dist_res = train_df['Dist_Resistance'].values; dist_sup = train_df['Dist_Support'].values
bb_pos   = train_df['BB_Pos'].values

y_tr = np.zeros(n_tr, dtype=int)
w_tr = np.ones(n_tr, dtype=float)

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
            
    at_peak = (dist_res[i] < 0.0008 or bb_pos[i] > 0.92)
    at_floor = (dist_sup[i] < 0.0008 or bb_pos[i] < 0.08)
    
    # 1. CEILING TRAP: If at extreme ceiling and fails or has upper wick
    if at_peak and (b_hit <= 0 or up_wick[i] >= 0.25):
        y_tr[i] = 0 # HOLD
        w_tr[i] = 2.0
        continue
        
    if at_floor and (s_hit <= 0 or lo_wick[i] >= 0.25):
        y_tr[i] = 0 # HOLD
        w_tr[i] = 2.0
        continue
        
    # 2. SUPPORT REVERSAL ALPHA: Support bounce with lower wick rejection
    if (dist_sup[i] < 0.0030 or bb_pos[i] < 0.25) and lo_wick[i] >= 0.30 and b_hit == 1:
        y_tr[i] = 1 # BUY
        w_tr[i] = 1.6
        continue
        
    # 3. RESISTANCE REVERSAL ALPHA: Resistance rejection with upper wick
    if (dist_res[i] < 0.0030 or bb_pos[i] > 0.75) and up_wick[i] >= 0.30 and s_hit == 1:
        y_tr[i] = 2 # SELL
        w_tr[i] = 1.6
        continue
        
    # 4. NORMAL MOMENTUM & TREND EXPANSION (High Frequency Alpha)
    if b_hit == 1 and s_hit != 1:
        y_tr[i] = 1
        if (bos_bull[i] == 1 or mom_bull[i] == 1) and vol_rat[i] >= 1.2:
            w_tr[i] = 1.3
        else:
            w_tr[i] = 1.0
    elif s_hit == 1 and b_hit != 1:
        y_tr[i] = 2
        if (bos_bear[i] == 1 or mom_bear[i] == 1) and vol_rat[i] >= 1.2:
            w_tr[i] = 1.3
        else:
            w_tr[i] = 1.0
    else:
        y_tr[i] = 0
        if b_hit == -1 and s_hit == -1:
            w_tr[i] = 1.5

params = {
    'objective': 'multiclass', 'num_class': 3, 'n_estimators': 450, 'learning_rate': 0.025,
    'max_depth': 6, 'num_leaves': 31, 'min_child_samples': 30, 'subsample': 0.8,
    'colsample_bytree': 0.8, 'reg_alpha': 1.5, 'reg_lambda': 4.0, 'random_state': 42,
    'n_jobs': -1, 'verbose': -1
}

print("Fitting Final High-PnL Skripsi 65F...")
clf_65 = LGBMClassifier(**params).fit(train_df[feats_65].values, y_tr, sample_weight=w_tr)
print("Fitting Final High-PnL PRO 73F...")
clf_73 = LGBMClassifier(**params).fit(train_df[feats_73].values, y_tr, sample_weight=w_tr)

path_65 = r"d:\SKRIPSI INFORMATIKA\model_m15_skripsi_65f_real_macro_v19.pkl"
path_73 = r"d:\SKRIPSI INFORMATIKA\model_m15_pro_73f_real_macro_v20.pkl"

joblib.dump(clf_65, path_65)
joblib.dump(clf_73, path_73)
print("Successfully dumped final high-pnl models!")

mt5.shutdown()

