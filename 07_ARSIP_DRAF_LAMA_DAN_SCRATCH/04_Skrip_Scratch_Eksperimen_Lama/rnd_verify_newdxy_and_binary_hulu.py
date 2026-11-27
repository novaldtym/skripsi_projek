# -*- coding: utf-8 -*-
"""
Focused Follow-Up Verification:
  Part A: Full 5-Stability-Test Showdown + 7-Day MT5 Replay for:
          - NewDXY-All (97F)
          - NewDXY + 4Interact (101F)
          - OldDXY + 4Interact (98F)
          across Opsi 1 Scale-Inv, Opsi 3 Pct 0.35%, Opsi 3 Pct 0.40% (Skripsi & PRO-V26).
  Part B: Focused Upstream "Hulu" WR Investigation on Winning Feature Set:
          - Separate Binary Classifiers P(Buy Hits TP) & P(Sell Hits TP) vs Multiclass Margin
          - Sweep across RR 1:1.0, 1:1.25, 1:1.5, 1:2.0 + 4-Fold WFA verification on top candidates.
Saves results -> scratch/rnd_newdxy_hulu_final.json
"""
import os, sys, json, time, warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE)

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from itertools import combinations
from lightgbm import LGBMClassifier
from xgboost import XGBClassifier
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score, log_loss

import ref25_ref26_engine as eng

t0 = time.time()
np.random.seed(42)

# ==============================================================================
# 1. LOAD MT5 DATA (IDENTICAL SPLIT)
# ==============================================================================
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

b_all, fcols94, _, _, atr_all = eng.extract_ref25_ref26_features(df_m15, df_h1=df_h1_raw, df_h4=df_h4_raw, df_dxy=dxy_al)
mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
b = b_all.iloc[mid24_i:].copy()
atr_u = atr_all[mid24_i:]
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

OLD_DXY_FEATS = [c for c in fcols94 if "DXY" in c and not c.startswith("Macro_")]
NON_DXY_85    = [c for c in fcols94 if c not in OLD_DXY_FEATS]

# Build Upgraded Causal DXY Frame
def build_upgraded_dxy_frame(df_b, dxy_m15_al, dxy_h1, dxy_h4):
    idx = df_b.index
    dc = dxy_m15_al["close"].reindex(idx, method="ffill").ffill().astype(float)
    dh = dxy_m15_al["high"].reindex(idx, method="ffill").ffill().astype(float)
    dl = dxy_m15_al["low"].reindex(idx, method="ffill").ffill().astype(float)
    dpc = dc.shift(1).fillna(dc)
    dtr = pd.concat([dh - dl, (dh - dpc).abs(), (dl - dpc).abs()], axis=1).max(axis=1)
    datr = dtr.ewm(alpha=1.0/14.0, adjust=False).mean() + 1e-6

    out = pd.DataFrame(index=idx)
    for col in ["DXY_Struct_Bias", "DXY_Dist_Support", "DXY_Dist_Resistance", "DXY_RSI_14"]:
        out[col] = df_b[col].values

    def htf_dxy_z(htf_df, name):
        hc = htf_df["close"].shift(1)
        hh = htf_df["high"].shift(1); hl = htf_df["low"].shift(1); hpc = hc.shift(1)
        htr = pd.concat([hh - hl, (hh - hpc).abs(), (hl - hpc).abs()], axis=1).max(axis=1)
        hatr = htr.ewm(alpha=1.0/14.0, adjust=False).mean() + 1e-6
        hema = hc.ewm(span=20, adjust=False).mean()
        hz = ((hc - hema) / hatr).fillna(0.0)
        ms = pd.merge_asof(
            pd.DataFrame({"time": idx}).sort_values("time"),
            pd.DataFrame({"dt": htf_df.index, name: hz.values}).sort_values("dt"),
            left_on="time", right_on="dt", direction="backward"
        ).set_index("time")[name]
        return ms.reindex(idx).fillna(0.0).values

    out["DXY_H1_Trend_Z"] = htf_dxy_z(dxy_h1, "DXY_H1_Trend_Z")
    out["DXY_H4_Trend_Z"] = htf_dxy_z(dxy_h4, "DXY_H4_Trend_Z")

    xret1 = df_b["close"].pct_change(1).fillna(0.0)
    dret1 = dc.pct_change(1).fillna(0.0)
    out["XAU_DXY_Corr24"] = xret1.rolling(24, min_periods=8).corr(dret1).fillna(-0.3).clip(-1.0, 1.0).values
    xret6 = df_b["close"].pct_change(6).fillna(0.0)
    dret6 = dc.pct_change(6).fillna(0.0)
    xvol6 = xret1.rolling(24, min_periods=8).std() * np.sqrt(6.0) + 1e-6
    dvol6 = dret1.rolling(24, min_periods=8).std() * np.sqrt(6.0) + 1e-6
    out["XAU_DXY_Decouple_Z"] = ((xret6 / xvol6) + (dret6 / dvol6)).clip(-5.0, 5.0).values

    out["DXY_ATR_Impulse_6"] = ((dc - dc.shift(6).fillna(dc)) / datr).clip(-5.0, 5.0).values
    dsw_h = dh.shift(1).rolling(20, min_periods=5).max()
    dsw_l = dl.shift(1).rolling(20, min_periods=5).min()
    out["DXY_Sweep_High_Rec12"] = ((dh > dsw_h) & (dc < dsw_h)).astype(float).rolling(12, min_periods=1).max().fillna(0.0).values
    out["DXY_Sweep_Low_Rec12"]  = ((dl < dsw_l) & (dc > dsw_l)).astype(float).rolling(12, min_periods=1).max().fillna(0.0).values
    dsma20 = dc.rolling(20, min_periods=5).mean()
    dstd20 = dc.rolling(20, min_periods=5).std() + 1e-6
    out["DXY_BB_Pos_20"] = ((dc - (dsma20 - 2.0 * dstd20)) / (4.0 * dstd20)).clip(-0.5, 1.5).fillna(0.5).values
    return out.fillna(0.0)

