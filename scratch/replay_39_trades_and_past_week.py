import os
import sys
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import json
import warnings
warnings.filterwarnings('ignore')

import pandas as pd
import numpy as np
import joblib
import MetaTrader5 as mt5

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
sys.path.insert(0, os.path.join(BASE_DIR, "scratch"))

from canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features
from pro_73_features import PRO_73_FEATS, extract_73_pro_features

print("="*120)
print("🔬 AUDIT REPLAY & BACKTEST: PREDIKSI ULANG DATA HISTORIS 39 TRADE & 1 MINGGU TERAKHIR (21-30 OKTOBER 2026)")
print("MEMBANDINGKAN PERFORMA MODEL LAMA VS MODEL BARU (SKRIPSI 65F, SKRIPSI 73F, & PRO DUAL CONSENSUS)")
print("="*120)

# 1. Muat 39 Data Trade Asli
f_unified = os.path.join(BASE_DIR, "real_forward_testing_unified.json")
with open(f_unified, "r", encoding="utf-8") as f:
    unified_data = json.load(f)
hist_trades = unified_data["trades"]
summary_old = unified_data["summary"]

print(f"\n[DATA 1] Riwayat 39 Trade Asli (Model Lama Tanpa Session Gating, TP 8.5/SL 6.5, Trailing Ketat):")
print(f"   Total Trades: {len(hist_trades)} | Wins: {summary_old['wins']} | Losses: {summary_old['losses']} | Win Rate: {summary_old['win_rate']}%")
print(f"   Net PnL Nyata: +${summary_old['net_pnl']:.2f} USD | Max DD: ${summary_old['max_dd']:.2f} USD")
print(f"   Rasio Win vs Loss: {summary_old['wins']}/{summary_old['losses']} = {summary_old['wins']/summary_old['losses']:.2f}x (Belum mencapai target 2.0x)")

# 2. Tarik Data MT5 Lengkap dengan Warmup Buffer
print("\n[DATA 2] Menarik Lilin MT5 (M15, H1, H4, D1, DXY) dengan Warmup Buffer 2.000 Lilin...")
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
mt5.initialize(path=MT5_PATH)
symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"

# Ambil 3.500 lilin M15 ke belakang sampai akhir Oktober 2026
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 3500)
rates_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 1000)
rates_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 1000)
rates_d1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_D1, 0, 300)
try: rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 3500)
except: rates_dxy = None
mt5.shutdown()

