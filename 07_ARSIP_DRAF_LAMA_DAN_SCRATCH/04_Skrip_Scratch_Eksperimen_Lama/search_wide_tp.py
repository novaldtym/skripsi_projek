import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd
from lightgbm import LGBMClassifier

df = pd.read_parquet(r"d:\SKRIPSI INFORMATIKA\scratch\cached_features_all.parquet")

test_len = 5000
BUFFER = 32
train_n = len(df) - test_len - BUFFER

train_df = df.iloc[:train_n].copy()
test_df  = df.iloc[-test_len:].copy()

c_tr = train_df['close'].values; h_tr = train_df['high'].values; l_tr = train_df['low'].values
c_te = test_df['close'].values;  h_te = test_df['high'].values;  l_te = test_df['low'].values
n_te = len(c_te)
FRICTION = 0.35

BASE_COLS = [c for c in df.columns if c not in ['open', 'high', 'low', 'close', 'tick_volume', 'spread', 'real_volume', 'PDH', 'PDL', 'Equilibrium_20']]

# Test Institutional RRR configurations (Wide TP with tight structural SL)
configs = [
    # (TP, SL, Horizon, name)
    (15.00, 6.00, 48, "Institutional TP15/SL6/H48"),
    (16.00, 6.50, 48, "Institutional TP16/SL6.5/H48"),
    (18.00, 6.50, 56, "Institutional TP18/SL6.5/H56"),
    (20.00, 7.00, 64, "Macro Wave TP20/SL7/H64"),
    (14.00, 6.00, 40, "Sniper Runner TP14/SL6/H40"),
    (12.00, 5.50, 36, "Sniper Runner TP12/SL5.5/H36"),
    (10.00, 5.00, 32, "Sniper Precision TP10/SL5/H32"),
]

results = []