dxy_new_df = build_upgraded_dxy_frame(b, dxy_al, df_dxy_h1, df_dxy_h4)
NEW_DXY_12 = list(dxy_new_df.columns)

def add_4_interact(src_df, dxy_h1_series):
    df_out = src_df.copy()
    df_out["Interact_MTF_ATR_Body"]  = b["MTF_Trend_Align"].values * b["Body_ATR_Signed"].values
    df_out["Interact_DXY_Macro_Sync"] = dxy_h1_series * b["Macro_DXY_Shock_ZScore"].values
    df_out["Interact_GK_VWAP_Tension"] = b["GK_Vol_Ratio"].values * b["VWAP_Session_Z"].values
    df_out["Interact_MTF_Slanted"]    = b["MTF_Trend_Align"].values * (b["Slanted_Position"].values - 0.5)
    return df_out

INT4 = ["Interact_MTF_ATR_Body", "Interact_DXY_Macro_Sync", "Interact_GK_VWAP_Tension", "Interact_MTF_Slanted"]

df_newdxy97  = pd.concat([b[NON_DXY_85], dxy_new_df, b[["open", "high", "low", "close"]]], axis=1)
fcols_new97  = NON_DXY_85 + NEW_DXY_12
df_newdxy101 = add_4_interact(df_newdxy97, dxy_new_df["DXY_H1_Trend_Z"].values)
fcols_new101 = fcols_new97 + INT4
df_olddxy98  = add_4_interact(b, dxy_new_df["DXY_H1_Trend_Z"].values)
fcols_old98  = fcols94 + INT4

sw_lo8 = b["low"].rolling(8, min_periods=1).min().values
sw_hi8 = b["high"].rolling(8, min_periods=1).max().values

def build_zone_sl(sl_cap_atr=1.50, sl_floor_atr=0.75, min_usd=2.5, max_usd=None, max_pct=None):
    upper = sl_cap_atr * atr_u
    if max_usd is not None: upper = np.minimum(upper, max_usd)
    if max_pct is not None: upper = np.minimum(upper, max_pct * cl_all)
    lower = np.maximum(sl_floor_atr * atr_u, min_usd)
    upper = np.maximum(upper, lower)
    zb = np.clip((cl_all - sw_lo8) + 0.30 * atr_u, lower, upper)
    zs = np.clip((sw_hi8 - cl_all) + 0.30 * atr_u, lower, upper)
    return zb, zs

