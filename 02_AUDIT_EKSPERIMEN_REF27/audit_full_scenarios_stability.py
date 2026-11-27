# -*- coding: utf-8 -*-
"""
Audit Stabilitas & Perbandingan Lengkap:
1. Menjawab Poin 3: Berapa trade yang keluar di Time Exit (Bar 48) dan berapa floating profitnya?
2. Menjawab Poin 2: Apakah Wide SL ($20) / Uncapped ATR benar-benar lebih baik atau menyimpan bom waktu?
3. Menjawab Poin 1: Uji SL $6.50 vs SL $8.00 vs Structural Zone SL pada Smart Pullback Entry.
Semua diuji pada 5.000 Bar OOS Resmi dengan Friction Spread $0.35.
"""
import sys, os, time, warnings, json, joblib
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)

import numpy as np
import pandas as pd
import MetaTrader5 as mt5

import ref25_ref26_engine as eng

print("=== MEMULAI AUDIT STABILITAS SKENARIO LENGKAP ===")

# 1. AKUISISI DATA DARI MT5
assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
df_m15_raw = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 80000))
df_h1_raw  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1,  0, 48000))
df_h4_raw  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4,  0, 15000))
df_dxy_m15 = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_M15, 0, 80000))
df_dxy_h1  = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_H1,  0, 48000))
df_dxy_h4  = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_H4,  0, 15000))
mt5.shutdown()

df_m15 = df_m15_raw[df_m15_raw.index <= df_m15_raw.index[-2]].copy()
df_m15 = df_m15[df_m15.index >= max(df_m15.index[0], df_dxy_m15.index[0])]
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
oo_i = n_total - 5000
te_oos = np.arange(oo_i, n_total)
df_oos = b.iloc[te_oos].copy()

# Load Model REF-27 (Prioritaskan model evaluasi murni Pre-OOS agar bebas kontaminasi OOS)
eval_model_path = os.path.join(os.path.dirname(__file__), "model_m15_skripsi_v27_oos_eval.pkl")
prod_model_path = os.path.join(BASE_DIR, "model_m15_skripsi_v27.pkl")

if os.path.exists(eval_model_path):
    print(f"[AUDIT MODE] Memuat Model Evaluasi Murni Pre-OOS: {eval_model_path}")
    clf_eval = joblib.load(eval_model_path)
    p27 = clf_eval.predict_proba(df_oos[fcols].values.astype(float))
else:
    print(f"[PROD MODE] Memuat Model Bundle Produksi: {prod_model_path}")
    m_v27_bundle = joblib.load(prod_model_path)
    p27 = m_v27_bundle.predict_proba(df_oos[fcols])
pb27, ps27 = p27[:, 1], p27[:, 2]
gk_oos = df_oos["GK_Vol_Ratio"].values
atr_oos = pd.Series(atr_u[te_oos], index=df_oos.index).values
cl = df_oos["close"].values
hi = df_oos["high"].values
lo = df_oos["low"].values
n_bars = len(df_oos)

# Sinyal Selektif REF-27 Resmi (Margin >= 0.08 & GK >= 0.85)
sg = np.where((pb27 - ps27 >= 0.08) & (gk_oos >= 0.85), 1,
              np.where((ps27 - pb27 >= 0.08) & (gk_oos >= 0.85), -1, 0))

print(f"Total Bar OOS: {n_bars}, Total Sinyal Muncul: {(sg != 0).sum()}")

