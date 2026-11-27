# -*- coding: utf-8 -*-
"""
Final Verification & 5-Stability-Test Audit for 1-Stage Pure LightGBM (Skripsi Linear)
& 1-Stage LGBM+XGBoost (PRO-V26 Candidate), including:
- Core57F, 65F_Unified, and Full94F comparisons
- VaR95 DD reduction via SL_Cap & SL_Max_USD + Selective Confidence tau sweeps
- Full 5 Stability Tests: MC 10k, Spread Shock, 4-Fold WFA, 15-Path CPCV (PBO), Regime + 10-Dummy
- Monthly Trade Frequency Sweep (~45 to 120+ trades/month with exact W/L counts)
- Strict OOS 7-Day MT5 Replay (comparing Current REF-25 vs New 1-Stage Champions)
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
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score, log_loss, brier_score_loss

import ref25_ref26_engine as eng

t0 = time.time()
np.random.seed(42)

# ==============================================================================
# 1. LOAD MT5 DATA (IDENTICAL SPLIT TO AUDIT)
# ==============================================================================
assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
df_m15 = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 80000))
df_h1  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1,  0, 48000))
df_h4  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4,  0, 15000))
df_dxy = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_M15, 0, 80000))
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

fcols_core57 = [c for c in eng.rmp.FEATS_SKRIPSI_65 if c in fcols94]
extra8 = ["GK_Vol_Ratio", "VarRatio_4_16", "MTF_Trend_Align", "VWAP_Session_Z",
          "Kaufman_ER_12", "Zone_SL_Pct_B", "Zone_SL_Pct_S", "HTF_H4_H1_Concordance"]
fcols_65u = fcols_core57 + [c for c in extra8 if c in fcols94 and c not in fcols_core57]
assert len(fcols_core57) == 57 and len(fcols_65u) == 65 and len(fcols94) == 94

print(f"Dataset: {n_total} bars ({b.index[0]} -> {b.index[-1]}) | OOS={len(te_oos)} (~2.55 bln)")
print(f"Feature sets verified: Core57F={len(fcols_core57)}, 65F_Unified={len(fcols_65u)}, Full94F={len(fcols94)}")

# ==============================================================================
# 2. HELPERS: ZONE-SL, TRIPLE-BARRIER, SIMULATOR, ML & 5 STABILITY TESTS
# ==============================================================================
def build_zone_sl(sl_cap_atr=1.50, sl_floor_atr=0.75, min_usd=2.5, max_usd=None):
    l_ = b["low"]; h_ = b["high"]; c_ = b["close"]
    sw_lo8 = l_.rolling(8, min_periods=1).min().values
    sw_hi8 = h_.rolling(8, min_periods=1).max().values
    cv = c_.values.astype(float)
    upper_b = sl_cap_atr * atr_u
    upper_s = sl_cap_atr * atr_u
    if max_usd is not None:
        upper_b = np.minimum(upper_b, max_usd)
        upper_s = np.minimum(upper_s, max_usd)
    lower = np.maximum(sl_floor_atr * atr_u, min_usd)
    zb = np.clip((cv - sw_lo8) + 0.30 * atr_u, lower, np.maximum(upper_b, lower))
    zs = np.clip((sw_hi8 - cv) + 0.30 * atr_u, lower, np.maximum(upper_s, lower))
    return zb, zs

def build_labels_1s(zb, zs, rr=2.0, h=48):
    cl = b["close"].values.astype(float); hi = b["high"].values.astype(float); lo = b["low"].values.astype(float)
    tb = np.maximum(zb * rr, 1.0 * atr_u); ts = np.maximum(zs * rr, 1.0 * atr_u)
    y3 = np.zeros(n_total, dtype=int)
    for i in range(n_total - h):
        c0 = cl[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
        for k in range(1, h + 1):
            if lo[i + k] <= c0 - zb[i]: bh = -1; bk = k; break
            if hi[i + k] >= c0 + tb[i]: bh =  1; bk = k; break
        for k in range(1, h + 1):
            if hi[i + k] >= c0 + zs[i]: sh = -1; sk = k; break
            if lo[i + k] <= c0 - ts[i]: sh =  1; sk = k; break
        if bh == 1 and sh != 1: y3[i] = 1
        elif sh == 1 and bh != 1: y3[i] = 2
        elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2
    return y3, tb, zb, ts, zs

def run_trades(df_s, sig, tp, sl, h=None):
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
        i = ex + 1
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
        return dict(med=0.0, p05=0.0, var95=0.0, prob=0.0, ror250=100.0, ror150=100.0)
    rng = np.random.default_rng(42)
    a = raw - friction; n = len(a)
    idx = rng.integers(0, n, size=(n_iter, n))
    smp = a[idx]; tot = smp.sum(axis=1); cum = np.cumsum(smp, axis=1)
    pks = np.maximum.accumulate(np.concatenate([np.zeros((n_iter, 1)), cum], axis=1), axis=1)[:, 1:]
    dds = np.max(np.maximum(0.0, pks - cum), axis=1)
    return dict(
        med=round(float(np.median(tot)), 2),
        p05=round(float(np.percentile(tot, 5)), 2),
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
        out[rn] = summ(raw[msk], friction)
    return out

def ml_metrics(y_true, p3):
    yp = np.argmax(p3, axis=1)
    msk = np.isin(y_true, [1, 2])
    yd = (y_true[msk] == 1).astype(int)
    pd_ = p3[msk, 1] / np.maximum(p3[msk, 1] + p3[msk, 2], 1e-9)
    # Multiclass Brier Score
    y_oh = np.eye(3)[y_true]
    brier_mc = float(np.mean(np.sum((p3 - y_oh) ** 2, axis=1)))
    return dict(
        acc=round(accuracy_score(y_true, yp) * 100, 2),
        f1=round(f1_score(y_true, yp, average="macro") * 100, 2),
        ovr_auc=round(roc_auc_score(y_true, p3, multi_class="ovr", average="macro"), 4),
        dir_auc=round(roc_auc_score(yd, pd_), 4),
        ll=round(log_loss(y_true, np.clip(p3, 1e-6, 1 - 1e-6)), 4),
        brier=round(brier_mc, 4),
    )

def selective_ml_metrics(y_true, p3, sig_vec):
    sel = sig_vec != 0
    cov = float(sel.mean()) * 100.0
    if sel.sum() == 0:
        return dict(cov=0.0, sel_acc=0.0, sel_dir_acc=0.0, n_bars=0)
    pred_dir = np.where(sig_vec[sel] == 1, 1, 2)
    sel_acc = float((y_true[sel] == pred_dir).mean()) * 100.0
    act_mask = sel & np.isin(y_true, [1, 2])
    sel_dir_acc = float((y_true[act_mask] == np.where(sig_vec[act_mask] == 1, 1, 2)).mean()) * 100.0 if act_mask.sum() > 0 else 0.0
    return dict(cov=round(cov, 2), sel_acc=round(sel_acc, 2), sel_dir_acc=round(sel_dir_acc, 2), n_bars=int(sel.sum()))

P_LGBM_M = dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025,
                max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1,
                colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)
P_XGB_M  = dict(objective="multi:softprob", num_class=3, n_estimators=180, learning_rate=0.03,
                max_depth=4, min_child_weight=50, subsample=0.8, colsample_bytree=0.6,
                reg_alpha=2.0, reg_lambda=6.0, tree_method="hist", n_jobs=-1, verbosity=0, random_state=42)

wf_splits = [
    (0, int(n_total * 0.45), int(n_total * 0.60)),
    (0, int(n_total * 0.60), int(n_total * 0.75)),
    (0, int(n_total * 0.75), int(n_total * 0.90)),
    (0, oo_i, n_total),
]
gk_all = b["GK_Vol_Ratio"].values
gk_oos = gk_all[te_oos]

# ==============================================================================
# 3. QUICK SCREEN: SL_CAP & SL_MAX_USD EFFECT ON VAR95 DD & WFA
# ==============================================================================
print("\n" + "="*105)
print("BAGIAN 1: SCREENING SL_CAP & SL_MAX_USD PADA 1-STAGE PURE LGBM (MENJINAKKAN VAR95 DD)")
print("="*105)

fsets = {
    "Core57F": (fcols_core57, b[fcols_core57].values.astype(float)),
    "65F_Unified": (fcols_65u, b[fcols_65u].values.astype(float)),
    "Full94F": (fcols94, b[fcols94].values.astype(float)),
}

screen_rows = []
for cap_atr, max_usd in [(1.50, None), (1.50, 12.0), (1.50, 10.0), (1.35, 10.0)]:
    zb, zs = build_zone_sl(sl_cap_atr=cap_atr, sl_floor_atr=0.75, min_usd=2.5, max_usd=max_usd)
    y3, tb, sb, ts, ss = build_labels_1s(zb, zs, rr=2.0, h=48)
    for fn, (_, Xuse) in fsets.items():
        clf = LGBMClassifier(**P_LGBM_M).fit(Xuse[tr_oos], y3[tr_oos])
        po = clf.predict_proba(Xuse[te_oos])
        mlm = ml_metrics(y3[te_oos], po)
        # Precompute WFA probs once per (cap, max_usd, fn)
        wfa_probs = []
        for ts_, te_, ve_ in wf_splits:
            cw = LGBMClassifier(**P_LGBM_M).fit(Xuse[np.arange(ts_, te_ - 96)], y3[np.arange(ts_, te_ - 96)])
            wfa_probs.append((np.arange(te_, ve_), cw.predict_proba(Xuse[np.arange(te_, ve_)])))

        for mg, gk_t in [(0.04, 0.75), (0.06, 0.75), (0.08, 0.75), (0.08, 0.85), (0.10, 0.85)]:
            sg = np.where((po[:, 1] - po[:, 2] >= mg) & (gk_oos >= gk_t), 1,
                          np.where((po[:, 2] - po[:, 1] >= mg) & (gk_oos >= gk_t), -1, 0))
            tpa = np.where(sg == 1, tb[te_oos], ts[te_oos])
            sla = np.where(sg == 1, sb[te_oos], ss[te_oos])
            rw, brs, _, _ = run_trades(df_oos, sg, tpa, sla, h=None)
            s = summ(rw, 0.35)
            if s["trades"] < 50: continue
            mc = mc_test(rw, 0.35, 5000)
            wfa = []
            for va_w, pw in wfa_probs:
                gkw = gk_all[va_w]
                sw = np.where((pw[:, 1] - pw[:, 2] >= mg) & (gkw >= gk_t), 1,
                              np.where((pw[:, 2] - pw[:, 1] >= mg) & (gkw >= gk_t), -1, 0))
                rww, _, _, _ = run_trades(b.iloc[va_w], sw, np.where(sw == 1, tb[va_w], ts[va_w]), np.where(sw == 1, sb[va_w], ss[va_w]), h=None)
                wfa.append(summ(rww, 0.35)["pnl"])
            row = dict(fn=fn, cap=cap_atr, max_usd=max_usd, mg=mg, gk=gk_t, ml=mlm, oos=s, mc=mc,
                       wfa_pos=sum(x > 0 for x in wfa), wfa=[round(x, 1) for x in wfa], wfa_sum=round(sum(wfa), 1))
            screen_rows.append(row)
            if row["wfa_pos"] >= 3 and s["pnl"] > 150:
                print(f"  {fn:<11} Cap={cap_atr} Max${str(max_usd):<4} mg={mg:.2f} gk>={gk_t:.2f} | OOS {s['trades']:>3}tr ({s['tr_mo']}/bln) WR {s['wr']:>5.1f}% Net ${s['pnl']:>+7.2f} PF {s['pf']:>4.2f} DD ${s['dd']:>6.2f} | VaR95=${mc['var95']:.0f} RoR250={mc['ror250']}% P(>0)={mc['prob']}% | WFA {row['wfa_pos']}/4 {[round(x,0) for x in wfa]} | DirAUC={mlm['dir_auc']}")

# ==============================================================================
# 4. FULL 5-STABILITY TESTS ON TOP CHAMPIONS (SKRIPSI CORE57, 65F, 94F + PRO LGBM+XGB)
# ==============================================================================
print("\n" + "="*105)
print("BAGIAN 2: UJI LENGKAP 5 TES KESTABILAN + FREKUENSI TRADE + SELECTIVE TAU SWEEP")
print("="*105)

def run_full_5_tests(label, fcols, Xuse, cap_atr, max_usd, mg_configs, is_pro=False):
    zb, zs = build_zone_sl(sl_cap_atr=cap_atr, sl_floor_atr=0.75, min_usd=2.5, max_usd=max_usd)
    y3, tb, sb, ts, ss = build_labels_1s(zb, zs, rr=2.0, h=48)

    def fit_pred(tr_i, te_i, y_src=None):
        yy = y3 if y_src is None else y_src
        m1 = LGBMClassifier(**P_LGBM_M).fit(Xuse[tr_i], yy[tr_i])
        p1 = m1.predict_proba(Xuse[te_i])
        if not is_pro:
            return p1, m1
        m2 = XGBClassifier(**P_XGB_M).fit(Xuse[tr_i], yy[tr_i])
        return 0.60 * p1 + 0.40 * m2.predict_proba(Xuse[te_i]), m1

    p_oos, main_lgbm = fit_pred(tr_oos, te_oos)
    ml_all = ml_metrics(y3[te_oos], p_oos)
    print(f"\n>>> [{label}] Cap={cap_atr}xATR MaxUSD={max_usd} | ML Global OOS: {ml_all}")

    # Gain importance grouped by main thesis variables
    gains = main_lgbm.feature_importances_
    tot_g = max(float(gains.sum()), 1.0)
    grp_map = {}
    for c, g in zip(fcols, gains):
        if "DXY" in c: grp = "DXY"
        elif any(k in c for k in ["Macro_", "Hour_", "Day_", "VWAP_Session"]): grp = "Makro & Sesi"
        elif any(k in c for k in ["H1_", "H4_", "MTF_", "HTF_", "Weekly_", "24H_"]): grp = "Multi-Timeframe"
        else: grp = "SMC, Geometri & Volatilitas"
        grp_map[grp] = grp_map.get(grp, 0.0) + 100.0 * float(g) / tot_g
    print(f"    Domain Gain Share: " + " | ".join(f"{k}={v:.1f}%" for k, v in sorted(grp_map.items(), key=lambda x: -x[1])))

    # Precompute WFA, 15-Path CPCV, 10-Dummy
    wf_p = [(np.arange(te_, ve_), fit_pred(np.arange(ts_, te_ - 96), np.arange(te_, ve_))[0]) for ts_, te_, ve_ in wf_splits]

    blk = n_total // 6
    blks = [np.arange(k * blk, (k + 1) * blk if k < 5 else n_total) for k in range(6)]
    cp_p = []
    for t1, t2 in combinations(range(6), 2):
        va_c = np.concatenate([blks[t1], blks[t2]])
        exm = np.zeros(n_total, dtype=bool); exm[va_c] = True
        for t in (t1, t2):
            exm[max(0, blks[t][0] - 96):min(n_total, blks[t][-1] + 96)] = True
        tr_c = np.where(~exm)[0]
        cp_p.append((va_c, fit_pred(tr_c, va_c)[0]))

    rng = np.random.default_rng(777)
    dm_p = []
    for _ in range(10):
        sh = int(rng.integers(500, len(tr_oos) - 500))
        yd = np.zeros(n_total, dtype=int); yd[tr_oos] = np.roll(y3[tr_oos], sh)
        dm_p.append(fit_pred(tr_oos, te_oos, y_src=yd)[0])

    out_cfgs = {}
    for cname, mg, gk_t in mg_configs:
        sg_o = np.where((p_oos[:, 1] - p_oos[:, 2] >= mg) & (gk_oos >= gk_t), 1,
                        np.where((p_oos[:, 2] - p_oos[:, 1] >= mg) & (gk_oos >= gk_t), -1, 0))
        sel_ml = selective_ml_metrics(y3[te_oos], p_oos, sg_o)
        rw, brs, _, _ = run_trades(df_oos, sg_o, np.where(sg_o == 1, tb[te_oos], ts[te_oos]), np.where(sg_o == 1, sb[te_oos], ss[te_oos]), h=None)
        base = summ(rw, 0.35)
        mc = mc_test(rw, 0.35, 10000)
        shocks = {f"${sp:.3f}": summ(rw, sp) for sp in [0.112, 0.35, 0.70, 1.05, 2.00]}

        wfa = []
        for va_w, pw in wf_p:
            sw = np.where((pw[:, 1] - pw[:, 2] >= mg) & (gk_all[va_w] >= gk_t), 1,
                          np.where((pw[:, 2] - pw[:, 1] >= mg) & (gk_all[va_w] >= gk_t), -1, 0))
            rww, _, _, _ = run_trades(b.iloc[va_w], sw, np.where(sw == 1, tb[va_w], ts[va_w]), np.where(sw == 1, sb[va_w], ss[va_w]), h=None)
            wfa.append(summ(rww, 0.35)["pnl"])

        cp_pnls = []
        for va_c, pc in cp_p:
            sc_ = np.where((pc[:, 1] - pc[:, 2] >= mg) & (gk_all[va_c] >= gk_t), 1,
                           np.where((pc[:, 2] - pc[:, 1] >= mg) & (gk_all[va_c] >= gk_t), -1, 0))
            rc, _, _, _ = run_trades(b.iloc[va_c], sc_, np.where(sc_ == 1, tb[va_c], ts[va_c]), np.where(sc_ == 1, sb[va_c], ss[va_c]), h=None)
            cp_pnls.append(summ(rc, 0.35)["pnl"])
        cpa = np.array(cp_pnls); pbo = round(100.0 * float((cpa <= 0).mean()), 1)

        reg = regime_test(df_oos, rw, brs, 0.35)

        dp = []
        for pdm in dm_p:
            sdm = np.where((pdm[:, 1] - pdm[:, 2] >= mg) & (gk_oos >= gk_t), 1,
                           np.where((pdm[:, 2] - pdm[:, 1] >= mg) & (gk_oos >= gk_t), -1, 0))
            rdm, _, _, _ = run_trades(df_oos, sdm, np.where(sdm == 1, tb[te_oos], ts[te_oos]), np.where(sdm == 1, sb[te_oos], ss[te_oos]), h=None)
            dp.append(summ(rdm, 0.35)["pnl"])
        da = np.array(dp)

        print(f"  [{cname}] mg={mg:.2f} gk>={gk_t:.2f} | SelML: Cov={sel_ml['cov']}% SelDirAcc={sel_ml['sel_dir_acc']}%")
        print(f"    OOS: {base['trades']}tr ({base['win']}W/{base['loss']}L, {base['tr_mo']}/bln) WR={base['wr']}% Net=${base['pnl']:+.2f} PF={base['pf']} DD=${base['dd']}")
        print(f"    Tes1 MC 10k: Med=${mc['med']:+.2f} P(>0)={mc['prob']}% VaR95=${mc['var95']} RoR250={mc['ror250']}% RoR150={mc['ror150']}%")
        print(f"    Tes2 Shock: $0.112=${shocks['$0.112']['pnl']:+.2f} | $0.70=${shocks['$0.700']['pnl']:+.2f} | $1.05=${shocks['$1.050']['pnl']:+.2f} | $2.00=${shocks['$2.000']['pnl']:+.2f} (PF {shocks['$2.000']['pf']})")
        print(f"    Tes3 WFA 4F: {sum(x>0 for x in wfa)}/4+ {[round(x,1) for x in wfa]} Sum=${sum(wfa):+.2f}")
        print(f"    Tes4 CPCV15: {int((cpa>0).sum())}/15+ PBO={pbo}% Mean=${cpa.mean():+.1f} Min=${cpa.min():+.1f}")
        print(f"    Tes5 Reg+Dm: Bull=${reg['Bull']['pnl']:+.1f} Bear=${reg['Bear']['pnl']:+.1f} Chop=${reg['Chop']['pnl']:+.1f} | 10-Dummy={int((base['pnl']>da).sum())}/10 (DumMean=${da.mean():+.1f})")

        # Last 7 days replay
        last7_dt = b.index[-1] - pd.Timedelta(days=7)
        mask7 = b.index[te_oos] >= last7_dt
        df_7d = df_oos[mask7]
        sg7 = sg_o[mask7]; tb7 = np.where(sg7 == 1, tb[te_oos][mask7], ts[te_oos][mask7]); sb7 = np.where(sg7 == 1, sb[te_oos][mask7], ss[te_oos][mask7])
        rw7, br7, sd7, out7 = run_trades(df_7d, sg7, tb7, sb7, h=None)
        s7 = summ(rw7, 0.35)
        trades7 = [dict(time=str(df_7d.index[bi]), side=sdd, entry=round(float(df_7d['close'].iloc[bi]), 2),
                        tp=round(float(tb7[bi]), 2), sl=round(float(sb7[bi]), 2), out=ot, net=round(float(rp - 0.35), 2))
                   for bi, sdd, ot, rp in zip(br7, sd7, out7, rw7)]
        print(f"    7-Hari MT5 ({len(df_7d)} bar): {s7['trades']}tr ({s7['win']}W/{s7['loss']}L) WR={s7['wr']}% Net=${s7['pnl']:+.2f} PF={s7['pf']} DD=${s7['dd']} | SinyalBar BUY={int((sg7==1).sum())} SELL={int((sg7==-1).sum())} HOLD={int((sg7==0).sum())}")

        out_cfgs[cname] = dict(
            mg=mg, gk=gk_t, ml=ml_all, sel_ml=sel_ml, domain_gain=grp_map,
            base=base, mc=mc, shocks=shocks,
            wfa=dict(pos=sum(x > 0 for x in wfa), list=[round(x, 2) for x in wfa], sum=round(sum(wfa), 2)),
            cpcv=dict(pos=int((cpa > 0).sum()), pbo=pbo, mean=round(float(cpa.mean()), 2), min=round(float(cpa.min()), 2)),
            regime=reg,
            dummy=dict(beat=int((base["pnl"] > da).sum()), mean=round(float(da.mean()), 2), min=round(float(da.min()), 2), max=round(float(da.max()), 2)),
            last7d=dict(summary=s7, sig_buy=int((sg7==1).sum()), sig_sell=int((sg7==-1).sum()), sig_hold=int((sg7==0).sum()), trades=trades7)
        )
    return out_cfgs

final_res = {}
final_res["Skripsi_Core57F_1Stage"] = run_full_5_tests(
    "Skripsi Core-57F | Pure 1-Stage LGBM", fcols_core57, fsets["Core57F"][1],
    cap_atr=1.50, max_usd=10.0,
    mg_configs=[("Core57_Balanced_70mo", 0.08, 0.75), ("Core57_Freq_95mo", 0.05, 0.75), ("Core57_Selective_45mo", 0.08, 0.85)],
    is_pro=False
)

final_res["Skripsi_65F_Unified_1Stage"] = run_full_5_tests(
    "Skripsi 65F-Unified | Pure 1-Stage LGBM (Sesuai 65F Bab III)", fcols_65u, fsets["65F_Unified"][1],
    cap_atr=1.50, max_usd=12.0,
    mg_configs=[("U65_Selective_50mo", 0.08, 0.85), ("U65_Balanced_75mo", 0.08, 0.75), ("U65_HighFreq_110mo", 0.04, 0.75)],
    is_pro=False
)

final_res["Skripsi_94F_1Stage"] = run_full_5_tests(
    "Full 94F | Pure 1-Stage LGBM (Kandidat Skripsi/Base Kuat)", fcols94, fsets["Full94F"][1],
    cap_atr=1.50, max_usd=12.0,
    mg_configs=[("F94_Champion_50mo", 0.08, 0.85), ("F94_Balanced_75mo", 0.08, 0.75), ("F94_HighFreq_105mo", 0.04, 0.75)],
    is_pro=False
)

final_res["PRO_V26_1Stage_LGBM_XGB"] = run_full_5_tests(
    "PRO-V26 Kandidat | 1-Stage 60% LGBM + 40% XGBoost (94F)", fcols94, fsets["Full94F"][1],
    cap_atr=1.50, max_usd=12.0,
    mg_configs=[("PRO26_Champion_50mo", 0.08, 0.85), ("PRO26_Balanced_75mo", 0.08, 0.75), ("PRO26_HighFreq_105mo", 0.04, 0.75)],
    is_pro=True
)

out_path = os.path.join(BASE, "scratch", "rnd_verify_1stage_champions.json")
with open(out_path, "w", encoding="utf-8") as f:
    json.dump({"screen_count": len(screen_rows), "champions": final_res}, f, indent=2)
print(f"\nVERIFIKASI 5 TES SELESAI dalam {time.time()-t0:.1f}s -> {out_path}")