def build_labels(zb, zs, rr=2.0, h=48):
    tb = np.maximum(zb * rr, 0.75 * rr * atr_u) if rr < 1.5 else np.maximum(zb * rr, 1.0 * atr_u)
    ts = np.maximum(zs * rr, 0.75 * rr * atr_u) if rr < 1.5 else np.maximum(zs * rr, 1.0 * atr_u)
    y3 = np.zeros(n_total, dtype=int)
    yb = np.zeros(n_total, dtype=int)
    ys = np.zeros(n_total, dtype=int)
    for i in range(n_total - h):
        c0 = cl_all[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
        for k in range(1, h + 1):
            if lo_all[i + k] <= c0 - zb[i]: bh = -1; bk = k; break
            if hi_all[i + k] >= c0 + tb[i]: bh =  1; bk = k; break
        for k in range(1, h + 1):
            if hi_all[i + k] >= c0 + zs[i]: sh = -1; sk = k; break
            if lo_all[i + k] <= c0 - ts[i]: sh =  1; sk = k; break
        yb[i] = 1 if bh == 1 else 0
        ys[i] = 1 if sh == 1 else 0
        if bh == 1 and sh != 1: y3[i] = 1
        elif sh == 1 and bh != 1: y3[i] = 2
        elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2
    return y3, yb, ys, tb, zb, ts, zs

def run_trades(df_s, sig, tp, sl, h=None):
    c_ = df_s["close"].values; h_ = df_s["high"].values; l_ = df_s["low"].values
    raw = []; bars = []; tps_u = []; sls_u = []
    i = 0; n = len(c_)
    while i < n - 1:
        s = int(sig[i])
        if s == 0: i += 1; continue
        en = c_[i]; td = float(tp[i]); sd = float(sl[i])
        end = (n - 1) if h is None else min(n - 1, i + h)
        ex = end; rp = (c_[end] - en) if s == 1 else (en - c_[end])
        for j in range(i + 1, end + 1):
            if s == 1:
                if l_[j] <= en - sd: rp = -sd; ex = j; break
                if h_[j] >= en + td: rp =  td; ex = j; break
            else:
                if h_[j] >= en + sd: rp = -sd; ex = j; break
                if l_[j] <= en - td: rp =  td; ex = j; break
        raw.append(rp); bars.append(i); tps_u.append(td); sls_u.append(sd)
        i = ex + 1
    return np.array(raw, dtype=float), np.array(bars, dtype=int), np.array(tps_u, dtype=float), np.array(sls_u, dtype=float)

def summ(raw, friction=0.35):
    if len(raw) == 0: return dict(trades=0, win=0, loss=0, wr=0.0, pnl=0.0, pf=0.0, dd=0.0, tr_mo=0.0)
    a = raw - friction; eq = np.cumsum(a); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    w = int((a > 0).sum()); l = int((a <= 0).sum())
    ws = float(a[a > 0].sum()); ls = float(-a[a <= 0].sum())
    return dict(trades=int(len(a)), win=w, loss=l, wr=round(100.0 * w / len(a), 2), pnl=round(float(a.sum()), 2),
                pf=round(ws / ls if ls > 1e-9 else 99.0, 2), dd=round(float(np.max(np.maximum(0.0, pk - eq))), 2),
                tr_mo=round(len(a) / 2.55, 1))

def mc_test(raw, friction=0.35, n_iter=10000):
    if len(raw) < 5: return dict(med=0.0, var95=0.0, prob=0.0, ror250=100.0)
    rng = np.random.default_rng(42); a = raw - friction; n = len(a)
    idx = rng.integers(0, n, size=(n_iter, n)); smp = a[idx]; tot = smp.sum(axis=1); cum = np.cumsum(smp, axis=1)
    pks = np.maximum.accumulate(np.concatenate([np.zeros((n_iter, 1)), cum], axis=1), axis=1)[:, 1:]
    dds = np.max(np.maximum(0.0, pks - cum), axis=1)
    return dict(med=round(float(np.median(tot)), 2), var95=round(float(np.percentile(dds, 95)), 2),
                prob=round(100.0 * float((tot > 0).mean()), 2), ror250=round(100.0 * float((dds >= 250.0).mean()), 2))

def regime_test(df_s, raw, bars_idx, friction=0.35):
    if len(raw) == 0: return {}
    ema50 = df_s["close"].ewm(span=50, adjust=False).mean().values
    slope = (ema50 - pd.Series(ema50).shift(12).fillna(ema50[0]).values) / np.maximum(df_s["close"].values, 1.0)
    h_ = df_s["high"]; l_ = df_s["low"]; pc = df_s["close"].shift(1)
    atr_s = pd.concat([h_ - l_, (h_ - pc).abs(), (l_ - pc).abs()], axis=1).max(axis=1).ewm(alpha=1.0/14.0, adjust=False).mean().values
    atr_m = float(np.median(atr_s))
    out = {}
    for rn in ["Bull", "Bear", "Chop"]:
        msk = np.zeros(len(bars_idx), dtype=bool)
        for k, bi in enumerate(bars_idx):
            slp = slope[bi]; atv = atr_s[bi]; chp = (abs(slp) < 0.0010) or (atv < 0.85 * atr_m)
            if rn == "Chop": msk[k] = chp
            elif rn == "Bull": msk[k] = (not chp) and (slp >= 0.0010)
            else: msk[k] = (not chp) and (slp <= -0.0010)
        out[rn] = summ(raw[msk], friction)["pnl"]
    return out

def ml_metrics(y_true, p3):
    yp = np.argmax(p3, axis=1); msk = np.isin(y_true, [1, 2]); yd = (y_true[msk] == 1).astype(int)
    pd_ = p3[msk, 1] / np.maximum(p3[msk, 1] + p3[msk, 2], 1e-9)
    return dict(acc=round(accuracy_score(y_true, yp) * 100, 2), f1=round(f1_score(y_true, yp, average="macro") * 100, 2),
                ovr_auc=round(roc_auc_score(y_true, p3, multi_class="ovr", average="macro"), 4),
                dir_auc=round(roc_auc_score(yd, pd_), 4), ll=round(log_loss(y_true, np.clip(p3, 1e-6, 1 - 1e-6)), 4))

P_LGBM_M = dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025, max_depth=4, num_leaves=16,
                min_child_samples=70, subsample=0.8, subsample_freq=1, colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0,
                min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)
