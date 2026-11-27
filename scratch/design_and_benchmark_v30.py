# -*- coding: utf-8 -*-
"""
PRO-V30 Design & Apple-to-Apple Benchmark vs PRO-V29-LABA & SKRIPSI-V27 (100% Zero-Leakage).
Incorporates validated findings from the 11 educational videos:
  1. Seasonal Calendar (Nov-Mar Winter Effect + Month Sin/Cos) [Trade By Data #3]
  2. Fibonacci Golden Zone 50%-61.8% + Rejection + 78.6% SL Headroom [NexFund #4]
  3. Causal London/NY 30m Opening Range Breakout Levels + Weekly Return vs Monday Open [Trade By Data #1 & #2]
  4. Monthly Rolling Walk-Forward Retraining (1,920 M15 bars = ~1 month) [Trade By Data #1]
  5. Constant-Risk Dynamic Position Sizing (1% of $1,500 = $15 risk/trade, lot=0.01..0.03) [Vortex_Trader]
  + Stress Tests (10,000x Block-Bootstrap MC, 1.5x Wick Shock, Friction $1.00, Storm Replay)
"""
import os, sys, time, warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from zoneinfo import ZoneInfo
import MetaTrader5 as mt5
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
import ref29_pro_engine as r29
import ref25_ref26_engine as r25

NY_TZ = ZoneInfo("America/New_York")
LDN_TZ = ZoneInfo("Europe/London")
H_MAX = 48

P_BIN = dict(
    objective="binary", n_estimators=240, learning_rate=0.025, max_depth=4, num_leaves=16,
    min_child_samples=70, subsample=0.8, subsample_freq=1, colsample_bytree=0.55,
    reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42,
)
P_LGBM_M = dict(
    objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025, max_depth=4, num_leaves=16,
    min_child_samples=70, subsample=0.8, subsample_freq=1, colsample_bytree=0.6,
    reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42,
)

def fetch_rates(sym, tf, cnt):
    for _ in range(5):
        r = mt5.copy_rates_from_pos(sym, tf, 0, cnt)
        if r is not None and len(r) > 0:
            return pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
        time.sleep(0.4)
    raise RuntimeError(f"Failed {sym} {tf}")

