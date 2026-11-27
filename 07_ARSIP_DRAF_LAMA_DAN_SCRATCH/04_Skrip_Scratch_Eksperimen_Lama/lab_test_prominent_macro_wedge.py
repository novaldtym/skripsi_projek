import os, sys, time, warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier

AUDIT_DIR = r"d:\SKRIPSI INFORMATIKA\02_AUDIT_EKSPERIMEN_REF27"
DATA_DIR  = os.path.join(AUDIT_DIR, "DATASET_SNAPSHOT_RAW")
BASE_DIR  = r"d:\SKRIPSI INFORMATIKA"

sys.path.insert(0, AUDIT_DIR)
sys.path.insert(0, BASE_DIR)
import ref25_ref26_engine as eng

print("=== MEMULAI EKSPERIMEN LAB 2: PROMINENT 3-DAY MACRO WEDGE DETECTOR ===")
t0 = time.time()

to_df_csv = lambda p: pd.read_csv(p).assign(time=lambda x: pd.to_datetime(x["time"])).set_index("time")
df_m15_raw = to_df_csv(os.path.join(DATA_DIR, "XAUUSD_M15_snapshot.csv"))
df_h1_raw  = to_df_csv(os.path.join(DATA_DIR, "XAUUSD_H1_snapshot.csv"))
df_h4_raw  = to_df_csv(os.path.join(DATA_DIR, "XAUUSD_H4_snapshot.csv"))
df_dxy_m15 = to_df_csv(os.path.join(DATA_DIR, "DXY_M15_snapshot.csv"))
df_dxy_h1  = to_df_csv(os.path.join(DATA_DIR, "DXY_H1_snapshot.csv"))
df_dxy_h4  = to_df_csv(os.path.join(DATA_DIR, "DXY_H4_snapshot.csv"))

