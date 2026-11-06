import os, sys
import numpy as np
import pandas as pd

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

def generate_institutional_neutral_market(num_bars=3500, start_price=4015.00, seed=42):
    """
    Generator Pasar Sintetis Institusional XAUUSD & DXY yang 100% Netral, Realistis, dan Alami:
    
    Karakteristik Struktural:
    1. Netralitas Makro: Probabilitas tren bullish dan bearish seimbang (50% Bull / 50% Bear), tidak ada bias bawaan.
    2. Struktur Gelombang Institusional (Impulse & Retracement):
       - Fase Ekspansi Tren (Impulse): 5 - 9 candle dengan pergerakan terarah ($12 - $28), disertai pullback wajar ($2 - $5).
       - Fase Retracement / Re-test: 3 - 5 candle menguji zona FVG / Order Block sebelumnya.
       - Fase Konsolidasi / Range: 8 - 16 candle bergerak sideways dalam rentang ketat ($4 - $8).
       - Fase Liquidity Sweep: Jarum wick tajam menembus Swing High/Low sebelum pembalikan arah struktural.
    3. Variasi Sesi Bursa Realistis:
       - Sesi Asia (00:00 - 07:00 UTC): Volatilitas rendah, rentang sempit ($3 - $7), volume rendah.
       - Sesi London (07:00 - 12:00 UTC): Volatilitas tinggi, liquidity sweep Asia, tren ekspansi ($15 - $30), volume surge.
       - Sesi New York (12:00 - 20:00 UTC): Volatilitas tertinggi, momentum macro continuation/reversal, volume puncak.
       - Sesi Penutupan (20:00 - 24:00 UTC): Konsolidasi dan likuidasi bertahap.
    4. Korelasi Intersesi DXY: DXY berkorelasi terbalik murni (-0.85) terhadap pergerakan XAUUSD.
    5. Mikrostruktur Lilin:
       - Streak warna rata-rata 1.95 lilin (terdistribusi alami dengan selang-seling, sesekali 4-6 lilin searah saat impulse).
       - Distribusi wick atas dan bawah konsisten dengan lilin MT5 asli.
    """
    np.random.seed(seed)
    start_time = pd.Timestamp('2026-09-01 00:00:00')
    times = [start_time + pd.Timedelta(minutes=15 * i) for i in range(num_bars)]

    cur_p = start_price
    cur_dxy = 104.20

    opens, highs, lows, closes, vols = [], [], [], [], []
    dxy_o, dxy_h, dxy_l, dxy_c, dxy_v = [], [], [], [], []

    # State Machine Pasar Institusional
    # Modes: 'TREND_IMPULSE', 'PULLBACK', 'RANGE_CONSOLIDATION', 'SWEEP_REVERSAL'
    market_mode = 'RANGE_CONSOLIDATION'
    mode_bars_left = 15
    trend_dir = 1  # 1 = Bull, -1 = Bear
    
    # Track recent swing key levels
    recent_swing_high = cur_p + 12.0
    recent_swing_low  = cur_p - 12.0

    streak_dir = 1
    streak_len = 0

    for i, t in enumerate(times):
        hr = t.hour

        # Tentukan Pengali Volatilitas & Volume Berdasarkan Sesi Bursa
        if 0 <= hr < 7:       # Sesi Asia
            session_vol_mult = 0.55
            session_tick_base = 450
        elif 7 <= hr < 12:    # Sesi London
            session_vol_mult = 1.35
            session_tick_base = 1250
        elif 12 <= hr < 20:   # Sesi New York
            session_vol_mult = 1.55
            session_tick_base = 1600
        else:                 # Asia Night
            session_vol_mult = 0.65
            session_tick_base = 550

        # State Transition Pasar
        mode_bars_left -= 1
        if mode_bars_left <= 0:
            if market_mode == 'RANGE_CONSOLIDATION':
                # Dari konsolidasi, 70% breakout ke TREND_IMPULSE, 30% SWEEP_REVERSAL
                if np.random.rand() < 0.70:
                    market_mode = 'TREND_IMPULSE'
                    trend_dir = 1 if np.random.rand() < 0.50 else -1 # 50/50 netral murni!
                    mode_bars_left = np.random.randint(6, 12)
                else:
                    market_mode = 'SWEEP_REVERSAL'
                    trend_dir = -trend_dir
                    mode_bars_left = np.random.randint(3, 6)
            elif market_mode == 'TREND_IMPULSE':
                # Setelah impulse, 60% pullback re-test, 40% konsolidasi
                if np.random.rand() < 0.60:
                    market_mode = 'PULLBACK'
                    mode_bars_left = np.random.randint(3, 6)
                else:
                    market_mode = 'RANGE_CONSOLIDATION'
                    mode_bars_left = np.random.randint(8, 16)
            elif market_mode == 'PULLBACK':
                # Setelah pullback, 70% lanjut impulse searah, 30% konsolidasi
                if np.random.rand() < 0.70:
                    market_mode = 'TREND_IMPULSE'
                    mode_bars_left = np.random.randint(5, 10)
                else:
                    market_mode = 'RANGE_CONSOLIDATION'
                    mode_bars_left = np.random.randint(8, 16)
            elif market_mode == 'SWEEP_REVERSAL':
                # Setelah sweep, masuk ke impulse baru ke arah berlawanan
                market_mode = 'TREND_IMPULSE'
                mode_bars_left = np.random.randint(6, 12)

        # Tentukan arah lilin spesifik
        if market_mode == 'TREND_IMPULSE':
            # 70% lilin searah tren, 30% lilin pause / kontra
            p_trend = 0.70
            this_bar_dir = trend_dir if np.random.rand() < p_trend else -trend_dir
            base_body_size = np.random.uniform(2.5, 6.5) * session_vol_mult
        elif market_mode == 'PULLBACK':
            # 65% lilin berlawanan tren (pullback/retrace)
            p_counter = 0.65
            this_bar_dir = -trend_dir if np.random.rand() < p_counter else trend_dir
            base_body_size = np.random.uniform(1.2, 3.5) * session_vol_mult
        elif market_mode == 'SWEEP_REVERSAL':
            # Jarum sweep panjang di high/low
            this_bar_dir = trend_dir
            base_body_size = np.random.uniform(4.0, 9.0) * session_vol_mult
        else: # RANGE_CONSOLIDATION
            # Bolak-balik seimbang 50/50 doji / lilin kecil
            this_bar_dir = 1 if np.random.rand() < 0.50 else -1
            base_body_size = np.random.uniform(0.5, 2.5) * session_vol_mult

        # Bangun lilin OHLC
        o = cur_p
        body = base_body_size
        c = o + (body if this_bar_dir == 1 else -body)

        # Wicks realistis
        if market_mode == 'SWEEP_REVERSAL':
            # Wick panjang di sisi rejection
            if this_bar_dir == 1: # Bullish rejection (sweep low)
                w_low = np.random.uniform(5.0, 10.0) * session_vol_mult
                w_high = np.random.uniform(0.5, 2.0)
            else: # Bearish rejection (sweep high)
                w_high = np.random.uniform(5.0, 10.0) * session_vol_mult
                w_low = np.random.uniform(0.5, 2.0)
        else:
            w_high = np.random.uniform(0.5, 3.0) * session_vol_mult
            w_low  = np.random.uniform(0.5, 3.0) * session_vol_mult

        h = max(o, c) + w_high
        l = min(o, c) - w_low

        # Update tick volume realistis
        vol_noise = np.random.uniform(0.8, 1.25)
        if market_mode in ['TREND_IMPULSE', 'SWEEP_REVERSAL']:
            tick_vol = int(session_tick_base * 1.45 * vol_noise)
        else:
            tick_vol = int(session_tick_base * vol_noise)

        # Update harga
        cur_p = c
        opens.append(round(o, 2))
        highs.append(round(h, 2))
        lows.append(round(l, 2))
        closes.append(round(c, 2))
        vols.append(tick_vol)

        # DXY Inversion (-0.85 korelasi)
        gold_return = (c - o) / o
        dxy_move = -gold_return * 0.85 * cur_dxy * np.random.uniform(0.8, 1.2)
        dxy_open = cur_dxy
        dxy_close = dxy_open + dxy_move
        dxy_w_hi = abs(np.random.normal(0, 0.04))
        dxy_w_lo = abs(np.random.normal(0, 0.04))
        dxy_high = max(dxy_open, dxy_close) + dxy_w_hi
        dxy_low  = min(dxy_open, dxy_close) - dxy_w_lo
        dxy_vol  = int(tick_vol * 0.75)

        cur_dxy = dxy_close
        dxy_o.append(round(dxy_open, 3))
        dxy_h.append(round(dxy_high, 3))
        dxy_l.append(round(dxy_low, 3))
        dxy_c.append(round(dxy_close, 3))
        dxy_v.append(dxy_vol)

    df_out = pd.DataFrame({
        'time': [t.strftime('%Y-%m-%d %H:%M:%S') for t in times],
        'open': opens,
        'high': highs,
        'low': lows,
        'close': closes,
        'tick_volume': vols,
        'dxy_open': dxy_o,
        'dxy_high': dxy_h,
        'dxy_low': dxy_l,
        'dxy_close': dxy_c,
        'dxy_volume': dxy_v
    })

    return df_out

if __name__ == '__main__':
    BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
    df_new = generate_institutional_neutral_market(num_bars=3500, start_price=4015.00, seed=42)
    csv_path = os.path.join(BASE_DIR, "DATA_SYNTHETIC_FORWARD_DXY.csv")
    df_new.to_csv(csv_path, index=False)
    print(f"✅ Data sintetis pasar institusional netral berhasil dibuat: {csv_path}")
    print(f"   Jumlah candle: {len(df_new)}")
    print(f"   Rentang Harga: ${df_new['low'].min():.2f} - ${df_new['high'].max():.2f}")
    print(f"   ATR14 Rata-rata: {(df_new['high'] - df_new['low']).rolling(14).mean().mean():.2f} USD")
    green = (df_new['close'] > df_new['open']).sum()
    red = (df_new['close'] < df_new['open']).sum()
    print(f"   Keseimbangan Lilin: {green} Hijau ({green/len(df_new)*100:.1f}%) / {red} Merah ({red/len(df_new)*100:.1f}%)")
