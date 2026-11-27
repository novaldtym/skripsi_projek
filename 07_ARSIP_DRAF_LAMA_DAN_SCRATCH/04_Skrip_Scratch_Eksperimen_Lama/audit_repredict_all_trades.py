import os, sys, warnings, joblib
warnings.filterwarnings('ignore')
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from datetime import datetime, timedelta

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
if not mt5.initialize(path=MT5_PATH):
    mt5.initialize()

# Fetch enough historical bars to cover Nov 1 to Nov 4
rates_m15 = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 500)
rates_h1  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1, 0, 300)
rates_h4  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4, 0, 150)
rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 500)
mt5.shutdown()

def to_df(r):
    d = pd.DataFrame(r)
    # Convert epoch to local datetime (WIB)
    d['dt'] = [datetime.fromtimestamp(t) for t in d['time']]
    d.set_index('dt', inplace=True)
    return d

df_m = to_df(rates_m15)
df_1 = to_df(rates_h1)
df_4 = to_df(rates_h4)
df_x = to_df(rates_dxy)

# Pipelines
from canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features
import pro_73_features as p73

df_can = extract_canonical_65_features(df_m, df_1, df_4, df_x)
df_p73 = p73.extract_73_pro_features(df_m, df_1, df_4, df_x)

# True Macro features
dxy_m15 = df_x['close'].reindex(df_m.index, method='ffill').fillna(method='bfill')
dxy_ret = dxy_m15.pct_change(1).fillna(0)
dxy_mean20 = dxy_ret.rolling(20, min_periods=1).mean()
dxy_std20  = dxy_ret.rolling(20, min_periods=1).std().fillna(1e-5)
z_score_raw = (dxy_ret - dxy_mean20) / (dxy_std20 + 1e-6)

release_timestamps = [
    pd.Timestamp('2026-11-04 13:30:00'),
    pd.Timestamp('2026-11-06 13:30:00'),
]
release_series = pd.Series(release_timestamps).sort_values().drop_duplicates()
times = df_m.index
pre_tension = np.zeros(len(df_m))
danger_zone = np.zeros(len(df_m), dtype=int)
post_decay  = np.zeros(len(df_m))

for i, t in enumerate(times):
    # Compare naive timestamps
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

df_macro_73 = df_p73.copy()
df_macro_73['Macro_Pre_Event_Tension'] = pre_tension
df_macro_73['Macro_Danger_Zone']       = danger_zone
df_macro_73['Macro_Post_Event_Decay']  = post_decay
df_macro_73['Macro_DXY_Shock_ZScore']  = dxy_shock
df_macro_73['Macro_Volatility_Regime'] = df_macro_73['ATR_14'] * (pre_tension + danger_zone + post_decay)

# Load Models
m_zone_50 = joblib.load('model_m15_zone_integrated_50.pkl')
m_sk_macro = joblib.load('model_m15_skripsi_65f_real_macro.pkl')
m_pro_macro = joblib.load('model_m15_pro_73f_real_macro.pkl')

cols_ref14 = m_sk_macro.booster_.feature_name()
cols_ref15 = m_pro_macro.booster_.feature_name()

print("=" * 110)
print("AUDIT PREDIKSI ULANG: 22 TRANSAKSI LIVE SKRIPSI")
print("=" * 110)
df_sk = pd.read_excel('Laporan_Forward_Testing_Skripsi_65F_Monolitik.xlsx')

print(f"{'No':<3} | {'Ticket':<10} | {'Waktu Open (WIB)':<19} | {'Tipe':<4} | {'Hasil':<4} | {'PnL ($)':<7} | {'Model Yang Berjalan (Zone_50)':<28} | {'Model Ref 14 (Real Macro 65F)':<28}")
print("-" * 110)

