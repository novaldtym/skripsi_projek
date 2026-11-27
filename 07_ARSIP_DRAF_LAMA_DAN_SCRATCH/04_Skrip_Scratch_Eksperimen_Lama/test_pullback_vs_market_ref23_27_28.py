# -*- coding: utf-8 -*-
"""
Eksperimen Komprehensif:
1. Pullback / Retest Entry vs Market Order Entry pada 5.000 Bar OOS & 1 Bulan Terakhir MT5.
   Model yang diuji apple-to-apple: REF-23, REF-27, REF-28.
2. Analisis Statistik Anomali Pasar (Persentase Anomali vs Normal, Karakteristik Pre & Post Shock).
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
import real_macro_pipeline as rmp

print("=== MEMULAI EKSPERIMEN AUDIT PULLBACK VS MARKET ORDER ===")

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

# 2. EKSTRAKSI FITUR 97F UNTUK REF-27/28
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

# 1 Bulan Terakhir MT5 (~2000 bar M15)
one_month_bars = 2000
te_1m = np.arange(n_total - one_month_bars, n_total)
df_1m = b.iloc[te_1m].copy()

print(f"Data Siap: Total Mid-2024 = {n_total} bar, OOS = {len(df_oos)} bar, 1-Bulan = {len(df_1m)} bar")

# Load Models
m_v27_bundle = joblib.load("model_m15_skripsi_v27.pkl")
m_v28_bundle = joblib.load("model_m15_pro_v28.pkl")
m_v23 = joblib.load("model_m15_pro_79f_quant_trader_v23.pkl")

print("Model REF-23, REF-27, REF-28 berhasil dimuat.")

# Ekstraksi Fitur REF-23 untuk perbandingan
try:
    df_feats_23 = rmp.extract_causal_real_macro_features(df_m15, df_h1=df_h1_raw, df_h4=df_h4_raw, df_dxy=dxy_al)
    df_feats_23 = df_feats_23.iloc[mid24_i:].copy()
except Exception as e:
    print("Warning ekstrak REF-23:", e)
    df_feats_23 = None

# ==============================================================================
# FUNGSI SIMULASI: MARKET ORDER VS PULLBACK LIMIT
# ==============================================================================
def simulate_execution(df_sub, proba_buy, proba_sell, atr_series, mode="market", pullback_atr=0.35, rr=1.5, max_wait_bars=3, max_sl_cap=8.0):
    """
    mode: 'market' (langsung entry di Close T0)
          'pullback' (pasang limit order di Retest pullback_atr * ATR, tunggu max_wait_bars)
    """
    trades = []
    holding_until = -1
    
    cl = df_sub["close"].values
    hi = df_sub["high"].values
    lo = df_sub["low"].values
    atr = atr_series.values
    gk = df_sub["GK_Vol_Ratio"].values if "GK_Vol_Ratio" in df_sub.columns else np.ones(len(df_sub))
    
    n_bars = len(df_sub)
    
    for i in range(len(df_sub) - 48):
        if i <= holding_until:
            continue
            
        pb = proba_buy[i]
        ps = proba_sell[i]
        margin = abs(pb - ps)
        
        # Sinyal Filter
        if margin < 0.08 or gk[i] < 0.85:
            continue
            
        side = "BUY" if pb > ps else "SELL"
        entry_bar_close = cl[i]
        cur_atr = max(atr[i], 2.50)
        
        # SL & TP dasar (R:R)
        base_sl_dist = min(cur_atr * 1.25, max_sl_cap)
        base_tp_dist = base_sl_dist * rr
        
        if mode == "market":
            entry_price = entry_bar_close
            entry_idx = i + 1
            if side == "BUY":
                sl_price = entry_price - base_sl_dist
                tp_price = entry_price + base_tp_dist
            else:
                sl_price = entry_price + base_sl_dist
                tp_price = entry_price - base_tp_dist
            filled = True
            fill_bar = entry_idx
        elif mode == "pullback":
            # Pasang limit order diskon
            pb_dist = cur_atr * pullback_atr
            if side == "BUY":
                limit_target = entry_bar_close - pb_dist
                # SL dihitung dari level struktur yang sama, atau dari limit
                sl_price = limit_target - base_sl_dist
                tp_price = limit_target + base_tp_dist
            else:
                limit_target = entry_bar_close + pb_dist
                sl_price = limit_target + base_sl_dist
                tp_price = limit_target - base_tp_dist
                
            # Cek apakah limit order tersentuh dalam max_wait_bars ke depan
            filled = False
            fill_bar = -1
            for w in range(1, max_wait_bars + 1):
                if i + w >= n_bars:
                    break
                if side == "BUY" and lo[i + w] <= limit_target:
                    filled = True
                    fill_bar = i + w
                    entry_price = limit_target
                    break
                elif side == "SELL" and hi[i + w] >= limit_target:
                    filled = True
                    fill_bar = i + w
                    entry_price = limit_target
                    break
                    
        if not filled:
            continue # Order kadaluarsa / tidak terisi, nol resiko
            
        # Simulasi perjalanan trade dari fill_bar sampai keluar (max H=48)
        exit_res = None
        exit_pnl = 0.0
        exit_bar = fill_bar
        
        for k in range(fill_bar, min(fill_bar + 48, n_bars)):
            h_bar = hi[k]
            l_bar = lo[k]
            
            if side == "BUY":
                if l_bar <= sl_price:
                    exit_res = "LOSS"
                    exit_pnl = -base_sl_dist
                    exit_bar = k
                    break
                elif h_bar >= tp_price:
                    exit_res = "WIN"
                    exit_pnl = base_tp_dist
                    exit_bar = k
                    break
            else: # SELL
                if h_bar >= sl_price:
                    exit_res = "LOSS"
                    exit_pnl = -base_sl_dist
                    exit_bar = k
                    break
                elif l_bar <= tp_price:
                    exit_res = "WIN"
                    exit_pnl = base_tp_dist
                    exit_bar = k
                    break
                    
        if exit_res is None: # Time exit
            c_last = cl[min(fill_bar + 48, n_bars - 1)]
            pnl_diff = (c_last - entry_price) if side == "BUY" else (entry_price - c_last)
            exit_res = "WIN" if pnl_diff > 0 else "LOSS"
            exit_pnl = pnl_diff
            exit_bar = min(fill_bar + 48, n_bars - 1)
            
        holding_until = exit_bar
        trades.append({
            "entry_idx": fill_bar,
            "side": side,
            "entry": entry_price,
            "sl": sl_price,
            "tp": tp_price,
            "res": exit_res,
            "pnl": exit_pnl,
            "dur_bars": exit_bar - fill_bar
        })
        
    df_tr = pd.DataFrame(trades)
    if len(df_tr) == 0:
        return {"trades": 0, "wr": 0, "win": 0, "loss": 0, "pnl": 0, "pf": 0, "dd": 0}
        
    n_w = (df_tr["res"] == "WIN").sum()
    n_l = (df_tr["res"] == "LOSS").sum()
    wr = n_w / len(df_tr) * 100
    
    gross_w = df_tr[df_tr["pnl"] > 0]["pnl"].sum()
    gross_l = abs(df_tr[df_tr["pnl"] < 0]["pnl"].sum())
    pf = (gross_w / gross_l) if gross_l > 0 else 999.0
    net_pnl = gross_w - gross_l
    
    # Drawdown
    cum = df_tr["pnl"].cumsum()
    peak = cum.cummax()
    dd = (peak - cum).max()
    
    return {
        "trades": len(df_tr),
        "win": n_w,
        "loss": n_l,
        "wr": round(wr, 2),
        "pnl": round(net_pnl, 2),
        "pf": round(pf, 2),
        "dd": round(dd, 2)
    }

# ==============================================================================
# JALANKAN EKSPERIMEN PADA 5.000 BAR OOS
# ==============================================================================
print("\n" + "="*80)
print("HASIL KOMPARASI STANDAR PADA 5.000 BAR OOS (~2.5 BULAN)")
print("="*80)

# Prediksi REF-27
p27 = m_v27_bundle.predict_proba(df_oos[fcols])
pb27, ps27 = p27[:, 1], p27[:, 2]

# Prediksi REF-28
p28 = m_v28_bundle.predict_proba(df_oos[fcols])
pb28, ps28 = p28[:, 1], p28[:, 2]

# Prediksi REF-23 (jika fitur tersedia)
if df_feats_23 is not None:
    f23 = [c for c in m_v23.feature_name_ if c in df_feats_23.columns]
    df_oos_23 = df_feats_23.iloc[te_oos]
    p23 = m_v23.predict_proba(df_oos_23[f23])
    pb23, ps23 = p23[:, 1], p23[:, 2]
else:
    pb23, ps23 = pb27, ps27

atr_oos = df_oos["ATR_14"] if "ATR_14" in df_oos.columns else pd.Series(atr_u[te_oos], index=df_oos.index)

models_eval = [
    ("REF-23 (PRO 79F Quant)", pb23, ps23),
    ("REF-27 (Skripsi 97F Pure LGBM)", pb27, ps27),
    ("REF-28 (PRO 97F Hybrid LGBM+XGB)", pb28, ps28)
]

res_oos = []
for name, p_b, p_s in models_eval:
    # 1. Mode Market Order Lama (RR 1:2.0, Tanpa Cap)
    r_mkt_old = simulate_execution(df_oos, p_b, p_s, atr_oos, mode="market", rr=2.0, max_sl_cap=99.0)
    # 2. Mode Market Order dengan Cap SL $8.0
    r_mkt_cap = simulate_execution(df_oos, p_b, p_s, atr_oos, mode="market", rr=1.5, max_sl_cap=8.0)
    # 3. Mode Smart Pullback Entry (Retest 0.35 ATR, RR 1:1.3, Cap SL $8.0)
    r_pullback = simulate_execution(df_oos, p_b, p_s, atr_oos, mode="pullback", pullback_atr=0.35, rr=1.3, max_wait_bars=3, max_sl_cap=8.0)
    
    res_oos.append({
        "Model": name,
        "Eksekusi": "1. Market Order (Lama R:R 1:2.0)",
        "Trades": r_mkt_old["trades"], "Win": r_mkt_old["win"], "Loss": r_mkt_old["loss"],
        "WR (%)": r_mkt_old["wr"], "Net PnL ($)": r_mkt_old["pnl"], "PF": r_mkt_old["pf"], "Max DD ($)": r_mkt_old["dd"]
    })
    res_oos.append({
        "Model": name,
        "Eksekusi": "2. Market Order (Cap SL $8.0 + RR 1:1.5)",
        "Trades": r_mkt_cap["trades"], "Win": r_mkt_cap["win"], "Loss": r_mkt_cap["loss"],
        "WR (%)": r_mkt_cap["wr"], "Net PnL ($)": r_mkt_cap["pnl"], "PF": r_mkt_cap["pf"], "Max DD ($)": r_mkt_cap["dd"]
    })
    res_oos.append({
        "Model": name,
        "Eksekusi": "3. Smart Pullback Entry (Diskon + RR 1:1.3)",
        "Trades": r_pullback["trades"], "Win": r_pullback["win"], "Loss": r_pullback["loss"],
        "WR (%)": r_pullback["wr"], "Net PnL ($)": r_pullback["pnl"], "PF": r_pullback["pf"], "Max DD ($)": r_pullback["dd"]
    })

df_res_oos = pd.DataFrame(res_oos)
print(df_res_oos.to_string(index=False))

# ==============================================================================
# JALANKAN EKSPERIMEN PADA 1 BULAN TERAKHIR MT5 (~2.000 BAR)
# ==============================================================================
print("\n" + "="*80)
print("HASIL KOMPARASI PADA DATA MT5 1 BULAN TERAKHIR (~2.000 BAR M15)")
print("="*80)

p27_1m = m_v27_bundle.predict_proba(df_1m[fcols])
pb27_1m, ps27_1m = p27_1m[:, 1], p27_1m[:, 2]

p28_1m = m_v28_bundle.predict_proba(df_1m[fcols])
pb28_1m, ps28_1m = p28_1m[:, 1], p28_1m[:, 2]

if df_feats_23 is not None:
    df_1m_23 = df_feats_23.iloc[te_1m]
    p23_1m = m_v23.predict_proba(df_1m_23[f23])
    pb23_1m, ps23_1m = p23_1m[:, 1], p23_1m[:, 2]
else:
    pb23_1m, ps23_1m = pb27_1m, ps27_1m

atr_1m = df_1m["ATR_14"] if "ATR_14" in df_1m.columns else pd.Series(atr_u[te_1m], index=df_1m.index)

models_1m = [
    ("REF-23 (PRO 79F Quant)", pb23_1m, ps23_1m),
    ("REF-27 (Skripsi 97F Pure LGBM)", pb27_1m, ps27_1m),
    ("REF-28 (PRO 97F Hybrid LGBM+XGB)", pb28_1m, ps28_1m)
]

res_1m = []
for name, p_b, p_s in models_1m:
    r_mkt_old = simulate_execution(df_1m, p_b, p_s, atr_1m, mode="market", rr=2.0, max_sl_cap=99.0)
    r_pullback = simulate_execution(df_1m, p_b, p_s, atr_1m, mode="pullback", pullback_atr=0.35, rr=1.3, max_wait_bars=3, max_sl_cap=8.0)
    
    res_1m.append({
        "Model": name,
        "Eksekusi": "1. Market Order Lama (R:R 1:2.0)",
        "Trades": r_mkt_old["trades"], "Win": r_mkt_old["win"], "Loss": r_mkt_old["loss"],
        "WR (%)": r_mkt_old["wr"], "Net PnL ($)": r_mkt_old["pnl"], "PF": r_mkt_old["pf"], "Max DD ($)": r_mkt_old["dd"]
    })
    res_1m.append({
        "Model": name,
        "Eksekusi": "2. Smart Pullback Entry (Diskon + RR 1:1.3)",
        "Trades": r_pullback["trades"], "Win": r_pullback["win"], "Loss": r_pullback["loss"],
        "WR (%)": r_pullback["wr"], "Net PnL ($)": r_pullback["pnl"], "PF": r_pullback["pf"], "Max DD ($)": r_pullback["dd"]
    })

df_res_1m = pd.DataFrame(res_1m)
print(df_res_1m.to_string(index=False))

# ==============================================================================
# ANALISIS STATISTIK ANOMALI PASAR (POIN 2)
# ==============================================================================
print("\n" + "="*80)
print("ANALISIS STATISTIK ANOMALI PASAR & POLA PRE/POST SHOCK (XAUUSD)")
print("="*80)

# Rasio Garman-Klass Volatilitas: Normal (< 1.2), Elevated (1.2 - 2.0), Extreme Anomaly (> 2.0)
gk_full = b["GK_Vol_Ratio"].values
anomali_count = (gk_full >= 2.0).sum()
elevated_count = ((gk_full >= 1.2) & (gk_full < 2.0)).sum()
normal_count = (gk_full < 1.2).sum()
tot_bars = len(gk_full)

pct_normal = normal_count / tot_bars * 100
pct_elevated = elevated_count / tot_bars * 100
pct_anomali = anomali_count / tot_bars * 100

print(f"Distribusi Rezim Pasar ({tot_bars} bar M15):")
print(f"  1. Rezim Normal / Ranging : {normal_count} bar ({pct_normal:.2f}%)")
print(f"  2. Rezim Volatilitas Naik : {elevated_count} bar ({pct_elevated:.2f}%)")
print(f"  3. Rezim Anomali / Black Swan / CPI Shock: {anomali_count} bar ({pct_anomali:.2f}%)")

# Karakteristik Pre-Anomali (3 bar sebelum lonjakan GK >= 2.0)
anomali_indices = np.where(gk_full >= 2.0)[0]
pre_ranges = []
pre_volumes = []
pre_spreads = []

for idx in anomali_indices:
    if idx >= 4:
        # 3 bar sebelumnya
        pre_b = b.iloc[idx-4:idx]
        pre_ranges.append((pre_b["high"] - pre_b["low"]).mean())
        pre_volumes.append(pre_b["tick_volume"].mean())

print(f"\nKarakteristik PRE-ANOMALI (Fase Akumulasi Bandar):")
print(f"  - Rata-rata Rentang Bar Pre-Shock: ${np.mean(pre_ranges):.2f} (Kompresi Volatilitas / Tenang sebelum Badai)")
print(f"  - Rata-rata Volume Pre-Shock     : {np.mean(pre_volumes):.0f} tick (Likuiditas Menumpuk)")

print("\n=== SELESAI EKSPERIMEN ===")

