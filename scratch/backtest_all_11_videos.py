# -*- coding: utf-8 -*-
"""
Empirical Backtest & Forward-Test Audit for all 11 unique educational trading videos
in 'Video belajar/' using real historical Exness XAUUSD data (M5, M15, M30, H1).
Strict causal simulation: intrabar conservative SL-first ordering, spread friction included.
"""
import sys, json, warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from zoneinfo import ZoneInfo
import MetaTrader5 as mt5
import numpy as np
import pandas as pd

NY_TZ = ZoneInfo("America/New_York")
LDN_TZ = ZoneInfo("Europe/London")
UTC_TZ = ZoneInfo("UTC")

# ==============================================================================
# 0. LOAD REAL MT5 DATA (EXNESS XAUUSD)
# ==============================================================================
assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"), "MT5 init failed"

def fetch_df(tf, count):
    rates = mt5.copy_rates_from_pos("XAUUSD", tf, 0, count)
    df = pd.DataFrame(rates)
    df["time"] = pd.to_datetime(df["time"], unit="s", utc=True)
    df.set_index("time", inplace=True)
    for col in ["open", "high", "low", "close"]:
        df[col] = df[col].astype(float)
    df["spread_usd"] = df["spread"].astype(float) * 0.01  # XAUUSD 1 pt = $0.01 (10 pts = $0.10)
    return df.iloc[:-1].copy()  # closed bars only

sym_info = mt5.symbol_info("XAUUSD")
print(f"Symbol XAUUSD | point={sym_info.point} | digits={sym_info.digits} | current_spread_pts={sym_info.spread}")

df_m5  = fetch_df(mt5.TIMEFRAME_M5, 80000)
df_m15 = fetch_df(mt5.TIMEFRAME_M15, 80000)
df_m30 = fetch_df(mt5.TIMEFRAME_M30, 80000)
df_h1  = fetch_df(mt5.TIMEFRAME_H1, 58426)
mt5.shutdown()

print(f"Loaded M5 : {len(df_m5)} ({df_m5.index[0]} -> {df_m5.index[-1]}) | med spread=${df_m5['spread_usd'].median():.3f}")
print(f"Loaded M15: {len(df_m15)} ({df_m15.index[0]} -> {df_m15.index[-1]}) | med spread=${df_m15['spread_usd'].median():.3f}")
print(f"Loaded M30: {len(df_m30)} ({df_m30.index[0]} -> {df_m30.index[-1]}) | med spread=${df_m30['spread_usd'].median():.3f}")
print(f"Loaded H1 : {len(df_h1)} ({df_h1.index[0]} -> {df_h1.index[-1]}) | med spread=${df_h1['spread_usd'].median():.3f}")

def calc_atr(df, n=14):
    c_prev = df["close"].shift(1).fillna(df["close"])
    tr = pd.concat([df["high"] - df["low"], (df["high"] - c_prev).abs(), (df["low"] - c_prev).abs()], axis=1).max(axis=1)
    return tr.rolling(n, min_periods=1).mean()

def calc_rsi(close, n=14):
    d = close.diff()
    g = d.where(d > 0, 0.0).ewm(alpha=1.0 / n, adjust=False).mean()
    l = (-d.where(d < 0, 0.0)).ewm(alpha=1.0 / n, adjust=False).mean()
    return (100.0 - 100.0 / (1.0 + g / (l + 1e-9))).fillna(50.0)

def metrics_from_pnl(pnls, name=""):
    arr = np.asarray(pnls, dtype=float)
    if len(arr) == 0:
        return dict(name=name, trades=0, wr=0.0, pnl=0.0, pf=0.0, dd=0.0, exp=0.0)
    eq = np.cumsum(arr)
    pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    dd = float(np.max(np.maximum(0.0, pk - eq)))
    w = arr[arr > 0]
    l = arr[arr <= 0]
    ws = float(w.sum()) if len(w) else 0.0
    ls = float(-l.sum()) if len(l) else 0.0
    pf = round(ws / ls, 2) if ls > 1e-9 else (99.0 if ws > 0 else 0.0)
    return dict(
        name=name,
        trades=int(len(arr)),
        wr=round(100.0 * len(w) / len(arr), 1),
        pnl=round(float(arr.sum()), 2),
        pf=pf,
        dd=round(dd, 2),
        exp=round(float(arr.mean()), 2),
    )

def sim_bracket_trades(df, signals, sl_arr, tp_arr, friction=0.35, max_hold=96, be_at_pct=None):
    """Conservative single-position backtest (per 0.01 lot / $1 per $1 move, default friction $0.35)."""
    o = df["open"].values; h = df["high"].values; l = df["low"].values; c = df["close"].values
    ts = df.index
    n = len(df)
    pnls = []
    times = []
    i = 0
    while i < n - 2:
        s = int(signals[i])
        if s == 0:
            i += 1
            continue
        entry = c[i]
        sd = float(sl_arr[i])
        td = float(tp_arr[i])
        if sd <= 0.1 or td <= 0.1:
            i += 1
            continue
        sl_px = entry - sd if s == 1 else entry + sd
        tp_px = entry + td if s == 1 else entry - td
        be_armed = False
        ex_pnl = None
        ex_j = min(n - 1, i + max_hold)
        for j in range(i + 1, min(n, i + max_hold + 1)):
            if s == 1:
                if l[j] <= sl_px:
                    ex_pnl = sl_px - entry
                    ex_j = j
                    break
                if h[j] >= tp_px:
                    ex_pnl = td
                    ex_j = j
                    break
                if be_at_pct is not None and not be_armed and h[j] >= entry + be_at_pct * td:
                    be_armed = True
                    sl_px = entry + 0.05 * td
            else:
                if h[j] >= sl_px:
                    ex_pnl = entry - sl_px
                    ex_j = j
                    break
                if l[j] <= tp_px:
                    ex_pnl = td
                    ex_j = j
                    break
                if be_at_pct is not None and not be_armed and l[j] <= entry - be_at_pct * td:
                    be_armed = True
                    sl_px = entry - 0.05 * td
        if ex_pnl is None:
            ex_pnl = (c[ex_j] - entry) if s == 1 else (entry - c[ex_j])
        pnls.append(ex_pnl - friction)
        times.append(ts[i])
        i = ex_j + 1
    return np.array(pnls), pd.DatetimeIndex(times)

def split_bt_ft(pnls, times, cutoff="2025-07-01"):
    ct = pd.Timestamp(cutoff, tz="UTC")
    bt = pnls[times < ct]
    ft = pnls[times >= ct]
    return metrics_from_pnl(bt, f"BT(<{cutoff[:7]})"), metrics_from_pnl(ft, f"FT(>={cutoff[:7]})")

results = {}

