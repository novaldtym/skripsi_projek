# -*- coding: utf-8 -*-
"""
Uji Solusi Lanjutan Bebas Kena SL Duluan:
1. Breakeven Guard (Pindahkan SL ke BEP + friksi saat floating +$4.00 s/d +$5.00)
2. Dynamic Zone SL + Wick Buffer
3. Selective Confidence Threshold Sniper (Ambang probabilitas tinggi 58%, 60%, 62%)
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
n_p = len(c_ext)
n_sig = len(df_oos)
atr_usd_oos = (df_oos["ATR_Pct"].values * df_oos["close"].values) if "ATR_Pct" in df_oos.columns else df_oos["ATR_14"].values

def evaluate_strategy(name, sl_type="fixed", sl_param=6.50, tp_param=8.50, be_trigger=0.0, margin_thr=0.08, gk_thr=0.85, friction=0.35):
    sig = np.where((p_buy - p_sell >= margin_thr) & (gk_oos >= gk_thr), 1,
          np.where((p_sell - p_buy >= margin_thr) & (gk_oos >= gk_thr), -1, 0))
    trades = []
    holding_until = -1
    
    for i in range(n_sig):
        if i <= holding_until: continue
        s = int(sig[i])
        if s == 0: continue
        
        en_p = c_ext[i]
        cur_atr = max(float(atr_usd_oos[i]), 2.50)
        
        if sl_type == "fixed":
            sl_dist = sl_param
            tp_dist = tp_param
        elif sl_type == "zone":
            sl_dist = float(zb[te_oos[i]] if s == 1 else zs[te_oos[i]]) + sl_param # sl_param as buffer
            sl_dist = max(sl_dist, 3.50)
            tp_dist = max(sl_dist * tp_param, cur_atr)
        elif sl_type == "atr":
            sl_dist = cur_atr * sl_param
            tp_dist = cur_atr * tp_param
            
        sl_p = en_p - sl_dist if s == 1 else en_p + sl_dist
        tp_p = en_p + tp_dist if s == 1 else en_p - tp_dist
        
        exit_bar = min(i + 48, n_p - 1)
        raw_res = (c_ext[exit_bar] - en_p) if s == 1 else (en_p - c_ext[exit_bar])
        be_active = False
        
        for k in range(i + 1, min(i + 49, n_p)):
            # Cek breakeven trigger
            if be_trigger > 0.0 and not be_active:
                fav = (h_ext[k] - en_p) if s == 1 else (en_p - l_ext[k])
                if fav >= be_trigger:
                    be_active = True
                    # Pindahkan SL ke entry price + buffer friksi
                    sl_p = en_p + 0.10 if s == 1 else en_p - 0.10
                    
            if s == 1:
                if l_ext[k] <= sl_p:
                    raw_res = 0.10 if be_active else -sl_dist
                    exit_bar = k; break
                if h_ext[k] >= tp_p:
                    raw_res = tp_dist
                    exit_bar = k; break
            else:
                if h_ext[k] >= sl_p:
                    raw_res = 0.10 if be_active else -sl_dist
                    exit_bar = k; break
                if l_ext[k] <= tp_p:
                    raw_res = tp_dist
                    exit_bar = k; break
                    
        pnl = raw_res - friction
        holding_until = exit_bar
        trades.append({"pnl": pnl, "res": "WIN" if pnl > 0 else "LOSS"})
        
    df_t = pd.DataFrame(trades)
    if len(df_t) == 0: return {}
    w = int((df_t["res"] == "WIN").sum())
    l = int((df_t["res"] == "LOSS").sum())
    net_p = df_t["pnl"].values
    eq = np.cumsum(net_p); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    dd = float(np.max(np.maximum(0.0, pk - eq)))
    ws = float(net_p[net_p > 0].sum()); ls = float(-net_p[net_p <= 0].sum())
    pf = round(ws / ls, 2) if ls > 1e-9 else 99.0
    return {
        "name": name, "trades": len(df_t), "win": w, "loss": l,
        "wr": round(100.0 * w / len(df_t), 2),
        "pnl": round(float(net_p.sum()), 2),
        "pf": pf, "dd": round(dd, 2)
    }

print("\n" + "="*85)
print("UJI MATRIKS SOLUSI ANTI WICK-OUT PADA DATA KANONIKAL BERSIH")
print("="*85)

test_scenarios = [
    # 1. Base Model
    ("Baseline Skripsi Resmi (Zone SL, R:R 2.0)", "zone", 0.0, 2.0, 0.0, 0.08, 0.85),
    
    # 2. Zone SL + Buffer Anti Wick-Out ($2.50 bantalan ekstra)
    ("Zone SL + Buffer $2.50 (TP 2.0x)", "zone", 2.50, 2.0, 0.0, 0.08, 0.85),
    ("Zone SL + Buffer $3.50 (TP 2.0x)", "zone", 3.50, 2.0, 0.0, 0.08, 0.85),
    
    # 3. Breakeven Trailing Guard (Kunci Modal saat lari +$4 s/d +$5)
    ("SL $8.00 / TP $12.00 + BEP di +$4.00", "fixed", 8.00, 12.00, 4.00, 0.08, 0.85),
    ("SL $10.00 / TP $14.00 + BEP di +$5.00", "fixed", 10.00, 14.00, 5.00, 0.08, 0.85),
    ("Zone SL + BEP di +$5.00", "zone", 0.0, 2.0, 5.00, 0.08, 0.85),
    
    # 4. Sniper High Margin Confidence Threshold (Hanya Masuk saat AI Super Yakin)
    ("Sniper Margin >= 0.10 (Zone SL R:R 2.0)", "zone", 0.0, 2.0, 0.0, 0.10, 0.85),
    ("Sniper Margin >= 0.12 (Zone SL R:R 2.0)", "zone", 0.0, 2.0, 0.0, 0.12, 0.85),
    ("Sniper Margin >= 0.14 (Zone SL R:R 2.0)", "zone", 0.0, 2.0, 0.0, 0.14, 0.85),
    
    # 5. Fixed SL Lebar Ruang Napas
    ("Fixed SL $10.00 / TP $10.00 (R:R 1:1)", "fixed", 10.00, 10.00, 0.0, 0.08, 0.85),
    ("Fixed SL $12.00 / TP $18.00 (R:R 1:1.5)", "fixed", 12.00, 18.00, 0.0, 0.08, 0.85),
    ("Fixed SL $12.00 / TP $20.00 (R:R 1:1.67)", "fixed", 12.00, 20.00, 0.0, 0.08, 0.85),
]

for sc in test_scenarios:
    r = evaluate_strategy(*sc)
    print(f"{r['name']:45s} | Tr: {r['trades']:3d} | WR: {r['wr']:5.2f}% ({r['win']}W/{r['loss']}L) | PnL: ${r['pnl']:+7.2f} | PF: {r['pf']:4.2f} | DD: ${r['dd']:6.2f}")
