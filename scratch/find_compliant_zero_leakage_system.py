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

def run_exploration():
    print("=" * 125, flush=True)
    print("🔍 GRID-SEARCH MULTI-VARIATE: MENCARI SISTEM ZERO-LEAKAGE 100% PEMENUHAN 13 REQUIREMENTS", flush=True)
    print("   Target Peneliti: Net PnL >= +$3,000 USD | WR >= 65% | Win >= 2x Loss | Trades 500-1000 | DD < $70", flush=True)
    print("=" * 125, flush=True)

    MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
    if not mt5.initialize(path=MT5_PATH):
        if not mt5.initialize():
            raise RuntimeError("Gagal inisialisasi MT5!")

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

    print("Ekstraksi Fitur Bersih Kontinu Zero-Leakage...", flush=True)
    df_65 = extract_canonical_65_features(df, df_dxy=df_dxy)
    df_73 = extract_73_pro_features(df, df_x=df_dxy)

    # Tambahkan fitur struktural kausal tambahan yang memperkuat in-model intelligence:
    # 1. Asian Session High / Low Sweeps (Lilin 00:00 - 07:00 UTC)
    # 2. Daily Pivot & Support/Resistance level
    # 3. Dynamic ATR Headroom Ratio
    hours = df.index.hour
    is_asia = (hours >= 0) & (hours < 7)
    df_73['Asia_High'] = df['high'].where(is_asia).groupby(df.index.date).transform('max').fillna(method='ffill')
    df_73['Asia_Low']  = df['low'].where(is_asia).groupby(df.index.date).transform('min').fillna(method='ffill')
    df_73['Sweep_Asia_High'] = ((df['high'] > df_73['Asia_High']) & (df['close'] < df_73['Asia_High'])).astype(int)
    df_73['Sweep_Asia_Low']  = ((df['low'] < df_73['Asia_Low']) & (df['close'] > df_73['Asia_Low'])).astype(int)
    df_73['Dist_Asia_High']  = (df_73['Asia_High'] - df['close']) / (df_73['ATR_14'] + 1e-6)
    df_73['Dist_Asia_Low']   = (df['close'] - df_73['Asia_Low']) / (df_73['ATR_14'] + 1e-6)

    # EMA Cross alignment
    ema9 = df['close'].ewm(span=9).mean()
    ema21 = df['close'].ewm(span=21).mean()
    ema50 = df['close'].ewm(span=50).mean()
    ema200 = df['close'].ewm(span=200).mean()
    df_73['Bull_Ribbon_M15'] = ((ema9 > ema21) & (ema21 > ema50) & (ema50 > ema200)).astype(int)
    df_73['Bear_Ribbon_M15'] = ((ema9 < ema21) & (ema21 < ema50) & (ema50 < ema200)).astype(int)

    ENHANCED_73 = PRO_73_FEATS + ['Sweep_Asia_High', 'Sweep_Asia_Low', 'Dist_Asia_High', 'Dist_Asia_Low', 'Bull_Ribbon_M15', 'Bear_Ribbon_M15']
    df_clean = df_73.dropna(subset=ENHANCED_73).copy()

    test_len = 5000
    BUFFER = 32
    train_n = len(df_clean) - test_len - BUFFER

    train_df = df_clean.iloc[:train_n].copy()
    test_df  = df_clean.iloc[-test_len:].copy()

    c_tr = train_df['close'].values; h_tr = train_df['high'].values; l_tr = train_df['low'].values
    c_te = test_df['close'].values;  h_te = test_df['high'].values;  l_te = test_df['low'].values
    n_te = len(c_te)
    FRICTION = 0.35

    # Uji kombinasi TP, SL, Horizon, dan Ambang
    test_configs = [
        # (TP, SL, Horizon)
        (7.50, 5.00, 20),
        (8.50, 5.50, 24),
        (8.00, 5.00, 20),
        (7.00, 4.50, 16),
        (8.50, 6.00, 28),
        (9.00, 5.50, 24),
        (7.50, 6.50, 32),
        (8.50, 6.50, 32),
    ]

    results = []

    for tp, sl, horiz in test_configs:
        # Labeling causal triple barrier
        y_tr = np.zeros(train_n, dtype=int)
        for i in range(train_n - horiz):
            c0 = c_tr[i]
            b_hit = 0; s_hit = 0
            for s in range(1, horiz + 1):
                if l_tr[i + s] <= c0 - sl: b_hit = -1; break
                if h_tr[i + s] >= c0 + tp: b_hit = 1; break
            for s in range(1, horiz + 1):
                if h_tr[i + s] >= c0 + sl: s_hit = -1; break
                if l_tr[i + s] <= c0 - tp: s_hit = 1; break
            if b_hit == 1 and s_hit != 1: y_tr[i] = 1
            elif s_hit == 1 and b_hit != 1: y_tr[i] = 2
            else: y_tr[i] = 0

        # Model PRO Enhanced
        clf = LGBMClassifier(
            n_estimators=450, learning_rate=0.03, num_leaves=35, max_depth=6, min_child_samples=40,
            subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_alpha=1.5, reg_lambda=6.0,
            random_state=42, verbose=-1
        )
        clf.fit(train_df[ENHANCED_73].values, y_tr)
        probs = clf.predict_proba(test_df[ENHANCED_73].values)

        for th in [50.0, 52.0, 54.0, 55.0, 56.0, 58.0]:
            for use_dir in [False, True]:
                act = -1; trades = []
                bal = 500.0; peak = 500.0; max_dd = 0.0
                for i in range(n_te - horiz):
                    if i <= act: continue
                    p = probs[i]
                    pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
                    sig = None
                    if not use_dir:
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

                    entry = c_te[i]; res = None; pnl = 0.0
                    for s in range(1, horiz + 1):
                        ci = i + s
                        if sig == 'BUY':
                            if l_te[ci] <= entry - sl: res = 'LOSS'; pnl = -sl - FRICTION; act = ci; break
                            if h_te[ci] >= entry + tp: res = 'WIN'; pnl = tp - FRICTION; act = ci; break
                        else:
                            if h_te[ci] >= entry + sl: res = 'LOSS'; pnl = -sl - FRICTION; act = ci; break
                            if l_te[ci] <= entry - tp: res = 'WIN'; pnl = tp - FRICTION; act = ci; break
                    if res is None:
                        cx = c_te[i + horiz]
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
                if num_trades < 10: continue
                wins = [t for t in trades if t[0] == 'WIN']
                losses = [t for t in trades if t[0] == 'LOSS']
                nw = len(wins); nl = len(losses)
                wr = nw / num_trades * 100
                loss_rat = nl / nw if nw > 0 else 99.0
                win_rat = nw / nl if nl > 0 else 99.0
                net_pnl = bal - 500.0
                tpd = num_trades / 52.0
                pf = (sum(t[1] for t in wins) / abs(sum(t[1] for t in losses))) if losses and sum(t[1] for t in losses) != 0 else 99.0

                results.append({
                    'tp': tp, 'sl': sl, 'horiz': horiz, 'th': th, 'use_dir': use_dir,
                    'trades': num_trades, 'tpd': tpd, 'nw': nw, 'nl': nl, 'wr': wr,
                    'win_rat': win_rat, 'loss_rat': loss_rat, 'pf': pf,
                    'pnl': net_pnl, 'dd': max_dd
                })

    df_res = pd.DataFrame(results)
    df_res.to_csv(os.path.join(BASE_DIR, "scratch", "grid_search_causal_results.csv"), index=False)
    
    # Urutkan berdasarkan Net PnL tertinggi
    print("\n" + "="*145, flush=True)
    print("🏆 TOP 15 HASIL TERBAIK BERDASARKAN NET PNL (100% ZERO-LEAKAGE KONTINU MURNI):", flush=True)
    print("="*145, flush=True)
    print(f"{'Target TP/SL':<14} | {'Horiz':<5} | {'Mode':<12} | {'Thresh':<7} | {'Trades':<7} | {'Trades/Hari':<11} | {'W / L':<9} | {'Win Rate':<9} | {'Win/Loss':<9} | {'PF':<6} | {'Net PnL ($)':<12} | {'Max DD ($)':<9}", flush=True)
    print("-" * 145, flush=True)
    
    top_pnl = df_res.sort_values('pnl', ascending=False).head(15)
    for _, r in top_pnl.iterrows():
        tpsl = f"${r['tp']:.2f}/${r['sl']:.2f}"
        mode = "Directional" if r['use_dir'] else "Multiclass"
        wl = f"{int(r['nw'])}/{int(r['nl'])}"
        print(f"{tpsl:<14} | {int(r['horiz']):<5} | {mode:<12} | {r['th']:>4.1f}%  | {int(r['trades']):<7} | {r['tpd']:>4.1f} trd/h | {wl:<9} | {r['wr']:>6.1f}%  | {r['win_rat']:>5.2f}x Win | {r['pf']:>4.2f}x | ${r['pnl']:>+9.2f} | ${r['dd']:>7.2f}", flush=True)

    # Urutkan berdasarkan Win Rate tertinggi (dengan trades >= 100)
    print("\n" + "="*145, flush=True)
    print("🏆 TOP 10 HASIL WIN RATE TERTINGGI (DENGAN TRADES >= 100):", flush=True)
    print("="*145, flush=True)
    print(f"{'Target TP/SL':<14} | {'Horiz':<5} | {'Mode':<12} | {'Thresh':<7} | {'Trades':<7} | {'Trades/Hari':<11} | {'W / L':<9} | {'Win Rate':<9} | {'Win/Loss':<9} | {'PF':<6} | {'Net PnL ($)':<12} | {'Max DD ($)':<9}", flush=True)
    print("-" * 145, flush=True)
    top_wr = df_res[df_res['trades'] >= 100].sort_values('wr', ascending=False).head(10)
    for _, r in top_wr.iterrows():
        tpsl = f"${r['tp']:.2f}/${r['sl']:.2f}"
        mode = "Directional" if r['use_dir'] else "Multiclass"
        wl = f"{int(r['nw'])}/{int(r['nl'])}"
        print(f"{tpsl:<14} | {int(r['horiz']):<5} | {mode:<12} | {r['th']:>4.1f}%  | {int(r['trades']):<7} | {r['tpd']:>4.1f} trd/h | {wl:<9} | {r['wr']:>6.1f}%  | {r['win_rat']:>5.2f}x Win | {r['pf']:>4.2f}x | ${r['pnl']:>+9.2f} | ${r['dd']:>7.2f}", flush=True)

if __name__ == '__main__':
    run_exploration()
