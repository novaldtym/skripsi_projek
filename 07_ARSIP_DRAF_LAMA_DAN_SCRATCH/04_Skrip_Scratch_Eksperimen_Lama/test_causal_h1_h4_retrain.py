import sys, os, time
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
import MetaTrader5 as mt5

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.append(BASE_DIR)
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"

print("="*105)
print("🔬 EKSPERIMEN AUDIT HULU: MEMPERBAIKI LEAKAGE H1/H4 (ZERO-LEAKAGE CAUSAL RETRAINING)")
print("="*105)

if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("Gagal MT5")
        sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
print("📥 Mengambil 25.000 Candle M15, 8.000 H1, 2.500 H4, 25.000 DXY...")
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 25000)
rates_h1 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 8000)
rates_h4 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 2500)
try: rates_dxy = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 25000)
except Exception: rates_dxy = None
mt5.shutdown()

df = pd.DataFrame(rates_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_h1 = pd.DataFrame(rates_h1); df_h1['time'] = pd.to_datetime(df_h1['time'], unit='s'); df_h1.set_index('time', inplace=True)
df_h4 = pd.DataFrame(rates_h4); df_h4['time'] = pd.to_datetime(df_h4['time'], unit='s'); df_h4.set_index('time', inplace=True)
df_dxy = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_dxy is not None: df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

# Bandingkan dua cara:
# Mode A: Status Quo (Dengan Leakage H1/H4 reindex ffill langsung)
# Mode B: Causal Zero-Leakage (H1 dan H4 di-shift(1) agar hanya lilin yang SUDAH TUTUP yang dipakai)

def build_features(causal_shift=False):
    d = df.copy()
    range_m15 = (d['high'] - d['low']) + 1e-6
    d['Body_Ratio']       = (d['close'] - d['open']).abs() / range_m15
    d['Lower_Wick_Ratio'] = (d[['open', 'close']].min(axis=1) - d['low']) / range_m15
    d['Upper_Wick_Ratio'] = (d['high'] - d[['open', 'close']].max(axis=1)) / range_m15
    d['FVG_Bull'] = (d['low'] > d['high'].shift(2)).astype(int)
    d['FVG_Bear'] = (d['high'] < d['low'].shift(2)).astype(int)
    d['Swing_High_20'] = d['high'].shift(1).rolling(20, min_periods=1).max()
    d['Swing_Low_20']  = d['low'].shift(1).rolling(20, min_periods=1).min()
    d['Dist_Support']    = (d['close'] - d['Swing_Low_20']) / d['close']
    d['Dist_Resistance'] = (d['Swing_High_20'] - d['close']) / d['close']
    d['BOS_Bull']  = (d['close'] > d['Swing_High_20']).astype(int)
    d['BOS_Bear']  = (d['close'] < d['Swing_Low_20']).astype(int)
    trend_slow = d['close'].pct_change(20)
    d['CHoCH_Bull'] = ((d['close'] > d['Swing_High_20']) & (trend_slow < 0)).astype(int)
    d['CHoCH_Bear'] = ((d['close'] < d['Swing_Low_20']) & (trend_slow > 0)).astype(int)
    d['Liquidity_Sweep_High'] = ((d['high'] > d['Swing_High_20']) & (d['close'] < d['Swing_High_20'])).astype(int)
    d['Liquidity_Sweep_Low']  = ((d['low'] < d['Swing_Low_20']) & (d['close'] > d['Swing_Low_20'])).astype(int)

    is_bear_c = d['close'] < d['open']; is_bull_c = d['close'] > d['open']
    body_sz = (d['close'] - d['open']).abs(); avg_body = body_sz.rolling(20, min_periods=1).mean()
    imp_up = (d['close'] > d['open']) & (body_sz > 1.5 * avg_body)
    imp_dn = (d['close'] < d['open']) & (body_sz > 1.5 * avg_body)
    d['Order_Block_Bull'] = (is_bear_c.shift(2).fillna(False) & imp_up.fillna(False)).astype(int)
    d['Order_Block_Bear'] = (is_bull_c.shift(2).fillna(False) & imp_dn.fillna(False)).astype(int)

    lookback_fibo = 100
    roll_high = d['high'].rolling(lookback_fibo, min_periods=1).max()
    roll_low  = d['low'].rolling(lookback_fibo, min_periods=1).min()
    roll_range = (roll_high - roll_low) + 1e-6
    d['Fibo_Pos_100'] = (d['close'] - roll_low) / roll_range
    fibo_382 = roll_high - (roll_range * 0.382)
    fibo_500 = roll_high - (roll_range * 0.500)
    fibo_618 = roll_high - (roll_range * 0.618)
    d['Fibo_Dist_382'] = (d['close'] - fibo_382) / d['close']
    d['Fibo_Dist_500'] = (d['close'] - fibo_500) / d['close']
    d['Fibo_Dist_618'] = (d['close'] - fibo_618) / d['close']

    delta15 = d['close'].diff()
    gain15 = delta15.where(delta15 > 0, 0.0).rolling(14, min_periods=1).mean()
    loss15 = (-delta15.where(delta15 < 0, 0.0)).rolling(14, min_periods=1).mean()
    d['RSI_14'] = 100.0 - (100.0 / (1.0 + (gain15 / (loss15 + 1e-6))))

    sma20 = d['close'].rolling(20, min_periods=1).mean()
    std20 = d['close'].rolling(20, min_periods=1).std().fillna(0)
    upper_bb = sma20 + (2.0 * std20); lower_bb = sma20 - (2.0 * std20)
    d['BB_Bandwidth'] = (upper_bb - lower_bb) / (sma20 + 1e-6)
    d['BB_Pos'] = (d['close'] - lower_bb) / ((upper_bb - lower_bb) + 1e-6)

    d['XAU_Return_1'] = d['close'].pct_change(1)
    d['XAU_Return_3'] = d['close'].pct_change(3)
    d['XAU_Return_5'] = d['close'].pct_change(5)

    is_bull = (d['close'] > d['open']).astype(int)
    is_bear = (d['close'] < d['open']).astype(int)
    d['Consecutive_Bull'] = is_bull.groupby((is_bull != is_bull.shift()).cumsum()).cumsum()
    d['Consecutive_Bear'] = is_bear.groupby((is_bear != is_bear.shift()).cumsum()).cumsum()

    high_diff = d['high'].diff(); low_diff = -d['low'].diff()
    plus_dm  = np.where((high_diff > low_diff) & (high_diff > 0), high_diff, 0.0)
    minus_dm = np.where((low_diff > high_diff) & (low_diff > 0), low_diff, 0.0)
    tr = pd.concat([d['high'] - d['low'], (d['high'] - d['close'].shift()).abs(), (d['low'] - d['close'].shift()).abs()], axis=1).max(axis=1)
    atr14 = tr.rolling(14, min_periods=1).mean() + 1e-6
    d['ATR_14'] = atr14
    plus_di  = 100 * (pd.Series(plus_dm, index=d.index).rolling(14, min_periods=1).mean() / atr14)
    minus_di = 100 * (pd.Series(minus_dm, index=d.index).rolling(14, min_periods=1).mean() / atr14)
    dx = 100 * ((plus_di - minus_di).abs() / (plus_di + minus_di + 1e-6))
    d['ADX_14'] = dx.rolling(14, min_periods=1).mean()
    vol_col = 'tick_volume' if 'tick_volume' in d.columns else 'volume'
    d['Volume_Ratio'] = d[vol_col] / (d[vol_col].rolling(20, min_periods=1).mean() + 1e-6)

    d['Zone_A_Bounce_Bull'] = ((d['Dist_Support'] <= 0.0015) & (d['Lower_Wick_Ratio'] >= 0.20)).astype(int)
    d['Zone_A_Bounce_Bear'] = ((d['Dist_Resistance'] <= 0.0015) & (d['Upper_Wick_Ratio'] >= 0.20)).astype(int)
    d['Zone_B_Prox_Bull']   = ((d['Dist_Support'] <= 0.0040) & (d['Lower_Wick_Ratio'] >= 0.18)).astype(int)
    d['Zone_B_Prox_Bear']   = ((d['Dist_Resistance'] <= 0.0040) & (d['Upper_Wick_Ratio'] >= 0.18)).astype(int)
    d['Zone_Clearance_Safe_Bull'] = (d['Dist_Resistance'] >= 0.0018).astype(int)
    d['Zone_Clearance_Safe_Bear'] = (d['Dist_Support'] >= 0.0018).astype(int)

    ema9_m15  = d['close'].ewm(span=9, adjust=False).mean()
    ema26_m15 = d['close'].ewm(span=26, adjust=False).mean()
    d['EMA_9_Cross_26_Bull'] = (ema9_m15 > ema26_m15).astype(int)
    d['Dist_EMA9_M15']  = (d['close'] - ema9_m15) / d['close']
    d['Dist_EMA26_M15'] = (d['close'] - ema26_m15) / d['close']
    d['Spread_EMA_9_26'] = (ema9_m15 - ema26_m15) / d['close']
    d['Pullback_EMA_Bull'] = ((d['EMA_9_Cross_26_Bull'] == 1) & (d['low'] <= ema9_m15) & (d['close'] > ema9_m15) & (d['Lower_Wick_Ratio'] >= 0.20)).astype(int)
    d['Pullback_EMA_Bear'] = ((d['EMA_9_Cross_26_Bull'] == 0) & (d['high'] >= ema9_m15) & (d['close'] < ema9_m15) & (d['Upper_Wick_Ratio'] >= 0.20)).astype(int)

    # DXY
    if df_dxy is not None:
        dxy_m15 = df_dxy['close'].reindex(d.index, method='ffill').fillna(method='bfill')
        d['DXY_Return_1'] = dxy_m15.pct_change(1).fillna(0)
        d['DXY_Return_3'] = dxy_m15.pct_change(3).fillna(0)
        dxy_ema20 = dxy_m15.ewm(span=20).mean()
        d['DXY_Trend'] = (dxy_m15 > dxy_ema20).astype(int)
        d['XAU_DXY_Ratio_Return'] = d['XAU_Return_1'] - d['DXY_Return_1']
        dxy_sw_hi = dxy_m15.shift(1).rolling(20, min_periods=1).max()
        dxy_sw_lo = dxy_m15.shift(1).rolling(20, min_periods=1).min()
        d['DXY_Dist_Resistance'] = (dxy_sw_hi - dxy_m15) / (dxy_m15 + 1e-6)
        d['DXY_Dist_Support']    = (dxy_m15 - dxy_sw_lo) / (dxy_m15 + 1e-6)
        d['DXY_At_Supply_POI']   = (d['DXY_Dist_Resistance'] <= 0.0010).astype(int)
        d['DXY_At_Demand_POI']   = (d['DXY_Dist_Support'] <= 0.0010).astype(int)
        dxy_delta = dxy_m15.diff()
        dxy_gain = dxy_delta.where(dxy_delta > 0, 0.0).rolling(14, min_periods=1).mean()
        dxy_loss = (-dxy_delta.where(dxy_delta < 0, 0.0)).rolling(14, min_periods=1).mean()
        d['DXY_RSI_14'] = 100.0 - (100.0 / (1.0 + (dxy_gain / (dxy_loss + 1e-6))))
        d['DXY_BOS_Bull'] = (dxy_m15 > dxy_sw_hi).astype(int)
        d['DXY_BOS_Bear'] = (dxy_m15 < dxy_sw_lo).astype(int)
        d['SMT_Divergence_Bull'] = ((d['Liquidity_Sweep_Low'] == 1) & (d['DXY_BOS_Bull'] == 0)).astype(int)
        d['SMT_Divergence_Bear'] = ((d['Liquidity_Sweep_High'] == 1) & (d['DXY_BOS_Bear'] == 0)).astype(int)

    # PERBEDAAN KRITIS: CAUSAL SHIFT H1 & H4
    if causal_shift:
        # H1 dan H4 di-shift 1 lilin sebelum reindex agar HANYA lilin yang sudah tutup sempurna yang dipakai!
        h1_src = df_h1['close'].shift(1)
        h4_src = df_h4['close'].shift(1)
    else:
        h1_src = df_h1['close']
        h4_src = df_h4['close']

    h1_close = h1_src.reindex(d.index, method='ffill').fillna(method='bfill')
    h1_ema50 = h1_close.ewm(span=50).mean()
    d['Trend_H1_Bull'] = (h1_close > h1_ema50).astype(int)
    d['Trend_H1_Strong'] = ((h1_close - h1_ema50).abs() / h1_close > 0.003).astype(int)
    d['H1_Dist_EMA50'] = (h1_close - h1_ema50) / h1_close

    h4_close = h4_src.reindex(d.index, method='ffill').fillna(method='bfill')
    h4_ema50 = h4_close.ewm(span=50).mean()
    d['Trend_H4_Bull'] = (h4_close > h4_ema50).astype(int)
    d['Trend_H4_Strong'] = ((h4_close - h4_ema50).abs() / h4_close > 0.005).astype(int)
    d['H4_Dist_EMA50'] = (h4_close - h4_ema50) / h4_close

    d['Is_NFP_Week']  = ((d.index.day <= 7) & (d.index.day_name() == 'Friday')).astype(int)
    d['Is_CPI_Day']   = ((d.index.day >= 10) & (d.index.day <= 15) & (d.index.day_name() == 'Wednesday')).astype(int)
    d['Is_FOMC_Week'] = ((d.index.day >= 15) & (d.index.day <= 22) & (d.index.day_name() == 'Wednesday')).astype(int)

    return d

from Eksekusi_Otomatis_Trading_Bot import FEATURES_65
def compute_3class_triple_barrier(dataframe, horizon=5, tp_val=8.50, sl_val=6.50):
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
        if buy_outcome == 1 and sell_outcome != 1: targets[i] = 1
        elif sell_outcome == 1 and buy_outcome != 1: targets[i] = 2
        else: targets[i] = 0
    return targets

print("\n⚙️ Mengekstrak Fitur Mode A (Status Quo Leakage) & Mode B (Causal Zero-Leakage)...")
df_a = build_features(causal_shift=False)
df_b = build_features(causal_shift=True)

# Latih dan uji pada data OOS (5.000 candle terakhir)
train_a = df_a.iloc[:-5000].copy(); test_a = df_a.iloc[-5000:].copy()
train_b = df_b.iloc[:-5000].copy(); test_b = df_b.iloc[-5000:].copy()

tgt_train_a = compute_3class_triple_barrier(train_a, horizon=5, tp_val=8.50, sl_val=6.50)
tgt_test_a  = compute_3class_triple_barrier(test_a, horizon=5, tp_val=8.50, sl_val=6.50)

tgt_train_b = compute_3class_triple_barrier(train_b, horizon=5, tp_val=8.50, sl_val=6.50)
tgt_test_b  = compute_3class_triple_barrier(test_b, horizon=5, tp_val=8.50, sl_val=6.50)

print("\n🤖 Melatih Model A (Status Quo Leakage)...")
clf_a = LGBMClassifier(n_estimators=300, learning_rate=0.03, num_leaves=31, subsample=0.8, colsample_bytree=0.8, class_weight='balanced', random_state=42, verbose=-1, objective='multiclass', num_class=3)
clf_a.fit(train_a[FEATURES_65].values, tgt_train_a)

print("🛡️ Melatih Model B (Causal Zero-Leakage Asli)...")
clf_b = LGBMClassifier(n_estimators=300, learning_rate=0.03, num_leaves=31, subsample=0.8, colsample_bytree=0.8, class_weight='balanced', random_state=42, verbose=-1, objective='multiclass', num_class=3)
clf_b.fit(train_b[FEATURES_65].values, tgt_train_b)

def eval_system(clf, test_data, label):
    probs = clf.predict_proba(test_data[FEATURES_65].values)
    closes = test_data['close'].values; highs = test_data['high'].values; lows = test_data['low'].values
    n = len(test_data)
    
    wins = 0; losses = 0; pnl = 0.0; spread = 0.15
    i = 0
    while i < n - 6:
        p_noise = probs[i][0]; p_buy = probs[i][1]; p_sell = probs[i][2]
        sig = None
        if p_buy >= 0.42 and p_buy > p_sell and p_buy > p_noise: sig = "BUY"
        elif p_sell >= 0.42 and p_sell > p_buy and p_sell > p_noise: sig = "SELL"
        
        if sig:
            p0 = closes[i]; hit = None; held = 0
            for step in range(1, 6):
                h = highs[i + step]; l = lows[i + step]; held = step
                if sig == "BUY":
                    if l <= (p0 - 6.50): hit = "LOSS"; break
                    if h >= (p0 + 8.50): hit = "WIN"; break
                else:
                    if h >= (p0 + 6.50): hit = "LOSS"; break
                    if l <= (p0 - 8.50): hit = "WIN"; break
            if hit == "WIN": wins += 1; pnl += (8.50 - spread)
            elif hit == "LOSS": losses += 1; pnl -= (6.50 + spread)
            else:
                diff = (closes[i+5] - p0 - spread) if sig == "BUY" else (p0 - closes[i+5] - spread)
                if diff > 0: wins += 1; pnl += diff
                else: losses += 1; pnl += diff
            i += max(1, held)
        else:
            i += 1
            
    tot = wins + losses
    wr = (wins / tot * 100) if tot > 0 else 0
    gw = wins * 8.50; gl = losses * 6.50
    pf = gw / gl if gl > 0 else 0
    print(f"\n{label}:")
    print(f"  Total Trades : {tot} | WIN: {wins} | LOSS: {losses} | Win Rate: {wr:.1f}%")
    print(f"  Net PnL      : ${pnl:+.2f} USD | Profit Factor: {pf:.2f}")

eval_system(clf_a, test_a, "1. Model A (Status Quo - Terinfeksi Leakage H1/H4)")
eval_system(clf_b, test_b, "2. Model B (Causal Zero-Leakage Asli)")

