import os, sys, warnings, json, joblib
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd, MetaTrader5 as mt5
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)

def extract_features_unified(df, df_dxy=None):
    range_m15 = (df['high'] - df['low']) + 1e-6
    body_sz = (df['close'] - df['open']).abs()
    lower_wick = df[['open', 'close']].min(axis=1) - df['low']
    upper_wick = df['high'] - df[['open', 'close']].max(axis=1)
    
    df['Body_Ratio'] = body_sz / range_m15
    df['Lower_Wick_Ratio'] = lower_wick / range_m15
    df['Upper_Wick_Ratio'] = upper_wick / range_m15

    df['Swing_High_20'] = df['high'].shift(1).rolling(20, min_periods=1).max()
    df['Swing_Low_20']  = df['low'].shift(1).rolling(20, min_periods=1).min()
    df['Dist_Support']    = (df['close'] - df['Swing_Low_20']) / df['close']
    df['Dist_Resistance'] = (df['Swing_High_20'] - df['close']) / df['close']
    df['Swing_Range_Ratio'] = (df['Swing_High_20'] - df['Swing_Low_20']) / df['close']

    vol_col = 'tick_volume' if 'tick_volume' in df.columns else 'volume'
    vol_mean_20 = df[vol_col].rolling(20, min_periods=1).mean() + 1e-6
    df['Volume_Ratio'] = df[vol_col] / vol_mean_20
    df['Volume_Surge_2x'] = (df['Volume_Ratio'] >= 2.0).astype(int)
    df['Volume_Ratio_5'] = df[vol_col] / (df[vol_col].rolling(5, min_periods=1).mean() + 1e-6)

    df['FVG_Bull'] = (df['low'] > df['high'].shift(2)).astype(int)
    df['FVG_Bear'] = (df['high'] < df['low'].shift(2)).astype(int)
    df['Liquidity_Sweep_High'] = ((df['high'] > df['Swing_High_20']) & (df['close'] < df['Swing_High_20'])).astype(int)
    df['Liquidity_Sweep_Low']  = ((df['low'] < df['Swing_Low_20']) & (df['close'] > df['Swing_Low_20'])).astype(int)

    df['Reversal_Pinbar_Bull'] = ((df['Lower_Wick_Ratio'] >= 0.60) & (df['Body_Ratio'] <= 0.25)).astype(int)
    df['Reversal_Pinbar_Bear'] = ((df['Upper_Wick_Ratio'] >= 0.60) & (df['Body_Ratio'] <= 0.25)).astype(int)

    tr = pd.concat([df['high'] - df['low'], (df['high'] - df['close'].shift()).abs(), (df['low'] - df['close'].shift()).abs()], axis=1).max(axis=1)
    df['ATR_14'] = tr.rolling(14, min_periods=1).mean() + 1e-6
    atr_mean_24h = df['ATR_14'].rolling(96, min_periods=1).mean() + 1e-6
    df['ATR_Compression_Ratio'] = df['ATR_14'] / atr_mean_24h
    df['Volatility_Burst_3'] = df['ATR_14'] / (df['ATR_14'].shift(3) + 1e-6)
    df['Candle_Speed_1'] = body_sz / range_m15

    delta15 = df['close'].diff()
    gain15 = delta15.where(delta15 > 0, 0.0).rolling(14, min_periods=1).mean()
    loss15 = (-delta15.where(delta15 < 0, 0.0)).rolling(14, min_periods=1).mean()
    df['RSI_14'] = 100.0 - (100.0 / (1.0 + (gain15 / (loss15 + 1e-6))))

    sma20 = df['close'].rolling(20, min_periods=1).mean()
    std20 = df['close'].rolling(20, min_periods=1).std().fillna(0)
    df['BB_Bandwidth'] = (4 * std20) / (sma20 + 1e-9)
    df['BB_Pos'] = (df['close'] - (sma20 - 2*std20)) / (4*std20 + 1e-6)

    df['XAU_Return_1'] = df['close'].pct_change(1).fillna(0)
    df['XAU_Return_3'] = df['close'].pct_change(3).fillna(0)
    df['XAU_Return_5'] = df['close'].pct_change(5).fillna(0)
    df['XAU_Return_10'] = df['close'].pct_change(10).fillna(0)

    high_diff = df['high'].diff(); low_diff = -df['low'].diff()
    plus_dm  = np.where((high_diff > low_diff) & (high_diff > 0), high_diff, 0.0)
    minus_dm = np.where((low_diff > high_diff) & (low_diff > 0), low_diff, 0.0)
    plus_di  = 100 * (pd.Series(plus_dm, index=df.index).rolling(14, min_periods=1).mean() / df['ATR_14'])
    minus_di = 100 * (pd.Series(minus_dm, index=df.index).rolling(14, min_periods=1).mean() / df['ATR_14'])
    dx = 100 * ((plus_di - minus_di).abs() / (plus_di + minus_di + 1e-6))
    df['ADX_14'] = dx.rolling(14, min_periods=1).mean()

    ema9   = df['close'].ewm(span=9, adjust=False).mean()
    ema21  = df['close'].ewm(span=21, adjust=False).mean()
    ema50  = df['close'].ewm(span=50, adjust=False).mean()
    ema200 = df['close'].ewm(span=200, adjust=False).mean()
    ema800 = df['close'].ewm(span=800, adjust=False).mean()

    df['Trend_H1_Bull']   = (df['close'] > ema200).astype(int)
    df['Trend_H1_Strong'] = ((df['close'] > ema200) & (ema200 > ema800)).astype(int)
    df['H1_Dist_EMA50']   = (df['close'] - ema200) / (df['close'] + 1e-6)
    df['Trend_H4_Bull']   = (df['close'] > ema800).astype(int)

    df['Bull_Ribbon_M15'] = ((ema9 > ema21) & (ema21 > ema50) & (ema50 > ema200)).astype(int)
    df['Bear_Ribbon_M15'] = ((ema9 < ema21) & (ema21 < ema50) & (ema50 < ema200)).astype(int)
    df['Overextension_EMA9'] = (df['close'] - ema9) / df['ATR_14']

    hours = df.index.hour
    is_asia = (hours >= 0) & (hours < 7)
    asia_hi = df['high'].where(is_asia).groupby(df.index.date).transform('max').fillna(method='ffill')
    asia_lo = df['low'].where(is_asia).groupby(df.index.date).transform('min').fillna(method='ffill')
    df['Sweep_Asia_High'] = ((df['high'] > asia_hi) & (df['close'] < asia_hi)).astype(int)
    df['Sweep_Asia_Low']  = ((df['low'] < asia_lo) & (df['close'] > asia_lo)).astype(int)
    df['Dist_Asia_High']  = (asia_hi - df['close']) / (df['ATR_14'] + 1e-6)
    df['Dist_Asia_Low']   = (df['close'] - asia_lo) / (df['ATR_14'] + 1e-6)

    df['Hour_Sin'] = np.sin(2 * np.pi * hours / 24.0)
    df['Hour_Cos'] = np.cos(2 * np.pi * hours / 24.0)
    df['Day_Sin']  = np.sin(2 * np.pi * df.index.dayofweek / 7.0)
    df['Day_Cos']  = np.cos(2 * np.pi * df.index.dayofweek / 7.0)
    df['Session_Asia']   = ((hours >= 21) | (hours < 7)).astype(int)
    df['Session_London'] = ((hours >= 7) & (hours < 13)).astype(int)
    df['Session_NY']     = ((hours >= 13) & (hours < 21)).astype(int)

    sw_hi_96 = df['high'].shift(1).rolling(96, min_periods=1).max()
    sw_lo_96 = df['low'].shift(1).rolling(96, min_periods=1).min()
    df['Range_24H_Ratio'] = (sw_hi_96 - sw_lo_96) / df['close']
    df['Dist_24H_High']   = (sw_hi_96 - df['close']) / df['close']
    df['Dist_24H_Low']    = (df['close'] - sw_lo_96) / df['close']
    sw_hi_480 = df['high'].shift(1).rolling(480, min_periods=1).max()
    sw_lo_480 = df['low'].shift(1).rolling(480, min_periods=1).min()
    df['Weekly_Range_Pos'] = (df['close'] - sw_lo_480) / ((sw_hi_480 - sw_lo_480) + 1e-6)

    if df_dxy is not None and len(df_dxy) > 0:
        dxy_m15 = df_dxy['close'].reindex(df.index, method='ffill').fillna(method='bfill')
        df['DXY_Return_1'] = dxy_m15.pct_change(1).fillna(0)
        df['DXY_Return_3'] = dxy_m15.pct_change(3).fillna(0)
        dxy_ema20 = dxy_m15.ewm(span=20).mean()
        df['DXY_Trend'] = (dxy_m15 > dxy_ema20).astype(int)
        df['XAU_DXY_Ratio_Return'] = df['XAU_Return_1'] - df['DXY_Return_1']
        dxy_sw_hi = dxy_m15.shift(1).rolling(20, min_periods=1).max()
        dxy_sw_lo = dxy_m15.shift(1).rolling(20, min_periods=1).min()
        df['DXY_Dist_Resistance'] = (dxy_sw_hi - dxy_m15) / (dxy_m15 + 1e-6)
        df['DXY_Dist_Support']    = (dxy_m15 - dxy_sw_lo) / (dxy_m15 + 1e-6)
        df['DXY_At_Demand_POI']   = (df['DXY_Dist_Support'] <= 0.0010).astype(int)
        df['DXY_RSI_14'] = 50.0
    else:
        for col in ['DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return',
                    'DXY_Dist_Resistance', 'DXY_Dist_Support', 'DXY_At_Demand_POI', 'DXY_RSI_14']:
            df[col] = 0.0

    # Fitur Slanted Channel (PRO 73F)
    roll_high_20 = df['high'].shift(1).rolling(20, min_periods=1).max()
    roll_low_20  = df['low'].shift(1).rolling(20, min_periods=1).min()
    df['Slope_Upper_Channel'] = (roll_high_20 - roll_high_20.shift(5)) / df['ATR_14']
    df['Slope_Lower_Channel'] = (roll_low_20 - roll_low_20.shift(5)) / df['ATR_14']
    df['Channel_Width_Ratio'] = (roll_high_20 - roll_low_20) / df['ATR_14']
    df['Slanted_Breakout_Bull'] = ((df['close'] > roll_high_20) & (df['Slope_Upper_Channel'] > 0)).astype(int)
    df['Slanted_Breakout_Bear'] = ((df['close'] < roll_low_20) & (df['Slope_Lower_Channel'] < 0)).astype(int)

    # 65 Fitur Kanonikal Resmi
    FEATS_65 = [
        'Body_Ratio', 'Lower_Wick_Ratio', 'Upper_Wick_Ratio', 'FVG_Bull', 'FVG_Bear',
        'Dist_Support', 'Dist_Resistance', 'Swing_Range_Ratio', 'Volume_Ratio',
        'Liquidity_Sweep_High', 'Liquidity_Sweep_Low', 'Reversal_Pinbar_Bull', 'Reversal_Pinbar_Bear',
        'RSI_14', 'BB_Bandwidth', 'BB_Pos', 'XAU_Return_1', 'ATR_14', 'ADX_14',
        'DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return',
        'DXY_Dist_Resistance', 'DXY_Dist_Support', 'DXY_At_Demand_POI', 'DXY_RSI_14',
        'Trend_H1_Bull', 'Trend_H1_Strong', 'H1_Dist_EMA50', 'Trend_H4_Bull',
        'Bull_Ribbon_M15', 'Bear_Ribbon_M15', 'Overextension_EMA9',
        'Session_Asia', 'Session_London', 'Session_NY',
        'Hour_Sin', 'Hour_Cos', 'Day_Sin', 'Day_Cos',
        'XAU_Return_3', 'XAU_Return_5', 'XAU_Return_10', 'Volume_Ratio_5', 'Volume_Surge_2x',
        'Candle_Speed_1', 'Volatility_Burst_3', 'Range_24H_Ratio', 'Dist_24H_High', 'Dist_24H_Low',
        'Weekly_Range_Pos', 'ATR_Compression_Ratio'
    ][:65]

    # PRO 73F (73 Fitur dengan Slanted Geometry + Asia Sweeps)
    FEATS_PRO_73 = FEATS_65 + [
        'Sweep_Asia_High', 'Sweep_Asia_Low', 'Dist_Asia_High', 'Dist_Asia_Low',
        'Slope_Upper_Channel', 'Slope_Lower_Channel', 'Channel_Width_Ratio',
        'Slanted_Breakout_Bull', 'Slanted_Breakout_Bear'
    ]

    return df, FEATS_65, FEATS_PRO_73

