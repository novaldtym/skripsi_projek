import os, sys, time, warnings
BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
os.chdir(BASE_DIR)
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
import ref25_ref26_engine as eng

t0 = time.time()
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

# Forward labels (hanya tr_idx)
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

# Bandingkan Stage-1 Unweighted vs Time-Decayed Weights (agar lebih peka pada regime harga modern)
w_time = np.linspace(0.4, 1.6, len(tr_idx))
clf_dir_unw = LGBMClassifier(**P_LGBM).fit(Xmat[tr_idx], y3[tr_idx])
clf_dir_rec = LGBMClassifier(**P_LGBM).fit(Xmat[tr_idx], y3[tr_idx], sample_weight=w_time)

# Stage-2 Meta trained on recent regime window tr_s2 (last 30% of tr_idx, zero leakage)
cut_s1 = int(len(tr_idx) * 0.68)
tr_s1 = tr_idx[:cut_s1]
tr_s2 = tr_idx[cut_s1 + 96:]

clf_s1_meta = LGBMClassifier(**P_LGBM).fit(Xmat[tr_s1], y3[tr_s1])
p_s2 = clf_s1_meta.predict_proba(Xmat[tr_s2])
pb_s2, ps_s2 = p_s2[:, 1], p_s2[:, 2]
dir_s2 = np.where(pb_s2 - ps_s2 >= 0.05, 1, np.where(ps_s2 - pb_s2 >= 0.05, -1, 0))
mask_s2 = dir_s2 != 0
idx_meta = tr_s2[mask_s2]
d_meta = dir_s2[mask_s2]

def make_meta_X(X_sub, p_sub, dirs_sub):
    margin = np.abs(p_sub[:, 1] - p_sub[:, 2]).reshape(-1, 1)
    p_dir = np.where(dirs_sub.flatten() == 1, p_sub[:, 1], p_sub[:, 2]).reshape(-1, 1)
    return np.column_stack([X_sub, p_sub, margin, p_dir, dirs_sub.reshape(-1, 1)])

Xm_train = make_meta_X(Xmat[idx_meta], p_s2[mask_s2], (d_meta == 1).astype(float))
RR_CANDS = [1.3, 2.0, 2.8]
meta_models = {}
for rr in RR_CANDS:
    y_rr = np.zeros(len(idx_meta), dtype=int)
    for m_i, (g_i, d_v) in enumerate(zip(idx_meta, d_meta)):
        c0 = cl[g_i]
        sd = float(zb[g_i]) if d_v == 1 else float(zs[g_i])
        td = max(sd * rr, float(atr_u[g_i]))
        for k in range(1, H_MAX + 1):
            if d_v == 1:
                if lo[g_i + k] <= c0 - sd: y_rr[m_i] = 0; break
                if hi[g_i + k] >= c0 + td: y_rr[m_i] = 1; break
            else:
                if hi[g_i + k] >= c0 + sd: y_rr[m_i] = 0; break
                if lo[g_i + k] <= c0 - td: y_rr[m_i] = 1; break
    meta_models[rr] = LGBMClassifier(
        n_estimators=150, learning_rate=0.03, max_depth=3, num_leaves=8,
        min_child_samples=60, subsample=0.8, colsample_bytree=0.6,
        reg_alpha=3.0, reg_lambda=8.0, n_jobs=-1, verbose=-1, random_state=42 + int(rr*10)
    ).fit(Xm_train, y_rr)

def backtest(idx_range, mode_name, model_s1, decide_fn):
    p_all = model_s1.predict_proba(Xmat[idx_range])
    trades = []
    chosen_rrs = []
    i = 0
    n = len(idx_range)
    last_loss_dir = 0
    last_loss_i = -999
    while i < n - 1:
        g_i = idx_range[i]
        p_row = p_all[i]
        res = decide_fn(g_i, i, p_row, last_loss_dir, i - last_loss_i)
        if res is None:
            i += 1; continue
        s, sd, td, rr_tag = res
        en = cl[g_i]
        ex = min(g_i + H_MAX, len(cl) - 1)
        rp = (cl[ex] - en) if s == 1 else (en - cl[ex])
        for j in range(g_i + 1, min(g_i + H_MAX + 1, len(cl))):
            if s == 1:
                if lo[j] <= en - sd: rp = -sd; ex = j; break
                if hi[j] >= en + td: rp =  td; ex = j; break
            else:
                if hi[j] >= en + sd: rp = -sd; ex = j; break
                if lo[j] <= en - td: rp =  td; ex = j; break
        net = rp - 0.35
        trades.append(net)
        chosen_rrs.append(rr_tag)
        if net <= 0:
            last_loss_dir = s; last_loss_i = (ex - idx_range[0])
        else:
            last_loss_dir = 0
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

def strat_baseline(g_i, i_loc, p_row, l_dir, b_sl):
    pb, ps = p_row[1], p_row[2]
    s = 1 if (pb - ps) >= 0.07 else (-1 if (ps - pb) >= 0.07 else 0)
    if s == 0: return None
    sd = float(zb[g_i]) if s == 1 else float(zs[g_i])
    return s, sd, max(sd * 2.2, float(atr_u[g_i])), 2.2

def strat_baseline_antispam(cd=8, rr=2.2):
    def _fn(g_i, i_loc, p_row, l_dir, b_sl):
        pb, ps = p_row[1], p_row[2]
        s = 1 if (pb - ps) >= 0.07 else (-1 if (ps - pb) >= 0.07 else 0)
        if s == 0: return None
        if s == l_dir and b_sl < cd: return None
        sd = float(zb[g_i]) if s == 1 else float(zs[g_i])
        return s, sd, max(sd * rr, float(atr_u[g_i])), rr
    return _fn

