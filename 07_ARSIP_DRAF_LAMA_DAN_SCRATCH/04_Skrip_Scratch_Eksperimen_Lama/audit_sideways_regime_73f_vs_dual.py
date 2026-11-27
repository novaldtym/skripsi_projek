import os
import sys
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import json
import warnings
warnings.filterwarnings('ignore')

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, os.path.join(BASE_DIR, "scratch"))
from test_master_feature_refinement import extract_master_features

print("="*120)
print("🔍 AUDIT EMPIRIS RESMI: PENGUJIAN MODEL 73F MONOLITIK VS DUAL CONSENSUS PADA PASAR SIDEWAYS (CHOPPY / RANGING)")
print("MEMERIKSA: APAKAH 73F MONO HANCUR DI PASAR SIDEWAYS? APAKAH PERLU DUAL CONSENSUS? DAN BAGAIMANA HASIL SISTEM ADAPTIF?")
print("="*120)

# 1. Ambil 25.000 lilin MT5
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
mt5.initialize(path=MT5_PATH)
symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
n_candles = 25000
r_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, n_candles)
try: r_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, n_candles)
except: r_dxy = None
mt5.shutdown()

df = pd.DataFrame(r_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_dxy = pd.DataFrame(r_dxy) if r_dxy is not None else None
if df_dxy is not None:
    df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

df_feat, f65, f73 = extract_master_features(df, df_dxy=df_dxy)
test_len = 5000; BUFFER = 32; train_n = len(df_feat) - test_len - BUFFER

train_df = df_feat.iloc[:train_n].copy()
test_df  = df_feat.iloc[-test_len:].copy()

c_tr = train_df['close'].values; h_tr = train_df['high'].values; l_tr = train_df['low'].values
TP = 8.50; SL = 6.50; HORIZON = 24; BASE_FRICTION = 0.35

y_tr = np.zeros(train_n, dtype=int)
for i in range(train_n - HORIZON):
    c0 = c_tr[i]; b_hit = 0; s_hit = 0
    for s in range(1, HORIZON + 1):
        if l_tr[i + s] <= c0 - SL: b_hit = -1; break
        if h_tr[i + s] >= c0 + TP: b_hit = 1; break
    for s in range(1, HORIZON + 1):
        if h_tr[i + s] >= c0 + SL: s_hit = -1; break
        if l_tr[i + s] <= c0 - TP: s_hit = 1; break
    if b_hit == 1 and s_hit != 1: y_tr[i] = 1
    elif s_hit == 1 and b_hit != 1: y_tr[i] = 2

w_tr = np.ones(train_n)
w_tr[(y_tr == 1) & (train_df['Bull_Ribbon_M15'].values == 1)] = 1.4
w_tr[(y_tr == 2) & (train_df['Bear_Ribbon_M15'].values == 1)] = 1.4

print("\n[INIT] Melatih Model 73F dan 65F...")
clf_73 = LGBMClassifier(n_estimators=600, learning_rate=0.02, num_leaves=35, max_depth=6, min_child_samples=40,
                        subsample=0.85, subsample_freq=1, colsample_bytree=0.68, reg_alpha=2.2, reg_lambda=7.0,
                        random_state=42, verbose=-1, n_jobs=-1)
clf_73.fit(train_df[f73], y_tr, sample_weight=w_tr)

clf_65 = LGBMClassifier(n_estimators=550, learning_rate=0.02, num_leaves=32, max_depth=6, min_child_samples=42,
                        subsample=0.85, subsample_freq=1, colsample_bytree=0.68, reg_alpha=2.2, reg_lambda=7.0,
                        random_state=42, verbose=-1, n_jobs=-1)
clf_65.fit(train_df[f65], y_tr, sample_weight=w_tr)

p73_oos = clf_73.predict_proba(test_df[f73])
p65_oos = clf_65.predict_proba(test_df[f65])

# Definisi Jam Toksik & Moderat
TOXIC_HOURS = [6, 9, 10, 13, 16, 19, 20, 21, 22]
MODERATE_HOURS = [8, 14, 17, 18]
TH_BASE = 54.5

def simulate_regime(mode="mono_73", filter_regime="all", adx_threshold=20.0):
    c = test_df['close'].values; h = test_df['high'].values; l = test_df['low'].values
    hours = test_df.index.hour.values
    adx_vals = test_df['ADX_14'].values
    n = len(c)
    act = -1; trades = []; bal = 500.0; peak = 500.0; max_dd = 0.0

    for i in range(n - HORIZON):
        if i <= act: continue
        
        is_sideways = (adx_vals[i] < adx_threshold)
        
        # Saring bar berdasarkan rezim
        if filter_regime == "sideways_only" and not is_sideways: continue
        if filter_regime == "trending_only" and is_sideways: continue
        
        hr = hours[i]
        extra = 12.0 if hr in TOXIC_HOURS else (4.0 if hr in MODERATE_HOURS else 0.0)
        eff_th = TH_BASE + extra
        
        sig = None
        pm73 = p73_oos[i]
        pm65 = p65_oos[i]
        
        sig73 = 'BUY' if (pm73[1]*100 >= eff_th and pm73[1] > pm73[2] and pm73[1] > pm73[0]) else ('SELL' if (pm73[2]*100 >= eff_th and pm73[2] > pm73[1] and pm73[2] > pm73[0]) else None)
        sig65 = 'BUY' if (pm65[1]*100 >= eff_th and pm65[1] > pm65[2] and pm65[1] > pm65[0]) else ('SELL' if (pm65[2]*100 >= eff_th and pm65[2] > pm65[1] and pm65[2] > pm65[0]) else None)
        
        if mode == "mono_73":
            sig = sig73
        elif mode == "mono_65":
            sig = sig65
        elif mode == "dual_consensus":
            if sig73 == sig65 and sig73 is not None:
                sig = sig73
        elif mode == "adaptive_win_win":
            # Ide Peneliti: Saat Trending (ADX >= 20) -> pakai Mono 73F (panen cuan).
            # Saat Sideways (ADX < 20) -> pakai Dual Consensus (proteksi ganda).
            if not is_sideways:
                sig = sig73
            else:
                if sig73 == sig65 and sig73 is not None:
                    sig = sig73

        if not sig: continue

        c0 = c[i]; win = False; exit_bar = i + HORIZON
        for s in range(1, HORIZON + 1):
            if sig == 'BUY':
                if l[i + s] <= c0 - SL: win = False; exit_bar = i + s; break
                if h[i + s] >= c0 + TP: win = True; exit_bar = i + s; break
            else:
                if h[i + s] >= c0 + SL: win = False; exit_bar = i + s; break
                if l[i + s] <= c0 - TP: win = True; exit_bar = i + s; break

        pnl = (TP - BASE_FRICTION) if win else (-SL - BASE_FRICTION)
        bal += pnl; peak = max(peak, bal); max_dd = max(max_dd, peak - bal)
        trades.append({'win': win, 'pnl': pnl, 'type': sig, 'is_sideways': is_sideways})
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
        'max_drawdown': max_dd
    }

