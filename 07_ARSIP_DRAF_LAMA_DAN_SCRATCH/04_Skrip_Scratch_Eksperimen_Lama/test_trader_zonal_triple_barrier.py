import os, sys, warnings, joblib
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

sys.path.append(r"d:\SKRIPSI INFORMATIKA")
sys.path.append(r"d:\SKRIPSI INFORMATIKA\scratch")

import pandas as pd
import numpy as np
from lightgbm import LGBMClassifier

print("="*100)
print("🔬 EKSPERIMEN QUANT: MODEL MURNI BERBASIS ZONA & TRIPLE-BARRIER 3-CLASS (TANPA FILTER IF-ELSE)")
print("="*100)

from audit_investigasi_lengkap_pro54_vs_skripsi65 import df, df_test, FEATS_77, FEATS_65, evaluate_skripsi
from test_pro_pattern_augmented import df_augmented, df_test_augmented
from test_pro_89_core_pattern import FEATS_89

train_df = df_augmented.iloc[:-5000].copy()
test_df  = df_test_augmented.copy()

print(f"Data Train: {len(train_df):,} lilin | Data OOS Test: {len(test_df):,} lilin")

# -----------------------------------------------------------------------------
# 1. DEFINISI TARGET TRIPLE-BARRIER PATH-DEPENDENT 3-CLASS
# -----------------------------------------------------------------------------
# Horizon evaluasi path: 10 lilin (150 menit / 2.5 jam)
# TP: +$8.50, SL: -$6.50
# Class 1: BUY WIN (High reach +8.50 BEFORE Low reach -6.50)
# Class 2: SELL WIN (Low reach -8.50 BEFORE High reach +6.50)
# Class 0: NOISE / CHOP / BOTH HIT SL (Pasar acak / jangan trade!)
# -----------------------------------------------------------------------------

def compute_3class_triple_barrier(dataframe, horizon=10, tp_val=8.50, sl_val=6.50):
    closes = dataframe['close'].values
    highs  = dataframe['high'].values
    lows   = dataframe['low'].values
    n = len(closes)
    targets = np.zeros(n, dtype=int)
    
    for i in range(n - horizon):
        p0 = closes[i]
        
        # Evaluasi Jalur BUY
        buy_tp = p0 + tp_val; buy_sl = p0 - sl_val
        buy_outcome = 0
        for step in range(1, horizon + 1):
            h = highs[i + step]; l = lows[i + step]
            if h >= buy_tp:
                buy_outcome = 1; break
            elif l <= buy_sl:
                buy_outcome = -1; break
                
        # Evaluasi Jalur SELL
        sell_tp = p0 - tp_val; sell_sl = p0 + sl_val
        sell_outcome = 0
        for step in range(1, horizon + 1):
            h = highs[i + step]; l = lows[i + step]
            if l <= sell_tp:
                sell_outcome = 1; break
            elif h >= sell_sl:
                sell_outcome = -1; break
                
        # Keputusan Kelas:
        if buy_outcome == 1 and sell_outcome != 1:
            targets[i] = 1 # BUY MURNI
        elif sell_outcome == 1 and buy_outcome != 1:
            targets[i] = 2 # SELL MURNI
        else:
            targets[i] = 0 # NOISE / GAGAL / CHOPPING
            
    return targets

print("⏳ Menghitung Target Triple-Barrier 3-Class pada Data Train...")
train_targets_3c = compute_3class_triple_barrier(train_df)
test_targets_3c  = compute_3class_triple_barrier(test_df)

print(f"Distribusi Target Train: Class 0 (Noise)={np.sum(train_targets_3c==0)}, Class 1 (Buy)={np.sum(train_targets_3c==1)}, Class 2 (Sell)={np.sum(train_targets_3c==2)}")

