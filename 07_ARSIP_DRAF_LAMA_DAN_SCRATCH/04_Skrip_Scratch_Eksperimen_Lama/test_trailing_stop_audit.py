import os, sys, json, time, warnings
BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
os.chdir(BASE_DIR)

import MetaTrader5 as mt5
import pandas as pd
import numpy as np
from datetime import datetime

warnings.filterwarnings("ignore")

# Inisialisasi MT5 untuk ambil ticks riil 29 trade PRO
assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")

from_time = int(datetime(2026, 11, 17, 0, 0).timestamp())
to_time   = int(datetime(2026, 11, 25, 0, 0).timestamp())

deals = mt5.history_deals_get(from_time, to_time)
df_deals = pd.DataFrame(list(deals), columns=deals[0]._asdict().keys()) if deals else pd.DataFrame()

positions = {}
for _, row in df_deals.iterrows():
    pos_id = row['position_id']
    if pos_id not in positions:
        positions[pos_id] = []
    positions[pos_id].append(row)

closed_positions = []
for pos_id, dlist in positions.items():
    deal_in = next((d for d in dlist if d['entry'] == 0), None)
    deal_out = next((d for d in dlist if d['entry'] == 1), None)
    if deal_in is not None and deal_out is not None:
        closed_positions.append({
            'pos_id': pos_id,
            'magic': deal_in['magic'],
            'symbol': deal_in['symbol'],
            'type': 'BUY' if deal_in['type'] == 0 else 'SELL',
            'open_price': deal_in['price'],
            'close_price': deal_out['price'],
            't_in': deal_in['time'],
            't_out': deal_out['time'],
            'orig_pnl': deal_out['profit'],
            'comment': deal_out['comment']
        })

df_pro = [p for p in closed_positions if p['magic'] == 155701]
df_pro.sort(key=lambda x: x['t_in'])

# Ambil ticks riil untuk tiap posisi
pos_ticks = {}
for pos in df_pro:
    ticks = mt5.copy_ticks_range(pos['symbol'], pos['t_in'], pos['t_out'], mt5.COPY_TICKS_ALL)
    pos_ticks[pos['pos_id']] = pd.DataFrame(ticks) if (ticks is not None and len(ticks) > 0) else None

mt5.shutdown()

print(f"Total Posisi Riil PRO Terambil: {len(df_pro)} Trades")

# Fungsi Simulasi Trailing Stop Tick-by-Tick Murni
def simulate_trade_trailing(pos, df_ticks, trigger_profit, trail_distance, tp_max=25.0):
    """
    Simulasi tick-by-tick jalannya posisi dengan trailing stop riil.
    Lot size = 0.01 (1 pip = $0.10, $1.00 move per oz = $1.00 PnL untuk 0.01 lot di XAUUSD).
    """
    if df_ticks is None or len(df_ticks) == 0:
        return pos['orig_pnl'], 'ORIGINAL'
    
    op = pos['open_price']
    side = pos['type']
    orig_pnl = pos['orig_pnl']
    
    # SL awal (biasanya ~$6.50 s/d $8.00)
    current_sl_pnl = -7.00
    is_trailing_active = False
    peak_profit = 0.0
    
    for _, tick in df_ticks.iterrows():
        # Hitung current profit
        if side == 'BUY':
            curr_pnl = tick['bid'] - op
        else:
            curr_pnl = op - tick['ask']
            
        # Cek apakah menyentuh TP Max
        if curr_pnl >= tp_max:
            return tp_max, 'TP_HIT'
            
        # Update Peak Profit
        if curr_pnl > peak_profit:
            peak_profit = curr_pnl
            
        # Cek Aktivasi Trailing
        if not is_trailing_active:
            if peak_profit >= trigger_profit:
                is_trailing_active = True
                # SL awal digeser ke BEP (+0.50)
                current_sl_pnl = max(0.50, peak_profit - trail_distance)
        else:
            # Trailing aktif: naikkan SL jika peak bertambah
            new_sl = peak_profit - trail_distance
            if new_sl > current_sl_pnl:
                current_sl_pnl = new_sl
                
            # Cek apakah harga berbalik mengenai Trailing SL
            if curr_pnl <= current_sl_pnl:
                return round(current_sl_pnl, 2), 'TRAIL_HIT'
                
        # Cek apakah harga menyentuh Initial SL
        if curr_pnl <= current_sl_pnl:
            return round(current_sl_pnl, 2), 'SL_HIT'
            
    # Jika sampai candle close belum kena SL/TP, gunakan hasil akhir
    if is_trailing_active and current_sl_pnl > orig_pnl:
        return round(current_sl_pnl, 2), 'TRAIL_HELD'
    return orig_pnl, 'EXPIRY'

# Jalankan pengujian berbagai variasi Trailing Stop pada 29 Trade Riil MT5
results = []

configs = [
    ('BASELINE_NO_TRAIL', 999.0, 999.0, 'Tanpa Trailing (Baseline Saat Ini)'),
    ('TRAIL_AGGR_5_3', 5.0, 3.0, 'Trailing Agresif (Trigger +$5, Trail $3)'),
    ('TRAIL_MOD_8_4', 8.0, 4.0, 'Trailing Moderat (Trigger +$8, Trail $4)'),
    ('TRAIL_CONS_10_5', 10.0, 5.0, 'Trailing Konservatif (Trigger +$10, Trail $5)'),
    ('BEP_LOCK_8', 8.0, 999.0, 'Lock BEP Saja (Trigger +$8, Geser SL ke +$0.50, Tanpa Trail)'),
    ('BEP_LOCK_10', 10.0, 999.0, 'Lock BEP Saja (Trigger +$10, Geser SL ke +$0.50, Tanpa Trail)'),
]

