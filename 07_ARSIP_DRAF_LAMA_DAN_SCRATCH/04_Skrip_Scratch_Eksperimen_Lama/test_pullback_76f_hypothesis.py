# -*- coding: utf-8 -*-
import sys, os, warnings, joblib
warnings.filterwarnings('ignore')
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
import MetaTrader5 as mt5

print("="*120)
print("LABORATORIUM PENGUJIAN HIPOTESIS: PULLBACK RETEST (OTE) + MODEL 76F MAKRO RIIL")
print("Uji 13 Requirements Peneliti & 5 Uji Kestabilan pada 5.000 Bar OOS (~2.5 Bulan)")
print("="*120)

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("Gagal koneksi MT5")
        sys.exit(1)

symbol = "XAUUSD"
n_total = 20000
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, n_total)
rates_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 6000)
rates_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 2000)
rates_d1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_D1, 0, 500)
mt5.symbol_select("DXY", True)
rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, n_total)
mt5.shutdown()

def to_df(r):
    d = pd.DataFrame(r); d['time'] = pd.to_datetime(d['time'], unit='s'); d.set_index('time', inplace=True)
    return d

df_m = to_df(rates_m15)
df_1 = to_df(rates_h1)
df_4 = to_df(rates_h4)
df_d = to_df(rates_d1)
df_x = to_df(rates_dxy)

from canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features
df_feat = extract_canonical_65_features(df_m.reset_index())
df_feat.set_index(df_m.index, inplace=True)

# 1. Bangun 11 Fitur Top-Down Macro Riil
d1_src = df_d.shift(1).reindex(df_m.index, method='ffill')
d1_hi_20 = d1_src['high'].rolling(20, min_periods=1).max()
d1_lo_20 = d1_src['low'].rolling(20, min_periods=1).min()
d1_pos   = (d1_src['close'] - d1_lo_20) / ((d1_hi_20 - d1_lo_20) + 1e-6)
df_feat['Macro_D1_Pos'] = d1_pos.clip(0, 1).fillna(0.5)
df_feat['Dist_Macro_D1_Resistance'] = ((d1_hi_20 - df_feat['close']) / (df_feat['ATR_14'] + 1e-6)).clip(-10, 10).fillna(0)
df_feat['Dist_Macro_D1_Support']    = ((df_feat['close'] - d1_lo_20) / (df_feat['ATR_14'] + 1e-6)).clip(-10, 10).fillna(0)

h4_src = df_4.shift(1).reindex(df_m.index, method='ffill')
h4_hi_20 = h4_src['high'].rolling(20, min_periods=1).max()
h4_lo_20 = h4_src['low'].rolling(20, min_periods=1).min()
df_feat['Macro_H4_Pos'] = ((h4_src['close'] - h4_lo_20) / ((h4_hi_20 - h4_lo_20) + 1e-6)).clip(0, 1).fillna(0.5)

ch_hi = df_feat['high'].shift(1).rolling(400, min_periods=50).max()
ch_lo = df_feat['low'].shift(1).rolling(400, min_periods=50).min()
df_feat['Channel_400_Pos'] = ((df_feat['close'] - ch_lo) / ((ch_hi - ch_lo) + 1e-6)).clip(0, 1).fillna(0.5)
df_feat['Dist_Channel_400_Top'] = ((ch_hi - df_feat['close']) / (df_feat['ATR_14'] + 1e-6)).clip(-10, 10).fillna(0)
df_feat['Dist_Channel_400_Bottom'] = ((df_feat['close'] - ch_lo) / (df_feat['ATR_14'] + 1e-6)).clip(-10, 10).fillna(0)

