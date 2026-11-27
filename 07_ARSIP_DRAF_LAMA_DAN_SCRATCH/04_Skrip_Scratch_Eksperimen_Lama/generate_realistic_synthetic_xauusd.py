"""
Script Generator Data Pasar Sintetik XAUUSD M15 yang Realistis & Terstruktur ($4000 Regime)
Mensimulasikan dinamika riil emas:
1. Regim Pasar Berganti: Range (Konsolidasi/Sweep), Trend Ekspansi (SMC BOS/CHoCH), Shock Volatilitas.
2. Karakteristik Candlestick: Body/Wick proporsional, ATR $3.50 - $7.50, Wicks hunting liquidity.
3. Level Struktur Riil: Swing Highs, Swing Lows, Order Blocks, FVGs yang berulang.
4. Menghasilkan M15 beserta agregasi H1, H4, D1 dan korelasi DXY terbalik.
"""

import sys, os
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import numpy as np
import pandas as pd
import datetime

def generate_synthetic_xauusd_market(n_candles=3000, start_price=4015.0, seed=42):
    np.random.seed(seed)
    
    # Timeline
    start_dt = datetime.datetime(2026, 8, 1, 0, 0)
    timestamps = [start_dt + datetime.timedelta(minutes=15 * i) for i in range(n_candles)]
    
    # State machine regim: 0 = Range Konsolidasi, 1 = Uptrend Ekspansi, 2 = Downtrend Ekspansi, 3 = Shock Volatilitas/Sweep
    current_regime = 0
    regime_lengths = {0: (40, 100), 1: (30, 70), 2: (30, 70), 3: (8, 20)}
    remaining_in_regime = np.random.randint(*regime_lengths[current_regime])
    
    # Level memori Support & Resistance lokal
    support_level = start_price - 12.0
    resistance_level = start_price + 12.0
    
    opens = []
    highs = []
    lows = []
    closes = []
    volumes = []
    
    cur_p = start_price
    
    for i in range(n_candles):
        if remaining_in_regime <= 0:
            # Ganti regim
            if current_regime == 0:
                # Dari konsolidasi -> breakout uptrend atau downtrend atau sweep
                current_regime = np.random.choice([1, 2, 3], p=[0.42, 0.42, 0.16])
            elif current_regime in [1, 2]:
                # Dari trend -> konsolidasi baru
                current_regime = 0
                # Perbarui support & resisten baru di sekitar level saat ini
                support_level = cur_p - np.random.uniform(8.0, 16.0)
                resistance_level = cur_p + np.random.uniform(8.0, 16.0)
            else: # Dari shock -> range
                current_regime = 0
                support_level = cur_p - np.random.uniform(10.0, 18.0)
                resistance_level = cur_p + np.random.uniform(10.0, 18.0)
                
            remaining_in_regime = np.random.randint(*regime_lengths[current_regime])
        
        remaining_in_regime -= 1
        
        # Volatilitas dasar per candle (ATR per 15m di harga $4000 adalah ~$3.50 - $7.00)
        base_vol = np.random.uniform(2.5, 4.8)
        macro_anchor = 4020.0
        macro_pull = (macro_anchor - cur_p) * 0.005 # Tarikan lembut agar harga tetap di $3980-$4060
        
        # Hitung drift & return berdasarkan regim
        if current_regime == 0:
            # Konsolidasi / Range: Mean reversion ke titik tengah Support - Resisten
            mid_point = (support_level + resistance_level) / 2.0
            revert_force = (mid_point - cur_p) * 0.08
            noise = np.random.normal(0, base_vol * 0.7)
            delta = revert_force + noise + macro_pull
            # Sweep wick jika mendekati level
            near_res = cur_p >= resistance_level - 2.0
            near_sup = cur_p <= support_level + 2.0
            sweep_mode = near_res or near_sup
        elif current_regime == 1:
            # Uptrend Impulsif
            drift = np.random.uniform(0.8, 2.5)
            noise = np.random.normal(0, base_vol * 0.75)
            delta = drift + noise + macro_pull
            sweep_mode = False
        elif current_regime == 2:
            # Downtrend Impulsif
            drift = -np.random.uniform(0.8, 2.5)
            noise = np.random.normal(0, base_vol * 0.75)
            delta = drift + noise + macro_pull
            sweep_mode = False
        else:
            # Shock / Liquidity Sweep (volatilitas besar, ekor panjang)
            base_vol = np.random.uniform(6.0, 12.0)
            delta = np.random.normal(0, base_vol)
            sweep_mode = True
            
        c_open = cur_p
        c_close = c_open + delta
        
        # Bentuk High dan Low dengan wick realistis
        if delta >= 0:
            # Bullish candle
            upper_wick = np.random.exponential(scale=base_vol * 0.6)
            lower_wick = np.random.exponential(scale=base_vol * 0.4)
            if sweep_mode and delta > 0:
                # Ekor atas panjang (rejection)
                upper_wick += np.random.uniform(2.5, 6.0)
            c_high = max(c_open, c_close) + upper_wick
            c_low = min(c_open, c_close) - lower_wick
        else:
            # Bearish candle
            upper_wick = np.random.exponential(scale=base_vol * 0.4)
            lower_wick = np.random.exponential(scale=base_vol * 0.6)
            if sweep_mode and delta < 0:
                # Ekor bawah panjang (rejection)
                lower_wick += np.random.uniform(2.5, 6.0)
            c_high = max(c_open, c_close) + upper_wick
            c_low = min(c_open, c_close) - lower_wick
            
        # Volume
        vol_base = np.random.uniform(300, 1200)
        if abs(delta) > 5.0 or sweep_mode:
            vol_base *= np.random.uniform(1.8, 3.5) # Volume surge saat breakout/sweep
            
        opens.append(round(c_open, 2))
        highs.append(round(c_high, 2))
        lows.append(round(c_low, 2))
        closes.append(round(c_close, 2))
        volumes.append(int(vol_base))
        
        cur_p = c_close

    df_m15 = pd.DataFrame({
        'time': timestamps,
        'open': opens,
        'high': highs,
        'low': lows,
        'close': closes,
        'tick_volume': volumes
    })
    
    # Buat data DXY sintetis (korelasi terbalik dengan XAUUSD ~ -0.75)
    dxy_base = 104.50
    xau_returns = df_m15['close'].pct_change().fillna(0)
    dxy_returns = -0.75 * xau_returns + np.random.normal(0, 0.0008, n_candles)
    dxy_close = dxy_base * np.cumprod(1 + dxy_returns)
    df_dxy = pd.DataFrame({
        'time': timestamps,
        'open': dxy_close * (1 + np.random.normal(0, 0.0003, n_candles)),
        'high': dxy_close * (1 + np.abs(np.random.normal(0, 0.0006, n_candles))),
        'low': dxy_close * (1 - np.abs(np.random.normal(0, 0.0006, n_candles))),
        'close': dxy_close,
        'tick_volume': np.random.randint(200, 800, n_candles)
    }).set_index('time')
    
    # Agregasi H1, H4, D1
    df_m15_idx = df_m15.set_index('time')
    df_h1 = df_m15_idx.resample('1h').agg({
        'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'
    }).dropna()
    
    df_h4 = df_m15_idx.resample('4h').agg({
        'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'
    }).dropna()
    
    df_d1 = df_m15_idx.resample('1D').agg({
        'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'
    }).dropna()
    
    return df_m15, df_h1, df_h4, df_d1, df_dxy

if __name__ == '__main__':
    df_m15, df_h1, df_h4, df_d1, df_dxy = generate_synthetic_xauusd_market(3000, 4015.0)
    out_file = 'DATA_SYNTHETIC_XAUUSD_M15_4000.csv'
    df_m15.to_csv(out_file, index=False)
    print(f"✅ Berhasil membuat {len(df_m15)} candle sintetis XAUUSD M15!")
    print(f"Rentang Harga: ${df_m15['low'].min():.2f} s/d ${df_m15['high'].max():.2f}")
    atr_approx = (df_m15['high'] - df_m15['low']).mean()
    print(f"Rata-rata Range Lilin: ${atr_approx:.2f}")
    print(f"File tersimpan di {out_file}")