# ==============================================================================
# VIDEO 1: modalbaca — Valid Pullback & Real BoS vs Shallow Pullback (M15)
# ==============================================================================
print("\n--- [1] modalbaca: Valid Pullback BoS vs Shallow Pullback ---")
d = df_m15.copy()
atr = calc_atr(d, 14).values
h = d["high"].values; l = d["low"].values; c = d["close"].values
n = len(d)
sig_shallow = np.zeros(n, dtype=int); sl_s = np.zeros(n); tp_s = np.zeros(n)
sig_valid   = np.zeros(n, dtype=int); sl_v = np.zeros(n); tp_v = np.zeros(n)

# Causal structural swing highs/lows (rolling 24 vs 48)
hi24 = pd.Series(h).shift(1).rolling(24).max().fillna(h[0]).values
lo24 = pd.Series(l).shift(1).rolling(24).min().fillna(l[0]).values
ema50 = pd.Series(c).ewm(span=50, adjust=False).mean().values
lo4 = pd.Series(l).shift(1).rolling(4).min().fillna(l[0]).values
hi4 = pd.Series(h).shift(1).rolling(4).max().fillna(h[0]).values
lo12 = pd.Series(l).shift(1).rolling(12).min().fillna(l[0]).values
hi12 = pd.Series(h).shift(1).rolling(12).max().fillna(h[0]).values

for i in range(60, n - 10):
    if c[i] > ema50[i]:
        # Shallow pullback: minor 2-bar dip above upper 25% of 24-bar range, breaks 4-bar high, SL at shallow 4-bar low
        rng = max(hi24[i] - lo24[i], atr[i])
        pos = (c[i] - lo24[i]) / rng
        if pos > 0.72 and c[i - 1] < h[i - 2] and c[i] > hi4[i]:
            dist_sl = max(c[i] - lo4[i] + 0.1 * atr[i], 0.5 * atr[i])
            sig_shallow[i] = 1; sl_s[i] = dist_sl; tp_s[i] = 2.0 * dist_sl
        # Valid pullback: dipped into lower half / prior swing high zone (pos in 0.25..0.58) then broke prior 4-bar high with SL under true 12-bar protective low
        elif 0.25 <= pos <= 0.58 and np.min(l[i-4:i+1]) <= lo24[i] + 0.55 * rng and c[i] > hi4[i]:
            dist_sl = max(c[i] - lo12[i] + 0.2 * atr[i], 1.0 * atr[i])
            sig_valid[i] = 1; sl_v[i] = dist_sl; tp_v[i] = 2.0 * dist_sl

p_sh, t_sh = sim_bracket_trades(d, sig_shallow, sl_s, tp_s, friction=0.35)
p_va, t_va = sim_bracket_trades(d, sig_valid, sl_v, tp_v, friction=0.35)
print("  Shallow BoS (Full):", metrics_from_pnl(p_sh), "| Split:", split_bt_ft(p_sh, t_sh))
print("  Valid Pullback (Full):", metrics_from_pnl(p_va), "| Split:", split_bt_ft(p_va, t_va))

# ==============================================================================
# VIDEO 2: NexFund #1 — EMA 8-21-55 + Rejection Candle + H1->M5 MTF
# ==============================================================================
print("\n--- [2] NexFund #1: EMA 8-21-55 + Rejection + H1->M5 MTF ---")
# On M15
d = df_m15.copy()
c_s = d["close"]; h_s = d["high"]; l_s = d["low"]; o_s = d["open"]
atr15 = calc_atr(d, 14).values
e8  = c_s.ewm(span=8, adjust=False).mean().values
e21 = c_s.ewm(span=21, adjust=False).mean().values
e55 = c_s.ewm(span=55, adjust=False).mean().values
lo_wick = np.minimum(o_s.values, c_s.values) - l_s.values
up_wick = h_s.values - np.maximum(o_s.values, c_s.values)
rng15 = np.maximum(h_s.values - l_s.values, 1e-6)

sig_touch = np.zeros(len(d), dtype=int); sl_t = np.zeros(len(d)); tp_t = np.zeros(len(d))
sig_rej   = np.zeros(len(d), dtype=int); sl_r = np.zeros(len(d)); tp_r = np.zeros(len(d))
for i in range(60, len(d) - 5):
    c_i = c_s.values[i]
    # Direct touch on EMA 8-21 aligned with EMA 55
    if e8[i] > e21[i] > e55[i] and l_s.values[i] <= e8[i] and c_i > e55[i]:
        sig_touch[i] = 1; sl_t[i] = max(1.2 * atr15[i], 2.5); tp_t[i] = 2.0 * sl_t[i]
        # Rejection candle: lower wick >= 40% range and closes bullish above EMA21
        if (lo_wick[i] / rng15[i] >= 0.40) and (c_i > o_s.values[i]) and (c_i > e21[i]):
            sd = max((c_i - l_s.values[i]) + 0.2 * atr15[i], 1.0 * atr15[i])
            sig_rej[i] = 1; sl_r[i] = sd; tp_r[i] = 2.0 * sd
    elif e8[i] < e21[i] < e55[i] and h_s.values[i] >= e8[i] and c_i < e55[i]:
        sig_touch[i] = -1; sl_t[i] = max(1.2 * atr15[i], 2.5); tp_t[i] = 2.0 * sl_t[i]
        if (up_wick[i] / rng15[i] >= 0.40) and (c_i < o_s.values[i]) and (c_i < e21[i]):
            sd = max((h_s.values[i] - c_i) + 0.2 * atr15[i], 1.0 * atr15[i])
            sig_rej[i] = -1; sl_r[i] = sd; tp_r[i] = 2.0 * sd

p_em_t, t_em_t = sim_bracket_trades(d, sig_touch, sl_t, tp_t, friction=0.35)
p_em_r, t_em_r = sim_bracket_trades(d, sig_rej, sl_r, tp_r, friction=0.35)
print("  M15 Touch EMA8-21+55 (Full):", metrics_from_pnl(p_em_t), "| Split:", split_bt_ft(p_em_t, t_em_t))
print("  M15 Reject EMA8-21+55(Full):", metrics_from_pnl(p_em_r), "| Split:", split_bt_ft(p_em_r, t_em_r))

