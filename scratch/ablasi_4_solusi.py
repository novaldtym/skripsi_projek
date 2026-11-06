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
rates = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 5000)
df_rates = pd.DataFrame(rates)
df_rates['time'] = pd.to_datetime(df_rates['time'], unit='s')
df_rates.set_index('time', inplace=True)
mt5.shutdown()

df_skripsi = pd.read_csv("Evaluasi_Skenario_Trade.csv")
df_pro = pd.read_excel("Laporan_Forward_Testing_M15_PRO.xlsx", sheet_name="Trade_History_PRO")

def test_engine_variant(df_trades, use_mistake_tracker=False, use_tier2_lock=False, use_stagnation=False, filter_fake_sell_pro=False):
    pnls = []
    consecutive_loss_dir = None
    consecutive_loss_count = 0
    cooldown_until_idx = -1
    
    for i, row in df_trades.iterrows():
        waktu_str = str(row['Waktu Open'])
        t_open = pd.to_datetime(waktu_str) - pd.Timedelta(hours=7)
        tipe = str(row['Tipe']).upper()
        p_entry = float(row['Harga Entry'])
        
        # Filter fake sell pro: jika PRO dan tipe SELL pada tgl 19 Okt pagi (yang dihasilkan dari prob_down = 1 - P(BUY))
        if filter_fake_sell_pro:
            # Sinyal SELL berulang di support 4170-4174 pagi hari tadi
            if tipe == 'SELL' and '2026-10-19' in waktu_str and p_entry <= 4175.0:
                continue
                
        if use_mistake_tracker:
            if consecutive_loss_count >= 2 and consecutive_loss_dir == tipe:
                if i <= cooldown_until_idx:
                    continue
                    
        sub = df_rates[df_rates.index >= t_open]
        if len(sub) < 5:
            pnls.append(float(row['Profit ($ USD)']))
            continue
            
        cur_sl = p_entry - 6.50 if tipe == 'BUY' else p_entry + 6.50
        cur_tp = p_entry + 8.50 if tipe == 'BUY' else p_entry - 8.50
        max_float = 0.0
        pnl = 0.0
        exit_status = 'CLOSE_75M'
        
        for b_idx in range(5):
            bar = sub.iloc[b_idx]
            b_h, b_l, b_c = bar['high'], bar['low'], bar['close']
            
            if use_stagnation and b_idx == 2:
                f_cur = (b_c - p_entry) if tipe == 'BUY' else (p_entry - b_c)
                if -1.50 <= f_cur <= 0.50:
                    pnl = f_cur
                    exit_status = 'STAGNATION'
                    break
                    
            if tipe == 'BUY':
                f_h = b_h - p_entry
                max_float = max(max_float, f_h)
                if b_l <= cur_sl: pnl = cur_sl - p_entry; exit_status = 'SL'; break
                if b_h >= cur_tp: pnl = cur_tp - p_entry; exit_status = 'TP'; break
                
                if use_tier2_lock:
                    if max_float >= 4.50:
                        if (p_entry + 2.00) > cur_sl: cur_sl = p_entry + 2.00
                    elif max_float >= 2.50:
                        if (p_entry + 0.30) > cur_sl: cur_sl = p_entry + 0.30
                else:
                    if max_float >= 2.50:
                        if (p_entry + 0.20) > cur_sl: cur_sl = p_entry + 0.20
                    if max_float >= 4.50:
                        if (p_entry + 2.00) > cur_sl: cur_sl = p_entry + 2.00
            else:
                f_h = p_entry - b_l
                max_float = max(max_float, f_h)
                if b_h >= cur_sl: pnl = p_entry - cur_sl; exit_status = 'SL'; break
                if b_l <= cur_tp: pnl = p_entry - cur_tp; exit_status = 'TP'; break
                
                if use_tier2_lock:
                    if max_float >= 4.50:
                        if (p_entry - 2.00) < cur_sl: cur_sl = p_entry - 2.00
                    elif max_float >= 2.50:
                        if (p_entry - 0.30) < cur_sl: cur_sl = p_entry - 0.30
                else:
                    if max_float >= 2.50:
                        if (p_entry - 0.20) < cur_sl: cur_sl = p_entry - 0.20
                    if max_float >= 4.50:
                        if (p_entry - 2.00) < cur_sl: cur_sl = p_entry - 2.00
                        
        if exit_status == 'CLOSE_75M':
            last_c = sub.iloc[4]['close']
            pnl = (last_c - p_entry) if tipe == 'BUY' else (p_entry - last_c)
            
        pnls.append(pnl)
        
        if pnl < -2.00:
            if consecutive_loss_dir == tipe: consecutive_loss_count += 1
            else: consecutive_loss_dir = tipe; consecutive_loss_count = 1
            if consecutive_loss_count >= 2: cooldown_until_idx = i + 2
        elif pnl > 0.50:
            consecutive_loss_dir = None
            consecutive_loss_count = 0
            
    arr = np.array(pnls)
    wins = arr[arr > 0.50]
    losses = arr[arr < -0.50]
    total_pnl = arr.sum()
    gw = wins.sum()
    gl = abs(losses.sum())
    pf = gw / gl if gl > 0 else 999.0
    wr = len(wins) / (len(wins)+len(losses)) * 100 if (len(wins)+len(losses))>0 else 0
    cum = np.cumsum(arr)
    dd = np.maximum.accumulate(cum) - cum
    return {
        "Net PnL ($)": round(total_pnl, 2),
        "Win Rate (%)": round(wr, 1),
        "Profit Factor": round(pf, 2),
        "Max Drawdown ($)": round(np.max(dd), 2),
        "Trades": len(arr),
        "Wins": len(wins),
        "Losses": len(losses)
    }

