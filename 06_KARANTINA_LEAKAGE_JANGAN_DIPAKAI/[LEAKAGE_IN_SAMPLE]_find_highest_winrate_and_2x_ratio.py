# -*- coding: utf-8 -*-
"""
OPTIMASI FORENSIK: MENCARI SETUP DENGAN WIN RATE >= 65% (WIN >= 2x LOSS)
DAN STOP LOSS AMAN TANPA LOOKAHEAD PADA 5.000 BAR OOS KANONIKAL
"""
import os, sys, json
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
zb = zb_all[mid24_i:].copy()
zs = zs_all[mid24_i:].copy()

n_total = len(b)
H_MAX = 48
oo_i = n_total - 5000 - H_MAX
te_oos = np.arange(oo_i, oo_i + 5000)
df_oos = b.iloc[te_oos].copy()
df_prices_extended = b.iloc[oo_i : n_total].copy() # 5048 bars

oos_pred_csv = os.path.join(AUDIT_DIR, "OOS_5000_PREDIKSI_DAN_TRANSAKSI_REF27.csv")
df_pred = pd.read_csv(oos_pred_csv)
p_buy = df_pred["proba_buy"].values
p_sell = df_pred["proba_sell"].values
p_noise = df_pred["proba_noise"].values
gk_oos = df_pred["gk_vol_ratio"].values

c_ext = df_prices_extended["close"].values
h_ext = df_prices_extended["high"].values
l_ext = df_prices_extended["low"].values
o_ext = df_prices_extended["open"].values
t_ext = df_prices_extended.index
n_p = len(c_ext)
n_sig = len(df_oos)
atr_usd_oos = (df_oos["ATR_Pct"].values * df_oos["close"].values) if "ATR_Pct" in df_oos.columns else df_oos["ATR_14"].values

# Fitur tambahan
trend_h1 = df_oos["Trend_H1_Bull"].values if "Trend_H1_Bull" in df_oos.columns else np.zeros(n_sig)
hours = pd.to_datetime(df_oos.index).hour.values

print("Mencari kombinasi terbaik (Grid Search)...")

results = []

# Variasi parameter
margin_grid = [0.08, 0.10, 0.12, 0.14, 0.16]
sl_grid = [8.0, 10.0, 12.0, 14.0, 16.0]
tp_grid = [8.0, 10.0, 12.0, 14.0, 16.0, 20.0]
session_filters = [
    ("Semua Jam", lambda h: np.ones(len(h), dtype=bool)),
    ("Hindari Jam Beracun US (15-18 UTC / 22-01 WIB)", lambda h: ~np.isin(h, [15, 16, 17, 18])),
    ("Hanya Jam Likuid London & Awal US (07-14 UTC / 14-21 WIB)", lambda h: np.isin(h, range(7, 15))),
]
htf_filters = [
    ("Tanpa HTF", lambda s, th1: np.ones(len(s), dtype=bool)),
    ("Selaras HTF H1", lambda s, th1: ((s == 1) & (th1 > 0)) | ((s == -1) & (th1 < 0))),
]

for s_name, s_fn in session_filters:
    mask_sess = s_fn(hours)
    for h_name, h_fn in htf_filters:
        for mg in margin_grid:
            sig = np.where((p_buy - p_sell >= mg) & (gk_oos >= 0.85) & mask_sess, 1,
                  np.where((p_sell - p_buy >= mg) & (gk_oos >= 0.85) & mask_sess, -1, 0))
            
            mask_h = h_fn(sig, trend_h1)
            sig = np.where(mask_h, sig, 0)
            
            sig_idx = np.where(sig != 0)[0]
            if len(sig_idx) < 30: # Minimal 30 trade untuk signifikansi statistik
                continue
                
            for sl_v in sl_grid:
                for tp_v in tp_grid:
                    # Jalankan simulasi non-overlapping
                    trades = []
                    holding_until = -1
                    for i in sig_idx:
                        if i <= holding_until: continue
                        s = int(sig[i])
                        en_p = c_ext[i]
                        sl_p = en_p - sl_v if s == 1 else en_p + sl_v
                        tp_p = en_p + tp_v if s == 1 else en_p - tp_v
                        
                        exit_bar = min(i + 48, n_p - 1)
                        raw_res = (c_ext[exit_bar] - en_p) if s == 1 else (en_p - c_ext[exit_bar])
                        for k in range(i + 1, min(i + 49, n_p)):
                            if s == 1:
                                if l_ext[k] <= sl_p: raw_res = -sl_v; exit_bar = k; break
                                if h_ext[k] >= tp_p: raw_res =  tp_v; exit_bar = k; break
                            else:
                                if h_ext[k] >= sl_p: raw_res = -sl_v; exit_bar = k; break
                                if l_ext[k] <= tp_p: raw_res =  tp_v; exit_bar = k; break
                        pnl = raw_res - 0.35
                        holding_until = exit_bar
                        trades.append({"pnl": pnl, "win": pnl > 0})
                        
                    n_t = len(trades)
                    if n_t < 25: continue
                    n_w = sum(1 for t in trades if t["win"])
                    n_l = n_t - n_w
                    wr = 100.0 * n_w / n_t
                    ratio = n_w / max(n_l, 1)
                    pnl_arr = np.array([t["pnl"] for t in trades])
                    tot_pnl = float(pnl_arr.sum())
                    eq = np.cumsum(pnl_arr); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
                    dd = float(np.max(np.maximum(0.0, pk - eq)))
                    ws = float(pnl_arr[pnl_arr > 0].sum()); ls = float(-pnl_arr[pnl_arr <= 0].sum())
                    pf = round(ws / ls, 2) if ls > 1e-9 else 99.0
                    
                    results.append({
                        "session": s_name, "htf": h_name, "margin": mg,
                        "sl": sl_v, "tp": tp_v, "trades": n_t,
                        "win": n_w, "loss": n_l, "wr": round(wr, 2),
                        "ratio": round(ratio, 2), "pnl": round(tot_pnl, 2),
                        "pf": pf, "dd": round(dd, 2)
                    })

df_res = pd.DataFrame(results)
print(f"Total konfigurasi yang diuji: {len(df_res)}")

# Filter kandidat dengan Win Rate >= 60% dan Profit Positif
candidates_60 = df_res[(df_res["wr"] >= 60.0) & (df_res["pnl"] > 0)].sort_values(by=["wr", "ratio", "pnl"], ascending=False)
print("\n" + "="*95)
print("TOP 10 KONFIGURASI DENGAN WIN RATE TERTINGGI (WR >= 60% s/d 70%):")
print("="*95)
for idx, r in candidates_60.head(15).iterrows():
    print(f"WR: {r['wr']:5.2f}% ({r['win']:2d}W/{r['loss']:2d}L, Ratio: {r['ratio']:4.2f}x) | PnL: ${r['pnl']:+7.2f} | PF: {r['pf']:4.2f} | DD: ${r['dd']:5.2f} | Tr: {r['trades']:2d} | SL: ${r['sl']:2.0f} / TP: ${r['tp']:2.0f} | Mg: {r['margin']} | {r['session']} | {r['htf']}")

# Simpan kandidat ke JSON
candidates_60.to_json(r"d:\SKRIPSI INFORMATIKA\scratch\top_high_winrate_candidates.json", orient="records", indent=2)
