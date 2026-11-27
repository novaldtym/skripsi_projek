import os, sys, warnings
warnings.filterwarnings('ignore')
import numpy as np
import pandas as pd
import MetaTrader5 as mt5

AUDIT_DIR = r"d:\SKRIPSI INFORMATIKA\02_AUDIT_EKSPERIMEN_REF27"
DATA_DIR  = os.path.join(AUDIT_DIR, "DATASET_SNAPSHOT_RAW")
BASE_DIR  = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, AUDIT_DIR)
sys.path.insert(0, BASE_DIR)
import ref25_ref26_engine as eng
import real_macro_pipeline as rmp
from lightgbm import LGBMClassifier

# Fetch live MT5
mt5.initialize()
rates_m15 = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 1000)
rates_h1  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1, 0, 500)
rates_h4  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4, 0, 300)
dxy_sym = "USDX" if mt5.symbol_info("USDX") else ("DXY" if mt5.symbol_info("DXY") else None)
rates_dxy = mt5.copy_rates_from_pos(dxy_sym, mt5.TIMEFRAME_M15, 0, 1000) if dxy_sym else rates_m15
mt5.shutdown()

to_df_mt5 = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x['time'], unit='s')).set_index('time')
to_df_csv = lambda p: pd.read_csv(p).assign(time=lambda x: pd.to_datetime(x['time'])).set_index('time')
df_m15 = to_df_mt5(rates_m15)
df_h1  = to_df_mt5(rates_h1)
df_h4  = to_df_mt5(rates_h4)
df_dxy = to_df_mt5(rates_dxy)

# Features on live data
b_live, fcols97, _, _, _ = eng.extract_ref27_ref28_features(df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy)

df_h1_slanted = rmp.extract_slanted_ray_features(df_h1.copy(), window=48)
h1_shifted = df_h1_slanted[['Dist_Projected_Upper', 'Dist_Projected_Lower', 'Slanted_Position', 'Slanted_Slope_ATR']].shift(1).copy()
h1_shifted.columns = ['H1_Dist_Proj_Upper', 'H1_Dist_Proj_Lower', 'H1_Slanted_Position', 'H1_Slanted_Slope']

m15_times = pd.DataFrame({'time': b_live.index}).sort_values('time')
h1_al = pd.merge_asof(
    m15_times,
    h1_shifted.rename_axis('dt').reset_index().sort_values('dt'),
    left_on='time', right_on='dt', direction='backward'
).set_index('time').fillna(0.0)

b_live['H1_Dist_Proj_Upper'] = h1_al['H1_Dist_Proj_Upper'].values
b_live['H1_Dist_Proj_Lower'] = h1_al['H1_Dist_Proj_Lower'].values
b_live['H1_Slanted_Position'] = h1_al['H1_Slanted_Position'].values
b_live['H1_Slanted_Slope'] = h1_al['H1_Slanted_Slope'].values
b_live['Macro_Roof_Micro_Floor_Trap'] = np.where(
    (b_live['H1_Slanted_Position'] > 0.70) & (b_live['Slanted_Position'] < 0.30), 1.0, 0.0
)

# Load snapshot to train both models
print("Training models on historical snapshot...")
df_m15_snap = to_df_csv(os.path.join(DATA_DIR, "XAUUSD_M15_snapshot.csv"))
df_h1_snap  = to_df_csv(os.path.join(DATA_DIR, "XAUUSD_H1_snapshot.csv"))
df_h4_snap  = to_df_csv(os.path.join(DATA_DIR, "XAUUSD_H4_snapshot.csv"))
df_dxy_snap = to_df_csv(os.path.join(DATA_DIR, "DXY_M15_snapshot.csv"))
df_m15_snap = df_m15_snap[df_m15_snap.index >= max(df_m15_snap.index[0], df_dxy_snap.index[0])].copy()

dxy_al_snap = pd.merge_asof(
    pd.DataFrame({'time': df_m15_snap.index}).sort_values('time'),
    df_dxy_snap.rename_axis('dt').reset_index().sort_values('dt'),
    left_on='time', right_on='dt', direction='backward'
).set_index('time')[['open', 'high', 'low', 'close', 'tick_volume']]

b_snap, _, zb_snap, zs_snap, atr_snap = eng.extract_ref27_ref28_features(df_m15_snap, df_h1=df_h1_snap, df_h4=df_h4_snap, df_dxy=dxy_al_snap)
df_h1_snap_sl = rmp.extract_slanted_ray_features(df_h1_snap.copy(), window=48)
h1_sh_snap = df_h1_snap_sl[['Dist_Projected_Upper', 'Dist_Projected_Lower', 'Slanted_Position', 'Slanted_Slope_ATR']].shift(1).copy()
h1_sh_snap.columns = ['H1_Dist_Proj_Upper', 'H1_Dist_Proj_Lower', 'H1_Slanted_Position', 'H1_Slanted_Slope']

