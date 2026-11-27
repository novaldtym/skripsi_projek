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

w_mild = np.linspace(0.65, 1.35, len(tr_idx))
clf_unw  = LGBMClassifier(**P_LGBM).fit(Xmat[tr_idx], y3[tr_idx])
clf_mild = LGBMClassifier(**P_LGBM).fit(Xmat[tr_idx], y3[tr_idx], sample_weight=w_mild)
P_LGBM_B = dict(P_LGBM, max_depth=5, num_leaves=20, n_estimators=260, random_state=99)
clf_deep = LGBMClassifier(**P_LGBM_B).fit(Xmat[tr_idx], y3[tr_idx])

def get_probs(idx_range, mode="unw"):
    if mode == "unw":
        return clf_unw.predict_proba(Xmat[idx_range])
    elif mode == "blend":
        p1 = clf_unw.predict_proba(Xmat[idx_range])
        p2 = clf_mild.predict_proba(Xmat[idx_range])
        p3 = clf_deep.predict_proba(Xmat[idx_range])
        return 0.45 * p1 + 0.30 * p2 + 0.25 * p3

vr_arr  = b["VarRatio_4_16"].values.astype(float)
gk_arr  = b["GK_Vol_Ratio"].values.astype(float)
mtf_arr = b["MTF_Trend_Align"].values.astype(float)

def backtest(idx_range, mode_name, prob_mode, decide_fn):
    p_all = get_probs(idx_range, prob_mode)
    trades = []
    chosen_rrs = []
    i = 0
    n = len(idx_range)
    st_dir = 0; st_cnt = 0; last_loss_i = -999
    while i < n - 1:
        g_i = idx_range[i]
        p_row = p_all[i]
        res = decide_fn(g_i, p_row, st_dir, st_cnt, i - last_loss_i)
        if res is None:
            i += 1; continue
        s, sd, td, rr_tag, trail_trig, trail_dist = res
        en = cl[g_i]
        ex = min(g_i + H_MAX, len(cl) - 1)
        rp = (cl[ex] - en) if s == 1 else (en - cl[ex])
        cur_sl = -sd
        peak_f = 0.0
        for j in range(g_i + 1, min(g_i + H_MAX + 1, len(cl))):
            fav = (hi[j] - en) if s == 1 else (en - lo[j])
            adv = (lo[j] - en) if s == 1 else (en - hi[j])
            if fav > peak_f:
                peak_f = fav
            if adv <= cur_sl:
                rp = cur_sl; ex = j; break
            if fav >= td:
                rp = td; ex = j; break
            if trail_trig is not None and peak_f >= trail_trig:
                cur_sl = max(cur_sl, peak_f - trail_dist)
        net = rp - 0.35
        trades.append(net)
        chosen_rrs.append(rr_tag)
        if net <= 0:
            st_cnt = (st_cnt + 1) if st_dir == s else 1
            st_dir = s
            last_loss_i = (ex - idx_range[0])
        else:
            st_dir = 0; st_cnt = 0
        i = (ex - idx_range[0]) + 1

    arr = np.array(trades, dtype=float)
    if len(arr) == 0:
        return dict(mode=mode_name, tr=0, w=0, l=0, wr=0, pnl=0, avg_w=0, avg_l=0, pf=0, dd=0, avg_rr=0)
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
        dd=round(dd, 2),
        avg_rr=round(float(np.mean(chosen_rrs)), 2)
    )

def strat_base(g_i, p_row, st_dir, st_cnt, b_sl):
    pb, ps = p_row[1], p_row[2]
    s = 1 if (pb - ps) >= 0.07 else (-1 if (ps - pb) >= 0.07 else 0)
    if s == 0: return None
    sd = float(zb[g_i]) if s == 1 else float(zs[g_i])
    return s, sd, max(sd * 2.2, float(atr_u[g_i])), 2.2, None, None

