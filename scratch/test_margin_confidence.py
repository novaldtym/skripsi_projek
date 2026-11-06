import numpy as np, pandas as pd, joblib, os, sys
import MetaTrader5 as mt5

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
from pro_73_features import PRO_73_FEATS, extract_73_pro_features
from canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features

clf_pro = joblib.load(os.path.join(BASE_DIR, 'model_m15_pro_73_features.pkl'))
clf_65 = joblib.load(os.path.join(BASE_DIR, 'model_m15_canonical_65.pkl'))

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
mt5.initialize(path=MT5_PATH)
symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
r_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 5000)
try: r_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 5000)
except: r_dxy = None
mt5.shutdown()

df = pd.DataFrame(r_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_dxy = pd.DataFrame(r_dxy) if r_dxy is not None else None
if df_dxy is not None:
    df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

df_73 = extract_73_pro_features(df, df_x=df_dxy)
df_65 = extract_canonical_65_features(df, df_dxy=df_dxy)

X_73 = df_73[PRO_73_FEATS].fillna(0).values
X_65 = df_65[CANONICAL_65].fillna(0).values

probs_73 = clf_pro.predict_proba(X_73)
probs_65 = clf_65.predict_proba(X_65)

c = df['close'].values; h = df['high'].values; l = df['low'].values
n = len(c)
tp, sl, friction, horizon = 8.50, 6.50, 0.35, 32

for mdl_name, probs in [("PRO 73F Geometric Master", probs_73), ("Skripsi 65F Kanonikal", probs_65)]:
    print(f"\n=== ANALISIS MARGIN KEYAKINAN {mdl_name} (5000 BAR OOS - 0.01 LOT) ===")
    print(f"{'Delta P(Buy - Sell)':<22} | {'Trades':<7} | {'Trd/Hari':<9} | {'W / L':<10} | {'Win Rate':<9} | {'Win/Loss':<9} | {'PF':<6} | {'Net PnL (0.01)':<15} | {'Max DD':<7}")
    print("-" * 115)

    for delta in [0.00, 0.02, 0.04, 0.06, 0.08, 0.10, 0.12, 0.14, 0.16, 0.18, 0.20]:
        act = -1; trades = []
        bal = 500.0; peak = 500.0; max_dd = 0.0
        for i in range(n - horizon):
            if i <= act: continue
            p = probs[i]
            sig = 0
            if p[1] - p[2] >= delta and p[1] > p[0]: sig = 1
            elif p[2] - p[1] >= delta and p[2] > p[0]: sig = 2
            if sig == 0: continue
            
            entry = c[i]; res = 'TIME'; pnl = 0.0
            for s in range(1, horizon + 1):
                ci = i + s
                if sig == 1:
                    if l[ci] <= entry - sl: res = 'LOSS'; pnl = -sl - friction; act = ci; break
                    if h[ci] >= entry + tp: res = 'WIN'; pnl = tp - friction; act = ci; break
                else:
                    if h[ci] >= entry + sl: res = 'LOSS'; pnl = -sl - friction; act = ci; break
                    if l[ci] <= entry - tp: res = 'WIN'; pnl = tp - friction; act = ci; break
            if res == 'TIME':
                cx = c[i + horizon]
                raw = (cx - entry) if sig == 1 else (entry - cx)
                pnl = raw - friction
                res = 'WIN' if pnl >= 1.5 else ('LOSS' if pnl <= -1.5 else 'BEP')
                act = i + horizon
            bal += pnl
            if bal > peak: peak = bal
            dd = peak - bal
            if dd > max_dd: max_dd = dd
            trades.append((res, pnl))
        
        nt = len(trades)
        if nt == 0: continue
        wins = [t for t in trades if t[0] == 'WIN']
        losses = [t for t in trades if t[0] == 'LOSS']
        w, lc = len(wins), len(losses)
        wr = w / nt * 100
        wm = w / lc if lc > 0 else 99.0
        lr = lc / w if w > 0 else 99.0
        pnl_tot = bal - 500.0
        tpd = nt / 52.0
        pf = (sum(t[1] for t in wins) / abs(sum(t[1] for t in losses))) if losses and sum(t[1] for t in losses) != 0 else 99.0
        tag = "🏆 [WIN >= 2X LOSS]" if lr <= 0.50 else ""
        wl = f"{w}/{lc}"
        print(f"Delta >= {delta:<14.2f} | {nt:<7} | {tpd:>4.1f} t/h | {wl:<10} | {wr:>6.1f}%  | {wm:>5.2f}x Win | {pf:>4.2f}x | ${pnl_tot:>+10.2f} USD | ${max_dd:>5.2f} {tag}")
