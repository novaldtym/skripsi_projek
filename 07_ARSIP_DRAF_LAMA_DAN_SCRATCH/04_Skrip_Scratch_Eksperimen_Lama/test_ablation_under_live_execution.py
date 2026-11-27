# -*- coding: utf-8 -*-
"""
Uji Coba Komparasi Model Ablasi (36F Judul vs 61F Internal vs 97F Penuh)
di Bawah Metode Eksekusi Live Skripsi (Margin 0.08, GK 0.70, RR 2.0)
dan Metode Eksekusi Live PRO (Margin 0.07, GK 0.00, RR 2.2)
pada 5.000 Candle OOS
"""
import os, sys, time, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
import ref25_ref26_engine as eng

print("[1/4] Mengambil data dari MT5...")
assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
df_m15_raw = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 80000))
df_h1_raw  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1,  0, 48000))
df_h4_raw  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4,  0, 15000))
df_dxy_m15 = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_M15, 0, 80000))
df_dxy_h1  = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_H1,  0, 48000))
df_dxy_h4  = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_H4,  0, 15000))
mt5.shutdown()

df_m15 = df_m15_raw[df_m15_raw.index <= df_m15_raw.index[-2]].copy()
df_m15 = df_m15[df_m15.index >= max(df_m15.index[0], df_dxy_m15.index[0])]
dxy_al = pd.merge_asof(
    pd.DataFrame({"time": df_m15.index}).sort_values("time"),
    df_dxy_m15.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

print("[2/4] Ekstraksi 97 Fitur Multidomain...")
b_all, fcols, zb_all, zs_all, atr_all = eng.extract_ref27_ref28_features(
    df_m15, df_h1=df_h1_raw, df_h4=df_h4_raw,
    df_dxy=dxy_al, df_dxy_h1=df_dxy_h1, df_dxy_h4=df_dxy_h4
)
mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
b = b_all.iloc[mid24_i:].copy()
zb = zb_all[mid24_i:].copy()
zs = zs_all[mid24_i:].copy()
atr_u = atr_all[mid24_i:].copy()

n_total = len(b)
oo_i = n_total - 5000
tr_oos = np.arange(0, oo_i - 96)
te_oos = np.arange(oo_i, n_total)
df_oos = b.iloc[te_oos]
cl_all = b["close"].values.astype(float)
hi_all = b["high"].values.astype(float)
lo_all = b["low"].values.astype(float)
gk_all = b["GK_Vol_Ratio"].values
gk_oos = gk_all[te_oos]

# Labeling Ground Truth (H=48, RR 2.0)
H_MAX = 48
tb_20 = np.maximum(zb * 2.0, 1.0 * atr_u)
ts_20 = np.maximum(zs * 2.0, 1.0 * atr_u)
y3 = np.zeros(n_total, dtype=int)
for i in range(n_total - H_MAX):
    c0 = cl_all[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
    for k in range(1, H_MAX + 1):
        if lo_all[i + k] <= c0 - zb[i]: bh = -1; bk = k; break
        if hi_all[i + k] >= c0 + tb_20[i]: bh =  1; bk = k; break
    for k in range(1, H_MAX + 1):
        if hi_all[i + k] >= c0 + zs[i]: sh = -1; sk = k; break
        if lo_all[i + k] <= c0 - ts_20[i]: sh =  1; sk = k; break
    if bh == 1 and sh != 1: y3[i] = 1
    elif sh == 1 and bh != 1: y3[i] = 2
    elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2

# Pembagian Fitur
feats_title_36 = [c for c in fcols if any(k in c for k in ["DXY_", "XAU_DXY", "H1_", "H4_", "MTF_", "HTF_", "Weekly_", "24H_", "Dist_PDH", "Dist_PDL", "Macro_", "Hour_", "Day_", "VWAP_Session", "Dist_Asia_"])]
feats_internal_61 = [c for c in fcols if c not in set(feats_title_36)]

print(f"Total Fitur: {len(fcols)}")
print(f"Fitur Judul (36F): {len(feats_title_36)}")
print(f"Fitur Internal (61F): {len(feats_internal_61)}")

def run_trades_sim(df_s, sig, tp_v, sl_v):
    c_ = df_s["close"].values; h_ = df_s["high"].values; l_ = df_s["low"].values
    raw = []; bars = []
    i = 0; n = len(c_)
    while i < n - 1:
        s = int(sig[i])
        if s == 0: i += 1; continue
        en = c_[i]; td = float(tp_v[i]); sd = float(sl_v[i])
        ex = n - 1; rp = (c_[-1] - en) if s == 1 else (en - c_[-1])
        for j in range(i + 1, n):
            if s == 1:
                if l_[j] <= en - sd: rp = -sd; ex = j; break
                if h_[j] >= en + td: rp =  td; ex = j; break
            else:
                if h_[j] >= en + sd: rp = -sd; ex = j; break
                if l_[j] <= en - td: rp =  td; ex = j; break
        raw.append(rp); bars.append(i)
        i = ex + 1
    return np.array(raw, dtype=float), np.array(bars, dtype=int)

def summ(raw, friction=0.35):
    if len(raw) == 0:
        return dict(trades=0, win=0, loss=0, wr=0.0, pnl=0.0, pf=0.0, dd=0.0)
    a = raw - friction; eq = np.cumsum(a); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    w = int((a > 0).sum()); l = int((a <= 0).sum())
    ws = float(a[a > 0].sum()); ls = float(-a[a <= 0].sum())
    return dict(trades=int(len(a)), win=w, loss=l, wr=round(100.0 * w / len(a), 2), pnl=round(float(a.sum()), 2),
                pf=round(ws / ls if ls > 1e-9 else 99.0, 2), dd=round(float(np.max(np.maximum(0.0, pk - eq))), 2))

P_LGBM_M = dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025,
                max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1,
                colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)

print("\n[3/4] Melatih 3 Model (36F Judul, 61F Internal, 97F Penuh)...")
X_all = b[fcols].values.astype(float)
X_title = b[feats_title_36].values.astype(float)
X_internal = b[feats_internal_61].values.astype(float)

m_97 = LGBMClassifier(**P_LGBM_M).fit(X_all[tr_oos], y3[tr_oos])
p_97 = m_97.predict_proba(X_all[te_oos])

m_title = LGBMClassifier(**P_LGBM_M).fit(X_title[tr_oos], y3[tr_oos])
p_title = m_title.predict_proba(X_title[te_oos])

m_internal = LGBMClassifier(**P_LGBM_M).fit(X_internal[tr_oos], y3[tr_oos])
p_internal = m_internal.predict_proba(X_internal[te_oos])

# Target TP/SL untuk Skripsi (RR 2.0) dan PRO (RR 2.2)
tp_skripsi_oos = np.where(1, np.maximum(zb[te_oos] * 2.0, 1.0 * atr_u[te_oos]), np.maximum(zs[te_oos] * 2.0, 1.0 * atr_u[te_oos]))
sl_skripsi_oos = np.where(1, zb[te_oos], zs[te_oos])

tp_pro_oos = np.where(1, np.maximum(zb[te_oos] * 2.2, 1.0 * atr_u[te_oos]), np.maximum(zs[te_oos] * 2.2, 1.0 * atr_u[te_oos]))
sl_pro_oos = np.where(1, zb[te_oos], zs[te_oos])

print("\n[4/4] Evaluasi di Bawah Metode Eksekusi Live...")

models = [
    ("Model 36 Fitur Judul (DXY + MTF + Makro)", p_title),
    ("Model 61 Fitur Internal (SMC + Geom + Vol)", p_internal),
    ("Model Penuh 97 Fitur (Sistem Skripsi Lengkap)", p_97)
]

print("\n" + "="*80)
print("HASIL EVALUASI DENGAN METODE EKSEKUSI SKRIPSI LIVE (Margin >= 0.08, GK >= 0.70, RR 1:2.0)")
print("="*80)
for name, prob in models:
    sig = np.where((prob[:, 1] - prob[:, 2] >= 0.08) & (gk_oos >= 0.70), 1,
          np.where((prob[:, 2] - prob[:, 1] >= 0.08) & (gk_oos >= 0.70), -1, 0))
    raw, _ = run_trades_sim(df_oos, sig, tp_skripsi_oos, sl_skripsi_oos)
    res = summ(raw, 0.35)
    print(f"{name:45} | Trades: {res['trades']:3} ({res['win']}W/{res['loss']}L) | WR: {res['wr']:5.1f}% | Net PnL: +${res['pnl']:7.2f} USD | PF: {res['pf']:4.2f} | Max DD: ${res['dd']:6.2f}")

print("\n" + "="*80)
print("HASIL EVALUASI DENGAN METODE EKSEKUSI PRO LIVE (Margin >= 0.07, GK >= 0.00, RR 1:2.2)")
print("="*80)
for name, prob in models:
    sig = np.where(prob[:, 1] - prob[:, 2] >= 0.07, 1,
          np.where(prob[:, 2] - prob[:, 1] >= 0.07, -1, 0))
    raw, _ = run_trades_sim(df_oos, sig, tp_pro_oos, sl_pro_oos)
    res = summ(raw, 0.35)
    print(f"{name:45} | Trades: {res['trades']:3} ({res['win']}W/{res['loss']}L) | WR: {res['wr']:5.1f}% | Net PnL: +${res['pnl']:7.2f} USD | PF: {res['pf']:4.2f} | Max DD: ${res['dd']:6.2f}")
print("="*80)
