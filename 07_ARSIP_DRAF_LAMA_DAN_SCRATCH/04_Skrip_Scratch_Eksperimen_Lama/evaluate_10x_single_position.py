import os, sys, warnings, json
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd, MetaTrader5 as mt5
from lightgbm import LGBMClassifier
import joblib

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, os.path.join(BASE_DIR, "scratch"))
from test_master_feature_refinement import extract_master_features

# 1. Ingest 25,000 MT5 bars for training
print("1. Ingesting MT5 bars for training champion single-position model...", flush=True)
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
test_len = 5000
BUFFER = 24
train_n = len(df_feat) - test_len - BUFFER

train_df = df_feat.iloc[:train_n].copy()
test_df  = df_feat.iloc[-test_len:].copy()

c_tr = train_df['close'].values; h_tr = train_df['high'].values; l_tr = train_df['low'].values

# Champion Parameters for Strictly 1 Position (max_pos = 1):
TP = 7.00; SL = 4.50; HORIZON = 14; MARGIN_TH = 38.0; FRICTION = 0.35

print(f"2. Training Champion Model (TP=${TP:.2f}, SL=${SL:.2f}, Horizon={HORIZON} bars)...", flush=True)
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

clf = LGBMClassifier(n_estimators=500, learning_rate=0.025, num_leaves=32, max_depth=5, 
                     min_child_samples=35, subsample=0.85, colsample_bytree=0.75, 
                     reg_alpha=2.0, reg_lambda=5.0, random_state=42, verbose=-1, n_jobs=-1)
clf.fit(train_df[f73], y_tr)

# Save the trained single-position champion model
model_path = os.path.join(BASE_DIR, "model_m15_single_position_champion.pkl")
joblib.dump(clf, model_path)
print(f"✅ Champion model saved to {model_path}", flush=True)

