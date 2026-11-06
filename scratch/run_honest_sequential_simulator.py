"""
SIMULATOR SEKUENSIAL REAL-TIME (TICK/CANDLE-BY-CANDLE STEP-BY-STEP)
Menguji Performa Model Secara Jujur pada 3.500 Candle Sintetis Masa Depan ($3910.89 Anchor)
Mensimulasikan Aliran Pasar Nyata (Zero-Lookahead):
- Model hanya melihat jendela data yang sudah terjadi sampai detik itu (t).
- Menghitung probabilitas AI pada penutupan lilin t.
- Mengeksekusi order dan memantau intra-candle high/low wick pada lilin-lilin berikutnya.
- Membandingkan:
  1. Model Eksisting dengan Filter Asimetris (Yang menyebabkan 11 BUY berturut-turut tadi pagi)
  2. Model Pure AI Tanpa Filter Veto Asimetris (Bisa SELL dan BUY secara simetris)
  3. Model Adaptive Structural Sniper Simetris (Dynamic TP $8.50-$12.00, Dynamic SL $3.50-$5.50)
- Menghasilkan file JSON untuk visualisasi chart candlestick interaktif!
"""

import sys, os, json, datetime
BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
if BASE_DIR not in sys.path: sys.path.insert(0, BASE_DIR)
SCRATCH_DIR = os.path.join(BASE_DIR, "scratch")
if SCRATCH_DIR not in sys.path: sys.path.insert(0, SCRATCH_DIR)

if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import numpy as np
import pandas as pd
import joblib

from generate_massive_synthetic_forward_market import generate_forward_synthetic_market
from canonical_65_pipeline import extract_canonical_65_features, CANONICAL_65

