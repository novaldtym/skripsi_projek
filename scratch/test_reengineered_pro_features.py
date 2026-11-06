import sys
import os
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.append(BASE_DIR)

from Eksekusi_Otomatis_Trading_Bot import extract_50_features, FEATURES_65
from Eksekusi_Otomatis_Trading_Bot_M15_PRO import extract_77_features, FEATURES_89

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
mt5.initialize(path=MT5_PATH)
r_m15 = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 25000)
r_h1  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1, 0, 8000)
r_h4  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4, 0, 2500)
r_d1  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_D1, 0, 600)
r_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 25000)
mt5.shutdown()

df_m = pd.DataFrame(r_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(r_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(r_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_d = pd.DataFrame(r_d1); df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
df_x = pd.DataFrame(r_dxy); df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

print("1. Ekstraksi Dasar Fitur...")
df_raw_pro = extract_77_features(df_m, df_1, df_4, df_x, df_d)

# -------------------------------------------------------------------------
# RE-ENGINEERING 24 FITUR PRO AGAR MATEMATIS BERSIH & TIDAK KOPONG
# -------------------------------------------------------------------------
print("2. Rekayasa Ulang Fitur Geometris & Pola Menjadi Skala-Invarian Kontinu...")
df = df_raw_pro.copy()

atr = df['ATR_14'] + 1e-6
closes = df['close']
highs  = df['high']
lows   = df['low']

# A. Regresi Saluran Berskala ATR (Bukan Harga Dolar Mentah)
lookback_pat = 30
x_pat = np.arange(lookback_pat)
x_m = x_pat.mean()
x_v = ((x_pat - x_m)**2).sum()
w_p = (x_pat - x_m) / x_v

s_high = pd.Series(highs.values, index=df.index).rolling(lookback_pat).apply(lambda y: np.dot(y, w_p), raw=True).fillna(0)
s_low  = pd.Series(lows.values, index=df.index).rolling(lookback_pat).apply(lambda y: np.dot(y, w_p), raw=True).fillna(0)

# 1-2. Kemiringan Saluran per Satuan ATR (Invarian di harga emas berapapun)
df['Slope_Upper_Channel'] = s_high / atr
df['Slope_Lower_Channel'] = s_low / atr

# 3. Konvergensi/Divergensi Saluran (Deteksi Baji & Segitiga Berskala ATR)
df['Channel_Convergence'] = (s_high - s_low) / atr
df['Channel_Convergence_Abs'] = df['Channel_Convergence'].abs()

# 4. Posisi Saluran Linear Non-Inversi (Dijamin Positif dengan Standar Deviasi)
sma30 = closes.rolling(lookback_pat).mean()
std30 = closes.rolling(lookback_pat).std().fillna(1.0)
upper_env = sma30 + (1.5 * std30)
lower_env = sma30 - (1.5 * std30)
env_width = (upper_env - lower_env) + 1e-6

df['Slanted_Channel_Pos']     = np.clip((closes - lower_env) / env_width, -0.2, 1.2)
df['Dist_Slanted_Support']    = (closes - lower_env) / atr
df['Dist_Slanted_Resistance'] = (upper_env - closes) / atr

# 5-7. Kekuatan Pola Kontinu (Menggantikan Biner 0/1 Semu)
df['Is_Ascending_Channel']  = np.maximum(0.0, np.minimum(df['Slope_Upper_Channel'], df['Slope_Lower_Channel']))
df['Is_Descending_Channel'] = np.maximum(0.0, -np.maximum(df['Slope_Upper_Channel'], df['Slope_Lower_Channel']))
df['Is_Falling_Wedge']      = np.maximum(0.0, -df['Slope_Upper_Channel']) * np.maximum(0.0, -df['Channel_Convergence'])

# 8-9. Double Top & Bottom dengan Konfirmasi Rejection Wick
sh_recent = pd.Series(highs.values, index=df.index).shift(1).rolling(10).max()
sh_prior  = pd.Series(highs.values, index=df.index).shift(11).rolling(10).max()
dt_delta  = (sh_recent - sh_prior).abs() / atr
df['Double_Top_Delta'] = np.clip(1.0 / (dt_delta + 0.2) * df['Upper_Wick_Ratio'], 0.0, 5.0)

sl_recent = pd.Series(lows.values, index=df.index).shift(1).rolling(10).min()
sl_prior  = pd.Series(lows.values, index=df.index).shift(11).rolling(10).min()
db_delta  = (sl_recent - sl_prior).abs() / atr
df['Double_Bottom_Delta'] = np.clip(1.0 / (db_delta + 0.2) * df['Lower_Wick_Ratio'], 0.0, 5.0)

# 10-11. Skor Absorpsi Institusional Murni (Volume x Wick x Arah Lilin)
is_bear = (closes < df['open']).astype(int)
is_bull = (closes > df['open']).astype(int)
df['Absorption_Supply_Score'] = df['Volume_Ratio'] * df['Upper_Wick_Ratio'] * is_bear
df['Absorption_Demand_Score'] = df['Volume_Ratio'] * df['Lower_Wick_Ratio'] * is_bull

df['Candle_Shock_Ratio']    = (highs - lows) / atr
df['Slanted_Breakout_Bull'] = np.maximum(0.0, (closes - upper_env) / atr)
df['Slanted_Breakout_Bear'] = np.maximum(0.0, (lower_env - closes) / atr)

# 12-14. Siklus Waktu Alami (Model Belajar Sendiri Tanpa Filter If-Else Jam)
hours = df.index.hour
df['Hour_Sin'] = np.sin(2 * np.pi * hours / 24.0)
df['Hour_Cos'] = np.cos(2 * np.pi * hours / 24.0)
atr_mean_24h = atr.rolling(96, min_periods=1).mean()
df['Session_Liquidity_Ratio'] = df['Volume_Ratio'] * (atr / (atr_mean_24h + 1e-6))

# B. Integrasikan 8 Fitur Trader POV
sw_hi_96 = highs.shift(1).rolling(96, min_periods=1).max()
sw_lo_96 = lows.shift(1).rolling(96, min_periods=1).min()
sw_range_96 = (sw_hi_96 - sw_lo_96) + 1e-6
df['Range_24H_Ratio']  = sw_range_96 / closes
df['Dist_24H_High']    = (sw_hi_96 - closes) / closes
df['Dist_24H_Low']     = (closes - sw_lo_96) / closes

sw_hi_480 = highs.shift(1).rolling(480, min_periods=1).max()
sw_lo_480 = lows.shift(1).rolling(480, min_periods=1).min()
df['Weekly_Range_Pos'] = (closes - sw_lo_480) / ((sw_hi_480 - sw_lo_480) + 1e-6)

ema9 = closes.ewm(span=9, adjust=False).mean()
df['Overextension_EMA9']     = (closes - ema9) / atr
df['Candle_Shock_Expansion'] = (highs - lows) / atr
df['ATR_Compression_Ratio'] = atr / (atr_mean_24h + 1e-6)
df['Box_Range_20_Points']   = (df['Swing_High_20'] - df['Swing_Low_20'])

# -------------------------------------------------------------------------
# DAFTAR FITUR PRO 89F BARU (100% BERSIH, BERBOBOT, & BERGUNA)
# -------------------------------------------------------------------------
# Gantikan 8 fitur mati dengan 8 fitur baru, perbaiki 24 fitur geometris
DEAD_8_PRO = [
    'Fibo_Dist_382', 'Fibo_Dist_500', 'Fibo_Dist_618',
    'SMT_Divergence_Bull', 'SMT_Divergence_Bear',
    'Zone_Clearance_Safe_Bull', 'Zone_Clearance_Safe_Bear',
    'DXY_At_Supply_POI'
]
NEW_REPAIRED_8 = [
    'Range_24H_Ratio', 'Dist_24H_High', 'Dist_24H_Low', 'Weekly_Range_Pos',
    'Overextension_EMA9', 'Candle_Shock_Expansion',
    'ATR_Compression_Ratio', 'Box_Range_20_Points'
]
FEATURES_89_REPAIRED = [f for f in FEATURES_89 if f not in DEAD_8_PRO] + NEW_REPAIRED_8
assert len(FEATURES_89_REPAIRED) == 89, f"Expected 89, got {len(FEATURES_89_REPAIRED)}"

# -------------------------------------------------------------------------
# TARGET TRAINING: TRIPLE-BARRIER 3-CLASS STANDAR SKRIPSI (Fixed $6.50 / $6.50)
# -------------------------------------------------------------------------
c_arr = closes.values; h_arr = highs.values; l_arr = lows.values
n = len(c_arr); horizon = 5; tp_v = 6.50; sl_v = 6.50
y = np.zeros(n, dtype=int)

for i in range(n - horizon):
    p0 = c_arr[i]; b_tp = p0 + tp_v; b_sl = p0 - sl_v; s_tp = p0 - tp_v; s_sl = p0 + sl_v
    b_hit = 0
    for s in range(1, horizon + 1):
        if h_arr[i+s] >= b_tp: b_hit = 1; break
        elif l_arr[i+s] <= b_sl: b_hit = -1; break
    s_hit = 0
    for s in range(1, horizon + 1):
        if l_arr[i+s] <= s_tp: s_hit = 1; break
        elif h_arr[i+s] >= s_sl: s_hit = -1; break
    if b_hit == 1 and s_hit != 1: y[i] = 1
    elif s_hit == 1 and b_hit != 1: y[i] = 2
    else: y[i] = 0

train_mask = np.arange(n) < (n - 5000)
test_mask  = np.arange(n) >= (n - 5000)

test_c = c_arr[test_mask]; test_h = h_arr[test_mask]; test_l = l_arr[test_mask]

lgb_params = dict(
    n_estimators=300, learning_rate=0.03, num_leaves=24, min_child_samples=50,
    subsample=0.8, colsample_bytree=0.7, reg_alpha=1.0, reg_lambda=5.0,
    random_state=42, verbose=-1, objective='multiclass', num_class=3
)

print("Melatih Model PRO Eksisting (Lama 89F)...")
m_old = LGBMClassifier(**lgb_params).fit(df_raw_pro[FEATURES_89].values[train_mask], y[train_mask])
p_old = m_old.predict_proba(df_raw_pro[FEATURES_89].values[test_mask])

print("Melatih Model PRO Rekayasa Baru (Repaired 89F)...")
m_rep = LGBMClassifier(**lgb_params).fit(df[FEATURES_89_REPAIRED].values[train_mask], y[train_mask])
p_rep = m_rep.predict_proba(df[FEATURES_89_REPAIRED].values[test_mask])

# SIMULASI DENGAN LOT TETAP 0.01 (MENGUJI KESTABILAN MURNI PREDIKSI MODEL)
def run_strict_sim(probs, conf_t=0.56):
    in_pos = False; pos_type = 0; entry_p = 0.0; entry_idx = 0; trades = []
    
    for t in range(len(test_c) - horizon):
        if in_pos:
            cur_h = test_h[t]; cur_l = test_l[t]; bars_held = t - entry_idx
            closed = False; pnl = 0.0
            
            if pos_type == 1: # BUY
                if cur_h >= entry_p + tp_v: pnl = tp_v - 0.35; closed = True
                elif cur_l <= entry_p - sl_v: pnl = -sl_v - 0.35; closed = True
                elif bars_held >= horizon: pnl = (test_c[t] - entry_p) - 0.35; closed = True
            elif pos_type == 2: # SELL
                if cur_l <= entry_p - tp_v: pnl = tp_v - 0.35; closed = True
                elif cur_h >= entry_p + sl_v: pnl = -sl_v - 0.35; closed = True
                elif bars_held >= horizon: pnl = (entry_p - test_c[t]) - 0.35; closed = True
                
            if closed:
                trades.append(pnl)
                in_pos = False
        else:
            pn, pb, ps = probs[t, 0], probs[t, 1], probs[t, 2]
            if pb >= conf_t and pb > ps and pb > pn:
                in_pos = True; pos_type = 1; entry_p = test_c[t]; entry_idx = t
            elif ps >= conf_t and ps > pb and ps > pn:
                in_pos = True; pos_type = 2; entry_p = test_c[t]; entry_idx = t
                
    trades = np.array(trades)
    n_t = len(trades)
    if n_t == 0: return {}
    wr = (trades > 0).sum() / n_t * 100
    pnl = trades.sum()
    gw = trades[trades > 0].sum(); gl = abs(trades[trades < 0].sum())
    pf = gw / gl if gl > 0 else 99.0
    eq = np.cumsum(trades); dd = (np.maximum.accumulate(eq) - eq).max() if len(eq) > 0 else 0.0
    return {'trades': n_t, 'wr': wr, 'pnl': pnl, 'pf': pf, 'max_dd': dd}

print("\n" + "="*85)
print("HASIL KOMPARASI KESTABILAN MURNI MODEL PRO (LOT TETAP 0.01 - ZERO FILTER EXTERNAL)")
print("   Model PRO Lama (89F Kopong) vs Model PRO Rekayasa Baru (89F Repaired)")
print("="*85)

for conf in [0.55, 0.56, 0.575, 0.60]:
    r_old = run_strict_sim(p_old, conf)
    r_rep = run_strict_sim(p_rep, conf)
    
    pnl_diff = r_rep['pnl'] - r_old['pnl']
    wr_diff  = r_rep['wr'] - r_old['wr']
    dd_diff  = r_old['max_dd'] - r_rep['max_dd']
    
    print(f"\n[Ambang Batas Keyakinan >= {conf*100:.1f}%]")
    print(f"  PRO Lama (89F)     : {r_old['trades']:3d} Trade | WR: {r_old['wr']:4.1f}% | Net PnL: ${r_old['pnl']:+7.2f} | PF: {r_old['pf']:4.2f} | Max DD: ${r_old['max_dd']:5.2f}")
    print(f"  PRO Rekayasa (89F) : {r_rep['trades']:3d} Trade | WR: {r_rep['wr']:4.1f}% | Net PnL: ${r_rep['pnl']:+7.2f} | PF: {r_rep['pf']:4.2f} | Max DD: ${r_rep['max_dd']:5.2f}")
    print(f"  DELTA PERBAIKAN    : Win Rate {wr_diff:+4.1f}% | Net PnL ${pnl_diff:+7.2f} | Reduksi DD ${dd_diff:+5.2f}")
