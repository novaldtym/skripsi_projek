import sys, os, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")

import MetaTrader5 as mt5
import pandas as pd
import numpy as np
import joblib
import real_macro_pipeline as rmp

if not mt5.initialize():
    print("MT5 Init failed")
    sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 2000)
rates_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 1000)
rates_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 400)
mt5.symbol_select("DXY", True)
rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 2000)
mt5.shutdown()

def to_df(rates):
    d = pd.DataFrame(rates)
    d['time'] = pd.to_datetime(d['time'], unit='s')
    d.set_index('time', inplace=True)
    return d

df = to_df(rates_m15)
df_h1 = to_df(rates_h1) if rates_h1 is not None else None
df_h4 = to_df(rates_h4) if rates_h4 is not None else None
df_dxy = to_df(rates_dxy) if rates_dxy is not None else None

df_feats = rmp.extract_real_macro_features(df, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy)

# Filter EXACT period of live trading: from 2026-11-05 06:15:00 to 2026-11-06 23:59:59
eval_df = df_feats.loc[(df_feats.index >= '2026-11-05 06:00:00') & (df_feats.index <= '2026-11-06 23:59:59')].copy()
print(f"Total M15 candles in evaluation window (Nov 5 06:00 to Nov 6 close): {len(eval_df)}")

clf_19 = joblib.load('model_m15_skripsi_65f_real_macro_v19.pkl')
clf_20 = joblib.load('model_m15_pro_73f_real_macro_v20.pkl')

feats_19 = rmp.FEATS_SKRIPSI_65
feats_20 = rmp.FEATS_PRO_73

TP = 8.50
SL = 6.50
FRICTION = 0.35

def backtest_live_window(model, df_sub, feats, th_pct, horizon=5, use_pure_tpsl=True):
    c_arr = df_sub['close'].values
    h_arr = df_sub['high'].values
    l_arr = df_sub['low'].values
    times = df_sub.index
    n = len(c_arr)
    
    probs = model.predict_proba(df_sub[feats].values)
    th_dec = th_pct / 100.0
    
    trades = []
    i = 0
    while i < n:
        p_hold = probs[i, 0]
        p_buy  = probs[i, 1]
        p_sell = probs[i, 2]
        
        direction = 0
        conf = 0.0
        if p_buy >= th_dec and p_buy > p_sell and p_buy > p_hold:
            direction = 1
            conf = p_buy
        elif p_sell >= th_dec and p_sell > p_buy and p_sell > p_hold:
            direction = 2
            conf = p_sell
            
        if direction == 0:
            i += 1
            continue
            
        entry_time = times[i]
        entry_p = c_arr[i]
        
        hit_exit = False
        real_pnl = 0.0
        exit_time = None
        bars_held = 0
        exit_reason = ""
        
        # Check forward path
        for s in range(1, horizon + 1):
            if i + s >= n:
                break
            bars_held = s
            cur_h = h_arr[i + s]
            cur_l = l_arr[i + s]
            cur_c = c_arr[i + s]
            
            if direction == 1: # BUY
                if cur_l <= entry_p - SL:
                    real_pnl = -SL - FRICTION
                    hit_exit = True
                    exit_time = times[i + s]
                    exit_reason = "Hit SL (-$6.50)"
                    break
                elif cur_h >= entry_p + TP:
                    real_pnl = TP - FRICTION
                    hit_exit = True
                    exit_time = times[i + s]
                    exit_reason = "Hit TP (+$8.50)"
                    break
            else: # SELL
                if cur_h >= entry_p + SL:
                    real_pnl = -SL - FRICTION
                    hit_exit = True
                    exit_time = times[i + s]
                    exit_reason = "Hit SL (-$6.50)"
                    break
                elif cur_l <= entry_p - TP:
                    real_pnl = TP - FRICTION
                    hit_exit = True
                    exit_time = times[i + s]
                    exit_reason = "Hit TP (+$8.50)"
                    break
                    
        # If not hit within horizon
        if not hit_exit:
            last_idx = min(i + horizon, n - 1)
            bars_held = last_idx - i
            exit_time = times[last_idx]
            cur_c = c_arr[last_idx]
            diff = (cur_c - entry_p) if direction == 1 else (entry_p - cur_c)
            real_pnl = diff - FRICTION
            exit_reason = f"Horizon Close ({bars_held} bars)"
            
        trades.append({
            'entry_time': entry_time,
            'direction': 'BUY' if direction == 1 else 'SELL',
            'conf': conf * 100,
            'entry_p': entry_p,
            'exit_time': exit_time,
            'bars_held': bars_held,
            'pnl': real_pnl,
            'reason': exit_reason
        })
        
        # Advance i by bars held (Single-Position Rule: cannot enter until current trade exits)
        i += max(1, bars_held)
        
    return trades

print("="*115)
print("AUDIT BACKTEST MURNI PADA LILIN KAMIS 5 NOV (MULAI 06:00 WIB) S/D JUMAT 6 NOV 2026")
print("Parameter: Strict Single-Position, TP $8.50, SL $6.50, Friksi $0.35, TANPA TRAILING")
print("="*115)

configs = [
    ("Ref 19 (Skripsi 65F)", clf_19, feats_19, 60.0, 5),
    ("Ref 19 (Skripsi 65F)", clf_19, feats_19, 54.0, 5),
    ("Ref 20 (PRO 73F)", clf_20, feats_20, 60.0, 5),
    ("Ref 20 (PRO 73F)", clf_20, feats_20, 54.0, 5),
    # Also test with 8-bar horizon for completeness
    ("Ref 19 (Skripsi 65F) [H=8]", clf_19, feats_19, 60.0, 8),
    ("Ref 19 (Skripsi 65F) [H=8]", clf_19, feats_19, 54.0, 8),
    ("Ref 20 (PRO 73F) [H=8]", clf_20, feats_20, 60.0, 8),
    ("Ref 20 (PRO 73F) [H=8]", clf_20, feats_20, 54.0, 8),
]

for name, m, f, th, h in configs:
    tr = backtest_live_window(m, eval_df, f, th, horizon=h)
    wins = [t for t in tr if t['pnl'] > 0]
    losses = [t for t in tr if t['pnl'] <= 0]
    pnl = sum([t['pnl'] for t in tr])
    wr = (len(wins) / len(tr) * 100) if len(tr) > 0 else 0
    print(f"\n>>> {name} | THRESHOLD: {th:.1f}% | HORIZON: {h} BARS <<<")
    print(f"Total Trade: {len(tr)} | Win: {len(wins)} | Loss: {len(losses)} | Win Rate: {wr:.1f}% | Net PnL: ${pnl:+.2f} USD")
    for idx, t in enumerate(tr):
        res = "WIN " if t['pnl'] > 0 else "LOSS"
        print(f"  #{idx+1:02d} | {t['entry_time']} | {t['direction']:<4} @ {t['entry_p']:.2f} (Conf: {t['conf']:.1f}%) -> {t['exit_time']} ({t['bars_held']}b) | {res} | ${t['pnl']:>+6.2f} | {t['reason']}")

