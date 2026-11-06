import os, sys, datetime
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.abspath('.'))
sys.path.insert(0, 'd:/SKRIPSI INFORMATIKA')
import pandas as pd
import numpy as np
import MetaTrader5 as mt5

if not mt5.initialize(): sys.exit(1)
sym = "XAUUSD" if mt5.symbol_info("XAUUSD") else "XAUUSDm"

df_trades = pd.read_excel('Laporan_Forward_Testing_Model_Terbaru_SMC.xlsx', sheet_name='Trade Log Skripsi 65F (v5.2)')
rates_m15 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 1500)
mt5.shutdown()

df_m = pd.DataFrame(rates_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)

trade_sim_data = []
for idx, r in df_trades.iterrows():
    t_open = pd.to_datetime(r['Waktu Open'])
    t_utc = t_open - pd.Timedelta(hours=7)
    cand_t = t_utc.floor('15min')
    if cand_t in df_m.index:
        idx_loc = df_m.index.get_loc(cand_t)
        sub_c = df_m.iloc[idx_loc+1:idx_loc+30].copy()
        trade_sim_data.append({
            'trade_ke': r['Trade Ke-'],
            'orig_hasil': r['Hasil'],
            'orig_pnl': r['Profit ($ USD)'],
            'type': r['Tipe'],
            'entry': r['Harga Entry'],
            'sub_c': sub_c
        })

print(f"Total trade loaded for smart exit simulation: {len(trade_sim_data)}")

# Simulate with different Trailing / BEP thresholds
# Baseline:
# TP +8.50, SL -6.50, NO BEP, NO Trailing
# Experiment Variations:
# Var A: BEP Lock at +$4.50 (Lock SL at +$0.50 profit)
# Var B: BEP Lock at +$4.00 (Lock SL at +$0.50 profit) + Trailing 2.50 buffer if peak >= 7.00
# Var C: BEP Lock at +$3.50 + Horizon Exit 5 bars (75m)
# Var D: Dynamic TP +7.00 / SL -6.50 + BEP Lock at +4.00

def run_simulation(bep_trigger, bep_lock, trailing_trigger, trailing_buffer, tp_target=8.50, sl_target=6.50, max_bars=10):
    results = []
    for t in trade_sim_data:
        entry = t['entry']
        ttype = t['type']
        sub_c = t['sub_c']
        
        cur_sl = (entry - sl_target) if ttype == 'BUY' else (entry + sl_target)
        cur_tp = (entry + tp_target) if ttype == 'BUY' else (entry - tp_target)
        
        peak_profit = 0.0
        final_pnl = None
        final_hasil = None
        
        bar_count = 0
        for _, bar in sub_c.iterrows():
            bar_count += 1
            hi = bar['high']
            lo = bar['low']
            cl = bar['close']
            
            # Check current floating profit
            if ttype == 'BUY':
                bar_max_profit = hi - entry
                bar_min_profit = lo - entry
                close_profit = cl - entry
            else:
                bar_max_profit = entry - lo
                bar_min_profit = entry - hi
                close_profit = entry - cl
                
            if bar_max_profit > peak_profit:
                peak_profit = bar_max_profit
                
            # Trailing & BEP adjustments:
            if trailing_trigger and peak_profit >= trailing_trigger:
                # Trail by trailing_buffer
                if ttype == 'BUY':
                    trail_sl = entry + (peak_profit - trailing_buffer)
                    if trail_sl > cur_sl: cur_sl = trail_sl
                else:
                    trail_sl = entry - (peak_profit - trailing_buffer)
                    if trail_sl < cur_sl: cur_sl = trail_sl
            elif bep_trigger and peak_profit >= bep_trigger:
                if ttype == 'BUY':
                    lock_sl = entry + bep_lock
                    if lock_sl > cur_sl: cur_sl = lock_sl
                else:
                    lock_sl = entry - bep_lock
                    if lock_sl < cur_sl: cur_sl = lock_sl
                    
            # Check exit on this bar:
            if ttype == 'BUY':
                if lo <= cur_sl:
                    pnl = cur_sl - entry
                    final_pnl = pnl
                    final_hasil = 'WIN' if pnl > 0.1 else 'LOSS'
                    break
                elif hi >= cur_tp:
                    pnl = tp_target
                    final_pnl = pnl
                    final_hasil = 'WIN'
                    break
            else:
                if hi >= cur_sl:
                    pnl = entry - cur_sl
                    final_pnl = pnl
                    final_hasil = 'WIN' if pnl > 0.1 else 'LOSS'
                    break
                elif lo <= cur_tp:
                    pnl = tp_target
                    final_pnl = pnl
                    final_hasil = 'WIN'
                    break
                    
            # Horizon exit if max_bars reached
            if max_bars and bar_count >= max_bars:
                final_pnl = close_profit
                final_hasil = 'WIN' if close_profit > 0.1 else 'LOSS'
                break
                
        if final_pnl is None:
            final_pnl = close_profit
            final_hasil = 'WIN' if close_profit > 0.1 else 'LOSS'
            
        results.append({'hasil': final_hasil, 'pnl': final_pnl})
        
    wins = sum(1 for r in results if r['hasil'] == 'WIN')
    losses = sum(1 for r in results if r['hasil'] == 'LOSS')
    pnl_sum = sum(r['pnl'] for r in results)
    wr = wins / len(results) * 100
    ratio = losses / wins if wins > 0 else 999
    return wins, losses, wr, ratio, pnl_sum

