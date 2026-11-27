import sys, os
BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
if BASE_DIR not in sys.path: sys.path.insert(0, BASE_DIR)
SCRATCH_DIR = os.path.join(BASE_DIR, "scratch")
if SCRATCH_DIR not in sys.path: sys.path.insert(0, SCRATCH_DIR)

if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from run_benchmark_on_real_5000_candles import fetch_real_mt5_data, run_simulation
from canonical_65_pipeline import extract_canonical_65_features, CANONICAL_65
import joblib, pandas as pd

df_m, df_1, df_4, df_d, df_x = fetch_real_mt5_data(5000)
df_feats = extract_canonical_65_features(df_m, df_1, df_4, df_x, df_d)
df_m['Swing_High_20'] = df_feats['Swing_High_20']
df_m['Swing_Low_20']  = df_feats['Swing_Low_20']
df_m['ATR_14']        = df_feats['ATR_14']

model = joblib.load("model_m15_canonical_65.pkl")
X = df_feats[CANONICAL_65].fillna(0).values
probs = model.predict_proba(X)
signals_df = pd.DataFrame({'prob_noise': probs[:, 0], 'prob_buy': probs[:, 1], 'prob_sell': probs[:, 2]})

# Opsi 1: Fixed Murni (Baseline)
r_fixed = run_simulation(df_m, signals_df, mode='fixed', conf_thresh=0.58)

# Opsi 2: Adaptive dengan Stepped Lock (+65 pips trigger)
r_stepped = run_simulation(df_m, signals_df, mode='adaptive', conf_thresh=0.58)

# Opsi 3: Adaptive Sniper Murni (Tanpa Stepped Lock, biarkan full hit target)
def run_pure_adaptive(df_m15, signals_df):
    closes = df_m15['close'].values; highs = df_m15['high'].values; lows = df_m15['low'].values
    sw_h = df_m15['Swing_High_20'].values; sw_l = df_m15['Swing_Low_20'].values
    p_b = signals_df['prob_buy'].values; p_s = signals_df['prob_sell'].values
    trades = []; in_pos = False; pos_type = None; ep = 0.0; tp = 0.0; sl = 0.0; e_idx = 0; sk = 0
    for i in range(50, len(df_m15)):
        if in_pos:
            ch = highs[i]; cl = lows[i]
            if pos_type == 'BUY':
                if ch >= tp: trades.append({'pnl': tp - ep, 'res': 'WIN'}); in_pos = False
                elif cl <= sl: trades.append({'pnl': sl - ep, 'res': 'LOSS'}); in_pos = False
                elif (i - e_idx) >= 16:
                    p = closes[i] - ep; r = 'WIN' if p > 0.25 else ('BEP' if p >= 0 else 'LOSS')
                    trades.append({'pnl': p, 'res': r}); in_pos = False
            else:
                if cl <= tp: trades.append({'pnl': ep - tp, 'res': 'WIN'}); in_pos = False
                elif ch >= sl: trades.append({'pnl': ep - sl, 'res': 'LOSS'}); in_pos = False
                elif (i - e_idx) >= 16:
                    p = ep - closes[i]; r = 'WIN' if p > 0.25 else ('BEP' if p >= 0 else 'LOSS')
                    trades.append({'pnl': p, 'res': r}); in_pos = False
        if not in_pos:
            pb = p_b[i]; ps = p_s[i]; c = closes[i]; rh = sw_h[i]; sl_lvl = sw_l[i]
            if pb >= 0.58 and pb > ps:
                hr = rh - c; inv = c - sl_lvl
                if hr < 6.0: sk += 1; continue
                ttp = min(12.0, max(8.5, hr - 0.50))
                tsl = min(5.5, max(3.5, inv + 0.50))
                if (ttp / tsl) >= 1.4:
                    in_pos = True; pos_type = 'BUY'; ep = c; tp = round(c + ttp, 2); sl = round(c - tsl, 2); e_idx = i
            elif ps >= 0.58 and ps > pb:
                hr = c - sl_lvl; inv = rh - c
                if hr < 6.0: sk += 1; continue
                ttp = min(12.0, max(8.5, hr - 0.50))
                tsl = min(5.5, max(3.5, inv + 0.50))
                if (ttp / tsl) >= 1.4:
                    in_pos = True; pos_type = 'SELL'; ep = c; tp = round(c - ttp, 2); sl = round(c + tsl, 2); e_idx = i
    df = pd.DataFrame(trades)
    w = df[df['pnl'] > 0.25]; l = df[df['pnl'] < 0.0]
    wr = len(w)/len(df)*100; pf = w['pnl'].sum()/abs(l['pnl'].sum()); net = df['pnl'].sum()
    eq = 500.0 + df['pnl'].cumsum(); dd = (eq.cummax() - eq).max()
    return {'trades': len(df), 'wr': wr, 'pf': pf, 'net': net, 'dd': dd, 'avg_w': w['pnl'].mean(), 'avg_l': l['pnl'].mean(), 'skipped': sk}

r_pure = run_pure_adaptive(df_m, signals_df)

print("\n" + "=" * 105)
print("📊 KOMPARASI 3 STRATEGI PADA 5.000 CANDLE PASAR ASLI MT5 (14 AGUSTUS - 29 OKTOBER 2026):")
print("=" * 105)
print(f"{'STRATEGI':<30} | {'TRADES':<8} | {'WIN RATE':<9} | {'PF':<6} | {'AVG WIN':<9} | {'AVG LOSS':<9} | {'MAX DD':<8} | {'NET PNL':<12}")
print("-" * 105)
print(f"{'1. Fixed Kaku (Baseline)':<30} | {r_fixed['total_trades']:<8} | {r_fixed['win_rate']:>7.1f}% | {r_fixed['profit_factor']:>5.2f} | +${r_fixed['avg_win']:>6.2f} | -${abs(r_fixed['avg_loss']):>6.2f} | ${r_fixed['max_dd']:>6.2f} | +${r_fixed['net_pnl']:>9.2f}")
print(f"{'2. Adaptive + Stepped Lock':<30} | {r_stepped['total_trades']:<8} | {r_stepped['win_rate']:>7.1f}% | {r_stepped['profit_factor']:>5.2f} | +${r_stepped['avg_win']:>6.2f} | -${abs(r_stepped['avg_loss']):>6.2f} | ${r_stepped['max_dd']:>6.2f} | +${r_stepped['net_pnl']:>9.2f}")
print(f"{'3. Adaptive Pure Sniper':<30} | {r_pure['trades']:<8} | {r_pure['wr']:>7.1f}% | {r_pure['pf']:>5.2f} | +${r_pure['avg_w']:>6.2f} | -${abs(r_pure['avg_l']):>6.2f} | ${r_pure['dd']:>6.2f} | +${r_pure['net']:>9.2f}")
print("=" * 105)
