import sys, os
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")

import MetaTrader5 as mt5
import pandas as pd
import numpy as np
import joblib
import real_macro_pipeline as rmp

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"

m14 = joblib.load(os.path.join(BASE_DIR, "model_m15_skripsi_65f_real_macro.pkl"))

mt5.initialize()
rates = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 500)
df = pd.DataFrame(rates)
df['time_wib'] = pd.to_datetime(df['time'], unit='s') + pd.Timedelta(hours=7)

idx_1815 = df[df['time_wib'] == '2026-11-04 18:15:00'].index[0]
df_slice = df.iloc[:idx_1815+1].copy()
f_slice = rmp.extract_real_macro_features(df_slice)
X_1815 = f_slice[rmp.FEATS_SKRIPSI_65].iloc[[-1]]

# Calculate contribution via tree prediction margins
raw_pred = m14.predict_proba(X_1815)[0]
print(f"Probabilities at 18:15: SELL={raw_pred[0]*100:.1f}%, HOLD={raw_pred[1]*100:.1f}%, BUY={raw_pred[2]*100:.1f}%")

# Let's inspect features with extreme values
print("\nExtreme feature values at 18:15 WIB:")
for col in rmp.FEATS_SKRIPSI_65:
    val = X_1815[col].values[0]
    if col in ['ADX_14', 'RSI_14', 'Dist_24H_High', 'Fibo_Pos_100', 'Volume_Ratio', 'ATR_14', 'BB_Bandwidth', 'Dist_Resistance', 'Macro_Pre_Event_Tension', 'Macro_Volatility_Regime']:
        print(f"  {col:<26}: {val:.4f}")

mt5.shutdown()

