import os, sys
import numpy as np
import pandas as pd

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

def generate_institutional_smc_market(num_bars=3500, start_price=4015.00, seed=42):
    """
    Generator Data Sintetik XAUUSD M15 yang Mengandung Mekanika Institusional Asli (SMC):
    1. Asian Range Accumulation (Konsolidasi ketat mencari likuiditas).
    2. London Judas Sweep (Sweep Asian High / Low untuk memicu stop loss retail).
    3. New York Institutional Expansion & FVG Mitigation (Pergerakan tren terarah).
    4. Korelasi Negatif Makro DXY (-0.75 s/d -0.85) dengan dinamika SMT Divergence.
    """
    np.random.seed(seed)
    start_time = pd.Timestamp('2026-09-01 00:00:00')
    times = [start_time + pd.Timedelta(minutes=15 * i) for i in range(num_bars)]
    
    cur_gold = start_price
    cur_dxy = 104.20
    
    htf_trend = 1
    htf_trend_bars_left = 300
    
    opens, highs, lows, closes, vols = [], [], [], [], []
    dxy_o, dxy_h, dxy_l, dxy_c, dxy_v = [], [], [], [], []
    
    asia_high = cur_gold + 5.0
    asia_low  = cur_gold - 5.0
    
    for i, t in enumerate(times):
        bar_of_day = i % 96
        
        htf_trend_bars_left -= 1
        if htf_trend_bars_left <= 0:
            htf_trend = -htf_trend
            htf_trend_bars_left = np.random.randint(250, 450)
            
        if bar_of_day == 0:
            asia_high = cur_gold + np.random.uniform(3.0, 7.0)
            asia_low  = cur_gold - np.random.uniform(3.0, 7.0)
            
        c_open = cur_gold
        dxy_open = cur_dxy
        
        # 1. Asian Session (Accumulation): 00:00 - 07:00 (bars 0-27)
        if bar_of_day < 28:
            target_mid = (asia_high + asia_low) / 2.0
            pull = (target_mid - c_open) * 0.15
            noise = np.random.normal(0, 1.2)
            delta_gold = pull + noise
            delta_gold = np.clip(delta_gold, -2.5, 2.5)
            delta_dxy = -delta_gold * 0.015 + np.random.normal(0, 0.02)
            c_close = c_open + delta_gold
            c_high = max(c_open, c_close) + np.random.uniform(0.3, 1.2)
            c_low  = min(c_open, c_close) - np.random.uniform(0.3, 1.2)
            vol = int(np.random.uniform(800, 2200))
            if c_high > asia_high: asia_high = c_high
            if c_low < asia_low: asia_low = c_low
            
        # 2. London Session (Manipulation / Judas Sweep): 07:00 - 13:00 (bars 28-51)
        elif bar_of_day < 52:
            if bar_of_day in [28, 29, 30]:
                if htf_trend == 1:
                    c_low = asia_low - np.random.uniform(2.5, 6.0)
                    c_close = c_open + np.random.uniform(-1.0, 2.0)
                    c_high = max(c_open, c_close) + np.random.uniform(0.5, 1.5)
                    delta_dxy = np.random.uniform(0.08, 0.20)
                else:
                    c_high = asia_high + np.random.uniform(2.5, 6.0)
                    c_close = c_open - np.random.uniform(-1.0, 2.0)
                    c_low = min(c_open, c_close) - np.random.uniform(0.5, 1.5)
                    delta_dxy = -np.random.uniform(0.08, 0.20)
                vol = int(np.random.uniform(3500, 7500))
            else:
                drift = htf_trend * np.random.uniform(1.0, 3.5)
                c_close = c_open + drift + np.random.normal(0, 1.0)
                c_high = max(c_open, c_close) + np.random.uniform(0.5, 2.0)
                c_low  = min(c_open, c_close) - np.random.uniform(0.5, 2.0)
                delta_dxy = -drift * 0.02 + np.random.normal(0, 0.03)
                vol = int(np.random.uniform(2500, 5000))
                
        # 3. New York Session (Expansion / Distribution): 13:00 - 21:00 (bars 52-83)
        elif bar_of_day < 84:
            is_expansion = np.random.rand() < 0.35
            if is_expansion:
                exp_size = htf_trend * np.random.uniform(4.0, 9.5)
                c_close = c_open + exp_size
                c_high = max(c_open, c_close) + np.random.uniform(0.2, 1.0)
                c_low  = min(c_open, c_close) - np.random.uniform(0.2, 1.0)
                vol = int(np.random.uniform(5000, 11000))
                delta_dxy = -exp_size * 0.025 + np.random.normal(0, 0.02)
            else:
                drift = -htf_trend * np.random.uniform(0.5, 2.0)
                c_close = c_open + drift + np.random.normal(0, 0.8)
                c_high = max(c_open, c_close) + np.random.uniform(0.4, 1.5)
                c_low  = min(c_open, c_close) - np.random.uniform(0.4, 1.5)
                vol = int(np.random.uniform(2000, 4000))
                delta_dxy = -drift * 0.02 + np.random.normal(0, 0.02)
                
        # 4. Late NY / Cool-down: 21:00 - 24:00 (bars 84-95)
        else:
            delta_gold = np.random.normal(0, 1.0)
            c_close = c_open + delta_gold
            c_high = max(c_open, c_close) + np.random.uniform(0.3, 1.0)
            c_low  = min(c_open, c_close) - np.random.uniform(0.3, 1.0)
            vol = int(np.random.uniform(900, 2000))
            delta_dxy = -delta_gold * 0.015 + np.random.normal(0, 0.02)
            
        d_close = dxy_open + delta_dxy
        d_high = max(dxy_open, d_close) + np.random.uniform(0.01, 0.05)
        d_low  = min(dxy_open, d_close) - np.random.uniform(0.01, 0.05)
        d_vol = int(vol * 0.8)
        
        opens.append(round(c_open, 2))
        highs.append(round(c_high, 2))
        lows.append(round(c_low, 2))
        closes.append(round(c_close, 2))
        vols.append(vol)
        
        dxy_o.append(round(dxy_open, 3))
        dxy_h.append(round(d_high, 3))
        dxy_l.append(round(d_low, 3))
        dxy_c.append(round(d_close, 3))
        dxy_v.append(d_vol)
        
        cur_gold = c_close
        cur_dxy = d_close
        
    df_res = pd.DataFrame({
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
    
    base_dir = r"d:\SKRIPSI INFORMATIKA"
    out_csv = os.path.join(base_dir, 'DATA_SYNTHETIC_FORWARD_DXY.csv')
    df_res.to_csv(out_csv, index=False)
    print(f"[OK] DATA_SYNTHETIC_FORWARD_DXY.csv updated: {len(df_res)} candles.")
    print(f"     Price range: ${df_res['low'].min():.2f} - ${df_res['high'].max():.2f}")
    corr = df_res['close'].corr(df_res['dxy_close'])
    print(f"     Macro Correlation (Gold vs DXY): {corr:.3f}")

if __name__ == '__main__':
    generate_institutional_smc_market()
