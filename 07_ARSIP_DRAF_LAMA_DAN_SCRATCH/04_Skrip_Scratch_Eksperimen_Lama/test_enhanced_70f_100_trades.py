import sys, os, warnings, joblib
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier

from simulate_exact_100_trades import test_65, df_65, df_h1, df_h4, df_dxy, FEATURES_65

# Tambah 5 Fitur Intraday Bersih (Tanpa Leakage)
df = df_65.copy()

# 1. Cyclical Time of Day (Hour Sin & Cos)
hours = df.index.hour + df.index.minute / 60.0
df['Hour_Sin'] = np.sin(2 * np.pi * hours / 24.0)
df['Hour_Cos'] = np.cos(2 * np.pi * hours / 24.0)

# 2. Golden Hours Flag (London & NY Overlap 14:00 - 23:00 WIB / 07:00 - 16:00 UTC)
df['Is_Golden_Hours'] = ((df.index.hour >= 7) & (df.index.hour <= 16)).astype(int)

# 3. Buying vs Selling Pressure Ratio
lw = df['Lower_Wick_Ratio'] + 0.01; uw = df['Upper_Wick_Ratio'] + 0.01
df['Wick_Pressure_Ratio'] = lw / uw

# 4. BB Width Expansion Ratio (Volatilitas Sedang Mengembang)
bbw_med = df['BB_Bandwidth'].rolling(20, min_periods=1).median() + 1e-6
df['BB_Expansion_Ratio'] = df['BB_Bandwidth'] / bbw_med

ENHANCED_70_FEATS = FEATURES_65 + ['Hour_Sin', 'Hour_Cos', 'Is_Golden_Hours', 'Wick_Pressure_Ratio', 'BB_Expansion_Ratio']

train_df = df.iloc[:-5000].copy()
test_df  = df.iloc[-5000:].copy()

def make_y(dframe, tp_v=4.50, sl_v=6.50, hor=8):
    c = dframe['close'].values; h = dframe['high'].values; l = dframe['low'].values
    n = len(c); y = np.zeros(n, dtype=int)
    for i in range(n - hor):
        p0 = c[i]; b_tp = p0 + tp_v; b_sl = p0 - sl_v; s_tp = p0 - tp_v; s_sl = p0 + sl_v
        b_out = 0
        for s in range(1, hor + 1):
            if h[i+s] >= b_tp: b_out = 1; break
            elif l[i+s] <= b_sl: b_out = -1; break
        s_out = 0
        for s in range(1, hor + 1):
            if l[i+s] <= s_tp: s_out = 1; break
            elif h[i+s] >= s_sl: s_out = -1; break
        if b_out == 1 and s_out != 1: y[i] = 1
        elif s_out == 1 and b_out != 1: y[i] = 2
        else: y[i] = 0
    return y

y_tr = make_y(train_df)
y_te = make_y(test_df)

clf = LGBMClassifier(
    n_estimators=250, learning_rate=0.03, num_leaves=24, max_depth=6,
    min_child_samples=40, subsample=0.8, colsample_bytree=0.8,
    class_weight='balanced', random_state=42, verbose=-1,
    objective='multiclass', num_class=3
)
clf.fit(train_df[ENHANCED_70_FEATS].values, y_tr)
probs = clf.predict_proba(test_df[ENHANCED_70_FEATS].values)

# Uji 100 trade pertama pada 70 fitur enhanced
c = test_df['close'].values; h = test_df['high'].values; l = test_df['low'].values
n = len(c); trades = []; i = 0
lot = 0.03; lot_mul = lot / 0.01; friction = 0.35 * lot_mul
tp_val = 4.50; sl_val = 6.50; hor = 8

while i < n - hor - 1 and len(trades) < 100:
    pb = probs[i][1]; ps = probs[i][2]; pn = probs[i][0]
    sig = None
    if pb >= 0.44 and pb > ps and pb > pn: sig = "BUY"
    elif ps >= 0.44 and ps > pb and ps > pn: sig = "SELL"
    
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
wr = (len(tdf[tdf > 0]) / len(tdf)) * 100.0
gw = tdf[tdf > 0].sum(); gl = abs(tdf[tdf <= 0].sum())
pf = gw / (gl + 1e-6)
tot_pnl = tdf.sum()

print("="*80)
print(f"HASIL MODEL ENHANCED 70F (Lot 0.03 | Modal $500.00):")
print(f"Total Trade        : {len(tdf)} Transaksi")
print(f"Win Rate           : {wr:.1f}%")
print(f"Profit Factor      : {pf:.2f}")
print(f"Gross Win          : +${gw:.2f}")
print(f"Gross Loss         : -${gl:.2f}")
print(f"NET PROFIT 100 TRD : ${tot_pnl:+.2f} USD (ROI: +{(tot_pnl/500)*100:.1f}%)")
print("="*80)