def strat_meta(mg_min=0.06, ev_min=0.0, cd=0):
    def _fn(g_i, i_loc, p_row, l_dir, b_sl):
        pb, ps = p_row[1], p_row[2]
        s = 1 if (pb - ps) >= mg_min else (-1 if (ps - pb) >= mg_min else 0)
        if s == 0: return None
        if cd > 0 and s == l_dir and b_sl < cd: return None
        sd = float(zb[g_i]) if s == 1 else float(zs[g_i])
        xm = make_meta_X(Xmat[g_i:g_i+1], p_row.reshape(1, 3), np.array([1.0 if s == 1 else 0.0]))
        best_ev = -1e9; best_td = sd * 2.0; best_rr = 2.0
        for rr in RR_CANDS:
            td = max(sd * rr, float(atr_u[g_i]))
            pm = float(meta_models[rr].predict_proba(xm)[0, 1])
            ev = pm * td - (1.0 - pm) * sd - 0.35
            if ev > best_ev:
                best_ev = ev; best_td = td; best_rr = rr
        if best_ev < ev_min: return None
        return s, sd, best_td, best_rr
    return _fn

# Strategi: Regime-Smart Dynamic RR (pakai GK + ADX + HTF + Meta-EV, tanpa cekikan!)
def strat_regime_hybrid(mg_min=0.06, cd=8):
    def _fn(g_i, i_loc, p_row, l_dir, b_sl):
        pb, ps = p_row[1], p_row[2]
        mg = abs(pb - ps)
        if mg < mg_min: return None
        s = 1 if pb > ps else -1
        if cd > 0 and s == l_dir and b_sl < cd: return None
        sd = float(zb[g_i]) if s == 1 else float(zs[g_i])
        # Cek Regime Alignment via fitur kausal: GK_Vol_Ratio, HTF_H4_H1_Concordance, MTF_Trend_Align
        gk = float(b["GK_Vol_Ratio"].iloc[g_i])
        htf = float(b["HTF_H4_H1_Concordance"].iloc[g_i]) if "HTF_H4_H1_Concordance" in b.columns else 0.0
        mtf = float(b["MTF_Trend_Align"].iloc[g_i]) if "MTF_Trend_Align" in b.columns else 0.0
        # Apakah arah sinyal SEARAH dengan HTF trend?
        aligned = (s == 1 and mtf > 0) or (s == -1 and mtf < 0)
        xm = make_meta_X(Xmat[g_i:g_i+1], p_row.reshape(1, 3), np.array([1.0 if s == 1 else 0.0]))
        best_ev = -1e9; best_rr = 2.0
        for rr in RR_CANDS:
            td = max(sd * rr, float(atr_u[g_i]))
            pm = float(meta_models[rr].predict_proba(xm)[0, 1])
            ev = pm * td - (1.0 - pm) * sd - 0.35
            if ev > best_ev:
                best_ev = ev; best_rr = rr
        # Jika sangat lemah (EV < -0.5 dan counter-trend di volatilitas rendah), hindari
        if best_ev < 0.0 and (not aligned or gk < 0.70):
            return None
        # Jika searah tren dan volatilitas aktif -> izinkan minimal RR 2.2 .. 2.8!
        if aligned and gk >= 0.85 and best_rr < 2.2:
            best_rr = 2.4
        return s, sd, max(sd * best_rr, float(atr_u[g_i])), best_rr
    return _fn

tests = [
    ("0. PRO-V27 AKTIF (Unweighted)", clf_dir_unw, strat_baseline),
    ("1. PRO-V27 + Anti-Spam CD=8 (Unw)", clf_dir_unw, strat_baseline_antispam(8, 2.2)),
    ("2. PRO-V27 + TimeWeight (Rec)", clf_dir_rec, strat_baseline),
    ("3. PRO-V27 TimeWeight + CD=8", clf_dir_rec, strat_baseline_antispam(8, 2.2)),
    ("4. Meta-EV Unw (mg>=0.06, EV>=0.2, CD=0)", clf_dir_unw, strat_meta(0.06, 0.2, 0)),
    ("5. Meta-EV Unw (mg>=0.06, EV>=0.2, CD=8)", clf_dir_unw, strat_meta(0.06, 0.2, 8)),
    ("6. Meta-EV Rec (mg>=0.06, EV>=0.2, CD=8)", clf_dir_rec, strat_meta(0.06, 0.2, 8)),
    ("7. RegimeHybrid Unw (mg>=0.06, CD=8)", clf_dir_unw, strat_regime_hybrid(0.06, 8)),
    ("8. RegimeHybrid Rec (mg>=0.06, CD=8)", clf_dir_rec, strat_regime_hybrid(0.06, 8)),
]

for title, idx_set in [
    ("[1] ZERO-LEAKAGE 5.000 OOS (2026-09-06 .. 2026-11-20)", oos_idx),
    ("[2] TRUE UNSEEN LIVE (2026-11-20 .. 2026-11-25)", live_idx),
    ("[3] FULL FORWARD TEST (2026-11-18 .. 2026-11-25)", nov18_25_idx),
]:
    print("\n" + "="*122)
    print(f"  {title}")
    print("="*122)
    print(pd.DataFrame([backtest(idx_set, nm, m, fn) for nm, m, fn in tests]).to_string(index=False))
