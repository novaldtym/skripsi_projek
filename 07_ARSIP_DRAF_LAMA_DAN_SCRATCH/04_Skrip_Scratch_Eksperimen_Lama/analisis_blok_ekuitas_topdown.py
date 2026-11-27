import sys, os, warnings, joblib
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import numpy as np
import pandas as pd

from test_top_down_macro_features import df_full, TOP_DOWN_76_FEATS, make_labels_path
from lightgbm import LGBMClassifier

train_df = df_full.iloc[:-5000].copy()
test_df  = df_full.iloc[-5000:].copy()

y_tr = make_labels_path(train_df, tp_v=6.50, sl_v=6.50, horizon=8)
clf = LGBMClassifier(n_estimators=300, learning_rate=0.03, num_leaves=28, max_depth=6, min_child_samples=40, subsample=0.8, colsample_bytree=0.8, class_weight='balanced', random_state=42, verbose=-1, objective='multiclass', num_class=3)
clf.fit(train_df[TOP_DOWN_76_FEATS].values, y_tr)
probs = clf.predict_proba(test_df[TOP_DOWN_76_FEATS].values)

c = test_df['close'].values; h = test_df['high'].values; l = test_df['low'].values
times = test_df.index
n = len(c)
lot = 0.01; lot_mul = lot / 0.01; fric_usd = 0.35 * lot_mul
tp_val = 6.50; sl_val = 6.50; horizon = 8; thresh = 0.52

trades = []; i = 0
while i < n - horizon - 1:
    pn = probs[i][0]; pb = probs[i][1]; ps = probs[i][2]
    sig = None
    if pb >= thresh and pb > ps and pb > pn: sig = "BUY"
    elif ps >= thresh and ps > pb and ps > pn: sig = "SELL"
    if sig is None:
        i += 1; continue
        
    p0 = c[i]; held = 0; hit = None
    cur_sl = (p0 - sl_val) if sig == "BUY" else (p0 + sl_val)
    cur_tp = (p0 + tp_val) if sig == "BUY" else (p0 - tp_val)
    t1 = False; t2 = False; pnl_m = 0.0
    for s in range(1, horizon + 1):
        hi = h[i+s]; lo = l[i+s]; held = s
        if sig == "BUY":
            fl = hi - p0
            if fl >= 4.50 and not t2: cur_sl = max(cur_sl, p0 + 2.50); t2 = True
            elif fl >= 2.50 and not t1 and not t2: cur_sl = max(cur_sl, p0 + 0.30); t1 = True
            if hi >= cur_tp: pnl_m = tp_val; hit = "TP"; break
            elif lo <= cur_sl: pnl_m = cur_sl - p0; hit = "SL"; break
        else:
            fl = p0 - lo
            if fl >= 4.50 and not t2: cur_sl = min(cur_sl, p0 - 2.50); t2 = True
            elif fl >= 2.50 and not t1 and not t2: cur_sl = min(cur_sl, p0 - 0.30); t1 = True
            if lo <= cur_tp: pnl_m = tp_val; hit = "TP"; break
            elif hi >= cur_sl: pnl_m = p0 - cur_sl; hit = "SL"; break
    else:
        pnl_m = (c[i+horizon] - p0) if sig == "BUY" else (p0 - c[i+horizon])
        
    trades.append({'time': times[i], 'pnl': (pnl_m * lot_mul) - fric_usd})
    i += max(1, held)

tdf = pd.DataFrame(trades)
tdf['cum_pnl'] = tdf['pnl'].cumsum()

print("="*90)
print("ANALISIS TAHAP-DEMI-TAHAP MODEL TOP-DOWN MACRO (LOT 0.01):")
print("="*90)
print(f"Total Transaksi: {len(tdf)} Trade dalam 52 Hari Bursa")
print(f"Blok 1 (Trade   1 - 100) : Net PnL = ${tdf.iloc[:100]['pnl'].sum():+.2f} USD | Akumulasi = ${tdf.iloc[99]['cum_pnl']:+.2f} USD")
if len(tdf) >= 200:
    print(f"Blok 2 (Trade 101 - 200) : Net PnL = ${tdf.iloc[100:200]['pnl'].sum():+.2f} USD | Akumulasi = ${tdf.iloc[199]['cum_pnl']:+.2f} USD")
if len(tdf) >= 300:
    print(f"Blok 3 (Trade 201 - 300) : Net PnL = ${tdf.iloc[200:300]['pnl'].sum():+.2f} USD | Akumulasi = ${tdf.iloc[299]['cum_pnl']:+.2f} USD")
if len(tdf) >= 400:
    print(f"Blok 4 (Trade 301 - 400) : Net PnL = ${tdf.iloc[300:400]['pnl'].sum():+.2f} USD | Akumulasi = ${tdf.iloc[399]['cum_pnl']:+.2f} USD")
if len(tdf) >= 500:
    print(f"Blok 5 (Trade 401 - 500) : Net PnL = ${tdf.iloc[400:500]['pnl'].sum():+.2f} USD | Akumulasi = ${tdf.iloc[499]['cum_pnl']:+.2f} USD")
sisa = tdf.iloc[500:]
if len(sisa) > 0:
    print(f"Blok Sisa (Trade 501 - {len(tdf)}) : Net PnL = ${sisa['pnl'].sum():+.2f} USD | Akumulasi Akhir = ${tdf.iloc[-1]['cum_pnl']:+.2f} USD")

print(f"\nTotal Net PnL Akhir (52 Hari): ${tdf.iloc[-1]['cum_pnl']:+.2f} USD!")
