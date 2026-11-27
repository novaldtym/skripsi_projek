import os
import sys
import datetime
import numpy as np
import pandas as pd
import joblib

sys.path.append(r'd:\SKRIPSI INFORMATIKA')
import real_macro_pipeline as rmp
import MetaTrader5 as mt5

def run_backtest_today():
    print("=" * 80)
    print("  SIMULASI BACKTEST PREDIKSI HARI INI (09 NOVEMBER 2026)")
    print("  MODEL REF 19 (65 FITUR SKRIPSI) vs MODEL REF 23 (79 FITUR PRO)")
    print("=" * 80)

    # 1. Load Models
    print("\n[1/4] Memuat Model AI...")
    model_ref19 = joblib.load(r'd:\SKRIPSI INFORMATIKA\model_m15_skripsi_65f_real_macro_v19.pkl')
    print(f"  -> Model Ref 19 Berhasil Dimuat: {type(model_ref19)} ({model_ref19.n_features_in_} Fitur)")

    model_ref23 = joblib.load(r'd:\SKRIPSI INFORMATIKA\model_m15_pro_79f_quant_trader_v23.pkl')
    print(f"  -> Model Ref 23 Berhasil Dimuat: {type(model_ref23)} ({model_ref23.n_features_in_} Fitur)")

    # 2. Ambil Data Pasar dari MT5
    print("\n[2/4] Mengambil Data Pasar Lengkap dari MT5...")
    if not mt5.initialize():
        print("  -> ERROR: Gagal inisialisasi MT5!")
        return

    symbol = "XAUUSD"
    rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 800)
    rates_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 400)
    rates_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 200)
    rates_d1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_D1, 0, 100)
    try:
        rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 800)
    except Exception:
        rates_dxy = None
    mt5.shutdown()

    df_m15 = pd.DataFrame(rates_m15); df_m15['time'] = pd.to_datetime(df_m15['time'], unit='s'); df_m15.set_index('time', inplace=True)
    df_h1  = pd.DataFrame(rates_h1);  df_h1['time']  = pd.to_datetime(df_h1['time'], unit='s');  df_h1.set_index('time', inplace=True)
    df_h4  = pd.DataFrame(rates_h4);  df_h4['time']  = pd.to_datetime(df_h4['time'], unit='s');  df_h4.set_index('time', inplace=True)
    df_d1  = pd.DataFrame(rates_d1);  df_d1['time']  = pd.to_datetime(df_d1['time'], unit='s');  df_d1.set_index('time', inplace=True)
    df_dxy = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
    if df_dxy is not None:
        df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s')
        df_dxy.set_index('time', inplace=True)

    print(f"  -> Total lilin M15 dimuat: {len(df_m15)}")

    # 3. Ekstraksi Fitur
    print("\n[3/4] Mengekstraksi Fitur Kausal Resmi...")
    df_feats = rmp.extract_real_macro_features(df_m15, df_h1, df_h4, df_dxy, df_d1)
    print(f"  -> Shape matriks fitur: {df_feats.shape}")

    # Filter lilin tanggal 9 November 2026
    target_date = datetime.date(2026, 11, 9)
    today_mask = df_feats.index.date == target_date
    today_indices = [i for i, val in enumerate(today_mask) if val]

    print(f"  -> Jumlah lilin M15 pada 09 November 2026: {len(today_indices)} lilin")
    if len(today_indices) == 0:
        print("  -> ERROR: Tidak ada data untuk tanggal 09 November 2026!")
        return

    feats_65 = rmp.FEATS_SKRIPSI_65
    feats_79 = rmp.FEATS_REF_23

    # 4. Evaluasi Backtest Candle demi Candle
    print("\n[4/4] Menjalankan Evaluasi Prediksi per Lilin M15...")
    
    results_ref19 = []
    results_ref23 = []

    pos_ref19 = None  # {'type': 'BUY'/'SELL', 'entry_p': float, 'entry_idx': int, 'tp': float, 'sl': float, 'bars': 0}
    pos_ref23 = None

    trade_log_19 = []
    trade_log_23 = []

    for idx in today_indices:
        candle_time = df_feats.index[idx]
        c_open  = float(df_feats['open'].iloc[idx])
        c_high  = float(df_feats['high'].iloc[idx])
        c_low   = float(df_feats['low'].iloc[idx])
        c_close = float(df_feats['close'].iloc[idx])

        # --- UPDATE POSISI BERJALAN REF 19 ---
        if pos_ref19 is not None:
            pos_ref19['bars'] += 1
            hit_tp = False
            hit_sl = False

            if pos_ref19['type'] == 'BUY':
                if c_high >= pos_ref19['tp']: hit_tp = True
                if c_low <= pos_ref19['sl']:  hit_sl = True
            else: # SELL
                if c_low <= pos_ref19['tp']:  hit_tp = True
                if c_high >= pos_ref19['sl']: hit_sl = True

            if hit_tp and hit_sl:
                # Keduanya tersentuh di candle yang sama: konservatif -> anggap SL
                outcome = "LOSS"
                pnl = -6.50
                exit_price = pos_ref19['sl']
                pos_ref19.update({'exit_time': candle_time, 'exit_p': exit_price, 'outcome': outcome, 'pnl': pnl, 'exit_reason': 'Hit SL (Conservative)'})
                trade_log_19.append(pos_ref19)
                pos_ref19 = None
            elif hit_tp:
                outcome = "WIN"
                pnl = +8.50
                exit_price = pos_ref19['tp']
                pos_ref19.update({'exit_time': candle_time, 'exit_p': exit_price, 'outcome': outcome, 'pnl': pnl, 'exit_reason': 'Hit TP (+$8.50)'})
                trade_log_19.append(pos_ref19)
                pos_ref19 = None
            elif hit_sl:
                outcome = "LOSS"
                pnl = -6.50
                exit_price = pos_ref19['sl']
                pos_ref19.update({'exit_time': candle_time, 'exit_p': exit_price, 'outcome': outcome, 'pnl': pnl, 'exit_reason': 'Hit SL (-$6.50)'})
                trade_log_19.append(pos_ref19)
                pos_ref19 = None
            elif pos_ref19['bars'] >= 5: # Horizon 5 Candle (75 Menit)
                exit_price = c_close
                pnl = round(exit_price - pos_ref19['entry_p'], 2) if pos_ref19['type'] == 'BUY' else round(pos_ref19['entry_p'] - exit_price, 2)
                outcome = "WIN" if pnl > 0 else "LOSS"
                pos_ref19.update({'exit_time': candle_time, 'exit_p': exit_price, 'outcome': outcome, 'pnl': pnl, 'exit_reason': f'75M Horizon Exit (${pnl:+.2f})'})
                trade_log_19.append(pos_ref19)
                pos_ref19 = None

        # --- UPDATE POSISI BERJALAN REF 23 ---
        if pos_ref23 is not None:
            pos_ref23['bars'] += 1
            hit_tp = False
            hit_sl = False

            if pos_ref23['type'] == 'BUY':
                if c_high >= pos_ref23['tp']: hit_tp = True
                if c_low <= pos_ref23['sl']:  hit_sl = True
            else: # SELL
                if c_low <= pos_ref23['tp']:  hit_tp = True
                if c_high >= pos_ref23['sl']: hit_sl = True

            if hit_tp and hit_sl:
                outcome = "LOSS"
                pnl = -6.50
                pos_ref23.update({'exit_time': candle_time, 'exit_p': pos_ref23['sl'], 'outcome': outcome, 'pnl': pnl, 'exit_reason': 'Hit SL (Conservative)'})
                trade_log_23.append(pos_ref23)
                pos_ref23 = None
            elif hit_tp:
                outcome = "WIN"
                pnl = +8.50
                pos_ref23.update({'exit_time': candle_time, 'exit_p': pos_ref23['tp'], 'outcome': outcome, 'pnl': pnl, 'exit_reason': 'Hit TP (+$8.50)'})
                trade_log_23.append(pos_ref23)
                pos_ref23 = None
            elif hit_sl:
                outcome = "LOSS"
                pnl = -6.50
                pos_ref23.update({'exit_time': candle_time, 'exit_p': pos_ref23['sl'], 'outcome': outcome, 'pnl': pnl, 'exit_reason': 'Hit SL (-$6.50)'})
                trade_log_23.append(pos_ref23)
                pos_ref23 = None
            elif pos_ref23['bars'] >= 5:
                exit_price = c_close
                pnl = round(exit_price - pos_ref23['entry_p'], 2) if pos_ref23['type'] == 'BUY' else round(pos_ref23['entry_p'] - exit_price, 2)
                outcome = "WIN" if pnl > 0 else "LOSS"
                pos_ref23.update({'exit_time': candle_time, 'exit_p': exit_price, 'outcome': outcome, 'pnl': pnl, 'exit_reason': f'75M Horizon Exit (${pnl:+.2f})'})
                trade_log_23.append(pos_ref23)
                pos_ref23 = None

        # --- EVALUASI SINYAL REF 19 ---
        vec19 = df_feats[feats_65].iloc[idx:idx+1]
        probs19 = model_ref19.predict_proba(vec19)[0]
        p_noise19 = round(float(probs19[0]) * 100, 1)
        p_buy19   = round(float(probs19[1]) * 100, 1)
        p_sell19  = round(float(probs19[2]) * 100, 1)

        sig19 = "STANDBY"
        if p_buy19 >= 60.0 and p_buy19 > p_sell19 and p_buy19 > p_noise19:
            sig19 = "BUY"
        elif p_sell19 >= 60.0 and p_sell19 > p_buy19 and p_sell19 > p_noise19:
            sig19 = "SELL"

        results_ref19.append({
            'time': candle_time, 'close': c_close,
            'p_noise': p_noise19, 'p_buy': p_buy19, 'p_sell': p_sell19, 'sig': sig19
        })

        if sig19 in ["BUY", "SELL"] and pos_ref19 is None:
            # Entry pada candle ini
            entry_p = c_close
            tp_p = (entry_p + 8.50) if sig19 == "BUY" else (entry_p - 8.50)
            sl_p = (entry_p - 6.50) if sig19 == "BUY" else (entry_p + 6.50)
            pos_ref19 = {
                'entry_time': candle_time, 'type': sig19, 'entry_p': entry_p,
                'tp': round(tp_p, 2), 'sl': round(sl_p, 2), 'prob': max(p_buy19, p_sell19),
                'bars': 0
            }

        # --- EVALUASI SINYAL REF 23 ---
        vec23 = df_feats[feats_79].iloc[idx:idx+1]
        probs23 = model_ref23.predict_proba(vec23)[0]
        p_noise23 = round(float(probs23[0]) * 100, 1)
        p_buy23   = round(float(probs23[1]) * 100, 1)
        p_sell23  = round(float(probs23[2]) * 100, 1)

        sig23 = "STANDBY"
        if p_buy23 >= 60.0 and p_buy23 > p_sell23 and p_buy23 > p_noise23:
            sig23 = "BUY"
        elif p_sell23 >= 60.0 and p_sell23 > p_buy23 and p_sell23 > p_noise23:
            sig23 = "SELL"

        results_ref23.append({
            'time': candle_time, 'close': c_close,
            'p_noise': p_noise23, 'p_buy': p_buy23, 'p_sell': p_sell23, 'sig': sig23
        })

        if sig23 in ["BUY", "SELL"] and pos_ref23 is None:
            entry_p = c_close
            tp_p = (entry_p + 8.50) if sig23 == "BUY" else (entry_p - 8.50)
            sl_p = (entry_p - 6.50) if sig23 == "BUY" else (entry_p + 6.50)
            pos_ref23 = {
                'entry_time': candle_time, 'type': sig23, 'entry_p': entry_p,
                'tp': round(tp_p, 2), 'sl': round(sl_p, 2), 'prob': max(p_buy23, p_sell23),
                'bars': 0
            }

    # Jika masih ada posisi floating di akhir data hari ini:
    last_c = df_feats['close'].iloc[today_indices[-1]]
    last_t = df_feats.index[today_indices[-1]]
    if pos_ref19 is not None:
        pnl = round(last_c - pos_ref19['entry_p'], 2) if pos_ref19['type'] == 'BUY' else round(pos_ref19['entry_p'] - last_c, 2)
        pos_ref19.update({'exit_time': last_t, 'exit_p': last_c, 'outcome': 'FLOATING', 'pnl': pnl, 'exit_reason': f'Floating Saat Ini ({pos_ref19["bars"]} Bars)'})
        trade_log_19.append(pos_ref19)

    if pos_ref23 is not None:
        pnl = round(last_c - pos_ref23['entry_p'], 2) if pos_ref23['type'] == 'BUY' else round(pos_ref23['entry_p'] - last_c, 2)
        pos_ref23.update({'exit_time': last_t, 'exit_p': last_c, 'outcome': 'FLOATING', 'pnl': pnl, 'exit_reason': f'Floating Saat Ini ({pos_ref23["bars"]} Bars)'})
        trade_log_23.append(pos_ref23)

    # 5. CETAK LAPORAN
    print("\n" + "=" * 80)
    print("                      HASIL BACKTEST 09 NOVEMBER 2026")
    print("=" * 80)

    # A. REF 19
    df_res19 = pd.DataFrame(results_ref19)
    sigs19 = df_res19[df_res19['sig'] != 'STANDBY']
    print(f"\n--- MODEL REF 19 (SKRIPSI 65 FITUR) ---")
    print(f"Total Lilin Dievaluasi : {len(df_res19)}")
    print(f"Total Sinyal Trigger   : {len(sigs19)}")
    print(f"Rincian Sinyal Ref 19  :")
    if len(sigs19) > 0:
        for _, s in sigs19.iterrows():
            print(f"  [{s['time']}] Sinyal: {s['sig']} | Buy: {s['p_buy']:.1f}% | Sell: {s['p_sell']:.1f}% | Noise: {s['p_noise']:.1f}% | Close: ${s['close']:.2f}")
    else:
        print("  (Tidak ada sinyal >= 60.0%)")

    print(f"\nEksekusi Trade Ref 19 (Maks 1 Trade Sekaligus):")
    if len(trade_log_19) > 0:
        pnl_tot19 = sum(t['pnl'] for t in trade_log_19)
        wins19 = sum(1 for t in trade_log_19 if t['outcome'] == 'WIN')
        losses19 = sum(1 for t in trade_log_19 if t['outcome'] == 'LOSS')
        for i, t in enumerate(trade_log_19, 1):
            print(f"  #{i} [{t['type']}] Open: {t['entry_time']} @ ${t['entry_p']:.2f} (Prob {t['prob']:.1f}%) | Exit: {t['exit_time']} @ ${t['exit_p']:.2f} | Hasil: {t['outcome']} ({t['exit_reason']}) | PnL: ${t['pnl']:+.2f}")
        print(f"  -> Total Trade: {len(trade_log_19)} | Win: {wins19} | Loss: {losses19} | Net PnL: ${pnl_tot19:+.2f}")
    else:
        print("  -> Tidak ada trade tereksidkusi.")

    # B. REF 23
    df_res23 = pd.DataFrame(results_ref23)
    sigs23 = df_res23[df_res23['sig'] != 'STANDBY']
    print(f"\n--- MODEL REF 23 (PRO 79 FITUR QUANT-TRADER) ---")
    print(f"Total Lilin Dievaluasi : {len(df_res23)}")
    print(f"Total Sinyal Trigger   : {len(sigs23)}")
    print(f"Rincian Sinyal Ref 23  :")
    if len(sigs23) > 0:
        for _, s in sigs23.iterrows():
            print(f"  [{s['time']}] Sinyal: {s['sig']} | Buy: {s['p_buy']:.1f}% | Sell: {s['p_sell']:.1f}% | Noise: {s['p_noise']:.1f}% | Close: ${s['close']:.2f}")
    else:
        print("  (Tidak ada sinyal >= 60.0%)")

    print(f"\nEksekusi Trade Ref 23 (Maks 1 Trade Sekaligus):")
    if len(trade_log_23) > 0:
        pnl_tot23 = sum(t['pnl'] for t in trade_log_23)
        wins23 = sum(1 for t in trade_log_23 if t['outcome'] == 'WIN')
        losses23 = sum(1 for t in trade_log_23 if t['outcome'] == 'LOSS')
        for i, t in enumerate(trade_log_23, 1):
            print(f"  #{i} [{t['type']}] Open: {t['entry_time']} @ ${t['entry_p']:.2f} (Prob {t['prob']:.1f}%) | Exit: {t['exit_time']} @ ${t['exit_p']:.2f} | Hasil: {t['outcome']} ({t['exit_reason']}) | PnL: ${t['pnl']:+.2f}")
        print(f"  -> Total Trade: {len(trade_log_23)} | Win: {wins23} | Loss: {losses23} | Net PnL: ${pnl_tot23:+.2f}")
    else:
        print("  -> Tidak ada trade tereksidkusi.")

    print("\n" + "=" * 80)

if __name__ == "__main__":
    run_backtest_today()
