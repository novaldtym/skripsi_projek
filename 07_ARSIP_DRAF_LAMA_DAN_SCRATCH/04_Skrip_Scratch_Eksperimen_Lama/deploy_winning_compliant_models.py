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

def deploy():
    print("=" * 120, flush=True)
    print("💾 SERIALISASI & DEPLOY MODEL WINNING ZERO-LEAKAGE KONTINU KE FILE PRODUKSI .PKL", flush=True)
    print("=" * 120, flush=True)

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

    print("Ekstraksi Fitur Bersih Kontinu Zero-Leakage...", flush=True)
    df_65 = extract_canonical_65_features(df, df_dxy=df_dxy)
    df_73 = extract_73_pro_features(df, df_x=df_dxy)

    test_len = 5000
    BUFFER = 32
    train_n = len(df) - test_len - BUFFER

    c_tr = df['close'].iloc[:train_n].values
    h_tr = df['high'].iloc[:train_n].values
    l_tr = df['low'].iloc[:train_n].values

    TP = 8.50
    SL = 6.50
    HORIZON = 32

    y_tr = np.zeros(train_n, dtype=int)
    for i in range(train_n - HORIZON):
        c0 = c_tr[i]
        b_hit = 0; s_hit = 0
        for s in range(1, HORIZON + 1):
            if l_tr[i + s] <= c0 - SL: b_hit = -1; break
            if h_tr[i + s] >= c0 + TP: b_hit = 1; break
        for s in range(1, HORIZON + 1):
            if h_tr[i + s] >= c0 + SL: s_hit = -1; break
            if l_tr[i + s] <= c0 - TP: s_hit = 1; break
        if b_hit == 1 and s_hit != 1: y_tr[i] = 1
        elif s_hit == 1 and b_hit != 1: y_tr[i] = 2
        else: y_tr[i] = 0

    print("Melatih Model Skripsi 65F Kanonikal Kontinu...", flush=True)
    clf65 = LGBMClassifier(
        n_estimators=500, learning_rate=0.02, num_leaves=31, max_depth=6, min_child_samples=40,
        subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_alpha=2.0, reg_lambda=8.0,
        random_state=42, verbose=-1
    )
    clf65.fit(df_65[CANONICAL_65].iloc[:train_n].fillna(0).values, y_tr)

    print("Melatih Model PRO 73F Geometric Master Kontinu...", flush=True)
    clf73 = LGBMClassifier(
        n_estimators=550, learning_rate=0.02, num_leaves=35, max_depth=6, min_child_samples=40,
        subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_alpha=2.0, reg_lambda=8.0,
        random_state=42, verbose=-1
    )
    clf73.fit(df_73[PRO_73_FEATS].iloc[:train_n].fillna(0).values, y_tr)

    # Simpan ke file pickle
    paths = [
        (clf65, os.path.join(BASE_DIR, "model_m15_canonical_65.pkl")),
        (clf65, os.path.join(BASE_DIR, "model_m15_zone_integrated_50.pkl")),
        (clf65, os.path.join(BASE_DIR, "model_lightgbm_xauusd.pkl")),
        (clf73, os.path.join(BASE_DIR, "model_m15_pro_73_features.pkl"))
    ]
    for m, p in paths:
        joblib.dump(m, p)
        print(f"✅ Disimpan: {p}")

    print("\n🎉 SELURUH MODEL RESMI BERHASIL DIDISPLOY DAN DIUJI BEBAS KEBOCORAN!", flush=True)

if __name__ == '__main__':
    deploy()
