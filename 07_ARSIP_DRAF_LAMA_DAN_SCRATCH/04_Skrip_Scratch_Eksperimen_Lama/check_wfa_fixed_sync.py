"""
Cek cepat 4-Fold WFA untuk target tetap tersinkronisasi (TP 15/12, 18/14, 20/15) pada Mid_2024 & 3Year_2023.
"""
import os, sys, time, warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE); sys.path.insert(0, os.path.join(BASE, "scratch"))

import numpy as np, pandas as pd, MetaTrader5 as mt5
from lightgbm import LGBMClassifier
import real_macro_pipeline as rmp, pov_and_dl_module as pdl

t0 = time.time()
assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
sym = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
df_m15 = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 80000))
df_h1  = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1, 0, 45000))
df_h4  = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4, 0, 13000))
df_dxy = to_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 80000))
mt5.shutdown()

oos_ts = df_m15.index[-5000]
df_m15 = df_m15[df_m15.index <= df_m15.index[-2]].copy()
df_m15 = df_m15[df_m15.index >= max(df_m15.index[0], df_dxy.index[0])]
dxy_al = pd.merge_asof(pd.DataFrame({"time": df_m15.index}).sort_values("time"),
                       df_dxy.rename_axis("dt").reset_index().sort_values("dt"),
                       left_on="time", right_on="dt", direction="backward").set_index("time")[["open","high","low","close","tick_volume"]]

base = rmp.extract_real_macro_features(df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=dxy_al).copy()
c = base["close"].astype(float); o = base["open"].astype(float); h = base["high"].astype(float); l = base["low"].astype(float)
v = np.maximum(base["tick_volume"].astype(float), 1.0); idx = base.index
atr_val = np.maximum(base["ATR_Pct"].astype(float) * c, 1e-6)
r1 = np.log(np.maximum(c / c.shift(1).fillna(c), 1e-6)); r4 = np.log(np.maximum(c / c.shift(4).fillna(c), 1e-6))
base["VarRatio_4_16"] = np.clip(r4.rolling(64, min_periods=16).var().fillna(4e-8) / (4.0 * np.maximum(r1.rolling(64, min_periods=16).var().fillna(1e-8), 1e-11)), 0.1, 4.0)
log_hl = np.log(np.maximum(h / np.maximum(l, 1e-6), 1.0 + 1e-9)); log_co = np.log(np.maximum(c / np.maximum(o, 1e-6), 1e-6))
gk_bar = np.maximum(0.5 * (log_hl ** 2) - (2.0 * np.log(2.0) - 1.0) * (log_co ** 2), 1e-12)
base["GK_Vol_Ratio"] = np.clip(np.sqrt(gk_bar.rolling(16, min_periods=4).mean().fillna(gk_bar)) / (np.sqrt(gk_bar.rolling(96, min_periods=16).mean().fillna(gk_bar)) + 1e-9), 0.1, 6.0)
base["MTF_Trend_Align"] = np.clip(base["H1_Trend_Strength"] * base["Trend_H4_Bull"], -6.0, 6.0)
tp_p = (h + l + c) / 3.0
vwap = pd.Series(tp_p * v, index=idx).groupby(idx.date).cumsum() / np.maximum(pd.Series(v, index=idx).groupby(idx.date).cumsum(), 1e-6)
base["VWAP_Session_Z"] = np.clip((c - vwap) / atr_val, -8.0, 8.0)
abs_chg1 = c.diff().abs().fillna(0.0)
base["Kaufman_ER_12"] = np.clip((c - c.shift(12).fillna(c)).abs() / (abs_chg1.rolling(12, min_periods=2).sum() + 1e-9), 0.0, 1.0)
base = pdl.add_human_trader_pov_features(base)
base["DXY_XAU_BetaDiverg"] = np.clip((base["XAU_Return_1"] + base["DXY_Return_1"]) * 100.0, -3.0, 3.0) if "DXY_Return_1" in base.columns else 0.0
JUNK_7 = {"Session_Asia", "ATR_14", "Macro_Post_Event_Decay", "Struct_Trend_Score", "H1_EMA50_Slope", "BB_Bandwidth", "Overextension_EMA9", "BB_Pos"}
FEATS = [col for col in list(dict.fromkeys(
    [col for col in rmp.FEATS_SKRIPSI_65 if col not in JUNK_7] + ["VarRatio_4_16", "GK_Vol_Ratio", "MTF_Trend_Align", "VWAP_Session_Z", "Kaufman_ER_12"] +
    list(rmp.PRO_INSTITUTIONAL_8) + pdl.POV_EXTRA_COLS + ["ATR_Pct", "DXY_XAU_BetaDiverg", "Dist_Projected_Upper", "Dist_Projected_Lower", "Slanted_Position"]
)) if col in base.columns]
for col in FEATS:
    base[col] = base[col].replace([np.inf, -np.inf], np.nan).fillna(0.0)

