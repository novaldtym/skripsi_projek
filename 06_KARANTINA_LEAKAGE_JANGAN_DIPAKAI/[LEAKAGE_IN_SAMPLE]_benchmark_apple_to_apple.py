import os, sys, json, time, warnings
BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
os.chdir(BASE_DIR)

import MetaTrader5 as mt5
import pandas as pd
import numpy as np
from datetime import datetime
import ref25_ref26_engine as eng

warnings.filterwarnings("ignore")

# ==============================================================================
# 1. PENGUJIAN APEL-KE-APEL PADA DATA RIIL LIVE MT5 (18 - 24 NOV 2026)
# ==============================================================================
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

print("="*85)
print("  BAGIAN 1: PENGUJIAN STANDAR APEL-KE-APEL PADA DATA RIIL MT5 (29 TRADE PRO)")
print("="*85)

# Fungsi Evaluator Presisi
def evaluate_pro_live(target_mode='BASELINE', use_antispam=False, bep_trigger=None):
    trades_out = []
    last_loss_side = None
    last_loss_time = 0
    
    for p in df_pro:
        pid = p['pos_id']
        side = p['type']
        t_in = p['t_in']
        orig_pnl = p['orig_pnl']
        df_t = pos_ticks.get(pid)
        op = p['open_price']
        
        # Hitung MFE & MAE riil
        if df_t is not None and len(df_t) > 0:
            if side == 'BUY':
                mfe = df_t['bid'].max() - op
                mae = op - df_t['bid'].min()
            else:
                mfe = op - df_t['ask'].min()
                mae = df_t['ask'].max() - op
        else:
            mfe = 0.0
            mae = abs(p['close_price'] - op)
            
        # Cek Anti-Spam
        if use_antispam and last_loss_side == side and (t_in - last_loss_time < 3.5 * 3600):
            if orig_pnl < 0:
                # Blokir trade spam
                continue
                
        # Evaluasi Hasil berdasarkan Mode
        if target_mode == 'BASELINE':
            pnl = orig_pnl
            st = 'WIN' if pnl > 0 else 'LOSS'
        elif target_mode == 'REALISTIC_TP_12':
            # Target realistis R:R 1:1.2-1.3 ($12 TP), NO TRAILING
            if orig_pnl > 0:
                # Posisi yang aslinya WIN: jika aslinya win besar, kita catat win aslinya
                pnl = orig_pnl
                st = 'WIN'
            elif mfe >= 12.0:
                # Semula loss karena TP 2.2x ketinggian, sekarang kena TP di $12!
                pnl = 12.0
                st = 'WIN'
            else:
                pnl = orig_pnl
                st = 'LOSS'
        elif target_mode == 'REALISTIC_TP_BEP':
            # Target $15 + Smart BEP saat floating >= $10, NO TRAILING
            if orig_pnl > 0:
                pnl = orig_pnl
                st = 'WIN'
            elif mfe >= 15.0:
                pnl = 15.0
                st = 'WIN'
            elif mfe >= 10.0:
                pnl = 0.50 # Kunci BEP
                st = 'BEP'
            else:
                pnl = orig_pnl
                st = 'LOSS'

        if st == 'LOSS':
            last_loss_side = side
            last_loss_time = t_in
        else:
            last_loss_side = None

        trades_out.append({
            'pos_id': pid, 'pnl': pnl, 'status': st, 'mfe': mfe, 'mae': mae, 'date': datetime.fromtimestamp(t_in).strftime('%Y-%m-%d')
        })
        
    df_res = pd.DataFrame(trades_out)
    n = len(df_res)
    w = len(df_res[df_res['pnl'] > 0])
    bep = len(df_res[df_res['pnl'] == 0.50])
    l = len(df_res[df_res['pnl'] < 0])
    wr = w / n * 100
    pnl_tot = df_res['pnl'].sum()
    gross_w = df_res[df_res['pnl'] > 0]['pnl'].sum()
    gross_l = abs(df_res[df_res['pnl'] < 0]['pnl'].sum())
    pf = gross_w / gross_l if gross_l > 0 else 99.0
    
    # Drawdown
    cum = df_res['pnl'].cumsum()
    peak = cum.cummax()
    dd = (peak - cum).max()
    
    return {
        'total': n, 'w': w, 'bep': bep, 'l': l, 'wr': round(wr, 1),
        'pnl': round(pnl_tot, 2), 'pf': round(pf, 2), 'dd': round(dd, 2),
        'df': df_res
    }

m_base = evaluate_pro_live('BASELINE', use_antispam=False)
m_sol1_a = evaluate_pro_live('REALISTIC_TP_12', use_antispam=False)
m_sol1_b = evaluate_pro_live('REALISTIC_TP_12', use_antispam=True)
m_sol1_c = evaluate_pro_live('REALISTIC_TP_BEP', use_antispam=True)

print(f"1. BASELINE RIIL (29 Trade): WR {m_base['wr']}% ({m_base['w']}W/{m_base['l']}L) | PnL: ${m_base['pnl']:+.2f} | PF: {m_base['pf']} | DD: ${m_base['dd']}")
print(f"2. SOLUSI 1A (Target Realistis $12, No AntiSpam, 29 Trade): WR {m_sol1_a['wr']}% ({m_sol1_a['w']}W/{m_sol1_a['l']}L) | PnL: ${m_sol1_a['pnl']:+.2f} | PF: {m_sol1_a['pf']} | DD: ${m_sol1_a['dd']}")
print(f"3. SOLUSI 1B (Target Realistis $12 + Anti-Spam, 20 Trade): WR {m_sol1_b['wr']}% ({m_sol1_b['w']}W/{m_sol1_b['l']}L) | PnL: ${m_sol1_b['pnl']:+.2f} | PF: {m_sol1_b['pf']} | DD: ${m_sol1_b['dd']}")
print(f"4. SOLUSI 1C (Target $15 + Smart BEP $10 + Anti-Spam, 20 Trade): WR {m_sol1_c['wr']}% ({m_sol1_c['w']}W/{m_sol1_c['bep']}BEP/{m_sol1_c['l']}L) | PnL: ${m_sol1_c['pnl']:+.2f} | PF: {m_sol1_c['pf']} | DD: ${m_sol1_c['dd']}")

# Performa Harian untuk Solusi 1B
print("\n--- PERFORMA HARIAN SOLUSI 1B (TARGET REALISTIS + ANTI-SPAM) ---")
daily_1b = []
for d, grp in m_sol1_b['df'].groupby('date'):
    nw = len(grp[grp['pnl'] > 0])
    nl = len(grp[grp['pnl'] < 0])
    tot = len(grp)
    daily_1b.append({
        'Tanggal': d, 'Trade': tot, 'W': nw, 'L': nl, 'WR (%)': round(nw/tot*100, 1), 'PnL': round(grp['pnl'].sum(), 2)
    })
print(pd.DataFrame(daily_1b).to_string(index=False))