for name, trig, dist, desc in configs:
    trades_sim = []
    for p in df_pro:
        df_t = pos_ticks.get(p['pos_id'])
        if name == 'BASELINE_NO_TRAIL':
            pnl = p['orig_pnl']
            reason = 'ORIG'
        elif 'BEP_LOCK' in name:
            # Lock BEP: jika pernah capai trigger, minimal PnL = +0.50 jika aslinya loss
            # jika aslinya win lebih besar dari trigger, tetap pnl asli
            op = p['open_price']
            side = p['type']
            if df_t is not None and len(df_t) > 0:
                mfe = (df_t['bid'].max() - op) if side == 'BUY' else (op - df_t['ask'].min())
            else:
                mfe = 0.0
            if p['orig_pnl'] > 0:
                pnl = p['orig_pnl']
                reason = 'WIN_ORIG'
            elif mfe >= trig:
                pnl = 0.50
                reason = 'BEP_SAVED'
            else:
                pnl = p['orig_pnl']
                reason = 'LOSS_ORIG'
        else:
            pnl, reason = simulate_trade_trailing(p, df_t, trig, dist)
            
        trades_sim.append({
            'pos_id': p['pos_id'],
            'type': p['type'],
            'date': datetime.fromtimestamp(p['t_in']).strftime('%Y-%m-%d'),
            'orig_pnl': p['orig_pnl'],
            'sim_pnl': pnl,
            'reason': reason
        })
        
    df_res = pd.DataFrame(trades_sim)
    n = len(df_res)
    w = len(df_res[df_res['sim_pnl'] > 0])
    l = len(df_res[df_res['sim_pnl'] < 0])
    wr = w / n * 100
    tot_pnl = df_res['sim_pnl'].sum()
    gross_w = df_res[df_res['sim_pnl'] > 0]['sim_pnl'].sum()
    gross_l = abs(df_res[df_res['sim_pnl'] < 0]['sim_pnl'].sum())
    pf = gross_w / gross_l if gross_l > 0 else 99.0
    
    cum = df_res['sim_pnl'].cumsum()
    peak = cum.cummax()
    dd = (peak - cum).max()
    
    results.append({
        'Nama Skema': name,
        'Deskripsi': desc,
        'Total Trade': n,
        'Win': w,
        'Loss': l,
        'Win Rate (%)': round(wr, 1),
        'Net PnL ($)': round(tot_pnl, 2),
        'Profit Factor': round(pf, 2),
        'Max Drawdown ($)': round(dd, 2),
        'df': df_res
    })

print("\n" + "="*95)
print("  HASIL AUDIT KOMPARASI TRAILING STOP PADA 29 TRANSAKSI RIIL LIVE MT5 (18-24 NOV)")
print("="*95)
df_summary = pd.DataFrame(results)[['Nama Skema', 'Win', 'Loss', 'Win Rate (%)', 'Net PnL ($)', 'Profit Factor', 'Max Drawdown ($)']]
print(df_summary.to_string(index=False))

# Detail transaksi yang berubah dari Loss menjadi Win/BEP pada TRAIL_MOD_8_4 vs BASELINE
print("\n" + "="*95)
print("  DETAIL 7 TRANSAKSI LOSS YANG BERUBAH DENGAN TRAILING STOP (MODERAT +$8 TRAIL $4)")
print("="*95)
df_mod = next(r for r in results if r['Nama Skema'] == 'TRAIL_MOD_8_4')['df']
df_base = next(r for r in results if r['Nama Skema'] == 'BASELINE_NO_TRAIL')['df']

changed = []
for i in range(len(df_mod)):
    r_mod = df_mod.iloc[i]
    r_base = df_base.iloc[i]
    if r_base['orig_pnl'] < 0 and r_mod['sim_pnl'] > 0:
        changed.append({
            'Pos ID': r_mod['pos_id'],
            'Tgl': r_mod['date'],
            'Type': r_mod['type'],
            'Orig PnL ($)': r_base['orig_pnl'],
            'Trailing PnL ($)': r_mod['sim_pnl'],
            'Status': r_mod['reason']
        })
print(pd.DataFrame(changed).to_string(index=False))

# Apa yang terjadi pada Transaksi Menang Besar (Big Winners)?
print("\n" + "="*95)
print("  DAMPAK TRAILING STOP PADA TRANSAKSI MENANG BESAR (BIG WINNERS)")
print("="*95)
big_winners = []
for i in range(len(df_mod)):
    r_mod = df_mod.iloc[i]
    r_base = df_base.iloc[i]
    if r_base['orig_pnl'] >= 20.0:
        big_winners.append({
            'Pos ID': r_mod['pos_id'],
            'Tgl': r_mod['date'],
            'Orig PnL ($)': r_base['orig_pnl'],
            'Trailing PnL ($)': r_mod['sim_pnl'],
            'Selisih ($)': round(r_mod['sim_pnl'] - r_base['orig_pnl'], 2)
        })
print(pd.DataFrame(big_winners).to_string(index=False))
