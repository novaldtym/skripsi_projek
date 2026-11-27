# -*- coding: utf-8 -*-
"""
Fast NumPy Empirical Backtest & Forward-Test for Videos [6b]..[11] + fair modalbaca check.
Uses exact sym_info.point (0.001 -> spread_usd = spread * 0.001) on Exness XAUUSD!
"""
import sys, warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from zoneinfo import ZoneInfo
import MetaTrader5 as mt5
import numpy as np
import pandas as pd

NY_TZ = ZoneInfo("America/New_York")
LDN_TZ = ZoneInfo("Europe/London")

assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
pt = mt5.symbol_info("XAUUSD").point  # 0.001

def fetch_df(tf, count):
    rates = mt5.copy_rates_from_pos("XAUUSD", tf, 0, count)
    df = pd.DataFrame(rates)
    df["time"] = pd.to_datetime(df["time"], unit="s", utc=True)
    df.set_index("time", inplace=True)
    for col in ["open", "high", "low", "close"]:
        df[col] = df[col].astype(float)
    df["spread_usd"] = df["spread"].astype(float) * pt
    return df.iloc[:-1].copy()

df_m5  = fetch_df(mt5.TIMEFRAME_M5, 80000)
df_m15 = fetch_df(mt5.TIMEFRAME_M15, 80000)
df_m30 = fetch_df(mt5.TIMEFRAME_M30, 80000)
df_h1  = fetch_df(mt5.TIMEFRAME_H1, 58426)
mt5.shutdown()

print(f"Point={pt} | Med spreads ($/oz): M5={df_m5['spread_usd'].median():.3f}, M15={df_m15['spread_usd'].median():.3f}, M30={df_m30['spread_usd'].median():.3f}, H1={df_h1['spread_usd'].median():.3f}", flush=True)

def calc_atr(df, n=14):
    cp = df["close"].shift(1).fillna(df["close"])
    tr = pd.concat([df["high"] - df["low"], (df["high"] - cp).abs(), (df["low"] - cp).abs()], axis=1).max(axis=1)
    return tr.rolling(n, min_periods=1).mean()

def metrics_from_pnl(pnls, name=""):
    arr = np.asarray(pnls, dtype=float)
    if len(arr) == 0:
        return dict(name=name, trades=0, wr=0.0, pnl=0.0, pf=0.0, dd=0.0, exp=0.0)
    eq = np.cumsum(arr)
    pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    dd = float(np.max(np.maximum(0.0, pk - eq)))
    w = arr[arr > 0]; l = arr[arr <= 0]
    ws = float(w.sum()) if len(w) else 0.0
    ls = float(-l.sum()) if len(l) else 0.0
    pf = round(ws / ls, 2) if ls > 1e-9 else (99.0 if ws > 0 else 0.0)
    return dict(name=name, trades=int(len(arr)), wr=round(100.0 * len(w) / len(arr), 1),
                pnl=round(float(arr.sum()), 2), pf=pf, dd=round(dd, 2), exp=round(float(arr.mean()), 2))

def sim_bracket_trades(df, signals, sl_arr, tp_arr, friction=0.35, max_hold=96):
    h = df["high"].values; l = df["low"].values; c = df["close"].values; ts = df.index
    n = len(df); pnls = []; times = []; i = 0
    while i < n - 2:
        s = int(signals[i])
        if s == 0: i += 1; continue
        entry = c[i]; sd = float(sl_arr[i]); td = float(tp_arr[i])
        if sd <= 0.1 or td <= 0.1: i += 1; continue
        sl_px = entry - sd if s == 1 else entry + sd
        tp_px = entry + td if s == 1 else entry - td
        ex_pnl = None; ex_j = min(n - 1, i + max_hold)
        for j in range(i + 1, min(n, i + max_hold + 1)):
            if s == 1:
                if l[j] <= sl_px: ex_pnl = -sd; ex_j = j; break
                if h[j] >= tp_px: ex_pnl = td; ex_j = j; break
            else:
                if h[j] >= sl_px: ex_pnl = -sd; ex_j = j; break
                if l[j] <= tp_px: ex_pnl = td; ex_j = j; break
        if ex_pnl is None:
            ex_pnl = (c[ex_j] - entry) if s == 1 else (entry - c[ex_j])
        pnls.append(ex_pnl - friction); times.append(ts[i]); i = ex_j + 1
    return np.array(pnls), pd.DatetimeIndex(times)

