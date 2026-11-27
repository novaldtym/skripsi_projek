import sys, os, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, os.path.abspath('.'))
sys.path.insert(0, 'd:/SKRIPSI INFORMATIKA')
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import pandas as pd
import numpy as np
import lightgbm as lgb
from lightgbm import LGBMClassifier
import MetaTrader5 as mt5
import joblib

from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65

print("="*110)
print("EKSPERIMEN ITERATIF RISET MODEL PENGGANTI OPTIMAL (TARGET: 600-850 TRADES, PROFIT RIBUAN USD, ANTI-WHIPSAW)")
print("="*110)

# 1. Ingest Data
if not mt5.initialize():
    print("[ERROR] MT5 Gagal Inisialisasi!")
    sys.exit(1)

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

print("[INFO] Mengekstrak 65 Fitur Kanonikal Resmi...")
df_feats = extract_65_features(df_m, df_1, df_4, df_x, df_d)
feature_cols = FEATURES_65

n_total = len(df_feats)
n_oos = 5000
purge_bars = 32
split_point = n_total - n_oos
dev_end = split_point - purge_bars

close_arr = df_feats['close'].to_numpy(dtype=np.float64)
high_arr = df_feats['high'].to_numpy(dtype=np.float64)
low_arr = df_feats['low'].to_numpy(dtype=np.float64)

# Load Model A for baseline comparison
model_a = joblib.load('model_m15_zone_integrated_50.pkl')

# Read 39 live trades
df_trades = pd.read_excel('Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx', sheet_name='Trade Log Skripsi 65F (v5.2)')
trades_live = [r for _, r in df_trades.iterrows() if pd.notnull(r['Trade Ke-'])]

# Evaluator simulation function on 5000 OOS bars
oos_times = df_feats.index[split_point:]
def evaluate_oos_simulation(probs, threshold=0.58):
    oos_trades = []
    active_pos = None
    net_win = 8.15
    net_loss = -6.85
    spread_slippage = 0.35

    for offset in range(n_oos):
        idx = split_point + offset
        cur_t = oos_times[offset]
        hi = high_arr[idx]
        lo = low_arr[idx]
        cl = close_arr[idx]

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

            if hit_exit is None and bars_held >= 16:
                diff = (cl - active_pos['entry']) if tt == 'BUY' else (active_pos['entry'] - cl)
                pnl_c = (diff - spread_slippage)
                hit_exit = ('WIN' if pnl_c > 0 else 'LOSS', pnl_c)

            if hit_exit is not None:
                active_pos['hasil'] = hit_exit[0]
                active_pos['pnl'] = hit_exit[1]
                oos_trades.append(active_pos)
                active_pos = None

        if active_pos is None:
            if cur_t.hour < 7 or cur_t.hour >= 21:
                continue

            p = probs[offset]
            p_n, p_b, p_s = p[0], p[1], p[2]

            sig = None
            if p_b >= threshold and p_b > p_s and p_b > p_n:
                sig = "BUY"
            elif p_s >= threshold and p_s > p_b and p_s > p_n:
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

def evaluate_on_39_live_trades(model, threshold=0.58):
    recs = []
    for r in trades_live:
        tk = int(r['Trade Ke-'])
        t_open = pd.to_datetime(r['Waktu Open'])
        cand_t = (t_open - pd.Timedelta(hours=7) - pd.Timedelta(seconds=1)).floor('15min')
        orig_type = r['Tipe']
        orig_res = r['Hasil']
        entry = float(r['Harga Entry'])

        if cand_t in df_feats.index:
            idx_loc = df_feats.index.get_loc(cand_t)
            feat_vec = df_feats[feature_cols].iloc[idx_loc:idx_loc+1]
            p = model.predict_proba(feat_vec)[0]
            sig = "STANDBY"
            if p[1] >= threshold and p[1] > p[2] and p[1] > p[0]: sig = "BUY"
            elif p[2] >= threshold and p[2] > p[1] and p[2] > p[0]: sig = "SELL"

            sub_c = df_m.iloc[idx_loc+1:idx_loc+16]
            outcome = "STANDBY"
            pnl_val = 0.0
            if sig != "STANDBY":
                sl = (entry - 6.50) if sig == "BUY" else (entry + 6.50)
                tp = (entry + 8.50) if sig == "BUY" else (entry - 8.50)
                for _, b in sub_c.iterrows():
                    if sig == "BUY":
                        if b['low'] <= sl: outcome = "LOSS"; pnl_val = -6.50; break
                        if b['high'] >= tp: outcome = "WIN"; pnl_val = 8.50; break
                    else:
                        if b['high'] >= sl: outcome = "LOSS"; pnl_val = -6.50; break
                        if b['low'] <= tp: outcome = "WIN"; pnl_val = 8.50; break
                if outcome == "STANDBY":
                    last_c = sub_c['close'].iloc[-1]
                    diff = (last_c - entry) if sig == "BUY" else (entry - last_c)
                    pnl_val = round(diff - 0.35, 2)
                    outcome = "WIN" if pnl_val > 0 else "LOSS"

            recs.append({'tk': tk, 'sig': sig, 'res': outcome, 'pnl': pnl_val})

    df_r = pd.DataFrame(recs)
    act = df_r[df_r['sig'] != 'STANDBY']
    tot = len(act)
    w = (act['res'] == 'WIN').sum()
    l_cnt = (act['res'] == 'LOSS').sum()
    wr = (w / tot * 100) if tot > 0 else 0
    pnl = act['pnl'].sum()
    r = (l_cnt / w) if w > 0 else 99.0

    # Specific check on trades 34-39 (Monday US Open shock)
    sub_34_39 = df_r[df_r['tk'].isin([34, 35, 36, 37, 38, 39])]
    whipsaw_losses = (sub_34_39['res'] == 'LOSS').sum()
    whipsaw_wins = (sub_34_39['res'] == 'WIN').sum()
    whipsaw_standby = (sub_34_39['sig'] == 'STANDBY').sum()

    return tot, w, l_cnt, wr, pnl, r, (whipsaw_wins, whipsaw_losses, whipsaw_standby)

