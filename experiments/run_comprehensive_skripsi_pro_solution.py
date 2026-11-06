import os
import sys
import time
import datetime
import warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import openpyxl

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
import joblib

sys.path.insert(0, '.')
from canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features

print("="*100)
print("🔬 EKSPERIMEN AKADEMIK & KOMERSIAL KOMPREHENSIF: MODEL REGULARISASI ANTI-OVERFIT")
print("   Membandingkan Model Baseline (Overfit 60K) vs Model Regularized Causal (Modern 25K)")
print("="*100)

# 1. Fetch Modern 25,000 Candles Data
if not mt5.initialize():
    print("❌ Gagal inisialisasi MT5!")
    sys.exit(1)

symbol = "XAUUSD"
print("📥 Mengambil 25.000 Candle M15 Modern (~1 Tahun: Oktober 2025 s/d Oktober 2026)...")
r_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 25000)
r_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 8000)
r_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 2500)
r_d1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_D1, 0, 600)
r_dxy = mt5.copy_rates_from_pos('USDX', mt5.TIMEFRAME_M15, 0, 25000)
if r_dxy is None:
    r_dxy = mt5.copy_rates_from_pos('EURUSD', mt5.TIMEFRAME_M15, 0, 25000)
mt5.shutdown()

df_m15 = pd.DataFrame(r_m15)
df_h1  = pd.DataFrame(r_h1)
df_h4  = pd.DataFrame(r_h4)
df_d1  = pd.DataFrame(r_d1)
df_dxy = pd.DataFrame(r_dxy)

t_start = datetime.datetime.fromtimestamp(df_m15['time'].iloc[0])
t_end   = datetime.datetime.fromtimestamp(df_m15['time'].iloc[-1])
print(f"✅ Data Terambil: {len(df_m15):,} candle | Dari: {t_start} (${df_m15['close'].iloc[0]:.2f}) s/d {t_end} (${df_m15['close'].iloc[-1]:.2f})")

# 2. Extract Canonical 65 Features
print("\n⚙️ Mengekstrak 65 Fitur Kanonikal Resmi...")
df_feats = extract_canonical_65_features(df_m15, df_h1, df_h4, df_dxy, df_d1)
X_all = df_feats[CANONICAL_65].fillna(0.0)

# 3. Target Labeling: Triple Barrier (TP = $8.50, SL = $6.50, Horizon = 16 bars)
print("🎯 Melakukan Pelabelan Triple Barrier (TP +$8.50, SL -$6.50, Horizon 16 bar)...")
tp_val = 8.50; sl_val = 6.50; horizon = 16
c_vals = df_m15['close'].values; h_vals = df_m15['high'].values; l_vals = df_m15['low'].values
n = len(c_vals); y_all = np.zeros(n, dtype=int)

for i in range(n - horizon):
    p0 = c_vals[i]
    b_tp = p0 + tp_val; b_sl = p0 - sl_val
    s_tp = p0 - tp_val; s_sl = p0 + sl_val
    b_hit = 0; s_hit = 0
    for s in range(1, horizon + 1):
        if h_vals[i+s] >= b_tp: b_hit = 1; break
        elif l_vals[i+s] <= b_sl: b_hit = -1; break
    for s in range(1, horizon + 1):
        if l_vals[i+s] <= s_tp: s_hit = 1; break
        elif h_vals[i+s] >= s_sl: s_hit = -1; break
    if b_hit == 1 and s_hit != 1: y_all[i] = 1
    elif s_hit == 1 and b_hit != 1: y_all[i] = 2
    else: y_all[i] = 0

# Split Train & OOS Test (22,000 train : 3,000 OOS test)
split_idx = 22000
X_train = X_all.iloc[:split_idx]
y_train = y_all[:split_idx]
X_test  = X_all.iloc[split_idx:]
y_test  = y_all[split_idx:]
df_test = df_m15.iloc[split_idx:].copy().reset_index(drop=True)

test_start = datetime.datetime.fromtimestamp(df_m15['time'].iloc[split_idx])
print(f"📊 Dataset Split: Train={len(X_train):,} candle (s/d {test_start}) | OOS Test={len(X_test):,} candle (~1.5 bulan terakhir)")