def split_bt_ft(pnls, times, cutoff="2025-07-01"):
    ct = pd.Timestamp(cutoff, tz="UTC")
    return metrics_from_pnl(pnls[times < ct], f"BT(<{cutoff[:7]})"), metrics_from_pnl(pnls[times >= ct], f"FT(>={cutoff[:7]})")

# ==============================================================================
# [6b] NexFund #5 M15 EMA 20x50 + EMA 200 (yang belum sempat ter-print)
# ==============================================================================
e20  = df_m15["close"].ewm(span=20, adjust=False).mean().values
e50  = df_m15["close"].ewm(span=50, adjust=False).mean().values
e200 = df_m15["close"].ewm(span=200, adjust=False).mean().values
c_m15 = df_m15["close"].values; atr15 = calc_atr(df_m15, 14).values
s_flt = np.zeros(len(df_m15), dtype=int)
sd15 = np.maximum(1.5 * atr15, 4.0); td15 = 2.0 * sd15
for i in range(205, len(df_m15) - 2):
    if e20[i-1] <= e50[i-1] and e20[i] > e50[i] and c_m15[i] > e200[i]: s_flt[i] = 1
    elif e20[i-1] >= e50[i-1] and e20[i] < e50[i] and c_m15[i] < e200[i]: s_flt[i] = -1
p_e, t_e = sim_bracket_trades(df_m15, s_flt, sd15, td15, friction=0.35)
print("\n--- [6b] M15 EMA 20x50 + EMA 200 ---", flush=True)
print("  M15(2023-2026) | EMA 20x50 + E200 Full=", metrics_from_pnl(p_e), "| Split=", split_bt_ft(p_e, t_e, "2025-07-01"), flush=True)

# ==============================================================================
# [7] Trade By Data #1: TORB (London / NY / Nasdaq) — Fast NumPy!
# ==============================================================================
print("\n--- [7] Trade By Data #1: TORB (London / NY / Nasdaq) ---", flush=True)
def run_torb_fast(df_tf, dur_list_min, lookback_days=365):
    ts_utc = df_tf.index
    ts_ldn = ts_utc.tz_convert(LDN_TZ)
    ts_ny  = ts_utc.tz_convert(NY_TZ)
    h_all = df_tf["high"].values; l_all = df_tf["low"].values; c_all = df_tf["close"].values
    spr_all = df_tf["spread_usd"].values

    sessions = [
        ("London", ts_ldn, 8*60,     16*60+30),
        ("NY",     ts_ny,  8*60,     13*60+30),
        ("Nasdaq", ts_ny,  9*60+30,  16*60),
    ]
    all_records = {}
    for s_name, tz_idx, open_m, close_m in sessions:
        all_records[s_name] = {}
        # convert local date to integer day key YYYYMMDD
        loc_dates = tz_idx.date
        loc_min = tz_idx.hour * 60 + tz_idx.minute
        wd_arr = tz_idx.weekday
        # Group indices by local date
        day_groups = {}
        for idx_i in range(len(df_tf)):
            if wd_arr[idx_i] >= 5: continue
            d = loc_dates[idx_i]
            if d not in day_groups: day_groups[d] = [idx_i, idx_i]
            else: day_groups[d][1] = idx_i
        sorted_days = sorted(day_groups.keys())
        for dur in dur_list_min:
            recs = []
            for d in sorted_days:
                s_i, e_i = day_groups[d]
                sl_m = loc_min[s_i:e_i+1]
                or_mask = (sl_m >= open_m) & (sl_m < open_m + dur)
                tr_mask = (sl_m >= open_m + dur) & (sl_m < close_m)
                if not np.any(or_mask) or np.sum(tr_mask) < 2: continue
                hs_or = h_all[s_i:e_i+1][or_mask]; ls_or = l_all[s_i:e_i+1][or_mask]
                hi = float(np.max(hs_or)); lo = float(np.min(ls_or)); rng = hi - lo
                if rng < 0.50: continue
                hs_tr = h_all[s_i:e_i+1][tr_mask]; ls_tr = l_all[s_i:e_i+1][tr_mask]; cs_tr = c_all[s_i:e_i+1][tr_mask]
                spr_tr = float(spr_all[s_i:e_i+1][tr_mask][0])
                pos = 0; entry = 0.0; sl = 0.0; pnl_pts = None
                for k in range(len(hs_tr)):
                    hk = hs_tr[k]; lk = ls_tr[k]
                    if pos == 0:
                        hb = hk >= hi; hs = lk <= lo
                        if hb and hs: pnl_pts = -rng; pos = 99; break
                        elif hb:
                            pos = 1; entry = hi; sl = lo
                            if lk <= sl: pnl_pts = -rng; break
                        elif hs:
                            pos = -1; entry = lo; sl = hi
                            if hk >= sl: pnl_pts = -rng; break
                    else:
                        if pos == 1 and lk <= sl: pnl_pts = -rng; break
                        if pos == -1 and hk >= sl: pnl_pts = -rng; break
                if pos in (1, -1) and pnl_pts is None:
                    pnl_pts = (cs_tr[-1] - entry) if pos == 1 else (entry - cs_tr[-1])
                if pnl_pts is not None:
                    cost = max(spr_tr, 0.15)  # realistic broker spread + minimal slippage
                    net_pts = pnl_pts - cost
                    recs.append((pd.Timestamp(d), (net_pts / rng) * 100.0, net_pts, rng))
            all_records[s_name][dur] = pd.DataFrame(recs, columns=["date", "pnl_100r", "pnl_001lot", "rng"])

    # Walk-forward monthly selection (zero lookahead)
    all_dates = sorted(set(ts_ny.date))
    months = sorted(set((d.year, d.month) for d in all_dates))
    wf_100r, wf_001, wf_dt = [], [], []
    for y, m in months:
        ms = pd.Timestamp(year=y, month=m, day=1)
        me = ms + pd.offsets.MonthBegin(1)
        lbs = ms - pd.Timedelta(days=lookback_days)
        for s_name, _, _, _ in sessions:
            best_dur = None; best_sum = -1e18
            for dur in dur_list_min:
                rdf = all_records[s_name][dur]
                if len(rdf) == 0: continue
                hist = rdf[(rdf["date"] >= lbs) & (rdf["date"] < ms)]
                if len(hist) >= 10:
                    sm = float(hist["pnl_100r"].sum())
                    if sm > best_sum: best_sum = sm; best_dur = dur
            if best_dur is not None:
                cur = all_records[s_name][best_dur]
                oos = cur[(cur["date"] >= ms) & (cur["date"] < me)]
                if len(oos):
                    wf_100r.extend(oos["pnl_100r"].tolist())
                    wf_001.extend(oos["pnl_001lot"].tolist())
                    wf_dt.extend(oos["date"].tolist())
    return np.array(wf_100r), np.array(wf_001), pd.DatetimeIndex(wf_dt), all_records

