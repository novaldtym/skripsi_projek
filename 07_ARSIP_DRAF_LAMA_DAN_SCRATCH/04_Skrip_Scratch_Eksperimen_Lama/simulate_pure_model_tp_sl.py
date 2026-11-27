import sys, os, time
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.append(BASE_DIR)
sys.path.append(os.path.join(BASE_DIR, "scratch"))

from audit_investigasi_lengkap_pro54_vs_skripsi65 import df, df_test, FEATS_65
from test_pro_pattern_augmented import df_augmented, df_test_augmented
from test_trader_zonal_triple_barrier import compute_3class_triple_barrier

train_df = df_augmented.iloc[:-5000].copy()
test_df  = df_test_augmented.copy()

print("="*105)
print("🔬 SIMULASI PURE MODEL (TANPA GUARD APAPUN): TARGET PROFIT $2.00 vs $3.00 vs $4.50 vs $8.50 (SL $6.50)")
print("="*105)

tp_options = [2.00, 2.50, 3.00, 3.50, 4.00, 5.00, 6.50, 8.50]

print(f"{'Target TP':<12} | {'Win Rate':<10} | {'Total Trades':<14} | {'WIN':<6} | {'LOSS':<6} | {'Profit Factor':<14} | {'Net PnL (USD)':<15}")
print("-" * 95)

for tp in tp_options:
    # Latih model Triple-Barrier 3-Class murni pada target TP ini dengan SL tetap $6.50 (memberi nafas XAUUSD)
    train_targets = compute_3class_triple_barrier(train_df, horizon=5, tp_val=tp, sl_val=6.50)
    test_targets  = compute_3class_triple_barrier(test_df, horizon=5, tp_val=tp, sl_val=6.50)
    
    # Train LGBM murni
    clf = LGBMClassifier(
        n_estimators=300, learning_rate=0.03, num_leaves=31,
        subsample=0.8, colsample_bytree=0.8,
        class_weight='balanced', random_state=42, verbose=-1,
        objective='multiclass', num_class=3
    )
    clf.fit(train_df[FEATS_65].values, train_targets)
    
    probs = clf.predict_proba(test_df[FEATS_65].values)
    
    # Evaluasi eksekusi murni: prob >= 42% dan mendominasi
    wins = 0
    losses = 0
    net_pnl = 0.0
    spread = 0.15
    
    closes = test_df['close'].values
    highs = test_df['high'].values
    lows = test_df['low'].values
    n = len(test_df)
    
    i = 0
    while i < n - 6:
        p_noise = probs[i][0]
        p_buy   = probs[i][1]
        p_sell  = probs[i][2]
        
        sig = None
        if p_buy >= 0.42 and p_buy > p_sell and p_buy > p_noise:
            sig = "BUY"
        elif p_sell >= 0.42 and p_sell > p_buy and p_sell > p_noise:
            sig = "SELL"
            
        if sig is not None:
            p0 = closes[i]
            outcome = None
            bars_held = 0
            for step in range(1, 6):
                h = highs[i + step]
                l = lows[i + step]
                bars_held = step
                if sig == "BUY":
                    if l <= (p0 - 6.50): outcome = "LOSS"; break
                    if h >= (p0 + tp):   outcome = "WIN"; break
                else:
                    if h >= (p0 + 6.50): outcome = "LOSS"; break
                    if l <= (p0 - tp):   outcome = "WIN"; break
            
            if outcome == "WIN":
                wins += 1
                net_pnl += (tp - spread)
            elif outcome == "LOSS":
                losses += 1
                net_pnl -= (6.50 + spread)
            else:
                # Timeout candle 5
                diff = (closes[i+5] - p0 - spread) if sig == "BUY" else (p0 - closes[i+5] - spread)
                if diff > 0: wins += 1; net_pnl += diff
                else: losses += 1; net_pnl += diff
                
            i += max(1, bars_held)
        else:
            i += 1
            
    tot = wins + losses
    wr = (wins / tot * 100) if tot > 0 else 0
    gw = wins * tp
    gl = losses * 6.50
    pf = gw / gl if gl > 0 else 0
    print(f"+${tp:<10.2f} | {wr:<9.1f}% | {tot:<14} | {wins:<6} | {losses:<6} | {pf:<13.2f} | ${net_pnl:<14.2f}")

