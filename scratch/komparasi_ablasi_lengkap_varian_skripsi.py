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

# 1. Ekstraksi Dasar
df_base = extract_65_features(df, df_h1, df_h4, df_dxy)
df_pro = extract_77_features(df, df_h1, df_h4, df_dxy)

# 2. Fitur Top-Down Macro (D1, H4, M15 Channel 400, Stoch RSI)
d1_src = df_d1.shift(1)
d1_hi_20 = d1_src['high'].rolling(20, min_periods=1).max()
d1_lo_20 = d1_src['low'].rolling(20, min_periods=1).min()
d1_pos   = (d1_src['close'] - d1_lo_20) / ((d1_hi_20 - d1_lo_20) + 1e-6)
df_base['Macro_D1_Pos']             = d1_pos.reindex(df.index, method='ffill').fillna(0.5)
d1_hi_m15 = d1_hi_20.reindex(df.index, method='ffill').fillna(method='bfill')
d1_lo_m15 = d1_lo_20.reindex(df.index, method='ffill').fillna(method='bfill')
df_base['Dist_Macro_D1_Resistance'] = (d1_hi_m15 - df_base['close']) / (df_base['close'] + 1e-6)
df_base['Dist_Macro_D1_Support']    = (df_base['close'] - d1_lo_m15) / (df_base['close'] + 1e-6)

h4_src = df_h4.shift(1)
h4_hi_20 = h4_src['high'].rolling(20, min_periods=1).max()
h4_lo_20 = h4_src['low'].rolling(20, min_periods=1).min()
df_base['Macro_H4_Pos'] = ((h4_src['close'] - h4_lo_20) / ((h4_hi_20 - h4_lo_20) + 1e-6)).reindex(df.index, method='ffill').fillna(0.5)

sw_hi_400 = df_base['high'].shift(1).rolling(400, min_periods=1).max()
sw_lo_400 = df_base['low'].shift(1).rolling(400, min_periods=1).min()
df_base['Channel_400_Pos'] = (df_base['close'] - sw_lo_400) / ((sw_hi_400 - sw_lo_400) + 1e-6)

rsi = df_base['RSI_14']
rsi_lo = rsi.rolling(14, min_periods=1).min(); rsi_hi = rsi.rolling(14, min_periods=1).max()
stoch_raw = 100.0 * (rsi - rsi_lo) / ((rsi_hi - rsi_lo) + 1e-6)
df_base['Stoch_RSI_K'] = stoch_raw.rolling(3, min_periods=1).mean()
df_base['Stoch_RSI_D'] = df_base['Stoch_RSI_K'].rolling(3, min_periods=1).mean()

MACRO_FEATS_7 = [
    'Macro_D1_Pos', 'Dist_Macro_D1_Resistance', 'Dist_Macro_D1_Support',
    'Macro_H4_Pos', 'Channel_400_Pos', 'Stoch_RSI_K', 'Stoch_RSI_D'
]

# Definisi Fitur SMC yang ada di 65F
SMC_FEATS_12 = [
    'FVG_Bull', 'FVG_Bear', 'Dist_Support', 'Dist_Resistance',
    'BOS_Bull', 'BOS_Bear', 'CHoCH_Bull', 'CHoCH_Bear',
    'Liquidity_Sweep_High', 'Liquidity_Sweep_Low',
    'Order_Block_Bull', 'Order_Block_Bear'
]

# Buat salinan dengan SMC Diperbaiki
df_smc_fixed = df_base.copy()
ema50_m15 = df_smc_fixed['close'].ewm(span=50, adjust=False).mean()
sw_hi = df_smc_fixed['Swing_High_20']; sw_lo = df_smc_fixed['Swing_Low_20']
df_smc_fixed['CHoCH_Bull'] = ((df_smc_fixed['close'] > sw_hi) & (df_smc_fixed['close'].shift(5) < ema50_m15)).astype(int)
df_smc_fixed['CHoCH_Bear'] = ((df_smc_fixed['close'] < sw_lo) & (df_smc_fixed['close'].shift(5) > ema50_m15)).astype(int)
df_smc_fixed['BOS_Bull'] = ((df_smc_fixed['close'] > sw_hi) & (df_smc_fixed['Volume_Ratio'] >= 1.2)).astype(int)
df_smc_fixed['BOS_Bear'] = ((df_smc_fixed['close'] < sw_lo) & (df_smc_fixed['Volume_Ratio'] >= 1.2)).astype(int)
if 'DXY_Return_3' in df_smc_fixed.columns:
    df_smc_fixed['SMT_Divergence_Bull'] = ((df_smc_fixed['XAU_Return_3'] > 0) & (df_smc_fixed['DXY_Return_3'] > 0)).astype(int)
    df_smc_fixed['SMT_Divergence_Bear'] = ((df_smc_fixed['XAU_Return_3'] < 0) & (df_smc_fixed['DXY_Return_3'] < 0)).astype(int)

# DEFINISI 5 VARIAN MODEL SKRIPSI:
# Varian 1: Skripsi 65F Status Quo Asli (SMC Asli, 65 Fitur)
VAR_1_FEATS = list(FEATURES_65)

# Varian 2: Skripsi 65F SMC Fixed (SMC Diperbaiki, 65 Fitur)
VAR_2_FEATS = list(FEATURES_65)

# Varian 3: Skripsi 53F Tanpa SMC (12 Fitur SMC Dibuang, Murni DXY + MTF + Makro Kalender + Teknikal)
VAR_3_FEATS = [f for f in FEATURES_65 if f not in SMC_FEATS_12]
assert len(VAR_3_FEATS) == 53