p100_m15, p01_m15, dt_m15, rec_m15 = run_torb_fast(df_m15, [15, 30, 45, 60, 90, 120, 150], lookback_days=365)
print("  M15 Walk-Forward 1Y Lookback (OOS 2024-07..2026-11) [$100/R]:", metrics_from_pnl(p100_m15), flush=True)
print("  M15 Walk-Forward 1Y Lookback (OOS 2024-07..2026-11) [0.01 lot]:", metrics_from_pnl(p01_m15), flush=True)
print("    -> M15 WF 2026 YTD Only [$100/R]:", metrics_from_pnl(p100_m15[dt_m15 >= "2026-01-01"]), flush=True)

p100_m5, p01_m5, dt_m5, rec_m5 = run_torb_fast(df_m5, [5, 10, 15, 20, 30, 45, 60, 90, 120, 150], lookback_days=90)
print("  M5 Walk-Forward 90d Lookback (OOS 2026-01..2026-11) [$100/R]:", metrics_from_pnl(p100_m5), flush=True)
comb_fix_m5 = pd.concat([rec_m5["London"][30], rec_m5["NY"][10], rec_m5["Nasdaq"][5]])
print("  M5 Demo Params (Ldn30/NY10/Nsdq5, 2025-10..2026-11) [$100/R]:", metrics_from_pnl(comb_fix_m5["pnl_100r"].values), flush=True)
# Also check H1 12.8-year 60m ORB for London+NY
p100_h1, p01_h1, dt_h1, rec_h1 = run_torb_fast(df_h1, [60, 120], lookback_days=365)
print("  H1 (2015-2026) 60m/120m TORB WF [$100/R]:", metrics_from_pnl(p100_h1), "| <2024:", metrics_from_pnl(p100_h1[dt_h1<"2024-01-01"]), "| >=2024:", metrics_from_pnl(p100_h1[dt_h1>="2024-01-01"]), flush=True)

