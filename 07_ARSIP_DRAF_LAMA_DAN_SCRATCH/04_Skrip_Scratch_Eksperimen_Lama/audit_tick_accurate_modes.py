import MetaTrader5 as mt5
import pandas as pd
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

print(f"Memuat ticks riil untuk {len(closed_positions)} posisi...")
pos_ticks = {}
for pos in closed_positions:
    ticks = mt5.copy_ticks_range(pos['symbol'], pos['t_in'], pos['t_out'], mt5.COPY_TICKS_ALL)
    if ticks is not None and len(ticks) > 0:
        pos_ticks[pos['pos_id']] = pd.DataFrame(ticks)
    else:
        rates = mt5.copy_rates_range(pos['symbol'], mt5.TIMEFRAME_M1, pos['t_in'], pos['t_out'])
        pos_ticks[pos['pos_id']] = pd.DataFrame(rates) if rates is not None else None

mt5.shutdown()

def replay_trade(pos, mode='BASELINE', tp_dist=None, bep_trigger=None, trail_dist=None):
    df_t = pos_ticks.get(pos['pos_id'])
    side = pos['type']
    op = pos['open_price']
    orig_pnl = pos['orig_pnl']
    
    if df_t is None or len(df_t) == 0:
        return orig_pnl, ('WIN' if orig_pnl > 0 else 'LOSS'), 'NO_TICKS'
    
    if mode == 'BASELINE':
        return orig_pnl, ('WIN' if orig_pnl > 0 else 'LOSS'), 'ORIGINAL'

    # Jarak SL awal riil
    # Jika loss riil -10 -> sl approx 10 pt
    sl_dist = abs(orig_pnl) if orig_pnl < 0 else 10.0
    sl_dist = max(sl_dist, 6.0)
    
    # Target TP
    if tp_dist is None:
        target_tp = sl_dist * 1.3 # Default 1:1.3
    else:
        target_tp = tp_dist
        
    cur_sl = (op - sl_dist) if side == 'BUY' else (op + sl_dist)
    target_price = (op + target_tp) if side == 'BUY' else (op - target_tp)
    bep_active = False
    
    # Replay barisan ticks
    is_tick = 'bid' in df_t.columns
    for _, row in df_t.iterrows():
        bid = row['bid'] if is_tick else row['low']
        ask = row['ask'] if is_tick else row['high']
        cur_px = bid if side == 'BUY' else ask
        
        # 1. Cek Take Profit
        if side == 'BUY':
            if bid >= target_price:
                pnl = (target_price - op) * 1.0
                return round(pnl, 2), 'WIN', 'HIT_TP'
        else:
            if ask <= target_price:
                pnl = (op - target_price) * 1.0
                return round(pnl, 2), 'WIN', 'HIT_TP'
                
        # 2. Cek BEP Trigger
        if bep_trigger is not None and not bep_active:
            floating = (bid - op) if side == 'BUY' else (op - ask)
            if floating >= bep_trigger:
                bep_active = True
                cur_sl = (op + 0.50) if side == 'BUY' else (op - 0.50)
                
        # 3. Cek Trailing Stop
        if trail_dist is not None:
            floating = (bid - op) if side == 'BUY' else (op - ask)
            if floating >= trail_dist:
                if side == 'BUY':
                    cur_sl = max(cur_sl, bid - trail_dist)
                else:
                    cur_sl = min(cur_sl, ask + trail_dist)
                    
        # 4. Cek Stop Loss / BEP Hit
        if side == 'BUY':
            if bid <= cur_sl:
                pnl = (cur_sl - op) * 1.0
                st = 'WIN' if pnl > 0.50 else ('BEP' if pnl >= 0 else 'LOSS')
                return round(pnl, 2), st, ('HIT_BEP' if bep_active else 'HIT_SL')
        else:
            if ask >= cur_sl:
                pnl = (op - cur_sl) * 1.0
                st = 'WIN' if pnl > 0.50 else ('BEP' if pnl >= 0 else 'LOSS')
                return round(pnl, 2), st, ('HIT_BEP' if bep_active else 'HIT_SL')

    # Jika trade selesai sesuai exit aslinya
    return orig_pnl, ('WIN' if orig_pnl > 0 else 'LOSS'), 'EXIT_NORMAL'

# Bandingkan untuk PRO
df_pro = [p for p in closed_positions if p['magic'] == 155701]
df_pro.sort(key=lambda x: x['t_in'])

print(f"\nAudit komparasi pada {len(df_pro)} posisi PRO:")
results = []
for p in df_pro:
    pnl_base, st_base, r_base = replay_trade(p, mode='BASELINE')
    # Mode 1: Target Realistis R:R 1:1.3 (TP = 1.3 * SL), TANPA TRAILING, TANPA BEP
    pnl_m1, st_m1, r_m1 = replay_trade(p, mode='M1', tp_dist=12.0)
    # Mode 2: Target Realistis + Smart BEP di +$10 (Kunci 0 risk), TANPA TRAILING
    pnl_m2, st_m2, r_m2 = replay_trade(p, mode='M2', tp_dist=15.0, bep_trigger=10.0)
    
    results.append({
        'pos_id': p['pos_id'],
        'time': datetime.fromtimestamp(p['t_in']).strftime('%d-%m %H:%M'),
        'side': p['type'],
        'open': p['open_price'],
        'base_pnl': pnl_base,
        'base_st': st_base,
        'm1_pnl': pnl_m1,
        'm1_st': st_m1,
        'm1_r': r_m1,
        'm2_pnl': pnl_m2,
        'm2_st': st_m2,
        'm2_r': r_m2
    })

df_res = pd.DataFrame(results)
print(df_res.to_string())

print("\n" + "="*70)
print("RINGKASAN TOTAL PRO:")
print(f"BASELINE: Net PnL = ${df_res['base_pnl'].sum():+.2f} | Win Rate = {len(df_res[df_res['base_pnl']>0])/len(df_res)*100:.1f}% ({len(df_res[df_res['base_pnl']>0])}W / {len(df_res[df_res['base_pnl']<=0])}L)")
print(f"MODE 1 (Target Realistis $12, NO TRAILING, NO BEP): Net PnL = ${df_res['m1_pnl'].sum():+.2f} | Win Rate = {len(df_res[df_res['m1_pnl']>0])/len(df_res)*100:.1f}% ({len(df_res[df_res['m1_pnl']>0])}W / {len(df_res[df_res['m1_pnl']<=0])}L)")
print(f"MODE 2 (Target Realistis $15 + Smart BEP di $10, NO TRAILING): Net PnL = ${df_res['m2_pnl'].sum():+.2f} | Win Rate = {len(df_res[df_res['m2_pnl']>0])/len(df_res)*100:.1f}% ({len(df_res[df_res['m2_pnl']>0])}W / {len(df_res[df_res['m2_pnl']<=0])}L)")
print("="*70)
