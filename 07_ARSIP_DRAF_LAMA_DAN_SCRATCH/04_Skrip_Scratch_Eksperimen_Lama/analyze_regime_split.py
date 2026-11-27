import os, sys, warnings
BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
os.chdir(BASE_DIR)

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
import joblib
import ref25_ref26_engine as eng

m_pro = joblib.load("model_m15_pro_v27.pkl")

assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
df_m15_raw = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 45000))
df_h1_raw  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1,  0, 25000))
df_h4_raw  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4,  0, 10000))
df_dxy_m15 = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_M15, 0, 45000))
df_dxy_h1  = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_H1,  0, 25000))
df_dxy_h4  = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_H4,  0, 10000))
mt5.shutdown()

df_m15 = df_m15_raw[df_m15_raw.index <= df_m15_raw.index[-2]].copy()
df_m15 = df_m15[df_m15.index >= max(df_m15.index[0], df_dxy_m15.index[0])]
dxy_al = pd.merge_asof(
    pd.DataFrame({"time": df_m15.index}).sort_values("time"),
    df_dxy_m15.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

b_all, fcols, zb_all, zs_all, atr_all = eng.extract_ref27_ref28_features(
    df_m15, df_h1=df_h1_raw, df_h4=df_h4_raw,
    df_dxy=dxy_al, df_dxy_h1=df_dxy_h1, df_dxy_h4=df_dxy_h4
)

mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
b = b_all.iloc[mid24_i:].copy()
zb = zb_all[mid24_i:].copy()
zs = zs_all[mid24_i:].copy()

n_total = len(b)
oo_i = n_total - 5000
te_oos = np.arange(oo_i, n_total)
cl_all = b["close"].values.astype(float)
hi_all = b["high"].values.astype(float)
lo_all = b["low"].values.astype(float)

df_oos = b.iloc[te_oos]
X_te = df_oos[fcols].values
probs_te = m_pro.predict_proba(X_te)
p_buy_te = probs_te[:, 1]
p_sell_te = probs_te[:, 2]

# Cek distribusi regime
H_MAX = 48
i = 0
last_loss_side = None
last_loss_idx = -9999

trades_trend = 0
trades_sideways = 0

while i < len(te_oos) - H_MAX:
    idx_global = te_oos[i]
    pb = p_buy_te[i]
    ps = p_sell_te[i]
    margin = abs(pb - ps)
    
    s = 1 if (pb - ps) >= 0.07 else (-1 if (ps - pb) >= 0.07 else 0)
    if s != 0:
        if last_loss_side == s and (i - last_loss_idx < 14):
            i += 1
            continue
        recent_range = np.max(hi_all[idx_global-16:idx_global]) - np.min(lo_all[idx_global-16:idx_global])
        is_expanding_trend = (recent_range >= 18.0) and (margin >= 0.12)
        if is_expanding_trend:
            trades_trend += 1
        else:
            trades_sideways += 1
        i += 1
    else:
        i += 1

print(f"Total Trade Terdeteksi: {trades_trend + trades_sideways}")
print(f"Trade Masuk Tren: {trades_trend} ({trades_trend/(trades_trend+trades_sideways)*100:.1f}%)")
print(f"Trade Masuk Sideways: {trades_sideways} ({trades_sideways/(trades_trend+trades_sideways)*100:.1f}%)")