# ==============================================================================
# [8] Trade By Data #2: Friday Pre-Weekend Close (16:00 -> 16:55 NY)
# ==============================================================================
print("\n--- [8] Trade By Data #2: Friday Pre-Weekend Close (16:00->16:55 NY) ---", flush=True)
df_h1_ny = df_h1.copy()
ny_h1 = df_h1_ny.index.tz_convert(NY_TZ)
df_h1_ny["ny_date"] = ny_h1.date; df_h1_ny["ny_wd"] = ny_h1.weekday; df_h1_ny["ny_hr"] = ny_h1.hour
mon_16_map = df_h1_ny[(df_h1_ny["ny_wd"] == 0) & (df_h1_ny["ny_hr"] == 15)].set_index("ny_date")["close"].to_dict()

fri_down_raw, fri_down_net, fri_up_net, mon_thu_net, fri_dates = [], [], [], [], []
for _, row in df_h1_ny[df_h1_ny["ny_hr"] == 16].iterrows():
    d_ny = row["ny_date"]; wd = row["ny_wd"]; spr = max(float(row["spread_usd"]), 0.15)
    ret_01 = (row["close"] - row["open"]) * 10.0  # 0.1 lot = $10 per $1 move
    net_01 = ret_01 - spr * 10.0
    if wd == 4:
        mon_c = mon_16_map.get(d_ny - pd.Timedelta(days=4), None)
        if mon_c is not None:
            if row["open"] < mon_c:
                fri_down_raw.append(ret_01); fri_down_net.append(net_01); fri_dates.append(pd.Timestamp(d_ny))
            else:
                fri_up_net.append(net_01)
    elif wd in (0, 1, 2, 3):
        mon_thu_net.append(net_01)

fri_dates = pd.DatetimeIndex(fri_dates); fri_down_net = np.array(fri_down_net); fri_down_raw = np.array(fri_down_raw)
print("  H1 (2014-2026) Fri Down-Week 0.1 lot RAW:", metrics_from_pnl(fri_down_raw), flush=True)
print("  H1 (2014-2026) Fri Down-Week 0.1 lot NET:", metrics_from_pnl(fri_down_net), flush=True)
print("    -> <2024 vs >=2024:", metrics_from_pnl(fri_down_net[fri_dates<"2024-01-01"], "2014-23"), metrics_from_pnl(fri_down_net[fri_dates>="2024-01-01"], "2024-26"), flush=True)
print("    -> 2026 YTD Only:", metrics_from_pnl(fri_down_net[fri_dates>="2026-01-01"], "2026 YTD"), flush=True)
print("  H1 Control: Fri Up-Week 0.1 lot NET:", metrics_from_pnl(fri_up_net), flush=True)
print("  H1 Control: Mon-Thu 16:00-17:00 NY NET:", metrics_from_pnl(mon_thu_net), flush=True)

df_m5_ny = df_m5.copy(); ny_m5 = df_m5_ny.index.tz_convert(NY_TZ)
df_m5_ny["ny_date"] = ny_m5.date; df_m5_ny["ny_hm"] = ny_m5.hour * 60 + ny_m5.minute; df_m5_ny["ny_wd"] = ny_m5.weekday
mon_16_m5 = df_m5_ny[(df_m5_ny["ny_wd"] == 0) & (df_m5_ny["ny_hm"] == 955)].set_index("ny_date")["close"].to_dict()
m5_fri_pnls, m5_fri_dt, m5_fri_spr = [], [], []
for d_ny, g in df_m5_ny[df_m5_ny["ny_wd"] == 4].groupby("ny_date"):
    bo = g[g["ny_hm"] == 960]; bc = g[g["ny_hm"] == 1010]
    mc = mon_16_m5.get(d_ny - pd.Timedelta(days=4), None)
    if len(bo) and len(bc) and mc is not None and float(bo["open"].iloc[0]) < mc:
        ep = float(bo["open"].iloc[0]); xp = float(bc["close"].iloc[0]); spr = max(float(bo["spread_usd"].iloc[0]), 0.15)
        m5_fri_pnls.append((xp - ep) * 10.0 - spr * 10.0); m5_fri_dt.append(str(d_ny)); m5_fri_spr.append(round(spr, 3))
