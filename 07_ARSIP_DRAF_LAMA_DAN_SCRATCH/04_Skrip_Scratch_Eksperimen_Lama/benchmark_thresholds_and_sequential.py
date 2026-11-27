import sys, os, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")

import MetaTrader5 as mt5
import pandas as pd
import numpy as np
import joblib
from datetime import datetime
import real_macro_pipeline as rmp

print("="*100)
print("COMPREHENSIVE AUDIT: SINGLE-POSITION SEQUENTIAL BACKTEST (5,000 OOS & DUMMY DATA)")
print("Evaluating Ref 19 (65F), Ref 20 (73F), Ref 21 (79F) across Multiple Thresholds")
print("="*100)

# 1. Fetch MT5 Data
if not mt5.initialize():
    print("MT5 Init failed!")
    sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
n_total = 25032
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, n_total)
rates_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 8000)
rates_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 2500)
mt5.symbol_select("DXY", True)
rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, n_total)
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

print("Extracting features...")
df_feats = rmp.extract_real_macro_features(df, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy)

test_len = 5000
test_df = df_feats.iloc[-test_len:].copy()
print(f"OOS Dataset: {len(test_df)} bars ({test_df.index[0]} to {test_df.index[-1]})")

# Load Models
clf_19 = joblib.load('model_m15_skripsi_65f_real_macro_v19.pkl')
clf_20 = joblib.load('model_m15_pro_73f_real_macro_v20.pkl')
clf_21 = joblib.load('model_m15_pro_79f_slanted_v21.pkl')

feats_19 = rmp.FEATS_SKRIPSI_65
feats_20 = rmp.FEATS_PRO_73
feats_21 = rmp.FEATS_PRO_79

def run_simulation(model, df_eval, feats, threshold_pct, tp=8.50, sl=6.50, friction=0.35, max_horizon=8):
    """
    STRICT SEQUENTIAL SINGLE-POSITION SIMULATION (Max Pos = 1)
    Zero Lookahead: Evaluates bar-by-bar at close of bar.
    Entry on open of next bar (simulated at close of current bar).
    Holding trades must be 0 to enter next position.
    """
    c_arr = df_eval['close'].values
    h_arr = df_eval['high'].values
    l_arr = df_eval['low'].values
    t_arr = df_eval.index
    n = len(c_arr)
    
    X = df_eval[feats].values
    probs = model.predict_proba(X)
    
    trades = []
    equity = 500.0
    eq_curve = [equity]
    
    in_pos = False
    pos_type = 0 # 1=BUY, 2=SELL
    entry_p = 0.0
    entry_idx = 0
    th_dec = threshold_pct / 100.0
    
    for i in range(n):
        if not in_pos:
            p_hold = probs[i, 0]
            p_buy  = probs[i, 1]
            p_sell = probs[i, 2]
            
            if p_buy >= th_dec and p_buy > p_sell and p_buy > p_hold:
                in_pos = True
                pos_type = 1
                entry_p = c_arr[i]
                entry_idx = i
            elif p_sell >= th_dec and p_sell > p_buy and p_sell > p_hold:
                in_pos = True
                pos_type = 2
                entry_p = c_arr[i]
                entry_idx = i
        else:
            cur_h = h_arr[i]
            cur_l = l_arr[i]
            cur_c = c_arr[i]
            bars_held = i - entry_idx
            
            hit_exit = False
            real_pnl = 0.0
            exit_reason = ""
            
            if pos_type == 1: # BUY
                if cur_l <= entry_p - sl:
                    real_pnl = -sl - friction
                    hit_exit = True
                    exit_reason = "SL"
                elif cur_h >= entry_p + tp:
                    real_pnl = tp - friction
                    hit_exit = True
                    exit_reason = "TP"
                elif bars_held >= max_horizon:
                    diff = cur_c - entry_p
                    real_pnl = diff - friction
                    hit_exit = True
                    exit_reason = "TIME_EXIT"
            elif pos_type == 2: # SELL
                if cur_h >= entry_p + sl:
                    real_pnl = -sl - friction
                    hit_exit = True
                    exit_reason = "SL"
                elif cur_l <= entry_p - tp:
                    real_pnl = tp - friction
                    hit_exit = True
                    exit_reason = "TP"
                elif bars_held >= max_horizon:
                    diff = entry_p - cur_c
                    real_pnl = diff - friction
                    hit_exit = True
                    exit_reason = "TIME_EXIT"
                    
            if hit_exit:
                equity += real_pnl
                trades.append({
                    'type': 'BUY' if pos_type == 1 else 'SELL',
                    'entry': entry_p,
                    'pnl': real_pnl,
                    'exit_reason': exit_reason,
                    'bars': bars_held,
                    'is_win': real_pnl > 0.25,
                    'is_loss': real_pnl < 0.0
                })
                in_pos = False
        eq_curve.append(equity)
        
    n_t = len(trades)
    if n_t == 0:
        return {'trades': 0, 'win': 0, 'loss': 0, 'bep': 0, 'wr': 0, 'pf': 0, 'pnl': 0, 'max_dd': 0, 'trades_per_day': 0}
        
    wins = [t['pnl'] for t in trades if t['pnl'] > 0.25]
    beps = [t['pnl'] for t in trades if 0.0 <= t['pnl'] <= 0.25]
    losses = [t['pnl'] for t in trades if t['pnl'] < 0.0]
    
    n_w = len(wins)
    n_b = len(beps)
    n_l = len(losses)
    
    # Win rate murni: Win / (Win + Loss)
    wr = (n_w / (n_w + n_l) * 100.0) if (n_w + n_l) > 0 else 0.0
    tot_win = sum(wins)
    tot_loss = abs(sum(losses))
    pf = (tot_win / tot_loss) if tot_loss > 0 else 99.0
    net_pnl = sum([t['pnl'] for t in trades])
    
    eq_arr = np.array(eq_curve)
    peak = np.maximum.accumulate(eq_arr)
    dd = peak - eq_arr
    max_dd = np.max(dd)
    
    # 5,000 bar M15 = ~52 hari bursa (96 bar per hari)
    trading_days = n / 96.0
    t_per_day = n_t / trading_days
    
    return {
        'trades': n_t,
        'win': n_w,
        'bep': n_b,
        'loss': n_l,
        'wr': wr,
        'pf': pf,
        'pnl': net_pnl,
        'max_dd': max_dd,
        'trades_per_day': t_per_day,
        'days_for_100': round(100.0 / t_per_day, 1) if t_per_day > 0 else 999.0
    }

