"""
BENCHMARK PADA DATA PASAR ASLI 5.000 CANDLE MT5 (AGUSTUS - OKTOBER 2026)
Menguji Performa Model Skripsi Kanonikal:
1. Baseline Kaku (Fixed TP $8.50, Fixed SL $6.50)
2. Sistem Adaptive Structural Sniper (Dynamic Headroom TP, Sniper SL $3.50-$5.50, Stepped Lock @ +$6.50)
"""

import sys, os
BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
if BASE_DIR not in sys.path: sys.path.insert(0, BASE_DIR)
SCRATCH_DIR = os.path.join(BASE_DIR, "scratch")
if SCRATCH_DIR not in sys.path: sys.path.insert(0, SCRATCH_DIR)

if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import numpy as np
import pandas as pd
import joblib
import datetime
import MetaTrader5 as mt5

from canonical_65_pipeline import extract_canonical_65_features, CANONICAL_65

def fetch_real_mt5_data(n_candles=5000):
    print(f"📥 Menghubungkan ke MT5 & menarik {n_candles} candle M15 riil (Agustus s/d Oktober 2026)...")
    if not mt5.initialize():
        raise RuntimeError("Gagal inisialisasi MT5!")
    
    symbol = "XAUUSD"
    if not mt5.symbol_info(symbol):
        if mt5.symbol_info("XAUUSDm"): symbol = "XAUUSDm"
        elif mt5.symbol_info("GOLD"): symbol = "GOLD"
        
    rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, n_candles)
    rates_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, n_candles // 4 + 100)
    rates_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, n_candles // 16 + 100)
    rates_d1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_D1, 0, 150)
    try: rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, n_candles)
    except Exception: rates_dxy = None
    
    mt5.shutdown()
    
    df_m = pd.DataFrame(rates_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
    df_1 = pd.DataFrame(rates_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
    df_4 = pd.DataFrame(rates_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
    df_d = pd.DataFrame(rates_d1); df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
    df_x = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
    if df_x is not None: df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)
    
    first_time = df_m.index[0].strftime("%d %b %Y %H:%M")
    last_time = df_m.index[-1].strftime("%d %b %Y %H:%M")
    print(f"✅ Data riil MT5 siap: {len(df_m)} candle dari {first_time} s/d {last_time} WIB.")
    return df_m, df_1, df_4, df_d, df_x

def run_simulation(df_m15, signals_df, mode='adaptive', conf_thresh=0.58):
    trades = []
    in_pos = False
    pos_type = None
    entry_p = 0.0
    tp_p = 0.0
    sl_p = 0.0
    cur_sl = 0.0
    entry_idx = 0
    locked_profit = False
    
    closes = df_m15['close'].values
    highs = df_m15['high'].values
    lows = df_m15['low'].values
    times = df_m15.index
    sw_highs = df_m15['Swing_High_20'].values
    sw_lows = df_m15['Swing_Low_20'].values
    
    prob_buy = signals_df['prob_buy'].values
    prob_sell = signals_df['prob_sell'].values
    
    n = len(df_m15)
    skipped_count = 0
    
    for i in range(50, n):
        if in_pos:
            c_high = highs[i]
            c_low = lows[i]
            
            if pos_type == 'BUY':
                floating_gain = c_high - entry_p
                
                # Stepped Lock: HANYA jika sudah mengambang >= +$6.50 (+65 pips), kunci SL ke +$2.50
                if mode == 'adaptive' and floating_gain >= 6.50 and not locked_profit:
                    cur_sl = max(cur_sl, entry_p + 2.50)
                    locked_profit = True
                    
                hit_tp = c_high >= tp_p
                hit_sl = c_low <= cur_sl
                
                if hit_tp:
                    pnl = tp_p - entry_p
                    trades.append({'time': times[i], 'type': 'BUY', 'profit': round(pnl, 2), 'result': 'WIN', 'bars': i - entry_idx, 'tp': tp_p - entry_p, 'sl': entry_p - sl_p})
                    in_pos = False
                elif hit_sl:
                    pnl = cur_sl - entry_p
                    res = 'WIN' if pnl > 0.25 else 'LOSS'
                    trades.append({'time': times[i], 'type': 'BUY', 'profit': round(pnl, 2), 'result': res, 'bars': i - entry_idx, 'tp': tp_p - entry_p, 'sl': entry_p - sl_p})
                    in_pos = False
                elif (i - entry_idx) >= 16:
                    pnl = closes[i] - entry_p
                    res = 'WIN' if pnl > 0.25 else ('BEP' if pnl >= 0 else 'LOSS')
                    trades.append({'time': times[i], 'type': 'BUY', 'profit': round(pnl, 2), 'result': res, 'bars': i - entry_idx, 'tp': tp_p - entry_p, 'sl': entry_p - sl_p})
                    in_pos = False
            else: # SELL
                floating_gain = entry_p - c_low
                
                if mode == 'adaptive' and floating_gain >= 6.50 and not locked_profit:
                    cur_sl = min(cur_sl, entry_p - 2.50)
                    locked_profit = True
                    
                hit_tp = c_low <= tp_p
                hit_sl = c_high >= cur_sl
                
                if hit_tp:
                    pnl = entry_p - tp_p
                    trades.append({'time': times[i], 'type': 'SELL', 'profit': round(pnl, 2), 'result': 'WIN', 'bars': i - entry_idx, 'tp': entry_p - tp_p, 'sl': sl_p - entry_p})
                    in_pos = False
                elif hit_sl:
                    pnl = entry_p - cur_sl
                    res = 'WIN' if pnl > 0.25 else 'LOSS'
                    trades.append({'time': times[i], 'type': 'SELL', 'profit': round(pnl, 2), 'result': res, 'bars': i - entry_idx, 'tp': entry_p - tp_p, 'sl': sl_p - entry_p})
                    in_pos = False
                elif (i - entry_idx) >= 16:
                    pnl = entry_p - closes[i]
                    res = 'WIN' if pnl > 0.25 else ('BEP' if pnl >= 0 else 'LOSS')
                    trades.append({'time': times[i], 'type': 'SELL', 'profit': round(pnl, 2), 'result': res, 'bars': i - entry_idx, 'tp': entry_p - tp_p, 'sl': sl_p - entry_p})
                    in_pos = False

        if not in_pos:
            p_buy = prob_buy[i]
            p_sell = prob_sell[i]
            cur_close = closes[i]
            res_level = sw_highs[i]
            sup_level = sw_lows[i]
            
            if p_buy >= conf_thresh and p_buy > p_sell:
                if mode == 'fixed':
                    in_pos = True
                    pos_type = 'BUY'
                    entry_p = cur_close
                    tp_p = round(cur_close + 8.50, 2)
                    sl_p = round(cur_close - 6.50, 2)
                    cur_sl = sl_p
                    entry_idx = i
                    locked_profit = False
                else: # ADAPTIVE SNIPER
                    headroom = res_level - cur_close
                    invalidation = cur_close - sup_level
                    
                    if headroom < 6.00:
                        skipped_count += 1
                        continue
                        
                    target_tp = min(12.0, max(8.50, headroom - 0.50))
                    target_sl = min(5.50, max(3.50, invalidation + 0.50))
                    
                    if (target_tp / target_sl) >= 1.4:
                        in_pos = True
                        pos_type = 'BUY'
                        entry_p = cur_close
                        tp_p = round(cur_close + target_tp, 2)
                        sl_p = round(cur_close - target_sl, 2)
                        cur_sl = sl_p
                        entry_idx = i
                        locked_profit = False
                        
            elif p_sell >= conf_thresh and p_sell > p_buy:
                if mode == 'fixed':
                    in_pos = True
                    pos_type = 'SELL'
                    entry_p = cur_close
                    tp_p = round(cur_close - 8.50, 2)
                    sl_p = round(cur_close + 6.50, 2)
                    cur_sl = sl_p
                    entry_idx = i
                    locked_profit = False
                else: # ADAPTIVE SNIPER
                    headroom = cur_close - sup_level
                    invalidation = res_level - cur_close
                    
                    if headroom < 6.00:
                        skipped_count += 1
                        continue
                        
                    target_tp = min(12.0, max(8.50, headroom - 0.50))
                    target_sl = min(5.50, max(3.50, invalidation + 0.50))
                    
                    if (target_tp / target_sl) >= 1.4:
                        in_pos = True
                        pos_type = 'SELL'
                        entry_p = cur_close
                        tp_p = round(cur_close - target_tp, 2)
                        sl_p = round(cur_close + target_sl, 2)
                        cur_sl = sl_p
                        entry_idx = i
                        locked_profit = False

    df_trades = pd.DataFrame(trades)
    if len(df_trades) == 0:
        return {'total_trades': 0, 'wins': 0, 'losses': 0, 'net_pnl': 0.0, 'win_rate': 0.0, 'profit_factor': 0.0, 'max_dd': 0.0, 'avg_win': 0.0, 'avg_loss': 0.0, 'skipped': skipped_count, 'df': df_trades}
        
    wins = df_trades[df_trades['profit'] > 0.25]
    losses = df_trades[df_trades['profit'] < 0.0]
    total_trades = len(df_trades)
    win_rate = len(wins) / total_trades * 100.0
    gross_profit = wins['profit'].sum()
    gross_loss = abs(losses['profit'].sum())
    pf = gross_profit / gross_loss if gross_loss > 0 else 99.0
    net_pnl = round(df_trades['profit'].sum(), 2)
    
    equity_curve = 500.0 + df_trades['profit'].cumsum()
    peak = equity_curve.cummax()
    dd = (peak - equity_curve).max()
    
    return {
        'total_trades': total_trades,
        'wins': len(wins),
        'losses': len(losses),
        'net_pnl': net_pnl,
        'win_rate': round(win_rate, 1),
        'profit_factor': round(pf, 2),
        'max_dd': round(dd, 2),
        'avg_win': round(wins['profit'].mean(), 2) if len(wins) > 0 else 0.0,
        'avg_loss': round(losses['profit'].mean(), 2) if len(losses) > 0 else 0.0,
        'skipped': skipped_count,
        'df': df_trades
    }

def main():
    print("=" * 105)
    print("🏛️ AUDIT EMPIRIS: PENGUJIAN PADA 5.000 CANDLE PASAR ASLI MT5 (AGUSTUS - OKTOBER 2026)")
    print("   Membandingkan Baseline Kaku vs Sistem Adaptive Structural Sniper (Solusi Baru)")
    print("=" * 105)
    
    df_m, df_1, df_4, df_d, df_x = fetch_real_mt5_data(5000)
    
    print("\n⚙️ Mengekstrak 65 Fitur Kanonikal Resmi...")
    df_feats = extract_canonical_65_features(df_m, df_1, df_4, df_x, df_d)
    df_m['Swing_High_20'] = df_feats['Swing_High_20']
    df_m['Swing_Low_20']  = df_feats['Swing_Low_20']
    df_m['ATR_14']        = df_feats['ATR_14']
    
    model = joblib.load("model_m15_canonical_65.pkl")
    X = df_feats[CANONICAL_65].fillna(0).values
    probs = model.predict_proba(X)
    signals_df = pd.DataFrame({
        'prob_noise': probs[:, 0],
        'prob_buy': probs[:, 1],
        'prob_sell': probs[:, 2]
    })
    
    print("\n🚀 Menjalankan Simulasi 1: Baseline Kaku (Fixed TP $8.50, Fixed SL $6.50)...")
    res_fixed = run_simulation(df_m, signals_df, mode='fixed', conf_thresh=0.58)
    
    print("🚀 Menjalankan Simulasi 2: Adaptive Structural Sniper (Dynamic Headroom TP + Sniper SL)...")
    res_ada = run_simulation(df_m, signals_df, mode='adaptive', conf_thresh=0.58)
    
    print("\n" + "=" * 105)
    print("📊 REKAP HASIL AUDIT PERFORMA PADA 5.000 CANDLE PASAR ASLI (AGUSTUS - OKTOBER 2026):")
    print("=" * 105)
    print(f"{'METRIK KINERJA':<32} | {'BASELINE KAKU (FIXED)':<32} | {'ADAPTIVE STRUCTURAL SNIPER':<32}")
    print("-" * 105)
    print(f"{'Rentang Waktu Data Riil':<32} | {df_m.index[0].strftime('%d %b %Y')} - {df_m.index[-1].strftime('%d %b %Y')} | {df_m.index[0].strftime('%d %b %Y')} - {df_m.index[-1].strftime('%d %b %Y')}")
    print(f"{'Jumlah Candle M15':<32} | {len(df_m):<32} | {len(df_m):<32}")
    print(f"{'Total Transaksi Selesai':<32} | {res_fixed['total_trades']:<32} | {res_ada['total_trades']:<32}")
    skipped_str = f"{res_ada['skipped']} Jebakan Resisten Terhindar"
    wl_fixed_str = f"{res_fixed['wins']} Menang / {res_fixed['losses']} Kalah"
    wl_ada_str = f"{res_ada['wins']} Menang / {res_ada['losses']} Kalah"
    print(f"{'Jebakan Resisten Dilewati':<32} | {'0 (Dipaksa Masuk)':<32} | {skipped_str:<32}")
    print(f"{'Menang / Kalah':<32} | {wl_fixed_str:<32} | {wl_ada_str:<32}")
    print(f"{'Win Rate (%)':<32} | {res_fixed['win_rate']:>30.1f}% | {res_ada['win_rate']:>30.1f}%")
    print(f"{'Profit Factor (PF)':<32} | {res_fixed['profit_factor']:>31.2f} | {res_ada['profit_factor']:>31.2f}")
    print(f"{'Rerata Keuntungan Menang':<32} | +${res_fixed['avg_win']:>29.2f} | +${res_ada['avg_win']:>29.2f}")
    print(f"{'Rerata Kerugian Kalah':<32} | -${abs(res_fixed['avg_loss']):>29.2f} | -${abs(res_ada['avg_loss']):>29.2f}")
    print(f"{'Max Drawdown ($ USD)':<32} | ${res_fixed['max_dd']:>30.2f} | ${res_ada['max_dd']:>30.2f}")
    print(f"{'TOTAL NET PNL ($ USD)':<32} | +${res_fixed['net_pnl']:>29.2f} | +${res_ada['net_pnl']:>29.2f}")
    print("=" * 105)

if __name__ == '__main__':
    main()
