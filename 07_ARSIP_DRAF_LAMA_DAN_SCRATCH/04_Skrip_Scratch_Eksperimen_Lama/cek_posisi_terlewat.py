import os, sys, time, datetime
sys.path.insert(0, os.path.abspath('.'))
sys.path.insert(0, 'd:/SKRIPSI INFORMATIKA')
import pandas as pd
import numpy as np
import joblib
import MetaTrader5 as mt5

from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65, load_canonical_model

if not mt5.initialize():
    print("MT5 Failed")
    sys.exit(1)

model = load_canonical_model()

# Copy enough history
rates_m15 = mt5.copy_rates_from_pos("XAUUSDm", mt5.TIMEFRAME_M15, 0, 1000)
if rates_m15 is None:
    rates_m15 = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 1000)

rates_h1 = mt5.copy_rates_from_pos("XAUUSDm", mt5.TIMEFRAME_H1, 0, 1000)
if rates_h1 is None:
    rates_h1 = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1, 0, 1000)

rates_h4 = mt5.copy_rates_from_pos("XAUUSDm", mt5.TIMEFRAME_H4, 0, 1000)
if rates_h4 is None:
    rates_h4 = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4, 0, 1000)

rates_d1 = mt5.copy_rates_from_pos("XAUUSDm", mt5.TIMEFRAME_D1, 0, 200)
if rates_d1 is None:
    rates_d1 = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_D1, 0, 200)

rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 1000)

df_m = pd.DataFrame(rates_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(rates_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(rates_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_d = pd.DataFrame(rates_d1); df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
df_x = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_x is not None: df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

df_feats = extract_65_features(df_m, df_1, df_4, df_x, df_d)

print("Total calculated features rows:", len(df_feats))

# In MT5, times are UTC. 10:00 WIB is 03:00 UTC. 19:48 WIB is 12:48 UTC.
# Let's inspect candles between 03:00 UTC and 12:45 UTC today.
today_str = datetime.datetime.now().strftime("%Y-%m-%d")

# Filter
signals_during_outage = []

# Loop through each bar in that window
# The bot evaluates at the close of bar i (using bar i-1 features or bar i closed)
# In run_unified_loop:
# closed_bar_close = df_feats['close'].iloc[-2]
# vector_closed = df_feats[FEATURES_65].iloc[-2:-1]
# So when bar T is currently forming, vector_closed is the features of bar T-1 (which just closed).

for i in range(100, len(df_feats)):
    bar_time = df_feats.index[i] # This is bar time in UTC
    # Local time (WIB = UTC+7)
    local_time = bar_time + datetime.timedelta(hours=7)
    
    # Check if local_time is between 09:45 and 19:50 today
    if local_time.date() == datetime.datetime.now().date():
        # Feature vector of this closed bar
        vec = df_feats[FEATURES_65].iloc[i:i+1]
        probs = model.predict_proba(vec)[0]
        p_noise = round(float(probs[0]) * 100, 1)
        p_buy   = round(float(probs[1]) * 100, 1)
        p_sell  = round(float(probs[2]) * 100, 1)
        
        close_p = df_feats['close'].iloc[i]
        
        sig = "STANDBY"
        if p_buy >= 62.0 and p_buy > p_sell and p_buy > p_noise:
            sig = "BUY"
        elif p_sell >= 62.0 and p_sell > p_buy and p_sell > p_noise:
            sig = "SELL"
            
        signals_during_outage.append({
            'bar_time_utc': bar_time,
            'local_time_wib': local_time,
            'close': close_p,
            'p_noise': p_noise,
            'p_buy': p_buy,
            'p_sell': p_sell,
            'signal': sig
        })

df_outage = pd.DataFrame(signals_during_outage)
print("\n=== CANDLE SIGNALS TODAY (WIB) ===")
print(df_outage.to_string())

missed_signals = df_outage[
    (df_outage['local_time_wib'] >= pd.Timestamp(today_str + ' 10:00:00')) &
    (df_outage['local_time_wib'] <= pd.Timestamp(today_str + ' 19:48:00')) &
    (df_outage['signal'] != 'STANDBY')
]
print(f"\nTotal missed entry signals while bot was DEAD (10:00 - 19:48 WIB): {len(missed_signals)}")
if len(missed_signals) > 0:
    print(missed_signals.to_string())
mt5.shutdown()
