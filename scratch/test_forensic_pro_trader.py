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

df_pro = extract_77_features(df_m, df_1, df_4, df_x, df_d)

# Bedah Waktu Sesi (Jam Trading Realistis Trader)
# MT5 server time biasanya UTC+2 / UTC+3.
# Mari kita lihat distribusi jam pada df_m index
hours = df_pro.index.hour
df_pro['Hour'] = hours
df_pro['Is_London_NY'] = ((hours >= 8) & (hours <= 21)).astype(int) # Sesi likuiditas tinggi
df_pro['Is_Asian_Chop'] = ((hours >= 0) & (hours < 8)).astype(int)

# Fitur Trader POV
sw_hi_96 = df_pro['high'].shift(1).rolling(96, min_periods=1).max()
sw_lo_96 = df_pro['low'].shift(1).rolling(96, min_periods=1).min()
sw_range_96 = (sw_hi_96 - sw_lo_96) + 1e-6
df_pro['Range_24H_Ratio']  = sw_range_96 / df_pro['close']
df_pro['Dist_24H_High']    = (sw_hi_96 - df_pro['close']) / df_pro['close']
df_pro['Dist_24H_Low']     = (df_pro['close'] - sw_lo_96) / df_pro['close']

sw_hi_480 = df_pro['high'].shift(1).rolling(480, min_periods=1).max()
sw_lo_480 = df_pro['low'].shift(1).rolling(480, min_periods=1).min()
df_pro['Weekly_Range_Pos'] = (df_pro['close'] - sw_lo_480) / ((sw_hi_480 - sw_lo_480) + 1e-6)

ema9 = df_pro['close'].ewm(span=9, adjust=False).mean()
atr  = df_pro['ATR_14'] + 1e-6
df_pro['Overextension_EMA9']     = (df_pro['close'] - ema9) / atr
df_pro['Candle_Shock_Expansion'] = (df_pro['high'] - df_pro['low']) / atr

atr_mean_24h = atr.rolling(96, min_periods=1).mean()
df_pro['ATR_Compression_Ratio'] = atr / (atr_mean_24h + 1e-6)
df_pro['Box_Range_20_Points']   = (df_pro['Swing_High_20'] - df_pro['Swing_Low_20'])

# Bedah Akar Masalah:
# 1. Asimetri TP/SL: Mengapa model PRO memakai TP $6.50 / SL $6.50?
# Jika seorang trader memakai RRR 1:2 (SL -$5.00, TP +$10.00 s/d +$12.00):
# Berapa hasil yang didapat?
# 2. Horizon: Apakah 5 lilin (75 menit) terlalu pendek? Bagaimana jika 12 lilin (3 jam)?
# 3. Filter Jam: Apakah trade di jam Asia (00:00 - 08:00) yang menghancurkan profit?

c = df_pro['close'].values; h = df_pro['high'].values; l = df_pro['low'].values
n = len(c)
train_mask = np.arange(n) < (n - 5000)
test_mask  = np.arange(n) >= (n - 5000)

test_c = c[test_mask]; test_h = h[test_mask]; test_l = l[test_mask]
test_hours = hours[test_mask].values
test_atr = df_pro['ATR_14'].values[test_mask]

# Target Labeling Baru: Target Asimetris Profesional (SL $5.0, TP $10.0, Horizon 12 bars = 3 jam)
horizon_pro = 12
y_pro_asym = np.zeros(n, dtype=int)
tp_target = 10.0 # +100 pips
sl_target = 5.0  # -50 pips (RRR 2:1)

for i in range(n - horizon_pro):
    p0 = c[i]; b_tp = p0 + tp_target; b_sl = p0 - sl_target
    s_tp = p0 - tp_target; s_sl = p0 + sl_target
    b_hit = 0
    for s in range(1, horizon_pro + 1):
        if h[i+s] >= b_tp: b_hit = 1; break
        elif l[i+s] <= b_sl: b_hit = -1; break
    s_hit = 0
    for s in range(1, horizon_pro + 1):
        if l[i+s] <= s_tp: s_hit = 1; break
        elif h[i+s] >= s_sl: s_hit = -1; break
    if b_hit == 1 and s_hit != 1: y_pro_asym[i] = 1
    elif s_hit == 1 and b_hit != 1: y_pro_asym[i] = 2
    else: y_pro_asym[i] = 0

DEAD_8_PRO = [
    'Fibo_Dist_382', 'Fibo_Dist_500', 'Fibo_Dist_618',
    'SMT_Divergence_Bull', 'SMT_Divergence_Bear',
    'Zone_Clearance_Safe_Bull', 'Zone_Clearance_Safe_Bear',
    'DXY_At_Supply_POI'
]
NEW_TRADER_10_PRO = [
    'Range_24H_Ratio', 'Dist_24H_High', 'Dist_24H_Low', 'Weekly_Range_Pos',
    'Overextension_EMA9', 'Candle_Shock_Expansion',
    'ATR_Compression_Ratio', 'Box_Range_20_Points',
    'Is_London_NY', 'Hour'
]
FEATURES_PRO_REAL_TRADER = [f for f in FEATURES_89 if f not in DEAD_8_PRO] + NEW_TRADER_10_PRO

print(f"Jumlah Fitur PRO Real Trader: {len(FEATURES_PRO_REAL_TRADER)}")

lgb_params = dict(
    n_estimators=350, learning_rate=0.03, num_leaves=28, min_child_samples=40,
    subsample=0.8, colsample_bytree=0.7, reg_alpha=1.0, reg_lambda=5.0,
    random_state=42, verbose=-1, objective='multiclass', num_class=3
)

