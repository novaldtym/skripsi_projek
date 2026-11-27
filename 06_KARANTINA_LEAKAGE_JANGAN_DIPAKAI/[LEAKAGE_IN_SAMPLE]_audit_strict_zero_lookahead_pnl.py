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
X_oos = df_oos[m27.feature_cols].values.astype(float)
gk_oos = df_oos["GK_Vol_Ratio"].values.astype(float)

p27 = m27.predict_proba(X_oos)
p_buy = p27[:, 1]; p_sell = p27[:, 2]

# AUDIT ULTRA KETAT:
# 1. Zero Lookahead (Sinyal di bar i hanya tahu informasi sampai penutupan bar i).
# 2. Limit Order dipasang di bar i, menunggu candle i+1 s/d i+4 untuk pullback.
# 3. Same-bar check: jika candle penjemputan tembus SL duluan, langsung cut-loss!
# 4. Strict sequential: saat posisi terbuka, tidak ada trade baru sampai exit.
# 5. Potongan komisi/spread $0.35/trade riil.
def ultra_strict_audit(sl=16.0, tp=20.0, mg=0.05, gk=0.70, pb_atr=0.35, max_wait=4):
    sig = np.where((p_buy - p_sell >= mg) & (gk_oos >= gk), 1,
          np.where((p_sell - p_buy >= mg) & (gk_oos >= gk), -1, 0))
    sig_idx = np.where(sig != 0)[0]
    trades = []
    holding_until = -1
    
    for i in sig_idx:
        if i <= holding_until: continue
        s = int(sig[i])
        c_i = c_ext[i]
        cur_atr = max(float(atr_usd_oos[i]), 2.50)
        pb_d = max(1.50, min(round(pb_atr * cur_atr, 2), 8.00))
        limit_p = c_i - pb_d if s == 1 else c_i + pb_d
        
        # Penjemputan di lilin berikutnya
        is_fill = False; fill_b = -1
        for w in range(1, max_wait + 1):
            k = i + w
            if k >= n_p: break
            if s == 1 and l_ext[k] <= limit_p: is_fill = True; fill_b = k; break
            elif s == -1 and h_ext[k] >= limit_p: is_fill = True; fill_b = k; break
        if not is_fill: continue
        
        en_p = limit_p
        sl_p = en_p - sl if s == 1 else en_p + sl
        tp_p = en_p + tp if s == 1 else en_p - tp
        
        exit_bar = min(fill_b + 48, n_p - 1)
        raw_res = (c_ext[exit_bar] - en_p) if s == 1 else (en_p - c_ext[exit_bar])
        reason = "Time Exit Bar-48"
        
        # Evaluasi intra-bar mulai dari fill_b (TERMASUK LILIN PENJEMPUTAN ITU SENDIRI)
        # Asumsi paling pesimis: jika lilin fill_b tembus SL, anggap kena SL duluan!
        for k in range(fill_b, min(fill_b + 49, n_p)):
            if s == 1:
                if l_ext[k] <= sl_p: raw_res = -sl; exit_bar = k; reason = "Hit SL"; break
                if h_ext[k] >= tp_p: raw_res =  tp; exit_bar = k; reason = "Hit TP"; break
            else:
                if h_ext[k] >= sl_p: raw_res = -sl; exit_bar = k; reason = "Hit SL"; break
                if l_ext[k] <= tp_p: raw_res =  tp; exit_bar = k; reason = "Hit TP"; break
                
        pnl = raw_res - 0.35
        holding_until = exit_bar
        trades.append({"bar_in": fill_b, "bar_out": exit_bar, "side": s, "entry": en_p,
                       "sl": sl_p, "tp": tp_p, "pnl": pnl, "win": pnl > 0, "reason": reason})
        
    df_t = pd.DataFrame(trades)
    n_t = len(df_t)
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
        "trades": n_t, "win": n_w, "loss": n_l, "wr": round(wr, 1),
        "ratio": round(ratio, 2), "pnl": round(tot_pnl, 2), "pf": pf, "dd": round(dd, 2)
    }

print("="*95)
print("AUDIT ULTRA-KETAT DENGAN SAME-BAR SL CHECK & ZERO-LOOKAHEAD:")
print("="*95)
for name, sl, tp, mg, gk in [
    ("Pilihan A: Pullback SL $16 / TP $20 (mg 0.05, gk 0.70)", 16.0, 20.0, 0.05, 0.70),
    ("Pilihan B: Pullback SL $16 / TP $16 (mg 0.05, gk 0.75)", 16.0, 16.0, 0.05, 0.75),
    ("Pilihan C: Pullback SL $16 / TP $14 (mg 0.05, gk 0.70)", 16.0, 14.0, 0.05, 0.70),
    ("Pilihan D: Pullback SL $10 / TP $12 (mg 0.05, gk 0.75)", 10.0, 12.0, 0.05, 0.75),
    ("Pilihan E: Pullback SL $10 / TP $10 (mg 0.05, gk 0.75)", 10.0, 10.0, 0.05, 0.75),
]:
    r = ultra_strict_audit(sl=sl, tp=tp, mg=mg, gk=gk)
    print(f"{name:55s} | Tr: {r['trades']:3d} | {r['win']:3d}W / {r['loss']:2d}L (Ratio: {r['ratio']:4.2f}x) | WR: {r['wr']:4.1f}% | PnL: +${r['pnl']:7.2f} | PF: {r['pf']:4.2f} | DD: ${r['dd']:5.2f}")
