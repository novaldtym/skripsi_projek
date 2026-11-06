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

print("="*125)
print("🔬 PENGUJIAN PNL, WIN RATE, PF, & RATIO WIN:LOSS PADA DATA 2.5 BULAN PASAR RIIL (~5,500 LILIN M15)")
print("   Periode: Pertengahan Agustus 2026 s/d 28 Oktober 2026 (Out-of-Sample Modern Multi-Regime)")
print("="*125)

if not mt5.initialize():
    print("MT5 Failed")
    sys.exit(1)

# Ambil 6,000 candle M15 (~2.5 bulan)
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
print(f"📅 Rentang Data Riil: {start_date} s/d {end_date} (Total: {len(df_m)} Lilin M15 / ~{len(df_m)/96:.1f} Hari Bursa)")

df_feats = extract_canonical_65_features(df_m, df_1, df_4)
X_data = df_feats[CANONICAL_65]

model_path = 'model_m15_zone_integrated_50.pkl'
if not os.path.exists(model_path):
    model_path = 'model_champion_regularized_25k.pkl'
clf = joblib.load(model_path)
probs = clf.predict_proba(X_data)
df_bars = df_m.copy().reset_index()

def simulate_2_5_months(th_entry, tp_val=8.50, sl_val=6.50, require_zone=True):
    trades = []
    holding = False
    entry_idx = 0
    pos_type = None
    entry_p = sl_p = tp_p = 0.0
    
    n_bars = len(df_bars)
    for i in range(n_bars - 1):
        c = df_bars.iloc[i]
        c_time, c_close, c_high, c_low = c['time'], c['close'], c['high'], c['low']
        
        if holding:
            bars_held = i - entry_idx
            if pos_type == 'BUY':
                if c_low <= sl_p:
                    pnl = (sl_p - entry_p) * 1.0 # 0.01 lot XAUUSD ($1 per $1)
                    trades.append({'time': c_time, 'type': 'BUY', 'pnl': pnl})
                    holding = False
                elif c_high >= tp_p:
                    pnl = (tp_p - entry_p) * 1.0
                    trades.append({'time': c_time, 'type': 'BUY', 'pnl': pnl})
                    holding = False
                elif bars_held >= 32: # Horizon 32 bars (8 jam)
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
        macro_align = df_feats['Macro_Alignment'].iloc[i]
        h1_bull = df_feats['Trend_H1_Bull'].iloc[i]
        dist_sup = df_feats['Dist_Support'].iloc[i]
        dist_res = df_feats['Dist_Resistance'].iloc[i]
        eff_ratio = df_feats['Efficiency_Ratio_10'].iloc[i]
        
        zone_buy = True; zone_sell = True
        if require_zone:
            if macro_align == -1 and h1_bull == 0: zone_buy = False
            if macro_align == 1 and h1_bull == 1: zone_sell = False
            if dist_sup <= 0.0010: zone_sell = False
            if dist_res <= 0.0010 and eff_ratio > 0.8: zone_buy = False
            
        if p_buy >= th_entry and p_buy > p_sell and p_buy > p_noise and zone_buy:
            holding, pos_type, entry_idx, entry_p = True, 'BUY', i, c_close
            sl_p, tp_p = entry_p - sl_val, entry_p + tp_val
        elif p_sell >= th_entry and p_sell > p_buy and p_sell > p_noise and zone_sell:
            holding, pos_type, entry_idx, entry_p = True, 'SELL', i, c_close
            sl_p, tp_p = entry_p + sl_val, entry_p - tp_val
            
    df = pd.DataFrame(trades)
    if len(df) == 0:
        return {'total': 0, 'win': 0, 'loss': 0, 'wr': 0, 'pnl': 0, 'pf': 0, 'max_dd': 0, 'wl_ratio': 0, 'tpd': 0, 'w100': 999}
        
    win = (df['pnl'] > 0.50).sum()
    loss = (df['pnl'] < -0.50).sum()
    bep = len(df) - win - loss
    pnl = df['pnl'].sum()
    wr = (win / len(df)) * 100.0
    wl_ratio = round(win / max(1, loss), 2)
    
    gwin = df[df['pnl'] > 0]['pnl'].sum()
    gloss = abs(df[df['pnl'] < 0]['pnl'].sum())
    pf = round(gwin / max(0.01, gloss), 2)
    
    cum = df['pnl'].cumsum()
    dd = (cum.cummax() - cum).max()
    
    trading_days = len(df_bars) / 96.0
    tpd = round(len(df) / trading_days, 1)
    w100 = round(100.0 / (tpd * 5.0), 1)
    
    return {
        'total': len(df), 'win': win, 'loss': loss, 'bep': bep,
        'wr': round(wr, 1), 'pnl': round(pnl, 2), 'pf': pf,
        'max_dd': round(dd, 2), 'wl_ratio': wl_ratio, 'tpd': tpd, 'w100': w100
    }

print("\n" + "="*135)
print(f"{'Threshold / Skenario Ambang':<40} | {'Trades':<7} | {'Win / Loss':<12} | {'Rasio W:L':<10} | {'WinRate':<8} | {'Net PnL ($)':<12} | {'PF':<5} | {'Max DD':<8} | {'Trade/Hari':<10} | {'Target 100 Trade':<14}")
print("="*135)

test_thresholds = [
    ("Ambang Agresif Fast (th >= 36%)", 0.36),
    ("Ambang Fast Scalper (th >= 37%)", 0.37),
    ("Ambang Skripsi Balanced (th >= 38%)", 0.38),
    ("Ambang Selective Cerdas (th >= 40%)", 0.40),
    ("Ambang High Conviction (th >= 42%)", 0.42),
    ("Ambang Sniper Precision (th >= 45%)", 0.45),
    ("Ambang Ultra Sniper (th >= 48%)", 0.48),
]

for label, th in test_thresholds:
    r = simulate_2_5_months(th)
    wl_str = f"{r['win']}W / {r['loss']}L"
    ratio_str = f"{r['wl_ratio']}x"
    target_str = f"~{r['w100']} Mgg ({int(r['w100']*5)} hari)"
    print(f"{label:<40} | {r['total']:<7} | {wl_str:<12} | {ratio_str:<10} | {r['wr']:>6.1f}% | ${r['pnl']:>10.2f} | {r['pf']:>4.2f} | ${r['max_dd']:>7.2f} | {r['tpd']:>9.1f} | {target_str:<14}")

print("="*135)
