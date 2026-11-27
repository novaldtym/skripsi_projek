import sys, os, glob, joblib, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA\scratch")

from run_accurate_10dummy_and_stability_benchmark import extract_official_features

clf_19 = joblib.load('model_m15_skripsi_65f_real_macro_v19.pkl')
clf_20 = joblib.load('model_m15_pro_73f_real_macro_v20.pkl')
clf_23 = joblib.load('model_m15_pro_79f_quant_trader_v23.pkl')

import real_macro_pipeline as rmp
import pandas as pd, numpy as np

fpath = r"d:\SKRIPSI INFORMATIKA\data_synthetic_10x\DATA_SYNTHETIC_QUARTER_3M_SEED_101.csv"
df_raw = pd.read_csv(fpath)
df_feat = extract_official_features(df_raw)

# Enrich for Ref 23
close = df_feat['close'].values; high = df_feat['high'].values; low = df_feat['low'].values; open_p = df_feat['open'].values
s_high_40 = df_feat['high'].rolling(40, min_periods=20).max().values
s_low_40  = df_feat['low'].rolling(40, min_periods=20).min().values
s_range_40 = np.maximum(s_high_40 - s_low_40, 0.01)
pd_ratio = np.clip((close - s_low_40) / s_range_40, 0.0, 1.0)
df_feat['PD_Array_Ratio'] = pd_ratio

atr_14 = df_feat['ATR_14'].values if 'ATR_14' in df_feat.columns else np.maximum(high - low, 1.0)
candle_range = np.maximum(high - low, 0.01)
up_wick = np.maximum(0.0, high - np.maximum(open_p, close))
lo_wick = np.maximum(0.0, np.minimum(open_p, close) - low)
up_wick_ratio = up_wick / candle_range
lo_wick_ratio = lo_wick / candle_range

df_feat['Anti_FOMO_Exhaustion_Bull'] = np.where(close > open_p, np.maximum(0.0, (close - open_p) / (atr_14 + 1e-6) - 1.0), 0.0)
df_feat['Anti_FOMO_Exhaustion_Bear'] = np.where(close < open_p, np.maximum(0.0, (open_p - close) / (atr_14 + 1e-6) - 1.0), 0.0)
df_feat['Rejection_Wick_Floor'] = np.where(pd_ratio < 0.35, lo_wick_ratio, 0.0)
df_feat['Rejection_Wick_Ceiling'] = np.where(pd_ratio > 0.65, up_wick_ratio, 0.0)

s_high_10 = df_feat['high'].shift(1).rolling(10, min_periods=5).max().values
s_low_10  = df_feat['low'].shift(1).rolling(10, min_periods=5).min().values
sweep_bear = np.where((high > s_high_10) & (close < s_high_10) & (up_wick_ratio >= 0.30), 1.0, 0.0)
sweep_bull = np.where((low < s_low_10) & (close > s_low_10) & (lo_wick_ratio >= 0.30), 1.0, 0.0)
df_feat['Liquidity_Sweep_Signal'] = sweep_bull - sweep_bear

FEATS_REF_23 = rmp.FEATS_PRO_73 + [
    'PD_Array_Ratio', 'Anti_FOMO_Exhaustion_Bull', 'Anti_FOMO_Exhaustion_Bear',
    'Rejection_Wick_Floor', 'Rejection_Wick_Ceiling', 'Liquidity_Sweep_Signal'
]

def sim_np(clf, X, c_arr, h_arr, l_arr, th_val=58.0, tp=8.50, sl=6.50, horizon=24, friction=0.35):
    probs = clf.predict_proba(X)
    n = len(c_arr)
    act = -1; trades = []
    bal = 500.0; peak = 500.0; max_dd = 0.0
    for i in range(n - horizon):
        if i <= act: continue
        p = probs[i]; pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
        sig = None
        if pb >= th_val and pb > ps and pb > pn: sig = 'BUY'
        elif ps >= th_val and ps > pb and ps > pn: sig = 'SELL'
        else: continue
        entry = c_arr[i]; res = None; pnl = 0.0
        for s in range(1, horizon + 1):
            ci = i + s
            if sig == 'BUY':
                if l_arr[ci] <= entry - sl: res = 'LOSS'; pnl = -sl - friction; act = ci; break
                if h_arr[ci] >= entry + tp: res = 'WIN'; pnl = tp - friction; act = ci; break
            else:
                if h_arr[ci] >= entry + sl: res = 'LOSS'; pnl = -sl - friction; act = ci; break
                if l_arr[ci] <= entry - tp: res = 'WIN'; pnl = tp - friction; act = ci; break
        if res is None:
            cx = c_arr[i + horizon]
            diff = (cx - entry) if sig == 'BUY' else (entry - cx)
            pnl = diff - friction; res = 'WIN' if pnl > 0 else 'LOSS'; act = i + horizon
        bal += pnl
        if bal > peak: peak = bal
        if peak - bal > max_dd: max_dd = peak - bal
        trades.append((res, pnl))
    n_t = len(trades)
    w = sum(1 for x in trades if x[0] == 'WIN')
    l = sum(1 for x in trades if x[0] == 'LOSS')
    wr = (w / n_t * 100) if n_t > 0 else 0.0
    return {'trades': n_t, 'win': w, 'loss': l, 'wr': wr, 'pnl': bal - 500.0, 'max_dd': max_dd}

c = df_feat['close'].values; h = df_feat['high'].values; l = df_feat['low'].values
r19 = sim_np(clf_19, df_feat[rmp.FEATS_SKRIPSI_65].values, c, h, l, th_val=58.0)
r20 = sim_np(clf_20, df_feat[rmp.FEATS_PRO_73].values, c, h, l, th_val=58.0)
r23 = sim_np(clf_23, df_feat[FEATS_REF_23].values, c, h, l, th_val=58.0)

print("SEED 101 (Horizon 24):")
print(f"  Ref 19: Trades={r19['trades']}, WR={r19['wr']:.1f}%, PnL=+${r19['pnl']:.2f}")
print(f"  Ref 20: Trades={r20['trades']}, WR={r20['wr']:.1f}%, PnL=+${r20['pnl']:.2f}")
print(f"  Ref 23: Trades={r23['trades']}, WR={r23['wr']:.1f}%, PnL=+${r23['pnl']:.2f}")

