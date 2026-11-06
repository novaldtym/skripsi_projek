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

def test_selective():
    print("="*120)
    print("EKSPERIMEN SELECTIVE IN-MODEL ALPHA (CLEAN CAUSAL ZERO-LEAKAGE)")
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

    df = pd.DataFrame(r_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
    df_dxy = pd.DataFrame(r_dxy) if r_dxy is not None else None
    if df_dxy is not None:
        df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

    print("Ekstraksi 65 Fitur Continuous Kausal...")
    df_65 = extract_canonical_65_features(df, df_dxy=df_dxy)
    print("Ekstraksi 73 Fitur PRO Continuous Kausal...")
    df_73 = extract_73_pro_features(df, df_x=df_dxy)

    test_len = 5000
    BUFFER = 32
    train_n = len(df) - test_len - BUFFER

    c_vals = df['close'].values; h_vals = df['high'].values; l_vals = df['low'].values

    # Uji beberapa variasi labeling:
    # A. Decisive Alpha (TP $7.50, SL $5.50, MAE max $3.50, Horizon 24)
    # B. Asymmetric Sniper (TP $8.50, SL $5.50, MAE max $4.00, Horizon 28)
    # C. Pure Clean Breakout (TP $7.00, SL $5.00, Horizon 20)
    configs = [
        ("Decisive Alpha (TP 7.50 / SL 5.50 / MAE 3.50)", 7.50, 5.50, 3.50, 24),
        ("High-RR Sniper (TP 8.50 / SL 5.50 / MAE 4.00)", 8.50, 5.50, 4.00, 28),
        ("Standard Clean (TP 7.50 / SL 6.00 / MAE 4.50)", 7.50, 6.00, 4.50, 24),
    ]

    for cfg_name, tp, sl, max_mae, horiz in configs:
        print(f"\n=======================================================")
        print(f"LABELING: {cfg_name}")
        print(f"=======================================================")
        y_train = np.zeros(train_n, dtype=int)
        for i in range(train_n - horiz):
            c0 = c_vals[i]
            # Cek Buy: apakah capai c0+tp dengan drawdown maksimum <= max_mae dan tidak kena sl?
            b_hit = 0; s_hit = 0
            worst_b = 0.0; worst_s = 0.0
            for s in range(1, horiz + 1):
                cur_mae_b = c0 - l_vals[i + s]
                if cur_mae_b > worst_b: worst_b = cur_mae_b
                if worst_b >= sl: b_hit = -1; break
                if h_vals[i + s] >= c0 + tp and worst_b <= max_mae: b_hit = 1; break

            for s in range(1, horiz + 1):
                cur_mae_s = h_vals[i + s] - c0
                if cur_mae_s > worst_s: worst_s = cur_mae_s
                if worst_s >= sl: s_hit = -1; break
                if l_vals[i + s] <= c0 - tp and worst_s <= max_mae: s_hit = 1; break

            if b_hit == 1 and s_hit != 1: y_train[i] = 1
            elif s_hit == 1 and b_hit != 1: y_train[i] = 2
            else: y_train[i] = 0

        n_b = (y_train == 1).sum(); n_s = (y_train == 2).sum(); n_0 = (y_train == 0).sum()
        pct_sig = (n_b + n_s) / train_n * 100
        print(f"Train Distribution: Buy={n_b} ({n_b/train_n*100:.1f}%), Sell={n_s} ({n_s/train_n*100:.1f}%), Noise={n_0} ({n_0/train_n*100:.1f}%) | Sinyal: {pct_sig:.1f}%")

        # Latih Skripsi 65F
        clf65 = LGBMClassifier(
            n_estimators=500, learning_rate=0.02, num_leaves=31, max_depth=6, min_child_samples=40,
            subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_alpha=2.0, reg_lambda=8.0,
            random_state=42, verbose=-1
        )
        clf65.fit(df_65[CANONICAL_65].iloc[:train_n].fillna(0).values, y_train)

        # Latih PRO 73F
        clf73 = LGBMClassifier(
            n_estimators=550, learning_rate=0.02, num_leaves=35, max_depth=6, min_child_samples=40,
            subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_alpha=2.0, reg_lambda=8.0,
            random_state=42, verbose=-1
        )
        clf73.fit(df_73[PRO_73_FEATS].iloc[:train_n].fillna(0).values, y_train)

        pr65 = clf65.predict_proba(df_65[CANONICAL_65].iloc[-test_len:].fillna(0).values)
        pr73 = clf73.predict_proba(df_73[PRO_73_FEATS].iloc[-test_len:].fillna(0).values)

        c_test = df['close'].iloc[-test_len:].values
        h_test = df['high'].iloc[-test_len:].values
        l_test = df['low'].iloc[-test_len:].values
        n_t = len(c_test)
        FRICTION = 0.35

        for mdl_name, pr in [("Skripsi 65F", pr65), ("PRO 73F", pr73)]:
            print(f"\n--- {mdl_name} ---")
            for th in [40.0, 45.0, 50.0, 52.0, 55.0]:
                act = -1; trades = []
                bal = 500.0; peak = 500.0; max_dd = 0.0
                for i in range(n_t - horiz):
                    if i <= act: continue
                    p = pr[i]
                    pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
                    sig = None
                    if pb >= th and pb > ps and pb > pn: sig = 'BUY'
                    elif ps >= th and ps > pb and ps > pn: sig = 'SELL'
                    else: continue

                    entry = c_test[i]; res = None; pnl = 0.0
                    for s in range(1, horiz + 1):
                        ci = i + s
                        if sig == 'BUY':
                            if l_test[ci] <= entry - sl: res = 'LOSS'; pnl = -sl - FRICTION; act = ci; break
                            if h_test[ci] >= entry + tp: res = 'WIN'; pnl = tp - FRICTION; act = ci; break
                        else:
                            if h_test[ci] >= entry + sl: res = 'LOSS'; pnl = -sl - FRICTION; act = ci; break
                            if l_test[ci] <= entry - tp: res = 'WIN'; pnl = tp - FRICTION; act = ci; break
                    if res is None:
                        cx = c_test[i + horiz]
                        raw = (cx - entry) if sig == 'BUY' else (entry - cx)
                        pnl = raw - FRICTION
                        res = 'WIN' if pnl >= 1.50 else ('LOSS' if pnl <= -1.50 else 'BEP')
                        act = i + horiz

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
                tpd = num_trades / 52.0
                pf = (sum(t[1] for t in wins) / abs(sum(t[1] for t in losses))) if losses and sum(t[1] for t in losses) != 0 else 99.0

                print(f"[Thresh {th:>4.1f}%] Trades: {num_trades:4d} ({tpd:4.1f}/d) | W/L: {nw:3d}/{nl:3d} | WR: {wr:5.1f}% | Loss/Win: {loss_rat:4.2f}x (Win {win_rat:4.2f}x) | PF: {pf:4.2f}x | Net PnL: ${net_pnl:+8.2f} | Max DD: ${max_dd:5.2f}")

if __name__ == '__main__':
    test_selective()