print("  M5 Exact (16:00->16:55 NY, 2025-10..2026-11) 0.1 lot NET:", metrics_from_pnl(m5_fri_pnls), "| med spread=$", round(float(np.median(m5_fri_spr)) if m5_fri_spr else 0, 3), flush=True)
print("    Trades:", list(zip(m5_fri_dt, [round(x, 2) for x in m5_fri_pnls])), flush=True)

# ==============================================================================
# [9] Trade By Data #3: Asian Session Winter Effect (Nov-Mar vs Apr-Oct)
# ==============================================================================
print("\n--- [9] Trade By Data #3: Asian Session Winter Effect (Nov-Mar vs Apr-Oct) ---", flush=True)
def run_asian_fast(df_tf, target_hm=16*60+45, step_hrs=11):
    ny = df_tf.index.tz_convert(NY_TZ)
    o = df_tf["open"].values; h = df_tf["high"].values; l = df_tf["low"].values; c = df_tf["close"].values
    spr_a = df_tf["spread_usd"].values
    ts_ns = df_tf.index.asi8
    hm = ny.hour * 60 + ny.minute; mo = ny.month; wd = ny.weekday
    bars_8h = int(round(8 * 3600e9 / np.median(np.diff(ts_ns))))
    bars_11h = int(round(step_hrs * 3600e9 / np.median(np.diff(ts_ns))))
    w100, s100, wdt, sdt = [], [], [], []
    idxs = np.where((hm == target_hm) & np.isin(wd, [0, 1, 2, 3, 6]))[0]
    for i in idxs:
        if i < bars_8h or i + 2 >= len(df_tf): continue
        sl_px = float(np.min(l[i - bars_8h : i + 1]))
        entry = float(c[i]); risk = entry - sl_px
        if risk < 1.0: continue
        end_i = min(len(df_tf), i + bars_11h + 2)
        pnl_pts = None
        for j in range(i + 1, end_i):
            if l[j] <= sl_px: pnl_pts = -risk; break
            if 3*60 <= hm[j] < 10*60: pnl_pts = o[j] - entry; break
        if pnl_pts is None: pnl_pts = c[end_i - 1] - entry
        net = pnl_pts - max(float(spr_a[i]), 0.20)
        r100 = (net / risk) * 100.0
        if mo[i] in (11, 12, 1, 2, 3): w100.append(r100); wdt.append(df_tf.index[i])
        else: s100.append(r100); sdt.append(df_tf.index[i])
    return np.array(w100), np.array(s100), pd.DatetimeIndex(wdt), pd.DatetimeIndex(sdt)

w_h1, s_h1, wdt_h1, sdt_h1 = run_asian_fast(df_h1, 16*60, 11)
print("  H1 (2014-2026) Winter(Nov-Mar) [$100/R]:", metrics_from_pnl(w_h1), "| Summer(Apr-Oct):", metrics_from_pnl(s_h1), flush=True)
print("    -> Winter <2024 vs >=2024:", metrics_from_pnl(w_h1[wdt_h1<"2024-01-01"], "2014-23"), metrics_from_pnl(w_h1[wdt_h1>="2024-01-01"], "2024-26"), flush=True)
w_m15, s_m15, wdt_m15, _ = run_asian_fast(df_m15, 16*60+45, 11)
print("  M15(2023-2026) Winter(Nov-Mar) [$100/R]:", metrics_from_pnl(w_m15), "| Summer(Apr-Oct):", metrics_from_pnl(s_m15), flush=True)

# ==============================================================================
# [10] Vortex_Trader: MTF SMC (H1 Bias + M15 FVG + M5 CHoCH)
# ==============================================================================
print("\n--- [10] Vortex_Trader: MTF SMC (H1 Bias + M15 FVG + M5 CHoCH) ---", flush=True)
h1_c = df_h1["close"]; h1_e20 = h1_c.ewm(span=20, adjust=False).mean(); h1_e50 = h1_c.ewm(span=50, adjust=False).mean()
h1_bias_df = pd.DataFrame({"avail": df_h1.index + pd.Timedelta(hours=1), "h1_bias": np.where(h1_e20 > h1_e50, 1, -1)}).sort_values("avail")
m15_h = df_m15["high"].values; m15_l = df_m15["low"].values; m15_atr = calc_atr(df_m15, 14).values
m15_av = df_m15.index + pd.Timedelta(minutes=15)
m5_t = df_m5.index; m5_h = df_m5["high"].values; m5_l = df_m5["low"].values; m5_c = df_m5["close"].values
m5_atr = calc_atr(df_m5, 14).values
m5_h1 = pd.merge_asof(pd.DataFrame({"t": m5_t}), h1_bias_df, left_on="t", right_on="avail", direction="backward")["h1_bias"].values

