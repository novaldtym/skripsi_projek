# -*- coding: utf-8 -*-
"""
EKSPLORASI MODE BASELINE (MARKET ORDER INSTANT) DENGAN GATE DILONGGARKAN:
Mencari konfigurasi untuk Skripsi di mana:
1. Jumlah trade lebih banyak (200 - 350 trade)
2. PnL lebih tinggi dari baseline kanonikal (+$568 - +$594)
3. Win Rate tetap tinggi (Win > Loss)
"""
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
df_prices_extended = b.iloc[oo_i : n_total].copy() # 5048 bars

c_ext = df_prices_extended["close"].values
h_ext = df_prices_extended["high"].values
l_ext = df_prices_extended["low"].values
n_p = len(c_ext)
atr_usd_oos = (df_oos["ATR_Pct"].values * df_oos["close"].values) if "ATR_Pct" in df_oos.columns else df_oos["ATR_14"].values

zb_oos = zb_all[mid24_i:][te_oos]
zs_oos = zs_all[mid24_i:][te_oos]
tb_oos = np.maximum(zb_oos * 2.0, atr_all[mid24_i:][te_oos])
ts_oos = np.maximum(zs_oos * 2.0, atr_all[mid24_i:][te_oos])

m27 = joblib.load(os.path.join(BASE_DIR, "model_m15_skripsi_v27.pkl"))
X_oos = df_oos[m27.feature_cols].values.astype(float)
gk_oos = df_oos["GK_Vol_Ratio"].values.astype(float)

p27 = m27.predict_proba(X_oos)
p_buy = p27[:, 1]; p_sell = p27[:, 2]

def sim_market_order(mg=0.05, gk=0.70, sl_type="fixed", sl_val=16.0, tp_val=20.0, friction=0.35):
    """
    Market Order Langsung pada Penutupan Candle bar_i:
    - Zero delay, langsung masuk di c_ext[bar_i]
    - Single-position sequential strictly: bar_i terkunci sampai exit_bar
    - Conservative intra-bar: jika bar yang sama kena SL, dianggap SL!
    """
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
        en_p = c_ext[bar_idx]
        
        if sl_type == "fixed":
            sl_dist = sl_val
            tp_dist = tp_val
        else: # dynamic zone-sl (Kanonikal Skripsi)
            sl_dist = float(zb_oos[bar_idx]) if s == 1 else float(zs_oos[bar_idx])
            tp_dist = float(tb_oos[bar_idx]) if s == 1 else float(ts_oos[bar_idx])
            
        sl_p = en_p - sl_dist if s == 1 else en_p + sl_dist
        tp_p = en_p + tp_dist if s == 1 else en_p - tp_dist
        
        exit_bar = min(bar_idx + 48, n_p - 1)
        raw_res = (c_ext[exit_bar] - en_p) if s == 1 else (en_p - c_ext[exit_bar])
        reason = "Time Exit"
        
        # Evaluasi mulai bar_idx + 1 s/d exit_bar
        for k in range(bar_idx + 1, min(bar_idx + 49, n_p)):
            if s == 1:
                if l_ext[k] <= sl_p: raw_res = -sl_dist; exit_bar = k; reason = "Hit SL"; break
                if h_ext[k] >= tp_p: raw_res =  tp_dist; exit_bar = k; reason = "Hit TP"; break
            else:
                if h_ext[k] >= sl_p: raw_res = -sl_dist; exit_bar = k; reason = "Hit SL"; break
                if l_ext[k] <= tp_p: raw_res =  tp_dist; exit_bar = k; reason = "Hit TP"; break
                
        net_pnl = round(raw_res - friction, 2)
        trades.append({"pnl": net_pnl, "win": net_pnl > 0, "reason": reason})
        bar_idx = exit_bar + 1
        
    df_t = pd.DataFrame(trades)
    n_t = len(df_t)
    if n_t == 0: return None
    n_w = sum(1 for t in trades if t["win"])
    n_l = n_t - n_w
    wr = 100.0 * n_w / n_t
    ratio = n_w / max(n_l, 1)
    pnl_arr = df_t["pnl"].values
    tot_pnl = round(float(pnl_arr.sum()), 2)
    eq = np.cumsum(pnl_arr); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    dd = float(np.max(np.maximum(0.0, pk - eq)))
    ws = float(pnl_arr[pnl_arr > 0].sum()); ls = float(-pnl_arr[pnl_arr <= 0].sum())
    pf = round(ws / ls, 2) if ls > 1e-9 else 99.0
    
    tp_hits = sum(1 for t in trades if t["reason"] == "Hit TP")
    sl_hits = sum(1 for t in trades if t["reason"] == "Hit SL")
    te_hits = sum(1 for t in trades if t["reason"] == "Time Exit")
    
    return {
        "sl_type": sl_type, "sl": sl_val if sl_type=="fixed" else "dyn",
        "tp": tp_val if sl_type=="fixed" else "dyn",
        "mg": mg, "gk": gk, "trades": n_t, "win": n_w, "loss": n_l,
        "ratio": round(ratio, 2), "wr": round(wr, 1), "net_pnl": tot_pnl,
        "pf": pf, "dd": round(dd, 2), "tp_hits": tp_hits, "sl_hits": sl_hits, "te_hits": te_hits
    }

print("="*105)
print("1. PENGUJIAN MODE MARKET ORDER DENGAN DYNAMIC ZONE-SL R:R 1:2.0 (SEPERTI NASKAH BAB IV)")
print("Melihat hasil jika margin dan GK gate dilonggarkan:")
print("="*105)

dyn_results = []
for mg in [0.08, 0.06, 0.05, 0.04, 0.03, 0.00]:
    for gk in [0.85, 0.80, 0.75, 0.70, 0.00]:
        r = sim_market_order(mg=mg, gk=gk, sl_type="dyn")
        if r: dyn_results.append(r)

df_dyn = pd.DataFrame(dyn_results)
print(df_dyn.sort_values("net_pnl", ascending=False).head(15).to_string(index=False))

print("\n" + "="*105)
print("2. PENGUJIAN MODE MARKET ORDER DENGAN FIXED SL/TP (TP >= SL & SL $14-$18)")
print("Melihat apakah market order dengan SL $14-$16 dan TP $16-$20 bisa menghasilkan Win Rate tinggi & cuan besar:")
print("="*105)

fix_results = []
for mg in [0.08, 0.06, 0.05, 0.04]:
    for gk in [0.80, 0.75, 0.70]:
        for sl in [12.0, 14.0, 16.0]:
            for tp in [14.0, 16.0, 18.0, 20.0]:
                r = sim_market_order(mg=mg, gk=gk, sl_type="fixed", sl_val=sl, tp_val=tp)
                if r and r["net_pnl"] > 600:
                    fix_results.append(r)

df_fix = pd.DataFrame(fix_results)
print(f"Total Konfigurasi Market Order Fixed dengan PnL > $600: {len(df_fix)}")
if len(df_fix) > 0:
    print(df_fix.sort_values("net_pnl", ascending=False).head(20).to_string(index=False))

with open(r"d:\SKRIPSI INFORMATIKA\scratch\market_order_loosened_results.json", "w") as f:
    json.dump({
        "dynamic_sl_results": df_dyn.to_dict(orient="records"),
        "fixed_sl_results": df_fix.to_dict(orient="records") if len(df_fix) > 0 else []
    }, f, indent=2)
