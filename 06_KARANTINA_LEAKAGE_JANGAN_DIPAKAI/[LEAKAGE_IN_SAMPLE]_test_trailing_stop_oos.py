import os, sys, json, warnings
BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
os.chdir(BASE_DIR)

import pandas as pd
import numpy as np
import ref25_ref26_engine as eng

warnings.filterwarnings("ignore")

print("Menjalankan simulasi Trailing Stop pada OOS 5.000 Candle...")

# Load Master Data & Pipeline
df_raw = eng.load_data()
df_feat = eng.build_all_features(df_raw)

# Model V27
model_v27 = eng.load_model('model_v27_pure_causal_lgbm.pkl')

# Ambil 5.000 candle OOS terakhir
oos_df = df_feat.iloc[-5000:].copy().reset_index(drop=True)

# Generate Prediksi
preds = model_v27.predict(oos_df[model_v27.feature_name_])
probs = model_v27.predict_proba(oos_df[model_v27.feature_name_])

# Evaluasi OOS dengan Trailing Stop vs Baseline
def simulate_oos_with_trailing(trail_trigger=None, trail_dist=None, target_tp=20.0, sl_init=10.0, use_antispam=False):
    trades = []
    in_pos = False
    entry_idx = 0
    pos_side = 0
    entry_price = 0.0
    last_loss_side = 0
    last_loss_bar = -999
    
    current_sl = 0.0
    peak_profit = 0.0
    trailing_active = False
    
    for i in range(len(oos_df) - 48):
        if not in_pos:
            c_pred = preds[i]
            c_prob = np.max(probs[i])
            
            if c_pred != 0 and c_prob >= 0.52:
                # Anti-spam check
                if use_antispam and c_pred == last_loss_side and (i - last_loss_bar < 14):
                    continue
                    
                in_pos = True
                entry_idx = i
                pos_side = c_pred # 1 for BUY, 2 for SELL
                entry_price = oos_df['close'].iloc[i]
                current_sl = sl_init
                peak_profit = 0.0
                trailing_active = False
        else:
            # Posisi aktif, cek bar per bar
            bars_held = i - entry_idx
            curr_bar = oos_df.iloc[i]
            
            # Cek PnL di bar ini
            if pos_side == 1: # BUY
                high_pnl = curr_bar['high'] - entry_price
                low_pnl = curr_bar['low'] - entry_price
                close_pnl = curr_bar['close'] - entry_price
            else: # SELL
                high_pnl = entry_price - curr_bar['low']
                low_pnl = entry_price - curr_bar['high']
                close_pnl = entry_price - curr_bar['close']
                
            # Update Peak
            if high_pnl > peak_profit:
                peak_profit = high_pnl
                
            # Trailing Stop Logic
            trade_closed = False
            exit_pnl = 0.0
            
            # Cek TP target
            if high_pnl >= target_tp:
                exit_pnl = target_tp
                trade_closed = True
            elif trail_trigger is not None:
                # Cek aktivasi trailing
                if not trailing_active and peak_profit >= trail_trigger:
                    trailing_active = True
                    current_sl = -(peak_profit - trail_dist) # floating profit minus dist
                elif trailing_active:
                    new_sl_pnl = peak_profit - trail_dist
                    # Cek apakah low_pnl tembus trailing stop
                    if low_pnl <= new_sl_pnl:
                        exit_pnl = max(0.50, new_sl_pnl)
                        trade_closed = True
                        
            # Cek initial SL
            if not trade_closed and low_pnl <= -sl_init:
                exit_pnl = -sl_init
                trade_closed = True
            elif not trade_closed and bars_held >= 48:
                exit_pnl = close_pnl
                trade_closed = True
                
            if trade_closed:
                st = 'WIN' if exit_pnl > 0 else 'LOSS'
                if st == 'LOSS':
                    last_loss_side = pos_side
                    last_loss_bar = i
                else:
                    last_loss_side = 0
                    
                trades.append({
                    'pnl': exit_pnl,
                    'status': st
                })
                in_pos = False
                
    df_t = pd.DataFrame(trades)
    n = len(df_t)
    w = len(df_t[df_t['pnl'] > 0])
    l = len(df_t[df_t['pnl'] <= 0])
    wr = w / n * 100 if n > 0 else 0
    pnl_tot = df_t['pnl'].sum()
    gross_w = df_t[df_t['pnl'] > 0]['pnl'].sum()
    gross_l = abs(df_t[df_t['pnl'] < 0]['pnl'].sum())
    pf = gross_w / gross_l if gross_l > 0 else 99.0
    
    cum = df_t['pnl'].cumsum()
    peak = cum.cummax()
    dd = (peak - cum).max()
    
    return n, w, l, round(wr, 2), round(pnl_tot, 2), round(pf, 2), round(dd, 2)

# Evaluasi Berbagai Skema di OOS 5.000 Candle
print("\n" + "="*95)
print("  EVALUASI KOMPARASI TRAILING STOP PADA DATA OOS 5.000 CANDLE M15 (BUKU BESAR)")
print("="*95)

oos_runs = [
    ("BASELINE PRO V27 (Fixed TP $20, SL $10, No Trail)", None, None, 20.0, 10.0, False),
    ("SOLUSI 1 (Target Realistis $12 + Anti-Spam, No Trail)", None, None, 12.0, 10.0, True),
    ("TRAILING MODERAT (Trigger +$8, Trail $4, TP $20, No Anti-Spam)", 8.0, 4.0, 20.0, 10.0, False),
    ("TRAILING MODERAT + ANTI-SPAM (Trigger +$8, Trail $4, TP $20)", 8.0, 4.0, 20.0, 10.0, True),
    ("TRAILING KONS (Trigger +$10, Trail $5, TP $20, + Anti-Spam)", 10.0, 5.0, 20.0, 10.0, True),
    ("LOCK BEP (Trigger +$8, Kunci SL +$0.50, TP $20, + Anti-Spam)", 8.0, 999.0, 20.0, 10.0, True)
]

res_oos = []
for label, trig, dist, tp, sl, antispam in oos_runs:
    n, w, l, wr, pnl, pf, dd = simulate_oos_with_trailing(trig, dist, tp, sl, antispam)
    res_oos.append({
        'Skema': label,
        'Trades': n,
        'Win': w,
        'Loss': l,
        'WR (%)': wr,
        'Net PnL ($)': pnl,
        'PF': pf,
        'Max DD ($)': dd
    })

print(pd.DataFrame(res_oos).to_string(index=False))
