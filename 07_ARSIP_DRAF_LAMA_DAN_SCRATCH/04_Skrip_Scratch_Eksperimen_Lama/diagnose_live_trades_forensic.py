import os, sys, warnings, joblib
warnings.filterwarnings('ignore')
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")
import numpy as np
import pandas as pd
import MetaTrader5 as mt5

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
if not mt5.initialize(path=MT5_PATH):
    mt5.initialize()

symbol = "XAUUSD"
n_bars = 400  # Covers Nov 1 to Nov 4
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, n_bars)
rates_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 200)
rates_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 100)
rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, n_bars)
mt5.shutdown()

def to_df(r):
    d = pd.DataFrame(r); d['time'] = pd.to_datetime(d['time'], unit='s'); d.set_index('time', inplace=True)
    return d

df_m = to_df(rates_m15)
df_1 = to_df(rates_h1)
df_4 = to_df(rates_h4)
df_x = to_df(rates_dxy)

# Import canonical feature extractors
from canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features
import pro_73_features as p73

# 1. Feature extraction as in canonical_65_pipeline
df_can = extract_canonical_65_features(df_m, df_1, df_4, df_x)

# 2. Feature extraction as in pro_73_features
df_p73 = p73.extract_73_pro_features(df_m, df_1, df_4, df_x)

# 3. Macro feature calculation (as in build_and_evaluate_real_macro_model)
# Calculate the 5 macro features
dxy_m15 = df_x['close'].reindex(df_m.index, method='ffill').fillna(method='bfill')
dxy_ret = dxy_m15.pct_change(1).fillna(0)
dxy_mean20 = dxy_ret.rolling(20, min_periods=1).mean()
dxy_std20  = dxy_ret.rolling(20, min_periods=1).std().fillna(1e-5)
z_score_raw = (dxy_ret - dxy_mean20) / (dxy_std20 + 1e-6)

# Release timestamps for Nov 2026
release_timestamps = [
    pd.Timestamp('2026-11-04 13:30:00'), # ADP Non-Farm / Trade Balance
    pd.Timestamp('2026-11-06 13:30:00'), # Official NFP
]
release_series = pd.Series(release_timestamps).sort_values().drop_duplicates()
times = df_m.index
pre_tension = np.zeros(len(df_m))
danger_zone = np.zeros(len(df_m), dtype=int)
post_decay  = np.zeros(len(df_m))

for i, t in enumerate(times):
    diffs = (release_series - t).dt.total_seconds() / 60.0
    upcoming = diffs[diffs >= 0]
    if len(upcoming) > 0:
        min_to_news = upcoming.min()
        if min_to_news <= 240:
            pre_tension[i] = max(0.0, 1.0 - (min_to_news / 240.0))
        if min_to_news <= 15:
            danger_zone[i] = 1
    past = diffs[diffs < 0]
    if len(past) > 0:
        mins_ago = abs(past.max())
        if mins_ago <= 30:
            danger_zone[i] = 1
        if mins_ago <= 480:
            post_decay[i] = np.exp(-0.25 * (mins_ago / 60.0))

df_macro_enhanced = df_can.copy()
df_macro_enhanced['Macro_Pre_Event_Tension'] = pre_tension
df_macro_enhanced['Macro_Danger_Zone']       = danger_zone
df_macro_enhanced['Macro_Post_Event_Decay']  = post_decay

dxy_shock = np.zeros(len(df_m))
active_shock = 0.0
for i in range(len(df_m)):
    if danger_zone[i] == 1:
        cur_z = z_score_raw.iloc[i]
        if abs(cur_z) > abs(active_shock):
            active_shock = cur_z
    else:
        active_shock *= 0.85
        if abs(active_shock) < 0.1: active_shock = 0.0
    dxy_shock[i] = active_shock

df_macro_enhanced['Macro_DXY_Shock_ZScore'] = dxy_shock
df_macro_enhanced['Macro_Volatility_Regime'] = df_macro_enhanced['ATR_14'] * (pre_tension + danger_zone + post_decay)

# Also create df_macro_73
df_macro_73 = df_p73.copy()
df_macro_73['Macro_Pre_Event_Tension'] = pre_tension
df_macro_73['Macro_Danger_Zone']       = danger_zone
df_macro_73['Macro_Post_Event_Decay']  = post_decay
df_macro_73['Macro_DXY_Shock_ZScore']  = dxy_shock
df_macro_73['Macro_Volatility_Regime'] = df_macro_73['ATR_14'] * (pre_tension + danger_zone + post_decay)

