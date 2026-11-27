import MetaTrader5 as mt5
import pandas as pd
import numpy as np

if not mt5.initialize():
    print("MT5 failed")
    exit(1)

rates_h1 = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1, 0, 1000)
rates_m15 = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 2000)
mt5.shutdown()

to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
df_h1 = to_df(rates_h1)
df_m15 = to_df(rates_m15)

# Build Prominent Multi-Day Wedge Detector on H1
def compute_macro_wedge_h1(df, lookback_bars=72, min_pivot_dist=6):
    """
    lookback_bars=72 bar H1 = 72 jam = 3 HARI PENUH
    min_pivot_dist=6 bar H1 = 6 jam (prominence radius)
    Strictly Causal: pivot at k only known at i if k + min_pivot_dist <= i
    """
    n = len(df)
    highs = df["high"].values.astype(float)
    lows  = df["low"].values.astype(float)
    closes = df["close"].values.astype(float)
    atrs   = (df["high"] - df["low"]).rolling(14, min_periods=1).mean().values.astype(float)

    is_peak = np.zeros(n, dtype=bool)
    is_valley = np.zeros(n, dtype=bool)

    rad = min_pivot_dist
    for k in range(rad, n - rad):
        if highs[k] == highs[k - rad : k + rad + 1].max():
            is_peak[k] = True
        if lows[k] == lows[k - rad : k + rad + 1].min():
            is_valley[k] = True

    macro_pos = np.full(n, 0.5, dtype=float)
    macro_u_dist = np.zeros(n, dtype=float)
    macro_l_dist = np.zeros(n, dtype=float)
    macro_u_slope = np.zeros(n, dtype=float)
    macro_l_slope = np.zeros(n, dtype=float)
    macro_roof_proj = np.zeros(n, dtype=float)
    macro_floor_proj = np.zeros(n, dtype=float)

    for i in range(lookback_bars, n):
        # Known peaks/valleys up to i - rad (strictly zero lookahead!)
        w_start = max(0, i - lookback_bars)
        w_end = i - rad

        peaks_idx = [k for k in range(w_start, w_end + 1) if is_peak[k]]
        valleys_idx = [k for k in range(w_start, w_end + 1) if is_valley[k]]

        atr = max(atrs[i], 3.0)
        c = closes[i]

        # Upper Trendline
        if len(peaks_idx) >= 2:
            x1, x2 = peaks_idx[-2], peaks_idx[-1]
            y1, y2 = highs[x1], highs[x2]
            slope_u = (y2 - y1) / max(x2 - x1, 1)
            # Clip extreme slope
            slope_u = np.clip(slope_u, -atr * 0.5, atr * 0.5)
            roof = y2 + slope_u * (i - x2)
        elif len(peaks_idx) == 1:
            slope_u = 0.0
            roof = highs[peaks_idx[0]]
        else:
            slope_u = 0.0
            roof = highs[w_start:i].max()

        # Lower Trendline
        if len(valleys_idx) >= 2:
            u1, u2 = valleys_idx[-2], valleys_idx[-1]
            v1, v2 = lows[u1], lows[u2]
            slope_l = (v2 - v1) / max(u2 - u1, 1)
            slope_l = np.clip(slope_l, -atr * 0.5, atr * 0.5)
            floor = v2 + slope_l * (i - u2)
        elif len(valleys_idx) == 1:
            slope_l = 0.0
            floor = lows[valleys_idx[0]]
        else:
            slope_l = 0.0
            floor = lows[w_start:i].min()

        if roof <= floor + 1.0 * atr:
            mid = 0.5 * (roof + floor)
            roof = mid + 1.0 * atr
            floor = mid - 1.0 * atr

        width = max(roof - floor, 1.0 * atr)
        pos = np.clip((c - floor) / width, 0.0, 1.0)

        macro_pos[i] = pos
        macro_u_dist[i] = (roof - c) / atr
        macro_l_dist[i] = (c - floor) / atr
        macro_u_slope[i] = slope_u / atr
        macro_l_slope[i] = slope_l / atr
        macro_roof_proj[i] = roof
        macro_floor_proj[i] = floor

    df_out = df.copy()
    df_out["Macro_Wedge_Pos"] = macro_pos
    df_out["Macro_Upper_Dist_ATR"] = macro_u_dist
    df_out["Macro_Lower_Dist_ATR"] = macro_l_dist
    df_out["Macro_Upper_Slope"] = macro_u_slope
    df_out["Macro_Lower_Slope"] = macro_l_slope
    df_out["Macro_Roof_Proj"] = macro_roof_proj
    df_out["Macro_Floor_Proj"] = macro_floor_proj
    return df_out

df_h1_wedge = compute_macro_wedge_h1(df_h1, lookback_bars=72, min_pivot_dist=4)

print("H1 Macro Wedge output on 19 Nov:")
sub = df_h1_wedge.loc["2026-11-19 06:00:00":"2026-11-19 16:00:00"]
for t, row in sub.iterrows():
    c = row["close"]
    roof = row["Macro_Roof_Proj"]
    floor = row["Macro_Floor_Proj"]
    pos = row["Macro_Wedge_Pos"]
    du = row["Macro_Upper_Dist_ATR"]
    slp_u = row["Macro_Upper_Slope"]
    print(f"H1 {t} | Close: {c:.2f} | Atap: {roof:.2f} | Lantai: {floor:.2f} | Pos: {pos:.2f} (1=Atap) | Dist_Atap: {du:.2f} ATR | Slope_U: {slp_u:.2f}")
