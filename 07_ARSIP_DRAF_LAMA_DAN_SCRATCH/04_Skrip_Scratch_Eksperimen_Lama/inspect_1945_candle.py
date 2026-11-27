import sys
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")
import MetaTrader5 as mt5
import pandas as pd
import datetime
import real_macro_pipeline as rmp

if mt5.initialize():
    sym = 'XAUUSD' if mt5.symbol_info('XAUUSD') else 'XAUUSDm'
    rates_m15 = mt5.copy_rates_range(sym, mt5.TIMEFRAME_M15, datetime.datetime(2026, 11, 6, 13, 0), datetime.datetime(2026, 11, 7, 1, 0))
    rates_h1  = mt5.copy_rates_range(sym, mt5.TIMEFRAME_H1,  datetime.datetime(2026, 10, 20, 0, 0), datetime.datetime(2026, 11, 7, 0, 0))
    rates_h4  = mt5.copy_rates_range(sym, mt5.TIMEFRAME_H4,  datetime.datetime(2026, 9, 1, 0, 0), datetime.datetime(2026, 11, 7, 0, 0))
    rates_d1  = mt5.copy_rates_range(sym, mt5.TIMEFRAME_D1,  datetime.datetime(2026, 5, 1, 0, 0), datetime.datetime(2026, 11, 7, 0, 0))
    try: rates_dxy = mt5.copy_rates_range('DXY', mt5.TIMEFRAME_M15, datetime.datetime(2026, 10, 20, 0, 0), datetime.datetime(2026, 11, 7, 0, 0))
    except Exception: rates_dxy = None
    mt5.shutdown()

    df_m = pd.DataFrame(rates_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
    df_1 = pd.DataFrame(rates_h1);  df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
    df_4 = pd.DataFrame(rates_h4);  df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
    df_d = pd.DataFrame(rates_d1);  df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
    df_x = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
    if df_x is not None: df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

    df_f = rmp.extract_real_macro_features(df_m, df_1, df_4, df_x, df_d)
    from Eksekusi_Otomatis_Trading_Bot import NativeNumpyLGBMModel
    m19 = NativeNumpyLGBMModel(r"d:\SKRIPSI INFORMATIKA\model_m15_skripsi_65f_real_macro_v19.npz")
    probs = m19.predict_proba(df_f[rmp.FEATS_SKRIPSI_65])
    df_f['p_buy'] = probs[:, 1] * 100
    df_f['p_sell'] = probs[:, 2] * 100
    df_f['p_noise'] = probs[:, 0] * 100

    for idx, r in df_f.iterrows():
        print(f"Bar {idx} | Open: {r['open']:.2f} High: {r['high']:.2f} Low: {r['low']:.2f} Close: {r['close']:.2f} | RSI: {r['RSI_14']:.1f} | ADX: {r['ADX_14']:.1f} | Sup: {r['Swing_Low_20']:.2f} Res: {r['Swing_High_20']:.2f} | Dist Sup: {r['Dist_Support']:.2f} | Buy: {r['p_buy']:.1f}%, Sell: {r['p_sell']:.1f}%, Noise: {r['p_noise']:.1f}%")
