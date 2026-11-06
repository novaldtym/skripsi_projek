"""
AUDIT PENUH & SIMULATOR JUJUR: DATA ASLI MT5 (5.000 CANDLE) & DATA SINTETIS LIAR
Menguji model tanpa lookahead bias, mengevaluasi keselarasan horizon 5-bar (75 menit),
serta membagi hasil transaksi menjadi 4 kategori akurat:
1. WIN & Selaras
2. WIN tapi Tidak Selaras (Wick Luck)
3. LOSS tapi Selaras (Wick Stop-out)
4. LOSS & Tidak Selaras (Prediksi Salah)
"""

import sys, os, json, datetime, time
BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
if BASE_DIR not in sys.path: sys.path.insert(0, BASE_DIR)
SCRATCH_DIR = os.path.join(BASE_DIR, "scratch")
if SCRATCH_DIR not in sys.path: sys.path.insert(0, SCRATCH_DIR)

if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
import joblib

from canonical_65_pipeline import extract_canonical_65_features, CANONICAL_65

def get_real_mt5_data(num_bars=5000):
    print("📡 Menghubungkan ke MetaTrader 5 untuk data pasar riil...")
    if not mt5.initialize():
        raise RuntimeError("Gagal inisialisasi MT5!")
        
    sym = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
    print(f"📥 Mengambil {num_bars} candle riil {sym} M15, H1, H4, D1, dan DXY...")
    
    r_m15 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, num_bars)
    r_h1  = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1, 0, 1500)
    r_h4  = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4, 0, 500)
    r_d1  = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_D1, 0, 100)
    
    mt5.symbol_select("DXY", True)
    r_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, num_bars)
    mt5.shutdown()
    
    df_m15 = pd.DataFrame(r_m15)
    df_m15['time'] = pd.to_datetime(df_m15['time'], unit='s')
    
    df_h1 = pd.DataFrame(r_h1)
    df_h1['time'] = pd.to_datetime(df_h1['time'], unit='s')
    df_h1.set_index('time', inplace=True)
    
    df_h4 = pd.DataFrame(r_h4)
    df_h4['time'] = pd.to_datetime(df_h4['time'], unit='s')
    df_h4.set_index('time', inplace=True)
    
    df_d1 = pd.DataFrame(r_d1)
    df_d1['time'] = pd.to_datetime(df_d1['time'], unit='s')
    df_d1.set_index('time', inplace=True)
    
    df_dxy = pd.DataFrame(r_dxy) if r_dxy is not None else None
    if df_dxy is not None:
        df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s')
        df_dxy.set_index('time', inplace=True)
        
    return df_m15, df_h1, df_h4, df_d1, df_dxy

