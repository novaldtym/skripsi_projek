import sys, os, warnings, joblib
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
import MetaTrader5 as mt5

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.append(BASE_DIR)
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"

if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("Gagal MT5")
        sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 20000)
rates_h1 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 6000)
rates_h4 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 2000)
try: rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 20000)
except Exception: rates_dxy = None
mt5.shutdown()

df = pd.DataFrame(rates_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_h1 = pd.DataFrame(rates_h1); df_h1['time'] = pd.to_datetime(df_h1['time'], unit='s'); df_h1.set_index('time', inplace=True)
df_h4 = pd.DataFrame(rates_h4); df_h4['time'] = pd.to_datetime(df_h4['time'], unit='s'); df_h4.set_index('time', inplace=True)
df_dxy = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_dxy is not None: df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

from Eksekusi_Otomatis_Trading_Bot_M15_PRO import extract_77_features, FEATURES_89

print("⚙️ Ekstraksi 89 Fitur Causal PRO...")
df_89 = extract_77_features(df, df_h1, df_h4, df_dxy)

train_df = df_89.iloc[:-5000].copy()
test_df  = df_89.iloc[-5000:].copy()

def compute_3class(dframe, horizon=8, tp_val=4.50, sl_val=4.50):
    closes = dframe['close'].values; highs = dframe['high'].values; lows = dframe['low'].values
    n = len(closes)
    y = np.zeros(n, dtype=int)
    for i in range(n - horizon):
        p0 = closes[i]
        buy_tp = p0 + tp_val; buy_sl = p0 - sl_val
        sell_tp = p0 - tp_val; sell_sl = p0 + sl_val
        buy_out = 0
        for s in range(1, horizon + 1):
            if highs[i+s] >= buy_tp: buy_out = 1; break
            elif lows[i+s] <= buy_sl: buy_out = -1; break
        sell_out = 0
        for s in range(1, horizon + 1):
            if lows[i+s] <= sell_tp: sell_out = 1; break
            elif highs[i+s] >= sell_sl: sell_out = -1; break
        if buy_out == 1 and sell_out != 1: y[i] = 1
        elif sell_out == 1 and buy_out != 1: y[i] = 2
        else: y[i] = 0
    return y

configs = [
    # tp, sl, hor, thresh, lot, name
    (4.50, 4.50, 8, 0.45, 0.02, "PRO 89F RRR 1:1 ($4.50 / $4.50) Lot 0.02"),
    (4.50, 4.50, 8, 0.45, 0.03, "PRO 89F RRR 1:1 ($4.50 / $4.50) Lot 0.03"),
    (4.50, 5.00, 8, 0.45, 0.02, "PRO 89F TP $4.50 / SL $5.00 Lot 0.02"),
    (5.00, 5.00, 8, 0.45, 0.02, "PRO 89F RRR 1:1 ($5.00 / $5.00) Lot 0.02"),
    (4.00, 4.00, 6, 0.45, 0.02, "PRO 89F Scalp ($4.00 / $4.00) Lot 0.02"),
]

print("="*115)
print(f"{'Konfigurasi':<40} | {'Trades/Hr':<10} | {'Hari ke 100':<12} | {'WR (%)':<8} | {'PF':<6} | {'PnL 100 Trd':<12} | {'ROI 100 Trd':<10}")
print("="*115)

for tp_v, sl_v, hor, thresh, lot, name in configs:
    y_tr = compute_3class(train_df, horizon=hor, tp_val=tp_v, sl_val=sl_v)
    y_te = compute_3class(test_df, horizon=hor, tp_val=tp_v, sl_val=sl_v)
    
    clf = LGBMClassifier(
        n_estimators=300, learning_rate=0.03, num_leaves=24, max_depth=6,
        min_child_samples=40, subsample=0.8, colsample_bytree=0.8,
        class_weight='balanced', random_state=42, verbose=-1,
        objective='multiclass', num_class=3
    )
    clf.fit(train_df[FEATURES_89].values, y_tr)
    probs = clf.predict_proba(test_df[FEATURES_89].values)
    
    closes = test_df['close'].values; highs = test_df['high'].values; lows = test_df['low'].values
    n = len(closes)
    trades = []; i = 0
    lot_multiplier = lot / 0.01
    friction_usd = 0.35 * lot_multiplier
    
    while i < n - hor - 1:
        pb = probs[i][1]; ps = probs[i][2]; pn = probs[i][0]
        sig = None
        if pb >= thresh and pb > ps and pb > pn: sig = "BUY"
        elif ps >= thresh and ps > pb and ps > pn: sig = "SELL"
        
        if sig is None:
            i += 1
            continue
            
        p0 = closes[i]; hit = None; held = 0
        for s in range(1, hor + 1):
            h = highs[i+s]; l = lows[i+s]; held = s
            if sig == "BUY":
                if l <= (p0 - sl_v): hit = "LOSS"; break
                if h >= (p0 + tp_v): hit = "WIN"; break
            else:
                if h >= (p0 + sl_v): hit = "LOSS"; break
                if l <= (p0 - tp_v): hit = "WIN"; break
                
        pnl_move = 0.0
        if hit == "WIN": pnl_move = tp_v
        elif hit == "LOSS": pnl_move = -sl_v
        else:
            diff = (closes[i+hor] - p0) if sig == "BUY" else (p0 - closes[i+hor])
            pnl_move = diff
            
        pnl_usd = (pnl_move * lot_multiplier) - friction_usd
        trades.append(pnl_usd)
        i += max(1, held)
        
    tdf = pd.Series(trades)
    n_t = len(tdf)
    if n_t < 10: continue
    
    wr = (len(tdf[tdf > 0]) / n_t) * 100.0
    gw = tdf[tdf > 0].sum(); gl = abs(tdf[tdf <= 0].sum())
    pf = gw / (gl + 1e-6)
    
    trades_per_day = n_t / 52.0
    days_to_100 = 100.0 / trades_per_day
    
    first_100 = tdf.iloc[:100]
    pnl_100 = first_100.sum() if len(first_100) >= 100 else (tdf.sum() / n_t) * 100
    roi_100 = (pnl_100 / 500.0) * 100.0
    
    print(f"{name:<40} | {trades_per_day:<10.1f} | ~{days_to_100:<10.1f} | {wr:<8.1f} | {pf:<6.2f} | ${pnl_100:<10.2f} | +{roi_100:<8.1f}%")

