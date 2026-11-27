import os, sys, warnings, datetime
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
import joblib

sys.path.insert(0, '.')
from canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features

print("="*100)
print("🔬 RIGOROUS EXPERIMENT: RETRAINING 100% IN-MODEL WITH PATH-DEPENDENT SCALPING HORIZON")
print("="*100)

if not mt5.initialize():
    print("❌ Failed to connect to MT5!")
    sys.exit(1)

symbol = "XAUUSD"
print("📥 Fetching MT5 historical candles...")
r_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 50000)
r_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 15000)
r_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 4000)
r_d1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_D1, 0, 800)
try:
    r_dxy = mt5.copy_rates_from_pos('USDX', mt5.TIMEFRAME_M15, 0, 50000)
    if r_dxy is None:
        r_dxy = mt5.copy_rates_from_pos('EURUSD', mt5.TIMEFRAME_M15, 0, 50000)
except Exception:
    r_dxy = None

mt5.shutdown()

df_m15 = pd.DataFrame(r_m15); df_m15['time'] = pd.to_datetime(df_m15['time'], unit='s'); df_m15.set_index('time', inplace=True)
df_h1  = pd.DataFrame(r_h1); df_h1['time'] = pd.to_datetime(df_h1['time'], unit='s'); df_h1.set_index('time', inplace=True)
df_h4  = pd.DataFrame(r_h4); df_h4['time'] = pd.to_datetime(df_h4['time'], unit='s'); df_h4.set_index('time', inplace=True)
df_d1  = pd.DataFrame(r_d1); df_d1['time'] = pd.to_datetime(df_d1['time'], unit='s'); df_d1.set_index('time', inplace=True)
df_dxy = pd.DataFrame(r_dxy) if r_dxy is not None else None
if df_dxy is not None:
    df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s')
    df_dxy.set_index('time', inplace=True)

print("⚙️ Extracting 65 Canonical Features...")
df_clean = extract_canonical_65_features(df_m15, df_h1, df_h4, df_dxy, df_d1)
print(f"✅ Features shape: {df_clean.shape}")

# Strict Path-Dependent Triple Barrier Labeling
# Horizon: 8 bars M15 (2 jam / intraday scalping)
# TP = +$8.50 (+85 pips), SL = -$6.50 (with $0.30 conservative spread buffer -> $6.20)
horizon = 8
tp_val = 8.50
sl_val = 6.20  # Konservatif: memperhitungkan spread pasar riil

c_vals = df_m15['close'].values
h_vals = df_m15['high'].values
l_vals = df_m15['low'].values
o_vals = df_m15['open'].values
n = len(c_vals)
y = np.zeros(n, dtype=int)

print(f"🎯 Labeling Triple-Barrier Target: Horizon={horizon} bars (2 jam), TP=+${tp_val:.2f}, SL=-${sl_val:.2f} (Strict Path-Dependent)...")

for i in range(n - horizon):
    p0 = c_vals[i]
    b_tp = p0 + tp_val
    b_sl = p0 - sl_val
    s_tp = p0 - tp_val
    s_sl = p0 + sl_val
    
    b_hit = 0 # 1 = TP hit cleanly, -1 = SL hit
    s_hit = 0
    
    # Evaluasi BUY path
    for s in range(1, horizon + 1):
        idx = i + s
        bar_hi = h_vals[idx]
        bar_lo = l_vals[idx]
        bar_op = o_vals[idx]
        bar_cl = c_vals[idx]
        
        # Jika kedua barrier disentuh pada bar yang sama -> konservatif: SL duluan!
        if bar_hi >= b_tp and bar_lo <= b_sl:
            b_hit = -1
            break
        elif bar_lo <= b_sl:
            b_hit = -1
            break
        elif bar_hi >= b_tp:
            b_hit = 1
            break
            
    # Evaluasi SELL path
    for s in range(1, horizon + 1):
        idx = i + s
        bar_hi = h_vals[idx]
        bar_lo = l_vals[idx]
        
        if bar_lo <= s_tp and bar_hi >= s_sl:
            s_hit = -1
            break
        elif bar_hi >= s_sl:
            s_hit = -1
            break
        elif bar_lo <= s_tp:
            s_hit = 1
            break
            
    if b_hit == 1 and s_hit != 1:
        y[i] = 1 # CLEAN BUY ALPHA
    elif s_hit == 1 and b_hit != 1:
        y[i] = 2 # CLEAN SELL ALPHA
    else:
        y[i] = 0 # NOISE / REVERSAL TRAP / HIT SL

train_n = len(df_clean) - 5000
X_train = df_clean.iloc[:train_n]
y_train = y[:train_n]
X_test  = df_clean.iloc[train_n:]
y_test  = y[train_n:]

u_tr, counts_tr = np.unique(y_train, return_counts=True)
print(f"📊 Class Distribution Train: Noise={counts_tr[0]/len(y_train)*100:.1f}%, Buy={counts_tr[1]/len(y_train)*100:.1f}%, Sell={counts_tr[2]/len(y_train)*100:.1f}%")

