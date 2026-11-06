"""
========================================================================================
BENCHMARK APPLE-TO-APPLE: PRO 89F (SAAT INI) VS PRO 95F MULTI-SCALE PATTERN-AWARE
Sesuai Dokumen: STANDAR_DAN_PROTOKOL_BENCHMARK_APPLE_TO_APPLE.md
Pengujian pada Dataset OOS 5.000 Candle M15 (~52 Hari Bursa / Modal $500 / Friksi $0.35)
========================================================================================
"""

import os, sys, time, warnings, joblib
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.append(BASE_DIR)
sys.path.append(os.path.join(BASE_DIR, "scratch"))

print("="*120)
print("🚀 BENCHMARK APPLE-TO-APPLE: PRO 89F VS PRO MULTI-SCALE PATTERN (OOS 5.000 CANDLE)")
print("="*120)

from test_pro_pattern_augmented import df, df_test, FEATS_77, evaluate_skripsi
from test_pro_77_balanced_retrained import evaluate_pro_balanced_unstrangled

# 1. 12 Fitur Pola Inti (Versi 89F yang sedang berjalan)
CORE_PATTERN_FEATS = [
    'Slope_Upper_Channel', 'Slope_Lower_Channel', 'Channel_Convergence',
    'Slanted_Channel_Pos', 'Dist_Slanted_Support', 'Dist_Slanted_Resistance',
    'Double_Top_Delta', 'Double_Bottom_Delta',
    'Is_Rising_Wedge', 'Is_Falling_Wedge', 'Is_Ascending_Channel', 'Is_Descending_Channel'
]
FEATS_89 = FEATS_77 + CORE_PATTERN_FEATS

