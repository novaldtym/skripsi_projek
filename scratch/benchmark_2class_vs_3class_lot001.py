import sys, os, warnings, joblib
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
import MetaTrader5 as mt5

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.append(BASE_DIR)
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"

if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("Gagal MT5")
        sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
print("📥 Mengambil 20.000 M15, 6.000 H1, 2.000 H4, 500 D1...")
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 20000)
rates_h1 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 6000)
rates_h4 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 2000)
rates_d1 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_D1, 0, 500)
try: rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 20000)
except Exception: rates_dxy = None
mt5.shutdown()

df = pd.DataFrame(rates_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_h1 = pd.DataFrame(rates_h1); df_h1['time'] = pd.to_datetime(df_h1['time'], unit='s'); df_h1.set_index('time', inplace=True)
df_h4 = pd.DataFrame(rates_h4); df_h4['time'] = pd.to_datetime(df_h4['time'], unit='s'); df_h4.set_index('time', inplace=True)
df_d1 = pd.DataFrame(rates_d1); df_d1['time'] = pd.to_datetime(df_d1['time'], unit='s'); df_d1.set_index('time', inplace=True)
df_dxy = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_dxy is not None: df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65

print("⚙️ Ekstraksi 65 Fitur Kanonikal Causal...")
df_full = extract_65_features(df, df_h1, df_h4, df_dxy)

# Tambah Fitur Top-Down Macro D1 & H4 & Stoch RSI
d1_src = df_d1.shift(1)
d1_hi_20 = d1_src['high'].rolling(20, min_periods=1).max()
d1_lo_20 = d1_src['low'].rolling(20, min_periods=1).min()
d1_range = (d1_hi_20 - d1_lo_20) + 1e-6
d1_pos   = (d1_src['close'] - d1_lo_20) / d1_range
df_full['Macro_D1_Pos'] = d1_pos.reindex(df.index, method='ffill').fillna(0.5)
d1_hi_m15 = d1_hi_20.reindex(df.index, method='ffill').fillna(method='bfill')
d1_lo_m15 = d1_lo_20.reindex(df.index, method='ffill').fillna(method='bfill')
df_full['Dist_Macro_D1_Resistance'] = (d1_hi_m15 - df_full['close']) / (df_full['close'] + 1e-6)
df_full['Dist_Macro_D1_Support']    = (df_full['close'] - d1_lo_m15) / (df_full['close'] + 1e-6)

h4_src = df_h4.shift(1)
h4_hi_20 = h4_src['high'].rolling(20, min_periods=1).max()
h4_lo_20 = h4_src['low'].rolling(20, min_periods=1).min()
h4_range = (h4_hi_20 - h4_lo_20) + 1e-6
df_full['Macro_H4_Pos'] = ((h4_src['close'] - h4_lo_20) / h4_range).reindex(df.index, method='ffill').fillna(0.5)

sw_hi_400 = df_full['high'].shift(1).rolling(400, min_periods=1).max()
sw_lo_400 = df_full['low'].shift(1).rolling(400, min_periods=1).min()
df_full['Channel_400_Pos'] = (df_full['close'] - sw_lo_400) / ((sw_hi_400 - sw_lo_400) + 1e-6)

rsi = df_full['RSI_14']
rsi_lo = rsi.rolling(14, min_periods=1).min(); rsi_hi = rsi.rolling(14, min_periods=1).max()
stoch_raw = 100.0 * (rsi - rsi_lo) / ((rsi_hi - rsi_lo) + 1e-6)
st_k = stoch_raw.rolling(3, min_periods=1).mean()
st_d = st_k.rolling(3, min_periods=1).mean()
df_full['Stoch_RSI_K'] = st_k
df_full['Stoch_RSI_D'] = st_d

TOP_DOWN_FEATS = FEATURES_65 + [
    'Macro_D1_Pos', 'Dist_Macro_D1_Resistance', 'Dist_Macro_D1_Support',
    'Macro_H4_Pos', 'Channel_400_Pos', 'Stoch_RSI_K', 'Stoch_RSI_D'
]

train_df = df_full.iloc[:-5000].copy()
test_df  = df_full.iloc[-5000:].copy()

print(f"Dataset Train: {len(train_df):,} | Test OOS: {len(test_df):,} lilin M15.")

# ==============================================================================
# PEMBUATAN TARGET: 2-CLASS (BINER) vs 3-CLASS (TRIPLE BARRIER)
# ==============================================================================

# 1. Target Biner 2-Class: Horizon 5 Lilin (75 Menit) & Horizon 10 Lilin (2.5 Jam)
y_bin_5_tr  = (train_df['close'].shift(-5) > train_df['close']).astype(int).values
y_bin_5_te  = (test_df['close'].shift(-5) > test_df['close']).astype(int).values
y_bin_10_tr = (train_df['close'].shift(-10) > train_df['close']).astype(int).values
y_bin_10_te = (test_df['close'].shift(-10) > test_df['close']).astype(int).values

# 2. Target 3-Class Triple Barrier (Buy, Sell, Neutral)
def make_tb_3class(dframe, tp_v=6.50, sl_v=6.50, horizon=8):
    c = dframe['close'].values; h = dframe['high'].values; l = dframe['low'].values
    n = len(c); y = np.zeros(n, dtype=int)
    for i in range(n - horizon):
        p0 = c[i]; b_tp = p0 + tp_v; b_sl = p0 - sl_v; s_tp = p0 - tp_v; s_sl = p0 + sl_v
        b_hit = 0
        for s in range(1, horizon + 1):
            if h[i+s] >= b_tp: b_hit = 1; break
            elif l[i+s] <= b_sl: b_hit = -1; break
        s_hit = 0
        for s in range(1, horizon + 1):
            if l[i+s] <= s_tp: s_hit = 1; break
            elif h[i+s] >= s_sl: s_hit = -1; break
        if b_hit == 1 and s_hit != 1: y[i] = 1
        elif s_hit == 1 and b_hit != 1: y[i] = 2
        else: y[i] = 0
    return y

y_tb_tr = make_tb_3class(train_df, tp_v=6.50, sl_v=6.50, horizon=8)
y_tb_te = make_tb_3class(test_df, tp_v=6.50, sl_v=6.50, horizon=8)

# Latih Model Biner 2-Class
print("Melatih Model 2-Class Biner (65 Fitur & Top-Down)...")
m_bin_65 = LGBMClassifier(n_estimators=300, learning_rate=0.02, num_leaves=31, subsample=0.8, colsample_bytree=0.8, class_weight='balanced', random_state=42, verbose=-1)
m_bin_65.fit(train_df[FEATURES_65].values, y_bin_5_tr)

m_bin_macro = LGBMClassifier(n_estimators=300, learning_rate=0.02, num_leaves=31, subsample=0.8, colsample_bytree=0.8, class_weight='balanced', random_state=42, verbose=-1)
m_bin_macro.fit(train_df[TOP_DOWN_FEATS].values, y_bin_10_tr)

# Latih Model 3-Class Triple Barrier
print("Melatih Model 3-Class Triple Barrier (65 Fitur & Top-Down)...")
m_tb_65 = LGBMClassifier(n_estimators=300, learning_rate=0.02, num_leaves=31, subsample=0.8, colsample_bytree=0.8, class_weight='balanced', random_state=42, verbose=-1, objective='multiclass', num_class=3)
m_tb_65.fit(train_df[FEATURES_65].values, y_tb_tr)

m_tb_macro = LGBMClassifier(n_estimators=300, learning_rate=0.02, num_leaves=31, subsample=0.8, colsample_bytree=0.8, class_weight='balanced', random_state=42, verbose=-1, objective='multiclass', num_class=3)
m_tb_macro.fit(train_df[TOP_DOWN_FEATS].values, y_tb_tr)

# Prediksi Probabilitas
p_bin_65 = m_bin_65.predict_proba(test_df[FEATURES_65].values)
p_bin_macro = m_bin_macro.predict_proba(test_df[TOP_DOWN_FEATS].values)
p_tb_65 = m_tb_65.predict_proba(test_df[FEATURES_65].values)
p_tb_macro = m_tb_macro.predict_proba(test_df[TOP_DOWN_FEATS].values)

# Evaluasi Simulator Baku: WAJIB LOT 0.01 ($0.10/pip), FRIKSI $0.35/trade
c = test_df['close'].values; h = test_df['high'].values; l = test_df['low'].values
n = len(c)

def evaluate_sim(probs, is_3class=False, threshold=0.55, tp_v=6.50, sl_v=6.50, horizon=8, lot=0.01, friction=0.35, use_trailing=True):
    trades = []; i = 0
    lot_mul = lot / 0.01
    fric_usd = friction * lot_mul
    
    while i < n - horizon - 1:
        sig = None
        if not is_3class:
            # 2-Class: probs[:, 1] adalah P(BUY), probs[:, 0] adalah P(SELL)
            pu = probs[i][1]; pd_ = probs[i][0]
            if pu >= threshold and pu > pd_: sig = "BUY"
            elif pd_ >= threshold and pd_ > pu: sig = "SELL"
        else:
            # 3-Class: 0: Noise, 1: Buy, 2: Sell
            pn = probs[i][0]; pb = probs[i][1]; ps = probs[i][2]
            if pb >= threshold and pb > ps and pb > pn: sig = "BUY"
            elif ps >= threshold and ps > pb and ps > pn: sig = "SELL"
            
        if sig is None:
            i += 1
            continue
            
        p0 = c[i]; hit = None; held = 0
        cur_sl = (p0 - sl_v) if sig == "BUY" else (p0 + sl_v)
        cur_tp = (p0 + tp_v) if sig == "BUY" else (p0 - tp_v)
        t1 = False; t2 = False; pnl_m = 0.0
        
        for s in range(1, horizon + 1):
            hi = h[i+s]; lo = l[i+s]; held = s
            if sig == "BUY":
                fl = hi - p0
                if use_trailing:
                    if fl >= 4.50 and not t2: cur_sl = max(cur_sl, p0 + 2.50); t2 = True
                    elif fl >= 2.50 and not t1 and not t2: cur_sl = max(cur_sl, p0 + 0.30); t1 = True
                if hi >= cur_tp: pnl_m = tp_v; hit = "TP"; break
                elif lo <= cur_sl: pnl_m = cur_sl - p0; hit = "SL"; break
            else:
                fl = p0 - lo
                if use_trailing:
                    if fl >= 4.50 and not t2: cur_sl = min(cur_sl, p0 - 2.50); t2 = True
                    elif fl >= 2.50 and not t1 and not t2: cur_sl = min(cur_sl, p0 - 0.30); t1 = True
                if lo <= cur_tp: pnl_m = tp_v; hit = "TP"; break
                elif hi >= cur_sl: pnl_m = p0 - cur_sl; hit = "SL"; break
        else:
            pnl_m = (c[i+horizon] - p0) if sig == "BUY" else (p0 - c[i+horizon])
            
        pnl_usd = (pnl_m * lot_mul) - fric_usd
        trades.append(pnl_usd)
        i += max(1, held)
        
    tdf = pd.Series(trades)
    n_t = len(tdf)
    if n_t == 0: return None
    wins = len(tdf[tdf > 0])
    wr = (wins / n_t) * 100.0
    tot_pnl = tdf.sum()
    gw = tdf[tdf > 0].sum(); gl = abs(tdf[tdf <= 0].sum())
    pf = gw / (gl + 1e-6)
    trades_per_day = n_t / 52.0
    days_to_100 = 100.0 / trades_per_day
    
    first_100 = tdf.iloc[:100]
    pnl_100 = first_100.sum() if len(first_100) >= 100 else (tot_pnl / n_t) * 100
    wr_100 = (len(first_100[first_100 > 0]) / len(first_100)) * 100.0 if len(first_100) >= 100 else wr
    
    cum = tdf.cumsum()
    max_dd = (np.maximum.accumulate(cum) - cum).max()
    
    return {
        "trades": n_t, "trades_per_day": trades_per_day, "days_to_100": days_to_100,
        "wr": wr, "tot_pnl": tot_pnl, "pf": pf, "max_dd": max_dd,
        "pnl_100": pnl_100, "wr_100": wr_100
    }

benchmarks = [
    # (probs, is_3class, thresh, tp, sl, hor, name)
    # --- GRUP 1: 2-CLASS BINER ---
    (p_bin_65, False, 0.55, 6.50, 6.50, 5, "2-Class 65F | Thresh 55% | TP $6.50/SL $6.50"),
    (p_bin_65, False, 0.58, 6.50, 6.50, 5, "2-Class 65F | Thresh 58% | TP $6.50/SL $6.50"),
    (p_bin_65, False, 0.60, 6.50, 6.50, 5, "2-Class 65F | Thresh 60% | TP $6.50/SL $6.50"),
    (p_bin_macro, False, 0.55, 6.50, 6.50, 8, "2-Class Macro 72F | Thresh 55% | TP $6.50/SL $6.50"),
    (p_bin_macro, False, 0.58, 6.50, 6.50, 8, "2-Class Macro 72F | Thresh 58% | TP $6.50/SL $6.50"),
    (p_bin_macro, False, 0.60, 6.50, 6.50, 8, "2-Class Macro 72F | Thresh 60% | TP $6.50/SL $6.50"),
    (p_bin_macro, False, 0.62, 8.50, 6.50, 10, "2-Class Macro 72F | Thresh 62% | TP $8.50/SL $6.50"),

    # --- GRUP 2: 3-CLASS TRIPLE BARRIER ---
    (p_tb_65, True, 0.40, 6.50, 6.50, 8, "3-Class 65F | Thresh 40% | TP $6.50/SL $6.50"),
    (p_tb_65, True, 0.45, 6.50, 6.50, 8, "3-Class 65F | Thresh 45% | TP $6.50/SL $6.50"),
    (p_tb_macro, True, 0.45, 6.50, 6.50, 8, "3-Class Macro 72F | Thresh 45% | TP $6.50/SL $6.50"),
    (p_tb_macro, True, 0.50, 6.50, 6.50, 8, "3-Class Macro 72F | Thresh 50% | TP $6.50/SL $6.50"),
    (p_tb_macro, True, 0.52, 6.50, 6.50, 8, "3-Class Macro 72F | Thresh 52% | TP $6.50/SL $6.50"),
    (p_tb_macro, True, 0.54, 6.50, 6.50, 8, "3-Class Macro 72F | Thresh 54% | TP $6.50/SL $6.50"),
    (p_tb_macro, True, 0.55, 8.50, 6.50, 10, "3-Class Macro 72F | Thresh 55% | TP $8.50/SL $6.50"),
]

print("\n" + "="*125)
print("BENCHMARK HEAD-TO-HEAD: 2-CLASS BINER vs 3-CLASS TRIPLE BARRIER (MURNI LOT 0.01 / FRIKSI $0.35)")
print("="*125)
print(f"{'Model & Konfigurasi':<45} | {'Trd/Hr':<7} | {'Hari 100':<9} | {'WR (%)':<7} | {'PF':<6} | {'Max DD':<8} | {'PnL 100 Trd':<12} | {'Net PnL (52 Hr)':<15}")
print("-" * 125)

for pr, is3, th, tp, sl, hr, name in benchmarks:
    res = evaluate_sim(pr, is_3class=is3, threshold=th, tp_v=tp, sl_v=sl, horizon=hr, lot=0.01)
    if res:
        print(f"{name:<45} | {res['trades_per_day']:<7.1f} | ~{res['days_to_100']:<7.1f}h | {res['wr']:<7.1f} | {res['pf']:<6.2f} | -${res['max_dd']:<6.2f} | ${res['pnl_100']:<10.2f} | ${res['tot_pnl']:+.2f} USD")

