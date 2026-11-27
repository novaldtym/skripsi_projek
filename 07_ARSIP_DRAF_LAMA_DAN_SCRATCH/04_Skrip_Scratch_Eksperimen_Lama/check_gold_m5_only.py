"""
Uji cepat Part 2 saja: Tambahan fitur M5 Micro-Flow di dalam candle M15 XAUUSD (2025-2026)
"""
import os, sys, time, warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE)
import numpy as np, pandas as pd, MetaTrader5 as mt5
from lightgbm import LGBMClassifier
import real_macro_pipeline as rmp

t0 = time.time()
assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")

# Cek jumlah M5 bar yg tersedia pada MT5
for n_try in [90000, 60000, 45000, 30000]:
    r_x5 = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M5, 0, n_try)
    if r_x5 is not None and len(r_x5) > 0:
        print(f"Loaded XAUUSD M5 bars: {len(r_x5)}")
        break
r_x5 = to_df(r_x5)
r_x15 = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 50000))
r_xh1 = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1,  0, 15000))
r_xh4 = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4,  0, 5000))
dxy_m15 = to_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 52000))
mt5.shutdown()

r_x15 = r_x15[r_x15.index <= r_x15.index[-2]]
r_x15 = r_x15[r_x15.index >= max(r_x15.index[0], dxy_m15.index[0], r_x5.index[0])]
print(f"Matched XAUUSD M15 span with M5: {r_x15.index[0]} .. {r_x15.index[-1]} ({len(r_x15)} M15 bars)")

dxy_x = pd.merge_asof(pd.DataFrame({"time": r_x15.index}).sort_values("time"),
                      dxy_m15.rename_axis("dt").reset_index().sort_values("dt"),
                      left_on="time", right_on="dt", direction="backward").set_index("time")[["open","high","low","close","tick_volume"]]
f_xau = rmp.extract_real_macro_features(r_x15, df_h1=r_xh1, df_h4=r_xh4, df_dxy=dxy_x).copy()

