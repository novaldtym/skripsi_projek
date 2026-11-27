import os, sys, warnings, joblib
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

sys.path.append(r"d:\SKRIPSI INFORMATIKA")
sys.path.append(r"d:\SKRIPSI INFORMATIKA\scratch")

import pandas as pd, numpy as np
from lightgbm import LGBMClassifier

from audit_investigasi_lengkap_pro54_vs_skripsi65 import df, df_test, FEATS_77, FEATS_65
from test_pro_pattern_augmented import df_augmented, df_test_augmented
from test_pro_89_core_pattern import FEATS_89

train_df = df_augmented.iloc[:-5000].copy()
test_df  = df_test_augmented.copy()

print(f"Dataset Split: Train={len(train_df):,} lilin, OOS Test={len(test_df):,} lilin (2.5 Bulan)")

# Target Triple-Barrier Path-Dependent 3-Class
def compute_3class_triple_barrier(dataframe, horizon=10, tp_val=8.50, sl_val=6.50):
    closes = dataframe['close'].values
    highs  = dataframe['high'].values
    lows   = dataframe['low'].values
    n = len(closes)
    targets = np.zeros(n, dtype=int)
    
    for i in range(n - horizon):
        p0 = closes[i]
        buy_tp = p0 + tp_val; buy_sl = p0 - sl_val
        buy_outcome = 0
        for step in range(1, horizon + 1):
            h = highs[i + step]; l = lows[i + step]
            if h >= buy_tp: buy_outcome = 1; break
            elif l <= buy_sl: buy_outcome = -1; break
                
        sell_tp = p0 - tp_val; sell_sl = p0 + sl_val
        sell_outcome = 0
        for step in range(1, horizon + 1):
            h = highs[i + step]; l = lows[i + step]
            if l <= sell_tp: sell_outcome = 1; break
            elif h >= sell_sl: sell_outcome = -1; break
                
        if buy_outcome == 1 and sell_outcome != 1: targets[i] = 1 # BUY MURNI
        elif sell_outcome == 1 and buy_outcome != 1: targets[i] = 2 # SELL MURNI
        else: targets[i] = 0 # NOISE
            
    return targets

print("⏳ Menghitung Target Triple-Barrier 3-Class...")
train_y = compute_3class_triple_barrier(train_df, horizon=10, tp_val=8.50, sl_val=6.50)
test_y  = compute_3class_triple_barrier(test_df, horizon=10, tp_val=8.50, sl_val=6.50)

# Train PRO 89F Champion (77 Institusional + 12 Pola Geometris Miring & Atap/Lantai)
print("🧠 Melatih Model PRO 89F Champion (Triple-Barrier 3-Class)...")
m_pro_89 = LGBMClassifier(
    n_estimators=450, learning_rate=0.02, num_leaves=35,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
    class_weight='balanced', random_state=42, verbose=-1,
    objective='multiclass', num_class=3
)
m_pro_89.fit(train_df[FEATS_89].values, train_y)

# Also Train PRO 77F
print("🧠 Melatih Model PRO 77F Champion (Triple-Barrier 3-Class)...")
m_pro_77 = LGBMClassifier(
    n_estimators=450, learning_rate=0.02, num_leaves=35,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
    class_weight='balanced', random_state=42, verbose=-1,
    objective='multiclass', num_class=3
)
m_pro_77.fit(train_df[FEATS_77].values, train_y)

# Save models to disk
joblib.dump(m_pro_89, 'model_m15_pro_triple_barrier_89.pkl')
joblib.dump(m_pro_77, 'model_m15_pro_triple_barrier_77.pkl')
print("✅ Model Berhasil Disimpan ke model_m15_pro_triple_barrier_89.pkl dan model_m15_pro_triple_barrier_77.pkl")

