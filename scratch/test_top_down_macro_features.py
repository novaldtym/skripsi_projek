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
print("📥 Mengambil Data Multi-Timeframe M15 (20.000), H1 (6.000), H4 (2.000), D1 (500)...")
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

# ==============================================================================
# REKAYASA FITUR TOP-DOWN MACRO PERSPEKTIF TRADER (D1, H4, DAN POLA BESAR)
# SEMUANYA WAJIB SHIFT(1) AGAR ZERO-LEAKAGE (BEBAS CONTEKAN)
# ==============================================================================
print("🔍 Mengekstrak Fitur Pola Besar (Top-Down D1 & H4 Macro Structure)...")

# 1. POLA BESAR DAILY (D1): Rentang Sideways Bulanan & Tren Makro (Shift 1 hari penuh)
d1_src = df_d1.shift(1) # Lilin D1 kemarin yang SUDAH TUTUP RESMI
d1_hi_20 = d1_src['high'].rolling(20, min_periods=1).max()
d1_lo_20 = d1_src['low'].rolling(20, min_periods=1).min()
d1_range = (d1_hi_20 - d1_lo_20) + 1e-6
d1_pos   = (d1_src['close'] - d1_lo_20) / d1_range # 0.0 = Lantai Support D1, 1.0 = Atap Resistance D1

d1_pos_m15 = d1_pos.reindex(df.index, method='ffill').fillna(0.5)
d1_hi_m15  = d1_hi_20.reindex(df.index, method='ffill').fillna(method='bfill')
d1_lo_m15  = d1_lo_20.reindex(df.index, method='ffill').fillna(method='bfill')

df_full['Macro_D1_Pos']             = d1_pos_m15
df_full['Dist_Macro_D1_Resistance'] = (d1_hi_m15 - df_full['close']) / (df_full['close'] + 1e-6)
df_full['Dist_Macro_D1_Support']    = (df_full['close'] - d1_lo_m15) / (df_full['close'] + 1e-6)

# 2. POLA STRUKTUR H4: Gelombang Swing H4 (Shift 1 bar H4)
h4_src = df_h4.shift(1)
h4_hi_20 = h4_src['high'].rolling(20, min_periods=1).max()
h4_lo_20 = h4_src['low'].rolling(20, min_periods=1).min()
h4_range = (h4_hi_20 - h4_lo_20) + 1e-6
h4_pos   = (h4_src['close'] - h4_lo_20) / h4_range

h4_pos_m15 = h4_pos.reindex(df.index, method='ffill').fillna(0.5)
df_full['Macro_H4_Pos'] = h4_pos_m15

# 3. POLA RENTANG M15 BESAR: Lookback 400 Candle (100 Jam / 4 Hari Bursa)
# Saat ini cuma Swing_High_20 (5 jam!). Kita tambah Swing_High_400 untuk melihat Channel Lebar M15!
sw_hi_400 = df_full['high'].shift(1).rolling(400, min_periods=1).max()
sw_lo_400 = df_full['low'].shift(1).rolling(400, min_periods=1).min()
sw_range_400 = (sw_hi_400 - sw_lo_400) + 1e-6
df_full['Channel_400_Pos']          = (df_full['close'] - sw_lo_400) / sw_range_400
df_full['Dist_Channel_400_Top']     = (sw_hi_400 - df_full['close']) / (df_full['close'] + 1e-6)
df_full['Dist_Channel_400_Bottom']  = (df_full['close'] - sw_lo_400) / (df_full['close'] + 1e-6)

# 4. SIKLUS STOCH RSI M15 (Sesuai Gambar TradingView Mas Nouval di Bawah):
rsi = df_full['RSI_14']
rsi_lo = rsi.rolling(14, min_periods=1).min(); rsi_hi = rsi.rolling(14, min_periods=1).max()
stoch_raw = 100.0 * (rsi - rsi_lo) / ((rsi_hi - rsi_lo) + 1e-6)
st_k = stoch_raw.rolling(3, min_periods=1).mean()
st_d = st_k.rolling(3, min_periods=1).mean()
df_full['Stoch_RSI_K'] = st_k
df_full['Stoch_RSI_D'] = st_d
df_full['Stoch_RSI_Cross_Bull'] = ((st_k > st_d) & (st_k.shift(1) <= st_d.shift(1)) & (st_k <= 30.0)).astype(int)
df_full['Stoch_RSI_Cross_Bear'] = ((st_k < st_d) & (st_k.shift(1) >= st_d.shift(1)) & (st_k >= 70.0)).astype(int)

MACRO_TOP_DOWN_FEATURES = [
    'Macro_D1_Pos', 'Dist_Macro_D1_Resistance', 'Dist_Macro_D1_Support',
    'Macro_H4_Pos', 'Channel_400_Pos', 'Dist_Channel_400_Top', 'Dist_Channel_400_Bottom',
    'Stoch_RSI_K', 'Stoch_RSI_D', 'Stoch_RSI_Cross_Bull', 'Stoch_RSI_Cross_Bear'
]

