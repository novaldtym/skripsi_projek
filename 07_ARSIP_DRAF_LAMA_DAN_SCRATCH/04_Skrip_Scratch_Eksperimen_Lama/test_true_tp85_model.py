import os, sys, datetime, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, os.path.abspath('.'))
sys.path.insert(0, 'd:/SKRIPSI INFORMATIKA')
sys.stdout.reconfigure(encoding='utf-8')

import pandas as pd, numpy as np
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
import joblib

if not mt5.initialize(): sys.exit(1)
sym = "XAUUSD" if mt5.symbol_info("XAUUSD") else "XAUUSDm"
from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65

print("📥 Mengambil data MT5...")
rates_m15 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 25000)
rates_h1 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1, 0, 8000)
rates_h4 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4, 0, 2500)
rates_d1 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_D1, 0, 600)
rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 25000)
mt5.shutdown()

df_m = pd.DataFrame(rates_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(rates_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(rates_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_d = pd.DataFrame(rates_d1); df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
df_x = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_x is not None: df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

print("⚙️ Ekstraksi 65 Fitur...")
df_feats = extract_65_features(df_m, df_1, df_4, df_x, df_d)

# Ground truth 38 test trades
df_trades = pd.read_excel('Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx', sheet_name='Trade Log Skripsi 65F (v5.2)')
test_start_utc = pd.Timestamp("2026-10-22 12:00:00")
train_mask = df_feats.index < test_start_utc

# Ground truth candle info - exact mapping using floor 15min
test_candles = []
for idx, r in df_trades.iterrows():
    t_open = pd.to_datetime(r['Waktu Open'])
    t_utc = t_open - pd.Timedelta(hours=7)
    # The bar evaluated was the closed candle right before t_open
    cand_t = (t_utc - pd.Timedelta(seconds=1)).floor('15min')
    if cand_t in df_feats.index:
        idx_loc = df_feats.index.get_loc(cand_t)
        sub_c = df_m.iloc[idx_loc+1:idx_loc+25].copy()
        test_candles.append({
            'trade_ke': r['Trade Ke-'],
            'entry': r['Harga Entry'],
            'orig_type': r['Tipe'],
            'orig_hasil': r['Hasil'],
            'cand_t': cand_t,
            'feat_vec': df_feats[FEATURES_65].iloc[idx_loc:idx_loc+1],
            'sub_c': sub_c
        })

print(f"Test Candles Prepared: {len(test_candles)} of {len(df_trades)}")

def run_experiment(tp_label, sl_label, horizon, lgb_kwargs, exp_name, conf_thresholds=[36.0, 38.0, 40.0, 42.0, 45.0, 48.0]):
    c = df_feats['close'].values; h = df_feats['high'].values; l = df_feats['low'].values
    n = len(c); y = np.zeros(n, dtype=int)
    
    for i in range(n - horizon):
        p0 = c[i]; b_tp = p0 + tp_label; b_sl = p0 - sl_label
        s_tp = p0 - tp_label; s_sl = p0 + sl_label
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

    X_train = df_feats.loc[train_mask, FEATURES_65].values
    y_train = y[train_mask]
    
    m = LGBMClassifier(**lgb_kwargs)
    m.fit(X_train, y_train)
    
    print(f"\n{'='*75}")
    print(f"🔬 EKSPERIMEN: {exp_name}")
    print(f"   Label Training: TP={tp_label}, SL={sl_label}, Horizon={horizon} bars")
    print(f"{'='*75}")
    
    best_res = None
    for conf in conf_thresholds:
        trades = []
        for tc in test_candles:
            probs = m.predict_proba(tc['feat_vec'])[0]
            p_noise, p_buy, p_sell = probs[0]*100, probs[1]*100, probs[2]*100
            
            sig = None
            if p_buy >= conf and p_buy > p_sell and p_buy > p_noise:
                sig = "BUY"
            elif p_sell >= conf and p_sell > p_buy and p_sell > p_noise:
                sig = "SELL"
                
            if sig:
                entry = tc['entry']
                sl = (entry - 6.50) if sig == 'BUY' else (entry + 6.50)
                tp = (entry + 8.50) if sig == 'BUY' else (entry - 8.50)
                
                hit = None
                for _, bar in tc['sub_c'].iterrows():
                    if sig == 'BUY':
                        if bar['low'] <= sl: hit = ('LOSS', -6.50); break
                        if bar['high'] >= tp: hit = ('WIN', 8.50); break
                    else:
                        if bar['high'] >= sl: hit = ('LOSS', -6.50); break
                        if bar['low'] <= tp: hit = ('WIN', 8.50); break
                if hit is None:
                    last_c = tc['sub_c']['close'].iloc[-1]
                    pnl = (last_c - entry) if sig == 'BUY' else (entry - last_c)
                    hit = ('WIN' if pnl > 0 else 'LOSS', pnl)
                trades.append({'trade_ke': tc['trade_ke'], 'sig': sig, 'hasil': hit[0], 'pnl': hit[1]})
                
        tot = len(trades)
        if tot == 0: continue
        wins = sum(1 for t in trades if t['hasil'] == 'WIN')
        losses = sum(1 for t in trades if t['hasil'] == 'LOSS')
        wr = wins / tot * 100
        pnl = sum(t['pnl'] for t in trades)
        ratio = losses / wins if wins > 0 else 999.0
        status = "🎯 TARGET TERCAPAI (Loss <= 0.5 * Win)" if (losses <= 0.5 * wins and wins >= 10) else "❌ Belum (Loss > 0.5 Win)"
        print(f"Conf >= {conf:4.1f}% | Total: {tot:2d} | Win: {wins:2d} | Loss: {losses:2d} | WR: {wr:5.1f}% | Rasio Loss:Win = {ratio:.2f}x | PnL: ${pnl:6.2f} | {status}")

# Run series of pure model retraining experiments
# Model 1: Training Label Selaras 100% dengan Live (TP 8.50, SL 6.50)
run_experiment(
    tp_label=8.50, sl_label=6.50, horizon=5,
    lgb_kwargs=dict(n_estimators=300, learning_rate=0.03, num_leaves=24, min_child_samples=50, reg_alpha=1.0, reg_lambda=5.0, random_state=42, verbose=-1),
    exp_name="Model 1: Label Selaras Murni (TP $8.50 / SL $6.50 / Horizon 5)"
)

# Model 2: Label Selaras Horizon Lebih Luas (Horizon 7 bars = 105 menit)
run_experiment(
    tp_label=8.50, sl_label=6.50, horizon=7,
    lgb_kwargs=dict(n_estimators=300, learning_rate=0.03, num_leaves=24, min_child_samples=50, reg_alpha=1.5, reg_lambda=6.0, random_state=42, verbose=-1),
    exp_name="Model 2: Horizon Extended (TP $8.50 / SL $6.50 / Horizon 7 Bars)"
)

# Model 3: Focal/Regularized Anti-Whipsaw (Higher child samples, shallow trees)
run_experiment(
    tp_label=8.50, sl_label=6.50, horizon=6,
    lgb_kwargs=dict(n_estimators=250, learning_rate=0.025, max_depth=5, num_leaves=18, min_child_samples=75, colsample_bytree=0.7, subsample=0.8, reg_alpha=2.0, reg_lambda=10.0, random_state=42, verbose=-1),
    exp_name="Model 3: Anti-Whipsaw Heavy Regularization (min_child 75, max_depth 5)"
)

# Model 4: Class Weighted / Cost Sensitive (Penalti Tinggi pada False Breakout)
run_experiment(
    tp_label=8.50, sl_label=6.50, horizon=5,
    lgb_kwargs=dict(n_estimators=300, learning_rate=0.03, num_leaves=24, min_child_samples=50, class_weight={0: 1.5, 1: 1.0, 2: 1.0}, reg_alpha=1.0, reg_lambda=5.0, random_state=42, verbose=-1),
    exp_name="Model 4: Noise Penalization (Noise Weight 1.5x)"
)
