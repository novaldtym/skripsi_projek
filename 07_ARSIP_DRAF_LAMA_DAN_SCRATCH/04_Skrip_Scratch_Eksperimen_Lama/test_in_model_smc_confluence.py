import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd, MetaTrader5 as mt5
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)

from canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features
from pro_73_features import PRO_73_FEATS, extract_73_pro_features

def test():
    print("=" * 120)
    print("🧠 EXPERIMENT: IN-MODEL SMC CONFLUENCE & STRUCTURAL PRECISION (ZERO LEAKAGE, 0.01 LOT)")
    print("=" * 120)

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

    print("Ekstraksi Fitur...")
    df_65 = extract_canonical_65_features(df, df_dxy=df_dxy)
    df_73 = extract_73_pro_features(df, df_x=df_dxy)

    test_len = 5000
    BUFFER = 32
    train_n = len(df) - test_len - BUFFER

    c_all = df['close'].values
    h_all = df['high'].values
    l_all = df['low'].values

    TP = 8.50
    SL = 6.50
    HORIZON = 32
    FRICTION = 0.35

    y_train = np.zeros(train_n, dtype=int)
    for i in range(train_n - HORIZON):
        c0 = c_all[i]
        b_hit = 0; s_hit = 0
        for s in range(1, HORIZON + 1):
            if l_all[i + s] <= c0 - SL: b_hit = -1; break
            if h_all[i + s] >= c0 + TP: b_hit = 1; break
        for s in range(1, HORIZON + 1):
            if h_all[i + s] >= c0 + SL: s_hit = -1; break
            if l_all[i + s] <= c0 - TP: s_hit = 1; break
        if b_hit == 1 and s_hit != 1: y_train[i] = 1
        elif s_hit == 1 and b_hit != 1: y_train[i] = 2
        else: y_train[i] = 0

    # Definisikan bobot sampel untuk In-Model Intelligence:
    # Berikan bobot 3.0x pada setup yang memiliki konfluensi SMC (Sweep, FVG, OB, Session)
    # Ini 100% IN-MODEL, pohon keputusan akan memprioritaskan fitur-fitur struktural ini!
    smc_confluence = (
        (df_65['Liquidity_Sweep_High'].iloc[:train_n] == 1) |
        (df_65['Liquidity_Sweep_Low'].iloc[:train_n] == 1) |
        (df_65['Order_Block_Bull'].iloc[:train_n] == 1) |
        (df_65['Order_Block_Bear'].iloc[:train_n] == 1) |
        (df_65['FVG_Bull'].iloc[:train_n] == 1) |
        (df_65['FVG_Bear'].iloc[:train_n] == 1) |
        (df_65['Session_London'].iloc[:train_n] == 1) |
        (df_65['Session_NY'].iloc[:train_n] == 1)
    ).values

    weights = np.where(smc_confluence, 2.5, 0.5)

    print("Melatih Model dengan Sample Weighting SMC In-Model...")
    clf65_w = LGBMClassifier(
        n_estimators=500, learning_rate=0.02, num_leaves=31, max_depth=6, min_child_samples=40,
        subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_alpha=3.0, reg_lambda=8.0,
        random_state=42, verbose=-1
    )
    clf65_w.fit(df_65[CANONICAL_65].iloc[:train_n].fillna(0).values, y_train, sample_weight=weights)

    clf73_w = LGBMClassifier(
        n_estimators=550, learning_rate=0.02, num_leaves=35, max_depth=6, min_child_samples=40,
        subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_alpha=3.0, reg_lambda=8.0,
        random_state=42, verbose=-1
    )
    clf73_w.fit(df_73[PRO_73_FEATS].iloc[:train_n].fillna(0).values, y_train, sample_weight=weights)

    test_65 = df_65[CANONICAL_65].iloc[-test_len:].fillna(0).values
    test_73 = df_73[PRO_73_FEATS].iloc[-test_len:].fillna(0).values

    probs65 = clf65_w.predict_proba(test_65)
    probs73 = clf73_w.predict_proba(test_73)

    c_test = c_all[-test_len:]
    h_test = h_all[-test_len:]
    l_test = l_all[-test_len:]

    print("\n" + "=" * 130)
    print(f"{'Model':<25} | {'Metode Cutoff':<20} | {'Trades':<7} | {'Trd/Hari':<9} | {'W / L':<10} | {'Win Rate':<9} | {'Loss/Win':<9} | {'PF':<6} | {'Net PnL (0.01)':<15} | {'Max DD':<7}")
    print("-" * 130)

    for mdl_name, probs in [("Skripsi 65F (Weighted)", probs65), ("PRO 73F (Weighted)", probs73)]:
        for is_dir, th_val in [(False, 50.0), (False, 52.0), (False, 54.0), (False, 56.0), (True, 56.0), (True, 58.0), (True, 60.0), (True, 62.0), (True, 65.0)]:
            act = -1; trades = []
            bal = 500.0; peak = 500.0; max_dd = 0.0

            for i in range(test_len - HORIZON):
                if i <= act: continue
                p = probs[i]
                pn, pb, ps = p[0]*100, p[1]*100, p[2]*100

                sig = None
                if not is_dir:
                    if pb >= th_val and pb > ps and pb > pn: sig = 1
                    elif ps >= th_val and ps > pb and ps > pn: sig = 2
                else:
                    dir_sum = pb + ps
                    if dir_sum < 1e-6: continue
                    rb = pb / dir_sum * 100
                    rs = ps / dir_sum * 100
                    if rb >= th_val and pb > pn: sig = 1
                    elif rs >= th_val and ps > pn: sig = 2

                if sig is None: continue

                entry = c_test[i]; res = None; pnl = 0.0
                for s in range(1, HORIZON + 1):
                    ci = i + s
                    if sig == 1:
                        if l_test[ci] <= entry - SL: res = 'LOSS'; pnl = -SL - FRICTION; act = ci; break
                        if h_test[ci] >= entry + TP: res = 'WIN'; pnl = TP - FRICTION; act = ci; break
                    else:
                        if h_test[ci] >= entry + SL: res = 'LOSS'; pnl = -SL - FRICTION; act = ci; break
                        if l_test[ci] <= entry - TP: res = 'WIN'; pnl = TP - FRICTION; act = ci; break

                if res is None:
                    cx = c_test[i + HORIZON]
                    raw = (cx - entry) if sig == 1 else (entry - cx)
                    pnl = raw - FRICTION
                    res = 'WIN' if pnl >= 1.5 else ('LOSS' if pnl <= -1.5 else 'BEP')
                    act = i + HORIZON

                bal += pnl
                if bal > peak: peak = bal
                dd = peak - bal
                if dd > max_dd: max_dd = dd
                trades.append((res, pnl))

            num_tr = len(trades)
            if num_tr == 0: continue
            wins = [t for t in trades if t[0] == 'WIN']
            losses = [t for t in trades if t[0] == 'LOSS']
            nw, nl = len(wins), len(losses)
            wr = nw / num_tr * 100
            loss_rat = nl / nw if nw > 0 else 99.0
            win_mult = nw / nl if nl > 0 else 99.0
            pnl_tot = bal - 500.0
            tpd = num_tr / 52.0
            pf = (sum(t[1] for t in wins) / abs(sum(t[1] for t in losses))) if losses and sum(t[1] for t in losses) != 0 else 99.0

            cutoff_lbl = f"{'DirRatio' if is_dir else 'Prob'} >= {th_val:.0f}%"
            tag = "🏆 [WIN >= 2X LOSS]" if loss_rat <= 0.50 else ""
            wl = f"{nw}/{nl}"
            print(f"{mdl_name:<25} | {cutoff_lbl:<20} | {num_tr:<7} | {tpd:>4.1f} t/h | {wl:<10} | {wr:>6.1f}%  | {loss_rat:>5.2f}x ({win_mult:>4.2f}x) | {pf:>4.2f}x | ${pnl_tot:>+10.2f} USD | ${max_dd:>5.2f} {tag}")

if __name__ == '__main__':
    test()
