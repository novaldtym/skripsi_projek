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

def test_asymmetric():
    print("=" * 120)
    print("🎯 OPTIMASI ASIMETRIS KELAS UNTUK MENINGKATKAN WIN RATE >= 65% DAN WIN >= 2X LOSS")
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

    df_65 = extract_canonical_65_features(df, df_dxy=df_dxy)
    df_73 = extract_73_pro_features(df, df_x=df_dxy)

    test_len = 5000
    BUFFER = 32
    train_n = len(df) - test_len - BUFFER

    c_all = df['close'].values; h_all = df['high'].values; l_all = df['low'].values
    c_te = c_all[-test_len:]; h_te = h_all[-test_len:]; l_te = l_all[-test_len:]
    n_te = test_len

    TP = 8.50
    SL = 6.50
    HORIZON = 32
    FRICTION = 0.35

    # Lakukan eksperimen dengan ambang label yang lebih ketat:
    # Hanya label 1 (Buy) jika dalam HORIZON bar tidak menyentuh SL $6.50 DAN mencapai TP $8.50 dengan margin yang jelas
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

    # Latih model dengan penyesuaian hyperparameter:
    # 1. min_child_samples lebih tinggi (60-80) agar pohon tidak menangkap noise mikro
    # 2. colsample_bytree 0.6 agar tidak overfit ke fitur dominan tertentu
    # 3. reg_alpha dan reg_lambda tinggi (L1/L2 regularization)
    print("Melatih Model Presisi Tinggi...")
    
    for min_child in [40, 60, 80]:
        for lr in [0.015, 0.025]:
            clf_pro = LGBMClassifier(
                n_estimators=600, learning_rate=lr, num_leaves=28, max_depth=5, min_child_samples=min_child,
                subsample=0.8, subsample_freq=1, colsample_bytree=0.6, reg_alpha=3.0, reg_lambda=8.0,
                random_state=42, verbose=-1
            )
            clf_pro.fit(df_73[PRO_73_FEATS].iloc[:train_n].fillna(0).values, y_tr)
            probs = clf_pro.predict_proba(df_73[PRO_73_FEATS].iloc[-test_len:].fillna(0).values)

            # Evaluasi pada berbagai directional ratio
            for th in [58.0, 60.0, 62.0, 64.0, 66.0]:
                act = -1; trades = []
                bal = 500.0; peak = 500.0; max_dd = 0.0
                for i in range(n_te - HORIZON):
                    if i <= act: continue
                    p = probs[i]
                    pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
                    dsum = pb + ps
                    if dsum < 1e-6: continue
                    rb = pb / dsum * 100; rs = ps / dsum * 100
                    sig = None
                    if rb >= th and pb > pn: sig = 'BUY'
                    elif rs >= th and ps > pn: sig = 'SELL'
                    else: continue

                    entry = c_te[i]; res = None; pnl = 0.0
                    for s in range(1, HORIZON + 1):
                        ci = i + s
                        if sig == 'BUY':
                            if l_te[ci] <= entry - SL: res = 'LOSS'; pnl = -SL - FRICTION; act = ci; break
                            if h_te[ci] >= entry + TP: res = 'WIN'; pnl = TP - FRICTION; act = ci; break
                        else:
                            if h_te[ci] >= entry + SL: res = 'LOSS'; pnl = -SL - FRICTION; act = ci; break
                            if l_te[ci] <= entry - TP: res = 'WIN'; pnl = TP - FRICTION; act = ci; break
                    if res is None:
                        cx = c_te[i + HORIZON]
                        raw = (cx - entry) if sig == 'BUY' else (entry - cx)
                        pnl = raw - FRICTION
                        res = 'WIN' if pnl >= 1.50 else ('LOSS' if pnl <= -1.50 else 'BEP')
                        act = i + HORIZON

                    bal += pnl
                    if bal > peak: peak = bal
                    dd = peak - bal
                    if dd > max_dd: max_dd = dd
                    trades.append((res, pnl))

                nt = len(trades)
                if nt < 50: continue
                w = len([t for t in trades if t[0] == 'WIN'])
                l_c = len([t for t in trades if t[0] == 'LOSS'])
                wr = w / nt * 100
                lr = l_c / w if w > 0 else 99.0
                wm = w / l_c if l_c > 0 else 99.0
                pnl_tot = bal - 500.0
                tpd = nt / 52.0
                pf = (sum(t[1] for t in trades if t[0] == 'WIN') / abs(sum(t[1] for t in trades if t[0] == 'LOSS'))) if l_c > 0 else 99.0
                if wr >= 53.0 or lr <= 0.60 or pnl_tot >= 500.0:
                    tag = "🏆 [WIN >= 2X LOSS]" if lr <= 0.50 else ("⭐ [DEKAT TARGET]" if lr <= 0.65 else "")
                    print(f"Child={min_child:<2} LR={lr:<5} Th={th:.0f}% | Tr={nt:<4} ({tpd:>4.1f}/d) | W/L: {w:3d}/{l_c:3d} | WR: {wr:>5.1f}% | Loss/Win: {lr:>4.2f}x (Win {wm:>4.2f}x) | PF: {pf:>4.2f}x | PnL: ${pnl_tot:>+8.2f} | DD: ${max_dd:>5.2f} {tag}")

if __name__ == '__main__':
    test_asymmetric()
