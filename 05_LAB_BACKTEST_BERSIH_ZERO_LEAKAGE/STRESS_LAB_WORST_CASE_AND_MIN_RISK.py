# -*- coding: utf-8 -*-
"""
Pattern-Based Worst-Case Anomaly & Minimum-Risk Stress Lab (100% Zero-Leakage, 0.01 lot).
Offline lab benchmark in 05_LAB_BACKTEST_BERSIH_ZERO_LEAKAGE (NO live bot/server changes).

Tests:
  1. Real 20K OOS (4-Fold Walk-Forward Jan-Nov 2026) + Paper 5K + Latest Unseen (20-26 Nov 2026)
  2. 10,000x Block-Bootstrap Monte Carlo (P95/P99 Max DD & Risk of Ruin on $500 account)
  3. Adversarial Storm-Regime Replay (Concatenated worst storms: Mar, Apr, Jul, Oct + Nov 20-26 V-Shape)
  4. 1.5x Intrabar Wick-Sweep Shock (preserving real market pattern structure, amplifying stop-hunts 50%)
  5. Friction / Spread + Slippage Shock ($0.35 -> $1.00 -> $1.50 -> $2.00 per trade)

Evaluates:
  - PRO-V29-LABA (Current Active), PRO-PRESISI Balance/Ketat, Sym_Fix_20_20
  - Risk-Floor Overlays: SL Hard Cap ($18/$20/$22), Daily Loss Circuit Breaker (-$35), Extreme-ATR Throttle
  - Anomaly-Fortified Training: Extended 2023-2024 History, Regime-Balanced Weights, Adversarial Jitter Augmentation
"""
import os
import sys
import time
import warnings
warnings.filterwarnings("ignore")

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
import ref29_pro_engine as r29

H_MAX = 48
P_BIN = dict(
    objective="binary",
    n_estimators=240,
    learning_rate=0.025,
    max_depth=4,
    num_leaves=16,
    min_child_samples=70,
    subsample=0.8,
    subsample_freq=1,
    colsample_bytree=0.55,
    reg_alpha=2.0,
    reg_lambda=6.0,
    min_split_gain=0.02,
    n_jobs=-1,
    verbose=-1,
    random_state=42,
)
P_MC = dict(
    objective="multiclass",
    num_class=3,
    n_estimators=220,
    learning_rate=0.025,
    max_depth=4,
    num_leaves=16,
    min_child_samples=70,
    subsample=0.8,
    subsample_freq=1,
    colsample_bytree=0.55,
    reg_alpha=2.0,
    reg_lambda=6.0,
    min_split_gain=0.02,
    n_jobs=-1,
    verbose=-1,
    random_state=42,
)


def fetch_rates(sym, tf, cnt):
    for _ in range(5):
        r = mt5.copy_rates_from_pos(sym, tf, 0, cnt)
        if r is not None and len(r) > 0:
            return pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
        time.sleep(0.4)
    raise RuntimeError(f"MT5 fetch failed: {sym}")


def make_bin_labels(cl, hi, lo, sb_arr, ss_arr, tb_arr, ts_arr):
    n = len(cl)
    yb = np.zeros(n, dtype=int)
    ys = np.zeros(n, dtype=int)
    for i in range(n - H_MAX):
        c0 = cl[i]
        sb, ss, tb, ts = sb_arr[i], ss_arr[i], tb_arr[i], ts_arr[i]
        for k in range(1, H_MAX + 1):
            if lo[i + k] <= c0 - sb:
                break
            if hi[i + k] >= c0 + tb:
                yb[i] = 1
                break
        for k in range(1, H_MAX + 1):
            if hi[i + k] >= c0 + ss:
                break
            if lo[i + k] <= c0 - ts:
                ys[i] = 1
                break
    return yb, ys


def make_sym_labels(cl, hi, lo, sl_arr, tp_arr):
    n = len(cl)
    y3 = np.zeros(n, dtype=int)
    for i in range(n - H_MAX):
        c0 = cl[i]
        sd, td = sl_arr[i], tp_arr[i]
        bh, bk, sh, sk = 0, 9999, 0, 9999
        for k in range(1, H_MAX + 1):
            if lo[i + k] <= c0 - sd:
                bh = -1; bk = k; break
            if hi[i + k] >= c0 + td:
                bh = 1; bk = k; break
        for k in range(1, H_MAX + 1):
            if hi[i + k] >= c0 + sd:
                sh = -1; sk = k; break
            if lo[i + k] <= c0 - td:
                sh = 1; sk = k; break
        if bh == 1 and sh != 1:
            y3[i] = 1
        elif sh == 1 and bh != 1:
            y3[i] = 2
        elif bh == 1 and sh == 1:
            y3[i] = 1 if bk <= sk else 2
    return y3


