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
print("📥 Mengambil data MT5...")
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

df_base = extract_65_features(df, df_h1, df_h4, df_dxy)
df_pro = extract_77_features(df, df_h1, df_h4, df_dxy)

# Tambahkan Fitur Macro D1/H4 ke df_base dan df_pro
d1_src = df_d1.shift(1)
d1_hi_20 = d1_src['high'].rolling(20, min_periods=1).max()
d1_lo_20 = d1_src['low'].rolling(20, min_periods=1).min()
d1_pos   = (d1_src['close'] - d1_lo_20) / ((d1_hi_20 - d1_lo_20) + 1e-6)
macro_d1_pos = d1_pos.reindex(df.index, method='ffill').fillna(0.5)
d1_hi_m15 = d1_hi_20.reindex(df.index, method='ffill').fillna(method='bfill')
d1_lo_m15 = d1_lo_20.reindex(df.index, method='ffill').fillna(method='bfill')
dist_macro_d1_res = (d1_hi_m15 - df['close']) / (df['close'] + 1e-6)
dist_macro_d1_sup = (df['close'] - d1_lo_m15) / (df['close'] + 1e-6)

h4_src = df_h4.shift(1)
h4_hi_20 = h4_src['high'].rolling(20, min_periods=1).max()
h4_lo_20 = h4_src['low'].rolling(20, min_periods=1).min()
macro_h4_pos = ((h4_src['close'] - h4_lo_20) / ((h4_hi_20 - h4_lo_20) + 1e-6)).reindex(df.index, method='ffill').fillna(0.5)

sw_hi_400 = df['high'].shift(1).rolling(400, min_periods=1).max()
sw_lo_400 = df['low'].shift(1).rolling(400, min_periods=1).min()
channel_400_pos = (df['close'] - sw_lo_400) / ((sw_hi_400 - sw_lo_400) + 1e-6)

# Inject Macro ke df_base
df_base['Macro_D1_Pos'] = macro_d1_pos
df_base['Dist_Macro_D1_Resistance'] = dist_macro_d1_res
df_base['Dist_Macro_D1_Support'] = dist_macro_d1_sup
df_base['Macro_H4_Pos'] = macro_h4_pos
df_base['Channel_400_Pos'] = channel_400_pos

rsi = df_base['RSI_14']
rsi_lo = rsi.rolling(14, min_periods=1).min(); rsi_hi = rsi.rolling(14, min_periods=1).max()
stoch_raw = 100.0 * (rsi - rsi_lo) / ((rsi_hi - rsi_lo) + 1e-6)
df_base['Stoch_RSI_K'] = stoch_raw.rolling(3, min_periods=1).mean()
df_base['Stoch_RSI_D'] = df_base['Stoch_RSI_K'].rolling(3, min_periods=1).mean()

# Inject juga ke df_pro
df_pro['Macro_D1_Pos'] = macro_d1_pos
df_pro['Dist_Macro_D1_Resistance'] = dist_macro_d1_res
df_pro['Dist_Macro_D1_Support'] = dist_macro_d1_sup
df_pro['Macro_H4_Pos'] = macro_h4_pos
df_pro['Channel_400_Pos'] = channel_400_pos

# Perbaiki SMC di df_pro juga
ema50_m15 = df_pro['close'].ewm(span=50, adjust=False).mean()
sw_hi = df_pro['Swing_High_20']; sw_lo = df_pro['Swing_Low_20']
df_pro['CHoCH_Bull'] = ((df_pro['close'] > sw_hi) & (df_pro['close'].shift(5) < ema50_m15)).astype(int)
df_pro['CHoCH_Bear'] = ((df_pro['close'] < sw_lo) & (df_pro['close'].shift(5) > ema50_m15)).astype(int)
df_pro['BOS_Bull'] = ((df_pro['close'] > sw_hi) & (df_pro['Volume_Ratio'] >= 1.2)).astype(int)
df_pro['BOS_Bear'] = ((df_pro['close'] < sw_lo) & (df_pro['Volume_Ratio'] >= 1.2)).astype(int)
df_pro['SMT_Divergence_Bull'] = ((df_pro['XAU_Return_3'] > 0) & (df_pro['DXY_Return_3'] > 0)).astype(int)
df_pro['SMT_Divergence_Bear'] = ((df_pro['XAU_Return_3'] < 0) & (df_pro['DXY_Return_3'] < 0)).astype(int)

# Triple barrier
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

y_tr = make_tb_3class(df.iloc[:-5000])
y_te = make_tb_3class(df.iloc[-5000:])

def run_sim(df_source, feats, thresh=0.52):
    tr = df_source.iloc[:-5000]; te = df_source.iloc[-5000:]
    clf = LGBMClassifier(n_estimators=300, learning_rate=0.02, num_leaves=31, subsample=0.8, colsample_bytree=0.8, class_weight='balanced', random_state=42, verbose=-1, objective='multiclass', num_class=3)
    clf.fit(tr[feats].values, y_tr)
    probs = clf.predict_proba(te[feats].values)
    
    # Train score vs test score (Cek overfitting)
    tr_probs = clf.predict_proba(tr[feats].values)
    tr_pred = tr_probs.argmax(axis=1)
    te_pred = probs.argmax(axis=1)
    acc_tr = (tr_pred == y_tr).mean() * 100.0
    acc_te = (te_pred == y_te).mean() * 100.0
    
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
        "n_feats": len(feats), "trades": n_t, "t_day": t_day,
        "wr": wr, "pf": pf, "max_dd": max_dd, "pnl_100": first_100.sum(),
        "tot_pnl": tdf.sum(), "acc_tr": acc_tr, "acc_te": acc_te, "clf": clf
    }