# -----------------------------------------------------------------------------
# 2. DEFINISI DEFINISI ZONA TRADER (EVENT-BASED FILTER)
# -----------------------------------------------------------------------------
# Seorang trader profesional hanya mencari setup jika harga berada di:
# 1. Order Block / FVG (SMC)
# 2. Support / Resistance / Swing SNR
# 3. Liquidity Sweep Reversal
# 4. Pullback EMA 9/26
# 5. Batas Kanal / Wedge Geometris
# -----------------------------------------------------------------------------
def get_zonal_setup_mask(dframe):
    # Kondisi Zona Beli Potensial (Demand / Support / Bullish Setup)
    buy_zone = (
        (dframe['Order_Block_Bull'] == 1) |
        (dframe['FVG_Bull'] == 1) |
        (dframe['Liquidity_Sweep_Low'] == 1) |
        (dframe['Dist_Support'] <= 0.0020) |
        (dframe['Pullback_EMA_Bull'] == 1) |
        (dframe['Slanted_Channel_Pos'] <= 0.20) |
        (dframe['Is_Falling_Wedge'] == 1)
    )
    
    # Kondisi Zona Jual Potensial (Supply / Resistance / Bearish Setup)
    sell_zone = (
        (dframe['Order_Block_Bear'] == 1) |
        (dframe['FVG_Bear'] == 1) |
        (dframe['Liquidity_Sweep_High'] == 1) |
        (dframe['Dist_Resistance'] <= 0.0020) |
        (dframe['Pullback_EMA_Bear'] == 1) |
        (dframe['Slanted_Channel_Pos'] >= 0.80) |
        (dframe['Is_Rising_Wedge'] == 1)
    )
    
    return buy_zone, sell_zone

train_buy_zone, train_sell_zone = get_zonal_setup_mask(train_df)
test_buy_zone, test_sell_zone   = get_zonal_setup_mask(test_df)

# -----------------------------------------------------------------------------
# 3. TRAINING MODEL-MODEL
# -----------------------------------------------------------------------------

# Model 0: Baseline Saat Ini (Binary Target T+5)
print("\n🤖 0. Melatih Baseline Skripsi 65F (Binary T+5)...")
target_t5 = (train_df['close'].shift(-5) > train_df['close']).astype(int)
m_baseline_65 = LGBMClassifier(
    n_estimators=400, learning_rate=0.02, num_leaves=31,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
    class_weight='balanced', random_state=42, verbose=-1
).fit(train_df[FEATS_65].values, target_t5.values)

# Model 1: Multiclass 3-Class Path Triple-Barrier (77 Fitur Institusional)
print("🧠 1. Melatih Model Triple-Barrier 3-Class (Pure AI Path-Aware)...")
m_3class_77 = LGBMClassifier(
    n_estimators=450, learning_rate=0.02, num_leaves=35,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
    class_weight='balanced', random_state=42, verbose=-1,
    objective='multiclass', num_class=3
).fit(train_df[FEATS_77].values, train_targets_3c)

# Model 2: Multiclass 3-Class Path Triple-Barrier (89 Fitur Pattern-Aware)
print("🏆 2. Melatih Model Triple-Barrier 3-Class (89F Pattern-Aware)...")
m_3class_89 = LGBMClassifier(
    n_estimators=450, learning_rate=0.02, num_leaves=35,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
    class_weight='balanced', random_state=42, verbose=-1,
    objective='multiclass', num_class=3
).fit(train_df[FEATS_89].values, train_targets_3c)

