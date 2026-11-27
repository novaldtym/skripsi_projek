import sys, os, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")

import MetaTrader5 as mt5
import pandas as pd
import numpy as np
import joblib
import real_macro_pipeline as rmp

if not mt5.initialize():
    sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 2000)
rates_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 1000)
rates_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 400)
mt5.symbol_select("DXY", True)
rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 2000)
mt5.shutdown()

def to_df(rates):
    d = pd.DataFrame(rates)
    d['time'] = pd.to_datetime(d['time'], unit='s')
    d.set_index('time', inplace=True)
    return d

df = to_df(rates_m15)
df_h1 = to_df(rates_h1) if rates_h1 is not None else None
df_h4 = to_df(rates_h4) if rates_h4 is not None else None
df_dxy = to_df(rates_dxy) if rates_dxy is not None else None

df_feats = rmp.extract_real_macro_features(df, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy)

# Period: 2026-11-05 06:15:00 (Waktu trade #1 live skripsi) s/d 2026-11-06 23:59:59 (Pasar tutup)
eval_df = df_feats.loc[(df_feats.index >= '2026-11-05 06:15:00') & (df_feats.index <= '2026-11-06 23:59:59')].copy()

clf_19 = joblib.load('model_m15_skripsi_65f_real_macro_v19.pkl')
clf_20 = joblib.load('model_m15_pro_73f_real_macro_v20.pkl')

feats_19 = rmp.FEATS_SKRIPSI_65
feats_20 = rmp.FEATS_PRO_73

probs_19 = clf_19.predict_proba(eval_df[feats_19].values)
probs_20 = clf_20.predict_proba(eval_df[feats_20].values)

# Count raw trigger bars
p_buy_19 = probs_19[:, 1]; p_sell_19 = probs_19[:, 2]; p_noise_19 = probs_19[:, 0]
p_buy_20 = probs_20[:, 1]; p_sell_20 = probs_20[:, 2]; p_noise_20 = probs_20[:, 0]

print(f"Total lilin M15 selama jam operasional Kamis 5 Nov 06:15 s/d Jumat 6 Nov: {len(eval_df)} lilin")

def count_raw_signals(pb, ps, pn, th):
    buy_sigs = (pb >= th) & (pb > ps) & (pb > pn)
    sell_sigs = (ps >= th) & (ps > pb) & (ps > pn)
    return np.sum(buy_sigs), np.sum(sell_sigs), np.sum(buy_sigs | sell_sigs)

print("\n--- JUMLAH LILIN M15 YANG MENEMBUS AMBANG BATAS (RAW CANDLE SIGNALS) ---")
for name, pb, ps, pn in [("Model Ref 19 (Skripsi 65F)", p_buy_19, p_sell_19, p_noise_19),
                         ("Model Ref 20 (PRO 73F)", p_buy_20, p_sell_20, p_noise_20)]:
    b60, s60, t60 = count_raw_signals(pb, ps, pn, 0.60)
    b54, s54, t54 = count_raw_signals(pb, ps, pn, 0.54)
    print(f"\n{name}:")
    print(f"  Threshold 60.0% -> Lilin BUY: {b60}, Lilin SELL: {s60} | Total Lilin Signal: {t60} dari {len(eval_df)} lilin ({t60/len(eval_df)*100:.1f}%)")
    print(f"  Threshold 54.0% -> Lilin BUY: {b54}, Lilin SELL: {s54} | Total Lilin Signal: {t54} dari {len(eval_df)} lilin ({t54/len(eval_df)*100:.1f}%)")

