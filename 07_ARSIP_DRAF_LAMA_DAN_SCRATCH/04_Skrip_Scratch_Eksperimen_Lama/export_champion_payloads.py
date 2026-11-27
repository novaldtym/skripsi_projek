import os, sys, json, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd, MetaTrader5 as mt5
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, os.path.join(BASE_DIR, "scratch"))
from test_master_feature_refinement import extract_master_features

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
mt5.initialize(path=MT5_PATH)
symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
n_candles = 25000
r_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, n_candles)
try: r_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, n_candles)
except: r_dxy = None
mt5.shutdown()

df = pd.DataFrame(r_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_dxy = pd.DataFrame(r_dxy) if r_dxy is not None else None
if df_dxy is not None:
    df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

df_feat, f65, f73 = extract_master_features(df, df_dxy=df_dxy)
test_len = 5000; BUFFER = 32; train_n = len(df_feat) - test_len - BUFFER

train_df = df_feat.iloc[:train_n].copy()
test_df  = df_feat.iloc[-test_len:].copy()

c_tr = train_df['close'].values; h_tr = train_df['high'].values; l_tr = train_df['low'].values
c_te = test_df['close'].values;  h_te = test_df['high'].values;  l_te = test_df['low'].values

TP = 8.50; SL = 6.50; HORIZON = 24; FRICTION = 0.35

y_tr = np.zeros(train_n, dtype=int)
for i in range(train_n - HORIZON):
    c0 = c_tr[i]
    b_hit = 0; s_hit = 0
    for s in range(1, HORIZON + 1):
        if l_tr[i + s] <= c0 - SL: b_hit = -1; break
        if h_tr[i + s] >= c0 + TP: b_hit = 1; break
    for s in range(1, HORIZON + 1):
        if h_tr[i + s] >= c0 + SL: s_hit = -1; break
        if l_tr[i + s] <= c0 - TP: s_hit = 1; break
    if b_hit == 1 and s_hit != 1: y_tr[i] = 1
    elif s_hit == 1 and b_hit != 1: y_tr[i] = 2

w_tr = np.ones(train_n)
w_tr[(y_tr == 1) & (train_df['Bull_Ribbon_M15'].values == 1)] = 1.4
w_tr[(y_tr == 2) & (train_df['Bear_Ribbon_M15'].values == 1)] = 1.4

print("Training champion ensemble models...")
clf_73 = LGBMClassifier(n_estimators=600, learning_rate=0.02, num_leaves=35, max_depth=6, min_child_samples=40,
                        subsample=0.85, subsample_freq=1, colsample_bytree=0.68, reg_alpha=2.2, reg_lambda=7.0,
                        random_state=42, verbose=-1, n_jobs=-1)
clf_73.fit(train_df[f73], y_tr, sample_weight=w_tr)

clf_65 = LGBMClassifier(n_estimators=550, learning_rate=0.02, num_leaves=32, max_depth=6, min_child_samples=42,
                        subsample=0.85, subsample_freq=1, colsample_bytree=0.68, reg_alpha=2.2, reg_lambda=7.0,
                        random_state=42, verbose=-1, n_jobs=-1)
clf_65.fit(train_df[f65], y_tr, sample_weight=w_tr)
print("Training complete.")

# Configuration for Champion: TH 54.5 | M+4.0 / T+12.0
TH_BASE = 54.5
MOD_PEN = 4.0
TOX_PEN = 12.0

def run_simulation(df_data, p73_arr, p65_arr, is_real=True):
    c = df_data['close'].values; h = df_data['high'].values; l = df_data['low'].values; o = df_data['open'].values
    hours = df_data.index.hour.values
    times = df_data.index
    n = len(c)

    act = -1; trades = []; bal = 500.0; peak = 500.0; max_dd = 0.0
    eq_curve = [{'time': int(times[0].timestamp()), 'value': round(bal, 2)}]
    
    for i in range(n - HORIZON):
        if i <= act: continue
        hr = hours[i]
        
        extra = 0.0
        if hr in [6, 9, 10, 13, 16, 19, 20, 21, 22]:
            extra = TOX_PEN
        elif hr in [8, 14, 17, 18]:
            extra = MOD_PEN
            
        eff_73 = TH_BASE + extra
        eff_65 = TH_BASE + extra
        
        p_73 = p73_arr[i]; p_65 = p65_arr[i]
        
        buy_73 = (p_73[1]*100 >= eff_73 and p_73[1] > p_73[2] and p_73[1] > p_73[0])
        buy_65 = (p_65[1]*100 >= eff_65 and p_65[1] > p_65[2] and p_65[1] > p_65[0])
        sell_73 = (p_73[2]*100 >= eff_73 and p_73[2] > p_73[1] and p_73[2] > p_73[0])
        sell_65 = (p_65[2]*100 >= eff_65 and p_65[2] > p_65[1] and p_65[2] > p_65[0])
        
        sig = None
        if buy_73 and buy_65: sig = 'BUY'
        elif sell_73 and sell_65: sig = 'SELL'
        if sig is None: continue

        entry = c[i]; res = None; pnl = 0.0; exit_idx = i + HORIZON; exit_price = c[exit_idx]; reason = "TIME_EXPIRE"
        
        # Calculate Horizon 75m (5 bars) price for visual diagnostic box
        h5_idx = min(i + 5, n - 1)
        horizon_75m_price = round(float(c[h5_idx]), 2)
        
        for s in range(1, HORIZON + 1):
            ci = i + s
            if sig == 'BUY':
                if l[ci] <= entry - SL:
                    res = 'LOSS'; pnl = -SL - FRICTION; act = ci; exit_idx = ci; exit_price = round(entry - SL, 2); reason = "SL_HIT"; break
                if h[ci] >= entry + TP:
                    res = 'WIN'; pnl = TP - FRICTION; act = ci; exit_idx = ci; exit_price = round(entry + TP, 2); reason = "TP_HIT"; break
            else:
                if h[ci] >= entry + SL:
                    res = 'LOSS'; pnl = -SL - FRICTION; act = ci; exit_idx = ci; exit_price = round(entry + SL, 2); reason = "SL_HIT"; break
                if l[ci] <= entry - TP:
                    res = 'WIN'; pnl = TP - FRICTION; act = ci; exit_idx = ci; exit_price = round(entry - TP, 2); reason = "TP_HIT"; break

        if res is None:
            cx = c[i + HORIZON]
            raw = (cx - entry) if sig == 'BUY' else (entry - cx)
            pnl = raw - FRICTION
            res = 'WIN' if pnl >= 1.0 else ('LOSS' if pnl <= -1.0 else 'BEP')
            act = i + HORIZON
            exit_idx = i + HORIZON
            exit_price = round(cx, 2)
            reason = "HORIZON_CLOSE"

        bal += pnl
        if bal > peak: peak = bal
        dd = peak - bal
        if dd > max_dd: max_dd = dd

        tid = len(trades) + 1
        entry_t_str = times[i].strftime('%Y-%m-%d %H:%M')
        exit_t_str = times[exit_idx].strftime('%Y-%m-%d %H:%M')
        tp_val = round(float(entry + TP if sig == 'BUY' else entry - TP), 2)
        sl_val = round(float(entry - SL if sig == 'BUY' else entry + SL), 2)
        
        # Horizon 75m alignment
        is_aligned = bool((horizon_75m_price > entry) if sig == 'BUY' else (horizon_75m_price < entry))
        if res == 'WIN':
            alignment = 'WIN_SELARAS' if is_aligned else 'WIN_TIDAK_SELARAS'
            box_color = 'GREEN' if is_aligned else 'YELLOW'
        else:
            alignment = 'LOSS_SELARAS' if is_aligned else 'LOSS_TIDAK_SELARAS'
            box_color = 'YELLOW' if is_aligned else 'RED'

        t_obj = {
            'id': tid,
            'trade_num': tid,
            'ticket': 2700000000 + tid,
            'entry_time': entry_t_str,
            'exit_time': exit_t_str,
            'type': sig,
            'action': sig,
            'lots': 0.01,
            'entry_price': round(float(entry), 2),
            'tp_price': tp_val,
            'sl_price': sl_val,
            'tp': tp_val,
            'sl': sl_val,
            'exit_price': float(exit_price),
            'pnl': round(float(pnl), 2),
            'profit': round(float(pnl), 2),
            'res': res,
            'result': res,
            'reason': reason,
            'bars': int(exit_idx - i),
            'duration_bars': int(exit_idx - i),
            'alignment': alignment,
            'box_color': box_color,
            'selaras': is_aligned,
            'horizon_close': horizon_75m_price,
            'horizon_75m_price': horizon_75m_price,
            'prediction_box': {
                'start_time': entry_t_str,
                'end_time': exit_t_str,
                'upper_price': max(tp_val, sl_val, entry) + 0.50,
                'lower_price': min(tp_val, sl_val, entry) - 0.50,
                'box_color': box_color
            },
            'ai_telemetry': {
                'prob_buy': round(float(max(p_73[1], p_65[1])*100), 1),
                'prob_sell': round(float(max(p_73[2], p_65[2])*100), 1),
                'prob_noise': round(float(min(p_73[0], p_65[0])*100), 1),
                'dxy_trend': round(float(df_data['dxy_ret_12'].iloc[i] if 'dxy_ret_12' in df_data.columns else 0.0), 3),
                'h1_trend': 'BULLISH' if ('EMA_Trend_H1' in df_data.columns and df_data['EMA_Trend_H1'].iloc[i] == 1) else 'BEARISH',
                'atr_14': round(float(df_data['atr_14'].iloc[i] if 'atr_14' in df_data.columns else 6.5), 2),
                'rsi_14': round(float(df_data['rsi_14'].iloc[i] if 'rsi_14' in df_data.columns else 50.0), 1)
            }
        }
        trades.append(t_obj)
        eq_curve.append({'time': int(times[exit_idx].timestamp()), 'value': round(bal, 2)})

    # Summary
    nt = len(trades)
    wins = [t for t in trades if t['res'] == 'WIN']
    losses = [t for t in trades if t['res'] == 'LOSS']
    beps = [t for t in trades if t['res'] == 'BEP']
    nw = len(wins); nl = len(losses); nb = len(beps)
    wr = (nw / nt * 100) if nt > 0 else 0
    w_rat = (nw / nl) if nl > 0 else 99.0
    tot_win = sum(t['pnl'] for t in wins)
    tot_loss = abs(sum(t['pnl'] for t in losses))
    pf = (tot_win / tot_loss) if tot_loss > 0 else 99.0
    net_pnl = bal - 500.0
    pnl_100 = (net_pnl / nt) * 100 if nt > 0 else 0
    tpd = nt / 52.0

    avg_win = (tot_win / nw) if nw > 0 else 0.0
    avg_loss = (tot_loss / nl) if nl > 0 else 0.0

    # Build candle objects
    candles = []
    for idx, row in df_data.iterrows():
        candles.append({
            'time': int(idx.timestamp()),
            'time_str': idx.strftime('%Y-%m-%d %H:%M'),
            'open': round(float(row['open']), 2),
            'high': round(float(row['high']), 2),
            'low': round(float(row['low']), 2),
            'close': round(float(row['close']), 2),
            'volume': int(row.get('tick_volume', row.get('volume', 100)))
        })

    win_selaras = sum(1 for t in trades if t['alignment'] == 'WIN_SELARAS')
    win_tidak_selaras = sum(1 for t in trades if t['alignment'] == 'WIN_TIDAK_SELARAS')
    loss_selaras = sum(1 for t in trades if t['alignment'] == 'LOSS_SELARAS')
    loss_tidak_selaras = sum(1 for t in trades if t['alignment'] == 'LOSS_TIDAK_SELARAS')
    buy_trades = sum(1 for t in trades if t['type'] == 'BUY')
    sell_trades = sum(1 for t in trades if t['type'] == 'SELL')

    summary = {
        'dataset': 'REAL_MT5_OOS' if is_real else 'SYNTHETIC_DUMMY',
        'candles_count': len(candles),
        'total_trades': nt,
        'trades_per_day': round(tpd, 1),
        'wins': nw,
        'losses': nl,
        'bep': nb,
        'win_rate': round(wr, 1),
        'win_loss_ratio': round(w_rat, 2),
        'profit_factor': round(pf, 2),
        'net_pnl': round(net_pnl, 2),
        'total_profit': round(net_pnl, 2),
        'pnl_per_100': round(pnl_100, 2),
        'max_dd': round(max_dd, 2),
        'max_drawdown': round(max_dd, 2),
        'max_drawdown_usd': round(max_dd, 2),
        'avg_win': round(avg_win, 2),
        'avg_loss': round(avg_loss, 2),
        'buy_trades': buy_trades,
        'sell_trades': sell_trades,
        'win_selaras': win_selaras,
        'win_tidak_selaras': win_tidak_selaras,
        'loss_selaras': loss_selaras,
        'loss_tidak_selaras': loss_tidak_selaras,
        'start_price': candles[0]['close'] if candles else 0.0,
        'end_price': candles[-1]['close'] if candles else 0.0,
        'starting_balance': 500.0,
        'final_balance': round(bal, 2),
        'lot_size': 0.01,
        'model_name': "Dual Consensus Champion (PRO 73F Master + Skripsi 65F)"
    }

    return {
        'summary': summary,
        'candles': candles,
        'trades': trades,
        'equity_curve': eq_curve
    }

# 1. Run Real MT5 OOS
print("Running Real MT5 OOS...")
p73_oos = clf_73.predict_proba(test_df[f73])
p65_oos = clf_65.predict_proba(test_df[f65])
real_payload = run_simulation(test_df, p73_oos, p65_oos, is_real=True)

# 2. Run All 10 Synthetic Dummy Seeds (101 to 110)
print("Running All 10 Synthetic Seeds...")
all_synthetic_seeds = {}
rekap_10_seeds = []
for seed in range(101, 111):
    csv_file = os.path.join(BASE_DIR, "data_synthetic_10x", f"DATA_SYNTHETIC_QUARTER_3M_SEED_{seed}.csv")
    df_s = pd.read_csv(csv_file); df_s['time'] = pd.to_datetime(df_s['time']); df_s.set_index('time', inplace=True)
    df_s_feat, _, _ = extract_master_features(df_s)
    p73_s = clf_73.predict_proba(df_s_feat[f73])
    p65_s = clf_65.predict_proba(df_s_feat[f65])
    res_s = run_simulation(df_s, p73_s, p65_s, is_real=False)
    sm = res_s['summary']
    all_synthetic_seeds[str(seed)] = res_s
    rekap_10_seeds.append({
        'seed': seed,
        'name': f"Dummy Seed {seed}",
        'trades': sm['total_trades'],
        'trades_per_day': sm['trades_per_day'],
        'win_loss': f"{sm['wins']}/{sm['losses']}",
        'win_rate': sm['win_rate'],
        'win_loss_ratio': sm['win_loss_ratio'],
        'profit_factor': sm['profit_factor'],
        'net_pnl': sm['net_pnl'],
        'pnl_per_100': sm['pnl_per_100'],
        'max_drawdown': sm['max_drawdown']
    })
    print(f"  Seed {seed}: Trades={sm['total_trades']} | W/L={sm['wins']}/{sm['losses']} ({sm['win_rate']}%) | PF={sm['profit_factor']} | PnL=+${sm['net_pnl']}")

syn_payload = all_synthetic_seeds['101']
syn_payload['all_seeds'] = {str(k): {'summary': v['summary']} for k, v in all_synthetic_seeds.items()}

real_payload['rekap_10_seeds'] = rekap_10_seeds
syn_payload['rekap_10_seeds'] = rekap_10_seeds

def json_default(obj):
    if isinstance(obj, (np.bool_, bool)):
        return bool(obj)
    if isinstance(obj, (np.integer, int)):
        return int(obj)
    if isinstance(obj, (np.floating, float)):
        return float(obj)
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    return str(obj)

# Save to JSON
with open(os.path.join(BASE_DIR, "real_mt5_simulation_chart_data.json"), "w") as f:
    json.dump(real_payload, f, indent=2, default=json_default)

with open(os.path.join(BASE_DIR, "synthetic_simulation_chart_data.json"), "w") as f:
    json.dump(syn_payload, f, indent=2, default=json_default)

# Save to JS format for direct frontend inclusion
with open(os.path.join(BASE_DIR, "real_mt5_simulation_chart_data.js"), "w") as f:
    f.write("window.REAL_MT5_SIM_DATA = window.realSimulationChartData = " + json.dumps(real_payload, default=json_default) + ";\n")

with open(os.path.join(BASE_DIR, "synthetic_simulation_chart_data.js"), "w") as f:
    f.write("window.ALL_SYNTHETIC_SEEDS = " + json.dumps(all_synthetic_seeds, default=json_default) + ";\n")
    f.write("window.SYNTHETIC_SIM_DATA = window.syntheticSimulationChartData = window.ALL_SYNTHETIC_SEEDS['101'];\n")

print("\n" + "="*165)
print("CHAMPION EXPORT SUMMARY:")
print(f"Real MT5 OOS: Trades={real_payload['summary']['total_trades']} ({real_payload['summary']['trades_per_day']}/d) | W/L={real_payload['summary']['wins']}/{real_payload['summary']['losses']} | WR={real_payload['summary']['win_rate']}% ({real_payload['summary']['win_loss_ratio']}x) | PF={real_payload['summary']['profit_factor']} | PnL=${real_payload['summary']['net_pnl']} | Max DD=${real_payload['summary']['max_drawdown']}")
print(f"Dummy Seed 101: Trades={syn_payload['summary']['total_trades']} ({syn_payload['summary']['trades_per_day']}/d) | W/L={syn_payload['summary']['wins']}/{syn_payload['summary']['losses']} | WR={syn_payload['summary']['win_rate']}% ({syn_payload['summary']['win_loss_ratio']}x) | PF={syn_payload['summary']['profit_factor']} | PnL=${syn_payload['summary']['net_pnl']} | Max DD=${syn_payload['summary']['max_drawdown']}")
print("Exported files successfully!")
