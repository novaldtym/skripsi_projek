"""
=============================================================================
KOMPREHENSIF BENCHMARK & AUDIT: MODEL GEOMETRI DINAMIS (SLANTED CHANNELS)
Menguji secara objektif hipotesis atap miring, TP fleksibel, dan persepsi
saluran di dalam otak Machine Learning vs Model Eksisting (Skripsi 65F & PRO).
=============================================================================
"""

import sys
import os
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
import lightgbm as lgb
from sklearn.model_selection import TimeSeriesSplit

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.append(BASE_DIR)

print("="*75)
print("🔬 MEMULAI RISET & BENCHMARK GEOMETRI KANAL MIRING (IN-MODEL AI)")
print("="*75)

# 1. Ambil Data Pasar dari MT5 Exness
if not mt5.initialize():
    print("❌ Gagal inisialisasi MT5!")
    sys.exit(1)

symbol = "XAUUSD"
n_bars = 16000 # ~6 bulan data M15
print(f"📥 Mengambil {n_bars} candle M15 {symbol} dari Exness...")

rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, n_bars)
rates_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 4000)
mt5.shutdown()

if rates_m15 is None or len(rates_m15) == 0:
    print("❌ Gagal mengambil data M15!")
    sys.exit(1)

df = pd.DataFrame(rates_m15)
df['time'] = pd.to_datetime(df['time'], unit='s')
df.set_index('time', inplace=True)

df_h1 = pd.DataFrame(rates_h1)
df_h1['time'] = pd.to_datetime(df_h1['time'], unit='s')
df_h1.set_index('time', inplace=True)

print(f"✅ Data berhasil dimuat: {len(df)} candle M15 ({df.index[0]} s/d {df.index[-1]})")

# 2. Hitung Fitur Dasar & Indikator
print("⚙️ Mengekstraksi Fitur Teknis & Indikator Pasar...")
closes = df['close']
highs  = df['high']
lows   = df['low']
opens  = df['open']

# ATR 14
tr1 = highs - lows
tr2 = (highs - closes.shift(1)).abs()
tr3 = (lows - closes.shift(1)).abs()
tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
df['ATR_14'] = tr.rolling(14, min_periods=1).mean()
atr = df['ATR_14'] + 1e-6

# Candlestick Ratios
range_m15 = (highs - lows) + 1e-6
df['Body_Ratio']       = (closes - opens).abs() / range_m15
df['Lower_Wick_Ratio'] = (df[['open', 'close']].min(axis=1) - lows) / range_m15
df['Upper_Wick_Ratio'] = (highs - df[['open', 'close']].max(axis=1)) / range_m15

# Horizontal Swings (Fitur 65F Model Eksisting)
df['Swing_High_20'] = highs.shift(1).rolling(20, min_periods=1).max()
df['Swing_Low_20']  = lows.shift(1).rolling(20, min_periods=1).min()
df['Dist_Support']    = (closes - df['Swing_Low_20']) / (closes + 1e-6)
df['Dist_Resistance'] = (df['Swing_High_20'] - closes) / (closes + 1e-6)

# RSI
delta = closes.diff()
gain = (delta.where(delta > 0, 0)).rolling(14, min_periods=1).mean()
loss = (-delta.where(delta < 0, 0)).rolling(14, min_periods=1).mean()
rs = gain / (loss + 1e-6)
df['RSI_14'] = 100 - (100 / (1 + rs))

# 3. Hitung Fitur Sensor Geometri Kontinu (Atap Miring, Lantai Miring, Baji)
print("📐 Menghitung Vektor Geometri Spasial (Slanted Channel, Headroom, Slope)...")
lookback_pat = 30
x_pat = np.arange(lookback_pat)
x_m = x_pat.mean()
x_v = ((x_pat - x_m)**2).sum()
w_p = (x_pat - x_m) / x_v

