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
from pro_73_features import PRO_73_FEATS, extract_73_pro_features

print("="*105)
print("🏆 MASTER DUAL-ENGINE TRAINING: SKRIPSI 65F (CANONICAL) & PRO 73F (GEOMETRIC MULTI-SCALE)")
print("   Strict Path-Dependent Scalping Horizon | 100% In-Model Intelligence | Zero Lookahead Bias")
print("="*105)

if not mt5.initialize():
    print("❌ Failed to connect to MT5!")
    sys.exit(1)

symbol = "XAUUSD"
print("📥 Fetching MT5 historical candles...")
r_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 52000)
r_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 15000)
r_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 4000)
r_d1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_D1, 0, 800)
try:
    r_dxy = mt5.copy_rates_from_pos('USDX', mt5.TIMEFRAME_M15, 0, 52000)
    if r_dxy is None:
        r_dxy = mt5.copy_rates_from_pos('EURUSD', mt5.TIMEFRAME_M15, 0, 52000)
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

print("⚙️ Extracting 65 Canonical Features for Skripsi Model...")
df_65 = extract_canonical_65_features(df_m15, df_h1, df_h4, df_dxy, df_d1)
print(f"✅ Skripsi Features shape: {df_65.shape}")

print("⚙️ Extracting 73 Geometric Features for PRO Model...")
df_73 = extract_73_pro_features(df_m15, df_h1, df_h4, df_dxy, df_d1)
print(f"✅ PRO Features shape: {df_73.shape}")

# Strict Path-Dependent Triple Barrier Labeling
horizon = 8
tp_val = 8.50
sl_val = 6.20  # Memperhitungkan spread riil

c_vals = df_m15['close'].values
h_vals = df_m15['high'].values
l_vals = df_m15['low'].values
n = len(c_vals)
y = np.zeros(n, dtype=int)

print(f"🎯 Labeling Strict Path-Dependent: Horizon={horizon} bars, TP=+${tp_val:.2f}, SL=-${sl_val:.2f}...")

for i in range(n - horizon):
    p0 = c_vals[i]
    b_tp = p0 + tp_val
    b_sl = p0 - sl_val
    s_tp = p0 - tp_val
    s_sl = p0 + sl_val
    
    b_hit = 0
    s_hit = 0
    
    for s in range(1, horizon + 1):
        idx = i + s
        if h_vals[idx] >= b_tp and l_vals[idx] <= b_sl:
            b_hit = -1; break
        elif l_vals[idx] <= b_sl:
            b_hit = -1; break
        elif h_vals[idx] >= b_tp:
            b_hit = 1; break
            
    for s in range(1, horizon + 1):
        idx = i + s
        if l_vals[idx] <= s_tp and h_vals[idx] >= s_sl:
            s_hit = -1; break
        elif h_vals[idx] >= s_sl:
            s_hit = -1; break
        elif l_vals[idx] <= s_tp:
            s_hit = 1; break
            
    if b_hit == 1 and s_hit != 1:
        y[i] = 1
    elif s_hit == 1 and b_hit != 1:
        y[i] = 2
    else:
        y[i] = 0

train_n = len(df_m15) - 5000

# =========================================================================
# 1. TRAINING MODEL SKRIPSI 65F (CANONICAL)
# =========================================================================
print("\n" + "="*80)
print("📘 1. TRAINING OFFICIAL SKRIPSI 65F MODEL (CANONICAL ACADEMIC)")
print("="*80)
X65_train = df_65[CANONICAL_65].iloc[:train_n]
y65_train = y[:train_n]
X65_test  = df_65[CANONICAL_65].iloc[train_n:]
y65_test  = y[train_n:]

clf_skripsi = LGBMClassifier(
    n_estimators=450,
    learning_rate=0.02,
    num_leaves=24,
    max_depth=6,
    min_child_samples=60,
    subsample=0.80,
    colsample_bytree=0.75,
    class_weight='balanced',
    random_state=42,
    verbose=-1
)
clf_skripsi.fit(X65_train, y65_train)
assert clf_skripsi.booster_.feature_name() == CANONICAL_65, "Mismatch in Skripsi feature names!"

# =========================================================================
# 2. TRAINING MODEL PRO 73F (GEOMETRIC MULTI-SCALE)
# =========================================================================
print("\n" + "="*80)
print("🏆 2. TRAINING PRO 73F MODEL (PROPRIETARY GEOMETRIC SNIPER)")
print("="*80)
X73_train = df_73[PRO_73_FEATS].iloc[:train_n]
y73_train = y[:train_n]
X73_test  = df_73[PRO_73_FEATS].iloc[train_n:]
y73_test  = y[train_n:]

