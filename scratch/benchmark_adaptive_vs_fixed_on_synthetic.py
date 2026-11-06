"""
BENCHMARK KOMPARATIF: FIXED TP/SL (BASELINE) VS ADAPTIVE STRUCTURAL SNIPER AI
Diuji pada 3.000 Candle Sintetis XAUUSD M15 ($4000 Regime)
Membandingkan:
1. Baseline: Fixed TP $8.50 / Fixed SL $6.50 (Sistem Kaku yang Dikeluhkan User)
2. Adaptive Structural Sniper AI:
   - TP Dinamis menyesuaikan Headroom ke Resisten/Support (Frontrun Zone)
   - SL Dinamis menyesuaikan Invalidation Swing Low/High (Sniper SL $2.50 - $6.50)
   - Evaluasi In-Model RRR: Batalkan trade jika Headroom terlalu sempit (RRR < 1.2)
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

from generate_realistic_synthetic_xauusd import generate_synthetic_xauusd_market
from canonical_65_pipeline import extract_canonical_65_features, CANONICAL_65

def run_simulation(df_m15, signals_df, mode='fixed', min_rrr=1.2, conf_thresh=0.55):
    """
    Simulasi trade-by-trade tanpa tumpang tindih (one position at a time).
    mode = 'fixed': TP = 8.50, SL = 6.50
    mode = 'adaptive': TP & SL dihitung secara dinamis dari struktur pasar
    """
    trades = []
    in_pos = False
    pos_type = None
    entry_p = 0.0
    tp_p = 0.0
    sl_p = 0.0
    entry_idx = 0
    
    closes = df_m15['close'].values
    highs = df_m15['high'].values
    lows = df_m15['low'].values
    opens = df_m15['open'].values
    sw_highs = df_m15['Swing_High_20'].values
    sw_lows = df_m15['Swing_Low_20'].values
    atr14 = df_m15['ATR_14'].values
    
    prob_buy = signals_df['prob_buy'].values
    prob_sell = signals_df['prob_sell'].values
    
    n = len(df_m15)
    
    for i in range(50, n):
        # 1. Cek posisi aktif jika ada
        if in_pos:
            c_high = highs[i]
            c_low = lows[i]
            
            if pos_type == 'BUY':
                hit_tp = c_high >= tp_p
                hit_sl = c_low <= sl_p
                if hit_tp and hit_sl:
                    # Konservatif: jika dua-duanya tersentuh dalam candle yang sama, anggap SL tersentuh duluan
                    pnl = -(entry_p - sl_p)
                    res = 'LOSS'
                    trades.append({'type': 'BUY', 'entry': entry_p, 'exit': sl_p, 'profit': round(pnl, 2), 'result': res, 'bars': i - entry_idx, 'tp': tp_p, 'sl': sl_p})
                    in_pos = False
                elif hit_tp:
                    pnl = tp_p - entry_p
                    res = 'WIN'
                    trades.append({'type': 'BUY', 'entry': entry_p, 'exit': tp_p, 'profit': round(pnl, 2), 'result': res, 'bars': i - entry_idx, 'tp': tp_p, 'sl': sl_p})
                    in_pos = False
                elif hit_sl:
                    pnl = -(entry_p - sl_p)
                    res = 'LOSS'
                    trades.append({'type': 'BUY', 'entry': entry_p, 'exit': sl_p, 'profit': round(pnl, 2), 'result': res, 'bars': i - entry_idx, 'tp': tp_p, 'sl': sl_p})
                    in_pos = False
                elif (i - entry_idx) >= 15: # Time barrier expiry (maksimal 15 bar = ~3.75 jam)
                    pnl = closes[i] - entry_p
                    res = 'WIN' if pnl > 0.25 else ('BEP' if pnl >= 0 else 'LOSS')
                    trades.append({'type': 'BUY', 'entry': entry_p, 'exit': closes[i], 'profit': round(pnl, 2), 'result': res, 'bars': i - entry_idx, 'tp': tp_p, 'sl': sl_p})
                    in_pos = False
            else: # SELL
                hit_tp = c_low <= tp_p
                hit_sl = c_high >= sl_p
                if hit_tp and hit_sl:
                    pnl = -(sl_p - entry_p)
                    res = 'LOSS'
                    trades.append({'type': 'SELL', 'entry': entry_p, 'exit': sl_p, 'profit': round(pnl, 2), 'result': res, 'bars': i - entry_idx, 'tp': tp_p, 'sl': sl_p})
                    in_pos = False
                elif hit_tp:
                    pnl = entry_p - tp_p
                    res = 'WIN'
                    trades.append({'type': 'SELL', 'entry': entry_p, 'exit': tp_p, 'profit': round(pnl, 2), 'result': res, 'bars': i - entry_idx, 'tp': tp_p, 'sl': sl_p})
                    in_pos = False
                elif hit_sl:
                    pnl = -(sl_p - entry_p)
                    res = 'LOSS'
                    trades.append({'type': 'SELL', 'entry': entry_p, 'exit': sl_p, 'profit': round(pnl, 2), 'result': res, 'bars': i - entry_idx, 'tp': tp_p, 'sl': sl_p})
                    in_pos = False
                elif (i - entry_idx) >= 15:
                    pnl = entry_p - closes[i]
                    res = 'WIN' if pnl > 0.25 else ('BEP' if pnl >= 0 else 'LOSS')
                    trades.append({'type': 'SELL', 'entry': entry_p, 'exit': closes[i], 'profit': round(pnl, 2), 'result': res, 'bars': i - entry_idx, 'tp': tp_p, 'sl': sl_p})
                    in_pos = False
                    
        # 2. Cek sinyal baru jika sedang tidak punya posisi
        if not in_pos:
            p_buy = prob_buy[i]
            p_sell = prob_sell[i]
            cur_close = closes[i]
            res_level = sw_highs[i]
            sup_level = sw_lows[i]
            cur_atr = max(2.5, atr14[i])
            
            if p_buy >= conf_thresh and p_buy > p_sell:
                if mode == 'fixed':
                    in_pos = True
                    pos_type = 'BUY'
                    entry_p = cur_close
                    tp_p = round(cur_close + 8.50, 2)
                    sl_p = round(cur_close - 6.50, 2)
                    entry_idx = i
                else: # ADAPTIVE STRUCTURAL SNIPER
                    # Hitung ruang headroom ke Resisten
                    headroom = max(0.5, res_level - cur_close)
                    # Hitung jarak invalidasi ke Support
                    invalidation = max(0.5, cur_close - sup_level)
                    
                    # Target TP: Ambil cuan sebelum mentok resisten (buffer 0.50), adaptif antara 4.50 s/d 14.00
                    adapt_tp = min(14.0, max(4.5, headroom - 0.50))
                    # Target SL: Pasang SL sedikit di bawah support (buffer 0.50), clamped ke sniper range 2.50 s/d 6.50
                    adapt_sl = min(6.50, max(2.50, invalidation + 0.50))
                    
                    # IN-MODEL RRR VALUATION: Tolak trade jika headroom terlalu sempit dibanding risiko
                    rrr = adapt_tp / adapt_sl
                    if rrr >= min_rrr:
                        in_pos = True
                        pos_type = 'BUY'
                        entry_p = cur_close
                        tp_p = round(cur_close + adapt_tp, 2)
                        sl_p = round(cur_close - adapt_sl, 2)
                        entry_idx = i
                        
            elif p_sell >= conf_thresh and p_sell > p_buy:
                if mode == 'fixed':
                    in_pos = True
                    pos_type = 'SELL'
                    entry_p = cur_close
                    tp_p = round(cur_close - 8.50, 2)
                    sl_p = round(cur_close + 6.50, 2)
                    entry_idx = i
                else: # ADAPTIVE STRUCTURAL SNIPER
                    headroom = max(0.5, cur_close - sup_level)
                    invalidation = max(0.5, res_level - cur_close)
                    
                    adapt_tp = min(14.0, max(4.5, headroom - 0.50))
                    adapt_sl = min(6.50, max(2.50, invalidation + 0.50))
                    
                    rrr = adapt_tp / adapt_sl
                    if rrr >= min_rrr:
                        in_pos = True
                        pos_type = 'SELL'
                        entry_p = cur_close
                        tp_p = round(cur_close - adapt_tp, 2)
                        sl_p = round(cur_close + adapt_sl, 2)
                        entry_idx = i

    # Rekap metrik
    df_trades = pd.DataFrame(trades)
    if len(df_trades) == 0:
        return {'total_trades': 0, 'wins': 0, 'losses': 0, 'net_pnl': 0.0, 'win_rate': 0.0, 'pf': 0.0, 'profit_factor': 0.0, 'max_dd': 0.0, 'avg_win': 0.0, 'avg_loss': 0.0}
        
    wins = df_trades[df_trades['profit'] > 0.25]
    losses = df_trades[df_trades['profit'] < 0.0]
    total_trades = len(df_trades)
    win_rate = len(wins) / total_trades * 100.0
    gross_profit = wins['profit'].sum()
    gross_loss = abs(losses['profit'].sum())
    pf = gross_profit / gross_loss if gross_loss > 0 else 99.0
    net_pnl = round(df_trades['profit'].sum(), 2)
    
    # Drawdown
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
        'trades': df_trades
    }

def main():
    print("=" * 90)
    print("🔬 RISET & BENCHMARK: ADAPTIVE STRUCTURAL SNIPER VS FIXED RIGID TP/SL")
    print("   Data Uji: 3.000 Candle Sintetis XAUUSD M15 (~1 Bulan Bursa Penuh)")
    print("=" * 90)
    
    # 1. Generate Synthetic Market
    print("1️⃣ Membangkitkan Pasar Sintetis Realistis XAUUSD ($4000 Regime)...")
    df_m15, df_h1, df_h4, df_d1, df_dxy = generate_synthetic_xauusd_market(3000, 4015.0, seed=101)
    
    # 2. Extract Features
    print("2️⃣ Mengekstraksi 65 Fitur Kanonikal Resmi...")
    df_feats = extract_canonical_65_features(df_m15, df_h1, df_h4, df_dxy, df_d1)
    
    # Gabungkan Swing_High_20 dan Swing_Low_20 ke df_m15
    df_m15['Swing_High_20'] = df_feats['Swing_High_20']
    df_m15['Swing_Low_20']  = df_feats['Swing_Low_20']
    df_m15['ATR_14']        = df_feats['ATR_14']
    
    # 3. Load Trained Model
    model_path = "model_m15_canonical_65.pkl"
    print(f"3️⃣ Memuat Model AI: {model_path}...")
    model = joblib.load(model_path)
    
    # 4. Generate AI Model Probabilities
    print("4️⃣ Menghitung Inferensi Probabilitas AI...")
    X = df_feats[CANONICAL_65].fillna(0).values
    probs = model.predict_proba(X)
    
    signals_df = pd.DataFrame({
        'prob_noise': probs[:, 0],
        'prob_buy': probs[:, 1],
        'prob_sell': probs[:, 2]
    })
    
    # 5. Jalankan Simulasi A: Fixed TP $8.50 / SL $6.50
    print("\n⚔️ MENJALANKAN SIMULASI A: Fixed TP/SL Kaku (Baseline Saat Ini)...")
    res_fixed = run_simulation(df_m15, signals_df, mode='fixed', conf_thresh=0.55)
    
    # 6. Jalankan Simulasi B: Adaptive Structural Sniper (Dynamic Headroom & Invalidation)
    print("🚀 MENJALANKAN SIMULASI B: Adaptive Structural Sniper (Dynamic Mapping & Headroom)...")
    res_adaptive = run_simulation(df_m15, signals_df, mode='adaptive', min_rrr=1.2, conf_thresh=0.55)
    
    # 7. Print Komparasi Head-to-Head
    print("\n" + "=" * 90)
    print(f"{'METRIK PERFORMA':<30} | {'FIXED RIGID (BASELINE)':<25} | {'ADAPTIVE SNIPER AI (SOLUSI)':<25}")
    print("=" * 90)
    print(f"{'Total Transaksi':<30} | {res_fixed['total_trades']:<25} | {res_adaptive['total_trades']:<25}")
    print(f"{'Total Menang (Win)':<30} | {res_fixed['wins']:<25} | {res_adaptive['wins']:<25}")
    print(f"{'Total Kalah (Loss)':<30} | {res_fixed['losses']:<25} | {res_adaptive['losses']:<25}")
    print(f"{'Win Rate (%)':<30} | {res_fixed['win_rate']:<24}% | {res_adaptive['win_rate']:<24}%")
    print(f"{'Profit Factor (PF)':<30} | {res_fixed['profit_factor']:<25} | {res_adaptive['profit_factor']:<25}")
    print(f"{'Rata-rata Menang (Avg Win)':<30} | ${res_fixed['avg_win']:<24} | ${res_adaptive['avg_win']:<24}")
    print(f"{'Rata-rata Kalah (Avg Loss)':<30} | ${res_fixed['avg_loss']:<24} | ${res_adaptive['avg_loss']:<24}")
    print(f"{'Max Drawdown ($ USD)':<30} | ${res_fixed['max_dd']:<24} | ${res_adaptive['max_dd']:<24}")
    print(f"{'TOTAL NET PNL ($ USD)':<30} | ${res_fixed['net_pnl']:<24} | ${res_adaptive['net_pnl']:<24}")
    print("=" * 90)

    # Simpan hasil komparasi
    df_comp = pd.DataFrame([
        {'Metrik': 'Total Trades', 'Fixed': res_fixed['total_trades'], 'Adaptive': res_adaptive['total_trades']},
        {'Metrik': 'Win Rate (%)', 'Fixed': res_fixed['win_rate'], 'Adaptive': res_adaptive['win_rate']},
        {'Metrik': 'Profit Factor', 'Fixed': res_fixed['profit_factor'], 'Adaptive': res_adaptive['profit_factor']},
        {'Metrik': 'Max Drawdown ($)', 'Fixed': res_fixed['max_dd'], 'Adaptive': res_adaptive['max_dd']},
        {'Metrik': 'Net PnL ($)', 'Fixed': res_fixed['net_pnl'], 'Adaptive': res_adaptive['net_pnl']},
    ])
    df_comp.to_csv("scratch/hasil_benchmark_adaptive_synthetic.csv", index=False)
    print("📁 Hasil tersimpan di scratch/hasil_benchmark_adaptive_synthetic.csv")

if __name__ == '__main__':
    main()