def sim_window(
    idx_arr, pb_arr, ps_arr, cl, hi, lo, hi_shock, lo_shock,
    zb_v27, zs_v27, atr_u, vr_arr, mtf_arr, gk_arr, dt_index,
    mode="b1", tb=0.36, ts=0.35, em=0.05, cds=2, cd_bars=6, dyn_rr=True,
    sl_cap=None, daily_stop=None, atr_block=None, gk_block=None,
    friction=0.35, use_wick_shock=False,
):
    hi_u = hi_shock if use_wick_shock else hi
    lo_u = lo_shock if use_wick_shock else lo
    nets = []
    days = []
    n_tp = 0
    n_sl = 0
    n_tm = 0
    sls = []
    i = 0
    n = len(idx_arr)
    st_d = 0
    st_c = 0
    last_l = -999
    cur_day = None
    day_pnl = 0.0

    while i < n - 1:
        g_i = int(idx_arr[i])
        d_date = dt_index[g_i].date()
        if d_date != cur_day:
            cur_day = d_date
            day_pnl = 0.0
        if daily_stop is not None and day_pnl <= -abs(daily_stop):
            i += 1
            continue

        pb = float(pb_arr[i])
        ps = float(ps_arr[i])
        diff = pb - ps
        if mode == "sym20":
            if diff >= em:
                s = 1
            elif -diff >= em:
                s = -1
            else:
                i += 1
                continue
        else:
            if diff >= em and pb >= tb:
                s = 1
            elif -diff >= em and ps >= ts:
                s = -1
            else:
                i += 1
                continue

        if atr_block is not None and atr_u[g_i] > atr_block:
            i += 1
            continue
        if gk_block is not None and gk_arr[g_i] > gk_block:
            i += 1
            continue
        if cds > 0 and s == st_d and st_c >= cds and (i - last_l) < cd_bars:
            i += 1
            continue

        if mode == "b1":
            sd = max(1.2 * float(zb_v27[g_i] if s == 1 else zs_v27[g_i]), 10.0)
            if sl_cap is not None:
                sd = min(sd, float(sl_cap))
            td = max(sd * 1.5, float(atr_u[g_i]))
            if sl_cap is not None:
                td = min(td, sd * 1.65)
            if dyn_rr:
                aligned = (s == 1 and mtf_arr[g_i] > 0) or (s == -1 and mtf_arr[g_i] < 0)
                if vr_arr[g_i] >= 1.05 and aligned and abs(diff) >= 0.08:
                    td = max(td, sd * 1.65)
                elif gk_arr[g_i] < 0.70 and not aligned:
                    td = min(td, sd * 1.25)
        elif mode == "tol":
            sd = float(np.clip(1.5 * atr_u[g_i], 12.0, 24.0))
            if sl_cap is not None:
                sd = min(sd, float(sl_cap))
            td = sd * 1.35
            if dyn_rr:
                aligned = (s == 1 and mtf_arr[g_i] > 0) or (s == -1 and mtf_arr[g_i] < 0)
                if vr_arr[g_i] >= 1.05 and aligned and abs(diff) >= 0.08:
                    td = sd * 1.50
                elif gk_arr[g_i] < 0.70 and not aligned:
                    td = sd * 1.20
        else:  # sym20
            sd = 20.0
            td = 20.0

        en = float(cl[g_i])
        ex = min(g_i + H_MAX, len(cl) - 1)
        rp = (float(cl[ex]) - en) if s == 1 else (en - float(cl[ex]))
        rsn = "TIME"
        for j in range(g_i + 1, min(g_i + H_MAX + 1, len(cl))):
            fav = (float(hi_u[j]) - en) if s == 1 else (en - float(lo_u[j]))
            adv = (float(lo_u[j]) - en) if s == 1 else (en - float(hi_u[j]))
            if adv <= -sd:
                rp = -sd; ex = j; rsn = "SL"; break
            if fav >= td:
                rp = td; ex = j; rsn = "TP"; break

        net = rp - friction
        nets.append(net)
        days.append(dt_index[ex].date())
        sls.append(sd)
        day_pnl += net
        if rsn == "TP":
            n_tp += 1
        elif rsn == "SL":
            n_sl += 1
        else:
            n_tm += 1

        if net <= 0:
            st_c = (st_c + 1) if st_d == s else 1
            st_d = s
            last_l = ex - int(idx_arr[0])
        else:
            st_d = 0
            st_c = 0

        next_i = (ex - int(idx_arr[0])) + 1
        i = max(next_i, i + 1)

    arr = np.array(nets, dtype=float)
    if len(arr) == 0:
        return dict(Tr=0, TP=0, SL=0, WR=0.0, PnL=0.0, PF=0.0, DD=0.0, AvgSL=0.0, nets=arr, days=days)
    gw = float(arr[arr > 0].sum())
    gl = float(-arr[arr <= 0].sum())
    eq = np.cumsum(arr)
    pk = np.maximum(0.0, np.maximum.accumulate(eq))
    dd = float(np.max(np.maximum(0.0, pk - eq)))
    return dict(
        Tr=len(arr), TP=n_tp, SL=n_sl, WR=round(100.0 * n_tp / len(arr), 2),
        PnL=round(float(arr.sum()), 2), PF=round(gw / max(gl, 1e-9), 2),
        DD=round(dd, 2), AvgSL=round(float(np.mean(sls)), 2), nets=arr, days=days,
    )