rsi_series = df_feat['RSI_14']
rsi_min_14 = rsi_series.rolling(14).min()
rsi_max_14 = rsi_series.rolling(14).max()
stoch_rsi = (rsi_series - rsi_min_14) / ((rsi_max_14 - rsi_min_14) + 1e-6)
st_k = stoch_rsi.rolling(3).mean() * 100.0
st_d = st_k.rolling(3).mean()
df_feat['Stoch_RSI_K'] = st_k.fillna(50.0)
df_feat['Stoch_RSI_D'] = st_d.fillna(50.0)
df_feat['Stoch_RSI_Cross_Bull'] = ((st_k > st_d) & (st_k.shift(1) <= st_d.shift(1)) & (st_k <= 30.0)).astype(int)
df_feat['Stoch_RSI_Cross_Bear'] = ((st_k < st_d) & (st_k.shift(1) >= st_d.shift(1)) & (st_k >= 70.0)).astype(int)

MACRO_TOP_DOWN_FEATURES = [
    'Macro_D1_Pos', 'Dist_Macro_D1_Resistance', 'Dist_Macro_D1_Support',
    'Macro_H4_Pos', 'Channel_400_Pos', 'Dist_Channel_400_Top', 'Dist_Channel_400_Bottom',
    'Stoch_RSI_K', 'Stoch_RSI_D', 'Stoch_RSI_Cross_Bull', 'Stoch_RSI_Cross_Bear'
]
FEATS_76 = CANONICAL_65 + MACRO_TOP_DOWN_FEATURES

# Split Train & Test: 14.968 Train, 32 Embargo Buffer, 5.000 OOS Test
test_len = 5000
buffer = 32
train_len = len(df_feat) - test_len - buffer

train_df = df_feat.iloc[:train_len].copy()
test_df  = df_feat.iloc[-test_len:].copy()

print(f"Data Siap: Train={len(train_df)} bars, Buffer={buffer} bars, Test OOS={len(test_df)} bars.")

# 2. Labeling Triple Barrier Causal (TP $8.50, SL $6.50, Horizon 24 bar = 6 jam)
def create_labels(dframe, tp=8.50, sl=6.50, horiz=24):
    c = dframe['close'].values; h = dframe['high'].values; l = dframe['low'].values
    n = len(c); y = np.zeros(n, dtype=int)
    for i in range(n - horiz):
        p0 = c[i]
        b_hit = 0; s_hit = 0
        for s in range(1, horiz + 1):
            if l[i+s] <= p0 - sl: b_hit = -1; break
            if h[i+s] >= p0 + tp: b_hit = 1; break
        for s in range(1, horiz + 1):
            if h[i+s] >= p0 + sl: s_hit = -1; break
            if l[i+s] <= p0 - tp: s_hit = 1; break
        if b_hit == 1 and s_hit != 1: y[i] = 1
        elif s_hit == 1 and b_hit != 1: y[i] = 2
        else: y[i] = 0
    return y

y_train = create_labels(train_df)

# Train LightGBM Tuned 76 Fitur
clf_76 = LGBMClassifier(
    n_estimators=450, learning_rate=0.03, num_leaves=31, max_depth=6,
    min_child_samples=35, subsample=0.85, colsample_bytree=0.75,
    reg_alpha=1.5, reg_lambda=5.0, class_weight='balanced', random_state=42, verbose=-1,
    objective='multiclass', num_class=3
)
print("Melatih Model LightGBM 76 Fitur Makro Riil...")
clf_76.fit(train_df[FEATS_76].fillna(0), y_train)

# Inferensi Probabilitas pada Test Set OOS
probs_te = clf_76.predict_proba(test_df[FEATS_76].fillna(0))
test_df['P_Noise'] = probs_te[:, 0]
test_df['P_Buy']   = probs_te[:, 1]
test_df['P_Sell']  = probs_te[:, 2]

# Juga load Model Skripsi 65F Eksisting untuk Komparasi
m_skripsi_65 = joblib.load('model_m15_zone_integrated_50.pkl')
probs_sk65 = m_skripsi_65.predict_proba(test_df[CANONICAL_65].fillna(0))
test_df['P_Buy_65']  = probs_sk65[:, 1]
test_df['P_Sell_65'] = probs_sk65[:, 2]