m15_t_snap = pd.DataFrame({'time': b_snap.index}).sort_values('time')
h1_al_snap = pd.merge_asof(
    m15_t_snap,
    h1_sh_snap.rename_axis('dt').reset_index().sort_values('dt'),
    left_on='time', right_on='dt', direction='backward'
).set_index('time').fillna(0.0)

b_snap['H1_Dist_Proj_Upper'] = h1_al_snap['H1_Dist_Proj_Upper'].values
b_snap['H1_Dist_Proj_Lower'] = h1_al_snap['H1_Dist_Proj_Lower'].values
b_snap['H1_Slanted_Position'] = h1_al_snap['H1_Slanted_Position'].values
b_snap['H1_Slanted_Slope'] = h1_al_snap['H1_Slanted_Slope'].values
b_snap['Macro_Roof_Micro_Floor_Trap'] = np.where(
    (b_snap['H1_Slanted_Position'] > 0.70) & (b_snap['Slanted_Position'] < 0.30), 1.0, 0.0
)

fcols_up = fcols97 + ['H1_Dist_Proj_Upper', 'H1_Dist_Proj_Lower', 'H1_Slanted_Position', 'H1_Slanted_Slope', 'Macro_Roof_Micro_Floor_Trap']

mid24_i = b_snap.index.get_indexer([pd.Timestamp('2024-07-01')], method='bfill')[0]
b_s = b_snap.iloc[mid24_i:].copy()
zb_s = zb_snap[mid24_i:].copy(); zs_s = zs_snap[mid24_i:].copy(); atr_s = atr_snap[mid24_i:].copy()
n_tot = len(b_s); H_MAX = 48
oo_i = n_tot - 5000 - H_MAX
tr_idx = np.arange(0, oo_i - 96)

tb = np.maximum(zb_s * 2.0, 1.0 * atr_s)
ts = np.maximum(zs_s * 2.0, 1.0 * atr_s)
y3 = np.zeros(n_tot, dtype=int)
for i in range(n_tot - H_MAX):
    c0 = b_s['close'].values[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
    for k in range(1, H_MAX + 1):
        if b_s['low'].values[i + k] <= c0 - zb_s[i]: bh = -1; bk = k; break
        if b_s['high'].values[i + k] >= c0 + tb[i]: bh =  1; bk = k; break
    for k in range(1, H_MAX + 1):
        if b_s['high'].values[i + k] >= c0 + zs_s[i]: sh = -1; sk = k; break
        if b_s['low'].values[i + k] <= c0 - ts[i]: sh =  1; sk = k; break
    if bh == 1 and sh != 1: y3[i] = 1
    elif sh == 1 and bh != 1: y3[i] = 2
    elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2

P_LGBM_M = dict(objective='multiclass', num_class=3, n_estimators=220, learning_rate=0.025,
                max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1,
                colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)

clf_base = LGBMClassifier(**P_LGBM_M).fit(b_s[fcols97].iloc[tr_idx].values, y3[tr_idx])
clf_up   = LGBMClassifier(**P_LGBM_M).fit(b_s[fcols_up].iloc[tr_idx].values, y3[tr_idx])

target_times = ['2026-11-19 09:00:00', '2026-11-19 09:15:00', '2026-11-19 11:45:00']
print("\n=== EVALUASI PERILAKU MODEL PADA 19 NOVEMBER ===")
for t in target_times:
    if pd.Timestamp(t) in b_live.index:
        vb = b_live.loc[pd.Timestamp(t), fcols97].values.reshape(1, -1).astype(float)
        vu = b_live.loc[pd.Timestamp(t), fcols_up].values.reshape(1, -1).astype(float)
        pb = clf_base.predict_proba(vb)[0]
        pu = clf_up.predict_proba(vu)[0]
        h1_pos = b_live.loc[pd.Timestamp(t), 'H1_Slanted_Position']
        m15_pos = b_live.loc[pd.Timestamp(t), 'Slanted_Position']
        print(f"\nCANDLE {t} (Signal 15m later):")
        print(f"  Geometri: M15_Pos={m15_pos:.2f} (Lantai), H1_Pos={h1_pos:.2f} (Atap), Trap={b_live.loc[pd.Timestamp(t), 'Macro_Roof_Micro_Floor_Trap']}")
        print(f"  BASELINE 97F : P(Noise)={pb[0]:.4f}, P(Buy)={pb[1]:.4f}, P(Sell)={pb[2]:.4f} | Margin={pb[1]-pb[2]:+.4f} -> REKOMENDASI: {'BUY' if pb[1]-pb[2]>=0.08 else 'STANDBY'}")
        print(f"  UPGRADED 102F: P(Noise)={pu[0]:.4f}, P(Buy)={pu[1]:.4f}, P(Sell)={pu[2]:.4f} | Margin={pu[1]-pu[2]:+.4f} -> REKOMENDASI: {'BUY' if pu[1]-pu[2]>=0.08 else ('SELL' if pu[2]-pu[1]>=0.08 else 'STANDBY (REJECT OPTION)')}")
