import sys, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")
import pandas as pd, numpy as np, joblib
import real_macro_pipeline as rmp
import MetaTrader5 as mt5

clf_19 = joblib.load('model_m15_skripsi_65f_real_macro_v19.pkl')
clf_20 = joblib.load('model_m15_pro_73f_real_macro_v20.pkl')
clf_21 = joblib.load('model_m15_pro_79f_slanted_v21.pkl')
clf_23 = joblib.load('model_m15_pro_79f_quant_trader_v23.pkl')

FEATS_REF_23 = rmp.FEATS_PRO_73 + [
    'PD_Array_Ratio', 'Anti_FOMO_Exhaustion_Bull', 'Anti_FOMO_Exhaustion_Bear',
    'Rejection_Wick_Floor', 'Rejection_Wick_Ceiling', 'Liquidity_Sweep_Signal'
]

mt5.initialize()
symbol = 'XAUUSDm' if mt5.symbol_info('XAUUSDm') else 'XAUUSD'
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 25032)
rates_h1 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 8000)
rates_h4 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 2500)
mt5.symbol_select('DXY', True)
rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 25032)
mt5.shutdown()

def to_df(r):
    d = pd.DataFrame(r); d['time'] = pd.to_datetime(d['time'], unit='s'); d.set_index('time', inplace=True); return d
df = to_df(rates_m15)
df_h1 = to_df(rates_h1) if rates_h1 is not None else None
df_h4 = to_df(rates_h4) if rates_h4 is not None else None
df_dxy = to_df(rates_dxy) if rates_dxy is not None else None

df_feats = rmp.extract_real_macro_features(df, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy)

# Add 6 Quant-Trader features
close = df_feats['close'].values; high = df_feats['high'].values; low = df_feats['low'].values; open_p = df_feats['open'].values
s_high_40 = df_feats['high'].rolling(40, min_periods=20).max().values
s_low_40 = df_feats['low'].rolling(40, min_periods=20).min().values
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
s_low_10 = df_feats['low'].shift(1).rolling(10, min_periods=5).min().values
sweep_bear = np.where((high > s_high_10) & (close < s_high_10) & (up_wick_ratio >= 0.30), 1.0, 0.0)
sweep_bull = np.where((low < s_low_10) & (close > s_low_10) & (lo_wick_ratio >= 0.30), 1.0, 0.0)
df_feats['Liquidity_Sweep_Signal'] = sweep_bull - sweep_bear

test_df = df_feats.iloc[-5000:].copy()

def run_simulation(model, df_eval, feats, threshold_pct, tp=8.50, sl=6.50, friction=0.35, max_horizon=8):
    c_arr = df_eval['close'].values; h_arr = df_eval['high'].values; l_arr = df_eval['low'].values
    n = len(c_arr)
    probs = model.predict_proba(df_eval[feats].values)
    th_dec = threshold_pct / 100.0
    trades = []; in_pos = False; pos_type = 0; entry_p = 0.0; entry_idx = 0
    for i in range(n):
        if not in_pos:
            p_hold = probs[i, 0]; p_buy = probs[i, 1]; p_sell = probs[i, 2]
            if p_buy >= th_dec and p_buy > p_sell and p_buy > p_hold:
                in_pos = True; pos_type = 1; entry_p = c_arr[i]; entry_idx = i
            elif p_sell >= th_dec and p_sell > p_buy and p_sell > p_hold:
                in_pos = True; pos_type = 2; entry_p = c_arr[i]; entry_idx = i
        else:
            cur_h = h_arr[i]; cur_l = l_arr[i]; cur_c = c_arr[i]; bars_held = i - entry_idx
            hit_exit = False; real_pnl = 0.0
            if pos_type == 1:
                if cur_l <= entry_p - sl: real_pnl = -sl - friction; hit_exit = True
                elif cur_h >= entry_p + tp: real_pnl = tp - friction; hit_exit = True
                elif bars_held >= max_horizon: real_pnl = (cur_c - entry_p) - friction; hit_exit = True
            elif pos_type == 2:
                if cur_h >= entry_p + sl: real_pnl = -sl - friction; hit_exit = True
                elif cur_l <= entry_p - tp: real_pnl = tp - friction; hit_exit = True
                elif bars_held >= max_horizon: real_pnl = (entry_p - cur_c) - friction; hit_exit = True
            if hit_exit:
                trades.append(real_pnl); in_pos = False
    n_t = len(trades)
    wins = [p for p in trades if p > 0.25]; losses = [p for p in trades if p < 0.0]
    n_w = len(wins); n_l = len(losses)
    wr = (n_w / (n_w + n_l) * 100.0) if (n_w + n_l) > 0 else 0.0
    tot_win = sum(wins); tot_loss = abs(sum(losses))
    pf = (tot_win / tot_loss) if tot_loss > 0 else 99.0
    t_day = n_t / (n / 96.0)
    return {'trades': n_t, 'win': n_w, 'loss': n_l, 'wr': wr, 'pf': pf, 'pnl': sum(trades), 'tr_day': t_day, 'days_100': round(100.0/t_day, 1) if t_day>0 else 999}

header = f"{'Model':<25} | {'Thresh':<6} | {'Trades':<6} | {'Win/Loss':<8} | {'WR':<6} | {'PnL ($)':<10} | {'PF':<5} | {'Tr/Day':<6} | {'Days 100'}"
print(header)
print('-'*len(header))
for th in [54.5, 60.0]:
    for name, m, f in [('Ref 19 (Skripsi 65F)', clf_19, rmp.FEATS_SKRIPSI_65), ('Ref 20 (PRO 73F)', clf_20, rmp.FEATS_PRO_73), ('Ref 23 (Quant-Trader 79F)', clf_23, FEATS_REF_23)]:
        r = run_simulation(m, test_df, f, th)
        wl = f"{r['win']}/{r['loss']}"
        print(f"{name:<25} | {th:>5.1f}% | {r['trades']:>6} | {wl:<8} | {r['wr']:>5.1f}% | ${r['pnl']:>+9.2f} | {r['pf']:>4.2f} | {r['tr_day']:>6.1f} | {r['days_100']:>5.1f} d")
    print('-'*len(header))