# H1 EMA 55 + M5 EMA 5-8-13 Rejection (2025-10 to 2026-11)
h1_e55 = df_h1["close"].ewm(span=55, adjust=False).mean()
h1_avail = pd.DataFrame({"avail": df_h1.index + pd.Timedelta(hours=1), "h1_c": df_h1["close"].values, "h1_e55": h1_e55.values}).sort_values("avail")
m5_al = pd.merge_asof(pd.DataFrame({"t": df_m5.index}), h1_avail, left_on="t", right_on="avail", direction="backward")
m5_c = df_m5["close"].values; m5_o = df_m5["open"].values; m5_h = df_m5["high"].values; m5_l = df_m5["low"].values
m5_atr = calc_atr(df_m5, 14).values
m5_e5 = df_m5["close"].ewm(span=5, adjust=False).mean().values
m5_e8 = df_m5["close"].ewm(span=8, adjust=False).mean().values
m5_e13 = df_m5["close"].ewm(span=13, adjust=False).mean().values
h1_bull = (m5_al["h1_c"].values > m5_al["h1_e55"].values)
sig_m5 = np.zeros(len(df_m5), dtype=int); sl_m5 = np.zeros(len(df_m5)); tp_m5 = np.zeros(len(df_m5))
for i in range(60, len(df_m5) - 5):
    rng = max(m5_h[i] - m5_l[i], 1e-6)
    lw = min(m5_o[i], m5_c[i]) - m5_l[i]
    uw = m5_h[i] - max(m5_o[i], m5_c[i])
    if h1_bull[i] and m5_e5[i] > m5_e8[i] > m5_e13[i] and m5_l[i] <= m5_e8[i] and m5_c[i] > m5_e5[i] and (lw / rng >= 0.40):
        sd = max((m5_c[i] - m5_l[i]) + 0.3 * m5_atr[i], 1.5 * m5_atr[i], 2.5)
        sig_m5[i] = 1; sl_m5[i] = sd; tp_m5[i] = 2.0 * sd
    elif (not h1_bull[i]) and m5_e5[i] < m5_e8[i] < m5_e13[i] and m5_h[i] >= m5_e8[i] and m5_c[i] < m5_e5[i] and (uw / rng >= 0.40):
        sd = max((m5_h[i] - m5_c[i]) + 0.3 * m5_atr[i], 1.5 * m5_atr[i], 2.5)
        sig_m5[i] = -1; sl_m5[i] = sd; tp_m5[i] = 2.0 * sd
p_m5, t_m5 = sim_bracket_trades(df_m5, sig_m5, sl_m5, tp_m5, friction=0.35, max_hold=96)
print("  H1(55)->M5(5-8-13) Reject (2025-10..2026-11):", metrics_from_pnl(p_m5), "| Split 2026-06:", split_bt_ft(p_m5, t_m5, "2026-06-01"))

# ==============================================================================
# VIDEO 3: NexFund #2 — RSI 14 (Touch vs Exit Conf vs Divergence vs 50 Line)
# ==============================================================================
print("\n--- [3] NexFund #2: RSI 14 (70/30 Touch, Exit Conf, Divergence, 50-Line) ---")
for tf_lbl, d_tf in [("H1(2014-2026)", df_h1), ("M15(2023-2026)", df_m15)]:
    rsi = calc_rsi(d_tf["close"], 14).values
    atrv = calc_atr(d_tf, 14).values
    c_a = d_tf["close"].values; h_a = d_tf["high"].values; l_a = d_tf["low"].values
    ema200 = d_tf["close"].ewm(span=200, adjust=False).mean().values
    nn = len(d_tf)
    s_touch = np.zeros(nn, dtype=int); s_conf = np.zeros(nn, dtype=int)
    s_50 = np.zeros(nn, dtype=int); s_div = np.zeros(nn, dtype=int)
    sd = np.maximum(1.5 * atrv, 3.0); td = 2.0 * sd
    for i in range(210, nn - 5):
        # Touch OB/OS
        if rsi[i] <= 30: s_touch[i] = 1
        elif rsi[i] >= 70: s_touch[i] = -1
        # Exit Confirmation
        if rsi[i - 1] <= 30 and rsi[i] > 30: s_conf[i] = 1
        elif rsi[i - 1] >= 70 and rsi[i] < 70: s_conf[i] = -1
        # 50-Line Trend Continuation
        if c_a[i] > ema200[i] and 42 <= rsi[i - 1] <= 50 and rsi[i] > 50: s_50[i] = 1
        elif c_a[i] < ema200[i] and 50 <= rsi[i - 1] <= 58 and rsi[i] < 50: s_50[i] = -1
        # Causal Regular Divergence over 12-30 bars
        prev_hi_p = np.max(h_a[i-30:i-8]); prev_hi_r = np.max(rsi[i-30:i-8])
        prev_lo_p = np.min(l_a[i-30:i-8]); prev_lo_r = np.min(rsi[i-30:i-8])
        if h_a[i] > prev_hi_p and rsi[i] < prev_hi_r - 3.0 and rsi[i] > 55 and c_a[i] < d_tf["open"].values[i]:
            s_div[i] = -1
        elif l_a[i] < prev_lo_p and rsi[i] > prev_lo_r + 3.0 and rsi[i] < 45 and c_a[i] > d_tf["open"].values[i]:
            s_div[i] = 1
    cutoff = "2024-01-01" if "H1" in tf_lbl else "2025-07-01"
    for nm, sg in [("RSI Touch 30/70", s_touch), ("RSI Exit Conf", s_conf), ("RSI 50-Line+E200", s_50), ("RSI Divergence", s_div)]:
        p, t = sim_bracket_trades(d_tf, sg, sd, td, friction=0.35)
        print(f"  {tf_lbl} | {nm:17s} Full={metrics_from_pnl(p)} | Split={split_bt_ft(p, t, cutoff)}")

# ==============================================================================
# VIDEO 4: NexFund #3 — Trendline Break on CLOSE vs Wick False Break
# ==============================================================================
print("\n--- [4] NexFund #3: Trendline Break CLOSE vs False Break Wick Fade ---")
d = df_m15.copy()
h_a = d["high"].values; l_a = d["low"].values; c_a = d["close"].values; o_a = d["open"].values
atrv = calc_atr(d, 14).values
nn = len(d)
# Strict causal pivot highs/lows (k = i - 3, confirmed by k+1, k+2 <= i - 1)
piv_h = np.zeros(nn, dtype=bool); piv_l = np.zeros(nn, dtype=bool)
for k in range(2, nn - 2):
    if h_a[k] > h_a[k-1] and h_a[k] > h_a[k-2] and h_a[k] >= h_a[k+1] and h_a[k] > h_a[k+2]:
        piv_h[k] = True
    if l_a[k] < l_a[k-1] and l_a[k] < l_a[k-2] and l_a[k] <= l_a[k+1] and l_a[k] < l_a[k+2]:
        piv_l[k] = True

