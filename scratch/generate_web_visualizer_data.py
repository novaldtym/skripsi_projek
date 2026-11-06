import os, sys, warnings, json
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd, MetaTrader5 as mt5
import joblib

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, os.path.join(BASE_DIR, "scratch"))
from test_master_feature_refinement import extract_master_features

clf_73 = joblib.load(os.path.join(BASE_DIR, "model_m15_pro_73_features.pkl"))
clf_65 = joblib.load(os.path.join(BASE_DIR, "model_m15_canonical_65.pkl"))

TP = 9.50; SL = 5.00; HORIZON = 24; FRICTION = 0.35

def simulate_streaming_dataset(df_raw, df_dxy, model, feats, model_name, th=52.0, max_pos=3, min_gap=1):
    """
    Simulasi sekuensial lilin-demi-lilin (streaming 1-by-1 bar) murni tanpa lookahead.
    Setiap lilin diumpankan 1 per 1 layaknya bot berjalan di pasar live.
    """
    df_feat, _, _ = extract_master_features(df_raw, df_dxy=df_dxy)
    c = df_feat['close'].values; h = df_feat['high'].values; l = df_feat['low'].values; o = df_feat['open'].values
    v = df_feat['tick_volume'].values if 'tick_volume' in df_feat.columns else np.ones(len(c))*1000
    times = df_feat.index.astype(str).tolist()
    
    probs = model.predict_proba(df_feat[feats].fillna(0))
    n = len(c)
    
    open_pos = []
    trades = []
    bal = 500.0; peak = 500.0; max_dd = 0.0
    last_entry_bar = -999
    trade_id = 0
    
    equity_curve = [{"time": times[0], "balance": bal}]
    
    for i in range(n - HORIZON):
        # 1. Update posisi aktif berdasarkan High/Low lilin berjalan saat ini
        still_open = []
        for pos in open_pos:
            sig = pos['sig']; entry = pos['entry']; e_bar = pos['bar']; tid = pos['id']
            res = None; pnl = 0.0; exit_price = 0.0
            
            if sig == 'BUY':
                if l[i] <= entry - SL:
                    res = 'LOSS'; pnl = -SL - FRICTION; exit_price = entry - SL
                elif h[i] >= entry + TP:
                    res = 'WIN'; pnl = TP - FRICTION; exit_price = entry + TP
            else:
                if h[i] >= entry + SL:
                    res = 'LOSS'; pnl = -SL - FRICTION; exit_price = entry + SL
                elif l[i] <= entry - TP:
                    res = 'WIN'; pnl = TP - FRICTION; exit_price = entry - TP
                    
            if res is None and (i - e_bar) >= HORIZON:
                diff = (c[i] - entry) if sig == 'BUY' else (entry - c[i])
                pnl = diff - FRICTION
                exit_price = c[i]
                res = 'WIN' if pnl >= 1.00 else ('LOSS' if pnl <= -1.00 else 'BEP')
                
            if res is not None:
                bal += pnl
                if bal > peak: peak = bal
                if peak - bal > max_dd: max_dd = peak - bal
                
                # Check SMC alignment (75m / 5-bar directional consistency)
                h_idx = min(e_bar + 5, n - 1)
                h_price = c[h_idx]
                h_diff = (h_price - entry) if sig == 'BUY' else (entry - h_price)
                is_selaras = bool(h_diff > 0)
                
                trades.append({
                    "id": int(tid),
                    "type": str(sig),
                    "entry_time": str(times[e_bar]),
                    "exit_time": str(times[i]),
                    "entry_index": int(e_bar),
                    "exit_index": int(i),
                    "entry_price": round(float(entry), 2),
                    "exit_price": round(float(exit_price), 2),
                    "tp_price": round(float(entry + TP if sig == 'BUY' else entry - TP), 2),
                    "sl_price": round(float(entry - SL if sig == 'BUY' else entry + SL), 2),
                    "result": str(res),
                    "pnl": round(float(pnl), 2),
                    "balance": round(float(bal), 2),
                    "confidence": round(float(pos['conf']), 1),
                    "selaras": bool(is_selaras),
                    "horizon_75m_price": round(float(h_price), 2)
                })
                equity_curve.append({"time": times[i], "balance": round(float(bal), 2)})
            else:
                still_open.append(pos)
        open_pos = still_open
        
        # 2. Sequential candle-by-candle entry
        if len(open_pos) < max_pos and (i - last_entry_bar) >= min_gap:
            p = probs[i]
            pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
            sig = None
            conf = 0.0
            if pb >= th and pb > ps and pb > pn * 0.88:
                sig = 'BUY'; conf = pb
            elif ps >= th and ps > pb and ps > pn * 0.88:
                sig = 'SELL'; conf = ps
                
            if sig is not None:
                # Spatial separation filter
                same_dir = [p for p in open_pos if p['sig'] == sig]
                if len(same_dir) > 0:
                    last_e = same_dir[-1]['entry']
                    if sig == 'BUY' and c[i] > last_e + 1.50: continue
                    if sig == 'SELL' and c[i] < last_e - 1.50: continue
                
                trade_id += 1
                open_pos.append({'id': trade_id, 'entry': c[i], 'sig': sig, 'bar': i, 'conf': conf})
                last_entry_bar = i
                
    nt = len(trades)
    wins = [t for t in trades if t['result'] == 'WIN']
    losses = [t for t in trades if t['result'] == 'LOSS']
    nw = len(wins); nl = len(losses)
    wr = round(nw / nt * 100, 1) if nt > 0 else 0
    wrat = round(nw / nl, 2) if nl > 0 else 99.0
    tot_win_pnl = sum(t['pnl'] for t in wins)
    tot_loss_pnl = abs(sum(t['pnl'] for t in losses))
    pf = round(tot_win_pnl / tot_loss_pnl, 2) if tot_loss_pnl > 0 else 99.0
    net_pnl = round(bal - 500.0, 2)
    p100 = round((net_pnl / nt) * 100, 2) if nt > 0 else 0
    days = n / 96.0 # 96 bars M15 per day
    tpd = round(nt / days, 1)
    
    # Format candles for TradingView Lightweight Charts
    candles_export = []
    for i in range(n):
        # time as unix timestamp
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
        "dataset": "EVAL_DATASET",
        "model_name": model_name,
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
        "trades": trades,
        "equity": equity_curve
    }

