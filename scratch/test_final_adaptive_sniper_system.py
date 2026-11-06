"""
UJI ROBUSTNESS & VALIDASI AKHIR:
ADAPTIVE STRUCTURAL SNIPER VS BASELINE KAKU
Diuji pada 3 Generasi Pasar Sintetis XAUUSD Independen (Seed 101, 202, 303 = Total 9.000 Candle M15 / ~3 Bulan Bursa)
Menguji:
1. Baseline Kaku (Fixed TP $8.50, Fixed SL $6.50, Tanpa Cek Headroom)
2. Sistem Adaptive Sniper (Dynamic SL $3.00-$6.50, Dynamic TP Headroom-Aware, Stepped Lock pada +$6.50)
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

def run_adaptive_sniper_simulation(df_m15, signals_df, mode='adaptive', conf_thresh=0.58):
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
    opens = df_m15['open'].values
    sw_highs = df_m15['Swing_High_20'].values
    sw_lows = df_m15['Swing_Low_20'].values
    atr14 = df_m15['ATR_14'].values
    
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
                
                # Stepped Lock: HANYA jika sudah cuan >= $6.50 (75% menuju TP), kunci SL ke +$2.50!
                # Tidak membatasi ruang gerak di awal (bebas bernapas di bawah $6.50)
                if mode == 'adaptive' and floating_gain >= 6.50 and not locked_profit:
                    cur_sl = max(cur_sl, entry_p + 2.50)
                    locked_profit = True
                    
                hit_tp = c_high >= tp_p
                hit_sl = c_low <= cur_sl
                
                if hit_tp:
                    pnl = tp_p - entry_p
                    trades.append({'type': 'BUY', 'profit': round(pnl, 2), 'result': 'WIN', 'bars': i - entry_idx})
                    in_pos = False
                elif hit_sl:
                    pnl = cur_sl - entry_p
                    res = 'WIN' if pnl > 0.25 else 'LOSS'
                    trades.append({'type': 'BUY', 'profit': round(pnl, 2), 'result': res, 'bars': i - entry_idx})
                    in_pos = False
                elif (i - entry_idx) >= 16:
                    pnl = closes[i] - entry_p
                    res = 'WIN' if pnl > 0.25 else ('BEP' if pnl >= 0 else 'LOSS')
                    trades.append({'type': 'BUY', 'profit': round(pnl, 2), 'result': res, 'bars': i - entry_idx})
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
                    trades.append({'type': 'SELL', 'profit': round(pnl, 2), 'result': 'WIN', 'bars': i - entry_idx})
                    in_pos = False
                elif hit_sl:
                    pnl = entry_p - cur_sl
                    res = 'WIN' if pnl > 0.25 else 'LOSS'
                    trades.append({'type': 'SELL', 'profit': round(pnl, 2), 'result': res, 'bars': i - entry_idx})
                    in_pos = False
                elif (i - entry_idx) >= 16:
                    pnl = entry_p - closes[i]
                    res = 'WIN' if pnl > 0.25 else ('BEP' if pnl >= 0 else 'LOSS')
                    trades.append({'type': 'SELL', 'profit': round(pnl, 2), 'result': res, 'bars': i - entry_idx})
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
                    
                    # Tolak jika ruang ke resisten terlalu sempit (< $6.00)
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
        return {'total_trades': 0, 'wins': 0, 'losses': 0, 'net_pnl': 0.0, 'win_rate': 0.0, 'pf': 0.0, 'max_dd': 0.0, 'skipped': skipped_count}
        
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
        'skipped': skipped_count
    }

def main():
    print("=" * 100)
    print("🚀 EXPERIMENT AUDIT: ADAPTIVE STRUCTURAL SNIPER VS FIXED RIGID TP/SL")
    print("   Pengujian Robustness Lintas 3 Pasar Sintetis XAUUSD ($4000 Regime - 9.000 Candle)")
    print("=" * 100)
    
    model = joblib.load("model_m15_canonical_65.pkl")
    
    seeds = [101, 202, 303]
    fixed_runs = []
    adaptive_runs = []
    
    for s in seeds:
        print(f"\n🔄 Mensimulasikan Pasar Sintetis [Seed {s}] (3.000 Candle)...")
        df_m15, df_h1, df_h4, df_d1, df_dxy = generate_synthetic_xauusd_market(3000, 4015.0, seed=s)
        df_feats = extract_canonical_65_features(df_m15, df_h1, df_h4, df_dxy, df_d1)
        df_m15['Swing_High_20'] = df_feats['Swing_High_20']
        df_m15['Swing_Low_20']  = df_feats['Swing_Low_20']
        df_m15['ATR_14']        = df_feats['ATR_14']
        
        X = df_feats[CANONICAL_65].fillna(0).values
        probs = model.predict_proba(X)
        signals_df = pd.DataFrame({
            'prob_noise': probs[:, 0],
            'prob_buy': probs[:, 1],
            'prob_sell': probs[:, 2]
        })
        
        res_fix = run_adaptive_sniper_simulation(df_m15, signals_df, mode='fixed', conf_thresh=0.58)
        res_ada = run_adaptive_sniper_simulation(df_m15, signals_df, mode='adaptive', conf_thresh=0.58)
        
        fixed_runs.append(res_fix)
        adaptive_runs.append(res_ada)
        
        print(f"  Fixed    -> Trades: {res_fix['total_trades']:<4} | WR: {res_fix['win_rate']:>5.1f}% | PF: {res_fix['profit_factor']:>4.2f} | MaxDD: ${res_fix['max_dd']:>5.2f} | Net PnL: +${res_fix['net_pnl']}")
        print(f"  Adaptive -> Trades: {res_ada['total_trades']:<4} | WR: {res_ada['win_rate']:>5.1f}% | PF: {res_ada['profit_factor']:>4.2f} | MaxDD: ${res_ada['max_dd']:>5.2f} | Net PnL: +${res_ada['net_pnl']} (Lewati {res_ada['skipped']} Jebakan)")
        
    print("\n" + "=" * 100)
    print("📊 REKAP RATA-RATA DARI KETIGA PASAR SINTETIS (9.000 CANDLE):")
    print("=" * 100)
    avg_fix_pnl = np.mean([r['net_pnl'] for r in fixed_runs])
    avg_ada_pnl = np.mean([r['net_pnl'] for r in adaptive_runs])
    avg_fix_dd = np.mean([r['max_dd'] for r in fixed_runs])
    avg_ada_dd = np.mean([r['max_dd'] for r in adaptive_runs])
    avg_fix_pf = np.mean([r['profit_factor'] for r in fixed_runs])
    avg_ada_pf = np.mean([r['profit_factor'] for r in adaptive_runs])
    avg_fix_wr = np.mean([r['win_rate'] for r in fixed_runs])
    avg_ada_wr = np.mean([r['win_rate'] for r in adaptive_runs])
    
    print(f"{'METRIK RATA-RATA':<30} | {'FIXED RIGID (BASELINE)':<30} | {'ADAPTIVE STRUCTURAL SNIPER':<30}")
    print("-" * 100)
    print(f"{'Win Rate (%)':<30} | {avg_fix_wr:>28.1f}% | {avg_ada_wr:>28.1f}%")
    print(f"{'Profit Factor':<30} | {avg_fix_pf:>29.2f} | {avg_ada_pf:>29.2f}")
    print(f"{'Max Drawdown ($ USD)':<30} | ${avg_fix_dd:>28.2f} | ${avg_ada_dd:>28.2f}")
    print(f"{'Rerata Net PnL ($ USD)':<30} | +${avg_fix_pnl:>27.2f} | +${avg_ada_pnl:>27.2f}")
    print("=" * 100)

if __name__ == '__main__':
    main()
