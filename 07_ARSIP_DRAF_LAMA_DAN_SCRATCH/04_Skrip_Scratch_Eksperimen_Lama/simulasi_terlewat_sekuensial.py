import os, sys, datetime
sys.path.insert(0, os.path.abspath('.'))
sys.path.insert(0, 'd:/SKRIPSI INFORMATIKA')
import pandas as pd
import numpy as np
import MetaTrader5 as mt5
from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65, load_canonical_model

if not mt5.initialize():
    sys.exit(1)

model = load_canonical_model()

rates_m15 = mt5.copy_rates_from_pos("XAUUSDm", mt5.TIMEFRAME_M15, 0, 1000)
if rates_m15 is None: rates_m15 = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 1000)
rates_h1 = mt5.copy_rates_from_pos("XAUUSDm", mt5.TIMEFRAME_H1, 0, 1000)
if rates_h1 is None: rates_h1 = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1, 0, 1000)
rates_h4 = mt5.copy_rates_from_pos("XAUUSDm", mt5.TIMEFRAME_H4, 0, 1000)
if rates_h4 is None: rates_h4 = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4, 0, 1000)
rates_d1 = mt5.copy_rates_from_pos("XAUUSDm", mt5.TIMEFRAME_D1, 0, 200)
if rates_d1 is None: rates_d1 = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_D1, 0, 200)
rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 1000)

df_m = pd.DataFrame(rates_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(rates_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(rates_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_d = pd.DataFrame(rates_d1); df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
df_x = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_x is not None: df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

df_feats = extract_65_features(df_m, df_1, df_4, df_x, df_d)

# Sequential simulation from 10:00 WIB to 19:48 WIB
# 1 trade at a time, TP = +8.50, SL = -6.50
today = datetime.datetime.now().date()

active_trade = None
simulated_trades = []

for i in range(100, len(df_feats)):
    bar_time_utc = df_feats.index[i]
    local_time = bar_time_utc + datetime.timedelta(hours=7)
    
    if local_time.date() != today:
        continue
    
    # Check if this candle is within outage: 10:00 to 19:48 WIB
    is_outage = (local_time >= pd.Timestamp(f"{today} 10:00:00")) and (local_time <= pd.Timestamp(f"{today} 19:48:00"))
    
    cur_open = df_feats['open'].iloc[i]
    cur_high = df_feats['high'].iloc[i]
    cur_low  = df_feats['low'].iloc[i]
    cur_close= df_feats['close'].iloc[i]
    
    # First, if there's an active trade, check if it hits TP or SL during this bar
    if active_trade is not None:
        ttype = active_trade['type']
        sl = active_trade['sl']
        tp = active_trade['tp']
        entry_p = active_trade['entry_price']
        
        # Check exit
        exit_event = None
        exit_price = None
        
        if ttype == 'BUY':
            if cur_low <= sl:
                exit_event = 'SL'
                exit_price = sl
            elif cur_high >= tp:
                exit_event = 'TP'
                exit_price = tp
        elif ttype == 'SELL':
            if cur_high >= sl:
                exit_event = 'SL'
                exit_price = sl
            elif cur_low <= tp:
                exit_event = 'TP'
                exit_price = tp
                
        if exit_event is not None:
            pnl = (exit_price - entry_p) if ttype == 'BUY' else (entry_p - exit_price)
            active_trade['exit_time'] = local_time
            active_trade['exit_price'] = exit_price
            active_trade['result'] = exit_event
            active_trade['pnl'] = round(pnl, 2)
            simulated_trades.append(active_trade)
            active_trade = None
            
    # If no active trade, and we are in outage period, check if this bar triggered an entry
    if active_trade is None and is_outage:
        vec = df_feats[FEATURES_65].iloc[i:i+1]
        probs = model.predict_proba(vec)[0]
        p_noise = round(float(probs[0]) * 100, 1)
        p_buy   = round(float(probs[1]) * 100, 1)
        p_sell  = round(float(probs[2]) * 100, 1)
        
        sig = None
        if p_buy >= 62.0 and p_buy > p_sell and p_buy > p_noise:
            sig = "BUY"
        elif p_sell >= 62.0 and p_sell > p_buy and p_sell > p_noise:
            sig = "SELL"
            
        if sig is not None:
            # Entry at next bar open or current close
            entry_p = cur_close
            sl_p = (entry_p - 6.50) if sig == "BUY" else (entry_p + 6.50)
            tp_p = (entry_p + 8.50) if sig == "BUY" else (entry_p - 8.50)
            active_trade = {
                'entry_time': local_time,
                'type': sig,
                'entry_price': round(entry_p, 2),
                'sl': round(sl_p, 2),
                'tp': round(tp_p, 2),
                'prob': p_buy if sig == "BUY" else p_sell,
                'noise': p_noise
            }

print(f"=== SIMULATED SEQUENTIAL TRADES MISSED DURING OUTAGE ===")
for t in simulated_trades:
    print(t)

if active_trade:
    print(f"Still active at end of outage: {active_trade}")

mt5.shutdown()
