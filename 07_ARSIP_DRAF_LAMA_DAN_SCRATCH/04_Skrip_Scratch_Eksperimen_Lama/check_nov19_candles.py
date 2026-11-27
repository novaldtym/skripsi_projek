import MetaTrader5 as mt5
import pandas as pd
import numpy as np
import joblib, os, sys
from datetime import datetime

AUDIT_DIR = r"d:\SKRIPSI INFORMATIKA\02_AUDIT_EKSPERIMEN_REF27"
BASE_DIR  = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, AUDIT_DIR)
sys.path.insert(0, BASE_DIR)
import ref25_ref26_engine as eng

if not mt5.initialize():
    print("MT5 failed to initialize")
    sys.exit(1)

rates_m15 = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 1000)
rates_h1  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1, 0, 500)
rates_h4  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4, 0, 300)

to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
df_m15 = to_df(rates_m15)
df_h1 = to_df(rates_h1)
df_h4 = to_df(rates_h4)

# Look for DXY symbol
dxy_sym = None
for s in ["USDX", "DXY", "DX", "DOLLAR"]:
    if mt5.symbol_info(s):
        dxy_sym = s
        break

if dxy_sym:
    df_dxy = to_df(mt5.copy_rates_from_pos(dxy_sym, mt5.TIMEFRAME_M15, 0, 1000))
    df_dxy_h1 = to_df(mt5.copy_rates_from_pos(dxy_sym, mt5.TIMEFRAME_H1, 0, 500))
    df_dxy_h4 = to_df(mt5.copy_rates_from_pos(dxy_sym, mt5.TIMEFRAME_H4, 0, 300))
else:
    df_dxy = df_m15.copy()
    df_dxy_h1 = df_h1.copy()
    df_dxy_h4 = df_h4.copy()

mt5.shutdown()

print("M15 latest:", df_m15.index[-3:])

target_times = ["2026-11-19 09:00:00", "2026-11-19 09:15:00", "2026-11-19 09:30:00", "2026-11-19 11:45:00", "2026-11-19 12:00:00"]
for t in target_times:
    if pd.Timestamp(t) in df_m15.index:
        row = df_m15.loc[t]
        print(f"Candle {t}: Open={row['open']:.2f}, High={row['high']:.2f}, Low={row['low']:.2f}, Close={row['close']:.2f}")

# Extract features
b_all, fcols, zb_all, zs_all, atr_all = eng.extract_ref27_ref28_features(
    df_m15, df_h1=df_h1, df_h4=df_h4,
    df_dxy=df_dxy, df_dxy_h1=df_dxy_h1, df_dxy_h4=df_dxy_h4
)

m27 = joblib.load(os.path.join(BASE_DIR, "model_m15_skripsi_v27.pkl"))

# Check features and probabilities at 09:00 (which closed at 09:15) and 09:15 (closed at 09:30)
for t in ["2026-11-19 09:00:00", "2026-11-19 09:15:00", "2026-11-19 11:45:00"]:
    if pd.Timestamp(t) in b_all.index:
        idx = b_all.index.get_loc(pd.Timestamp(t))
        feat_vec = b_all.loc[pd.Timestamp(t), m27.feature_cols].values.reshape(1, -1).astype(float)
        probs = m27.predict_proba(feat_vec)[0]
        p_noise, p_buy, p_sell = probs[0], probs[1], probs[2]
        print(f"\n=== CANDLE CLOSE FOR {t} (Signal at {pd.Timestamp(t) + pd.Timedelta(minutes=15)}) ===")
        print(f"Probabilities: P(Noise)={p_noise:.4f}, P(Buy)={p_buy:.4f}, P(Sell)={p_sell:.4f}")
        print(f"Margin |P(Buy)-P(Sell)| = {abs(p_buy - p_sell):.4f}")
        print(f"GK_Vol_Ratio = {b_all.loc[pd.Timestamp(t), 'GK_Vol_Ratio']:.4f}")
        
        # Print slope and key geometric features
        slope_cols = [c for c in m27.feature_cols if any(k in c.lower() for k in ['slope', 'slant', 'channel', 'trend', 'rsi', 'dist'])]
        print("Selected Features:")
        for sc in slope_cols:
            val = b_all.loc[pd.Timestamp(t), sc]
            print(f"  {sc}: {val:.4f}")
