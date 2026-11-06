"""
Test of Persistent Wave State Machine Microstructure for 10x Datasets
"""
import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd
from datetime import datetime, timedelta

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
DATA_DIR = os.path.join(BASE_DIR, "data_synthetic_10x")

def generate_wave_persistent_dataset(seed, dataset_id):
    np.random.seed(seed)
    N_CANDLES = 6000
    BASE_XAU = 3870.0
    BASE_DXY = 104.50
    
    start_time = datetime(2026, 6, 1, 0, 0)
    current_time = start_time
    
    times = []
    opens_xau = []; highs_xau = []; lows_xau = []; closes_xau = []; vols_xau = []
    opens_dxy = []; highs_dxy = []; lows_dxy = []; closes_dxy = []; vols_dxy = []
    
    cur_xau = BASE_XAU + np.random.uniform(-10.0, 10.0)
    cur_dxy = BASE_DXY + np.random.uniform(-0.5, 0.5)
    macro_anchor = cur_xau
    
    current_day = current_time.date()
    asia_high = cur_xau + 5.0
    asia_low  = cur_xau - 5.0
    
    # Wave state machine
    # States: 'ASIA_RANGE', 'LONDON_SWEEP', 'LONDON_EXPAND', 'NY_IMPULSE', 'NY_PULLBACK', 'CLOSE'
    trend_dir = np.random.choice([1, -1])
    wave_state = 'ASIA_RANGE'
    wave_bars_left = 28
    
    for i in range(N_CANDLES):
        while current_time.weekday() >= 5:
            current_time += timedelta(minutes=15)
            
        times.append(current_time)
        hour = current_time.hour
        
        # New Day Reset
        if current_time.date() != current_day:
            current_day = current_time.date()
            dist_anchor = cur_xau - macro_anchor
            # Soft macro anchor reversion to keep price within realistic quarterly channel ($3700 - $4100)
            revert_prob = 0.50 + np.clip(dist_anchor / 350.0, -0.30, 0.30)
            trend_dir = -1 if np.random.rand() < revert_prob else 1
            asia_high = cur_xau + np.random.uniform(4.0, 7.0)
            asia_low  = cur_xau - np.random.uniform(4.0, 7.0)
            wave_state = 'ASIA_RANGE'
            wave_bars_left = 28
            
        # State transitions based on session and wave memory
        if 0 <= hour < 7:
            session_mult = 0.65
            asia_mid = (asia_high + asia_low) / 2.0
            revert = (asia_mid - cur_xau) * 0.15
            delta_xau = revert + np.random.normal(0, 1.2 * session_mult)
            asia_high = max(asia_high, cur_xau + 0.8)
            asia_low  = min(asia_low, cur_xau - 0.8)
            
        elif 7 <= hour < 11:
            session_mult = 1.35
            # Judas sweep followed by sustained London expansion
            if wave_state != 'LONDON_EXPAND':
                if cur_xau >= asia_high - 1.0: # Sweep high -> trigger bear expansion
                    trend_dir = -1
                    wave_state = 'LONDON_EXPAND'
                    wave_bars_left = 12
                elif cur_xau <= asia_low + 1.0: # Sweep low -> trigger bull expansion
                    trend_dir = 1
                    wave_state = 'LONDON_EXPAND'
                    wave_bars_left = 12
                else:
                    delta_xau = trend_dir * np.random.uniform(1.5, 3.5) + np.random.normal(0, 1.2)
            
            if wave_state == 'LONDON_EXPAND':
                # Persistent expansion in trend_dir
                delta_xau = trend_dir * np.random.uniform(2.5, 5.5) + np.random.normal(0, 0.8)
                wave_bars_left -= 1
                if wave_bars_left <= 0:
                    wave_state = 'NY_PULLBACK'
                    wave_bars_left = 4
                    
        elif 11 <= hour < 19:
            session_mult = 1.55
            # Persistent alternating waves: 10-18 bars impulse -> 3-5 bars pullback
            if wave_bars_left <= 0:
                if wave_state == 'NY_IMPULSE':
                    wave_state = 'NY_PULLBACK'
                    wave_bars_left = np.random.randint(3, 6) # Healthy 3-5 bar retracement
                else:
                    wave_state = 'NY_IMPULSE'
                    wave_bars_left = np.random.randint(10, 18) # Sustained 10-18 bar institutional drive!
                    
            if wave_state == 'NY_IMPULSE':
                # Strong persistent trend momentum with small variance
                delta_xau = trend_dir * np.random.uniform(2.8, 6.2) + np.random.normal(0, 1.0)
            else: # Pullback into EMA/FVG
                delta_xau = -trend_dir * np.random.uniform(1.2, 2.8) + np.random.normal(0, 0.8)
            wave_bars_left -= 1
            
        else: # Close
            session_mult = 0.70
            delta_xau = np.random.normal(0, 1.6 * session_mult)
            
        open_x = cur_xau
        close_x = open_x + delta_xau
        
        # Asymmetric realistic wicks
        if close_x >= open_x:
            wick_low  = abs(np.random.normal(0, 1.4 * session_mult))
            wick_high = abs(np.random.normal(0, 2.2 * session_mult))
        else:
            wick_low  = abs(np.random.normal(0, 2.2 * session_mult))
            wick_high = abs(np.random.normal(0, 1.4 * session_mult))
            
        high_x = max(open_x, close_x) + wick_high
        low_x  = min(open_x, close_x) - wick_low
        
        # Macro DXY Inverse Coupling (-0.88 correlation)
        delta_dxy = -delta_xau * 0.0095 + np.random.normal(0, 0.015 * session_mult)
        open_d = cur_dxy
        close_d = open_d + delta_dxy
        high_d = max(open_d, close_d) + abs(np.random.normal(0, 0.01 * session_mult))
        low_d  = min(open_d, close_d) - abs(np.random.normal(0, 0.01 * session_mult))
        
        vol_x = int(np.random.uniform(1400, 5200) * session_mult)
        vol_d = int(np.random.uniform(600, 2400) * session_mult)
        
        opens_xau.append(round(open_x, 2)); highs_xau.append(round(high_x, 2))
        lows_xau.append(round(low_x, 2)); closes_xau.append(round(close_x, 2))
        vols_xau.append(vol_x)
        opens_dxy.append(round(open_d, 4)); highs_dxy.append(round(high_d, 4))
        lows_dxy.append(round(low_d, 4)); closes_dxy.append(round(close_d, 4))
        vols_dxy.append(vol_d)
        
        cur_xau = close_x
        cur_dxy = close_d
        current_time += timedelta(minutes=15)
        
    df = pd.DataFrame({
        'time': times,
        'open': opens_xau, 'high': highs_xau, 'low': lows_xau, 'close': closes_xau, 'tick_volume': vols_xau,
        'dxy_open': opens_dxy, 'dxy_high': highs_dxy, 'dxy_low': lows_dxy, 'dxy_close': closes_dxy, 'dxy_volume': vols_dxy
    })
    
    file_name = f"DATA_SYNTHETIC_QUARTER_3M_SEED_{seed}.csv"
    save_path = os.path.join(DATA_DIR, file_name)
    df.to_csv(save_path, index=False)
    
    green_pct = np.mean(df['close'] >= df['open']) * 100
    atr14 = np.mean(df['high'] - df['low'])
    body_mean = np.mean(abs(df['close'] - df['open']))
    corr = df['close'].pct_change().corr(df['dxy_close'].pct_change())
    p_min = df['close'].min(); p_max = df['close'].max()
    print(f"Dataset #{dataset_id:02d} (Seed {seed}): Range [${p_min:.1f} - ${p_max:.1f}] | Green: {green_pct:.1f}% | ATR: ${atr14:.2f} | Body: ${body_mean:.2f} | Corr: {corr:.2f}")
    return save_path

if __name__ == '__main__':
    print("=" * 115)
    print("🚀 GENERATING 10 INSTITUTIONAL WAVE-PERSISTENT DATASETS (6000 M15 CANDLES / ~3 MONTHS)")
    print("=" * 115)
    for idx, s in enumerate([101, 102, 103, 104, 105, 106, 107, 108, 109, 110], 1):
        generate_wave_persistent_dataset(s, idx)
    print("=" * 115)
    print("✅ All 10 Wave-Persistent Datasets Successfully Generated!")
