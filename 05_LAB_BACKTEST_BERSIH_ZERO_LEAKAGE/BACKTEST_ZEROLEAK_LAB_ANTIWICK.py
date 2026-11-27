import os, sys, warnings
BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
os.chdir(BASE_DIR)
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
import ref25_ref26_engine as eng

assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
df_m15_raw = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 60000))
df_h1_raw  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1,  0, 30000))
df_h4_raw  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4,  0, 10000))
df_dxy_m15 = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_M15, 0, 60000))
df_dxy_h1  = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_H1,  0, 30000))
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
atr_u = atr_all[mid24_i:].copy()

oos_start_idx = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
unseen_start_idx = b.index.get_indexer([pd.Timestamp("2026-11-20 11:15:00")], method="bfill")[0]
nov18_idx = b.index.get_indexer([pd.Timestamp("2026-11-17 17:00:00")], method="bfill")[0]

H_MAX = 48
tr_idx = np.arange(0, oos_start_idx - 96)
oos_idx = np.arange(oos_start_idx, oos_start_idx + 5000)
live_idx = np.arange(unseen_start_idx, len(b) - 1)
nov18_25_idx = np.arange(nov18_idx, len(b) - 1)

cl = b["close"].values.astype(float)
hi = b["high"].values.astype(float)
lo = b["low"].values.astype(float)
Xmat = b[fcols].values.astype(float)

n_total = len(b)
tb20 = np.maximum(zb * 2.0, 1.0 * atr_u)
ts20 = np.maximum(zs * 2.0, 1.0 * atr_u)
y3 = np.zeros(n_total, dtype=int)
for i in range(n_total - H_MAX):
    c0 = cl[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
    for k in range(1, H_MAX + 1):
        if lo[i + k] <= c0 - zb[i]: bh = -1; bk = k; break
        if hi[i + k] >= c0 + tb20[i]: bh =  1; bk = k; break
    for k in range(1, H_MAX + 1):
        if hi[i + k] >= c0 + zs[i]: sh = -1; sk = k; break
        if lo[i + k] <= c0 - ts20[i]: sh =  1; sk = k; break
    if bh == 1 and sh != 1: y3[i] = 1
    elif sh == 1 and bh != 1: y3[i] = 2
    elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2

P_LGBM = dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025,
              max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1,
              colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)
clf_unw = LGBMClassifier(**P_LGBM).fit(Xmat[tr_idx], y3[tr_idx])

vr_arr  = b["VarRatio_4_16"].values.astype(float)
gk_arr  = b["GK_Vol_Ratio"].values.astype(float)
mtf_arr = b["MTF_Trend_Align"].values.astype(float)

def backtest(idx_range, mode_name, sl_mode="zone", pullback_atr=0.0, mg_norm=0.07, gk_dead=0.0, mg_dead=0.07, rr_trend=2.2, rr_norm=2.2, rr_dead=2.2, adapt_trail=False):
    p_all = clf_unw.predict_proba(Xmat[idx_range])
    trades = []
    i = 0
    n = len(idx_range)
    while i < n - 1:
        g_i = idx_range[i]
        pn, pb, ps = p_all[i]
        mg = abs(pb - ps)
        s = 1 if pb > ps else -1
        gk = gk_arr[g_i]
        vr = vr_arr[g_i]
        mtf = mtf_arr[g_i]
        aligned = (s == 1 and mtf > 0) or (s == -1 and mtf < 0)

        if gk < gk_dead:
            if mg < mg_dead:
                i += 1; continue
            rr = rr_dead
            is_dead = True
        else:
            if mg < mg_norm:
                i += 1; continue
            rr = rr_trend if ((aligned and vr >= 1.0) or mg >= 0.13) else rr_norm
            is_dead = False

        atr_c = float(atr_u[g_i])
        if sl_mode == "zone":
            sd = float(zb[g_i]) if s == 1 else float(zs[g_i])
        elif sl_mode == "antiwick_1.2":
            sd = float(np.clip(max(float(zb[g_i] if s == 1 else zs[g_i]), 1.15 * atr_c, 8.0), 8.0, 18.0))
        elif sl_mode == "fixed_14":
            sd = 14.0
        elif sl_mode == "fixed_16":
            sd = 16.0

        td = max(sd * rr, atr_c)

        # Pullback limit check on next bar (g_i + 1)
        if pullback_atr > 0.0:
            disc = min(max(pullback_atr * atr_c, 1.5), 6.0)
            limit_p = (cl[g_i] - disc) if s == 1 else (cl[g_i] + disc)
            # Filled if bar g_i+1 touches limit_p
            if (s == 1 and lo[g_i + 1] > limit_p) or (s == -1 and hi[g_i + 1] < limit_p):
                i += 1; continue
            en = limit_p
            start_bar = g_i + 1
        else:
            en = cl[g_i]
            start_bar = g_i + 1

        ex = min(g_i + H_MAX, len(cl) - 1)
        rp = (cl[ex] - en) if s == 1 else (en - cl[ex])
        cur_sl = -sd
        peak_f = 0.0
        for j in range(start_bar, min(g_i + H_MAX + 1, len(cl))):
            fav = (hi[j] - en) if s == 1 else (en - lo[j])
            adv = (lo[j] - en) if s == 1 else (en - hi[j])
            if fav > peak_f: peak_f = fav
            if adv <= cur_sl: rp = cur_sl; ex = j; break
            if fav >= td: rp = td; ex = j; break
            if adapt_trail and is_dead and peak_f >= sd * 1.0:
                cur_sl = max(cur_sl, peak_f - sd * 0.5)

        trades.append(rp - 0.35)
        i = (ex - idx_range[0]) + 1

    arr = np.array(trades, dtype=float)
    if len(arr) == 0:
        return dict(mode=mode_name, tr=0, w=0, l=0, wr=0, pnl=0, avg_w=0, avg_l=0, pf=0, dd=0)
    w = int((arr > 0).sum()); lo_c = int((arr <= 0).sum())
    gw = float(arr[arr > 0].sum()); gl = float(-arr[arr <= 0].sum())
    eq = np.cumsum(arr); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    dd = float(np.max(np.maximum(0.0, pk - eq)))
    return dict(
        mode=mode_name, tr=len(arr), w=w, l=lo_c,
        wr=round(w/len(arr)*100, 2),
        pnl=round(float(arr.sum()), 2),
        avg_w=round(float(arr[arr>0].mean()) if w>0 else 0, 2),
        avg_l=round(float(-arr[arr<=0].mean()) if lo_c>0 else 0, 2),
        pf=round(gw/max(gl, 1e-9), 2),
        dd=round(dd, 2)
    )

