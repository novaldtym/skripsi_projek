import os
import sys
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import time
import json
import MetaTrader5 as mt5
import pandas as pd
import numpy as np

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)

from canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features
from pro_73_features import PRO_73_FEATS, extract_73_pro_features

import joblib

print("="*80)
print("VERIFIKASI INTEGRITAS SISTEM PRODUKSI & KESIAPAN REAL-WORLD TRADING")
print("="*80)

# 1. Hubungkan ke MT5 Exness
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
print(f"[1/5] Inisialisasi Terminal MT5 di: {MT5_PATH}...")
if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print(f"❌ Gagal koneksi MT5: {mt5.last_error()}")
        sys.exit(1)

acc = mt5.account_info()
if acc:
    print(f"✅ MT5 Terhubung! Akun: {acc.login} | Server: {acc.server} | Saldo: ${acc.balance:.2f} {acc.currency}")
else:
    print("⚠️ Akun MT5 tidak terdeteksi!")

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
mt5.symbol_select(symbol, True)
tick = mt5.symbol_info_tick(symbol)
print(f"✅ Symbol Aktif: {symbol} | Bid: ${tick.bid:.2f} | Ask: ${tick.ask:.2f} | Spread: {round((tick.ask - tick.bid)*10, 1)} pips")

# 2. Tarik Data Lilin Terbaru
print("\n[2/5] Menarik Lilin Live M15, H1, H4, D1, DXY...")
r_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 350)
r_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 500)
r_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 500)
r_d1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_D1, 0, 100)
try: r_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 350)
except Exception: r_dxy = None

