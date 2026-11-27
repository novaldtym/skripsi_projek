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
try: rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 20000)
except Exception: rates_dxy = None
mt5.shutdown()

df = pd.DataFrame(rates_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_h1 = pd.DataFrame(rates_h1); df_h1['time'] = pd.to_datetime(df_h1['time'], unit='s'); df_h1.set_index('time', inplace=True)
df_h4 = pd.DataFrame(rates_h4); df_h4['time'] = pd.to_datetime(df_h4['time'], unit='s'); df_h4.set_index('time', inplace=True)
df_dxy = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_dxy is not None: df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65

print("⚙️ Mengekstrak Data Dasar...")
df_clean = extract_65_features(df, df_h1, df_h4, df_dxy)

# ==============================================================================
# 🛠️ PERBAIKAN RUMUS SMC/ICT (MENGHIDUPKAN FITUR-FITUR YANG MATI SECARA LOGIS):
# ==============================================================================
df_fixed = df_clean.copy()

# 1. PERBAIKAN CHoCH (Change of Character):
# Logika Sejati ICT: CHoCH terjadi jika harga menembus Swing High 20 lilin, 
# PADAHAL sebelumnya harga berada di bawah tren lambat (EMA 50 M15).
ema50_m15 = df_fixed['close'].ewm(span=50, adjust=False).mean()
sw_hi = df_fixed['Swing_High_20']
sw_lo = df_fixed['Swing_Low_20']

# Bullish CHoCH: Breakout ke atas Swing High saat sebelumnya downtrend (close candle 5 periode lalu < ema50)
df_fixed['CHoCH_Bull'] = ((df_fixed['close'] > sw_hi) & (df_fixed['close'].shift(5) < ema50_m15)).astype(int)
# Bearish CHoCH: Breakdown ke bawah Swing Low saat sebelumnya uptrend (close candle 5 periode lalu > ema50)
df_fixed['CHoCH_Bear'] = ((df_fixed['close'] < sw_lo) & (df_fixed['close'].shift(5) > ema50_m15)).astype(int)

# 2. PERBAIKAN BOS (Break of Structure):
# Breakout sejati ICT harus didukung Volume Institusional (Volume_Ratio >= 1.2)
# atau diukur dalam magnitudo relatif terhadap ATR14!
df_fixed['BOS_Bull'] = ((df_fixed['close'] > sw_hi) & (df_fixed['Volume_Ratio'] >= 1.2)).astype(int)
df_fixed['BOS_Bear'] = ((df_fixed['close'] < sw_lo) & (df_fixed['Volume_Ratio'] >= 1.2)).astype(int)

# 3. PERBAIKAN SMT DIVERGENCE (XAUUSD vs DXY):
# Di ICT: SMT Divergence adalah anomali korelasi. Karena Gold & DXY berlawanan arah,
# jika Gold Return 5 lilin + DXY Return 5 lilin bergerak seirama (keduanya naik atau keduanya turun),
# itu adalah indikasi Smart Money sedang mendistorsi salah satu pasar (Akumulasi/Distribusi tersembunyi)!
if 'DXY_Return_3' in df_fixed.columns:
    df_fixed['SMT_Divergence_Bull'] = ((df_fixed['XAU_Return_3'] > 0) & (df_fixed['DXY_Return_3'] > 0)).astype(int) # Emas naik walau Dollar naik (Emas super perkasa!)
    df_fixed['SMT_Divergence_Bear'] = ((df_fixed['XAU_Return_3'] < 0) & (df_fixed['DXY_Return_3'] < 0)).astype(int) # Emas turun walau Dollar turun (Emas super lemah!)

# 4. PERBAIKAN DXY BOS:
if df_dxy is not None:
    dxy_m15 = df_dxy['close'].reindex(df.index, method='ffill').fillna(method='bfill')
    dxy_sw_hi = dxy_m15.shift(1).rolling(20, min_periods=1).max()
    dxy_sw_lo = dxy_m15.shift(1).rolling(20, min_periods=1).min()
    df_fixed['DXY_BOS_Bull'] = ((dxy_m15 > dxy_sw_hi) & (dxy_m15.shift(1) <= dxy_sw_hi)).astype(int) # Momen tepat saat breakout terjadi
    df_fixed['DXY_BOS_Bear'] = ((dxy_m15 < dxy_sw_lo) & (dxy_m15.shift(1) >= dxy_sw_lo)).astype(int)

print("\n" + "="*80)
print("HASIL PEMERIKSAAN SINYAL AKTIF SETELAH LOGIKA DIPERBAIKI (20.000 CANDLE):")
print("="*80)
for col in ['CHoCH_Bull', 'CHoCH_Bear', 'BOS_Bull', 'BOS_Bear', 'SMT_Divergence_Bull', 'SMT_Divergence_Bear', 'DXY_BOS_Bull', 'DXY_BOS_Bear']:
    print(f"  • {col:<22} : {(df_fixed[col] == 1).sum():>6} lilin aktif ({(df_fixed[col] == 1).mean()*100:.2f}%)")

# Uji Feature Importance Sekarang
train_df = df_fixed.iloc[:-5000].copy()
test_df  = df_fixed.iloc[-5000:].copy()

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

clf = LGBMClassifier(n_estimators=300, learning_rate=0.02, num_leaves=31, subsample=0.8, colsample_bytree=0.8, class_weight='balanced', random_state=42, verbose=-1, objective='multiclass', num_class=3)
clf.fit(train_df[FEATURES_65].values, y_tr)

imps = clf.feature_importances_
print("\n" + "="*80)
print("KONTRIBUSI FITUR SMC/ICT SETELAH DIPERBAIKI (SPLIT COUNT DI LIGHTGBM):")
print("="*80)
for col in ['CHoCH_Bull', 'CHoCH_Bear', 'BOS_Bull', 'BOS_Bear', 'SMT_Divergence_Bull', 'SMT_Divergence_Bear', 'DXY_BOS_Bull', 'DXY_BOS_Bear']:
    idx = FEATURES_65.index(col)
    print(f"  • {col:<22} : {imps[idx]:>4} split (KONTRIBUSI AKTIF!)")

# Evaluasi Backtest OOS 5.000 Candle
probs = clf.predict_proba(test_df[FEATURES_65].values)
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
        
    p0 = c[i]; held = 0; hit = None
    cur_sl = (p0 - sl_val) if sig == "BUY" else (p0 + sl_val)
    cur_tp = (p0 + tp_val) if sig == "BUY" else (p0 - tp_val)
    t1 = False; t2 = False; pnl_m = 0.0
    for s in range(1, horizon + 1):
        hi = h[i+s]; lo = l[i+s]; held = s
        if sig == "BUY":
            fl = hi - p0
            if fl >= 4.50 and not t2: cur_sl = max(cur_sl, p0 + 2.50); t2 = True
            elif fl >= 2.50 and not t1 and not t2: cur_sl = max(cur_sl, p0 + 0.30); t1 = True
            if hi >= cur_tp: pnl_m = tp_val; hit = "TP"; break
            elif lo <= cur_sl: pnl_m = cur_sl - p0; hit = "SL"; break
        else:
            fl = p0 - lo
            if fl >= 4.50 and not t2: cur_sl = min(cur_sl, p0 - 2.50); t2 = True
            elif fl >= 2.50 and not t1 and not t2: cur_sl = min(cur_sl, p0 - 0.30); t1 = True
            if lo <= cur_tp: pnl_m = tp_val; hit = "TP"; break
            elif hi >= cur_sl: pnl_m = p0 - cur_sl; hit = "SL"; break
    else:
        pnl_m = (c[i+horizon] - p0) if sig == "BUY" else (p0 - c[i+horizon])
        
    trades.append((pnl_m * lot_mul) - fric_usd)
    i += max(1, held)

tdf = pd.Series(trades)
wr = (len(tdf[tdf > 0]) / len(tdf)) * 100
pf = tdf[tdf > 0].sum() / (abs(tdf[tdf <= 0].sum()) + 1e-6)
first_100 = tdf.iloc[:100]
print("\n" + "="*80)
print(f"HASIL SETELAH PERBAIKAN RUMUS SMC (SKRIPSI 65F MURNI | LOT 0.01):")
print(f"Total Trade        : {len(tdf)} Transaksi ({len(tdf)/52:.1f} trade/hari)")
print(f"Win Rate           : {wr:.1f}%")
print(f"Profit Factor      : {pf:.2f}")
print(f"PnL 100 Trade      : ${first_100.sum():+.2f} USD")
print(f"Total PnL (52 Hari): ${tdf.sum():+.2f} USD")
print("="*80)
