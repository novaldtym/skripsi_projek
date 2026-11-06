import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

sys.path.append(r"d:\SKRIPSI INFORMATIKA")
sys.path.append(r"d:\SKRIPSI INFORMATIKA\scratch")

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier

from audit_investigasi_lengkap_pro54_vs_skripsi65 import df, df_test, FEATS_77, FEATS_65, evaluate_skripsi, m_sk_balanced

# 1. Ekstraksi 4 Fitur Sideways Baru pada df
print("⚙️ Menghitung 4 Fitur Sideways Baru: CI, BB_Squeeze, Kaufman ER, Box_Pos...")
def compute_sideways_features(data):
    d = data.copy()
    # 1. Choppiness Index (14)
    tr = pd.concat([d['high'] - d['low'], (d['high'] - d['close'].shift()).abs(), (d['low'] - d['close'].shift()).abs()], axis=1).max(axis=1)
    atr_sum14 = tr.rolling(14, min_periods=1).sum()
    hi14 = d['high'].rolling(14, min_periods=1).max()
    lo14 = d['low'].rolling(14, min_periods=1).min()
    ci = 100.0 * np.log10((atr_sum14 + 1e-6) / ((hi14 - lo14) + 1e-6)) / np.log10(14)
    d['Choppiness_Index_14'] = ci.fillna(50.0)
    
    # 2. Kaufman Efficiency Ratio (14)
    change = (d['close'] - d['close'].shift(14)).abs()
    volatility = d['close'].diff().abs().rolling(14, min_periods=1).sum()
    d['Kaufman_ER_14'] = (change / (volatility + 1e-6)).fillna(0.5)
    
    # 3. BB_Squeeze_Ratio (BBW relatif terhadap median 100)
    bbw_median = d['BB_Bandwidth'].rolling(100, min_periods=1).median()
    d['BB_Squeeze_Ratio'] = d['BB_Bandwidth'] / (bbw_median + 1e-6)
    
    # 4. Box_Pos (Donchian %B 20)
    sw_hi = d['high'].shift(1).rolling(20, min_periods=1).max()
    sw_lo = d['low'].shift(1).rolling(20, min_periods=1).min()
    d['Box_Pos_20'] = ((d['close'] - sw_lo) / ((sw_hi - sw_lo) + 1e-6)).clip(0.0, 1.0).fillna(0.5)
    
    return d

df_all_81 = compute_sideways_features(df)
df_train_81 = df_all_81.iloc[:-5000].copy()
df_test_81  = df_all_81.iloc[-5000:].copy()

FEATS_SIDEWAYS = ['Choppiness_Index_14', 'Kaufman_ER_14', 'BB_Squeeze_Ratio', 'Box_Pos_20']
FEATS_81 = FEATS_77 + FEATS_SIDEWAYS

print(f"Fitur Awal: {len(FEATS_77)} | Fitur dengan Sideways: {len(FEATS_81)}")

# Target Triple-Barrier untuk Train
closes_arr = df_train_81['close'].values; highs_arr = df_train_81['high'].values; lows_arr = df_train_81['low'].values
n_tr = len(df_train_81)
tb_targets = np.full(n_tr, np.nan)
for idx in range(n_tr - 25):
    p0 = closes_arr[idx]
    up_bar = p0 + 8.50; dn_bar = p0 - 6.50
    outcome = 0
    for f in range(1, 26):
        h_f = highs_arr[idx + f]; l_f = lows_arr[idx + f]
        if h_f >= up_bar: outcome = 1; break
        elif l_f <= dn_bar: outcome = 0; break
    tb_targets[idx] = outcome

valid_mask = ~np.isnan(tb_targets)

# Train Model Baseline 77F vs Model Baru 81F
print("Training Model Baseline PRO 77F Balanced (Triple-Barrier)...")
m_77 = LGBMClassifier(
    n_estimators=400, learning_rate=0.02, num_leaves=31,
    subsample=0.8, colsample_bytree=0.8, class_weight='balanced',
    random_state=42, verbose=-1
).fit(df_train_81[FEATS_77].values[valid_mask], tb_targets[valid_mask])

print("Training Model PRO 81F (+4 Fitur Sideways) Balanced (Triple-Barrier)...")
m_81 = LGBMClassifier(
    n_estimators=400, learning_rate=0.02, num_leaves=31,
    subsample=0.8, colsample_bytree=0.8, class_weight='balanced',
    random_state=42, verbose=-1
).fit(df_train_81[FEATS_81].values[valid_mask], tb_targets[valid_mask])

