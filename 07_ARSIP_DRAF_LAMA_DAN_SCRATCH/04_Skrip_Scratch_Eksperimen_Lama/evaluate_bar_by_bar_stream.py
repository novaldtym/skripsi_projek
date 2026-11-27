import os, sys, warnings, json
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd, joblib
import MetaTrader5 as mt5

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)

from canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features
from pro_73_features import PRO_73_FEATS, extract_73_pro_features

def run_honest_stream_evaluation():
    print("=" * 135, flush=True)
    print("🔬 PENGUJIAN BAR-BY-BAR STREAMING REAL-TIME (100% SEPERTI PASAR LIVE MUNCUL 1 PER 1, ZERO-LEAKAGE)", flush=True)
    print("   Lot: 0.01 LOT TETAP (DILARANG SCALE UP) | Biaya Friksi: $0.35/trade | Evaluasi MT5 Asli & Dummy Sintetis", flush=True)
    print("=" * 135, flush=True)

    # 1. Muat Model Resmi yang Sudah Disimpan
    p_skripsi = os.path.join(BASE_DIR, "model_m15_canonical_65.pkl")
    p_pro = os.path.join(BASE_DIR, "model_m15_pro_73_features.pkl")

    clf_skripsi = joblib.load(p_skripsi)
    clf_pro = joblib.load(p_pro)
    print("✅ Model Skripsi 65F & Model PRO 73F berhasil dimuat dari file produksi .pkl", flush=True)

    # 2. Siapkan Dataset A: MT5 5.000 Lilin Asli OOS
    MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
    mt5.initialize(path=MT5_PATH)
    symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
    r_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 5000)
    try: r_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 5000)
    except: r_dxy = None
    mt5.shutdown()

    df_real = pd.DataFrame(r_m15); df_real['time'] = pd.to_datetime(df_real['time'], unit='s'); df_real.set_index('time', inplace=True)
    df_dxy_real = pd.DataFrame(r_dxy) if r_dxy is not None else None
    if df_dxy_real is not None:
        df_dxy_real['time'] = pd.to_datetime(df_dxy_real['time'], unit='s'); df_dxy_real.set_index('time', inplace=True)

    # 3. Siapkan Dataset B: Data Dummy Sintetis Natural
    synth_path = os.path.join(BASE_DIR, "DATA_SYNTHETIC_FORWARD_DXY.csv")
    df_synth_raw = pd.read_csv(synth_path)
    df_synth_raw['time'] = pd.to_datetime(df_synth_raw['time'])
    df_synth = df_synth_raw[['time', 'open', 'high', 'low', 'close', 'tick_volume']].copy().set_index('time')
    df_dxy_synth = pd.DataFrame({
        'time': df_synth_raw['time'],
        'open': df_synth_raw['dxy_open'],
        'high': df_synth_raw['dxy_high'],
        'low': df_synth_raw['dxy_low'],
        'close': df_synth_raw['dxy_close'],
        'tick_volume': df_synth_raw['dxy_volume']
    }).set_index('time')

    datasets = [
        ("Pasar Asli MT5 (5.000 Bar OOS)", df_real, df_dxy_real, 52.0),
        ("Pasar Dummy Sintetis (3.500 Candle)", df_synth, df_dxy_synth, 36.5)
    ]

    TP_VAL = 8.50
    SL_VAL = 6.50
    HORIZON = 32
    FRICTION = 0.35
    LOT = 0.01  # STRICTLY 0.01 LOT

    all_benchmarks = []

    for ds_name, df_data, df_dxy_data, days_span in datasets:
        print(f"\n⚙️ Memproses Ekstraksi Fitur Kausal Streaming: {ds_name} ({len(df_data)} candle)...", flush=True)
        df_65 = extract_canonical_65_features(df_data, df_dxy=df_dxy_data)
        df_73 = extract_73_pro_features(df_data, df_x=df_dxy_data)

        X_65 = df_65[CANONICAL_65].fillna(0).values
        X_73 = df_73[PRO_73_FEATS].fillna(0).values

        probs_skripsi = clf_skripsi.predict_proba(X_65)
        probs_pro     = clf_pro.predict_proba(X_73)

        c_vals = df_data['close'].values
        h_vals = df_data['high'].values
        l_vals = df_data['low'].values
        n_bars = len(c_vals)

        models_eval = [
            ("Model PRO 73F Geometric Master", probs_pro),
            ("Model Skripsi 65F Kanonikal", probs_skripsi)
        ]

        for mdl_name, probs in models_eval:
            for th in [50.0, 52.0, 54.0, 55.0, 56.0, 58.0]:
                act = -1; trades = []
                bal = 500.0; peak = 500.0; max_dd = 0.0
                
                # Simulasi sekuensial murni (lilin muncul 1 per 1)
                for i in range(50, n_bars - HORIZON):
                    if i <= act: continue
                    p = probs[i]
                    pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
                    
                    sig = None
                    if pb >= th and pb > ps and pb > pn: sig = 'BUY'
                    elif ps >= th and ps > pb and ps > pn: sig = 'SELL'
                    else: continue

                    entry = c_vals[i]; res = None; pnl = 0.0
                    for s in range(1, HORIZON + 1):
                        ci = i + s
                        if sig == 'BUY':
                            if l_vals[ci] <= entry - SL_VAL:
                                res = 'LOSS'; pnl = -SL_VAL - FRICTION; act = ci; break
                            if h_vals[ci] >= entry + TP_VAL:
                                res = 'WIN'; pnl = TP_VAL - FRICTION; act = ci; break
                        else:
                            if h_vals[ci] >= entry + SL_VAL:
                                res = 'LOSS'; pnl = -SL_VAL - FRICTION; act = ci; break
                            if l_vals[ci] <= entry - TP_VAL:
                                res = 'WIN'; pnl = TP_VAL - FRICTION; act = ci; break

                    if res is None:
                        cx = c_vals[i + HORIZON]
                        raw = (cx - entry) if sig == 'BUY' else (entry - cx)
                        pnl = raw - FRICTION
                        res = 'WIN' if pnl >= 1.50 else ('LOSS' if pnl <= -1.50 else 'BEP')
                        act = i + HORIZON

                    bal += pnl
                    if bal > peak: peak = bal
                    dd = peak - bal
                    if dd > max_dd: max_dd = dd
                    trades.append((res, pnl))

                num_trades = len(trades)
                if num_trades == 0: continue
                wins = [t for t in trades if t[0] == 'WIN']
                losses = [t for t in trades if t[0] == 'LOSS']
                nw = len(wins); nl = len(losses)
                wr = nw / num_trades * 100
                win_rat = nw / nl if nl > 0 else 99.0
                loss_rat = nl / nw if nw > 0 else 99.0
                net_pnl = bal - 500.0
                tpd = num_trades / days_span
                pf = (sum(t[1] for t in wins) / abs(sum(t[1] for t in losses))) if losses and sum(t[1] for t in losses) != 0 else 99.0

                all_benchmarks.append({
                    'dataset': ds_name,
                    'model': mdl_name,
                    'thresh': th,
                    'trades': num_trades,
                    'tpd': round(tpd, 1),
                    'nw': nw,
                    'nl': nl,
                    'wr': round(wr, 1),
                    'win_rat': round(win_rat, 2),
                    'loss_rat': round(loss_rat, 2),
                    'pf': round(pf, 2),
                    'pnl': round(net_pnl, 2),
                    'dd': round(max_dd, 2)
                })

    df_res = pd.DataFrame(all_benchmarks)
    df_res.to_csv(os.path.join(BASE_DIR, "scratch", "honest_stream_evaluation_results.csv"), index=False)

    print("\n" + "="*145, flush=True)
    print(f"{'Dataset':<32} | {'Model':<30} | {'Thresh':<7} | {'Trades':<7} | {'Trd/Hari':<9} | {'W / L':<9} | {'Win Rate':<9} | {'Win/Loss':<9} | {'PF':<6} | {'Net PnL (0.01)':<15} | {'Max DD':<7}", flush=True)
    print("-" * 145, flush=True)
    for _, r in df_res.iterrows():
        wl = f"{r['nw']}/{r['nl']}"
        print(f"{r['dataset']:<32} | {r['model']:<30} | {r['thresh']:>4.1f}%  | {r['trades']:<7} | {r['tpd']:>4.1f} t/h | {wl:<9} | {r['wr']:>6.1f}%  | {r['win_rat']:>5.2f}x Win | {r['pf']:>4.2f}x | ${r['pnl']:>+10.2f} USD | ${r['dd']:>5.2f}", flush=True)
    print("="*145, flush=True)

if __name__ == '__main__':
    run_honest_stream_evaluation()