for _, r in df_sk.iterrows():
    trade_no = int(r['Trade Ke-'])
    ticket = int(r['Ticket Posisi'])
    open_t = pd.to_datetime(r['Waktu Open'])
    tipe = r['Tipe']
    hasil = r['Hasil']
    pnl = float(r['Profit ($ USD)'])
    
    # Find the closed bar right before or at open_t
    valid_bars = df_can.index[df_can.index <= open_t]
    if len(valid_bars) == 0:
        continue
    bar_t = valid_bars[-1]
    idx = df_can.index.get_loc(bar_t)
    # The decision was based on candle at idx - 1 (the closed candle when candle at idx just opened)
    # If open_t is exactly bar_t (e.g. 08:15:00), the closed candle was 08:00:00 (idx - 1).
    eval_idx = idx - 1 if idx > 0 else 0
    
    # 1. Live Bot prediction (Zone 50 + Canonical 65)
    vec1 = df_can[CANONICAL_65].iloc[eval_idx:eval_idx+1]
    p1 = m_zone_50.predict_proba(vec1)[0]
    pn1, pb1, ps1 = p1[0]*100, p1[1]*100, p1[2]*100
    act1 = "SELL" if ps1 >= 54.5 else ("BUY" if pb1 >= 54.5 else "WAIT")
    
    # 2. True Ref 14 prediction
    vec2 = df_macro_enhanced[cols_ref14].iloc[eval_idx:eval_idx+1]
    p2 = m_sk_macro.predict_proba(vec2)[0]
    pn2, pb2, ps2 = p2[0]*100, p2[1]*100, p2[2]*100
    act2 = "SELL" if ps2 >= 54.5 else ("BUY" if pb2 >= 54.5 else "WAIT")
    
    print(f"#{trade_no:02d} | #{ticket:<10} | {str(open_t):<19} | {tipe:<4} | {hasil:<4} | {pnl:+6.2f} | B:{pb1:4.1f}% S:{ps1:4.1f}% -> {act1:<4} | B:{pb2:4.1f}% S:{ps2:4.1f}% -> {act2:<4}")

print("\n" + "=" * 110)
print("AUDIT PREDIKSI ULANG: 34 TRANSAKSI LIVE PRO")
print("=" * 110)
df_pro = pd.read_excel('Laporan_Forward_Testing_PRO_73F_Monolitik.xlsx')

print(f"{'No':<3} | {'Ticket':<10} | {'Waktu Open (WIB)':<19} | {'Tipe':<4} | {'Hasil':<4} | {'PnL ($)':<7} | {'PRO Yang Berjalan (Mismatched)':<28} | {'True Ref 15 (Proper Macro 73F)':<28}")
print("-" * 110)

for _, r in df_pro.iterrows():
    trade_no = int(r['Trade Ke-'])
    ticket = int(r['Ticket Posisi'])
    open_t = pd.to_datetime(r['Waktu Open'])
    tipe = r['Tipe']
    hasil = r['Hasil']
    pnl = float(r['Profit ($ USD)'])
    
    valid_bars = df_p73.index[df_p73.index <= open_t]
    if len(valid_bars) == 0:
        continue
    bar_t = valid_bars[-1]
    idx = df_p73.index.get_loc(bar_t)
    eval_idx = idx - 1 if idx > 0 else 0
    
    # 1. Live Bot PRO prediction
    vec3 = df_p73[p73.PRO_73_FEATS].iloc[eval_idx:eval_idx+1]
    p3 = m_pro_macro.predict_proba(vec3)[0]
    pn3, pb3, ps3 = p3[0]*100, p3[1]*100, p3[2]*100
    act3 = "SELL" if ps3 >= 54.5 else ("BUY" if pb3 >= 54.5 else "WAIT")
    
    # 2. True Ref 15 prediction
    vec4 = df_macro_73[cols_ref15].iloc[eval_idx:eval_idx+1]
    p4 = m_pro_macro.predict_proba(vec4)[0]
    pn4, pb4, ps4 = p4[0]*100, p4[1]*100, p4[2]*100
    act4 = "SELL" if ps4 >= 54.5 else ("BUY" if pb4 >= 54.5 else "WAIT")
    
    print(f"#{trade_no:02d} | #{ticket:<10} | {str(open_t):<19} | {tipe:<4} | {hasil:<4} | {pnl:+6.2f} | B:{pb3:4.1f}% S:{ps3:4.1f}% -> {act3:<4} | B:{pb4:4.1f}% S:{ps4:4.1f}% -> {act4:<4}")

