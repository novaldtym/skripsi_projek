import sys, os, time, datetime
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import MetaTrader5 as mt5
import pandas as pd
import numpy as np
import joblib

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.append(BASE_DIR)
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"

# Muat model skripsi 65 fitur kanonikal
model_path = os.path.join(BASE_DIR, "model_m15_zone_integrated_50.pkl")
model = joblib.load(model_path)

if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("Gagal MT5")
        sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"

# Ambil data candle M15 2 hari terakhir (sekitar 200 candle)
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 350)
rates_h1 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 600)
rates_h4 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 600)
try: rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 600)
except Exception: rates_dxy = None
mt5.shutdown()

df_m = pd.DataFrame(rates_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(rates_h1) if rates_h1 is not None else None
if df_1 is not None: df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(rates_h4) if rates_h4 is not None else None
if df_4 is not None: df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_x = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_x is not None: df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

# Ekstrak 65 fitur
from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65

df_feats = extract_65_features(df_m, df_1, df_4, df_x)

print(f"Candle dievaluasi: {len(df_feats)} dari {df_feats.index[0]} sampai {df_feats.index[-1]}")

# Mari kita jalankan simulasi komparasi pada 150 candle terakhir (sekitar 38 jam terakhir):
# Model Asli vs Model + Institutional Guard Rules (Spike Guard + Post-SL Cooldown + Realistic TP $4.50 / SL $4.50 / Lock $2.20->$0.50)

def simulate_system(use_guard=False, tp_val=8.50, sl_val=6.50):
    trades = []
    holding = None
    sl_cooldown_dir = None
    sl_cooldown_bars = 0
    
    start_bar = len(df_feats) - 150
    for i in range(start_bar, len(df_feats) - 5):
        row = df_feats.iloc[i]
        bar_time = df_feats.index[i]
        close_p = row['close']
        high_p = row['high']
        low_p = row['low']
        
        # Kelola posisi aktif jika ada
        if holding is not None:
            pos_type, entry_p, entry_time, tp_p, sl_p, peak_p = holding
            fut_high = high_p
            fut_low = low_p
            
            # Update peak
            if pos_type == "BUY":
                cur_float = fut_high - entry_p
                if fut_high > peak_p: peak_p = fut_high
                
                # Dynamic Trailing Lock jika use_guard
                if use_guard:
                    # Tier 1: Float >= 2.20 -> Kunci BEP +0.50
                    if (peak_p - entry_p) >= 2.20 and sl_p < (entry_p + 0.50):
                        sl_p = entry_p + 0.50
                    # Tier 2: Float >= 3.50 -> Kunci +2.00
                    if (peak_p - entry_p) >= 3.50 and sl_p < (entry_p + 2.00):
                        sl_p = entry_p + 2.00
                
                # Check exit
                if fut_low <= sl_p:
                    # Hit SL / Lock
                    pnl = sl_p - entry_p
                    trades.append({'time': entry_time, 'type': 'BUY', 'entry': entry_p, 'exit': sl_p, 'pnl': pnl, 'reason': 'SL/Lock'})
                    if pnl < 0:
                        sl_cooldown_dir = "BUY"
                        sl_cooldown_bars = 2
                    holding = None
                elif fut_high >= tp_p:
                    # Hit TP
                    pnl = tp_p - entry_p
                    trades.append({'time': entry_time, 'type': 'BUY', 'entry': entry_p, 'exit': tp_p, 'pnl': pnl, 'reason': 'TP'})
                    holding = None
                else:
                    holding = (pos_type, entry_p, entry_time, tp_p, sl_p, peak_p)
            else: # SELL
                cur_float = entry_p - fut_low
                if fut_low < peak_p: peak_p = fut_low
                
                if use_guard:
                    if (entry_p - peak_p) >= 2.20 and sl_p > (entry_p - 0.50):
                        sl_p = entry_p - 0.50
                    if (entry_p - peak_p) >= 3.50 and sl_p > (entry_p - 2.00):
                        sl_p = entry_p - 2.00
                
                if fut_high >= sl_p:
                    pnl = entry_p - sl_p
                    trades.append({'time': entry_time, 'type': 'SELL', 'entry': entry_p, 'exit': sl_p, 'pnl': pnl, 'reason': 'SL/Lock'})
                    if pnl < 0:
                        sl_cooldown_dir = "SELL"
                        sl_cooldown_bars = 2
                    holding = None
                elif fut_low <= tp_p:
                    pnl = entry_p - tp_p
                    trades.append({'time': entry_time, 'type': 'SELL', 'entry': entry_p, 'exit': tp_p, 'pnl': pnl, 'reason': 'TP'})
                    holding = None
                else:
                    holding = (pos_type, entry_p, entry_time, tp_p, sl_p, peak_p)
        
        # Update cooldown
        if sl_cooldown_bars > 0:
            sl_cooldown_bars -= 1
            if sl_cooldown_bars == 0:
                sl_cooldown_dir = None
                
        # Cek evaluasi sinyal jika tidak sedang pegang posisi
        if holding is None:
            feat_vec = df_feats[FEATURES_65].iloc[i:i+1]
            probs = model.predict_proba(feat_vec)[0]
            p_noise = probs[0] * 100
            p_buy = probs[1] * 100
            p_sell = probs[2] * 100
            
            sig = None
            if p_buy >= 42.0 and p_buy > p_sell and p_buy > p_noise:
                sig = "BUY"
            elif p_sell >= 42.0 and p_sell > p_buy and p_sell > p_noise:
                sig = "SELL"
                
            if sig:
                # Jika use_guard, periksa filter kelembagaan (Institutional Guards)
                allow_entry = True
                
                if use_guard:
                    # 1. Cooldown Guard
                    if sl_cooldown_dir == sig:
                        allow_entry = False
                    
                    # 2. Spike Exhaustion Guard (Lilin body > 12.0 USD)
                    prev_body = abs(row['close'] - row['open'])
                    if prev_body > 11.0:
                        allow_entry = False
                    
                    # 3. Zonal Filter (Discount / Premium)
                    # Beli jangan di pucuk resistance, Jual jangan di dasar support
                    dist_res = row['Dist_Resistance']
                    dist_sup = row['Dist_Support']
                    if sig == "BUY" and dist_res < 0.0008: # Terlalu dekat ke atap resistance
                        allow_entry = False
                    if sig == "SELL" and dist_sup < 0.0008: # Terlalu dekat ke lantai support
                        allow_entry = False
                
                if allow_entry:
                    entry_p = close_p
                    tp_p = (entry_p + tp_val) if sig == "BUY" else (entry_p - tp_val)
                    sl_p = (entry_p - sl_val) if sig == "BUY" else (entry_p + sl_val)
                    holding = (sig, entry_p, bar_time, tp_p, sl_p, entry_p)

    return pd.DataFrame(trades)

df_status_quo = simulate_system(use_guard=False, tp_val=8.50, sl_val=6.50)
df_guarded    = simulate_system(use_guard=True, tp_val=4.50, sl_val=4.50)

print("\n" + "="*90)
print("📊 HASIL KOMPARASI PADA DATA RIIL 150 CANDLE TERAKHIR (TERMASUK MALAM INI):")
print("="*90)

def print_metrics(label, df_res):
    if df_res.empty:
        print(f"{label}: 0 Trade")
        return
    wins = len(df_res[df_res['pnl'] > 0.5])
    beps = len(df_res[(df_res['pnl'] >= 0.0) & (df_res['pnl'] <= 0.5)])
    losses = len(df_res[df_res['pnl'] < 0])
    total = len(df_res)
    wr = (wins / total) * 100
    pnl = df_res['pnl'].sum()
    gw = df_res[df_res['pnl'] > 0]['pnl'].sum()
    gl = abs(df_res[df_res['pnl'] < 0]['pnl'].sum())
    pf = gw / gl if gl > 0 else 999.0
    print(f"🔹 {label}:")
    print(f"   Total Trades: {total} | WIN: {wins} | LOSS: {losses} | BEP: {beps}")
    print(f"   Win Rate    : {wr:.1f}%")
    print(f"   Total PnL   : ${pnl:+.2f} USD")
    print(f"   Profit Factor: {pf:.2f}")
    print("   Detail Trades:")
    for idx, t in df_res.iterrows():
        print(f"     * {t['time']} | {t['type']} @ {t['entry']:.2f} -> {t['reason']} | PnL: ${t['pnl']:+.2f}")

print_metrics("1. SISTEM BERJALAN SAAT INI (TP $8.50 / SL $6.50 - Tanpa Guard)", df_status_quo)
print()
print_metrics("2. SISTEM REKOMENDASI BARU (TP $4.50 / SL $4.50 + Spike & Cooldown Guard + Trailing Lock)", df_guarded)

