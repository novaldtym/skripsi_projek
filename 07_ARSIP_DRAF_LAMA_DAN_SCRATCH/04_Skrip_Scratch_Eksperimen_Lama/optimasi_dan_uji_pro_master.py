import sys, os, warnings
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
print("📥 Mengambil 20.000 Candle M15, 6.000 H1, 2.000 H4, 500 D1...")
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
from Eksekusi_Otomatis_Trading_Bot_M15_PRO import extract_77_features, FEATURES_89

# Ekstraksi Base PRO
df_pro = extract_77_features(df, df_h1, df_h4, df_dxy)

# 1. PERBAIKI SMC YANG MATI
ema50_m15 = df_pro['close'].ewm(span=50, adjust=False).mean()
sw_hi = df_pro['Swing_High_20']; sw_lo = df_pro['Swing_Low_20']
df_pro['CHoCH_Bull'] = ((df_pro['close'] > sw_hi) & (df_pro['close'].shift(5) < ema50_m15)).astype(int)
df_pro['CHoCH_Bear'] = ((df_pro['close'] < sw_lo) & (df_pro['close'].shift(5) > ema50_m15)).astype(int)
df_pro['BOS_Bull']   = ((df_pro['close'] > sw_hi) & (df_pro['Volume_Ratio'] >= 1.2)).astype(int)
df_pro['BOS_Bear']   = ((df_pro['close'] < sw_lo) & (df_pro['Volume_Ratio'] >= 1.2)).astype(int)
df_pro['SMT_Divergence_Bull'] = ((df_pro['XAU_Return_3'] > 0) & (df_pro['DXY_Return_3'] > 0)).astype(int)
df_pro['SMT_Divergence_Bear'] = ((df_pro['XAU_Return_3'] < 0) & (df_pro['DXY_Return_3'] < 0)).astype(int)

# 2. FITUR TOP-DOWN MACRO INSTITUSIONAL (D1, H4, M15 Channel 400) - Causal Zero-Leakage
d1_src = df_d1.shift(1)
d1_hi_20 = d1_src['high'].rolling(20, min_periods=1).max()
d1_lo_20 = d1_src['low'].rolling(20, min_periods=1).min()
d1_pos   = (d1_src['close'] - d1_lo_20) / ((d1_hi_20 - d1_lo_20) + 1e-6)
df_pro['Macro_D1_Pos']             = d1_pos.reindex(df.index, method='ffill').fillna(0.5)
d1_hi_m15 = d1_hi_20.reindex(df.index, method='ffill').fillna(method='bfill')
d1_lo_m15 = d1_lo_20.reindex(df.index, method='ffill').fillna(method='bfill')
df_pro['Dist_Macro_D1_Resistance'] = (d1_hi_m15 - df_pro['close']) / (df_pro['close'] + 1e-6)
df_pro['Dist_Macro_D1_Support']    = (df_pro['close'] - d1_lo_m15) / (df_pro['close'] + 1e-6)

h4_src = df_h4.shift(1)
h4_hi_20 = h4_src['high'].rolling(20, min_periods=1).max()
h4_lo_20 = h4_src['low'].rolling(20, min_periods=1).min()
df_pro['Macro_H4_Pos'] = ((h4_src['close'] - h4_lo_20) / ((h4_hi_20 - h4_lo_20) + 1e-6)).reindex(df.index, method='ffill').fillna(0.5)

sw_hi_400 = df_pro['high'].shift(1).rolling(400, min_periods=1).max()
sw_lo_400 = df_pro['low'].shift(1).rolling(400, min_periods=1).min()
df_pro['Channel_400_Pos'] = (df_pro['close'] - sw_lo_400) / ((sw_hi_400 - sw_lo_400) + 1e-6)

# 3. FITUR KONTINU INSTITUSIONAL BARU (MENGGANTIKAN BINER MATI)
df_pro['Absorption_Supply_Score'] = (df_pro['Volume_Ratio'] * (df_pro['Upper_Wick_Ratio'] ** 2)) / (df_pro['Dist_Resistance'] + 0.0005)
df_pro['Absorption_Demand_Score'] = (df_pro['Volume_Ratio'] * (df_pro['Lower_Wick_Ratio'] ** 2)) / (df_pro['Dist_Support'] + 0.0005)
df_pro['Candle_Shock_Ratio']      = (df_pro['high'] - df_pro['low']) / (df_pro['ATR_14'] + 1e-6)
df_pro['Channel_Convergence_Abs'] = df_pro['Channel_Convergence'].abs()
df_pro['Slanted_Breakout_Bull']   = np.maximum(0.0, df_pro['Dist_Slanted_Support'])
df_pro['Slanted_Breakout_Bear']   = np.maximum(0.0, df_pro['Dist_Slanted_Resistance'])
df_pro['D1_Trend_Slope']          = df_pro['Macro_D1_Pos'].diff(5).fillna(0)

