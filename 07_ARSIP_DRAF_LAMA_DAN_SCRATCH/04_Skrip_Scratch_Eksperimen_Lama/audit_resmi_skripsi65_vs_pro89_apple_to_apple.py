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
print("📥 Mengambil 20.000 Candle M15, 6.000 H1, 2.000 H4...")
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
from Eksekusi_Otomatis_Trading_Bot_M15_PRO import extract_77_features, FEATURES_89

print("⚙️ Ekstraksi Causal Zero-Leakage: Skripsi 65F & PRO 89F...")
df_65 = extract_65_features(df, df_h1, df_h4, df_dxy)
df_89 = extract_77_features(df, df_h1, df_h4, df_dxy)

assert len(FEATURES_65) == 65, f"FEATURES_65 harus 65, tapi terhitung {len(FEATURES_65)}"
assert len(FEATURES_89) == 89, f"FEATURES_89 harus 89, tapi terhitung {len(FEATURES_89)}"
print(f"✅ Terverifikasi: Skripsi = {len(FEATURES_65)} Fitur | PRO = {len(FEATURES_89)} Fitur.")

# Dataset Split: 15.000 Train, 5.000 Test OOS (~52 hari bursa / ~2.5 bulan)
train_65 = df_65.iloc[:-5000].copy(); test_65 = df_65.iloc[-5000:].copy()
train_89 = df_89.iloc[:-5000].copy(); test_89 = df_89.iloc[-5000:].copy()

# ==============================================================================
# TARGET 1: 2-CLASS BINER KANONIKAL (T+5 Close vs Close)
# ==============================================================================
y_2c_tr = (train_65['close'].shift(-5) > train_65['close']).astype(int).values
y_2c_te = (test_65['close'].shift(-5) > test_65['close']).astype(int).values

# ==============================================================================
# TARGET 2: 3-CLASS TRIPLE-BARRIER (Path-Dependent TP/SL/Noise)
# ==============================================================================
def compute_tb_3class(dframe, tp_v=6.50, sl_v=6.50, horizon=8):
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

y_3c_tr = compute_tb_3class(train_65, tp_v=6.50, sl_v=6.50, horizon=8)
y_3c_te = compute_tb_3class(test_65, tp_v=6.50, sl_v=6.50, horizon=8)

# ------------------------------------------------------------------------------
# PELATIHAN MODEL (4 MODEL TOTAL):
# 1. Skripsi 65F (2-Class Biner)
# 2. Skripsi 65F (3-Class Triple-Barrier)
# 3. PRO 89F (2-Class Biner)
# 4. PRO 89F (3-Class Triple-Barrier)
# ------------------------------------------------------------------------------
print("🧠 Training Model 1: Skripsi 65F (2-Class Biner)...")
m_sk_2c = LGBMClassifier(n_estimators=300, learning_rate=0.02, num_leaves=31, subsample=0.8, colsample_bytree=0.8, class_weight='balanced', random_state=42, verbose=-1)
m_sk_2c.fit(train_65[FEATURES_65].values, y_2c_tr)

print("🧠 Training Model 2: Skripsi 65F (3-Class Triple-Barrier)...")
m_sk_3c = LGBMClassifier(n_estimators=300, learning_rate=0.02, num_leaves=31, subsample=0.8, colsample_bytree=0.8, class_weight='balanced', random_state=42, verbose=-1, objective='multiclass', num_class=3)
m_sk_3c.fit(train_65[FEATURES_65].values, y_3c_tr)

print("🧠 Training Model 3: PRO 89F (2-Class Biner)...")
m_pro_2c = LGBMClassifier(n_estimators=300, learning_rate=0.02, num_leaves=31, subsample=0.8, colsample_bytree=0.8, class_weight='balanced', random_state=42, verbose=-1)
m_pro_2c.fit(train_89[FEATURES_89].values, y_2c_tr)

print("🧠 Training Model 4: PRO 89F (3-Class Triple-Barrier)...")
m_pro_3c = LGBMClassifier(n_estimators=300, learning_rate=0.02, num_leaves=31, subsample=0.8, colsample_bytree=0.8, class_weight='balanced', random_state=42, verbose=-1, objective='multiclass', num_class=3)
m_pro_3c.fit(train_89[FEATURES_89].values, y_3c_tr)

# Predict Proba pada OOS
p_sk_2c = m_sk_2c.predict_proba(test_65[FEATURES_65].values)
p_sk_3c = m_sk_3c.predict_proba(test_65[FEATURES_65].values)
p_pro_2c = m_pro_2c.predict_proba(test_89[FEATURES_89].values)
p_pro_3c = m_pro_3c.predict_proba(test_89[FEATURES_89].values)

# Simulator Baku: MURNI LOT 0.01 ($0.10/pip), FRIKSI $0.35/trade ($0.20 spread + $0.15 slippage)
closes = test_65['close'].values; highs = test_65['high'].values; lows = test_65['low'].values
n = len(closes)

