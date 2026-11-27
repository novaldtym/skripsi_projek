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
print("📥 Mengambil Data Multi-Timeframe M15 (20.000), H1 (6.000), H4 (2.000), D1 (500)...")
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 20000)
rates_h1 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 6000)
rates_h4 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 2000)
rates_d1 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_D1, 0, 500)
try: rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 20000)
except Exception: rates_dxy = None
mt5.shutdown()

df = pd.DataFrame(rates_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_h1 = pd.DataFrame(rates_h1); df_h1['time'] = pd.to_datetime(df_h1['time'], unit='s'); df_h1.set_index('time', inplace=True)
df_h4 = pd.DataFrame(rates_h4); df_h4['time'] = pd.to_datetime(df_h4['time'], unit='s'); df_h4.set_index('time', inplace=True)
df_d1 = pd.DataFrame(rates_d1); df_d1['time'] = pd.to_datetime(df_d1['time'], unit='s'); df_d1.set_index('time', inplace=True)
df_dxy = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_dxy is not None: df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65

print("⚙️ Ekstraksi 65 Fitur Kanonikal Causal...")
df_65 = extract_65_features(df, df_h1, df_h4, df_dxy)

# ==============================================================================
# INVESTIGASI 1: 2-CLASS BINARY ASLI SKRIPSI vs 3-CLASS
# ==============================================================================
train_df = df_65.iloc[:-5000].copy()
test_df  = df_65.iloc[-5000:].copy()

# Target Asli Skripsi: Biner 2-Class T+5
# y = 1 jika close(t+5) > close(t), 0 jika turun
y_binary_train = (train_df['close'].shift(-5) > train_df['close']).astype(int).values
y_binary_test  = (test_df['close'].shift(-5) > test_df['close']).astype(int).values

print("🧠 Melatih Model 2-Class Binary Kanonikal Skripsi...")
clf_2c = LGBMClassifier(
    n_estimators=400, learning_rate=0.02, num_leaves=31,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
    class_weight='balanced', random_state=42, verbose=-1
)
clf_2c.fit(train_df[FEATURES_65].values, y_binary_train)
probs_2c = clf_2c.predict_proba(test_df[FEATURES_65].values)

# Evaluasi Berbagai Ambang Batas Keyakinan (Threshold) pada 2-Class
# Di 2-Class: probs[:, 1] adalah probabilitas Naik, probs[:, 0] adalah Turun
closes = test_df['close'].values; highs = test_df['high'].values; lows = test_df['low'].values
n = len(closes)

def evaluate_2class_strategy(probs, conf_threshold=0.55, tp_val=8.50, sl_val=6.50, max_bars=5, lot=0.02):
    p_up = probs[:, 1]
    p_down = probs[:, 0]
    
    trades = []; i = 0
    lot_mul = lot / 0.01
    friction = 0.35 * lot_mul
    
    while i < n - max_bars - 1:
        pu = p_up[i]; pd_ = p_down[i]
        sig = None
        if pu >= conf_threshold and pu > pd_: sig = "BUY"
        elif pd_ >= conf_threshold and pd_ > pu: sig = "SELL"
        
        if sig is None:
            i += 1
            continue
            
        p0 = closes[i]; hit = None; held = 0
        # Multi-tier Trailing Stop Asli Skripsi
        # Jika floating profit mencapai +$2.50, SL digeser ke BEP +$0.20
        # Jika floating profit mencapai +$5.50, SL dikunci ke +$3.50
        cur_sl = (p0 - sl_val) if sig == "BUY" else (p0 + sl_val)
        target_tp = (p0 + tp_val) if sig == "BUY" else (p0 - tp_val)
        t1 = False; t2 = False
        pnl_move = 0.0
        
        for s in range(1, max_bars + 1):
            h = highs[i+s]; l = lows[i+s]; held = s
            if sig == "BUY":
                fl = h - p0
                if fl >= 5.50 and not t2: cur_sl = max(cur_sl, p0 + 3.50); t2 = True
                elif fl >= 2.50 and not t1 and not t2: cur_sl = max(cur_sl, p0 + 0.20); t1 = True
                
                if h >= target_tp: pnl_move = tp_val; hit = "TP"; break
                elif l <= cur_sl: pnl_move = cur_sl - p0; hit = "SL"; break
            else:
                fl = p0 - l
                if fl >= 5.50 and not t2: cur_sl = min(cur_sl, p0 - 3.50); t2 = True
                elif fl >= 2.50 and not t1 and not t2: cur_sl = min(cur_sl, p0 - 0.20); t1 = True
                
                if l <= target_tp: pnl_move = tp_val; hit = "TP"; break
                elif h >= cur_sl: pnl_move = p0 - cur_sl; hit = "SL"; break
        else:
            diff = (closes[i+max_bars] - p0) if sig == "BUY" else (p0 - closes[i+max_bars])
            pnl_move = diff
            
        pnl_usd = (pnl_move * lot_mul) - friction
        trades.append(pnl_usd)
        i += max(1, held)
        
    tdf = pd.Series(trades)
    n_t = len(tdf)
    if n_t == 0: return {}
    wins = len(tdf[tdf > 0])
    wr = (wins / n_t) * 100.0
    tot_pnl = tdf.sum()
    gw = tdf[tdf > 0].sum(); gl = abs(tdf[tdf <= 0].sum())
    pf = gw / (gl + 1e-6)
    
    trades_per_day = n_t / 52.0
    days_to_100 = 100.0 / trades_per_day
    
    pnl_per_day = tot_pnl / 52.0
    
    first_100 = tdf.iloc[:100]
    pnl_100 = first_100.sum() if len(first_100) >= 100 else (tot_pnl / n_t) * 100
    wr_100 = (len(first_100[first_100 > 0]) / len(first_100)) * 100.0 if len(first_100) >= 100 else wr
    
    return {
        "trades": n_t, "trades_per_day": trades_per_day, "days_to_100": days_to_100,
        "wr": wr, "tot_pnl": tot_pnl, "pf": pf, "pnl_per_day": pnl_per_day,
        "pnl_100": pnl_100, "wr_100": wr_100
    }

print("\n" + "="*115)
print("HASIL EVALUASI 2-CLASS MODEL ASLI SKRIPSI PADA BERBAGAI AMBANG BATAS & TARGET PROFIT:")
print("="*115)
print(f"{'Konfigurasi':<38} | {'Trades/Hr':<10} | {'Hari 100 Trd':<12} | {'WR (%)':<8} | {'PF':<6} | {'Profit/Hari':<12} | {'Net PnL 100 Trd':<15}")
print("-" * 115)

tests = [
    # conf, tp, sl, max_bars, lot, name
    (0.55, 8.50, 6.50, 5, 0.02, "2-Class Thresh 55% | TP $8.50 | Lot 0.02"),
    (0.58, 8.50, 6.50, 5, 0.02, "2-Class Thresh 58% | TP $8.50 | Lot 0.02"),
    (0.60, 8.50, 6.50, 5, 0.02, "2-Class Thresh 60% | TP $8.50 | Lot 0.02"),
    (0.55, 6.50, 6.50, 5, 0.02, "2-Class Thresh 55% | TP $6.50 | Lot 0.02"),
    (0.58, 6.50, 6.50, 5, 0.02, "2-Class Thresh 58% | TP $6.50 | Lot 0.02"),
    (0.55, 8.50, 6.50, 8, 0.02, "2-Class Thresh 55% | TP $8.50 | 8 Bar | Lot 0.02"),
    (0.58, 8.50, 6.50, 8, 0.02, "2-Class Thresh 58% | TP $8.50 | 8 Bar | Lot 0.02"),
    (0.55, 8.50, 6.50, 8, 0.03, "2-Class Thresh 55% | TP $8.50 | 8 Bar | Lot 0.03"),
]

for conf, tp, sl, mb, lot, name in tests:
    res = evaluate_2class_strategy(probs_2c, conf_threshold=conf, tp_val=tp, sl_val=sl, max_bars=mb, lot=lot)
    if res:
        print(f"{name:<38} | {res['trades_per_day']:<10.1f} | ~{res['days_to_100']:<10.1f} hr | {res['wr']:<8.1f} | {res['pf']:<6.2f} | ${res['pnl_per_day']:<10.2f} | ${res['pnl_100']:+.2f} USD ({res['wr_100']:.1f}% WR)")

