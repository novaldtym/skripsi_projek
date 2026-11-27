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
t_ext = df_prices_extended.index.values
n_p = len(c_ext)
atr_usd_oos = (df_oos["ATR_Pct"].values * df_oos["close"].values) if "ATR_Pct" in df_oos.columns else df_oos["ATR_14"].values

zb_oos = zb_all[mid24_i:][te_oos]
zs_oos = zs_all[mid24_i:][te_oos]

m27 = joblib.load(os.path.join(BASE_DIR, "model_m15_skripsi_v27.pkl"))
X_oos = df_oos[m27.feature_cols].values.astype(float)
gk_oos = df_oos["GK_Vol_Ratio"].values.astype(float)

p27 = m27.predict_proba(X_oos)
p_buy = p27[:, 1]; p_sell = p27[:, 2]

def analyze_daily(mg, gk, rr_dyn, label):
    sig = np.where((p_buy - p_sell >= mg) & (gk_oos >= gk), 1,
          np.where((p_sell - p_buy >= mg) & (gk_oos >= gk), -1, 0))
    trades = []
    bar_idx = 0
    n_oos = len(sig)
    friction = 0.35
    while bar_idx < n_oos:
        if sig[bar_idx] == 0:
            bar_idx += 1; continue
        s = int(sig[bar_idx])
        en_p = c_ext[bar_idx]
        cur_atr = max(float(atr_usd_oos[bar_idx]), 2.50)
        sl_dist = float(zb_oos[bar_idx]) if s == 1 else float(zs_oos[bar_idx])
        tp_dist = max(sl_dist * rr_dyn, 1.0 * cur_atr)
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
        net = raw_res - friction
        exit_time = pd.to_datetime(t_ext[exit_bar])
        trades.append({"exit_date": exit_time.strftime("%Y-%m-%d"), "net_pnl": net})
        bar_idx = exit_bar + 1

    df_t = pd.DataFrame(trades)
    daily_pnl = df_t.groupby("exit_date")["net_pnl"].sum()
    profit_days = (daily_pnl > 0).sum()
    loss_days = (daily_pnl < 0).sum()
    even_days = (daily_pnl == 0).sum()
    total_days = len(daily_pnl)
    win_day_rate = profit_days / total_days * 100
    avg_win_day = daily_pnl[daily_pnl > 0].mean()
    avg_loss_day = daily_pnl[daily_pnl < 0].mean()
    max_win_day = daily_pnl.max()
    max_loss_day = daily_pnl.min()

    print(f"=== ANALISIS HARIAN {label} ===")
    print(f"Total Hari Ada Transaksi: {total_days} hari")
    print(f"Hari Profit (Hijau): {profit_days} hari ({win_day_rate:.1f}%)")
    print(f"Hari Rugi (Merah): {loss_days} hari ({loss_days/total_days*100:.1f}%)")
    print(f"Rata-rata Profit di Hari Hijau: +${avg_win_day:.2f} USD")
    print(f"Rata-rata Rugi di Hari Merah: ${avg_loss_day:.2f} USD")
    print(f"Hari Profit Terbesar: +${max_win_day:.2f} USD")
    print(f"Hari Rugi Terbesar: ${max_loss_day:.2f} USD")
    print(f"Rata-rata PnL per Hari Bursa: +${daily_pnl.sum() / 52.08:.2f} USD\n")

analyze_daily(0.08, 0.70, 2.0, "SKRIPSI-V27 (Dynamic Zone-SL 1:2.0)")
analyze_daily(0.07, 0.00, 2.2, "PRO-V27 (Dynamic Zone-SL 1:2.2)")