def simulate_pure_single_position(df_raw, df_dxy, label_name, margin_th=38.0):
    df_f, _, _ = extract_master_features(df_raw, df_dxy=df_dxy)
    c = df_f['close'].values; h = df_f['high'].values; l = df_f['low'].values; o = df_f['open'].values
    v = df_f['tick_volume'].values if 'tick_volume' in df_f.columns else np.ones(len(c))*1000
    times = df_f.index.astype(str).tolist()
    
    probs = clf.predict_proba(df_f[f73].fillna(0))
    n = len(c)
    
    act_bar = -1
    trades = []
    bal = 500.0; peak = 500.0; max_dd = 0.0
    
    for i in range(n - HORIZON):
        if i <= act_bar:
            continue # STRICTLY 1 POSITION AT A TIME (NO OVERLAPPING!)
            
        p = probs[i]
        pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
        diff = abs(pb - ps)
        
        sig = None
        conf = 0.0
        if diff >= margin_th:
            if pb > ps and pb > pn * 0.85: sig = 'BUY'; conf = pb
            elif ps > pb and ps > pn * 0.85: sig = 'SELL'; conf = ps
            
        if sig is None:
            continue
            
        entry = c[i]
        res = None; pnl = 0.0; exit_price = 0.0; exit_bar = i
        
        for s in range(1, HORIZON + 1):
            ci = i + s
            if sig == 'BUY':
                if l[ci] <= entry - SL:
                    res = 'LOSS'; pnl = -SL - FRICTION; exit_price = entry - SL; exit_bar = ci; act_bar = ci; break
                elif h[ci] >= entry + TP:
                    res = 'WIN'; pnl = TP - FRICTION; exit_price = entry + TP; exit_bar = ci; act_bar = ci; break
            else:
                if h[ci] >= entry + SL:
                    res = 'LOSS'; pnl = -SL - FRICTION; exit_price = entry + SL; exit_bar = ci; act_bar = ci; break
                elif l[ci] <= entry - TP:
                    res = 'WIN'; pnl = TP - FRICTION; exit_price = entry - TP; exit_bar = ci; act_bar = ci; break
                    
        if res is None:
            cx = c[i + HORIZON]
            diff_p = (cx - entry) if sig == 'BUY' else (entry - cx)
            pnl = diff_p - FRICTION
            exit_price = cx
            exit_bar = i + HORIZON
            act_bar = i + HORIZON
            res = 'WIN' if pnl >= 1.00 else ('LOSS' if pnl <= -1.00 else 'BEP')
            
        bal += pnl
        if bal > peak: peak = bal
        if peak - bal > max_dd: max_dd = peak - bal
        
        # SMC / 75m alignment
        h_idx = min(i + 5, n - 1)
        h_price = c[h_idx]
        h_diff = (h_price - entry) if sig == 'BUY' else (entry - h_price)
        is_selaras = bool(h_diff > 0)
        
        is_win = (res == 'WIN')
        if is_win and is_selaras: box_color = 'GREEN'
        elif is_win and not is_selaras: box_color = 'YELLOW'
        elif not is_win and is_selaras: box_color = 'YELLOW'
        else: box_color = 'RED'
        
        # Telemetry
        ai_telemetry = {
            "prob_buy": round(float(pb), 1),
            "prob_sell": round(float(ps), 1),
            "prob_noise": round(float(pn), 1),
            "dxy_trend": round(float(df_f['dxy_slope_12'].iloc[i]), 4) if 'dxy_slope_12' in df_f.columns else 0.0,
            "h1_trend": "BULLISH" if ('h1_trend' in df_f.columns and df_f['h1_trend'].iloc[i] > 0) else "BEARISH",
            "atr_14": round(float(df_f['atr_14'].iloc[i]), 2) if 'atr_14' in df_f.columns else 6.5,
            "rsi_14": round(float(df_f['rsi_14'].iloc[i]), 1) if 'rsi_14' in df_f.columns else 50.0
        }
        
        trades.append({
            "id": len(trades) + 1,
            "type": sig,
            "entry_time": times[i],
            "exit_time": times[exit_bar],
            "entry_index": i,
            "exit_index": exit_bar,
            "entry_price": round(float(entry), 2),
            "exit_price": round(float(exit_price), 2),
            "tp_price": round(float(entry + TP if sig == 'BUY' else entry - TP), 2),
            "sl_price": round(float(entry - SL if sig == 'BUY' else entry + SL), 2),
            "result": res,
            "pnl": round(float(pnl), 2),
            "profit": round(float(pnl), 2), # Both names for 100% JS compatibility!
            "balance": round(float(bal), 2),
            "confidence": round(float(conf), 1),
            "selaras": is_selaras,
            "box_color": box_color,
            "horizon_close": round(float(h_price), 2),
            "horizon_75m_price": round(float(h_price), 2),
            "ai_telemetry": ai_telemetry,
            "bars": exit_bar - i
        })
        
    nt = len(trades)
    wins = [t for t in trades if t['result'] == 'WIN']
    losses = [t for t in trades if t['result'] == 'LOSS']
    nw = len(wins); nl = len(losses)
    wr = round(nw / nt * 100, 1) if nt > 0 else 0.0
    wrat = round(nw / nl, 2) if nl > 0 else 99.0
    tot_win = sum(t['pnl'] for t in wins)
    tot_loss = abs(sum(t['pnl'] for t in losses))
    pf = round(tot_win / tot_loss, 2) if tot_loss > 0 else 99.0
    net_pnl = round(bal - 500.0, 2)
    p100 = round((net_pnl / nt) * 100, 2) if nt > 0 else 0.0
    days = n / 96.0
    tpd = round(nt / days, 1)
    
    avg_win = round(tot_win / nw, 2) if nw > 0 else 0.0
    avg_loss = round(tot_loss / nl, 2) if nl > 0 else 0.0
    
    candles_export = []
    for i in range(n):
        t_ts = int(pd.to_datetime(times[i]).timestamp())
        candles_export.append({
            "time": t_ts,
            "time_str": times[i],
            "open": round(float(o[i]), 2),
            "high": round(float(h[i]), 2),
            "low": round(float(l[i]), 2),
            "close": round(float(c[i]), 2),
            "volume": int(v[i])
        })
        
    summary = {
        "dataset": label_name,
        "model_name": "Champion Single Position (max_pos=1)",
        "candles_count": n,
        "total_trades": nt,
        "trades_per_day": tpd,
        "wins": nw,
        "losses": nl,
        "win_rate": wr,
        "win_loss_ratio": wrat,
        "profit_factor": pf,
        "net_pnl": net_pnl,
        "pnl_per_100": p100,
        "avg_win": avg_win,
        "avg_loss": avg_loss,
        "max_dd": round(float(max_dd), 2),
        "lot_size": 0.01,
        "starting_balance": 500.0,
        "final_balance": round(float(bal), 2),
        "tp_distance": TP,
        "sl_distance": SL,
        "buy_trades": len([t for t in trades if t['type'] == 'BUY']),
        "sell_trades": len([t for t in trades if t['type'] == 'SELL']),
        "win_selaras": len([t for t in wins if t['selaras']]),
        "win_tidak_selaras": len([t for t in wins if not t['selaras']]),
        "loss_selaras": len([t for t in losses if t['selaras']]),
        "loss_tidak_selaras": len([t for t in losses if not t['selaras']])
    }
    
    return {
        "summary": summary,
        "candles": candles_export,
        "trades": trades
    }