df_m15 = df_m15_raw[df_m15_raw.index >= max(df_m15_raw.index[0], df_dxy_m15.index[0])].copy()
dxy_al = pd.merge_asof(
    pd.DataFrame({"time": df_m15.index}).sort_values("time"),
    df_dxy_m15.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

# 1. Base 97 Features
print("Mengekstrak 97 Fitur Dasar Kanonikal...")
b_all, fcols97, zb_all, zs_all, atr_all = eng.extract_ref27_ref28_features(
    df_m15, df_h1=df_h1_raw, df_h4=df_h4_raw,
    df_dxy=dxy_al, df_dxy_h1=df_dxy_h1, df_dxy_h4=df_dxy_h4
)

# 2. Prominent 3-Day Macro Wedge on H1 (72 Bar Lookback, 4 Bar Radius)
print("Menghitung Prominent 3-Day Macro Wedge pada H1...")
def compute_macro_wedge_h1(df, lookback_bars=72, min_pivot_dist=4):
    n = len(df)
    highs = df["high"].values.astype(float)
    lows  = df["low"].values.astype(float)
    closes = df["close"].values.astype(float)
    atrs   = (df["high"] - df["low"]).rolling(14, min_periods=1).mean().values.astype(float)

    is_peak = np.zeros(n, dtype=bool)
    is_valley = np.zeros(n, dtype=bool)
    rad = min_pivot_dist
    for k in range(rad, n - rad):
        if highs[k] == highs[k - rad : k + rad + 1].max(): is_peak[k] = True
        if lows[k] == lows[k - rad : k + rad + 1].min(): is_valley[k] = True

    macro_pos = np.full(n, 0.5, dtype=float)
    macro_u_dist = np.zeros(n, dtype=float)
    macro_l_dist = np.zeros(n, dtype=float)
    macro_u_slope = np.zeros(n, dtype=float)
    macro_l_slope = np.zeros(n, dtype=float)

    for i in range(lookback_bars, n):
        w_start = max(0, i - lookback_bars)
        w_end = i - rad
        peaks_idx = [k for k in range(w_start, w_end + 1) if is_peak[k]]
        valleys_idx = [k for k in range(w_start, w_end + 1) if is_valley[k]]
        atr = max(atrs[i], 3.0)
        c = closes[i]

        if len(peaks_idx) >= 2:
            x1, x2 = peaks_idx[-2], peaks_idx[-1]
            y1, y2 = highs[x1], highs[x2]
            slope_u = np.clip((y2 - y1) / max(x2 - x1, 1), -atr * 0.5, atr * 0.5)
            roof = y2 + slope_u * (i - x2)
        elif len(peaks_idx) == 1:
            slope_u = 0.0; roof = highs[peaks_idx[0]]
        else:
            slope_u = 0.0; roof = highs[w_start:i].max()

        if len(valleys_idx) >= 2:
            u1, u2 = valleys_idx[-2], valleys_idx[-1]
            v1, v2 = lows[u1], lows[u2]
            slope_l = np.clip((v2 - v1) / max(u2 - u1, 1), -atr * 0.5, atr * 0.5)
            floor = v2 + slope_l * (i - u2)
        elif len(valleys_idx) == 1:
            slope_l = 0.0; floor = lows[valleys_idx[0]]
        else:
            slope_l = 0.0; floor = lows[w_start:i].min()

        if roof <= floor + 1.0 * atr:
            mid = 0.5 * (roof + floor)
            roof = mid + 1.0 * atr; floor = mid - 1.0 * atr

        width = max(roof - floor, 1.0 * atr)
        pos = np.clip((c - floor) / width, 0.0, 1.0)
        macro_pos[i] = pos
        macro_u_dist[i] = (roof - c) / atr
        macro_l_dist[i] = (c - floor) / atr
        macro_u_slope[i] = slope_u / atr
        macro_l_slope[i] = slope_l / atr

    out = df.copy()
    out["Macro_Wedge_Pos"] = macro_pos
    out["Macro_Upper_Dist_ATR"] = macro_u_dist
    out["Macro_Lower_Dist_ATR"] = macro_l_dist
    out["Macro_Upper_Slope"] = macro_u_slope
    out["Macro_Lower_Slope"] = macro_l_slope
    return out

df_h1_feat = compute_macro_wedge_h1(df_h1_raw)
# Shift 1 bar H1 for strict zero leakage
h1_shifted = df_h1_feat[["Macro_Wedge_Pos", "Macro_Upper_Dist_ATR", "Macro_Lower_Dist_ATR", "Macro_Upper_Slope", "Macro_Lower_Slope"]].shift(1)

m15_times = pd.DataFrame({"time": b_all.index}).sort_values("time")
h1_al = pd.merge_asof(
    m15_times,
    h1_shifted.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time").fillna(0.5)

b_all["Macro_Wedge_Pos"] = h1_al["Macro_Wedge_Pos"].values
b_all["Macro_Upper_Dist_ATR"] = h1_al["Macro_Upper_Dist_ATR"].values
b_all["Macro_Lower_Dist_ATR"] = h1_al["Macro_Lower_Dist_ATR"].values
b_all["Macro_Upper_Slope"] = h1_al["Macro_Upper_Slope"].values
b_all["Macro_Lower_Slope"] = h1_al["Macro_Lower_Slope"].values

# Wedge Compression & Trapped State
b_all["Macro_Wedge_Convergence"] = b_all["Macro_Upper_Slope"] - b_all["Macro_Lower_Slope"]
b_all["Macro_Roof_Resistance_Zone"] = np.where((b_all["Macro_Wedge_Pos"] >= 0.80) & (b_all["Macro_Upper_Slope"] < 0), 1.0, 0.0)

macro_features = [
    "Macro_Wedge_Pos", "Macro_Upper_Dist_ATR", "Macro_Lower_Dist_ATR",
    "Macro_Upper_Slope", "Macro_Lower_Slope", "Macro_Wedge_Convergence", "Macro_Roof_Resistance_Zone"
]
fcols_upgraded = fcols97 + macro_features
print(f"Total Fitur: 97 Base -> {len(fcols_upgraded)} Fitur Upgraded (+7 Fitur Macro Wedge)")

# Dataset split
mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
b = b_all.iloc[mid24_i:].copy()
zb = zb_all[mid24_i:].copy()
zs = zs_all[mid24_i:].copy()
atr_u = atr_all[mid24_i:].copy()

n_total = len(b)
H_MAX = 48
oo_i = n_total - 5000 - H_MAX
te_oos = np.arange(oo_i, oo_i + 5000)
tr_end = oo_i - 96
tr_idx = np.arange(0, tr_end)

df_prices_ext = b.iloc[oo_i : n_total].copy()
c_ext = df_prices_ext["close"].values
h_ext = df_prices_ext["high"].values
l_ext = df_prices_ext["low"].values
n_p = len(c_ext)

# Labels
tb = np.maximum(zb * 2.0, 1.0 * atr_u)
ts = np.maximum(zs * 2.0, 1.0 * atr_u)
y3 = np.zeros(n_total, dtype=int)
for i in range(n_total - H_MAX):
    c0 = b["close"].values[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
    for k in range(1, H_MAX + 1):
        if b["low"].values[i + k] <= c0 - zb[i]: bh = -1; bk = k; break
        if b["high"].values[i + k] >= c0 + tb[i]: bh =  1; bk = k; break
    for k in range(1, H_MAX + 1):
        if b["high"].values[i + k] >= c0 + zs[i]: sh = -1; sk = k; break
        if b["low"].values[i + k] <= c0 - ts[i]: sh =  1; sk = k; break
    if bh == 1 and sh != 1: y3[i] = 1
    elif sh == 1 and bh != 1: y3[i] = 2
    elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2

y_tr = y3[tr_idx]

P_LGBM_M = dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025,
                max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1,
                colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)

print("\nMelatih Model Baseline 97F...")
clf_base = LGBMClassifier(**P_LGBM_M).fit(b[fcols97].iloc[tr_idx].values, y_tr)
p_base = clf_base.predict_proba(b[fcols97].iloc[te_oos].values)

print("Melatih Model Challenger 104F (Macro 3-Day Wedge Enriched)...")
clf_up = LGBMClassifier(**P_LGBM_M).fit(b[fcols_upgraded].iloc[tr_idx].values, y_tr)
p_up = clf_up.predict_proba(b[fcols_upgraded].iloc[te_oos].values)

# Feature Importance
imp_up = pd.Series(clf_up.feature_importances_, index=fcols_upgraded).sort_values(ascending=False)
print("\nFeature Importance 7 Fitur Macro Wedge Baru:")
for f in macro_features:
    rank = list(imp_up.index).index(f) + 1
    print(f"  - {f}: Splits={imp_up[f]} (Rank {rank} dari {len(fcols_upgraded)})")

# Simulation on 5000 OOS
zb_oos = zb[te_oos]
zs_oos = zs[te_oos]
gk_oos = b["GK_Vol_Ratio"].iloc[te_oos].values
atr_oos = (b["ATR_Pct"].iloc[te_oos].values * b["close"].iloc[te_oos].values)

def simulate_strategy(p3, label, margin=0.08, gk_min=0.70, rr=2.0):
    p_buy = p3[:, 1]; p_sell = p3[:, 2]
    sig = np.where((p_buy - p_sell >= margin) & (gk_oos >= gk_min), 1,
          np.where((p_sell - p_buy >= margin) & (gk_oos >= gk_min), -1, 0))
    trades = []
    i = 0; n = len(sig); friction = 0.35
    while i < n:
        if sig[i] == 0: i += 1; continue
        s = int(sig[i]); en = c_ext[i]
        cur_atr = max(float(atr_oos[i]), 2.50)
        sl_d = float(zb_oos[i]) if s == 1 else float(zs_oos[i])
        tp_d = max(sl_d * rr, 1.0 * cur_atr)
        sl_p = en - sl_d if s == 1 else en + sl_d
        tp_p = en + tp_d if s == 1 else en - tp_d
        res = 0.0; ex_b = -1
        if s == 1:
            if l_ext[i] <= sl_p: res = -sl_d; ex_b = i
        else:
            if h_ext[i] >= sl_p: res = -sl_d; ex_b = i
        if ex_b == -1:
            for k in range(i + 1, min(i + 49, n_p)):
                if s == 1:
                    if l_ext[k] <= sl_p: res = -sl_d; ex_b = k; break
                    if h_ext[k] >= tp_p: res =  tp_d; ex_b = k; break
                else:
                    if h_ext[k] >= sl_p: res = -sl_d; ex_b = k; break
                    if l_ext[k] <= tp_p: res =  tp_d; ex_b = k; break
        if ex_b == -1:
            ex_b = min(i + 48, n_p - 1)
            res = (c_ext[ex_b] - en) if s == 1 else (en - c_ext[ex_b])
        trades.append(res - friction)
        i = ex_b + 1
    tr = np.array(trades)
    w = (tr > 0).sum(); l = (tr <= 0).sum()
    wr = w / len(tr) * 100 if len(tr) > 0 else 0
    pnl = tr.sum()
    gross_w = tr[tr > 0].sum() if (tr > 0).any() else 0.0
    gross_l = -tr[tr <= 0].sum() if (tr <= 0).any() else 1.0
    pf = gross_w / gross_l
    eq = np.cumsum(tr); pk = np.maximum.accumulate(np.insert(eq, 0, 0))[1:]
    dd = float(np.max(np.maximum(0, pk - eq))) if len(tr) > 0 else 0
    return dict(label=label, trades=len(tr), win=w, loss=l, wr=wr, pnl=pnl, pf=pf, dd=dd)

print("\n=== HASIL BENCHMARK 5.000 BAR OOS ===")
res_base_skripsi = simulate_strategy(p_base, "BASELINE REF-27 (Skripsi 1:2.0)", margin=0.08, gk_min=0.70, rr=2.0)
res_up_skripsi   = simulate_strategy(p_up,   "CHALLENGER 104F (Skripsi 1:2.0)", margin=0.08, gk_min=0.70, rr=2.0)

res_base_pro = simulate_strategy(p_base, "BASELINE REF-27 (PRO 1:2.2)", margin=0.07, gk_min=0.00, rr=2.2)
res_up_pro   = simulate_strategy(p_up,   "CHALLENGER 104F (PRO 1:2.2)", margin=0.07, gk_min=0.00, rr=2.2)

df_comp = pd.DataFrame([res_base_skripsi, res_up_skripsi, res_base_pro, res_up_pro])
print(df_comp.to_string(index=False))

# Now test on MT5 Live 19 Nov data
import MetaTrader5 as mt5
mt5.initialize()
r_m15 = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 1000)
r_h1  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1, 0, 500)
r_h4  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4, 0, 300)
dxy_sym = "USDX" if mt5.symbol_info("USDX") else ("DXY" if mt5.symbol_info("DXY") else None)
r_dxy = mt5.copy_rates_from_pos(dxy_sym, mt5.TIMEFRAME_M15, 0, 1000) if dxy_sym else r_m15
mt5.shutdown()