s_close_brk = np.zeros(nn, dtype=int)
s_wick_brk  = np.zeros(nn, dtype=int)
s_false_fade = np.zeros(nn, dtype=int)
sd = np.maximum(1.5 * atrv, 3.5); td = 2.0 * sd
ph_idx_list = []; pl_idx_list = []
for i in range(60, nn - 2):
    k = i - 3
    if piv_h[k]: ph_idx_list.append(k)
    if piv_l[k]: pl_idx_list.append(k)
    if len(pl_idx_list) >= 2 and pl_idx_list[-1] - pl_idx_list[-2] >= 4 and (i - pl_idx_list[-1]) <= 40:
        x1, x2 = pl_idx_list[-2], pl_idx_list[-1]
        if l_a[x2] > l_a[x1]:  # upward trendline
            slope = (l_a[x2] - l_a[x1]) / (x2 - x1)
            tl = l_a[x2] + slope * (i - x2)
            tl_prev = l_a[x2] + slope * (i - 1 - x2)
            if l_a[i] < tl and c_a[i] > tl and c_a[i - 1] >= tl_prev:
                s_wick_brk[i] = -1      # wick pierced down -> naive sells breakdown
                s_false_fade[i] = 1     # false break fade -> buys bounce!
            elif c_a[i] < tl and c_a[i - 1] >= tl_prev:
                s_close_brk[i] = -1     # true candle CLOSE break
    if len(ph_idx_list) >= 2 and ph_idx_list[-1] - ph_idx_list[-2] >= 4 and (i - ph_idx_list[-1]) <= 40:
        x1, x2 = ph_idx_list[-2], ph_idx_list[-1]
        if h_a[x2] < h_a[x1]:  # downward trendline
            slope = (h_a[x2] - h_a[x1]) / (x2 - x1)
            tl = h_a[x2] + slope * (i - x2)
            tl_prev = h_a[x2] + slope * (i - 1 - x2)
            if h_a[i] > tl and c_a[i] < tl and c_a[i - 1] <= tl_prev:
                s_wick_brk[i] = 1
                s_false_fade[i] = -1
            elif c_a[i] > tl and c_a[i - 1] <= tl_prev:
                s_close_brk[i] = 1

for nm, sg in [("Wick Spike Break", s_wick_brk), ("True CLOSE Break", s_close_brk), ("Fade False Break", s_false_fade)]:
    p, t = sim_bracket_trades(d, sg, sd, td, friction=0.35)
    print(f"  M15 | {nm:18s} Full={metrics_from_pnl(p)} | Split={split_bt_ft(p, t)}")

# ==============================================================================
# VIDEO 5: NexFund #4 — Fibonacci Golden Zone 50%-61.8%, SL 78.6%, R:R 1:3 / Peak
# ==============================================================================
print("\n--- [5] NexFund #4: Fibonacci Golden Zone 50%-61.8% ---")
for tf_lbl, d_tf in [("H1(2014-2026)", df_h1), ("M15(2023-2026)", df_m15)]:
    hi60 = d_tf["high"].shift(1).rolling(60).max().values
    lo60 = d_tf["low"].shift(1).rolling(60).min().values
    c_a = d_tf["close"].values; o_a = d_tf["open"].values; h_a = d_tf["high"].values; l_a = d_tf["low"].values
    ema100 = d_tf["close"].ewm(span=100, adjust=False).mean().values
    atrv = calc_atr(d_tf, 14).values
    nn = len(d_tf)
    sg = np.zeros(nn, dtype=int); sd = np.zeros(nn); td = np.zeros(nn)
    for i in range(110, nn - 5):
        rng = hi60[i] - lo60[i]
        if rng < 3.0 * atrv[i]: continue
        candle_rng = max(h_a[i] - l_a[i], 1e-6)
        lw = min(o_a[i], c_a[i]) - l_a[i]
        uw = h_a[i] - max(o_a[i], c_a[i])
        # Uptrend retracement: Golden Zone 38.2%-50% from bottom (=50%-61.8% retrace from top)
        retrace_from_top = (hi60[i] - l_a[i]) / rng
        retrace_from_bot = (h_a[i] - lo60[i]) / rng
        if c_a[i] > ema100[i] and 0.50 <= retrace_from_top <= 0.618 and c_a[i] > lo60[i] + 0.35 * rng and lw / candle_rng >= 0.40 and c_a[i] > o_a[i]:
            sl786 = hi60[i] - 0.786 * rng - 0.1 * atrv[i]
            if c_a[i] > sl786 + 0.5 * atrv[i]:
                sg[i] = 1; sd[i] = c_a[i] - sl786; td[i] = max(hi60[i] - c_a[i], 2.0 * sd[i])
        elif c_a[i] < ema100[i] and 0.50 <= retrace_from_bot <= 0.618 and c_a[i] < hi60[i] - 0.35 * rng and uw / candle_rng >= 0.40 and c_a[i] < o_a[i]:
            sl786 = lo60[i] + 0.786 * rng + 0.1 * atrv[i]
            if sl786 > c_a[i] + 0.5 * atrv[i]:
                sg[i] = -1; sd[i] = sl786 - c_a[i]; td[i] = max(c_a[i] - lo60[i], 2.0 * sd[i])
    p, t = sim_bracket_trades(d_tf, sg, sd, td, friction=0.35)
    cutoff = "2024-01-01" if "H1" in tf_lbl else "2025-07-01"
    print(f"  {tf_lbl} | Fibo Golden Zone Full={metrics_from_pnl(p)} | Split={split_bt_ft(p, t, cutoff)}")

# ==============================================================================
# VIDEO 6: NexFund #5 — EMA 20x50 vs EMA 20x50 + EMA 200 Filter
# ==============================================================================
print("\n--- [6] NexFund #5: EMA 20x50 vs EMA 20x50 + EMA 200 Filter ---")
for tf_lbl, d_tf in [("H1(2014-2026)", df_h1), ("M15(2023-2026)", df_m15)]:
    e20  = d_tf["close"].ewm(span=20, adjust=False).mean().values
    e50  = d_tf["close"].ewm(span=50, adjust=False).mean().values
    e200 = d_tf["close"].ewm(span=200, adjust=False).mean().values
    c_a = d_tf["close"].values; atrv = calc_atr(d_tf, 14).values
    nn = len(d_tf)
    s_raw = np.zeros(nn, dtype=int); s_flt = np.zeros(nn, dtype=int)
    sd = np.maximum(1.5 * atrv, 4.0); td = 2.0 * sd
    for i in range(205, nn - 2):
        up_x = (e20[i-1] <= e50[i-1]) and (e20[i] > e50[i])
        dn_x = (e20[i-1] >= e50[i-1]) and (e20[i] < e50[i])
        if up_x:
            s_raw[i] = 1
            if c_a[i] > e200[i]: s_flt[i] = 1
        elif dn_x:
            s_raw[i] = -1
            if c_a[i] < e200[i]: s_flt[i] = -1
    cutoff = "2024-01-01" if "H1" in tf_lbl else "2025-07-01"
    for nm, sg in [("EMA 20x50 Raw", s_raw), ("EMA 20x50 + E200", s_flt)]:
        p, t = sim_bracket_trades(d_tf, sg, sd, td, friction=0.35)
        print(f"  {tf_lbl} | {nm:18s} Full={metrics_from_pnl(p)} | Split={split_bt_ft(p, t, cutoff)}")

