import sys, os
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")

import MetaTrader5 as mt5
import pandas as pd
import numpy as np
import joblib
import real_macro_pipeline as rmp

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"

m14 = joblib.load(os.path.join(BASE_DIR, "model_m15_skripsi_65f_real_macro.pkl"))
m15 = joblib.load(os.path.join(BASE_DIR, "model_m15_pro_73f_real_macro.pkl"))

if not mt5.initialize():
    print("MT5 init failed")
    exit()

rates = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 500)
df = pd.DataFrame(rates)
df['time_utc'] = pd.to_datetime(df['time'], unit='s')
df['time_wib'] = df['time_utc'] + pd.Timedelta(hours=7)

idx_1815 = df[df['time_wib'] == '2026-11-04 18:15:00'].index[0]
df_slice = df.iloc[:idx_1815+1].copy()
f_slice = rmp.extract_real_macro_features(df_slice)

row_65 = f_slice[rmp.FEATS_SKRIPSI_65].iloc[[-1]]

# Feature importances of m14
importances = m14.feature_importances_
feat_imp = pd.DataFrame({
    'feature': rmp.FEATS_SKRIPSI_65,
    'importance': importances,
    'value': row_65.iloc[0].values
}).sort_values('importance', ascending=False)

print("TOP 20 MOST IMPORTANT FEATURES IN REF 14 AND THEIR VALUE AT 18:15 WIB:")
print(feat_imp.head(20).to_string(index=False))

# Check macro features specifically
print("\nREAL MACRO FEATURES AT 18:15 WIB:")
macro_cols = ['Dist_Macro_D1_Support', 'Dist_Macro_D1_Resist', 'Macro_DXY_Trend', 'Macro_Vol_Regime', 'Macro_Danger_Gate']
for c in macro_cols:
    if c in feat_imp['feature'].values:
        row = feat_imp[feat_imp['feature'] == c].iloc[0]
        print(f"  {c:<25}: val={row['value']} | imp={row['importance']}")

mt5.shutdown()

