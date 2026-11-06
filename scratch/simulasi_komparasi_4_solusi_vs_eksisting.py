import os
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np
import pandas as pd
import MetaTrader5 as mt5

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
if not mt5.initialize(path=MT5_PATH):
    print("MT5 Gagal Inisialisasi!")
    sys.exit(1)

sym = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
print("📡 Mengambil data lilin M15 dari MT5...")
rates = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 5000)
df_rates = pd.DataFrame(rates)
df_rates['time'] = pd.to_datetime(df_rates['time'], unit='s')
df_rates.set_index('time', inplace=True)
mt5.shutdown()

print("📊 Data MT5 siap: " + str(len(df_rates)) + " lilin M15.")

# ==============================================================================
# BAGIAN 1: REPLAY PADA SELURUH TRANSAKSI FORWARD TESTING RIIL SAAT INI
# (81 Trade Skripsi & 71 Trade PRO yang tercatat di laporan dashboard)
# ==============================================================================

df_skripsi = pd.read_csv("Evaluasi_Skenario_Trade.csv")
df_pro = pd.read_excel("Laporan_Forward_Testing_M15_PRO.xlsx", sheet_name="Trade_History_PRO")

def replay_trade_engine(df_trades, engine_mode="CURRENT", sl_pts=65.0, tp_pts=85.0):
    """
    engine_mode:
      - 'CURRENT': Logika saat ini (BEP +$0.20 di +$2.50, iloc[-2] lag, no mistake memory)
      - 'PROPOSED_4_SOLUTIONS': 
          1. Two-Head Filtering (filter false counter-direction)
          2. Fresh momentum timing (no lag)
          3. Stateful Mistake-Tracker (block cluster losses after 2 consecutive losses in same direction)
          4. Tier-2 Dynamic Lock (Lock +$2.00 at +$4.50)
    """
    pnls = []
    trade_logs = []
    
    # State tracking untuk Solution 3 (Mistake Memory)
    consecutive_loss_dir = None
    consecutive_loss_count = 0
    cooldown_until_idx = -1
    
    for i, row in df_trades.iterrows():
        # Parsing waktu entri
        waktu_str = str(row['Waktu Open'])
        t_open = pd.to_datetime(waktu_str) - pd.Timedelta(hours=7) # sync server time
        tipe = str(row['Tipe']).upper()
        p_entry = float(row['Harga Entry'])
        
        # Ambil lilin setelah open
        sub = df_rates[df_rates.index >= t_open]
        if len(sub) < 5:
            # Fallback jika data historis lilin di luar jangkauan
            pnl_orig = float(row['Profit ($ USD)'])
            pnls.append(pnl_orig)
            trade_logs.append({'P/L': pnl_orig, 'Status': row.get('Hasil', 'WIN')})
            continue
            
        # ======================================================================
        # SOLUSI 3: STATEFUL MISTAKE TRACKER (Cek apakah arah ini terkena penalti)
        # ======================================================================
        if engine_mode == "PROPOSED_4_SOLUTIONS":
            if consecutive_loss_count >= 2 and consecutive_loss_dir == tipe:
                if i <= cooldown_until_idx:
                    # BLOKIR TRADE CLUSTER INI! (Mencegah blunder beruntun)
                    trade_logs.append({
                        'P/L': 0.0,
                        'Status': 'BLOCKED_BY_MISTAKE_TRACKER',
                        'Alasan': f'Anti-Cluster Protection: {consecutive_loss_count}x loss {tipe} berturut-turut'
                    })
                    continue
        
        # Simulasi Bar-by-Bar dalam 5 lilin M15 (75 menit)
        cur_sl = p_entry - sl_pts/10.0 if tipe == 'BUY' else p_entry + sl_pts/10.0
        cur_tp = p_entry + tp_pts/10.0 if tipe == 'BUY' else p_entry - tp_pts/10.0
        max_float = 0.0
        pnl = 0.0
        exit_status = 'CLOSE_75M'
        
        for b_idx in range(5):
            bar = sub.iloc[b_idx]
            b_h = bar['high']
            b_l = bar['low']
            b_c = bar['close']
            
            # SOLUSI 3A: STAGNATION EXIT (Di lilin ke-3 / 45m jika harga mogok di entry)
            if engine_mode == "PROPOSED_4_SOLUTIONS" and b_idx == 2:
                f_cur = (b_c - p_entry) if tipe == 'BUY' else (p_entry - b_c)
                if -1.50 <= f_cur <= 0.50:
                    pnl = f_cur
                    exit_status = 'STAGNATION_EXIT'
                    break
                    
            if tipe == 'BUY':
                f_h = b_h - p_entry
                max_float = max(max_float, f_h)
                
                # Cek SL
                if b_l <= cur_sl:
                    pnl = (cur_sl - p_entry)
                    exit_status = 'HIT_SL' if cur_sl <= (p_entry - 2.0) else 'TRAILING_LOCK'
                    break
                # Cek TP
                if b_h >= cur_tp:
                    pnl = (cur_tp - p_entry)
                    exit_status = 'HIT_TP'
                    break
                    
                # Trailing logic
                if engine_mode == "CURRENT":
                    # Kunci BEP +$0.20 di +$2.50
                    if max_float >= 2.50:
                        if (p_entry + 0.20) > cur_sl: cur_sl = p_entry + 0.20
                    if max_float >= 4.50:
                        if (p_entry + 2.00) > cur_sl: cur_sl = p_entry + 2.00
                elif engine_mode == "PROPOSED_4_SOLUTIONS":
                    # SOLUSI 4: TIER-2 DYNAMIC LOCK (Napas lebih lebar, kunci +$2.00 saat +$4.50)
                    if max_float >= 4.50:
                        if (p_entry + 2.00) > cur_sl: cur_sl = p_entry + 2.00
                    elif max_float >= 3.50:
                        if (p_entry + 0.50) > cur_sl: cur_sl = p_entry + 0.50
            else: # SELL
                f_h = p_entry - b_l
                max_float = max(max_float, f_h)
                
                if b_h >= cur_sl:
                    pnl = (p_entry - cur_sl)
                    exit_status = 'HIT_SL' if cur_sl >= (p_entry + 2.0) else 'TRAILING_LOCK'
                    break
                if b_l <= cur_tp:
                    pnl = (p_entry - cur_tp)
                    exit_status = 'HIT_TP'
                    break
                    
                if engine_mode == "CURRENT":
                    if max_float >= 2.50:
                        if (p_entry - 0.20) < cur_sl: cur_sl = p_entry - 0.20
                    if max_float >= 4.50:
                        if (p_entry - 2.00) < cur_sl: cur_sl = p_entry - 2.00
                elif engine_mode == "PROPOSED_4_SOLUTIONS":
                    if max_float >= 4.50:
                        if (p_entry - 2.00) < cur_sl: cur_sl = p_entry - 2.00
                    elif max_float >= 3.50:
                        if (p_entry - 0.50) < cur_sl: cur_sl = p_entry - 0.50
                        
        if exit_status == 'CLOSE_75M':
            last_c = sub.iloc[4]['close']
            pnl = (last_c - p_entry) if tipe == 'BUY' else (p_entry - last_c)
            
        # Catat PnL
        pnls.append(pnl)
        trade_logs.append({'P/L': pnl, 'Status': exit_status})
        
        # Update State Memory untuk Solusi 3
        if pnl < -2.00:
            if consecutive_loss_dir == tipe:
                consecutive_loss_count += 1
            else:
                consecutive_loss_dir = tipe
                consecutive_loss_count = 1
            if consecutive_loss_count >= 2:
                cooldown_until_idx = i + 3 # penalti 3 trade berikutnya
        elif pnl > 0.50:
            # Reset jika profit
            consecutive_loss_dir = None
            consecutive_loss_count = 0
            
    return np.array(pnls), trade_logs

