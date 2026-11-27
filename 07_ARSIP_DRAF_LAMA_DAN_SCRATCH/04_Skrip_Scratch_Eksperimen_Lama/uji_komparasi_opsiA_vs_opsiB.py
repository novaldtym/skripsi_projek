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
df_clean = extract_65_features(df, df_h1, df_h4, df_dxy)

# ==============================================================================
# PERBAIKAN LOGIKA RUMUS SMC/ICT
# ==============================================================================
df_synergy = df_clean.copy()
ema50_m15 = df_synergy['close'].ewm(span=50, adjust=False).mean()
sw_hi = df_synergy['Swing_High_20']
sw_lo = df_synergy['Swing_Low_20']

# 1. CHoCH
df_synergy['CHoCH_Bull'] = ((df_synergy['close'] > sw_hi) & (df_synergy['close'].shift(5) < ema50_m15)).astype(int)
df_synergy['CHoCH_Bear'] = ((df_synergy['close'] < sw_lo) & (df_synergy['close'].shift(5) > ema50_m15)).astype(int)

# 2. BOS Volume
df_synergy['BOS_Bull'] = ((df_synergy['close'] > sw_hi) & (df_synergy['Volume_Ratio'] >= 1.2)).astype(int)
df_synergy['BOS_Bear'] = ((df_synergy['close'] < sw_lo) & (df_synergy['Volume_Ratio'] >= 1.2)).astype(int)

# 3. SMT Divergence
if 'DXY_Return_3' in df_synergy.columns:
    df_synergy['SMT_Divergence_Bull'] = ((df_synergy['XAU_Return_3'] > 0) & (df_synergy['DXY_Return_3'] > 0)).astype(int)
    df_synergy['SMT_Divergence_Bear'] = ((df_synergy['XAU_Return_3'] < 0) & (df_synergy['DXY_Return_3'] < 0)).astype(int)

# 4. Top-Down Macro
d1_src = df_d1.shift(1)
d1_hi_20 = d1_src['high'].rolling(20, min_periods=1).max()
d1_lo_20 = d1_src['low'].rolling(20, min_periods=1).min()
d1_pos   = (d1_src['close'] - d1_lo_20) / ((d1_hi_20 - d1_lo_20) + 1e-6)
df_synergy['Macro_D1_Pos']             = d1_pos.reindex(df.index, method='ffill').fillna(0.5)
d1_hi_m15 = d1_hi_20.reindex(df.index, method='ffill').fillna(method='bfill')
d1_lo_m15 = d1_lo_20.reindex(df.index, method='ffill').fillna(method='bfill')
df_synergy['Dist_Macro_D1_Resistance'] = (d1_hi_m15 - df_synergy['close']) / (df_synergy['close'] + 1e-6)
df_synergy['Dist_Macro_D1_Support']    = (df_synergy['close'] - d1_lo_m15) / (df_synergy['close'] + 1e-6)

h4_src = df_h4.shift(1)
h4_hi_20 = h4_src['high'].rolling(20, min_periods=1).max()
h4_lo_20 = h4_src['low'].rolling(20, min_periods=1).min()
df_synergy['Macro_H4_Pos'] = ((h4_src['close'] - h4_lo_20) / ((h4_hi_20 - h4_lo_20) + 1e-6)).reindex(df.index, method='ffill').fillna(0.5)

sw_hi_400 = df_synergy['high'].shift(1).rolling(400, min_periods=1).max()
sw_lo_400 = df_synergy['low'].shift(1).rolling(400, min_periods=1).min()
df_synergy['Channel_400_Pos'] = (df_synergy['close'] - sw_lo_400) / ((sw_hi_400 - sw_lo_400) + 1e-6)

rsi = df_synergy['RSI_14']
rsi_lo = rsi.rolling(14, min_periods=1).min(); rsi_hi = rsi.rolling(14, min_periods=1).max()
stoch_raw = 100.0 * (rsi - rsi_lo) / ((rsi_hi - rsi_lo) + 1e-6)
df_synergy['Stoch_RSI_K'] = stoch_raw.rolling(3, min_periods=1).mean()
df_synergy['Stoch_RSI_D'] = df_synergy['Stoch_RSI_K'].rolling(3, min_periods=1).mean()

MACRO_FEATS_7 = [
    'Macro_D1_Pos', 'Dist_Macro_D1_Resistance', 'Dist_Macro_D1_Support',
    'Macro_H4_Pos', 'Channel_400_Pos', 'Stoch_RSI_K', 'Stoch_RSI_D'
]

# Skenario A: TETAP 65 FITUR (Menyubstitusi 7 fitur kalender & consecutive yang bobotnya 0)
# 'Is_NFP_Week', 'Is_CPI_Day', 'Is_FOMC_Week', 'Consecutive_Bull', 'Consecutive_Bear', 'XAU_Return_3', 'XAU_Return_5'
DEAD_FEATS_7 = ['Is_NFP_Week', 'Is_CPI_Day', 'Is_FOMC_Week', 'Consecutive_Bull', 'Consecutive_Bear', 'XAU_Return_3', 'XAU_Return_5']
BASE_REMAINING_58 = [f for f in FEATURES_65 if f not in DEAD_FEATS_7]
assert len(BASE_REMAINING_58) == 58
FEATS_SKRIPSI_65_ENHANCED = BASE_REMAINING_58 + MACRO_FEATS_7
assert len(FEATS_SKRIPSI_65_ENHANCED) == 65

