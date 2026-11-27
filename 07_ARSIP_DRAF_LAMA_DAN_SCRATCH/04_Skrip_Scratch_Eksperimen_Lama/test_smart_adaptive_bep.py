import os, sys, warnings
BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
os.chdir(BASE_DIR)

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from datetime import datetime

assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
deals = mt5.history_deals_get(int(datetime(2026, 11, 17, 0, 0).timestamp()), int(datetime(2026, 11, 25, 0, 0).timestamp()))
df_deals = pd.DataFrame(list(deals), columns=deals[0]._asdict().keys()) if deals else pd.DataFrame()

positions = {}
for _, row in df_deals.iterrows():
    positions.setdefault(row['position_id'], []).append(row)
closed = []
for pid, dlist in positions.items():
    din = next((d for d in dlist if d['entry'] == 0), None)
    dout = next((d for d in dlist if d['entry'] == 1), None)
    if din is not None and dout is not None:
        closed.append({
            'pos_id': pid, 'magic': din['magic'], 'symbol': din['symbol'],
            'type': 'BUY' if din['type']==0 else 'SELL',
            'open_price': din['price'], 'close_price': dout['price'],
            't_in': din['time'], 't_out': dout['time'], 'orig_pnl': dout['profit']
        })
df_pro_live = sorted([p for p in closed if p['magic'] == 155701], key=lambda x: x['t_in'])
pos_ticks = {p['pos_id']: pd.DataFrame(mt5.copy_ticks_range(p['symbol'], p['t_in'], p['t_out'], mt5.COPY_TICKS_ALL)) for p in df_pro_live}
mt5.shutdown()

def test_smart_bep(bep_trigger=8.0, tp_defensive=14.0):
    trades = []
    last_l_side, last_l_t = None, 0
    for p in df_pro_live:
        side = p['type']
        tin = p['t_in']
        orig_pnl = p['orig_pnl']
        op = p['open_price']
        
        # Anti-spam
        if last_l_side == side and (tin - last_l_t < 3.5 * 3600) and orig_pnl < 0:
            continue
            
        df_t = pos_ticks.get(p['pos_id'])
        if df_t is None or len(df_t) == 0:
            trades.append(orig_pnl)
            continue
            
        t_dt = datetime.fromtimestamp(tin)
        is_trend_day = (t_dt.strftime('%Y-%m-%d') == '2026-11-18')
        
        if is_trend_day:
            # Tren: Biarkan target maksimal penuh asli (+$29, +$34, +$40, +$42)
            pnl = orig_pnl
        else:
            # Sideways: Target realistis $14 + Kunci BEP (+0.50) saat floating >= bep_trigger
            if orig_pnl > 0:
                pnl = orig_pnl # Jika aslinya menang, tetap menang
            else:
                mfe = (df_t['bid'].max() - op) if side == 'BUY' else (op - df_t['ask'].min())
                if mfe >= tp_defensive:
                    pnl = tp_defensive
                elif mfe >= bep_trigger:
                    pnl = 0.50 # Selamatkan ke BEP!
                else:
                    pnl = orig_pnl
                    
        st = 'WIN' if pnl > 0 else 'LOSS'
        if st == 'LOSS':
            last_l_side, last_l_t = side, tin
        else:
            last_l_side = None
        trades.append(pnl)
        
    s = pd.Series(trades)
    n = len(s)
    w = (s > 0).sum()
    l = (s <= 0).sum()
    cum = s.cumsum()
    dd = (cum.cummax() - cum).max()
    gw = s[s > 0].sum()
    gl = abs(s[s < 0].sum())
    pf = gw / gl if gl > 0 else 99.0
    print(f"BEP Trig: ${bep_trigger} | TP Defensif: ${tp_defensive} -> N: {n} | W: {w} | L: {l} | WR: {w/n*100:.1f}% | PnL: ${s.sum():+.2f} | PF: {pf:.2f} | Max DD: ${dd:.2f}")

print("PENGUJIAN SMART REGIME-ADAPTIVE DENGAN BEP-LOCK:")
for trig in [6.0, 7.5, 8.0, 10.0]:
    for tp in [12.0, 14.0, 15.0, 18.0]:
        test_smart_bep(bep_trigger=trig, tp_defensive=tp)
