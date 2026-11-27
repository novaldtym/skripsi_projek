import os, sys, time, warnings, joblib
BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
AUDIT_DIR = r"d:\SKRIPSI INFORMATIKA\02_AUDIT_EKSPERIMEN_REF27"
sys.path.insert(0, BASE_DIR)
os.chdir(BASE_DIR)
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier, LGBMRegressor
import ref25_ref26_engine as eng

t0 = time.time()
print("[1] Mengambil data historis & live terkini dari MT5...")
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

# Split yang 100% IDENTIK dengan metadata SKRIPSI-V27 / PRO-V27:
# Train: < 2026-09-06 23:45 (dengan embargo 96 bar)
# OOS 5000 bar: 2026-09-06 23:45 .. 2026-11-20 11:00
# Unseen Live: > 2026-11-20 11:00 .. sekarang (25 Nov)
oos_start_idx = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
unseen_start_idx = b.index.get_indexer([pd.Timestamp("2026-11-20 11:15:00")], method="bfill")[0]

H_MAX = 48
tr_idx = np.arange(0, oos_start_idx - 96)
oos_idx = np.arange(oos_start_idx, oos_start_idx + 5000)
live_idx = np.arange(unseen_start_idx, len(b) - 1)

print(f"Split -> Train: {len(tr_idx)} bars ({b.index[0]} .. {b.index[tr_idx[-1]]})")
print(f"         OOS  : {len(oos_idx)} bars ({b.index[oos_idx[0]]} .. {b.index[oos_idx[-1]]})")
print(f"         Live : {len(live_idx)} bars ({b.index[live_idx[0]]} .. {b.index[live_idx[-1]]})")

cl = b["close"].values.astype(float)
hi = b["high"].values.astype(float)
lo = b["low"].values.astype(float)
Xmat = b[fcols].values.astype(float)

# Hitung Forward Labels MFE/MAE & Outcomes hanya untuk tr_idx (nol leakage ke OOS/Live!)
n_total = len(b)
tb20 = np.maximum(zb * 2.0, 1.0 * atr_u)
ts20 = np.maximum(zs * 2.0, 1.0 * atr_u)

y3 = np.zeros(n_total, dtype=int)
mfe_buy = np.zeros(n_total, dtype=float)
mae_buy = np.zeros(n_total, dtype=float)
mfe_sell = np.zeros(n_total, dtype=float)
mae_sell = np.zeros(n_total, dtype=float)

for i in range(n_total - H_MAX):
    c0 = cl[i]
    hi_fut = hi[i+1 : i+H_MAX+1]
    lo_fut = lo[i+1 : i+H_MAX+1]
    mfe_buy[i]  = np.max(hi_fut) - c0
    mae_buy[i]  = c0 - np.min(lo_fut)
    mfe_sell[i] = c0 - np.min(lo_fut)
    mae_sell[i] = np.max(hi_fut) - c0

    bh = 0; bk = 9999; sh = 0; sk = 9999
    for k in range(1, H_MAX + 1):
        if lo[i + k] <= c0 - zb[i]: bh = -1; bk = k; break
        if hi[i + k] >= c0 + tb20[i]: bh =  1; bk = k; break
    for k in range(1, H_MAX + 1):
        if hi[i + k] >= c0 + zs[i]: sh = -1; sk = k; break
        if lo[i + k] <= c0 - ts20[i]: sh =  1; sk = k; break
    if bh == 1 and sh != 1: y3[i] = 1
    elif sh == 1 and bh != 1: y3[i] = 2
    elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2

# 1. Model Arah Utama (Dilatih MURNI di tr_idx, Zero Leakage!)
P_LGBM = dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025,
              max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1,
              colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)
clf_dir = LGBMClassifier(**P_LGBM).fit(Xmat[tr_idx], y3[tr_idx])

# 2. Model Meta / MFE-Ratio Predictor (Stage 2 Zero Leakage, dilatih MURNI di tr_idx dengan out-of-fold CV atau split internal!)
# Split tr_idx menjadi tr_s1 (75%) dan tr_s2 (25%) untuk melatih Stage-2 tanpa leakage
cut_s1 = int(len(tr_idx) * 0.72)
tr_s1 = tr_idx[:cut_s1]
tr_s2 = tr_idx[cut_s1 + 96:]

clf_s1_for_meta = LGBMClassifier(**P_LGBM).fit(Xmat[tr_s1], y3[tr_s1])
p_s2_probs = clf_s1_for_meta.predict_proba(Xmat[tr_s2])

# Untuk bar di tr_s2, buat fitur meta + target biner untuk tiap skema R:R
def make_meta_X(X_sub, p_sub, dirs_sub):
    margin = np.abs(p_sub[:, 1] - p_sub[:, 2]).reshape(-1, 1)
    return np.column_stack([X_sub, p_sub, margin, dirs_sub.reshape(-1, 1)])

