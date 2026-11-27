import os, sys, joblib
import numpy as np
import pandas as pd
import lightgbm as lgb

AUDIT_DIR = r"d:\SKRIPSI INFORMATIKA\02_AUDIT_EKSPERIMEN_REF27"
DATA_DIR  = os.path.join(AUDIT_DIR, "DATASET_SNAPSHOT_RAW")
BASE_DIR  = r"d:\SKRIPSI INFORMATIKA"

sys.path.insert(0, AUDIT_DIR)
sys.path.insert(0, BASE_DIR)
import ref25_ref26_engine as eng
import real_macro_pipeline as rmp

print("Loading dataset snapshots...")
to_df = lambda p: pd.read_csv(p).assign(time=lambda x: pd.to_datetime(x["time"])).set_index("time")
df_m15_raw = to_df(os.path.join(DATA_DIR, "XAUUSD_M15_snapshot.csv"))
df_h1_raw  = to_df(os.path.join(DATA_DIR, "XAUUSD_H1_snapshot.csv"))
df_h4_raw  = to_df(os.path.join(DATA_DIR, "XAUUSD_H4_snapshot.csv"))
df_dxy_m15 = to_df(os.path.join(DATA_DIR, "DXY_M15_snapshot.csv"))
df_dxy_h1  = to_df(os.path.join(DATA_DIR, "DXY_H1_snapshot.csv"))
df_dxy_h4  = to_df(os.path.join(DATA_DIR, "DXY_H4_snapshot.csv"))

df_m15 = df_m15_raw[df_m15_raw.index >= max(df_m15_raw.index[0], df_dxy_m15.index[0])].copy()
dxy_al = pd.merge_asof(
    pd.DataFrame({"time": df_m15.index}).sort_values("time"),
    df_dxy_m15.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

# 1. Base 97 Features
b_all, fcols97, zb_all, zs_all, atr_all = eng.extract_ref27_ref28_features(
    df_m15, df_h1=df_h1_raw, df_h4=df_h4_raw,
    df_dxy=dxy_al, df_dxy_h1=df_dxy_h1, df_dxy_h4=df_dxy_h4
)

# 2. Extract H1 Slanted Ray Features (Causal)
print("Extracting H1 Slanted Ray features...")
df_h1_slanted = rmp.extract_slanted_ray_features(df_h1_raw.copy(), window=48)
# Shift by 1 hour to ensure zero lookahead
h1_shifted = df_h1_slanted[["Dist_Projected_Upper", "Dist_Projected_Lower", "Slanted_Position", "Slanted_Slope_ATR"]].shift(1).copy()
h1_shifted.columns = ["H1_Dist_Proj_Upper", "H1_Dist_Proj_Lower", "H1_Slanted_Position", "H1_Slanted_Slope"]

# Merge into M15 asof backward
m15_times = pd.DataFrame({"time": b_all.index}).sort_values("time")
h1_al = pd.merge_asof(
    m15_times,
    h1_shifted.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time").drop(columns=["dt"], errors="ignore").fillna(0.0)

b_all["H1_Dist_Proj_Upper"] = h1_al["H1_Dist_Proj_Upper"].values
b_all["H1_Dist_Proj_Lower"] = h1_al["H1_Dist_Proj_Lower"].values
b_all["H1_Slanted_Position"] = h1_al["H1_Slanted_Position"].values
b_all["H1_Slanted_Slope"] = h1_al["H1_Slanted_Slope"].values

# Also create Multi-Scale Wedge Trap feature:
# If M15 looks like floor (pos < 0.2) but H1 is near roof (pos > 0.8), it's a Macro Ceiling Trap!
b_all["Macro_Roof_Micro_Floor_Trap"] = np.where(
    (b_all["H1_Slanted_Position"] > 0.75) & (b_all["Slanted_Position"] < 0.25), 1.0, 0.0
)

new_features = ["H1_Dist_Proj_Upper", "H1_Dist_Proj_Lower", "H1_Slanted_Position", "H1_Slanted_Slope", "Macro_Roof_Micro_Floor_Trap"]
fcols_upgraded = fcols97 + new_features
print(f"Features: 97 baseline -> {len(fcols_upgraded)} upgraded")

# Save feature enriched snapshot for quick training
mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
b = b_all.iloc[mid24_i:].copy()

n_total = len(b)
H_MAX = 48
oo_i = n_total - 5000 - H_MAX
te_oos = np.arange(oo_i, oo_i + 5000)
tr_end = oo_i - 96 # 96 bars purge
tr_idx = np.arange(0, tr_end)

print(f"Dataset: Train={len(tr_idx)} bars, Purge=96 bars, OOS=5000 bars, Buffer=48 bars")

# Create Triple Barrier labels for training
# We can use the existing labels if stored or generate canonical labels
# Let's inspect if target label is already in dataset or generate it
y_all = eng.compute_triple_barrier_labels(b["close"].values, zb_all[mid24_i:], zs_all[mid24_i:], H=48) if hasattr(eng, "compute_triple_barrier_labels") else None
print("Label generator status:", "Found" if y_all is not None else "Need manual")
