import os, sys, warnings, joblib
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

sys.path.append(r"d:\SKRIPSI INFORMATIKA")
sys.path.append(r"d:\SKRIPSI INFORMATIKA\scratch")

import pandas as pd
import numpy as np
from lightgbm import LGBMClassifier

from audit_investigasi_lengkap_pro54_vs_skripsi65 import df, df_test, FEATS_77, FEATS_65, evaluate_skripsi

train_df = df.iloc[:-5000].copy()
target_dir_t5 = (train_df['close'].shift(-5) > train_df['close']).astype(int)

# Target Triple-Barrier
closes_arr = train_df['close'].values; highs_arr = train_df['high'].values; lows_arr = train_df['low'].values
n_tr = len(train_df)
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

# 1. Model PRO 77F Balanced pada Target T+5 (Sama seperti Skripsi tapi dengan 77 Fitur Institusional!)
print("Training PRO 77F Balanced on T+5...")
m_pro_77_t5 = LGBMClassifier(
    n_estimators=400, learning_rate=0.02, num_leaves=31,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
    class_weight='balanced', random_state=42, verbose=-1
).fit(train_df[FEATS_77].values, target_dir_t5.values)

# 2. Model PRO 77F Balanced pada Triple Barrier
valid_mask = ~np.isnan(tb_targets)
print("Training PRO 77F Balanced on Triple-Barrier...")
m_pro_77_tb = LGBMClassifier(
    n_estimators=400, learning_rate=0.02, num_leaves=31,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
    class_weight='balanced', random_state=42, verbose=-1
).fit(train_df[FEATS_77].values[valid_mask], tb_targets[valid_mask])

# Prediksi Probabilitas pada df_test OOS
p_pro_t5 = m_pro_77_t5.predict_proba(df_test[FEATS_77].values)
p_pro_tb = m_pro_77_tb.predict_proba(df_test[FEATS_77].values)

from audit_investigasi_lengkap_pro54_vs_skripsi65 import m_sk_balanced
r_skripsi_65 = evaluate_skripsi(m_sk_balanced.predict_proba(df_test[FEATS_65].values), "0. Skripsi 65F Balanced Retrained (Benchmark S1)", use_confluence=False, entry_at_close=False, friction=0.35)
r_pro_t5_5b = evaluate_skripsi(p_pro_t5, "1. PRO 77F Balanced (T+5 Target, 5 Bar Habitat)", use_confluence=False, entry_at_close=False, friction=0.35)
r_pro_tb_5b = evaluate_skripsi(p_pro_tb, "2. PRO 77F Balanced (Triple-Barrier, 5 Bar Habitat)", use_confluence=False, entry_at_close=False, friction=0.35)