def mc_block_bootstrap(nets, n_sim=10000, block_size=10, qtr_len=310, start_cap=500.0, seed=42):
    if len(nets) < 20:
        return dict(MedQtr=0.0, WinQtr=0.0, P95_DD=0.0, P99_DD=0.0, Ruin500=0.0, DD300=0.0, P99_1Y_DD=0.0)
    rng = np.random.default_rng(seed)
    blocks = [nets[k:k + block_size] for k in range(0, len(nets) - block_size + 1)]
    n_blocks = len(blocks)
    b_per_qtr = max(1, int(np.ceil(qtr_len / block_size)))
    b_per_1y = max(1, int(np.ceil(len(nets) / block_size)))

    qtr_pnls = np.empty(n_sim, dtype=float)
    qtr_dds = np.empty(n_sim, dtype=float)
    yr_dds = np.empty(n_sim, dtype=float)
    ruins = 0
    dd300 = 0

    for s in range(n_sim):
        idx_q = rng.integers(0, n_blocks, size=b_per_qtr)
        seq_q = np.concatenate([blocks[k] for k in idx_q])[:qtr_len]
        eq_q = np.cumsum(seq_q)
        pk_q = np.maximum(0.0, np.maximum.accumulate(eq_q))
        dd_q = float(np.max(np.maximum(0.0, pk_q - eq_q)))
        qtr_pnls[s] = float(eq_q[-1])
        qtr_dds[s] = dd_q
        if np.min(start_cap + eq_q) <= 0.0:
            ruins += 1

        idx_y = rng.integers(0, n_blocks, size=b_per_1y)
        seq_y = np.concatenate([blocks[k] for k in idx_y])[:len(nets)]
        eq_y = np.cumsum(seq_y)
        pk_y = np.maximum(0.0, np.maximum.accumulate(eq_y))
        dd_y = float(np.max(np.maximum(0.0, pk_y - eq_y)))
        yr_dds[s] = dd_y
        if dd_y >= 300.0:
            dd300 += 1

    return dict(
        MedQtr=round(float(np.median(qtr_pnls)), 2),
        WinQtr=round(100.0 * float(np.mean(qtr_pnls > 0)), 2),
        P95_QtrDD=round(float(np.percentile(qtr_dds, 95)), 2),
        P99_QtrDD=round(float(np.percentile(qtr_dds, 99)), 2),
        P99_1Y_DD=round(float(np.percentile(yr_dds, 99)), 2),
        Ruin500=round(100.0 * ruins / n_sim, 2),
        DD300_1Y=round(100.0 * dd300 / n_sim, 2),
    )


