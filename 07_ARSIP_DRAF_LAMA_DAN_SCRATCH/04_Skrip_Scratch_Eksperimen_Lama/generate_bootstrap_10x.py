import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd, MetaTrader5 as mt5
from datetime import datetime, timedelta

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
DATA_DIR = os.path.join(BASE_DIR, "data_synthetic_10x")
os.makedirs(DATA_DIR, exist_ok=True)

# 1. Ingest full historical MT5 pool (25,000 bars)
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
mt5.initialize(path=MT5_PATH)
symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
n_candles = 25000
r_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, n_candles)
try: r_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, n_candles)
except: r_dxy = None
mt5.shutdown()

df_pool = pd.DataFrame(r_m15)
df_pool['time'] = pd.to_datetime(df_pool['time'], unit='s')
if r_dxy is not None:
    df_dxy_pool = pd.DataFrame(r_dxy)
    df_dxy_pool['time'] = pd.to_datetime(df_dxy_pool['time'], unit='s')
    df_pool['dxy_open'] = df_dxy_pool['open']
    df_pool['dxy_high'] = df_dxy_pool['high']
    df_pool['dxy_low'] = df_dxy_pool['low']
    df_pool['dxy_close'] = df_dxy_pool['close']
    df_pool['dxy_volume'] = df_dxy_pool['tick_volume']
else:
    df_pool['dxy_open'] = 104.5; df_pool['dxy_high'] = 104.6; df_pool['dxy_low'] = 104.4; df_pool['dxy_close'] = 104.5; df_pool['dxy_volume'] = 1000

print(f"Total MT5 historical candidate pool: {len(df_pool)} bars.", flush=True)

# 2. Generator: Stationary Markov Block Bootstrapping with Realistic Microstructure
# Each seed generates an independent, realistic 3-month synthetic market (6,000 M15 candles)
# Wicks strictly adhere to real XAUUSD M15 empirical distribution ($0.20 - $4.50, max $6.50)
def generate_bootstrap_quarter(seed, dataset_id):
    np.random.seed(seed)
    N_CANDLES = 6000
    
    start_time = datetime(2026, 6, 1, 0, 0)
    current_time = start_time
    
    times = []
    opens_xau = []; highs_xau = []; lows_xau = []; closes_xau = []; vols_xau = []
    opens_dxy = []; highs_dxy = []; lows_dxy = []; closes_dxy = []; vols_dxy = []
    
    # Starting base price from recent MT5 XAUUSD zone (3900 - 4300)
    cur_xau = 4120.0 + np.random.uniform(-40.0, 40.0)
    cur_dxy = 104.50 + np.random.uniform(-0.4, 0.4)
    
    pool_len = len(df_pool) - 300
    bars_generated = 0
    
    while bars_generated < N_CANDLES:
        block_len = np.random.randint(48, 144)
        if bars_generated + block_len > N_CANDLES:
            block_len = N_CANDLES - bars_generated
            
        start_idx = np.random.randint(200, pool_len)
        block = df_pool.iloc[start_idx : start_idx + block_len].copy()
        
        # Optional subtle regime tilt
        regime_tilt = np.random.choice([-1, 1], p=[0.50, 0.50]) * np.random.uniform(0.0, 0.25)
        
        # True empirical anatomy from real market bars
        orig_body = (block['close'] - block['open']).values
        orig_w_up = (block['high'] - block[['open', 'close']].max(axis=1)).values
        orig_w_dn = (block[['open', 'close']].min(axis=1) - block['low']).values
        vols = block['tick_volume'].values
        
        dxy_body = (block['dxy_close'] - block['dxy_open']).values
        dxy_w_up = (block['dxy_high'] - block[['dxy_open', 'dxy_close']].max(axis=1)).values
        dxy_w_dn = (block[['dxy_open', 'dxy_close']].min(axis=1) - block['dxy_low']).values
        dxy_vols = block['dxy_volume'].values
        
        for b in range(block_len):
            while current_time.weekday() >= 5:
                current_time += timedelta(minutes=15)
                
            times.append(current_time)
            
            # 1. XAUUSD Candle
            o_x = cur_xau
            # Realistic body drift
            c_x = o_x + orig_body[b] * np.random.uniform(0.95, 1.05) + (regime_tilt * 0.08)
            # Clip wicks to realistic institutional M15 levels (median ~$1.50, max $6.50)
            w_up = np.clip(orig_w_up[b] * np.random.uniform(0.95, 1.05), 0.15, 6.50)
            w_dn = np.clip(orig_w_dn[b] * np.random.uniform(0.95, 1.05), 0.15, 6.50)
            h_x = max(o_x, c_x) + w_up
            l_x = min(o_x, c_x) - w_dn
            v_x = int(vols[b] * np.random.uniform(0.90, 1.10))
            
            # Keep price bound to natural XAUUSD range (3800 - 4700)
            if c_x < 3800: c_x += 1.5; h_x += 1.5; l_x += 1.5
            elif c_x > 4700: c_x -= 1.5; h_x -= 1.5; l_x -= 1.5
            
            # 2. DXY Candle
            o_d = cur_dxy
            c_d = o_d + dxy_body[b] * np.random.uniform(0.95, 1.05) - (regime_tilt * 0.005)
            w_up_d = np.clip(dxy_w_up[b] * np.random.uniform(0.95, 1.05), 0.005, 0.18)
            w_dn_d = np.clip(dxy_w_dn[b] * np.random.uniform(0.95, 1.05), 0.005, 0.18)
            h_d = max(o_d, c_d) + w_up_d
            l_d = min(o_d, c_d) - w_dn_d
            v_d = int(dxy_vols[b] * np.random.uniform(0.90, 1.10))
            
            opens_xau.append(round(o_x, 2)); highs_xau.append(round(h_x, 2))
            lows_xau.append(round(l_x, 2)); closes_xau.append(round(c_x, 2))
            vols_xau.append(v_x)
            
            opens_dxy.append(round(o_d, 4)); highs_dxy.append(round(h_d, 4))
            lows_dxy.append(round(l_d, 4)); closes_dxy.append(round(c_d, 4))
            vols_dxy.append(v_d)
            
            cur_xau = c_x
            cur_dxy = c_d
            current_time += timedelta(minutes=15)
            
        bars_generated += block_len
        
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
    w_up_mean = np.mean(df['high'] - df[['open', 'close']].max(axis=1))
    w_up_max = np.max(df['high'] - df[['open', 'close']].max(axis=1))
    corr = df['close'].pct_change().corr(df['dxy_close'].pct_change())
    p_min = df['close'].min(); p_max = df['close'].max()
    print(f"Dataset #{dataset_id:02d} (Seed {seed}): Range [${p_min:.1f} - ${p_max:.1f}] | Green: {green_pct:.1f}% | ATR: ${atr14:.2f} | Body: ${body_mean:.2f} | Wick Avg: ${w_up_mean:.2f} (Max: ${w_up_max:.2f}) | Corr: {corr:.2f}", flush=True)
    return save_path

if __name__ == '__main__':
    print("=" * 115, flush=True)
    print("🚀 GENERATING 10 REALISTIC EMPIRICAL DATASETS (6,000 M15 CANDLES / ~3 MONTHS)", flush=True)
    print("=" * 115, flush=True)
    for idx, s in enumerate([101, 102, 103, 104, 105, 106, 107, 108, 109, 110], 1):
        generate_bootstrap_quarter(s, idx)
    print("=" * 115, flush=True)
    print("✅ All 10 Realistic Datasets Successfully Generated!", flush=True)
