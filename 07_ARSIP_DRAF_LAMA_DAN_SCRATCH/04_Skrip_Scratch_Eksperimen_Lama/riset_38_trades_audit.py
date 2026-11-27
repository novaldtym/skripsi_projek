import os, sys, datetime
sys.path.insert(0, os.path.abspath('.'))
sys.path.insert(0, 'd:/SKRIPSI INFORMATIKA')
import pandas as pd
import numpy as np
import MetaTrader5 as mt5

if not mt5.initialize():
    print("MT5 Init Failed")
    sys.exit(1)

df = pd.read_excel('Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx', sheet_name='Trade Log Skripsi 65F (v5.2)')
with open('bot_m15_daemon.log', 'r', encoding='utf-8', errors='ignore') as f:
    log_content = f.read()

import re
probs = []
for idx, row in df.iterrows():
    ticket = str(int(row['Ticket Posisi']))
    match = re.search(r'Ticket: #' + ticket, log_content)
    prob_val = None
    p_buy, p_sell, p_noise = None, None, None
    if match:
        pos = match.start()
        sub = log_content[max(0, pos-500):pos]
        # Check Lilin M15 Tertutup
        c_match = re.findall(r'AI 3-Class -> Buy: ([\d\.]+)%, Sell: ([\d\.]+)%, Noise: ([\d\.]+)%', sub)
        if c_match:
            p_buy, p_sell, p_noise = float(c_match[-1][0]), float(c_match[-1][1]), float(c_match[-1][2])
        prob_matches = re.findall(r'Prob\s+([\d\.]+)%', sub)
        if prob_matches:
            prob_val = float(prob_matches[-1])
    probs.append({'prob': prob_val, 'buy': p_buy, 'sell': p_sell, 'noise': p_noise})

df['prob'] = [p['prob'] for p in probs]
df['p_buy'] = [p['buy'] for p in probs]
df['p_sell'] = [p['sell'] for p in probs]
df['p_noise'] = [p['noise'] for p in probs]

# Inspect all 18 losses
df_loss = df[df['Hasil'] == 'LOSS'].copy()
print(f"Total Loss Trades: {len(df_loss)}")

# For each loss trade, get M15 price action following the entry
sym = "XAUUSD" if mt5.symbol_info("XAUUSD") else "XAUUSDm"

audit_rows = []
for idx, row in df_loss.iterrows():
    t_open = pd.to_datetime(row['Waktu Open'])
    t_close = pd.to_datetime(row['Waktu Close'])
    ttype = row['Tipe']
    p_entry = row['Harga Entry']
    p_sl = row['Stop Loss (SL)']
    p_tp = row['Take Profit (TP)']
    p_exit = row['Harga Exit']
    
    # Copy M15 rates from MT5 around t_open
    # Convert t_open to UTC (since MT5 uses UTC timestamps)
    # WIB is UTC+7, so UTC = WIB - 7h
    t_utc = t_open - pd.Timedelta(hours=7)
    utc_sec = int(t_utc.timestamp())
    rates = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 1000)
    
    rates_df = pd.DataFrame(rates)
    rates_df['time_dt'] = pd.to_datetime(rates_df['time'], unit='s')
    
    # Find bar index closest to t_utc
    sub_rates = rates_df[rates_df['time_dt'] >= t_utc].head(12) # next 12 bars (3 hours)
    
    # Max favorable and adverse excursion
    if len(sub_rates) > 0:
        if ttype == 'BUY':
            max_fav = sub_rates['high'].max() - p_entry
            max_adv = p_entry - sub_rates['low'].min()
            # Did price reach TP within 12 bars?
            reached_tp_eventually = (sub_rates['high'].max() >= p_tp)
            # If we reversed direction to SELL, would it hit TP?
            opp_tp = p_entry - 8.50
            opp_sl = p_entry + 6.50
            opp_win = False
            for _, b in sub_rates.iterrows():
                if b['high'] >= opp_sl:
                    opp_win = False
                    break
                if b['low'] <= opp_tp:
                    opp_win = True
                    break
        else:
            max_fav = p_entry - sub_rates['low'].min()
            max_adv = sub_rates['high'].max() - p_entry
            reached_tp_eventually = (sub_rates['low'].min() <= p_tp)
            opp_tp = p_entry + 8.50
            opp_sl = p_entry - 6.50
            opp_win = False
            for _, b in sub_rates.iterrows():
                if b['low'] <= opp_sl:
                    opp_win = False
                    break
                if b['high'] >= opp_tp:
                    opp_win = True
                    break
    else:
        max_fav = 0
        max_adv = 0
        reached_tp_eventually = False
        opp_win = False

    audit_rows.append({
        'Trade_Ke': row['Trade Ke-'],
        'Ticket': row['Ticket Posisi'],
        'Waktu_Open': str(t_open)[5:16],
        'Tipe': ttype,
        'Entry': p_entry,
        'SL': p_sl,
        'TP': p_tp,
        'P_AI': row['prob'],
        'P_Noise': row['p_noise'],
        'Max_Fav': round(max_fav, 2),
        'Max_Adv': round(max_adv, 2),
        'TP_Later': reached_tp_eventually,
        'Opp_Win': opp_win
    })

audit_df = pd.DataFrame(audit_rows)
print("\n=== AUDIT 18 LOSS TRADES ===")
print(audit_df.to_string())

print(f"\nLosses where price EVENTUALLY hit original TP (SL was premature noise): {audit_df['TP_Later'].sum()}")
print(f"Losses where OPPOSITE direction was the true winning move: {audit_df['Opp_Win'].sum()}")

mt5.shutdown()
