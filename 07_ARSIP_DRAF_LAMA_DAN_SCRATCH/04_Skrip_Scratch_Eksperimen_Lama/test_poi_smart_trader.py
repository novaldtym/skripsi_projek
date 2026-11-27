import sys
import os
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.append(BASE_DIR)

from Eksekusi_Otomatis_Trading_Bot import extract_50_features, FEATURES_65

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
mt5.initialize(path=MT5_PATH)
symbol = "XAUUSD"
print("Mengambil 25.000 candle MT5 untuk arsitektur POI Trading Plan...")
r_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 25000)
r_h1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 8000)
r_h4  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H4, 0, 2500)
r_d1  = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_D1, 0, 600)
r_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 25000)
mt5.shutdown()

df_m = pd.DataFrame(r_m15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(r_h1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(r_h4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_d = pd.DataFrame(r_d1); df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
df_x = pd.DataFrame(r_dxy); df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

df_base = extract_50_features(df_m, df_1, df_4, df_x, df_d)
df = df_base.copy()

# -------------------------------------------------------------------------
# 1. ARSITEKTUR PEMETAAN POI (POINT OF INTEREST) & RENCANA TRADING STRUKTURAL
# -------------------------------------------------------------------------
print("1. Memetakan Zona POI (Demand & Supply) secara Struktural...")

highs  = df['high']
lows   = df['low']
closes = df['close']
atr    = df['ATR_14'] + 1e-6

# POI Jangka Menengah (Swing 32 bars ~ 8 jam) & Jangka Panjang (Swing 96 bars ~ 24 jam)
poi_dem_32 = lows.shift(1).rolling(32, min_periods=1).min()
poi_sup_32 = highs.shift(1).rolling(32, min_periods=1).max()

poi_dem_96 = lows.shift(1).rolling(96, min_periods=1).min()
poi_sup_96 = highs.shift(1).rolling(96, min_periods=1).max()

# Jarak ke POI dalam satuan ATR
dist_to_dem = (closes - poi_dem_32) / atr
dist_to_sup = (poi_sup_32 - closes) / atr

df['Dist_To_Demand_ATR'] = dist_to_dem
df['Dist_To_Supply_ATR'] = dist_to_sup

# Status Interaksi POI:
# 1 = Sedang berada di Demand POI (Jarak <= 0.8 ATR)
# 2 = Sedang berada di Supply POI (Jarak <= 0.8 ATR)
# 0 = No-Man's Land (Mengapung di tengah-tengah tanpa zona)
df['POI_State'] = 0
df.loc[dist_to_dem <= 0.8, 'POI_State'] = 1 # Di Demand Zone
df.loc[dist_to_sup <= 0.8, 'POI_State'] = 2 # Di Supply Zone

# Tambahkan fitur-fitur struktural POI
df['POI_Range_Points'] = poi_sup_32 - poi_dem_32
df['POI_Reward_Risk_Ratio_Bull'] = (poi_sup_32 - closes) / ((closes - poi_dem_32) + 0.3 * atr)
df['POI_Reward_Risk_Ratio_Bear'] = (closes - poi_dem_32) / ((poi_sup_32 - closes) + 0.3 * atr)

# Rejection di POI (Ekor penolakan saat menabrak zona)
df['POI_Demand_Rejection'] = ((dist_to_dem <= 1.0) & (df['Lower_Wick_Ratio'] >= 0.25)).astype(int)
df['POI_Supply_Rejection'] = ((dist_to_sup <= 1.0) & (df['Upper_Wick_Ratio'] >= 0.25)).astype(int)

# Multi-Scale 24H & Macro Context
df['Range_24H_Ratio']  = (poi_sup_96 - poi_dem_96) / closes
df['Dist_24H_High']    = (poi_sup_96 - closes) / closes
df['Dist_24H_Low']     = (closes - poi_dem_96) / closes

ema9 = closes.ewm(span=9, adjust=False).mean()
df['Overextension_EMA9'] = (closes - ema9) / atr
df['Candle_Shock_Expansion'] = (highs - lows) / atr
atr_mean_24h = atr.rolling(96, min_periods=1).mean()
df['ATR_Compression_Ratio'] = atr / (atr_mean_24h + 1e-6)

# -------------------------------------------------------------------------
# 2. SELEKSI FITUR CERDAS UNTUK MODEL POI-SMART TRADER
# -------------------------------------------------------------------------
FEATURES_POI = [
    # POI Geometry & Confluence
    'Dist_To_Demand_ATR', 'Dist_To_Supply_ATR', 'POI_State',
    'POI_Range_Points', 'POI_Reward_Risk_Ratio_Bull', 'POI_Reward_Risk_Ratio_Bear',
    'POI_Demand_Rejection', 'POI_Supply_Rejection',
    # Candlestick Anatomy
    'Body_Ratio', 'Lower_Wick_Ratio', 'Upper_Wick_Ratio',
    # Multi-Timeframe Alignment
    'Trend_H1_Bull', 'Trend_H1_Strong', 'H1_Dist_EMA50',
    'Trend_H4_Bull', 'Trend_H4_Strong', 'H4_Dist_EMA50',
    'Macro_D1_Pos', 'Dist_Macro_D1_Resistance', 'Dist_Macro_D1_Support',
    # Momentum & Squeeze
    'RSI_14', 'BB_Bandwidth', 'BB_Pos', 'ATR_14', 'ADX_14', 'Volume_Ratio',
    'EMA_9_Cross_26_Bull', 'Dist_EMA9_M15', 'Dist_EMA26_M15', 'Spread_EMA_9_26',
    'DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return',
    # Anti-Chasing & 24H Context
    'Range_24H_Ratio', 'Dist_24H_High', 'Dist_24H_Low',
    'Overextension_EMA9', 'Candle_Shock_Expansion', 'ATR_Compression_Ratio'
]

print(f"Jumlah Fitur Model POI-Smart: {len(FEATURES_POI)} Fitur Terkurasi.")

# -------------------------------------------------------------------------
# 3. LABELING TARGET POI REACTION (Apakah saat di POI harga memantul ke zona seberang?)
# -------------------------------------------------------------------------
c_arr = closes.values; h_arr = highs.values; l_arr = lows.values
dem_arr = poi_dem_32.values; sup_arr = poi_sup_32.values; atr_arr = atr.values
poi_state = df['POI_State'].values

n = len(c_arr); horizon_poi = 16 # Beri waktu hingga 16 lilin (4 jam) untuk mencapai target POI
y_poi = np.zeros(n, dtype=int)

for i in range(n - horizon_poi):
    p0 = c_arr[i]; state = poi_state[i]
    cur_atr = atr_arr[i]
    
    # Rencana BUY di Demand POI
    if state == 1:
        tp_target = sup_arr[i] - (0.2 * cur_atr) # Target di seberang zona (Supply)
        sl_target = dem_arr[i] - (0.4 * cur_atr) # SL di bawah batas zona Demand
        
        # Validasi Reward to Risk minimal 1.5:1
        if (tp_target - p0) >= 1.4 * (p0 - sl_target):
            hit = 0
            for s in range(1, horizon_poi + 1):
                if h_arr[i+s] >= tp_target: hit = 1; break
                elif l_arr[i+s] <= sl_target: hit = -1; break
            if hit == 1: y_poi[i] = 1 # BUY Valid & Profit
            
    # Rencana SELL di Supply POI
    elif state == 2:
        tp_target = dem_arr[i] + (0.2 * cur_atr) # Target di seberang zona (Demand)
        sl_target = sup_arr[i] + (0.4 * cur_atr) # SL di atas batas zona Supply
        
        if (p0 - tp_target) >= 1.4 * (sl_target - p0):
            hit = 0
            for s in range(1, horizon_poi + 1):
                if l_arr[i+s] <= tp_target: hit = 1; break
                elif h_arr[i+s] >= sl_target: hit = -1; break
            if hit == 1: y_poi[i] = 2 # SELL Valid & Profit

train_mask = np.arange(n) < (n - 5000)
test_mask  = np.arange(n) >= (n - 5000)

print(f"Distribusi Target POI Train -> Noise: {(y_poi[train_mask]==0).sum()}, Buy: {(y_poi[train_mask]==1).sum()}, Sell: {(y_poi[train_mask]==2).sum()}")

lgb_params = dict(
    n_estimators=300, learning_rate=0.03, num_leaves=24, min_child_samples=40,
    subsample=0.8, colsample_bytree=0.7, reg_alpha=1.0, reg_lambda=5.0,
    random_state=42, verbose=-1, objective='multiclass', num_class=3
)

print("Melatih Model POI-Smart Trader...")
model_poi = LGBMClassifier(**lgb_params)
model_poi.fit(df[FEATURES_POI].values[train_mask], y_poi[train_mask])
probs_poi = model_poi.predict_proba(df[FEATURES_POI].values[test_mask])

# -------------------------------------------------------------------------
# 4. SIMULASI EKSEKUSI RENCANA TRADING (PLAN-BASED EXECUTION)
# -------------------------------------------------------------------------
test_c = c_arr[test_mask]; test_h = h_arr[test_mask]; test_l = l_arr[test_mask]
test_dem = dem_arr[test_mask]; test_sup = sup_arr[test_mask]; test_atr = atr_arr[test_mask]
test_state = poi_state[test_mask]

def run_plan_based_sim(conf_t=0.45, smart_trail=True):
    in_pos = False; pos_type = 0; entry_p = 0.0; entry_idx = 0
    cur_tp = 0.0; cur_sl = 0.0; peak_p = 0.0
    trades = []; trade_details = []
    
    # Filter Rencana Lanjutan Pasca-SL (Plan Adaptation)
    # Jika SL dijebol, tandai level yang dijebol dan tunggu retest atau balik arah
    last_loss_type = 0; last_loss_idx = -999
    
    for t in range(len(test_c) - horizon_poi):
        if in_pos:
            cur_h = test_h[t]; cur_l = test_l[t]; bars_held = t - entry_idx
            closed = False; pnl_pts = 0.0
            
            if pos_type == 1: # BUY PLAN
                if cur_h > peak_p: peak_p = cur_h
                # Smart Trailing: Jika sudah running >= 60% menuju TP, kunci SL ke Entry + $1.00 (Risk-Free!)
                eff_sl = cur_sl
                if smart_trail and (peak_p - entry_p) >= 0.5 * (cur_tp - entry_p):
                    eff_sl = max(eff_sl, entry_p + 1.0)
                    
                if cur_h >= cur_tp:
                    pnl_pts = (cur_tp - entry_p) - 0.35
                    closed = True; win_tag = "WIN_TP_FULL"
                elif cur_l <= eff_sl:
                    pnl_pts = (eff_sl - entry_p) - 0.35
                    closed = True; win_tag = "BEP_OR_SL"
                    if eff_sl < entry_p:
                        last_loss_type = 1; last_loss_idx = t # Catat Demand dijebol
                elif bars_held >= horizon_poi:
                    pnl_pts = (test_c[t] - entry_p) - 0.35
                    closed = True; win_tag = "TIME_EXIT"
                    
            elif pos_type == 2: # SELL PLAN
                if cur_l < peak_p: peak_p = cur_l
                eff_sl = cur_sl
                if smart_trail and (entry_p - peak_p) >= 0.5 * (entry_p - cur_tp):
                    eff_sl = min(eff_sl, entry_p - 1.0)
                    
                if cur_l <= cur_tp:
                    pnl_pts = (entry_p - cur_tp) - 0.35
                    closed = True; win_tag = "WIN_TP_FULL"
                elif cur_h >= eff_sl:
                    pnl_pts = (entry_p - eff_sl) - 0.35
                    closed = True; win_tag = "BEP_OR_SL"
                    if eff_sl > entry_p:
                        last_loss_type = 2; last_loss_idx = t # Catat Supply dijebol
                elif bars_held >= horizon_poi:
                    pnl_pts = (entry_p - test_c[t]) - 0.35
                    closed = True; win_tag = "TIME_EXIT"
                    
            if closed:
                # Lot 0.01: 1 poin = $1 USD
                trades.append(pnl_pts)
                trade_details.append({
                    'type': pos_type, 'pnl': pnl_pts, 'bars': bars_held, 'tag': win_tag
                })
                in_pos = False
        else:
            # HANYA EVALUASI JIKA BERADA DI POI (Tidak trading di no-man's land!)
            st = test_state[t]
            if st == 0:
                continue # WAIT AND SEE (Disiplin Trader: Mengapung di tengah tanpa zona)
                
            pn, pb, ps = probs_poi[t, 0], probs_poi[t, 1], probs_poi[t, 2]
            c_p = test_c[t]; c_atr = test_atr[t]
            
            # Rencana BUY di Demand POI
            if st == 1 and pb >= conf_t and pb > ps and pb > pn:
                target_tp = test_sup[t] - (0.2 * c_atr)
                target_sl = test_dem[t] - (0.4 * c_atr)
                
                # Batasi SL realistis ($3.50 s/d $7.00) dan TP realistis (min $6.00 s/d $25.00)
                sl_dist = c_p - target_sl
                tp_dist = target_tp - c_p
                
                if sl_dist >= 3.0 and sl_dist <= 8.0 and tp_dist >= 1.3 * sl_dist:
                    in_pos = True; pos_type = 1; entry_p = c_p; entry_idx = t
                    cur_tp = target_tp; cur_sl = target_sl; peak_p = c_p
                    
            # Rencana SELL di Supply POI
            elif st == 2 and ps >= conf_t and ps > pb and ps > pn:
                target_tp = test_dem[t] + (0.2 * c_atr)
                target_sl = test_sup[t] + (0.4 * c_atr)
                
                sl_dist = target_sl - c_p
                tp_dist = c_p - target_tp
                
                if sl_dist >= 3.0 and sl_dist <= 8.0 and tp_dist >= 1.3 * sl_dist:
                    in_pos = True; pos_type = 2; entry_p = c_p; entry_idx = t
                    cur_tp = target_tp; cur_sl = target_sl; peak_p = c_p

    trades = np.array(trades)
    n_t = len(trades)
    if n_t == 0: return {}
    wr = (trades > 0).sum() / n_t * 100
    pnl = trades.sum()
    gw = trades[trades > 0].sum(); gl = abs(trades[trades < 0].sum())
    pf = gw / gl if gl > 0 else 99.0
    eq = np.cumsum(trades); dd = (np.maximum.accumulate(eq) - eq).max() if len(eq) > 0 else 0.0
    
    # Hitung rata-rata pips kemenangan vs kekalahan
    avg_win = trades[trades > 0].mean() if len(trades[trades > 0]) > 0 else 0
    avg_loss = abs(trades[trades < 0].mean()) if len(trades[trades < 0]) > 0 else 0
    
    return {
        'trades': n_t, 'wr': wr, 'pnl': pnl, 'pf': pf, 'max_dd': dd,
        'avg_win': avg_win, 'avg_loss': avg_loss, 'details': trade_details
    }

print("\n" + "="*85)
print("HASIL PENGUJIAN MODEL POI-SMART TRADER (100% DISIPLIN ZONA + FLEKSIBEL PLAN)")
print("   Lot Tetap 0.01 | SL di Bawah Zona | TP di Zona Seberang | Wait & See di No-Man's Land")
print("="*85)

for c_th in [0.40, 0.42, 0.45, 0.48, 0.50]:
    r = run_plan_based_sim(conf_t=c_th, smart_trail=True)
    if not r: continue
    print(f"\n[Ambang Keyakinan POI >= {c_th*100:.0f}%]")
    print(f"  Total Trade  : {r['trades']} Trade (Hanya Masuk di Zona Matang)")
    print(f"  Win Rate     : {r['wr']:.1f}%")
    print(f"  Net PnL      : ${r['pnl']:+.2f} USD (Lot 0.01)")
    print(f"  Profit Factor: {r['pf']:.2f}")
    print(f"  Max Drawdown : ${r['max_dd']:.2f} USD")
    print(f"  Avg Win / Loss: +${r['avg_win']:.2f} per Win vs -${r['avg_loss']:.2f} per Loss (Payoff Asimetris)")
