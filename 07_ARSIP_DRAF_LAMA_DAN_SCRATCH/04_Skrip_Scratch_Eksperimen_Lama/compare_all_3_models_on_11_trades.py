# -*- coding: utf-8 -*-
import sys, os, warnings, joblib
warnings.filterwarnings('ignore')
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
import MetaTrader5 as mt5

MT5_PATH = r'C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe'
mt5.initialize(path=MT5_PATH)

tickets = [2779450047, 2779926535, 2780031240, 2780132353, 2781275841, 2785524562, 2786503761, 2786595471, 2786726035, 2787830264, 2788021306]

rates_m15 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_M15, 0, 2000)
rates_h1  = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H1, 0, 500)
rates_h4  = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H4, 0, 250)
rates_d1  = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_D1, 0, 100)
mt5.symbol_select('DXY', True)
rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 2000)

def to_df(r):
    d = pd.DataFrame(r); d['time'] = pd.to_datetime(d['time'], unit='s'); d.set_index('time', inplace=True)
    return d

df_m = to_df(rates_m15)
df_1 = to_df(rates_h1)
df_4 = to_df(rates_h4)
df_d = to_df(rates_d1)
df_x = to_df(rates_dxy)

from canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features
from pro_73_features import extract_73_pro_features, PRO_73_FEATS

# Features 65
df_feat_65 = extract_canonical_65_features(df_m.reset_index())

# Features 73
df_feat_73 = extract_73_pro_features(df_m, df_1, df_4, df_x)

# Features 76 (Top-Down Macro)
df_feat_76 = df_feat_65.copy()
d1_src = df_d.shift(1).reindex(df_m.index, method='ffill')
d1_hi_20 = d1_src['high'].rolling(20, min_periods=1).max()
d1_lo_20 = d1_src['low'].rolling(20, min_periods=1).min()
d1_pos   = (d1_src['close'] - d1_lo_20) / ((d1_hi_20 - d1_lo_20) + 1e-6)
df_feat_76['Macro_D1_Pos'] = d1_pos.clip(0, 1)
df_feat_76['Dist_Macro_D1_Resistance'] = ((d1_hi_20 - df_feat_76['close']) / (df_feat_76['ATR_14'] + 1e-6)).clip(-10, 10)
df_feat_76['Dist_Macro_D1_Support']    = ((df_feat_76['close'] - d1_lo_20) / (df_feat_76['ATR_14'] + 1e-6)).clip(-10, 10)

h4_src = df_4.shift(1).reindex(df_m.index, method='ffill')
h4_hi_20 = h4_src['high'].rolling(20, min_periods=1).max()
h4_lo_20 = h4_src['low'].rolling(20, min_periods=1).min()
df_feat_76['Macro_H4_Pos'] = ((h4_src['close'] - h4_lo_20) / ((h4_hi_20 - h4_lo_20) + 1e-6)).clip(0, 1)

ch_hi = df_feat_76['high'].shift(1).rolling(400, min_periods=50).max()
ch_lo = df_feat_76['low'].shift(1).rolling(400, min_periods=50).min()
df_feat_76['Channel_400_Pos'] = ((df_feat_76['close'] - ch_lo) / ((ch_hi - ch_lo) + 1e-6)).clip(0, 1)
df_feat_76['Dist_Channel_400_Top'] = ((ch_hi - df_feat_76['close']) / (df_feat_76['ATR_14'] + 1e-6)).clip(-10, 10)
df_feat_76['Dist_Channel_400_Bottom'] = ((df_feat_76['close'] - ch_lo) / (df_feat_76['ATR_14'] + 1e-6)).clip(-10, 10)

