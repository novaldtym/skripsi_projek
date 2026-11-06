import MetaTrader5 as mt5
import pandas as pd
import numpy as np
from lightgbm import LGBMClassifier

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
mt5.initialize(path=MT5_PATH)

symbol = "XAUUSD"
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 20000)
rates_h1 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 6000)
rates_h4 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 2000)
rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 20000)
mt5.shutdown()

import sys
sys.path.append(r"d:\SKRIPSI INFORMATIKA")
from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65

df_m = pd.DataFrame(rates_m15); df_m["time"] = pd.to_datetime(df_m["time"], unit="s"); df_m.set_index("time", inplace=True)
df_1 = pd.DataFrame(rates_h1); df_1["time"] = pd.to_datetime(df_1["time"], unit="s"); df_1.set_index("time", inplace=True)
df_4 = pd.DataFrame(rates_h4); df_4["time"] = pd.to_datetime(df_4["time"], unit="s"); df_4.set_index("time", inplace=True)
df_x = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_x is not None: df_x["time"] = pd.to_datetime(df_x["time"], unit="s"); df_x.set_index("time", inplace=True)

df_feats = extract_65_features(df_m, df_1, df_4, df_x)
# Eliminate raw dollar nominal Swing_High_20 and replace with stationary percentage
df_feats["Swing_High_Ratio"] = (df_feats["Swing_High_20"] - df_feats["close"]) / df_feats["close"]
feats_clean = [f if f != "Swing_High_20" else "Swing_High_Ratio" for f in FEATURES_65]

c = df_feats["close"].values; h = df_feats["high"].values; l = df_feats["low"].values
n = len(c)
tb_label = np.full(n, np.nan)

# Triple Barrier with academic 5-bar (75-minute) cut-off
for i in range(n - 5):
    p0 = c[i]
    tp = p0 + 8.50
    sl = p0 - 6.50
    target = 0
    for step in range(1, 6):
        if h[i + step] >= tp: target = 1; break
        elif l[i + step] <= sl: target = 0; break
    else:
        target = 1 if c[i + 5] > p0 else 0
    tb_label[i] = target

df_feats["Target_TB"] = tb_label
df_clean = df_feats.dropna(subset=feats_clean + ["Target_TB"]).copy()

# Test on last 5000 candles OOS
split = len(df_clean) - 5000
train_set = df_clean.iloc[:split]
test_set = df_clean.iloc[split:]

clf = LGBMClassifier(
    n_estimators=450, learning_rate=0.02, max_depth=5, num_leaves=24,
    min_child_samples=35, subsample=0.8, colsample_bytree=0.8,
    reg_alpha=0.3, reg_lambda=1.5, class_weight="balanced",
    random_state=42, verbose=-1
).fit(train_set[feats_clean], train_set["Target_TB"])

probs = clf.predict_proba(test_set[feats_clean])

closes = test_set["close"].values
highs = test_set["high"].values
lows = test_set["low"].values
n_test = len(closes)

trades = []; equity = 500.0; peak = 500.0; max_dd = 0.0
active_until = -1
buys = 0; sells = 0

for i in range(n_test - 5):
    if i <= active_until: continue
    p_up = probs[i, 1]
    p_dn = probs[i, 0]
    
    if p_up >= 0.60:
        sig = "BUY"; conf = p_up
    elif p_dn >= 0.60:
        sig = "SELL"; conf = p_dn
    else:
        continue
        
    entry_p = closes[i]
    is_buy = (sig == "BUY")
    if is_buy: buys += 1
    else: sells += 1
    
    tp_dist = 11.0 if conf >= 0.65 else 8.50
    sl_dist = 6.50
    tp_p = entry_p + tp_dist if is_buy else entry_p - tp_dist
    sl_p = entry_p - sl_dist if is_buy else entry_p + sl_dist
    
    pnl = 0.0
    exit_step = 5
    for step in range(1, 6):
        h_bar = highs[i + step]; l_bar = lows[i + step]; c_bar = closes[i + step]
        if is_buy:
            if l_bar <= sl_p: pnl = -sl_dist; exit_step = step; break
            elif h_bar >= tp_p: pnl = tp_dist; exit_step = step; break
        else:
            if h_bar >= sl_p: pnl = -sl_dist; exit_step = step; break
            elif l_bar <= tp_p: pnl = tp_dist; exit_step = step; break
    else:
        pnl = (closes[i+5] - entry_p) if is_buy else (entry_p - closes[i+5])
        
    net_pnl = pnl - 0.35
    trades.append(net_pnl)
    equity += net_pnl
    if equity > peak: peak = equity
    dd = peak - equity
    if dd > max_dd: max_dd = dd
    active_until = i + exit_step

trades = np.array(trades)
n_tr = len(trades)
n_win = (trades > 0).sum()
wr = (n_win / n_tr) * 100 if n_tr > 0 else 0
gp = trades[trades > 0].sum()
gl = abs(trades[trades < 0].sum())
pf = gp / gl if gl > 0 else 99.0
net_profit = trades.sum()

print("RESULTS PURE AI 100% (NO EXTERNAL RULES):")
print(f"Total Trades: {n_tr}")
print(f"BUY Trades: {buys} ({buys/n_tr*100:.1f}%) | SELL Trades: {sells} ({sells/n_tr*100:.1f}%)")
print(f"Win Rate: {wr:.2f}%")
print(f"Net PnL (USD): +${net_profit:.2f}")
print(f"Profit Factor: {pf:.2f}")
print(f"Max Drawdown (USD): -${max_dd:.2f} ({max_dd/500*100:.1f}%)")
