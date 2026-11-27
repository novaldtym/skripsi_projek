import sys, warnings, joblib, os
warnings.filterwarnings('ignore')
sys.path.append(r'd:\SKRIPSI INFORMATIKA')
sys.path.append(r'd:\SKRIPSI INFORMATIKA\scratch')

import numpy as np, pandas as pd

# Load test data and feature sets
from test_pro_pattern_augmented import df_test_augmented, FEATS_77
from test_pro_89_core_pattern import FEATS_89

# Load both models
m89 = joblib.load(r'd:\SKRIPSI INFORMATIKA\model_m15_pro_pattern_aware.pkl')

# Let's inspect predictions of 89F vs 77F
# We have p_pro_77 and p_pro_89 from test_pro_89_core_pattern run
# Let's train m77 on the fly or load it
from test_pro_pattern_augmented import train_df_aug, tb_targets, valid_mask
from lightgbm import LGBMClassifier

print("Training baseline 77F...")
m77 = LGBMClassifier(
    n_estimators=400, learning_rate=0.02, num_leaves=31,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
    class_weight='balanced', random_state=42, verbose=-1
).fit(train_df_aug[FEATS_77].values[valid_mask], tb_targets[valid_mask])

# Also save m77 cleanly to model_m15_pro_77_features.pkl so both exist cleanly
joblib.dump(m77, r'd:\SKRIPSI INFORMATIKA\model_m15_pro_77_features.pkl')

p77 = m77.predict_proba(df_test_augmented[FEATS_77].values)
p89 = m89.predict_proba(df_test_augmented[FEATS_89].values)

# Evaluate trades in detail
closes = df_test_augmented['close'].values
highs = df_test_augmented['high'].values
lows = df_test_augmented['low'].values
opens = df_test_augmented['open'].values

def get_trades_list(probs):
    pu = probs[:, 1] * 100.0; pd_ = probs[:, 0] * 100.0
    n = len(closes)
    trades = []; active_until = -1; max_bars = 5
    friction = 0.35
    for i in range(n - max_bars):
        if i <= active_until: continue
        p_u = pu[i]; p_d = pd_[i]
        sig = None; conf = 0.0
        if p_u >= 60.0 and p_u > p_d: sig = 'BUY'; conf = p_u
        elif p_d >= 60.0 and p_d > p_u: sig = 'SELL'; conf = p_d
        if sig is None: continue

        ep = opens[i+1]
        sl_val = 6.50
        tp_val = 11.00 if conf >= 65.0 else 8.50
        tp_p = ep + tp_val if sig == 'BUY' else ep - tp_val
        sl_p = ep - sl_val if sig == 'BUY' else ep + sl_val
        cur_sl = sl_p
        t1 = False; t2 = False; t3 = False
        pnl = 0.0; res = 'BEP'
        exit_bar = -1

        for step in range(1, max_bars + 1):
            cur_idx = i + step
            h_b = highs[cur_idx]; l_b = lows[cur_idx]; c_b = closes[cur_idx]
            if sig == 'BUY':
                fl = h_b - ep
                if fl >= 7.00 and not t3: cur_sl = max(cur_sl, ep + 4.50); t3 = True
                elif fl >= 4.50 and not t2: cur_sl = max(cur_sl, ep + 2.00); t2 = True
                elif fl >= 2.50 and not t1 and not t2: cur_sl = max(cur_sl, ep + 0.30); t1 = True
                if h_b >= tp_p: res = 'WIN'; pnl = tp_val - friction; active_until = cur_idx; exit_bar = cur_idx; break
                elif l_b <= cur_sl:
                    if t3: res = 'WIN'; pnl = 4.50 - friction
                    elif t2: res = 'WIN'; pnl = 2.00 - friction
                    elif t1: res = 'BEP'; pnl = 0.30 - friction
                    else: res = 'LOSS'; pnl = -sl_val - friction
                    active_until = cur_idx; exit_bar = cur_idx; break
            else:
                fl = ep - l_b
                if fl >= 7.00 and not t3: cur_sl = min(cur_sl, ep - 4.50); t3 = True
                elif fl >= 4.50 and not t2: cur_sl = min(cur_sl, ep - 2.00); t2 = True
                elif fl >= 2.50 and not t1 and not t2: cur_sl = min(cur_sl, ep - 0.30); t1 = True
                if l_b <= tp_p: res = 'WIN'; pnl = tp_val - friction; active_until = cur_idx; exit_bar = cur_idx; break
                elif h_b >= cur_sl:
                    if t3: res = 'WIN'; pnl = 4.50 - friction
                    elif t2: res = 'WIN'; pnl = 2.00 - friction
                    elif t1: res = 'BEP'; pnl = 0.30 - friction
                    else: res = 'LOSS'; pnl = -sl_val - friction
                    active_until = cur_idx; exit_bar = cur_idx; break
            if step == max_bars:
                diff = (c_b - ep) if sig == 'BUY' else (ep - c_b)
                pnl = round(diff - friction, 2)
                res = 'WIN' if pnl > 0.30 else ('LOSS' if pnl < 0.0 else 'BEP')
                active_until = cur_idx; exit_bar = cur_idx

        trades.append({
            'bar_idx': i, 'time': df_test_augmented.index[i],
            'sig': sig, 'conf': conf, 'ep': ep, 'pnl': pnl, 'res': res, 'exit_bar': exit_bar
        })
    return pd.DataFrame(trades)

