import sys, os, datetime, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
import joblib

sys.path.insert(0, '.')
from canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features

print("="*115)
print("🔬 SIMULASI EMPIRIS PADA DATA PASAR RIIL 1 MINGGU KEBELAKANG (22 OKTOBER - 28 OKTOBER 2026)")
print("   Membedah Hasil Nyata Model Pemenang In-Model 65F Terhadap Periode Forward Test yang Mengalami Crash!")
print("="*115)

if not mt5.initialize():
    print("MT5 Failed")
    sys.exit(1)

t_start = datetime.datetime(2026, 10, 22, 0, 0, 0)
t_end   = datetime.datetime(2026, 10, 28, 23, 59, 59)
r15 = mt5.copy_rates_range('XAUUSD', mt5.TIMEFRAME_M15, t_start, t_end)
r_h1 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H1, 0, 1000)
r_h4 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H4, 0, 500)
mt5.shutdown()

df_m = pd.DataFrame(r15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(r_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(r_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)

df_feats = extract_canonical_65_features(df_m, df_1, df_4)
X_1week = df_feats[CANONICAL_65]

model_path = 'model_m15_zone_integrated_50.pkl'
clf = joblib.load(model_path)
probs = clf.predict_proba(X_1week.values)
df_bars = df_m.copy().reset_index()

def run_simulation(tp_val, sl_val, th_pct):
    trades = []
    holding = False
    entry_idx = 0; pos_type = None; entry_p = sl_p = tp_p = 0.0
    
    n_bars = len(df_bars)
    for i in range(n_bars - 1):
        c = df_bars.iloc[i]
        c_time, c_close, c_high, c_low = c['time'], c['close'], c['high'], c['low']
        
        if holding:
            bars_held = i - entry_idx
            if pos_type == 'BUY':
                if c_low <= sl_p:
                    pnl = sl_p - entry_p
                    trades.append({'time': c_time, 'type': 'BUY', 'entry': entry_p, 'exit': sl_p, 'pnl': pnl, 'res': 'LOSS'})
                    holding = False
                elif c_high >= tp_p:
                    pnl = tp_p - entry_p
                    trades.append({'time': c_time, 'type': 'BUY', 'entry': entry_p, 'exit': tp_p, 'pnl': pnl, 'res': 'WIN'})
                    holding = False
                elif bars_held >= 32:
                    pnl = c_close - entry_p
                    trades.append({'time': c_time, 'type': 'BUY', 'entry': entry_p, 'exit': c_close, 'pnl': pnl, 'res': 'WIN' if pnl > 0 else 'LOSS'})
                    holding = False
            elif pos_type == 'SELL':
                if c_high >= sl_p:
                    pnl = entry_p - sl_p
                    trades.append({'time': c_time, 'type': 'SELL', 'entry': entry_p, 'exit': sl_p, 'pnl': pnl, 'res': 'LOSS'})
                    holding = False
                elif c_low <= tp_p:
                    pnl = entry_p - tp_p
                    trades.append({'time': c_time, 'type': 'SELL', 'entry': entry_p, 'exit': tp_p, 'pnl': pnl, 'res': 'WIN'})
                    holding = False
                elif bars_held >= 32:
                    pnl = entry_p - c_close
                    trades.append({'time': c_time, 'type': 'SELL', 'entry': entry_p, 'exit': c_close, 'pnl': pnl, 'res': 'WIN' if pnl > 0 else 'LOSS'})
                    holding = False
            continue
            
        p = probs[i]
        pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
        if pb >= th_pct and pb > ps and pb > pn:
            holding, pos_type, entry_idx, entry_p = True, 'BUY', i, c_close
            sl_p, tp_p = entry_p - sl_val, entry_p + tp_val
        elif ps >= th_pct and ps > pb and ps > pn:
            holding, pos_type, entry_idx, entry_p = True, 'SELL', i, c_close
            sl_p, tp_p = entry_p + sl_val, entry_p - tp_val
            
    dft = pd.DataFrame(trades)
    if len(dft) == 0:
        return None
    win = int((dft['res'] == 'WIN').sum())
    loss = int((dft['res'] == 'LOSS').sum())
    pnl = float(dft['pnl'].sum())
    wr = float(win / len(dft) * 100)
    wl = float(win / max(1, loss))
    cum = dft['pnl'].cumsum()
    dd = float((cum.cummax() - cum).max())
    tpd = float(len(dft) / 6.0)
    w100 = float(100.0 / (tpd * 5.0)) if tpd > 0 else 999.0
    return {
        'df': dft, 'N': len(dft), 'W': win, 'L': loss,
        'WR': wr, 'WL': wl, 'PnL': pnl, 'DD': dd, 'TPD': tpd, 'W100': w100
    }

print("\n" + "="*125)
print(f"{'Target TP / SL':<15} | {'Ambang':<8} | {'Trades':<7} | {'Win / Loss':<11} | {'Rasio W:L':<10} | {'Win Rate':<9} | {'Net PnL ($)':<12} | {'Max DD ($)':<10} | {'Trade/Hari':<11} | {'Waktu 100 Trade':<15}")
print("="*125)

grid = [
    # Standar TP $8.50 / SL $6.50
    (8.50, 6.50, 52.0),
    (8.50, 6.50, 54.0),
    (8.50, 6.50, 56.0),
    (8.50, 6.50, 58.0),
    (8.50, 6.50, 60.0),
    # Alternatif TP $7.50 / SL $6.50 (Scalper Cepat Sambar)
    (7.50, 6.50, 52.0),
    (7.50, 6.50, 54.0),
    (7.50, 6.50, 56.0),
    (7.50, 6.50, 58.0),
    (7.50, 6.50, 60.0),
]

for tp, sl, th in grid:
    r = run_simulation(tp, sl, th)
    if r:
        wl_str = f"{r['W']}W / {r['L']}L"
        rat_str = f"{r['WL']:.2f}x"
        tpsl_str = f"TP ${tp:.2f}/SL ${sl:.2f}"
        th_str = f"{th:.0f}%"
        pnl_str = f"${r['PnL']:+.2f}"
        dd_str = f"${r['DD']:.2f}"
        tpd_str = f"{r['TPD']:.1f} / hari"
        w100_str = f"~{r['W100']:.1f} Minggu"
        print(f"{tpsl_str:<15} | {th_str:<8} | {r['N']:<7} | {wl_str:<11} | {rat_str:<10} | {r['WR']:>6.1f}%   | {pnl_str:>12} | {dd_str:>10} | {tpd_str:>11} | {w100_str:<15}")

print("="*125)

# Tampilkan rincian trade dari konfigurasi pemenang TP $7.50 (th 56% / 58%) dan TP $8.50 (th 58%)
best_r = run_simulation(7.50, 6.50, 56.0)
if best_r:
    print("\n" + "="*115)
    print("📋 RINCIAN SETIAP TRADE PADA 1 MINGGU KEBELAKANG (TP $7.50 / SL $6.50 - AMBANG 56.0%):")
    print("="*115)
    dft = best_r['df']
    for idx, t in dft.iterrows():
        t_time = str(t['time'])
        t_type = t['type']
        t_entry = f"${t['entry']:.2f}"
        t_exit = f"${t['exit']:.2f}"
        t_pnl = f"${t['pnl']:+.2f}"
        t_res = t['res']
        icon = "🟢 WIN " if t_res == 'WIN' else "🔴 LOSS"
        print(f"Trade #{idx+1:02d} | Waktu: {t_time} | Arah: {t_type:<4} | Entry: {t_entry} -> Exit: {t_exit} | Hasil: {icon} | PnL: {t_pnl}")
    print("="*115)