P_XGB_M  = dict(objective="multi:softprob", num_class=3, n_estimators=180, learning_rate=0.03, max_depth=4, min_child_weight=50,
                subsample=0.8, colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, tree_method="hist", n_jobs=-1, verbosity=0, random_state=42)
P_LGBM_B = dict(objective="binary", n_estimators=220, learning_rate=0.025, max_depth=4, num_leaves=16, min_child_samples=70,
                subsample=0.8, subsample_freq=1, colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, n_jobs=-1, verbose=-1, random_state=42)
wf_splits = [(0, int(n_total * 0.45), int(n_total * 0.60)), (0, int(n_total * 0.60), int(n_total * 0.75)),
             (0, int(n_total * 0.75), int(n_total * 0.90)), (0, oo_i, n_total)]

# ==============================================================================
# PART A: VERIFY FULL 5 TES KESTABILAN FOR NewDXY-All(97F), NewDXY+4Int(101F), OldDXY+4Int(98F)
# ==============================================================================
print("="*105)
print("PART A: 5 TES KESTABILAN PADA NEWDXY-ALL (97F), NEWDXY+4INT (101F), & OLDDXY+4INT (98F)")
print("="*105)

def run_full_5_tests(tag, src_df, fcols_use, max_usd=None, max_pct=None, mg=0.08, gk_t=0.85, is_pro=False):
    zb, zs = build_zone_sl(sl_cap_atr=1.50, sl_floor_atr=0.75, min_usd=2.5, max_usd=max_usd, max_pct=max_pct)
    y3, _, _, tb, sb, ts, ss = build_labels(zb, zs, rr=2.0, h=48)
    X_ = src_df[fcols_use].values.astype(float)

    def fit_pred(tr_ix, va_ix, y_src=y3):
        c1 = LGBMClassifier(**P_LGBM_M).fit(X_[tr_ix], y_src[tr_ix])
        p1 = c1.predict_proba(X_[va_ix])
        if not is_pro: return p1
        c2 = XGBClassifier(**P_XGB_M).fit(X_[tr_ix], y_src[tr_ix])
        return 0.60 * p1 + 0.40 * c2.predict_proba(X_[va_ix])

    po = fit_pred(tr_oos, te_oos)
    mlo = ml_metrics(y3[te_oos], po)
    sg = np.where((po[:, 1] - po[:, 2] >= mg) & (gk_oos >= gk_t), 1, np.where((po[:, 2] - po[:, 1] >= mg) & (gk_oos >= gk_t), -1, 0))
    rw, brs, tpu, slu = run_trades(df_oos, sg, np.where(sg==1, tb[te_oos], ts[te_oos]), np.where(sg==1, sb[te_oos], ss[te_oos]), h=None)
    base = summ(rw, 0.35); base["avg_tp"] = round(float(np.mean(tpu)), 2) if len(tpu) else 0.0; base["avg_sl"] = round(float(np.mean(slu)), 2) if len(slu) else 0.0
    mc = mc_test(rw, 0.35, 10000)
    shocks = {f"${sp:.2f}": summ(rw, sp) for sp in [0.35, 1.00, 1.50, 2.00]}

    wfa = []
    for ts_, te_, ve_ in wf_splits:
        va_w = np.arange(te_, ve_)
        pw = fit_pred(np.arange(ts_, te_ - 96), va_w)
        sw = np.where((pw[:, 1] - pw[:, 2] >= mg) & (gk_all[va_w] >= gk_t), 1, np.where((pw[:, 2] - pw[:, 1] >= mg) & (gk_all[va_w] >= gk_t), -1, 0))
        rww, _, _, _ = run_trades(b.iloc[va_w], sw, np.where(sw==1, tb[va_w], ts[va_w]), np.where(sw==1, sb[va_w], ss[va_w]), h=None)
        wfa.append(summ(rww, 0.35)["pnl"])

    blk = n_total // 6; blks = [np.arange(k * blk, (k + 1) * blk if k < 5 else n_total) for k in range(6)]; cp_pnls = []
    for t1, t2 in combinations(range(6), 2):
        va_c = np.concatenate([blks[t1], blks[t2]])
        exm = np.zeros(n_total, dtype=bool); exm[va_c] = True
        for t in (t1, t2): exm[max(0, blks[t][0] - 96):min(n_total, blks[t][-1] + 96)] = True
        pc = fit_pred(np.where(~exm)[0], va_c)
        sc_ = np.where((pc[:, 1] - pc[:, 2] >= mg) & (gk_all[va_c] >= gk_t), 1, np.where((pc[:, 2] - pc[:, 1] >= mg) & (gk_all[va_c] >= gk_t), -1, 0))
        rc, _, _, _ = run_trades(b.iloc[va_c], sc_, np.where(sc_==1, tb[va_c], ts[va_c]), np.where(sc_==1, sb[va_c], ss[va_c]), h=None)
        cp_pnls.append(summ(rc, 0.35)["pnl"])
    cpa = np.array(cp_pnls); pbo = round(100.0 * float((cpa <= 0).mean()), 1)

    reg = regime_test(df_oos, rw, brs, 0.35)
    rng_d = np.random.default_rng(777); dp = []
    for _ in range(10):
        sh = int(rng_d.integers(500, len(tr_oos) - 500))
        yd = np.zeros(n_total, dtype=int); yd[tr_oos] = np.roll(y3[tr_oos], sh)
        pdm = fit_pred(tr_oos, te_oos, y_src=yd)
        sdm = np.where((pdm[:, 1] - pdm[:, 2] >= mg) & (gk_oos >= gk_t), 1, np.where((pdm[:, 2] - pdm[:, 1] >= mg) & (gk_oos >= gk_t), -1, 0))
        rdm, _, _, _ = run_trades(df_oos, sdm, np.where(sdm==1, tb[te_oos], ts[te_oos]), np.where(sdm==1, sb[te_oos], ss[te_oos]), h=None)
        dp.append(summ(rdm, 0.35)["pnl"])
    da = np.array(dp)

    last7_dt = b.index[-1] - pd.Timedelta(days=7)
    mask7 = b.index[te_oos] >= last7_dt
    df_7d = df_oos[mask7]; sg7 = sg[mask7]
    rw7, _, _, _ = run_trades(df_7d, sg7, np.where(sg7==1, tb[te_oos][mask7], ts[te_oos][mask7]), np.where(sg7==1, sb[te_oos][mask7], ss[te_oos][mask7]), h=None)
    s7 = summ(rw7, 0.35)

    print(f"\n[{tag}] ({len(fcols_use)}F)")
    print(f"  ML OOS: DirAUC={mlo['dir_auc']} LL={mlo['ll']} | OOS: {base['trades']}tr ({base['win']}W/{base['loss']}L, {base['tr_mo']}/bln) WR={base['wr']}% Net=${base['pnl']:+.2f} PF={base['pf']} DD=${base['dd']} (AvgTP=${base['avg_tp']} SL=${base['avg_sl']})")
    print(f"  Tes1 MC: Med=${mc['med']:+.2f} P(>0)={mc['prob']}% VaR95=${mc['var95']} RoR250={mc['ror250']}% | Tes2 Shock$2: ${shocks['$2.00']['pnl']:+.2f} (PF {shocks['$2.00']['pf']})")
    print(f"  Tes3 WFA: {sum(x>0 for x in wfa)}/4+ {[round(x,1) for x in wfa]} Sum=${sum(wfa):+.1f} | Tes4 CPCV: {int((cpa>0).sum())}/15+ PBO={pbo}% Min=${cpa.min():+.1f}")
    print(f"  Tes5 Reg: {reg} | 10-Dummy={int((base['pnl']>da).sum())}/10 | 7-Hari MT5: {s7['trades']}tr ({s7['win']}W/{s7['loss']}L) WR={s7['wr']}% Net=${s7['pnl']:+.2f}")

    return dict(n_feats=len(fcols_use), ml=mlo, base=base, mc=mc, shocks=shocks,
                wfa=dict(pos=sum(x>0 for x in wfa), list=[round(x,2) for x in wfa], sum=round(sum(wfa),2)),
                cpcv=dict(pos=int((cpa>0).sum()), pbo=pbo, mean=round(float(cpa.mean()),2), min=round(float(cpa.min()),2)),
                regime=reg, dummy=dict(beat=int((base["pnl"]>da).sum()), mean=round(float(da.mean()),2)), last7d=s7)

