"""
Mengeksplorasi optimasi murni pada Model 100% Bebas Leakage:
- Menguji apakah filtrasi zona struktural (SMC POI, Slanted Headroom, H1 Trend Align)
  dapat meningkatkan Win Rate dari 55.6% ke 65-70% pada data 100% BEBAS LEAKAGE.
- Murni Fixed TP $8.50 / SL $6.50 (NO BEP, NO TRAILING).
"""

import os, sys, warnings, numpy as np, pandas as pd
from lightgbm import LGBMClassifier
import joblib

warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')

sys.path.insert(0, os.path.join(os.path.abspath('.'), 'scratch'))

from audit_strict_zero_leakage_pure_tpsl import (
    df_clean, train_df, test_df, CLEAN_CAUSAL_FEATS, clf, probs_oos,
    close_t, high_t, low_t, n_t, TP_VAL, SL_VAL, FRICTION, MAX_HOLD
)

# Test berbagai kombinasi filter cerdas pada model clean
def simulate_filtered(thresh_pct=56.0, require_h1_align=True, require_headroom=True):
    act = -1; trades = []
    bal = 500.0; peak = 500.0; max_dd = 0.0
    
    h1_bull = test_df['Trend_H1_Bull'].values
    dist_res = test_df['Dist_Slanted_Resistance'].values * close_t
    dist_sup = test_df['Dist_Slanted_Support'].values * close_t
    slope_up = test_df['Slope_Upper_Channel'].values
    slope_lo = test_df['Slope_Lower_Channel'].values
    
    for i in range(n_t - MAX_HOLD):
        if i <= act: continue
        p = probs_oos[i]
        pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
        
        sig = None
        if pb >= thresh_pct and pb > ps and pb > pn:
            # Check H1 align
            if require_h1_align and h1_bull[i] != 1:
                continue
            # Check Headroom (jangan buy jika atap miring terlalu dekat < $7.50)
            if require_headroom and dist_res[i] < 7.50 and slope_up[i] < 0:
                continue
            sig = 'BUY'
        elif ps >= thresh_pct and ps > pb and ps > pn:
            if require_h1_align and h1_bull[i] == 1:
                continue
            if require_headroom and dist_sup[i] < 7.50 and slope_lo[i] > 0:
                continue
            sig = 'SELL'
            
        if sig is None: continue
        
        entry = close_t[i]; res = None; pnl = 0.0
        for s in range(1, MAX_HOLD + 1):
            ci = i + s
            if sig == 'BUY':
                if low_t[ci] <= entry - SL_VAL:
                    res = 'LOSS'; pnl = -SL_VAL - FRICTION; act = ci; break
                if high_t[ci] >= entry + TP_VAL:
                    res = 'WIN'; pnl = TP_VAL - FRICTION; act = ci; break
            else:
                if high_t[ci] >= entry + SL_VAL:
                    res = 'LOSS'; pnl = -SL_VAL - FRICTION; act = ci; break
                if low_t[ci] <= entry - TP_VAL:
                    res = 'WIN'; pnl = TP_VAL - FRICTION; act = ci; break
                    
        if res is None:
            cx = close_t[i + MAX_HOLD]
            raw = (cx - entry) if sig == 'BUY' else (entry - cx)
            pnl = raw - FRICTION
            res = 'WIN' if pnl > 0 else 'LOSS'
            act = i + MAX_HOLD
            
        bal += pnl
        if bal > peak: peak = bal
        dd = peak - bal
        if dd > max_dd: max_dd = dd
        trades.append((res, pnl))
        
    num_trades = len(trades)
    if num_trades == 0: return 0, 0, 0, 0.0, 0.0, 0.0, 0.0
    wins = [t for t in trades if t[0] == 'WIN']
    losses = [t for t in trades if t[0] == 'LOSS']
    w_cnt = len(wins); l_cnt = len(losses)
    wr = round(w_cnt / num_trades * 100, 1)
    loss_ratio = round(l_cnt / w_cnt, 2) if w_cnt > 0 else 99.0
    net_pnl = round(bal - 500.0, 2)
    gw = w_cnt * (TP_VAL - FRICTION)
    gl = l_cnt * (SL_VAL + FRICTION)
    pf = round(gw / gl, 2) if gl > 0 else 99.0
    return num_trades, w_cnt, l_cnt, wr, loss_ratio, net_pnl, pf, round(max_dd, 2)

print("="*120)
print("🔬 EKSPERIMEN PENINGKATAN KINERJA PADA MODEL 100% BEBAS LEAKAGE (OOS 5.000 CANDLE / 2.5 BULAN):")
print("="*120)
print(f"{'Konfigurasi':<45} | {'Trades':<7} | {'W / L':<10} | {'Win Rate':<10} | {'Loss/Win':<10} | {'Net PnL (USD)':<15} | {'PF':<6} | {'Max DD':<7}")
print("-" * 120)

configs = [
    ("1. Pure Model Clean (Thresh 54% - No Filter)", 54.0, False, False),
    ("2. Pure Model Clean (Thresh 58% - No Filter)", 58.0, False, False),
    ("3. Clean + H1 Trend Align (Thresh 54%)", 54.0, True, False),
    ("4. Clean + Headroom Atap Miring (Thresh 54%)", 54.0, False, True),
    ("5. Clean + H1 Trend Align + Headroom (Thresh 54%)", 54.0, True, True),
    ("6. Clean + H1 Trend Align + Headroom (Thresh 52%)", 52.0, True, True),
    ("7. Clean + H1 Trend Align + Headroom (Thresh 50%)", 50.0, True, True),
]

for lbl, th, h1, hr in configs:
    tot, w, l, wr, lr, pnl, pf, dd = simulate_filtered(th, h1, hr)
    hit = "🏆" if wr >= 60.0 else ""
    print(f"{lbl:<45} | {tot:<7} | {w:<4}/{l:<4} | {wr:>6.1f}%   | {lr:>6.2f}x    | +${pnl:>9.2f} USD   | {pf:>5.2f} | ${dd:>5.2f} {hit}")

print("="*120)