tdf77 = get_trades_list(p77)
tdf89 = get_trades_list(p89)

print("\n=== RINGKASAN TRADE LEVEL DETAIL ===")
print(f"Total Trade 77F: {len(tdf77)} | Total PnL: ${tdf77['pnl'].sum():.2f}")
print(f"Total Trade 89F: {len(tdf89)} | Total PnL: ${tdf89['pnl'].sum():.2f}")

# Hitung komponen Win, Loss, BEP
w77 = tdf77[tdf77['res'] == 'WIN']; l77 = tdf77[tdf77['res'] == 'LOSS']; b77 = tdf77[tdf77['res'] == 'BEP']
w89 = tdf89[tdf89['res'] == 'WIN']; l89 = tdf89[tdf89['res'] == 'LOSS']; b89 = tdf89[tdf89['res'] == 'BEP']

print(f"\n77F Breakdown: WIN = {len(w77)} (Gross: +${w77['pnl'].sum():.2f}), LOSS = {len(l77)} (Gross: -${abs(l77['pnl'].sum()):.2f}), BEP = {len(b77)}")
print(f"89F Breakdown: WIN = {len(w89)} (Gross: +${w89['pnl'].sum():.2f}), LOSS = {len(l89)} (Gross: -${abs(l89['pnl'].sum()):.2f}), BEP = {len(b89)}")

# Analisis Trade yang Dilewati 89F tapi Diambil 77F
t77_idx = set(tdf77['bar_idx'])
t89_idx = set(tdf89['bar_idx'])

common_idx = t77_idx.intersection(t89_idx)
only_77_idx = t77_idx - t89_idx
only_89_idx = t89_idx - t77_idx

print(f"\nTrade yang sama persis diambil keduanya: {len(common_idx)}")
print(f"Trade yang HANYA diambil 77F: {len(only_77_idx)}")
print(f"Trade yang HANYA diambil 89F: {len(only_89_idx)}")

only_77_df = tdf77[tdf77['bar_idx'].isin(only_77_idx)]
print(f"Hasil trade yang HANYA diambil 77F: PnL Net = ${only_77_df['pnl'].sum():.2f} (WIN: {len(only_77_df[only_77_df['res']=='WIN'])}, LOSS: {len(only_77_df[only_77_df['res']=='LOSS'])})")

only_89_df = tdf89[tdf89['bar_idx'].isin(only_89_idx)]
print(f"Hasil trade yang HANYA diambil 89F: PnL Net = ${only_89_df['pnl'].sum():.2f} (WIN: {len(only_89_df[only_89_df['res']=='WIN'])}, LOSS: {len(only_89_df[only_89_df['res']=='LOSS'])})")
