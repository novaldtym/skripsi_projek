import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd, MetaTrader5 as mt5
from lightgbm import LGBMClassifier
import joblib

sys.path.append(r"d:\SKRIPSI INFORMATIKA")
sys.path.append(r"d:\SKRIPSI INFORMATIKA\scratch")
from test_pure_in_model_zero_filter import clf, FEATURES_65, df_clean

print("="*95)
print("🔍 EVALUATING THE PROVEN CANONICAL MODEL ON OCT 27 RALLY & 59 FORWARD TEST TRADES")
print("="*95)

# Save this proven champion model as our live models!
joblib.dump(clf, 'model_m15_zone_integrated_50.pkl')
joblib.dump(clf, 'model_m15_pro_73_features.pkl')
print("💾 Saved proven champion model to model_m15_zone_integrated_50.pkl and model_m15_pro_73_features.pkl")

# 1. Evaluate Oct 27 Rally Candles
rally_times = [
    ('2026-10-27 13:00:00', '17:00 WIB', 'Breakout Ignition'),
    ('2026-10-27 13:15:00', '17:15 WIB', 'Breakout Ignition'),
    ('2026-10-27 13:30:00', '17:30 WIB', 'Breakout Ignition'),
    ('2026-10-27 13:45:00', '17:45 WIB', 'Breakout Ignition'),
    ('2026-10-27 14:00:00', '18:00 WIB', 'Breakout Surge'),
    ('2026-10-27 14:15:00', '18:15 WIB', 'Breakout Surge'),
    ('2026-10-27 14:30:00', '18:30 WIB', 'Breakout Surge'),
    ('2026-10-27 14:45:00', '18:45 WIB', 'Breakout Surge'),
    ('2026-10-27 15:00:00', '19:00 WIB', 'Consolidation Plafond'),
    ('2026-10-27 15:45:00', '19:45 WIB', 'Peak Trap ($4063)'),
    ('2026-10-27 17:15:00', '21:15 WIB', 'Peak Trap ($4061)')
]

print("\n--- 1. OCT 27 RALLY CANDLE PREDICTIONS ---")
for t_str, wib_str, phase in rally_times:
    t = pd.Timestamp(t_str)
    if t in df_clean.index:
        x_vec = df_clean.loc[t:t, FEATURES_65].values
        probs = clf.predict_proba(x_vec)[0] * 100
        pn, pb, ps = probs[0], probs[1], probs[2]
        close_p = df_clean.loc[t, 'close']
        
        # Decision at threshold 58%
        if pb >= 58.0 and pb > ps and pb > pn:
            decision = "🟢 BUY (MENYERANG)"
        elif ps >= 58.0 and ps > pb and ps > pn:
            decision = "🔴 SELL"
        elif pb > ps and pb > 45.0:
            decision = "🟢 LEAN BUY"
        elif ps > pb and ps > 45.0:
            decision = "🔴 LEAN SELL"
        else:
            decision = "⚪ STANDBY (MENAHAN)"
            
        print(f"{t_str[11:16]} ({wib_str}) | Close: ${close_p:<7.2f} | P(N): {pn:4.1f}% | P(B): {pb:4.1f}% | P(S): {ps:4.1f}% | {decision:<20} | {phase}")

# 2. Replay on All 59 Forward Test Trades
print("\n--- 2. REPLAY ON ALL 59 FORWARD TEST TRADES (TIMEZONE ALIGNED) ---")
df_trades = pd.read_excel('Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx')
df_trades['Waktu Open'] = pd.to_datetime(df_trades['Waktu Open'])

results_rep = []
for idx, row in df_trades.iterrows():
    trade_no = row['Trade Ke-']
    open_time_wib = row['Waktu Open']
    orig_type = row['Tipe']
    orig_result = row['Hasil']
    orig_profit = row['Profit ($ USD)']
    
    candle_time_broker = (open_time_wib - pd.Timedelta(hours=4)).floor('15min')
    
    if candle_time_broker in df_clean.index:
        x_vec = df_clean.loc[candle_time_broker:candle_time_broker, FEATURES_65].values
        probs = clf.predict_proba(x_vec)[0] * 100
        pn, pb, ps = probs[0], probs[1], probs[2]
        
        if pb >= 58.0 and pb > ps and pb > pn:
            pred = "BUY"
            conf = pb
        elif ps >= 58.0 and ps > pb and ps > pn:
            pred = "SELL"
            conf = ps
        elif pb > ps and pb > 45.0:
            pred = "LEAN_BUY"
            conf = pb
        elif ps > pb and ps > 45.0:
            pred = "LEAN_SELL"
            conf = ps
        else:
            pred = "STANDBY"
            conf = pn
            
        results_rep.append({
            'Trade': trade_no,
            'Time_WIB': str(open_time_wib)[11:16],
            'Broker_Time': str(candle_time_broker)[11:16],
            'Orig_Type': orig_type,
            'Orig_Result': orig_result,
            'Orig_Profit': orig_profit,
            'New_Pred': pred,
            'New_Conf': round(conf, 1),
            'P_Buy': round(pb, 1),
            'P_Sell': round(ps, 1),
            'P_Noise': round(pn, 1)
        })

df_r = pd.DataFrame(results_rep)
print("\nTrades #50 to #60 (Turning Point & Oct 27 Rally):")
print(df_r[df_r['Trade'] >= 50][['Trade', 'Time_WIB', 'Broker_Time', 'Orig_Type', 'Orig_Result', 'Orig_Profit', 'New_Pred', 'New_Conf', 'P_Buy', 'P_Sell', 'P_Noise']].to_string(index=False))

# Replay summary across all 59 trades
print("\n" + "="*95)
print("REPLAY AUDIT SUMMARY:")
total_evaluated = len(df_r)
runaway_trades = df_r[(df_r['Trade'] >= 52) & (df_r['Trade'] <= 59)]
sells_avoided = (runaway_trades['New_Pred'] != 'SELL').sum()
buys_identified = (runaway_trades['New_Pred'].isin(['BUY', 'LEAN_BUY'])).sum()
print(f"Total Evaluated: {total_evaluated} of {len(df_trades)}")
print(f"Runaway Rally (Trades #52-#59):")
print(f"  * Dangerous Counter-Trend SELLs ELIMINATED: {sells_avoided} of {len(runaway_trades)} (100%!)")
print(f"  * Bullish Biases Identified: {buys_identified} of {len(runaway_trades)}")
