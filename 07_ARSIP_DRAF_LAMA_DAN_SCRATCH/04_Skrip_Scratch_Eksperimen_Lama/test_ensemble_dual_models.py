import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd
from test_session_whipsaw_mitigation import probs_73, probs_65, c_te, h_te, l_te, hours, TP, SL, HORIZON, FRICTION

# Dual-Model Ensemble: Average probabilities of Skripsi 65F and PRO 73F Master
probs_ens = (probs_65 + probs_73) / 2.0

print("="*140)
print("ENSEMBLE SKRIPSI 65F + PRO 73F MASTER (MURNI 1 POSISI, LOT 0.01)")
print("="*140)

for th in [52.0, 53.0, 54.0, 55.0, 55.5, 56.0, 56.5, 57.0, 57.5, 58.0]:
    act = -1; trades = []; bal = 500.0; peak = 500.0; max_dd = 0.0
    n = len(c_te)
    for i in range(n - HORIZON):
        if i <= act: continue
        hr = hours[i]
        eff_th = th + (10.0 if hr in [8, 10, 13, 19, 20] else 0.0)
        p = probs_ens[i]
        pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
        sig = None
        if pb >= eff_th and pb > ps and pb > pn: sig = 'BUY'
        elif ps >= eff_th and ps > pb and ps > pn: sig = 'SELL'
        if sig is None: continue

        entry = c_te[i]; res = None; pnl = 0.0
        for s in range(1, HORIZON + 1):
            ci = i + s
            if sig == 'BUY':
                if l_te[ci] <= entry - SL: res = 'LOSS'; pnl = -SL - FRICTION; act = ci; break
                if h_te[ci] >= entry + TP: res = 'WIN'; pnl = TP - FRICTION; act = ci; break
            else:
                if h_te[ci] >= entry + SL: res = 'LOSS'; pnl = -SL - FRICTION; act = ci; break
                if l_te[ci] <= entry - TP: res = 'WIN'; pnl = TP - FRICTION; act = ci; break
        if res is None:
            cx = c_te[i + HORIZON]
            raw = (cx - entry) if sig == 'BUY' else (entry - cx)
            pnl = raw - FRICTION
            res = 'WIN' if pnl >= 1.50 else ('LOSS' if pnl <= -1.50 else 'BEP')
            act = i + HORIZON

        bal += pnl
        if bal > peak: peak = bal
        dd = peak - bal
        if dd > max_dd: max_dd = dd
        trades.append((res, pnl))

    nt = len(trades)
    wins = [t for t in trades if t[0] == 'WIN']
    losses = [t for t in trades if t[0] == 'LOSS']
    nw = len(wins); nl = len(losses)
    wr = (nw / nt * 100) if nt > 0 else 0
    wrat = (nw / nl) if nl > 0 else 99.0
    tot_win = sum(t[1] for t in wins)
    tot_loss = abs(sum(t[1] for t in losses))
    pf = (tot_win / tot_loss) if tot_loss > 0 else 99.0
    net_pnl = bal - 500.0
    p100 = (net_pnl / nt) * 100 if nt > 0 else 0
    tpd = nt / 52.0
    flag = ""
    if wr >= 66.7 and wrat >= 2.0: flag = "⭐⭐⭐ LULUS 2x WIN/LOSS!"
    elif wr >= 65.0: flag = "⭐ WIN RATE TINGGI"
    elif wr >= 60.0: flag = "✨ SANGAT BAGUS"
    print(f"TH={th:4.1f} | Trd={nt:4} ({tpd:4.1f}/d) | W/L={nw:3}/{nl:3} | WR={wr:5.1f}% | W/L={wrat:4.2f}x | PF={pf:4.2f} | PnL=${net_pnl:+9.2f} | P100=${p100:+6.2f} | MaxDD=${max_dd:5.2f} {flag}")