rsi_series = df_feat_76['RSI_14']
rsi_min_14 = rsi_series.rolling(14).min()
rsi_max_14 = rsi_series.rolling(14).max()
stoch_rsi = (rsi_series - rsi_min_14) / ((rsi_max_14 - rsi_min_14) + 1e-6)
st_k = stoch_rsi.rolling(3).mean() * 100.0
st_d = st_k.rolling(3).mean()
df_feat_76['Stoch_RSI_K'] = st_k.fillna(50.0)
df_feat_76['Stoch_RSI_D'] = st_d.fillna(50.0)
df_feat_76['Stoch_RSI_Cross_Bull'] = ((st_k > st_d) & (st_k.shift(1) <= st_d.shift(1)) & (st_k <= 30.0)).astype(int)
df_feat_76['Stoch_RSI_Cross_Bear'] = ((st_k < st_d) & (st_k.shift(1) >= st_d.shift(1)) & (st_k >= 70.0)).astype(int)

MACRO_TOP_DOWN_FEATURES = [
    'Macro_D1_Pos', 'Dist_Macro_D1_Resistance', 'Dist_Macro_D1_Support',
    'Macro_H4_Pos', 'Channel_400_Pos', 'Dist_Channel_400_Top', 'Dist_Channel_400_Bottom',
    'Stoch_RSI_K', 'Stoch_RSI_D', 'Stoch_RSI_Cross_Bull', 'Stoch_RSI_Cross_Bear'
]
TOP_DOWN_76_FEATS = CANONICAL_65 + MACRO_TOP_DOWN_FEATURES

# Load models
m_skripsi = joblib.load('model_m15_zone_integrated_50.pkl')
m_pro_73  = joblib.load('model_m15_pro_73_features.pkl')

# Train 76F model on history before the 11 trades
train_idx = df_feat_76.index[:-200]
def make_labels_path(dframe, tp_v=8.50, sl_v=6.50, horizon=12):
    c = dframe['close'].values; h = dframe['high'].values; l = dframe['low'].values
    n = len(c); y = np.zeros(n, dtype=int)
    for i in range(n - horizon):
        p0 = c[i]; b_tp = p0 + tp_v; b_sl = p0 - sl_v; s_tp = p0 - tp_v; s_sl = p0 + sl_v
        b_hit = 0
        for s in range(1, horizon + 1):
            if h[i+s] >= b_tp: b_hit = 1; break
            elif l[i+s] <= b_sl: b_hit = -1; break
        s_hit = 0
        for s in range(1, horizon + 1):
            if l[i+s] <= s_tp: s_hit = 1; break
            elif h[i+s] >= s_sl: s_hit = -1; break
        if b_hit == 1 and s_hit != 1: y[i] = 1
        elif s_hit == 1 and b_hit != 1: y[i] = 2
        else: y[i] = 0
    return y

y_76 = make_labels_path(df_feat_76.loc[train_idx])
clf_76 = LGBMClassifier(n_estimators=300, learning_rate=0.03, num_leaves=28, max_depth=6, min_child_samples=40, subsample=0.8, colsample_bytree=0.8, class_weight='balanced', random_state=42, verbose=-1, objective='multiclass', num_class=3)
clf_76.fit(df_feat_76.loc[train_idx, TOP_DOWN_76_FEATS].values, y_76)

print("="*140)
print(f"{'No':<3} | {'Waktu (WIB)':<16} | {'Hist Live (Forward)':<20} | {'Model Skripsi (65F)':<28} | {'Model PRO (73F)':<28} | {'Model Makro (76F)':<28}")
print("="*140)

