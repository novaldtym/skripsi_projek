"""
========================================================================================
PENGUJIAN & BENCHMARK APPLE-TO-APPLE: MODEL PRO PATTERN-AUGMENTED (CHART PATTERN AWARE)
Sesuai Dokumen: STANDAR_DAN_PROTOKOL_BENCHMARK_APPLE_TO_APPLE.md
Membandingkan:
1. Skripsi 65F Balanced Retrained (Benchmark S1)
2. PRO 77F Balanced (Model yang saat ini berjalan di live MT5)
3. PRO 96F Pattern-Augmented Balanced (Model Baru: 77 Fitur + 19 Fitur Pola Geometris Pasar)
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

print("="*115)
print("🚀 MEMULAI PENGUJIAN APPLE-TO-APPLE: PRO 77F VS PRO 96F PATTERN-AUGMENTED (FULL 20.000 CANDLE)")
print("="*115)

from audit_investigasi_lengkap_pro54_vs_skripsi65 import df, df_test, FEATS_77, FEATS_65, evaluate_skripsi

# FUNGSI EKSTRAKSI 19 FITUR POLA PASAR GEOMETRIS (CHART PATTERN FEATURES)
def extract_chart_pattern_features(df_in):
    df_p = df_in.copy()
    highs = df_p['high'].values
    lows = df_p['low'].values
    closes = df_p['close'].values
    atr = df_p['ATR_14'].values if 'ATR_14' in df_p.columns else (df_p['high'] - df_p['low']).rolling(14).mean().values + 1e-6
    n = len(df_p)

    # 1. Regresi Linier Bergulir 30 Bar (Batas Garis Miring Atas & Bawah)
    lookback = 30
    x = np.arange(lookback)
    x_mean = x.mean()
    x_var = ((x - x_mean)**2).sum()
    w = (x - x_mean) / x_var

    s_high = pd.Series(highs, index=df_p.index).rolling(lookback).apply(lambda y: np.dot(y, w), raw=True).fillna(0).values
    s_low  = pd.Series(lows, index=df_p.index).rolling(lookback).apply(lambda y: np.dot(y, w), raw=True).fillna(0).values

    mean_high = pd.Series(highs, index=df_p.index).rolling(lookback).mean().fillna(0).values
    mean_low  = pd.Series(lows, index=df_p.index).rolling(lookback).mean().fillna(0).values
    int_high = mean_high - s_high * x_mean
    int_low  = mean_low - s_low * x_mean

    curr_x = lookback - 1
    dyn_res = s_high * curr_x + int_high
    dyn_sup = s_low * curr_x + int_low

    # Fitur 1-6: Metrik Garis Miring Dinamis
    df_p['Slope_Upper_Channel']   = s_high / (closes + 1e-6)
    df_p['Slope_Lower_Channel']   = s_low / (closes + 1e-6)
    df_p['Channel_Convergence']   = (s_low - s_high) / (closes + 1e-6) * 1000.0
    
    # Bounded 0.0 to 1.0 (Lantai Miring vs Atap Miring)
    df_p['Slanted_Channel_Pos']   = np.clip((closes - dyn_sup) / (dyn_res - dyn_sup + 1e-6), -0.5, 1.5)
    df_p['Dist_Slanted_Support']  = (closes - dyn_sup) / (closes + 1e-6)
    df_p['Dist_Slanted_Resistance'] = (dyn_res - closes) / (closes + 1e-6)

    # Fitur 7-13: Pola Geometris Kanal & Wedge
    # Threshold kemiringan: ~0.08 $/bar pada Gold
    sh_norm = s_high; sl_norm = s_low
    is_up_ch = (sh_norm > 0.05) & (sl_norm > 0.05) & (np.abs(sh_norm - sl_norm) <= 0.15)
    is_dn_ch = (sh_norm < -0.05) & (sl_norm < -0.05) & (np.abs(sh_norm - sl_norm) <= 0.15)
    is_rw    = (sh_norm > 0.05) & (sl_norm > 0.05) & (sl_norm > sh_norm + 0.08) # Rising Wedge
    is_fw    = (sh_norm < -0.05) & (sl_norm < -0.05) & (sh_norm > sl_norm + 0.08) # Falling Wedge
    is_sym_t = (sh_norm < -0.05) & (sl_norm > 0.05)                             # Symmetrical Triangle
    is_asc_t = (np.abs(sh_norm) <= 0.05) & (sl_norm > 0.08)                     # Ascending Triangle
    is_dsc_t = (sh_norm < -0.08) & (np.abs(sl_norm) <= 0.05)                    # Descending Triangle

    df_p['Is_Ascending_Channel']   = is_up_ch.astype(int)
    df_p['Is_Descending_Channel']  = is_dn_ch.astype(int)
    df_p['Is_Rising_Wedge']        = is_rw.astype(int)
    df_p['Is_Falling_Wedge']       = is_fw.astype(int)
    df_p['Is_Symmetrical_Triangle']= is_sym_t.astype(int)
    df_p['Is_Ascending_Triangle']  = is_asc_t.astype(int)
    df_p['Is_Descending_Triangle'] = is_dsc_t.astype(int)

    # Fitur 14-15: Double Top & Double Bottom Proximity
    # Perbandingan swing high/low lokal periode 10 vs periode 10 sebelumnya
    sh_recent = pd.Series(highs, index=df_p.index).shift(1).rolling(10).max()
    sh_prior  = pd.Series(highs, index=df_p.index).shift(11).rolling(10).max()
    df_p['Double_Top_Delta'] = (sh_recent - sh_prior).abs() / (pd.Series(atr, index=df_p.index) + 1e-6)

    sl_recent = pd.Series(lows, index=df_p.index).shift(1).rolling(10).min()
    sl_prior  = pd.Series(lows, index=df_p.index).shift(11).rolling(10).min()
    df_p['Double_Bottom_Delta'] = (sl_recent - sl_prior).abs() / (pd.Series(atr, index=df_p.index) + 1e-6)

    # Fitur 16-17: Head and Shoulders (Bearish) & Inverse Head and Shoulders (Bullish)
    # Peak 1 (Shift 20..15), Head (Shift 14..8), Peak 3 (Shift 7..1)
    p_left  = pd.Series(highs, index=df_p.index).shift(15).rolling(8).max()
    p_head  = pd.Series(highs, index=df_p.index).shift(7).rolling(8).max()
    p_right = pd.Series(highs, index=df_p.index).shift(1).rolling(7).max()
    is_hs   = (p_head > p_left + 0.5 * atr) & (p_head > p_right + 0.5 * atr) & ((p_left - p_right).abs() < 1.0 * atr)
    df_p['Head_Shoulders_Bear'] = is_hs.fillna(False).astype(int)

    v_left  = pd.Series(lows, index=df_p.index).shift(15).rolling(8).min()
    v_head  = pd.Series(lows, index=df_p.index).shift(7).rolling(8).min()
    v_right = pd.Series(lows, index=df_p.index).shift(1).rolling(7).min()
    is_ihs  = (v_head < v_left - 0.5 * atr) & (v_head < v_right - 0.5 * atr) & ((v_left - v_right).abs() < 1.0 * atr)
    df_p['Inverse_HS_Bull'] = is_ihs.fillna(False).astype(int)

    # Fitur 18-19: Bull Flag & Bear Flag (Tiang Impuls + Saluran Konsolidasi Melawan Tren)
    ret_8 = pd.Series(closes, index=df_p.index).pct_change(8).fillna(0)
    df_p['Bull_Flag'] = ((ret_8 > 0.006) & is_dn_ch).astype(int)
    df_p['Bear_Flag'] = ((ret_8 < -0.006) & is_up_ch).astype(int)

    return df_p

PATTERN_FEATS = [
    'Slope_Upper_Channel', 'Slope_Lower_Channel', 'Channel_Convergence',
    'Slanted_Channel_Pos', 'Dist_Slanted_Support', 'Dist_Slanted_Resistance',
    'Is_Ascending_Channel', 'Is_Descending_Channel',
    'Is_Rising_Wedge', 'Is_Falling_Wedge',
    'Is_Symmetrical_Triangle', 'Is_Ascending_Triangle', 'Is_Descending_Triangle',
    'Double_Top_Delta', 'Double_Bottom_Delta',
    'Head_Shoulders_Bear', 'Inverse_HS_Bull',
    'Bull_Flag', 'Bear_Flag'
]

FEATS_96 = FEATS_77 + PATTERN_FEATS

print(f"✅ Ekstraksi Fitur Pola Pasar: Berhasil merancang {len(PATTERN_FEATS)} fitur baru!")
print(f"📊 Total Fitur Model PRO Baru: {len(FEATS_96)} Fitur (77 Fitur Institusional + 19 Fitur Pola Pasar)")

# Ekstraksi pada full dataset
print("⏳ Menghitung fitur pola pasar pada seluruh 25.000 candle dataset...")
df_augmented = extract_chart_pattern_features(df)
df_test_augmented = df_augmented.tail(5000).copy()
train_df_aug = df_augmented.iloc[:-5000].copy()

# Target Triple-Barrier
closes_arr = train_df_aug['close'].values; highs_arr = train_df_aug['high'].values; lows_arr = train_df_aug['low'].values
n_tr = len(train_df_aug)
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

# 1. Model PRO 77F (Baseline Live yang saat ini berjalan)
print("🤖 Melatih Model 1: PRO 77F Balanced (Tanpa Fitur Pola)...")
m_pro_77 = LGBMClassifier(
    n_estimators=400, learning_rate=0.02, num_leaves=31,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
    class_weight='balanced', random_state=42, verbose=-1
).fit(train_df_aug[FEATS_77].values[valid_mask], tb_targets[valid_mask])

# 2. Model PRO 96F Pattern-Augmented (Model Baru Juara Paten)
print("🏆 Melatih Model 2: PRO 96F Pattern-Augmented Balanced (Dengan 19 Fitur Pola Pasar)...")
m_pro_96 = LGBMClassifier(
    n_estimators=400, learning_rate=0.02, num_leaves=31,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
    class_weight='balanced', random_state=42, verbose=-1
).fit(train_df_aug[FEATS_96].values[valid_mask], tb_targets[valid_mask])

# Prediksi pada Test Set OOS 5.000 Candle (~52 Hari Bursa)
p_pro_77 = m_pro_77.predict_proba(df_test_augmented[FEATS_77].values)
p_pro_96 = m_pro_96.predict_proba(df_test_augmented[FEATS_96].values)

# Evaluasi OOS (Protokol Baku Tabel E)
from test_pro_77_balanced_retrained import evaluate_pro_balanced_unstrangled
from audit_investigasi_lengkap_pro54_vs_skripsi65 import m_sk_balanced

r_skripsi = evaluate_skripsi(m_sk_balanced.predict_proba(df_test[FEATS_65].values), "0. Skripsi 65F Balanced Retrained (Benchmark S1)", friction=0.35)
r_pro_77_5b = evaluate_skripsi(p_pro_77, "1. PRO 77F Balanced (Model Saat Ini - 5 Bar)", friction=0.35)
r_pro_96_5b = evaluate_skripsi(p_pro_96, "2. PRO 96F Pattern-Augmented (Model Baru - 5 Bar)", friction=0.35)

r_pro_77_unstr = evaluate_pro_balanced_unstrangled(p_pro_77, "3. PRO 77F Balanced (Model Saat Ini - Unstrangled Runner)", friction=0.35)
r_pro_96_unstr = evaluate_pro_balanced_unstrangled(p_pro_96, "4. PRO 96F Pattern-Augmented (Model Baru - Unstrangled Runner)", friction=0.35)

print("\n" + "="*135)
print("📊 HASIL KOMPARASI BENCHMARK APPLE-TO-APPLE: PRO 77F VS PRO 96F PATTERN-AUGMENTED (OOS 5.000 CANDLE)")
print("="*135)
for r in [r_skripsi, r_pro_77_5b, r_pro_96_5b, r_pro_77_unstr, r_pro_96_unstr]:
    print(f"{r['name']:<60} | PnL: ${r['pnl']:>8.2f} ({r['roc']:>6.1f}%) | Tr: {r['trades']:>4} | WR: {r['wr']:>5.1f}% | PF: {r['pf']:>4.2f} | MaxDD: ${r['max_dd']:>6.2f} | BUY: {r['buy_pct']}% / SELL: {r['sel_pct']}%")
print("="*135)

# Analisis Feature Importance dari 19 Fitur Pola Pasar Baru
imp_96 = m_pro_96.feature_importances_
df_imp = pd.DataFrame({'feature': FEATS_96, 'importance': imp_96}).sort_values('importance', ascending=False)

print("\n🔍 TOP 15 FITUR TERPENTING PADA MODEL PRO 96F (Termasuk Peringkat Fitur Pola Baru):")
for idx, row in df_imp.head(15).reset_index().iterrows():
    is_pat = "⭐ [POLA BARU]" if row['feature'] in PATTERN_FEATS else "  [Fitur Lama]"
    print(f" {idx+1:>2}. {row['feature']:<30} | Bobot Importansi: {row['importance']:>5} {is_pat}")

pattern_in_model = df_imp[df_imp['feature'].isin(PATTERN_FEATS)]
print("\n📌 KONTRIBUSI BOBOT 19 FITUR POLA PASAR PADA KEPUTUSAN AI:")
for idx, row in pattern_in_model.reset_index().iterrows():
    print(f" • {row['feature']:<30} | Bobot: {row['importance']:>5}")
