import sys, os
sys.path.insert(0, os.path.abspath('.'))
import MetaTrader5 as mt5
import pandas as pd
import numpy as np
import joblib
import real_macro_pipeline as rmp

if mt5.initialize():
    rates_m15 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_M15, 0, 500)
    rates_h1 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H1, 0, 100)
    rates_h4 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H4, 0, 50)
    rates_d1 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_D1, 0, 30)
    rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 500)

    def to_df(rates):
        d = pd.DataFrame(rates)
        d['time'] = pd.to_datetime(d['time'], unit='s')
        d.set_index('time', inplace=True)
        return d

    df_m = to_df(rates_m15)
    df_1 = to_df(rates_h1) if rates_h1 is not None else None
    df_4 = to_df(rates_h4) if rates_h4 is not None else None
    df_d = to_df(rates_d1) if rates_d1 is not None else None
    df_x = to_df(rates_dxy) if rates_dxy is not None else None

    # 1. Correct RMP features
    df_rmp = rmp.extract_real_macro_features(df_m, df_1, df_4, df_x, df_d)
    
    # 2. Old canonical features (what the bot accidentally passed!)
    from canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features
    from pro_73_features import extract_73_pro_features, PRO_73_FEATS
    df_canon = extract_canonical_65_features(df_m, df_1, df_4, df_x, df_d)
    df_pro_old = extract_73_pro_features(df_m, df_1, df_4, df_x, df_d)

    clf_v17 = joblib.load('model_m15_skripsi_65f_real_macro_v17.pkl')
    clf_v18 = joblib.load('model_m15_pro_73f_real_macro_v18.pkl')

    print("\n" + "="*80)
    print("COMPARISON: WHAT THE BOT ACCIDENTALLY PASSED VS WHAT RMP ACTUALLY GIVES")
    print("="*80)
    
    # Take the last 6 bars directly
    last_bars = df_rmp.iloc[-6:]
    for idx, (t, row_rmp) in enumerate(last_bars.iterrows()):
        row_can = df_canon.loc[t]
        row_pro = df_pro_old.loc[t]

        # RMP prediction (CORRECT PIPELINE)
        X17_rmp = row_rmp[rmp.FEATS_SKRIPSI_65].values.reshape(1, -1)
        p17_rmp = clf_v17.predict_proba(X17_rmp)[0]
        X18_rmp = row_rmp[rmp.FEATS_PRO_73].values.reshape(1, -1)
        p18_rmp = clf_v18.predict_proba(X18_rmp)[0]

        # Accidentally passed prediction (WRONG PIPELINE FROM IF-ELSE)
        X17_acc = row_can[CANONICAL_65].values.reshape(1, -1)
        p17_acc = clf_v17.predict_proba(X17_acc)[0]
        X18_acc = row_pro[PRO_73_FEATS].values.reshape(1, -1)
        p18_acc = clf_v18.predict_proba(X18_acc)[0]

        # UTC to WIB (+7h)
        wib_time = t + pd.Timedelta(hours=7)
        print(f"\nBAR UTC: {t} (WIB: {wib_time}) | Close: {row_rmp['close']:.2f}")
        print(f"  SKRIPSI V17 with ACCIDENTAL Old Canon Features: HOLD={p17_acc[0]:.1%}, BUY={p17_acc[1]:.1%}, SELL={p17_acc[2]:.1%}")
        print(f"  SKRIPSI V17 with PROPER RMP Real Macro Feats:   HOLD={p17_rmp[0]:.1%}, BUY={p17_rmp[1]:.1%}, SELL={p17_rmp[2]:.1%}")
        print(f"  PRO V18 with ACCIDENTAL Old 73F Features:       HOLD={p18_acc[0]:.1%}, BUY={p18_acc[1]:.1%}, SELL={p18_acc[2]:.1%}")
        print(f"  PRO V18 with PROPER RMP Real Macro Feats:       HOLD={p18_rmp[0]:.1%}, BUY={p18_rmp[1]:.1%}, SELL={p18_rmp[2]:.1%}")
    mt5.shutdown()