print("\n" + "="*115)
print(f"{'Model':<12} | {'Thresh':<7} | {'Trades':<7} | {'W / B / L':<12} | {'Win Rate':<9} | {'Net PnL':<12} | {'PF':<6} | {'Max DD':<9} | {'Tr/Hari':<8} | {'Hari 100 Tr'}")
print("="*115)

thresholds_to_test = [50.0, 52.0, 54.5, 56.0, 58.0, 60.0, 62.0]

for m_name, model, feats in [
    ("Ref 19 (65F)", clf_19, feats_19),
    ("Ref 20 (73F)", clf_20, feats_20),
    ("Ref 21 (79F)", clf_21, feats_21)
]:
    for th in thresholds_to_test:
        r = run_simulation(model, test_df, feats, th)
        wbl_str = f"{r['win']}/{r['bep']}/{r['loss']}"
        print(f"{m_name:<12} | {th:>5.1f}% | {r['trades']:>7} | {wbl_str:<12} | {r['wr']:>7.1f}% | ${r['pnl']:>+10.2f} | {r['pf']:>5.2f} | ${r['max_dd']:>7.2f} | {r['trades_per_day']:>6.1f}/d | {r['days_for_100']:>5.1f} hari")
    print("-" * 115)

# 2. DUMMY DATA TEST (Random Gaussian Walk to test robustness against overfitting / luck)
print("\n" + "="*115)
print("UJI PADA DATA DUMMY (SINTETIS RANDOM WALK VOLATIL 5,000 CANDLE)")
print("Memverifikasi apakah model hanya 'hoki' atau memiliki statistical predictive edge sejati")
print("="*115)

np.random.seed(999)
dummy_df = test_df.copy()
# Replace close/high/low with pure noisy walk
returns = np.random.normal(0, 0.0015, len(dummy_df))
dummy_close = 4000.0 * np.exp(np.cumsum(returns))
dummy_high = dummy_close + np.abs(np.random.normal(0, 1.2, len(dummy_df)))
dummy_low = dummy_close - np.abs(np.random.normal(0, 1.2, len(dummy_df)))
dummy_df['close'] = dummy_close
dummy_df['high'] = dummy_high
dummy_df['low'] = dummy_low

for m_name, model, feats in [("Ref 19 (65F)", clf_19, feats_19), ("Ref 20 (73F)", clf_20, feats_20)]:
    r_dummy = run_simulation(model, dummy_df, feats, 60.0)
    print(f"Dummy Test {m_name:<12} (Th 60.0%): Trades={r_dummy['trades']}, WR={r_dummy['wr']:.1f}%, PnL=${r_dummy['pnl']:+.2f}, MaxDD=${r_dummy['max_dd']:.2f}")