clf_pro = LGBMClassifier(
    n_estimators=500,
    learning_rate=0.018,
    num_leaves=28,
    max_depth=7,
    min_child_samples=55,
    subsample=0.82,
    colsample_bytree=0.78,
    class_weight='balanced',
    random_state=101,
    verbose=-1
)
clf_pro.fit(X73_train, y73_train)
assert clf_pro.booster_.feature_name() == PRO_73_FEATS, "Mismatch in PRO feature names!"

# =========================================================================
# 3. BENCHMARK OOS 5.000 BAR (~2.5 BULAN)
# =========================================================================
print("\n" + "="*80)
print("📊 BENCHMARK OOS 5.000 BAR (2.5 BULAN UNSEEN MARKET):")
print("="*80)
df_oos = df_m15.iloc[train_n:].copy().reset_index()

def evaluate_model(name, clf, X_eval, th):
    probs = clf.predict_proba(X_eval)
    trades = []
    holding = False; pos_type = None; entry_p = sl_p = tp_p = 0.0; entry_idx = 0
    for i in range(len(df_oos)):
        c = df_oos.iloc[i]
        c_close, c_high, c_low = c['close'], c['high'], c['low']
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
        p = probs[i]
        pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
        if pb >= th and pb > ps and pb > pn:
            holding, pos_type, entry_idx, entry_p = True, 'BUY', i, c_close
            sl_p = entry_p - 6.50; tp_p = entry_p + 8.50
        elif ps >= th and ps > pb and ps > pn:
            holding, pos_type, entry_idx, entry_p = True, 'SELL', i, c_close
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
        trades_day = len(dft) / 52.0
        print(f"[{name} @ {th:.0f}%] Trades: {len(dft):3d} ({trades_day:.1f}/hari) | Win: {w:3d} | Loss: {l:3d} | WR: {wr:.1f}% | Win/Loss: {wl_ratio:.2f}x | PnL: ${pnl:+8.2f} USD | Max DD: ${dd:.2f}")

evaluate_model("SKRIPSI 65F", clf_skripsi, X65_test, 58.0)
evaluate_model("SKRIPSI 65F", clf_skripsi, X65_test, 60.0)
evaluate_model("PRO 73F GEOMETRIC", clf_pro, X73_test, 58.0)
evaluate_model("PRO 73F GEOMETRIC", clf_pro, X73_test, 60.0)

# =========================================================================
# 4. UJI VALIDASI HARI INI (29 OKTOBER 2026) PADA KEDUA MODEL
# =========================================================================
print("\n" + "="*80)
print("🔍 UJI VALIDASI KEDUA MODEL PADA LILIN KRITIS HARI INI (29 OKT):")
print("="*80)
p_sk_today = clf_skripsi.predict_proba(df_65[CANONICAL_65].iloc[-10:])
p_pro_today = clf_pro.predict_proba(df_73[PRO_73_FEATS].iloc[-10:])
times_today = df_65.index[-10:]

for idx in range(len(times_today)):
    t = times_today[idx]
    cl = df_m15['close'].loc[t]
    psk = p_sk_today[idx]
    ppro = p_pro_today[idx]
    
    act_sk = "BUY" if psk[1]>=0.58 and psk[1]>psk[2] and psk[1]>psk[0] else ("SELL" if psk[2]>=0.58 and psk[2]>psk[1] and psk[2]>psk[0] else "STANDBY")
    act_pro = "BUY" if ppro[1]>=0.58 and ppro[1]>ppro[2] and ppro[1]>ppro[0] else ("SELL" if ppro[2]>=0.58 and ppro[2]>ppro[1] and ppro[2]>ppro[0] else "STANDBY")
    
    print(f"{t} | Close ${cl:.2f} | Skripsi: {act_sk:7s} (B:{psk[1]*100:.1f}% S:{psk[2]*100:.1f}%) | PRO: {act_pro:7s} (B:{ppro[1]*100:.1f}% S:{ppro[2]*100:.1f}%)")

# =========================================================================
# 5. SERIALISASI & DEPLOYMENT RESMI
# =========================================================================
print("\n" + "="*80)
print("💾 DEPLOYMENT RESMI FILE MODEL:")
print("="*80)

# Deploy Skripsi
joblib.dump(clf_skripsi, 'model_m15_zone_integrated_50.pkl')
joblib.dump(clf_skripsi, 'model_m15_canonical_65.pkl')
joblib.dump(clf_skripsi, 'model_lightgbm_xauusd.pkl')
print("✅ Model Skripsi 65F tersimpan ke: model_m15_zone_integrated_50.pkl & model_m15_canonical_65.pkl")

# Deploy PRO
joblib.dump(clf_pro, 'model_m15_pro_73_features.pkl')
joblib.dump(clf_pro, 'model_candidate_proven_65f.pkl')
print("✅ Model PRO 73F Geometric tersimpan ke: model_m15_pro_73_features.pkl")
print("🎉 DUAL-ENGINE RESMI SIAP!")