# -----------------------------------------------------------------------------
# 4. SIMULATOR EKSEKUSI NYATA OOS (APPLE-TO-APPLE BENCHMARK)
# -----------------------------------------------------------------------------
def run_simulation(name, get_signal_func, dframe, friction=0.35, max_bars=5):
    closes = dframe['close'].values
    highs  = dframe['high'].values
    lows   = dframe['low'].values
    opens  = dframe['open'].values
    n = len(closes)
    
    trades = []
    active_until = -1
    equity = 500.0; peak = 500.0; max_dd = 0.0
    
    for i in range(n - max_bars):
        if i <= active_until:
            continue
            
        sig = get_signal_func(i)
        if sig is None:
            continue
            
        # Entry di Market Order realistis (Next Bar Open)
        ep = opens[i+1]
        sl_val = 6.50; tp_val = 8.50
        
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
                # Dynamic Trailing
                if fl >= 7.00 and not t3: cur_sl = max(cur_sl, ep + 4.50); t3 = True
                elif fl >= 4.50 and not t2: cur_sl = max(cur_sl, ep + 2.00); t2 = True
                elif fl >= 3.50 and not t1 and not t2: cur_sl = max(cur_sl, ep + 0.50); t1 = True
                
                if h_b >= tp_p:
                    res = 'WIN'; pnl = tp_val - friction; active_until = cur_idx; break
                elif l_b <= cur_sl:
                    if t3: res = 'WIN'; pnl = 4.50 - friction
                    elif t2: res = 'WIN'; pnl = 2.00 - friction
                    elif t1: res = 'BEP'; pnl = 0.50 - friction
                    else: res = 'LOSS'; pnl = -sl_val - friction
                    active_until = cur_idx; break
            else:
                fl = ep - l_b
                # Dynamic Trailing
                if fl >= 7.00 and not t3: cur_sl = min(cur_sl, ep - 4.50); t3 = True
                elif fl >= 4.50 and not t2: cur_sl = min(cur_sl, ep - 2.00); t2 = True
                elif fl >= 3.50 and not t1 and not t2: cur_sl = min(cur_sl, ep - 0.50); t1 = True
                
                if l_b <= tp_p:
                    res = 'WIN'; pnl = tp_val - friction; active_until = cur_idx; break
                elif h_b >= cur_sl:
                    if t3: res = 'WIN'; pnl = 4.50 - friction
                    elif t2: res = 'WIN'; pnl = 2.00 - friction
                    elif t1: res = 'BEP'; pnl = 0.50 - friction
                    else: res = 'LOSS'; pnl = -sl_val - friction
                    active_until = cur_idx; break
                    
            # 5-Bar Cutoff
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
    return {
        "name": name, "pnl": round(tot_pnl, 2), "trades": n_t,
        "wr": round(wr, 1), "pf": round(pf, 2), "max_dd": round(max_dd, 2)
    }

# Evaluasi Model
p_base = m_baseline_65.predict_proba(test_df[FEATS_65].values)
p_3c_77 = m_3class_77.predict_proba(test_df[FEATS_77].values)
p_3c_89 = m_3class_89.predict_proba(test_df[FEATS_89].values)

# Generator Sinyal
def sig_baseline(i):
    # Threshold standar 60%
    if p_base[i, 1] >= 0.60: return 'BUY'
    elif p_base[i, 0] >= 0.60: return 'SELL'
    return None

def sig_3class_pure(p_arr, threshold=0.45):
    # Multiclass 3: 0=Noise, 1=Buy Win, 2=Sell Win
    # Probabilitas seimbang 3 kelas adalah 33.3%. Threshold 45% sangat tinggi & selektif!
    def func(i):
        p_noise, p_buy, p_sell = p_arr[i]
        if p_buy >= threshold and p_buy > p_sell and p_buy > p_noise:
            return 'BUY'
        elif p_sell >= threshold and p_sell > p_buy and p_sell > p_noise:
            return 'SELL'
        return None
    return func

def sig_zonal_trader(p_arr, threshold=0.40):
    # POV Trader: Hanya eksekusi BUY jika di Zona Buy, hanya SELL jika di Zona Sell!
    bz = test_buy_zone.values
    sz = test_sell_zone.values
    def func(i):
        p_noise, p_buy, p_sell = p_arr[i]
        if bz[i] and p_buy >= threshold and p_buy > p_sell:
            return 'BUY'
        elif sz[i] and p_sell >= threshold and p_sell > p_buy:
            return 'SELL'
        return None
    return func

print("\n" + "="*110)
print("HASIL KOMPARASI HEAD-TO-HEAD PADA DATASET OOS 5.000 CANDLE:")
print("="*110)

r0 = run_simulation("0. Baseline Skripsi 65F (Cacat Binary T+5, Prob >= 60%)", sig_baseline, test_df)
r1 = run_simulation("1. PRO 77F Triple-Barrier 3-Class (Pure AI, Prob >= 45%)", sig_3class_pure(p_3c_77, 0.45), test_df)
r2 = run_simulation("2. PRO 89F Triple-Barrier 3-Class (Pure AI, Prob >= 45%)", sig_3class_pure(p_3c_89, 0.45), test_df)
r3 = run_simulation("3. PRO 89F ZONAL TRADER (Hanya Eksekusi di Zona SMC/SNR/Pola)", sig_zonal_trader(p_3c_89, 0.40), test_df)

results = [r0, r1, r2, r3]
for r in results:
    print(f"{r['name']:<65} | PnL: ${r['pnl']:>8.2f} | Tr: {r['trades']:>4} | WR: {r['wr']:>5.1f}% | PF: {r['pf']:>4.2f} | MaxDD: ${r['max_dd']:>6.2f}")
print("="*110)