oo_i = base.index.get_indexer([oos_ts], method="bfill")[0]
X_all = base[FEATS].values.astype(float)
cl = base["close"].values.astype(float); hi = base["high"].values.astype(float); lo = base["low"].values.astype(float)

def mk_y(tp, sl, hz):
    n = len(cl); y = np.zeros(n, dtype=int)
    for i in range(n - hz):
        c0 = cl[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
        for k in range(1, hz + 1):
            if lo[i + k] <= c0 - sl: bh = -1; bk = k; break
            if hi[i + k] >= c0 + tp: bh =  1; bk = k; break
        for k in range(1, hz + 1):
            if hi[i + k] >= c0 + sl: sh = -1; sk = k; break
            if lo[i + k] <= c0 - tp: sh =  1; sk = k; break
        if bh == 1 and sh != 1: y[i] = 1
        elif sh == 1 and bh != 1: y[i] = 2
        elif bh == 1 and sh == 1: y[i] = 1 if bk < sk else (2 if sk < bk else 0)
    return y

def ev_sim(si, ei, sig, tp, sl, hz):
    c_ = cl[si:ei]; h_ = hi[si:ei]; l_ = lo[si:ei]
    pnls = []; i = 0; n = len(c_)
    while i < n - 1:
        s = sig[i]
        if s == 0: i += 1; continue
        en = c_[i]; end = min(n - 1, i + hz); ex = end; rp = (c_[end] - en) if s == 1 else (en - c_[end])
        for j in range(i + 1, end + 1):
            if s == 1:
                if l_[j] <= en - sl: rp = -sl; ex = j; break
                if h_[j] >= en + tp: rp =  tp; ex = j; break
            else:
                if h_[j] >= en + sl: rp = -sl; ex = j; break
                if l_[j] <= en - tp: rp =  tp; ex = j; break
        pnls.append(rp - 0.35); i = ex + 1
    return float(sum(pnls)), len(pnls)

P_M3 = dict(objective="multiclass", num_class=3, n_estimators=240, learning_rate=0.025,
            max_depth=4, num_leaves=15, min_child_samples=80, subsample=0.8, subsample_freq=1,
            colsample_bytree=0.65, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.03,
            n_jobs=-1, verbose=-1, random_state=42)

mid24_i = base.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
for tp, sl, hz in [(15.0, 12.0, 48), (18.0, 14.0, 64), (20.0, 15.0, 96)]:
    y_all = mk_y(tp, sl, hz)
    for wname, st_i in [("Mid_2024", mid24_i), ("3Year_2023", 0)]:
        ns = oo_i - st_i
        cuts = [st_i + int(ns * r) for r in (0.45, 0.62, 0.79)] + [oo_i]
        f_pnls, f_trs = [], []
        for fi, ci in enumerate(cuts):
            ei = cuts[fi + 1] if fi + 1 < len(cuts) else len(base)
            clf = LGBMClassifier(**P_M3).fit(X_all[st_i:ci - hz - 20], y_all[st_i:ci - hz - 20])
            p = clf.predict_proba(X_all[ci:ei])
            gap = p[:, 1] - p[:, 2]
            th = 0.08 if np.sum(np.abs(gap) >= 0.08) >= 20 else 0.05
            sig = np.where(gap >= th, 1, np.where(gap <= -th, -1, 0))
            pnl, tr = ev_sim(ci, ei, sig, tp, sl, hz)
            f_pnls.append(round(pnl, 1)); f_trs.append(tr)
        pos = sum(x > 0 for x in f_pnls)
        print(f"WFA [{wname:10s}] TP=${tp:.0f} SL=${sl:.0f} H={hz:2d}: {pos}/4+ {f_pnls} | Tr={sum(f_trs)} | Agg=${sum(f_pnls):+.2f}")

print(f"Done in {time.time()-t0:.1f}s")

