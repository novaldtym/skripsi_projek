import MetaTrader5 as mt5
import pandas as pd
import numpy as np
import joblib
import sys

sys.path.append(r"d:\SKRIPSI INFORMATIKA")
from Eksekusi_Otomatis_Trading_Bot import extract_50_features, FEATURES_65

mt5.initialize()
rates_m15 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_M15, 0, 500)
rates_h1  = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H1, 0, 200)
rates_h4  = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H4, 0, 100)
rates_d1  = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_D1, 0, 50)
rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 500)
mt5.shutdown()

df_m = pd.DataFrame(rates_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(rates_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(rates_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_d = pd.DataFrame(rates_d1); df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
df_x = pd.DataFrame(rates_dxy); df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

df_feats = extract_50_features(df_m, df_1, df_4, df_x, df_d)
model = joblib.load("model_m15_canonical_65.pkl")

probs = model.predict_proba(df_feats[FEATURES_65])

# Buka log transaksi skripsi hari ini
df_log = pd.read_excel('Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx', sheet_name='Trade Log Skripsi 65F (v5.2)')
print("=== PROBABILITAS MODEL PADA SETIAP TRADE HARI INI ===")
for idx, r in df_log.iterrows():
    t_open = pd.to_datetime(r['Waktu Open'])
    # Cari bar m15 sebelum open (bar yang tertutup yang dievaluasi bot)
    # Waktu candle M15 di MT5 adalah UTC (WIB - 7 jam)
    t_utc = t_open - pd.Timedelta(hours=7)
    # Cari candle m15 terdekat sebelumnya
    prev_candles = df_feats.index[df_feats.index <= t_utc]
    if len(prev_candles) > 0:
        bar_idx = df_feats.index.get_loc(prev_candles[-1])
        # Vector closed yang dievaluasi adalah bar sebelumnya lagi (iloc[-2])
        eval_idx = bar_idx - 1 if bar_idx > 0 else bar_idx
        eval_time = df_feats.index[eval_idx]
        pb = probs[eval_idx, 1] * 100
        ps = probs[eval_idx, 2] * 100
        pn = probs[eval_idx, 0] * 100
        pnl = r['Profit ($ USD)']
        hasil = r['Hasil']
        tipe = r['Tipe']
        print(f"Trade #{r['Trade Ke-']} ({tipe}) @ {r['Harga Entry']} -> Hasil: {hasil} (${pnl:+.2f})")
        print(f"   Waktu Evaluasi: {eval_time} (UTC) -> Prob BUY: {pb:.1f}% | Prob SELL: {ps:.1f}% | Noise: {pn:.1f}%")
        print("-" * 65)