# Evaluate Apple-to-Apple (Pure Market Order, No synthetic wick, Friction $0.35)
p_77 = m_77.predict_proba(df_test_81[FEATS_77].values)
p_81 = m_81.predict_proba(df_test_81[FEATS_81].values)

res_77 = evaluate_skripsi(p_77, "PRO 77F Balanced (Baseline)", use_confluence=False, entry_at_close=True, friction=0.35)
res_81 = evaluate_skripsi(p_81, "PRO 81F (+4 Fitur Sideways)", use_confluence=False, entry_at_close=True, friction=0.35)

print("\n" + "="*115)
print("HASIL KOMPARASI APPLE-TO-APPLE: PRO 77F vs PRO 81F (+4 FITUR SIDEWAYS):")
print("="*115)
print(f"PRO 77F Baseline  | PnL: ${res_77['pnl']:>8.2f} | WR: {res_77['wr']:>5.1f}% | PF: {res_77['pf']:>4.2f} | MaxDD: ${res_77['max_dd']:>6.2f} | Tr: {res_77['trades']} | BUY: {res_77['buy_pct']}% / SELL: {res_77['sel_pct']}%")
print(f"PRO 81F Sideways  | PnL: ${res_81['pnl']:>8.2f} | WR: {res_81['wr']:>5.1f}% | PF: {res_81['pf']:>4.2f} | MaxDD: ${res_81['max_dd']:>6.2f} | Tr: {res_81['trades']} | BUY: {res_81['buy_pct']}% / SELL: {res_81['sel_pct']}%")

# 2. UJI ADAPTIVE EXECUTION ENGINE PADA BOT SKRIPSI 65F
print("\n" + "="*115)
print("UJI ADAPTIVE EXECUTION ENGINE PADA BOT SKRIPSI 65F (TANPA TAMBAH FITUR, TANPA FILTER LUAR):")
print("="*115)