# ==============================================================================
# VIDEO 7: Trade By Data #1 — TORB (London, NY, Nasdaq) Walk-Forward OOS
# ==============================================================================
print("\n--- [7] Trade By Data #1: TORB (London / NY / Nasdaq Opening Range Breakout) ---")
def run_torb(df_tf, step_min, dur_list_min, lookback_days=90):
    ts_utc = df_tf.index
    ts_ldn = ts_utc.tz_convert(LDN_TZ)
    ts_ny  = ts_utc.tz_convert(NY_TZ)
    # Build per-session daily trade outcomes for each candidate duration N
    # Session defs (local tz open -> local tz close):
    #   London: 08:00 -> 16:30 Europe/London
    #   NY    : 08:30 -> 15:00 America/New_York (or 08:00->13:30 NY; video shows 08:00/09:30 splits)
    #   Nasdaq: 09:30 -> 16:00 America/New_York
    sessions = [
        ("London", ts_ldn, 8, 0, 16, 30),
        ("NY",     ts_ny,  8, 0, 13, 30),
        ("Nasdaq", ts_ny,  9, 30, 16, 0),
    ]
    # Precompute daily outcomes per (session, dur) using $100 risk normalized + raw per 0.01 lot
    all_records = {}
    dates_all = sorted(set(ts_ny.date))
    for s_name, tz_idx, sh, sm, eh, em in sessions:
        all_records[s_name] = {}
        # group bars by local date
        loc_dates = tz_idx.date
        loc_min = tz_idx.hour * 60 + tz_idx.minute
        open_m = sh * 60 + sm
        close_m = eh * 60 + em
        df_tmp = pd.DataFrame({
            "o": df_tf["open"].values, "h": df_tf["high"].values, "l": df_tf["low"].values,
            "c": df_tf["close"].values, "spr": df_tf["spread_usd"].values,
            "date": loc_dates, "min": loc_min, "ts": ts_utc
        })
        by_day = {d: g for d, g in df_tmp.groupby("date")}
        for dur in dur_list_min:
            recs = []
            for d, g in by_day.items():
                if d.weekday() >= 5: continue
                or_bars = g[(g["min"] >= open_m) & (g["min"] < open_m + dur)]
                tr_bars = g[(g["min"] >= open_m + dur) & (g["min"] < close_m)]
                if len(or_bars) == 0 or len(tr_bars) < 2: continue
                hi = or_bars["h"].max(); lo = or_bars["l"].min()
                rng = hi - lo
                if rng < 0.50: continue
                # Trigger buy stop at hi or sell stop at lo (conservative OCO: if bar hits both, skip/loss)
                pos = 0; entry = 0.0; sl = 0.0; pnl_pts = None
                for _, b in tr_bars.iterrows():
                    if pos == 0:
                        hit_b = b["h"] >= hi
                        hit_s = b["l"] <= lo
                        if hit_b and hit_s:
                            pnl_pts = -rng; pos = 99; break
                        elif hit_b:
                            pos = 1; entry = hi; sl = lo
                            if b["l"] <= sl: pnl_pts = -rng; pos = 99; break
                        elif hit_s:
                            pos = -1; entry = lo; sl = hi
                            if b["h"] >= sl: pnl_pts = -rng; pos = 99; break
                    else:
                        if pos == 1 and b["l"] <= sl: pnl_pts = -rng; break
                        if pos == -1 and b["h"] >= sl: pnl_pts = -rng; break
                if pos in (1, -1) and pnl_pts is None:
                    last_c = tr_bars["c"].iloc[-1]
                    pnl_pts = (last_c - entry) if pos == 1 else (entry - last_c)
                if pnl_pts is not None:
                    spr = float(tr_bars["spr"].iloc[0])
                    # With $100 risk per trade: R = (pnl_pts - max(spr,0.20)) / rng
                    r_net = (pnl_pts - max(spr, 0.25)) / rng
                    recs.append((pd.Timestamp(d), r_net * 100.0, pnl_pts - max(spr, 0.25), rng))
            all_records[s_name][dur] = pd.DataFrame(recs, columns=["date", "pnl_100r", "pnl_001lot", "rng"])

    # Monthly zero-lookahead walk-forward selection
    wf_100r = []; wf_001 = []; wf_dates = []
    months = sorted(set((d.year, d.month) for d in dates_all))
    for y, m in months:
        m_start = pd.Timestamp(year=y, month=m, day=1)
        m_end = m_start + pd.offsets.MonthBegin(1)
        lb_start = m_start - pd.Timedelta(days=lookback_days)
        for s_name, _, _, _, _, _ in sessions:
            best_dur = None; best_sum = -1e18
            for dur in dur_list_min:
                rdf = all_records[s_name][dur]
                if len(rdf) == 0: continue
                hist = rdf[(rdf["date"] >= lb_start) & (rdf["date"] < m_start)]
                if len(hist) >= 10:
                    sm = hist["pnl_100r"].sum()
                    if sm > best_sum:
                        best_sum = sm; best_dur = dur
            if best_dur is not None:
                cur_m = all_records[s_name][best_dur]
                oos_m = cur_m[(cur_m["date"] >= m_start) & (cur_m["date"] < m_end)]
                for _, rr in oos_m.iterrows():
                    wf_100r.append(rr["pnl_100r"]); wf_001.append(rr["pnl_001lot"]); wf_dates.append(rr["date"])
    return np.array(wf_100r), np.array(wf_001), pd.DatetimeIndex(wf_dates), all_records

p100_m15, p01_m15, dt_m15, rec_m15 = run_torb(df_m15, 15, [15, 30, 45, 60, 90, 120, 150], lookback_days=365)
print("  TORB Walk-Forward 1Y Lookback (M15 OOS 2024-07..2026-11) [$100/R]:", metrics_from_pnl(p100_m15))
print("  TORB Walk-Forward 1Y Lookback (M15 OOS 2024-07..2026-11) [0.01 lot]:", metrics_from_pnl(p01_m15))
if len(dt_m15) > 0:
    print("    -> 2026 YTD Only [$100/R]:", metrics_from_pnl(p100_m15[dt_m15 >= "2026-01-01"]))

p100_m5, p01_m5, dt_m5, rec_m5 = run_torb(df_m5, 5, [5, 10, 15, 20, 30, 45, 60, 90, 120, 150], lookback_days=90)
print("  TORB Walk-Forward 90d Lookback (M5 OOS 2026-01..2026-11) [$100/R]:", metrics_from_pnl(p100_m5))
# Also test fixed durations mentioned in video on M5: London 30m, NY 10m, Nasdaq 5m
comb_fix_m5 = pd.concat([
    rec_m5["London"][30], rec_m5["NY"][10], rec_m5["Nasdaq"][5]
]).sort_values("date")
print("  TORB Fixed Demo Params (Ldn30/NY10/Nsdq5, M5 2025-10..2026-11) [$100/R]:", metrics_from_pnl(comb_fix_m5["pnl_100r"].values))