def extract_v30_extra_12(df):
    """12 strictly causal features from validated video insights."""
    idx_naive = df.index
    idx_utc = idx_naive.tz_localize("UTC") if idx_naive.tz is None else idx_naive.tz_convert("UTC")
    idx_ny  = idx_utc.tz_convert(NY_TZ)
    idx_ldn = idx_utc.tz_convert(LDN_TZ)

    c = df["close"].astype(float).values
    o = df["open"].astype(float).values
    h = df["high"].astype(float).values
    l = df["low"].astype(float).values
    atr = np.maximum((df["ATR_Pct"].astype(float) * df["close"].astype(float)).values, 0.25)
    n = len(df)

    # 1-3: Seasonality (Nov-Mar Winter Effect + Cyclic Month)
    mo = idx_ny.month.values.astype(float)
    is_winter = np.isin(idx_ny.month.values, [11, 12, 1, 2, 3]).astype(float)
    m_sin = np.sin(2.0 * np.pi * (mo - 1.0) / 12.0)
    m_cos = np.cos(2.0 * np.pi * (mo - 1.0) / 12.0)

    # 4-7: Fibonacci Golden Zone 50%-61.8% (rolling 60-bar swing + rejection wick + 78.6% headroom)
    hi60 = pd.Series(h).shift(1).rolling(60, min_periods=5).max().fillna(pd.Series(h)).values
    lo60 = pd.Series(l).shift(1).rolling(60, min_periods=5).min().fillna(pd.Series(l)).values
    rng60 = np.maximum(hi60 - lo60, 0.5 * atr)
    c_rng = np.maximum(h - l, 1e-6)
    lw_rat = np.maximum(0.0, np.minimum(o, c) - l) / c_rng
    uw_rat = np.maximum(0.0, h - np.maximum(o, c)) / c_rng
    ret_top = (hi60 - l) / rng60   # bull pullback depth from high
    ret_bot = (h - lo60) / rng60   # bear pullback depth from low
    in_gz_b = np.exp(-0.5 * ((ret_top - 0.56) / 0.08) ** 2) * (c > lo60 + 0.35 * rng60)
    in_gz_s = np.exp(-0.5 * ((ret_bot - 0.56) / 0.08) ** 2) * (c < hi60 - 0.35 * rng60)
    gz_bull = np.clip(in_gz_b * (0.4 + lw_rat), 0.0, 1.5)
    gz_bear = np.clip(in_gz_s * (0.4 + uw_rat), 0.0, 1.5)
    sl786_b = hi60 - 0.786 * rng60
    sl786_s = lo60 + 0.786 * rng60
    head_786_b = np.clip((c - sl786_b) / atr, -3.0, 6.0)
    head_786_s = np.clip((sl786_s - c) / atr, -3.0, 6.0)

    # 8-11: Strictly Causal London & NY 30-min Opening Range Breakout Levels
    ldn_d = idx_ldn.date; ldn_m = idx_ldn.hour * 60 + idx_ldn.minute
    ny_d  = idx_ny.date;  ny_m  = idx_ny.hour * 60 + idx_ny.minute

    dist_ldn_hi = np.zeros(n); dist_ldn_lo = np.zeros(n)
    dist_ny_hi  = np.zeros(n); dist_ny_lo  = np.zeros(n)

    cur_ld = None; l_hi = -1e18; l_lo = 1e18; l_ready = False
    cur_nd = None; n_hi = -1e18; n_lo = 1e18; n_ready = False
    for i in range(n):
        if ldn_d[i] != cur_ld:
            cur_ld = ldn_d[i]; l_hi = -1e18; l_lo = 1e18; l_ready = False
        if 8*60 <= ldn_m[i] < 8*60+30:
            l_hi = max(l_hi, h[i]); l_lo = min(l_lo, l[i])
            if ldn_m[i] == 8*60+15: l_ready = True  # bar 08:15 closes at 08:30 London!
        if l_ready and ldn_m[i] >= 8*60+15:
            dist_ldn_hi[i] = np.clip((l_hi - c[i]) / atr[i], -6.0, 6.0)
            dist_ldn_lo[i] = np.clip((c[i] - l_lo) / atr[i], -6.0, 6.0)

        if ny_d[i] != cur_nd:
            cur_nd = ny_d[i]; n_hi = -1e18; n_lo = 1e18; n_ready = False
        if 8*60 <= ny_m[i] < 8*60+30:
            n_hi = max(n_hi, h[i]); n_lo = min(n_lo, l[i])
            if ny_m[i] == 8*60+15: n_ready = True  # bar 08:15 closes at 08:30 NY!
        if n_ready and ny_m[i] >= 8*60+15:
            dist_ny_hi[i] = np.clip((n_hi - c[i]) / atr[i], -6.0, 6.0)
            dist_ny_lo[i] = np.clip((c[i] - n_lo) / atr[i], -6.0, 6.0)

    # 12: Weekly Return Since Monday Open in ATR (captures Friday down-week rally bias causally)
    iso_wk = idx_ny.isocalendar().week.values
    iso_yr = idx_ny.isocalendar().year.values
    wk_ret_atr = np.zeros(n)
    cur_wk = None; wk_open = c[0]
    for i in range(n):
        yk = (int(iso_yr[i]), int(iso_wk[i]))
        if yk != cur_wk:
            cur_wk = yk; wk_open = o[i]
        wk_ret_atr[i] = np.clip((c[i] - wk_open) / atr[i], -15.0, 15.0)

    v30_cols = {
        "V30_Is_Winter": is_winter,
        "V30_Month_Sin": m_sin,
        "V30_Month_Cos": m_cos,
        "V30_Fibo_GZ_Bull": gz_bull,
        "V30_Fibo_GZ_Bear": gz_bear,
        "V30_Fibo_786_Head_B": head_786_b,
        "V30_Fibo_786_Head_S": head_786_s,
        "V30_Dist_LDN_OR_Hi": dist_ldn_hi,
        "V30_Dist_LDN_OR_Lo": dist_ldn_lo,
        "V30_Dist_NY_OR_Hi": dist_ny_hi,
        "V30_Dist_NY_OR_Lo": dist_ny_lo,
        "V30_Weekly_Ret_ATR": wk_ret_atr,
    }
    return v30_cols

