"""
GENERATOR DATA PASAR SINTETIS XAUUSD MAKSIMAL (3.500 CANDLE / 2.5 BULAN)
Titik Tolak: Harga Riil Terkini Emas $3910.89 (Jumat, 30 Oktober 2026)
Mensimulasikan Dinamika Pasar Masa Depan yang Belum Pernah Ada:
1. Regime 0: Range Konsolidasi (40%) - Mean Reversion, Rejection Wick di batas Support/Resisten.
2. Regime 1: Bullish Expansion (25%) - Higher Highs, Higher Lows, Impulsive Bullish Candlesticks.
3. Regime 2: Bearish Liquidation Waterfall (25%) - Breakdown Kuat, Volume Tinggi (seperti crash hari ini).
4. Regime 3: Liquidity Sweeps & News Volatility Shocks (10%) - Pinbar berekor panjang, false breakouts.
5. Lengkap dengan Data Gimik Input Model: DXY Sintetis Inverse, Agregasi H1, H4, D1, Sesi Bursa, Volume Surge.
"""

import os
import sys
import datetime
import numpy as np
import pandas as pd

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
SCRATCH_DIR = os.path.join(BASE_DIR, "scratch")

def generate_forward_synthetic_market(n_candles=3500, start_price=3910.89, seed=777):
    np.random.seed(seed)
    
    # Titik awal waktu: Mulai dari candle berjalan saat ini
    start_dt = datetime.datetime(2026, 10, 30, 22, 30)
    timestamps = [start_dt + datetime.timedelta(minutes=15 * i) for i in range(n_candles)]
    
    current_regime = 0  # 0: Range, 1: Bull Trend, 2: Bear Trend, 3: Shock/Sweep
    regime_lengths = {0: (35, 80), 1: (25, 60), 2: (25, 60), 3: (6, 18)}
    remaining_in_regime = np.random.randint(*regime_lengths[current_regime])
    
    cur_p = start_price
    support_level = cur_p - 14.0
    resistance_level = cur_p + 14.0
    
    opens = []
    highs = []
    lows = []
    closes = []
    volumes = []
    regimes = []
    
    for i in range(n_candles):
        # Transisi state mesin regim
        if remaining_in_regime <= 0:
            if current_regime == 0:
                # Dari range -> bisa meledak Bull, Bear waterfall, atau False Sweep
                current_regime = np.random.choice([1, 2, 3], p=[0.42, 0.42, 0.16])
            elif current_regime in [1, 2]:
                # Dari trending -> exhausted menjadi konsolidasi
                current_regime = 0
                support_level = cur_p - np.random.uniform(10.0, 20.0)
                resistance_level = cur_p + np.random.uniform(10.0, 20.0)
            else:
                # Dari shock -> range
                current_regime = 0
                support_level = cur_p - np.random.uniform(12.0, 22.0)
                resistance_level = cur_p + np.random.uniform(12.0, 22.0)
                
            remaining_in_regime = np.random.randint(*regime_lengths[current_regime])
            
        remaining_in_regime -= 1
        regimes.append(current_regime)
        
        # Volatilitas realistis XAUUSD di level $3900-$4000
        base_vol = np.random.uniform(2.6, 5.2)
        
        # Soft macro gravity (mencegah harga melenceng tidak masuk akal ke $10,000 atau $1,000)
        macro_center = 3950.0
        macro_pull = (macro_center - cur_p) * 0.002
        
        sweep_mode = False
        
        if current_regime == 0:
            # Range Konsolidasi
            mid_p = (support_level + resistance_level) / 2.0
            reversion = (mid_p - cur_p) * 0.08
            noise = np.random.normal(0, base_vol * 0.7)
            delta = reversion + noise + macro_pull
            near_res = cur_p >= resistance_level - 3.0
            near_sup = cur_p <= support_level + 3.0
            sweep_mode = near_res or near_sup
        elif current_regime == 1:
            # Bullish Trend Impulsif
            drift = np.random.uniform(1.0, 3.2)
            noise = np.random.normal(0, base_vol * 0.8)
            delta = drift + noise + macro_pull
        elif current_regime == 2:
            # Bearish Liquidation Waterfall (seperti crash hari ini)
            drift = -np.random.uniform(1.2, 3.8)
            noise = np.random.normal(0, base_vol * 0.85)
            delta = drift + noise + macro_pull
        else:
            # Shock / Liquidity Sweep Spike
            base_vol = np.random.uniform(6.5, 14.0)
            delta = np.random.normal(0, base_vol)
            sweep_mode = True
            
        c_open = cur_p
        c_close = c_open + delta
        
        # Anatomi Candlestick & Wicks
        if delta >= 0:
            # Candle Bullish
            upper_wick = np.random.exponential(scale=base_vol * 0.55)
            lower_wick = np.random.exponential(scale=base_vol * 0.35)
            if sweep_mode and delta > 0:
                upper_wick += np.random.uniform(3.0, 7.5) # Upper rejection wick
            c_high = max(c_open, c_close) + upper_wick
            c_low = min(c_open, c_close) - lower_wick
        else:
            # Candle Bearish
            upper_wick = np.random.exponential(scale=base_vol * 0.35)
            lower_wick = np.random.exponential(scale=base_vol * 0.55)
            if sweep_mode and delta < 0:
                lower_wick += np.random.uniform(3.0, 7.5) # Lower rejection wick
            c_high = max(c_open, c_close) + upper_wick
            c_low = min(c_open, c_close) - lower_wick
            
        # Tick Volume (Volume memuncak saat trending waterfall atau shock breakout)
        vol = np.random.uniform(400, 1400)
        if current_regime in [1, 2]:
            vol *= np.random.uniform(1.4, 2.8)
        elif current_regime == 3 or abs(delta) > 6.0:
            vol *= np.random.uniform(2.5, 4.5)
            
        opens.append(round(c_open, 2))
        highs.append(round(c_high, 2))
        lows.append(round(c_low, 2))
        closes.append(round(c_close, 2))
        volumes.append(int(vol))
        
        cur_p = c_close
        
    df_m15 = pd.DataFrame({
        'time': timestamps,
        'open': opens,
        'high': highs,
        'low': lows,
        'close': closes,
        'tick_volume': volumes,
        'regime': regimes
    })
    
    # 2. Data Gimik: Indeks DXY Sintetis (Inverse Correlation ~ -0.78)
    dxy_base = 104.20
    xau_returns = df_m15['close'].pct_change().fillna(0)
    dxy_noise = np.random.normal(0, 0.0006, n_candles)
    dxy_returns = -0.78 * xau_returns + dxy_noise
    dxy_close = dxy_base * np.cumprod(1 + dxy_returns)
    df_dxy = pd.DataFrame({
        'time': timestamps,
        'open': dxy_close * (1 + np.random.normal(0, 0.0002, n_candles)),
        'high': dxy_close * (1 + np.abs(np.random.normal(0, 0.0005, n_candles))),
        'low': dxy_close * (1 - np.abs(np.random.normal(0, 0.0005, n_candles))),
        'close': dxy_close,
        'tick_volume': np.random.randint(250, 950, n_candles)
    }).set_index('time')
    
    # 3. Data Gimik: Multi-Timeframe H1, H4, D1
    df_m15_indexed = df_m15.set_index('time')
    df_h1 = df_m15_indexed.resample('1h').agg({
        'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'
    }).dropna()
    
    df_h4 = df_m15_indexed.resample('4h').agg({
        'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'
    }).dropna()
    
    df_d1 = df_m15_indexed.resample('1D').agg({
        'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'
    }).dropna()
    
    return df_m15, df_h1, df_h4, df_d1, df_dxy

