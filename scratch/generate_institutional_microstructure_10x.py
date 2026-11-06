"""
=============================================================================
GENERATOR 10 DATASET SINTETIS REALISTIS INSTITUSIONAL (6.000 LILIN / ~3 BULAN)
BERBASIS PROSES MIKROSTRUKTUR PASAR EMAS (SMC, FVG, SWEEP, DXY, REGIME SHIFT)
=============================================================================
Karakteristik:
1. 4 Siklus Sesi Bursa Harian (Asia Range, London Sweep, NY Trend, Close)
2. Gelombang Impuls Tren Positif Autokorelasi (Momentum Bersambung 15-45 lilin)
3. Retracement Pullback ke FVG / EMA21 yang Dihormati Pasar
4. Manipulasi Likuiditas (Judas Swing Sesi London men-sweep Puncak/Lembah Asia)
5. Korelasi Terbalik Makro dengan DXY (-0.85)
6. ATR Realistis XAUUSD (~$7.50 USD)
7. Bersifat Stokastik, Acak, dan Unpredictable pada Tiap Seed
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
BASE_XAU = 2650.0
BASE_DXY = 104.50

def generate_institutional_dataset(seed, dataset_id):
    np.random.seed(seed)
    
    start_time = datetime(2026, 6, 1, 0, 0)
    current_time = start_time
    
    times = []
    opens_xau = []; highs_xau = []; lows_xau = []; closes_xau = []; vols_xau = []
    opens_dxy = []; highs_dxy = []; lows_dxy = []; closes_dxy = []; vols_dxy = []
    
    cur_xau = BASE_XAU + np.random.uniform(-10.0, 10.0)
    cur_dxy = BASE_DXY + np.random.uniform(-0.5, 0.5)
    
    # State tracking
    current_day = current_time.date()
    asia_high = cur_xau + 4.0
    asia_low  = cur_xau - 4.0
    
    regime = 'ASIA_CHOP' # 'ASIA_CHOP', 'LONDON_SWEEP', 'NY_TREND', 'NY_PULLBACK'
    regime_steps_left = 28
    trend_dir = 1 # 1 for bull, -1 for bear
    
    for i in range(N_CANDLES):
        # Skip weekend (Sabtu & Minggu bursa tutup)
        while current_time.weekday() >= 5:
            current_time += timedelta(minutes=15)
            
        times.append(current_time)
        hour = current_time.hour
        
        # Reset Asian range pada awal hari
        if current_time.date() != current_day:
            current_day = current_time.date()
            asia_high = cur_xau + np.random.uniform(3.0, 6.0)
            asia_low  = cur_xau - np.random.uniform(3.0, 6.0)
            trend_dir = np.random.choice([1, -1])
            
        # Update sesi pasar
        if 0 <= hour < 7: # Sesi Asia: Konsolidasi di dalam range
            session_vol = 0.55
            # Mean reversion ke tengah range Asia
            asia_mid = (asia_high + asia_low) / 2.0
            revert_drift = (asia_mid - cur_xau) * 0.08
            noise = np.random.normal(0, 1.2 * session_vol)
            delta_xau = revert_drift + noise
            asia_high = max(asia_high, cur_xau + abs(delta_xau))
            asia_low  = min(asia_low, cur_xau - abs(delta_xau))
            
        elif 7 <= hour < 10: # London Open: Likuiditas Sweep (Judas Swing)
            session_vol = 1.45
            # Sweep puncak atau lembah Asia
            if cur_xau > asia_high - 1.5:
                # Sweep puncak lalu reject
                delta_xau = np.random.choice([-1.0, 1.0], p=[0.75, 0.25]) * np.random.uniform(2.5, 6.0)
            elif cur_xau < asia_low + 1.5:
                # Sweep lembah lalu bounce
                delta_xau = np.random.choice([1.0, -1.0], p=[0.75, 0.25]) * np.random.uniform(2.5, 6.0)
            else:
                delta_xau = trend_dir * np.random.uniform(1.5, 4.5) + np.random.normal(0, 1.5)
                
        elif 10 <= hour < 19: # New York / London Overlap: Gelombang Impuls Tren & Pullback FVG
            session_vol = 1.65
            if np.random.rand() < 0.65:
                # Impuls searah tren institusional (Momentum berkelanjutan)
                delta_xau = trend_dir * np.random.uniform(2.0, 5.5) + np.random.normal(0, 1.8)
            else:
                # Retracement / Pullback FVG sehat (30-40% pullback)
                delta_xau = -trend_dir * np.random.uniform(1.0, 2.5) + np.random.normal(0, 1.2)
                
        else: # Penutupan Sesi
            session_vol = 0.65
            delta_xau = np.random.normal(0, 1.5 * session_vol)
            
        # Pembentukan Candle XAUUSD (ATR Realistis ~$7.50 USD)
        delta_xau *= 1.45
        open_x = cur_xau
        close_x = open_x + delta_xau
        wick_up = abs(np.random.normal(0, 2.5 * session_vol))
        wick_dn = abs(np.random.normal(0, 2.5 * session_vol))
        high_x = max(open_x, close_x) + wick_up
        low_x = min(open_x, close_x) - wick_dn
        
        # DXY Inversion (-0.85 korelasi terbalik)
        delta_dxy = -delta_xau * 0.013 + np.random.normal(0, 0.025 * session_vol)
        open_d = cur_dxy
        close_d = open_d + delta_dxy
        high_d = max(open_d, close_d) + abs(np.random.normal(0, 0.015 * session_vol))
        low_d = min(open_d, close_d) - abs(np.random.normal(0, 0.015 * session_vol))
        
        vol_x = int(np.random.uniform(1000, 4500) * session_vol)
        vol_d = int(np.random.uniform(600, 2500) * session_vol)
        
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
    corr = df['close'].pct_change().corr(df['dxy_close'].pct_change())
    
    file_name = f"DATA_SYNTHETIC_QUARTER_3M_SEED_{seed}.csv"
    save_path = os.path.join(DATA_DIR, file_name)
    df.to_csv(save_path, index=False)
    
    print(f"Dataset #{dataset_id:02d} (Seed {seed}): {len(df)} candles | Green: {green_pct:.1f}% | ATR: ${atr14:.2f} | XAU-DXY Corr: {corr:.2f} -> {file_name}")
    return save_path

if __name__ == '__main__':
    print("=" * 110)
    print("🚀 GENERASI 10 DATASET SINTETIS INSTITUSIONAL (6.000 LILIN M15 / ~3 BULAN)")
    print("=" * 110)
    seeds = [101, 102, 103, 104, 105, 106, 107, 108, 109, 110]
    for idx, s in enumerate(seeds, 1):
        generate_institutional_dataset(s, idx)
    print("=" * 110)
    print("✅ Seluruh 10 Dataset Sintetis Institusional 3 Bulan Berhasil Dibuat!")
