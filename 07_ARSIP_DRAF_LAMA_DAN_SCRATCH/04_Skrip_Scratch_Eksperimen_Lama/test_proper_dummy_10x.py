import sys, os, glob, joblib, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA\scratch")

from run_accurate_10dummy_and_stability_benchmark import extract_official_features, run_simulation

clf_19 = joblib.load('model_m15_skripsi_65f_real_macro_v19.pkl')
clf_20 = joblib.load('model_m15_pro_73f_real_macro_v20.pkl')
clf_23 = joblib.load('model_m15_pro_79f_quant_trader_v23.pkl')

FEATS_19 = clf_19.feature_name_
FEATS_20 = clf_20.feature_name_
FEATS_23 = clf_23.feature_name_

import pandas as pd, numpy as np

dummy_dir = r"d:\SKRIPSI INFORMATIKA\data_synthetic_10x"
dummy_files = sorted(glob.glob(os.path.join(dummy_dir, "DATA_SYNTHETIC_QUARTER_3M_SEED_*.csv")))

print("="*120)
print("TEST PROPER DUMMY DATA WITH SYNCHRONIZED RESAMPLED MTF (H1, H4, DXY) AS PER SECTION 16.2")
print("="*120)

for fpath in dummy_files[:5]:
    sname = os.path.basename(fpath).replace('DATA_SYNTHETIC_QUARTER_3M_', '').replace('.csv', '')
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

    r19 = run_simulation(clf_19, df_feat, FEATS_19, th_val=58.0, horizon=8)
    r20 = run_simulation(clf_20, df_feat, FEATS_20, th_val=58.0, horizon=8)
    r23 = run_simulation(clf_23, df_feat, FEATS_23, th_val=58.0, horizon=8)
    
    print(f"{sname}: Ref 19 = ${r19['pnl']:+.2f} ({r19['wr']:.1f}%, {r19['trades']} trd) | Ref 20 = ${r20['pnl']:+.2f} ({r20['wr']:.1f}%, {r20['trades']} trd) | Ref 23 = ${r23['pnl']:+.2f} ({r23['wr']:.1f}%, {r23['trades']} trd)")

