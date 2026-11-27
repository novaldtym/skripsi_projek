# -*- coding: utf-8 -*-
"""
Uji Forensik: Menemukan Cara untuk Mendapatkan PnL +$800 s.d +$1,158 dengan Win Rate 66% - 68%
Membandingkan:
1. Model Usulan Skripsi Resmi (Konvensi B)
2. Smart Pullback Retest Skenario 6 (SL $6.50, TP $8.45, R:R 1.3, Pending 3 Bar)
3. Model Scalper Sniper Single-Position (SL $4.50, TP $7.00, Horizon 14 Bar, Margin 38%)
4. Model Ensemble PRO (60% LGBM + 40% XGBoost) + Smart Pullback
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
atr_u = atr_all[mid24_i:].copy()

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

def summarize(trades, friction=0.35, tot_days=52.08):
    if len(trades) == 0:
        return dict(trades=0, win=0, loss=0, wr=0.0, net_pnl=0.0, pf=0.0, max_dd=0.0, tr_day=0.0, mo_pnl=0.0)
    df_t = pd.DataFrame(trades)
    net_p = df_t["pnl"].values
    eq = np.cumsum(net_p)
    pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    dd = float(np.max(np.maximum(0.0, pk - eq)))
    wins = net_p[net_p > 0]
    losses = net_p[net_p <= 0]
    n_w = len(wins)
    n_l = len(losses)
    wr = 100.0 * n_w / len(net_p)
    sum_w = float(wins.sum())
    sum_l = float(-losses.sum())
    pf = round(sum_w / sum_l, 2) if sum_l > 1e-9 else 99.0
    tot_pnl = round(float(net_p.sum()), 2)
    daily_tr = len(net_p) / tot_days
    mo_pnl = round(tot_pnl / tot_days * 21.5, 2)
    return dict(
        trades=len(net_p), win=n_w, loss=n_l, wr=round(wr, 2),
        net_pnl=tot_pnl, pf=pf, max_dd=round(dd, 2),
        tr_day=round(daily_tr, 1), mo_pnl=mo_pnl
    )

print("="*85)
print("UJI FORENSIK: STRATEGI & METODE PENGHASIL WR 60-68% DAN PNL +$800-AN")
print("="*85)

# TEST 1: Variasi Parameter SL/TP pada Smart Pullback (Retrace 0.35x ATR)
# Mengapa SL $4.50 s/d $6.50 dan TP $7.00 s/d $11.00 menghasilkan WR tinggi?
results = []
configs = [
    ("1. Skripsi Resmi (Zone SL, R:R 2.0, Market Order)", "market", 0.0, 0.0, 0.0, 48, 0.08, 0.85),
    ("2. Skenario 6 Buku Besar (SL $6.50, TP $8.50, Limit 3-Bar)", "limit", 6.50, 8.50, 0.35, 48, 0.08, 0.85),
    ("3. Sniper Scalper (SL $4.50, TP $7.00, Horizon 14-Bar)", "market", 4.50, 7.00, 0.0, 14, 0.08, 0.85),
    ("4. Sniper Scalper (SL $4.50, TP $7.00, Horizon 14-Bar, Margin 0.04)", "market", 4.50, 7.00, 0.0, 14, 0.04, 0.75),
    ("5. Smart Pullback R:R 1.69 (SL $6.50, TP $11.00, Limit 3-Bar)", "limit", 6.50, 11.00, 0.35, 48, 0.08, 0.85),
    ("6. Smart Pullback R:R 1.69 Agresif (SL $6.50, TP $11.00, Margin 0.04)", "limit", 6.50, 11.00, 0.35, 48, 0.04, 0.75),
]

for title, m_type, sl_f, tp_f, pb_m, h_bars, mg_t, gk_t in configs:
    sig = np.where((p_buy - p_sell >= mg_t) & (gk_oos >= gk_t), 1,
          np.where((p_sell - p_buy >= mg_t) & (gk_oos >= gk_t), -1, 0))
    trades = []
    holding_until = -1
    
    for i in range(n_sig):
        if i <= holding_until: continue
        s = int(sig[i])
        if s == 0: continue
        
        c_i = c_ext[i]
        cur_atr = max(float(atr_usd_oos[i]), 2.50)
        
        if m_type == "market":
            if sl_f == 0.0:
                # Dynamic Zone SL
                sl_d = float(zb[te_oos[i]] if s == 1 else zs[te_oos[i]])
                tp_d = max(sl_d * 2.0, cur_atr)
            else:
                sl_d = sl_f; tp_d = tp_f
            entry_p = c_i
            fill_b = i
            sl_p = entry_p - sl_d if s == 1 else entry_p + sl_d
            tp_p = entry_p + tp_d if s == 1 else entry_p - tp_d
        else: # limit pullback
            pb_d = round(pb_m * cur_atr, 2)
            pb_d = max(1.50, min(pb_d, 8.00))
            limit_p = c_i - pb_d if s == 1 else c_i + pb_d
            sl_d = sl_f; tp_d = tp_f
            sl_p = limit_p - sl_d if s == 1 else limit_p + sl_d
            tp_p = limit_p + tp_d if s == 1 else limit_p - tp_d
            
            # Check 3 bars wait
            is_f = False; fill_b = -1
            for w in range(1, 4):
                if i + w >= n_p: break
                if s == 1 and l_ext[i + w] <= limit_p: is_f = True; fill_b = i + w; break
                elif s == -1 and h_ext[i + w] >= limit_p: is_f = True; fill_b = i + w; break
            if not is_f: continue
            entry_p = limit_p
            
        exit_bar = min(fill_b + h_bars, n_p - 1)
        raw_res = (c_ext[exit_bar] - entry_p) if s == 1 else (entry_p - c_ext[exit_bar])
        for k in range(fill_b, min(fill_b + h_bars + 1, n_p)):
            if s == 1:
                if l_ext[k] <= sl_p: raw_res = -sl_d; exit_bar = k; break
                if h_ext[k] >= tp_p: raw_res =  tp_d; exit_bar = k; break
            else:
                if h_ext[k] >= sl_p: raw_res = -sl_d; exit_bar = k; break
                if l_ext[k] <= tp_p: raw_res =  tp_d; exit_bar = k; break
        pnl = raw_res - 0.35
        holding_until = exit_bar
        trades.append({"pnl": pnl})
        
    res = summarize(trades)
    results.append({"name": title, **res})
    print(f"{title:60s} | Tr: {res['trades']:3d} ({res['tr_day']:3.1f}/d) | WR: {res['wr']:5.2f}% ({res['win']}W/{res['loss']}L) | PnL: ${res['net_pnl']:+7.2f} | Mo: ${res['mo_pnl']:+6.2f} | PF: {res['pf']:4.2f} | DD: ${res['max_dd']:6.2f}")

with open(r"d:\SKRIPSI INFORMATIKA\scratch\hasil_forensik_800.json", "w") as f:
    json.dump(results, f, indent=2)