bull_fvgs_m15 = [(m15_av[j], m15_h[j-2], m15_l[j]) for j in range(2, len(df_m15)) if m15_l[j] > m15_h[j-2] + 0.15 * m15_atr[j]]
bear_fvgs_m15 = [(m15_av[j], m15_h[j], m15_l[j-2]) for j in range(2, len(df_m15)) if m15_h[j] < m15_l[j-2] - 0.15 * m15_atr[j]]
sig_fb = np.zeros(len(df_m5), dtype=int); sl_fb = np.zeros(len(df_m5)); tp_fb = np.zeros(len(df_m5))
sig_fc = np.zeros(len(df_m5), dtype=int); sl_fc = np.zeros(len(df_m5)); tp_fc = np.zeros(len(df_m5))
bp = 0; sp = 0; ab = []; as_ = []
while bp < len(bull_fvgs_m15) and bull_fvgs_m15[bp][0] < m5_t[0]: bp += 1
while sp < len(bear_fvgs_m15) and bear_fvgs_m15[sp][0] < m5_t[0]: sp += 1
td24 = pd.Timedelta(hours=24)
for i in range(20, len(df_m5) - 5):
    ti = m5_t[i]
    while bp < len(bull_fvgs_m15) and bull_fvgs_m15[bp][0] <= ti: ab.append(bull_fvgs_m15[bp]); bp += 1
    while sp < len(bear_fvgs_m15) and bear_fvgs_m15[sp][0] <= ti: as_.append(bear_fvgs_m15[sp]); sp += 1
    ab = [z for z in ab if (ti - z[0]) <= td24 and m5_c[i] >= z[1]]
    as_ = [z for z in as_ if (ti - z[0]) <= td24 and m5_c[i] <= z[2]]
    bias = m5_h1[i]; hi6 = np.max(m5_h[i-6:i]); lo6 = np.min(m5_l[i-6:i])
    if bias == 1 and ab:
        _, zlo, zhi = ab[-1]
        sd = max(m5_c[i] - zlo + 0.5 * m5_atr[i], 2.0 * m5_atr[i], 3.0)
        if m5_l[i] <= zhi and m5_c[i] >= zlo: sig_fb[i] = 1; sl_fb[i] = sd; tp_fb[i] = 2.0 * sd
        if np.min(m5_l[i-4:i+1]) <= zhi and m5_c[i] >= zlo and m5_c[i] > hi6: sig_fc[i] = 1; sl_fc[i] = sd; tp_fc[i] = 2.0 * sd
    elif bias == -1 and as_:
        _, zlo, zhi = as_[-1]
        sd = max(zhi - m5_c[i] + 0.5 * m5_atr[i], 2.0 * m5_atr[i], 3.0)
        if m5_h[i] >= zlo and m5_c[i] <= zhi: sig_fb[i] = -1; sl_fb[i] = sd; tp_fb[i] = 2.0 * sd
        if np.max(m5_h[i-4:i+1]) >= zlo and m5_c[i] <= zhi and m5_c[i] < lo6: sig_fc[i] = -1; sl_fc[i] = sd; tp_fc[i] = 2.0 * sd

pf_b, tf_b = sim_bracket_trades(df_m5, sig_fb, sl_fb, tp_fb, friction=0.35, max_hold=96)
pf_c, tf_c = sim_bracket_trades(df_m5, sig_fc, sl_fc, tp_fc, friction=0.35, max_hold=96)
print("  M5 Blind Tap M15 FVG (2025-10..2026-11):", metrics_from_pnl(pf_b), flush=True)
print("  M5 H1Bias+M15FVG+M5CHoCH(2025-10..2026-11):", metrics_from_pnl(pf_c), "| 2026-06+:", split_bt_ft(pf_c, tf_c, "2026-06-01"), flush=True)

