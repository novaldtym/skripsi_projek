import os
import sys
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")
import numpy as np
import pandas as pd
import joblib
import MetaTrader5 as mt5

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
if not mt5.initialize(path=MT5_PATH):
    mt5.initialize()

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
print("Mengambil data MT5 15,000 candle M15 (~7-8 bulan data pasar)...")
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 15000)
rates_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 5000)
rates_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 2000)
try: rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 15000)
except Exception: rates_dxy = None
mt5.shutdown()

df_m = pd.DataFrame(rates_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(rates_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(rates_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_x = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_x is not None: df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

# 1. EVALUASI MODEL SKRIPSI (65 FITUR)
from Eksekusi_Otomatis_Trading_Bot import extract_50_features, FEATURES_65
df_skripsi = extract_50_features(df_m, df_1, df_4, df_x).dropna()
model_skripsi = joblib.load(r"d:\SKRIPSI INFORMATIKA\model_m15_zone_integrated_50.pkl")

# Ambil 5,000 candle terakhir (Out-of-Sample lebar ~4.5 bulan)
test_bars = 5000
test_df = df_skripsi.iloc[-test_bars:].copy()
probs = model_skripsi.predict_proba(test_df[FEATURES_65])

c_arr = test_df['close'].values
h_arr = test_df['high'].values
l_arr = test_df['low'].values
n_bars = len(c_arr)

print(f"Data pengujian: {n_bars} candle M15 ({test_df.index[0]} s/d {test_df.index[-1]})\n")

def simulate_strategy(policy_type, fixed_tp=None):
    trades = []
    active_until = -1
    spread_comm = 0.20 # $0.20 spread + komisi per 0.01 lot
    
    for i in range(n_bars - 10):
        if i <= active_until:
            continue
        pb = probs[i, 1]
        ps = probs[i, 0]
        conf = max(pb, ps)
        if conf < 0.60:
            continue
            
        is_buy = (pb >= ps)
        entry = c_arr[i]
        
        if policy_type == 'CURRENT_ADAPTIVE':
            tp_val = 11.00 if conf >= 0.65 else 8.50
            sl_val = 6.50
            bep_trigger = 2.50
            bep_lock = 0.20
            use_horizon = True
        else: # FIXED TP
            tp_val = fixed_tp
            sl_val = 6.50
            bep_trigger = 999.0 # no bep
            bep_lock = 0.0
            use_horizon = False
            
        tp_price = entry + tp_val if is_buy else entry - tp_val
        sl_price = entry - sl_val if is_buy else entry + sl_val
        
        # Cek hingga 10 bar ke depan
        pnl = 0.0
        exit_bar = i + 5
        curr_sl = sl_price
        
        max_steps = 5 if use_horizon else 10
        for s in range(1, max_steps + 1):
            cur = i + s
            hb = h_arr[cur]
            lb = l_arr[cur]
            
            # Trailing / BEP check
            flt_max = (hb - entry) if is_buy else (entry - lb)
            if flt_max >= bep_trigger:
                curr_sl = entry + bep_lock if is_buy else entry - bep_lock
                
            hit_tp = (hb >= tp_price) if is_buy else (lb <= tp_price)
            hit_sl = (lb <= curr_sl) if is_buy else (hb >= curr_sl)
            
            if hit_tp and hit_sl:
                # Conservative: consider SL hit
                loss = (curr_sl - entry) if is_buy else (entry - curr_sl)
                pnl = loss - spread_comm
                exit_bar = cur
                break
            elif hit_tp:
                pnl = tp_val - spread_comm
                exit_bar = cur
                break
            elif hit_sl:
                loss = (curr_sl - entry) if is_buy else (entry - curr_sl)
                pnl = loss - spread_comm
                exit_bar = cur
                break
        else:
            # Horizon close
            if use_horizon:
                exit_p = c_arr[i + 5]
                diff = (exit_p - entry) if is_buy else (entry - exit_p)
                pnl = diff - spread_comm
                exit_bar = i + 5
            else:
                # Close at bar 10
                exit_p = c_arr[i + 10]
                diff = (exit_p - entry) if is_buy else (entry - exit_p)
                pnl = diff - spread_comm
                exit_bar = i + 10
                
        active_until = exit_bar
        trades.append(pnl)
        
    trades = np.array(trades)
    wins = trades[trades > 0]
    losses = trades[trades < 0]
    bep = trades[trades == 0]
    total_pnl = np.sum(trades)
    win_rate = (len(wins) / len(trades) * 100) if len(trades) > 0 else 0
    gross_profit = np.sum(wins)
    gross_loss = abs(np.sum(losses))
    pf = (gross_profit / gross_loss) if gross_loss > 0 else 999.0
    
    return {
        'total_trades': len(trades),
        'wins': len(wins),
        'losses': len(losses),
        'win_rate': win_rate,
        'gross_profit': gross_profit,
        'gross_loss': gross_loss,
        'total_pnl': total_pnl,
        'profit_factor': pf,
        'avg_trade': np.mean(trades) if len(trades) > 0 else 0
    }

print("="*75)
print("HASIL SIMULASI DATA LEBAR (5,000 CANDLE M15 — OUT OF SAMPLE)")
print("="*75)

policies = [
    ('CURRENT_ADAPTIVE', None, 'Sistem Saat Ini (TP $8.5-$11, BEP Lock +$0.20, Horizon 75m)'),
    ('FIXED_TP', 2.0, 'Fixed Scalp TP +$2.00 (SL -$6.50)'),
    ('FIXED_TP', 3.0, 'Fixed Scalp TP +$3.00 (SL -$6.50)'),
    ('FIXED_TP', 4.0, 'Fixed Scalp TP +$4.00 (SL -$6.50)')
]

for p_type, ftp, label in policies:
    res = simulate_strategy(p_type, ftp)
    print(f"📌 {label}:")
    print(f"   • Total Trades  : {res['total_trades']}")
    print(f"   • Win Rate      : {res['win_rate']:.1f}% ({res['wins']}W / {res['losses']}L)")
    print(f"   • Total PnL     : ${res['total_pnl']:.2f} USD")
    print(f"   • Profit Factor : {res['profit_factor']:.2f}")
    print(f"   • Rata-rata/Trade: ${res['avg_trade']:.2f}")
    print("-" * 75)
