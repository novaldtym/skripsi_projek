import sys, os
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")

import MetaTrader5 as mt5
import pandas as pd
import numpy as np
import joblib
from datetime import datetime, timedelta
import real_macro_pipeline as rmp

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"

models = {}
model_files = [
    ("Ref 14 (Skripsi Makro)", "model_m15_skripsi_65f_real_macro.pkl", "skripsi_65"),
    ("Ref 15 (PRO Makro)", "model_m15_pro_73f_real_macro.pkl", "pro_73"),
    ("Ref 13 (PRO Mono)", "model_m15_pro_73_features.pkl", "mono_pro"),
    ("Ref 11 (Master 65F)", "model_m15_zone_integrated_50.pkl", "master_65"),
]

for name, fname, mtype in model_files:
    fpath = os.path.join(BASE_DIR, fname)
    if os.path.exists(fpath):
        models[name] = (joblib.load(fpath), mtype)
        print(f"Loaded {name} from {fname}")
    else:
        print(f"File not found: {fname}")

if not mt5.initialize():
    print("Failed to initialize MT5")
    exit()

rates = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 500)
df = pd.DataFrame(rates)
df['time_utc'] = pd.to_datetime(df['time'], unit='s')
df['time_wib'] = df['time_utc'] + pd.Timedelta(hours=7)

print(f"\nFetched {len(df)} M15 bars from MT5. Latest bar: {df['time_wib'].iloc[-1]}")

target_times = [
    ("12:30 WIB (Awal Rally Biru)", "2026-11-04 12:30:00"),
    ("12:45 WIB (Tengah Rally Biru)", "2026-11-04 12:45:00"),
    ("13:00 WIB (Puncak Rally Biru)", "2026-11-04 13:00:00"),
    ("18:15 WIB (Trade #1 Loss)", "2026-11-04 18:15:00"),
    ("18:30 WIB (Antara Trade 1 & 2)", "2026-11-04 18:30:00"),
    ("19:00 WIB (Dumping Drop)", "2026-11-04 19:00:00"),
    ("19:15 WIB (Rebound Spike)", "2026-11-04 19:15:00"),
    ("19:30 WIB (Trade #2 Loss)", "2026-11-04 19:30:00"),
    ("19:45 WIB (Current Bar)", "2026-11-04 19:45:00"),
]

print("\n" + "="*115)
print(f"{'Momen / Candle':<32} | {'Model':<24} | {'BUY %':<8} | {'SELL %':<8} | {'HOLD %':<8} | {'Keputusan':<16}")
print("="*115)

from canonical_65_pipeline import CANONICAL_65
from pro_73_features import PRO_73_FEATS

for label, t_str in target_times:
    match = df[df['time_wib'] == t_str]
    if match.empty:
        continue
    idx = match.index[0]
    
    # We slice df up to idx to compute features causally
    df_slice = df.iloc[:idx+1].copy()
    f_slice = rmp.extract_real_macro_features(df_slice)
    
    for mname, (model_obj, mtype) in models.items():
        try:
            if mtype == "skripsi_65":
                cols = rmp.FEATS_SKRIPSI_65
                X = f_slice[cols].iloc[[-1]]
            elif mtype == "pro_73":
                cols = rmp.FEATS_PRO_73
                X = f_slice[cols].iloc[[-1]]
            elif mtype == "mono_pro":
                cols = PRO_73_FEATS
                for c in cols:
                    if c not in f_slice.columns:
                        f_slice[c] = 0.0
                X = f_slice[cols].iloc[[-1]]
            elif mtype == "master_65":
                cols = CANONICAL_65
                for c in cols:
                    if c not in f_slice.columns:
                        f_slice[c] = 0.0
                X = f_slice[cols].iloc[[-1]]
            
            probs = model_obj.predict_proba(X)[0]
            p_down = probs[0] * 100.0  # SELL
            p_hold = probs[1] * 100.0  # HOLD
            p_up   = probs[2] * 100.0  # BUY
            
            if p_up >= 54.5:
                dec = "BUY (CONFIRMED)"
            elif p_down >= 54.5:
                dec = "SELL (CONFIRMED)"
            else:
                dec = "STANDBY / HOLD"
            
            print(f"{label:<32} | {mname:<24} | {p_up:>6.1f}%  | {p_down:>6.1f}%  | {p_hold:>6.1f}%  | {dec:<16}")
        except Exception as e:
            print(f"{label:<32} | {mname:<24} | ERR: {e}")
    print("-" * 115)

mt5.shutdown()
