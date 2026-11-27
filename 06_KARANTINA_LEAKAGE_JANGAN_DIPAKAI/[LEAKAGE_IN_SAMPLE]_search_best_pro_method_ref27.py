import os, sys, json, joblib
import numpy as np
import pandas as pd

AUDIT_DIR = r"d:\SKRIPSI INFORMATIKA\02_AUDIT_EKSPERIMEN_REF27"
DATA_DIR  = os.path.join(AUDIT_DIR, "DATASET_SNAPSHOT_RAW")
BASE_DIR  = r"d:\SKRIPSI INFORMATIKA"

sys.path.insert(0, AUDIT_DIR)
sys.path.insert(0, BASE_DIR)
import ref25_ref26_engine as eng

to_df = lambda p: pd.read_csv(p).assign(time=lambda x: pd.to_datetime(x["time"])).set_index("time")
df_m15_raw = to_df(os.path.join(DATA_DIR, "XAUUSD_M15_snapshot.csv"))
df_h1_raw  = to_df(os.path.join(DATA_DIR, "XAUUSD_H1_snapshot.csv"))
df_h4_raw  = to_df(os.path.join(DATA_DIR, "XAUUSD_H4_snapshot.csv"))
df_dxy_m15 = to_df(os.path.join(DATA_DIR, "DXY_M15_snapshot.csv"))
df_dxy_h1  = to_df(os.path.join(DATA_DIR, "DXY_H1_snapshot.csv"))
df_dxy_h4  = to_df(os.path.join(DATA_DIR, "DXY_H4_snapshot.csv"))

