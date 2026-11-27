# -*- coding: utf-8 -*-
"""
Modul Inti Mandiri REF-31 untuk Reproduksibilitas Offline & Anti-Leakage Audit.
Berisi: P_LGBM_M, H_MAX, make_3class_b1, streak_stats, sim_dss, eval_trade_pnl_sim_c, mc_bootstrap.
Tanpa dependensi scratch.* atau Auto_Logger.
"""
import os
import numpy as np
import pandas as pd

H_MAX = 48
P_LGBM_M = dict(
    objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025,
    max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8,
    subsample_freq=1, colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0,
    min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42,
)


def make_3class_b1(cl, hi, lo, sb_arr, ss_arr, tb_arr, ts_arr):
    """Path-Dependent Scale-Invariant Triple-Barrier B1 (0=Noise, 1=Buy, 2=Sell, SL-first intrabar)."""
    n = len(cl)
    y3 = np.zeros(n, dtype=int)
    for i in range(n - H_MAX):
        c0 = cl[i]
        sb, ss, tb, ts = sb_arr[i], ss_arr[i], tb_arr[i], ts_arr[i]
        bh = 0; bk = 9999; sh = 0; sk = 9999
        for k in range(1, H_MAX + 1):
            if lo[i + k] <= c0 - sb:
                bh = -1; bk = k; break
            if hi[i + k] >= c0 + tb:
                bh = 1; bk = k; break
        for k in range(1, H_MAX + 1):
            if hi[i + k] >= c0 + ss:
                sh = -1; sk = k; break
            if lo[i + k] <= c0 - ts:
                sh = 1; sk = k; break
        if bh == 1 and sh != 1:
            y3[i] = 1
        elif sh == 1 and bh != 1:
            y3[i] = 2
        elif bh == 1 and sh == 1:
            y3[i] = 1 if bk <= sk else 2
    return y3


def streak_stats(nets):
    max_w = max_l = cur_w = cur_l = 0
    cur_l_usd = worst_l_usd = 0.0
    for x in nets:
        if x > 0:
            cur_w += 1; max_w = max(max_w, cur_w)
            cur_l = 0; cur_l_usd = 0.0
        else:
            cur_l += 1; cur_l_usd += x
            max_l = max(max_l, cur_l); worst_l_usd = min(worst_l_usd, cur_l_usd)
            cur_w = 0
    return max_w, max_l, round(worst_l_usd, 2)