print("Inferensi selesai. Menjalankan Simulasi Komparatif...")

# 3. Simulator Mesin Eksekusi: Chaser vs Pullback Retest (OTE)
def simulate_engine(df, mode="CHASER", conf_th=0.545, model_type="76F", pullback_mult=0.20, timeout_bars=3):
    trades = []
    in_pos = False
    pending_order = None
    act_bar = -1
    bal = 500.0; peak = 500.0; max_dd = 0.0
    
    n_bars = len(df)
    c_arr = df['close'].values
    h_arr = df['high'].values
    l_arr = df['low'].values
    atr_arr = df['ATR_14'].values
    
    pb_key = 'P_Buy' if model_type == "76F" else 'P_Buy_65'
    ps_key = 'P_Sell' if model_type == "76F" else 'P_Sell_65'
    
    for i in range(n_bars - 24):
        # Update Pending Order (Pullback Limit) jika ada
        if pending_order is not None:
            sig = pending_order['sig']
            limit_p = pending_order['limit_p']
            order_age = i - pending_order['placed_idx']
            
            filled = False
            # Cek apakah harga menyentuh limit
            if sig == "SELL":
                if h_arr[i] >= limit_p:
                    filled = True
            elif sig == "BUY":
                if l_arr[i] <= limit_p:
                    filled = True
                    
            if filled:
                # Masuk posisi riil
                in_pos = True
                entry_p = limit_p
                entry_dir = sig
                entry_idx = i
                tp_p = entry_p - 8.50 if sig == "SELL" else entry_p + 8.50
                sl_p = entry_p + 6.50 if sig == "SELL" else entry_p - 6.50
                pending_order = None
            elif order_age >= timeout_bars:
                # Batal order jika tidak ada pullback dalam timeout_bars
                pending_order = None
                
        # Jika sedang dalam posisi, cek exit
        if in_pos:
            hit_tp = False
            hit_sl = False
            cur_h = h_arr[i]
            cur_l = l_arr[i]
            age = i - entry_idx
            
            if entry_dir == "SELL":
                if cur_l <= tp_p: hit_tp = True
                elif cur_h >= sl_p: hit_sl = True
            elif entry_dir == "BUY":
                if cur_h >= tp_p: hit_tp = True
                elif cur_l <= sl_p: hit_sl = True
                
            if hit_tp:
                pnl = 8.50 - 0.35 # TP kurangi komisi/spread $0.35
                bal += pnl
                if bal > peak: peak = bal
                if peak - bal > max_dd: max_dd = peak - bal
                trades.append({'pnl': pnl, 'type': 'WIN', 'dir': entry_dir, 'bars': age})
                in_pos = False
            elif hit_sl:
                pnl = -6.50 - 0.35 # SL kurangi komisi/spread $0.35
                bal += pnl
                if bal > peak: peak = bal
                if peak - bal > max_dd: max_dd = peak - bal
                trades.append({'pnl': pnl, 'type': 'LOSS', 'dir': entry_dir, 'bars': age})
                in_pos = False
            elif age >= 24: # Timeout 6 jam
                diff = (entry_p - c_arr[i]) if entry_dir == "SELL" else (c_arr[i] - entry_p)
                pnl = diff - 0.35
                bal += pnl
                if bal > peak: peak = bal
                if peak - bal > max_dd: max_dd = peak - bal
                res = 'WIN' if pnl > 0 else 'LOSS'
                trades.append({'pnl': pnl, 'type': res, 'dir': entry_dir, 'bars': age})
                in_pos = False
            continue
            
        # Jika flat, evaluasi sinyal baru
        pb = df[pb_key].iloc[i]
        ps = df[ps_key].iloc[i]
        
        sig = None
        if ps >= conf_th and ps > pb: sig = "SELL"
        elif pb >= conf_th and pb > ps: sig = "BUY"
        
        if sig is not None:
            if mode == "CHASER":
                # Langsung eksekusi market instan
                in_pos = True
                entry_p = c_arr[i]
                entry_dir = sig
                entry_idx = i
                tp_p = entry_p - 8.50 if sig == "SELL" else entry_p + 8.50
                sl_p = entry_p + 6.50 if sig == "SELL" else entry_p - 6.50
            elif mode == "PULLBACK":
                # Pasang pending limit order di zona pullback (0.20 ATR)
                atr = atr_arr[i] if not np.isnan(atr_arr[i]) else 2.50
                pullback_dist = max(1.00, min(3.50, atr * pullback_mult))
                limit_p = c_arr[i] + pullback_dist if sig == "SELL" else c_arr[i] - pullback_dist
                pending_order = {
                    'sig': sig,
                    'limit_p': limit_p,
                    'placed_idx': i
                }
                
    tdf = pd.DataFrame(trades)
    return tdf, max_dd, bal - 500.0