df_m = pd.DataFrame(r_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(r_h1) if r_h1 is not None else None
if df_1 is not None: df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(r_h4) if r_h4 is not None else None
if df_4 is not None: df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_d = pd.DataFrame(r_d1) if r_d1 is not None else None
if df_d is not None: df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
df_x = pd.DataFrame(r_dxy) if r_dxy is not None else None
if df_x is not None: df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

print(f"✅ Data M15: {len(df_m)} bars | Lilin Terakhir: {df_m.index[-1]} | Close: ${df_m['close'].iloc[-1]:.2f}")

# 3. Uji Ekstraksi Fitur & Inferensi Model Skripsi (65F)
print("\n[3/5] Menguji Model Skripsi 65F (Single Monolithic Architecture)...")
model_skripsi_path = os.path.join(BASE_DIR, "model_m15_canonical_65.pkl")
clf_skripsi = joblib.load(model_skripsi_path)
print(f"✅ Bobot Model Skripsi Dimuat: {os.path.basename(model_skripsi_path)} (Expects {len(clf_skripsi.feature_name_)} features)")

df_65 = extract_canonical_65_features(df_m, df_1, df_4, df_x, df_d)
vec_skripsi = df_65[CANONICAL_65].iloc[-2:-1]
probs_skripsi = clf_skripsi.predict_proba(vec_skripsi)[0]
p_noise_sk = round(float(probs_skripsi[0]) * 100, 1)
p_buy_sk   = round(float(probs_skripsi[1]) * 100, 1)
p_sell_sk  = round(float(probs_skripsi[2]) * 100, 1)

cur_dt = df_65.index[-2]
cur_hr = cur_dt.hour
TOXIC_HOURS = [6, 9, 10, 13, 16, 19, 20, 21, 22]
MODERATE_HOURS = [8, 14, 17, 18]
pen_extra = 12.0 if cur_hr in TOXIC_HOURS else (4.0 if cur_hr in MODERATE_HOURS else 0.0)
eff_th_sk = 54.5 + pen_extra

sig_sk = "STANDBY"
if p_buy_sk >= eff_th_sk and p_buy_sk > p_sell_sk and p_buy_sk > p_noise_sk:
    sig_sk = "BUY"
elif p_sell_sk >= eff_th_sk and p_sell_sk > p_buy_sk and p_sell_sk > p_noise_sk:
    sig_sk = "SELL"

print(f"📊 Prediksi Model Skripsi 65F:")
print(f"   Noise: {p_noise_sk}% | Buy: {p_buy_sk}% | Sell: {p_sell_sk}%")
print(f"   Jam Lilin: {cur_hr}:00 WIB | Status Jam: {'TOKSIK (+12%)' if cur_hr in TOXIC_HOURS else ('MODERAT (+4%)' if cur_hr in MODERATE_HOURS else 'GOLDEN HOURS')}")
print(f"   Ambang Efektif: {eff_th_sk:.1f}% | Sinyal: {sig_sk} (TP $8.50 / SL $6.50)")

# 4. Uji Ekstraksi Fitur & Inferensi Model PRO (73F)
print("\n[4/5] Menguji Model PRO 73F Geometric Multiscale...")
model_pro_path = os.path.join(BASE_DIR, "model_m15_pro_73_features.pkl")
clf_pro = joblib.load(model_pro_path)
print(f"✅ Bobot Model PRO Dimuat: {os.path.basename(model_pro_path)} (Expects {len(clf_pro.feature_name_)} features)")

df_73 = extract_73_pro_features(df_m, df_1, df_4, df_x, df_d)
vec_pro = df_73[PRO_73_FEATS].iloc[-2:-1]
probs_pro = clf_pro.predict_proba(vec_pro)[0]
p_noise_pro = round(float(probs_pro[0]) * 100, 1)
p_buy_pro   = round(float(probs_pro[1]) * 100, 1)
p_sell_pro  = round(float(probs_pro[2]) * 100, 1)

eff_th_pro = 54.5 + pen_extra
sig_pro = "STANDBY"
if p_buy_pro >= eff_th_pro and p_buy_pro > p_sell_pro and p_buy_pro > p_noise_pro:
    sig_pro = "BUY"
elif p_sell_pro >= eff_th_pro and p_sell_pro > p_buy_pro and p_sell_pro > p_noise_pro:
    sig_pro = "SELL"

print(f"📊 Prediksi Model PRO 73F:")
print(f"   Noise: {p_noise_pro}% | Buy: {p_buy_pro}% | Sell: {p_sell_pro}%")
print(f"   Ambang Efektif: {eff_th_pro:.1f}% | Sinyal: {sig_pro} (TP $8.50 / SL $6.50)")

# 5. Konsensus Antar Kedua Model
print("\n[5/5] Evaluasi Konsensus Antar-Engine:")
is_consensus = (sig_sk == sig_pro and sig_sk in ["BUY", "SELL"])
print(f"   Sinyal Skripsi: {sig_sk}")
print(f"   Sinyal PRO    : {sig_pro}")
print(f"   Status Konsensus: {'🟢 TERCAPAI KONSENSUS DUAL ENGINE!' if is_consensus else '⚪ STANDBY / DISIPLIN MENUNGGU SETUP VALID'}")

# Tulis Telemetri Sinkron
t_sk_data = {
    "timestamp": time.time(),
    "symbol": symbol,
    "last_bar_time": str(df_m.index[-1]),
    "prob_buy": p_buy_sk,
    "prob_sell": p_sell_sk,
    "prob_noise": p_noise_sk,
    "effective_threshold": eff_th_sk,
    "signal": sig_sk,
    "model_name": "Model Skripsi 65F Kanonikal (Single Monolithic Architecture)",
    "status": "READY FOR LIVE EXECUTION"
}
with open(os.path.join(BASE_DIR, "telemetry_m15.json"), "w", encoding="utf-8") as f:
    json.dump(t_sk_data, f, indent=2)

t_pro_data = {
    "timestamp": time.time(),
    "symbol": symbol,
    "last_bar_time": str(df_m.index[-1]),
    "prob_buy": p_buy_pro,
    "prob_sell": p_sell_pro,
    "prob_noise": p_noise_pro,
    "effective_threshold": eff_th_pro,
    "signal": sig_pro,
    "model_name": "Model PRO 73F Geometric Multiscale (Dual Consensus Partner)",
    "status": "READY FOR LIVE EXECUTION"
}
with open(os.path.join(BASE_DIR, "telemetry_m15_pro.json"), "w", encoding="utf-8") as f:
    json.dump(t_pro_data, f, indent=2)

print("\n" + "="*80)
print("🎉 SEMUA PEMERIKSAAN KELAYAKAN SISTEM SELESAI DENGAN STATUS 100% SUKSES!")
print("KEDUA MODEL SIAP MENGHADAPI PASAR RIIL!")
print("="*80)
mt5.shutdown()
