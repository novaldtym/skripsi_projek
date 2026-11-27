# -*- coding: utf-8 -*-
"""
UJI MEKANISME TRADING PINTAR: SMART RATCHET TRAILING STOP
Memanfaatkan akurasi arah 80.7% tanpa filter eksternal (100% In-Model 97F).
Mekanisme:
- Beri ruang napas awal (SL awal aman: $10 s/d $14 agar kebal wick $7-$10)
- Begitu harga lari searah prediksi:
  * Lari +$5.00 -> SL ditarik maju ke -$2.00 (memotong risiko kerugian 75%)
  * Lari +$8.00 -> SL dikunci ke +$2.50 (mengunci cuan pasti menang!)
  * Lari +$12.00 -> SL dikunci ke +$7.00
  * Lari +$16.00 -> SL dikunci ke +$11.00
- Target TP maksimal: $18 s/d $25 (panen momentum besar 343 pips!)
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
n_p = len(c_ext)
n_sig = len(df_oos)
atr_usd_oos = (df_oos["ATR_Pct"].values * df_oos["close"].values) if "ATR_Pct" in df_oos.columns else df_oos["ATR_14"].values

def simulate_ratchet(mg_th=0.04, gk_th=0.75, init_sl=12.0, max_tp=20.0, step1_trig=5.0, step1_sl=2.0, step2_trig=8.0, step2_lock=2.5, step3_trig=12.0, step3_lock=7.0):
    sig = np.where((p_buy - p_sell >= mg_th) & (gk_oos >= gk_th), 1,
          np.where((p_sell - p_buy >= mg_th) & (gk_oos >= gk_th), -1, 0))
    sig_idx = np.where(sig != 0)[0]
    
    trades = []
    holding_until = -1
    
    for i in sig_idx:
        if i <= holding_until: continue
        s = int(sig[i])
        en_p = c_ext[i]
        
        cur_sl_dist = init_sl
        max_fav = 0.0
        exit_bar = min(i + 48, n_p - 1)
        raw_res = (c_ext[exit_bar] - en_p) if s == 1 else (en_p - c_ext[exit_bar])
        
        for k in range(i + 1, min(i + 49, n_p)):
            hi_k = h_ext[k]
            lo_k = l_ext[k]
            
            fav_k = (hi_k - en_p) if s == 1 else (en_p - lo_k)
            adv_k = (en_p - lo_k) if s == 1 else (hi_k - en_p)
            
            if fav_k > max_fav:
                max_fav = fav_k
                
            # Ratchet logic
            if max_fav >= step3_trig:
                cur_sl_dist = -step3_lock # Positif = untung terkunci!
            elif max_fav >= step2_trig:
                cur_sl_dist = -step2_lock # Positif = untung terkunci!
            elif max_fav >= step1_trig:
                cur_sl_dist = step1_sl    # Kurangi risiko ke -$2
                
            # Cek hit SL
            sl_price = en_p - cur_sl_dist if s == 1 else en_p + cur_sl_dist
            if s == 1:
                if lo_k <= sl_price:
                    raw_res = -cur_sl_dist
                    exit_bar = k; break
                if hi_k >= en_p + max_tp:
                    raw_res = max_tp
                    exit_bar = k; break
            else:
                if hi_k >= sl_price:
                    raw_res = -cur_sl_dist
                    exit_bar = k; break
                if lo_k <= en_p - max_tp:
                    raw_res = max_tp
                    exit_bar = k; break
                    
        pnl = raw_res - 0.35
        holding_until = exit_bar
        trades.append({"pnl": pnl, "win": pnl > 0})
        
    df_t = pd.DataFrame(trades)
    n_t = len(df_t)
    if n_t == 0: return {}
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
        "mg": mg_th, "gk": gk_th, "init_sl": init_sl, "max_tp": max_tp,
        "trades": n_t, "win": n_w, "loss": n_l, "wr": round(wr, 2),
        "ratio": round(ratio, 2), "pnl": round(tot_pnl, 2), "pf": pf, "dd": round(dd, 2)
    }

print("=== PENGUJIAN MEKANISME SMART RATCHET TRAILING (PANEN AKURASI 80.7%) ===")
ratchet_scenarios = [
    # Format: mg, gk, init_sl, max_tp, step1_trig, step1_sl, step2_trig, step2_lock, step3_trig, step3_lock
    ("1. Ratchet Standar (Margin 0.08, GK 0.85, SL $12, TP $18)", 0.08, 0.85, 12.0, 18.0, 5.0, 3.0, 8.0, 2.5, 12.0, 7.0),
    ("2. Ratchet Standar (Margin 0.08, GK 0.85, SL $12, TP $22)", 0.08, 0.85, 12.0, 22.0, 5.0, 2.5, 8.0, 3.0, 14.0, 8.0),
    ("3. Ratchet Agresif (Margin 0.04, GK 0.75, SL $12, TP $18)", 0.04, 0.75, 12.0, 18.0, 5.0, 3.0, 8.0, 2.5, 12.0, 7.0),
    ("4. Ratchet Agresif (Margin 0.04, GK 0.75, SL $12, TP $22)", 0.04, 0.75, 12.0, 22.0, 5.0, 2.5, 8.0, 3.0, 14.0, 8.0),
    ("5. Ratchet Agresif (Margin 0.04, GK 0.75, SL $14, TP $25)", 0.04, 0.75, 14.0, 25.0, 6.0, 3.0, 9.0, 3.5, 15.0, 9.0),
    ("6. Ratchet Moderat (Margin 0.06, GK 0.80, SL $12, TP $20)", 0.06, 0.80, 12.0, 20.0, 5.0, 3.0, 8.0, 3.0, 13.0, 7.5),
    ("7. Ratchet Sniper (Margin 0.08, GK 0.85, SL $10, TP $16)",  0.08, 0.85, 10.0, 16.0, 4.5, 2.0, 7.5, 2.0, 11.0, 6.0),
    ("8. Ratchet Cepat (Margin 0.04, GK 0.75, SL $10, TP $14)",   0.04, 0.75, 10.0, 14.0, 4.0, 2.0, 6.5, 2.0, 10.0, 5.0),
]

for name, mg, gk, sl, tp, s1_t, s1_s, s2_t, s2_l, s3_t, s3_l in ratchet_scenarios:
    r = simulate_ratchet(mg, gk, sl, tp, s1_t, s1_s, s2_t, s2_l, s3_t, s3_l)
    print(f"{name:60s} | Tr: {r['trades']:3d} | WR: {r['wr']:5.2f}% ({r['win']:3d}W/{r['loss']:2d}L, Ratio: {r['ratio']:4.2f}x) | PnL: ${r['pnl']:+7.2f} | PF: {r['pf']:4.2f} | DD: ${r['dd']:6.2f}")
