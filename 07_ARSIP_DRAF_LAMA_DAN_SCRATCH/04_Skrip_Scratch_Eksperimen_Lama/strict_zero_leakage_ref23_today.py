import sys
import datetime
import numpy as np
import pandas as pd
import joblib

sys.path.append(r'd:\SKRIPSI INFORMATIKA')
import real_macro_pipeline as rmp
import MetaTrader5 as mt5

def evaluate_ref23(threshold=54.5):
    if not mt5.initialize():
        print("Gagal connect MT5")
        return

    rates_m15 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_M15, 0, 500)
    rates_h1  = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H1, 0, 300)
    rates_h4  = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H4, 0, 150)
    rates_d1  = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_D1, 0, 50)
    try: rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 500)
    except Exception: rates_dxy = None
    mt5.shutdown()

    df_m15 = pd.DataFrame(rates_m15); df_m15['time'] = pd.to_datetime(df_m15['time'], unit='s'); df_m15.set_index('time', inplace=True)
    df_h1  = pd.DataFrame(rates_h1);  df_h1['time']  = pd.to_datetime(df_h1['time'], unit='s');  df_h1.set_index('time', inplace=True)
    df_h4  = pd.DataFrame(rates_h4);  df_h4['time']  = pd.to_datetime(df_h4['time'], unit='s');  df_h4.set_index('time', inplace=True)
    df_d1  = pd.DataFrame(rates_d1);  df_d1['time']  = pd.to_datetime(df_d1['time'], unit='s');  df_d1.set_index('time', inplace=True)
    df_dxy = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
    if df_dxy is not None:
        df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

    model23 = joblib.load(r'd:\SKRIPSI INFORMATIKA\model_m15_pro_79f_quant_trader_v23.pkl')

    today_bars = df_m15[df_m15.index.date == datetime.date(2026, 11, 9)]
    start_idx = len(df_m15) - len(today_bars)

    pos = None
    trades = []
    FRICTION = 0.35 # Friksi real: Spread $0.20 + Slippage $0.15

    print("\n" + "="*85)
    print(f"  SIMULASI TRUE STREAMING ZERO-LEAKAGE: MODEL REF 23 (PRO 79F QUANT-TRADER)")
    print(f"  Threshold Entry: {threshold:.1f}% | Friksi Pasar: $0.35/trade | Data Per Lilin Murni")
    print("="*85)

    feats_79 = rmp.FEATS_REF_23

    for t in range(start_idx, len(df_m15)):
        c_time = df_m15.index[t]
        c_open = df_m15['open'].iloc[t]
        c_high = df_m15['high'].iloc[t]
        c_low  = df_m15['low'].iloc[t]
        c_close = df_m15['close'].iloc[t]

        # 1. Update Posisi Berjalan
        if pos is not None:
            pos['bars'] += 1
            hit_tp = False
            hit_sl = False
            if pos['type'] == 'BUY':
                if c_high >= pos['tp']: hit_tp = True
                if c_low <= pos['sl']:  hit_sl = True
            else:
                if c_low <= pos['tp']:  hit_tp = True
                if c_high >= pos['sl']: hit_sl = True

            if hit_tp and hit_sl:
                pos.update({'exit_time': c_time, 'outcome': 'LOSS', 'pnl': -6.50 - FRICTION, 'exit_p': pos['sl'], 'reason': 'Hit SL (Conservative)'})
                trades.append(pos)
                pos = None
            elif hit_tp:
                pos.update({'exit_time': c_time, 'outcome': 'WIN', 'pnl': 8.50 - FRICTION, 'exit_p': pos['tp'], 'reason': 'Hit TP (+$8.50)'})
                trades.append(pos)
                pos = None
            elif hit_sl:
                pos.update({'exit_time': c_time, 'outcome': 'LOSS', 'pnl': -6.50 - FRICTION, 'exit_p': pos['sl'], 'reason': 'Hit SL (-$6.50)'})
                trades.append(pos)
                pos = None
            elif pos['bars'] >= 5: # Horizon 5 candle (75m)
                raw_diff = (c_close - pos['entry_p']) if pos['type'] == 'BUY' else (pos['entry_p'] - c_close)
                pnl = raw_diff - FRICTION
                outc = 'WIN' if pnl > 0 else 'LOSS'
                pos.update({'exit_time': c_time, 'outcome': outc, 'pnl': round(pnl, 2), 'exit_p': c_close, 'reason': f'Horizon Exit (${pnl:+.2f})'})
                trades.append(pos)
                pos = None

        # 2. Potong Data Hanya Sampai t (Persis Seperti Loop Bot Live MT5)
        slice_m = df_m15.iloc[:t+1]
        slice_h1 = df_h1[df_h1.index <= c_time]
        slice_h4 = df_h4[df_h4.index <= c_time]
        slice_d1 = df_d1[df_d1.index <= c_time]
        slice_dxy = df_dxy[df_dxy.index <= c_time] if df_dxy is not None else None

        feats = rmp.extract_real_macro_features(slice_m, slice_h1, slice_h4, slice_dxy, slice_d1)
        vec = feats[feats_79].iloc[-1:]
        probs = model23.predict_proba(vec)[0]
        p_noise = round(float(probs[0]) * 100, 1)
        p_buy   = round(float(probs[1]) * 100, 1)
        p_sell  = round(float(probs[2]) * 100, 1)

        sig = 'STANDBY'
        if p_buy >= threshold and p_buy > p_sell and p_buy > p_noise: sig = 'BUY'
        elif p_sell >= threshold and p_sell > p_buy and p_sell > p_noise: sig = 'SELL'

        if sig in ['BUY', 'SELL'] and pos is None:
            entry_p = c_close
            tp_p = (entry_p + 8.50) if sig == 'BUY' else (entry_p - 8.50)
            sl_p = (entry_p - 6.50) if sig == 'BUY' else (entry_p + 6.50)
            pos = {
                'entry_time': c_time, 'type': sig, 'entry_p': entry_p,
                'tp': round(tp_p, 2), 'sl': round(sl_p, 2), 'prob': max(p_buy, p_sell),
                'bars': 0
            }

    if pos is not None:
        raw_diff = (df_m15['close'].iloc[-1] - pos['entry_p']) if pos['type'] == 'BUY' else (pos['entry_p'] - df_m15['close'].iloc[-1])
        pnl = raw_diff - FRICTION
        pos.update({'exit_time': df_m15.index[-1], 'outcome': 'FLOATING', 'pnl': round(pnl, 2), 'exit_p': df_m15['close'].iloc[-1], 'reason': 'Floating Saat Ini'})
        trades.append(pos)

    print(f"Total Trade Terbuka: {len(trades)}")
    wins = sum(1 for tr in trades if tr['outcome'] == 'WIN')
    losses = sum(1 for tr in trades if tr['outcome'] == 'LOSS')
    tot_pnl = sum(tr['pnl'] for tr in trades)

    for i, tr in enumerate(trades, 1):
        t_type = tr['type']
        t_in = tr['entry_time']
        t_out = tr['exit_time']
        ep = tr['entry_p']
        xp = tr['exit_p']
        pr = tr['prob']
        res = tr['outcome']
        rea = tr['reason']
        pl = tr['pnl']
        print(f"#{i} [{t_type}] Open: {t_in} @ ${ep:.2f} (Prob {pr:.1f}%) | Exit: {t_out} @ ${xp:.2f} | Hasil: {res} ({rea}) | PnL: ${pl:+.2f}")

    print("-" * 85)
    wr = (wins / (wins + losses) * 100) if (wins + losses) > 0 else 0
    print(f"Hasil Akhir Ref 23 (Th {threshold:.1f}%): Win={wins} | Loss={losses} | Win Rate={wr:.1f}% | Net PnL: ${tot_pnl:+.2f} USD")
    print("=" * 85)

if __name__ == '__main__':
    evaluate_ref23(threshold=54.5)
    evaluate_ref23(threshold=60.0)