# 2. Fungsi Ekstraksi Multi-Scale Pattern (Micro 30-bar + Macro 100-bar + Liquidity Sweep Wick Rejection)
def extract_multiscale_features(df_in):
    df_p = df_in.copy()
    highs = df_p['high'].values
    lows  = df_p['low'].values
    closes = df_p['close'].values
    n = len(df_p)

    # A. Micro Channel (30 Bar / 7.5 Jam)
    lookback_micro = 30
    x_mic = np.arange(lookback_micro)
    x_mean_mic = x_mic.mean()
    x_var_mic = ((x_mic - x_mean_mic)**2).sum()
    w_mic = (x_mic - x_mean_mic) / x_var_mic

    s_high_mic = pd.Series(highs, index=df_p.index).rolling(lookback_micro).apply(lambda y: np.dot(y, w_mic), raw=True).fillna(0).values
    s_low_mic  = pd.Series(lows, index=df_p.index).rolling(lookback_micro).apply(lambda y: np.dot(y, w_mic), raw=True).fillna(0).values
    m_high_mic = pd.Series(highs, index=df_p.index).rolling(lookback_micro).mean().fillna(0).values
    m_low_mic  = pd.Series(lows, index=df_p.index).rolling(lookback_micro).mean().fillna(0).values
    int_high_mic = m_high_mic - s_high_mic * x_mean_mic
    int_low_mic  = m_low_mic - s_low_mic * x_mean_mic
    curr_x_mic = lookback_micro - 1
    dyn_res_mic = s_high_mic * curr_x_mic + int_high_mic
    dyn_sup_mic = s_low_mic * curr_x_mic + int_low_mic

    df_p['Slope_Upper_Channel']   = s_high_mic / (closes + 1e-6)
    df_p['Slope_Lower_Channel']   = s_low_mic / (closes + 1e-6)
    df_p['Channel_Convergence']   = (s_low_mic - s_high_mic) / (closes + 1e-6) * 1000.0
    df_p['Slanted_Channel_Pos']   = np.clip((closes - dyn_sup_mic) / (dyn_res_mic - dyn_sup_mic + 1e-6), -0.5, 1.5)
    df_p['Dist_Slanted_Support']  = (closes - dyn_sup_mic) / (closes + 1e-6)
    df_p['Dist_Slanted_Resistance'] = (dyn_res_mic - closes) / (closes + 1e-6)

    sh_n = s_high_mic; sl_n = s_low_mic
    df_p['Is_Ascending_Channel']  = ((sh_n > 0.05) & (sl_n > 0.05) & (np.abs(sh_n - sl_n) <= 0.15)).astype(int)
    df_p['Is_Descending_Channel'] = ((sh_n < -0.05) & (sl_n < -0.05) & (np.abs(sh_n - sl_n) <= 0.15)).astype(int)
    df_p['Is_Rising_Wedge']       = ((sh_n > 0.05) & (sl_n > 0.05) & (sl_n > sh_n + 0.08)).astype(int)
    df_p['Is_Falling_Wedge']      = ((sh_n < -0.05) & (sl_n < -0.05) & (sh_n > sl_n + 0.08)).astype(int)

    atr = df_p['ATR_14'].values if 'ATR_14' in df_p.columns else (df_p['high'] - df_p['low']).rolling(14).mean().values + 1e-6
    sh_recent = pd.Series(highs, index=df_p.index).shift(1).rolling(10).max()
    sh_prior  = pd.Series(highs, index=df_p.index).shift(11).rolling(10).max()
    df_p['Double_Top_Delta'] = (sh_recent - sh_prior).abs() / (pd.Series(atr, index=df_p.index) + 1e-6)

    sl_recent = pd.Series(lows, index=df_p.index).shift(1).rolling(10).min()
    sl_prior  = pd.Series(lows, index=df_p.index).shift(11).rolling(10).min()
    df_p['Double_Bottom_Delta'] = (sl_recent - sl_prior).abs() / (pd.Series(atr, index=df_p.index) + 1e-6)

    # B. Macro Channel (100 Bar / 25 Jam)
    lookback_macro = 100
    x_mac = np.arange(lookback_macro)
    x_mean_mac = x_mac.mean()
    x_var_mac = ((x_mac - x_mean_mac)**2).sum()
    w_mac = (x_mac - x_mean_mac) / x_var_mac

    s_high_mac = pd.Series(highs, index=df_p.index).rolling(lookback_macro).apply(lambda y: np.dot(y, w_mac), raw=True).fillna(0).values
    s_low_mac  = pd.Series(lows, index=df_p.index).rolling(lookback_macro).apply(lambda y: np.dot(y, w_mac), raw=True).fillna(0).values
    m_high_mac = pd.Series(highs, index=df_p.index).rolling(lookback_macro).mean().fillna(0).values
    m_low_mac  = pd.Series(lows, index=df_p.index).rolling(lookback_macro).mean().fillna(0).values
    int_high_mac = m_high_mac - s_high_mac * x_mean_mac
    int_low_mac  = m_low_mac - s_low_mac * x_mean_mac
    curr_x_mac = lookback_macro - 1
    dyn_res_mac = s_high_mac * curr_x_mac + int_high_mac
    dyn_sup_mac = s_low_mac * curr_x_mac + int_low_mac

    df_p['Macro_Slope_Upper'] = s_high_mac / (closes + 1e-6)
    df_p['Macro_Slope_Lower'] = s_low_mac / (closes + 1e-6)
    df_p['Macro_Channel_Pos'] = np.clip((closes - dyn_sup_mac) / (dyn_res_mac - dyn_sup_mac + 1e-6), -0.5, 1.5)
    df_p['Macro_Is_Ascending_Channel'] = ((s_high_mac > 0.05) & (s_low_mac > 0.05) & (np.abs(s_high_mac - s_low_mac) <= 0.15)).astype(int)

    # C. Sumbu Rejection / Liquidity Sweep Guard di Batas Kanal Miring
    lw = df_p['Lower_Wick_Ratio']
    uw = df_p['Upper_Wick_Ratio']
    df_p['Slanted_Support_Rejection'] = (lw ** 2) / (np.maximum(0.0, df_p['Slanted_Channel_Pos']) + 0.05)
    df_p['Slanted_Resist_Rejection']  = (uw ** 2) / (np.maximum(0.0, 1.0 - df_p['Slanted_Channel_Pos']) + 0.05)

    return df_p

MULTISCALE_NEW_FEATS = [
    'Macro_Slope_Upper', 'Macro_Slope_Lower', 'Macro_Channel_Pos',
    'Macro_Is_Ascending_Channel', 'Slanted_Support_Rejection', 'Slanted_Resist_Rejection'
]