# 1. Benchmark Skripsi 65F Substitusi Cerdas
DEAD_FEATS_7 = ['Is_NFP_Week', 'Is_CPI_Day', 'Is_FOMC_Week', 'Consecutive_Bull', 'Consecutive_Bear', 'XAU_Return_3', 'XAU_Return_5']
MACRO_FEATS_7 = ['Macro_D1_Pos', 'Dist_Macro_D1_Resistance', 'Dist_Macro_D1_Support', 'Macro_H4_Pos', 'Channel_400_Pos', 'Stoch_RSI_K', 'Stoch_RSI_D']
FEATS_SKRIPSI_65_CERDAS = [f for f in FEATURES_65 if f not in DEAD_FEATS_7] + MACRO_FEATS_7

# 2. PRO 89F Asli (Status Quo saat ini)
FEATS_PRO_89_ASLI = list(FEATURES_89)

# 3. PRO Eksperimen A: PRO 89F dengan SMC Fixed
FEATS_PRO_89_SMC_FIXED = list(FEATURES_89)

# 4. PRO Eksperimen B: PRO 89F + Macro D1/H4 (Total 94 Fitur)
FEATS_PRO_94 = list(FEATURES_89) + ['Macro_D1_Pos', 'Dist_Macro_D1_Resistance', 'Dist_Macro_D1_Support', 'Macro_H4_Pos', 'Channel_400_Pos']

# 5. PRO Eksperimen C: PRO Pembersihan Noise (Eliminasi fitur mati & biner jarang: 8 biner institusional & 4 biner pola + inject Macro D1/H4)
# Pertahankan Continuous Geometris (Double Top/Bottom, Convergence, Slanted Res/Sup, Slopes) dan Rejection Index
PRO_DEAD_NOISE = [
    'Is_NFP_Week', 'Is_CPI_Day', 'Is_FOMC_Week', 'Consecutive_Bull', 'Consecutive_Bear',
    'Stoch_RSI_Overbought', 'Stoch_RSI_Oversold', 'Stoch_RSI_Cross_Bear', 'Stoch_RSI_Cross_Bull',
    'Shockwave_Crash_12', 'Shockwave_Pump_12', 'Absorption_Supply_Bear', 'Absorption_Demand_Bull',
    'Is_Rising_Wedge', 'Is_Falling_Wedge', 'Is_Ascending_Channel', 'Is_Descending_Channel'
]
FEATS_PRO_CLEAN = [f for f in FEATURES_89 if f not in PRO_DEAD_NOISE] + ['Macro_D1_Pos', 'Dist_Macro_D1_Resistance', 'Dist_Macro_D1_Support', 'Macro_H4_Pos', 'Channel_400_Pos']

print("\n" + "="*145)
print("HASIL KOMPARASI PERBAIKAN ARSITEKTUR PRO (LOT 0.01 / FRIKSI $0.35 / OOS 5.000 CANDLE / THRESH 52%)")
print("="*145)
print(f"{'Varian Model':<50} | {'Fitur':<6} | {'Trd/Hr':<7} | {'WR (%)':<7} | {'PF':<6} | {'Max DD':<8} | {'PnL 100':<10} | {'PnL 52 Hr':<12} | {'Tr Acc':<7} | {'Te Acc':<7}")
print("-" * 145)

tests = [
    ("Skripsi 65F Substitusi Cerdas (Pemenang Skripsi)", df_base, FEATS_SKRIPSI_65_CERDAS),
    ("PRO 89F Asli (Status Quo yang dikeluhkan)", df_pro, FEATS_PRO_89_ASLI),
    ("PRO 94F (+ 5 Fitur Macro D1/H4)", df_pro, FEATS_PRO_94),
    (f"PRO Refined Clean ({len(FEATS_PRO_CLEAN)} Fitur: Buang Noise + Inject Macro)", df_pro, FEATS_PRO_CLEAN)
]

for name, dframe, f_list in tests:
    r = run_sim(dframe, f_list, thresh=0.52)
    if r:
        print(f"{name:<50} | {r['n_feats']:<6} | {r['t_day']:<7.1f} | {r['wr']:<7.1f} | {r['pf']:<6.2f} | -${r['max_dd']:<6.2f} | ${r['pnl_100']:<8.2f} | ${r['tot_pnl']:<+10.2f} | {r['acc_tr']:<6.1f}% | {r['acc_te']:<6.1f}%")

print("\n" + "="*145)
print("PADA THRESHOLD 50% (FREKUENSI KENCANG):")
print("="*145)
print(f"{'Varian Model':<50} | {'Fitur':<6} | {'Trd/Hr':<7} | {'WR (%)':<7} | {'PF':<6} | {'Max DD':<8} | {'PnL 100':<10} | {'PnL 52 Hr':<12} | {'Tr Acc':<7} | {'Te Acc':<7}")
print("-" * 145)

for name, dframe, f_list in tests:
    r = run_sim(dframe, f_list, thresh=0.50)
    if r:
        print(f"{name:<50} | {r['n_feats']:<6} | {r['t_day']:<7.1f} | {r['wr']:<7.1f} | {r['pf']:<6.2f} | -${r['max_dd']:<6.2f} | ${r['pnl_100']:<8.2f} | ${r['tot_pnl']:<+10.2f} | {r['acc_tr']:<6.1f}% | {r['acc_te']:<6.1f}%")