def sim_dss(idx_arr, pb_arr, ps_arr, op, cl, hi, lo, sp_pts, sb, ss, atr_u, vr, mtf, gk, dt_idx,
            entry_mode="next_open", friction_mode="spread_plus_slip", slip_usd=0.20,
            em=0.05, tb=0.36, ts=0.35, cds=2):
    trades = []
    i = 0; n = len(idx_arr); st_d = 0; st_c = 0; last_l = -999
    while i < n - 1:
        g_i = int(idx_arr[i]); pb = float(pb_arr[i]); ps = float(ps_arr[i]); diff = pb - ps
        if diff >= em and pb >= tb: s = 1
        elif -diff >= em and ps >= ts: s = -1
        else: i += 1; continue
        if cds > 0 and s == st_d and st_c >= cds and (i - last_l) < 6: i += 1; continue
        if g_i + 1 >= len(cl): break

        sd = float(sb[g_i] if s == 1 else ss[g_i])
        tp_base = max(sd * 1.5, float(atr_u[g_i]))
        td = tp_base
        aligned = (s == 1 and mtf[g_i] > 0) or (s == -1 and mtf[g_i] < 0)
        tp_rule = "Base_1.5x"
        if vr[g_i] >= 1.05 and aligned and abs(diff) >= 0.08:
            td = max(tp_base, sd * 1.65); tp_rule = "TrendBoost_1.65x"
        elif gk[g_i] < 0.70 and not aligned:
            td = min(tp_base, sd * 1.25); tp_rule = "ChopLock_1.25x"

        en_idx = g_i if entry_mode == "close" else (g_i + 1)
        en = float(cl[g_i]) if entry_mode == "close" else float(op[g_i + 1])
        ex = min(g_i + H_MAX, len(cl) - 1)
        rp = (float(cl[ex]) - en) if s == 1 else (en - float(cl[ex]))
        rsn = "TIME"
        for j in range(g_i + 1, min(g_i + H_MAX + 1, len(cl))):
            fav = (float(hi[j]) - en) if s == 1 else (en - float(lo[j]))
            adv = (float(lo[j]) - en) if s == 1 else (en - float(hi[j]))
            if adv <= -sd: rp = -sd; ex = j; rsn = "SL"; break
            if fav >= td:  rp = td;  ex = j; rsn = "TP"; break

        if friction_mode == "fixed_035":
            cost = 0.35
        elif friction_mode == "spread_plus_slip":
            cost = float(sp_pts[en_idx]) * 0.001 + slip_usd
        else:
            cost = float(sp_pts[en_idx]) * 0.001

        net = rp - cost
        trades.append(dict(
            signal_idx=g_i, signal_time=str(dt_idx[g_i]),
            entry_idx=en_idx, entry_time=str(dt_idx[en_idx]),
            exit_idx=ex, exit_time=str(dt_idx[ex]),
            dir=("BUY" if s == 1 else "SELL"),
            entry_px=round(en, 3), exit_px=round(en + (rp if s == 1 else -rp), 3),
            sl_usd=round(sd, 3), tp_usd=round(td, 3), tp_rule=tp_rule,
            rsn=rsn, gross_usd=round(rp, 3), cost_usd=round(cost, 3), net=round(net, 3),
            ym=pd.Timestamp(dt_idx[g_i]).strftime("%Y-%m"),
        ))
        if net <= 0:
            st_c = (st_c + 1) if st_d == s else 1; st_d = s; last_l = ex - int(idx_arr[0])
        else:
            st_d = 0; st_c = 0
        i = max((ex - int(idx_arr[0])) + 1, i + 1)

    df_t = pd.DataFrame(trades)
    if len(df_t) == 0:
        return dict(Tr=0, WR=0.0, PnL=0.0, PF=0.0, DD=0.0, MaxL=0, df=df_t, nets=np.array([]))
    arr = df_t["net"].values.astype(float)
    gw = float(arr[arr > 0].sum()); gl = float(-arr[arr <= 0].sum())
    eq = np.cumsum(arr); pk = np.maximum(0.0, np.maximum.accumulate(eq))
    _, max_l, _ = streak_stats(arr)
    return dict(
        Tr=len(arr), WR=round(100.0 * np.mean(arr > 0), 2), PnL=round(float(arr.sum()), 2),
        PF=round(gw / max(gl, 1e-9), 2), DD=round(float(np.max(np.maximum(0.0, pk - eq))), 2),
        MaxL=max_l, df=df_t, nets=arr
    )


def mc_bootstrap(nets, n_sim=10000, block_size=10, qtr_len=310, start_cap=500.0):
    rng = np.random.default_rng(42)
    blocks = [nets[k : k + block_size] for k in range(0, len(nets) - block_size + 1)]
    nb = len(blocks); bpq = max(1, int(np.ceil(qtr_len / block_size)))
    qp, qd = np.empty(n_sim), np.empty(n_sim); ruins = 0
    for s in range(n_sim):
        seq = np.concatenate([blocks[k] for k in rng.integers(0, nb, size=bpq)])[:qtr_len]
        eq = np.cumsum(seq); pk = np.maximum(0.0, np.maximum.accumulate(eq))
        qd[s] = float(np.max(np.maximum(0.0, pk - eq))); qp[s] = float(eq[-1])
        if np.min(start_cap + eq) <= 0.0:
            ruins += 1
    return dict(
        MedQtr=round(float(np.median(qp)), 2),
        WinQtr=round(100.0 * float(np.mean(qp > 0)), 2),
        P95_QtrDD=round(float(np.percentile(qd, 95)), 2),
        Ruin500=round(100.0 * ruins / n_sim, 2),
    )


def load_offline_raw_frames(data_dir):
    """Membaca raw_data/*.csv* secara 100% offline dengan indeks datetime terurut."""
    raw_dir = os.path.join(data_dir, "raw_data")
    def _rd(fn):
        df = pd.read_csv(os.path.join(raw_dir, fn))
        df["time"] = pd.to_datetime(df["time"])
        return df.set_index("time").sort_index()
    return {
        "m15": _rd("raw_XAUUSD_M15_pool_plus_warmup.csv.gz"),
        "h1": _rd("raw_XAUUSD_H1.csv"),
        "h4": _rd("raw_XAUUSD_H4.csv"),
        "dm15": _rd("raw_DXY_M15.csv.gz"),
        "dh1": _rd("raw_DXY_H1.csv"),
        "dh4": _rd("raw_DXY_H4.csv"),
    }