# Varian 4: Skripsi 65F Substitusi Cerdas (58 Fitur Inti + 7 Fitur Top-Down Macro = 65 Fitur)
DEAD_FEATS_7 = ['Is_NFP_Week', 'Is_CPI_Day', 'Is_FOMC_Week', 'Consecutive_Bull', 'Consecutive_Bear', 'XAU_Return_3', 'XAU_Return_5']
VAR_4_FEATS = [f for f in FEATURES_65 if f not in DEAD_FEATS_7] + MACRO_FEATS_7
assert len(VAR_4_FEATS) == 65

# Varian 5: Skripsi 72F Top-Down Macro Asli (Semua 65F Asli + 7 Macro = 72 Fitur)
VAR_5_FEATS = list(FEATURES_65) + MACRO_FEATS_7
assert len(VAR_5_FEATS) == 72

# Varian 6: PRO 89F Pattern-Aware Master
VAR_6_FEATS = list(FEATURES_89)

# Dataset Split: 15.000 Train, 5.000 Test OOS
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

y_tr = make_tb_3class(df_base.iloc[:-5000])
y_te = make_tb_3class(df_base.iloc[-5000:])

def test_variant(df_source, feats, name, thresh=0.52):
    tr = df_source.iloc[:-5000]; te = df_source.iloc[-5000:]
    clf = LGBMClassifier(n_estimators=300, learning_rate=0.02, num_leaves=31, subsample=0.8, colsample_bytree=0.8, class_weight='balanced', random_state=42, verbose=-1, objective='multiclass', num_class=3)
    clf.fit(tr[feats].values, y_tr)
    probs = clf.predict_proba(te[feats].values)
    
    c = te['close'].values; h = te['high'].values; l = te['low'].values
    n = len(c); lot = 0.01; lot_mul = lot / 0.01; fric_usd = 0.35 * lot_mul
    tp_val = 6.50; sl_val = 6.50; horizon = 8
    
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
    if n_t == 0: return None
    wr = (len(tdf[tdf > 0]) / n_t) * 100
    pf = tdf[tdf > 0].sum() / (abs(tdf[tdf <= 0].sum()) + 1e-6)
    first_100 = tdf.iloc[:100]
    cum = tdf.cumsum()
    max_dd = (np.maximum.accumulate(cum) - cum).max()
    t_day = n_t / 52.0
    
    return {
        "name": name, "feats": len(feats), "trades": n_t, "t_day": t_day,
        "wr": wr, "pf": pf, "max_dd": max_dd, "pnl_100": first_100.sum(),
        "tot_pnl": tdf.sum()
    }

print("\n" + "="*145)
print(f"AUDIT ABLASI KOMPARATIF 6 VARIAN MODEL (LOT 0.01 / FRIKSI $0.35 / OOS 5.000 CANDLE / THRESH 52%)")
print("="*145)
print(f"{'No':<3} | {'Varian Model & Konfigurasi':<55} | {'Fitur':<6} | {'Trd/Hr':<7} | {'WR (%)':<7} | {'PF':<6} | {'Max DD':<8} | {'PnL 100 Trd':<12} | {'Total PnL (52 Hr)':<15}")
print("-" * 145)

variants = [
    (df_base, VAR_1_FEATS, "1. Skripsi 65F Status Quo Asli (SMC Rumus Lama)", 0.52),
    (df_smc_fixed, VAR_2_FEATS, "2. Skripsi 65F SMC Fixed (SMC Rumus Diperbaiki)", 0.52),
    (df_base, VAR_3_FEATS, "3. Skripsi 53F Tanpa SMC (Murni DXY + MTF + Makro)", 0.52),
    (df_base, VAR_4_FEATS, "4. Skripsi 65F Substitusi Cerdas (Macro D1/H4/Stoch)", 0.52),
    (df_base, VAR_5_FEATS, "5. Skripsi 72F Top-Down Macro Asli (65F + 7 Macro)", 0.52),
    (df_pro, VAR_6_FEATS, "6. PRO 89F Pattern-Aware Master (Lengkap)", 0.52),
]

for idx, (source, f_list, v_name, th) in enumerate(variants, 1):
    res = test_variant(source, f_list, v_name, thresh=th)
    if res:
        print(f"{idx:<3} | {res['name']:<55} | {res['feats']:<6} | {res['t_day']:<7.1f} | {res['wr']:<7.1f} | {res['pf']:<6.2f} | -${res['max_dd']:<6.2f} | ${res['pnl_100']:<10.2f} | ${res['tot_pnl']:+.2f} USD")

# Uji juga pada Threshold 50% untuk melihat respon keyakinan
print("\n" + "="*145)
print(f"HASIL PADA THRESHOLD 50% (LEBIH RESPONSIF / FREKUENSI LEBIH KENCANG):")
print("="*145)
print(f"{'No':<3} | {'Varian Model & Konfigurasi':<55} | {'Fitur':<6} | {'Trd/Hr':<7} | {'WR (%)':<7} | {'PF':<6} | {'Max DD':<8} | {'PnL 100 Trd':<12} | {'Total PnL (52 Hr)':<15}")
print("-" * 145)

for idx, (source, f_list, v_name, _) in enumerate(variants, 1):
    res = test_variant(source, f_list, v_name, thresh=0.50)
    if res:
        print(f"{idx:<3} | {res['name']:<55} | {res['feats']:<6} | {res['t_day']:<7.1f} | {res['wr']:<7.1f} | {res['pf']:<6.2f} | -${res['max_dd']:<6.2f} | ${res['pnl_100']:<10.2f} | ${res['tot_pnl']:+.2f} USD")

