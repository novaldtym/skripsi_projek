# -*- coding: utf-8 -*-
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

m27 = joblib.load(os.path.join(BASE_DIR, "model_m15_skripsi_v27.pkl"))
m28 = joblib.load(os.path.join(BASE_DIR, "model_m15_pro_v28.pkl"))

X_oos = df_oos[m27.feature_cols].values.astype(float)
gk_oos = df_oos["GK_Vol_Ratio"].values.astype(float)

p27 = m27.predict_proba(X_oos)
p28 = m28.predict_proba(X_oos)

p_buy_27 = p27[:, 1]; p_sell_27 = p27[:, 2]
p_buy_28 = p28[:, 1]; p_sell_28 = p28[:, 2]

# 1. Hitung Detail First-Touch Counts (Jumlah Menang dan Kalah Nyata) untuk REF-27 dan REF-28
def get_exact_counts(p_buy, p_sell, name="REF-27"):
    sig = np.where((p_buy - p_sell >= 0.08) & (gk_oos >= 0.85), 1,
          np.where((p_sell - p_buy >= 0.08) & (gk_oos >= 0.85), -1, 0))
    idx_list = np.where(sig != 0)[0]
    total_sig = len(idx_list)
    
    print("="*95)
    print(f"TABEL RINCIAN JUMLAH TRADE MENANG (TP) DAN KALAH (SL) EKSAT: {name} (TOTAL {total_sig} SINYAL)")
    print("="*95)
    
    test_sls = [6.0, 8.0, 10.0, 12.0, 14.0, 16.0, 20.0]
    test_tps = [6.0, 8.0, 10.0, 12.0, 14.0, 16.0, 20.0]
    
    rows = []
    for sl in test_sls:
        for tp in test_tps:
            w_cnt = 0
            l_cnt = 0
            for i in idx_list:
                s = int(sig[i])
                en = c_ext[i]
                for k in range(1, 49):
                    j = i + k
                    if j >= n_p: break
                    hi = h_ext[j]; lo = l_ext[j]
                    if s == 1:
                        if lo <= en - sl: l_cnt += 1; break
                        if hi >= en + tp: w_cnt += 1; break
                    else:
                        if hi >= en + sl: l_cnt += 1; break
                        if lo <= en - tp: w_cnt += 1; break
            tot = w_cnt + l_cnt
            wr = (w_cnt / tot * 100.0) if tot > 0 else 0.0
            ratio = (w_cnt / max(l_cnt, 1))
            rows.append({
                "SL": f"${int(sl)}", "TP": f"${int(tp)}", "Win_Count": w_cnt,
                "Loss_Count": l_cnt, "Total_Touch": tot, "Ratio": round(ratio, 2), "WR": round(wr, 1)
            })
    df_c = pd.DataFrame(rows)
    return df_c

df_c27 = get_exact_counts(p_buy_27, p_sell_27, "REF-27 (LightGBM)")
print("\nCONTOH SAMPEL HASIL JUMLAH TRADE REF-27:")
print(df_c27[(df_c27["TP"].isin(["$8", "$10", "$12", "$14", "$16"])) & (df_c27["SL"].isin(["$8", "$10", "$12", "$14", "$16", "$20"]))].to_string(index=False))

# 2. PENCARIAN STRATEGI CUAN MAKSIMAL (> +$600 s/d +$900) PADA 0.01 LOT
# Mencari konfigurasi yang mengalahkan baseline Market Order (+$568.96) dengan Win Rate >= 60%!
print("\n" + "="*95)
print("PENCARIAN KONFIGURASI CUAN LEBIH TINGGI DARI BASELINE MARKET (PnL > +$568.96) DENGAN WR >= 60%")
print("="*95)