# ==============================================================================
# VIDEO 8: Trade By Data #2 — Pre-Weekend Close Friday Effect (16:00-16:55 NY)
# ==============================================================================
print("\n--- [8] Trade By Data #2: Friday Pre-Weekend Close (16:00->16:55 NY) ---")
# 1) 12.8-year check on H1 (2014-2026): 16:00 NY -> 17:00 NY bar
df_h1_ny = df_h1.copy()
df_h1_ny["ny"] = df_h1_ny.index.tz_convert(NY_TZ)
df_h1_ny["ny_date"] = df_h1_ny["ny"].dt.date
df_h1_ny["ny_wd"] = df_h1_ny["ny"].dt.weekday
df_h1_ny["ny_hr"] = df_h1_ny["ny"].dt.hour
mon_16_map = df_h1_ny[(df_h1_ny["ny_wd"] == 0) & (df_h1_ny["ny_hr"] == 15)].set_index("ny_date")["close"].to_dict()
# Wait: 15:00-16:00 NY bar close = price AT 16:00 NY! And 16:00-17:00 NY bar close = price AT 16:59 NY!
fri_down_raw, fri_down_net, fri_up_net, mon_thu_net, fri_dates = [], [], [], [], []
for idx_t, row in df_h1_ny[df_h1_ny["ny_hr"] == 16].iterrows():
    # bar open at 16:00 NY, close at 16:59 NY (just before weekend market close on Friday!)
    d_ny = row["ny_date"]
    wd = row["ny_wd"]
    spr = float(row["spread_usd"])
    ret_01 = (row["close"] - row["open"]) * 10.0  # 0.1 lot = $10 per $1 move (matches video 0.1 lot!)
    net_01 = ret_01 - spr * 10.0
    if wd == 4:
        # find Monday of this week (d_ny - 4 days)
        mon_d = d_ny - pd.Timedelta(days=4)
        mon_c = mon_16_map.get(mon_d, None)
        if mon_c is not None:
            if row["open"] < mon_c:
                fri_down_raw.append(ret_01)
                fri_down_net.append(net_01)
                fri_dates.append(pd.Timestamp(d_ny))
            else:
                fri_up_net.append(net_01)
    elif wd in (0, 1, 2, 3):
        mon_thu_net.append(net_01)

fri_dates = pd.DatetimeIndex(fri_dates)
fri_down_net = np.array(fri_down_net)
print("  H1 (2014-2026) Fri Down-Week 0.1 lot RAW:", metrics_from_pnl(fri_down_raw))
print("  H1 (2014-2026) Fri Down-Week 0.1 lot NET(real spread):", metrics_from_pnl(fri_down_net))
print("    -> Split <2024 vs >=2024:", metrics_from_pnl(fri_down_net[fri_dates < "2024-01-01"], "2014-2023"), metrics_from_pnl(fri_down_net[fri_dates >= "2024-01-01"], "2024-2026"))
print("    -> 2026 YTD Only:", metrics_from_pnl(fri_down_net[fri_dates >= "2026-01-01"], "2026 YTD"))
print("  H1 Control: Fri Up-Week 0.1 lot NET:", metrics_from_pnl(fri_up_net))
print("  H1 Control: Mon-Thu 16:00-17:00 NY NET:", metrics_from_pnl(mon_thu_net))

# 2) Exact M5 (16:00 -> 16:55 NY) on 2025-10..2026-11
df_m5_ny = df_m5.copy()
df_m5_ny["ny"] = df_m5_ny.index.tz_convert(NY_TZ)
df_m5_ny["ny_date"] = df_m5_ny["ny"].dt.date
df_m5_ny["ny_hm"] = df_m5_ny["ny"].dt.hour * 60 + df_m5_ny["ny"].dt.minute
df_m5_ny["ny_wd"] = df_m5_ny["ny"].dt.weekday
mon_16_m5 = df_m5_ny[(df_m5_ny["ny_wd"] == 0) & (df_m5_ny["ny_hm"] == 955)].set_index("ny_date")["close"].to_dict()
m5_fri_pnls, m5_fri_dt, m5_fri_spr = [], [], []
for d_ny, g in df_m5_ny[df_m5_ny["ny_wd"] == 4].groupby("ny_date"):
    b_open = g[g["ny_hm"] == 960]   # 16:00 NY bar
    b_cls  = g[g["ny_hm"] == 1010]  # 16:50-16:55 NY bar close = 16:55 NY!
    mon_c = mon_16_m5.get(d_ny - pd.Timedelta(days=4), None)
    if len(b_open) and len(b_cls) and mon_c is not None:
        ep = float(b_open["open"].iloc[0]); xp = float(b_cls["close"].iloc[0])
        spr = float(b_open["spread_usd"].iloc[0])
        if ep < mon_c:
            m5_fri_pnls.append((xp - ep) * 10.0 - spr * 10.0)
            m5_fri_dt.append(str(d_ny))
            m5_fri_spr.append(round(spr, 2))
print("  M5 Exact (16:00->16:55 NY, 2025-10..2026-11) 0.1 lot NET:", metrics_from_pnl(m5_fri_pnls), "| avg spread=$", round(float(np.mean(m5_fri_spr)) if m5_fri_spr else 0, 2))
if m5_fri_dt:
    print("    Last 10 trades (date, net$):", list(zip(m5_fri_dt[-10:], [round(x, 2) for x in m5_fri_pnls[-10:]])))