configs = [
    ("0. PRO-V27 AKTIF (Zone-SL, RR 2.2)", dict(sl_mode="zone", pullback_atr=0.0, mg_norm=0.07, gk_dead=0.0, rr_trend=2.2, rr_norm=2.2, rr_dead=2.2)),
    ("1. AntiWick SL ($8-$18) + RR 2.2", dict(sl_mode="antiwick_1.2", pullback_atr=0.0, mg_norm=0.07, gk_dead=0.0, rr_trend=2.2, rr_norm=2.2, rr_dead=2.2)),
    ("2. AntiWick SL + SmartGK (gk<0.70 mg0.09 rr1.6 | exp2.6)", dict(sl_mode="antiwick_1.2", pullback_atr=0.0, mg_norm=0.07, gk_dead=0.70, mg_dead=0.09, rr_trend=2.6, rr_norm=2.2, rr_dead=1.6)),
    ("3. Fixed SL $14 / Adapt (gk<0.70 -> $18 | trend -> $34)", dict(sl_mode="fixed_14", pullback_atr=0.0, mg_norm=0.07, gk_dead=0.70, mg_dead=0.09, rr_trend=2.4, rr_norm=2.0, rr_dead=1.3)),
    ("4. Fixed SL $16 / TP $24 (PRO-Beta ZeroLeak)", dict(sl_mode="fixed_16", pullback_atr=0.0, mg_norm=0.07, gk_dead=0.0, rr_trend=1.5, rr_norm=1.5, rr_dead=1.5)),
    ("5. Pullback 0.35*ATR + SL $14 / Adapt RR", dict(sl_mode="fixed_14", pullback_atr=0.35, mg_norm=0.07, gk_dead=0.70, mg_dead=0.08, rr_trend=2.5, rr_norm=2.0, rr_dead=1.4)),
    ("6. Pullback 0.35*ATR + Zone-SL / SmartGK", dict(sl_mode="zone", pullback_atr=0.35, mg_norm=0.07, gk_dead=0.70, mg_dead=0.09, rr_trend=2.6, rr_norm=2.2, rr_dead=1.6)),
]

for title, idx_set in [
    ("[1] ZERO-LEAKAGE 5.000 OOS (2026-09-06 .. 2026-11-20)", oos_idx),
    ("[2] TRUE UNSEEN LIVE (2026-11-20 .. 2026-11-25)", live_idx),
    ("[3] FULL FORWARD WINDOW (2026-11-18 .. 2026-11-25)", nov18_25_idx),
]:
    print("\n" + "="*122)
    print(f"  {title}")
    print("="*122)
    print(pd.DataFrame([backtest(idx_set, nm, **kw) for nm, kw in configs]).to_string(index=False))
