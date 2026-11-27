import MetaTrader5 as mt5
import pandas as pd
import numpy as np

if not mt5.initialize():
    print("MT5 failed")
    exit(1)

rates = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 1000)
mt5.shutdown()

df = pd.DataFrame(rates).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")

import sys, os
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")
import real_macro_pipeline as rmp

df_48  = rmp.extract_slanted_ray_features(df.copy(), window=48)
df_192 = rmp.extract_slanted_ray_features(df.copy(), window=192)
df_288 = rmp.extract_slanted_ray_features(df.copy(), window=288)

target_times = ["2026-11-19 09:00:00", "2026-11-19 09:15:00", "2026-11-19 11:45:00"]
for target_time in target_times:
    print(f"\n==================== TARGET: {target_time} ====================")
    for w, d in [(48, df_48), (192, df_192), (288, df_288)]:
        row = d.loc[pd.Timestamp(target_time)]
        c = row["close"]
        du = row["Dist_Projected_Upper"]
        dl = row["Dist_Projected_Lower"]
        pos = row["Slanted_Position"]
        slp = row["Slanted_Slope_ATR"]
        atr = row["ATR_14"] if "ATR_14" in row else 2.5
        pu = c + du * atr
        pl = c - dl * atr
        print(f"WINDOW {w:3d} BAR ({w*15/60:4.1f} JAM) | Close: {c:.2f} | Atap: {pu:.2f} | Lantai: {pl:.2f} | Posisi: {pos:5.2f} (0=Lantai, 1=Atap) | Dist_Upper: {du:5.2f} | Dist_Lower: {dl:5.2f} | Slope: {slp:5.2f}")