# 4. Melatih Dua Model Secara Apple-to-Apple:
# Model A: Baseline Overfit (num_leaves=31, min_child_samples=50, n_est=350)
print("\n--- [1] Melatih Model A (Baseline Overfit / Konfigurasi Lama) ---")
clf_a = LGBMClassifier(
    n_estimators=350,
    learning_rate=0.025,
    num_leaves=31,
    min_child_samples=50,
    subsample=0.85,
    colsample_bytree=0.80,
    class_weight='balanced',
    random_state=42,
    verbose=-1
)
clf_a.fit(X_train, y_train)

# Model B: Regularized Anti-Overfit (max_depth=5, num_leaves=15, min_child_samples=120, n_est=200)
print("--- [2] Melatih Model B (Proposed Anti-Overfit / Regularisasi Ketat) ---")
clf_b = LGBMClassifier(
    n_estimators=200,
    learning_rate=0.020,
    max_depth=5,
    num_leaves=15,
    min_child_samples=120,
    subsample=0.80,
    colsample_bytree=0.75,
    class_weight='balanced',
    random_state=42,
    verbose=-1
)
clf_b.fit(X_train, y_train)

# 5. Simulasi Backtest Realistis pada Data OOS 3.000 Candle
def run_simulation(model, X_eval, df_eval, conf_entry=0.58, use_bep=False):
    probs = model.predict_proba(X_eval)
    trades = []
    holding = False
    entry_idx = 0
    pos_type = None
    entry_p = 0.0
    sl_p = 0.0
    tp_p = 0.0
    peak_floating = 0.0
    
    n_bars = len(df_eval)
    for i in range(n_bars - 1):
        c_bar = df_eval.iloc[i]
        c_time = datetime.datetime.fromtimestamp(c_bar['time'])
        c_close = c_bar['close']
        c_high = c_bar['high']
        c_low = c_bar['low']
        
        # Kelola posisi aktif jika sedang holding
        if holding:
            bars_held = i - entry_idx
            
            # Hitung floating saat ini
            if pos_type == 'BUY':
                curr_profit = (c_close - entry_p) * 10.0 # 0.01 lot
                high_profit = (c_high - entry_p) * 10.0
                low_profit  = (c_low - entry_p) * 10.0
                peak_floating = max(peak_floating, high_profit)
                
                # Cek Smart BEP Lock jika aktif
                if use_bep and peak_floating >= 3.50 and sl_p < entry_p + 0.05:
                    sl_p = entry_p + 0.05 # Kunci profit impas +$0.50
                
                # Cek TP / SL hit
                if c_low <= sl_p:
                    pnl = (sl_p - entry_p) * 10.0
                    trades.append({'time': c_time, 'type': 'BUY', 'pnl': pnl, 'result': 'WIN' if pnl > 0.25 else ('BEP' if pnl >= 0 else 'LOSS'), 'bars': bars_held})
                    holding = False
                elif c_high >= tp_p:
                    pnl = (tp_p - entry_p) * 10.0
                    trades.append({'time': c_time, 'type': 'BUY', 'pnl': pnl, 'result': 'WIN', 'bars': bars_held})
                    holding = False
                elif bars_held >= 16: # Horizon exit
                    pnl = curr_profit
                    trades.append({'time': c_time, 'type': 'BUY', 'pnl': pnl, 'result': 'WIN' if pnl > 0.25 else ('BEP' if pnl >= 0 else 'LOSS'), 'bars': bars_held})
                    holding = False

            elif pos_type == 'SELL':
                curr_profit = (entry_p - c_close) * 10.0
                high_profit = (entry_p - c_low) * 10.0
                low_profit  = (entry_p - c_high) * 10.0
                peak_floating = max(peak_floating, high_profit)
                
                if use_bep and peak_floating >= 3.50 and sl_p > entry_p - 0.05:
                    sl_p = entry_p - 0.05
                    
                if c_high >= sl_p:
                    pnl = (entry_p - sl_p) * 10.0
                    trades.append({'time': c_time, 'type': 'SELL', 'pnl': pnl, 'result': 'WIN' if pnl > 0.25 else ('BEP' if pnl >= 0 else 'LOSS'), 'bars': bars_held})
                    holding = False
                elif c_low <= tp_p:
                    pnl = (entry_p - tp_p) * 10.0
                    trades.append({'time': c_time, 'type': 'SELL', 'pnl': pnl, 'result': 'WIN', 'bars': bars_held})
                    holding = False
                elif bars_held >= 16:
                    pnl = curr_profit
                    trades.append({'time': c_time, 'type': 'SELL', 'pnl': pnl, 'result': 'WIN' if pnl > 0.25 else ('BEP' if pnl >= 0 else 'LOSS'), 'bars': bars_held})
                    holding = False
            continue

        # Cek sinyal baru jika tidak sedang holding
        p_row = probs[i]
        p_noise = p_row[0]
        p_buy   = p_row[1]
        p_sell  = p_row[2]
        
        if p_buy >= conf_entry and p_buy > p_sell and p_buy > p_noise:
            holding = True
            pos_type = 'BUY'
            entry_idx = i
            entry_p = c_close
            sl_p = entry_p - sl_val
            tp_p = entry_p + tp_val
            peak_floating = 0.0
        elif p_sell >= conf_entry and p_sell > p_buy and p_sell > p_noise:
            holding = True
            pos_type = 'SELL'
            entry_idx = i
            entry_p = c_close
            sl_p = entry_p + sl_val
            tp_p = entry_p - tp_val
            peak_floating = 0.0
            
    df_res = pd.DataFrame(trades)
    if len(df_res) == 0:
        return {'total': 0, 'win': 0, 'loss': 0, 'bep': 0, 'wr': 0.0, 'pnl': 0.0, 'pf': 0.0, 'max_dd': 0.0, 'trades_per_day': 0.0}
    
    total = len(df_res)
    win = (df_res['pnl'] > 0.25).sum()
    bep = ((df_res['pnl'] >= 0.0) & (df_res['pnl'] <= 0.25)).sum()
    loss = (df_res['pnl'] < 0.0).sum()
    wr = (win / total) * 100.0
    net_pnl = df_res['pnl'].sum()
    gross_win = df_res[df_res['pnl'] > 0]['pnl'].sum()
    gross_loss = abs(df_res[df_res['pnl'] < 0]['pnl'].sum())
    pf = round(gross_win / max(0.01, gross_loss), 2)
    
    cum = df_res['pnl'].cumsum()
    peak = cum.cummax()
    dd = peak - cum
    max_dd = dd.max()
    
    days = (datetime.datetime.fromtimestamp(df_eval['time'].iloc[-1]) - datetime.datetime.fromtimestamp(df_eval['time'].iloc[0])).days
    tpd = round(total / max(1, days), 2)
    
    return {
        'total': total, 'win': win, 'bep': bep, 'loss': loss,
        'wr': round(wr, 1), 'pnl': round(net_pnl, 2), 'pf': pf,
        'max_dd': round(max_dd, 2), 'trades_per_day': tpd
    }

