import os, sys, joblib, warnings
BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
os.chdir(BASE_DIR)
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
import ref25_ref26_engine as eng

m_pro = joblib.load("model_m15_pro_v27.pkl")
m_sk  = joblib.load("model_m15_skripsi_v27.pkl")
m_oos = joblib.load(r"02_AUDIT_EKSPERIMEN_REF27\model_m15_skripsi_v27_oos_eval.pkl")

print("1. Cek kesamaan booster PRO-V27 vs SKRIPSI-V27 vs OOS-EVAL:")
print("   PRO metadata end:", m_pro.metadata.get("dataset", {}))
print("   OOS-EVAL model_id:", getattr(m_oos, "model_id", None), "type:", type(m_oos))

# Ambil data terbaru dari MT5 sampai hari ini (25 Nov 2026)
assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
df_m15_raw = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 12000))
df_h1_raw  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1,  0, 6000))
df_h4_raw  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4,  0, 2000))
df_dxy_m15 = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_M15, 0, 12000))
df_dxy_h1  = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_H1,  0, 6000))
df_dxy_h4  = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_H4,  0, 2000))
mt5.shutdown()

df_m15 = df_m15_raw[df_m15_raw.index <= df_m15_raw.index[-2]].copy()
df_m15 = df_m15[df_m15.index >= max(df_m15.index[0], df_dxy_m15.index[0])]
dxy_al = pd.merge_asof(
    pd.DataFrame({"time": df_m15.index}).sort_values("time"),
    df_dxy_m15.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

b, fcols, zb, zs, atr_u = eng.extract_ref27_ref28_features(
    df_m15, df_h1=df_h1_raw, df_h4=df_h4_raw,
    df_dxy=dxy_al, df_dxy_h1=df_dxy_h1, df_dxy_h4=df_dxy_h4
)

def eval_slice(model, df_sub, zb_sub, zs_sub, atr_sub, label, mg=0.07, gk=0.00, rr=2.2):
    X = df_sub[fcols].values.astype(float)
    probs = model.predict_proba(X)
    pb, ps = probs[:, 1], probs[:, 2]
    gkv = df_sub["GK_Vol_Ratio"].values.astype(float)
    c = df_sub["close"].values.astype(float)
    h = df_sub["high"].values.astype(float)
    l = df_sub["low"].values.astype(float)
    
    sig = np.where((pb - ps >= mg) & (gkv >= gk), 1,
          np.where((ps - pb >= mg) & (gkv >= gk), -1, 0))
    trades = []
    i = 0
    n = len(c)
    while i < n - 1:
        s = int(sig[i])
        if s == 0:
            i += 1; continue
        en = c[i]
        sd = float(zb_sub[i]) if s == 1 else float(zs_sub[i])
        td = max(sd * rr, float(atr_sub[i]))
        ex = min(i + 48, n - 1)
        rp = (c[ex] - en) if s == 1 else (en - c[ex])
        for j in range(i + 1, min(i + 49, n)):
            if s == 1:
                if l[j] <= en - sd: rp = -sd; ex = j; break
                if h[j] >= en + td: rp =  td; ex = j; break
            else:
                if h[j] >= en + sd: rp = -sd; ex = j; break
                if l[j] <= en - td: rp =  td; ex = j; break
        trades.append(rp - 0.35)
        i = ex + 1
    arr = np.array(trades, dtype=float)
    if len(arr) == 0:
        print(f"  {label}: 0 trades")
        return
    w = int((arr > 0).sum()); lo = int((arr <= 0).sum())
    gw = float(arr[arr > 0].sum()); gl = float(-arr[arr <= 0].sum())
    eq = np.cumsum(arr); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    dd = float(np.max(np.maximum(0.0, pk - eq)))
    print(f"  {label:45s}: {len(arr):3d} tr | {w:3d}W/{lo:3d}L | WR {w/len(arr)*100:5.2f}% | PnL ${arr.sum():+8.2f} | AvgW ${arr[arr>0].mean() if w>0 else 0:5.2f} | AvgL ${-arr[arr<=0].mean() if lo>0 else 0:5.2f} | PF {gw/max(gl,1e-9):4.2f} | DD ${dd:6.2f}")

# Split 1: Periode IN-SAMPLE model_m15_pro_v27 (2026-09-06 s/d 2026-11-20 11:00)
m1 = (b.index >= "2026-09-06 23:45:00") & (b.index <= "2026-11-20 11:00:00")
# Split 2: Periode MURNI BELUM PERNAH DILIHAT (setelah 2026-11-20 11:00 s/d 2026-11-25)
m2 = (b.index > "2026-11-20 11:00:00")

print(f"\n2. Periode 2026-09-06 .. 2026-11-20 11:00 ({m1.sum()} bar):")
eval_slice(m_pro, b[m1], zb[m1], zs[m1], atr_u[m1], "PRO-V27 (Terlatih s/d 20 Nov -> IN-SAMPLE!)")
eval_slice(m_oos, b[m1], zb[m1], zs[m1], atr_u[m1], "OOS-EVAL (Terlatih <6 Sep -> TRUE OOS!)")

print(f"\n3. Periode MURNI UNSEEN (2026-11-20 11:00 .. sekarang, {m2.sum()} bar):")
eval_slice(m_pro, b[m2], zb[m2], zs[m2], atr_u[m2], "PRO-V27 (TRUE UNSEEN 20-25 Nov)")
eval_slice(m_oos, b[m2], zb[m2], zs[m2], atr_u[m2], "OOS-EVAL (TRUE UNSEEN 20-25 Nov)")