print("🧠 Training LightGBM Classifier with Depth Regularization & Minimum Child Weight...")
clf = LGBMClassifier(
    n_estimators=450,
    learning_rate=0.02,
    num_leaves=24,          # Lebih konservatif agar tidak overfit
    max_depth=6,            # Kontrol kedalaman agar pohon tidak menghafal noise
    min_child_samples=60,   # Wajib didukung minimal 60 sampel per leaf
    subsample=0.80,
    colsample_bytree=0.75,
    class_weight='balanced',
    random_state=42,
    verbose=-1
)
clf.fit(X_train, y_train)

# Evaluasi pada Out-Of-Sample (5.000 Bar Terakhir ~2.5 Bulan)
probs_test = clf.predict_proba(X_test)
df_oos = df_m15.iloc[train_n:].copy().reset_index()

for th in [58.0, 60.0, 62.0, 65.0]:
    trades = []
    holding = False
    entry_p = sl_p = tp_p = 0.0
    pos_type = None
    entry_idx = 0
    
    for i in range(len(df_oos)):
        c = df_oos.iloc[i]
        c_time, c_close, c_high, c_low = c['time'], c['close'], c['high'], c['low']
        
        if holding:
            bars_held = i - entry_idx
            if pos_type == 'BUY':
                if c_low <= sl_p:
                    trades.append({'res': 'LOSS', 'pnl': -6.50})
                    holding = False
                elif c_high >= tp_p:
                    trades.append({'res': 'WIN', 'pnl': 8.50})
                    holding = False
                elif bars_held >= horizon:
                    pnl_d = (c_close - entry_p)
                    trades.append({'res': 'WIN' if pnl_d > 0 else 'LOSS', 'pnl': min(8.50, max(-6.50, pnl_d))})
                    holding = False
            elif pos_type == 'SELL':
                if c_high >= sl_p:
                    trades.append({'res': 'LOSS', 'pnl': -6.50})
                    holding = False
                elif c_low <= tp_p:
                    trades.append({'res': 'WIN', 'pnl': 8.50})
                    holding = False
                elif bars_held >= horizon:
                    pnl_d = (entry_p - c_close)
                    trades.append({'res': 'WIN' if pnl_d > 0 else 'LOSS', 'pnl': min(8.50, max(-6.50, pnl_d))})
                    holding = False
            continue
            
        p = probs_test[i]
        pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
        if pb >= th and pb > ps and pb > pn:
            holding = True; pos_type = 'BUY'; entry_idx = i; entry_p = c_close
            sl_p = entry_p - 6.50; tp_p = entry_p + 8.50
        elif ps >= th and ps > pb and ps > pn:
            holding = True; pos_type = 'SELL'; entry_idx = i; entry_p = c_close
            sl_p = entry_p + 6.50; tp_p = entry_p - 8.50
            
    dft = pd.DataFrame(trades)
    if len(dft) > 0:
        w = (dft['res'] == 'WIN').sum()
        l = (dft['res'] == 'LOSS').sum()
        wr = w / len(dft) * 100
        pnl = dft['pnl'].sum()
        cum = dft['pnl'].cumsum()
        dd = (cum.cummax() - cum).max()
        wl_ratio = w / max(1, l)
        trades_per_day = len(dft) / 52.0 # 5000 bar ~ 52 hari trading
        print(f"Threshold {th:.0f}% -> Total Trades: {len(dft)} ({trades_per_day:.1f}/hari) | Win: {w} | Loss: {l} | WR: {wr:.1f}% | Win/Loss: {wl_ratio:.2f}x | Net PnL: ${pnl:+.2f} USD | Max DD: ${dd:.2f}")

print("\n" + "="*100)
print("🔍 UJI VALIDASI KRUSIAL PADA TRANSAKSI GAGAL HARI INI (29 OKTOBER 2026):")
print("="*100)
# Cek prediksi model baru pada bar-bar yang tadi pagi memicu 3x LOSS
df_today_m15 = df_m15.iloc[-30:].copy()
today_feats = df_clean.iloc[-30:]
probs_today = clf.predict_proba(today_feats)

for i in range(len(today_feats)):
    t = today_feats.index[i]
    p = probs_today[i]
    pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
    cl = df_today_m15['close'].iloc[i]
    action = "BUY" if pb >= 58.0 and pb > ps and pb > pn else ("SELL" if ps >= 58.0 and ps > pb and ps > pn else "STANDBY (NOISE)")
    # Cetak hanya lilin-lilin kritis hari ini
    print(f"Bar {t} | Close: ${cl:.2f} | Noise: {pn:.1f}% | Buy: {pb:.1f}% | Sell: {ps:.1f}% -> Keputusan Model Baru: {action}")

# Simpan model kandidat hasil perbaikan
joblib.dump(clf, 'scratch/model_path_dependent_candidate.pkl')
print("\n💾 Model kandidat path-dependent tersimpan di scratch/model_path_dependent_candidate.pkl")
