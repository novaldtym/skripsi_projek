import sys, os, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.append(BASE_DIR)

from train_and_validate_pure_zero_leakage_system import train_65, test_65, FEATURES_65, compute_3class

print("="*105)
print("🎯 PENGUJIAN KHUSUS TARGET $2.50 DAN $3.00 PADA MODEL SKRIPSI BERSIH (ZERO-LEAKAGE):")
print("="*105)

for tp_v in [2.00, 2.50, 3.00, 3.50]:
    sl_v = 6.50
    hor = 5
    y_tr = compute_3class(train_65, horizon=hor, tp_val=tp_v, sl_val=sl_v)
    y_te = compute_3class(test_65, horizon=hor, tp_val=tp_v, sl_val=sl_v)
    
    clf = LGBMClassifier(
        n_estimators=200, learning_rate=0.03, num_leaves=20, max_depth=6,
        min_child_samples=50, subsample=0.8, colsample_bytree=0.8,
        class_weight='balanced', random_state=42, verbose=-1,
        objective='multiclass', num_class=3
    )
    clf.fit(train_65[FEATURES_65].values, y_tr)
    
    probs = clf.predict_proba(test_65[FEATURES_65].values)
    closes = test_65['close'].values; highs = test_65['high'].values; lows = test_65['low'].values
    n = len(test_65)
    
    wins = 0; losses = 0; pnl = 0.0; spread_slip = 0.35
    i = 0
    while i < n - hor - 1:
        p_noise = probs[i][0]; p_buy = probs[i][1]; p_sell = probs[i][2]
        sig = None
        if p_buy >= 0.45 and p_buy > p_sell and p_buy > p_noise: sig = "BUY"
        elif p_sell >= 0.45 and p_sell > p_buy and p_sell > p_noise: sig = "SELL"
        
        if sig:
            p0 = closes[i]; hit = None; held = 0
            for s in range(1, hor + 1):
                h = highs[i+s]; l = lows[i+s]; held = s
                if sig == "BUY":
                    if l <= (p0 - sl_v): hit = "LOSS"; break
                    if h >= (p0 + tp_v): hit = "WIN"; break
                else:
                    if h >= (p0 + sl_v): hit = "LOSS"; break
                    if l <= (p0 - tp_v): hit = "WIN"; break
            
            if hit == "WIN": wins += 1; pnl += (tp_v - spread_slip)
            elif hit == "LOSS": losses += 1; pnl -= (sl_v + spread_slip)
            else:
                diff = (closes[i+hor] - p0 - spread_slip) if sig == "BUY" else (p0 - closes[i+hor] - spread_slip)
                if diff > 0: wins += 1; pnl += diff
                else: losses += 1; pnl += diff
            i += max(1, held)
        else:
            i += 1
            
    tot = wins + losses
    wr = (wins / tot * 100) if tot > 0 else 0
    gw = wins * tp_v; gl = losses * sl_v
    pf = gw / gl if gl > 0 else 0
    print(f"TP ${tp_v:<5.2f} / SL ${sl_v:.2f} | Win Rate: {wr:<5.1f}% | Total: {tot:<4} (W: {wins}, L: {losses}) | PF: {pf:<5.2f} | PnL: ${pnl:+.2f} USD")
