import sys
import os
import struct
import traceback
import datetime

print("=" * 70)
print("     DIAGNOSTIK SISTEM TRADING BOT — PENELUSURAN ERROR ACCESS VIOLATION")
print("=" * 70)

# 1. Cek Arsitektur Python
bit_size = struct.calcsize("P") * 8
print(f"[TEST 1] Arsitektur Python: {bit_size}-bit (Versi: {sys.version})")
if bit_size != 64:
    print(">>> [FATAL] Python Anda adalah 32-bit! MetaTrader 5 WAJIB Python 64-bit!")
    print(">>> Harap install ulang Python 64-bit (x86-64), bukan x86 32-bit!")
else:
    print("    -> OK: Python 64-bit terverifikasi.")

# 2. Cek Library
print("\n[TEST 2] Memeriksa Library C/C++...")
try:
    import MetaTrader5 as mt5
    print(f"    -> MetaTrader5 versi: {mt5.__version__}")
except Exception as e:
    print(f">>> [ERROR] Gagal import MetaTrader5: {e}")

try:
    import lightgbm as lgb
    print(f"    -> LightGBM versi: {lgb.__version__}")
except Exception as e:
    print(f">>> [ERROR] Gagal import LightGBM: {e}")

try:
    import joblib
    import pandas as pd
    import numpy as np
    print("    -> Pandas, Numpy, Joblib OK.")
except Exception as e:
    print(f">>> [ERROR] Gagal import pandas/numpy/joblib: {e}")

# 3. Cek Koneksi Terminal MT5
print("\n[TEST 3] Inisialisasi MT5...")
try:
    if not mt5.initialize(r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"):
        print(f">>> [ERROR] mt5.initialize() gagal: {mt5.last_error()}")
    else:
        info = mt5.account_info()
        print(f"    -> MT5 Terhubung! Akun: {info.login if info else 'None'} | Server: {info.server if info else 'None'}")
except Exception as e:
    print(f">>> [EXCEPTION] mt5.initialize(): {e}")
    traceback.print_exc()

# 4. Cek Pengambilan Data Rates
print("\n[TEST 4] Pengambilan Bar Lilin MT5...")
for tf_name, tf_val, n in [('M15', mt5.TIMEFRAME_M15, 350), ('H1', mt5.TIMEFRAME_H1, 600), ('H4', mt5.TIMEFRAME_H4, 600), ('D1', mt5.TIMEFRAME_D1, 100)]:
    try:
        r = mt5.copy_rates_from_pos('XAUUSD', tf_val, 0, n)
        if r is None:
            print(f"    -> [WARNING] Rates XAUUSD {tf_name} None! Err: {mt5.last_error()}")
        else:
            print(f"    -> Rates XAUUSD {tf_name}: Berhasil dapat {len(r)} bar.")
    except Exception as e:
        print(f">>> [CRASH] copy_rates_from_pos {tf_name}: {e}")
        traceback.print_exc()

# 5. Cek Symbol DXY
print("\n[TEST 5] Pengambilan Data DXY...")
try:
    rd = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 600)
    print(f"    -> Rates DXY M15: {'None (Aman/Fallback)' if rd is None else len(rd)}")
except Exception as e:
    print(f">>> [CRASH] copy_rates_from_pos DXY: {e}")
    traceback.print_exc()

# 6. Cek Pipeline Fitur & Model AI
print("\n[TEST 6] Ekstraksi 65 Fitur & Prediksi Model...")
try:
    import real_macro_pipeline as rmp
    r_m15 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_M15, 0, 350)
    r_h1  = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H1, 0, 600)
    r_h4  = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H4, 0, 600)
    r_d1  = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_D1, 0, 100)
    
    df_m = pd.DataFrame(r_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
    df_1 = pd.DataFrame(r_h1) if r_h1 is not None else None
    if df_1 is not None: df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
    df_4 = pd.DataFrame(r_h4) if r_h4 is not None else None
    if df_4 is not None: df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
    df_d = pd.DataFrame(r_d1) if r_d1 is not None else None
    if df_d is not None: df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
    
    df_feats = rmp.extract_real_macro_features(df_m, df_1, df_4, None, df_d)
    print(f"    -> Ekstraksi Fitur Berhasil! Shape: {df_feats.shape}")
    
    vec = df_feats[rmp.FEATS_SKRIPSI_65].iloc[-2:-1]
    model_path = "model_m15_skripsi_65f_real_macro_v19.pkl"
    if os.path.exists(model_path):
        model = joblib.load(model_path)
        probs = model.predict_proba(vec)[0]
        print(f"    -> Model LightGBM Predict Berhasil! Probs: {probs}")
    else:
        print(f"    -> [WARNING] File {model_path} tidak ditemukan di folder!")
except Exception as e:
    print(f">>> [CRASH] Pipeline / LightGBM: {e}")
    traceback.print_exc()

# 7. Cek Positions & History Deals
print("\n[TEST 7] Cek Posisi & Riwayat Deals MT5...")
try:
    pos = mt5.positions_get(symbol="XAUUSD")
    print(f"    -> Positions Get: {len(pos) if pos else 0} posisi aktif.")
    
    deals = mt5.history_deals_get(datetime.datetime.now() - datetime.timedelta(days=1), datetime.datetime.now())
    print(f"    -> Deals Get: {len(deals) if deals else 0} deal terakhir.")
except Exception as e:
    print(f">>> [CRASH] positions_get / deals_get: {e}")
    traceback.print_exc()

print("\n" + "=" * 70)
print("DIAGNOSTIK SELESAI.")
print("=" * 70)

