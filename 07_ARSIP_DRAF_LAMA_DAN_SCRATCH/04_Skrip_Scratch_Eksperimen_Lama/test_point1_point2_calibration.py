"""
Eksperimen Empiris Menyeluruh Q1 & Q2:
1) Reverse Psycho dengan TP +$8.50 / SL -$6.50 (Trade Riil MT5 + V21/OLD_V23/OLD_V19/NEW_V23/NEW_V19 di 7h & 76.5h).
2) Bedah breakdown "52W / 8L = -$517.75" & buktikan "Ilusi WR Tinggi Tanpa SL" vs Random Coin-Flip.
3) Kalibrasi Matematis Sinkronisasi (TP, SL, Horizon H) pada 3-Class Pure LightGBM Kausal vs Random Baseline.
4) Uji Kecerdasan Aktif "Tahan yg Benar / Cut Early yg Salah" (Probability-Flip Exit & Stage-2 Conditional Hold-vs-Cut LightGBM) di OOS.
"""
import os, sys, time, warnings, datetime, joblib
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE)
sys.path.insert(0, os.path.join(BASE, "scratch"))

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
import real_macro_pipeline as rmp
import pov_and_dl_module as pdl

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
FRICTION = 0.35
t0 = time.time()

assert mt5.initialize(path=MT5_PATH), f"MT5 init failed: {mt5.last_error()}"
sym = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")

df_m1  = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M1, 0, 12000))
df_m15 = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 80000))
df_h1  = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1, 0, 45000))
df_h4  = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4, 0, 13000))
df_dxy = to_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 80000))
deals  = mt5.history_deals_get(datetime.datetime(2026, 11, 4, 17, 0), datetime.datetime(2026, 11, 13, 0, 0))
mt5.shutdown()

oos_start_ts = df_m15.index[-5000]
df_m15 = df_m15[df_m15.index <= df_m15.index[-2]].copy()
m15_s = max(df_m15.index[0], df_dxy.index[0])
df_m15 = df_m15[df_m15.index >= m15_s]

