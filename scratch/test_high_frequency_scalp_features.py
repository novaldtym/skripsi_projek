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
print("Mengambil 20.000 Candle M15, 6.000 H1, 2.000 H4...")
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

print("⚙️ Ekstraksi 65 Fitur Kanonikal Bersih...")
df_feats = extract_65_features(df, df_h1, df_h4, df_dxy)

# Sekarang kita rekayasa Fitur Tambahan Khusus Intraday Scalping & Frekuensi (Bebas Leakage):
print("💡 Menambahkan Fitur Khusus Satset Scalping:")
# 1. Siklus Waktu Sesi Pasar (Session Regime) - Sangat menentukan likuiditas Gold
# London Open (14:00 - 22:00 WIB), NY Open (19:00 - 02:00 WIB), Asian (06:00 - 13:00 WIB)
df_feats['Hour_Of_Day'] = df_feats.index.hour
df_feats['Is_Asian_Session']  = ((df_feats['Hour_Of_Day'] >= 0) & (df_feats['Hour_Of_Day'] < 7)).astype(int)   # Jam server broker
df_feats['Is_London_Session'] = ((df_feats['Hour_Of_Day'] >= 7) & (df_feats['Hour_Of_Day'] < 13)).astype(int)  # 14:00 - 20:00 WIB
df_feats['Is_NY_Overlap']     = ((df_feats['Hour_Of_Day'] >= 13) & (df_feats['Hour_Of_Day'] < 19)).astype(int) # 20:00 - 02:00 WIB (Golden Hours)

# 2. Intraday Momentum Velocity (Kecepatan & Akselerasi Harga)
df_feats['Candle_Velocity'] = (df_feats['close'] - df_feats['open']) / (df_feats['ATR_14'] + 1e-6)
df_feats['ATR_Expansion']   = (df_feats['high'] - df_feats['low']) / (df_feats['ATR_14'] + 1e-6) # Ledakan volatilitas
df_feats['RSI_Momentum_3']  = df_feats['RSI_14'] - df_feats['RSI_14'].shift(3) # Akselerasi RSI

# 3. Micro Mean-Reversion & Breakout
sma9 = df_feats['close'].rolling(9, min_periods=1).mean()
df_feats['Dist_SMA9'] = (df_feats['close'] - sma9) / df_feats['close']

NEW_SCALP_FEATURES = [
    'Is_Asian_Session', 'Is_London_Session', 'Is_NY_Overlap',
    'Candle_Velocity', 'ATR_Expansion', 'RSI_Momentum_3', 'Dist_SMA9'
]

FULL_ENHANCED_FEATS = FEATURES_65 + NEW_SCALP_FEATURES

print(f"Total Fitur Baru: {len(FULL_ENHANCED_FEATS)} fitur.")

# Dataset Split: 15.000 Train, 5.000 Test OOS (~2.5 bulan terakhir)
train_df = df_feats.iloc[:-5000].copy()
test_df  = df_feats.iloc[-5000:].copy()

# Buat Label Triple-Barrier Scalper Cepat (Horizon 5 bar, TP $3.50, SL $4.50)
def make_labels(dframe, tp_v=4.00, sl_v=5.00, horizon=5):
    closes = dframe['close'].values; highs = dframe['high'].values; lows = dframe['low'].values
    n = len(closes)
    y = np.zeros(n, dtype=int)
    for i in range(n - horizon):
        p0 = closes[i]
        buy_tp = p0 + tp_v; buy_sl = p0 - sl_v
        sell_tp = p0 - tp_v; sell_sl = p0 + sl_v
        
        buy_hit = 0
        for s in range(1, horizon + 1):
            if highs[i+s] >= buy_tp: buy_hit = 1; break
            elif lows[i+s] <= buy_sl: buy_hit = -1; break
            
        sell_hit = 0
        for s in range(1, horizon + 1):
            if lows[i+s] <= sell_tp: sell_hit = 1; break
            elif highs[i+s] >= sell_sl: sell_hit = -1; break
            
        if buy_hit == 1 and sell_hit != 1: y[i] = 1
        elif sell_hit == 1 and buy_hit != 1: y[i] = 2
        else: y[i] = 0
    return y

y_train = make_labels(train_df, tp_v=4.00, sl_v=5.00, horizon=5)
y_test  = make_labels(test_df, tp_v=4.00, sl_v=5.00, horizon=5)