partA = {}
for name, sdf, cols in [("NewDXY_97F", df_newdxy97, fcols_new97),
                        ("NewDXY_101F", df_newdxy101, fcols_new101),
                        ("OldDXY_98F", df_olddxy98, fcols_old98)]:
    partA[f"Skripsi_{name}_Opsi1_ScaleInv"] = run_full_5_tests(f"Skripsi {name} | Opsi 1 Scale-Inv", sdf, cols, max_usd=None, max_pct=None,   is_pro=False)
    partA[f"Skripsi_{name}_Opsi3_Pct035"]   = run_full_5_tests(f"Skripsi {name} | Opsi 3 Pct 0.35%", sdf, cols, max_usd=None, max_pct=0.0035, is_pro=False)
    partA[f"PRO_{name}_Opsi1_ScaleInv"]     = run_full_5_tests(f"PRO-V26 {name} | Opsi 1 Scale-Inv", sdf, cols, max_usd=None, max_pct=None,   is_pro=True)
    partA[f"PRO_{name}_Opsi3_Pct035"]       = run_full_5_tests(f"PRO-V26 {name} | Opsi 3 Pct 0.35%", sdf, cols, max_usd=None, max_pct=0.0035, is_pro=True)

# ==============================================================================
# PART B: SEPARATE BINARY HULU CLASSIFIERS (P_BUY & P_SELL) ACROSS RR 1:1.0..1:2.0
# ==============================================================================
print("\n" + "="*105)
print("PART B: UJI HULU DUAL-BINARY CLASSIFIER (TANPA KOMPETISI CLASS 0) DI RR 1:1.0, 1:1.25, 1:1.5, 1:2.0")
print("="*105)
zb_base, zs_base = build_zone_sl(sl_cap_atr=1.50, sl_floor_atr=0.75, min_usd=2.5)
X101 = df_newdxy101[fcols_new101].values.astype(float)
partB = {}
for rr_t in [1.0, 1.25, 1.5, 2.0]:
    h_u = 32 if rr_t <= 1.25 else 48
    y3, yb, ys, tb, sb, ts, ss = build_labels(zb_base, zs_base, rr=rr_t, h=h_u)
    cb = LGBMClassifier(**P_LGBM_B).fit(X101[tr_oos], yb[tr_oos])
    cs = LGBMClassifier(**P_LGBM_B).fit(X101[tr_oos], ys[tr_oos])
    pb_oo = cb.predict_proba(X101[te_oos])[:, 1]
    ps_oo = cs.predict_proba(X101[te_oos])[:, 1]
    auc_b = round(roc_auc_score(yb[te_oos], pb_oo), 4)
    auc_s = round(roc_auc_score(ys[te_oos], ps_oo), 4)
    rows = []
    # Base-rate of positive outcome differs with R:R (~40-48% for 1:1, ~28-33% for 1:2)
    ths = [0.46, 0.50, 0.53, 0.56, 0.60] if rr_t <= 1.25 else ([0.40, 0.44, 0.48, 0.52] if rr_t == 1.5 else [0.34, 0.38, 0.42, 0.46])
    for th in ths:
        sgb = np.where((pb_oo >= th) & (pb_oo - ps_oo >= 0.06) & (gk_oos >= 0.85), 1,
                       np.where((ps_oo >= th) & (ps_oo - pb_oo >= 0.06) & (gk_oos >= 0.85), -1, 0))
        rw, _, _, _ = run_trades(df_oos, sgb, np.where(sgb==1, tb[te_oos], ts[te_oos]), np.where(sgb==1, sb[te_oos], ss[te_oos]), h=None)
        s_ = summ(rw, 0.35)
        wfa_ = []
        if s_["trades"] >= 35 and s_["pf"] >= 1.15:
            for ts_, te_, ve_ in wf_splits:
                tr_w = np.arange(ts_, te_ - 96); va_w = np.arange(te_, ve_)
                cbw = LGBMClassifier(**P_LGBM_B).fit(X101[tr_w], yb[tr_w])
                csw = LGBMClassifier(**P_LGBM_B).fit(X101[tr_w], ys[tr_w])
                pbw = cbw.predict_proba(X101[va_w])[:, 1]; psw = csw.predict_proba(X101[va_w])[:, 1]
                sgw = np.where((pbw >= th) & (pbw - psw >= 0.06) & (gk_all[va_w] >= 0.85), 1,
                               np.where((psw >= th) & (psw - pbw >= 0.06) & (gk_all[va_w] >= 0.85), -1, 0))
                rww, _, _, _ = run_trades(b.iloc[va_w], sgw, np.where(sgw==1, tb[va_w], ts[va_w]), np.where(sgw==1, sb[va_w], ss[va_w]), h=None)
                wfa_.append(summ(rww, 0.35)["pnl"])
        rows.append(dict(th=th, **s_, wfa=[round(x, 1) for x in wfa_], wfa_pos=sum(x>0 for x in wfa_)))
        wstr = f" | WFA {sum(x>0 for x in wfa_)}/4 {[round(x,0) for x in wfa_]}" if wfa_ else ""
        print(f"  [DualBin RR 1:{rr_t:<4} aucB={auc_b} aucS={auc_s}] P>={th:.2f}: {s_['trades']:>3}tr ({s_['win']}W/{s_['loss']}L, {s_['tr_mo']}/bln) WR={s_['wr']:>5.1f}% Net=${s_['pnl']:>+7.2f} PF={s_['pf']} DD=${s_['dd']}{wstr}")
    partB[str(rr_t)] = dict(auc_b=auc_b, auc_s=auc_s, sweeps=rows)

out_json = os.path.join(BASE, "scratch", "rnd_newdxy_hulu_final.json")
with open(out_json, "w", encoding="utf-8") as f:
    json.dump({"partA_finalists": partA, "partB_dual_binary_hulu": partB}, f, indent=2)

print(f"\nSELESAI dalam {time.time()-t0:.1f}s -> {out_json}")

