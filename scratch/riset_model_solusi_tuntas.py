import sys, os, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, os.path.abspath('.'))
sys.path.insert(0, 'd:/SKRIPSI INFORMATIKA')
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import pandas as pd, numpy as np, MetaTrader5 as mt5, joblib, openpyxl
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
horizon = 8  # 120 menit (cukup untuk mencapai TP 8.50)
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

# 1. Model A: Model Produksi Aktif saat ini
model_a = joblib.load('model_m15_zone_integrated_50.pkl')

# 2. Model C: Solusi Optimal (Horizon 8, Balanced class weights, max_depth 6, min_child_samples 40)
model_c = LGBMClassifier(
    n_estimators=450,
    learning_rate=0.02,
    num_leaves=31,
    max_depth=6,
    min_child_samples=40,
    colsample_bytree=0.8,
    subsample=0.85,
    class_weight='balanced',
    reg_alpha=1.5,
    reg_lambda=5.0,
    random_state=42,
    verbose=-1
)
model_c.fit(X_tr, y_tr)

# Predict OOS
X_oos = df_feats[FEATURES_65].iloc[oos_mask]
probs_a = model_a.predict_proba(X_oos)
probs_c = model_c.predict_proba(X_oos)

oos_start_idx = n_total - n_oos
oos_times = df_feats.index[oos_mask]

def run_simulation(probs, min_conf=42.0, session_only=True):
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

            if hit_exit is None and bars_held >= 10:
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

print("\n" + "="*110)
print("BENCHMARK HEAD-TO-HEAD: MODEL PRODUKSI A vs MODEL SOLUSI OPTIMAL C (5.000 CANDLE OOS / 2.5 BULAN)")
print("="*110)
print(f"{'Konfigurasi':<32} | {'Trades':<8} | {'Win':<6} | {'Loss':<6} | {'Win Rate':<10} | {'Loss/Win':<10} | {'Net PnL (USD)':<14} | {'Proyeksi 100 Tr'}")
print("-"*110)

# Evaluate Model A at official Conf 58.0%
ta, wa, la, wra, pnla, ra = run_simulation(probs_a, min_conf=58.0, session_only=True)
pnl_100_a = (pnla / ta) * 100 if ta > 0 else 0
print(f"{'Model A (Produksi) @ 58%':<32} | {ta:<8} | {wa:<6} | {la:<6} | {wra:>6.2f}%   | {ra:>5.2f}x     | +${pnla:>8.2f} USD   | +${pnl_100_a:>7.2f} USD")

# Evaluate Model C at various confidences
for conf in [42.0, 45.0, 48.0, 50.0]:
    tc, wc, lc, wrc, pnlc, rc = run_simulation(probs_c, min_conf=conf, session_only=True)
    pnl_100_c = (pnlc / tc) * 100 if tc > 0 else 0
    print(f"{f'Model C (Solusi Baru) @ {conf:.1f}%':<32} | {tc:<8} | {wc:<6} | {lc:<6} | {wrc:>6.2f}%   | {rc:>5.2f}x     | +${pnlc:>8.2f} USD   | +${pnl_100_c:>7.2f} USD")
print("="*110)

# NOW TEST BOTH MODELS ON THE 39 LIVE FORWARD TRADES
print("\n" + "="*110)
print("UJI HEAD-TO-HEAD PADA 39 TRADE LIVE (FORWARD TESTING EXNESS):")
print("="*110)

df_trades = pd.read_excel('Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx', sheet_name='Trade Log Skripsi 65F (v5.2)')
trades_live = [r for _, r in df_trades.iterrows() if pd.notnull(r['Trade Ke-'])]

side_by_side = []
for r in trades_live:
    tk = int(r['Trade Ke-'])
    t_open = pd.to_datetime(r['Waktu Open'])
    cand_t = (t_open - pd.Timedelta(hours=7) - pd.Timedelta(seconds=1)).floor('15min')
    orig_type = r['Tipe']
    orig_res = r['Hasil']
    entry = r['Harga Entry']

    if cand_t in df_feats.index:
        idx_loc = df_feats.index.get_loc(cand_t)
        feat_vec = df_feats[FEATURES_65].iloc[idx_loc:idx_loc+1]
        probs = model_c.predict_proba(feat_vec)[0]
        p_n, p_b, p_s = probs[0]*100, probs[1]*100, probs[2]*100

        sig = "STANDBY"
        if p_b >= 42.0 and p_b > p_s and p_b > p_n: sig = "BUY"
        elif p_s >= 42.0 and p_s > p_b and p_s > p_n: sig = "SELL"

        # Check outcome in next 10 candles
        sub_c = df_m.iloc[idx_loc+1:idx_loc+15]
        outcome = "STANDBY"
        pnl = 0.0
        if sig != "STANDBY":
            sl = (entry - 6.50) if sig == "BUY" else (entry + 6.50)
            tp = (entry + 8.50) if sig == "BUY" else (entry - 8.50)
            for _, b in sub_c.iterrows():
                if sig == "BUY":
                    if b['low'] <= sl: outcome = "LOSS"; pnl = -6.50; break
                    if b['high'] >= tp: outcome = "WIN"; pnl = 8.50; break
                else:
                    if b['high'] >= sl: outcome = "LOSS"; pnl = -6.50; break
                    if b['low'] <= tp: outcome = "WIN"; pnl = 8.50; break
            if outcome == "STANDBY":
                last_c = sub_c['close'].iloc[-1]
                pnl = round((last_c - entry) if sig == "BUY" else (entry - last_c), 2)
                outcome = "WIN" if pnl > 0 else "LOSS"

        side_by_side.append({
            'tk': tk, 't_open': str(t_open)[5:16], 'orig_type': orig_type, 'orig_res': orig_res,
            'sig_c': sig, 'res_c': outcome, 'pnl_c': pnl
        })

df_sbs = pd.DataFrame(side_by_side)
tot_c = len(df_sbs[df_sbs['sig_c'] != 'STANDBY'])
w_c = len(df_sbs[df_sbs['res_c'] == 'WIN'])
l_c = len(df_sbs[df_sbs['res_c'] == 'LOSS'])
wr_c = (w_c / tot_c * 100) if tot_c > 0 else 0
pnl_tot_c = df_sbs['pnl_c'].sum()

print(f"Model A (Produksi Berjalan) : 39 Trade | 20 WIN / 19 LOSS | Win Rate: 51.3% | Net PnL: +$45.60 USD")
print(f"Model C (Solusi Baru)       : {tot_c} Trade | {w_c} WIN / {l_c} LOSS | Win Rate: {wr_c:.1f}% | Net PnL: +${pnl_tot_c:.2f} USD")
print("="*110)
