"""
=============================================================================
UJI NYATA KEBENARAN MODEL BARU PADA RIWAYAT FORWARD TEST LIVE KEMARIN & HARI INI
=============================================================================
Tujuan:
Mengambil setiap lilin waktu eksekusi riil dari Laporan Forward Testing:
- Apakah model baru meluncurkan sinyal di sana?
- Jika ya, apa arahnya dan bagaimana hasilnya dengan TP $8.50 / SL $6.50?
- Apakah kerugian-kerugian beruntun kemarin (Trade #6, 10, 13, 14, 15) berhasil dihindari?
=============================================================================
"""

import os, sys, warnings
import pandas as pd, numpy as np
import MetaTrader5 as mt5

warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

from test_pure_in_model_zero_filter import clf, FEATURES_65, df_clean

# Baca Excel Forward Test Skripsi Riil
excel_path = r"d:\SKRIPSI INFORMATIKA\Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx"
df_live = pd.read_excel(excel_path)

print("="*125)
print("🔍 REPLAY FORWARD TEST RIIL: MEMBANDINGKAN HASIL BOT LAMA VS PREDIKSI MODEL BARU")
print("="*125)
print(f"{'No':<3} | {'Waktu Open Riil':<19} | {'Bot Lama':<8} | {'Hasil Lama':<10} | {'Prob Noise':<10} | {'Prob BUY':<9} | {'Prob SELL':<9} | {'Keputusan Model Baru':<22} | {'Hasil Model Baru'}")
print("-" * 125)

c_vals = df_clean['close']
h_vals = df_clean['high']
l_vals = df_clean['low']

tp_val = 8.50
sl_val = 6.50
thresh = 0.58 # 58%

old_pnl_total = 0.0
new_pnl_total = 0.0
avoided_losses = 0
converted_wins = 0

for idx, row in df_live.iterrows():
    t_open = pd.to_datetime(row['Waktu Open'])
    old_side = str(row['Tipe']).strip().upper()
    old_res = str(row['Hasil']).strip().upper()
    old_pnl = float(row['Profit ($ USD)'])
    old_pnl_total += old_pnl
    
    # Cari lilin terdekat di df_clean
    # Kita cari lilin yang persis sama atau lilin tepat sebelum t_open
    matching_idx = df_clean.index[df_clean.index <= t_open]
    if len(matching_idx) == 0:
        continue
    candle_time = matching_idx[-1]
    
    # Ekstrak fitur pada lilin tersebut
    feat_row = df_clean.loc[candle_time, FEATURES_65].values.reshape(1, -1)
    probs = clf.predict_proba(feat_row)[0]
    pn, pb, ps = probs[0], probs[1], probs[2]
    
    # Keputusan model baru pada threshold 58%
    new_decision = "STANDBY / SKIP"
    new_res = "TIDAK ENTRY (0 PnL)"
    new_pnl = 0.0
    
    if pb >= thresh and pb > ps and pb > pn:
        new_decision = f"ENTRY BUY ({pb*100:.1f}%)"
        sig = 'BUY'
    elif ps >= thresh and ps > pb and ps > pn:
        new_decision = f"ENTRY SELL ({ps*100:.1f}%)"
        sig = 'SELL'
    else:
        sig = None
        new_decision = f"STANDBY (N:{pn*100:.0f}%, B:{pb*100:.0f}%, S:{ps*100:.0f}%)"
        
    if sig is not None:
        # Simulasi hasil model baru ke depan
        loc_i = df_clean.index.get_loc(candle_time)
        entry_p = c_vals.iloc[loc_i]
        new_res = "HOLDING / TIME"
        for s in range(1, 49):
            if loc_i + s >= len(df_clean): break
            ci_time = df_clean.index[loc_i + s]
            hi = h_vals.iloc[loc_i + s]
            li = l_vals.iloc[loc_i + s]
            
            if sig == 'BUY':
                if li <= entry_p - sl_val:
                    new_res = "LOSS (-$6.85)"; new_pnl = -sl_val - 0.35; break
                if hi >= entry_p + tp_val:
                    new_res = "WIN (+$8.15)"; new_pnl = tp_val - 0.35; break
            else:
                if hi >= entry_p + sl_val:
                    new_res = "LOSS (-$6.85)"; new_pnl = -sl_val - 0.35; break
                if li <= entry_p - tp_val:
                    new_res = "WIN (+$8.15)"; new_pnl = tp_val - 0.35; break
        new_pnl_total += new_pnl
    else:
        # Standby = PnL 0
        if "LOSS" in old_res:
            avoided_losses += 1
            
    print(f"{idx+1:<3} | {str(t_open):<19} | {old_side:<8} | {old_res:<10} | {pn*100:>8.1f}%  | {pb*100:>7.1f}%  | {ps*100:>7.1f}%  | {new_decision:<22} | {new_res}")

print("="*125)
print(f"📊 REKAPITULASI HASIL REPLAY FORWARD TEST:")
print(f"Total PnL Bot Lama Riil     : ${old_pnl_total:+.2f} USD")
print(f"Total PnL Model Baru        : ${new_pnl_total:+.2f} USD")
print(f"Trade LOSS Lama yang Terhindar (Model Baru Standby): {avoided_losses} Trade!")
print("="*125)