# 3. Benchmark on Real MT5 OOS (5,000 bars)
print("\n" + "="*120, flush=True)
print("BENCHMARK UTAMA: PASAR ASLI MT5 OOS (5.000 LILIN) — MURNI 1 POSISI, 0.01 LOT TETAP", flush=True)
print("="*120, flush=True)

df_mt5_raw = test_df[['close', 'high', 'low', 'open']].copy()
if 'tick_volume' in test_df.columns: df_mt5_raw['tick_volume'] = test_df['tick_volume']
df_mt5_dxy = pd.DataFrame({'close': test_df['dxy_close'], 'open': test_df['dxy_open'], 'high': test_df['dxy_high'], 'low': test_df['dxy_low']}, index=test_df.index) if 'dxy_close' in test_df.columns else None

res_mt5 = simulate_pure_single_position(df_mt5_raw, df_mt5_dxy, "PASAR_ASLI_MT5_OOS", margin_th=MARGIN_TH)
sm_m = res_mt5['summary']
print(f"📊 REAL MT5 OOS: Total {sm_m['total_trades']} Trades ({sm_m['trades_per_day']}/d) | W/L = {sm_m['wins']}/{sm_m['losses']} | Win Rate = {sm_m['win_rate']}% | Rasio W/L = {sm_m['win_loss_ratio']}x | PF = {sm_m['profit_factor']} | PnL = +${sm_m['net_pnl']} USD | PnL/100 = +${sm_m['pnl_per_100']} | Max DD = ${sm_m['max_dd']} USD", flush=True)

# Export Real MT5 data for web simulator
with open(os.path.join(BASE_DIR, "real_mt5_simulation_chart_data.json"), "w", encoding="utf-8") as f:
    json.dump(res_mt5, f)
with open(os.path.join(BASE_DIR, "real_mt5_simulation_chart_data.js"), "w", encoding="utf-8") as f:
    f.write("window.REAL_MT5_SIM_DATA = " + json.dumps(res_mt5) + ";\n")

# 4. Benchmark on ALL 10 SYNTHETIC DATASETS (Seed 101 to 110)
print("\n" + "="*120, flush=True)
print("UJI KESTABILAN LANJUTAN: 10 DATA DUMMY SINTETIS (6.000 LILIN / ~3 BULAN SETIAP SEED)", flush=True)
print(f"{'Seed':<10} | {'Trades':<8} | {'Trd/D':<7} | {'WIN/LOSS':<12} | {'Win Rate':<10} | {'W/L Ratio':<11} | {'Profit Factor':<15} | {'Net PnL (USD)':<15} | {'Max DD':<10}", flush=True)
print("-" * 120, flush=True)