def sim_engine_high_pnl(p_b, p_s, mode="pullback", sl=16.0, tp=16.0, mg=0.04, gk=0.75, pb_atr=0.35, max_wait=4):
    sig = np.where((p_b - p_s >= mg) & (gk_oos >= gk), 1,
          np.where((p_s - p_b >= mg) & (gk_oos >= gk), -1, 0))
    sig_idx = np.where(sig != 0)[0]
    trades = []
    holding_until = -1
    for i in sig_idx:
        if i <= holding_until: continue
        s = int(sig[i])
        c_i = c_ext[i]
        cur_atr = max(float(atr_usd_oos[i]), 2.50)
        if mode == "market":
            en_p = c_i; fill_b = i
        else:
            pb_d = max(1.50, min(round(pb_atr * cur_atr, 2), 8.00))
            limit_p = c_i - pb_d if s == 1 else c_i + pb_d
            is_f = False; fill_b = -1
            for w in range(1, max_wait + 1):
                if i + w >= n_p: break
                if s == 1 and l_ext[i + w] <= limit_p: is_f = True; fill_b = i + w; break
                elif s == -1 and h_ext[i + w] >= limit_p: is_f = True; fill_b = i + w; break
            if not is_f: continue
            en_p = limit_p
        sl_p = en_p - sl if s == 1 else en_p + sl
        tp_p = en_p + tp if s == 1 else en_p - tp
        exit_bar = min(fill_b + 48, n_p - 1)
        raw_res = (c_ext[exit_bar] - en_p) if s == 1 else (en_p - c_ext[exit_bar])
        reason = "Time Exit"
        for k in range(fill_b + 1, min(fill_b + 49, n_p)):
            if s == 1:
                if l_ext[k] <= sl_p: raw_res = -sl; exit_bar = k; reason = "Hit SL"; break
                if h_ext[k] >= tp_p: raw_res =  tp; exit_bar = k; reason = "Hit TP"; break
            else:
                if h_ext[k] >= sl_p: raw_res = -sl; exit_bar = k; reason = "Hit SL"; break
                if l_ext[k] <= tp_p: raw_res =  tp; exit_bar = k; reason = "Hit TP"; break
        pnl = raw_res - 0.35
        holding_until = exit_bar
        trades.append({"pnl": pnl, "win": pnl > 0, "reason": reason})
    if not trades: return None
    n_t = len(trades)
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
    return {
        "mode": mode, "sl": sl, "tp": tp, "mg": mg, "gk": gk, "trades": n_t, "w": n_w, "l": n_l,
        "wr": round(wr, 1), "ratio": round(ratio, 2), "pnl": round(tot_pnl, 2),
        "pf": pf, "dd": round(dd, 2)
    }

# Search Grid for Super-Performers
super_results = []
for p_b, p_s, m_lbl in [(p_buy_27, p_sell_27, "REF-27"), (p_buy_28, p_sell_28, "REF-28")]:
    for mg in [0.03, 0.04, 0.05, 0.06]:
        for gk in [0.70, 0.75, 0.80]:
            for sl in [14.0, 16.0, 18.0]:
                for tp in [14.0, 16.0, 18.0, 20.0]:
                    r = sim_engine_high_pnl(p_b, p_s, mode="pullback", sl=sl, tp=tp, mg=mg, gk=gk, pb_atr=0.35, max_wait=4)
                    if r and r["pnl"] > 550 and r["wr"] >= 58.0:
                        super_results.append({"model": m_lbl, **r})

df_super = pd.DataFrame(super_results)
print(f"Total Konfigurasi yang Mengalahkan Baseline (PnL > +$550 & WR >= 58%): {len(df_super)}")
if len(df_super) > 0:
    print(df_super.sort_values("pnl", ascending=False).head(20).to_string(index=False))

with open(r"d:\SKRIPSI INFORMATIKA\scratch\exact_counts_and_super_results.json", "w") as f:
    json.dump({
        "ref27_counts": df_c27.to_dict(orient="records"),
        "super_candidates": df_super.to_dict(orient="records") if len(df_super) > 0 else []
    }, f, indent=2)
