import sys
sys.path.append('d:/SKRIPSI INFORMATIKA')
from Eksekusi_Otomatis_Trading_Bot import extract_50_features, FEATURES_65
import MetaTrader5 as mt5
import pandas as pd
import numpy as np
from lightgbm import LGBMClassifier

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
mt5.initialize(path=MT5_PATH)
r_m15 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_M15, 0, 25000)
r_h1  = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H1, 0, 8000)
r_h4  = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H4, 0, 2500)
r_d1  = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_D1, 0, 600)
r_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 25000)
mt5.shutdown()

df_m = pd.DataFrame(r_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(r_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(r_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_d = pd.DataFrame(r_d1); df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
df_x = pd.DataFrame(r_dxy); df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

df_base = extract_50_features(df_m, df_1, df_4, df_x, df_d)
df_trader = df_base.copy()

# Add Trader POV features
sw_hi_96 = df_trader['high'].shift(1).rolling(96, min_periods=1).max()
sw_lo_96 = df_trader['low'].shift(1).rolling(96, min_periods=1).min()
sw_range_96 = (sw_hi_96 - sw_lo_96) + 1e-6
df_trader['Range_24H_Ratio']  = sw_range_96 / df_trader['close']
df_trader['Dist_24H_High']    = (sw_hi_96 - df_trader['close']) / df_trader['close']
df_trader['Dist_24H_Low']     = (df_trader['close'] - sw_lo_96) / df_trader['close']

sw_hi_480 = df_trader['high'].shift(1).rolling(480, min_periods=1).max()
sw_lo_480 = df_trader['low'].shift(1).rolling(480, min_periods=1).min()
df_trader['Weekly_Range_Pos'] = (df_trader['close'] - sw_lo_480) / ((sw_hi_480 - sw_lo_480) + 1e-6)

ema9 = df_trader['close'].ewm(span=9, adjust=False).mean()
atr  = df_trader['ATR_14'] + 1e-6
df_trader['Overextension_EMA9']     = (df_trader['close'] - ema9) / atr
df_trader['Candle_Shock_Expansion'] = (df_trader['high'] - df_trader['low']) / atr

atr_mean_24h = atr.rolling(96, min_periods=1).mean()
df_trader['ATR_Compression_Ratio'] = atr / (atr_mean_24h + 1e-6)
df_trader['Box_Range_20_Points']   = (df_trader['Swing_High_20'] - df_trader['Swing_Low_20'])

# REPLACE ONLY THE DEAD 8 FEATURES (Keep EMA Spread & Pullbacks!)
DEAD_8 = [
    'Fibo_Dist_382', 'Fibo_Dist_500', 'Fibo_Dist_618',
    'SMT_Divergence_Bull', 'SMT_Divergence_Bear',
    'Zone_Clearance_Safe_Bull', 'Zone_Clearance_Safe_Bear',
    'DXY_At_Supply_POI'
]
NEW_8 = [
    'Range_24H_Ratio', 'Dist_24H_High', 'Dist_24H_Low', 'Weekly_Range_Pos',
    'Overextension_EMA9', 'Candle_Shock_Expansion',
    'ATR_Compression_Ratio', 'Box_Range_20_Points'
]
FEATURES_65_TRADER_V2 = [f for f in FEATURES_65 if f not in DEAD_8] + NEW_8
assert len(FEATURES_65_TRADER_V2) == 65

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
test_c = c[test_mask]; test_h = h[test_mask]; test_l = l[test_mask]

lgb_params = dict(n_estimators=300, learning_rate=0.03, num_leaves=24, min_child_samples=50, subsample=0.8, colsample_bytree=0.7, reg_alpha=1.0, reg_lambda=5.0, random_state=42, verbose=-1, objective='multiclass', num_class=3)

# Train Model A
model_a = LGBMClassifier(**lgb_params)
model_a.fit(df_base[FEATURES_65].values[train_mask], y_train)
probs_a = model_a.predict_proba(df_base[FEATURES_65].values[test_mask])

# Train Model B v2
model_b = LGBMClassifier(**lgb_params)
model_b.fit(df_trader[FEATURES_65_TRADER_V2].values[train_mask], y_train)
probs_b = model_b.predict_proba(df_trader[FEATURES_65_TRADER_V2].values[test_mask])

def run_simulation(probs, conf_thresh=0.56):
    in_pos = False; pos_type = 0; entry_p = 0.0; entry_idx = 0; trades = []
    for t in range(len(test_c) - horizon):
        if in_pos:
            cur_h = test_h[t]; cur_l = test_l[t]; bars_held = t - entry_idx
            closed = False; pnl = 0.0
            if pos_type == 1:
                if cur_h >= entry_p + tp_v: pnl = tp_v - 0.35; closed = True
                elif cur_l <= entry_p - sl_v: pnl = -sl_v - 0.35; closed = True
                elif bars_held >= horizon: pnl = (test_c[t] - entry_p) - 0.35; closed = True
            elif pos_type == 2:
                if cur_l <= entry_p - tp_v: pnl = tp_v - 0.35; closed = True
                elif cur_h >= entry_p + sl_v: pnl = -sl_v - 0.35; closed = True
                elif bars_held >= horizon: pnl = (entry_p - test_c[t]) - 0.35; closed = True
            if closed: trades.append(pnl); in_pos = False
        else:
            pn, pb, ps = probs[t, 0], probs[t, 1], probs[t, 2]
            if pb >= conf_thresh and pb > ps and pb > pn: in_pos = True; pos_type = 1; entry_p = test_c[t]; entry_idx = t
            elif ps >= conf_thresh and ps > pb and ps > pn: in_pos = True; pos_type = 2; entry_p = test_c[t]; entry_idx = t
    trades = np.array(trades)
    n_t = len(trades)
    if n_t == 0: return {}
    wr = (trades > 0).sum() / n_t * 100
    pnl = trades.sum()
    gw = trades[trades > 0].sum(); gl = abs(trades[trades < 0].sum())
    pf = gw / gl if gl > 0 else 99.0
    eq = np.cumsum(trades); dd = (np.maximum.accumulate(eq) - eq).max() if len(eq) > 0 else 0.0
    return {'trades': n_t, 'wr': wr, 'pnl': pnl, 'pf': pf, 'max_dd': dd}

print("="*80)
print("BENCHMARK MODEL A (Baseline 65F) vs MODEL B V2 (Trader-POV V2 65F)")
print("="*80)
for thresh in [0.54, 0.55, 0.56, 0.565, 0.57, 0.575, 0.58, 0.59, 0.60]:
    ra = run_simulation(probs_a, thresh)
    rb = run_simulation(probs_b, thresh)
    if not ra or not rb: continue
    pnl_diff = rb['pnl'] - ra['pnl']
    wr_diff = rb['wr'] - ra['wr']
    dd_diff = ra['max_dd'] - rb['max_dd']
    print(f"Conf >= {thresh*100:4.1f}%:")
    print(f"  MODEL A: Trades={ra['trades']:3d}, WR={ra['wr']:4.1f}%, PnL=${ra['pnl']:+7.2f}, DD=${ra['max_dd']:5.2f}, PF={ra['pf']:4.2f}")
    print(f"  MODEL B: Trades={rb['trades']:3d}, WR={rb['wr']:4.1f}%, PnL=${rb['pnl']:+7.2f}, DD=${rb['max_dd']:5.2f}, PF={rb['pf']:4.2f}")
    print(f"  DELTA  : WR={wr_diff:+4.1f}%, PnL=${pnl_diff:+7.2f}, DD Reduksi=${dd_diff:+5.2f}\n")