# ==============================================================================
# ENGINE SIMULASI PARAMETRIK LENGKAP
# ==============================================================================
def run_simulation(name, mode="market", pullback_atr=0.35, sl_mode="fixed", sl_fixed=8.0, rr=1.5, use_time_exit=True, max_hold_bars=48, friction=0.35):
    trades = []
    holding_until = -1
    
    for i in range(n_bars - 48):
        if i <= holding_until:
            continue
        s = sg[i]
        if s == 0:
            continue
            
        side = "BUY" if s == 1 else "SELL"
        en_close = cl[i]
        cur_atr = max(atr_oos[i], 2.50)
        
        # Penentuan SL dan TP
        if sl_mode == "fixed":
            sl_dist = sl_fixed
        elif sl_mode == "uncapped_atr":
            sl_dist = cur_atr * 1.25
        elif sl_mode == "capped_atr":
            sl_dist = min(cur_atr * 1.25, sl_fixed)
        elif sl_mode == "structural_zone":
            sl_dist = float(zb[te_oos[i]] if s == 1 else zs[te_oos[i]])
            sl_dist = max(sl_dist, 2.50)
            
        tp_dist = sl_dist * rr
        
        if mode == "market":
            entry_p = en_close
            fill_bar = i + 1
            if side == "BUY":
                sl_p = entry_p - sl_dist
                tp_p = entry_p + tp_dist
            else:
                sl_p = entry_p + sl_dist
                tp_p = entry_p - tp_dist
            filled = True
        elif mode == "pullback":
            pb_dist = cur_atr * pullback_atr
            if side == "BUY":
                limit_p = en_close - pb_dist
                sl_p = limit_p - sl_dist
                tp_p = limit_p + tp_dist
            else:
                limit_p = en_close + pb_dist
                sl_p = limit_p + sl_dist
                tp_p = limit_p - tp_dist
                
            # Cek limit order terjemput dalam 3 bar ke depan
            filled = False
            fill_bar = -1
            for w in range(1, 4):
                if i + w >= n_bars: break
                if side == "BUY" and lo[i + w] <= limit_p:
                    filled = True; fill_bar = i + w; entry_p = limit_p; break
                elif side == "SELL" and hi[i + w] >= limit_p:
                    filled = True; fill_bar = i + w; entry_p = limit_p; break
                    
        if not filled:
            continue
            
        # Simulasi Bar per Bar
        exit_res = None
        exit_pnl = 0.0
        exit_reason = ""
        exit_bar = fill_bar
        
        max_scan = min(fill_bar + max_hold_bars, n_bars) if use_time_exit else n_bars
        for k in range(fill_bar, max_scan):
            h_ = hi[k]; l_ = lo[k]
            if side == "BUY":
                if l_ <= sl_p:
                    exit_res = "LOSS"; exit_pnl = -sl_dist - friction; exit_reason = "Hit SL"; exit_bar = k; break
                elif h_ >= tp_p:
                    exit_res = "WIN"; exit_pnl = tp_dist - friction; exit_reason = "Hit TP"; exit_bar = k; break
            else:
                if h_ >= sl_p:
                    exit_res = "LOSS"; exit_pnl = -sl_dist - friction; exit_reason = "Hit SL"; exit_bar = k; break
                elif l_ <= tp_p:
                    exit_res = "WIN"; exit_pnl = tp_dist - friction; exit_reason = "Hit TP"; exit_bar = k; break
                    
        if exit_res is None:
            # Time Exit di Bar ke-48
            c_exit = cl[min(fill_bar + max_hold_bars, n_bars - 1)]
            raw_diff = (c_exit - entry_p) if side == "BUY" else (entry_p - c_exit)
            net_diff = raw_diff - friction
            exit_res = "WIN" if net_diff > 0 else "LOSS"
            exit_pnl = net_diff
            exit_reason = "Time Exit Bar-48"
            exit_bar = min(fill_bar + max_hold_bars, n_bars - 1)
            
        holding_until = exit_bar
        trades.append({
            "side": side, "entry": entry_p, "sl_dist": sl_dist, "tp_dist": tp_dist,
            "res": exit_res, "pnl": exit_pnl, "reason": exit_reason,
            "dur": exit_bar - fill_bar
        })
        
    df_t = pd.DataFrame(trades)
    if len(df_t) == 0:
        return {"name": name, "trades": 0, "wr": 0, "pnl": 0, "pf": 0, "dd": 0, "time_exits": 0, "time_exit_pnl": 0}
        
    n_w = (df_t["res"] == "WIN").sum()
    n_l = (df_t["res"] == "LOSS").sum()
    wr = n_w / len(df_t) * 100
    
    gw = df_t[df_t["pnl"] > 0]["pnl"].sum()
    gl = abs(df_t[df_t["pnl"] < 0]["pnl"].sum())
    pf = (gw / gl) if gl > 0 else 99.0
    net_pnl = gw - gl
    
    cum = df_t["pnl"].cumsum()
    peak = cum.cummax()
    dd = (peak - cum).max()
    
    # Rincian Time Exit
    te_trades = df_t[df_t["reason"] == "Time Exit Bar-48"]
    te_count = len(te_trades)
    te_win = (te_trades["res"] == "WIN").sum()
    te_loss = (te_trades["res"] == "LOSS").sum()
    te_pnl = te_trades["pnl"].sum()
    
    # Rincian Hit TP vs Hit SL murni
    tp_count = (df_t["reason"] == "Hit TP").sum()
    sl_count = (df_t["reason"] == "Hit SL").sum()
    
    return {
        "name": name,
        "trades": len(df_t),
        "hit_tp": tp_count,
        "hit_sl": sl_count,
        "time_exits": f"{te_count} ({te_win}W / {te_loss}L)",
        "time_pnl": round(te_pnl, 2),
        "win": n_w, "loss": n_l,
        "wr": round(wr, 2),
        "pnl": round(net_pnl, 2),
        "pf": round(pf, 2),
        "max_dd": round(dd, 2)
    }