print("1. Mengambil data riil MT5 5.000 OOS bars...", flush=True)
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
mt5.initialize(path=MT5_PATH)
symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
r_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 5000)
try: r_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 5000)
except: r_dxy = None
mt5.shutdown()

df_mt5_raw = pd.DataFrame(r_m15); df_mt5_raw['time'] = pd.to_datetime(df_mt5_raw['time'], unit='s'); df_mt5_raw.set_index('time', inplace=True)
df_mt5_dxy = pd.DataFrame(r_dxy) if r_dxy is not None else None
if df_mt5_dxy is not None:
    df_mt5_dxy['time'] = pd.to_datetime(df_mt5_dxy['time'], unit='s'); df_mt5_dxy.set_index('time', inplace=True)

from pro_73_features import PRO_73_FEATS
from canonical_65_pipeline import CANONICAL_65

print("2. Simulasi Streaming 1-by-1 Candle pada MT5 OOS (5.000 Bars)...", flush=True)
res_mt5 = simulate_streaming_dataset(df_mt5_raw, df_mt5_dxy, clf_73, PRO_73_FEATS, "PRO 73F Master", th=50.0, max_pos=3, min_gap=1)
res_mt5['summary']['dataset'] = "PASAR_ASLI_MT5_OOS"

# Save Real MT5 simulation
with open(os.path.join(BASE_DIR, "real_mt5_simulation_chart_data.json"), "w", encoding="utf-8") as f:
    json.dump(res_mt5, f)
with open(os.path.join(BASE_DIR, "real_mt5_simulation_chart_data.js"), "w", encoding="utf-8") as f:
    f.write("window.REAL_MT5_SIM_DATA = " + json.dumps(res_mt5) + ";")
print(f"✅ Real MT5 OOS exported: {res_mt5['summary']['total_trades']} trades, WR {res_mt5['summary']['win_rate']}%, PnL ${res_mt5['summary']['net_pnl']} USD", flush=True)

# 3. Process the 10 Synthetic Datasets
DATA_DIR = os.path.join(BASE_DIR, "data_synthetic_10x")
csv_files = sorted([f for f in os.listdir(DATA_DIR) if f.endswith(".csv")])

multi_seeds_data = {}
for idx, fname in enumerate(csv_files, 1):
    seed_id = fname[-7:-4]
    print(f"Memproses Seed #{idx:02d} ({seed_id})...", flush=True)
    fpath = os.path.join(DATA_DIR, fname)
    df_raw = pd.read_csv(fpath)
    df_raw['time'] = pd.to_datetime(df_raw['time'])
    df_s = df_raw[['time', 'open', 'high', 'low', 'close', 'tick_volume']].set_index('time')
    df_d = pd.DataFrame({'time': df_raw['time'], 'open': df_raw['dxy_open'], 'high': df_raw['dxy_high'], 'low': df_raw['dxy_low'], 'close': df_raw['dxy_close'], 'tick_volume': df_raw['dxy_volume']}).set_index('time')
    
    res_seed = simulate_streaming_dataset(df_s, df_d, clf_73, PRO_73_FEATS, f"PRO 73F Master (Seed {seed_id})", th=50.0, max_pos=3, min_gap=1)
    res_seed['summary']['dataset'] = f"DATASET_SINTETIS_SEED_{seed_id}"
    multi_seeds_data[seed_id] = res_seed
    sm = res_seed['summary']
    print(f"   -> Seed {seed_id}: {sm['total_trades']} trd ({sm['trades_per_day']}/d) | W/L={sm['wins']}/{sm['losses']} ({sm['win_rate']}%, {sm['win_loss_ratio']}x) | PnL=${sm['net_pnl']} | MaxDD=${sm['max_dd']}")

# Package primary synthetic dataset (Seed 101 as default, plus all seeds inside)
default_syn = multi_seeds_data['101']
default_syn['all_seeds'] = {k: {"summary": v['summary'], "trades_count": len(v['trades'])} for k, v in multi_seeds_data.items()}

with open(os.path.join(BASE_DIR, "synthetic_simulation_chart_data.json"), "w", encoding="utf-8") as f:
    json.dump(default_syn, f)
with open(os.path.join(BASE_DIR, "synthetic_simulation_chart_data.js"), "w", encoding="utf-8") as f:
    f.write("window.SYNTHETIC_SIM_DATA = " + json.dumps(default_syn) + ";\n")
    f.write("window.ALL_SYNTHETIC_SEEDS = " + json.dumps(multi_seeds_data) + ";\n")

print("🎉 ALL DATASETS PROCESSED AND EXPORTED TO WEB VISUALIZER FORMAT!")
