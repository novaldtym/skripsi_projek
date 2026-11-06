"""
PENGUJIAN ARSITEKTUR ASYMMETRIC SNIPER (IN-MODEL AI RISK MAPPING)
Mensimulasikan logika:
1. Target TP Struktural:
   - Jika entry dekat zona bawah (Demand/Support), targetkan ke batas atas (Supply/Resistance) -> RRR Tinggi (1:2 s/d 1:3).
   - Jika entry di tengah range dan ruang ke resisten < $6.50, batalkan entry BUY (hindari jebakan resistance seperti di Gambar 2).
2. SL Sniper Ketat:
   - SL ditaruh di bawah support lokal (invalidation level) antara $3.50 s/d $5.50 (bukan fixed $6.50).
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

def run_sniper_simulation(df_m15, signals_df, min_headroom=6.5, min_rrr=1.5, conf_thresh=0.58):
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
    skipped_headroom_count = 0
    
    for i in range(50, n):
        if in_pos:
            c_high = highs[i]
            c_low = lows[i]
            
            if pos_type == 'BUY':
                hit_tp = c_high >= tp_p
                hit_sl = c_low <= sl_p
                if hit_tp and hit_sl:
                    pnl = -(entry_p - sl_p)
                    trades.append({'type': 'BUY', 'profit': round(pnl, 2), 'result': 'LOSS', 'tp': tp_p - entry_p, 'sl': entry_p - sl_p})
                    in_pos = False
                elif hit_tp:
                    pnl = tp_p - entry_p
                    trades.append({'type': 'BUY', 'profit': round(pnl, 2), 'result': 'WIN', 'tp': tp_p - entry_p, 'sl': entry_p - sl_p})
                    in_pos = False
                elif hit_sl:
                    pnl = -(entry_p - sl_p)
                    trades.append({'type': 'BUY', 'profit': round(pnl, 2), 'result': 'LOSS', 'tp': tp_p - entry_p, 'sl': entry_p - sl_p})
                    in_pos = False
                elif (i - entry_idx) >= 16:
                    pnl = closes[i] - entry_p
                    res = 'WIN' if pnl > 0.25 else ('BEP' if pnl >= 0 else 'LOSS')
                    trades.append({'type': 'BUY', 'profit': round(pnl, 2), 'result': res, 'tp': tp_p - entry_p, 'sl': entry_p - sl_p})
                    in_pos = False
            else: # SELL
                hit_tp = c_low <= tp_p
                hit_sl = c_high >= sl_p
                if hit_tp and hit_sl:
                    pnl = -(sl_p - entry_p)
                    trades.append({'type': 'SELL', 'profit': round(pnl, 2), 'result': 'LOSS', 'tp': entry_p - tp_p, 'sl': sl_p - entry_p})
                    in_pos = False
                elif hit_tp:
                    pnl = entry_p - tp_p
                    trades.append({'type': 'SELL', 'profit': round(pnl, 2), 'result': 'WIN', 'tp': entry_p - tp_p, 'sl': sl_p - entry_p})
                    in_pos = False
                elif hit_sl:
                    pnl = -(sl_p - entry_p)
                    trades.append({'type': 'SELL', 'profit': round(pnl, 2), 'result': 'LOSS', 'tp': entry_p - tp_p, 'sl': sl_p - entry_p})
                    in_pos = False
                elif (i - entry_idx) >= 16:
                    pnl = entry_p - closes[i]
                    res = 'WIN' if pnl > 0.25 else ('BEP' if pnl >= 0 else 'LOSS')
                    trades.append({'type': 'SELL', 'profit': round(pnl, 2), 'result': res, 'tp': entry_p - tp_p, 'sl': sl_p - entry_p})
                    in_pos = False

        if not in_pos:
            p_buy = prob_buy[i]
            p_sell = prob_sell[i]
            cur_close = closes[i]
            res_level = sw_highs[i]
            sup_level = sw_lows[i]
            
            if p_buy >= conf_thresh and p_buy > p_sell:
                headroom = res_level - cur_close
                invalidation = cur_close - sup_level
                
                # JIKA JARAK KE RESISTEN TERLALU SEMPIT (< min_headroom), JANGAN BUY!
                # Ini persis mencegah blunder Gambar 2 di mana bot BUY di $4030 saat resisten ada di $4036.66!
                if headroom < min_headroom:
                    skipped_headroom_count += 1
                    continue
                    
                # Target TP: 8.50 jika headroom longgar, atau tepat di depan resisten
                target_tp = min(12.0, max(8.50, headroom - 0.50))
                # Target SL: Sniper di bawah support lokal antara $3.50 s/d $5.50
                target_sl = min(5.50, max(3.50, invalidation + 0.50))
                
                rrr = target_tp / target_sl
                if rrr >= min_rrr:
                    in_pos = True
                    pos_type = 'BUY'
                    entry_p = cur_close
                    tp_p = round(cur_close + target_tp, 2)
                    sl_p = round(cur_close - target_sl, 2)
                    entry_idx = i
                    
            elif p_sell >= conf_thresh and p_sell > p_buy:
                headroom = cur_close - sup_level
                invalidation = res_level - cur_close
                
                if headroom < min_headroom:
                    skipped_headroom_count += 1
                    continue
                    
                target_tp = min(12.0, max(8.50, headroom - 0.50))
                target_sl = min(5.50, max(3.50, invalidation + 0.50))
                
                rrr = target_tp / target_sl
                if rrr >= min_rrr:
                    in_pos = True
                    pos_type = 'SELL'
                    entry_p = cur_close
                    tp_p = round(cur_close - target_tp, 2)
                    sl_p = round(cur_close + target_sl, 2)
                    entry_idx = i

    df_trades = pd.DataFrame(trades)
    if len(df_trades) == 0:
        return {'total_trades': 0, 'wins': 0, 'losses': 0, 'net_pnl': 0.0, 'win_rate': 0.0, 'pf': 0.0, 'max_dd': 0.0}
        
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
        'skipped_traps': skipped_headroom_count
    }

if __name__ == '__main__':
    print("Testing True Asymmetric Sniper on Synthetic Market...")
    df_m15, df_h1, df_h4, df_d1, df_dxy = generate_synthetic_xauusd_market(3000, 4015.0, seed=123)
    df_feats = extract_canonical_65_features(df_m15, df_h1, df_h4, df_dxy, df_d1)
    df_m15['Swing_High_20'] = df_feats['Swing_High_20']
    df_m15['Swing_Low_20']  = df_feats['Swing_Low_20']
    df_m15['ATR_14']        = df_feats['ATR_14']
    
    model = joblib.load("model_m15_canonical_65.pkl")
    X = df_feats[CANONICAL_65].fillna(0).values
    probs = model.predict_proba(X)
    
    signals_df = pd.DataFrame({
        'prob_noise': probs[:, 0],
        'prob_buy': probs[:, 1],
        'prob_sell': probs[:, 2]
    })
    
    from benchmark_adaptive_vs_fixed_on_synthetic import run_simulation
    base = run_simulation(df_m15, signals_df, mode='fixed', conf_thresh=0.58)
    sniper = run_sniper_simulation(df_m15, signals_df, min_headroom=7.5, min_rrr=1.6, conf_thresh=0.58)
    
    print("\n" + "="*85)
    print(f"{'METRIK':<25} | {'FIXED KAKU (BASELINE)':<25} | {'ASYMMETRIC SNIPER (SOLUSI)':<25}")
    print("="*85)
    print(f"{'Total Trades':<25} | {base['total_trades']:<25} | {sniper['total_trades']:<25}")
    print(f"{'Jebakan Dilewati (Filter)':<25} | {'0 (Dipaksa Masuk)':<25} | {sniper['skipped_traps']} Jebakan Resisten")
    print(f"{'Win Rate':<25} | {base['win_rate']}% | {sniper['win_rate']}%")
    print(f"{'Profit Factor':<25} | {base['profit_factor']:<25} | {sniper['profit_factor']:<25}")
    print(f"{'Rata-rata Menang':<25} | ${base['avg_win']:<24} | ${sniper['avg_win']:<24}")
    print(f"{'Rata-rata Kalah':<25} | ${base['avg_loss']:<24} | ${sniper['avg_loss']:<24}")
    print(f"{'Max Drawdown':<25} | ${base['max_dd']:<24} | ${sniper['max_dd']:<24}")
    print(f"{'TOTAL NET PNL':<25} | ${base['net_pnl']:<24} | ${sniper['net_pnl']:<24}")
    print("="*85)