def generate_hyper_realistic_gold_synthetic(num_bars=3500, start_price=3910.89, seed=2026):
    """
    Menghasilkan data sintetis emas yang sangat realistis:
    - Volatilitas sesi (Asia tenang $4-$8, London breakout $10-$20, NY liar $15-$45)
    - False breakout & liquidity sweeps (wick tajam menembus support/resisten lalu berbalik)
    - Berita makro liar (lonjakan 1 lilin $20-$40 dengan wick atas/bawah panjang)
    - Korelasi negatif kuat dengan DXY (-0.75)
    """
    np.random.seed(seed)
    print(f"🧪 Membangun data sintetis XAUUSD hiper-realistis ({num_bars} candle M15, Anchor: ${start_price:.2f})...")
    
    start_time = pd.Timestamp("2026-10-30 22:30:00")
    timestamps = [start_time + pd.Timedelta(minutes=15 * i) for i in range(num_bars)]
    
    prices = [start_price]
    dxy_prices = [104.20]
    
    cur_p = start_price
    cur_dxy = 104.20
    
    opens, highs, lows, closes, vols = [], [], [], [], []
    dxy_o, dxy_h, dxy_l, dxy_c, dxy_v = [], [], [], [], []
    
    swing_high = start_price + 10.0
    swing_low  = start_price - 10.0
    
    for i, t in enumerate(timestamps):
        hr = t.hour
        # Regime sesi
        if 0 <= hr < 7: # Asia session
            base_vol = 1.2
            noise_std = 1.5
        elif 7 <= hr < 13: # London session
            base_vol = 2.8
            noise_std = 3.5
        else: # NY session
            base_vol = 4.5
            noise_std = 5.5
            
        # Peristiwa Makro Liar (CPI/NFP spike setiap ~180 lilin)
        is_news_spike = (i % 180 == 0 and i > 50)
        
        # Drift tren makro & mean-reversion
        drift = -0.05 if (300 <= i <= 900 or 2200 <= i <= 2700) else (0.08 if (1100 <= i <= 1800) else 0.01)
        
        # Inovasi pergerakan
        shock = np.random.normal(drift, noise_std)
        if is_news_spike:
            shock = np.random.choice([-1, 1]) * np.random.uniform(22.0, 38.0) # Lonjakan berita ekstrem
            
        o = cur_p
        c = cur_p + shock
        
        # Simulasi Liquidity Sweep & Wick
        # 30% probabilitas lilin menghasilkan ekor panjang menjebak trader
        is_sweep = (np.random.rand() < 0.30)
        wick_up = abs(np.random.normal(1.5, 1.2)) * base_vol
        wick_dn = abs(np.random.normal(1.5, 1.2)) * base_vol
        
        if is_sweep:
            if c > o:
                wick_up += np.random.uniform(4.0, 9.0) # Fake breakout atas
            else:
                wick_dn += np.random.uniform(4.0, 9.0) # Fake breakdown bawah
                
        h = max(o, c) + wick_up
        l = min(o, c) - wick_dn
        
        cur_p = c
        v = int(abs(np.random.normal(850, 400)) * (3.5 if is_news_spike else (2.0 if is_sweep else 1.0)))
        
        opens.append(round(o, 2))
        highs.append(round(h, 2))
        lows.append(round(l, 2))
        closes.append(round(c, 2))
        vols.append(max(100, v))
        
        # DXY berkorelasi terbalik
        dxy_shock = - (shock / cur_p) * 60.0 + np.random.normal(0, 0.05)
        do = cur_dxy
        dc = cur_dxy + dxy_shock
        dh = max(do, dc) + abs(np.random.normal(0.04, 0.02))
        dl = min(do, dc) - abs(np.random.normal(0.04, 0.02))
        cur_dxy = dc
        
        dxy_o.append(round(do, 4))
        dxy_h.append(round(dh, 4))
        dxy_l.append(round(dl, 4))
        dxy_c.append(round(dc, 4))
        dxy_v.append(max(50, int(v * 0.4)))
        
    df_m15 = pd.DataFrame({
        'time': timestamps, 'open': opens, 'high': highs, 'low': lows, 'close': closes, 'tick_volume': vols
    })
    
    df_dxy = pd.DataFrame({
        'time': timestamps, 'open': dxy_o, 'high': dxy_h, 'low': dxy_l, 'close': dxy_c, 'tick_volume': dxy_v
    }).set_index('time')
    
    df_idx = df_m15.set_index('time')
    df_h1 = df_idx.resample('1h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'}).dropna()
    df_h4 = df_idx.resample('4h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'}).dropna()
    df_d1 = df_idx.resample('1D').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'}).dropna()
    
    return df_m15, df_h1, df_h4, df_d1, df_dxy

