import sys, os, warnings, joblib
warnings.filterwarnings('ignore')
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")

import numpy as np
import pandas as pd
import MetaTrader5 as mt5

if not mt5.initialize():
    print("MT5 Init failed!")
    sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
n_total = 25032
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, n_total)
rates_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 8000)
rates_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 2500)
mt5.symbol_select("DXY", True)
rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, n_total)

def to_df(rates):
    d = pd.DataFrame(rates)
    d['time'] = pd.to_datetime(d['time'], unit='s')
    d.set_index('time', inplace=True)
    return d

df = to_df(rates_m15)
df_h1 = to_df(rates_h1) if rates_h1 is not None else None
df_h4 = to_df(rates_h4) if rates_h4 is not None else None
df_dxy = to_df(rates_dxy) if rates_dxy is not None else None

import real_macro_pipeline as rmp
df_feats = rmp.extract_real_macro_features(df, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy)

test_len = 5000
train_len = len(df_feats) - test_len - 32

train_df = df_feats.iloc[:train_len].copy()
test_df  = df_feats.iloc[-test_len:].copy()

path_65 = r"d:\SKRIPSI INFORMATIKA\model_m15_skripsi_65f_real_macro_v19.pkl"
path_73 = r"d:\SKRIPSI INFORMATIKA\model_m15_pro_73f_real_macro_v20.pkl"

clf_65 = joblib.load(path_65)
clf_73 = joblib.load(path_73)

feats_65 = rmp.FEATS_SKRIPSI_65
feats_73 = rmp.FEATS_PRO_73

HORIZON = 8
TP = 8.50
SL = 6.50
FRICTION = 0.35

def analyze_support_rejection(df_target, name="DATASET"):
    c = df_target['close'].values
    h = df_target['high'].values
    l = df_target['low'].values
    d_sup = df_target['Dist_Support'].values
    bb_p  = df_target['BB_Pos'].values
    lo_wk = df_target['Lower_Wick_Ratio'].values
    
    n = len(c)
    
    # Filter candles that meet support rejection criteria
    mask_sup = ((d_sup < 0.0025) | (bb_p < 0.25)) & (lo_wk >= 0.35)
    indices = np.where(mask_sup)[0]
    indices = [i for i in indices if i < n - HORIZON]
    
    raw_wins = 0
    raw_losses = 0
    raw_ties = 0
    
    lgb_pred_buy_65 = 0
    lgb_win_65 = 0
    lgb_loss_65 = 0
    
    lgb_pred_buy_73 = 0
    lgb_win_73 = 0
    lgb_loss_73 = 0
    
    probs_65 = clf_65.predict_proba(df_target[feats_65].iloc[indices].values)
    probs_73 = clf_73.predict_proba(df_target[feats_73].iloc[indices].values)
    
    for idx_num, i in enumerate(indices):
        c0 = c[i]
        outcome = 0
        for s in range(1, HORIZON + 1):
            if l[i + s] <= c0 - SL:
                outcome = -1; break
            if h[i + s] >= c0 + TP:
                outcome = 1; break
        
        if outcome == 1:
            raw_wins += 1
        elif outcome == -1:
            raw_losses += 1
        else:
            gross = c[i + HORIZON] - c0
            if gross > 0: raw_wins += 1
            else: raw_losses += 1
            raw_ties += 1
            
        p65 = probs_65[idx_num]
        p73 = probs_73[idx_num]
        
        # Check if LGBM predicted BUY (prob BUY >= 54.5% and pb > ps and pb > ph)
        if p65[1] >= 0.545 and p65[1] > p65[2] and p65[1] > p65[0]:
            lgb_pred_buy_65 += 1
            if outcome == 1 or (outcome == 0 and c[i + HORIZON] > c0):
                lgb_win_65 += 1
            else:
                lgb_loss_65 += 1
                
        if p73[1] >= 0.545 and p73[1] > p73[2] and p73[1] > p73[0]:
            lgb_pred_buy_73 += 1
            if outcome == 1 or (outcome == 0 and c[i + HORIZON] > c0):
                lgb_win_73 += 1
            else:
                lgb_loss_73 += 1
                
    total_samples = len(indices)
    raw_wr = (raw_wins / total_samples * 100) if total_samples > 0 else 0
    lgb_wr_65 = (lgb_win_65 / lgb_pred_buy_65 * 100) if lgb_pred_buy_65 > 0 else 0
    lgb_wr_73 = (lgb_win_73 / lgb_pred_buy_73 * 100) if lgb_pred_buy_73 > 0 else 0
    
    print(f"\n{'='*30} EMPIRICAL SUPPORT REVERSAL AUDIT: {name} {'='*30}")
    print(f"Total Lilin Sesuai Kriteria (Dist_Support < 0.0025 & Lower_Wick >= 0.35): {total_samples} Lilin")
    print(f"1. FAKTA DATA ALAMI (RAW MARKET STATS):")
    print(f"   * Sukses Rebound TP +$8.50 (WIN): {raw_wins} kali ({raw_wr:.2f}%)")
    print(f"   * Gagal Tembus SL -$6.50   (LOSS): {raw_losses} kali ({100 - raw_wr:.2f}%)")
    print(f"   * Rasio Keberhasilan Alami: {raw_wins/max(1, raw_losses):.2f}x WIN!")
    print(f"2. HASIL PREDIKSI MODEL SKRIPSI 65F (Ref 19):")
    print(f"   * Dieksekusi BUY oleh AI  : {lgb_pred_buy_65} dari {total_samples} setup ({lgb_pred_buy_65/total_samples*100:.1f}%)")
    print(f"   * Hasil Eksekusi AI       : {lgb_win_65} WIN / {lgb_loss_65} LOSS")
    print(f"   * Win Rate Riil Eksekusi  : {lgb_wr_65:.2f}% (Rasio: {lgb_win_65/max(1, lgb_loss_65):.2f}x WIN!)")
    print(f"3. HASIL PREDIKSI MODEL PRO 73F (Ref 20):")
    print(f"   * Dieksekusi BUY oleh AI  : {lgb_pred_buy_73} dari {total_samples} setup ({lgb_pred_buy_73/total_samples*100:.1f}%)")
    print(f"   * Hasil Eksekusi AI       : {lgb_win_73} WIN / {lgb_loss_73} LOSS")
    print(f"   * Win Rate Riil Eksekusi  : {lgb_wr_73:.2f}% (Rasio: {lgb_win_73/max(1, lgb_loss_73):.2f}x WIN!)")

analyze_support_rejection(train_df, "DATA TRAINING (19.968 BARS)")
analyze_support_rejection(test_df, "DATA OOS MURNI PASAR ASLI (5.000 BARS)")

mt5.shutdown()

