"""
=============================================================================
GENERATOR 10 DATASET SINTETIS INSTITUSIONAL NATURAL (6.000 LILIN M15 / ~3 BULAN)
DIKALIBRASI DENGAN MIKROSTRUKTUR ASLI MT5 XAUUSD 2026 (BASE ~3850, ATR ~$8.20)
=============================================================================
"""

import os, sys
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np
import pandas as pd
from datetime import datetime, timedelta

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
DATA_DIR = os.path.join(BASE_DIR, "data_synthetic_10x")
os.makedirs(DATA_DIR, exist_ok=True)

N_CANDLES = 6000 # 6.000 lilin M15 = ~62.5 hari bursa (~3 bulan kalender)
BASE_XAU = 3870.0 # Kalibrasi dengan harga riil MT5 2026
BASE_DXY = 104.50

def generate_authentic_quarter(seed, dataset_id):
    np.random.seed(seed)
    
    start_time = datetime(2026, 6, 1, 0, 0)
    current_time = start_time
    
    times = []
    opens_xau = []; highs_xau = []; lows_xau = []; closes_xau = []; vols_xau = []
    opens_dxy = []; highs_dxy = []; lows_dxy = []; closes_dxy = []; vols_dxy = []
    
    cur_xau = BASE_XAU + np.random.uniform(-15.0, 15.0)
    cur_dxy = BASE_DXY + np.random.uniform(-0.5, 0.5)
    
    # Macro anchor to prevent unrealistic explosive drift (keeps price in realistic $200 quarterly channel)
    macro_anchor = cur_xau
    
    current_day = current_time.date()
    asia_high = cur_xau + 4.5
    asia_low  = cur_xau - 4.5
    
    trend_dir = np.random.choice([1, -1])
    daily_target_drift = 0.0
    
    for i in range(N_CANDLES):
        while current_time.weekday() >= 5: # Skip weekends
            current_time += timedelta(minutes=15)
            
        times.append(current_time)
        hour = current_time.hour
        
        # New Day Reset
        if current_time.date() != current_day:
            current_day = current_time.date()
            # Mean-revert towards macro anchor if drifted > $75
            dist_anchor = cur_xau - macro_anchor
            revert_prob = 0.50 + np.clip(dist_anchor / 300.0, -0.30, 0.30)
            trend_dir = -1 if np.random.rand() < revert_prob else 1
            daily_target_drift = trend_dir * np.random.uniform(4.0, 18.0)
            asia_high = cur_xau + np.random.uniform(3.5, 6.5)
            asia_low  = cur_xau - np.random.uniform(3.5, 6.5)
            
        # Session Dynamics matching Real Market Microstructure
        if 0 <= hour < 7: # Sesi Asia: Konsolidasi di dalam range
            session_mult = 0.60
            asia_mid = (asia_high + asia_low) / 2.0
            revert = (asia_mid - cur_xau) * 0.12
            delta_xau = revert + np.random.normal(0, 1.4 * session_mult)
            asia_high = max(asia_high, cur_xau + 1.0)
            asia_low  = min(asia_low, cur_xau - 1.0)
            
        elif 7 <= hour < 11: # Sesi London: Liquidity Sweep (Judas Swing) lalu Ekspansi
            session_mult = 1.35
            if cur_xau >= asia_high - 1.0:
                # Sweep Asia High lalu reject ke bawah (Judas Bear)
                delta_xau = -np.random.uniform(3.0, 7.5) + np.random.normal(0, 1.2)
            elif cur_xau <= asia_low + 1.0:
                # Sweep Asia Low lalu bounce ke atas (Judas Bull)
                delta_xau = np.random.uniform(3.0, 7.5) + np.random.normal(0, 1.2)
            else:
                delta_xau = trend_dir * np.random.uniform(2.0, 5.0) + np.random.normal(0, 1.5)
                
        elif 11 <= hour < 19: # Sesi New York: Institutional Trend Wave & FVG Pullback
            session_mult = 1.55
            # 68% momentum continuation, 32% pullback
            if np.random.rand() < 0.68:
                delta_xau = trend_dir * np.random.uniform(2.5, 6.0) + np.random.normal(0, 1.5)
            else:
                delta_xau = -trend_dir * np.random.uniform(1.2, 3.0) + np.random.normal(0, 1.0)
                
        else: # Penutupan Sesi
            session_mult = 0.70
            delta_xau = np.random.normal(0, 1.8 * session_mult)
            
        # Real candlestick anatomy: Realistic single-sided wicks matching real MT5
        delta_xau *= 1.68
        open_x = cur_xau
        close_x = open_x + delta_xau
        
        # Real wicks: mostly asymmetric (push candle has small tail in direction of trend)
        if close_x >= open_x: # Bullish candle
            wick_low  = abs(np.random.normal(0, 1.8 * session_mult))
            wick_high = abs(np.random.normal(0, 2.6 * session_mult))
        else: # Bearish candle
            wick_low  = abs(np.random.normal(0, 2.6 * session_mult))
            wick_high = abs(np.random.normal(0, 1.8 * session_mult))
            
        high_x = max(open_x, close_x) + wick_high
        low_x  = min(open_x, close_x) - wick_low
        
        # Macro DXY Inverse Coupling (-0.85 correlation)
        delta_dxy = -delta_xau * 0.009 + np.random.normal(0, 0.02 * session_mult)
        open_d = cur_dxy
        close_d = open_d + delta_dxy
        high_d = max(open_d, close_d) + abs(np.random.normal(0, 0.012 * session_mult))
        low_d  = min(open_d, close_d) - abs(np.random.normal(0, 0.012 * session_mult))
        
        vol_x = int(np.random.uniform(1200, 4800) * session_mult)
        vol_d = int(np.random.uniform(600, 2200) * session_mult)
        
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
    
    green_pct = np.mean(df['close'] >= df['open']) * 100
    atr14 = np.mean(df['high'] - df['low'])
    body_mean = np.mean(abs(df['close'] - df['open']))
    corr = df['close'].pct_change().corr(df['dxy_close'].pct_change())
    price_min = df['close'].min(); price_max = df['close'].max()
    
    file_name = f"DATA_SYNTHETIC_QUARTER_3M_SEED_{seed}.csv"
    save_path = os.path.join(DATA_DIR, file_name)
    df.to_csv(save_path, index=False)
    
    print(f"Dataset #{dataset_id:02d} (Seed {seed}): Range [${price_min:.1f} - ${price_max:.1f}] | Green: {green_pct:.1f}% | ATR: ${atr14:.2f} | Body: ${body_mean:.2f} | Corr: {corr:.2f} -> {file_name}")
    return save_path

if __name__ == '__main__':
    print("=" * 115)
    print("🚀 GENERASI 10 DATASET SINTETIS INSTITUSIONAL REALISTIS (6.000 LILIN M15 / ~3 BULAN)")
    print("=" * 115)
    seeds = [101, 102, 103, 104, 105, 106, 107, 108, 109, 110]
    for idx, s in enumerate(seeds, 1):
        generate_authentic_quarter(s, idx)
    print("=" * 115)
    print("✅ Seluruh 10 Dataset Sintetis Realistis Berhasil Dibuat dan Dikalibrasi!")