FEATS_95 = FEATS_89 + MULTISCALE_NEW_FEATS

print(f"📊 Menyiapkan Fitur: 89F (Model Saat Ini) vs 95F (+6 Fitur Multi-Scale Macro & Rejection)")
df_multi = extract_multiscale_features(df)
df_test_multi = df_multi.tail(5000).copy()
train_df_multi = df_multi.iloc[:-5000].copy()

# Target Triple-Barrier
closes_arr = train_df_multi['close'].values; highs_arr = train_df_multi['high'].values; lows_arr = train_df_multi['low'].values
n_tr = len(train_df_multi)
tb_targets = np.full(n_tr, np.nan)
for idx in range(n_tr - 25):
    p0 = closes_arr[idx]
    up_bar = p0 + 8.50; dn_bar = p0 - 6.50
    outcome = 0
    for f in range(1, 26):
        h_f = highs_arr[idx + f]; l_f = lows_arr[idx + f]
        if h_f >= up_bar: outcome = 1; break
        elif l_f <= dn_bar: outcome = 0; break
    tb_targets[idx] = outcome

valid_mask = ~np.isnan(tb_targets)

# 1. Latih Model PRO 89F (Baseline Sekarang)
print("\n🤖 [1/2] Melatih Model 89F Pattern-Aware (Yang Sedang Aktif di MT5)...")
m_89 = LGBMClassifier(
    n_estimators=450, learning_rate=0.02, num_leaves=35,
    subsample=0.85, subsample_freq=1, colsample_bytree=0.85,
    class_weight='balanced', random_state=42, verbose=-1
).fit(train_df_multi[FEATS_89].values[valid_mask], tb_targets[valid_mask])

# 2. Latih Model PRO 95F Multi-Scale Pattern
print("🤖 [2/2] Melatih Model 95F Multi-Scale Pattern-Aware (Dengan Kanal Makro 100-Bar & Rejection Guard)...")
m_95 = LGBMClassifier(
    n_estimators=450, learning_rate=0.02, num_leaves=35,
    subsample=0.85, subsample_freq=1, colsample_bytree=0.85,
    class_weight='balanced', random_state=42, verbose=-1
).fit(train_df_multi[FEATS_95].values[valid_mask], tb_targets[valid_mask])

# Prediksi OOS
p_89 = m_89.predict_proba(df_test_multi[FEATS_89].values)
p_95 = m_95.predict_proba(df_test_multi[FEATS_95].values)

# Evaluasi OOS Lingkungan A (5-Bar Cut-off)
r_89_5b = evaluate_skripsi(p_89, "1. PRO 89F (Model Saat Ini - 5 Bar)", friction=0.35)
r_95_5b = evaluate_skripsi(p_95, "2. PRO 95F Multi-Scale (Model Baru - 5 Bar)", friction=0.35)

# Evaluasi OOS Lingkungan B (Unstrangled Runner)
r_89_unstr = evaluate_pro_balanced_unstrangled(p_89, "1. PRO 89F (Model Saat Ini - Unstrangled)", friction=0.35)
r_95_unstr = evaluate_pro_balanced_unstrangled(p_95, "2. PRO 95F Multi-Scale (Model Baru - Unstrangled)", friction=0.35)

print("\n" + "="*135)
print("🏆 HASIL BENCHMARK RESMI APPLE-TO-APPLE (OOS 5.000 CANDLE / ~52 HARI BURSA)")
print("="*135)
print("📌 LINGKUNGAN A: 5-BAR CUT-OFF (TUTUP PAKSA MENIT KE-75 / AKADEMIS S1):")
for r in [r_89_5b, r_95_5b]:
    print(f" {r['name']:<50} | PnL: ${r['pnl']:>8.2f} ({r['roc']:>6.1f}%) | Tr: {r['trades']:>4} | WR: {r['wr']:>5.1f}% | PF: {r['pf']:>4.2f} | MaxDD: ${r['max_dd']:>6.2f} | BUY: {r['buy_pct']}% / SELL: {r['sel_pct']}%")

