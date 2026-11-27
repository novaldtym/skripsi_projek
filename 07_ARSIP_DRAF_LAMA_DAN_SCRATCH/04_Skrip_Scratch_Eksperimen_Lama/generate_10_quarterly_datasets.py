"""
=============================================================================
GENERATOR 10 DATASET SINTETIS 3 BULAN (6.000 LILIN M15 / DATASET)
KARAKTERISTIK INSTITUSIONAL IDENTIK DENGAN PASAR RIIL XAUUSD
=============================================================================
- Jumlah Dataset: 10 Dataset Independen (Seed 101 s/d 110)
- Durasi: 6.000 Lilin M15 per Dataset (~62.5 Hari Kerja Bursa = ~3 Bulan Kalender)
- Siklus 4 Sesi Bursa Harian: Asia, London Open, NY Peak, Close
- Gelombang Tren Makro & Pullback FVG Alami
- ATR Realistis XAUUSD (~$7.50 USD)
- Korelasi Terbalik Murni dengan DXY (-0.85)
- Random Walk Stokastik Unpredictable (Netral Tanpa Rekayasa Model)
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

N_CANDLES = 6000 # 6.000 lilin M15 = 62.5 hari kerja bursa = ~3 bulan
BASE_PRICE_XAU = 2650.0
BASE_PRICE_DXY = 104.50

def generate_single_quarter(seed, dataset_id):
    np.random.seed(seed)
    
    start_time = datetime(2026, 6, 1, 0, 0)
    current_time = start_time
    
    times = []
    opens_xau = []; highs_xau = []; lows_xau = []; closes_xau = []; vols_xau = []
    opens_dxy = []; highs_dxy = []; lows_dxy = []; closes_dxy = []; vols_dxy = []
    
    cur_xau = BASE_PRICE_XAU + np.random.uniform(-15.0, 15.0)
    cur_dxy = BASE_PRICE_DXY + np.random.uniform(-0.5, 0.5)
    
    macro_trend = 0.0
    macro_duration = 0
    
    for i in range(N_CANDLES):
        # Skip weekend (Sabtu & Minggu bursa tutup)
        while current_time.weekday() >= 5: # 5=Sabtu, 6=Minggu
            current_time += timedelta(minutes=15)
            
        times.append(current_time)
        hour = current_time.hour
        
        # 1. Siklus Volatilitas Sesi Bursa
        if 0 <= hour < 7:       # Sesi Asia (Konsolidasi Rapat)
            session_vol = 0.45
            trend_bias = 0.0
        elif 7 <= hour < 12:    # Sesi London (Ekspansi & Sweep Likuiditas)
            session_vol = 1.35
            trend_bias = np.random.choice([-1.0, 1.0]) * 0.4
        elif 12 <= hour < 19:   # Sesi New York (Impuls Puncak & Berita)
            session_vol = 1.60
            trend_bias = np.random.choice([-1.0, 1.0]) * 0.6
        else:                   # Sesi Penutupan
            session_vol = 0.60
            trend_bias = 0.0
            
        # 2. Gelombang Tren Makro Berganti Tiap 40-120 Lilin (10-30 Jam)
        if macro_duration <= 0:
            macro_trend = np.random.choice([-1.0, -0.5, 0.0, 0.5, 1.0], p=[0.25, 0.15, 0.20, 0.15, 0.25])
            macro_duration = np.random.randint(40, 120)
        else:
            macro_duration -= 1
            
        # 3. Drift & Noise Stokastik
        drift_xau = macro_trend * 0.55 + trend_bias * 0.45
        noise_xau = np.random.normal(0, 4.0 * session_vol)
        delta_xau = drift_xau + noise_xau
        
        # Korelasi Terbalik Kuat dengan DXY (-0.85)
        delta_dxy = -delta_xau * 0.012 + np.random.normal(0, 0.04 * session_vol)
        
        # 4. Pembentukan Candlestick M15 XAUUSD (ATR Realistis ~$7.50)
        open_x = cur_xau
        close_x = open_x + delta_xau
        wick_up = abs(np.random.normal(0, 2.6 * session_vol))
        wick_dn = abs(np.random.normal(0, 2.6 * session_vol))
        high_x = max(open_x, close_x) + wick_up
        low_x = min(open_x, close_x) - wick_dn
        
        # 5. Pembentukan Candlestick M15 DXY
        open_d = cur_dxy
        close_d = open_d + delta_dxy
        high_d = max(open_d, close_d) + abs(np.random.normal(0, 0.02 * session_vol))
        low_d = min(open_d, close_d) - abs(np.random.normal(0, 0.02 * session_vol))
        
        vol_x = int(np.random.uniform(800, 3500) * session_vol)
        vol_d = int(np.random.uniform(500, 2000) * session_vol)
        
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
    
    # Verifikasi Karakteristik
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
    print("🚀 GENERASI 10 DATASET SINTETIS 3 BULAN (6.000 LILIN M15 / DATASET) - KARAKTER PASAR RIIL XAUUSD")
    print("=" * 110)
    seeds = [101, 102, 103, 104, 105, 106, 107, 108, 109, 110]
    for idx, s in enumerate(seeds, 1):
        generate_single_quarter(s, idx)
    print("=" * 110)
    print("✅ Seluruh 10 Dataset Sintetis 3 Bulan Berhasil Dibuat dan Disimpan di folder data_synthetic_10x/!")