r_x5["m15_bucket"] = r_x5.index.floor("15min")
r_x5["m5_body"] = r_x5["close"] - r_x5["open"]
r_x5["m5_rng"]  = np.maximum(r_x5["high"] - r_x5["low"], 1e-6)
r_x5["m5_low_wick_pct"] = (np.minimum(r_x5["open"], r_x5["close"]) - r_x5["low"]) / r_x5["m5_rng"]
r_x5["m5_up_wick_pct"]  = (r_x5["high"] - np.maximum(r_x5["open"], r_x5["close"])) / r_x5["m5_rng"]
r_x5["m5_slot"] = ((r_x5.index.minute % 15) // 5)
grp = r_x5.groupby("m15_bucket")
m5_last_push = r_x5[r_x5["m5_slot"] == 2].groupby("m15_bucket")["m5_body"].last()
m5_first_push = r_x5[r_x5["m5_slot"] == 0].groupby("m15_bucket")["m5_body"].first()
f_xau["M5_Accel_LateMinusEarly"] = (m5_last_push - m5_first_push).reindex(f_xau.index).fillna(0.0) / np.maximum(f_xau["ATR_Pct"] * f_xau["close"], 1e-6)
f_xau["M5_Bull_Rejection_Max"] = grp["m5_low_wick_pct"].max().reindex(f_xau.index).fillna(0.0)
f_xau["M5_Bear_Rejection_Max"] = grp["m5_up_wick_pct"].max().reindex(f_xau.index).fillna(0.0)
f_xau["M5_Vol_Skew_Late"] = (r_x5[r_x5["m5_slot"]==2].groupby("m15_bucket")["tick_volume"].last() / np.maximum(grp["tick_volume"].mean(), 1.0)).reindex(f_xau.index).fillna(1.0)
M5_COLS = ["M5_Accel_LateMinusEarly", "M5_Bull_Rejection_Max", "M5_Bear_Rejection_Max", "M5_Vol_Skew_Late"]

BASE_COLS = [c for c in rmp.FEATS_PRO_79 if c in f_xau.columns and c != "ATR_14"]
for col in BASE_COLS + M5_COLS:
    f_xau[col] = f_xau[col].replace([np.inf, -np.inf], np.nan).fillna(0.0)

c_x = f_xau["close"].values; h_x = f_xau["high"].values; l_x = f_xau["low"].values
atr_x = np.maximum(f_xau["ATR_Pct"].values * c_x, 1e-6)
sw_lo8 = pd.Series(l_x).rolling(8, min_periods=1).min().values; sw_hi8 = pd.Series(h_x).rolling(8, min_periods=1).max().values
sl_b = np.clip((c_x - sw_lo8) + 0.30 * atr_x, 0.8 * atr_x, 2.2 * atr_x)
sl_s = np.clip((sw_hi8 - c_x) + 0.30 * atr_x, 0.8 * atr_x, 2.2 * atr_x)
tp_b = np.maximum(sl_b * 1.5, atr_x); tp_s = np.maximum(sl_s * 1.5, atr_x)

y3_x = np.zeros(len(f_xau), dtype=int)
for i in range(len(f_xau) - 48):
    c0 = c_x[i]; bh = 0; bk = 999; sh = 0; sk = 999
    for k in range(1, 49):
        if l_x[i+k] <= c0 - sl_b[i]: bh = -1; bk = k; break
        if h_x[i+k] >= c0 + tp_b[i]: bh =  1; bk = k; break
    for k in range(1, 49):
        if h_x[i+k] >= c0 + sl_s[i]: sh = -1; sk = k; break
        if l_x[i+k] <= c0 - tp_s[i]: sh =  1; sk = k; break
    if bh == 1 and sh != 1: y3_x[i] = 1
    elif sh == 1 and bh != 1: y3_x[i] = 2
    elif bh == 1 and sh == 1: y3_x[i] = 1 if bk < sk else 2

P_M3 = dict(objective="multiclass", num_class=3, n_estimators=240, learning_rate=0.025, max_depth=4, num_leaves=15,
            min_child_samples=80, subsample=0.8, subsample_freq=1, colsample_bytree=0.7,
            reg_alpha=2.5, reg_lambda=6.0, n_jobs=-1, verbose=-1, random_state=42)

oo_x = len(f_xau) - 5000
for tag, fcols in [("Baseline Tanpa M5", BASE_COLS), ("Plus M5 Micro-Flow", BASE_COLS + M5_COLS)]:
    cuts = [int(oo_x * r) for r in (0.55, 0.77)] + [oo_x]
    wfa_usd = []; oos_net = 0.0; oos_wr = 0.0; oos_tr = 0; oos_pf = 0.0
    for fi, ci in enumerate(cuts):
        ei = cuts[fi + 1] if fi + 1 < len(cuts) else len(f_xau)
        clf = LGBMClassifier(**P_M3).fit(f_xau[fcols].iloc[:ci - 48].values, y3_x[:ci - 48])
        pm = clf.predict_proba(f_xau[fcols].iloc[ci:ei].values)
        gap = pm[:, 1] - pm[:, 2]
        sig = np.where(gap >= 0.08, 1, np.where(gap <= -0.08, -1, 0))
        pnls = []; idx_i = 0; nc = ei - ci
        cs, hs, ls, tbs, sbs, tss, sss = c_x[ci:ei], h_x[ci:ei], l_x[ci:ei], tp_b[ci:ei], sl_b[ci:ei], tp_s[ci:ei], sl_s[ci:ei]
        while idx_i < nc - 1:
            s = sig[idx_i]
            if s == 0: idx_i += 1; continue
            en = cs[idx_i]; td = tbs[idx_i] if s == 1 else tss[idx_i]; sd = sbs[idx_i] if s == 1 else sss[idx_i]
            end = min(nc - 1, idx_i + 48); ex = end; rp = (cs[end] - en) if s == 1 else (en - cs[end])
            for j in range(idx_i + 1, end + 1):
                if s == 1:
                    if ls[j] <= en - sd: rp = -sd; ex = j; break
                    if hs[j] >= en + td: rp =  td; ex = j; break
                else:
                    if hs[j] >= en + sd: rp = -sd; ex = j; break
                    if ls[j] <= en - td: rp =  td; ex = j; break
            pnls.append(rp - 0.35); idx_i = ex + 1
        a = np.array(pnls) if pnls else np.array([0.0])
        wfa_usd.append(round(float(a.sum()), 1))
        if fi == len(cuts) - 1:
            oos_net = float(a.sum()); oos_tr = len(a); oos_wr = float((a > 0).mean()) * 100.0 if len(a) else 0.0
            gw = float(a[a > 0].sum()); gl = float(-a[a <= 0].sum())
            oos_pf = gw / gl if gl > 1e-9 else 99.0
    print(f"  [{tag:20s}] WFA_USD={wfa_usd} (Sum=${sum(wfa_usd):+.1f}) | OOS={oos_tr}tr WR={oos_wr:.1f}% PF={oos_pf:.2f} Net=${oos_net:+.2f}")

print(f"\nCompleted in {time.time()-t0:.1f}s.")