to_df_mt5 = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x['time'], unit='s')).set_index('time')
df_live_m15 = to_df_mt5(r_m15)
df_live_h1  = to_df_mt5(r_h1)
df_live_h4  = to_df_mt5(r_h4)
df_live_dxy = to_df_mt5(r_dxy)

b_live, _, _, _, _ = eng.extract_ref27_ref28_features(df_live_m15, df_h1=df_live_h1, df_h4=df_live_h4, df_dxy=df_live_dxy)
df_live_h1_feat = compute_macro_wedge_h1(df_live_h1)
h1_live_shifted = df_live_h1_feat[["Macro_Wedge_Pos", "Macro_Upper_Dist_ATR", "Macro_Lower_Dist_ATR", "Macro_Upper_Slope", "Macro_Lower_Slope"]].shift(1)

m15_live_t = pd.DataFrame({"time": b_live.index}).sort_values("time")
h1_live_al = pd.merge_asof(
    m15_live_t,
    h1_live_shifted.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time").fillna(0.5)

b_live["Macro_Wedge_Pos"] = h1_live_al["Macro_Wedge_Pos"].values
b_live["Macro_Upper_Dist_ATR"] = h1_live_al["Macro_Upper_Dist_ATR"].values
b_live["Macro_Lower_Dist_ATR"] = h1_live_al["Macro_Lower_Dist_ATR"].values
b_live["Macro_Upper_Slope"] = h1_live_al["Macro_Upper_Slope"].values
b_live["Macro_Lower_Slope"] = h1_live_al["Macro_Lower_Slope"].values
b_live["Macro_Wedge_Convergence"] = b_live["Macro_Upper_Slope"] - b_live["Macro_Lower_Slope"]
b_live["Macro_Roof_Resistance_Zone"] = np.where((b_live["Macro_Wedge_Pos"] >= 0.80) & (b_live["Macro_Upper_Slope"] < 0), 1.0, 0.0)

print("\n=== EVALUASI TRANSAKSI 19 NOVEMBER DENGAN MODEL 104F ===")
target_times = ['2026-11-19 09:00:00', '2026-11-19 09:15:00', '2026-11-19 11:45:00']
for t in target_times:
    if pd.Timestamp(t) in b_live.index:
        vb = b_live.loc[pd.Timestamp(t), fcols97].values.reshape(1, -1).astype(float)
        vu = b_live.loc[pd.Timestamp(t), fcols_upgraded].values.reshape(1, -1).astype(float)
        pb = clf_base.predict_proba(vb)[0]
        pu = clf_up.predict_proba(vu)[0]
        m_pos = b_live.loc[pd.Timestamp(t), 'Macro_Wedge_Pos']
        m_roof = b_live.loc[pd.Timestamp(t), 'Macro_Roof_Resistance_Zone']
        print(f"\nCANDLE {t} (Signal 15m later):")
        print(f"  Macro Wedge State: Pos={m_pos:.2f} (1=Atap), Roof_Zone={m_roof:.0f}, Slope_U={b_live.loc[pd.Timestamp(t), 'Macro_Upper_Slope']:.2f}")
        print(f"  BASELINE 97F : P(Noise)={pb[0]:.4f}, P(Buy)={pb[1]:.4f}, P(Sell)={pb[2]:.4f} | Margin={pb[1]-pb[2]:+.4f} -> REKOMENDASI: {'BUY' if pb[1]-pb[2]>=0.08 else 'STANDBY'}")
        print(f"  CHALLENGER 104F: P(Noise)={pu[0]:.4f}, P(Buy)={pu[1]:.4f}, P(Sell)={pu[2]:.4f} | Margin={pu[1]-pu[2]:+.4f} -> REKOMENDASI: {'BUY' if pu[1]-pu[2]>=0.08 else ('SELL' if pu[2]-pu[1]>=0.08 else 'STANDBY (REJECT OPTION)')}")

print(f"\nTotal waktu lab: {time.time() - t0:.1f} detik")
