import sys
import os
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.append(BASE_DIR)

from Eksekusi_Otomatis_Trading_Bot import extract_50_features, FEATURES_65
from Eksekusi_Otomatis_Trading_Bot_M15_PRO import extract_77_features, FEATURES_89

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
mt5.initialize(path=MT5_PATH)
r_m15 = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 25000)
r_h1  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1, 0, 8000)
r_h4  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4, 0, 2500)
r_d1  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_D1, 0, 600)
r_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 25000)
mt5.shutdown()

df_m = pd.DataFrame(r_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(r_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(r_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_d = pd.DataFrame(r_d1); df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
df_x = pd.DataFrame(r_dxy); df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

df_pro = extract_77_features(df_m, df_1, df_4, df_x, df_d)

# Analisis Waktu & Volatilitas
c = df_pro['close'].values; h = df_pro['high'].values; l = df_pro['low'].values
n = len(c)
test_mask = np.arange(n) >= (n - 5000)
train_mask = np.arange(n) < (n - 5000)

test_df = df_pro.iloc[test_mask].copy()
test_hours = test_df.index.hour

print("="*80)
print("FORENSIK 1: MENGAPA PROFIT 5.000 CANDLE HANYA $100 - $170 USD?")
print("="*80)

# Mari kita hitung berapa total pergerakan pips XAUUSD dalam 5.000 candle
total_pips_market = (test_df['high'] - test_df['low']).sum()
avg_candle_range = (test_df['high'] - test_df['low']).mean()
daily_range_avg = (test_df['high'].rolling(96).max() - test_df['low'].rolling(96).min()).mean()

print(f"Total Lilin Uji       : 5.000 Candle M15 (~52 Hari Bursa)")
print(f"Rata-rata Range Lilin : ${avg_candle_range:.2f} USD ({avg_candle_range*10:.0f} pips per 15 menit)")
print(f"Rata-rata Range Harian: ${daily_range_avg:.2f} USD ({daily_range_avg*10:.0f} pips per hari)")
print(f"Total Energi Pasar    : ${total_pips_market:.2f} USD")

# Mengapa bot hanya dapat $169?
# Karena pada lot 0.01:
# $1.00 gerak harga = $0.10 profit
# $10.00 gerak harga (100 pips) = $1.00 profit
# Target $6.50 = 65 pips = $6.50 profit
# Jika modal $500, trade lot 0.01 artinya leverage yang dipakai HANYA 1:2 (sangat mikro!)
print(f"\nFaktor Matematika Nilai Kontrak (Contract Size):")
print(f"- Lot yang dipakai    : 0.01 Lot")
print(f"- 100 pips gerak emas = $10.00 USD")
print(f"- Profit $169 USD di lot 0.01 = Bersih 1.690 PIPS!")
print(f"- Jika trader memakai lot proporsional 0.05 (Risk 1-2% modal $500):")
print(f"  Profit 1.690 pips = $169 x 5 = $845.00 USD (+169% ROI)!")
print(f"- Jika trader memakai lot 0.10:")
print(f"  Profit 1.690 pips = $1.690 USD (+338% ROI)!")

print("\n" + "="*80)
print("FORENSIK 2: MENGAPA MODEL PRO 89F 'BEROTOT TAPI KOPONG'?")
print("="*80)
# Periksa korelasi fitur PRO terhadap fitur dasar
pro_extra_features = [f for f in FEATURES_89 if f not in FEATURES_65]
print(f"Daftar 24 Fitur Tambahan di PRO yang tidak ada di Skripsi ({len(pro_extra_features)} fitur):")
print(pro_extra_features)

corr_matrix = df_pro[pro_extra_features].corrwith(df_pro['ATR_14']).abs().sort_values(ascending=False)
print("\nKorelasi Fitur Tambahan PRO terhadap Volatilitas:")
print(corr_matrix.head(10))

# Sekarang mari kita uji apa yang terjadi jika:
# 1. Mengeliminasi fitur kopong (fitur biner & geometris bising)
# 2. PRO dilatih murni sebagai 'INSTITUTIONAL SWING SNIPER':
#    - Menghapus batas kaku 5 lilin (75 menit). Memberikan horizon 16 lilin (4 jam)
#    - Menggunakan target RRR asimetris: SL 40 pips ($4.00), TP 120 pips ($12.00) (RRR 1:3!)
#    - Filter Sesi: Dilarang entry di jam Asia mati (00:00 - 06:00 UTC)