# Simulation on 5000 OOS
def run_sim(m, feats, thresh=0.45):
    probs = m.predict_proba(test_df[feats].values)
    closes = test_df['close'].values; highs = test_df['high'].values; lows = test_df['low'].values; opens = test_df['open'].values
    n = len(closes)
    trades = []; active_until = -1; bal = 500.0; peak = 500.0; max_dd = 0.0
    friction = 0.35; max_bars = 5; sl_val = 6.50; tp_val = 8.50
    
    for i in range(n - max_bars):
        if i <= active_until: continue
        p_noise, p_buy, p_sell = probs[i]
        sig = None
        if p_buy >= thresh and p_buy > p_sell and p_buy > p_noise: sig = 'BUY'
        elif p_sell >= thresh and p_sell > p_buy and p_sell > p_noise: sig = 'SELL'
        if sig is None: continue
        
        ep = opens[i+1]
        tp_p = ep + tp_val if sig == 'BUY' else ep - tp_val
        sl_p = ep - sl_val if sig == 'BUY' else ep + sl_val
        cur_sl = sl_p; t1 = False; t2 = False; t3 = False
        pnl = 0.0; res = 'BEP'
        
        for step in range(1, max_bars + 1):
            ci = i + step; hb = highs[ci]; lb = lows[ci]; cb = closes[ci]
            if sig == 'BUY':
                fl = hb - ep
                if fl >= 7.00 and not t3: cur_sl = max(cur_sl, ep + 4.50); t3 = True
                elif fl >= 4.50 and not t2: cur_sl = max(cur_sl, ep + 2.00); t2 = True
                elif fl >= 3.50 and not t1 and not t2: cur_sl = max(cur_sl, ep + 0.50); t1 = True
                
                if hb >= tp_p: res = 'WIN'; pnl = tp_val - friction; active_until = ci; break
                elif lb <= cur_sl:
                    if t3: res = 'WIN'; pnl = 4.50 - friction
                    elif t2: res = 'WIN'; pnl = 2.00 - friction
                    elif t1: res = 'BEP'; pnl = 0.50 - friction
                    else: res = 'LOSS'; pnl = -sl_val - friction
                    active_until = ci; break
            else:
                fl = ep - lb
                if fl >= 7.00 and not t3: cur_sl = min(cur_sl, ep - 4.50); t3 = True
                elif fl >= 4.50 and not t2: cur_sl = min(cur_sl, ep - 2.00); t2 = True
                elif fl >= 3.50 and not t1 and not t2: cur_sl = min(cur_sl, ep - 0.50); t1 = True
                
                if lb <= tp_p: res = 'WIN'; pnl = tp_val - friction; active_until = ci; break
                elif hb >= cur_sl:
                    if t3: res = 'WIN'; pnl = 4.50 - friction
                    elif t2: res = 'WIN'; pnl = 2.00 - friction
                    elif t1: res = 'BEP'; pnl = 0.50 - friction
                    else: res = 'LOSS'; pnl = -sl_val - friction
                    active_until = ci; break
            if step == max_bars:
                diff = (cb - ep) if sig == 'BUY' else (ep - cb)
                pnl = round(diff - friction, 2)
                res = 'WIN' if pnl > 0.25 else ('LOSS' if pnl < 0.0 else 'BEP')
                active_until = ci
                
        bal += pnl
        if bal > peak: peak = bal
        dd = peak - bal
        if dd > max_dd: max_dd = dd
        trades.append({'time': str(test_df.index[i]), 'sig': sig, 'res': res, 'pnl': pnl})
        
    df_res = pd.DataFrame(trades)
    tot = len(df_res); w = (df_res['res'] == 'WIN').sum(); l = (df_res['res'] == 'LOSS').sum()
    wr = (w / (w + l) * 100) if (w + l) > 0 else 0
    net_pnl = df_res['pnl'].sum()
    gw = df_res[df_res['pnl'] > 0]['pnl'].sum(); gl = abs(df_res[df_res['pnl'] < 0]['pnl'].sum())
    pf = gw / (gl + 1e-6) if gl > 0 else 99.0
    loss_ratio = (l / w) if w > 0 else 99
    return df_res, tot, w, l, wr, loss_ratio, net_pnl, pf, max_dd

print("\n" + "="*115)
print("📊 BENCHMARK HEAD-TO-HEAD PADA 5.000 CANDLE OOS (2.5 BULAN) — MODAL $500, LOT 0.01:")
print("="*115)
for lbl, m, feats, th in [
    ("PRO 77F (Triple-Barrier 3-Class @ 45%)", m_pro_77, FEATS_77, 0.45),
    ("PRO 89F (Pattern-Aware 3-Class @ 45%)",  m_pro_89, FEATS_89, 0.45),
    ("PRO 89F (Pattern-Aware 3-Class @ 48% - High Precision)", m_pro_89, FEATS_89, 0.48),
    ("PRO 89F (Pattern-Aware 3-Class @ 50% - Sniper Elite)",   m_pro_89, FEATS_89, 0.50),
]:
    df_t, tot, w, l, wr, lr, pnl, pf, dd = run_sim(m, feats, th)
    hit = "🏆 [WIN > 2x LOSS]" if lr <= 0.50 else ""
    print(f"{lbl:<48} | Tr: {tot:<5} | {w}W/{l}L | WR: {wr:>5.1f}% | Loss/Win: {lr:>4.2f}x | Net PnL: +${pnl:>8.2f} | PF: {pf:>4.2f} | MaxDD: ${dd:>5.2f} {hit}")
print("="*115)