# Load the models
m_zone_50 = joblib.load('model_m15_zone_integrated_50.pkl')
m_sk_macro = joblib.load('model_m15_skripsi_65f_real_macro.pkl')
m_pro_macro = joblib.load('model_m15_pro_73f_real_macro.pkl')

print("Loaded all models successfully.")
print("Evaluating predictions on the last 150 M15 bars (Nov 2 to Nov 4)...")

# Compare predictions for each bar in Nov 2 to Nov 4
cols_ref14 = m_sk_macro.booster_.feature_name()
cols_ref15 = m_pro_macro.booster_.feature_name()

records = []
for idx in range(len(df_m) - 150, len(df_m) - 1):
    bar_time = df_m.index[idx]
    bar_close = df_m['close'].iloc[idx]
    
    # 1. What Eksekusi_Otomatis_Trading_Bot was doing:
    # It passed df_can[CANONICAL_65] into m_zone_50!
    vec1 = df_can[CANONICAL_65].iloc[idx:idx+1]
    prob1 = m_zone_50.predict_proba(vec1)[0]
    pn1, pb1, ps1 = prob1[0]*100, prob1[1]*100, prob1[2]*100
    
    # 2. What Ref 14 Real Macro with proper features predicts:
    vec2 = df_macro_enhanced[cols_ref14].iloc[idx:idx+1]
    prob2 = m_sk_macro.predict_proba(vec2)[0]
    pn2, pb2, ps2 = prob2[0]*100, prob2[1]*100, prob2[2]*100
    
    # 3. What Eksekusi_Otomatis_Trading_Bot_M15_PRO was doing:
    # It passed df_p73[p73.PRO_73_FEATS] into m_pro_macro! (mismatched columns!)
    vec3 = df_p73[p73.PRO_73_FEATS].iloc[idx:idx+1]
    prob3 = m_pro_macro.predict_proba(vec3)[0]
    pn3, pb3, ps3 = prob3[0]*100, prob3[1]*100, prob3[2]*100
    
    # 4. What Ref 15 Real Macro with proper features predicts:
    vec4 = df_macro_73[cols_ref15].iloc[idx:idx+1]
    prob4 = m_pro_macro.predict_proba(vec4)[0]
    pn4, pb4, ps4 = prob4[0]*100, prob4[1]*100, prob4[2]*100
    
    records.append({
        'time': bar_time,
        'close': bar_close,
        'bot_sk_prob': (pb1, ps1, pn1),
        'real_ref14_prob': (pb2, ps2, pn2),
        'bot_pro_prob': (pb3, ps3, pn3),
        'real_ref15_prob': (pb4, ps4, pn4)
    })

df_res = pd.DataFrame(records)
print(f"Total bars analyzed: {len(df_res)}")

# Count triggers at threshold 54.5%
for label, col in [
    ('Bot Skripsi Running (Zone_50 + Canonical_65)', 'bot_sk_prob'),
    ('True Ref 14 (Real Macro 65F + True Features)', 'real_ref14_prob'),
    ('Bot PRO Running (Mismatched Old 73F Feats)', 'bot_pro_prob'),
    ('True Ref 15 (Real Macro 73F + True Features)', 'real_ref15_prob')
]:
    buys = sum(1 for r in df_res[col] if r[0] >= 54.5 and r[0] > r[1] and r[0] > r[2])
    sells = sum(1 for r in df_res[col] if r[1] >= 54.5 and r[1] > r[0] and r[1] > r[2])
    standbys = len(df_res) - buys - sells
    avg_buy_prob = np.mean([r[0] for r in df_res[col]])
    avg_sell_prob = np.mean([r[1] for r in df_res[col]])
    avg_noise_prob = np.mean([r[2] for r in df_res[col]])
    print(f"\n[{label}]")
    print(f"  Triggers @ 54.5%: BUY = {buys}, SELL = {sells}, STANDBY = {standbys}")
    print(f"  Avg Probs: BUY = {avg_buy_prob:.1f}%, SELL = {avg_sell_prob:.1f}%, NOISE = {avg_noise_prob:.1f}%")