df_m15 = df_m15_raw[df_m15_raw.index >= max(df_m15_raw.index[0], df_dxy_m15.index[0])].copy()
dxy_al = pd.merge_asof(
    pd.DataFrame({"time": df_m15.index}).sort_values("time"),
    df_dxy_m15.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

b_all, fcols, zb_all, zs_all, atr_all = eng.extract_ref27_ref28_features(
    df_m15, df_h1=df_h1_raw, df_h4=df_h4_raw,
    df_dxy=dxy_al, df_dxy_h1=df_dxy_h1, df_dxy_h4=df_dxy_h4
)
mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
b = b_all.iloc[mid24_i:].copy()

n_total = len(b)
H_MAX = 48
oo_i = n_total - 5000 - H_MAX
te_oos = np.arange(oo_i, oo_i + 5000)
df_oos = b.iloc[te_oos].copy()
df_prices_extended = b.iloc[oo_i : n_total].copy()

c_ext = df_prices_extended["close"].values
h_ext = df_prices_extended["high"].values
l_ext = df_prices_extended["low"].values
n_p = len(c_ext)
atr_usd_oos = (df_oos["ATR_Pct"].values * df_oos["close"].values) if "ATR_Pct" in df_oos.columns else df_oos["ATR_14"].values
spread_oos = df_oos["spread"].values * 0.01 if "spread" in df_oos.columns else np.full(len(df_oos), 0.15)

zb_oos = zb_all[mid24_i:][te_oos]
zs_oos = zs_all[mid24_i:][te_oos]

m27 = joblib.load(os.path.join(BASE_DIR, "model_m15_skripsi_v27.pkl"))
X_oos = df_oos[m27.feature_cols].values.astype(float)
gk_oos = df_oos["GK_Vol_Ratio"].values.astype(float)

p27 = m27.predict_proba(X_oos)
p_buy = p27[:, 1]; p_sell = p27[:, 2]

# 1. TEST PULLBACK LIMIT RETEST DENGAN REF-27
def sim_limit(mg, gk, sl, tp, pb_atr=0.35, min_pb=1.50, max_wait=4, friction=0.35):
    sig = np.where((p_buy - p_sell >= mg) & (gk_oos >= gk), 1,
          np.where((p_sell - p_buy >= mg) & (gk_oos >= gk), -1, 0))
    trades = []
    bar_idx = 0
    n_oos = len(sig)
    while bar_idx < n_oos:
        if sig[bar_idx] == 0:
            bar_idx += 1; continue
        s = int(sig[bar_idx])
        c_i = c_ext[bar_idx]
        cur_atr = max(float(atr_usd_oos[bar_idx]), 2.50)
        pb_d = max(min_pb, min(round(pb_atr * cur_atr, 2), 8.00))
        limit_p = c_i - pb_d if s == 1 else c_i + pb_d
        cur_spr = float(spread_oos[bar_idx]) if bar_idx < len(spread_oos) else 0.15
        is_fill = False; fill_b = -1
        for w in range(1, max_wait + 1):
            cand_idx = bar_idx + w
            if cand_idx >= n_p: break
            if s == 1 and (l_ext[cand_idx] + cur_spr) <= limit_p:
                is_fill = True; fill_b = cand_idx; break
            elif s == -1 and h_ext[cand_idx] >= limit_p:
                is_fill = True; fill_b = cand_idx; break
        if not is_fill:
            bar_idx += (max_wait + 1); continue
        sl_p = limit_p - sl if s == 1 else limit_p + sl
        tp_p = limit_p + tp if s == 1 else limit_p - tp
        raw_res = 0.0; exit_bar = -1
        if s == 1:
            if l_ext[fill_b] <= sl_p: raw_res = -sl; exit_bar = fill_b
        else:
            if h_ext[fill_b] >= sl_p: raw_res = -sl; exit_bar = fill_b
        if exit_bar == -1:
            for k in range(fill_b + 1, min(fill_b + 49, n_p)):
                if s == 1:
                    if l_ext[k] <= sl_p: raw_res = -sl; exit_bar = k; break
                    if h_ext[k] >= tp_p: raw_res = tp; exit_bar = k; break
                else:
                    if h_ext[k] >= sl_p: raw_res = -sl; exit_bar = k; break
                    if l_ext[k] <= tp_p: raw_res = tp; exit_bar = k; break
        if exit_bar == -1:
            exit_bar = min(fill_b + 48, n_p - 1)
            raw_res = (c_ext[exit_bar] - limit_p) if s == 1 else (limit_p - c_ext[exit_bar])
        trades.append(raw_res - friction)
        bar_idx = exit_bar + 1
    tr = np.array(trades)
    if len(tr) == 0: return None
    win = np.sum(tr > 0); loss = np.sum(tr <= 0)
    pnl = np.sum(tr); wr = win / len(tr) * 100
    ratio = (win / loss) if loss > 0 else 999
    gw = np.sum(tr[tr > 0]); gl = abs(np.sum(tr[tr < 0]))
    pf = (gw / gl) if gl > 0 else 999
    cumsum = np.cumsum(tr); peak = np.maximum.accumulate(cumsum); dd = np.max(peak - cumsum)
    return {
        "mode": "LIMIT", "mg": mg, "gk": gk, "sl": sl, "tp": tp, "pb_atr": pb_atr, "min_pb": min_pb,
        "trades": len(tr), "win": int(win), "loss": int(loss), "wr": round(wr, 1), "ratio": round(ratio, 2),
        "net_pnl": round(pnl, 2), "pf": round(pf, 2), "dd": round(dd, 2)
    }

# 2. TEST MARKET ORDER DENGAN DYNAMIC ZONE-SL ATAU FIXED SL/TP
def sim_market(mg, gk, sl_mode="dynamic", sl_val=16.0, tp_val=20.0, rr_dyn=2.0, friction=0.35):
    sig = np.where((p_buy - p_sell >= mg) & (gk_oos >= gk), 1,
          np.where((p_sell - p_buy >= mg) & (gk_oos >= gk), -1, 0))
    trades = []
    bar_idx = 0
    n_oos = len(sig)
    while bar_idx < n_oos:
        if sig[bar_idx] == 0:
            bar_idx += 1; continue
        s = int(sig[bar_idx])
        en_p = c_ext[bar_idx]
        cur_atr = max(float(atr_usd_oos[bar_idx]), 2.50)
        if sl_mode == "dynamic":
            sl_dist = float(zb_oos[bar_idx]) if s == 1 else float(zs_oos[bar_idx])
            tp_dist = max(sl_dist * rr_dyn, 1.0 * cur_atr)
        else:
            sl_dist = sl_val; tp_dist = tp_val
        sl_p = en_p - sl_dist if s == 1 else en_p + sl_dist
        tp_p = en_p + tp_dist if s == 1 else en_p - tp_dist
        raw_res = 0.0; exit_bar = -1
        if s == 1:
            if l_ext[bar_idx] <= sl_p: raw_res = -sl_dist; exit_bar = bar_idx
        else:
            if h_ext[bar_idx] >= sl_p: raw_res = -sl_dist; exit_bar = bar_idx
        if exit_bar == -1:
            for k in range(bar_idx + 1, min(bar_idx + 49, n_p)):
                if s == 1:
                    if l_ext[k] <= sl_p: raw_res = -sl_dist; exit_bar = k; break
                    if h_ext[k] >= tp_p: raw_res = tp_dist; exit_bar = k; break
                else:
                    if h_ext[k] >= sl_p: raw_res = -sl_dist; exit_bar = k; break
                    if l_ext[k] <= tp_p: raw_res = tp_dist; exit_bar = k; break
        if exit_bar == -1:
            exit_bar = min(bar_idx + 48, n_p - 1)
            raw_res = (c_ext[exit_bar] - en_p) if s == 1 else (en_p - c_ext[exit_bar])
        trades.append(raw_res - friction)
        bar_idx = exit_bar + 1
    tr = np.array(trades)
    if len(tr) == 0: return None
    win = np.sum(tr > 0); loss = np.sum(tr <= 0)
    pnl = np.sum(tr); wr = win / len(tr) * 100
    ratio = (win / loss) if loss > 0 else 999
    gw = np.sum(tr[tr > 0]); gl = abs(np.sum(tr[tr < 0]))
    pf = (gw / gl) if gl > 0 else 999
    cumsum = np.cumsum(tr); peak = np.maximum.accumulate(cumsum); dd = np.max(peak - cumsum)
    return {
        "mode": f"MKT_{sl_mode.upper()}", "mg": mg, "gk": gk, "sl": sl_val if sl_mode=="fixed" else "dyn",
        "tp": tp_val if sl_mode=="fixed" else f"rr{rr_dyn}", "rr_dyn": rr_dyn,
        "trades": len(tr), "win": int(win), "loss": int(loss), "wr": round(wr, 1), "ratio": round(ratio, 2),
        "net_pnl": round(pnl, 2), "pf": round(pf, 2), "dd": round(dd, 2)
    }

print("Mulai Search Komprehensif Model PRO Berbasis REF-27...")
results = []

# Grid Search Limit Pullback
for mg in [0.03, 0.04, 0.05, 0.06, 0.08]:
    for gk in [0.00, 0.60, 0.70, 0.75]:
        for sl in [14.0, 16.0, 18.0]:
            for tp in [18.0, 20.0, 22.0, 24.0, 26.0]:
                for min_pb in [1.0, 1.50, 2.0]:
                    r = sim_limit(mg, gk, sl, tp, pb_atr=0.35, min_pb=min_pb, max_wait=4)
                    if r and r["trades"] >= 150:
                        results.append(r)

# Grid Search Market Order Dynamic Zone-SL & Fixed
for mg in [0.05, 0.06, 0.07, 0.08]:
    for gk in [0.00, 0.65, 0.70, 0.75, 0.80]:
        for rr in [1.8, 2.0, 2.2, 2.4, 2.5]:
            r = sim_market(mg, gk, sl_mode="dynamic", rr_dyn=rr)
            if r and r["trades"] >= 150:
                results.append(r)
        for sl in [14.0, 16.0, 18.0]:
            for tp in [16.0, 18.0, 20.0, 22.0, 24.0]:
                r = sim_market(mg, gk, sl_mode="fixed", sl_val=sl, tp_val=tp)
                if r and r["trades"] >= 150:
                    results.append(r)

with open("scratch/pro_search_results_ref27.json", "w") as f:
    json.dump(results, f, indent=2)

print(f"Selesai! Total konfigurasi dievaluasi: {len(results)}")