# ==============================================================================
# VIDEO 9: Trade By Data #3 — Intraday Asian Session Winter Effect (Nov-Mar)
# ==============================================================================
print("\n--- [9] Trade By Data #3: Asian Session Winter Effect (Nov-Mar vs Apr-Oct) ---")
# Exact on M15 (2023-2026): Buy 16:45/16:50 NY -> Close 03:00 NY, SL = lowest of prev 8h (08:45-16:45 NY)
def run_asian_season(df_tf, use_1645=True):
    ny = df_tf.index.tz_convert(NY_TZ)
    tmp = pd.DataFrame({
        "o": df_tf["open"].values, "h": df_tf["high"].values, "l": df_tf["low"].values,
        "c": df_tf["close"].values, "spr": df_tf["spread_usd"].values,
        "ny_date": ny.date, "ny_hm": ny.hour * 60 + ny.minute, "ny_month": ny.month, "ny_wd": ny.weekday
    }, index=df_tf.index)
    win_100r, sum_100r, win_001, sum_001, win_dt = [], [], [], [], []
    # Find all bars around 16:45-17:00 NY (Weekday Mon-Thu/Sun->Fri)
    entries = tmp[(tmp["ny_hm"] == (16*60+45 if use_1645 else 17*60)) & (tmp["ny_wd"].isin([0,1,2,3,6]))]
    for ts_e, erow in entries.iterrows():
        # Prev 8 hours lows
        lb = tmp[(tmp.index >= ts_e - pd.Timedelta(hours=8)) & (tmp.index <= ts_e)]
        if len(lb) < 4: continue
        sl_px = float(lb["l"].min())
        entry = float(erow["c"])
        risk = entry - sl_px
        if risk < 1.0: continue
        # Hold until 03:00 NY next morning (<= 11 hours later)
        fwd = tmp[(tmp.index > ts_e) & (tmp.index <= ts_e + pd.Timedelta(hours=11))]
        # stop at first bar >= 03:00 NY
        pnl_pts = None
        for ts_f, frow in fwd.iterrows():
            if frow["l"] <= sl_px:
                pnl_pts = -risk
                break
            if frow["ny_hm"] >= 3 * 60 and frow["ny_hm"] < 10 * 60:
                pnl_pts = frow["o"] - entry
                break
        if pnl_pts is None and len(fwd):
            pnl_pts = fwd["c"].iloc[-1] - entry
        if pnl_pts is not None:
            spr = max(float(erow["spr"]), 0.25)
            net_001 = pnl_pts - spr
            net_100r = (net_001 / risk) * 100.0
            if erow["ny_month"] in (11, 12, 1, 2, 3):
                win_100r.append(net_100r); win_001.append(net_001); win_dt.append(ts_e)
            else:
                sum_100r.append(net_100r); sum_001.append(net_001)
    return np.array(win_100r), np.array(sum_100r), np.array(win_001), np.array(sum_001), pd.DatetimeIndex(win_dt)

w100_h1, s100_h1, w01_h1, s01_h1, wdt_h1 = run_asian_season(df_h1, use_1645=False)
print("  H1 (2014-2026) Winter Nov-Mar [$100/R]:", metrics_from_pnl(w100_h1), "| Summer Apr-Oct:", metrics_from_pnl(s100_h1))
print("    -> Winter Split <2024 vs >=2024:", metrics_from_pnl(w100_h1[wdt_h1 < "2024-01-01"], "2014-23"), metrics_from_pnl(w100_h1[wdt_h1 >= "2024-01-01"], "2024-26"))
w100_m15, s100_m15, w01_m15, s01_m15, wdt_m15 = run_asian_season(df_m15, use_1645=True)
print("  M15(2023-2026) Winter Nov-Mar [$100/R]:", metrics_from_pnl(w100_m15), "| Summer Apr-Oct:", metrics_from_pnl(s100_m15))

# ==============================================================================
# VIDEO 10: Vortex_Trader — MTF Top-Down SMC (H1 Bias + M15 FVG + M5 CHoCH)
# ==============================================================================
print("\n--- [10] Vortex_Trader: MTF SMC (H1 Bias + M15 FVG + M5 CHoCH) ---")
# Align H1 EMA20>EMA50 + H1 HH/HL -> M15 FVG Bull/Bear -> M5 CHoCH confirmation (2025-10..2026-11)
h1_c = df_h1["close"]; h1_e20 = h1_c.ewm(span=20, adjust=False).mean(); h1_e50 = h1_c.ewm(span=50, adjust=False).mean()
h1_bias_df = pd.DataFrame({"avail": df_h1.index + pd.Timedelta(hours=1), "h1_bias": np.where(h1_e20 > h1_e50, 1, -1)}).sort_values("avail")

# Detect causal M15 FVGs available at m15_open + 15m
m15_h = df_m15["high"].values; m15_l = df_m15["low"].values; m15_c = df_m15["close"].values
m15_atr = calc_atr(df_m15, 14).values
m15_avail_ts = df_m15.index + pd.Timedelta(minutes=15)

# Run loop over M5 (80k bars = 2025-10 to 2026-11)
m5_t = df_m5.index; m5_o = df_m5["open"].values; m5_h = df_m5["high"].values; m5_l = df_m5["low"].values; m5_c = df_m5["close"].values
m5_atr = calc_atr(df_m5, 14).values
m5_h1 = pd.merge_asof(pd.DataFrame({"t": m5_t}), h1_bias_df, left_on="t", right_on="avail", direction="backward")["h1_bias"].values

# Pre-build M15 FVG list
bull_fvgs_m15 = []; bear_fvgs_m15 = []
for j in range(2, len(df_m15)):
    if m15_l[j] > m15_h[j-2] + 0.15 * m15_atr[j]:
        bull_fvgs_m15.append((m15_avail_ts[j], m15_h[j-2], m15_l[j]))
    if m15_h[j] < m15_l[j-2] - 0.15 * m15_atr[j]:
        bear_fvgs_m15.append((m15_avail_ts[j], m15_h[j], m15_l[j-2]))

# Evaluate M5 blind touch M15 FVG vs M5 CHoCH confirmation (break above recent 6-bar M5 lower-high after tapping M15 FVG)
sig_fvg_blind = np.zeros(len(df_m5), dtype=int); sl_fb = np.zeros(len(df_m5)); tp_fb = np.zeros(len(df_m5))
sig_fvg_choch = np.zeros(len(df_m5), dtype=int); sl_fc = np.zeros(len(df_m5)); tp_fc = np.zeros(len(df_m5))

b_ptr = 0; s_ptr = 0
active_b = []; active_s = []
start_ts = m5_t[0]
while b_ptr < len(bull_fvgs_m15) and bull_fvgs_m15[b_ptr][0] < start_ts: b_ptr += 1
while s_ptr < len(bear_fvgs_m15) and bear_fvgs_m15[s_ptr][0] < start_ts: s_ptr += 1

