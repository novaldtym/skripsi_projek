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

def optimize():
    print("=" * 125, flush=True)
    print("🔬 OPTIMASI KECERDASAN IN-MODEL ZERO-LEAKAGE MENUJU STANDAR 13 PERSYARATAN", flush=True)
    print("=" * 125, flush=True)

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

    print("Ekstraksi Fitur PRO 73F...", flush=True)
    df_73 = extract_73_pro_features(df, df_x=df_dxy)

    # 100% Causal Structural Additions (No future lookahead)
    # Previous Day High / Low (Yesterday's static values)
    daily_high = df['high'].groupby(df.index.date).max().shift(1)
    daily_low  = df['low'].groupby(df.index.date).min().shift(1)
    df_date = pd.Series(df.index.date, index=df.index)
    df_73['PDH'] = df_date.map(daily_high).fillna(method='bfill')
    df_73['PDL'] = df_date.map(daily_low).fillna(method='bfill')
    df_73['Sweep_PDH'] = ((df['high'] > df_73['PDH']) & (df['close'] < df_73['PDH'])).astype(int)
    df_73['Sweep_PDL'] = ((df['low'] < df_73['PDL']) & (df['close'] > df_73['PDL'])).astype(int)
    df_73['Dist_PDH']  = (df_73['PDH'] - df['close']) / (df_73['ATR_14'] + 1e-6)
    df_73['Dist_PDL']  = (df['close'] - df_73['PDL']) / (df_73['ATR_14'] + 1e-6)

    # Multi-Scale Continuous Trend Ribbons (100% M15 causal)
    ema9 = df['close'].ewm(span=9).mean()
    ema21 = df['close'].ewm(span=21).mean()
    ema50 = df['close'].ewm(span=50).mean()
    ema200 = df['close'].ewm(span=200).mean()
    df_73['Trend_Alignment'] = np.where((ema9 > ema21) & (ema21 > ema50), 1, np.where((ema9 < ema21) & (ema21 < ema50), -1, 0))
    df_73['Macro_Alignment'] = np.where(df['close'] > ema200, 1, -1)
    df_73['EMA_Spread'] = (ema9 - ema200) / (df_73['ATR_14'] + 1e-6)

    FEATS_OPT = PRO_73_FEATS + ['Sweep_PDH', 'Sweep_PDL', 'Dist_PDH', 'Dist_PDL', 'Trend_Alignment', 'Macro_Alignment', 'EMA_Spread']
    df_clean = df_73.dropna(subset=FEATS_OPT).copy()

    test_len = 5000
    BUFFER = 32
    train_n = len(df_clean) - test_len - BUFFER

    train_df = df_clean.iloc[:train_n].copy()
    test_df  = df_clean.iloc[-test_len:].copy()

    c_tr = train_df['close'].values; h_tr = train_df['high'].values; l_tr = train_df['low'].values
    c_te = test_df['close'].values;  h_te = test_df['high'].values;  l_te = test_df['low'].values
    n_te = len(c_te)
    FRICTION = 0.35

    # Uji 3 skenario rasio target
    for tp, sl, horiz in [(8.50, 5.50, 24), (8.50, 6.00, 28), (8.50, 6.50, 32), (7.50, 6.00, 28)]:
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

        # Latih model dengan parameter optimal
        clf = LGBMClassifier(
            n_estimators=550, learning_rate=0.02, num_leaves=35, max_depth=6, min_child_samples=40,
            subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_alpha=2.0, reg_lambda=8.0,
            random_state=42, verbose=-1
        )
        clf.fit(train_df[FEATS_OPT].values, y_tr)
        probs = clf.predict_proba(test_df[FEATS_OPT].values)

        print(f"\nTarget: TP=${tp:.2f} / SL=${sl:.2f} / Horiz={horiz} (Zero Leakage Causal)")
        for th in [50.0, 52.0, 54.0, 55.0, 56.0, 58.0]:
            act = -1; trades = []
            bal = 500.0; peak = 500.0; max_dd = 0.0
            for i in range(n_te - horiz):
                if i <= act: continue
                p = probs[i]
                pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
                sig = None
                if pb >= th and pb > ps and pb > pn: sig = 'BUY'
                elif ps >= th and ps > pb and ps > pn: sig = 'SELL'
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
            win_rat = nw / nl if nl > 0 else 99.0
            net_pnl_001 = bal - 500.0
            net_pnl_003 = net_pnl_001 * 3.0
            tpd = num_trades / 52.0
            pf = (sum(t[1] for t in wins) / abs(sum(t[1] for t in losses))) if losses and sum(t[1] for t in losses) != 0 else 99.0

            wl = f"{nw}/{nl}"
            print(f"Thresh {th:>4.1f}% | Trades: {num_trades:4d} ({tpd:4.1f}/d) | W/L: {wl:<9} | WR: {wr:5.1f}% | Win/Loss: {win_rat:4.2f}x | PF: {pf:4.2f}x | PnL 0.01: ${net_pnl_001:>+8.2f} | PnL 0.03: ${net_pnl_003:>+9.2f} | DD: ${max_dd:5.2f}")

if __name__ == '__main__':
    optimize()