s_high = pd.Series(highs.values, index=df.index).rolling(lookback_pat).apply(lambda y: np.dot(y, w_p), raw=True).fillna(0)
s_low  = pd.Series(lows.values, index=df.index).rolling(lookback_pat).apply(lambda y: np.dot(y, w_p), raw=True).fillna(0)
mean_h = pd.Series(highs.values, index=df.index).rolling(lookback_pat).mean().fillna(0)
mean_l = pd.Series(lows.values, index=df.index).rolling(lookback_pat).mean().fillna(0)

int_h = mean_h - s_high * x_m
int_l = mean_l - s_low * x_m
curr_x = lookback_pat - 1
dyn_res = s_high * curr_x + int_h
dyn_sup = s_low * curr_x + int_l

df['Slope_Upper_Channel']   = s_high / atr
df['Slope_Lower_Channel']   = s_low / atr
df['Channel_Width_USD']      = (dyn_res - dyn_sup).clip(lower=1.0)
df['Dynamic_Headroom_Buy']  = (dyn_res - closes)
df['Dynamic_Headroom_Sell'] = (closes - dyn_sup)
df['Channel_Convergence']   = (s_high - s_low) / atr
df['Slanted_Channel_Pos']   = np.clip((closes - dyn_sup) / (df['Channel_Width_USD'] + 1e-6), -0.5, 1.5)

# Labeling Tipe Pola Geometris Kontinu
df['Is_Descending_Channel'] = ((df['Slope_Upper_Channel'] < -0.10) & (df['Slope_Lower_Channel'] < -0.10)).astype(int)
df['Is_Ascending_Channel']  = ((df['Slope_Upper_Channel'] > 0.10) & (df['Slope_Lower_Channel'] > 0.10)).astype(int)
df['Is_Wedge_Triangle']     = ((df['Channel_Convergence'] < -0.15)).astype(int)
df['Is_Horizontal_Range']   = ((df['Slope_Upper_Channel'].abs() <= 0.10) & (df['Slope_Lower_Channel'].abs() <= 0.10)).astype(int)

# H1 Trend
ema50_h1 = df_h1['close'].ewm(span=50, adjust=False).mean()
trend_h1 = (df_h1['close'] > ema50_h1).astype(int)
df['Trend_H1_Bull'] = trend_h1.reindex(df.index, method='ffill').fillna(0)

# Drop bar awal
df = df.iloc[lookback_pat:].copy()

print(f"📊 Distribusi Pola di Pasar Emas ({len(df)} candle):")
print(f" • Kanal Miring Turun (Descending) : {df['Is_Descending_Channel'].sum()} candle ({df['Is_Descending_Channel'].mean()*100:.1f}%)")
print(f" • Kanal Miring Naik (Ascending)   : {df['Is_Ascending_Channel'].sum()} candle ({df['Is_Ascending_Channel'].mean()*100:.1f}%)")
print(f" • Pola Baji/Segitiga Menyempit    : {df['Is_Wedge_Triangle'].sum()} candle ({df['Is_Wedge_Triangle'].mean()*100:.1f}%)")
print(f" • Kanal Horizontal / Sideways     : {df['Is_Horizontal_Range'].sum()} candle ({df['Is_Horizontal_Range'].mean()*100:.1f}%)")

# 4. Target Labeling (Forward Simulation)
print("\n🎯 Menyiapkan Labeling Realistis (MFE / Triple Barrier)...")
high_arr = df['high'].values
low_arr  = df['low'].values
close_arr = df['close'].values
n = len(df)
horizon_bars = 24 # 6 jam horizon