def run_honest_audit_replay(df_m15, df_h1, df_h4, df_d1, df_dxy, model, dataset_name="REAL"):
    print(f"\n⚙️ Menjalankan Simulasi Sekuensial Jujur (Zero-Lookahead) pada {dataset_name} ({len(df_m15)} lilin)...")
    
    # Ekstraksi fitur resmi
    df_feats = extract_canonical_65_features(df_m15, df_h1, df_h4, df_dxy, df_d1)
    X = df_feats[CANONICAL_65].fillna(0).values
    probs = model.predict_proba(X)
    
    p_noise = probs[:, 0]
    p_buy   = probs[:, 1]
    p_sell  = probs[:, 2]
    
    closes = df_m15['close'].values
    highs  = df_m15['high'].values
    lows   = df_m15['low'].values
    opens  = df_m15['open'].values
    times  = df_m15['time'].values
    atr14  = df_feats['ATR_14'].values
    
    n = len(df_m15)
    trades = []
    
    in_pos = False
    pos_type = None
    entry_p = 0.0
    tp_p = 0.0
    sl_p = 0.0
    entry_idx = 0
    trade_id = 0
    
    # Counter 4 kategori evaluasi user
    win_selaras = 0
    win_tidak_selaras = 0
    loss_selaras = 0
    loss_tidak_selaras = 0
    
    for i in range(50, n - 6):
        # 1. Kelola Posisi Berjalan jika ada
        if in_pos:
            c_high = highs[i]
            c_low  = lows[i]
            bars_held = i - entry_idx
            c_time = str(times[i])[:16]
            
            # Cek harga di horizon 5-bar (+75 menit setelah entry)
            horizon_idx = entry_idx + 5
            h_close = closes[horizon_idx] if horizon_idx < n else closes[-1]
            
            if pos_type == 'BUY':
                hit_tp = c_high >= tp_p
                hit_sl = c_low <= sl_p
                horizon_up = (h_close > entry_p + 0.50)
                
                if hit_tp and hit_sl:
                    # Konservatif: anggap kena SL
                    pnl = sl_p - entry_p
                    res = 'LOSS'
                    align = 'LOSS_SELARAS (Wick Stop-out)' if horizon_up else 'LOSS_TIDAK_SELARAS'
                    if horizon_up: loss_selaras += 1
                    else: loss_tidak_selaras += 1
                    trades.append(create_trade_record(trade_id, 'BUY', times, entry_idx, i, entry_p, tp_p, sl_p, sl_p, pnl, res, bars_held, align, h_close, highs, lows, df_feats, p_buy, p_sell, p_noise))
                    in_pos = False
                elif hit_tp:
                    pnl = tp_p - entry_p
                    res = 'WIN'
                    align = 'WIN_SELARAS' if horizon_up else 'WIN_TIDAK_SELARAS (Wick Luck)'
                    if horizon_up: win_selaras += 1
                    else: win_tidak_selaras += 1
                    trades.append(create_trade_record(trade_id, 'BUY', times, entry_idx, i, entry_p, tp_p, sl_p, tp_p, pnl, res, bars_held, align, h_close, highs, lows, df_feats, p_buy, p_sell, p_noise))
                    in_pos = False
                elif hit_sl:
                    pnl = sl_p - entry_p
                    res = 'LOSS'
                    align = 'LOSS_SELARAS (Wick Stop-out)' if horizon_up else 'LOSS_TIDAK_SELARAS'
                    if horizon_up: loss_selaras += 1
                    else: loss_tidak_selaras += 1
                    trades.append(create_trade_record(trade_id, 'BUY', times, entry_idx, i, entry_p, tp_p, sl_p, sl_p, pnl, res, bars_held, align, h_close, highs, lows, df_feats, p_buy, p_sell, p_noise))
                    in_pos = False
                elif bars_held >= 16: # Cut off 4 jam
                    pnl = closes[i] - entry_p
                    res = 'WIN' if pnl > 0.25 else ('BEP' if pnl >= 0 else 'LOSS')
                    align = 'WIN_SELARAS' if (res == 'WIN' and horizon_up) else ('LOSS_SELARAS (Wick Stop-out)' if horizon_up else 'LOSS_TIDAK_SELARAS')
                    if res == 'WIN': win_selaras += 1
                    else: loss_tidak_selaras += 1
                    trades.append(create_trade_record(trade_id, 'BUY', times, entry_idx, i, entry_p, tp_p, sl_p, closes[i], pnl, res, bars_held, align, h_close, highs, lows, df_feats, p_buy, p_sell, p_noise))
                    in_pos = False
                    
            else: # SELL
                hit_tp = c_low <= tp_p
                hit_sl = c_high >= sl_p
                horizon_dn = (h_close < entry_p - 0.50)
                
                if hit_tp and hit_sl:
                    pnl = entry_p - sl_p
                    res = 'LOSS'
                    align = 'LOSS_SELARAS (Wick Stop-out)' if horizon_dn else 'LOSS_TIDAK_SELARAS'
                    if horizon_dn: loss_selaras += 1
                    else: loss_tidak_selaras += 1
                    trades.append(create_trade_record(trade_id, 'SELL', times, entry_idx, i, entry_p, tp_p, sl_p, sl_p, pnl, res, bars_held, align, h_close, highs, lows, df_feats, p_buy, p_sell, p_noise))
                    in_pos = False
                elif hit_tp:
                    pnl = entry_p - tp_p
                    res = 'WIN'
                    align = 'WIN_SELARAS' if horizon_dn else 'WIN_TIDAK_SELARAS (Wick Luck)'
                    if horizon_dn: win_selaras += 1
                    else: win_tidak_selaras += 1
                    trades.append(create_trade_record(trade_id, 'SELL', times, entry_idx, i, entry_p, tp_p, sl_p, tp_p, pnl, res, bars_held, align, h_close, highs, lows, df_feats, p_buy, p_sell, p_noise))
                    in_pos = False
                elif hit_sl:
                    pnl = entry_p - sl_p
                    res = 'LOSS'
                    align = 'LOSS_SELARAS (Wick Stop-out)' if horizon_dn else 'LOSS_TIDAK_SELARAS'
                    if horizon_dn: loss_selaras += 1
                    else: loss_tidak_selaras += 1
                    trades.append(create_trade_record(trade_id, 'SELL', times, entry_idx, i, entry_p, tp_p, sl_p, sl_p, pnl, res, bars_held, align, h_close, highs, lows, df_feats, p_buy, p_sell, p_noise))
                    in_pos = False
                elif bars_held >= 16:
                    pnl = entry_p - closes[i]
                    res = 'WIN' if pnl > 0.25 else ('BEP' if pnl >= 0 else 'LOSS')
                    align = 'WIN_SELARAS' if (res == 'WIN' and horizon_dn) else ('LOSS_SELARAS (Wick Stop-out)' if horizon_dn else 'LOSS_TIDAK_SELARAS')
                    if res == 'WIN': win_selaras += 1
                    else: loss_tidak_selaras += 1
                    trades.append(create_trade_record(trade_id, 'SELL', times, entry_idx, i, entry_p, tp_p, sl_p, closes[i], pnl, res, bars_held, align, h_close, highs, lows, df_feats, p_buy, p_sell, p_noise))
                    in_pos = False

        # 2. Sinyal Baru (Hanya jika tidak sedang memegang trade)
        if not in_pos:
            cur_close = closes[i]
            pb = p_buy[i]
            ps = p_sell[i]
            pn = p_noise[i]
            
            # Filter Inteligensi Murni AI (Noise Rejection & Minimum Confidence)
            # Bot STANDBY jika Noise dominan atau sinyal tidak cukup kuat (0.58)
            conf_threshold = 0.58
            
            if pb >= conf_threshold and pb > ps and pb > pn:
                local_atr = max(3.50, atr14[i])
                target_tp = min(12.0, max(8.50, local_atr * 1.5))
                target_sl = min(5.50, max(3.50, local_atr * 0.75))
                in_pos = True; pos_type = 'BUY'; entry_p = cur_close; entry_idx = i; trade_id += 1
                tp_p = round(cur_close + target_tp, 2)
                sl_p = round(cur_close - target_sl, 2)
                
            elif ps >= conf_threshold and ps > pb and ps > pn:
                local_atr = max(3.50, atr14[i])
                target_tp = min(12.0, max(8.50, local_atr * 1.5))
                target_sl = min(5.50, max(3.50, local_atr * 0.75))
                in_pos = True; pos_type = 'SELL'; entry_p = cur_close; entry_idx = i; trade_id += 1
                tp_p = round(cur_close - target_tp, 2)
                sl_p = round(cur_close + target_sl, 2)

    df_t = pd.DataFrame(trades)
    total_trades = len(df_t)
    wins = df_t[df_t['profit'] > 0.25]
    losses = df_t[df_t['profit'] < 0.0]
    wr = len(wins) / total_trades * 100.0 if total_trades > 0 else 0.0
    gp = wins['profit'].sum()
    gl = abs(losses['profit'].sum())
    pf = gp / gl if gl > 0 else 99.0
    net_pnl = round(df_t['profit'].sum(), 2)
    
    eq = 500.0 + df_t['profit'].cumsum()
    peak = eq.cummax()
    dd = (peak - eq).max()
    
    candles_export = []
    for idx, r in df_m15.iterrows():
        t_ts = int(pd.to_datetime(r['time']).timestamp())
        candles_export.append({
            'time': t_ts,
            'time_str': str(r['time'])[:16],
            'open': float(r['open']),
            'high': float(r['high']),
            'low': float(r['low']),
            'close': float(r['close']),
            'volume': int(r['tick_volume'])
        })
        
    summary = {
        'dataset': dataset_name,
        'candles_count': len(df_m15),
        'total_trades': total_trades,
        'wins': len(wins),
        'losses': len(losses),
        'win_rate': round(wr, 1),
        'profit_factor': round(pf, 2),
        'net_pnl': net_pnl,
        'max_dd': round(dd, 2),
        'avg_win': round(wins['profit'].mean(), 2) if len(wins) > 0 else 0.0,
        'avg_loss': round(losses['profit'].mean(), 2) if len(losses) > 0 else 0.0,
        'buy_trades': int((df_t['type'] == 'BUY').sum()),
        'sell_trades': int((df_t['type'] == 'SELL').sum()),
        'win_selaras': win_selaras,
        'win_tidak_selaras': win_tidak_selaras,
        'loss_selaras': loss_selaras,
        'loss_tidak_selaras': loss_tidak_selaras,
        'start_price': float(df_m15['close'].iloc[0]),
        'end_price': float(df_m15['close'].iloc[-1])
    }
    
    return {
        'summary': summary,
        'candles': candles_export,
        'trades': trades
    }