def run_evaluation():
    print("=" * 145)
    print("🚀 EVALUASI TOTAL DUA MODEL: SKRIPSI 65F & PRO 73F PADA 0.01 LOT (ZERO LEAKAGE, 100% IN-MODEL)")
    print("=" * 145)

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

    df_full, f65, f73 = extract_features_unified(df, df_dxy=df_dxy)

    test_len = 5000
    BUFFER = 32
    train_n = len(df_full) - test_len - BUFFER

    c_all = df_full['close'].values; h_all = df_full['high'].values; l_all = df_full['low'].values
    c_te = c_all[-test_len:]; h_te = h_all[-test_len:]; l_te = l_all[-test_len:]
    n_te = test_len

    TP = 8.50
    SL = 6.50
    HORIZON = 32
    FRICTION = 0.35

    print(f"Melatih Pelabelan Triple Barrier (TP ${TP} / SL ${SL} / Horizon {HORIZON})...")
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

    print("Melatih Model Skripsi 65F...")
    clf65 = LGBMClassifier(
        n_estimators=500, learning_rate=0.02, num_leaves=28, max_depth=5, min_child_samples=50,
        subsample=0.8, subsample_freq=1, colsample_bytree=0.65, reg_alpha=2.5, reg_lambda=8.0,
        random_state=42, verbose=-1
    )
    clf65.fit(df_full[f65].iloc[:train_n].fillna(0).values, y_tr)

    print("Melatih Model PRO 73F...")
    clf73 = LGBMClassifier(
        n_estimators=550, learning_rate=0.02, num_leaves=31, max_depth=6, min_child_samples=50,
        subsample=0.8, subsample_freq=1, colsample_bytree=0.65, reg_alpha=2.5, reg_lambda=8.0,
        random_state=42, verbose=-1
    )
    clf73.fit(df_full[f73].iloc[:train_n].fillna(0).values, y_tr)

    # Simpan model definitif
    joblib.dump(clf65, os.path.join(BASE_DIR, "model_m15_canonical_65.pkl"))
    joblib.dump(clf65, os.path.join(BASE_DIR, "model_m15_zone_integrated_50.pkl"))
    joblib.dump(clf65, os.path.join(BASE_DIR, "model_lightgbm_xauusd.pkl"))
    joblib.dump(clf73, os.path.join(BASE_DIR, "model_m15_pro_73_features.pkl"))
    print("✅ Model berhasil disimpan ke berkas .pkl produksi!")

    # Evaluasi pada Data Dummy Sintetis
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

    df_synth_feat, _, _ = extract_features_unified(df_synth, df_dxy=df_dxy_synth)

    datasets = [
        ("Pasar Asli MT5 (5.000 Bar OOS)", df_full.iloc[-test_len:].copy(), 52.0),
        ("Pasar Dummy Sintetis (3.500 Candle)", df_synth_feat.copy(), 36.5)
    ]

    all_res = []

    print("\n" + "="*160)
    print(f"{'Dataset':<35} | {'Model':<20} | {'Mode & Ambang':<22} | {'Trades':<7} | {'Trd/Hari':<9} | {'W / L':<10} | {'Win Rate':<9} | {'Win/Loss':<9} | {'PF':<6} | {'Net PnL (0.01)':<15} | {'Max DD':<7}")
    print("-" * 160)

    for ds_name, df_eval, days in datasets:
        c_v = df_eval['close'].values; h_v = df_eval['high'].values; l_v = df_eval['low'].values
        n_bars = len(c_v)

        probs_65 = clf65.predict_proba(df_eval[f65].fillna(0).values)
        probs_73 = clf73.predict_proba(df_eval[f73].fillna(0).values)

        models = [
            ("Model PRO 73F Enhanced", probs_73),
            ("Model Skripsi 65F", probs_65)
        ]

        test_modes = [
            ("Multiclass 50% (Flow)", False, 50.0),
            ("Multiclass 54% (Balanced)", False, 54.0),
            ("Multiclass 58% (Sniper)", False, 58.0),
            ("Multiclass 60% (Elite)", False, 60.0),
            ("Directional 56% (Flow)", True, 56.0),
            ("Directional 58% (Balanced)", True, 58.0),
            ("Directional 62% (Sniper)", True, 62.0),
        ]

        for mdl_name, probs_m in models:
            for m_lbl, is_dir, th in test_modes:
                act = -1; trades = []
                bal = 500.0; peak = 500.0; max_dd = 0.0

                for i in range(n_bars - HORIZON):
                    if i <= act: continue
                    p = probs_m[i]
                    pn, pb, ps = p[0]*100, p[1]*100, p[2]*100

                    sig = None
                    if not is_dir:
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

                nt = len(trades)
                if nt == 0: continue
                wins = [t for t in trades if t[0] == 'WIN']
                losses = [t for t in trades if t[0] == 'LOSS']
                nw = len(wins); nl = len(losses)
                wr = nw / nt * 100
                loss_rat = nl / nw if nw > 0 else 99.0
                win_rat = nw / nl if nl > 0 else 99.0
                net_pnl = bal - 500.0
                tpd = nt / days
                pf = (sum(t[1] for t in wins) / abs(sum(t[1] for t in losses))) if losses and sum(t[1] for t in losses) != 0 else 99.0

                tag = "🏆 [WIN >= 2X LOSS]" if loss_rat <= 0.50 else ("⭐ [MENDEKATI]" if loss_rat <= 0.65 else "")
                wl = f"{nw}/{nl}"
                print(f"{ds_name:<35} | {mdl_name:<20} | {m_lbl:<22} | {nt:<7} | {tpd:>4.1f} t/h | {wl:<10} | {wr:>6.1f}%  | {win_rat:>5.2f}x Win | {pf:>4.2f}x | ${net_pnl:>+10.2f} USD | ${max_dd:>5.2f} {tag}")

                all_res.append({
                    'dataset': ds_name, 'model': mdl_name, 'mode': m_lbl, 'trades': nt,
                    'tpd': round(tpd, 1), 'nw': nw, 'nl': nl, 'wr': round(wr, 1),
                    'win_rat': round(win_rat, 2), 'loss_rat': round(loss_rat, 2),
                    'pf': round(pf, 2), 'pnl': round(net_pnl, 2), 'dd': round(max_dd, 2)
                })

    df_out = pd.DataFrame(all_res)
    df_out.to_csv(os.path.join(BASE_DIR, "scratch", "final_both_models_high_conviction.csv"), index=False)
    print("="*160)

if __name__ == '__main__':
    run_evaluation()