# Hitung sinyal Stage 1 di tr_s2 (mg >= 0.05 agar cukup sampel untuk belajar kapan untung vs rugi)
pb_s2, ps_s2 = p_s2_probs[:, 1], p_s2_probs[:, 2]
dir_s2 = np.where(pb_s2 - ps_s2 >= 0.05, 1, np.where(ps_s2 - pb_s2 >= 0.05, -1, 0))
mask_s2 = dir_s2 != 0
idx_meta = tr_s2[mask_s2]
d_meta = dir_s2[mask_s2]
Xm_train = make_meta_X(Xmat[idx_meta], p_s2_probs[mask_s2], (d_meta == 1).astype(float))

# Label win/loss di tr_s2 untuk R:R = [1.2, 2.0, 2.8] dan Regressor Expected Return (MFE vs MAE)
RR_CANDS = [1.2, 2.0, 2.8]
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
        n_estimators=140, learning_rate=0.03, max_depth=3, num_leaves=8,
        min_child_samples=60, subsample=0.8, colsample_bytree=0.6,
        reg_alpha=3.0, reg_lambda=8.0, n_jobs=-1, verbose=-1, random_state=42 + int(rr*10)
    ).fit(Xm_train, y_rr)

# Regressor MFE (dalam kelipatan ATR agar scale-invariant!)
y_mfe_atr = np.where(d_meta == 1, mfe_buy[idx_meta], mfe_sell[idx_meta]) / np.maximum(atr_u[idx_meta], 1.0)
y_mae_atr = np.where(d_meta == 1, mae_buy[idx_meta], mae_sell[idx_meta]) / np.maximum(atr_u[idx_meta], 1.0)
reg_mfe = LGBMRegressor(n_estimators=140, learning_rate=0.03, max_depth=3, num_leaves=8, min_child_samples=60, reg_alpha=2.0, reg_lambda=6.0, verbose=-1, random_state=42).fit(Xm_train, np.clip(y_mfe_atr, 0, 12.0))
reg_mae = LGBMRegressor(n_estimators=140, learning_rate=0.03, max_depth=3, num_leaves=8, min_child_samples=60, reg_alpha=2.0, reg_lambda=6.0, verbose=-1, random_state=43).fit(Xm_train, np.clip(y_mae_atr, 0, 12.0))

# Evaluator Standar Persis (Sequential 1-Position, Friction $0.35, H_MAX=48)
def backtest(idx_range, mode_name, decide_fn):
    p_all = clf_dir.predict_proba(Xmat[idx_range])
    trades = []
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
        s, sd, td = res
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
        if net <= 0:
            last_loss_dir = s; last_loss_i = (ex - idx_range[0])
        else:
            last_loss_dir = 0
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

# Definisi Strategi Kandidat (Semua Zero Leakage!)
def strat_baseline_pro(g_i, i_loc, p_row, l_dir, bars_since_l):
    pb, ps = p_row[1], p_row[2]
    s = 1 if (pb - ps) >= 0.07 else (-1 if (ps - pb) >= 0.07 else 0)
    if s == 0: return None
    sd = float(zb[g_i]) if s == 1 else float(zs[g_i])
    td = max(sd * 2.2, float(atr_u[g_i]))
    return s, sd, td

def strat_skripsi_v27(g_i, i_loc, p_row, l_dir, bars_since_l):
    pb, ps = p_row[1], p_row[2]
    gk = float(b["GK_Vol_Ratio"].iloc[g_i])
    if gk < 0.70: return None
    s = 1 if (pb - ps) >= 0.08 else (-1 if (ps - pb) >= 0.08 else 0)
    if s == 0: return None
    sd = float(zb[g_i]) if s == 1 else float(zs[g_i])
    td = max(sd * 2.0, float(atr_u[g_i]))
    return s, sd, td

def make_strat_meta_ev(mg_min=0.06, ev_min=0.5, cooldown=0, sl_cap=16.0):
    def _fn(g_i, i_loc, p_row, l_dir, bars_since_l):
        pb, ps = p_row[1], p_row[2]
        s = 1 if (pb - ps) >= mg_min else (-1 if (ps - pb) >= mg_min else 0)
        if s == 0: return None
        if cooldown > 0 and s == l_dir and bars_since_l < cooldown:
            return None
        sd = min(float(zb[g_i]) if s == 1 else float(zs[g_i]), sl_cap)
        xm = make_meta_X(Xmat[g_i:g_i+1], p_row.reshape(1, 3), np.array([1.0 if s == 1 else 0.0]))
        best_ev = -1e9
        best_td = sd * 2.0
        for rr in RR_CANDS:
            td = max(sd * rr, float(atr_u[g_i]))
            pm = float(meta_models[rr].predict_proba(xm)[0, 1])
            ev = pm * td - (1.0 - pm) * sd - 0.35
            if ev > best_ev:
                best_ev = ev
                best_td = td
        if best_ev < ev_min:
            return None
        return s, sd, best_td
    return _fn

