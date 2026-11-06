import sys, os, warnings, joblib
warnings.filterwarnings('ignore')
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")

import numpy as np
import pandas as pd
import datetime
from lightgbm import LGBMClassifier
import real_macro_pipeline as rmp

path_65 = r"d:\SKRIPSI INFORMATIKA\model_m15_skripsi_65f_real_macro_v19.pkl"
path_73 = r"d:\SKRIPSI INFORMATIKA\model_m15_pro_73f_real_macro_v20.pkl"

clf_65 = joblib.load(path_65)
clf_73 = joblib.load(path_73)

feats_65 = rmp.FEATS_SKRIPSI_65
feats_73 = rmp.FEATS_PRO_73

HORIZON = 8
TP = 8.50
SL = 6.50
FRICTION = 0.35

def generate_realistic_quarter(seed=101, n_candles=6000, start_price=4020.0):
    np.random.seed(seed)
    start_dt = datetime.datetime(2026, 1, 1, 0, 0)
    timestamps = [start_dt + datetime.timedelta(minutes=15 * i) for i in range(n_candles)]
    
    current_regime = 0
    regime_lengths = {0: (30, 80), 1: (20, 60), 2: (20, 60), 3: (6, 15)}
    remaining = np.random.randint(*regime_lengths[current_regime])
    
    sup = start_price - 14.0
    res = start_price + 14.0
    
    opens, highs, lows, closes, vols = [], [], [], [], []
    cur_p = start_price
    
    for i in range(n_candles):
        if remaining <= 0:
            if current_regime == 0:
                current_regime = np.random.choice([1, 2, 3], p=[0.42, 0.42, 0.16])
            elif current_regime in [1, 2]:
                current_regime = 0
                sup = cur_p - np.random.uniform(10.0, 18.0)
                res = cur_p + np.random.uniform(10.0, 18.0)
            else:
                current_regime = 0
                sup = cur_p - np.random.uniform(12.0, 20.0)
                res = cur_p + np.random.uniform(12.0, 20.0)
            remaining = np.random.randint(*regime_lengths[current_regime])
        remaining -= 1
        
        base_vol = np.random.uniform(2.8, 5.2)
        macro_pull = (start_price - cur_p) * 0.003
        
        if current_regime == 0:
            mid = (sup + res) / 2.0
            revert = (mid - cur_p) * 0.07
            delta = revert + np.random.normal(0, base_vol * 0.7) + macro_pull
            sweep = (cur_p >= res - 2.5) or (cur_p <= sup + 2.5)
        elif current_regime == 1:
            delta = np.random.uniform(1.0, 3.2) + np.random.normal(0, base_vol * 0.7) + macro_pull
            sweep = False
        elif current_regime == 2:
            delta = -np.random.uniform(1.0, 3.2) + np.random.normal(0, base_vol * 0.7) + macro_pull
            sweep = False
        else:
            base_vol = np.random.uniform(7.0, 14.0)
            delta = np.random.normal(0, base_vol)
            sweep = True
            
        c_open = cur_p
        c_close = c_open + delta
        
        if delta >= 0:
            up_w = np.random.exponential(scale=base_vol * 0.5)
            lo_w = np.random.exponential(scale=base_vol * 0.35)
            if sweep and delta > 0: up_w += np.random.uniform(3.0, 7.0)
            c_high = max(c_open, c_close) + up_w
            c_low  = min(c_open, c_close) - lo_w
        else:
            up_w = np.random.exponential(scale=base_vol * 0.35)
            lo_w = np.random.exponential(scale=base_vol * 0.5)
            if sweep and delta < 0: lo_w += np.random.uniform(3.0, 7.0)
            c_high = max(c_open, c_close) + up_w
            c_low  = min(c_open, c_close) - lo_w
            
        vol_b = np.random.uniform(400, 1500)
        if abs(delta) > 5.5 or sweep: vol_b *= np.random.uniform(1.8, 3.5)
        
        opens.append(round(c_open, 2)); highs.append(round(c_high, 2))
        lows.append(round(c_low, 2)); closes.append(round(c_close, 2))
        vols.append(int(vol_b))
        cur_p = c_close
        
    df_m15 = pd.DataFrame({
        'time': timestamps, 'open': opens, 'high': highs, 'low': lows, 'close': closes, 'tick_volume': vols
    }).set_index('time')
    
    # Synthesize matched Correlated DXY
    xau_ret = df_m15['close'].pct_change().fillna(0)
    dxy_ret = -0.78 * xau_ret + np.random.normal(0, 0.0006, n_candles)
    dxy_c = 104.5 * np.cumprod(1 + dxy_ret)
    df_dxy = pd.DataFrame({
        'time': timestamps,
        'open': dxy_c * (1 + np.random.normal(0, 0.0002, n_candles)),
        'high': dxy_c * (1 + np.abs(np.random.normal(0, 0.0005, n_candles))),
        'low': dxy_c * (1 - np.abs(np.random.normal(0, 0.0005, n_candles))),
        'close': dxy_c,
        'tick_volume': np.random.randint(300, 900, n_candles)
    }).set_index('time')
    
    df_h1 = df_m15.resample('1h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'}).dropna()
    df_h4 = df_m15.resample('4h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'}).dropna()
    
    return df_m15, df_h1, df_h4, df_dxy