# ==============================================================================
# [11] VrFx: Morning Range Breakout (07:00-10:30 WIB = 00:00-03:30 UTC, M30 2020-2026)
# ==============================================================================
print("\n--- [11] VrFx: Morning Range Breakout (07:00-10:30 WIB, M30 2020-2026) ---", flush=True)
d30_dates = df_m30.index.date; d30_hm = df_m30.index.hour * 60 + df_m30.index.minute; d30_wd = df_m30.index.weekday
h30 = df_m30["high"].values; l30 = df_m30["low"].values; c30 = df_m30["close"].values; sp30 = df_m30["spread_usd"].values
day30_bounds = {}
for idx_i in range(len(df_m30)):
    if d30_wd[idx_i] >= 5: continue
    dt = d30_dates[idx_i]
    if dt not in day30_bounds: day30_bounds[dt] = [idx_i, idx_i]
    else: day30_bounds[dt][1] = idx_i
s_days30 = sorted(day30_bounds.keys())
raw_rngs = []
for dt in s_days30:
    s_i, e_i = day30_bounds[dt]
    m = d30_hm[s_i:e_i+1] <= 180
    if np.sum(m) == 7: raw_rngs.append((dt, float(np.max(h30[s_i:e_i+1][m]) - np.min(l30[s_i:e_i+1][m]))))
    else: raw_rngs.append((dt, np.nan))
med_rng = pd.Series([x[1] for x in raw_rngs], index=[x[0] for x in raw_rngs]).rolling(60, min_periods=10).median().shift(1).to_dict()

def run_vrfx_fast(skip_wide_mult=None, trail_80=False):
    pnls, dts = [], []
    for dt in s_days30:
        s_i, e_i = day30_bounds[dt]
        slm = d30_hm[s_i:e_i+1]
        m7 = slm <= 180; aft = slm >= 210
        if np.sum(m7) != 7 or np.sum(aft) < 2: continue
        hi = float(np.max(h30[s_i:e_i+1][m7])); lo = float(np.min(l30[s_i:e_i+1][m7])); rng = hi - lo
        if rng < 1.0: continue
        mr = med_rng.get(dt, np.nan)
        if skip_wide_mult is not None and not np.isnan(mr) and rng > skip_wide_mult * mr: continue
        ha = h30[s_i:e_i+1][aft]; la = l30[s_i:e_i+1][aft]; ca = c30[s_i:e_i+1][aft]
        spr = max(float(sp30[s_i:e_i+1][aft][0]), 0.15)
        pos = 0; entry = 0.0; sl_px = 0.0; tp_px = 0.0; be = False; rp = None
        for k in range(len(ha)):
            hk = ha[k]; lk = la[k]
            if pos == 0:
                hb = hk >= hi; hs = lk <= lo
                if hb and hs: rp = -rng; pos = 99; break
                elif hb:
                    pos = 1; entry = hi; sl_px = lo; tp_px = hi + rng
                    if lk <= sl_px: rp = -rng; break
                    if hk >= tp_px: rp = rng; break
                elif hs:
                    pos = -1; entry = lo; sl_px = hi; tp_px = lo - rng
                    if hk >= sl_px: rp = -rng; break
                    if lk <= tp_px: rp = rng; break
            else:
                if pos == 1:
                    if lk <= sl_px: rp = sl_px - entry; break
                    if hk >= tp_px: rp = rng; break
                    if trail_80 and not be and hk >= entry + 0.80 * rng: be = True; sl_px = entry + 0.15 * rng
                else:
                    if hk >= sl_px: rp = entry - sl_px; break
                    if lk <= tp_px: rp = rng; break
                    if trail_80 and not be and lk <= entry - 0.80 * rng: be = True; sl_px = entry - 0.15 * rng
        if pos in (1, -1) and rp is None:
            rp = (ca[-1] - entry) if pos == 1 else (entry - ca[-1])
        if pos in (1, -1, 99) and rp is not None:
            pnls.append(rp - spr); dts.append(pd.Timestamp(dt))
    return np.array(pnls), pd.DatetimeIndex(dts)

for lbl, sw, tr80 in [
    ("VrFx Base (No Skip, No 80%Trail)", None, False),
    ("VrFx + 80% Profit Trail",          None, True),
    ("VrFx + Skip Wide(>1.5xMed)",       1.5,  False),
    ("VrFx Full(Skip>1.5xMed+80%Trail)", 1.5,  True),
]:
    pv, tv = run_vrfx_fast(sw, tr80)
    print(f"  {lbl:34s} | Full(2020-26)={metrics_from_pnl(pv)} | BT(2020-23)={metrics_from_pnl(pv[tv<'2024-01-01'])} | FT(2024-26)={metrics_from_pnl(pv[tv>='2024-01-01'])} | 2026={metrics_from_pnl(pv[tv>='2026-01-01'])}", flush=True)