def run_simulation(probs, is_3class, thresh, tp_val=6.50, sl_val=6.50, horizon=8, lot=0.01, friction=0.35):
    trades = []; i = 0
    lot_mul = lot / 0.01
    fric_usd = friction * lot_mul
    
    while i < n - horizon - 1:
        sig = None
        if not is_3class:
            pu = probs[i][1]; pd_ = probs[i][0]
            if pu >= thresh and pu > pd_: sig = "BUY"
            elif pd_ >= thresh and pd_ > pu: sig = "SELL"
        else:
            pn = probs[i][0]; pb = probs[i][1]; ps = probs[i][2]
            if pb >= thresh and pb > ps and pb > pn: sig = "BUY"
            elif ps >= thresh and ps > pb and ps > pn: sig = "SELL"
            
        if sig is None:
            i += 1
            continue
            
        p0 = closes[i]; hit = None; held = 0
        cur_sl = (p0 - sl_val) if sig == "BUY" else (p0 + sl_val)
        cur_tp = (p0 + tp_val) if sig == "BUY" else (p0 - tp_val)
        t1 = False; t2 = False; pnl_m = 0.0
        
        for s in range(1, horizon + 1):
            hi = highs[i+s]; lo = lows[i+s]; held = s
            if sig == "BUY":
                fl = hi - p0
                # Trailing 2-tier standar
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
            pnl_m = (closes[i+horizon] - p0) if sig == "BUY" else (p0 - closes[i+horizon])
            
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
    # --- SKRIPSI 65F KANONIKAL ---
    (p_sk_2c, False, 0.55, 6.50, 6.50, 5, "Skripsi 65F (2-Class Biner) | Thresh 55%"),
    (p_sk_2c, False, 0.58, 6.50, 6.50, 5, "Skripsi 65F (2-Class Biner) | Thresh 58%"),
    (p_sk_2c, False, 0.60, 6.50, 6.50, 5, "Skripsi 65F (2-Class Biner) | Thresh 60%"),
    (p_sk_3c, True,  0.40, 6.50, 6.50, 8, "Skripsi 65F (3-Class Triple-Barrier) | Thresh 40%"),
    (p_sk_3c, True,  0.45, 6.50, 6.50, 8, "Skripsi 65F (3-Class Triple-Barrier) | Thresh 45%"),
    (p_sk_3c, True,  0.50, 6.50, 6.50, 8, "Skripsi 65F (3-Class Triple-Barrier) | Thresh 50%"),
    (p_sk_3c, True,  0.52, 6.50, 6.50, 8, "Skripsi 65F (3-Class Triple-Barrier) | Thresh 52%"),

    # --- PRO 89F PATTERN-AWARE MASTER ---
    (p_pro_2c, False, 0.55, 6.50, 6.50, 5, "PRO 89F (2-Class Biner) | Thresh 55%"),
    (p_pro_2c, False, 0.58, 6.50, 6.50, 5, "PRO 89F (2-Class Biner) | Thresh 58%"),
    (p_pro_2c, False, 0.60, 6.50, 6.50, 5, "PRO 89F (2-Class Biner) | Thresh 60%"),
    (p_pro_3c, True,  0.40, 6.50, 6.50, 8, "PRO 89F (3-Class Triple-Barrier) | Thresh 40%"),
    (p_pro_3c, True,  0.45, 6.50, 6.50, 8, "PRO 89F (3-Class Triple-Barrier) | Thresh 45%"),
    (p_pro_3c, True,  0.50, 6.50, 6.50, 8, "PRO 89F (3-Class Triple-Barrier) | Thresh 50%"),
    (p_pro_3c, True,  0.52, 6.50, 6.50, 8, "PRO 89F (3-Class Triple-Barrier) | Thresh 52%"),
]

print("\n" + "="*135)
print("HASIL AUDIT RESMI APPLE-TO-APPLE: SKRIPSI 65F vs PRO 89F (MURNI LOT 0.01 / FRIKSI $0.35 / OOS 5.000 CANDLE)")
print("="*135)
print(f"{'Nama Model & Arsitektur':<50} | {'Trd/Hr':<7} | {'Hari 100':<9} | {'WR (%)':<7} | {'PF':<6} | {'Max DD':<8} | {'PnL 100 Trd':<12} | {'Total PnL (52 Hr)':<15}")
print("-" * 135)

results = []
for pr, is3, th, tp, sl, hr, name in benchmarks:
    res = run_simulation(pr, is_3class=is3, thresh=th, tp_val=tp, sl_val=sl, horizon=hr, lot=0.01)
    if res:
        res['name'] = name
        results.append(res)
        print(f"{name:<50} | {res['trades_per_day']:<7.1f} | ~{res['days_to_100']:<7.1f}h | {res['wr']:<7.1f} | {res['pf']:<6.2f} | -${res['max_dd']:<6.2f} | ${res['pnl_100']:<10.2f} | ${res['tot_pnl']:+.2f} USD")