for i in range(20, len(df_m5) - 5):
    t_i = m5_t[i]
    while b_ptr < len(bull_fvgs_m15) and bull_fvgs_m15[b_ptr][0] <= t_i:
        active_b.append(bull_fvgs_m15[b_ptr]); b_ptr += 1
    while s_ptr < len(bear_fvgs_m15) and bear_fvgs_m15[s_ptr][0] <= t_i:
        active_s.append(bear_fvgs_m15[s_ptr]); s_ptr += 1
    # Keep unmitigated FVGs born within 24h
    active_b = [z for z in active_b if (t_i - z[0]) <= pd.Timedelta(hours=24) and m5_c[i] >= z[1]]
    active_s = [z for z in active_s if (t_i - z[0]) <= pd.Timedelta(hours=24) and m5_c[i] <= z[2]]

    bias = m5_h1[i]
    hi6_prev = np.max(m5_h[i-6:i]); lo6_prev = np.min(m5_l[i-6:i])
    if bias == 1 and active_b:
        z0, zlo, zhi = active_b[-1]
        in_now = (m5_l[i] <= zhi and m5_c[i] >= zlo)
        in_rec = (np.min(m5_l[i-4:i+1]) <= zhi and m5_c[i] >= zlo)
        sd = max(m5_c[i] - zlo + 0.5 * m5_atr[i], 2.0 * m5_atr[i], 3.0)
        if in_now:
            sig_fvg_blind[i] = 1; sl_fb[i] = sd; tp_fb[i] = 2.0 * sd
        if in_rec and m5_c[i] > hi6_prev:  # M5 CHoCH upward!
            sig_fvg_choch[i] = 1; sl_fc[i] = sd; tp_fc[i] = 2.0 * sd
    elif bias == -1 and active_s:
        z0, zlo, zhi = active_s[-1]
        in_now = (m5_h[i] >= zlo and m5_c[i] <= zhi)
        in_rec = (np.max(m5_h[i-4:i+1]) >= zlo and m5_c[i] <= zhi)
        sd = max(zhi - m5_c[i] + 0.5 * m5_atr[i], 2.0 * m5_atr[i], 3.0)
        if in_now:
            sig_fvg_blind[i] = -1; sl_fb[i] = sd; tp_fb[i] = 2.0 * sd
        if in_rec and m5_c[i] < lo6_prev:  # M5 CHoCH downward!
            sig_fvg_choch[i] = -1; sl_fc[i] = sd; tp_fc[i] = 2.0 * sd

pf_b, tf_b = sim_bracket_trades(df_m5, sig_fvg_blind, sl_fb, tp_fb, friction=0.35, max_hold=96)
pf_c, tf_c = sim_bracket_trades(df_m5, sig_fvg_choch, sl_fc, tp_fc, friction=0.35, max_hold=96)
print("  M5 Blind Tap M15 FVG (2025-10..2026-11):", metrics_from_pnl(pf_b))
print("  M5 H1Bias+M15FVG+M5 CHoCH (2025-10..2026-11):", metrics_from_pnl(pf_c), "| 2026-06+:", split_bt_ft(pf_c, tf_c, "2026-06-01"))

# ==============================================================================
# VIDEO 11: VrFx — Morning Range Breakout (07:00-10:30 WIB = 00:00-03:30 UTC, M30 2020-2026)
# ==============================================================================
print("\n--- [11] VrFx: Morning Range Breakout (07:00-10:30 WIB, M30 2020-2026) ---")
d30 = df_m30.copy()
d30["date"] = d30.index.date
d30["utc_hm"] = d30.index.hour * 60 + d30.index.minute
morn_groups = {dt: g for dt, g in d30.groupby("date")}
all_ranges = []
for dt, g in sorted(morn_groups.items()):
    if pd.Timestamp(dt).weekday() >= 5: continue
    m7 = g[(g["utc_hm"] >= 0) & (g["utc_hm"] <= 180)]  # 00:00..03:00 open -> closes at 03:30 UTC = 7 candles!
    if len(m7) == 7:
        all_ranges.append((dt, m7["high"].max() - m7["low"].min()))
med_rng_hist = pd.Series([r[1] for r in all_ranges], index=[r[0] for r in all_ranges]).rolling(60, min_periods=10).median().shift(1)

def run_vrfx(skip_wide_mult=None, trail_80=False):
    pnls, dts = [], []
    for dt, g in sorted(morn_groups.items()):
        if pd.Timestamp(dt).weekday() >= 5: continue
        m7 = g[(g["utc_hm"] >= 0) & (g["utc_hm"] <= 180)]
        after = g[g["utc_hm"] >= 210]  # 03:30 UTC (10:30 WIB) until 23:30 UTC
        if len(m7) != 7 or len(after) < 2: continue
        hi = float(m7["high"].max()); lo = float(m7["low"].min())
        rng = hi - lo
        if rng < 1.0: continue
        if skip_wide_mult is not None and dt in med_rng_hist.index and not np.isnan(med_rng_hist.loc[dt]):
            if rng > skip_wide_mult * float(med_rng_hist.loc[dt]):
                continue
        pos = 0; entry = 0.0; sl_px = 0.0; tp_px = 0.0; be_armed = False; res_pnl = None
        for _, b in after.iterrows():
            if pos == 0:
                hb = b["high"] >= hi; hs = b["low"] <= lo
                if hb and hs:
                    res_pnl = -rng; pos = 99; break
                elif hb:
                    pos = 1; entry = hi; sl_px = lo; tp_px = hi + rng
                    if b["low"] <= sl_px: res_pnl = -rng; break
                    if b["high"] >= tp_px: res_pnl = rng; break
                elif hs:
                    pos = -1; entry = lo; sl_px = hi; tp_px = lo - rng
                    if b["high"] >= sl_px: res_pnl = -rng; break
                    if b["low"] <= tp_px: res_pnl = rng; break
            else:
                if pos == 1:
                    if b["low"] <= sl_px: res_pnl = sl_px - entry; break
                    if b["high"] >= tp_px: res_pnl = rng; break
                    if trail_80 and not be_armed and b["high"] >= entry + 0.80 * rng:
                        be_armed = True; sl_px = entry + 0.15 * rng
                else:
                    if b["high"] >= sl_px: res_pnl = entry - sl_px; break
                    if b["low"] <= tp_px: res_pnl = rng; break
                    if trail_80 and not be_armed and b["low"] <= entry - 0.80 * rng:
                        be_armed = True; sl_px = entry - 0.15 * rng
        if pos in (1, -1) and res_pnl is None:
            last_c = float(after["close"].iloc[-1])
            res_pnl = (last_c - entry) if pos == 1 else (entry - last_c)
        if pos in (1, -1, 99) and res_pnl is not None:
            spr = max(float(after["spread_usd"].iloc[0]), 0.25)
            pnls.append(res_pnl - spr)
            dts.append(pd.Timestamp(dt))
    return np.array(pnls), pd.DatetimeIndex(dts)

for lbl, sw, tr80 in [
    ("VrFx Base (No Skip, No 80%Trail)", None, False),
    ("VrFx + 80% Profit Trail",          None, True),
    ("VrFx + Skip Wide(>1.5xMed)",       1.5,  False),
    ("VrFx Full(Skip>1.5xMed + 80%Trail)", 1.5, True),
]:
    pv, tv = run_vrfx(sw, tr80)
    bt = pv[tv < "2024-01-01"]; ft = pv[tv >= "2024-01-01"]; ft26 = pv[tv >= "2026-01-01"]
    print(f"  {lbl:34s} | Full(2020-26)={metrics_from_pnl(pv)} | BT(2020-23)={metrics_from_pnl(bt)} | FT(2024-26)={metrics_from_pnl(ft)} | 2026={metrics_from_pnl(ft26)}")