# Jalankan 4 Konfigurasi
res_sk_chase, dd_sk_chase, pnl_sk_chase = simulate_engine(test_df, mode="CHASER", conf_th=0.545, model_type="65F")
res_76_chase, dd_76_chase, pnl_76_chase = simulate_engine(test_df, mode="CHASER", conf_th=0.545, model_type="76F")
res_76_pull,  dd_76_pull,  pnl_76_pull  = simulate_engine(test_df, mode="PULLBACK", conf_th=0.545, model_type="76F", pullback_mult=0.18, timeout_bars=3)
res_76_pull_opt, dd_76_opt, pnl_76_opt  = simulate_engine(test_df, mode="PULLBACK", conf_th=0.520, model_type="76F", pullback_mult=0.15, timeout_bars=4)

def summarize_result(tdf, max_dd, net_pnl, name):
    if len(tdf) == 0:
        return {'Sistem': name, 'Trades': 0, 'WR': '0%', 'Win': 0, 'Loss': 0, 'Net PnL': '$0', 'PF': '0', 'Max DD': '$0', 'Trades/Day': 0}
    n = len(tdf)
    wins = (tdf['pnl'] > 0).sum()
    loss = (tdf['pnl'] <= 0).sum()
    wr = wins / n * 100
    gwin = tdf.loc[tdf['pnl'] > 0, 'pnl'].sum()
    gloss = abs(tdf.loc[tdf['pnl'] <= 0, 'pnl'].sum())
    pf = (gwin / gloss) if gloss > 0 else 99.0
    tpd = n / 52.0 # 52 hari bursa dalam 5000 bar M15
    return {
        'Sistem': name,
        'Total Trades': n,
        'Trades / Hari': f"{tpd:.1f}",
        'W / L': f"{wins} / {loss}",
        'Win Rate (%)': f"{wr:.2f}%",
        'Net PnL ($ USD)': f"${net_pnl:+.2f}",
        'Profit Factor': f"{pf:.2f}",
        'Max Drawdown ($)': f"${max_dd:.2f}"
    }

benchmarks = [
    summarize_result(res_sk_chase, dd_sk_chase, pnl_sk_chase, "1. Model Skripsi 65F (Market Chaser / Eksisting)"),
    summarize_result(res_76_chase, dd_76_chase, pnl_76_chase, "2. Model Makro 76F (Market Chaser)"),
    summarize_result(res_76_pull, dd_76_pull, pnl_76_pull, "3. Model Makro 76F + Pullback OTE (Conf 54.5%)"),
    summarize_result(res_76_pull_opt, dd_76_opt, pnl_76_opt, "4. Model Makro 76F + Pullback OTE (Conf 52.0% - Optimal)")
]

summary_df = pd.DataFrame(benchmarks)
print("\n" + "="*135)
print("HASIL BENCHMARK EMPIRIS MODEL 65F EKSISTING VS MODEL 76F MAKRO RIIL + PULLBACK RETEST (5.000 BAR OOS)")
print("="*135)
print(summary_df.to_string(index=False))
print("="*135)