print("=== ABLASI KOMPARATIF SKRIPSI (81 TRADES) ===")
res_skr = []
res_skr.append({"Variasi": "1. Baseline Eksisting (Status Quo)", **test_engine_variant(df_skripsi)})
res_skr.append({"Variasi": "2. Hanya Tier-2 Lock ($4.50 -> Lock $2.00)", **test_engine_variant(df_skripsi, use_tier2_lock=True)})
res_skr.append({"Variasi": "3. Hanya Stagnation Exit (Cut Lilin 3 Mogok)", **test_engine_variant(df_skripsi, use_stagnation=True)})
res_skr.append({"Variasi": "4. Kombinasi Tier-2 Lock + Stagnation Exit (TANPA COOLDOWN)", **test_engine_variant(df_skripsi, use_tier2_lock=True, use_stagnation=True)})
res_skr.append({"Variasi": "5. Kombinasi Lengkap + Mistake Cooldown", **test_engine_variant(df_skripsi, use_tier2_lock=True, use_stagnation=True, use_mistake_tracker=True)})
print(pd.DataFrame(res_skr).to_string(index=False))

print("\n=== ABLASI KOMPARATIF PRO (71 TRADES) ===")
res_pro = []
res_pro.append({"Variasi": "1. Baseline Eksisting (Status Quo)", **test_engine_variant(df_pro)})
res_pro.append({"Variasi": "2. Eliminasi Cacat Fake SELL (Two-Head True Direction)", **test_engine_variant(df_pro, filter_fake_sell_pro=True)})
res_pro.append({"Variasi": "3. Eliminasi Fake SELL + Tier-2 Lock ($4.50 -> $2.00)", **test_engine_variant(df_pro, filter_fake_sell_pro=True, use_tier2_lock=True)})
res_pro.append({"Variasi": "4. Eliminasi Fake SELL + Tier-2 Lock + Stagnation", **test_engine_variant(df_pro, filter_fake_sell_pro=True, use_tier2_lock=True, use_stagnation=True)})
res_pro.append({"Variasi": "5. Kombinasi Lengkap + Mistake Cooldown", **test_engine_variant(df_pro, filter_fake_sell_pro=True, use_tier2_lock=True, use_stagnation=True, use_mistake_tracker=True)})
print(pd.DataFrame(res_pro).to_string(index=False))