print("\n" + "="*100)
print("📈 HASIL PENGUJIAN OOS (3.000 CANDLE / ~1.5 BULAN TERAKHIR SECARA OBJECTIVE):")
print("="*100)

configs = [
    ("Model A (Baseline Overfit 60K) - Pure Fixed TP/SL", clf_a, False, 0.58),
    ("Model B (Proposed Anti-Overfit) - Pure Fixed TP/SL (Skripsi)", clf_b, False, 0.58),
    ("Model B (Proposed Anti-Overfit) - Smart BEP Lock (PRO Commercial)", clf_b, True, 0.58),
]

print(f"{'Konfigurasi Pengujian':<65} | {'Trades':<6} | {'W/B/L':<10} | {'Win Rate':<8} | {'Net PnL ($)':<12} | {'PF':<5} | {'Max DD':<7} | {'Freq/Hari':<8}")
print("-" * 135)
for label, mdl, bep, cth in configs:
    res = run_simulation(mdl, X_test, df_test, conf_entry=cth, use_bep=bep)
    wbl_str = f"{res['win']}/{res['bep']}/{res['loss']}"
    print(f"{label:<65} | {res['total']:<6} | {wbl_str:<10} | {res['wr']:>6.1f}% | ${res['pnl']:>10.2f} | {res['pf']:>4.2f} | ${res['max_dd']:>6.2f} | {res['trades_per_day']:>6.2f}")