# REKAYASA MODEL PRO 89F ENHANCED (PERSIS 89 FITUR MUTLAK):
# Gantikan 12 Fitur Biner Mati/Derau dengan 12 Fitur Kontinu Institusional & Macro:
# Fitur yang dibuang (12 Fitur):
DEAD_OR_NOISY_12 = [
    'Is_NFP_Week', 'Is_CPI_Day', 'Is_FOMC_Week',                    # 3 Fitur Kalender (0 split)
    'Stoch_RSI_Overbought', 'Stoch_RSI_Oversold',                   # 2 Fitur Biner Redundan (0-3 split)
    'Stoch_RSI_Cross_Bear', 'Stoch_RSI_Cross_Bull',                 # 2 Fitur Biner Jarang (6-11 split)
    'Shockwave_Crash_12', 'Shockwave_Pump_12',                      # 2 Fitur Biner Jarang (9-29 split)
    'Absorption_Supply_Bear', 'Absorption_Demand_Bull',             # 2 Fitur Biner Mati (0-3 split)
    'Is_Rising_Wedge'                                              # 1 Fitur Biner Derau (26 split)
]

# 12 Fitur Pengganti Berkualitas Tinggi (Kontinu & Berbobot Tinggi):
REPLACEMENT_POWER_12 = [
    'Macro_D1_Pos',                 # Posisi Harga di Rentang Daily (20 Hari)
    'Dist_Macro_D1_Resistance',     # Jarak ke Resisten Daily
    'Dist_Macro_D1_Support',        # Jarak ke Support Daily
    'Macro_H4_Pos',                 # Posisi Harga di Rentang H4
    'Channel_400_Pos',              # Posisi Kanal M15 100-Jam (400 Lilin)
    'Absorption_Supply_Score',      # Skor Kontinu Tekanan Jual Institusional
    'Absorption_Demand_Score',      # Skor Kontinu Serapan Beli Institusional
    'Candle_Shock_Ratio',           # Rasio Volatilitas Kejutan terhadap ATR
    'Channel_Convergence_Abs',      # Besaran Konvergensi Baji / Segitiga
    'Slanted_Breakout_Bull',        # Intensitas Penembusan Resisten Kanal Miring
    'Slanted_Breakout_Bear',        # Intensitas Penembusan Support Kanal Miring
    'D1_Trend_Slope'                # Kemiringan Momentum Daily 5 Hari
]

FEATS_PRO_89_ENHANCED = [f for f in FEATURES_89 if f not in DEAD_OR_NOISY_12] + REPLACEMENT_POWER_12
assert len(FEATS_PRO_89_ENHANCED) == 89, f"Jumlah fitur bukan 89! ({len(FEATS_PRO_89_ENHANCED)})"

# Triple Barrier Generator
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

y_tr_8 = make_tb_3class(df_pro.iloc[:-5000], tp_v=6.50, sl_v=6.50, horizon=8)
y_te_8 = make_tb_3class(df_pro.iloc[-5000:], tp_v=6.50, sl_v=6.50, horizon=8)

y_tr_10 = make_tb_3class(df_pro.iloc[:-5000], tp_v=7.50, sl_v=6.50, horizon=10)
y_te_10 = make_tb_3class(df_pro.iloc[-5000:], tp_v=7.50, sl_v=6.50, horizon=10)

def evaluate_model(feats, y_tr, y_te, tp_val=6.50, sl_val=6.50, horizon=8, thresh=0.52, name="Model", trailing_mode="standard"):
    tr = df_pro.iloc[:-5000]; te = df_pro.iloc[-5000:]
    clf = LGBMClassifier(n_estimators=300, learning_rate=0.02, num_leaves=31, subsample=0.8, colsample_bytree=0.8, class_weight='balanced', random_state=42, verbose=-1, objective='multiclass', num_class=3)
    clf.fit(tr[feats].values, y_tr)
    probs = clf.predict_proba(te[feats].values)
    
    c = te['close'].values; h = te['high'].values; l = te['low'].values
    n = len(c); lot = 0.01; lot_mul = lot / 0.01; fric_usd = 0.35 * lot_mul
    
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
        t1 = False; t2 = False; t3 = False; pnl_m = 0.0
        
        for s in range(1, horizon + 1):
            hi = h[i+s]; lo = l[i+s]; held = s
            if sig == "BUY":
                fl = hi - p0
                if trailing_mode == "pro_multi_tier":
                    if fl >= 6.00 and not t3: cur_sl = max(cur_sl, p0 + 4.00); t3 = True
                    elif fl >= 4.00 and not t2: cur_sl = max(cur_sl, p0 + 2.00); t2 = True
                    elif fl >= 2.50 and not t1: cur_sl = max(cur_sl, p0 + 0.40); t1 = True
                else:
                    if fl >= 4.50 and not t2: cur_sl = max(cur_sl, p0 + 2.50); t2 = True
                    elif fl >= 2.50 and not t1 and not t2: cur_sl = max(cur_sl, p0 + 0.30); t1 = True
                if hi >= cur_tp: pnl_m = tp_val; break
                elif lo <= cur_sl: pnl_m = cur_sl - p0; break
            else:
                fl = p0 - lo
                if trailing_mode == "pro_multi_tier":
                    if fl >= 6.00 and not t3: cur_sl = min(cur_sl, p0 - 4.00); t3 = True
                    elif fl >= 4.00 and not t2: cur_sl = min(cur_sl, p0 - 2.00); t2 = True
                    elif fl >= 2.50 and not t1: cur_sl = min(cur_sl, p0 - 0.40); t1 = True
                else:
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
    if n_t == 0: return None
    wr = (len(tdf[tdf > 0]) / n_t) * 100
    pf = tdf[tdf > 0].sum() / (abs(tdf[tdf <= 0].sum()) + 1e-6)
    first_100 = tdf.iloc[:100]
    cum = tdf.cumsum()
    max_dd = (np.maximum.accumulate(cum) - cum).max()
    t_day = n_t / 52.0
    
    return {
        "name": name, "n_feats": len(feats), "trades": n_t, "t_day": t_day,
        "wr": wr, "pf": pf, "max_dd": max_dd, "pnl_100": first_100.sum(),
        "tot_pnl": tdf.sum(), "clf": clf
    }