print("\n📌 LINGKUNGAN B: UNSTRANGLED SWING RUNNER (STANDAR PENUH KOMERSIAL PRO):")
for r in [r_89_unstr, r_95_unstr]:
    print(f" {r['name']:<50} | PnL: ${r['pnl']:>8.2f} ({r['roc']:>6.1f}%) | Tr: {r['trades']:>4} | WR: {r['wr']:>5.1f}% | PF: {r['pf']:>4.2f} | MaxDD: ${r['max_dd']:>6.2f} | BUY: {r['buy_pct']}% / SELL: {r['sel_pct']}%")
print("="*135)

# Periksa Feature Importance Fitur Baru
imp_95 = m_95.feature_importances_
df_imp_95 = pd.DataFrame({'feature': FEATS_95, 'importance': imp_95}).sort_values('importance', ascending=False)
print("\n🔍 PERINGKAT BOBOT FITUR MULTI-SCALE PADA MODEL 95F:")
for feat in MULTISCALE_NEW_FEATS:
    rank = int(df_imp_95.index.get_loc(df_imp_95[df_imp_95['feature'] == feat].index[0])) + 1
    val = int(df_imp_95[df_imp_95['feature'] == feat]['importance'].values[0])
    print(f" • {feat:<30} | Rank: #{rank:>2} dari {len(FEATS_95)} fitur | Bobot Pohon: {val}")

# Uji Simulasi Kasus Lilin 20:30 WIB Hari Ini:
print("\n" + "="*120)
print("🧪 UJI VALIDASI EMPIRIS PADA KASUS LILIN 20:30 WIB HARI INI (XAUUSD $4160):")
print("="*120)

import MetaTrader5 as mt5
if mt5.initialize(r'C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe'):
    rates_m15 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_M15, 0, 350)
    rates_h1 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H1, 0, 600)
    rates_h4 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H4, 0, 600)
    rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 600)
    
    from Eksekusi_Otomatis_Trading_Bot_M15_PRO import extract_77_features
    df_m = pd.DataFrame(rates_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
    df_1 = pd.DataFrame(rates_h1) if rates_h1 is not None else None
    if df_1 is not None: df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
    df_4 = pd.DataFrame(rates_h4) if rates_h4 is not None else None
    if df_4 is not None: df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
    df_x = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
    if df_x is not None: df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)
    
    df_base = extract_77_features(df_m, df_1, df_4, df_x)
    df_m_feat = extract_multiscale_features(df_base)
    
    # Cari lilin 13:15 UTC (20:15-20:30 WIB)
    target_idx = None
    for i in range(len(df_m_feat)):
        if str(df_m_feat.index[i]) == '2026-10-16 13:15:00':
            target_idx = i
            break
            
    if target_idx is not None:
        row_target = df_m_feat.iloc[target_idx:target_idx+1]
        p89_case = m_89.predict_proba(row_target[FEATS_89])[0]
        p95_case = m_95.predict_proba(row_target[FEATS_95])[0]
        
        print(f"Data Lilin 20:15 - 20:30 WIB (Close ${row_target['close'].values[0]:.2f}):")
        print(f" • Micro Channel (30 bar) : Slope Low = {row_target['Slope_Lower_Channel'].values[0]*1e4:.2f} | Pos = {row_target['Slanted_Channel_Pos'].values[0]:.2f}")
        print(f" • Macro Channel (100 bar): Slope Low = {row_target['Macro_Slope_Lower'].values[0]*1e4:.2f} | Pos = {row_target['Macro_Channel_Pos'].values[0]:.2f}")
        print(f" • Lower Wick Ratio       : {row_target['Lower_Wick_Ratio'].values[0]:.2f}")
        print(f" • Slanted Support Reject : {row_target['Slanted_Support_Rejection'].values[0]:.2f}")
        print("-" * 80)
        print(f"👉 Prediksi Model 89F (Lama) : Buy = {p89_case[1]*100:.1f}% | Sell = {p89_case[0]*100:.1f}%")
        print(f"👉 Prediksi Model 95F (Baru) : Buy = {p95_case[1]*100:.1f}% | Sell = {p95_case[0]*100:.1f}%")
    mt5.shutdown()
