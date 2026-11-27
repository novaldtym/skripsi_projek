import os, sys, json
import numpy as np
import pandas as pd
import joblib

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
SCRATCH_DIR = os.path.join(BASE_DIR, "scratch")
sys.path.insert(0, BASE_DIR)
sys.path.insert(0, SCRATCH_DIR)

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from canonical_65_pipeline import extract_canonical_65_features, CANONICAL_65

def evaluate_model():
    print("=" * 80)
    print("📊 EVALUASI LENGKAP PERFORMA PREDIKSI MODEL PADA DATA SINTETIS NATURAL (3.500 CANDLE)")
    print("=" * 80)
    
    csv_path = os.path.join(BASE_DIR, "DATA_SYNTHETIC_FORWARD_DXY.csv")
    df_raw = pd.read_csv(csv_path)
    df_raw['time'] = pd.to_datetime(df_raw['time'])
    
    # Pisahkan M15 dan DXY
    df_m15 = df_raw[['time', 'open', 'high', 'low', 'close', 'tick_volume']].copy()
    df_dxy = pd.DataFrame({
        'time': df_raw['time'],
        'open': df_raw['dxy_open'],
        'high': df_raw['dxy_high'],
        'low': df_raw['dxy_low'],
        'close': df_raw['dxy_close'],
        'tick_volume': df_raw['dxy_volume']
    }).set_index('time')
    
    # Resample H1, H4, D1
    df_idx = df_m15.set_index('time')
    df_h1 = df_idx.resample('1h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'}).dropna()
    df_h4 = df_idx.resample('4h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'}).dropna()
    df_d1 = df_idx.resample('1D').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'}).dropna()
    
    print("⏳ Mengekstrak 65 Fitur Kanonikal...")
    df_feats = extract_canonical_65_features(df_m15, df_h1, df_h4, df_dxy, df_d1)
    X = df_feats[CANONICAL_65].fillna(0).values
    
    model = joblib.load(os.path.join(BASE_DIR, "model_m15_canonical_65.pkl"))
    probs = model.predict_proba(X)
    
    p_noise = probs[:, 0]
    p_buy   = probs[:, 1]
    p_sell  = probs[:, 2]
    
    closes = df_m15['close'].values
    highs  = df_m15['high'].values
    lows   = df_m15['low'].values
    opens  = df_m15['open'].values
    n = len(df_m15)
    
    # 1. EVALUASI AKURASI ARAH MURNI (DIRECTIONAL FORECAST 75M / 5 LILIN)
    # Cek: Jika model memprediksi BUY/SELL, apakah lilin ke-5 benar-benar ditutup searah?
    print("\n--- [1] AKURASI ARAH MURNI PREDIKSI 75M (5 LILIN KE DEPAN) ---")
    thresholds = [0.50, 0.55, 0.60, 0.62, 0.65, 0.70]
    for th in thresholds:
        buy_signals = 0
        buy_correct = 0
        sell_signals = 0
        sell_correct = 0
        
        for i in range(50, n - 5):
            cur_p = closes[i]
            h5_p = closes[i + 5]
            
            if p_buy[i] >= th and p_buy[i] > p_sell[i]:
                buy_signals += 1
                if h5_p > cur_p:
                    buy_correct += 1
            elif p_sell[i] >= th and p_sell[i] > p_buy[i]:
                sell_signals += 1
                if h5_p < cur_p:
                    sell_correct += 1
                    
        total_sig = buy_signals + sell_signals
        total_cor = buy_correct + sell_correct
        acc = (total_cor / total_sig * 100) if total_sig > 0 else 0
        b_acc = (buy_correct / buy_signals * 100) if buy_signals > 0 else 0
        s_acc = (sell_correct / sell_signals * 100) if sell_signals > 0 else 0
        print(f"Confidence >= {th*100:02.0f}% | Total Sinyal: {total_sig:4d} | Akurasi Arah 75M: {acc:5.1f}% (BUY: {b_acc:5.1f}% [{buy_signals} sig], SELL: {s_acc:5.1f}% [{sell_signals} sig])")

    # 2. SIMULASI TRADING ATURAN STANDAR BOT (TP $8.50, SL $6.50, Fixed RRR 1:1.3)
    print("\n--- [2] SIMULASI TRADING: ATURAN STANDAR BOT (TP $8.50, SL $6.50) ---")
    def run_sim(tp_val, sl_val, min_conf, use_cooldown=True, title=""):
        trades = []
        in_pos = False
        pos_type = None
        entry_p = 0.0
        entry_idx = 0
        tp_p = 0.0
        sl_p = 0.0
        cooldown_until = 0
        
        for i in range(50, n - 6):
            if in_pos:
                bars_held = i - entry_idx
                h_close = closes[min(n - 1, entry_idx + 5)]
                
                if pos_type == 'BUY':
                    hit_tp = highs[i] >= tp_p
                    hit_sl = lows[i] <= sl_p
                    horizon_up = h_close > entry_p
                    
                    if hit_tp and hit_sl:
                        trades.append({'type': 'BUY', 'pnl': -sl_val, 'res': 'LOSS', 'align': 'LOSS_SELARAS' if horizon_up else 'LOSS_TIDAK_SELARAS', 'bars': bars_held})
                        in_pos = False; cooldown_until = i + (3 if use_cooldown else 0)
                    elif hit_tp:
                        trades.append({'type': 'BUY', 'pnl': tp_val, 'res': 'WIN', 'align': 'WIN_SELARAS' if horizon_up else 'WIN_TIDAK_SELARAS', 'bars': bars_held})
                        in_pos = False; cooldown_until = i + (3 if use_cooldown else 0)
                    elif hit_sl:
                        trades.append({'type': 'BUY', 'pnl': -sl_val, 'res': 'LOSS', 'align': 'LOSS_SELARAS' if horizon_up else 'LOSS_TIDAK_SELARAS', 'bars': bars_held})
                        in_pos = False; cooldown_until = i + (3 if use_cooldown else 0)
                    elif bars_held >= 16:
                        pnl = closes[i] - entry_p
                        trades.append({'type': 'BUY', 'pnl': pnl, 'res': 'WIN' if pnl > 0.25 else 'LOSS', 'align': 'WIN_SELARAS' if pnl > 0.25 else 'LOSS_TIDAK_SELARAS', 'bars': bars_held})
                        in_pos = False; cooldown_until = i + (3 if use_cooldown else 0)
                else: # SELL
                    hit_tp = lows[i] <= tp_p
                    hit_sl = highs[i] >= sl_p
                    horizon_dn = h_close < entry_p
                    
                    if hit_tp and hit_sl:
                        trades.append({'type': 'SELL', 'pnl': -sl_val, 'res': 'LOSS', 'align': 'LOSS_SELARAS' if horizon_dn else 'LOSS_TIDAK_SELARAS', 'bars': bars_held})
                        in_pos = False; cooldown_until = i + (3 if use_cooldown else 0)
                    elif hit_tp:
                        trades.append({'type': 'SELL', 'pnl': tp_val, 'res': 'WIN', 'align': 'WIN_SELARAS' if horizon_dn else 'WIN_TIDAK_SELARAS', 'bars': bars_held})
                        in_pos = False; cooldown_until = i + (3 if use_cooldown else 0)
                    elif hit_sl:
                        trades.append({'type': 'SELL', 'pnl': -sl_val, 'res': 'LOSS', 'align': 'LOSS_SELARAS' if horizon_dn else 'LOSS_TIDAK_SELARAS', 'bars': bars_held})
                        in_pos = False; cooldown_until = i + (3 if use_cooldown else 0)
                    elif bars_held >= 16:
                        pnl = entry_p - closes[i]
                        trades.append({'type': 'SELL', 'pnl': pnl, 'res': 'WIN' if pnl > 0.25 else 'LOSS', 'align': 'WIN_SELARAS' if pnl > 0.25 else 'LOSS_TIDAK_SELARAS', 'bars': bars_held})
                        in_pos = False; cooldown_until = i + (3 if use_cooldown else 0)
            
            if not in_pos and i >= cooldown_until:
                pb = p_buy[i]
                ps = p_sell[i]
                pn = p_noise[i]
                
                if pb >= min_conf and pb > ps and pb > (pn * 1.15):
                    in_pos = True; pos_type = 'BUY'; entry_p = closes[i]; entry_idx = i
                    tp_p = entry_p + tp_val; sl_p = entry_p - sl_val
                elif ps >= min_conf and ps > pb and ps > (pn * 1.15):
                    in_pos = True; pos_type = 'SELL'; entry_p = closes[i]; entry_idx = i
                    tp_p = entry_p - tp_val; sl_p = entry_p + sl_val
                    
        df_t = pd.DataFrame(trades)
        if len(df_t) == 0:
            print(f"[{title}] 0 trades.")
            return
            
        wins = df_t[df_t['pnl'] > 0.25]
        losses = df_t[df_t['pnl'] < 0.0]
        wr = len(wins) / len(df_t) * 100
        gp = wins['pnl'].sum()
        gl = abs(losses['pnl'].sum())
        pf = gp / gl if gl > 0 else 99.0
        net = df_t['pnl'].sum()
        eq = 500.0 + df_t['pnl'].cumsum()
        dd = (eq.cummax() - eq).max()
        
        ws = (df_t['align'] == 'WIN_SELARAS').sum()
        wt = (df_t['align'] == 'WIN_TIDAK_SELARAS').sum()
        ls = (df_t['align'] == 'LOSS_SELARAS').sum()
        lt = (df_t['align'] == 'LOSS_TIDAK_SELARAS').sum()
        
        buy_cnt = (df_t['type'] == 'BUY').sum()
        sell_cnt = (df_t['type'] == 'SELL').sum()
        
        print(f"=== {title} ===")
        print(f"Trades: {len(df_t)} (BUY: {buy_cnt}, SELL: {sell_cnt})")
        print(f"Win Rate: {wr:.1f}% ({len(wins)} Win / {len(losses)} Loss)")
        print(f"Profit Factor: {pf:.2f} | Gross Win: +${gp:.2f} | Gross Loss: -${gl:.2f}")
        print(f"Net PnL: +${net:.2f} USD (Saldo Akhir: ${500+net:.2f} USD)")
        print(f"Max Drawdown: ${dd:.2f} USD")
        print(f"4 Kategori: [🟩 Win Selaras: {ws}] [🟨 Win Luck: {wt}] [🟨 Loss Stop-out: {ls}] [🟥 Salah Arah: {lt}]")
        print("-" * 60)
        
    run_sim(8.50, 6.50, min_conf=0.55, use_cooldown=True, title="Model M15 Canonical-65 | Conf >= 55% (Standar)")
    run_sim(8.50, 6.50, min_conf=0.62, use_cooldown=True, title="Model M15 Canonical-65 | Conf >= 62% (Sniper)")
    run_sim(8.50, 6.50, min_conf=0.65, use_cooldown=True, title="Model M15 Canonical-65 | Conf >= 65% (Ultra Selektif)")

if __name__ == "__main__":
    evaluate_model()