# Arsitektur Baru: NEVER choke active/reversal markets! ONLY protect when GK genuinely dead (< gk_cut)
def make_smart_gk_only(mg_norm=0.07, mg_dead=0.10, gk_dead=0.65, strike_cd=2, cd_bars=6, rr_exp=2.7, rr_norm=2.2, rr_dead=1.5, use_wide_trail_in_dead=False):
    def _fn(g_i, p_row, st_dir, st_cnt, b_sl):
        pb, ps = p_row[1], p_row[2]
        mg = abs(pb - ps)
        s = 1 if pb > ps else -1
        vr = vr_arr[g_i]
        gk = gk_arr[g_i]
        mtf = mtf_arr[g_i]
        aligned = (s == 1 and mtf > 0) or (s == -1 and mtf < 0)

        sd = float(zb[g_i]) if s == 1 else float(zs[g_i])
        t_trig = None; t_dist = None

        if gk < gk_dead:
            # Pasar mati / datar: Wajib konviksi tinggi, target lebih konservatif
            if mg < mg_dead:
                return None
            rr = rr_dead
            if use_wide_trail_in_dead:
                t_trig = sd * 1.1
                t_dist = sd * 0.6
        else:
            if mg < mg_norm:
                return None
            # Jika searah HTF + momentum trend aktif (vr>=1.0) atau konviksi sangat kuat (mg>=0.13) -> EKSPANSI!
            if (aligned and vr >= 1.0) or (mg >= 0.13):
                rr = rr_exp
            else:
                rr = rr_norm

        if strike_cd > 0 and s == st_dir and st_cnt >= strike_cd and b_sl < cd_bars:
            return None

        return s, sd, max(sd * rr, float(atr_u[g_i])), rr, t_trig, t_dist
    return _fn

cands = [
    ("0. PRO-V27 AKTIF (Unw, Baseline 2.2)", "unw", strat_base),
    ("1. Unw + SmartGK (gk<0.65 mg0.10 rr1.5 | exp 2.7)", "unw", make_smart_gk_only(0.07, 0.10, 0.65, 2, 6, 2.7, 2.2, 1.5, False)),
    ("2. Unw + SmartGK (gk<0.70 mg0.09 rr1.6 | exp 2.6)", "unw", make_smart_gk_only(0.07, 0.09, 0.70, 0, 0, 2.6, 2.2, 1.6, False)),
    ("3. Blend + SmartGK (gk<0.65 mg0.10 rr1.5 | exp 2.7)", "blend", make_smart_gk_only(0.06, 0.09, 0.65, 2, 6, 2.7, 2.2, 1.5, False)),
    ("4. Blend + SmartGK (gk<0.70 mg0.09 rr1.6 | exp 2.6)", "blend", make_smart_gk_only(0.06, 0.09, 0.70, 0, 0, 2.6, 2.2, 1.6, False)),
    ("5. Blend + SmartGK + WideTrailDead", "blend", make_smart_gk_only(0.06, 0.09, 0.72, 2, 6, 2.7, 2.2, 1.8, True)),
    ("6. Unw + Pure Expand ONLY (mg>=0.12 -> 2.7, no shrink)", "unw", make_smart_gk_only(0.07, 0.07, 0.00, 0, 0, 2.7, 2.2, 2.2, False)),
]

for title, idx_set in [
    ("[1] ZERO-LEAKAGE 5.000 OOS (2026-09-06 .. 2026-11-20)", oos_idx),
    ("[2] TRUE UNSEEN LIVE (2026-11-20 .. 2026-11-25)", live_idx),
    ("[3] FULL FORWARD WINDOW (2026-11-18 .. 2026-11-25)", nov18_25_idx),
]:
    print("\n" + "="*122)
    print(f"  {title}")
    print("="*122)
    print(pd.DataFrame([backtest(idx_set, nm, pm, fn) for nm, pm, fn in cands]).to_string(index=False))
