import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
import MetaTrader5 as mt5

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)

from canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features
from pro_73_features import PRO_73_FEATS, extract_73_pro_features

def test_causal():
    print("="*120)
    print("ANALISIS EMPIRIS MODEL KAUSAL CONTINUOUS ZERO-LEAKAGE (UNWEIGHTED & DIRECTIONAL)")
    print("="*120)

    MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
    if not mt5.initialize(path=MT5_PATH):
        if not mt5.initialize():
            raise RuntimeError("Gagal MT5")

    symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
    n_candles = 25000
    r_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, n_candles)
    try: r_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, n_candles)
    except: r_dxy = None
    mt5.shutdown()

    df_real = pd.DataFrame(r_m15); df_real['time'] = pd.to_datetime(df_real['time'], unit='s'); df_real.set_index('time', inplace=True)
    df_dxy_real = pd.DataFrame(r_dxy) if r_dxy is not None else None
    if df_dxy_real is not None:
        df_dxy_real['time'] = pd.to_datetime(df_dxy_real['time'], unit='s'); df_dxy_real.set_index('time', inplace=True)

    print("Ekstraksi fitur continuous kausal...")
    df_65 = extract_canonical_65_features(df_real, df_dxy=df_dxy_real)
    df_73 = extract_73_pro_features(df_real, df_x=df_dxy_real)

    test_len = 5000
    BUFFER = 32
    train_n = len(df_real) - test_len - BUFFER

    # Labeling
    for tp, sl, horizon in [(8.50, 6.50, 32), (7.50, 6.50, 32), (7.50, 5.50, 24)]:
        print(f"\n=======================================================")
        print(f"EVALUASI DENGAN TARGET: TP=${tp:.2f} / SL=${sl:.2f} / HORIZON={horizon}")
        print(f"=======================================================")
        c_vals = df_real['close'].values; h_vals = df_real['high'].values; l_vals = df_real['low'].values
        y_train = np.zeros(train_n, dtype=int)
        for i in range(train_n - horizon):
            c0 = c_vals[i]
            b_hit = 0; s_hit = 0
            for s in range(1, horizon + 1):
                if l_vals[i + s] <= c0 - sl: b_hit = -1; break
                if h_vals[i + s] >= c0 + tp: b_hit = 1; break
            for s in range(1, horizon + 1):
                if h_vals[i + s] >= c0 + sl: s_hit = -1; break
                if l_vals[i + s] <= c0 - tp: s_hit = 1; break
            if b_hit == 1 and s_hit != 1: y_train[i] = 1
            elif s_hit == 1 and b_hit != 1: y_train[i] = 2
            else: y_train[i] = 0

        print(f"Class counts train: Buy={(y_train==1).sum()}, Sell={(y_train==2).sum()}, Noise={(y_train==0).sum()}")

        # Train both models without class_weight
        clf65 = LGBMClassifier(
            n_estimators=500, learning_rate=0.02, num_leaves=31, max_depth=6, min_child_samples=40,
            subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_alpha=2.0, reg_lambda=8.0,
            random_state=42, verbose=-1
        )
        clf65.fit(df_65[CANONICAL_65].iloc[:train_n].fillna(0).values, y_train)

        clf73 = LGBMClassifier(
            n_estimators=550, learning_rate=0.02, num_leaves=35, max_depth=6, min_child_samples=40,
            subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_alpha=2.0, reg_lambda=8.0,
            random_state=42, verbose=-1
        )
        clf73.fit(df_73[PRO_73_FEATS].iloc[:train_n].fillna(0).values, y_train)

        # Predict OOS
        probs65 = clf65.predict_proba(df_65[CANONICAL_65].iloc[-test_len:].fillna(0).values)
        probs73 = clf73.predict_proba(df_73[PRO_73_FEATS].iloc[-test_len:].fillna(0).values)

        test_df = df_real.iloc[-test_len:].copy()
        c_test = test_df['close'].values; h_test = test_df['high'].values; l_test = test_df['low'].values
        n_t = len(c_test)
        FRICTION = 0.35

        for mdl_name, pr in [("Skripsi 65F", probs65), ("PRO 73F", probs73)]:
            print(f"\n--- Model: {mdl_name} ---")
            for mode, th in [
                ("Multiclass", 52.0), ("Multiclass", 54.0), ("Multiclass", 56.0), ("Multiclass", 58.0), ("Multiclass", 60.0),
                ("Directional", 56.0), ("Directional", 58.0), ("Directional", 60.0), ("Directional", 62.0)
            ]:
                act = -1; trades = []
                bal = 500.0; peak = 500.0; max_dd = 0.0
                for i in range(n_t - horizon):
                    if i <= act: continue
                    p = pr[i]
                    pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
                    sig = None
                    if mode == "Multiclass":
                        if pb >= th and pb > ps and pb > pn: sig = 'BUY'
                        elif ps >= th and ps > pb and ps > pn: sig = 'SELL'
                        else: continue
                    else:
                        dsum = pb + ps
                        if dsum < 1e-6: continue
                        rb = pb / dsum * 100; rs = ps / dsum * 100
                        if rb >= th and pb > pn: sig = 'BUY'
                        elif rs >= th and ps > pn: sig = 'SELL'
                        else: continue

                    entry = c_test[i]; res = None; pnl = 0.0
                    for s in range(1, horizon + 1):
                        ci = i + s
                        if sig == 'BUY':
                            if l_test[ci] <= entry - sl: res = 'LOSS'; pnl = -sl - FRICTION; act = ci; break
                            if h_test[ci] >= entry + tp: res = 'WIN'; pnl = tp - FRICTION; act = ci; break
                        else:
                            if h_test[ci] >= entry + sl: res = 'LOSS'; pnl = -sl - FRICTION; act = ci; break
                            if l_test[ci] <= entry - tp: res = 'WIN'; pnl = tp - FRICTION; act = ci; break
                    if res is None:
                        cx = c_test[i + horizon]
                        raw = (cx - entry) if sig == 'BUY' else (entry - cx)
                        pnl = raw - FRICTION
                        res = 'WIN' if pnl >= 2.0 else ('LOSS' if pnl <= -2.0 else 'BEP')
                        act = i + horizon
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
                win_ratio = nw / nl if nl > 0 else 99.0
                net_pnl = bal - 500.0
                tpd = num_trades / 52.0
                pf = (sum(t[1] for t in wins) / abs(sum(t[1] for t in losses))) if losses and sum(t[1] for t in losses) != 0 else 99.0

                req_status = "LULUS" if (net_pnl >= 3000.0 and wr >= 65.0 and win_ratio >= 2.0 and max_dd <= 70.0) else "Evaluasi"
                print(f"[{mode} {th:.1f}%] Trades: {num_trades:4d} ({tpd:4.1f}/d) | W/L: {nw:3d}/{nl:3d} | WR: {wr:5.1f}% | Loss/Win: {loss_rat:4.2f}x (Win {win_ratio:4.2f}x) | PF: {pf:4.2f}x | Net PnL: ${net_pnl:+8.2f} | Max DD: ${max_dd:5.2f} | {req_status}")

if __name__ == "__main__":
    test_causal()