def run_step_by_step_simulation(df_m15, df_h1, df_h4, df_d1, df_dxy, model, mode="symmetric_sniper", conf_thresh=0.58):
    """
    Simulasi sekuensial candle-by-candle:
    mode:
      - 'asymmetric_filter' : Model lama dengan filter headroom < 6.00 (Veto SELL saat crash)
      - 'pure_fixed'        : Fixed TP $8.50, Fixed SL $6.50 tanpa filter veto
      - 'symmetric_sniper'  : Dynamic TP $8.50-$12.00, Dynamic SL $3.50-$5.50 tanpa veto
    """
    n = len(df_m15)
    
    # Pre-ekstrak fitur agar simulasi berjalan cepat (bebas kebocoran karena fitur t hanya memakai lag)
    df_feats = extract_canonical_65_features(df_m15, df_h1, df_h4, df_dxy, df_d1)
    X = df_feats[CANONICAL_65].fillna(0).values
    probs = model.predict_proba(X)
    
    p_noise = probs[:, 0]
    p_buy   = probs[:, 1]
    p_sell  = probs[:, 2]
    
    closes = df_m15['close'].values
    highs  = df_m15['high'].values
    lows   = df_m15['low'].values
    opens  = df_m15['open'].values
    times  = df_m15['time'].values
    
    sw_highs = df_feats['Swing_High_20'].values
    sw_lows  = df_feats['Swing_Low_20'].values
    atr14    = df_feats['ATR_14'].values
    
    trades = []
    in_pos = False
    pos_type = None
    entry_p = 0.0
    tp_p = 0.0
    sl_p = 0.0
    entry_idx = 0
    trade_id = 0
    
    vetoed_sells = 0
    vetoed_buys = 0
    
    for i in range(50, n):
        # 1. Kelola Posisi Berjalan jika sedang memegang trade
        if in_pos:
            c_high = highs[i]
            c_low  = lows[i]
            c_time = str(times[i])[:16]
            bars_held = i - entry_idx
            
            if pos_type == 'BUY':
                hit_tp = c_high >= tp_p
                hit_sl = c_low <= sl_p
                
                if hit_tp and hit_sl:
                    # Konservatif: jika kedua level tersentuh di lilin yang sama, anggap SL tersentuh lebih dulu jika open dekat low
                    pnl = sl_p - entry_p
                    trades.append({
                        'id': trade_id, 'type': 'BUY', 'entry_time': str(times[entry_idx])[:16], 'exit_time': c_time,
                        'entry_price': round(entry_p, 2), 'tp_price': round(tp_p, 2), 'sl_price': round(sl_p, 2),
                        'exit_price': round(sl_p, 2), 'profit': round(pnl, 2), 'result': 'LOSS', 'bars': bars_held,
                        'reason': 'Stop Loss Hit (Conservative)'
                    })
                    in_pos = False
                elif hit_tp:
                    pnl = tp_p - entry_p
                    trades.append({
                        'id': trade_id, 'type': 'BUY', 'entry_time': str(times[entry_idx])[:16], 'exit_time': c_time,
                        'entry_price': round(entry_p, 2), 'tp_price': round(tp_p, 2), 'sl_price': round(sl_p, 2),
                        'exit_price': round(tp_p, 2), 'profit': round(pnl, 2), 'result': 'WIN', 'bars': bars_held,
                        'reason': 'Take Profit Target Reached'
                    })
                    in_pos = False
                elif hit_sl:
                    pnl = sl_p - entry_p
                    trades.append({
                        'id': trade_id, 'type': 'BUY', 'entry_time': str(times[entry_idx])[:16], 'exit_time': c_time,
                        'entry_price': round(entry_p, 2), 'tp_price': round(tp_p, 2), 'sl_price': round(sl_p, 2),
                        'exit_price': round(sl_p, 2), 'profit': round(pnl, 2), 'result': 'LOSS', 'bars': bars_held,
                        'reason': 'Stop Loss Hit'
                    })
                    in_pos = False
                elif bars_held >= 16: # Time-horizon exit 4 jam
                    pnl = closes[i] - entry_p
                    res = 'WIN' if pnl > 0.25 else ('BEP' if pnl >= 0 else 'LOSS')
                    trades.append({
                        'id': trade_id, 'type': 'BUY', 'entry_time': str(times[entry_idx])[:16], 'exit_time': c_time,
                        'entry_price': round(entry_p, 2), 'tp_price': round(tp_p, 2), 'sl_price': round(sl_p, 2),
                        'exit_price': round(closes[i], 2), 'profit': round(pnl, 2), 'result': res, 'bars': bars_held,
                        'reason': 'Time Horizon Cut-Off (4 Jam)'
                    })
                    in_pos = False
            else: # SELL
                hit_tp = c_low <= tp_p
                hit_sl = c_high >= sl_p
                
                if hit_tp and hit_sl:
                    pnl = entry_p - sl_p
                    trades.append({
                        'id': trade_id, 'type': 'SELL', 'entry_time': str(times[entry_idx])[:16], 'exit_time': c_time,
                        'entry_price': round(entry_p, 2), 'tp_price': round(tp_p, 2), 'sl_price': round(sl_p, 2),
                        'exit_price': round(sl_p, 2), 'profit': round(pnl, 2), 'result': 'LOSS', 'bars': bars_held,
                        'reason': 'Stop Loss Hit (Conservative)'
                    })
                    in_pos = False
                elif hit_tp:
                    pnl = entry_p - tp_p
                    trades.append({
                        'id': trade_id, 'type': 'SELL', 'entry_time': str(times[entry_idx])[:16], 'exit_time': c_time,
                        'entry_price': round(entry_p, 2), 'tp_price': round(tp_p, 2), 'sl_price': round(sl_p, 2),
                        'exit_price': round(tp_p, 2), 'profit': round(pnl, 2), 'result': 'WIN', 'bars': bars_held,
                        'reason': 'Take Profit Target Reached'
                    })
                    in_pos = False
                elif hit_sl:
                    pnl = entry_p - sl_p
                    trades.append({
                        'id': trade_id, 'type': 'SELL', 'entry_time': str(times[entry_idx])[:16], 'exit_time': c_time,
                        'entry_price': round(entry_p, 2), 'tp_price': round(tp_p, 2), 'sl_price': round(sl_p, 2),
                        'exit_price': round(sl_p, 2), 'profit': round(pnl, 2), 'result': 'LOSS', 'bars': bars_held,
                        'reason': 'Stop Loss Hit'
                    })
                    in_pos = False
                elif bars_held >= 16:
                    pnl = entry_p - closes[i]
                    res = 'WIN' if pnl > 0.25 else ('BEP' if pnl >= 0 else 'LOSS')
                    trades.append({
                        'id': trade_id, 'type': 'SELL', 'entry_time': str(times[entry_idx])[:16], 'exit_time': c_time,
                        'entry_price': round(entry_p, 2), 'tp_price': round(tp_p, 2), 'sl_price': round(sl_p, 2),
                        'exit_price': round(closes[i], 2), 'profit': round(pnl, 2), 'result': res, 'bars': bars_held,
                        'reason': 'Time Horizon Cut-Off (4 Jam)'
                    })
                    in_pos = False

        # 2. Evaluasi Sinyal Baru jika tidak sedang memegang trade
        if not in_pos:
            cur_close = closes[i]
            pb = p_buy[i]
            ps = p_sell[i]
            pn = p_noise[i]
            
            res_level = sw_highs[i]
            sup_level = sw_lows[i]
            
            if pb >= conf_thresh and pb > ps and pb > pn:
                if mode == 'asymmetric_filter':
                    # Logika lama: filter headroom < 6.00
                    headroom = res_level - cur_close
                    invalidation = cur_close - sup_level
                    if headroom < 6.00:
                        vetoed_buys += 1
                        continue
                    target_tp = min(12.0, max(8.50, headroom - 0.50))
                    target_sl = min(5.50, max(3.50, invalidation + 0.50))
                    if (target_tp / target_sl) < 1.4:
                        continue
                    in_pos = True; pos_type = 'BUY'; entry_p = cur_close; entry_idx = i; trade_id += 1
                    tp_p = round(cur_close + target_tp, 2)
                    sl_p = round(cur_close - target_sl, 2)
                elif mode == 'pure_fixed':
                    in_pos = True; pos_type = 'BUY'; entry_p = cur_close; entry_idx = i; trade_id += 1
                    tp_p = round(cur_close + 8.50, 2)
                    sl_p = round(cur_close - 6.50, 2)
                elif mode == 'symmetric_sniper':
                    # Logika Baru: Bebas filter veto! TP dan SL adaptif mengikuti volatilitas & struktur zona
                    local_atr = max(3.50, atr14[i])
                    target_tp = min(12.0, max(8.50, local_atr * 1.5))
                    target_sl = min(5.50, max(3.50, local_atr * 0.75))
                    in_pos = True; pos_type = 'BUY'; entry_p = cur_close; entry_idx = i; trade_id += 1
                    tp_p = round(cur_close + target_tp, 2)
                    sl_p = round(cur_close - target_sl, 2)
                    
            elif ps >= conf_thresh and ps > pb and ps > pn:
                if mode == 'asymmetric_filter':
                    # Logika lama: filter headroom support < 6.00 (INILAH YANG MEMBLOKIR SEMUA SELL SAAT WATERFALL!)
                    headroom = cur_close - sup_level
                    invalidation = res_level - cur_close
                    if headroom < 6.00:
                        vetoed_sells += 1
                        continue
                    target_tp = min(12.0, max(8.50, headroom - 0.50))
                    target_sl = min(5.50, max(3.50, invalidation + 0.50))
                    if (target_tp / target_sl) < 1.4:
                        continue
                    in_pos = True; pos_type = 'SELL'; entry_p = cur_close; entry_idx = i; trade_id += 1
                    tp_p = round(cur_close - target_tp, 2)
                    sl_p = round(cur_close + target_sl, 2)
                elif mode == 'pure_fixed':
                    in_pos = True; pos_type = 'SELL'; entry_p = cur_close; entry_idx = i; trade_id += 1
                    tp_p = round(cur_close - 8.50, 2)
                    sl_p = round(cur_close + 6.50, 2)
                elif mode == 'symmetric_sniper':
                    local_atr = max(3.50, atr14[i])
                    target_tp = min(12.0, max(8.50, local_atr * 1.5))
                    target_sl = min(5.50, max(3.50, local_atr * 0.75))
                    in_pos = True; pos_type = 'SELL'; entry_p = cur_close; entry_idx = i; trade_id += 1
                    tp_p = round(cur_close - target_tp, 2)
                    sl_p = round(cur_close + target_sl, 2)

    df_t = pd.DataFrame(trades)
    if len(df_t) == 0:
        return {'trades': 0, 'wins': 0, 'losses': 0, 'wr': 0, 'pf': 0, 'pnl': 0, 'max_dd': 0, 'buy_trades': 0, 'sell_trades': 0, 'df': df_t, 'vetoed_sells': vetoed_sells}
        
    wins = df_t[df_t['profit'] > 0.25]
    losses = df_t[df_t['profit'] < 0.0]
    total_trades = len(df_t)
    win_rate = len(wins) / total_trades * 100.0
    gp = wins['profit'].sum()
    gl = abs(losses['profit'].sum())
    pf = gp / gl if gl > 0 else 99.0
    net_pnl = round(df_t['profit'].sum(), 2)
    
    eq = 500.0 + df_t['profit'].cumsum()
    peak = eq.cummax()
    dd = (peak - eq).max()
    
    buy_count = (df_t['type'] == 'BUY').sum()
    sell_count = (df_t['type'] == 'SELL').sum()
    
    return {
        'trades': total_trades,
        'wins': len(wins),
        'losses': len(losses),
        'wr': round(win_rate, 1),
        'pf': round(pf, 2),
        'pnl': net_pnl,
        'max_dd': round(dd, 2),
        'avg_win': round(wins['profit'].mean(), 2) if len(wins) > 0 else 0.0,
        'avg_loss': round(losses['profit'].mean(), 2) if len(losses) > 0 else 0.0,
        'buy_trades': int(buy_count),
        'sell_trades': int(sell_count),
        'vetoed_sells': vetoed_sells,
        'vetoed_buys': vetoed_buys,
        'df': df_t
    }