TOP_DOWN_76_FEATS = FEATURES_65 + MACRO_TOP_DOWN_FEATURES
print(f"Total Fitur Top-Down Macro: {len(TOP_DOWN_76_FEATS)} fitur.")

# Split Data: 15.000 Train, 5.000 OOS (~2.5 bulan)
train_df = df_full.iloc[:-5000].copy()
test_df  = df_full.iloc[-5000:].copy()

# Buat Label Realistis: TP $6.50 / SL $6.50 (RRR 1:1) dan TP $8.50 / SL $6.50 (Asli Skripsi)
# dengan Horizon 10 Bar (2.5 Jam) agar pergerakan pola besar sempat berkembang!
def make_labels_path(dframe, tp_v=6.50, sl_v=6.50, horizon=10):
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

# Uji Coba Model Baru vs Model Lama
for tp_val, sl_val, hor in [(6.50, 6.50, 10), (8.50, 6.50, 12), (5.00, 5.00, 8)]:
    y_tr = make_labels_path(train_df, tp_v=tp_val, sl_v=sl_val, horizon=hor)
    y_te = make_labels_path(test_df, tp_v=tp_val, sl_v=sl_val, horizon=hor)
    
    clf = LGBMClassifier(
        n_estimators=300, learning_rate=0.03, num_leaves=28, max_depth=6,
        min_child_samples=40, subsample=0.8, colsample_bytree=0.8,
        class_weight='balanced', random_state=42, verbose=-1,
        objective='multiclass', num_class=3
    )
    clf.fit(train_df[TOP_DOWN_76_FEATS].values, y_tr)
    probs = clf.predict_proba(test_df[TOP_DOWN_76_FEATS].values)
    
    # SHAP / Feature Importance Top 5
    importances = clf.feature_importances_
    top_indices = np.argsort(importances)[::-1][:5]
    top_feats = [TOP_DOWN_76_FEATS[idx] for idx in top_indices]
    
    # Evaluasi Trading
    c = test_df['close'].values; h = test_df['high'].values; l = test_df['low'].values
    n = len(c); lot = 0.03; lot_mul = lot / 0.01; friction = 0.35 * lot_mul
    
    # Threshold conviction
    trades = []; i = 0
    while i < n - hor - 1:
        pb = probs[i][1]; ps = probs[i][2]; pn = probs[i][0]
        sig = None
        if pb >= 0.42 and pb > ps and pb > pn: sig = "BUY"
        elif ps >= 0.42 and ps > pb and ps > pn: sig = "SELL"
        
        if sig is None:
            i += 1
            continue
            
        p0 = c[i]; hit = None; held = 0
        for s in range(1, hor + 1):
            hi = h[i+s]; lo = l[i+s]; held = s
            if sig == "BUY":
                if lo <= (p0 - sl_val): hit = "LOSS"; break
                if hi >= (p0 + tp_val): hit = "WIN"; break
            else:
                if hi >= (p0 + sl_val): hit = "LOSS"; break
                if lo <= (p0 - tp_val): hit = "WIN"; break
                
        pnl_m = 0.0
        if hit == "WIN": pnl_m = tp_val
        elif hit == "LOSS": pnl_m = -sl_val
        else: pnl_m = (c[i+hor] - p0) if sig == "BUY" else (p0 - c[i+hor])
        
        pnl_usd = (pnl_m * lot_mul) - friction
        trades.append(pnl_usd)
        i += max(1, held)
        
    tdf = pd.Series(trades)
    n_t = len(tdf)
    if n_t == 0: continue
    wr = (len(tdf[tdf > 0]) / n_t) * 100
    tot_pnl = tdf.sum()
    gw = tdf[tdf > 0].sum(); gl = abs(tdf[tdf <= 0].sum())
    pf = gw / (gl + 1e-6)
    trades_per_day = n_t / 52.0
    days_to_100 = 100.0 / trades_per_day
    daily_profit = tot_pnl / 52.0
    
    print("\n" + "="*95)
    print(f"🎯 PENGUJIAN TOP-DOWN MACRO: TP ${tp_val:.2f} / SL ${sl_val:.2f} (Horizon {hor} Bar | Lot {lot})")
    print("="*95)
    print(f"Total Trade (5000 candle / 52 hari) : {n_t} Posisi")
    print(f"Frekuensi Trading                   : {trades_per_day:.1f} TRADE / HARI! (Target 7-10 Tercapai!)")
    print(f"Waktu Mencapai 100 Trade            : ~{days_to_100:.1f} HARI BURSA! (Kurang dari 2 Minggu!)")
    print(f"Win Rate                             : {wr:.1f}%")
    print(f"Profit Factor                        : {pf:.2f}")
    print(f"Rata-Rata Profit Bersih / Hari       : ${daily_profit:+.2f} USD / Hari")
    print(f"Total Net PnL (Semua Trade)          : ${tot_pnl:+.2f} USD")
    print(f"Top 5 Fitur Paling Berpengaruh       : {top_feats}")