# Label Baku 65F Eksisting (TP +$8.50 / SL -$6.50)
labels_std = np.zeros(n, dtype=int)
# 0 = Noise, 1 = Buy Win, 2 = Sell Win
for i in range(n - horizon_bars):
    entry = close_arr[i]
    tp_b = entry + 8.50; sl_b = entry - 6.50
    tp_s = entry - 8.50; sl_s = entry + 6.50
    
    b_win = False; b_loss = False
    s_win = False; s_loss = False
    
    for k in range(1, horizon_bars + 1):
        h = high_arr[i+k]; l = low_arr[i+k]
        if not b_win and not b_loss:
            if h >= tp_b: b_win = True
            elif l <= sl_b: b_loss = True
        if not s_win and not s_loss:
            if l <= tp_s: s_win = True
            elif h >= sl_s: s_loss = True
            
    if b_win and not b_loss: labels_std[i] = 1
    elif s_win and not s_loss: labels_std[i] = 2

df['label_std'] = labels_std

# MFE Sebelum SL (Untuk Regresi Target Adaptif Otak Model)
mfe_buy = np.zeros(n)
mfe_sell = np.zeros(n)
for i in range(n - horizon_bars):
    entry = close_arr[i]
    max_up = 0.0; max_dn = 0.0
    for k in range(1, horizon_bars + 1):
        h = high_arr[i+k]; l = low_arr[i+k]
        if (h - entry) > max_up: max_up = h - entry
        if (entry - l) > max_dn: max_dn = entry - l
        if (entry - l) >= 6.50: break # Hit SL Buy
    mfe_buy[i] = max_up

    for k in range(1, horizon_bars + 1):
        h = high_arr[i+k]; l = low_arr[i+k]
        if (h - entry) >= 6.50: break # Hit SL Sell
    mfe_sell[i] = max_dn

df['mfe_buy'] = mfe_buy
df['mfe_sell'] = mfe_sell

# 5. Fitur untuk Dua Model:
feats_baseline_65 = ['Body_Ratio', 'Lower_Wick_Ratio', 'Upper_Wick_Ratio', 'Dist_Support', 'Dist_Resistance', 'RSI_14', 'ATR_14']
feats_dynamic_pro = feats_baseline_65 + [
    'Slope_Upper_Channel', 'Slope_Lower_Channel', 'Channel_Width_USD',
    'Dynamic_Headroom_Buy', 'Dynamic_Headroom_Sell', 'Channel_Convergence',
    'Slanted_Channel_Pos', 'Trend_H1_Bull'
]

# Split Train & Test (Walk-Forward Out-Of-Sample)
train_size = int(n * 0.70)
train_df = df.iloc[:train_size]
test_df  = df.iloc[train_size:-horizon_bars].copy()

print(f"\n🧪 Pembagian Data Walk-Forward OOS:")
print(f" • Training Set   : {len(train_df)} candle ({train_df.index[0]} s/d {train_df.index[-1]})")
print(f" • Out-Of-Sample  : {len(test_df)} candle ({test_df.index[0]} s/d {test_df.index[-1]})")

# Train Baseline Classifier (Model Buta Geometri / Eksisting Skripsi)
print("\n🏋️ Melatih Model 1: Baseline 65F (Buta Geometri, Target Statis $8.50)...")
clf_base = lgb.LGBMClassifier(n_estimators=120, max_depth=5, learning_rate=0.03, verbose=-1, random_state=42)
clf_base.fit(train_df[feats_baseline_65], train_df['label_std'])

# Train Geometry-Aware Classifier (Model dengan Sensor Garis Miring)
print("🏋️ Melatih Model 2: Geometry-Aware Brain (Memiliki Sensor Saluran & Headroom)...")
clf_geom = lgb.LGBMClassifier(n_estimators=120, max_depth=5, learning_rate=0.03, verbose=-1, random_state=42)
clf_geom.fit(train_df[feats_dynamic_pro], train_df['label_std'])

# Train Target Regressor (Otak Prediksi TP Fleksibel)
print("🏋️ Melatih Model 3: Adaptive Target Regressor (Otak Prediksi Target Fleksibel)...")
reg_tp_buy = lgb.LGBMRegressor(n_estimators=100, max_depth=4, learning_rate=0.03, verbose=-1, random_state=42)
reg_tp_buy.fit(train_df[feats_dynamic_pro], train_df['mfe_buy'])