# ==============================================================================
# HASIL UJI 1: EVALUASI MURNI PADA KONDISI PASAR SIDEWAYS (ADX < 20 / CHOPPY MARKET)
# ==============================================================================
print("\n" + "="*120)
print("BAGIAN 1: HASIL EVALUASI MURNI DI PASAR SIDEWAYS (ADX < 20 - TIDAK ADA TREN)")
print("="*120)
print(f"{'Arsitektur Model':<35} | {'Trades':<8} | {'Win / Loss':<10} | {'Win Rate':<10} | {'W/L Ratio':<10} | {'Profit Factor':<13} | {'Net PnL (0.01)':<15} | {'Max DD'}")
print("-" * 120)

for m_key, m_name in [("mono_73", "1. Monolitik 73F (Single Model)"),
                      ("mono_65", "2. Monolitik 65F (Single Model)"),
                      ("dual_consensus", "3. Dual Consensus PRO (73F + 65F)")]:
    res_side = simulate_regime(mode=m_key, filter_regime="sideways_only", adx_threshold=20.0)
    print(f"{m_name:<35} | {res_side['total_trades']:<8} | {res_side['wins']}/{res_side['losses']:<8} | {res_side['win_rate']:<9.1f}% | {res_side['win_loss_ratio']:<9.2f}x | {res_side['profit_factor']:<13.2f} | +${res_side['net_pnl']:<13.2f} USD | ${res_side['max_drawdown']:.2f}")

# ==============================================================================
# HASIL UJI 2: EVALUASI MURNI PADA KONDISI PASAR TRENDING (ADX >= 20)
# ==============================================================================
print("\n" + "="*120)
print("BAGIAN 2: HASIL EVALUASI MURNI DI PASAR TRENDING (ADX >= 20 - TREN KUAT)")
print("="*120)
print(f"{'Arsitektur Model':<35} | {'Trades':<8} | {'Win / Loss':<10} | {'Win Rate':<10} | {'W/L Ratio':<10} | {'Profit Factor':<13} | {'Net PnL (0.01)':<15} | {'Max DD'}")
print("-" * 120)

for m_key, m_name in [("mono_73", "1. Monolitik 73F (Single Model)"),
                      ("mono_65", "2. Monolitik 65F (Single Model)"),
                      ("dual_consensus", "3. Dual Consensus PRO (73F + 65F)")]:
    res_trend = simulate_regime(mode=m_key, filter_regime="trending_only", adx_threshold=20.0)
    print(f"{m_name:<35} | {res_trend['total_trades']:<8} | {res_trend['wins']}/{res_trend['losses']:<8} | {res_trend['win_rate']:<9.1f}% | {res_trend['win_loss_ratio']:<9.2f}x | {res_trend['profit_factor']:<13.2f} | +${res_trend['net_pnl']:<13.2f} USD | ${res_trend['max_drawdown']:.2f}")

# ==============================================================================
# HASIL UJI 3: KESELURUHAN PASAR (5.000 BAR OOS) - DENGAN SISTEM ADAPTIF WIN-WIN SOLUTION!
# ==============================================================================
print("\n" + "="*120)
print("BAGIAN 3: EVALUASI KESELURUHAN 5.000 LILIN MT5 OOS (MEMBANDINGKAN SEMUA DENGAN SISTEM ADAPTIF)")
print("="*120)
print(f"{'Strategi Eksekusi':<40} | {'Trades':<8} | {'Win / Loss':<10} | {'Win Rate':<10} | {'W/L Ratio':<10} | {'Profit Factor':<13} | {'Net PnL (0.01)':<15} | {'Max DD'}")
print("-" * 120)

for m_key, m_name in [("mono_65", "1. Skripsi 65F Baseline"),
                      ("mono_73", "2. Skripsi 73F Monolitik Tunggal"),
                      ("dual_consensus", "3. PRO Dual Consensus Statis"),
                      ("adaptive_win_win", "4. PRO ADAPTIF (Trending 73F, Sideways Dual)")]:
    res_all = simulate_regime(mode=m_key, filter_regime="all")
    print(f"{m_name:<40} | {res_all['total_trades']:<8} | {res_all['wins']}/{res_all['losses']:<8} | {res_all['win_rate']:<9.1f}% | {res_all['win_loss_ratio']:<9.2f}x | {res_all['profit_factor']:<13.2f} | +${res_all['net_pnl']:<13.2f} USD | ${res_all['max_drawdown']:.2f}")

print("="*120)
