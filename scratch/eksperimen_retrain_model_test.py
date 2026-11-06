import os, sys, datetime, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, os.path.abspath('.'))
sys.path.insert(0, 'd:/SKRIPSI INFORMATIKA')
import pandas as pd
import numpy as np
import MetaTrader5 as mt5
import joblib
from lightgbm import LGBMClassifier
from sklearn.calibration import CalibratedClassifierCV

if not mt5.initialize():
    print("MT5 Init Failed")
    sys.exit(1)

sym = "XAUUSD" if mt5.symbol_info("XAUUSD") else "XAUUSDm"
from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65

# Load historical data for training (e.g. 20,000 candles)
print("📥 Mengambil data MT5 untuk training model eksperimen...")
rates_m15 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 20000)
rates_h1 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1, 0, 6000)
rates_h4 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4, 0, 2000)
rates_d1 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_D1, 0, 500)
rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 20000)
mt5.shutdown()

df_m = pd.DataFrame(rates_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(rates_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(rates_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_d = pd.DataFrame(rates_d1); df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
df_x = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_x is not None: df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

print("⚙️ Ekstraksi 65 Fitur...")
df_feats = extract_65_features(df_m, df_1, df_4, df_x, df_d)

# Calculate Triple-Barrier Target: 0: Noise, 1: Buy (TP 8.5, SL 6.5), 2: Sell (TP 8.5, SL 6.5), Horizon 5 bars (75m)
print("🎯 Menghitung Triple-Barrier Target (TP 8.5 / SL 6.5 / 5 bars)...")
c = df_feats['close'].values; h = df_feats['high'].values; l = df_feats['low'].values
n = len(c); y = np.zeros(n, dtype=int); tp_v = 8.50; sl_v = 6.50; horizon = 5
for i in range(n - horizon):
    p0 = c[i]; b_tp = p0 + tp_v; b_sl = p0 - sl_v; s_tp = p0 - tp_v; s_sl = p0 + sl_v
    b_hit = 0
    for s in range(1, horizon + 1):
        if h[i+s] >= b_tp: b_hit = 1; break
        elif l[i+s] <= b_sl: b_hit = -1; break
    s_hit = 0
    for s in range(1, horizon + 1):
        if l[i+s] <= s_tp: s_hit = 1; break
        elif h[i+s] >= s_sl: s_hit = -1; break
    if b_hit == 1 and s_hit != 1: y[i] = 1
    elif s_hit == 1 and b_hit != 1: y[i] = 2
    else: y[i] = 0

df_feats['target'] = y

# Cutoff training data strictly BEFORE the start of forward testing (Oct 22 19:00 WIB = Oct 22 12:00 UTC)
test_start_utc = pd.Timestamp("2026-10-22 12:00:00")
train_mask = df_feats.index < test_start_utc
test_mask = df_feats.index >= test_start_utc

X_train = df_feats.loc[train_mask, FEATURES_65].values
y_train = df_feats.loc[train_mask, 'target'].values

print(f"Data Train: {len(X_train)} candle (sebelum 22 Okt).")
print(f"Distribusi Target Train: 0(Noise)={np.mean(y_train==0):.1%}, 1(Buy)={np.mean(y_train==1):.1%}, 2(Sell)={np.mean(y_train==2):.1%}")

# Load the ground truth 38 test trades
df_trades = pd.read_excel('Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx', sheet_name='Trade Log Skripsi 65F (v5.2)')
test_candles_info = []
for idx, r in df_trades.iterrows():
    t_open = pd.to_datetime(r['Waktu Open'])
    t_utc = t_open - pd.Timedelta(hours=7)
    cand_t = t_utc.floor('15min')
    if cand_t in df_feats.index:
        idx_loc = df_feats.index.get_loc(cand_t)
        sub_c = df_m.iloc[idx_loc+1:idx_loc+25].copy()
        test_candles_info.append({
            'trade_ke': r['Trade Ke-'],
            'cand_t': cand_t,
            'entry': r['Harga Entry'],
            'orig_hasil': r['Hasil'],
            'orig_type': r['Tipe'],
            'feat_vec': df_feats[FEATURES_65].iloc[idx_loc:idx_loc+1],
            'sub_c': sub_c
        })

print(f"Test Set Ground Truth: {len(test_candles_info)} candles.")

def evaluate_model_on_test(model, model_name, conf_min=60.0):
    trades = []
    for t in test_candles_info:
        probs = model.predict_proba(t['feat_vec'])[0]
        p_noise = probs[0] * 100
        p_buy   = probs[1] * 100
        p_sell  = probs[2] * 100
        
        # Pure signal logic
        sig = "STANDBY"
        if p_buy >= conf_min and p_buy > p_sell and p_buy > p_noise:
            sig = "BUY"
        elif p_sell >= conf_min and p_sell > p_buy and p_sell > p_noise:
            sig = "SELL"
            
        if sig in ["BUY", "SELL"]:
            entry = t['entry']
            sl = (entry - 6.50) if sig == 'BUY' else (entry + 6.50)
            tp = (entry + 8.50) if sig == 'BUY' else (entry - 8.50)
            
            outcome = None
            for _, c in t['sub_c'].iterrows():
                if sig == 'BUY':
                    if c['low'] <= sl: outcome = ('LOSS', -6.50); break
                    if c['high'] >= tp: outcome = ('WIN', 8.50); break
                else:
                    if c['high'] >= sl: outcome = ('LOSS', -6.50); break
                    if c['low'] <= tp: outcome = ('WIN', 8.50); break
            if outcome is None:
                last_c = t['sub_c']['close'].iloc[-1]
                pnl = (last_c - entry) if sig == 'BUY' else (entry - last_c)
                outcome = ('WIN' if pnl > 0 else 'LOSS', pnl)
            trades.append({'trade_ke': t['trade_ke'], 'sig': sig, 'hasil': outcome[0], 'pnl': outcome[1]})
            
    tot = len(trades)
    if tot == 0:
        print(f"[{model_name}] 0 trade.")
        return
    wins = sum(1 for tr in trades if tr['hasil'] == 'WIN')
    losses = sum(1 for tr in trades if tr['hasil'] == 'LOSS')
    wr = wins / tot * 100
    pnl = sum(tr['pnl'] for tr in trades)
    ratio = losses / wins if wins > 0 else 999.0
    status = "✅ TARGET TERCAPAI (Loss <= 0.5 * Win)" if (losses <= 0.5 * wins and wins >= 10) else "❌ Belum (Loss > 0.5 Win)"
    print(f"\n[{model_name} | Conf >= {conf_min}%]")
    print(f"  Total Trades: {tot} | Win: {wins} | Loss: {losses} | WR: {wr:.1f}% | Rasio Loss/Win: {ratio:.2f}x | PnL: ${pnl:.2f}")
    print(f"  Hasil: {status}")

# TEST CANDIDATE MODELS:

# Model A: Pure LightGBM with Class Weights Balanced
print("\n🏋️ Melatih Model Eksperimen A: LightGBM Balanced Weight...")
m_a = LGBMClassifier(n_estimators=300, learning_rate=0.03, num_leaves=31, min_child_samples=40, class_weight='balanced', random_state=42, verbose=-1)
m_a.fit(X_train, y_train)
evaluate_model_on_test(m_a, "Model A (LGBM Balanced)", conf_min=45.0)
evaluate_model_on_test(m_a, "Model A (LGBM Balanced)", conf_min=50.0)

# Model B: Deep Anti-Overfitting LightGBM (Regularized + Max Depth 5 + Colsample 0.6)
print("\n🏋️ Melatih Model Eksperimen B: LightGBM High-Regularization (Anti-Whipsaw)...")
m_b = LGBMClassifier(n_estimators=250, learning_rate=0.02, max_depth=5, num_leaves=20, min_child_samples=60, reg_alpha=2.0, reg_lambda=8.0, colsample_bytree=0.6, subsample=0.75, random_state=42, verbose=-1)
m_b.fit(X_train, y_train)
evaluate_model_on_test(m_b, "Model B (LGBM High-Reg)", conf_min=55.0)
evaluate_model_on_test(m_b, "Model B (LGBM High-Reg)", conf_min=60.0)
evaluate_model_on_test(m_b, "Model B (LGBM High-Reg)", conf_min=62.0)

# Model C: Calibrated Probability Classifier (Isotonic / Sigmoid)
print("\n🏋️ Melatih Model Eksperimen C: Probability Calibrated Classifier...")
m_base = LGBMClassifier(n_estimators=200, learning_rate=0.03, num_leaves=24, min_child_samples=50, random_state=42, verbose=-1)
m_c = CalibratedClassifierCV(estimator=m_base, method='sigmoid', cv=3)
m_c.fit(X_train, y_train)
evaluate_model_on_test(m_c, "Model C (Calibrated Sigmoid)", conf_min=45.0)
evaluate_model_on_test(m_c, "Model C (Calibrated Sigmoid)", conf_min=50.0)
evaluate_model_on_test(m_c, "Model C (Calibrated Sigmoid)", conf_min=55.0)

# Model D: Random Forest Classifier on Exact 65 Features
from sklearn.ensemble import RandomForestClassifier
print("\n🏋️ Melatih Model Eksperimen D: Random Forest 65 Features...")
m_d = RandomForestClassifier(n_estimators=200, max_depth=8, min_samples_leaf=20, random_state=42, n_jobs=-1)
m_d.fit(X_train, y_train)
evaluate_model_on_test(m_d, "Model D (Random Forest)", conf_min=42.0)
evaluate_model_on_test(m_d, "Model D (Random Forest)", conf_min=45.0)
evaluate_model_on_test(m_d, "Model D (Random Forest)", conf_min=50.0)