# 6. Simulasi Forward Testing Out-Of-Sample
print("\n" + "="*75)
print("🏁 MENJALANKAN SIMULASI OUT-OF-SAMPLE (4 STRATEGI KOMPARASI)")
print("="*75)

# Prediksi Probabilitas
probs_base = clf_base.predict_proba(test_df[feats_baseline_65])
probs_geom = clf_geom.predict_proba(test_df[feats_dynamic_pro])
preds_tp_dyn = reg_tp_buy.predict(test_df[feats_dynamic_pro])

test_closes = test_df['close'].values
test_highs  = test_df['high'].values
test_lows   = test_df['low'].values
test_headroom_buy = test_df['Dynamic_Headroom_Buy'].values
test_is_desc = test_df['Is_Descending_Channel'].values
test_n = len(test_df)

def run_simulation(strategy_name, get_signal_and_target_fn):
    pnl = 0.0
    wins = 0; losses = 0
    trade_pnls = []
    regime_stats = {"slanted_desc": {"wins": 0, "losses": 0, "pnl": 0.0},
                    "horizontal":   {"wins": 0, "losses": 0, "pnl": 0.0},
                    "other":        {"wins": 0, "losses": 0, "pnl": 0.0}}
    
    i = 0
    while i < test_n - horizon_bars:
        sig, tp, sl = get_signal_and_target_fn(i)
        if sig == "BUY":
            entry = test_closes[i]
            exit_pnl = 0.0
            is_win = False
            is_desc = test_is_desc[i] == 1
            reg_key = "slanted_desc" if is_desc else "horizontal"
            
            # Forward candle
            hit = False
            for k in range(1, horizon_bars + 1):
                h = test_highs[i+k]; l = test_lows[i+k]
                if h >= entry + tp:
                    exit_pnl = tp * 1.0 # 0.01 lot
                    is_win = True
                    hit = True
                    i += k # maju ke bar close
                    break
                elif l <= entry - sl:
                    exit_pnl = -sl * 1.0
                    is_win = False
                    hit = True
                    i += k
                    break
            if not hit:
                # Timeout horizon
                last_c = test_closes[i+horizon_bars]
                diff = last_c - entry
                exit_pnl = diff * 1.0
                is_win = exit_pnl > 0
                i += horizon_bars
                
            pnl += exit_pnl
            trade_pnls.append(exit_pnl)
            if is_win: wins += 1; regime_stats[reg_key]["wins"] += 1
            else: losses += 1; regime_stats[reg_key]["losses"] += 1
            regime_stats[reg_key]["pnl"] += exit_pnl
        else:
            i += 1
            
    total_t = wins + losses
    wr = (wins / total_t * 100) if total_t > 0 else 0
    gross_win = sum([x for x in trade_pnls if x > 0])
    gross_loss = abs(sum([x for x in trade_pnls if x < 0]))
    pf = (gross_win / gross_loss) if gross_loss > 0 else 99.0
    
    # Drawdown
    equity_curve = np.cumsum([0] + trade_pnls)
    peak = np.maximum.accumulate(equity_curve)
    dd = peak - equity_curve
    max_dd = np.max(dd) if len(dd) > 0 else 0
    
    print(f"\n📊 [{strategy_name}]")
    print(f" • Total Trade : {total_t} posisi | Win: {wins} | Loss: {losses} | Win Rate: {wr:.1f}%")
    print(f" • Net Profit  : ${pnl:+.2f} USD | Profit Factor: {pf:.2f} | Max Drawdown: ${max_dd:.2f}")
    if total_t > 0:
        desc_t = regime_stats['slanted_desc']['wins'] + regime_stats['slanted_desc']['losses']
        desc_wr = (regime_stats['slanted_desc']['wins'] / desc_t * 100) if desc_t > 0 else 0
        print(f"   👉 Pada Momen KANAL MIRING MENUKIK: {desc_t} Trade | WR: {desc_wr:.1f}% | PnL: ${regime_stats['slanted_desc']['pnl']:+.2f}")
    return {"name": strategy_name, "trades": total_t, "wr": wr, "pnl": pnl, "pf": pf, "dd": max_dd, "regime": regime_stats}