# Bandingkan Model 65 Fitur vs Model 72 Fitur Enhanced
def train_and_eval(feats, label_name, prob_threshold=0.40, allow_reentry_gap=2, lot=0.02):
    clf = LGBMClassifier(
        n_estimators=250, learning_rate=0.03, num_leaves=24, max_depth=6,
        min_child_samples=40, subsample=0.8, colsample_bytree=0.8,
        class_weight='balanced', random_state=42, verbose=-1,
        objective='multiclass', num_class=3
    )
    clf.fit(train_df[feats].values, y_train)
    probs = clf.predict_proba(test_df[feats].values)
    
    closes = test_df['close'].values; highs = test_df['high'].values; lows = test_df['low'].values
    n = len(closes)
    trades = []; i = 0
    
    tp_val = 4.00; sl_val = 5.00; spread_slip = 0.35
    lot_multiplier = lot / 0.01
    friction_usd = spread_slip * lot_multiplier
    
    while i < n - 6:
        pb = probs[i][1]; ps = probs[i][2]; pn = probs[i][0]
        sig = None
        # Ambang batas responsif satset: jika probabilitas buy > 40% dan lebih besar dari noise & sell
        if pb >= prob_threshold and pb > ps and pb > pn: sig = "BUY"
        elif ps >= prob_threshold and ps > pb and ps > pn: sig = "SELL"
        
        if sig is None:
            i += 1
            continue
            
        p0 = closes[i]; hit = None; held = 0
        for s in range(1, 6):
            h = highs[i+s]; l = lows[i+s]; held = s
            if sig == "BUY":
                if l <= (p0 - sl_val): hit = "LOSS"; break
                if h >= (p0 + tp_val): hit = "WIN"; break
            else:
                if h >= (p0 + sl_val): hit = "LOSS"; break
                if l <= (p0 - tp_val): hit = "WIN"; break
                
        pnl_move = 0.0
        if hit == "WIN": pnl_move = tp_val
        elif hit == "LOSS": pnl_move = -sl_val
        else:
            diff = (closes[i+5] - p0) if sig == "BUY" else (p0 - closes[i+5])
            pnl_move = diff
            
        pnl_usd = (pnl_move * lot_multiplier) - friction_usd
        trades.append({'pnl': pnl_usd, 'hit': 'WIN' if pnl_usd > 0 else 'LOSS'})
        
        # Gap re-entry satset: jika trade selesai dalam 1-2 lilin, segera siap cari setup berikutnya
        i += max(allow_reentry_gap, held)
        
    tdf = pd.DataFrame(trades)
    if len(tdf) == 0: return {}
    wins = len(tdf[tdf['pnl'] > 0])
    losses = len(tdf[tdf['pnl'] <= 0])
    wr = (wins / len(tdf)) * 100.0
    tot_pnl = tdf['pnl'].sum()
    gw = tdf[tdf['pnl'] > 0]['pnl'].sum()
    gl = abs(tdf[tdf['pnl'] <= 0]['pnl'].sum())
    pf = gw / (gl + 1e-6)
    
    # Hitung proyeksi ke 100 trade
    first_100 = tdf.iloc[:100]
    pnl_100 = first_100['pnl'].sum() if len(first_100) >= 100 else (tot_pnl / len(tdf)) * 100
    wr_100 = (len(first_100[first_100['pnl'] > 0]) / len(first_100)) * 100.0 if len(first_100) >= 100 else wr
    
    # Hari aktif: 5000 candle / (96 candle/hari) = 52 hari bursa
    trades_per_day = len(tdf) / 52.0
    days_to_100 = 100.0 / trades_per_day
    
    print(f"\n=======================================================")
    print(f"📊 {label_name} (Lot {lot} | Modal $500)")
    print(f"=======================================================")
    print(f"Total Trade (5000 candle / ~2.5 bln) : {len(tdf)} posisi")
    print(f"Frekuensi Trading Rata-Rata          : {trades_per_day:.1f} trade/hari")
    print(f"Waktu Mencapai Target 100 Trade       : ~{days_to_100:.1f} HARI BURSA! (Sangat Satset)")
    print(f"Win Rate Keseluruhan                 : {wr:.1f}%")
    print(f"Profit Factor                        : {pf:.2f}")
    print(f"Total Net PnL (Semua Trade)          : ${tot_pnl:.2f} USD")
    print(f"🔥 PROYEKSI PERFORMA DALAM 100 TRADE  : ${pnl_100:.2f} USD (Win Rate: {wr_100:.1f}%)")
    print(f"   (Persentase Cuan dari Modal $500   : +{(pnl_100/500)*100:.1f}% ROI)")

train_and_eval(FEATURES_65, "1. Skripsi 65F Standar (Thresh 0.40, Lot 0.02)")
train_and_eval(FULL_ENHANCED_FEATS, "2. ENHANCED 72F SCALPER (Fitur Sesi + Momentum, Lot 0.02)")
train_and_eval(FULL_ENHANCED_FEATS, "3. ENHANCED 72F SCALPER (Fitur Sesi + Momentum, Lot 0.03)", lot=0.03)