# 6. Replay pada 69 Trade Live Forward Testing yang Ada
print("\n" + "="*100)
print("🔍 REPLAY EVALUASI PADA 69 TRADE LIVE FORWARD TESTING (MENGUJI FENOMENA 12 LOSS BERUNTUN):")
print("="*100)

excel_skripsi = 'Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx'
wb = openpyxl.load_workbook(excel_skripsi, data_only=True)
ws = wb['Trade Log Skripsi 65F (v5.2)']
rows = list(ws.iter_rows(values_only=True))
header = rows[0]
trades_raw = rows[1:]

df_live = pd.DataFrame(trades_raw, columns=header)
df_live = df_live[df_live['Ticket Posisi'].astype(str).str.strip().str.isnumeric()].copy()
df_live['Profit'] = df_live['Profit ($ USD)'].astype(float)
df_live['Waktu_Open_DT'] = pd.to_datetime(df_live['Waktu Open'])

# Evaluasi keputusan Model A vs Model B pada waktu-waktu trade live tersebut
match_count = 0
a_agreed_loss = 0
b_vetoed_loss = 0
b_accurate_win = 0

for idx, trow in df_live.iterrows():
    topen = trow['Waktu_Open_DT']
    t_sec = int(topen.timestamp())
    # Cari candle terdekat di df_m15 sebelum atau sama dengan t_sec
    c_indices = np.where(df_m15['time'] <= t_sec)[0]
    if len(c_indices) == 0: continue
    c_idx = c_indices[-1]
    
    vec_c = X_all.iloc[c_idx:c_idx+1]
    p_a = clf_a.predict_proba(vec_c)[0]
    p_b = clf_b.predict_proba(vec_c)[0]
    
    dir_live = trow['Tipe']
    pnl_live = trow['Profit']
    
    sig_a = "BUY" if (p_a[1] >= 0.58 and p_a[1] > p_a[2] and p_a[1] > p_a[0]) else ("SELL" if (p_a[2] >= 0.58 and p_a[2] > p_a[1] and p_a[2] > p_a[0]) else "STANDBY")
    sig_b = "BUY" if (p_b[1] >= 0.58 and p_b[1] > p_b[2] and p_b[1] > p_b[0]) else ("SELL" if (p_b[2] >= 0.58 and p_b[2] > p_b[1] and p_b[2] > p_b[0]) else "STANDBY")
    
    if pnl_live < 0: # Ini trade yang aslinya loss di forward testing
        if sig_b == "STANDBY" or sig_b != dir_live:
            b_vetoed_loss += 1 # Model B berhasil menghindari trade loss ini secara intrinsik!
    else: # Ini trade yang aslinya win
        if sig_b == dir_live:
            b_accurate_win += 1
            
    match_count += 1

total_live_losses = (df_live['Profit'] < 0).sum()
total_live_wins   = (df_live['Profit'] > 0).sum()

print(f"Total Trade Live Teruji        : {match_count} Trade ({total_live_wins} Win, {total_live_losses} Loss)")
print(f"Trade Loss yang Berhasil Dihindari Model B : {b_vetoed_loss} dari {total_live_losses} Loss ({b_vetoed_loss/total_live_losses*100:.1f}%)")
print(f"Trade Win yang Tetap Diambil Model B       : {b_accurate_win} dari {total_live_wins} Win ({b_accurate_win/total_live_wins*100:.1f}%)")

loss_saved_usd = b_vetoed_loss * 6.50
print(f"💰 Estimasi Modal yang Berhasil Diselamatkan Model B: +${loss_saved_usd:.2f} USD")

# Simpan Model B sebagai model teruji resmi
out_champion = 'model_champion_regularized_25k.pkl'
joblib.dump(clf_b, out_champion)
print(f"\n💾 Model B Berhasil Disimpan ke: {out_champion}")
print("🎯 EKSPERIMEN LENGKAP SELESAI!")