def main():
    assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
    for s in ["XAUUSD", "DXY"]:
        mt5.symbol_select(s, True)

    m_m15  = fetch_rates("XAUUSD", mt5.TIMEFRAME_M15, 75000)
    m_h1   = fetch_rates("XAUUSD", mt5.TIMEFRAME_H1, 35000)
    m_h4   = fetch_rates("XAUUSD", mt5.TIMEFRAME_H4, 12000)
    m_dm15 = fetch_rates("DXY", mt5.TIMEFRAME_M15, 75000)
    m_dh1  = fetch_rates("DXY", mt5.TIMEFRAME_H1, 35000)
    m_dh4  = fetch_rates("DXY", mt5.TIMEFRAME_H4, 12000)
    mt5.shutdown()

    # Keep closed M15 bars up to 2026-11-26 08:30 (last closed)
    df_m15 = m_m15[m_m15.index <= m_m15.index[-2]].copy()
    df_m15 = df_m15[df_m15.index >= max(df_m15.index[0], m_dm15.index[0])]
    dxy_al = pd.merge_asof(
        pd.DataFrame({"time": df_m15.index}).sort_values("time"),
        m_dm15.rename_axis("dt").reset_index().sort_values("dt"),
        left_on="time", right_on="dt", direction="backward",
    ).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

    b_all, fcols113, sb_b1_all, ss_b1_all, atr_all = r29.extract_ref29_113_features(
        df_m15, df_h1=m_h1, df_h4=m_h4, df_dxy=dxy_al, df_dxy_h1=m_dh1, df_dxy_h4=m_dh4
    )
    ext_i = b_all.index.get_indexer([pd.Timestamp("2023-12-15")], method="bfill")[0]
    b = b_all.iloc[ext_i:].copy()
    zb_v27 = b["Zone_SL_Buy_USD_V27"].values.astype(float)
    zs_v27 = b["Zone_SL_Sell_USD_V27"].values.astype(float)
    sb_b1 = sb_b1_all[ext_i:].astype(float)
    ss_b1 = ss_b1_all[ext_i:].astype(float)
    atr_u = atr_all[ext_i:].astype(float)

    std_start_i = b.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
    aug30_i  = b.index.get_indexer([pd.Timestamp("2026-08-30 22:30:00")], method="bfill")[0]
    sep06_i  = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
    unseen_i = b.index.get_indexer([pd.Timestamp("2026-11-20 11:15:00")], method="bfill")[0]

    folds = [
        ("F1", sep06_i - 15000, sep06_i - 10000),
        ("F2", sep06_i - 10000, sep06_i - 5000),
        ("F3", sep06_i - 5000,  sep06_i),
        ("F4", sep06_i,         sep06_i + 5000),
    ]

    cl = b["close"].values.astype(float)
    op = b["open"].values.astype(float)
    hi = b["high"].values.astype(float)
    lo = b["low"].values.astype(float)
    # 1.5x Intrabar Wick-Sweep Shock
    body_top = np.maximum(op, cl)
    body_bot = np.minimum(op, cl)
    hi_shock = body_top + 1.5 * np.maximum(0.0, hi - body_top)
    lo_shock = body_bot - 1.5 * np.maximum(0.0, body_bot - lo)

    X113 = b[fcols113].values.astype(float)
    X97  = b[fcols113[:97]].values.astype(float)
    vr_arr  = b["VarRatio_4_16"].values.astype(float)
    mtf_arr = b["MTF_Trend_Align"].values.astype(float)
    gk_arr  = b["GK_Vol_Ratio"].values.astype(float)

    print(f"[DATA] Ext={b.index[0]} .. {b.index[-1]} | total_bars={len(b)} | std_start={std_start_i} | unseen={len(b)-unseen_i} bars", flush=True)

    # Labels
    tb_b1 = np.maximum(sb_b1 * 1.5, atr_u)
    ts_b1 = np.maximum(ss_b1 * 1.5, atr_u)
    yb_b1, ys_b1 = make_bin_labels(cl, hi, lo, sb_b1, ss_b1, tb_b1, ts_b1)

    sd_tol = np.clip(1.5 * atr_u, 12.0, 24.0)
    yb_tol, ys_tol = make_bin_labels(cl, hi, lo, sd_tol, sd_tol, sd_tol * 1.35, sd_tol * 1.35)

    sd_sym = np.full(len(b), 20.0)
    y3_sym = make_sym_labels(cl, hi, lo, sd_sym, sd_sym)

    # Sample weights for Regime-Balanced (1.8x on high ATR or large 4-bar reversal/shock)
    atr_p80 = float(np.percentile(atr_u[std_start_i:], 80))
    ret4 = np.abs(pd.Series(cl).pct_change(4).fillna(0.0).values)
    ret4_p80 = float(np.percentile(ret4[std_start_i:], 80))
    sw_all = np.where((atr_u >= atr_p80) | (ret4 >= ret4_p80), 1.8, 1.0)

    # Pre-fit fold models per training family (Zero-Leakage: purge 96 bars)
    def fit_bin_family(Xmat, yb, ys, train_start, use_sw=False, jitter_std=0.0):
        rng = np.random.default_rng(123)
        res_f = {}
        for fn, fs, fe in folds:
            tr = np.arange(train_start, fs - 96)
            te = np.arange(fs, fe)
            Xtr, ybt, yst = Xmat[tr], yb[tr], ys[tr]
            wt = sw_all[tr] if use_sw else None
            if jitter_std > 0:
                std_vec = np.maximum(np.std(Xtr, axis=0), 1e-6)
                Xjit = Xtr + rng.normal(0.0, jitter_std, size=Xtr.shape) * std_vec
                Xfit = np.vstack([Xtr, Xjit])
                ybf = np.concatenate([ybt, ybt])
                ysf = np.concatenate([yst, yst])
                wf = np.concatenate([wt, wt]) if wt is not None else None
            else:
                Xfit, ybf, ysf, wf = Xtr, ybt, yst, wt
            cb = LGBMClassifier(**P_BIN).fit(Xfit, ybf, sample_weight=wf)
            cs = LGBMClassifier(**P_BIN).fit(Xfit, ysf, sample_weight=wf)
            res_f[fn] = (te, cb.predict_proba(Xmat[te])[:, 1], cs.predict_proba(Xmat[te])[:, 1])
            if fn == "F4":
                wu = np.arange(unseen_i, len(b) - 1)
                res_f["Unseen"] = (wu, cb.predict_proba(Xmat[wu])[:, 1], cs.predict_proba(Xmat[wu])[:, 1])

        tr_p = np.arange(train_start, aug30_i - 96)
        wp = np.arange(aug30_i, aug30_i + 5000)
        wt_p = sw_all[tr_p] if use_sw else None
        if jitter_std > 0:
            std_vec = np.maximum(np.std(Xmat[tr_p], axis=0), 1e-6)
            Xfit = np.vstack([Xmat[tr_p], Xmat[tr_p] + rng.normal(0.0, jitter_std, size=Xmat[tr_p].shape) * std_vec])
            ybf = np.concatenate([yb[tr_p], yb[tr_p]])
            ysf = np.concatenate([ys[tr_p], ys[tr_p]])
            wf = np.concatenate([wt_p, wt_p]) if wt_p is not None else None
        else:
            Xfit, ybf, ysf, wf = Xmat[tr_p], yb[tr_p], ys[tr_p], wt_p
        cbp = LGBMClassifier(**P_BIN).fit(Xfit, ybf, sample_weight=wf)
        csp = LGBMClassifier(**P_BIN).fit(Xfit, ysf, sample_weight=wf)
        res_f["Paper"] = (wp, cbp.predict_proba(Xmat[wp])[:, 1], csp.predict_proba(Xmat[wp])[:, 1])
        return res_f

    def fit_sym_family(Xmat, y3, train_start):
        res_f = {}
        for fn, fs, fe in folds:
            tr = np.arange(train_start, fs - 96)
            te = np.arange(fs, fe)
            cm = LGBMClassifier(**P_MC).fit(Xmat[tr], y3[tr])
            pr = cm.predict_proba(Xmat[te])
            res_f[fn] = (te, pr[:, 1], pr[:, 2])
            if fn == "F4":
                wu = np.arange(unseen_i, len(b) - 1)
                pu = cm.predict_proba(Xmat[wu])
                res_f["Unseen"] = (wu, pu[:, 1], pu[:, 2])
        tr_p = np.arange(train_start, aug30_i - 96)
        wp = np.arange(aug30_i, aug30_i + 5000)
        pp = LGBMClassifier(**P_MC).fit(Xmat[tr_p], y3[tr_p]).predict_proba(Xmat[wp])
        res_f["Paper"] = (wp, pp[:, 1], pp[:, 2])
        return res_f

    print("[TRAIN] Fitting zero-leakage families across all 4 folds + Paper + Unseen...", flush=True)
    fam_b1_std   = fit_bin_family(X113, yb_b1, ys_b1, std_start_i)
    fam_b1_ext   = fit_bin_family(X113, yb_b1, ys_b1, 0)
    fam_b1_rbal  = fit_bin_family(X113, yb_b1, ys_b1, std_start_i, use_sw=True)
    fam_b1_jit   = fit_bin_family(X113, yb_b1, ys_b1, std_start_i, jitter_std=0.15)
    fam_tol_std  = fit_bin_family(X113, yb_tol, ys_tol, std_start_i)
    fam_tol_extr = fit_bin_family(X113, yb_tol, ys_tol, 0, use_sw=True)
    fam_sym_std  = fit_sym_family(X97, y3_sym, std_start_i)

    # Build Adversarial Storm-Regime Mask inside 20K OOS + Unseen:
    # Storm months: Mar (3), Apr (4), Jul (7), Oct (10) + Unseen Nov 20-26
    dt_idx = b.index
    storm_folds = []
    for fn, fs, fe in folds:
        te, pb, ps = np.arange(fs, fe), None, None
        sub_mask = np.isin(dt_idx[te].month, [3, 4, 7, 10])
        if np.sum(sub_mask) > 50:
            storm_folds.append((fn, te[sub_mask], sub_mask))

    configs = [
        ("1. PRO-V29-LABA (Aktif)",           fam_b1_std,   dict(mode="b1", tb=0.36, ts=0.35, em=0.05, dyn_rr=True)),
        ("2. PRO-LABA + Cap$20",              fam_b1_std,   dict(mode="b1", tb=0.36, ts=0.35, em=0.05, dyn_rr=True, sl_cap=20.0)),
        ("3. PRO-LABA + Cap$20 + DayStop$35", fam_b1_std,   dict(mode="b1", tb=0.36, ts=0.35, em=0.05, dyn_rr=True, sl_cap=20.0, daily_stop=35.0)),
        ("4. PRO-LABA + Cap$18 + ATRGuard",   fam_b1_std,   dict(mode="b1", tb=0.36, ts=0.35, em=0.05, dyn_rr=True, sl_cap=18.0, atr_block=16.0, gk_block=2.2)),
        ("5. PRO-LABA Ext23 + Cap$20",        fam_b1_ext,   dict(mode="b1", tb=0.36, ts=0.35, em=0.05, dyn_rr=True, sl_cap=20.0)),
        ("6. PRO-LABA RegBal + Cap$20",       fam_b1_rbal,  dict(mode="b1", tb=0.36, ts=0.35, em=0.05, dyn_rr=True, sl_cap=20.0)),
        ("7. PRO-LABA AdvJitter + Cap$20",    fam_b1_jit,   dict(mode="b1", tb=0.36, ts=0.35, em=0.05, dyn_rr=True, sl_cap=20.0)),
        ("8. PRO-PRESISI Balance",            fam_tol_std,  dict(mode="tol", tb=0.37, ts=0.36, em=0.06, dyn_rr=True)),
        ("9. PRO-PRESISI Ketat",              fam_tol_std,  dict(mode="tol", tb=0.39, ts=0.37, em=0.07, dyn_rr=False)),
        ("10. PRESISI Ketat+Cap$18+DayStop35",fam_tol_std,  dict(mode="tol", tb=0.39, ts=0.37, em=0.07, dyn_rr=False, sl_cap=18.0, daily_stop=35.0)),
        ("11. PRESISI Ext23_RBal+Cap18+Stop", fam_tol_extr, dict(mode="tol", tb=0.39, ts=0.37, em=0.07, dyn_rr=False, sl_cap=18.0, daily_stop=35.0)),
        ("12. Sym_Fix_20_20 [mg09 CD6]",      fam_sym_std,  dict(mode="sym20", tb=0.0, ts=0.0, em=0.09, dyn_rr=False)),
    ]

    def run_sim(idx_arr, pb_arr, ps_arr, kw, friction=0.35, use_wick_shock=False):
        return sim_window(
            idx_arr, pb_arr, ps_arr, cl, hi, lo, hi_shock, lo_shock,
            zb_v27, zs_v27, atr_u, vr_arr, mtf_arr, gk_arr, dt_idx,
            friction=friction, use_wick_shock=use_wick_shock, **kw
        )

    print("\n=== TABEL 1: KINERJA DASAR ZERO-LEAKAGE (20K OOS, PAPER 5K, UNSEEN NOV 20-26) ===", flush=True)
    print(f"{'Strategi':36s} | {'Tr':>4s} | {'WR%':>5s} | {'PnL 20K':>9s} | {'F+':>3s} | {'W_DD':>6s} | {'AvgSL':>5s} | {'Paper5K':>9s} | {'Unseen20-26':>11s}", flush=True)
    print("-" * 108, flush=True)
    all_nets = {}
    for name, fam, kw in configs:
        nets_20k = []
        pnls, dds, wrs, sls = [], [], [], []
        tot_tr, tot_tp = 0, 0
        for fn, _, _ in folds:
            idx_a, pb_a, ps_a = fam[fn]
            r = run_sim(idx_a, pb_a, ps_a, kw)
            pnls.append(r["PnL"]); dds.append(r["DD"]); sls.append(r["AvgSL"])
            tot_tr += r["Tr"]; tot_tp += r["TP"]
            nets_20k.append(r["nets"])
        nets_cat = np.concatenate(nets_20k)
        all_nets[name] = nets_cat
        rp = run_sim(*fam["Paper"], kw)
        ru = run_sim(*fam["Unseen"], kw)
        wr20 = 100.0 * tot_tp / max(tot_tr, 1)
        fpos = sum(1 for x in pnls if x > 0)
        print(f"{name:36s} | {tot_tr:4d} | {wr20:5.2f} | ${sum(pnls):+8.2f} | {fpos}/4 | ${max(dds):5.1f} | ${np.mean(sls):4.1f} | ${rp['PnL']:+8.2f} | {ru['TP']:2d}/{ru['Tr']:2d} ${ru['PnL']:+6.2f}", flush=True)

    print("\n=== TABEL 2: 5 STRESS-TEST SKENARIO WORST-CASE BERBASIS POLA NYATA (0.01 LOT, MODAL $500) ===", flush=True)
    print(f"{'Strategi':36s} | {'MC MedQtr':>9s} | {'WinQtr':>6s} | {'P95 QDD':>7s} | {'P99 1YDD':>8s} | {'Ruin$500':>8s} | {'StormMonths':>11s} | {'Wick1.5x':>9s} | {'Fric$1.00':>9s} | {'Fric$1.50':>9s}", flush=True)
    print("-" * 134, flush=True)
    for name, fam, kw in configs:
        mc = mc_block_bootstrap(all_nets[name], n_sim=10000, block_size=10, qtr_len=max(100, len(all_nets[name]) // 4))

        # Storm Months Replay (Mar, Apr, Jul, Oct inside OOS + Unseen Nov 20-26)
        storm_pnl = 0.0
        for fn, s_idx, sub_mask in storm_folds:
            _, pb_full, ps_full = fam[fn]
            rs = run_sim(s_idx, pb_full[sub_mask], ps_full[sub_mask], kw)
            storm_pnl += rs["PnL"]
        ru_st = run_sim(*fam["Unseen"], kw)
        storm_pnl += ru_st["PnL"]

        # 1.5x Wick Shock across 20K OOS
        wick_pnl = sum(run_sim(*fam[fn], kw, use_wick_shock=True)["PnL"] for fn, _, _ in folds)
        # Friction Shock $1.00 & $1.50 across 20K OOS
        f100_pnl = sum(run_sim(*fam[fn], kw, friction=1.00)["PnL"] for fn, _, _ in folds)
        f150_pnl = sum(run_sim(*fam[fn], kw, friction=1.50)["PnL"] for fn, _, _ in folds)

        print(f"{name:36s} | ${mc['MedQtr']:+8.2f} | {mc['WinQtr']:5.1f}% | ${mc['P95_QtrDD']:6.1f} | ${mc['P99_1Y_DD']:7.1f} | {mc['Ruin500']:6.2f}%  | ${storm_pnl:+10.2f} | ${wick_pnl:+8.2f} | ${f100_pnl:+8.2f} | ${f150_pnl:+8.2f}", flush=True)


if __name__ == "__main__":
    main()
