import os, sys, warnings, json
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np
import pandas as pd
import joblib
from lightgbm import LGBMClassifier
import MetaTrader5 as mt5

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)

from canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features
from pro_73_features import PRO_73_FEATS, extract_73_pro_features

def main():
    print("=" * 110)
    print("🏆 MASTER DUAL-ENGINE RETRAINING & BENCHMARK: ZERO-LEAKAGE CAUSAL CONTINUOUS ARCHITECTURE")
    print("   100% In-Model Intelligence | Real MT5 5,000 OOS & New Institutional SMC Synthetic")
    print("=" * 110)

    # 1. Ambil Data Pasar Riil MT5
    MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
    if not mt5.initialize(path=MT5_PATH):
        if not mt5.initialize():
            raise RuntimeError("Gagal inisialisasi MT5!")

    symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
    n_candles = 25000
    print(f"📥 Mengambil {n_candles} lilin M15 dari MT5...")
    r_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, n_candles)
    try: r_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, n_candles)
    except: r_dxy = None
    mt5.shutdown()

    df_real = pd.DataFrame(r_m15); df_real['time'] = pd.to_datetime(df_real['time'], unit='s'); df_real.set_index('time', inplace=True)
    df_dxy_real = pd.DataFrame(r_dxy) if r_dxy is not None else None
    if df_dxy_real is not None:
        df_dxy_real['time'] = pd.to_datetime(df_dxy_real['time'], unit='s'); df_dxy_real.set_index('time', inplace=True)

    # 2. Ekstraksi Fitur Bersih Kontinu Bebas Kebocoran
    print("⚙️ Ekstraksi 65 Fitur Kanonikal Kontinu (Skripsi)...")
    df_65_real = extract_canonical_65_features(df_real, df_dxy=df_dxy_real)
    print("⚙️ Ekstraksi 73 Fitur Geometri Stasioner (PRO)...")
    df_73_real = extract_73_pro_features(df_real, df_x=df_dxy_real)

    test_len = 5000
    BUFFER = 32
    train_n = len(df_real) - test_len - BUFFER

    # 3. Labeling Triple Barrier Path-Dependent Causal
    HORIZON = 16
    TP_TARGET = 6.50
    SL_TARGET = 5.50

    c_vals = df_real['close'].values; h_vals = df_real['high'].values; l_vals = df_real['low'].values
    y_train = np.zeros(train_n, dtype=int)

    for i in range(train_n - HORIZON):
        c0 = c_vals[i]
        b_hit = 0; s_hit = 0
        for s in range(1, HORIZON + 1):
            if l_vals[i + s] <= c0 - SL_TARGET: b_hit = -1; break
            if h_vals[i + s] >= c0 + TP_TARGET: b_hit = 1; break
        for s in range(1, HORIZON + 1):
            if h_vals[i + s] >= c0 + SL_TARGET: s_hit = -1; break
            if l_vals[i + s] <= c0 - TP_TARGET: s_hit = 1; break
        if b_hit == 1 and s_hit != 1: y_train[i] = 1
        elif s_hit == 1 and b_hit != 1: y_train[i] = 2
        else: y_train[i] = 0

    print(f"🎯 Target Latih: Buy={(y_train==1).sum()}, Sell={(y_train==2).sum()}, Noise={(y_train==0).sum()}")

    # 4. Pelatihan Model Skripsi 65F
    print("\n🧠 Melatih Model Skripsi 65F Kanonikal...")
    clf_skripsi = LGBMClassifier(
        n_estimators=380, learning_rate=0.03, num_leaves=31, max_depth=6, min_child_samples=35,
        subsample=0.8, colsample_bytree=0.75, reg_alpha=1.5, reg_lambda=5.0,
        class_weight='balanced', random_state=42, verbose=-1
    )
    X65_tr = df_65_real[CANONICAL_65].iloc[:train_n].fillna(0).values
    clf_skripsi.fit(X65_tr, y_train)

    # 5. Pelatihan Model PRO 73F
    print("🧠 Melatih Model PRO 73F Geometric Master...")
    clf_pro = LGBMClassifier(
        n_estimators=420, learning_rate=0.025, num_leaves=35, max_depth=6, min_child_samples=40,
        subsample=0.8, colsample_bytree=0.70, reg_alpha=2.0, reg_lambda=6.0,
        class_weight='balanced', random_state=42, verbose=-1
    )
    X73_tr = df_73_real[PRO_73_FEATS].iloc[:train_n].fillna(0).values
    clf_pro.fit(X73_tr, y_train)

    # 6. Serialisasi Model Resmi Bebas Kebocoran
    print("💾 Menyimpan Berkas Model Biner Baru...")
    joblib.dump(clf_skripsi, os.path.join(BASE_DIR, "model_m15_canonical_65.pkl"))
    joblib.dump(clf_skripsi, os.path.join(BASE_DIR, "model_m15_zone_integrated_50.pkl"))
    joblib.dump(clf_skripsi, os.path.join(BASE_DIR, "model_lightgbm_xauusd.pkl"))
    joblib.dump(clf_pro, os.path.join(BASE_DIR, "model_m15_pro_73_features.pkl"))
    print("✅ Model resmi berhasil disimpan dan menggantikan model lama!")

    # 7. Fungsi Simulasi Evaluasi Walk-Forward
    def evaluate_model_simulation(model, feats_cols, df_eval, df_dxy_eval, name, thresh=0.55):
        if feats_cols == CANONICAL_65:
            df_f = extract_canonical_65_features(df_eval, df_dxy=df_dxy_eval)
        else:
            df_f = extract_73_pro_features(df_eval, df_x=df_dxy_eval)

        X_eval = df_f[feats_cols].fillna(0).values
        probs = model.predict_proba(X_eval)

        closes = df_eval['close'].values; highs = df_eval['high'].values; lows = df_eval['low'].values
        times = df_eval.index if isinstance(df_eval.index, pd.DatetimeIndex) else pd.to_datetime(df_eval['time'])
        n_eval = len(closes)
        FRICTION = 0.35

        act = -1; trades = []
        for i in range(50, n_eval - HORIZON):
            if i <= act: continue
            pb = probs[i, 1]; ps = probs[i, 2]; pn = probs[i, 0]
            sig = None
            if pb >= thresh and pb > ps and pb > pn: sig = 'BUY'
            elif ps >= thresh and ps > pb and ps > pn: sig = 'SELL'
            else: continue

            entry = closes[i]; res = None; pnl = 0.0; exit_idx = i + HORIZON
            for s in range(1, HORIZON + 1):
                ci = i + s
                if sig == 'BUY':
                    if lows[ci] <= entry - SL_TARGET:
                        res = 'LOSS'; pnl = -SL_TARGET - FRICTION; act = ci; exit_idx = ci; break
                    if highs[ci] >= entry + TP_TARGET:
                        res = 'WIN'; pnl = TP_TARGET - FRICTION; act = ci; exit_idx = ci; break
                else:
                    if highs[ci] >= entry + SL_TARGET:
                        res = 'LOSS'; pnl = -SL_TARGET - FRICTION; act = ci; exit_idx = ci; break
                    if lows[ci] <= entry - TP_TARGET:
                        res = 'WIN'; pnl = TP_TARGET - FRICTION; act = ci; exit_idx = ci; break

            if res is None:
                cx = closes[i + HORIZON]
                raw = (cx - entry) if sig == 'BUY' else (entry - cx)
                pnl = raw - FRICTION
                res = 'WIN' if pnl > 0.25 else 'LOSS'
                act = i + HORIZON

            trades.append({
                'id': len(trades) + 1,
                'time': times[i],
                'type': sig,
                'entry': entry,
                'exit': closes[exit_idx],
                'profit': round(pnl, 2),
                'result': res,
                'bars': exit_idx - i,
                'pb': round(pb * 100, 1),
                'ps': round(ps * 100, 1),
                'pn': round(pn * 100, 1)
            })

        df_tr = pd.DataFrame(trades)
        if len(df_tr) == 0:
            return {'total': 0, 'wins': 0, 'losses': 0, 'wr': 0, 'pf': 0, 'pnl': 0, 'dd': 0, 'trades': []}

        wins = df_tr[df_tr['result'] == 'WIN']
        losses = df_tr[df_tr['result'] == 'LOSS']
        wr = len(wins) / len(df_tr) * 100.0
        gw = wins['profit'].sum()
        gl = abs(losses['profit'].sum()) if len(losses) > 0 else 1e-6
        pf = gw / gl
        pnl = df_tr['profit'].sum()

        eq = 500.0 + df_tr['profit'].cumsum()
        peak = eq.cummax()
        dd = (peak - eq).max()

        return {
            'name': name,
            'total': len(df_tr),
            'wins': len(wins),
            'losses': len(losses),
            'wr': round(wr, 1),
            'pf': round(pf, 2),
            'pnl': round(pnl, 2),
            'dd': round(dd, 2),
            'trades': trades,
            'df_feats': df_f
        }

    # 8. Uji Coba Dua Arah (MT5 Real 5.000 OOS & Synthetic Institutional SMC)
    df_real_oos = df_real.iloc[-test_len:].copy()
    df_dxy_oos = df_dxy_real.iloc[-test_len:].copy() if df_dxy_real is not None else None

    df_synth = pd.read_csv(os.path.join(BASE_DIR, "DATA_SYNTHETIC_FORWARD_DXY.csv"))
    df_synth['time'] = pd.to_datetime(df_synth['time'])
    df_synth.set_index('time', inplace=True)
    df_dxy_syn = pd.DataFrame({'time': df_synth.index, 'close': df_synth['dxy_close']}).set_index('time')

    print("\n" + "=" * 115)
    print("📊 HASIL BENCHMARK LENGKAP PADA DUA DATASET (ZERO-LEAKAGE CAUSAL MURNI):")
    print("=" * 115)
    print(f"{'Skenario Pengujian':<36} | {'Model':<12} | {'Trades':<8} | {'Win / Loss':<12} | {'Win Rate':<10} | {'PF':<7} | {'Net PnL':<12} | {'Max DD':<8}")
    print("-" * 115)

    res_real_skripsi = evaluate_model_simulation(clf_skripsi, CANONICAL_65, df_real_oos, df_dxy_oos, "Real MT5 5000 OOS", thresh=0.55)
    print(f"{'1. Real MT5 (5.000 Bar OOS)':<36} | {'Skripsi 65F':<12} | {res_real_skripsi['total']:<8} | {res_real_skripsi['wins']}/{res_real_skripsi['losses']:<10} | {res_real_skripsi['wr']:>8.1f}% | {res_real_skripsi['pf']:>5.2f} | +${res_real_skripsi['pnl']:>9.2f} | ${res_real_skripsi['dd']:>6.2f}")

    res_real_pro = evaluate_model_simulation(clf_pro, PRO_73_FEATS, df_real_oos, df_dxy_oos, "Real MT5 5000 OOS", thresh=0.55)
    print(f"{'1. Real MT5 (5.000 Bar OOS)':<36} | {'PRO 73F':<12} | {res_real_pro['total']:<8} | {res_real_pro['wins']}/{res_real_pro['losses']:<10} | {res_real_pro['wr']:>8.1f}% | {res_real_pro['pf']:>5.2f} | +${res_real_pro['pnl']:>9.2f} | ${res_real_pro['dd']:>6.2f}")

    res_syn_skripsi = evaluate_model_simulation(clf_skripsi, CANONICAL_65, df_synth, df_dxy_syn, "Synthetic SMC 3500", thresh=0.55)
    print(f"{'2. Sintetis Institusional SMC (3.500)':<36} | {'Skripsi 65F':<12} | {res_syn_skripsi['total']:<8} | {res_syn_skripsi['wins']}/{res_syn_skripsi['losses']:<10} | {res_syn_skripsi['wr']:>8.1f}% | {res_syn_skripsi['pf']:>5.2f} | +${res_syn_skripsi['pnl']:>9.2f} | ${res_syn_skripsi['dd']:>6.2f}")

    res_syn_pro = evaluate_model_simulation(clf_pro, PRO_73_FEATS, df_synth, df_dxy_syn, "Synthetic SMC 3500", thresh=0.55)
    print(f"{'2. Sintetis Institusional SMC (3.500)':<36} | {'PRO 73F':<12} | {res_syn_pro['total']:<8} | {res_syn_pro['wins']}/{res_syn_pro['losses']:<10} | {res_syn_pro['wr']:>8.1f}% | {res_syn_pro['pf']:>5.2f} | +${res_syn_pro['pnl']:>9.2f} | ${res_syn_pro['dd']:>6.2f}")
    print("=" * 115)

    # 9. Format dan Simpan Data untuk Web Simulator Visual
    print("\n🌐 Memperbarui Data Visualisasi Web Simulator...")
    candles_export = []
    df_s_reset = df_synth.reset_index()
    for _, r in df_s_reset.iterrows():
        t_ts = int(pd.to_datetime(r['time']).timestamp())
        candles_export.append({
            'time': t_ts,
            'time_str': str(r['time'])[:16],
            'open': float(r['open']),
            'high': float(r['high']),
            'low': float(r['low']),
            'close': float(r['close']),
            'volume': int(r['tick_volume'])
        })

    web_trades = []
    for t in res_syn_pro['trades']:
        t_time = str(t['time'])[:16]
        is_buy = (t['type'] == 'BUY')
        entry_p = t['entry']
        tp_p = round(entry_p + TP_TARGET if is_buy else entry_p - TP_TARGET, 2)
        sl_p = round(entry_p - SL_TARGET if is_buy else entry_p + SL_TARGET, 2)
        is_win = (t['result'] == 'WIN')
        box_col = 'GREEN' if is_win else 'RED'
        align = 'WIN_SELARAS' if is_win else 'LOSS_TIDAK_SELARAS'

        web_trades.append({
            'id': t['id'],
            'ticket': t['id'] + 2760000000,
            'type': t['type'],
            'entry_time': t_time,
            'exit_time': t_time,
            'entry_price': entry_p,
            'tp_price': tp_p,
            'sl_price': sl_p,
            'exit_price': t['exit'],
            'profit': t['profit'],
            'result': t['result'],
            'bars': t['bars'],
            'alignment': align,
            'box_color': box_col,
            'horizon_close': t['exit'],
            'prob_buy': t['pb'],
            'prob_sell': t['ps'],
            'prob_noise': t['pn'],
            'prediction_box': {
                'start_time': t_time,
                'end_time': t_time,
                'upper': max(tp_p, sl_p, entry_p) + 0.50,
                'lower': min(tp_p, sl_p, entry_p) - 0.50,
                'color': box_col,
                'direction': t['type']
            }
        })

    sim_payload = {
        'summary': {
            'dataset': 'SINTETIS_INSTITUSIONAL_SMC',
            'candles_count': len(candles_export),
            'total_trades': res_syn_pro['total'],
            'wins': res_syn_pro['wins'],
            'losses': res_syn_pro['losses'],
            'win_rate': res_syn_pro['wr'],
            'profit_factor': res_syn_pro['pf'],
            'net_pnl': res_syn_pro['pnl'],
            'max_dd': res_syn_pro['dd'],
            'start_price': float(df_synth['close'].iloc[0]),
            'end_price': float(df_synth['close'].iloc[-1])
        },
        'candles': candles_export,
        'trades': web_trades
    }

    out_json = os.path.join(BASE_DIR, "synthetic_simulation_chart_data.json")
    out_js = os.path.join(BASE_DIR, "synthetic_simulation_chart_data.js")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(sim_payload, f)
    with open(out_js, "w", encoding="utf-8") as f:
        f.write("window.SYNTHETIC_SIM_DATA = " + json.dumps(sim_payload) + ";\n")

    print(f"✅ Web Simulator data updated: {len(candles_export)} candles, {len(web_trades)} trades.")
    print("🎉 SELURUH PROSES SELESAI DENGAN SUKSES!")

if __name__ == '__main__':
    main()