df_m = pd.DataFrame(rates_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(rates_h1) if rates_h1 is not None else None
if df_1 is not None: df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(rates_h4) if rates_h4 is not None else None
if df_4 is not None: df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_d = pd.DataFrame(rates_d1) if rates_d1 is not None else None
if df_d is not None: df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
df_x = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_x is not None: df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

print(f"   Lilin M15 Terambil: {len(df_m)} lilin ({df_m.index[0]} s/d {df_m.index[-1]})")

# 3. Hitung Fitur 65F dan 73F
print("\n[DATA 3] Mengekstraksi Fitur 65 Kanonikal & 73 Multiskala...")
df_feats_65 = extract_canonical_65_features(df_m, df_1, df_4, df_x, df_d)
df_feats_73 = extract_73_pro_features(df_m, df_1, df_4, df_x, df_d)

# 4. Muat Model Binary Terbaru
model_skripsi_path = os.path.join(BASE_DIR, "model_m15_canonical_65.pkl")
model_pro_path     = os.path.join(BASE_DIR, "model_m15_pro_73_features.pkl")
clf_65 = joblib.load(model_skripsi_path)
clf_73 = joblib.load(model_pro_path)
print(f"   Model 65F: {os.path.basename(model_skripsi_path)} (n_features={len(clf_65.feature_name_)})")
print(f"   Model 73F: {os.path.basename(model_pro_path)} (n_features={len(clf_73.feature_name_)})")

# 5. Filter Periode Evaluasi (21 Oktober s/d 30 Oktober 2026)
eval_mask = (df_feats_65.index >= "2026-10-21 00:00:00") & (df_feats_65.index <= "2026-10-30 20:45:00")
df_eval_65 = df_feats_65[eval_mask].copy()
df_eval_73 = df_feats_73[eval_mask].copy()
print(f"   Periode Uji Evaluasi: {df_eval_65.index[0]} s/d {df_eval_65.index[-1]} ({len(df_eval_65)} lilin M15)")

# 6. Prediksi Probabilitas
probs_65 = clf_65.predict_proba(df_eval_65[CANONICAL_65])
probs_73 = clf_73.predict_proba(df_eval_73[PRO_73_FEATS])

# ==============================================================================
# ANALISIS 1: FORENSIK 39 TITIK TRADE ASLI
# Apa yang dilakukan model saat ini pada tepat 39 waktu entri trade lama?
# ==============================================================================
print("\n" + "="*120)
print("ANALISIS 1: FORENSIK 39 WAKTU TRADE ASLI DENGAN SISTEM SAAT INI")
print("="*120)

TOXIC_HOURS = [6, 9, 10, 13, 16, 19, 20, 21, 22]
MODERATE_HOURS = [8, 14, 17, 18]

forensic_results = []
filtered_toxic_count = 0
converted_to_win = 0

for t in hist_trades:
    entry_t_str = t["entry_time"]
    entry_dt = pd.to_datetime(entry_t_str)
    
    # Cari candle terdekat
    closest_idx = df_eval_65.index.get_indexer([entry_dt], method='nearest')[0]
    candle_time = df_eval_65.index[closest_idx]
    hr = candle_time.hour
    
    is_toxic = hr in TOXIC_HOURS
    is_mod = hr in MODERATE_HOURS
    pen_extra = 12.0 if is_toxic else (4.0 if is_mod else 0.0)
    eff_th = 54.5 + pen_extra
    
    p65 = probs_65[closest_idx]
    p73 = probs_73[closest_idx]
    
    p_buy_65, p_sell_65 = round(p65[1]*100, 1), round(p65[2]*100, 1)
    p_buy_73, p_sell_73 = round(p73[1]*100, 1), round(p73[2]*100, 1)
    
    # Sinyal Skripsi 65F
    sig_sk = "STANDBY"
    if p_buy_65 >= eff_th and p_buy_65 > p_sell_65 and p_buy_65 > p65[0]*100: sig_sk = "BUY"
    elif p_sell_65 >= eff_th and p_sell_65 > p_buy_65 and p_sell_65 > p65[0]*100: sig_sk = "SELL"
    
    # Sinyal PRO Dual-Consensus
    sig_73 = "STANDBY"
    if p_buy_73 >= eff_th and p_buy_73 > p_sell_73 and p_buy_73 > p73[0]*100: sig_73 = "BUY"
    elif p_sell_73 >= eff_th and p_sell_73 > p_buy_73 and p_sell_73 > p73[0]*100: sig_73 = "SELL"
    
    sig_pro = sig_sk if (sig_sk == sig_73 and sig_sk != "STANDBY") else "FILTERED"
    
    old_res = t["result"]
    old_pnl = t["profit"]
    
    action_status = ""
    if old_res == "LOSS":
        if is_toxic and sig_sk == "STANDBY":
            action_status = "🛡️ LOSS DIELIMINASI (Session Gate Memblokir Entri Toksik)"
            filtered_toxic_count += 1
        elif sig_sk == t["type"]:
            action_status = "⚠️ Posisi Tetap Diambil (Sinyal Model Selaras)"
        else:
            action_status = "🛡️ LOSS DIHINDARI (Model Memilih STANDBY)"
    else:
        if sig_sk == t["type"]:
            action_status = "✅ WIN DIPERTAHANKAN (Sinyal Kuat)"
        elif sig_sk == "STANDBY":
            action_status = "⚪ Terlewat oleh Filter Selektif"
            
    forensic_results.append({
        "id": t["id"], "time": entry_t_str, "hour": hr, "old_type": t["type"],
        "old_res": old_res, "old_pnl": old_pnl, "is_toxic": is_toxic,
        "sig_sk": sig_sk, "sig_pro": sig_pro, "status": action_status
    })

print(f"{'ID':<3} | {'Waktu Entri':<16} | {'Jam':<5} | {'Old Trade':<10} | {'Old PnL':<8} | {'Session':<10} | {'Sinyal Skripsi':<15} | {'Sinyal PRO':<12} | {'Dampak Sistem Baru'}")
print("-" * 120)
for r in forensic_results[:15]:
    toxic_str = "TOKSIK" if r['is_toxic'] else "NORMAL"
    print(f"#{r['id']:<2} | {r['time']:<16} | {r['hour']:02d}:00 | {r['old_type']+' '+r['old_res']:<10} | ${r['old_pnl']:<7.2f} | {toxic_str:<10} | {r['sig_sk']:<15} | {r['sig_pro']:<12} | {r['status']}")
print("... (dan seterusnya untuk ke-39 trade)")

# ==============================================================================
# ANALISIS 2: REPLAY RUNNING PENUH 1 MINGGU (21-30 OKTOBER / 728 LILIN M15)
# Menghitung Gain Akun Seharusnya jika Sistem Baru Dijalankan Murni Lilin-per-Lilin
# ==============================================================================
print("\n" + "="*120)
print("ANALISIS 2: SIMULASI PENUH 1 MINGGU FORWARD TEST (21-30 OKTOBER 2026 - 728 LILIN M15)")
print("MENGGUNAKAN ATURAN BAKU: MAX POS=1, LOT 0.01, FIXED TP $8.50, FIXED SL $6.50, FRIKSI $0.35")
print("="*120)

TP = 8.50
SL = 6.50
HORIZON = 24
FRICTION = 0.35

def run_simulation(p_matrix_a, p_matrix_b=None, is_dual=False):
    c = df_eval_65['close'].values
    h = df_eval_65['high'].values
    l = df_eval_65['low'].values
    hours = df_eval_65.index.hour.values
    times = df_eval_65.index
    n = len(c)
    
    act = -1
    trades = []
    bal = 500.0
    peak = 500.0
    max_dd = 0.0
    
    for i in range(n - HORIZON):
        if i <= act: continue
        hr = hours[i]
        pen_extra = 12.0 if hr in TOXIC_HOURS else (4.0 if hr in MODERATE_HOURS else 0.0)
        eff_th = 54.5 + pen_extra
        
        pa = p_matrix_a[i]
        sig = None
        
        if not is_dual:
            if pa[1]*100 >= eff_th and pa[1] > pa[2] and pa[1] > pa[0]: sig = 'BUY'
            elif pa[2]*100 >= eff_th and pa[2] > pa[1] and pa[2] > pa[0]: sig = 'SELL'
        else:
            pb = p_matrix_b[i]
            siga = 'BUY' if (pa[1]*100 >= eff_th and pa[1] > pa[2] and pa[1] > pa[0]) else ('SELL' if (pa[2]*100 >= eff_th and pa[2] > pa[1] and pa[2] > pa[0]) else None)
            sigb = 'BUY' if (pb[1]*100 >= eff_th and pb[1] > pb[2] and pb[1] > pb[0]) else ('SELL' if (pb[2]*100 >= eff_th and pb[2] > pb[1] and pb[2] > pb[0]) else None)
            if siga == sigb and siga is not None:
                sig = siga
                
        if not sig: continue
        
        c0 = c[i]
        win = False
        exit_bar = i + HORIZON
        
        for s in range(1, HORIZON + 1):
            if sig == 'BUY':
                if l[i + s] <= c0 - SL: win = False; exit_bar = i + s; break
                if h[i + s] >= c0 + TP: win = True; exit_bar = i + s; break
            else:
                if h[i + s] >= c0 + SL: win = False; exit_bar = i + s; break
                if l[i + s] <= c0 - TP: win = True; exit_bar = i + s; break
                
        pnl = (TP - FRICTION) if win else (-SL - FRICTION)
        bal += pnl
        if bal > peak: peak = bal
        dd = peak - bal
        if dd > max_dd: max_dd = dd
        
        trades.append({
            'time': str(times[i]),
            'type': sig,
            'entry': c0,
            'win': win,
            'pnl': pnl,
            'balance': bal,
            'duration_bars': exit_bar - i
        })
        act = exit_bar
        
    nt = len(trades)
    nw = sum(1 for t in trades if t['win'])
    nl = nt - nw
    wr = (nw / nt * 100) if nt > 0 else 0
    w_rat = (nw / nl) if nl > 0 else 99.0
    tot_win = sum(t['pnl'] for t in trades if t['win'])
    tot_loss = abs(sum(t['pnl'] for t in trades if not t['win']))
    pf = (tot_win / tot_loss) if tot_loss > 0 else 99.0
    net_pnl = bal - 500.0
    
    return {
        'total_trades': nt, 'wins': nw, 'losses': nl, 'win_rate': wr,
        'win_loss_ratio': w_rat, 'profit_factor': pf, 'net_pnl': net_pnl,
        'max_drawdown': max_dd, 'final_balance': bal, 'trades': trades
    }

# Jalankan 3 Sistem
res_skripsi_65 = run_simulation(probs_65, is_dual=False)
res_skripsi_73 = run_simulation(probs_73, is_dual=False)
res_pro_dual   = run_simulation(probs_73, probs_65, is_dual=True)

print(f"\nTABEL KOMPARASI GAIN FINANSIAL (PERIODE 21 - 30 OKTOBER 2026 / 1 MINGGU FORWARD TEST):")
print("-" * 120)
print(f"{'Sistem & Arsitektur Model':<35} | {'Trades':<7} | {'Win / Loss':<10} | {'Win Rate':<9} | {'W/L Ratio':<10} | {'Profit Factor':<13} | {'Net PnL (0.01)':<15} | {'Saldo Akhir':<13} | {'Max DD'}")
print("-" * 120)

print(f"{'1. DATA HISTORIS RIIL (Model Lama)':<35} | {summary_old['total_trades']:<7} | {summary_old['wins']}/{summary_old['losses']:<8} | {summary_old['win_rate']:<8.1f}% | {summary_old['wins']/summary_old['losses']:<9.2f}x | {summary_old['profit_factor']:<13.2f} | +${summary_old['net_pnl']:<14.2f} | ${500.0+summary_old['net_pnl']:<12.2f} | ${summary_old['max_dd']:.2f}")

print(f"{'2. SISTEM SKRIPSI (Model 65F Baru)':<35} | {res_skripsi_65['total_trades']:<7} | {res_skripsi_65['wins']}/{res_skripsi_65['losses']:<8} | {res_skripsi_65['win_rate']:<8.1f}% | {res_skripsi_65['win_loss_ratio']:<9.2f}x | {res_skripsi_65['profit_factor']:<13.2f} | +${res_skripsi_65['net_pnl']:<14.2f} | ${res_skripsi_65['final_balance']:<12.2f} | ${res_skripsi_65['max_drawdown']:.2f}")

print(f"{'3. SISTEM SKRIPSI (Model 73F Monolitik)':<35} | {res_skripsi_73['total_trades']:<7} | {res_skripsi_73['wins']}/{res_skripsi_73['losses']:<8} | {res_skripsi_73['win_rate']:<8.1f}% | {res_skripsi_73['win_loss_ratio']:<9.2f}x | {res_skripsi_73['profit_factor']:<13.2f} | +${res_skripsi_73['net_pnl']:<14.2f} | ${res_skripsi_73['final_balance']:<12.2f} | ${res_skripsi_73['max_drawdown']:.2f}")

print(f"{'4. SISTEM PRO (Dual-Consensus 73+65)':<35} | {res_pro_dual['total_trades']:<7} | {res_pro_dual['wins']}/{res_pro_dual['losses']:<8} | {res_pro_dual['win_rate']:<8.1f}% | {res_pro_dual['win_loss_ratio']:<9.2f}x | {res_pro_dual['profit_factor']:<13.2f} | +${res_pro_dual['net_pnl']:<14.2f} | ${res_pro_dual['final_balance']:<12.2f} | ${res_pro_dual['max_drawdown']:.2f}")
print("-" * 120)

# Simpan hasil komparasi ke JSON scratch
out_json = {
    "old_historical": summary_old,
    "skripsi_65f": res_skripsi_65,
    "skripsi_73f": res_skripsi_73,
    "pro_dual": res_pro_dual,
    "forensic_details": forensic_results
}
out_path = os.path.join(BASE_DIR, "scratch", "replay_gain_comparison_results.json")
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(out_json, f, indent=2, default=str)
print(f"\nHasil komparasi tersimpan di: {out_path}")
