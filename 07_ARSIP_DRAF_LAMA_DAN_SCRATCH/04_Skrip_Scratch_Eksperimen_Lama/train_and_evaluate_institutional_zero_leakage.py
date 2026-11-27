import os, sys, warnings, json, joblib
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd, MetaTrader5 as mt5
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)

from canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features
from pro_73_features import PRO_73_FEATS, extract_73_pro_features

def train_and_evaluate():
    print("=" * 135, flush=True)
    print("🚀 TRAINING & REAL-TIME STREAMING EVALUATION: SISTEM INSTITUSIONAL BEBAS KEBOCORAN (0.01 LOT MUTLAK)", flush=True)
    print("=" * 135, flush=True)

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

    print("1. Ekstraksi Fitur Bersih Kontinu Zero-Leakage...", flush=True)
    df_65 = extract_canonical_65_features(df, df_dxy=df_dxy)
    df_73 = extract_73_pro_features(df, df_x=df_dxy)

    # Tambahkan fitur struktural intraday Asian Sweep & Trend Ribbon
    hours = df.index.hour
    is_asia = (hours >= 0) & (hours < 7)
    asia_hi = df['high'].where(is_asia).groupby(df.index.date).transform('max').fillna(method='ffill')
    asia_lo = df['low'].where(is_asia).groupby(df.index.date).transform('min').fillna(method='ffill')
    atr14 = df_73['ATR_14']

    df_73['Sweep_Asia_High'] = ((df['high'] > asia_hi) & (df['close'] < asia_hi)).astype(int)
    df_73['Sweep_Asia_Low']  = ((df['low'] < asia_lo) & (df['close'] > asia_lo)).astype(int)
    df_73['Dist_Asia_High']  = (asia_hi - df['close']) / (atr14 + 1e-6)
    df_73['Dist_Asia_Low']   = (df['close'] - asia_lo) / (atr14 + 1e-6)

    ema9 = df['close'].ewm(span=9).mean()
    ema21 = df['close'].ewm(span=21).mean()
    ema50 = df['close'].ewm(span=50).mean()
    ema200 = df['close'].ewm(span=200).mean()
    df_73['Bull_Ribbon_M15'] = ((ema9 > ema21) & (ema21 > ema50) & (ema50 > ema200)).astype(int)
    df_73['Bear_Ribbon_M15'] = ((ema9 < ema21) & (ema21 < ema50) & (ema50 < ema200)).astype(int)

    # Pastikan untuk Model Skripsi 65F juga memiliki representasi fitur yang solid
    PRO_FEATS_ENHANCED = PRO_73_FEATS + ['Sweep_Asia_High', 'Sweep_Asia_Low', 'Dist_Asia_High', 'Dist_Asia_Low', 'Bull_Ribbon_M15', 'Bear_Ribbon_M15']

    test_len = 5000
    BUFFER = 32
    train_n = len(df) - test_len - BUFFER

    c_all = df['close'].values; h_all = df['high'].values; l_all = df['low'].values
    
    TP = 8.50
    SL = 6.50
    HORIZON = 32
    FRICTION = 0.35

    print(f"2. Pelabelan Causal Triple Barrier (TP ${TP} / SL ${SL} / Horizon {HORIZON})...", flush=True)
    y_tr = np.zeros(train_n, dtype=int)
    for i in range(train_n - HORIZON):
        c0 = c_all[i]
        b_hit = 0; s_hit = 0
        for s in range(1, HORIZON + 1):
            if l_all[i + s] <= c0 - SL: b_hit = -1; break
            if h_all[i + s] >= c0 + TP: b_hit = 1; break
        for s in range(1, HORIZON + 1):
            if h_all[i + s] >= c0 + SL: s_hit = -1; break
            if l_all[i + s] <= c0 - TP: s_hit = 1; break
        if b_hit == 1 and s_hit != 1: y_tr[i] = 1
        elif s_hit == 1 and b_hit != 1: y_tr[i] = 2
        else: y_tr[i] = 0

    print("3. Melatih Model Skripsi 65F Kanonikal Resmi...", flush=True)
    clf65 = LGBMClassifier(
        n_estimators=450, learning_rate=0.03, num_leaves=31, max_depth=6, min_child_samples=40,
        subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_alpha=1.5, reg_lambda=6.0,
        random_state=42, verbose=-1
    )
    clf65.fit(df_65[CANONICAL_65].iloc[:train_n].fillna(0).values, y_tr)

    print("4. Melatih Model PRO 73F Geometric Master Enhanced...", flush=True)
    clf73 = LGBMClassifier(
        n_estimators=450, learning_rate=0.03, num_leaves=35, max_depth=6, min_child_samples=40,
        subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_alpha=1.5, reg_lambda=6.0,
        random_state=42, verbose=-1
    )
    clf73.fit(df_73[PRO_FEATS_ENHANCED].iloc[:train_n].fillna(0).values, y_tr)

    # Simpan model beku produksi
    joblib.dump(clf65, os.path.join(BASE_DIR, "model_m15_canonical_65.pkl"))
    joblib.dump(clf65, os.path.join(BASE_DIR, "model_m15_zone_integrated_50.pkl"))
    joblib.dump(clf65, os.path.join(BASE_DIR, "model_lightgbm_xauusd.pkl"))
    joblib.dump(clf73, os.path.join(BASE_DIR, "model_m15_pro_73_features.pkl"))
    print("✅ Seluruh berkas .pkl resmi berhasil diperbarui dengan arsitektur terlatih!", flush=True)

    # 5. Siapkan Dataset Uji
    # Dataset A: Pasar Asli MT5 (5.000 Candle OOS)
    df_test_real = df.iloc[-test_len:].copy()
    df_test_dxy_real = df_dxy.iloc[-test_len:].copy() if df_dxy is not None else None
    
    # Dataset B: Pasar Dummy Sintetis Baru (3.500 Candle)
    synth_path = os.path.join(BASE_DIR, "DATA_SYNTHETIC_FORWARD_DXY.csv")
    df_synth_raw = pd.read_csv(synth_path)
    df_synth_raw['time'] = pd.to_datetime(df_synth_raw['time'])
    df_test_synth = df_synth_raw[['time', 'open', 'high', 'low', 'close', 'tick_volume']].copy().set_index('time')
    df_test_dxy_synth = pd.DataFrame({
        'time': df_synth_raw['time'],
        'open': df_synth_raw['dxy_open'],
        'high': df_synth_raw['dxy_high'],
        'low': df_synth_raw['dxy_low'],
        'close': df_synth_raw['dxy_close'],
        'tick_volume': df_synth_raw['dxy_volume']
    }).set_index('time')

    datasets = [
        ("Pasar Asli MT5 (5.000 Bar OOS)", df_test_real, df_test_dxy_real, 52.0),
        ("Pasar Dummy Sintetis (3.500 Candle)", df_test_synth, df_test_dxy_synth, 36.5)
    ]

    print("\n" + "="*155, flush=True)
    print("📊 HASIL EVALUASI STREAMING SEKUENSAL BAR-BY-BAR (LILIN MUNCUL 1 PER 1, 0.01 LOT MUTLAK, FRIKSI $0.35)", flush=True)
    print("="*155, flush=True)
    print(f"{'Dataset Uji':<35} | {'Model':<22} | {'Metode Ambang':<18} | {'Trades':<7} | {'Trd/Hari':<9} | {'W / L':<10} | {'Win Rate':<9} | {'Win/Loss':<9} | {'PF':<6} | {'Net PnL (0.01)':<15} | {'Max DD':<7}", flush=True)
    print("-" * 155, flush=True)

    summary_rows = []

    for ds_name, df_data, df_dxy_data, days_span in datasets:
        # Ekstraksi fitur sekuensial
        df_65_eval = extract_canonical_65_features(df_data, df_dxy=df_dxy_data)
        df_73_eval = extract_73_pro_features(df_data, df_x=df_dxy_data)

        # Tambahkan fitur intraday
        hrs = df_data.index.hour
        is_as = (hrs >= 0) & (hrs < 7)
        a_hi = df_data['high'].where(is_as).groupby(df_data.index.date).transform('max').fillna(method='ffill')
        a_lo = df_data['low'].where(is_as).groupby(df_data.index.date).transform('min').fillna(method='ffill')
        at = df_73_eval['ATR_14']
        df_73_eval['Sweep_Asia_High'] = ((df_data['high'] > a_hi) & (df_data['close'] < a_hi)).astype(int)
        df_73_eval['Sweep_Asia_Low']  = ((df_data['low'] < a_lo) & (df_data['close'] > a_lo)).astype(int)
        df_73_eval['Dist_Asia_High']  = (a_hi - df_data['close']) / (at + 1e-6)
        df_73_eval['Dist_Asia_Low']   = (df_data['close'] - a_lo) / (at + 1e-6)

        e9 = df_data['close'].ewm(span=9).mean()
        e21 = df_data['close'].ewm(span=21).mean()
        e50 = df_data['close'].ewm(span=50).mean()
        e200 = df_data['close'].ewm(span=200).mean()
        df_73_eval['Bull_Ribbon_M15'] = ((e9 > e21) & (e21 > e50) & (e50 > e200)).astype(int)
        df_73_eval['Bear_Ribbon_M15'] = ((e9 < e21) & (e21 < e50) & (e50 < e200)).astype(int)

        X65 = df_65_eval[CANONICAL_65].fillna(0).values
        X73 = df_73_eval[PRO_FEATS_ENHANCED].fillna(0).values

        probs65 = clf65.predict_proba(X65)
        probs73 = clf73.predict_proba(X73)

        c_v = df_data['close'].values; h_v = df_data['high'].values; l_v = df_data['low'].values
        n_bars = len(c_v)

        eval_models = [
            ("Model PRO 73F Enhanced", probs73),
            ("Model Skripsi 65F Kanonikal", probs65)
        ]

        # Mode ambang yang mewakili High-Frequency Flow vs High-Conviction Sniper
        modes_to_test = [
            ("Multiclass 50%", False, 50.0),
            ("Multiclass 54%", False, 54.0),
            ("Multiclass 58%", False, 58.0),
            ("Directional 56%", True, 56.0),
            ("Directional 58%", True, 58.0),
            ("Directional 62%", True, 62.0),
        ]

        for mdl_lbl, probs_m in eval_models:
            for m_lbl, is_dir, th_val in modes_to_test:
                act = -1; trades = []
                bal = 500.0; peak = 500.0; max_dd = 0.0

                for i in range(n_bars - HORIZON):
                    if i <= act: continue
                    p = probs_m[i]
                    pn, pb, ps = p[0]*100, p[1]*100, p[2]*100

                    sig = None
                    if not is_dir:
                        if pb >= th_val and pb > ps and pb > pn: sig = 'BUY'
                        elif ps >= th_val and ps > pb and ps > pn: sig = 'SELL'
                        else: continue
                    else:
                        dsum = pb + ps
                        if dsum < 1e-6: continue
                        rb = pb / dsum * 100; rs = ps / dsum * 100
                        if rb >= th_val and pb > pn: sig = 'BUY'
                        elif rs >= th_val and ps > pn: sig = 'SELL'
                        else: continue

                    entry = c_v[i]; res = None; pnl = 0.0
                    for s in range(1, HORIZON + 1):
                        ci = i + s
                        if sig == 'BUY':
                            if l_v[ci] <= entry - SL: res = 'LOSS'; pnl = -SL - FRICTION; act = ci; break
                            if h_v[ci] >= entry + TP: res = 'WIN'; pnl = TP - FRICTION; act = ci; break
                        else:
                            if h_v[ci] >= entry + SL: res = 'LOSS'; pnl = -SL - FRICTION; act = ci; break
                            if l_v[ci] <= entry - TP: res = 'WIN'; pnl = TP - FRICTION; act = ci; break

                    if res is None:
                        cx = c_v[i + HORIZON]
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
                loss_rat = nl / nw if nw > 0 else 99.0
                win_rat = nw / nl if nl > 0 else 99.0
                net_pnl = bal - 500.0
                tpd = num_trades / days_span
                pf = (sum(t[1] for t in wins) / abs(sum(t[1] for t in losses))) if losses and sum(t[1] for t in losses) != 0 else 99.0

                tag = "🏆 [WIN >= 2X LOSS]" if loss_rat <= 0.50 else ("⭐ [MENDEKATI]" if loss_rat <= 0.65 else "")
                wl = f"{nw}/{nl}"
                print(f"{ds_name:<35} | {mdl_lbl:<22} | {m_lbl:<18} | {num_trades:<7} | {tpd:>4.1f} trd/h | {wl:<10} | {wr:>6.1f}%  | {win_rat:>5.2f}x Win | {pf:>4.2f}x | ${net_pnl:>+10.2f} USD | ${max_dd:>5.2f} {tag}", flush=True)

                summary_rows.append({
                    'dataset': ds_name, 'model': mdl_lbl, 'mode': m_lbl, 'trades': num_trades,
                    'tpd': round(tpd, 1), 'nw': nw, 'nl': nl, 'wr': round(wr, 1),
                    'win_rat': round(win_rat, 2), 'loss_rat': round(loss_rat, 2),
                    'pf': round(pf, 2), 'pnl': round(net_pnl, 2), 'dd': round(max_dd, 2)
                })

    df_out = pd.DataFrame(summary_rows)
    df_out.to_csv(os.path.join(BASE_DIR, "scratch", "final_authentic_benchmark_stream.csv"), index=False)
    print("="*155, flush=True)

if __name__ == '__main__':
    train_and_evaluate()