def create_trade_record(trade_id, pos_type, times, entry_idx, exit_idx, entry_p, tp_p, sl_p, exit_p, pnl, res, bars_held, align, h_close, highs, lows, df_feats, p_buy, p_sell, p_noise):
    h_idx = min(len(times) - 1, entry_idx + 5)
    box_high = float(max(highs[entry_idx : h_idx + 1]))
    box_low  = float(min(lows[entry_idx : h_idx + 1]))
    
    # Ambil nilai fitur kunci pada saat lilin entry untuk inspector AI
    feat_dxy = round(float(df_feats['DXY_Trend'].iloc[entry_idx]), 2) if 'DXY_Trend' in df_feats.columns else 0.0
    feat_h1  = "BULLISH" if ('Trend_H1_Bull' in df_feats.columns and df_feats['Trend_H1_Bull'].iloc[entry_idx] == 1) else "BEARISH"
    feat_atr = round(float(df_feats['ATR_14'].iloc[entry_idx]), 2) if 'ATR_14' in df_feats.columns else 6.5
    feat_rsi = round(float(df_feats['RSI_14'].iloc[entry_idx]), 1) if 'RSI_14' in df_feats.columns else 50.0
    
    return {
        'id': int(trade_id),
        'type': str(pos_type),
        'entry_time': str(times[entry_idx])[:16],
        'exit_time': str(times[exit_idx])[:16],
        'entry_price': round(entry_p, 2),
        'tp_price': round(tp_p, 2),
        'sl_price': round(sl_p, 2),
        'exit_price': round(exit_p, 2),
        'profit': round(pnl, 2),
        'result': str(res),
        'bars': int(bars_held),
        'alignment': str(align),
        'horizon_close': round(h_close, 2),
        'horizon_box': {
            'time_start': str(times[entry_idx])[:16],
            'time_end': str(times[h_idx])[:16],
            'box_high': round(max(box_high, tp_p if pos_type == 'BUY' else sl_p), 2),
            'box_low': round(min(box_low, sl_p if pos_type == 'BUY' else tp_p), 2),
        },
        'ai_telemetry': {
            'prob_buy': round(float(p_buy[entry_idx]) * 100, 1),
            'prob_sell': round(float(p_sell[entry_idx]) * 100, 1),
            'prob_noise': round(float(p_noise[entry_idx]) * 100, 1),
            'dxy_trend': feat_dxy,
            'h1_trend': feat_h1,
            'atr_14': feat_atr,
            'rsi_14': feat_rsi
        }
    }