# Target Formulations to test
# Let's test combinations of Horizon & Drawdown Gating
def generate_labels(horizon=16, tp=8.50, sl=6.50, max_drawdown_allowed=5.00):
    n = len(df_feats)
    y = np.zeros(n, dtype=int)
    for i in range(n - horizon):
        c0 = close_arr[i]
        b_hit = 0; s_hit = 0
        b_max_dd = 0.0; s_max_dd = 0.0

        for s in range(1, horizon + 1):
            h_s = high_arr[i + s]
            l_s = low_arr[i + s]
            b_dd = c0 - l_s
            s_dd = h_s - c0
            if b_dd > b_max_dd: b_max_dd = b_dd
            if s_dd > s_max_dd: s_max_dd = s_dd

            if b_hit == 0:
                if l_s <= c0 - sl or (max_drawdown_allowed and b_max_dd > max_drawdown_allowed):
                    b_hit = -1
                elif h_s >= c0 + tp:
                    b_hit = 1

            if s_hit == 0:
                if h_s >= c0 + sl or (max_drawdown_allowed and s_max_dd > max_drawdown_allowed):
                    s_hit = -1
                elif l_s <= c0 - tp:
                    s_hit = 1

            if b_hit != 0 and s_hit != 0:
                break

        if b_hit == 1 and s_hit != 1: y[i] = 1
        elif s_hit == 1 and b_hit != 1: y[i] = 2
        else: y[i] = 0
    return y

# Grid of Experiments
experiments = [
    # Baseline Model A settings for reference
    {"name": "Model A (Baseline Produksi)", "model_obj": model_a, "threshold": 0.58},
    {"name": "Model A (Threshold 62%)", "model_obj": model_a, "threshold": 0.62},

    # Iterasi 1: Horizon 20 bars (5 Jam) + MAE Gating $5.20 + Depth 7 + Min Child 25
    {"name": "Iter 1: Horizon-20, Gating $5.20, Depth 7, Leaf 45, Child 25",
     "horizon": 20, "max_dd": 5.20, "depth": 7, "leaves": 45, "child": 25, "alpha": 1.0, "lambda": 4.0, "threshold": 0.56},

    # Iterasi 2: Horizon 16 bars (4 Jam) + MAE Gating $4.80 + Depth 7 + Min Child 22
    {"name": "Iter 2: Horizon-16, Gating $4.80, Depth 7, Leaf 42, Child 22",
     "horizon": 16, "max_dd": 4.80, "depth": 7, "leaves": 42, "child": 22, "alpha": 1.2, "lambda": 3.5, "threshold": 0.56},

    # Iterasi 3: Horizon 24 bars (6 Jam) + MAE Gating $5.50 + Depth 6 + Min Child 28
    {"name": "Iter 3: Horizon-24, Gating $5.50, Depth 6, Leaf 38, Child 28",
     "horizon": 24, "max_dd": 5.50, "depth": 6, "leaves": 38, "child": 28, "alpha": 1.5, "lambda": 4.5, "threshold": 0.58},

    # Iterasi 4: Horizon 16 bars + Sample Weighting Shock Expansion 1.4x + Depth 7 + Child 20
    {"name": "Iter 4: Horizon-16, Shock Weighting 1.4x, Depth 7, Leaf 48, Child 20",
     "horizon": 16, "max_dd": 5.00, "shock_weight": True, "depth": 7, "leaves": 48, "child": 20, "alpha": 0.8, "lambda": 3.0, "threshold": 0.56},

    # Iterasi 5: Horizon 20 bars + Shock Weighting + Depth 7 + Child 25 + Threshold 58%
    {"name": "Iter 5: Horizon-20, Shock Weighting, Depth 7, Leaf 45, Child 25",
     "horizon": 20, "max_dd": 5.00, "shock_weight": True, "depth": 7, "leaves": 45, "child": 25, "alpha": 1.0, "lambda": 3.5, "threshold": 0.58},

    # Iterasi 6: Horizon 24 bars + Shock Weighting + Colsample 0.65 + Depth 8 + Child 22
    {"name": "Iter 6: Horizon-24, Shock Weighting, Depth 8, Leaf 52, Child 22",
     "horizon": 24, "max_dd": 5.20, "shock_weight": True, "depth": 8, "leaves": 52, "child": 22, "alpha": 1.0, "lambda": 4.0, "threshold": 0.58},
]