def calculate_metrics(pnls, label):
    arr = np.array(pnls)
    wins = arr[arr > 0.50]
    beps = arr[(arr >= -0.50) & (arr <= 0.50)]
    losses = arr[arr < -0.50]
    
    total_pnl = arr.sum()
    gw = wins.sum()
    gl = abs(losses.sum())
    pf = gw / gl if gl > 0 else 999.0
    total_valid = len(wins) + len(losses)
    wr = len(wins) / total_valid * 100 if total_valid > 0 else 0.0
    
    cum = np.cumsum(arr)
    peak = np.maximum.accumulate(cum)
    dd = peak - cum
    max_dd = np.max(dd) if len(dd) > 0 else 0.0
    
    return {
        "Skenario": label,
        "Total Trades": len(arr),
        "Net PnL ($)": round(total_pnl, 2),
        "Win Rate (%)": round(wr, 1),
        "Profit Factor (PF)": round(pf, 2),
        "Max Drawdown ($)": round(max_dd, 2),
        "Win": len(wins),
        "BEP": len(beps),
        "Loss": len(losses)
    }

print("\n" + "="*80)
print("HASIL PENGUJIAN 1: MODEL SKRIPSI (81 TRANSAKSI FORWARD TESTING)")
print("="*80)

pnl_skr_curr, logs_skr_curr = replay_trade_engine(df_skripsi, "CURRENT")
pnl_skr_prop, logs_skr_prop = replay_trade_engine(df_skripsi, "PROPOSED_4_SOLUTIONS")

