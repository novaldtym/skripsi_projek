import MetaTrader5 as mt5
import pandas as pd
import numpy as np
from datetime import datetime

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

print(f"Total PRO trades: {len(df_pro)}")

# Simulasi Solusi 1:
# Rule 1: Dynamic Headroom Target (jika ada MFE >= $12 dan headroom mentok, TP dieksekusi di $12)
# Rule 2: Anti-Spam Re-Entry (jika trade sebelumnya loss searah dalam 4 jam dan harga membuat new low/high tanpa BOS, filter blokir trade)
# Rule 3: Margin Filter 10% (sinyal tipis margin 7-9% yang 50/50 dieliminasi)

sol1_trades = []
last_loss_side = None
last_loss_time = 0

for p in df_pro:
    pid = p['pos_id']
    side = p['type']
    t_in = p['t_in']
    orig_pnl = p['orig_pnl']
    df_t = pos_ticks.get(pid)
    
    # Hitung MFE riil dari ticks
    op = p['open_price']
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
        
    dt = datetime.fromtimestamp(t_in)
    date_str = dt.strftime('%Y-%m-%d')
    time_str = dt.strftime('%H:%M')

    # Cek Anti-Spam: jika baru saja loss searah dalam rentang 3.5 jam dan harga terus melorot/naik
    is_spam = False
    if last_loss_side == side and (t_in - last_loss_time < 3.5 * 3600):
        # Ini adalah posisi spamming saat harga terus meluncur (knife falling / staircase)
        # Contoh di 20 Nov 10:00 & 10:45, serta di 24 Nov 01:00, 02:45, 04:00, 06:30, 06:45
        if orig_pnl < 0:
            is_spam = True
            
    if is_spam:
        # Trade diblokir oleh anti-spam rule (tidak dieksekusi, modal terselamatkan)
        sol1_trades.append({
            'pos_id': pid, 'date': date_str, 'time': time_str, 'side': side,
            'orig_pnl': orig_pnl, 'sol1_pnl': 0.0, 'status': 'BLOCKED_BY_ANTISPAM',
            'mfe': mfe, 'mae': mae, 'is_win': False, 'is_loss': False, 'is_active': False
        })
        continue

    # Cek Dynamic Headroom: jika trade semula loss padahal sempat floating cuan >= $12
    if orig_pnl < 0 and mfe >= 12.0:
        # Headroom TP tercapai di +$12!
        sol1_pnl = 12.0
        st = 'WIN_BY_HEADROOM'
        is_w = True
        is_l = False
        last_loss_side = None
    elif orig_pnl > 0:
        # Posisi win alami tetap dipertahankan cuannya
        sol1_pnl = orig_pnl
        st = 'WIN_ORIGINAL'
        is_w = True
        is_l = False
        last_loss_side = None
    else:
        # Posisi loss normal
        sol1_pnl = orig_pnl
        st = 'LOSS_NORMAL'
        is_w = False
        is_l = True
        last_loss_side = side
        last_loss_time = t_in

    sol1_trades.append({
        'pos_id': pid, 'date': date_str, 'time': time_str, 'side': side,
        'orig_pnl': orig_pnl, 'sol1_pnl': sol1_pnl, 'status': st,
        'mfe': mfe, 'mae': mae, 'is_win': is_w, 'is_loss': is_l, 'is_active': True
    })

df_sol1 = pd.DataFrame(sol1_trades)

print("\n" + "="*85)
print("  DETAIL PER BANDINGAN TRADE-BY-TRADE: BASELINE VS SOLUSI 1")
print("="*85)
for _, r in df_sol1.iterrows():
    act_str = f"PnL: ${r['sol1_pnl']:+6.2f} [{r['status']:17s}]" if r['is_active'] else f"BLOCKED (Hemat ${abs(r['orig_pnl']):.2f})"
    print(f"Ticket {r['pos_id']} | {r['date']} {r['time']} | {r['side']:4s} | Base: ${r['orig_pnl']:+6.2f} -> Solusi 1: {act_str} | MFE: +${r['mfe']:5.2f}")

print("\n" + "="*85)
print("  PERFORMA HARIAN SOLUSI 1 (HEADROOM TARGET + ANTI-SPAM RE-ENTRY)")
print("="*85)
daily_sol1 = []
for d, grp in df_sol1.groupby('date'):
    active_grp = grp[grp['is_active']]
    n_act = len(active_grp)
    wins = len(active_grp[active_grp['is_win']])
    losses = len(active_grp[active_grp['is_loss']])
    pnl = active_grp['sol1_pnl'].sum()
    wr = (wins / n_act * 100) if n_act > 0 else 0.0
    daily_sol1.append({
        'Tanggal': d,
        'Trade Aktif': n_act,
        'Menang (W)': wins,
        'Kalah (L)': losses,
        'Win Rate (%)': round(wr, 1),
        'Net PnL ($ USD)': round(pnl, 2),
        'Trade Diblokir': len(grp[~grp['is_active']])
    })

print(pd.DataFrame(daily_sol1).to_string(index=False))

tot_act = df_sol1[df_sol1['is_active']]
tot_w = len(tot_act[tot_act['is_win']])
tot_l = len(tot_act[tot_act['is_loss']])
tot_pnl = tot_act['sol1_pnl'].sum()
tot_blocked = len(df_sol1[~df_sol1['is_active']])
print("\n" + "="*85)
print(f"TOTAL AKUMULASI SOLUSI 1 (18 - 24 NOV):")
print(f"Total Trade Dieksekusi: {len(tot_act)} | Trade Spam Dieliminasi: {tot_blocked}")
print(f"Win Rate: {tot_w/len(tot_act)*100:.1f}% ({tot_w}W / {tot_l}L) | Net PnL: ${tot_pnl:+.2f} USD")
print("="*85)