def simulate_trade(entry_time_gmt, entry_p, sig_type, tp_pts=85, sl_pts=65):
    # Check future candles up to 24 bars
    sub = df_m.loc[entry_time_gmt:].iloc[1:25]
    if sig_type == 'SELL':
        tp_target = entry_p - tp_pts * 0.1
        sl_target = entry_p + sl_pts * 0.1
        for idx, r in sub.iterrows():
            if r['low'] <= tp_target:
                return 'WIN (+8.50)'
            if r['high'] >= sl_target:
                return 'LOSS (-6.50)'
        # If neither hit within 24 bars, calculate pnl at end
        final_p = sub.iloc[-1]['close'] if len(sub)>0 else entry_p
        pnl = (entry_p - final_p) * 10
        return f'FLOAT ({pnl:+.1f})'
    elif sig_type == 'BUY':
        tp_target = entry_p + tp_pts * 0.1
        sl_target = entry_p - sl_pts * 0.1
        for idx, r in sub.iterrows():
            if r['high'] >= tp_target:
                return 'WIN (+8.50)'
            if r['low'] <= sl_target:
                return 'LOSS (-6.50)'
        final_p = sub.iloc[-1]['close'] if len(sub)>0 else entry_p
        pnl = (final_p - entry_p) * 10
        return f'FLOAT ({pnl:+.1f})'
    return 'STANDBY'

for i, t in enumerate(tickets, 1):
    deals = mt5.history_deals_get(position=t)
    din, dout = deals[0], deals[1]
    t_open_gmt = pd.to_datetime(din.time, unit='s')
    t_open_m15 = t_open_gmt.floor('15min')
    t_bar_closed = t_open_m15 - pd.Timedelta(minutes=15)
    t_wib_str = (t_open_gmt + pd.Timedelta(hours=7)).strftime('%d-%m %H:%M')
    
    hist_res = "WIN" if dout.profit > 0 else "LOSS"
    hist_str = f"SELL ({hist_res} ${dout.profit:+.2f})"
    
    # Skripsi 65F
    row_65 = df_feat_65.loc[[t_bar_closed], CANONICAL_65]
    p_sk = m_skripsi.predict_proba(row_65)[0]
    # Check session penalty
    hr_wib = (t_open_gmt + pd.Timedelta(hours=7)).hour
    eff_th = 54.5 + (12.0 if hr_wib in [6, 9, 10, 13, 16, 19, 20, 21, 22] else (4.0 if hr_wib in [8, 14, 17, 18] else 0.0))
    sig_sk = 'SELL' if (p_sk[2]*100 >= eff_th or p_sk[2] >= 0.50) else 'STANDBY'
    res_sk = simulate_trade(t_open_m15, din.price, sig_sk)
    sk_out = f"SELL ({p_sk[2]*100:.1f}%) -> {res_sk}" if sig_sk=='SELL' else f"STANDBY (S:{p_sk[2]*100:.1f}%)"
    
    # PRO 73F
    row_73 = df_feat_73.loc[[t_bar_closed], PRO_73_FEATS]
    p_pr = m_pro_73.predict_proba(row_73)[0]
    sig_pr = 'SELL' if p_pr[2]*100 >= 54.5 else ('SELL (Soft)' if p_pr[2]*100 >= 50.0 else 'STANDBY')
    res_pr = simulate_trade(t_open_m15, din.price, 'SELL') if 'SELL' in sig_pr else 'STANDBY'
    pr_out = f"{sig_pr} ({p_pr[2]*100:.1f}%) -> {res_pr}" if 'SELL' in sig_pr else f"STANDBY (S:{p_pr[2]*100:.1f}%)"
    
    # Makro 76F
    row_76 = df_feat_76.loc[[t_bar_closed], TOP_DOWN_76_FEATS]
    p_mk = clf_76.predict_proba(row_76.values)[0]
    sig_mk = 'SELL' if p_mk[2]*100 >= 54.5 else ('SELL (Soft)' if p_mk[2]*100 >= 50.0 else 'STANDBY')
    res_mk = simulate_trade(t_open_m15, din.price, 'SELL') if 'SELL' in sig_mk else 'STANDBY'
    mk_out = f"{sig_mk} ({p_mk[2]*100:.1f}%) -> {res_mk}" if 'SELL' in sig_mk else f"STANDBY (S:{p_mk[2]*100:.1f}%)"
    
    print(f"{i:<3} | {t_wib_str:<16} | {hist_str:<20} | {sk_out:<28} | {pr_out:<28} | {mk_out:<28}")

print("="*140)
mt5.shutdown()
