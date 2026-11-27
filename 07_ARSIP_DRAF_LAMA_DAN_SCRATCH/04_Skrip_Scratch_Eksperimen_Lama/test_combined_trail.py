import os, sys, warnings
BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
import MetaTrader5 as mt5, pandas as pd, numpy as np
from datetime import datetime

assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
deals = mt5.history_deals_get(int(datetime(2026, 11, 17, 0, 0).timestamp()), int(datetime(2026, 11, 25, 0, 0).timestamp()))
df_deals = pd.DataFrame(list(deals), columns=deals[0]._asdict().keys())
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
pro = sorted([p for p in closed if p['magic'] == 155701], key=lambda x: x['t_in'])
pos_ticks = {p['pos_id']: pd.DataFrame(mt5.copy_ticks_range(p['symbol'], p['t_in'], p['t_out'], mt5.COPY_TICKS_ALL)) for p in pro}
mt5.shutdown()

def sim(trig, dist, antispam=True, realistic_tp=15.0):
    trades = []
    last_l_side, last_l_t = None, 0
    for p in pro:
        side, tin, orig_pnl, op = p['type'], p['t_in'], p['orig_pnl'], p['open_price']
        if antispam and last_l_side == side and (tin - last_l_t < 3.5 * 3600) and orig_pnl < 0:
            continue
        df_t = pos_ticks.get(p['pos_id'])
        if df_t is None or len(df_t) == 0:
            trades.append(orig_pnl)
            continue
        peak = 0.0
        cur_sl = -7.0
        active = False
        res_pnl = orig_pnl
        for _, t in df_t.iterrows():
            cpnl = (t['bid'] - op) if side == 'BUY' else (op - t['ask'])
            if cpnl >= realistic_tp:
                res_pnl = realistic_tp
                break
            if cpnl > peak:
                peak = cpnl
            if trig is not None:
                if not active and peak >= trig:
                    active = True
                    cur_sl = max(0.50, peak - dist)
                elif active:
                    if peak - dist > cur_sl:
                        cur_sl = peak - dist
                    if cpnl <= cur_sl:
                        res_pnl = cur_sl
                        break
            if cpnl <= cur_sl:
                res_pnl = cur_sl
                break
        st = 'WIN' if res_pnl > 0 else 'LOSS'
        if st == 'LOSS':
            last_l_side, last_l_t = side, tin
        else:
            last_l_side = None
        trades.append(res_pnl)
    w = sum(1 for x in trades if x > 0)
    l = sum(1 for x in trades if x <= 0)
    n = len(trades)
    cum = pd.Series(trades).cumsum()
    dd = (cum.cummax() - cum).max()
    print(f"Trig:{str(trig):5s} | Dist:{str(dist):5s} | AntiSpam:{str(antispam):5s} | TP:{str(realistic_tp):5s} -> N:{n:2d} | W:{w:2d} | L:{l:2d} | WR:{w/n*100:5.1f}% | PnL:${sum(trades):+7.2f} | MaxDD:${dd:6.2f}")

print("KOMPARASI KOMBINASI SOLUSI:")
print("1. Baseline Riil MT5:")
sim(None, None, False, 999.0)
print("2. Solusi 1B (Target Realistis $12, Anti-Spam, No Trail):")
sim(None, None, True, 12.0)
print("3. Solusi 1B + Trailing Agresif ($5 trig, $3 dist, TP $20):")
sim(5.0, 3.0, True, 20.0)
print("4. Solusi 1B + Trailing Moderat ($7 trig, $3.5 dist, TP $20):")
sim(7.0, 3.5, True, 20.0)
print("5. Solusi 1B + Trailing Konservatif ($8 trig, $4 dist, TP $20):")
sim(8.0, 4.0, True, 20.0)
print("6. Solusi 1B + Lock BEP ($8 trig, kunci +$0.50, TP $15):")
sim(8.0, 999.0, True, 15.0)
