import sys, os, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")

import MetaTrader5 as mt5
import pandas as pd
import numpy as np
import joblib
import real_macro_pipeline as rmp

if not mt5.initialize():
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

# Add 6 Quant-Trader features
close = df_feats['close'].values
high  = df_feats['high'].values
low   = df_feats['low'].values
open_p = df_feats['open'].values

s_high_40 = df_feats['high'].rolling(40, min_periods=20).max().values
s_low_40  = df_feats['low'].rolling(40, min_periods=20).min().values
s_range_40 = np.maximum(s_high_40 - s_low_40, 0.01)

pd_ratio = np.clip((close - s_low_40) / s_range_40, 0.0, 1.0)
df_feats['PD_Array_Ratio'] = pd_ratio

atr_14 = df_feats['ATR_14'].values if 'ATR_14' in df_feats.columns else np.maximum(high - low, 1.0)
candle_range = np.maximum(high - low, 0.01)
up_wick = np.maximum(0.0, high - np.maximum(open_p, close))
lo_wick = np.maximum(0.0, np.minimum(open_p, close) - low)
up_wick_ratio = up_wick / candle_range
lo_wick_ratio = lo_wick / candle_range

df_feats['Anti_FOMO_Exhaustion_Bull'] = np.where(close > open_p, np.maximum(0.0, (close - open_p) / (atr_14 + 1e-6) - 1.0), 0.0)
df_feats['Anti_FOMO_Exhaustion_Bear'] = np.where(close < open_p, np.maximum(0.0, (open_p - close) / (atr_14 + 1e-6) - 1.0), 0.0)
df_feats['Rejection_Wick_Floor'] = np.where(pd_ratio < 0.35, lo_wick_ratio, 0.0)
df_feats['Rejection_Wick_Ceiling'] = np.where(pd_ratio > 0.65, up_wick_ratio, 0.0)

s_high_10 = df_feats['high'].shift(1).rolling(10, min_periods=5).max().values
s_low_10  = df_feats['low'].shift(1).rolling(10, min_periods=5).min().values
sweep_bear = np.where((high > s_high_10) & (close < s_high_10) & (up_wick_ratio >= 0.30), 1.0, 0.0)
sweep_bull = np.where((low < s_low_10) & (close > s_low_10) & (lo_wick_ratio >= 0.30), 1.0, 0.0)
df_feats['Liquidity_Sweep_Signal'] = sweep_bull - sweep_bear

FEATS_REF_23 = rmp.FEATS_PRO_73 + [
    'PD_Array_Ratio',
    'Anti_FOMO_Exhaustion_Bull',
    'Anti_FOMO_Exhaustion_Bear',
    'Rejection_Wick_Floor',
    'Rejection_Wick_Ceiling',
    'Liquidity_Sweep_Signal'
]

clf_19 = joblib.load('model_m15_skripsi_65f_real_macro_v19.pkl')
clf_20 = joblib.load('model_m15_pro_73f_real_macro_v20.pkl')
clf_23 = joblib.load('model_m15_pro_79f_quant_trader_v23.pkl')

nov_df = df_feats.loc[(df_feats.index >= '2026-11-05 00:00:00') & (df_feats.index <= '2026-11-06 23:59:59')]

def simulate_bars(model, df_sub, feats, th_pct, tp=8.50, sl=6.50, friction=0.35, max_horizon=8):
    c_arr = df_sub['close'].values
    h_arr = df_sub['high'].values
    l_arr = df_sub['low'].values
    times = df_sub.index
    n = len(c_arr)
    
    probs = model.predict_proba(df_sub[feats].values)
    th_dec = th_pct / 100.0
    
    trades = []
    in_pos = False
    pos_type = 0
    entry_p = 0.0
    entry_idx = 0
    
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
            
            if pos_type == 1:
                if cur_l <= entry_p - sl:
                    real_pnl = -sl - friction
                    hit_exit = True
                elif cur_h >= entry_p + tp:
                    real_pnl = tp - friction
                    hit_exit = True
                elif bars_held >= max_horizon:
                    diff = cur_c - entry_p
                    real_pnl = diff - friction
                    hit_exit = True
            elif pos_type == 2:
                if cur_h >= entry_p + sl:
                    real_pnl = -sl - friction
                    hit_exit = True
                elif cur_l <= entry_p - tp:
                    real_pnl = tp - friction
                    hit_exit = True
                elif bars_held >= max_horizon:
                    diff = entry_p - cur_c
                    real_pnl = diff - friction
                    hit_exit = True
                    
            if hit_exit:
                trades.append(real_pnl)
                in_pos = False
                
    n_t = len(trades)
    if n_t == 0:
        return {'trades': 0, 'win': 0, 'loss': 0, 'wr': 0, 'pf': 0, 'pnl': 0, 'max_dd': 0}
        
    wins = [p for p in trades if p > 0.25]
    losses = [p for p in trades if p < 0.0]
    n_w = len(wins)
    n_l = len(losses)
    wr = (n_w / (n_w + n_l) * 100.0) if (n_w + n_l) > 0 else 0.0
    tot_win = sum(wins)
    tot_loss = abs(sum(losses))
    pf = (tot_win / tot_loss) if tot_loss > 0 else 99.0
    net_pnl = sum(trades)
    return {'trades': n_t, 'win': n_w, 'loss': n_l, 'wr': wr, 'pf': pf, 'pnl': net_pnl}

models_to_test = [
    ("Ref 19 (Skripsi 65F)", clf_19, rmp.FEATS_SKRIPSI_65, 60.0),
    ("Ref 19 (Skripsi 65F)", clf_19, rmp.FEATS_SKRIPSI_65, 54.5),
    ("Ref 20 (PRO 73F)", clf_20, rmp.FEATS_PRO_73, 60.0),
    ("Ref 20 (PRO 73F)", clf_20, rmp.FEATS_PRO_73, 54.5),
    ("Ref 23 (Quant-Trader 79F)", clf_23, FEATS_REF_23, 60.0),
    ("Ref 23 (Quant-Trader 79F)", clf_23, FEATS_REF_23, 58.0),
    ("Ref 23 (Quant-Trader 79F)", clf_23, FEATS_REF_23, 54.5),
]

print("="*105)
print(f"{'Model':<28} | {'Thresh':<7} | {'Trades':<7} | {'Win/Loss':<10} | {'Win Rate':<9} | {'Net PnL':<12} | {'PF':<6}")
print("="*105)
for name, m, f, th in models_to_test:
    r = simulate_bars(m, nov_df, f, th)
    wl = f"{r['win']}/{r['loss']}"
    print(f"{name:<28} | {th:>5.1f}% | {r['trades']:>7} | {wl:<10} | {r['wr']:>7.1f}% | ${r['pnl']:>+10.2f} | {r['pf']:>5.2f}")
print("="*105)