if __name__ == '__main__':
    print("=" * 90)
    print("🚀 GENERATING MASSIVE UNSEEN SYNTHETIC MARKET (3.500 CANDLE / 2.5 BULAN)...")
    print("=" * 90)
    df_m15, df_h1, df_h4, df_d1, df_dxy = generate_forward_synthetic_market(3500, 3910.89, seed=2026)
    
    out_csv = os.path.join(BASE_DIR, "DATA_SYNTHETIC_FORWARD_3M_XAUUSD.csv")
    df_m15.to_csv(out_csv, index=False)
    
    out_dxy = os.path.join(BASE_DIR, "DATA_SYNTHETIC_FORWARD_DXY.csv")
    df_dxy.to_csv(out_dxy)
    
    print(f"✅ Data lilin sintetis berhasil dibuat: {len(df_m15)} candle M15!")
    print(f"📅 Rentang Waktu: {df_m15['time'].iloc[0]} s/d {df_m15['time'].iloc[-1]} (~2.5 Bulan)")
    print(f"💰 Rentang Harga: Terendah ${df_m15['low'].min():.2f} s/d Tertinggi ${df_m15['high'].max():.2f}")
    atr_val = (df_m15['high'] - df_m15['low']).mean()
    print(f"📊 Rerata ATR Range Candle: ${atr_val:.2f}")
    print(f"📁 File CSV tersimpan di: {out_csv}")
