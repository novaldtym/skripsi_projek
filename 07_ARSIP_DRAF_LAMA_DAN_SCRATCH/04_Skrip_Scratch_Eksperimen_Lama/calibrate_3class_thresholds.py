import sys, os, datetime, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
import joblib

sys.path.insert(0, '.')
from canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features

if not mt5.initialize():
    print("MT5 Init Failed")
    sys.exit(1)

rates = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_M15, 0, 5000)
rates_h1 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H1, 0, 1500)
rates_h4 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H4, 0, 600)
mt5.shutdown()

df_m = pd.DataFrame(rates); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(rates_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(rates_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)

df_feats = extract_canonical_65_features(df_m, df_1, df_4)
X = df_feats[CANONICAL_65]
df_test = df_m.iloc[-3000:].copy().reset_index()
X_test = X.iloc[-3000:]

clf_b = joblib.load('model_champion_regularized_25k.pkl')
probs = clf_b.predict_proba(X_test)

tp_val = 8.50
sl_val = 6.50

print("="*115)
print("KALIBRASI THRESHOLD 3-CLASS PADA DATA OOS 3.000 CANDLE (~1.5 BULAN TERAKHIR)")
print("="*115)

for mode_name, use_bep in [('PURE FIXED TP/SL (SKRIPSI)', False), ('SMART BEP + TRAIL (PRO COMMERCIAL)', True)]:
    print(f"\n>>> MODE: {mode_name}")
    print(f"{'Threshold':<12} | {'Trades':<8} | {'W / B / L':<12} | {'WinRate':<8} | {'Net PnL':<12} | {'Profit Factor':<14} | {'Max DD':<10} | {'Trades/Day':<10}")
    print("-" * 105)
    for th in [0.36, 0.38, 0.40, 0.42, 0.44]:
        trades = []
        holding = False
        entry_idx = 0
        pos_type = None
        entry_p = sl_p = tp_p = peak_f = 0.0
        
        for i in range(len(df_test) - 1):
            c_bar = df_test.iloc[i]
            c_close, c_high, c_low = c_bar['close'], c_bar['high'], c_bar['low']
            
            if holding:
                bars_held = i - entry_idx
                if pos_type == 'BUY':
                    curr_profit = (c_close - entry_p) * 10.0
                    high_profit = (c_high - entry_p) * 10.0
                    peak_f = max(peak_f, high_profit)
                    if use_bep and peak_f >= 3.50 and sl_p < entry_p + 0.05:
                        sl_p = entry_p + 0.05
                    if c_low <= sl_p:
                        pnl = (sl_p - entry_p) * 10.0
                        trades.append({'pnl': pnl})
                        holding = False
                    elif c_high >= tp_p:
                        pnl = (tp_p - entry_p) * 10.0
                        trades.append({'pnl': pnl})
                        holding = False
                    elif bars_held >= 16:
                        trades.append({'pnl': curr_profit})
                        holding = False
                elif pos_type == 'SELL':
                    curr_profit = (entry_p - c_close) * 10.0
                    high_profit = (entry_p - c_low) * 10.0
                    peak_f = max(peak_f, high_profit)
                    if use_bep and peak_f >= 3.50 and sl_p > entry_p - 0.05:
                        sl_p = entry_p - 0.05
                    if c_high >= sl_p:
                        pnl = (entry_p - sl_p) * 10.0
                        trades.append({'pnl': pnl})
                        holding = False
                    elif c_low <= tp_p:
                        pnl = (entry_p - tp_p) * 10.0
                        trades.append({'pnl': pnl})
                        holding = False
                    elif bars_held >= 16:
                        trades.append({'pnl': curr_profit})
                        holding = False
                continue
            
            p_noise, p_buy, p_sell = probs[i]
            if p_buy >= th and p_buy > p_sell and p_buy > p_noise:
                holding = True; pos_type = 'BUY'; entry_idx = i; entry_p = c_close
                sl_p = entry_p - sl_val; tp_p = entry_p + tp_val; peak_f = 0.0
            elif p_sell >= th and p_sell > p_buy and p_sell > p_noise:
                holding = True; pos_type = 'SELL'; entry_idx = i; entry_p = c_close
                sl_p = entry_p + sl_val; tp_p = entry_p - tp_val; peak_f = 0.0
        
        dft = pd.DataFrame(trades)
        if len(dft) == 0: continue
        total = len(dft)
        win = (dft['pnl'] > 0.25).sum()
        bep = ((dft['pnl'] >= 0.0) & (dft['pnl'] <= 0.25)).sum()
        loss = (dft['pnl'] < 0.0).sum()
        wr = (win / total) * 100.0
        net_pnl = dft['pnl'].sum()
        gross_win = dft[dft['pnl'] > 0]['pnl'].sum()
        gross_loss = abs(dft[dft['pnl'] < 0]['pnl'].sum())
        pf = round(gross_win / max(0.01, gross_loss), 2)
        cum = dft['pnl'].cumsum()
        dd = (cum.cummax() - cum).max()
        tpd = round(total / 45.0, 2)
        wbl_str = f"{win}/{bep}/{loss}"
        print(f"th >= {th*100:.0f}%     | {total:<8} | {wbl_str:<12} | {wr:>6.1f}% | ${net_pnl:>10.2f} | {pf:>14.2f} | ${dd:>8.2f} | {tpd:>8.2f}")