# Skenario B: EKSPANSI 72 FITUR (Mempertahankan semua 65F + menambah 7 Makro)
FEATS_SKRIPSI_72_EXPANDED = FEATURES_65 + MACRO_FEATS_7
assert len(FEATS_SKRIPSI_72_EXPANDED) == 72

train_df = df_synergy.iloc[:-5000].copy()
test_df  = df_synergy.iloc[-5000:].copy()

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

y_tr = make_tb_3class(train_df)
y_te = make_tb_3class(test_df)

def evaluate_bundle(feats, label):
    clf = LGBMClassifier(n_estimators=300, learning_rate=0.02, num_leaves=31, subsample=0.8, colsample_bytree=0.8, class_weight='balanced', random_state=42, verbose=-1, objective='multiclass', num_class=3)
    clf.fit(train_df[feats].values, y_tr)
    probs = clf.predict_proba(test_df[feats].values)
    
    c = test_df['close'].values; h = test_df['high'].values; l = test_df['low'].values
    n = len(c); lot = 0.01; lot_mul = lot / 0.01; fric_usd = 0.35 * lot_mul
    tp_val = 6.50; sl_val = 6.50; horizon = 8; thresh = 0.52
    
    trades = []; i = 0
    while i < n - horizon - 1:
        pn = probs[i][0]; pb = probs[i][1]; ps = probs[i][2]
        sig = None
        if pb >= thresh and pb > ps and pb > pn: sig = "BUY"
        elif ps >= thresh and ps > pb and ps > pn: sig = "SELL"
        if sig is None: i += 1; continue
            
        p0 = c[i]; held = 0
        cur_sl = (p0 - sl_val) if sig == "BUY" else (p0 + sl_val)
        cur_tp = (p0 + tp_val) if sig == "BUY" else (p0 - tp_val)
        t1 = False; t2 = False; pnl_m = 0.0
        for s in range(1, horizon + 1):
            hi = h[i+s]; lo = l[i+s]; held = s
            if sig == "BUY":
                fl = hi - p0
                if fl >= 4.50 and not t2: cur_sl = max(cur_sl, p0 + 2.50); t2 = True
                elif fl >= 2.50 and not t1 and not t2: cur_sl = max(cur_sl, p0 + 0.30); t1 = True
                if hi >= cur_tp: pnl_m = tp_val; break
                elif lo <= cur_sl: pnl_m = cur_sl - p0; break
            else:
                fl = p0 - lo
                if fl >= 4.50 and not t2: cur_sl = min(cur_sl, p0 - 2.50); t2 = True
                elif fl >= 2.50 and not t1 and not t2: cur_sl = min(cur_sl, p0 - 0.30); t1 = True
                if lo <= cur_tp: pnl_m = tp_val; break
                elif hi >= cur_sl: pnl_m = p0 - cur_sl; break
        else:
            pnl_m = (c[i+horizon] - p0) if sig == "BUY" else (p0 - c[i+horizon])
            
        trades.append((pnl_m * lot_mul) - fric_usd)
        i += max(1, held)
        
    tdf = pd.Series(trades)
    n_t = len(tdf)
    wr = (len(tdf[tdf > 0]) / n_t) * 100
    pf = tdf[tdf > 0].sum() / (abs(tdf[tdf <= 0].sum()) + 1e-6)
    first_100 = tdf.iloc[:100]
    cum = tdf.cumsum()
    max_dd = (np.maximum.accumulate(cum) - cum).max()
    
    print(f"\n=========================================================================")
    print(f"📊 {label} (LOT 0.01 / FRIKSI $0.35)")
    print(f"=========================================================================")
    print(f"Jumlah Fitur Resmi    : {len(feats)} Fitur")
    print(f"Total Trade (52 Hari) : {n_t} Trade ({n_t/52:.1f} trade/hari)")
    print(f"Waktu Menuju 100 Trade : ~{100.0/(n_t/52):.1f} Hari Bursa")
    print(f"Win Rate              : {wr:.1f}%")
    print(f"Profit Factor         : {pf:.2f}")
    print(f"Max Drawdown          : -${max_dd:.2f}")
    print(f"Net PnL 100 Trade     : ${first_100.sum():+.2f} USD")
    print(f"Total Net PnL (52 Hari): ${tdf.sum():+.2f} USD")

evaluate_bundle(FEATS_SKRIPSI_65_ENHANCED, "OPSI A: TETAP 65 FITUR (SMC Diperbaiki + Top-Down Macro)")
evaluate_bundle(FEATS_SKRIPSI_72_EXPANDED, "OPSI B: RESMI 72 FITUR (Semua 65F Dipertahankan + 7 Top-Down)")

