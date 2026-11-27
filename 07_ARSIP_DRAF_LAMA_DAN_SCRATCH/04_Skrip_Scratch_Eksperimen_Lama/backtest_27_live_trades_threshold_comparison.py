import os, sys, warnings, joblib, openpyxl
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.append(BASE_DIR)

import numpy as np, pandas as pd, MetaTrader5 as mt5

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
if not mt5.initialize(path=MT5_PATH):
    mt5.initialize()

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"

# Ambil data lilin yang mencakup seluruh periode forward testing 22 - 24 Okt 2026
r_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 1000)
r_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 500)
r_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 200)
try: r_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 1000)
except Exception: r_dxy = None
mt5.shutdown()

df = pd.DataFrame(r_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_h1 = pd.DataFrame(r_h1); df_h1['time'] = pd.to_datetime(df_h1['time'], unit='s'); df_h1.set_index('time', inplace=True)
df_h4 = pd.DataFrame(r_h4); df_h4['time'] = pd.to_datetime(df_h4['time'], unit='s'); df_h4.set_index('time', inplace=True)
df_dxy = pd.DataFrame(r_dxy) if r_dxy is not None else None
if df_dxy is not None: df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65
df_65 = extract_65_features(df, df_h1, df_h4, df_dxy)

# Load model LightGBM resmi kita
model_path = os.path.join(BASE_DIR, "model_m15_zone_integrated_50.pkl")
model = joblib.load(model_path)
print(f"✅ Model LightGBM Kanonikal Berhasil Dimuat: {model_path}")

# Load riwayat 27 transaksi live forward testing
excel_path = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx")
wb = openpyxl.load_workbook(excel_path, data_only=True)
ws = wb["Trade Log Skripsi 65F (v5.2)"]
raw_rows = [r for r in ws.iter_rows(values_only=True) if r[0] is not None and r[0] != 'Trade Ke-']

print(f"📊 Total Transaksi Live yang Dievaluasi: {len(raw_rows)} Transaksi\n")

results = []

for r in raw_rows:
    t_no = r[0]
    ticket = r[1]
    t_open_str = str(r[2])
    t_close_str = str(r[3])
    t_type = str(r[6]).upper()
    lot = float(r[7])
    p_entry = float(r[8])
    p_sl = float(r[9])
    p_tp = float(r[10])
    pnl = float(r[13])
    res_actual = str(r[15]).upper()
    
    # Konversi waktu open WIB ke Server Time MT5 (-7 jam)
    t_wib = pd.to_datetime(t_open_str)
    t_server = t_wib - pd.Timedelta(hours=7)
    
    # Cari lilin M15 tertutup sebelum t_server (lilin tertutup yang dianalisis bot pada saat open)
    matched_bars = df_65.index[df_65.index < t_server]
    if len(matched_bars) == 0:
        continue
    bar_time = matched_bars[-1]
    
    # Ambil 65 fitur pada bar tersebut
    feats = df_65.loc[bar_time, FEATURES_65].values.reshape(1, -1)
    
    # Prediksi probabilitas murni LightGBM
    probs = model.predict_proba(feats)[0]
    p_noise = probs[0] * 100.0
    p_buy   = probs[1] * 100.0
    p_sell  = probs[2] * 100.0
    
    # Confidence arah trade
    conf_dir = p_buy if t_type == "BUY" else p_sell
    other_dir = p_sell if t_type == "BUY" else p_buy
    
    # Keputusan pada Threshold 58.0% (Bot PRO / Baseline Kontrol)
    pass_58 = (conf_dir >= 58.0) and (conf_dir > p_noise)
    
    # Keputusan pada Threshold 62.0% (Bot Skripsi / Uji Coba Threshold Tinggi)
    pass_62 = (conf_dir >= 62.0) and (conf_dir > p_noise)
    
    # Status Eksekusi di 62%
    action_62 = "EXECUTE" if pass_62 else "STANDBY"
    
    # Dampak filter 62% terhadap trade ini
    if pass_58 and not pass_62:
        if res_actual == "LOSS":
            impact = "✅ PENYELAMATAN LOSS (Dieliminasi jadi Standby)"
        else:
            impact = "⚠️ LOSS OPPORTUNITY (Win terlewat jadi Standby)"
    elif pass_62:
        impact = f"TETAP DIEKSEKUSI ({res_actual})"
    else:
        impact = "STANDBY DI KEDUA THRESHOLD"
        
    results.append({
        'No': t_no,
        'Waktu (WIB)': t_open_str[11:16],
        'Tipe': t_type,
        'Entry': p_entry,
        'PnL Riil ($)': pnl,
        'Hasil Riil': res_actual,
        'P_Buy': round(p_buy, 1),
        'P_Sell': round(p_sell, 1),
        'P_Noise': round(p_noise, 1),
        'Conf Model (%)': round(conf_dir, 1),
        'Ambang 58%': 'TRADE' if pass_58 else 'STANDBY',
        'Ambang 62%': action_62,
        'Dampak di 62%': impact
    })

res_df = pd.DataFrame(results)

print("="*140)
print("🔍 AUDIT PER-TRANSAKSI: PREDIKSI MURNI MODEL LIGHTGBM PADA 27 TRANSAKSI FORWARD TESTING")
print("="*140)
print(f"{'No':<3} | {'Waktu':<5} | {'Tipe':<4} | {'Entry':<8} | {'PnL ($)':<7} | {'Hasil':<5} | {'P(Buy)':<6} | {'P(Sell)':<7} | {'P(Noise)':<8} | {'Conf':<6} | {'Thresh 58%':<10} | {'Thresh 62%':<10} | {'Dampak Kausal':<35}")
print("-"*140)

for _, row in res_df.iterrows():
    pnl_str = f"${row['PnL Riil ($)']:>+5.2f}"
    print(f"{row['No']:<3} | {row['Waktu (WIB)']:<5} | {row['Tipe']:<4} | {row['Entry']:<8.2f} | {pnl_str:<7} | {row['Hasil Riil']:<5} | {row['P_Buy']:>5.1f}% | {row['P_Sell']:>5.1f}%  | {row['P_Noise']:>5.1f}%   | {row['Conf Model (%)']:>5.1f}% | {row['Ambang 58%']:<10} | {row['Ambang 62%']:<10} | {row['Dampak di 62%']}")

print("="*140)

# Ringkasan Statistik Komparasi
# 1. Pada Ambang 58% (Baseline Aktual)
t_58 = res_df[res_df['Ambang 58%'] == 'TRADE']
w_58 = len(t_58[t_58['Hasil Riil'] == 'WIN'])
l_58 = len(t_58[t_58['Hasil Riil'] == 'LOSS'])
pnl_58 = t_58['PnL Riil ($)'].sum()
wr_58 = (w_58 / len(t_58)) * 100 if len(t_58) > 0 else 0
ratio_58 = l_58 / w_58 if w_58 > 0 else 99

# 2. Pada Ambang 62% (Model Skripsi)
t_62 = res_df[res_df['Ambang 62%'] == 'EXECUTE']
w_62 = len(t_62[t_62['Hasil Riil'] == 'WIN'])
l_62 = len(t_62[t_62['Hasil Riil'] == 'LOSS'])
pnl_62 = t_62['PnL Riil ($)'].sum()
wr_62 = (w_62 / len(t_62)) * 100 if len(t_62) > 0 else 0
ratio_62 = l_62 / w_62 if w_62 > 0 else 99

print("\n" + "="*85)
print("📊 HASIL KOMPARASI KINERJA KONSISTEN MURNI LIGHTGBM (ZERO MANIPULASI / NO FILTER LUAR)")
print("="*85)
print(f"Metrik Evaluasi           | Ambang 58.0% (Bot PRO Baseline) | Ambang 62.0% (Bot Skripsi)")
print("-"*85)
print(f"Total Trade Dieksekusi    | {len(t_58):<31} | {len(t_62)}")
print(f"Total Trade STANDBY       | {len(res_df) - len(t_58):<31} | {len(res_df) - len(t_62)}")
print(f"Jumlah Kemenangan (WIN)   | {w_58:<31} | {w_62}")
print(f"Jumlah Kekalahan (LOSS)   | {l_58:<31} | {l_62} (Berkurang {l_58 - l_62} LOSS!)")
print(f"Win Rate (%)              | {wr_58:>5.1f}%                          | {wr_62:>5.1f}%")
print(f"Rasio Loss / Win          | {ratio_58:>5.2f}x                         | {ratio_62:>5.2f}x")
print(f"Net Profit Bersih (USD)   | ${pnl_58:>+7.2f} USD                     | ${pnl_62:>+7.2f} USD")
print("="*85)