def main():
    print("=" * 100)
    print("🔬 AUDIT PASAR RESMI: KOMPARASI SEKUENSAL ZERO-LOOKAHEAD")
    print("   Data Asli Riil MT5 (5.000 Candle) vs Data Sintetis Liar")
    print("=" * 100)
    
    model = joblib.load(os.path.join(BASE_DIR, "model_m15_canonical_65.pkl"))
    
    # 1. Jalankan Audit pada Data Riil MT5
    try:
        real_m15, real_h1, real_h4, real_d1, real_dxy = get_real_mt5_data(5000)
        res_real = run_honest_audit_replay(real_m15, real_h1, real_h4, real_d1, real_dxy, model, dataset_name="REAL_MT5")
        
        # Simpan JSON & JS Real MT5
        out_real_json = os.path.join(BASE_DIR, "real_mt5_simulation_chart_data.json")
        with open(out_real_json, "w", encoding="utf-8") as f:
            json.dump(res_real, f)
        out_real_js = os.path.join(BASE_DIR, "real_mt5_simulation_chart_data.js")
        with open(out_real_js, "w", encoding="utf-8") as f:
            f.write("window.REAL_MT5_SIM_DATA = " + json.dumps(res_real) + ";\n")
        print(f"✅ Data Real MT5 disimpan: {out_real_json}")
    except Exception as e:
        print(f"❌ Gagal audit data riil MT5: {e}")
        res_real = None

    # 2. Jalankan Audit pada Data Sintetis Liar Realistis
    syn_m15, syn_h1, syn_h4, syn_d1, syn_dxy = generate_hyper_realistic_gold_synthetic(3500, start_price=3910.89, seed=2026)
    res_syn = run_honest_audit_replay(syn_m15, syn_h1, syn_h4, syn_d1, syn_dxy, model, dataset_name="SYNTHETIC_VOLATILE")
    
    out_syn_json = os.path.join(BASE_DIR, "synthetic_simulation_chart_data.json")
    with open(out_syn_json, "w", encoding="utf-8") as f:
        json.dump(res_syn, f)
    out_syn_js = os.path.join(BASE_DIR, "synthetic_simulation_chart_data.js")
    with open(out_syn_js, "w", encoding="utf-8") as f:
        f.write("window.SYNTHETIC_SIM_DATA = " + json.dumps(res_syn) + ";\n")
    print(f"✅ Data Sintetis disimpan: {out_syn_json}")

    print("\n" + "=" * 105)
    print("📊 TABEL KOMPARASI AUDIT PASAR ASLI RIIL VS SINTETIS LIAR:")
    print("=" * 105)
    if res_real:
        sr = res_real['summary']
        ss = res_syn['summary']
        real_comp = f"{sr['buy_trades']} BUY / {sr['sell_trades']} SELL"
        syn_comp = f"{ss['buy_trades']} BUY / {ss['sell_trades']} SELL"
        print(f"{'DIMENSI EVALUASI':<35} | {'1. PASAR ASLI RIIL MT5':<32} | {'2. SINTETIS LIAR (FORWARD)':<32}")
        print("-" * 105)
        print(f"{'Rentang Lilin / Waktu':<35} | {'5.000 Candle (Agt - Okt 2026)':<32} | {'3.500 Candle (~2.5 Bulan)':<32}")
        print(f"{'Total Transaksi Selesai':<35} | {sr['total_trades']:<32} | {ss['total_trades']:<32}")
        print(f"{'Komposisi BUY / SELL':<35} | {real_comp:<32} | {syn_comp:<32}")
        print(f"{'Win Rate Bersih (%)':<35} | {sr['win_rate']:>30.1f}% | {ss['win_rate']:>30.1f}%")
        print(f"{'Profit Factor (PF)':<35} | {sr['profit_factor']:>31.2f} | {ss['profit_factor']:>31.2f}")
        print(f"{'Rata-rata Menang (Avg Win)':<35} | +${sr['avg_win']:>29.2f} | +${ss['avg_win']:>29.2f}")
        print(f"{'Rata-rata Kalah (Avg Loss)':<35} | -${abs(sr['avg_loss']):>29.2f} | -${abs(ss['avg_loss']):>29.2f}")
        print(f"{'Max Drawdown (USD)':<35} | ${sr['max_dd']:>30.2f} | ${ss['max_dd']:>30.2f}")
        print(f"{'TOTAL NET PNL (Modal $500)':<35} | +${sr['net_pnl']:>29.2f} | +${ss['net_pnl']:>29.2f}")
        print("-" * 105)
        print("🎯 BEDAH 4 KATEGORI KESELARASAN HORIZON 75 MENIT:")
        pct_r_ws = sr['win_selaras'] / sr['total_trades'] * 100 if sr['total_trades'] > 0 else 0
        pct_s_ws = ss['win_selaras'] / ss['total_trades'] * 100 if ss['total_trades'] > 0 else 0
        pct_r_wt = sr['win_tidak_selaras'] / sr['total_trades'] * 100 if sr['total_trades'] > 0 else 0
        pct_s_wt = ss['win_tidak_selaras'] / ss['total_trades'] * 100 if ss['total_trades'] > 0 else 0
        pct_r_ls = sr['loss_selaras'] / sr['total_trades'] * 100 if sr['total_trades'] > 0 else 0
        pct_s_ls = ss['loss_selaras'] / ss['total_trades'] * 100 if ss['total_trades'] > 0 else 0
        pct_r_lt = sr['loss_tidak_selaras'] / sr['total_trades'] * 100 if sr['total_trades'] > 0 else 0
        pct_s_lt = ss['loss_tidak_selaras'] / ss['total_trades'] * 100 if ss['total_trades'] > 0 else 0

        print(f"  • WIN & Selaras Arah            | {sr['win_selaras']} Trade ({pct_r_ws:.1f}%) | {ss['win_selaras']} Trade ({pct_s_ws:.1f}%)")
        print(f"  • WIN tapi Tidak Selaras (Luck)  | {sr['win_tidak_selaras']} Trade ({pct_r_wt:.1f}%) | {ss['win_tidak_selaras']} Trade ({pct_s_wt:.1f}%)")
        print(f"  • LOSS tapi Selaras (Stop-Out)  | {sr['loss_selaras']} Trade ({pct_r_ls:.1f}%) | {ss['loss_selaras']} Trade ({pct_s_ls:.1f}%)")
        print(f"  • LOSS & Tidak Selaras (Salah)  | {sr['loss_tidak_selaras']} Trade ({pct_r_lt:.1f}%) | {ss['loss_tidak_selaras']} Trade ({pct_s_lt:.1f}%)")
        print("=" * 105)

if __name__ == '__main__':
    main()