print("\n" + "="*145)
print("BENCHMARK HEAD-TO-HEAD: PRO 89F STATUS QUO vs PRO 89F ENHANCED (LOT 0.01 / FRIKSI $0.35 / OOS 5.000 CANDLE)")
print("="*145)
print(f"{'Konfigurasi Model':<55} | {'Fitur':<6} | {'Trd/Hr':<7} | {'WR (%)':<7} | {'PF':<6} | {'Max DD':<8} | {'PnL 100':<10} | {'PnL 52 Hr':<12}")
print("-" * 145)

scenarios = [
    # 1. Status Quo Lama
    (FEATURES_89, y_tr_8, y_te_8, 6.50, 6.50, 8, 0.52, "1. PRO 89F Status Quo (Lama - Thresh 52%)", "standard"),
    (FEATURES_89, y_tr_8, y_te_8, 6.50, 6.50, 8, 0.50, "2. PRO 89F Status Quo (Lama - Thresh 50%)", "standard"),
    (FEATURES_89, y_tr_8, y_te_8, 6.50, 6.50, 8, 0.45, "3. PRO 89F Status Quo (Lama - Thresh 45%)", "standard"),
    (FEATURES_89, y_tr_8, y_te_8, 6.50, 6.50, 8, 0.40, "4. PRO 89F Status Quo (Lama - Thresh 40%)", "standard"),
    
    # 2. PRO 89F Enhanced (Persis 89 Fitur, Substitusi Cerdas Kontinu + Macro)
    (FEATS_PRO_89_ENHANCED, y_tr_8, y_te_8, 6.50, 6.50, 8, 0.52, "5. PRO 89F Enhanced (Thresh 52% / TP 6.5 / SL 6.5)", "standard"),
    (FEATS_PRO_89_ENHANCED, y_tr_8, y_te_8, 6.50, 6.50, 8, 0.50, "6. PRO 89F Enhanced (Thresh 50% / TP 6.5 / SL 6.5)", "standard"),
    (FEATS_PRO_89_ENHANCED, y_tr_8, y_te_8, 6.50, 6.50, 8, 0.45, "7. PRO 89F Enhanced (Thresh 45% / TP 6.5 / SL 6.5)", "standard"),
    (FEATS_PRO_89_ENHANCED, y_tr_8, y_te_8, 6.50, 6.50, 8, 0.40, "8. PRO 89F Enhanced (Thresh 40% / TP 6.5 / SL 6.5)", "standard"),
    
    # 3. PRO 89F Enhanced dengan Multi-Tier Trailing Eksklusif PRO
    (FEATS_PRO_89_ENHANCED, y_tr_8, y_te_8, 7.50, 6.50, 8, 0.50, "9. PRO 89F Enhanced (Thresh 50% / TP 7.5 / Multi-Tier)", "pro_multi_tier"),
    (FEATS_PRO_89_ENHANCED, y_tr_8, y_te_8, 8.50, 6.50, 8, 0.50, "10. PRO 89F Enhanced (Thresh 50% / TP 8.5 / Multi-Tier)", "pro_multi_tier"),
    (FEATS_PRO_89_ENHANCED, y_tr_8, y_te_8, 7.50, 6.50, 8, 0.45, "11. PRO 89F Enhanced (Thresh 45% / TP 7.5 / Multi-Tier)", "pro_multi_tier"),
]

for feats, ytr, yte, tp, sl, hor, th, name, tr_m in scenarios:
    res = evaluate_model(feats, ytr, yte, tp_val=tp, sl_val=sl, horizon=hor, thresh=th, name=name, trailing_mode=tr_m)
    if res:
        print(f"{res['name']:<55} | {res['n_feats']:<6} | {res['t_day']:<7.1f} | {res['wr']:<7.1f} | {res['pf']:<6.2f} | -${res['max_dd']:<6.2f} | ${res['pnl_100']:<8.2f} | ${res['tot_pnl']:<+10.2f}")