def run_simulation(model, df_feat, feats, th_val=54.5):
    c_arr = df_feat['close'].values; h_arr = df_feat['high'].values; l_arr = df_feat['low'].values
    probs = model.predict_proba(df_feat[feats].values)
    n = len(c_arr)
    trades = []
    th = th_val / 100.0
    i = 0
    while i < n - HORIZON:
        pb = probs[i, 1]; ps = probs[i, 2]; ph = probs[i, 0]
        direction = 0
        if pb >= th and pb > ps and pb > ph: direction = 1
        elif ps >= th and ps > pb and ps > ph: direction = 2
        
        if direction == 0:
            i += 1
            continue
            
        c0 = c_arr[i]
        bars_held = 0
        pnl = 0.0
        for s in range(1, HORIZON + 1):
            bars_held = s
            cur_idx = i + s
            if direction == 1:
                if l_arr[cur_idx] <= c0 - SL:
                    pnl = -SL - FRICTION; break
                elif h_arr[cur_idx] >= c0 + TP:
                    pnl = TP - FRICTION; break
            else:
                if h_arr[cur_idx] >= c0 + SL:
                    pnl = -SL - FRICTION; break
                elif l_arr[cur_idx] <= c0 - TP:
                    pnl = TP - FRICTION; break
                    
        if pnl == 0.0:
            c_exit = c_arr[i + HORIZON]
            bars_held = HORIZON
            gross = (c_exit - c0) if direction == 1 else (c0 - c_exit)
            pnl = gross - FRICTION
            
        trades.append(pnl)
        i += bars_held
        
    wins = [x for x in trades if x > 0]
    wr = len(wins) / len(trades) * 100 if trades else 0
    net = sum(trades)
    pf = sum(wins) / abs(sum(x for x in trades if x <= 0)) if (len(trades) - len(wins)) > 0 else 99
    return len(trades), len(wins), len(trades) - len(wins), wr, pf, net

print("="*105)
print("EVALUASI 10 DATASET PASAR SINTETIK LENGKAP (REALISTIC MARKET SCENARIOS: XAUUSD + DXY + MAKRO + SMC)")
print("Total 60.000 Lilin M15 (~2.5 Tahun Bursa Sintetik) | Ambang = 54.5% | Max Pos = 1 | Fixed 0.01 Lot")
print("="*105)
print(f"{'Seed':<10} | {'Trades 19':<10} | {'WR 19':<8} | {'PF 19':<6} | {'PnL 19 ($)':<12} | {'Trades 20':<10} | {'WR 20':<8} | {'PF 20':<6} | {'PnL 20 ($)':<12}")
print("-" * 105)

all_t19, all_w19, all_l19, all_pnl19 = 0, 0, 0, 0.0
all_t20, all_w20, all_l20, all_pnl20 = 0, 0, 0, 0.0

for s in range(101, 111):
    df_m15, df_h1, df_h4, df_dxy = generate_realistic_quarter(seed=s, n_candles=6000)
    df_feat = rmp.extract_real_macro_features(df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy)
    
    t19, w19, l19, wr19, pf19, net19 = run_simulation(clf_65, df_feat, feats_65, 54.5)
    t20, w20, l20, wr20, pf20, net20 = run_simulation(clf_73, df_feat, feats_73, 54.5)
    
    all_t19 += t19; all_w19 += w19; all_l19 += l19; all_pnl19 += net19
    all_t20 += t20; all_w20 += w20; all_l20 += l20; all_pnl20 += net20
    
    print(f"Seed #{s:<5} | {t19:<10} | {wr19:>6.2f}% | {pf19:>5.2f} | ${net19:>+10.2f} | {t20:<10} | {wr20:>6.2f}% | {pf20:>5.2f} | ${net20:>+10.2f}")

avg_wr19 = all_w19 / all_t19 * 100 if all_t19 else 0
avg_wr20 = all_w20 / all_t20 * 100 if all_t20 else 0
print("="*105)
print(f"RATA-RATA  | {all_t19/10:<10.1f} | {avg_wr19:>6.2f}% |       | ${all_pnl19/10:>+10.2f} | {all_t20/10:<10.1f} | {avg_wr20:>6.2f}% |       | ${all_pnl20/10:>+10.2f}")
print(f"TOTAL AGREGAT (60.000 LILIN):")
print(f"  * Model Skripsi 65F (Ref 19): {all_t19} Trades | {all_w19}W / {all_l19}L | WR: {avg_wr19:.2f}% | Net PnL: ${all_pnl19:+.2f} USD")
print(f"  * Model PRO 73F     (Ref 20): {all_t20} Trades | {all_w20}W / {all_l20}L | WR: {avg_wr20:.2f}% | Net PnL: ${all_pnl20:+.2f} USD")