print("\n" + "="*85)
print("HASIL SIMULASI EXPERIMENTAL EXIT & MANAGEMENT PADA 38 LIVE TRADES")
print("="*85)

# Test various configs:
configs = [
    ("Baseline (No BEP, No Trail, TP 8.5, SL 6.5)", None, None, None, None, 8.50, 6.50, None),
    ("Config 1: BEP Lock +$0.50 at Peak >= $4.50", 4.50, 0.50, None, None, 8.50, 6.50, None),
    ("Config 2: BEP Lock +$0.50 at Peak >= $4.00 + Trailing at Peak >= $7.00", 4.00, 0.50, 7.00, 2.50, 8.50, 6.50, None),
    ("Config 3: BEP Lock +$0.50 at Peak >= $3.50 + Trailing at Peak >= $6.00", 3.50, 0.50, 6.00, 2.00, 8.50, 6.50, None),
    ("Config 4: Smart TP $7.50 / SL $6.50 + BEP Lock at Peak >= $4.00", 4.00, 0.50, 6.50, 2.00, 7.50, 6.50, None),
    ("Config 5: Smart TP $7.00 / SL $6.00 + BEP Lock at Peak >= $3.50", 3.50, 0.50, 5.50, 2.00, 7.00, 6.00, None),
    ("Config 6: BEP Lock at $4.00 + Horizon Exit 5 Bars (75 Min)", 4.00, 0.50, 7.00, 2.00, 8.50, 6.50, 5),
    ("Config 7: BEP Lock at $3.50 + Horizon Exit 5 Bars (75 Min)", 3.50, 0.50, 6.00, 2.00, 8.50, 6.50, 5),
]

for name, bep_trig, bep_l, trail_trig, trail_buf, tp, sl, max_b in configs:
    w, l, wr, r, pnl = run_simulation(bep_trig, bep_l, trail_trig, trail_buf, tp, sl, max_b)
print("\n" + "="*85)
print("DETAIL TRADE YANG BERUBAH DARI LOSS MENJADI WIN (PADA CONFIG 3):")
print("="*85)

for t in trade_sim_data:
    entry = t['entry']; ttype = t['type']; sub_c = t['sub_c']
    cur_sl = (entry - 6.50) if ttype == 'BUY' else (entry + 6.50)
    cur_tp = (entry + 8.50) if ttype == 'BUY' else (entry - 8.50)
    peak_profit = 0.0; final_pnl = None; final_hasil = None
    for _, bar in sub_c.iterrows():
        hi = bar['high']; lo = bar['low']; cl = bar['close']
        bar_max_profit = (hi - entry) if ttype == 'BUY' else (entry - lo)
        if bar_max_profit > peak_profit: peak_profit = bar_max_profit
        if peak_profit >= 6.00:
            trail_sl = (entry + peak_profit - 2.00) if ttype == 'BUY' else (entry - peak_profit + 2.00)
            if ttype == 'BUY' and trail_sl > cur_sl: cur_sl = trail_sl
            elif ttype == 'SELL' and trail_sl < cur_sl: cur_sl = trail_sl
        elif peak_profit >= 3.50:
            lock_sl = (entry + 0.50) if ttype == 'BUY' else (entry - 0.50)
            if ttype == 'BUY' and lock_sl > cur_sl: cur_sl = lock_sl
            elif ttype == 'SELL' and lock_sl < cur_sl: cur_sl = lock_sl
        if ttype == 'BUY':
            if lo <= cur_sl: final_pnl = cur_sl - entry; final_hasil = 'WIN' if final_pnl > 0.1 else 'LOSS'; break
            elif hi >= cur_tp: final_pnl = 8.50; final_hasil = 'WIN'; break
        else:
            if hi >= cur_sl: final_pnl = entry - cur_sl; final_hasil = 'WIN' if final_pnl > 0.1 else 'LOSS'; break
            elif lo <= cur_tp: final_pnl = 8.50; final_hasil = 'WIN'; break
    if final_pnl is None:
        final_pnl = (cl - entry) if ttype == 'BUY' else (entry - cl)
        final_hasil = 'WIN' if final_pnl > 0.1 else 'LOSS'
    if t['orig_hasil'] == 'LOSS' and final_hasil == 'WIN':
        tk = t['trade_ke']
        print(f"Trade #{tk:2d} ({ttype:4s} @ {entry:.2f}): Semula LOSS (-$6.50) ──► BERUBAH JADI WIN (+${final_pnl:5.2f}) | Peak Floating Sempat: +${peak_profit:.2f}")

