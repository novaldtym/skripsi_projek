"""
====================================================================================================
AUDIT & BENCHMARK HEAD-TO-HEAD:
1. MODEL 65 FITUR BERJALAN (STATUS QUO)
2. MODEL 65 FITUR DISESUAIKAN (BALANCED CLASS WEIGHT RETRAINED - ZERO NEW FEATURES)
3. MODEL 69 FITUR ENHANCED (DENGAN H1 CAUSAL)
====================================================================================================
Dataset: 15.000 Candle M15 MT5 (Train 10.000 | OOS Test 5.000 Candle ~2.5 Bulan)
Biaya Riil: Spread $0.20 + Slippage $0.10 = $0.30 per trade. Lot: 0.01 ($1.00/pt). Modal: $500.
====================================================================================================
"""
import os, sys, time, joblib
try:
    if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if sys.stderr and hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
except Exception: pass
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
from sklearn.metrics import accuracy_score, roc_auc_score, f1_score

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
BASE_DIR = r"d:\SKRIPSI INFORMATIKA"

if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("Gagal inisialisasi MT5!")
        sys.exit(1)

symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
rates_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 15000)
rates_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 5000)
rates_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 2000)
try: rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 15000)
except Exception: rates_dxy = None
mt5.shutdown()

df = pd.DataFrame(rates_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_h1 = pd.DataFrame(rates_h1); df_h1['time'] = pd.to_datetime(df_h1['time'], unit='s'); df_h1.set_index('time', inplace=True)
df_h4 = pd.DataFrame(rates_h4); df_h4['time'] = pd.to_datetime(df_h4['time'], unit='s'); df_h4.set_index('time', inplace=True)
df_dxy = pd.DataFrame(rates_dxy) if rates_dxy is not None else None
if df_dxy is not None: df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

# 1. 65 FITUR RESMI SKRIPSI
range_m15 = (df['high'] - df['low']) + 1e-6
df['Body_Ratio']       = (df['close'] - df['open']).abs() / range_m15
df['Lower_Wick_Ratio'] = (df[['open', 'close']].min(axis=1) - df['low']) / range_m15
df['Upper_Wick_Ratio'] = (df['high'] - df[['open', 'close']].max(axis=1)) / range_m15
df['FVG_Bull'] = (df['low'] > df['high'].shift(2)).astype(int)
df['FVG_Bear'] = (df['high'] < df['low'].shift(2)).astype(int)
df['Swing_High_20'] = df['high'].shift(1).rolling(20, min_periods=1).max()
df['Swing_Low_20']  = df['low'].shift(1).rolling(20, min_periods=1).min()
df['Dist_Support']    = (df['close'] - df['Swing_Low_20']) / df['close']
df['Dist_Resistance'] = (df['Swing_High_20'] - df['close']) / df['close']
df['BOS_Bull']  = (df['close'] > df['Swing_High_20']).astype(int)
df['BOS_Bear']  = (df['close'] < df['Swing_Low_20']).astype(int)
trend_slow = df['close'].pct_change(20)
df['CHoCH_Bull'] = ((df['close'] > df['Swing_High_20']) & (trend_slow < 0)).astype(int)
df['CHoCH_Bear'] = ((df['close'] < df['Swing_Low_20']) & (trend_slow > 0)).astype(int)
df['Liquidity_Sweep_High'] = ((df['high'] > df['Swing_High_20']) & (df['close'] < df['Swing_High_20'])).astype(int)
df['Liquidity_Sweep_Low']  = ((df['low'] < df['Swing_Low_20']) & (df['close'] > df['Swing_Low_20'])).astype(int)

is_bear_c = df['close'] < df['open']; is_bull_c = df['close'] > df['open']
body_sz = (df['close'] - df['open']).abs(); avg_body = body_sz.rolling(20, min_periods=1).mean()
imp_up = (df['close'] > df['open']) & (body_sz > 1.5 * avg_body)
imp_dn = (df['close'] < df['open']) & (body_sz > 1.5 * avg_body)
df['Order_Block_Bull'] = (is_bear_c.shift(2).fillna(False) & imp_up.fillna(False)).astype(int)
df['Order_Block_Bear'] = (is_bull_c.shift(2).fillna(False) & imp_dn.fillna(False)).astype(int)

lookback_fibo = 100
roll_high = df['high'].rolling(lookback_fibo, min_periods=1).max()
roll_low  = df['low'].rolling(lookback_fibo, min_periods=1).min()
roll_range = (roll_high - roll_low) + 1e-6
df['Fibo_Pos_100'] = (df['close'] - roll_low) / roll_range
fibo_382 = roll_high - (roll_range * 0.382)
fibo_500 = roll_high - (roll_range * 0.500)
fibo_618 = roll_high - (roll_range * 0.618)
df['Fibo_Dist_382'] = (df['close'] - fibo_382) / df['close']
df['Fibo_Dist_500'] = (df['close'] - fibo_500) / df['close']
df['Fibo_Dist_618'] = (df['close'] - fibo_618) / df['close']

delta15 = df['close'].diff()
gain15 = (delta15.where(delta15 > 0, 0)).rolling(14, min_periods=1).mean()
loss15 = (-delta15.where(delta15 < 0, 0)).rolling(14, min_periods=1).mean()
df['RSI_14'] = 100 - (100 / (1 + (gain15 / (loss15 + 1e-6))))

sma20 = df['close'].rolling(20, min_periods=1).mean()
std20 = df['close'].rolling(20, min_periods=1).std()
df['BB_Bandwidth'] = (4 * std20) / (sma20 + 1e-9)
df['BB_Pos'] = (df['close'] - (sma20 - 2*std20)) / (4*std20 + 1e-6)

df['XAU_Return_1'] = df['close'].pct_change(1).fillna(0)
df['XAU_Return_3'] = df['close'].pct_change(3).fillna(0)
df['XAU_Return_5'] = df['close'].pct_change(5).fillna(0)

# DXY Sync
if df_dxy is not None and len(df_dxy) > 0:
    dxy_sync = df_dxy.reindex(df.index, method='ffill').bfill()
    dxy_c = dxy_sync['close']; dxy_h = dxy_sync['high']; dxy_l = dxy_sync['low']
else:
    dxy_c = df['close'] * 0 + 104.0; dxy_h = dxy_c; dxy_l = dxy_c

df['DXY_Return_1'] = dxy_c.pct_change(1).fillna(0)
df['DXY_Return_3'] = dxy_c.pct_change(3).fillna(0)
df['DXY_Trend'] = (dxy_c > dxy_c.rolling(20, min_periods=1).mean()).astype(int)
df['XAU_DXY_Ratio'] = df['close'] / (dxy_c + 1e-6)
df['XAU_DXY_Ratio_Return'] = df['XAU_DXY_Ratio'].pct_change(3).fillna(0)
dxy_swing_high = dxy_h.shift(1).rolling(20, min_periods=1).max()
dxy_swing_low  = dxy_l.shift(1).rolling(20, min_periods=1).min()
df['DXY_Dist_Resistance'] = (dxy_swing_high - dxy_c) / dxy_c
df['DXY_Dist_Support']    = (dxy_c - dxy_swing_low) / dxy_c
df['DXY_At_Supply_POI']   = (df['DXY_Dist_Resistance'] <= 0.0010).astype(int)
df['DXY_At_Demand_POI']   = (df['DXY_Dist_Support'] <= 0.0010).astype(int)
dxy_delta = dxy_c.diff()
dxy_gain  = (dxy_delta.where(dxy_delta > 0, 0)).rolling(14, min_periods=1).mean()
dxy_loss  = (-dxy_delta.where(dxy_delta < 0, 0)).rolling(14, min_periods=1).mean()
df['DXY_RSI_14'] = 100 - (100 / (1 + (dxy_gain / (dxy_loss + 1e-6))))
df['DXY_BOS_Bull'] = (dxy_c > dxy_swing_high).astype(int)
df['DXY_BOS_Bear'] = (dxy_c < dxy_swing_low).astype(int)

xau_ll = df['low'] < df['low'].shift(1).rolling(10, min_periods=1).min()
dxy_fail_hh = dxy_h <= dxy_h.shift(1).rolling(10, min_periods=1).max()
df['SMT_Divergence_Bull'] = (xau_ll & dxy_fail_hh).astype(int)
xau_hh = df['high'] > df['high'].shift(1).rolling(10, min_periods=1).max()
dxy_fail_ll = dxy_l >= dxy_l.shift(1).rolling(10, min_periods=1).min()
df['SMT_Divergence_Bear'] = (xau_hh & dxy_fail_ll).astype(int)

day_of_month = df.index.day; weekday = df.index.weekday
df['Is_NFP_Week']  = ((day_of_month <= 7) & (weekday == 4)).astype(int)
df['Is_CPI_Day']   = ((day_of_month >= 10) & (day_of_month <= 15)).astype(int)
df['Is_FOMC_Week'] = ((day_of_month >= 15) & (day_of_month <= 22) & (weekday == 2)).astype(int)

# MTF (Shift 1 = Bebas Leakage)
h1_close = df_h1['close'].shift(1); df_h1_loc = df_h1.copy()
df_h1_loc['EMA_50_H1']  = h1_close.ewm(span=50, adjust=False).mean()
df_h1_loc['EMA_200_H1'] = h1_close.ewm(span=200, adjust=False).mean()
df_h1_loc['Trend_H1_Bull']   = (h1_close > df_h1_loc['EMA_50_H1']).astype(int)
df_h1_loc['Trend_H1_Strong'] = (df_h1_loc['EMA_50_H1'] > df_h1_loc['EMA_200_H1']).astype(int)
df_h1_loc['H1_Dist_EMA50']   = (h1_close - df_h1_loc['EMA_50_H1']) / (h1_close + 1e-9)

h4_close = df_h4['close'].shift(1); df_h4_loc = df_h4.copy()
df_h4_loc['EMA_50_H4']  = h4_close.ewm(span=50, adjust=False).mean()
df_h4_loc['EMA_200_H4'] = h4_close.ewm(span=200, adjust=False).mean()
df_h4_loc['Trend_H4_Bull']   = (h4_close > df_h4_loc['EMA_50_H4']).astype(int)
df_h4_loc['Trend_H4_Strong'] = (df_h4_loc['EMA_50_H4'] > df_h4_loc['EMA_200_H4']).astype(int)
df_h4_loc['H4_Dist_EMA50']   = (h4_close - df_h4_loc['EMA_50_H4']) / (h4_close + 1e-9)

for c in ['Trend_H1_Bull', 'Trend_H1_Strong', 'H1_Dist_EMA50']:
    df[c] = df_h1_loc[c].reindex(df.index, method='ffill').fillna(0)
for c in ['Trend_H4_Bull', 'Trend_H4_Strong', 'H4_Dist_EMA50']:
    df[c] = df_h4_loc[c].reindex(df.index, method='ffill').fillna(0)

is_bull = (df['close'] > df['open']).astype(int)
is_bear = (df['close'] < df['open']).astype(int)
df['Consecutive_Bull'] = is_bull.groupby((is_bull != is_bull.shift()).cumsum()).cumsum()
df['Consecutive_Bear'] = is_bear.groupby((is_bear != is_bear.shift()).cumsum()).cumsum()

high_diff = df['high'].diff(); low_diff = -df['low'].diff()
plus_dm  = np.where((high_diff > low_diff) & (high_diff > 0), high_diff, 0.0)
minus_dm = np.where((low_diff > high_diff) & (low_diff > 0), low_diff, 0.0)
tr = pd.concat([df['high'] - df['low'], (df['high'] - df['close'].shift()).abs(), (df['low'] - df['close'].shift()).abs()], axis=1).max(axis=1)
atr14 = tr.rolling(14, min_periods=1).mean() + 1e-6
df['ATR_14'] = atr14
plus_di  = 100 * (pd.Series(plus_dm, index=df.index).rolling(14, min_periods=1).mean() / atr14)
minus_di = 100 * (pd.Series(minus_dm, index=df.index).rolling(14, min_periods=1).mean() / atr14)
dx = 100 * ((plus_di - minus_di).abs() / (plus_di + minus_di + 1e-6))
df['ADX_14'] = dx.rolling(14, min_periods=1).mean()
vol_col = 'tick_volume' if 'tick_volume' in df.columns else 'volume'
df['Volume_Ratio'] = df[vol_col] / (df[vol_col].rolling(20, min_periods=1).mean() + 1e-6)

df['Zone_A_Bounce_Bull'] = ((df['Dist_Support'] <= 0.0015) & (df['Lower_Wick_Ratio'] >= 0.20)).astype(int)
df['Zone_A_Bounce_Bear'] = ((df['Dist_Resistance'] <= 0.0015) & (df['Upper_Wick_Ratio'] >= 0.20)).astype(int)
df['Zone_B_Prox_Bull']   = ((df['Dist_Support'] <= 0.0040) & (df['Lower_Wick_Ratio'] >= 0.18)).astype(int)
df['Zone_B_Prox_Bear']   = ((df['Dist_Resistance'] <= 0.0040) & (df['Upper_Wick_Ratio'] >= 0.18)).astype(int)
df['Zone_Clearance_Safe_Bull'] = (df['Dist_Resistance'] >= 0.0018).astype(int)
df['Zone_Clearance_Safe_Bear'] = (df['Dist_Support'] >= 0.0018).astype(int)

ema9_m15  = df['close'].ewm(span=9, adjust=False).mean()
ema26_m15 = df['close'].ewm(span=26, adjust=False).mean()
df['EMA_9_Cross_26_Bull'] = (ema9_m15 > ema26_m15).astype(int)
df['Dist_EMA9_M15']  = (df['close'] - ema9_m15) / df['close']
df['Dist_EMA26_M15'] = (df['close'] - ema26_m15) / df['close']
df['Spread_EMA_9_26'] = (ema9_m15 - ema26_m15) / df['close']
df['Pullback_EMA_Bull'] = ((df['EMA_9_Cross_26_Bull'] == 1) & (df['low'] <= ema9_m15) & (df['close'] > ema9_m15) & (df['Lower_Wick_Ratio'] >= 0.20)).astype(int)
df['Pullback_EMA_Bear'] = ((df['EMA_9_Cross_26_Bull'] == 0) & (df['high'] >= ema9_m15) & (df['close'] < ema9_m15) & (df['Upper_Wick_Ratio'] >= 0.20)).astype(int)

# 4 Fitur Tambahan H1 Causal (Untuk Model 69)
h1_c_prev = df_h1['close'].shift(1); h1_o_prev = df_h1['open'].shift(1)
df_h1_loc['H1_Bar_Return'] = (h1_c_prev - h1_o_prev) / (h1_o_prev + 1e-9)
ema9_h1 = h1_c_prev.ewm(span=9, adjust=False).mean()
df_h1_loc['H1_Dist_EMA9'] = (h1_c_prev - ema9_h1) / (h1_c_prev + 1e-9)
is_bear_h1 = (h1_c_prev < h1_o_prev).astype(int); is_bull_h1 = (h1_c_prev > h1_o_prev).astype(int)
df_h1_loc['Consecutive_Bear_H1'] = is_bear_h1.groupby((is_bear_h1 != is_bear_h1.shift()).cumsum()).cumsum()
df_h1_loc['Consecutive_Bull_H1'] = is_bull_h1.groupby((is_bull_h1 != is_bull_h1.shift()).cumsum()).cumsum()
for c in ['H1_Bar_Return', 'H1_Dist_EMA9', 'Consecutive_Bear_H1', 'Consecutive_Bull_H1']:
    df[c] = df_h1_loc[c].reindex(df.index, method='ffill').fillna(0)

FEATURES_65 = [
    'Body_Ratio', 'Lower_Wick_Ratio', 'Upper_Wick_Ratio',
    'FVG_Bull', 'FVG_Bear', 'Dist_Support', 'Dist_Resistance',
    'BOS_Bull', 'BOS_Bear', 'CHoCH_Bull', 'CHoCH_Bear',
    'Liquidity_Sweep_High', 'Liquidity_Sweep_Low',
    'Order_Block_Bull', 'Order_Block_Bear',
    'Fibo_Pos_100', 'Fibo_Dist_382', 'Fibo_Dist_500', 'Fibo_Dist_618',
    'RSI_14', 'BB_Bandwidth', 'BB_Pos',
    'XAU_Return_1', 'XAU_Return_3', 'XAU_Return_5',
    'Consecutive_Bull', 'Consecutive_Bear',
    'ATR_14', 'ADX_14', 'Volume_Ratio', 'Swing_High_20',
    'Zone_A_Bounce_Bull', 'Zone_A_Bounce_Bear',
    'Zone_B_Prox_Bull', 'Zone_B_Prox_Bear',
    'Zone_Clearance_Safe_Bull', 'Zone_Clearance_Safe_Bear',
    'EMA_9_Cross_26_Bull', 'Dist_EMA9_M15', 'Dist_EMA26_M15', 'Spread_EMA_9_26',
    'Pullback_EMA_Bull', 'Pullback_EMA_Bear',
    'DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return',
    'DXY_Dist_Resistance', 'DXY_Dist_Support',
    'DXY_At_Supply_POI', 'DXY_At_Demand_POI',
    'DXY_RSI_14', 'DXY_BOS_Bull', 'DXY_BOS_Bear',
    'SMT_Divergence_Bull', 'SMT_Divergence_Bear',
    'Trend_H1_Bull', 'Trend_H1_Strong', 'H1_Dist_EMA50',
    'Trend_H4_Bull', 'Trend_H4_Strong', 'H4_Dist_EMA50',
    'Is_NFP_Week', 'Is_CPI_Day', 'Is_FOMC_Week'
]
NEW_H1_FEATS = ['H1_Bar_Return', 'H1_Dist_EMA9', 'Consecutive_Bear_H1', 'Consecutive_Bull_H1']
FEATURES_69 = FEATURES_65 + NEW_H1_FEATS

df['Target_Dir'] = (df['close'].shift(-5) > df['close']).astype(int)
df_clean = df.dropna(subset=FEATURES_69 + ['Target_Dir']).copy()

test_len = 5000
train_df = df_clean.iloc[:-test_len].copy()
test_df  = df_clean.iloc[-test_len:].copy()

# 1. Model A: Status Quo Berjalan
model_a = joblib.load(os.path.join(BASE_DIR, "model_m15_zone_integrated_50.pkl"))

# 2. Model B: 65 Fitur Disesuaikan (Balanced Weights, SAMA PERSIS 65 FITUR)
model_b = LGBMClassifier(
    n_estimators=400, learning_rate=0.02, num_leaves=31,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
    class_weight='balanced', random_state=42, verbose=-1
)
model_b.fit(train_df[FEATURES_65].values, train_df['Target_Dir'].values)

# 3. Model C: 69 Fitur Enhanced (Balanced Weights + 4 H1 Causal)
model_c = LGBMClassifier(
    n_estimators=400, learning_rate=0.02, num_leaves=31,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
    class_weight='balanced', random_state=42, verbose=-1
)
model_c.fit(train_df[FEATURES_69].values, train_df['Target_Dir'].values)

# Simulasi Finansial
SPREAD_SLIPPAGE = 0.30

def test_model(clf, feat_list, name):
    probs = clf.predict_proba(test_df[feat_list].values)
    pu = probs[:, 1] * 100.0; pd_ = probs[:, 0] * 100.0
    
    trades = []; active_pos = None; balance = 500.0
    equity = [balance]
    
    for i in range(len(test_df) - 1):
        row = test_df.iloc[i]
        next_row = test_df.iloc[i+1]
        h_price = next_row['high']; l_price = next_row['low']
        
        if active_pos is not None:
            active_pos['bars'] += 1
            pt = active_pos['type']; ep = active_pos['ep']; sl = active_pos['sl']; tp = active_pos['tp']
            cfloat = (h_price - ep)*1.0 - SPREAD_SLIPPAGE if pt == 'BUY' else (ep - l_price)*1.0 - SPREAD_SLIPPAGE
            if cfloat > active_pos['peak']: active_pos['peak'] = cfloat
            
            # Trailing Skripsi
            if active_pos['peak'] >= 2.50: sl = max(sl, ep + 0.20) if pt == 'BUY' else min(sl, ep - 0.20)
            if active_pos['peak'] >= 4.50: sl = max(sl, ep + 2.00) if pt == 'BUY' else min(sl, ep - 2.00)
            active_pos['sl'] = sl
            
            closed = False; pnl = 0.0
            if pt == 'BUY':
                if h_price >= tp: closed = True; pnl = (tp - ep)*1.0 - SPREAD_SLIPPAGE
                elif l_price <= sl: closed = True; pnl = (sl - ep)*1.0 - SPREAD_SLIPPAGE
            else:
                if l_price <= tp: closed = True; pnl = (ep - tp)*1.0 - SPREAD_SLIPPAGE
                elif h_price >= sl: closed = True; pnl = (ep - sl)*1.0 - SPREAD_SLIPPAGE
                
            if not closed and active_pos['bars'] >= 5:
                closed = True
                xp = next_row['close']
                pnl = (xp - ep)*1.0 - SPREAD_SLIPPAGE if pt == 'BUY' else (ep - xp)*1.0 - SPREAD_SLIPPAGE
                
            if closed:
                balance += pnl; equity.append(balance)
                trades.append({"pnl": pnl, "type": pt})
                active_pos = None
                continue
                
        if active_pos is None:
            p_u = pu[i]; p_d = pd_[i]
            sig = None
            if p_u >= 60.0 and p_u > p_d: sig = 'BUY'; tp_d = 11.0 if p_u >= 65.0 else 8.5; sl_d = 6.5
            elif p_d >= 60.0 and p_d > p_u: sig = 'SELL'; tp_d = 11.0 if p_d >= 65.0 else 8.5; sl_d = 6.5
            
            if sig is not None:
                ep = next_row['open']
                sl_p = ep - sl_d if sig == 'BUY' else ep + sl_d
                tp_p = ep + tp_d if sig == 'BUY' else ep - tp_d
                active_pos = {"type": sig, "ep": ep, "sl": sl_p, "tp": tp_p, "bars": 0, "peak": 0.0}
                
    tdf = pd.DataFrame(trades)
    n_tr = len(tdf)
    if n_tr == 0: return {}
    wins = tdf[tdf['pnl'] > 0.25]
    beps = tdf[(tdf['pnl'] >= 0.0) & (tdf['pnl'] <= 0.25)]
    loss = tdf[tdf['pnl'] < 0.0]
    n_dec = len(wins) + len(loss)
    wr = len(wins) / n_dec * 100.0 if n_dec > 0 else 0.0
    tot_pnl = tdf['pnl'].sum()
    gw = wins['pnl'].sum() + beps['pnl'].sum()
    gl = abs(loss['pnl'].sum())
    pf = gw / gl if gl > 0 else 99.0
    eq = np.array(equity)
    pk = np.maximum.accumulate(eq)
    dd = abs((eq - pk).min())
    buy_tr = len(tdf[tdf['type'] == 'BUY'])
    sel_tr = len(tdf[tdf['type'] == 'SELL'])
    
    return {
        "name": name,
        "pnl": round(tot_pnl, 2),
        "roc": round((tot_pnl / 500.0)*100, 2),
        "trades": n_tr,
        "wr": round(wr, 2),
        "pf": round(pf, 2),
        "dd": round(dd, 2),
        "buy": buy_tr,
        "sell": sel_tr,
        "buy_pct": round(buy_tr / n_tr * 100, 1),
        "sell_pct": round(sel_tr / n_tr * 100, 1)
    }

r_a = test_model(model_a, FEATURES_65, "1. Skripsi 65F Status Quo")
r_b = test_model(model_b, FEATURES_65, "2. Skripsi 65F Balanced Retrained")
r_c = test_model(model_c, FEATURES_69, "3. Skripsi 69F Enhanced (H1 Causal)")

print("\n" + "="*115)
print("HASIL KOMPARASI KONTROL (5.000 CANDLE M15 OOS / ~2.5 BULAN)")
print("="*115)
for r in [r_a, r_b, r_c]:
    print(f"{r['name']:<38} | PnL: ${r['pnl']:>7.2f} ({r['roc']:>5.1f}%) | Tr: {r['trades']:>4} | WR: {r['wr']:>5.1f}% | PF: {r['pf']:>4.2f} | MaxDD: ${r['dd']:>6.2f} | BUY: {r['buy_pct']}% / SELL: {r['sell_pct']}%")
print("="*115)