def make_bin_labels(cl, hi, lo, sb_arr, ss_arr, tb_arr, ts_arr):
    n = len(cl); yb = np.zeros(n, dtype=int); ys = np.zeros(n, dtype=int)
    for i in range(n - H_MAX):
        c0 = cl[i]; sb, ss, tb, ts = sb_arr[i], ss_arr[i], tb_arr[i], ts_arr[i]
        for k in range(1, H_MAX + 1):
            if lo[i + k] <= c0 - sb: break
            if hi[i + k] >= c0 + tb: yb[i] = 1; break
        for k in range(1, H_MAX + 1):
            if hi[i + k] >= c0 + ss: break
            if lo[i + k] <= c0 - ts: ys[i] = 1; break
    return yb, ys

def make_sym_labels_v27(cl, hi, lo, zb, zs, atr_u):
    n = len(cl); y3 = np.zeros(n, dtype=int)
    tb = np.maximum(zb * 2.0, 1.0 * atr_u); ts = np.maximum(zs * 2.0, 1.0 * atr_u)
    for i in range(n - H_MAX):
        c0 = cl[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
        for k in range(1, H_MAX + 1):
            if lo[i + k] <= c0 - zb[i]: bh = -1; bk = k; break
            if hi[i + k] >= c0 + tb[i]: bh = 1; bk = k; break
        for k in range(1, H_MAX + 1):
            if hi[i + k] >= c0 + zs[i]: sh = -1; sk = k; break
            if lo[i + k] <= c0 - ts[i]: sh = 1; sk = k; break
        if bh == 1 and sh != 1: y3[i] = 1
        elif sh == 1 and bh != 1: y3[i] = 2
        elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2
    return y3

def sim_window(
    idx_arr, pb_arr, ps_arr, cl, hi, lo, hi_shock, lo_shock,
    zb_v27, zs_v27, atr_u, vr_arr, mtf_arr, gk_arr, dt_index,
    mode="b1", tb=0.36, ts=0.35, em=0.05, cds=2, cd_bars=6, dyn_rr=True,
    gk_min=0.0, sl_cap=None, friction=0.35, use_wick_shock=False,
    risk_usd_target=None,
):
    """
    Exact parity simulator supporting:
      - mode='v27': SKRIPSI-V27 (Zone-SL V27, R:R 1:2.0, GK >= 0.70, em=0.08)
      - mode='b1' : PRO-V29/V30 (B1_RR1.50 DynRR CD6)
      - risk_usd_target: None -> static 0.01 lot; float (e.g. 15.0) -> dynamic lot clamped [0.01, 0.03]
    """
    hi_u = hi_shock if use_wick_shock else hi
    lo_u = lo_shock if use_wick_shock else lo
    nets, sls = [], []
    n_tp = n_sl = n_tm = 0
    i = 0; n = len(idx_arr)
    st_d = 0; st_c = 0; last_l = -999
    while i < n - 1:
        g_i = int(idx_arr[i])
        pb = float(pb_arr[i]); ps = float(ps_arr[i]); diff = pb - ps
        if mode == "v27":
            if gk_arr[g_i] < gk_min: i += 1; continue
            if diff >= em: s = 1
            elif -diff >= em: s = -1
            else: i += 1; continue
        else:
            if diff >= em and pb >= tb: s = 1
            elif -diff >= em and ps >= ts: s = -1
            else: i += 1; continue
            if cds > 0 and s == st_d and st_c >= cds and (i - last_l) < cd_bars:
                i += 1; continue

        if mode == "v27":
            sd = float(zb_v27[g_i] if s == 1 else zs_v27[g_i])
            td = max(sd * 2.0, float(atr_u[g_i]))
        else:
            sd = max(1.2 * float(zb_v27[g_i] if s == 1 else zs_v27[g_i]), 10.0)
            if sl_cap is not None: sd = min(sd, float(sl_cap))
            td = max(sd * 1.5, float(atr_u[g_i]))
            if sl_cap is not None: td = min(td, sd * 1.65)
            if dyn_rr:
                aligned = (s == 1 and mtf_arr[g_i] > 0) or (s == -1 and mtf_arr[g_i] < 0)
                if vr_arr[g_i] >= 1.05 and aligned and abs(diff) >= 0.08:
                    td = max(td, sd * 1.65)
                elif gk_arr[g_i] < 0.70 and not aligned:
                    td = min(td, sd * 1.25)

        en = float(cl[g_i]); ex = min(g_i + H_MAX, len(cl) - 1)
        rp = (float(cl[ex]) - en) if s == 1 else (en - float(cl[ex]))
        rsn = "TIME"
        for j in range(g_i + 1, min(g_i + H_MAX + 1, len(cl))):
            fav = (float(hi_u[j]) - en) if s == 1 else (en - float(lo_u[j]))
            adv = (float(lo_u[j]) - en) if s == 1 else (en - float(hi_u[j]))
            if adv <= -sd: rp = -sd; ex = j; rsn = "SL"; break
            if fav >= td:  rp = td;  ex = j; rsn = "TP"; break

        lot_mult = 1.0
        if risk_usd_target is not None:
            # 0.01 lot = $1 per $1 move -> target lot = round(risk / sd * 100) / 100 -> clamped [0.01, 0.03]
            lot = np.clip(round((risk_usd_target / max(sd, 1.0)), 2), 0.01, 0.03)
            lot_mult = lot / 0.01

        net = (rp - friction) * lot_mult
        nets.append(net); sls.append(sd)
        if rsn == "TP": n_tp += 1
        elif rsn == "SL": n_sl += 1
        else: n_tm += 1
        if net <= 0:
            st_c = (st_c + 1) if st_d == s else 1; st_d = s; last_l = ex - int(idx_arr[0])
        else:
            st_d = 0; st_c = 0
        i = max((ex - int(idx_arr[0])) + 1, i + 1)

    arr = np.array(nets, dtype=float)
    if len(arr) == 0:
        return dict(Tr=0, WR=0.0, PnL=0.0, PF=0.0, DD=0.0, nets=arr)
    gw = float(arr[arr > 0].sum()); gl = float(-arr[arr <= 0].sum())
    eq = np.cumsum(arr); pk = np.maximum(0.0, np.maximum.accumulate(eq))
    dd = float(np.max(np.maximum(0.0, pk - eq)))
    return dict(Tr=len(arr), WR=round(100.0 * n_tp / len(arr), 2), PnL=round(float(arr.sum()), 2),
                PF=round(gw / max(gl, 1e-9), 2), DD=round(dd, 2), nets=arr)

def mc_bootstrap(nets, n_sim=10000, block_size=10, qtr_len=310, start_cap=500.0):
    if len(nets) < 20: return dict(MedQtr=0, WinQtr=0, P95_QtrDD=0, Ruin500=0)
    rng = np.random.default_rng(42)
    blocks = [nets[k:k+block_size] for k in range(0, len(nets) - block_size + 1)]
    nb = len(blocks); bpq = max(1, int(np.ceil(qtr_len / block_size)))
    qp, qd = np.empty(n_sim), np.empty(n_sim); ruins = 0
    for s in range(n_sim):
        seq = np.concatenate([blocks[k] for k in rng.integers(0, nb, size=bpq)])[:qtr_len]
        eq = np.cumsum(seq); pk = np.maximum(0.0, np.maximum.accumulate(eq))
        qd[s] = float(np.max(np.maximum(0.0, pk - eq))); qp[s] = float(eq[-1])
        if np.min(start_cap + eq) <= 0.0: ruins += 1
    return dict(MedQtr=round(float(np.median(qp)), 2), WinQtr=round(100.0 * float(np.mean(qp > 0)), 2),
                P95_QtrDD=round(float(np.percentile(qd, 95)), 2), Ruin500=round(100.0 * ruins / n_sim, 2))

def main():
    t0 = time.time()
    assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
    for s in ["XAUUSD", "DXY"]: mt5.symbol_select(s, True)
    m_m15 = fetch_rates("XAUUSD", mt5.TIMEFRAME_M15, 75000)
    m_h1  = fetch_rates("XAUUSD", mt5.TIMEFRAME_H1, 35000)
    m_h4  = fetch_rates("XAUUSD", mt5.TIMEFRAME_H4, 12000)
    m_dm15 = fetch_rates("DXY", mt5.TIMEFRAME_M15, 75000)
    m_dh1  = fetch_rates("DXY", mt5.TIMEFRAME_H1, 35000)
    m_dh4  = fetch_rates("DXY", mt5.TIMEFRAME_H4, 12000)
    mt5.shutdown()

    df_m15 = m_m15[m_m15.index <= m_m15.index[-2]].copy()
    df_m15 = df_m15[df_m15.index >= max(df_m15.index[0], m_dm15.index[0])]
    dxy_al = pd.merge_asof(
        pd.DataFrame({"time": df_m15.index}).sort_values("time"),
        m_dm15.rename_axis("dt").reset_index().sort_values("dt"),
        left_on="time", right_on="dt", direction="backward",
    ).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

    b_all, f113, sb_all, ss_all, atr_all = r29.extract_ref29_113_features(
        df_m15, df_h1=m_h1, df_h4=m_h4, df_dxy=dxy_al, df_dxy_h1=m_dh1, df_dxy_h4=m_dh4
    )
    v30_dict = extract_v30_extra_12(b_all)
    for k, v in v30_dict.items():
        b_all[k] = np.nan_to_num(np.asarray(v, dtype=float), nan=0.0, posinf=0.0, neginf=0.0)
    f97  = f113[:97]
    f125 = list(f113) + list(v30_dict.keys())

    # Standard start 2024-07-01 (exact parity with V27 & V29) vs Extended 2023-12-15
    ext_i = b_all.index.get_indexer([pd.Timestamp("2023-12-15")], method="bfill")[0]
    b = b_all.iloc[ext_i:].copy()
    std_i    = b.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
    aug30_i  = b.index.get_indexer([pd.Timestamp("2026-08-30 22:30:00")], method="bfill")[0]
    sep06_i  = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
    unseen_i = b.index.get_indexer([pd.Timestamp("2026-11-20 11:15:00")], method="bfill")[0]

    folds = [
        ("F1", sep06_i - 15000, sep06_i - 10000),
        ("F2", sep06_i - 10000, sep06_i - 5000),
        ("F3", sep06_i - 5000,  sep06_i),
        ("F4", sep06_i,         sep06_i + 5000),
    ]
    print(f"[DATA] Full={b.index[0]}..{b.index[-1]} (std_start={b.index[std_i]}) | F1={b.index[folds[0][1]]} -> F4_end={b.index[folds[3][2]-1]} | Unseen={len(b)-unseen_i} bars", flush=True)

    cl = b["close"].values.astype(float); op = b["open"].values.astype(float)
    hi = b["high"].values.astype(float); lo = b["low"].values.astype(float)
    hi_sh = np.maximum(op, cl) + 1.5 * np.maximum(0.0, hi - np.maximum(op, cl))
    lo_sh = np.minimum(op, cl) - 1.5 * np.maximum(0.0, np.minimum(op, cl) - lo)
    zb_v27 = b["Zone_SL_Buy_USD_V27"].values.astype(float); zs_v27 = b["Zone_SL_Sell_USD_V27"].values.astype(float)
    sb_b1 = sb_all[ext_i:].astype(float); ss_b1 = ss_all[ext_i:].astype(float); atr_u = atr_all[ext_i:].astype(float)
    vr_arr = b["VarRatio_4_16"].values.astype(float); mtf_arr = b["MTF_Trend_Align"].values.astype(float)
    gk_arr = b["GK_Vol_Ratio"].values.astype(float)

    X97  = b[f97].values.astype(float)
    X113 = b[f113].values.astype(float)
    X125 = b[f125].values.astype(float)

    tb_b1 = np.maximum(sb_b1 * 1.5, atr_u); ts_b1 = np.maximum(ss_b1 * 1.5, atr_u)
    yb_b1, ys_b1 = make_bin_labels(cl, hi, lo, sb_b1, ss_b1, tb_b1, ts_b1)
    y3_v27 = make_sym_labels_v27(cl, hi, lo, zb_v27, zs_v27, atr_u)

    # Helpers to generate OOS predictions across folds + Paper + Unseen
    def run_multiclass_v27():
        preds = {}
        for fn, fs, fe in folds:
            tr = np.arange(std_i, fs - 96); te = np.arange(fs, fe)
            clf = LGBMClassifier(**P_LGBM_M).fit(X97[tr], y3_v27[tr])
            pr = clf.predict_proba(X97[te]); preds[fn] = (te, pr[:, 1], pr[:, 2])
            if fn == "F4":
                wu = np.arange(unseen_i, len(b) - 1)
                pru = clf.predict_proba(X97[wu]); preds["Unseen"] = (wu, pru[:, 1], pru[:, 2])
        trp = np.arange(std_i, aug30_i - 96); wp = np.arange(aug30_i, aug30_i + 5000)
        clfp = LGBMClassifier(**P_LGBM_M).fit(X97[trp], y3_v27[trp])
        prp = clfp.predict_proba(X97[wp]); preds["Paper"] = (wp, prp[:, 1], prp[:, 2])
        return preds

    def run_binary_static(Xmat, train_start, use_sw=False):
        atr_p80 = float(np.percentile(atr_u[std_i:], 80))
        sw_all = np.where(atr_u >= atr_p80, 1.5, 1.0)
        preds = {}
        for fn, fs, fe in folds:
            tr = np.arange(train_start, fs - 96); te = np.arange(fs, fe)
            wt = sw_all[tr] if use_sw else None
            cb = LGBMClassifier(**P_BIN).fit(Xmat[tr], yb_b1[tr], sample_weight=wt)
            cs = LGBMClassifier(**P_BIN).fit(Xmat[tr], ys_b1[tr], sample_weight=wt)
            preds[fn] = (te, cb.predict_proba(Xmat[te])[:, 1], cs.predict_proba(Xmat[te])[:, 1])
            if fn == "F4":
                wu = np.arange(unseen_i, len(b) - 1)
                preds["Unseen"] = (wu, cb.predict_proba(Xmat[wu])[:, 1], cs.predict_proba(Xmat[wu])[:, 1])
        trp = np.arange(train_start, aug30_i - 96); wp = np.arange(aug30_i, aug30_i + 5000)
        wtp = sw_all[trp] if use_sw else None
        cbp = LGBMClassifier(**P_BIN).fit(Xmat[trp], yb_b1[trp], sample_weight=wtp)
        csp = LGBMClassifier(**P_BIN).fit(Xmat[trp], ys_b1[trp], sample_weight=wtp)
        preds["Paper"] = (wp, cbp.predict_proba(Xmat[wp])[:, 1], csp.predict_proba(Xmat[wp])[:, 1])
        return preds

    def run_binary_rolling_wf(Xmat, train_start, step_bars=1920):
        """Monthly Rolling Walk-Forward Retraining (~1920 M15 bars = 1 month) across the entire 20K + Unseen!"""
        preds = {}
        def predict_range_wf(start_i, end_i):
            te_all, pb_all, ps_all = [], [], []
            for cs_i in range(start_i, end_i, step_bars):
                ce_i = min(cs_i + step_bars, end_i)
                tr = np.arange(train_start, cs_i - 96)
                te = np.arange(cs_i, ce_i)
                cb = LGBMClassifier(**P_BIN).fit(Xmat[tr], yb_b1[tr])
                cs = LGBMClassifier(**P_BIN).fit(Xmat[tr], ys_b1[tr])
                te_all.append(te)
                pb_all.append(cb.predict_proba(Xmat[te])[:, 1])
                ps_all.append(cs.predict_proba(Xmat[te])[:, 1])
            return np.concatenate(te_all), np.concatenate(pb_all), np.concatenate(ps_all)

        for fn, fs, fe in folds:
            preds[fn] = predict_range_wf(fs, fe)
        preds["Paper"] = predict_range_wf(aug30_i, aug30_i + 5000)
        preds["Unseen"] = predict_range_wf(unseen_i, len(b) - 1)
        return preds

    print("[TRAIN] Fitting models (V27, V29, V30-A, V30-B Monthly-WF, V30-C Ext+WF)...", flush=True)
    p_v27  = run_multiclass_v27()
    p_v29  = run_binary_static(X113, std_i)
    p_v30a = run_binary_static(X125, std_i)
    p_v30b = run_binary_rolling_wf(X125, std_i, step_bars=1920)
    p_v30c = run_binary_rolling_wf(X125, 0, step_bars=1920)

    configs = [
        ("1. SKRIPSI-V27 (97F MC, GK>=0.70, RR1:2)",    p_v27,  dict(mode="v27", em=0.08, gk_min=0.70, dyn_rr=False, cds=0)),
        ("2. PRO-V29-LABA (113F Bin, B1 DynRR CD6)",    p_v29,  dict(mode="b1", tb=0.36, ts=0.35, em=0.05, dyn_rr=True, cds=2, cd_bars=6)),
        ("3. PRO-V30-A (+12F Video -> 125F Static)",    p_v30a, dict(mode="b1", tb=0.36, ts=0.35, em=0.05, dyn_rr=True, cds=2, cd_bars=6)),
        ("4. PRO-V30-B (125F + Monthly WF Retrain)",    p_v30b, dict(mode="b1", tb=0.36, ts=0.35, em=0.05, dyn_rr=True, cds=2, cd_bars=6)),
        ("5. PRO-V30-C (125F + Ext2023 + WF + Cap20)",  p_v30c, dict(mode="b1", tb=0.36, ts=0.35, em=0.05, dyn_rr=True, cds=2, cd_bars=6, sl_cap=20.0)),
        ("6. PRO-V30-B + Dynamic 1% Risk ($15/trade)",  p_v30b, dict(mode="b1", tb=0.36, ts=0.35, em=0.05, dyn_rr=True, cds=2, cd_bars=6, risk_usd_target=15.0)),
        ("7. PRO-V30-C + Dynamic 1% Risk ($15/trade)",  p_v30c, dict(mode="b1", tb=0.36, ts=0.35, em=0.05, dyn_rr=True, cds=2, cd_bars=6, sl_cap=20.0, risk_usd_target=15.0)),
    ]

    print("\n================ [PART 1] APPLE-TO-APPLE 20K OOS + PAPER 5K + UNSEEN ================", flush=True)
    for cname, pmap, kw in configs:
        fold_pnls = []; all_nets = []; f_pos = 0; tot_tr = 0; tot_tp = 0
        for fn in ["F1", "F2", "F3", "F4"]:
            idx_f, pb_f, ps_f = pmap[fn]
            r = sim_window(idx_f, pb_f, ps_f, cl, hi, lo, hi_sh, lo_sh, zb_v27, zs_v27, atr_u, vr_arr, mtf_arr, gk_arr, b.index, **kw)
            fold_pnls.append(r["PnL"]); all_nets.append(r["nets"])
            if r["PnL"] > 0: f_pos += 1
            tot_tr += r["Tr"]; tot_tp += round(r["Tr"] * r["WR"] / 100.0)
        cat_nets = np.concatenate(all_nets)
        eq = np.cumsum(cat_nets); pk = np.maximum(0.0, np.maximum.accumulate(eq))
        dd20 = float(np.max(np.maximum(0.0, pk - eq)))
        gw = float(cat_nets[cat_nets > 0].sum()); gl = float(-cat_nets[cat_nets <= 0].sum())
        pf20 = round(gw / max(gl, 1e-9), 2); wr20 = round(100.0 * tot_tp / max(tot_tr, 1), 2)
        pnl20 = round(float(cat_nets.sum()), 2)

        rp = sim_window(*pmap["Paper"], cl, hi, lo, hi_sh, lo_sh, zb_v27, zs_v27, atr_u, vr_arr, mtf_arr, gk_arr, b.index, **kw)
        ru = sim_window(*pmap["Unseen"], cl, hi, lo, hi_sh, lo_sh, zb_v27, zs_v27, atr_u, vr_arr, mtf_arr, gk_arr, b.index, **kw)
        mc = mc_bootstrap(cat_nets)
        r_wk = sim_window(np.concatenate([pmap[f][0] for f in ["F1","F2","F3","F4"]]),
                          np.concatenate([pmap[f][1] for f in ["F1","F2","F3","F4"]]),
                          np.concatenate([pmap[f][2] for f in ["F1","F2","F3","F4"]]),
                          cl, hi, lo, hi_sh, lo_sh, zb_v27, zs_v27, atr_u, vr_arr, mtf_arr, gk_arr, b.index,
                          use_wick_shock=True, **kw)
        r_fr = sim_window(np.concatenate([pmap[f][0] for f in ["F1","F2","F3","F4"]]),
                          np.concatenate([pmap[f][1] for f in ["F1","F2","F3","F4"]]),
                          np.concatenate([pmap[f][2] for f in ["F1","F2","F3","F4"]]),
                          cl, hi, lo, hi_sh, lo_sh, zb_v27, zs_v27, atr_u, vr_arr, mtf_arr, gk_arr, b.index,
                          friction=1.00, **kw)
        print(f"\n[{cname}]", flush=True)
        print(f"  20K OOS: Tr={tot_tr} | WR={wr20}% | PnL=${pnl20:+.2f} | PF={pf20} | DD=${dd20:.2f} | Folds={f_pos}/4 {fold_pnls}", flush=True)
        print(f"  Paper5K: Tr={rp['Tr']} WR={rp['WR']}% PnL=${rp['PnL']:+.2f} PF={rp['PF']} DD=${rp['DD']:.2f} | Unseen(20-26 Nov): Tr={ru['Tr']} WR={ru['WR']}% PnL=${ru['PnL']:+.2f}", flush=True)
        print(f"  Stress : MC10K(MedQtr=${mc['MedQtr']:+.2f}, WinQtr={mc['WinQtr']}%, P95_DD=${mc['P95_QtrDD']:.2f}, Ruin500={mc['Ruin500']}%) | 1.5xWick=${r_wk['PnL']:+.2f} (PF {r_wk['PF']}) | Fric$1=${r_fr['PnL']:+.2f} (PF {r_fr['PF']})", flush=True)

    # Also print Feature Importances of the 12 new V30 features on latest F4 model!
    cb_last = LGBMClassifier(**P_BIN).fit(X125[std_i:folds[3][2]-96], yb_b1[std_i:folds[3][2]-96])
    cs_last = LGBMClassifier(**P_BIN).fit(X125[std_i:folds[3][2]-96], ys_b1[std_i:folds[3][2]-96])
    gb = cb_last.booster_.feature_importance(importance_type="gain"); gb = 100.0 * gb / max(gb.sum(), 1e-9)
    gs = cs_last.booster_.feature_importance(importance_type="gain"); gs = 100.0 * gs / max(gs.sum(), 1e-9)
    print("\n================ [PART 2] GAIN IMPORTANCE OF 12 NEW V30 FEATURES (F4 END) ================", flush=True)
    for col in v30_dict.keys():
        ix = f125.index(col)
        print(f"  {col:22s} | BUY Gain={gb[ix]:5.2f}% | SELL Gain={gs[ix]:5.2f}%", flush=True)
    print(f"\nTotal runtime: {time.time()-t0:.1f}s.", flush=True)

if __name__ == "__main__":
    main()