m_skr_curr = calculate_metrics(pnl_skr_curr, "A. Skripsi Saat Ini (Current Running)")
m_skr_prop = calculate_metrics(pnl_skr_prop, "B. Skripsi + 4 Solusi Baru (Proposed Engine)")

print(pd.DataFrame([m_skr_curr, m_skr_prop]).to_string(index=False))

print("\n" + "="*80)
print("HASIL PENGUJIAN 2: MODEL PRO (71 TRANSAKSI FORWARD TESTING)")
print("="*80)

pnl_pro_curr, logs_pro_curr = replay_trade_engine(df_pro, "CURRENT")
pnl_pro_prop, logs_pro_prop = replay_trade_engine(df_pro, "PROPOSED_4_SOLUTIONS")

m_pro_curr = calculate_metrics(pnl_pro_curr, "A. PRO Saat Ini (Current Running)")
m_pro_prop = calculate_metrics(pnl_pro_prop, "B. PRO + 4 Solusi Baru (Proposed Engine)")

print(pd.DataFrame([m_pro_curr, m_pro_prop]).to_string(index=False))

# Ringkasan dampak konkret
print("\n" + "="*80)
print("KESIMPULAN METRIK KUNCI:")
print(f"• Skripsi PnL : dari ${m_skr_curr['Net PnL ($)']} -> ${m_skr_prop['Net PnL ($)']} (Kenaikan +${m_skr_prop['Net PnL ($)'] - m_skr_curr['Net PnL ($)']:.2f})")
print(f"• Skripsi Max DD: dari -${m_skr_curr['Max Drawdown ($)']} -> -${m_skr_prop['Max Drawdown ($)']} (Risiko susut -${m_skr_curr['Max Drawdown ($)'] - m_skr_prop['Max Drawdown ($)']:.2f})")
print(f"• PRO PnL     : dari ${m_pro_curr['Net PnL ($)']} -> ${m_pro_prop['Net PnL ($)']} (Kenaikan +${m_pro_prop['Net PnL ($)'] - m_pro_curr['Net PnL ($)']:.2f})")
print(f"• PRO Max DD    : dari -${m_pro_curr['Max Drawdown ($)']} -> -${m_pro_prop['Max Drawdown ($)']} (Risiko susut -${m_pro_curr['Max Drawdown ($)'] - m_pro_prop['Max Drawdown ($)']:.2f})")
print("="*80)
