# -*- coding: utf-8 -*-
"""
Uji Komparasi Head-to-Head: Mode Agresif vs Mode Standar
Menguji performa di 5.000 Bar OOS Resmi dengan Forward Buffer 48 Bar:
1. Skenario Skripsi Kanonikal (Market Order, Dynamic Zone-SL & Dynamic TP)
2. Skenario Live Bot Skenario 6 (Smart Pullback Retest 0.35x ATR, SL $6.50, TP $8.50, Pending 3 Bar)
3. Skenario Live Bot Skenario 6b (Smart Pullback Retest 0.35x ATR, SL $6.50, TP $8.50, Pending 1 Bar)
4. Skenario Hajar Pasar Instant (Market Order, SL $6.50, TP $8.50)
"""
import os, sys, json
import numpy as np
import pandas as pd

AUDIT_DIR = r"d:\SKRIPSI INFORMATIKA\02_AUDIT_EKSPERIMEN_REF27"
DATA_DIR  = os.path.join(AUDIT_DIR, "DATASET_SNAPSHOT_RAW")
BASE_DIR  = r"d:\SKRIPSI INFORMATIKA"

if AUDIT_DIR not in sys.path: sys.path.insert(0, AUDIT_DIR)
if BASE_DIR not in sys.path: sys.path.insert(0, BASE_DIR)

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
tb = np.maximum(zb * 2.0, atr_all[mid24_i:]).copy()
ts = np.maximum(zs * 2.0, atr_all[mid24_i:]).copy()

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

if "ATR_Pct" in df_oos.columns:
    atr_usd_oos = (df_oos["ATR_Pct"].values * df_oos["close"].values)
elif "ATR_14" in df_oos.columns:
    atr_usd_oos = df_oos["ATR_14"].values
else:
    atr_usd_oos = np.full(n_sig, 5.0)

def calc_metrics(trades, friction=0.35, tot_days=52.08):
    if len(trades) == 0:
        return dict(trades=0, win=0, loss=0, wr=0.0, net_pnl=0.0, pf=0.0, max_dd=0.0, tr_per_day=0.0, monthly_pnl=0.0)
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
        tr_per_day=round(daily_tr, 1), monthly_pnl=mo_pnl
    )

def simulate_pullback(margin_thr, gk_thr, max_wait_bars=3, sl_fix=6.50, tp_fix=8.50, pb_mult=0.35, friction=0.35):
    sig = np.where((p_buy - p_sell >= margin_thr) & (gk_oos >= gk_thr), 1,
          np.where((p_sell - p_buy >= margin_thr) & (gk_oos >= gk_thr), -1, 0))
    trades = []
    holding_until = -1
    filled = 0
    unfilled = 0
    
    for i in range(n_sig):
        if i <= holding_until:
            continue
        s = int(sig[i])
        if s == 0:
            continue
            
        c_i = c_ext[i]
        cur_atr = max(float(atr_usd_oos[i]), 2.50)
        pb_dist = round(pb_mult * cur_atr, 2)
        pb_dist = max(1.50, min(pb_dist, 8.00))
        
        limit_p = (c_i - pb_dist) if s == 1 else (c_i + pb_dist)
        sl_p = (limit_p - sl_fix) if s == 1 else (limit_p + sl_fix)
        tp_p = (limit_p + tp_fix) if s == 1 else (limit_p - tp_fix)
        
        # Cek penjemputan order limit dalam max_wait_bars
        is_fill = False
        fill_b = -1
        for w in range(1, max_wait_bars + 1):
            if i + w >= n_p: break
            if s == 1 and l_ext[i + w] <= limit_p:
                is_fill = True; fill_b = i + w; break
            elif s == -1 and h_ext[i + w] >= limit_p:
                is_fill = True; fill_b = i + w; break
                
        if not is_fill:
            unfilled += 1
            continue
            
        filled += 1
        exit_bar = min(fill_b + 48, n_p - 1)
        raw_res = (c_ext[exit_bar] - limit_p) if s == 1 else (limit_p - c_ext[exit_bar])
        reason = "Time Exit Bar-48"
        
        for k in range(fill_b, min(fill_b + 49, n_p)):
            if s == 1:
                if l_ext[k] <= sl_p: raw_res = -sl_fix; exit_bar = k; reason = "Hit SL"; break
                if h_ext[k] >= tp_p: raw_res =  tp_fix; exit_bar = k; reason = "Hit TP"; break
            else:
                if h_ext[k] >= sl_p: raw_res = -sl_fix; exit_bar = k; reason = "Hit SL"; break
                if l_ext[k] <= tp_p: raw_res =  tp_fix; exit_bar = k; reason = "Hit TP"; break
                
        pnl = raw_res - friction
        holding_until = exit_bar
        trades.append({"pnl": pnl, "dur": exit_bar - fill_b, "reason": reason})
        
    m = calc_metrics(trades, friction=friction)
    m["filled"] = filled
    m["unfilled"] = unfilled
    m["fill_rate"] = round(100.0 * filled / max(filled + unfilled, 1), 1)
    return m