# Test 2: PRO 77F Balanced pada Habitat Asli Unstrangled (25 Bar + Runner TP $16.00 + Trailing)
def evaluate_pro_balanced_unstrangled(probs, name, use_runner=True, friction=0.35):
    closes = df_test['close'].values; highs = df_test['high'].values; lows = df_test['low'].values
    opens = df_test['open'].values
    pu = probs[:, 1] * 100.0; pd_ = probs[:, 0] * 100.0
    h1_bull = df_test['Trend_H1_Bull'].values
    n = len(closes)
    trades = []; active_until = -1; max_bars = 25
    equity = 500.0; peak = 500.0; max_dd = 0.0
    
    for i in range(n - max_bars):
        if i <= active_until: continue
        p_u = pu[i]; p_d = pd_[i]
        sig = None; conf = 0.0
        if p_u >= 60.0 and p_u > p_d: sig = 'BUY'; conf = p_u
        elif p_d >= 60.0 and p_d > p_u: sig = 'SELL'; conf = p_d
        if sig is None: continue
        
        ep = opens[i+1] # Market Order Realistis (No synthetic wick)
        sl_val = 5.00
        tp_val = 12.50 if conf >= 65.0 else 9.50
        if use_runner:
            is_align = (sig == 'BUY' and h1_bull[i] == 1) or (sig == 'SELL' and h1_bull[i] == 0)
            if is_align: tp_val = 16.00
            
        tp_p = ep + tp_val if sig == 'BUY' else ep - tp_val
        sl_p = ep - sl_val if sig == 'BUY' else ep + sl_val
        cur_sl = sl_p
        t1 = False; t2 = False; t3 = False
        pnl = 0.0; res = 'BEP'
        
        for step in range(1, max_bars + 1):
            cur_idx = i + step
            h_b = highs[cur_idx]; l_b = lows[cur_idx]; c_b = closes[cur_idx]
            if sig == 'BUY':
                fl = h_b - ep
                if use_runner and fl >= 8.50 and not t3: cur_sl = max(cur_sl, ep + 5.50); t3 = True
                elif fl >= 5.50 and not t2: cur_sl = max(cur_sl, ep + 3.00); t2 = True
                elif fl >= 2.20 and not t1 and not t2: cur_sl = max(cur_sl, ep + 0.30); t1 = True
                
                if h_b >= tp_p: res = 'WIN'; pnl = tp_val - friction; active_until = cur_idx; break
                elif l_b <= cur_sl:
                    if t3: res = 'WIN'; pnl = 5.50 - friction
                    elif t2: res = 'WIN'; pnl = 3.00 - friction
                    elif t1: res = 'BEP'; pnl = 0.30 - friction
                    else: res = 'LOSS'; pnl = -sl_val - friction
                    active_until = cur_idx; break
            else:
                fl = ep - l_b
                if use_runner and fl >= 8.50 and not t3: cur_sl = min(cur_sl, ep - 5.50); t3 = True
                elif fl >= 5.50 and not t2: cur_sl = min(cur_sl, ep - 3.00); t2 = True
                elif fl >= 2.20 and not t1 and not t2: cur_sl = min(cur_sl, ep - 0.30); t1 = True
                
                if l_b <= tp_p: res = 'WIN'; pnl = tp_val - friction; active_until = cur_idx; break
                elif h_b >= cur_sl:
                    if t3: res = 'WIN'; pnl = 5.50 - friction
                    elif t2: res = 'WIN'; pnl = 3.00 - friction
                    elif t1: res = 'BEP'; pnl = 0.30 - friction
                    else: res = 'LOSS'; pnl = -sl_val - friction
                    active_until = cur_idx; break
                    
            if step == max_bars:
                diff = (c_b - ep) if sig == 'BUY' else (ep - c_b)
                pnl = round(diff - friction, 2)
                res = 'WIN' if pnl > 0.25 else ('LOSS' if pnl < 0.0 else 'BEP')
                active_until = cur_idx
                
        equity += pnl
        if equity > peak: peak = equity
        dd = peak - equity
        if dd > max_dd: max_dd = dd
        trades.append({'sig': sig, 'pnl': pnl, 'res': res})
        
    tdf = pd.DataFrame(trades)
    n_t = len(tdf)
    if n_t == 0: return {}
    w = len(tdf[tdf['res'] == 'WIN']); l = len(tdf[tdf['res'] == 'LOSS'])
    wr = (w / (w + l)) * 100.0 if (w + l) > 0 else 0
    tot_pnl = tdf['pnl'].sum()
    gw = tdf[tdf['pnl'] > 0]['pnl'].sum(); gl = abs(tdf[tdf['pnl'] < 0]['pnl'].sum())
    pf = gw / (gl + 1e-6) if gl > 0 else 99.0
    buy_cnt = len(tdf[tdf['sig'] == 'BUY']); sel_cnt = len(tdf[tdf['sig'] == 'SELL'])
    return {
        "name": name, "pnl": round(tot_pnl, 2), "roc": round((tot_pnl/500)*100, 1),
        "trades": n_t, "wr": round(wr, 2), "pf": round(pf, 2), "max_dd": round(max_dd, 2),
        "buy_pct": round(buy_cnt/n_t*100, 1), "sel_pct": round(sel_cnt/n_t*100, 1)
    }

r_pro_tb_unstr = evaluate_pro_balanced_unstrangled(p_pro_tb, "3. PRO 77F Balanced (Triple-Barrier, 25 Bar + Runner TP)", use_runner=True, friction=0.35)
r_pro_t5_unstr = evaluate_pro_balanced_unstrangled(p_pro_t5, "4. PRO 77F Balanced (T+5 Target, 25 Bar + Runner TP)", use_runner=True, friction=0.35)

print("\n" + "="*125)
print("HASIL KOMPARASI HEAD-TO-HEAD: SKRIPSI 65F BALANCED VS PRO 77F BALANCED RETRAINED")
print("="*125)
for r in [r_skripsi_65, r_pro_t5_5b, r_pro_tb_5b, r_pro_tb_unstr, r_pro_t5_unstr]:
    print(f"{r['name']:<60} | PnL: ${r['pnl']:>8.2f} ({r['roc']:>5.1f}%) | Tr: {r['trades']:>4} | WR: {r['wr']:>5.1f}% | PF: {r['pf']:>4.2f} | MaxDD: ${r['max_dd']:>6.2f} | BUY: {r['buy_pct']}% / SELL: {r['sel_pct']}%")
print("="*125)