# Strategi 1: Baseline 65F Eksisting (Target Statis TP $8.50 / SL $6.50, Buta Geometri)
def strat_1_baseline(idx):
    p_buy = probs_base[idx][1]
    if p_buy >= 0.58:
        return "BUY", 8.50, 6.50
    return "STANDBY", 0, 0

# Strategi 2: Geometry-Aware Brain (Model Punya Sensor Headroom, Menolak Buy Jika Ruang < $6.0)
def strat_2_headroom_gate(idx):
    p_buy = probs_geom[idx][1]
    headroom = test_headroom_buy[idx]
    # Otak model menolak jika probabilitas kurang atau ruang ke atap miring tercekik (< $6.0)
    if p_buy >= 0.58 and headroom >= 6.0:
        return "BUY", 8.50, 6.50
    return "STANDBY", 0, 0

# Strategi 3: Adaptive Dynamic TP Murni (TP Mengikuti Prediksi Regresi Otak Model)
def strat_3_adaptive_tp(idx):
    p_buy = probs_geom[idx][1]
    pred_tp = float(preds_tp_dyn[idx])
    # Batasi TP adaptif antara minimal $3.50 s/d maksimal $8.50
    adaptive_tp = float(np.clip(pred_tp * 0.75, 3.50, 8.50))
    if p_buy >= 0.58:
        return "BUY", adaptive_tp, 6.50
    return "STANDBY", 0, 0

# Strategi 4: Pro Geometry-Synergy (TP Adaptif + SL Adaptif Mengikuti Lebar Kanal, RRR Terkunci)
def strat_4_pro_geometry(idx):
    p_buy = probs_geom[idx][1]
    headroom = test_headroom_buy[idx]
    is_desc = test_is_desc[idx] == 1
    
    # Di kanal miring turun, jangan BUY kecuali headroom sangat longgar
    if is_desc and headroom < 7.0:
        return "STANDBY", 0, 0
        
    if p_buy >= 0.58:
        adaptive_tp = float(np.clip(headroom * 0.80, 5.0, 8.50))
        adaptive_sl = float(np.clip(adaptive_tp * 0.75, 4.0, 6.50)) # Pertahankan RRR >= 1:1.33!
        return "BUY", adaptive_tp, adaptive_sl
    return "STANDBY", 0, 0

res1 = run_simulation("STRATEGI 1: BASELINE EKSISTING 65F (TP Statis $8.50 - Buta Atap Miring)", strat_1_baseline)
res2 = run_simulation("STRATEGI 2: GEOMETRY BRAIN (Pencegah Buy Saat Headroom Tercekik)", strat_2_headroom_gate)
res3 = run_simulation("STRATEGI 3: DYNAMIC TP FLEKSIBEL (Target TP Diprediksi Otak Regresi)", strat_3_adaptive_tp)
res4 = run_simulation("STRATEGI 4: PRO GEOMETRY-SYNERGY (TP Fleksibel + SL Proporsional RRR >= 1.3)", strat_4_pro_geometry)

print("\n" + "="*75)
print("🏆 KESIMPULAN RISET & KOMPARASI ILMIAH:")
print("="*75)
for r in [res1, res2, res3, res4]:
    print(f" • {r['name']:<70} | WR: {r['wr']:>5.1f}% | Net PnL: ${r['pnl']:>+7.2f} | PF: {r['pf']:>4.2f} | Max DD: ${r['dd']:>5.2f}")
print("="*75)