def main():
    print("=" * 110)
    print("🔬 AUDIT SEKUENSIAL REAL-TIME: SIMULASI MARKET SINTETIS 3.500 CANDLE ($3910.89 ANCHOR)")
    print("   Membongkar Mengapa Model Gagal Tadi Pagi & Menguji Solusi Tanpa Filter Bodoh")
    print("=" * 110)
    
    csv_file = os.path.join(BASE_DIR, "DATA_SYNTHETIC_FORWARD_3M_XAUUSD.csv")
    if not os.path.exists(csv_file):
        print("Data belum ada, membuat data sintetis...")
        df_m15, df_h1, df_h4, df_d1, df_dxy = generate_forward_synthetic_market(3500, 3910.89, seed=2026)
    else:
        print("📥 Memuat data sintetis forward dari CSV...")
        df_m15 = pd.read_csv(csv_file)
        df_m15['time'] = pd.to_datetime(df_m15['time'])
        df_idx = df_m15.set_index('time')
        df_h1 = df_idx.resample('1h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'}).dropna()
        df_h4 = df_idx.resample('4h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'}).dropna()
        df_d1 = df_idx.resample('1D').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'tick_volume': 'sum'}).dropna()
        df_dxy = None

    model = joblib.load(os.path.join(BASE_DIR, "model_m15_canonical_65.pkl"))
    
    print("\n⏳ [1/3] Menjalankan Mode 1: Model Eksisting dengan Filter Asimetris (Kondisi Tadi Pagi)...")
    res_asym = run_step_by_step_simulation(df_m15, df_h1, df_h4, df_d1, df_dxy, model, mode="asymmetric_filter")
    
    print("⏳ [2/3] Menjalankan Mode 2: Model Pure Fixed Tanpa Filter Asimetris...")
    res_fixed = run_step_by_step_simulation(df_m15, df_h1, df_h4, df_d1, df_dxy, model, mode="pure_fixed")
    
    print("⏳ [3/3] Menjalankan Mode 3: Model Symmetric Adaptive Sniper (Solusi Baru Seimbang)...")
    res_sniper = run_step_by_step_simulation(df_m15, df_h1, df_h4, df_d1, df_dxy, model, mode="symmetric_sniper")
    
    print("\n" + "=" * 110)
    print("📊 REKAP HASIL SIMULASI PASAR BARU BELUM PERNAH ADA (3.500 CANDLE / 2.5 BULAN):")
    print("=" * 110)
    print(f"{'METRIK EVALUASI':<30} | {'1. MODEL ASIMETRIS (LAMA)':<24} | {'2. PURE FIXED':<24} | {'3. SYMMETRIC SNIPER':<24}")
    print("-" * 110)
    asym_comp = f"{res_asym['buy_trades']} BUY / {res_asym['sell_trades']} SELL"
    fixed_comp = f"{res_fixed['buy_trades']} BUY / {res_fixed['sell_trades']} SELL"
    sniper_comp = f"{res_sniper['buy_trades']} BUY / {res_sniper['sell_trades']} SELL"
    vetoed_str = f"{res_asym['vetoed_sells']} SELL DIBATALKAN"

    print(f"{'Total Transaksi Selesai':<30} | {res_asym['trades']:<24} | {res_fixed['trades']:<24} | {res_sniper['trades']:<24}")
    print(f"{'Komposisi (BUY / SELL)':<30} | {asym_comp:<24} | {fixed_comp:<24} | {sniper_comp:<24}")
    print(f"{'Sinyal SELL DIBLOKIR Filter':<30} | {vetoed_str:<24} | {'0 (Bebas Filter)':<24} | {'0 (Bebas Filter)':<24}")
    print(f"{'Win Rate (%)':<30} | {res_asym['wr']:>22.1f}% | {res_fixed['wr']:>22.1f}% | {res_sniper['wr']:>22.1f}%")
    print(f"{'Profit Factor (PF)':<30} | {res_asym['pf']:>23.2f} | {res_fixed['pf']:>23.2f} | {res_sniper['pf']:>23.2f}")
    print(f"{'Rerata Menang':<30} | +${res_asym['avg_win']:>21.2f} | +${res_fixed['avg_win']:>21.2f} | +${res_sniper['avg_win']:>21.2f}")
    print(f"{'Rerata Kalah':<30} | -${abs(res_asym['avg_loss']):>21.2f} | -${abs(res_fixed['avg_loss']):>21.2f} | -${abs(res_sniper['avg_loss']):>21.2f}")
    print(f"{'Max Drawdown (USD)':<30} | ${res_asym['max_dd']:>22.2f} | ${res_fixed['max_dd']:>22.2f} | ${res_sniper['max_dd']:>22.2f}")
    print(f"{'TOTAL NET PNL (USD)':<30} | +${res_asym['pnl']:>21.2f} | +${res_fixed['pnl']:>21.2f} | +${res_sniper['pnl']:>21.2f}")
    print("=" * 110)
    
    # Simpan data transaksi Mode 3 ke format JSON untuk visualisasi grafik
    chart_trades = []
    for idx, r in res_sniper['df'].iterrows():
        chart_trades.append({
            'id': int(r['id']),
            'type': str(r['type']),
            'entry_time': str(r['entry_time']),
            'exit_time': str(r['exit_time']),
            'entry_price': float(r['entry_price']),
            'tp_price': float(r['tp_price']),
            'sl_price': float(r['sl_price']),
            'exit_price': float(r['exit_price']),
            'profit': float(r['profit']),
            'result': str(r['result']),
            'bars': int(r['bars']),
            'reason': str(r['reason'])
        })
        
    candles_export = []
    for idx, r in df_m15.iterrows():
        t_ts = int(pd.to_datetime(r['time']).timestamp())
        candles_export.append({
            'time': t_ts,
            'time_str': str(r['time'])[:16],
            'open': float(r['open']),
            'high': float(r['high']),
            'low': float(r['low']),
            'close': float(r['close']),
            'volume': int(r['tick_volume'])
        })
        
    sim_export_data = {
        'summary': {
            'total_trades': res_sniper['trades'],
            'wins': res_sniper['wins'],
            'losses': res_sniper['losses'],
            'win_rate': res_sniper['wr'],
            'profit_factor': res_sniper['pf'],
            'net_pnl': res_sniper['pnl'],
            'max_dd': res_sniper['max_dd'],
            'avg_win': res_sniper['avg_win'],
            'avg_loss': res_sniper['avg_loss'],
            'buy_trades': res_sniper['buy_trades'],
            'sell_trades': res_sniper['sell_trades'],
            'start_price': 3910.89,
            'candles_count': len(df_m15)
        },
        'candles': candles_export,
        'trades': chart_trades
    }
    
    out_json = os.path.join(BASE_DIR, "synthetic_simulation_chart_data.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(sim_export_data, f)
    print(f"✅ Data chart simulasi tersimpan ke: {out_json}")
    
    out_js = os.path.join(BASE_DIR, "synthetic_simulation_chart_data.js")
    with open(out_js, "w", encoding="utf-8") as f:
        f.write("window.SYNTHETIC_SIM_DATA = " + json.dumps(sim_export_data) + ";\n")
    print(f"✅ File JS chart tersimpan ke: {out_js}")

if __name__ == '__main__':
    main()