def make_strat_mfe_ai(mg_min=0.06, ev_min=0.5, cooldown=0, rr_min=1.2, rr_max=3.0):
    def _fn(g_i, i_loc, p_row, l_dir, bars_since_l):
        pb, ps = p_row[1], p_row[2]
        s = 1 if (pb - ps) >= mg_min else (-1 if (ps - pb) >= mg_min else 0)
        if s == 0: return None
        if cooldown > 0 and s == l_dir and bars_since_l < cooldown:
            return None
        sd = float(zb[g_i]) if s == 1 else float(zs[g_i])
        atr_c = max(float(atr_u[g_i]), 1.0)
        xm = make_meta_X(Xmat[g_i:g_i+1], p_row.reshape(1, 3), np.array([1.0 if s == 1 else 0.0]))
        pred_mfe = float(reg_mfe.predict(xm)[0]) * atr_c
        pred_mae = float(reg_mae.predict(xm)[0]) * atr_c
        # AI menentukan potensi ruang gerak MFE secara dinamis!
        # Jika AI melihat ruang gerak sempit -> ambil konservatif (0.75 * pred_mfe)
        # Jika AI melihat ruang gerak luas -> ambil maksimal (0.85 * pred_mfe, capped rr_max*sd)
        target_raw = np.clip(pred_mfe * 0.78, sd * rr_min, sd * rr_max)
        # Cek EV berbasis prob Stage-2 terbaik terdekat
        best_rr_key = min(RR_CANDS, key=lambda r: abs(r - target_raw / max(sd, 1e-6)))
        pm = float(meta_models[best_rr_key].predict_proba(xm)[0, 1])
        ev = pm * target_raw - (1.0 - pm) * sd - 0.35
        if ev < ev_min or (pred_mfe < pred_mae * 0.95):
            return None
        return s, sd, target_raw
    return _fn

def strat_conviction_scaled(g_i, i_loc, p_row, l_dir, bars_since_l):
    pb, ps = p_row[1], p_row[2]
    mg = abs(pb - ps)
    if mg < 0.07: return None
    s = 1 if pb > ps else -1
    if s == l_dir and bars_since_l < 8: return None
    sd = float(zb[g_i]) if s == 1 else float(zs[g_i])
    # Scaled by AI conviction + HTF concordance:
    # Margin tinggi (>=0.15) -> dorong R:R 1:2.8! Margin biasa (0.07-0.11) -> konservatif 1:1.4!
    if mg >= 0.14:
        rr = 2.8
    elif mg >= 0.10:
        rr = 2.2
    else:
        rr = 1.4
    td = max(sd * rr, float(atr_u[g_i]))
    return s, sd, td

strats = [
    ("1. PRO-V27 AKTIF (Baseline True OOS)", strat_baseline_pro),
    ("2. SKRIPSI-V27 (GK>=0.70, RR 2.0)", strat_skripsi_v27),
    ("3. Conviction-Scaled RR (1.4 / 2.2 / 2.8)", strat_conviction_scaled),
    ("4. Meta-EV DualStage (mg>=0.06, EV>=0.5)", make_strat_meta_ev(0.06, 0.5, 0)),
    ("5. Meta-EV DualStage (mg>=0.06, EV>=1.0, CD=6)", make_strat_meta_ev(0.06, 1.0, 6)),
    ("6. Meta-EV DualStage (mg>=0.05, EV>=1.5, CD=8)", make_strat_meta_ev(0.05, 1.5, 8)),
    ("7. AI MFE-MAE Regressor (mg>=0.06, EV>=0.5)", make_strat_mfe_ai(0.06, 0.5, 0)),
    ("8. AI MFE-MAE Regressor (mg>=0.05, EV>=1.2, CD=8)", make_strat_mfe_ai(0.05, 1.2, 8)),
]

print("\n" + "="*115)
print("  HASIL UJI ZERO-LEAKAGE: TRUE OOS 5.000 BAR (2026-09-06 .. 2026-11-20)")
print("="*115)
oos_rows = [backtest(oos_idx, nm, fn) for nm, fn in strats]
print(pd.DataFrame(oos_rows).to_string(index=False))

print("\n" + "="*115)
print("  HASIL UJI MURNI UNSEEN: LIVE WINDOW TERKINI (2026-11-20 11:15 .. 2026-11-25)")
print("="*115)
live_rows = [backtest(live_idx, nm, fn) for nm, fn in strats]
print(pd.DataFrame(live_rows).to_string(index=False))
print(f"\nSelesai dalam {time.time()-t0:.1f}s.")
