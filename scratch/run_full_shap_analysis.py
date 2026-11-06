import sys, os, time
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import numpy as np
import pandas as pd
import joblib
import shap
import MetaTrader5 as mt5

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.append(BASE_DIR)
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"

print("="*105)
print("🔬 AUDIT KUALITAS MODEL: ANALISIS SHAP PADA MODEL SKRIPSI 65F & PRO 89F")
print("="*105)

# 1. Muat Model
model_sk = joblib.load(os.path.join(BASE_DIR, "model_m15_zone_integrated_50.pkl"))
model_pro = joblib.load(os.path.join(BASE_DIR, "model_m15_pro_pattern_aware.pkl"))

from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65
from Eksekusi_Otomatis_Trading_Bot_M15_PRO import extract_77_features, FEATURES_89

# 2. Ambil data MT5 terbaru untuk evaluasi
if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("Gagal MT5")
        sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
print("📥 Mengambil 2.000 Candle M15, 1.000 H1, 500 H4, 2.000 DXY...")
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 2000)
rates_h1 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 1000)
rates_h4 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 500)
try: rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 2000)
except Exception: rates_dxy = None
mt5.shutdown()

df_m = pd.DataFrame(rates_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(rates_h1) if rates_h1 is not None else None
if df_1 is not None: df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(rates_h4) if rates_h4 is not None else None
if df_4 is not None: df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_x = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_x is not None: df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

df_feats_sk = extract_65_features(df_m, df_1, df_4, df_x)
feats_sk = df_feats_sk[FEATURES_65].dropna()

# 3. Hitung SHAP Values untuk Skripsi 65F
print("\n⏳ Menghitung TreeExplainer SHAP untuk Model Skripsi 65F (Sampel 500 Lilin)...")
sample_data_sk = feats_sk.iloc[-500:]
explainer_sk = shap.TreeExplainer(model_sk)
shap_values_sk = explainer_sk.shap_values(sample_data_sk)

# shap_values_sk adalah list 3 array untuk 3 kelas: [Noise, Buy, Sell]
# Hitung rata-rata magnitudo absolut per fitur untuk BUY (Class 1) dan SELL (Class 2)
if isinstance(shap_values_sk, list):
    shap_buy = np.abs(shap_values_sk[1]).mean(axis=0)
    shap_sell = np.abs(shap_values_sk[2]).mean(axis=0)
    shap_noise = np.abs(shap_values_sk[0]).mean(axis=0)
else: # LightGBM multi-output array format
    shap_buy = np.abs(shap_values_sk[:, :, 1]).mean(axis=0)
    shap_sell = np.abs(shap_values_sk[:, :, 2]).mean(axis=0)
    shap_noise = np.abs(shap_values_sk[:, :, 0]).mean(axis=0)

df_shap_sk = pd.DataFrame({
    'Feature': FEATURES_65,
    'SHAP_BUY_Impact': shap_buy,
    'SHAP_SELL_Impact': shap_sell,
    'SHAP_NOISE_Impact': shap_noise,
    'Total_Importance': shap_buy + shap_sell + shap_noise
}).sort_values(by='Total_Importance', ascending=False)

print("\n" + "="*95)
print("📊 TOP 20 FITUR DENGAN PENGARUH TERBESAR (SHAP VALUE) PADA MODEL SKRIPSI 65F:")
print("="*95)
print(f"{'No':<4} | {'Nama Fitur':<28} | {'Impact BUY':<12} | {'Impact SELL':<12} | {'Impact NOISE':<12} | {'Status Risiko / Kategori'}")
print("-" * 105)

for i, (idx, row) in enumerate(df_shap_sk.head(20).iterrows(), 1):
    f_name = row['Feature']
    cat = "Aman (Struktur/Pola)"
    if "H1" in f_name or "H4" in f_name:
        cat = "⚠️ RAWAN LEAKAGE (Multi-Timeframe)"
    elif "Return" in f_name or "Consecutive" in f_name:
        cat = "⚡ RAWAN FOMO (Momentum Jangka Pendek)"
    elif "Dist_Resistance" in f_name or "Dist_Support" in f_name:
        cat = "🎯 Posisi Spasial (SnR)"
    print(f"{i:<4} | {f_name:<28} | {row['SHAP_BUY_Impact']:<12.4f} | {row['SHAP_SELL_Impact']:<12.4f} | {row['SHAP_NOISE_Impact']:<12.4f} | {cat}")

# 4. BEDAH DETAIL SHAP PADA TRADE MALAM INI (Lilin 21:15 WIB / MT5 14:15 Close 4152.61)
target_bar = '2026-10-20 14:15:00'
if target_bar in feats_sk.index:
    row_1415 = feats_sk.loc[[target_bar]]
    shap_single = explainer_sk.shap_values(row_1415)
    
    if isinstance(shap_single, list):
        sv_buy_single = shap_single[1][0]
        sv_sell_single = shap_single[2][0]
    else:
        sv_buy_single = shap_single[0, :, 1]
        sv_sell_single = shap_single[0, :, 2]
        
    df_single = pd.DataFrame({
        'Feature': FEATURES_65,
        'Value': row_1415.values[0],
        'SHAP_BUY': sv_buy_single,
        'SHAP_SELL': sv_sell_single
    })
    
    print("\n" + "="*95)
    print(f"🔍 BEDAH FORENSIK SHAP PADA LILIN MALAM INI ({target_bar} - Pucuk Roket Hijau $4152.61):")
    print("Fitur mana yang paling mendorong model memprediksi pada lilin ini?")
    print("="*95)
    print("--- 10 FITUR PENDORONG KUAT BUY (Pemicu Keputusan) ---")
    top_buy = df_single.sort_values(by='SHAP_BUY', ascending=False).head(10)
    for _, r in top_buy.iterrows():
        print(f"  * {r['Feature']:<25} = {r['Value']:<10.4f} | Kontribusi SHAP BUY: {r['SHAP_BUY']:+.4f}")
        
    print("\n--- 10 FITUR PENDORONG KUAT SELL (Pemberi Peringatan) ---")
    top_sell = df_single.sort_values(by='SHAP_SELL', ascending=False).head(10)
    for _, r in top_sell.iterrows():
        print(f"  * {r['Feature']:<25} = {r['Value']:<10.4f} | Kontribusi SHAP SELL: {r['SHAP_SELL']:+.4f}")