for tp, sl, horiz, cfg_name in configs:
    y_tr = np.zeros(train_n, dtype=int)
    for i in range(train_n - horiz):
        c0 = c_tr[i]
        b_hit = 0; s_hit = 0
        for s in range(1, horiz + 1):
            if l_tr[i + s] <= c0 - sl: b_hit = -1; break
            if h_tr[i + s] >= c0 + tp: b_hit = 1; break
        for s in range(1, horiz + 1):
            if h_tr[i + s] >= c0 + sl: s_hit = -1; break
            if l_tr[i + s] <= c0 - tp: s_hit = 1; break
        if b_hit == 1 and s_hit != 1: y_tr[i] = 1
        elif s_hit == 1 and b_hit != 1: y_tr[i] = 2
        else: y_tr[i] = 0

    clf = LGBMClassifier(
        n_estimators=650, learning_rate=0.02, num_leaves=38, max_depth=6, min_child_samples=40,
        subsample=0.8, subsample_freq=1, colsample_bytree=0.70, reg_alpha=2.0, reg_lambda=6.0,
        random_state=42, verbose=-1, n_jobs=-1
    )
    clf.fit(train_df[BASE_COLS].fillna(0).values, y_tr)
    probs = clf.predict_proba(test_df[BASE_COLS].fillna(0).values)

    for mode in ['Multiclass', 'Margin', 'Directional']:
        thresholds = [45.0, 48.0, 50.0, 52.0, 55.0, 58.0, 60.0] if mode != 'Margin' else [15.0, 20.0, 25.0, 30.0]
        for th in thresholds:
            act = -1; trades = []
            bal = 500.0; peak = 500.0; max_dd = 0.0

            for i in range(n_te - horiz):
                if i <= act: continue
                p = probs[i]
                pn, pb, ps = p[0]*100, p[1]*100, p[2]*100

                sig = None
                if mode == 'Multiclass':
                    if pb >= th and pb > ps and pb > pn: sig = 'BUY'
                    elif ps >= th and ps > pb and ps > pn: sig = 'SELL'
                elif mode == 'Directional':
                    dsum = pb + ps
                    if dsum >= 1e-6:
                        rb = pb / dsum * 100; rs = ps / dsum * 100
                        if rb >= th and pb > pn: sig = 'BUY'
                        elif rs >= th and ps > pn: sig = 'SELL'
                elif mode == 'Margin':
                    if pb - ps >= th and pb > pn: sig = 'BUY'
                    elif ps - pb >= th and ps > pn: sig = 'SELL'

                if sig is None: continue

                entry = c_te[i]; res = None; pnl = 0.0
                for s in range(1, horiz + 1):
                    ci = i + s
                    if sig == 'BUY':
                        if l_te[ci] <= entry - sl: res = 'LOSS'; pnl = -sl - FRICTION; act = ci; break
                        if h_te[ci] >= entry + tp: res = 'WIN'; pnl = tp - FRICTION; act = ci; break
                    else:
                        if h_te[ci] >= entry + sl: res = 'LOSS'; pnl = -sl - FRICTION; act = ci; break
                        if l_te[ci] <= entry - tp: res = 'WIN'; pnl = tp - FRICTION; act = ci; break

                if res is None:
                    cx = c_te[i + horiz]
                    raw = (cx - entry) if sig == 'BUY' else (entry - cx)
                    pnl = raw - FRICTION
                    res = 'WIN' if pnl >= 2.00 else ('LOSS' if pnl <= -2.00 else 'BEP')
                    act = i + horiz

                bal += pnl
                if bal > peak: peak = bal
                dd = peak - bal
                if dd > max_dd: max_dd = dd
                trades.append((res, pnl))

            nt = len(trades)
            if nt < 40: continue
            wins = [t for t in trades if t[0] == 'WIN']
            losses = [t for t in trades if t[0] == 'LOSS']
            nw = len(wins); nl = len(losses)
            wr = nw / nt * 100
            win_rat = nw / nl if nl > 0 else 99.0
            loss_rat = nl / nw if nw > 0 else 99.0
            net_pnl = bal - 500.0
            pnl_per_100 = (net_pnl / nt) * 100 if nt > 0 else 0
            monthly_pnl = (net_pnl / 52.0) * 21.0
            tpd = nt / 52.0
            pf = (sum(t[1] for t in wins) / abs(sum(t[1] for t in losses))) if losses and sum(t[1] for t in losses) != 0 else 99.0

            results.append({
                'config': cfg_name, 'tp': tp, 'sl': sl, 'mode': mode, 'th': th,
                'trades': nt, 'tpd': round(tpd, 1), 'nw': nw, 'nl': nl, 'wr': round(wr, 1),
                'win_rat': round(win_rat, 2), 'pf': round(pf, 2),
                'pnl': round(net_pnl, 2), 'pnl_100': round(pnl_per_100, 2), 'monthly_pnl': round(monthly_pnl, 2),
                'dd': round(max_dd, 2)
            })

df_res = pd.DataFrame(results)
print(f"Evaluated {len(df_res)} wide TP configs.")

print("\n" + "=" * 165)
print("🏆 TOP HIGH-PROFIT CONFIGURATIONS:")
print(f"{'Config':<30} | {'Mode & Thresh':<20} | {'Trades':<7} | {'Trd/D':<6} | {'W / L':<10} | {'Win Rate':<9} | {'Win/Loss':<9} | {'PF':<6} | {'Net PnL':<12} | {'PnL/100':<10} | {'Max DD':<7}")
print("-" * 165)
for _, r in df_res.sort_values('pnl', ascending=False).head(20).iterrows():
    m_str = f"{r['mode']} {r['th']:.1f}"
    wl = f"{int(r['nw'])}/{int(r['nl'])}"
    print(f"{r['config']:<30} | {m_str:<20} | {int(r['trades']):<7} | {r['tpd']:>4.1f}   | {wl:<10} | {r['wr']:>6.1f}%  | {r['win_rat']:>5.2f}x Win | {r['pf']:>4.2f}x | ${r['pnl']:>+9.2f}  | ${r['pnl_100']:>+8.2f}  | ${r['dd']:>5.2f}")