print("🏋️ Melatih Model PRO Real Trader (Target RRR 2:1, Horizon 3 Jam, Session-Aware)...")
model_pro_real = LGBMClassifier(**lgb_params)
model_pro_real.fit(df_pro[FEATURES_PRO_REAL_TRADER].values[train_mask], y_pro_asym[train_mask])
probs_pro_real = model_pro_real.predict_proba(df_pro[FEATURES_PRO_REAL_TRADER].values[test_mask])

# Simulasi Eksekusi RRR 2:1 (SL $5.00, TP $10.00 s/d $12.00)
def simulate_pro_asymmetric(probs, tp_pts=10.0, sl_pts=5.0, max_bars=12, conf=0.55, trail_profit=False):
    in_pos = False; pos_type = 0; entry_p = 0.0; entry_idx = 0; trades = []
    peak_p = 0.0
    
    for t in range(len(test_c) - max_bars):
        if in_pos:
            cur_h = test_h[t]; cur_l = test_l[t]; bars_held = t - entry_idx
            closed = False; pnl = 0.0
            
            if pos_type == 1: # BUY
                if cur_h > peak_p: peak_p = cur_h
                # Smart Trailing lock: Jika sudah running +$5.00, kunci SL ke entry +$1.00
                eff_sl = entry_p - sl_pts
                if trail_profit and (peak_p - entry_p) >= 5.0:
                    eff_sl = max(eff_sl, entry_p + 1.0)
                    
                if cur_h >= entry_p + tp_pts: pnl = tp_pts - 0.35; closed = True
                elif cur_l <= eff_sl: pnl = (eff_sl - entry_p) - 0.35; closed = True
                elif bars_held >= max_bars: pnl = (test_c[t] - entry_p) - 0.35; closed = True
                
            elif pos_type == 2: # SELL
                if cur_l < peak_p: peak_p = cur_l
                eff_sl = entry_p + sl_pts
                if trail_profit and (entry_p - peak_p) >= 5.0:
                    eff_sl = min(eff_sl, entry_p - 1.0)
                    
                if cur_l <= entry_p - tp_pts: pnl = tp_pts - 0.35; closed = True
                elif cur_h >= eff_sl: pnl = (entry_p - eff_sl) - 0.35; closed = True
                elif bars_held >= max_bars: pnl = (entry_p - test_c[t]) - 0.35; closed = True
                
            if closed:
                trades.append(pnl)
                in_pos = False
        else:
            pn, pb, ps = probs[t, 0], probs[t, 1], probs[t, 2]
            if pb >= conf and pb > ps and pb > pn:
                in_pos = True; pos_type = 1; entry_p = test_c[t]; entry_idx = t; peak_p = entry_p
            elif ps >= conf and ps > pb and ps > pn:
                in_pos = True; pos_type = 2; entry_p = test_c[t]; entry_idx = t; peak_p = entry_p
                
    trades = np.array(trades)
    n_t = len(trades)
    if n_t == 0: return {'trades': 0, 'wr': 0, 'pnl': 0, 'pf': 0, 'max_dd': 0}
    wr = (trades > 0).sum() / n_t * 100
    pnl = trades.sum()
    gw = trades[trades > 0].sum(); gl = abs(trades[trades < 0].sum())
    pf = gw / gl if gl > 0 else 99.0
    eq = np.cumsum(trades); dd = (np.maximum.accumulate(eq) - eq).max() if len(eq) > 0 else 0.0
    return {'trades': n_t, 'wr': wr, 'pnl': pnl, 'pf': pf, 'max_dd': dd, 'gross_win': gw, 'gross_loss': gl}

print("\n" + "="*85)
print("FORENSIK MODEL PRO ASIMETRIS REAL TRADER (RRR 2:1 -> SL $5.0, TP $10.0 / $12.0)")
print("="*85)

for conf in [0.52, 0.54, 0.55, 0.56, 0.58]:
    # 1. Target RRR 2:1 Murni (SL -$5, TP +$10)
    r10 = simulate_pro_asymmetric(probs_pro_real, tp_pts=10.0, sl_pts=5.0, max_bars=12, conf=conf, trail_profit=False)
    # 2. Target RRR 2:1 + Smart Profit Lock (Kunci +$1 saat floating +$5)
    r10_trail = simulate_pro_asymmetric(probs_pro_real, tp_pts=10.0, sl_pts=5.0, max_bars=12, conf=conf, trail_profit=True)
    # 3. Target RRR 2.4:1 (SL -$5, TP +$12) + Smart Profit Lock
    r12_trail = simulate_pro_asymmetric(probs_pro_real, tp_pts=12.0, sl_pts=5.0, max_bars=12, conf=conf, trail_profit=True)
    
    print(f"\n--- CONFIDENCE >= {conf*100:.1f}% ---")
    print(f"  TP $10 / SL $5 (Murni) : {r10['trades']:3d} Trade | WR: {r10['wr']:4.1f}% | Net PnL: ${r10['pnl']:+7.2f} | PF: {r10['pf']:4.2f} | Max DD: ${r10['max_dd']:5.2f} | Gross Win: ${r10['gross_win']:.1f} | Gross Loss: ${r10['gross_loss']:.1f}")
    print(f"  TP $10 / SL $5 (+ Lock): {r10_trail['trades']:3d} Trade | WR: {r10_trail['wr']:4.1f}% | Net PnL: ${r10_trail['pnl']:+7.2f} | PF: {r10_trail['pf']:4.2f} | Max DD: ${r10_trail['max_dd']:5.2f}")
    print(f"  TP $12 / SL $5 (+ Lock): {r12_trail['trades']:3d} Trade | WR: {r12_trail['wr']:4.1f}% | Net PnL: ${r12_trail['pnl']:+7.2f} | PF: {r12_trail['pf']:4.2f} | Max DD: ${r12_trail['max_dd']:5.2f}")