DATA_DIR = os.path.join(BASE_DIR, "data_synthetic_10x")
csv_files = sorted([f for f in os.listdir(DATA_DIR) if f.endswith(".csv")])

multi_seeds_data = {}
all_summary_rows = []

for idx, fname in enumerate(csv_files, 1):
    seed_id = fname[-7:-4]
    fpath = os.path.join(DATA_DIR, fname)
    df_raw = pd.read_csv(fpath)
    df_raw['time'] = pd.to_datetime(df_raw['time'])
    df_s = df_raw[['time', 'open', 'high', 'low', 'close', 'tick_volume']].set_index('time')
    df_d = pd.DataFrame({'time': df_raw['time'], 'open': df_raw['dxy_open'], 'high': df_raw['dxy_high'], 'low': df_raw['dxy_low'], 'close': df_raw['dxy_close'], 'tick_volume': df_raw['dxy_volume']}).set_index('time')
    
    res_s = simulate_pure_single_position(df_s, df_d, f"DATA_SINTETIS_SEED_{seed_id}", margin_th=MARGIN_TH)
    multi_seeds_data[seed_id] = res_s
    sm = res_s['summary']
    all_summary_rows.append(sm)
    
    flag = "⭐" if (sm['win_rate'] >= 65.0 and sm['win_loss_ratio'] >= 2.0) else "✨"
    print(f"Seed #{seed_id:<4} | {sm['total_trades']:<8} | {sm['trades_per_day']:<7} | {sm['wins']:>3} / {sm['losses']:<5} | {sm['win_rate']:>5.1f}%    | {sm['win_loss_ratio']:>5.2f}x      | {sm['profit_factor']:>6.2f}          | ${sm['net_pnl']:>+9.2f} USD    | ${sm['max_dd']:<8.2f} {flag}", flush=True)

# Compute Average across 10 Seeds
avg_trd = np.mean([r['total_trades'] for r in all_summary_rows])
avg_tpd = np.mean([r['trades_per_day'] for r in all_summary_rows])
avg_wr  = np.mean([r['win_rate'] for r in all_summary_rows])
avg_wrat= np.mean([r['win_loss_ratio'] for r in all_summary_rows])
avg_pf  = np.mean([r['profit_factor'] for r in all_summary_rows])
avg_pnl = np.mean([r['net_pnl'] for r in all_summary_rows])
avg_dd  = np.mean([r['max_dd'] for r in all_summary_rows])

print("-" * 120, flush=True)
print(f"RATA-RATA  | {avg_trd:<8.1f} | {avg_tpd:<7.1f} |              | {avg_wr:>5.1f}%    | {avg_wrat:>5.2f}x      | {avg_pf:>6.2f}          | ${avg_pnl:>+9.2f} USD    | ${avg_dd:<8.2f} ⭐", flush=True)
print("=" * 120, flush=True)

# Export all synthetic datasets for web simulator
default_syn = multi_seeds_data['101']
default_syn['all_seeds'] = {k: {"summary": v['summary'], "trades_count": len(v['trades'])} for k, v in multi_seeds_data.items()}

with open(os.path.join(BASE_DIR, "synthetic_simulation_chart_data.json"), "w", encoding="utf-8") as f:
    json.dump(default_syn, f)
with open(os.path.join(BASE_DIR, "synthetic_simulation_chart_data.js"), "w", encoding="utf-8") as f:
    f.write("window.SYNTHETIC_SIM_DATA = " + json.dumps(default_syn) + ";\n")
    f.write("window.ALL_SYNTHETIC_SEEDS = " + json.dumps(multi_seeds_data) + ";\n")

print("\n🎉 SEMUA DATA PASAR ASLI & 10 DATA SINTETIS BERHASIL DIEKSPOR KE WEB SIMULATOR!", flush=True)