# Run grid
print("=== SKENARIO A: SMART PULLBACK RETEST (PENDING 3 BAR / 45 MENIT) ===")
print("Ini adalah Skenario 6 resmi yang mencatat +$877.00 di Buku Besar")
res_3bar = []
for name, m, g in [
    ("Standar Disiplin (Margin 0.08, GK 0.85)", 0.08, 0.85),
    ("Agresif Moderat (Margin 0.06, GK 0.80)", 0.06, 0.80),
    ("Agresif Aktif (Margin 0.04, GK 0.75)",    0.04, 0.75),
    ("Agresif Ekstrem (Margin 0.03, GK 0.70)",  0.03, 0.70),
    ("Forced Directional (Margin 0.00, GK 0)", 0.00, 0.00),
]:
    r = simulate_pullback(m, g, max_wait_bars=3, sl_fix=6.50, tp_fix=8.50, pb_mult=0.35)
    res_3bar.append({"name": name, **r})
    print(f"{name:40s} | Trades: {r['trades']:3d} (Fill:{r['fill_rate']:4.1f}%) | WR: {r['wr']:5.2f}% ({r['win']}W/{r['loss']}L) | PnL: ${r['net_pnl']:+7.2f} | Mo: ${r['monthly_pnl']:+6.2f} | PF: {r['pf']:4.2f} | DD: ${r['max_dd']:6.2f}")

print("\n=== SKENARIO B: SMART PULLBACK RETEST (PENDING 1 BAR / 15 MENIT - SETTING LIVE SEKARANG) ===")
res_1bar = []
for name, m, g in [
    ("Standar Disiplin (Margin 0.08, GK 0.85)", 0.08, 0.85),
    ("Agresif Moderat (Margin 0.06, GK 0.80)", 0.06, 0.80),
    ("Agresif Aktif (Margin 0.04, GK 0.75)",    0.04, 0.75),
    ("Agresif Ekstrem (Margin 0.03, GK 0.70)",  0.03, 0.70),
    ("Forced Directional (Margin 0.00, GK 0)", 0.00, 0.00),
]:
    r = simulate_pullback(m, g, max_wait_bars=1, sl_fix=6.50, tp_fix=8.50, pb_mult=0.35)
    res_1bar.append({"name": name, **r})
    print(f"{name:40s} | Trades: {r['trades']:3d} (Fill:{r['fill_rate']:4.1f}%) | WR: {r['wr']:5.2f}% ({r['win']}W/{r['loss']}L) | PnL: ${r['net_pnl']:+7.2f} | Mo: ${r['monthly_pnl']:+6.2f} | PF: {r['pf']:4.2f} | DD: ${r['max_dd']:6.2f}")

with open(r"d:\SKRIPSI INFORMATIKA\scratch\komparasi_lengkap_agresif.json", "w") as f:
    json.dump({"pending_3bar": res_3bar, "pending_1bar": res_1bar}, f, indent=2)

print("\nSelesai! Disimpan ke scratch/komparasi_lengkap_agresif.json")
