# -*- coding: utf-8 -*-
"""
R&D Perbaikan 2 PR REF-25 + Penyelarasan Skripsi (1-Stage vs 2-Stage Pure LGBM)
+ Perbaikan PRO REF-26 + Uji Frekuensi Trade Bulanan + Backtest 7 Hari Terakhir MT5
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
from datetime import datetime, timedelta
from itertools import combinations
from lightgbm import LGBMClassifier
from xgboost import XGBClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score, log_loss, brier_score_loss

import ref25_ref26_engine as eng

t0 = time.time()
np.random.seed(42)

# ==============================================================================
# 1. TARIK DATA MT5 & RIWAYAT DEAL 7 HARI TERAKHIR
# ==============================================================================
assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
df_m15 = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 80000))
df_h1  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1,  0, 48000))
df_h4  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4,  0, 15000))
df_dxy = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_M15, 0, 80000))

now_dt = datetime.now()
deals = mt5.history_deals_get(now_dt - timedelta(days=8), now_dt + timedelta(days=1))
print("=== RIWAYAT TRANSAKSI LIVE MT5 (7-8 HARI TERAKHIR) ===")
mt5_summary = {}
if deals:
    df_d = pd.DataFrame([d._asdict() for d in deals])
    df_d["time_dt"] = pd.to_datetime(df_d["time"], unit="s")
    out_d = df_d[df_d["entry"] == 1].copy()
    for magic, grp in out_d.groupby("magic"):
        w = int((grp["profit"] > 0).sum()); l = int((grp["profit"] <= 0).sum())
        net = float(grp["profit"].sum())
        mt5_summary[str(magic)] = {"trades": int(len(grp)), "win": w, "loss": l, "net_usd": round(net, 2)}
        print(f"  Magic {magic}: {len(grp)} closed ({w}W/{l}L, WR {100*w/max(len(grp),1):.1f}%) | Net=${net:+.2f}")
mt5.shutdown()

df_m15 = df_m15[df_m15.index <= df_m15.index[-2]].copy()
df_m15 = df_m15[df_m15.index >= max(df_m15.index[0], df_dxy.index[0])]
dxy_al = pd.merge_asof(
    pd.DataFrame({"time": df_m15.index}).sort_values("time"),
    df_dxy.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

b_all, fcols94, zsb_raw, zss_raw, atr_all = eng.extract_ref25_ref26_features(df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=dxy_al)
mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
b = b_all.iloc[mid24_i:].copy()
atr_u = atr_all[mid24_i:]
n_total = len(b)
oo_i = n_total - 5000
tr_oos = np.arange(0, oo_i - 96)
te_oos = np.arange(oo_i, n_total)
df_oos = b.iloc[te_oos]

# Subset 57 fitur core (sisa FEATS_SKRIPSI_65 di fcols94) vs 94 fitur lengkap
fcols_core57 = [c for c in eng.rmp.FEATS_SKRIPSI_65 if c in fcols94]
print(f"\nDataset: {n_total} bars ({b.index[0]} -> {b.index[-1]}) | OOS={len(te_oos)} (~76.5 hr / 2.55 bln)")
print(f"Features: 94F lengkap | Core-57F (dari 65F Bab III)")

# ==============================================================================
# 2. HELPER ZONE-SL, LABEL, SIMULATOR, & METRIK KESTABILAN
# ==============================================================================
def build_zone_sl(sl_cap_atr=2.2, sl_floor_atr=0.80, min_usd=2.5):
    l_ = b["low"]; h_ = b["high"]; c_ = b["close"]
    sw_lo8 = l_.rolling(8, min_periods=1).min().values
    sw_hi8 = h_.rolling(8, min_periods=1).max().values
    cv = c_.values.astype(float)
    zb = np.clip((cv - sw_lo8) + 0.30 * atr_u, np.maximum(sl_floor_atr * atr_u, min_usd), sl_cap_atr * atr_u)
    zs = np.clip((sw_hi8 - cv) + 0.30 * atr_u, np.maximum(sl_floor_atr * atr_u, min_usd), sl_cap_atr * atr_u)
    return zb, zs

def build_labels(zb, zs, rr_list=(1.0, 1.5, 2.0), h=48, friction=0.35):
    cl = b["close"].values.astype(float); hi = b["high"].values.astype(float); lo = b["low"].values.astype(float)
    y3m, bwm, swm, bm = {}, {}, {}, {}
    for rr in rr_list:
        tb = np.maximum(zb * rr, 1.0 * atr_u); ts = np.maximum(zs * rr, 1.0 * atr_u)
        y3 = np.zeros(n_total, dtype=int); bw = np.zeros(n_total, dtype=bool); sw = np.zeros(n_total, dtype=bool)
        for i in range(n_total - h):
            c0 = cl[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
            for k in range(1, h + 1):
                if lo[i + k] <= c0 - zb[i]: bh = -1; bk = k; break
                if hi[i + k] >= c0 + tb[i]: bh =  1; bk = k; break
            for k in range(1, h + 1):
                if hi[i + k] >= c0 + zs[i]: sh = -1; sk = k; break
                if lo[i + k] <= c0 - ts[i]: sh =  1; sk = k; break
            bw[i] = (bh == 1) if bh != 0 else ((cl[i + h] - c0 - friction) > 0.0)
            sw[i] = (sh == 1) if sh != 0 else ((c0 - cl[i + h] - friction) > 0.0)
            if bh == 1 and sh != 1: y3[i] = 1
            elif sh == 1 and bh != 1: y3[i] = 2
            elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2
        y3m[rr] = y3; bwm[rr] = bw; swm[rr] = sw; bm[rr] = (tb, zb, ts, zs)
    return y3m, bwm, swm, bm

def run_trades(df_s, sig, tp, sl, h=None, cooldown=0):
    c_ = df_s["close"].values; h_ = df_s["high"].values; l_ = df_s["low"].values
    raw = []; bars = []; sides = []; outcomes = []
    i = 0; n = len(c_)
    while i < n - 1:
        s = int(sig[i])
        if s == 0: i += 1; continue
        en = c_[i]; td = float(tp[i]); sd = float(sl[i])
        end = (n - 1) if h is None else min(n - 1, i + h)
        ex = end; rp = (c_[end] - en) if s == 1 else (en - c_[end]); out = "TM"
        for j in range(i + 1, end + 1):
            if s == 1:
                if l_[j] <= en - sd: rp = -sd; ex = j; out = "SL"; break
                if h_[j] >= en + td: rp =  td; ex = j; out = "TP"; break
            else:
                if h_[j] >= en + sd: rp = -sd; ex = j; out = "SL"; break
                if l_[j] <= en - td: rp =  td; ex = j; out = "TP"; break
        raw.append(rp); bars.append(i); sides.append("BUY" if s == 1 else "SELL"); outcomes.append(out)
        i = ex + 1 + cooldown
    return np.array(raw, dtype=float), np.array(bars, dtype=int), sides, outcomes

def summ(raw, friction=0.35):
    if len(raw) == 0:
        return dict(trades=0, win=0, loss=0, wr=0.0, pnl=0.0, pf=0.0, dd=0.0, tr_mo=0.0)
    a = raw - friction
    eq = np.cumsum(a)
    pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    w = int((a > 0).sum()); l = int((a <= 0).sum())
    ws = float(a[a > 0].sum()); ls = float(-a[a <= 0].sum())
    return dict(
        trades=int(len(a)), win=w, loss=l,
        wr=round(100.0 * w / len(a), 2),
        pnl=round(float(a.sum()), 2),
        pf=round(ws / ls if ls > 1e-9 else 99.0, 2),
        dd=round(float(np.max(np.maximum(0.0, pk - eq))), 2),
        tr_mo=round(len(a) / 2.55, 1),
    )

def mc_test(raw, friction=0.35, n_iter=10000):
    if len(raw) < 5:
        return dict(med=0.0, var95=0.0, prob=0.0, ror250=100.0, ror150=100.0)
    rng = np.random.default_rng(42)
    a = raw - friction; n = len(a)
    idx = rng.integers(0, n, size=(n_iter, n))
    smp = a[idx]; tot = smp.sum(axis=1); cum = np.cumsum(smp, axis=1)
    pks = np.maximum.accumulate(np.concatenate([np.zeros((n_iter, 1)), cum], axis=1), axis=1)[:, 1:]
    dds = np.max(np.maximum(0.0, pks - cum), axis=1)
    return dict(
        med=round(float(np.median(tot)), 2),
        var95=round(float(np.percentile(dds, 95)), 2),
        prob=round(100.0 * float((tot > 0).mean()), 2),
        ror250=round(100.0 * float((dds >= 250.0).mean()), 2),
        ror150=round(100.0 * float((dds >= 150.0).mean()), 2),
    )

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
            slp = slope[bi]; atv = atr_s[bi]
            chp = (abs(slp) < 0.0010) or (atv < 0.85 * atr_m)
            if rn == "Chop": msk[k] = chp
            elif rn == "Bull": msk[k] = (not chp) and (slp >= 0.0010)
            else: msk[k] = (not chp) and (slp <= -0.0010)
        out[rn] = summ(raw[msk], friction)["pnl"]
    return out

def ml_metrics(y_true, p3):
    yp = np.argmax(p3, axis=1)
    msk = np.isin(y_true, [1, 2])
    yd = (y_true[msk] == 1).astype(int)
    pd_ = p3[msk, 1] / np.maximum(p3[msk, 1] + p3[msk, 2], 1e-9)
    return dict(
        acc=round(accuracy_score(y_true, yp) * 100, 2),
        f1=round(f1_score(y_true, yp, average="macro") * 100, 2),
        ovr_auc=round(roc_auc_score(y_true, p3, multi_class="ovr", average="macro"), 4),
        dir_auc=round(roc_auc_score(yd, pd_), 4),
        ll=round(log_loss(y_true, np.clip(p3, 1e-6, 1 - 1e-6)), 4),
    )

wf_splits = [
    (0, int(n_total * 0.45), int(n_total * 0.60)),
    (0, int(n_total * 0.60), int(n_total * 0.75)),
    (0, int(n_total * 0.75), int(n_total * 0.90)),
    (0, oo_i, n_total),
]

P_LGBM_M = dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025,
                max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1,
                colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)
P_LGBM_B = dict(objective="binary", n_estimators=200, learning_rate=0.025,
                max_depth=4, num_leaves=14, min_child_samples=60, subsample=0.8, subsample_freq=1,
                colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)
P_XGB_M  = dict(objective="multi:softprob", num_class=3, n_estimators=180, learning_rate=0.03,
                max_depth=4, min_child_weight=50, subsample=0.8, colsample_bytree=0.6,
                reg_alpha=2.0, reg_lambda=6.0, tree_method="hist", n_jobs=-1, verbosity=0, random_state=42)
P_XGB_B  = dict(objective="binary:logistic", n_estimators=160, learning_rate=0.03,
                max_depth=4, min_child_weight=45, subsample=0.8, colsample_bytree=0.6,
                reg_alpha=2.0, reg_lambda=6.0, tree_method="hist", n_jobs=-1, verbosity=0, random_state=42)

# ==============================================================================
# EKSPERIMEN 1: 1-STAGE PURE LIGHTGBM (SEDERHANA, 100% LINEAR SKRIPSI) VS 2-STAGE
# ==============================================================================
print("\n" + "="*105)
print("EKSPERIMEN 1: UJI 1-STAGE PURE LIGHTGBM (SEDERHANA & LINEAR SKRIPSI) PADA ZONE-SL CAP BERBEDA")
print("="*105)

X94 = b[fcols94].values.astype(float)
X57 = b[fcols_core57].values.astype(float)
gk_all = b["GK_Vol_Ratio"].values
gk_oos = gk_all[te_oos]

for cap_atr, f_name, Xuse in [(1.50, "94F", X94), (1.35, "94F", X94), (1.50, "Core57F", X57)]:
    zb_c, zs_c = build_zone_sl(sl_cap_atr=cap_atr, sl_floor_atr=0.75, min_usd=2.5)
    y3c, bwc, swc, bmc = build_labels(zb_c, zs_c, rr_list=(1.5, 2.0), h=48)
    for rr_t in [1.5, 2.0]:
        clf = LGBMClassifier(**P_LGBM_M).fit(Xuse[tr_oos], y3c[rr_t][tr_oos])
        p_oos = clf.predict_proba(Xuse[te_oos])
        mlm = ml_metrics(y3c[rr_t][te_oos], p_oos)
        tb_o, sb_o, ts_o, ss_o = [arr[te_oos] for arr in bmc[rr_t]]
        print(f"\n[1-Stage LGBM | {f_name} | SL_Cap={cap_atr}xATR | Label RR={rr_t}] ML: {mlm}")
        # Selective Confidence Threshold tau & margin
        for mg in [0.04, 0.08, 0.12]:
            for gk_t in [0.75, 0.85]:
                sg = np.where((p_oos[:, 1] - p_oos[:, 2] >= mg) & (gk_oos >= gk_t), 1,
                              np.where((p_oos[:, 2] - p_oos[:, 1] >= mg) & (gk_oos >= gk_t), -1, 0))
                tpa = np.where(sg == 1, tb_o, ts_o); sla = np.where(sg == 1, sb_o, ss_o)
                rw, brs, _, _ = run_trades(df_oos, sg, tpa, sla, h=None)
                s = summ(rw, 0.35)
                if s["trades"] < 40: continue
                mc = mc_test(rw, 0.35, 5000)
                # 4-Fold WFA
                wfa = []
                for ts_, te_, ve_ in wf_splits:
                    cm = LGBMClassifier(**P_LGBM_M).fit(Xuse[np.arange(ts_, te_ - 96)], y3c[rr_t][np.arange(ts_, te_ - 96)])
                    pw = cm.predict_proba(Xuse[np.arange(te_, ve_)])
                    gkw = gk_all[np.arange(te_, ve_)]
                    sw_ = np.where((pw[:, 1] - pw[:, 2] >= mg) & (gkw >= gk_t), 1,
                                   np.where((pw[:, 2] - pw[:, 1] >= mg) & (gkw >= gk_t), -1, 0))
                    tbw, sbw, tsw, ssw = [arr[np.arange(te_, ve_)] for arr in bmc[rr_t]]
                    rww, _, _, _ = run_trades(b.iloc[np.arange(te_, ve_)], sw_, np.where(sw_ == 1, tbw, tsw), np.where(sw_ == 1, sbw, ssw), h=None)
                    wfa.append(summ(rww, 0.35)["pnl"])
                reg = regime_test(df_oos, rw, brs, 0.35)
                print(f"  mg={mg:.2f} gk>={gk_t:.2f} | OOS {s['trades']:>3}tr ({s['win']}W/{s['loss']}L, {s['tr_mo']}/bln) WR {s['wr']:>5.1f}% Net ${s['pnl']:>+7.2f} PF {s['pf']:>4.2f} DD ${s['dd']:>6.2f} | MC VaR95=${mc['var95']:.0f} P(>0)={mc['prob']}% | WFA {sum(x>0 for x in wfa)}/4 {[round(x,0) for x in wfa]} | Reg={reg}")

# ==============================================================================
# EKSPERIMEN 2: PERBAIKAN 2-STAGE DENGAN EV_R (RASIO EV/SL SKALA BEBAS) + SL CAP
# ==============================================================================
print("\n" + "="*105)
print("EKSPERIMEN 2: PERBAIKAN REF-25 (PURE LGBM) & REF-26 (LGBM+XGB / ENSEMBLE) MEMAKAI EV_R = EV/SL & SL CAP")
print("="*105)

def fit_2stage_evr(Xmat, tr_i, te_i, y3m_s, bwm_s, swm_s, bm_s, mode="lgbm", purge=96):
    # mode: 'lgbm' (REF-25 fixed) | 'lgbm_xgb' (Sibindi 60/40) | 'lgbm_xgb_lr' (50/35/15 smooth linear)
    Xtr = Xmat[tr_i]; Xte = Xmat[te_i]; y15 = y3m_s[1.5][tr_i]
    ntr = len(tr_i); fs = ntr // 4; oof = np.zeros((ntr, 3))
    for k in range(4):
        s, e = k * fs, (k + 1) * fs if k < 3 else ntr
        ti = [j for j in range(ntr) if j < max(0, s - purge) or j >= min(ntr, e + purge)]
        p1 = LGBMClassifier(**P_LGBM_M).fit(Xtr[ti], y15[ti]).predict_proba(Xtr[s:e])
        if mode == "lgbm":
            oof[s:e] = p1
        elif mode == "lgbm_xgb":
            p2 = XGBClassifier(**P_XGB_M).fit(Xtr[ti], y15[ti]).predict_proba(Xtr[s:e])
            oof[s:e] = 0.60 * p1 + 0.40 * p2
        else:
            p2 = XGBClassifier(**P_XGB_M).fit(Xtr[ti], y15[ti]).predict_proba(Xtr[s:e])
            sc = StandardScaler(); xs_t = sc.fit_transform(Xtr[ti]); xs_v = sc.transform(Xtr[s:e])
            lr = LogisticRegression(C=0.05, max_iter=300).fit(xs_t, y15[ti])
            oof[s:e] = 0.50 * p1 + 0.35 * p2 + 0.15 * lr.predict_proba(xs_v)

    m1 = LGBMClassifier(**P_LGBM_M).fit(Xtr, y15)
    pt1 = m1.predict_proba(Xte)
    if mode == "lgbm":
        pte = pt1
    elif mode == "lgbm_xgb":
        m2 = XGBClassifier(**P_XGB_M).fit(Xtr, y15)
        pte = 0.60 * pt1 + 0.40 * m2.predict_proba(Xte)
    else:
        m2 = XGBClassifier(**P_XGB_M).fit(Xtr, y15)
        sc = StandardScaler(); xs_tr = sc.fit_transform(Xtr); xs_te = sc.transform(Xte)
        lr = LogisticRegression(C=0.05, max_iter=300).fit(xs_tr, y15)
        pte = 0.50 * pt1 + 0.35 * m2.predict_proba(Xte) + 0.15 * lr.predict_proba(xs_te)

    # Return stage-1 probs too so we can test margin levels!
    dtr = np.where(oof[:, 1] - oof[:, 2] >= 0.04, 1, np.where(oof[:, 2] - oof[:, 1] >= 0.04, -1, 0))
    act = np.where(dtr != 0)[0]
    Xmtr = np.column_stack([Xtr, oof, (dtr == 1).astype(float)])

    # Fit stage-2 models once
    s2_mods = {}
    for rr in (1.0, 1.5, 2.0):
        ym = np.where(dtr == 1, bwm_s[rr][tr_i].astype(int), np.where(dtr == -1, swm_s[rr][tr_i].astype(int), 0))
        bl = LGBMClassifier(**P_LGBM_B).fit(Xmtr[act], ym[act])
        bx = XGBClassifier(**P_XGB_B).fit(Xmtr[act], ym[act]) if mode != "lgbm" else None
        s2_mods[rr] = (bl, bx)

    def eval_with_margin(mg):
        dte = np.where(pte[:, 1] - pte[:, 2] >= mg, 1, np.where(pte[:, 2] - pte[:, 1] >= mg, -1, 0))
        Xmte = np.column_stack([Xte, pte, (dte == 1).astype(float)])
        ev_mat = np.zeros((len(te_i), 3)); evr_mat = np.zeros((len(te_i), 3)); tps, sls = {}, {}
        for ri, rr in enumerate((1.0, 1.5, 2.0)):
            bl, bx = s2_mods[rr]
            pm = bl.predict_proba(Xmte)[:, 1] if bx is None else (0.55 * bl.predict_proba(Xmte)[:, 1] + 0.45 * bx.predict_proba(Xmte)[:, 1])
            tb_e, sb_e, ts_e, ss_e = [arr[te_i] for arr in bm_s[rr]]
            tpa = np.where(dte == 1, tb_e, ts_e); sla = np.where(dte == 1, sb_e, ss_e)
            tps[ri] = tpa; sls[ri] = sla
            ev = pm * tpa - (1.0 - pm) * sla - 0.35
            ev_mat[:, ri] = ev
            evr_mat[:, ri] = ev / np.maximum(sla, 1.0)
        bri = np.argmax(evr_mat, axis=1)
        return pte, dte, np.choose(bri, [ev_mat[:, r] for r in range(3)]), np.choose(bri, [evr_mat[:, r] for r in range(3)]), np.choose(bri, [tps[r] for r in range(3)]), np.choose(bri, [sls[r] for r in range(3)])

    return eval_with_margin

for cap_atr in [1.50, 1.35]:
    zb_e, zs_e = build_zone_sl(sl_cap_atr=cap_atr, sl_floor_atr=0.75, min_usd=2.5)
    y3e, bwe, swe, bme = build_labels(zb_e, zs_e, rr_list=(1.0, 1.5, 2.0), h=48)
    for mname in ["lgbm", "lgbm_xgb", "lgbm_xgb_lr"]:
        fn_oos = fit_2stage_evr(X94, tr_oos, te_oos, y3e, bwe, swe, bme, mode=mname)
        wf_fns = [fit_2stage_evr(X94, np.arange(ts_, te_ - 96), np.arange(te_, ve_), y3e, bwe, swe, bme, mode=mname) for ts_, te_, ve_ in wf_splits]
        print(f"\n--- Cap={cap_atr}xATR | Mode={mname} ---")
        for mg in [0.04, 0.08]:
            pte, d_o, ev_o, evr_o, tp_o, sl_o = fn_oos(mg)
            wf_evals = [wf_fn(mg) for wf_fn in wf_fns]
            for evr_thr in [0.00, 0.04, 0.08, 0.12]:
                sg_o = np.where((d_o != 0) & (evr_o >= evr_thr) & (gk_oos >= 0.75), d_o, 0)
                rw, brs, _, _ = run_trades(df_oos, sg_o, tp_o, sl_o, h=None)
                s = summ(rw, 0.35)
                if s["trades"] < 50: continue
                wfa = []
                for (ts_, te_, ve_), (_, dw, evw, evrw, tpw, slw) in zip(wf_splits, wf_evals):
                    va_w = np.arange(te_, ve_)
                    sgw = np.where((dw != 0) & (evrw >= evr_thr) & (gk_all[va_w] >= 0.75), dw, 0)
                    rww, _, _, _ = run_trades(b.iloc[va_w], sgw, tpw, slw, h=None)
                    wfa.append(summ(rww, 0.35)["pnl"])
                mc = mc_test(rw, 0.35, 5000)
                reg = regime_test(df_oos, rw, brs, 0.35)
                print(f"  mg={mg:.2f} EVR>={evr_thr:.2f} | OOS {s['trades']:>3}tr ({s['win']}W/{s['loss']}L, {s['tr_mo']}/bln) WR {s['wr']:>5.1f}% Net ${s['pnl']:>+7.2f} PF {s['pf']:>4.2f} DD ${s['dd']:>6.2f} | MC VaR95=${mc['var95']:.0f} P(>0)={mc['prob']}% | WFA {sum(x>0 for x in wfa)}/4 {[round(x,0) for x in wfa]} (Sum ${sum(wfa):+.0f}) | Reg={reg}")

# ==============================================================================
# EKSPERIMEN 3: BACKTEST STRICT 7 HARI TERAKHIR (OOS-UNSEEN REF-25)
# ==============================================================================
print("\n" + "="*105)
print("EKSPERIMEN 3: BACKTEST STRICT OOS 7 HARI TERAKHIR (REF-25 CURRENT + DETAIL KEPUTUSAN)")
print("="*105)
zb_cur, zs_cur = zsb_raw[mid24_i:], zss_raw[mid24_i:]
y3cur, bwcur, swcur, bmcur = build_labels(zb_cur, zs_cur, rr_list=(1.0, 1.5, 2.0), h=48)
fn_cur = fit_2stage_evr(X94, tr_oos, te_oos, y3cur, bwcur, swcur, bmcur, mode="lgbm")
_, d_cur, ev_cur, _, tp_cur, sl_cur = fn_cur(0.08)

last7_dt = b.index[-1] - pd.Timedelta(days=7)
mask7 = b.index[te_oos] >= last7_dt
df_7d = df_oos[mask7]
sg7_ev040 = np.where((d_cur[mask7] != 0) & (ev_cur[mask7] >= 0.40) & (gk_oos[mask7] >= 0.75), d_cur[mask7], 0)
rw7_ntc, br7, sd7, out7 = run_trades(df_7d, sg7_ev040, tp_cur[mask7], sl_cur[mask7], h=None)
s7_ntc = summ(rw7_ntc, 0.35)
print(f"Window 7 Hari Terakhir ({df_7d.index[0]} -> {df_7d.index[-1]}, {len(df_7d)} bar M15):")
print(f"  REF-25 Strict-OOS (EV>=$0.40, NoTimeCut): {s7_ntc}")
print(f"  Bar BUY signal={int((sg7_ev040==1).sum())}, Bar SELL signal={int((sg7_ev040==-1).sum())}, Bar HOLD/STANDBY={int((sg7_ev040==0).sum())}")
for idx_t, (bi, sdd, ot, rp) in enumerate(zip(br7, sd7, out7, rw7_ntc), 1):
    print(f"    T#{idx_t:02d} {df_7d.index[bi]} | {sdd:<4} @ ${df_7d['close'].iloc[bi]:.2f} | TP=${tp_cur[mask7][bi]:.2f} SL=${sl_cur[mask7][bi]:.2f} -> {ot} Net=${rp-0.35:+.2f}")

print(f"\nCompleted R&D in {time.time()-t0:.1f}s.")

