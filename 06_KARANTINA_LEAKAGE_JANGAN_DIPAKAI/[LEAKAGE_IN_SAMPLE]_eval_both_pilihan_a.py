import os, sys, joblib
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

def eval_model(model_path, model_label):
    m = joblib.load(model_path)
    X_oos = df_oos[m.feature_cols].values.astype(float)
    gk_oos = df_oos["GK_Vol_Ratio"].values.astype(float)
    probs = m.predict_proba(X_oos)
    p_buy = probs[:, 1]; p_sell = probs[:, 2]

    sl = 16.0; tp = 20.0; mg = 0.05; gk = 0.70; pb_atr = 0.35; max_wait = 4; friction = 0.35
    sig = np.where((p_buy - p_sell >= mg) & (gk_oos >= gk), 1,
          np.where((p_sell - p_buy >= mg) & (gk_oos >= gk), -1, 0))
    trades = []
    bar_idx = 0
    n_oos = len(sig)
    while bar_idx < n_oos:
        if sig[bar_idx] == 0:
            bar_idx += 1
            continue
        s = int(sig[bar_idx])
        c_i = c_ext[bar_idx]
        cur_atr = max(float(atr_usd_oos[bar_idx]), 2.50)
        pb_d = max(1.50, min(round(pb_atr * cur_atr, 2), 8.00))
        limit_p = c_i - pb_d if s == 1 else c_i + pb_d
        cur_spr = float(spread_oos[bar_idx]) if bar_idx < len(spread_oos) else 0.15
        is_fill = False
        fill_b = -1
        for w in range(1, max_wait + 1):
            cand_idx = bar_idx + w
            if cand_idx >= n_p: break
            if s == 1 and (l_ext[cand_idx] + cur_spr) <= limit_p:
                is_fill = True; fill_b = cand_idx; break
            elif s == -1 and h_ext[cand_idx] >= limit_p:
                is_fill = True; fill_b = cand_idx; break
        if not is_fill:
            bar_idx += (max_wait + 1)
            continue
        sl_p = limit_p - sl if s == 1 else limit_p + sl
        tp_p = limit_p + tp if s == 1 else limit_p - tp
        raw_res = 0.0
        exit_bar = -1
        if s == 1:
            if l_ext[fill_b] <= sl_p:
                raw_res = -sl; exit_bar = fill_b
        else:
            if h_ext[fill_b] >= sl_p:
                raw_res = -sl; exit_bar = fill_b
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
        net = raw_res - friction
        trades.append(net)
        bar_idx = exit_bar + 1

    tr = np.array(trades)
    win = np.sum(tr > 0); loss = np.sum(tr <= 0)
    pnl = np.sum(tr)
    wr = (win / len(tr) * 100) if len(tr) > 0 else 0
    ratio = (win / loss) if loss > 0 else 999
    gw = np.sum(tr[tr > 0]); gl = abs(np.sum(tr[tr < 0]))
    pf = (gw / gl) if gl > 0 else 999
    cumsum = np.cumsum(tr); peak = np.maximum.accumulate(cumsum); dd = np.max(peak - cumsum)
    print(f"{model_label} -> Trades: {len(tr)} (Win: {win}, Loss: {loss}, Ratio: {ratio:.2f}x, WR: {wr:.2f}%) | Net PnL: +{pnl:.2f} USD | PF: {pf:.2f} | Max DD: {dd:.2f} USD")

eval_model(os.path.join(BASE_DIR, "model_m15_skripsi_v27.pkl"), "REF-27 (Skripsi)")
eval_model(os.path.join(BASE_DIR, "model_m15_pro_v28.pkl"), "REF-28 (PRO V28)")
