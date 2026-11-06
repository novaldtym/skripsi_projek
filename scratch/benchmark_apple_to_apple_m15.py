import sys, os, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, os.path.abspath('.'))
sys.path.insert(0, 'd:/SKRIPSI INFORMATIKA')
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import pandas as pd, numpy as np, MetaTrader5 as mt5, joblib
from lightgbm import LGBMClassifier
from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65

if not mt5.initialize(): sys.exit(1)
sym = 'XAUUSD' if mt5.symbol_info('XAUUSD') else 'XAUUSDm'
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

df_feats = extract_65_features(df_m, df_1, df_4, df_x, df_d)

n_total = len(df_feats)
n_oos = 5000
train_end = n_total - n_oos - 32
train_mask = np.arange(n_total) < train_end
oos_mask = np.arange(n_total) >= (n_total - n_oos)

c = df_feats['close'].values; h = df_feats['high'].values; l = df_feats['low'].values
n = n_total
y = np.zeros(n, dtype=int)
horizon = 6
tp_val, sl_val = 8.50, 6.50

for i in range(n - horizon):
    for step in range(1, horizon + 1):
        idx = i + step
        hi = h[idx] - c[i]
        lo = c[i] - l[idx]
        if hi >= tp_val and lo < sl_val:
            y[i] = 1 # BUY
            break
        elif lo >= tp_val and hi < sl_val:
            y[i] = 2 # SELL
            break
        elif hi >= sl_val and lo >= sl_val:
            break

X_tr = df_feats[FEATURES_65].iloc[train_mask]
y_tr = y[train_mask]

# Load Model Produksi Aktif (Model A)
model_a = joblib.load('model_m15_zone_integrated_50.pkl')

# Train Model Solusi Baru (Model B)
model_b = LGBMClassifier(
    n_estimators=150,
    learning_rate=0.03,
    max_depth=5,
    min_child_samples=75,
    colsample_bytree=0.7,
    subsample=0.8,
    reg_alpha=2.0,
    reg_lambda=10.0,
    random_state=42,
    verbosity=-1
)
model_b.fit(X_tr, y_tr)

X_oos = df_feats[FEATURES_65].iloc[oos_mask]
probs_a = model_a.predict_proba(X_oos)
probs_b = model_b.predict_proba(X_oos)

oos_start_idx = n_total - n_oos
oos_times = df_feats.index[oos_mask]

def run_simulation(probs, min_conf, session_only=True):
    oos_trades = []
    active_pos = None
    net_win = 8.15
    net_loss = -6.85
    spread_slippage = 0.35

    for offset in range(n_oos):
        idx = oos_start_idx + offset
        cur_t = oos_times[offset]
        hi = h[idx]
        lo = l[idx]
        cl = c[idx]

        if active_pos is not None:
            tt = active_pos['type']
            sl = active_pos['sl']
            tp = active_pos['tp']
            bars_held = idx - active_pos['idx_open']

            hit_exit = None
            if tt == 'BUY':
                if lo <= sl: hit_exit = ('LOSS', net_loss)
                elif hi >= tp: hit_exit = ('WIN', net_win)
            else:
                if hi >= sl: hit_exit = ('LOSS', net_loss)
                elif lo <= tp: hit_exit = ('WIN', net_win)

            if hit_exit is None and bars_held >= 8:
                diff = (cl - active_pos['entry']) if tt == 'BUY' else (active_pos['entry'] - cl)
                pnl_c = (diff - spread_slippage)
                hit_exit = ('WIN' if pnl_c > 0 else 'LOSS', pnl_c)

            if hit_exit is not None:
                active_pos['hasil'] = hit_exit[0]
                active_pos['pnl'] = hit_exit[1]
                oos_trades.append(active_pos)
                active_pos = None

        if active_pos is None:
            if session_only:
                hour_utc = cur_t.hour
                if hour_utc < 7 or hour_utc >= 21:
                    continue

            p = probs[offset]
            p_n, p_b, p_s = p[0]*100, p[1]*100, p[2]*100

            sig = None
            if p_b >= min_conf and p_b > p_s and p_b > p_n:
                sig = "BUY"
            elif p_s >= min_conf and p_s > p_b and p_s > p_n:
                sig = "SELL"

            if sig:
                entry_p = cl
                sl_p = (entry_p - 6.50) if sig == 'BUY' else (entry_p + 6.50)
                tp_p = (entry_p + 8.50) if sig == 'BUY' else (entry_p - 8.50)
                active_pos = {
                    'idx_open': idx,
                    'time': cur_t,
                    'type': sig,
                    'entry': entry_p,
                    'sl': sl_p,
                    'tp': tp_p
                }

    if not oos_trades:
        return 0, 0, 0, 0.0, 0.0, 0.0

    df_res = pd.DataFrame(oos_trades)
    tot = len(df_res)
    w = (df_res['hasil'] == 'WIN').sum()
    l_cnt = (df_res['hasil'] == 'LOSS').sum()
    wr = (w / tot) * 100.0
    pnl = df_res['pnl'].sum()
    ratio = (l_cnt / w) if w > 0 else 99.0
    return tot, w, l_cnt, wr, pnl, ratio

print("="*105)
print("HASIL KOMPARASI RESMI APPLE-TO-APPLE: MODEL PRODUKSI AKTIF (A) vs MODEL SOLUSI BARU (B)")
print("Dataset: 5.000 Candle MT5 OOS (2.5 Bulan) | Fixed TP $8.50 | Fixed SL $6.50 | Sesi London/NY (14:00-04:00 WIB)")
print("="*105)
print(f"{'Threshold':<12} | {'Model':<22} | {'Trades':<8} | {'Win':<6} | {'Loss':<6} | {'Win Rate':<10} | {'Loss/Win':<10} | {'Net PnL (USD)'}")
print("-"*105)

for conf in [45.0, 48.0, 50.0, 55.0, 58.0, 60.0]:
    t_a, w_a, l_a, wr_a, pnl_a, r_a = run_simulation(probs_a, conf, session_only=True)
    t_b, w_b, l_b, wr_b, pnl_b, r_b = run_simulation(probs_b, conf, session_only=True)
    print(f"Conf >= {conf:.1f}% | Model Produksi (A)   | {t_a:<8} | {w_a:<6} | {l_a:<6} | {wr_a:>6.2f}%   | {r_a:>5.2f}x     | +${pnl_a:>8.2f} USD")
    print(f"             | Model Baru (B)       | {t_b:<8} | {w_b:<6} | {l_b:<6} | {wr_b:>6.2f}%   | {r_b:>5.2f}x     | +${pnl_b:>8.2f} USD")
    print("-"*105)