dxy_al = pd.merge_asof(
    pd.DataFrame({"time": df_m15.index}).sort_values("time"),
    df_dxy.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

df_feat = rmp.extract_real_macro_features(df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=dxy_al).copy()
oos_df = df_feat[df_feat.index >= oos_start_ts].copy()
wk_df  = oos_df[oos_df.index >= pd.Timestamp("2026-11-05 00:00:00")].copy()

print(f"Data loaded in {time.time()-t0:.1f}s | Full={len(df_feat)} bars | OOS={len(oos_df)} ({oos_df.index[0]}..{oos_df.index[-1]}) | 7d={len(wk_df)} bars")

# ==============================================================================
# PART 1: REVERSE PSYCHO DENGAN TP +$8.50 / SL -$6.50 + BEDAH 52W / 8L NO-SL
# ==============================================================================
d_df = pd.DataFrame([d._asdict() for d in deals])
d_df["dt"] = pd.to_datetime(d_df["time"], unit="s")
d_df = d_df[d_df["symbol"].str.contains("XAU", na=False)].sort_values("dt")

def sim_m1_from(ts_open, entry_p, direction, tp, sl, max_bars=1440):
    sub = df_m1[df_m1.index > ts_open].iloc[:max_bars]
    if len(sub) == 0:
        return None
    hi = sub["high"].values; lo = sub["low"].values; cl = sub["close"].values
    mae = 0.0; hit = "TIME"; pnl = 0.0; ex_bars = len(sub)
    for k in range(len(sub)):
        if direction == 1:
            mae = min(mae, lo[k] - entry_p)
            if sl is not None and lo[k] <= entry_p - sl:
                hit = "SL"; pnl = -sl - FRICTION; ex_bars = k + 1; break
            if hi[k] >= entry_p + tp:
                hit = "TP"; pnl = tp - FRICTION; ex_bars = k + 1; break
        else:
            mae = min(mae, entry_p - hi[k])
            if sl is not None and hi[k] >= entry_p + sl:
                hit = "SL"; pnl = -sl - FRICTION; ex_bars = k + 1; break
            if lo[k] <= entry_p - tp:
                hit = "TP"; pnl = tp - FRICTION; ex_bars = k + 1; break
    if hit == "TIME":
        pnl = ((cl[-1] - entry_p) if direction == 1 else (entry_p - cl[-1])) - FRICTION
    return dict(hit=hit, pnl=pnl, bars=ex_bars, mae=mae)

print("\n" + "=" * 100)
print("PART 1A: TRADE RIIL MT5 (5-12 NOV) -> REVERSE PSYCHO TP +$8.50 / SL -$6.50 & BEDAH 52W/8L NO-SL")
print("=" * 100)
for magic_no, label in [(155701, "PRO (Magic 155701)"), (123242, "SKRIPSI (Magic 123242)")]:
    opens = d_df[(d_df["magic"] == magic_no) & (d_df["entry"] == 0)].copy()
    closes = d_df[(d_df["magic"] == magic_no) & (d_df["entry"] == 1)].copy()
    rev75, rev360, nosl_wins, nosl_losses = [], [], [], []
    for _, row in opens.iterrows():
        d_orig = 1 if row["type"] == 0 else -1
        d_rev = -d_orig
        ep = float(row["price"]); ts = row["dt"]
        r75  = sim_m1_from(ts, ep, d_rev, tp=8.5, sl=6.5, max_bars=75)
        r360 = sim_m1_from(ts, ep, d_rev, tp=8.5, sl=6.5, max_bars=360) # 6 jam (H=24 M15)
        rn   = sim_m1_from(ts, ep, d_orig, tp=8.5, sl=None, max_bars=4320)
        if r75:  rev75.append(r75["pnl"])
        if r360: rev360.append(r360["pnl"])
        if rn:
            if rn["pnl"] > 0: nosl_wins.append(rn["pnl"])
            else: nosl_losses.append(rn["pnl"])
    a75, a360 = np.array(rev75), np.array(rev360)
    print(f"  [{label}] Asli MT5: {len(closes)} closed | Net=${closes['profit'].sum():+.2f}")
    print(f"    Rev(+8.5/-6.5, H=75m) : {len(a75)}tr | {(a75>0).sum()}W/{(a75<=0).sum()}L (WR={(a75>0).mean()*100:.1f}%) | Net=${a75.sum():+.2f}")
    print(f"    Rev(+8.5/-6.5, H=6j)  : {len(a360)}tr | {(a360>0).sum()}W/{(a360<=0).sum()}L (WR={(a360>0).mean()*100:.1f}%) | Net=${a360.sum():+.2f}")
    if nosl_losses:
        print(f"    Bedah No-SL (max 72j) : {len(nosl_wins)} Win = +${sum(nosl_wins):.2f} | {len(nosl_losses)} Loss = ${sum(nosl_losses):.2f} (rata2=${np.mean(nosl_losses):.2f}, terparah=${min(nosl_losses):.2f}) -> Net=${sum(nosl_wins)+sum(nosl_losses):+.2f}")

def eval_m15(df_in, sig, tp=8.5, sl=6.5, h=24, reverse=False, no_sl=False):
    cl = df_in["close"].values.astype(float); hi = df_in["high"].values.astype(float); lo = df_in["low"].values.astype(float)
    n = len(cl); pnls = []; maes = []; hits = []
    i = 0
    while i < n - 1:
        s = sig[i]
        if s == 0: i += 1; continue
        if reverse: s = -s
        en = cl[i]; end = min(n - 1, i + h); ex = end
        rp = (cl[end] - en) if s == 1 else (en - cl[end])
        ht = "TIME"; mae = 0.0
        for j in range(i + 1, end + 1):
            if s == 1:
                mae = min(mae, lo[j] - en)
                if (not no_sl) and lo[j] <= en - sl: rp = -sl; ex = j; ht = "SL"; break
                if hi[j] >= en + tp: rp = tp; ex = j; ht = "TP"; break
            else:
                mae = min(mae, en - hi[j])
                if (not no_sl) and hi[j] >= en + sl: rp = -sl; ex = j; ht = "SL"; break
                if lo[j] <= en - tp: rp = tp; ex = j; ht = "TP"; break
        pnls.append(rp - FRICTION); maes.append(mae); hits.append(ht)
        i = ex + 1
    if not pnls: return dict(tr=0, w=0, l=0, wr=0.0, net=0.0, dd=0.0, pf=0.0, worst_mae=0.0)
    a = np.array(pnls); eq = np.cumsum(a); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    gw = float(a[a > 0].sum()); gl = float(-a[a <= 0].sum())
    return dict(tr=len(a), w=int((a>0).sum()), l=int((a<=0).sum()), wr=100.0*float((a>0).mean()),
                net=float(a.sum()), dd=float(np.max(np.maximum(0.0, pk - eq))),
                pf=(gw/gl if gl>1e-9 else 99.0), worst_mae=float(min(maes)))

print("\n" + "=" * 100)
print("PART 1B: SEMUA MODEL -> NORMAL vs REVERSE PSYCHO TP +$8.50 / SL -$6.50 (H=5 & H=24) DI 7H & 76.5H")
print("=" * 100)
models_p1 = [
    ("V21_1105_Slanted", os.path.join(BASE, "model_m15_pro_79f_slanted_v21.pkl"), rmp.FEATS_PRO_79),
    ("OLD_V23_1108_PreFix", os.path.join(BASE, "backup_pre_causal_fix", "model_m15_pro_79f_quant_trader_v23.pkl"), rmp.FEATS_PRO_79),
    ("OLD_V19_1105_PreFix", os.path.join(BASE, "backup_pre_causal_fix", "model_m15_skripsi_65f_real_macro_v19.pkl"), rmp.FEATS_SKRIPSI_65),
    ("NEW_V23_1111_Causal", os.path.join(BASE, "model_m15_pro_79f_quant_trader_v23.pkl"), rmp.FEATS_PRO_79),
    ("NEW_V19_1111_Causal", os.path.join(BASE, "model_m15_skripsi_65f_real_macro_v19.pkl"), rmp.FEATS_SKRIPSI_65),
]
for mname, mpath, feats in models_p1:
    mod = joblib.load(mpath)
    if isinstance(mod, dict): mod = mod["model"]
    for sname, sdf in [("7-Hari", wk_df), ("76.5-Hari OOS", oos_df)]:
        X = sdf[feats].replace([np.inf, -np.inf], np.nan).fillna(0.0).values
        p = mod.predict_proba(X)
        sig = np.where((p[:, 1] >= 0.545) & (p[:, 1] > p[:, 2]), 1, np.where((p[:, 2] >= 0.545) & (p[:, 2] > p[:, 1]), -1, 0))
        rn5  = eval_m15(sdf, sig, 8.5, 6.5, h=5,  reverse=False)
        rr5  = eval_m15(sdf, sig, 8.5, 6.5, h=5,  reverse=True)
        rr24 = eval_m15(sdf, sig, 8.5, 6.5, h=24, reverse=True)
        print(f"  [{mname:20s} | {sname:13s}]")
        print(f"    Norm(+8.5/-6.5 H=5) : {rn5['tr']:4d}tr ({rn5['w']:3d}W/{rn5['l']:3d}L) WR={rn5['wr']:4.1f}% Net=${rn5['net']:+7.2f} DD=${rn5['dd']:5.1f}")
        print(f"    Rev (+8.5/-6.5 H=5) : {rr5['tr']:4d}tr ({rr5['w']:3d}W/{rr5['l']:3d}L) WR={rr5['wr']:4.1f}% Net=${rr5['net']:+7.2f} DD=${rr5['dd']:5.1f}")
        print(f"    Rev (+8.5/-6.5 H=24): {rr24['tr']:4d}tr ({rr24['w']:3d}W/{rr24['l']:3d}L) WR={rr24['wr']:4.1f}% Net=${rr24['net']:+7.2f} DD=${rr24['dd']:5.1f}")

# ==============================================================================
# PART 2: PEMBUKTIAN PARADOKS RANDOM-WALK TANPA SL (COIN FLIP vs ALWAYS BUY vs MODEL)
# ==============================================================================
print("\n" + "=" * 100)
print("PART 2: PARADOKS 'TANPA SL (TP +$8.50, MAX 72J)': RANDOM COIN-FLIP vs ALWAYS-BUY vs MODEL DI 76.5H OOS")
print("=" * 100)
rng = np.random.default_rng(42)
sig_rand = np.zeros(len(oos_df), dtype=int)
sig_rand[::1] = rng.choice([-1, 1], size=len(oos_df))
sig_buy = np.ones(len(oos_df), dtype=int)
for rname, rsig in [("Random Coin-Flip (50/50)", sig_rand), ("Selalu BUY (Buta)", sig_buy)]:
    r_nsl = eval_m15(oos_df, rsig, tp=8.5, sl=9999, h=288, no_sl=True)
    print(f"  {rname:26s} | Tanpa SL: {r_nsl['tr']:3d}tr | WR={r_nsl['wr']:4.1f}% | Net=${r_nsl['net']:+7.2f} | Worst MAE=${r_nsl['worst_mae']:+7.2f} | DD=${r_nsl['dd']:5.1f}")

# ==============================================================================
# PART 3: SINKRONISASI (TP, SL, HORIZON H) & AI CUT-LOSS / HOLD-RIGHT (3-CLASS CAUSAL LGBM)
# ==============================================================================
print("\n" + "=" * 100)
print("PART 3: KALIBRASI SINKRON (TP, SL, H) & KECERDASAN CUT-LOSS AWAL (PURE CAUSAL LGBM, 71K TRAIN -> 5K OOS)")
print("=" * 100)

# Fitur kausal bersih (sama dengan compare_train_windows / ZoneLGBM)
base = df_feat.copy()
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
base["ATR_14_Abs"] = atr_val
base = pdl.add_human_trader_pov_features(base)
base["DXY_XAU_BetaDiverg"] = np.clip((base["XAU_Return_1"] + base["DXY_Return_1"]) * 100.0, -3.0, 3.0) if "DXY_Return_1" in base.columns else 0.0
JUNK_7 = {"Session_Asia", "ATR_14", "Macro_Post_Event_Decay", "Struct_Trend_Score", "H1_EMA50_Slope", "BB_Bandwidth", "Overextension_EMA9", "BB_Pos"}
FEATS_CLEAN = [col for col in list(dict.fromkeys(
    [col for col in rmp.FEATS_SKRIPSI_65 if col not in JUNK_7] + ["VarRatio_4_16", "GK_Vol_Ratio", "MTF_Trend_Align", "VWAP_Session_Z", "Kaufman_ER_12"] +
    list(rmp.PRO_INSTITUTIONAL_8) + pdl.POV_EXTRA_COLS + ["ATR_Pct", "DXY_XAU_BetaDiverg", "Dist_Projected_Upper", "Dist_Projected_Lower", "Slanted_Position"]
)) if col in base.columns]
for col in FEATS_CLEAN:
    base[col] = base[col].replace([np.inf, -np.inf], np.nan).fillna(0.0)

oo_i = base.index.get_indexer([oos_start_ts], method="bfill")[0]
mid24_i = base.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
X_tr = base[FEATS_CLEAN].iloc[mid24_i:oo_i - 96].values
X_te = base[FEATS_CLEAN].iloc[oo_i:].values
tr_sub = base.iloc[mid24_i:oo_i - 96]
te_sub = base.iloc[oo_i:]
cl_tr, hi_tr, lo_tr = tr_sub["close"].values, tr_sub["high"].values, tr_sub["low"].values
cl_te, hi_te, lo_te = te_sub["close"].values, te_sub["high"].values, te_sub["low"].values

def make_3class_labels(cl_, hi_, lo_, tp, sl, horiz):
    n = len(cl_); y = np.zeros(n, dtype=int)
    for i in range(n - horiz):
        c0 = cl_[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
        for k in range(1, horiz + 1):
            if lo_[i + k] <= c0 - sl: bh = -1; bk = k; break
            if hi_[i + k] >= c0 + tp: bh =  1; bk = k; break
        for k in range(1, horiz + 1):
            if hi_[i + k] >= c0 + sl: sh = -1; sk = k; break
            if lo_[i + k] <= c0 - tp: sh =  1; sk = k; break
        if bh == 1 and sh != 1: y[i] = 1
        elif sh == 1 and bh != 1: y[i] = 2
        elif bh == 1 and sh == 1: y[i] = 1 if bk < sk else (2 if sk < bk else 0)
    return y

P_M3 = dict(objective="multiclass", num_class=3, n_estimators=240, learning_rate=0.025,
            max_depth=4, num_leaves=15, min_child_samples=80, subsample=0.8, subsample_freq=1,
            colsample_bytree=0.65, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.03,
            n_jobs=-1, verbose=-1, random_state=42)

# Grid kalibrasi TP / SL / Horizon H (latih Mid_2024~51k bars, uji di OOS 5000 bar)
configs = [
    (8.5,  6.5, 24),   # Konfigurasi saat ini
    (12.0, 10.0, 32),  # 8 jam
    (15.0, 12.0, 48),  # 12 jam
    (18.0, 14.0, 64),  # 16 jam
    (20.0, 15.0, 96),  # 24 jam
    (16.0, 8.5,  48),  # R:R hampir 1:2, 12 jam
]
print(f"  Train Mid_2024={len(X_tr)} bar -> Sealed OOS={len(X_te)} bar ({len(FEATS_CLEAN)} fitur kausal)")
rng2 = np.random.default_rng(123)

best_p_te = None; best_cfg = None
for tp_v, sl_v, hz in configs:
    y_tr = make_3class_labels(cl_tr, hi_tr, lo_tr, tp_v, sl_v, hz)
    clf = LGBMClassifier(**P_M3).fit(X_tr, y_tr)
    p_te = clf.predict_proba(X_te)
    gap = p_te[:, 1] - p_te[:, 2]
    # Uji gap threshold agar jumlah trade ~60-150
    sig = np.where(gap >= 0.08, 1, np.where(gap <= -0.08, -1, 0))
    if (sig != 0).sum() < 20:
        sig = np.where(gap >= 0.05, 1, np.where(gap <= -0.05, -1, 0))
    rm = eval_m15(te_sub, sig, tp_v, sl_v, h=hz)
    # Random baseline dengan frekuensi sama
    rr_nets = []
    for _ in range(10):
        rs = rng2.choice([-1, 1], size=len(te_sub)) * (np.abs(sig) > 0).astype(int)
        rr_nets.append(eval_m15(te_sub, rs, tp_v, sl_v, h=hz)["net"])
    print(f"  TP=${tp_v:4.1f} SL=${sl_v:4.1f} H={hz:2d}({hz*0.25:4.1f}j) | Model: {rm['tr']:3d}tr WR={rm['wr']:4.1f}% Net=${rm['net']:+7.2f} PF={rm['pf']:.2f} DD=${rm['dd']:5.1f} | Random(avg10)=${np.mean(rr_nets):+6.2f}")
    if tp_v == 15.0 and sl_v == 12.0:
        best_p_te = (clf, p_te); best_cfg = (tp_v, sl_v, hz)

# ==============================================================================
# PART 4: UJI KECERDASAN AKTIF: HOLD YG BENAR vs CUT EARLY YG SALAH
# ==============================================================================
print("\n" + "=" * 100)
print("PART 4: UJI KECERDASAN 'TAHAN YG BENAR / CUT YG SALAH' DI OOS (TP=$15 / SL_MAX=$18 / H=48)")
print("=" * 100)
# 1) Bandingkan pada target TP=$15, SL_statis=$12 vs SL_lebar=$18 + AI Active Cut saat P berbalik atau Stage-2 Hold-vs-Cut!
clf_h, p_te_h = best_p_te
# Dapatkan OOF probabilities di train set (3-fold purged) untuk melatih Stage-2 "Hold-vs-Cut saat floating <= -$6.50"
n_tr = len(X_tr); fs = n_tr // 3; oof_p = np.zeros((n_tr, 3))
y_wide = make_3class_labels(cl_tr, hi_tr, lo_tr, 15.0, 18.0, 64)
for k in range(3):
    s, e = k * fs, (k + 1) * fs if k < 2 else n_tr
    ti = [j for j in range(n_tr) if j < max(0, s - 96) or j >= min(n_tr, e + 96)]
    oof_p[s:e] = LGBMClassifier(**P_M3).fit(X_tr[ti], y_wide[ti]).predict_proba(X_tr[s:e])
p_te_w = LGBMClassifier(**P_M3).fit(X_tr, y_wide).predict_proba(X_te)

def collect_dip_samples_and_eval(X_arr, p_arr, cl_, hi_, lo_, tp=15.0, sl_trig=6.5, sl_wide=18.0, h=64, stage2=None):
    # Simulasi trade yang dipicu |P_buy - P_sell| >= 0.08:
    # Mode A: Cut di -$6.50 (statis)
    # Mode B: Tahan sampai -$18 / TP +$15 (statis lebar)
    # Mode C: Flip Exit (jika model berbalik arah gap >= 0.05 saat trade floating minus -> Cut Early!)
    # Mode D: Stage-2 AI "Hold-vs-Cut" saat trade menyentuh floating -$6.50!
    sig = np.where((p_arr[:, 1] - p_arr[:, 2]) >= 0.08, 1, np.where((p_arr[:, 2] - p_arr[:, 1]) >= 0.08, -1, 0))
    res_dict = {m: [] for m in ("A_Cut6.5", "B_Wide18", "C_FlipCut", "D_AI_HoldOrCut")}
    dip_X, dip_y = [], []
    n = len(cl_)
    # Run each mode cleanly without overlap distortion
    for mode in res_dict.keys():
        if mode == "D_AI_HoldOrCut" and stage2 is None:
            continue
        i = 0
        while i < n - h - 1:
            s = sig[i]
            if s == 0: i += 1; continue
            en = cl_[i]; ex = min(n - 1, i + h)
            rp = (cl_[ex] - en) if s == 1 else (en - cl_[ex])
            decided_hold = False
            for j in range(i + 1, min(n - 1, i + h) + 1):
                cur_low_pnl  = (lo_[j] - en) if s == 1 else (en - hi_[j])
                cur_high_pnl = (hi_[j] - en) if s == 1 else (en - lo_[j])
                cur_close_pnl = (cl_[j] - en) if s == 1 else (en - cl_[j])
                if cur_low_pnl <= -sl_wide:
                    rp = -sl_wide; ex = j; break
                if mode == "A_Cut6.5" and cur_low_pnl <= -sl_trig:
                    rp = -sl_trig; ex = j; break
                if cur_high_pnl >= tp:
                    rp = tp; ex = j; break
                if mode == "C_FlipCut" and cur_close_pnl < -2.0:
                    opp_gap = (p_arr[j, 2] - p_arr[j, 1]) if s == 1 else (p_arr[j, 1] - p_arr[j, 2])
                    if opp_gap >= 0.04:
                        rp = cur_close_pnl; ex = j; break
                if mode == "D_AI_HoldOrCut" and (not decided_hold) and cur_close_pnl <= -sl_trig:
                    # Tanya Stage-2 apakah posisi minus ini akan balik kena TP sebelum kena -$18!
                    feat_j = np.concatenate([X_arr[j], [p_arr[j,1], p_arr[j,2], s * (p_arr[j,1]-p_arr[j,2]), cur_close_pnl, j - i]])
                    p_recover = stage2.predict_proba(feat_j.reshape(1, -1))[0, 1]
                    if p_recover < 0.55:
                        rp = cur_close_pnl; ex = j; break
                    decided_hold = True
            res_dict[mode].append(rp - FRICTION)
            i = ex + 1

    # Kumpulkan sampel pelatihan Stage-2 (hanya saat berada di train set: setiap kali trade floating <= -$6.50, label = 1 jika akhirnya tetap kena TP sebelum -$18)
    if stage2 is None:
        i = 0
        while i < n - h - 1:
            s = sig[i]
            if s == 0: i += 1; continue
            en = cl_[i]; ex = min(n - 1, i + h); dip_bar = None; hit_tp = 0
            for j in range(i + 1, min(n - 1, i + h) + 1):
                cur_low_pnl  = (lo_[j] - en) if s == 1 else (en - hi_[j])
                cur_high_pnl = (hi_[j] - en) if s == 1 else (en - lo_[j])
                cur_close_pnl = (cl_[j] - en) if s == 1 else (en - cl_[j])
                if cur_low_pnl <= -sl_wide: hit_tp = 0; ex = j; break
                if dip_bar is None and cur_close_pnl <= -sl_trig:
                    dip_bar = (j, cur_close_pnl)
                if cur_high_pnl >= tp: hit_tp = 1; ex = j; break
            if dip_bar is not None:
                jb, cpnl = dip_bar
                dip_X.append(np.concatenate([X_arr[jb], [p_arr[jb,1], p_arr[jb,2], s * (p_arr[jb,1]-p_arr[jb,2]), cpnl, jb - i]]))
                dip_y.append(hit_tp)
            i = ex + 1
    return res_dict, np.array(dip_X), np.array(dip_y)

_, dX, dy = collect_dip_samples_and_eval(X_tr, oof_p, cl_tr, hi_tr, lo_tr, stage2=None)
print(f"  Sampel training Stage-2 Hold-vs-Cut (momen trade OOF menyentuh <= -$6.50): {len(dy)} kasus | Recovery Rate dasar={dy.mean()*100:.1f}%")
s2_clf = LGBMClassifier(objective="binary", n_estimators=180, learning_rate=0.025, max_depth=4, num_leaves=12,
                        min_child_samples=40, reg_alpha=2.0, reg_lambda=6.0, random_state=42, n_jobs=-1, verbose=-1).fit(dX, dy)
oos_res, _, _ = collect_dip_samples_and_eval(X_te, p_te_w, cl_te, hi_te, lo_te, stage2=s2_clf)
for mname, plist in oos_res.items():
    a = np.array(plist)
    if len(a) == 0: continue
    eq = np.cumsum(a); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    dd = float(np.max(np.maximum(0.0, pk - eq)))
    gw = float(a[a > 0].sum()); gl = float(-a[a <= 0].sum())
    print(f"  [{mname:15s}] {len(a):3d}tr | WR={(a>0).mean()*100:4.1f}% | Net=${a.sum():+7.2f} | PF={(gw/gl if gl>1e-9 else 99.0):.2f} | DD=${dd:5.1f}")

print(f"\nCompleted in {time.time()-t0:.1f}s.")