# ==============================================================================
# JALANKAN SEMUA SKENARIO UNTUK MENJAWAB PERTANYAAN USER
# ==============================================================================
scenarios = [
    # 1. Skenario Resmi Skripsi (Structural Zone SL, R:R 1:2.0, Tanpa Time Exit)
    ("1. Skripsi Resmi (Zone SL, RR 1:2.0, No Time-Exit)", "market", 0.0, "structural_zone", 0.0, 2.0, False, 48, 0.35),
    
    # 2. Skenario Skrip Sementara (Uncapped ATR, RR 1:2.0, With Time Exit 48, Friction 0)
    ("2. Skrip Scratch (Uncapped ATR, RR 2.0, Time-Exit, $0 Fric)", "market", 0.0, "uncapped_atr", 0.0, 2.0, True, 48, 0.0),
    
    # 3. Skenario Skrip Sementara TAPI dengan Friction $0.35
    ("3. Skrip Scratch (Uncapped ATR, RR 2.0, Time-Exit, $0.35 Fric)", "market", 0.0, "uncapped_atr", 0.0, 2.0, True, 48, 0.35),
    
    # 4. Skenario Skrip Sementara TAPI TANPA Time Exit (Murni TP vs SL)
    ("4. Skrip Scratch (Uncapped ATR, RR 2.0, NO Time-Exit, $0.35 Fric)", "market", 0.0, "uncapped_atr", 0.0, 2.0, False, 48, 0.35),
    
    # 5. Smart Pullback Entry dengan SL -$8.00 (Cap), RR 1:1.3, With Time Exit
    ("5. Smart Pullback (SL $8.00, RR 1:1.3, Time-Exit 48)", "pullback", 0.35, "fixed", 8.0, 1.3, True, 48, 0.35),
    
    # 6. Smart Pullback Entry dengan SL -$6.50 (Pertanyaan Poin 1 User!), RR 1:1.3
    ("6. Smart Pullback (SL $6.50, RR 1:1.3, Time-Exit 48)", "pullback", 0.35, "fixed", 6.5, 1.3, True, 48, 0.35),
    
    # 7. Smart Pullback Entry dengan SL -$6.50, RR 1:1.5 (Lebih Tinggi!)
    ("7. Smart Pullback (SL $6.50, RR 1:1.5, Time-Exit 48)", "pullback", 0.35, "fixed", 6.5, 1.5, True, 48, 0.35),
    
    # 8. Smart Pullback Entry TANPA Time Exit (Murni Sampai Hit TP atau SL)
    ("8. Smart Pullback (SL $6.50, RR 1:1.3, NO Time-Exit)", "pullback", 0.35, "fixed", 6.5, 1.3, False, 48, 0.35),
]

results = []
for sc in scenarios:
    res = run_simulation(sc[0], mode=sc[1], pullback_atr=sc[2], sl_mode=sc[3], sl_fixed=sc[4], rr=sc[5], use_time_exit=sc[6], max_hold_bars=sc[7], friction=sc[8])
    results.append(res)

df_res = pd.DataFrame(results)
print("\n" + "="*120)
print("HASIL AUDIT KOMPARASI 8 SKENARIO LENGKAP PADA 5.000 BAR OOS REF-27")
print("="*120)
cols_show = ["name", "trades", "hit_tp", "hit_sl", "time_exits", "time_pnl", "wr", "pnl", "pf", "max_dd"]
print(df_res[cols_show].to_string(index=False))

print("\n=== AUDIT SELESAI ===")