print("\n" + "="*125)
print(f"{'Eksperimen / Arsitektur':<42} | {'OOS Tr':<6} | {'OOS WR':<8} | {'Loss/Win':<8} | {'Net PnL OOS':<15} | {'Live Tr':<7} | {'Live WR':<8} | {'Live PnL':<11} | {'Whipsaw (W/L/S)'}")
print("-"*125)

X_dev = df_feats[feature_cols].iloc[:dev_end].reset_index(drop=True)
X_oos = df_feats[feature_cols].iloc[split_point:].reset_index(drop=True)

# Compute shock sample weights
shock_vals = df_feats['Candle_Shock_Expansion'].iloc[:dev_end].to_numpy(dtype=np.float64)
q50 = np.nanmedian(shock_vals); q75 = np.nanpercentile(shock_vals, 75); q25 = np.nanpercentile(shock_vals, 25)
iqr = max(q75 - q25, 1e-6)
z_shock = np.clip((np.abs(shock_vals - q50)) / iqr, 0.0, 3.0)
sample_weights_dev = 1.0 + 0.35 * z_shock
sample_weights_dev /= np.mean(sample_weights_dev)

results_summary = []

for exp in experiments:
    name = exp['name']
    th = exp['threshold']

    if 'model_obj' in exp:
        clf = exp['model_obj']
    else:
        y_all = generate_labels(horizon=exp['horizon'], max_drawdown_allowed=exp['max_dd'])
        y_dev = y_all[:dev_end]

        w = sample_weights_dev if exp.get('shock_weight', False) else None

        clf = LGBMClassifier(
            n_estimators=450,
            learning_rate=0.025,
            num_leaves=exp['leaves'],
            max_depth=exp['depth'],
            min_child_samples=exp['child'],
            subsample=0.80,
            subsample_freq=1,
            colsample_bytree=0.70,
            reg_alpha=exp['alpha'],
            reg_lambda=exp['lambda'],
            random_state=42,
            n_jobs=-1,
            verbose=-1
        )
        clf.fit(X_dev, y_dev, sample_weight=w)

    probs_oos = clf.predict_proba(X_oos)
    tot_oos, w_oos, l_oos, wr_oos, pnl_oos, r_oos = evaluate_oos_simulation(probs_oos, threshold=th)

    tot_lv, w_lv, l_lv, wr_lv, pnl_lv, r_lv, (ww, wl, ws) = evaluate_on_39_live_trades(clf, threshold=th)

    pnl_oos_str = f"+${pnl_oos:.2f}" if pnl_oos >= 0 else f"-${abs(pnl_oos):.2f}"
    pnl_lv_str = f"+${pnl_lv:.2f}" if pnl_lv >= 0 else f"-${abs(pnl_lv):.2f}"
    whip_str = f"{ww}W / {wl}L / {ws}S"

    print(f"{name:<42} | {tot_oos:<6} | {wr_oos:>6.2f}% | {r_oos:>6.2f}x | {pnl_oos_str:>15} | {tot_lv:<7} | {wr_lv:>6.1f}% | {pnl_lv_str:>11} | {whip_str}")

    results_summary.append({
        'name': name, 'clf': clf, 'th': th, 'tot_oos': tot_oos, 'wr_oos': wr_oos,
        'r_oos': r_oos, 'pnl_oos': pnl_oos, 'tot_lv': tot_lv, 'wr_lv': wr_lv,
        'pnl_lv': pnl_lv, 'r_lv': r_lv, 'whip': (ww, wl, ws)
    })

print("="*125)
