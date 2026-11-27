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

if not mt5.initialize():
    print("MT5 Failed")
    sys.exit(1)

# Ambil 6,000 candle M15 (~2.5 bulan kalender / 62.5 hari bursa)
N_BARS = 6000
r_m15 = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_M15, 0, N_BARS)
r_h1  = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H1, 0, 2000)
r_h4  = mt5.copy_rates_from_pos('XAUUSD', mt5.TIMEFRAME_H4, 0, 1000)
mt5.shutdown()

df_m = pd.DataFrame(r_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(r_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(r_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)

start_date = df_m.index[0].strftime("%d %B %Y")
end_date   = df_m.index[-1].strftime("%d %B %Y")

df_feats = extract_canonical_65_features(df_m, df_1, df_4)
X_data = df_feats[CANONICAL_65]
df_bars = df_m.copy().reset_index()

clf = joblib.load('model_m15_zone_integrated_50.pkl')
probs = clf.predict_proba(X_data)

def simulate_engine(th, tp_val=8.50, sl_val=6.50, require_zone=True):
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
                    pnl = (sl_p - entry_p) * 1.0 # Lot 0.01 XAUUSD ($1 per $1)
                    trades.append({'time': c_time, 'type': 'BUY', 'pnl': pnl})
                    holding = False
                elif c_high >= tp_p:
                    pnl = (tp_p - entry_p) * 1.0
                    trades.append({'time': c_time, 'type': 'BUY', 'pnl': pnl})
                    holding = False
                elif bars_held >= 32:
                    pnl = (c_close - entry_p) * 1.0
                    trades.append({'time': c_time, 'type': 'BUY', 'pnl': pnl})
                    holding = False
            elif pos_type == 'SELL':
                if c_high >= sl_p:
                    pnl = (entry_p - sl_p) * 1.0
                    trades.append({'time': c_time, 'type': 'SELL', 'pnl': pnl})
                    holding = False
                elif c_low <= tp_p:
                    pnl = (entry_p - tp_p) * 1.0
                    trades.append({'time': c_time, 'type': 'SELL', 'pnl': pnl})
                    holding = False
                elif bars_held >= 32:
                    pnl = (entry_p - c_close) * 1.0
                    trades.append({'time': c_time, 'type': 'SELL', 'pnl': pnl})
                    holding = False
            continue
            
        p_noise, p_buy, p_sell = probs[i]
        macro = df_feats['Macro_Alignment'].iloc[i]
        h1 = df_feats['Trend_H1_Bull'].iloc[i]
        dist_s = df_feats['Dist_Support'].iloc[i]
        dist_r = df_feats['Dist_Resistance'].iloc[i]
        eff_ratio = df_feats['Efficiency_Ratio_10'].iloc[i]
        
        ok_b = True; ok_s = True
        if require_zone:
            if macro == -1 and h1 == 0: ok_b = False
            if macro == 1 and h1 == 1: ok_s = False
            if dist_s <= 0.0010: ok_s = False
            if dist_r <= 0.0010 and eff_ratio > 0.8: ok_b = False
            
        if p_buy >= th and p_buy > p_sell and p_buy > p_noise and ok_b:
            holding, pos_type, entry_idx, entry_p = True, 'BUY', i, c_close
            sl_p, tp_p = entry_p - sl_val, entry_p + tp_val
        elif p_sell >= th and p_sell > p_buy and p_sell > p_noise and ok_s:
            holding, pos_type, entry_idx, entry_p = True, 'SELL', i, c_close
            sl_p, tp_p = entry_p + sl_val, entry_p - tp_val
            
    df = pd.DataFrame(trades)
    if len(df) == 0: return None
    win = (df['pnl'] > 0.50).sum()
    loss = (df['pnl'] < -0.50).sum()
    bep = len(df) - win - loss
    pnl = df['pnl'].sum()
    wr = (win / len(df)) * 100.0
    wl = win / max(1, loss)
    gw = df[df['pnl'] > 0]['pnl'].sum()
    gl = abs(df[df['pnl'] < 0]['pnl'].sum())
    pf = gw / max(0.01, gl)
    cum = df['pnl'].cumsum()
    dd = (cum.cummax() - cum).max()
    tpd = len(df) / 62.5
    w100 = 100.0 / (tpd * 5.0)
    return {
        'N': len(df), 'W': win, 'L': loss, 'BEP': bep, 'WR': wr,
        'WL': wl, 'PnL': pnl, 'PF': pf, 'DD': dd, 'TPD': tpd, 'W100': w100
    }

print("="*140)
print(f"📊 TABEL PENGUJIAN LENGKAP PADA DATA 2.5 BULAN PASAR RIIL ({start_date} s/d {end_date} / 6.000 Lilin M15)")
print("="*140)
print(f"{'Konfigurasi Ambang & Karakter Mode':<48} | {'Trades':<6} | {'W / L':<11} | {'Rasio W:L':<10} | {'WinRate':<8} | {'Net PnL ($)':<12} | {'PF':<5} | {'Max DD':<8} | {'Tr/Hari':<8} | {'Waktu 100 Trade':<16}")
print("="*140)

presets = [
    ("1. FAST SCALPER (th >= 37% - Pengumpulan Data Cepat)", 0.37),
    ("2. BALANCED SCALPER (th >= 38% - Skripsi Standar)", 0.38),
    ("3. SELECTIVE SMART (th >= 40% - Filter Noise)", 0.40),
    ("4. HIGH CONVICTION (th >= 42% - Kualitas Terjaga)", 0.42),
    ("5. TARGET PENELITI: WIN 2X LOSS (th >= 44% - Sniper)", 0.44),
    ("6. ULTRA SNIPER ELITE (th >= 45% - High Precision)", 0.45),
]

for label, th in presets:
    r = simulate_engine(th)
    wl_str = f"{r['W']}W / {r['L']}L"
    ratio_str = f"{r['WL']:.2f}x"
    target_str = f"~{r['W100']:.1f} Mgg ({int(r['W100']*5)} hari)"
    print(f"{label:<48} | {r['N']:<6} | {wl_str:<11} | {ratio_str:<10} | {r['WR']:>6.1f}% | ${r['PnL']:>10.2f} | {r['PF']:>4.2f} | ${r['DD']:>7.2f} | {r['TPD']:>7.1f} | {target_str:<16}")

print("="*140)