def evaluate_skripsi_adaptive(probs, name, friction=0.35):
    closes = df_test['close'].values; highs = df_test['high'].values; lows = df_test['low'].values
    opens = df_test['open'].values
    pu = probs[:, 1] * 100.0; pd_ = probs[:, 0] * 100.0
    adx_arr = df_test['ADX_14'].values
    atr_arr = df_test['ATR_14'].values
    bbw_arr = df_test['BB_Bandwidth'].values
    bbw_med = np.median(bbw_arr)
    
    n = len(closes)
    trades = []; active_until = -1; max_bars = 5
    equity = 500.0; peak = 500.0; max_dd = 0.0
    
    for i in range(n - max_bars):
        if i <= active_until: continue
        p_u = pu[i]; p_d = pd_[i]
        adx_val = adx_arr[i]; atr_val = atr_arr[i]; bbw_val = bbw_arr[i]
        
        # Deteksi kondisi pasar dari 65 fitur internal
        is_sideways = (adx_val < 20.0) or (bbw_val < bbw_med * 0.8)
        
        # Adaptive Threshold & Sizing
        if is_sideways:
            # Di pasar sideways: Hanya ambil sinyal berkeyakinan tinggi >= 65%, TP adaptif pendek, SL ramping
            min_conf = 65.0
            tp_val = 3.50  # Scalp pendek di kandang babi
            sl_val = 3.50
        else:
            # Di pasar tren normal: Target ekspansif 8.5 / 6.5
            min_conf = 60.0
            tp_val = 11.00 if max(p_u, p_d) >= 65.0 else 8.50
            sl_val = 6.50
            
        sig = None; conf = 0.0
        if p_u >= min_conf and p_u > p_d: sig = 'BUY'; conf = p_u
        elif p_d >= min_conf and p_d > p_u: sig = 'SELL'; conf = p_d
        if sig is None: continue
        
        ep = closes[i]  # Market Order Realistis
        tp_p = ep + tp_val if sig == 'BUY' else ep - tp_val
        sl_p = ep - sl_val if sig == 'BUY' else ep + sl_val
        cur_sl = sl_p
        tier1 = False; tier2 = False
        pnl = 0.0; res = 'BEP'
        
        for step in range(1, max_bars + 1):
            cur_idx = i + step
            h_b = highs[cur_idx]; l_b = lows[cur_idx]; c_b = closes[cur_idx]
            
            if sig == 'BUY':
                fl = h_b - ep
                if not is_sideways and fl >= 4.50 and not tier2: cur_sl = max(cur_sl, ep + 2.00); tier2 = True
                elif not is_sideways and fl >= 2.50 and not tier1: cur_sl = max(cur_sl, ep + 0.20); tier1 = True
                
                if h_b >= tp_p: res = 'WIN'; pnl = tp_val - friction; active_until = cur_idx; break
                elif l_b <= cur_sl:
                    if tier2: res = 'WIN'; pnl = 2.00 - friction
                    elif tier1: res = 'BEP'; pnl = 0.20 - friction
                    else: res = 'LOSS'; pnl = -sl_val - friction
                    active_until = cur_idx; break
            else:
                fl = ep - l_b
                if not is_sideways and fl >= 4.50 and not tier2: cur_sl = min(cur_sl, ep - 2.00); tier2 = True
                elif not is_sideways and fl >= 2.50 and not tier1: cur_sl = min(cur_sl, ep - 0.20); tier1 = True
                
                if l_b <= tp_p: res = 'WIN'; pnl = tp_val - friction; active_until = cur_idx; break
                elif h_b >= cur_sl:
                    if tier2: res = 'WIN'; pnl = 2.00 - friction
                    elif tier1: res = 'BEP'; pnl = 0.20 - friction
                    else: res = 'LOSS'; pnl = -sl_val - friction
                    active_until = cur_idx; break
                    
            if step == max_bars:
                diff = (c_b - ep) if sig == 'BUY' else (ep - c_b)
                pnl = round(diff - friction, 2)
                res = 'WIN' if pnl > 0.5 else ('LOSS' if pnl < -0.5 else 'BEP')
                active_until = cur_idx
                
        equity += pnl
        if equity > peak: peak = equity
        dd = peak - equity
        if dd > max_dd: max_dd = dd
        trades.append({'sig': sig, 'pnl': pnl})
        
    tdf = pd.DataFrame(trades)
    n_tr = len(tdf)
    wins = tdf[tdf['pnl'] > 0.25]; loss = tdf[tdf['pnl'] < 0.0]
    wr = len(wins) / (len(wins) + len(loss)) * 100.0 if (len(wins) + len(loss)) > 0 else 0.0
    tot_pnl = tdf['pnl'].sum()
    gw = tdf[tdf['pnl'] > 0]['pnl'].sum(); gl = abs(tdf[tdf['pnl'] < 0]['pnl'].sum())
    pf = gw / gl if gl > 0 else 99.0
    buy_tr = len(tdf[tdf['sig'] == 'BUY']); sel_tr = len(tdf[tdf['sig'] == 'SELL'])
    return {
        "name": name, "pnl": round(tot_pnl, 2), "trades": n_tr,
        "wr": round(wr, 2), "pf": round(pf, 2), "max_dd": round(max_dd, 2),
        "buy_pct": round(buy_tr / n_tr * 100, 1), "sel_pct": round(sel_tr / n_tr * 100, 1)
    }

p_sk = m_sk_balanced.predict_proba(df_test[FEATS_65].values)
res_sk_fixed = evaluate_skripsi(p_sk, "Skripsi 65F Fixed Sizing (Status Quo)", use_confluence=False, entry_at_close=True, friction=0.35)
res_sk_adapt = evaluate_skripsi_adaptive(p_sk, "Skripsi 65F Adaptive Execution Engine", friction=0.35)

print(f"Skripsi Fixed Target    | PnL: ${res_sk_fixed['pnl']:>8.2f} | WR: {res_sk_fixed['wr']:>5.1f}% | PF: {res_sk_fixed['pf']:>4.2f} | MaxDD: ${res_sk_fixed['max_dd']:>6.2f} | Tr: {res_sk_fixed['trades']} | BUY: {res_sk_fixed['buy_pct']}% / SELL: {res_sk_fixed['sel_pct']}%")
print(f"Skripsi Adaptive Target | PnL: ${res_sk_adapt['pnl']:>8.2f} | WR: {res_sk_adapt['wr']:>5.1f}% | PF: {res_sk_adapt['pf']:>4.2f} | MaxDD: ${res_sk_adapt['max_dd']:>6.2f} | Tr: {res_sk_adapt['trades']} | BUY: {res_sk_adapt['buy_pct']}% / SELL: {res_sk_adapt['sel_pct']}%")
