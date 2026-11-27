import sys, os, warnings, joblib
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier

from test_top_down_macro_features import df_full, TOP_DOWN_76_FEATS, make_labels_path

train_df = df_full.iloc[:-5000].copy()
test_df  = df_full.iloc[-5000:].copy()

# Coba Uji Horizon 10 Bar (2.5 jam) dengan TP $6.50 / SL $6.50 (RRR 1:1) dan TP $8.50 / SL $6.50
y_tr = make_labels_path(train_df, tp_v=6.50, sl_v=6.50, horizon=10)
y_te = make_labels_path(test_df, tp_v=6.50, sl_v=6.50, horizon=10)

clf = LGBMClassifier(
    n_estimators=300, learning_rate=0.03, num_leaves=28, max_depth=6,
    min_child_samples=40, subsample=0.8, colsample_bytree=0.8,
    class_weight='balanced', random_state=42, verbose=-1,
    objective='multiclass', num_class=3
)
clf.fit(train_df[TOP_DOWN_76_FEATS].values, y_tr)
probs = clf.predict_proba(test_df[TOP_DOWN_76_FEATS].values)

c = test_df['close'].values; h = test_df['high'].values; l = test_df['low'].values
n = len(c); lot = 0.03; lot_mul = lot / 0.01; friction = 0.35 * lot_mul
hor = 10; tp_val = 6.50; sl_val = 6.50

print("="*105)
print(f"{'Threshold Conviction':<25} | {'Trades':<8} | {'Trades/Hr':<10} | {'Hari 100 Trd':<12} | {'WR (%)':<8} | {'PF':<6} | {'Net PnL (USD)':<14} | {'Profit/Hari':<12}")
print("="*105)

for th in [0.45, 0.48, 0.50, 0.52, 0.54, 0.56, 0.58, 0.60]:
    trades = []; i = 0
    while i < n - hor - 1:
        pb = probs[i][1]; ps = probs[i][2]; pn = probs[i][0]
        sig = None
        if pb >= th and pb > ps and pb > pn: sig = "BUY"
        elif ps >= th and ps > pb and ps > pn: sig = "SELL"
        
        if sig is None:
            i += 1
            continue
            
        p0 = c[i]; hit = None; held = 0
        for s in range(1, hor + 1):
            hi = h[i+s]; lo = l[i+s]; held = s
            if sig == "BUY":
                if lo <= (p0 - sl_val): hit = "LOSS"; break
                if hi >= (p0 + tp_val): hit = "WIN"; break
            else:
                if hi >= (p0 + sl_val): hit = "LOSS"; break
                if lo <= (p0 - tp_val): hit = "WIN"; break
                
        pnl_m = 0.0
        if hit == "WIN": pnl_m = tp_val
        elif hit == "LOSS": pnl_m = -sl_val
        else: pnl_m = (c[i+hor] - p0) if sig == "BUY" else (p0 - c[i+hor])
        
        pnl_usd = (pnl_m * lot_mul) - friction
        trades.append(pnl_usd)
        i += max(1, held)
        
    tdf = pd.Series(trades)
    n_t = len(tdf)
    if n_t < 10: continue
    wr = (len(tdf[tdf > 0]) / n_t) * 100
    tot_pnl = tdf.sum()
    gw = tdf[tdf > 0].sum(); gl = abs(tdf[tdf <= 0].sum())
    pf = gw / (gl + 1e-6)
    trades_per_day = n_t / 52.0
    days_to_100 = 100.0 / trades_per_day
    daily_profit = tot_pnl / 52.0
    
    print(f"Keyakinan >= {th*100:.0f}%{'':<10} | {n_t:<8} | {trades_per_day:<10.1f} | ~{days_to_100:<10.1f} hr | {wr:<8.1f} | {pf:<6.2f} | ${tot_pnl:<13.2f} | ${daily_profit:+.2f}/hari")

