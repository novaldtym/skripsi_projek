# -*- coding: utf-8 -*-
import sys, os, warnings, joblib
warnings.filterwarnings('ignore')
sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import numpy as np
import pandas as pd
import MetaTrader5 as mt5

MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
if not mt5.initialize(path=MT5_PATH):
    if not mt5.initialize():
        print("Gagal koneksi MT5")
        sys.exit(1)

print("📥 Mengambil data MT5 M15 (5000), H1 (1500), H4 (500), DXY (5000)...")
rates_m15 = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 5000)
rates_h1  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1, 0, 1500)
rates_h4  = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4, 0, 500)
mt5.symbol_select("DXY", True)
rates_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 5000)
mt5.shutdown()

def to_df(r):
    d = pd.DataFrame(r); d['time'] = pd.to_datetime(d['time'], unit='s'); d.set_index('time', inplace=True)
    return d

df_m15 = to_df(rates_m15)
df_h1  = to_df(rates_h1)
df_h4  = to_df(rates_h4)
df_dxy = to_df(rates_dxy)

# Hitung EMA 20 H1 untuk trailing runner
df_h1['EMA20_H1'] = df_h1['close'].ewm(span=20, adjust=False).mean()
df_m15['EMA20_H1'] = df_h1['EMA20_H1'].reindex(df_m15.index, method='ffill')

from canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features
df_feat = extract_canonical_65_features(df_m15.reset_index())
df_feat.set_index(df_m15.index, inplace=True)

model_skripsi = joblib.load('model_m15_zone_integrated_50.pkl')

print("🧠 Melakukan inferensi probabilitas Model Skripsi 65F pada 5.000 Bar OOS...")
probs = model_skripsi.predict_proba(df_feat[CANONICAL_65].values)
df_feat['P_Noise'] = probs[:, 0]
df_feat['P_Buy']   = probs[:, 1]
df_feat['P_Sell']  = probs[:, 2]

# Hitung swing support & resistance untuk Dynamic Headroom
df_feat['Swing_Low_50'] = df_feat['low'].shift(1).rolling(50, min_periods=10).min()
df_feat['Swing_High_50'] = df_feat['high'].shift(1).rolling(50, min_periods=10).max()

# ==============================================================================
# SIMULASI 1: BASELINE (Model Skripsi Saat Ini - 0.01 Lot, TP $8.50, SL $6.50)
# ==============================================================================
def run_baseline(df, conf_th=0.545):
    trades = []
    in_pos = False
    entry_p = 0.0
    entry_dir = ""
    entry_idx = 0
    tp_p = 0.0
    sl_p = 0.0
    
    for i in range(len(df) - 1):
        if not in_pos:
            p_buy = df['P_Buy'].iloc[i]
            p_sell = df['P_Sell'].iloc[i]
            p_noise = df['P_Noise'].iloc[i]
            
            # Entry logic
            if p_sell >= conf_th and p_sell > p_buy and p_sell > p_noise:
                in_pos = True
                entry_dir = "SELL"
                entry_p = df['close'].iloc[i]
                tp_p = entry_p - 8.50
                sl_p = entry_p + 6.50
                entry_idx = i
            elif p_buy >= conf_th and p_buy > p_sell and p_buy > p_noise:
                in_pos = True
                entry_dir = "BUY"
                entry_p = df['close'].iloc[i]
                tp_p = entry_p + 8.50
                sl_p = entry_p - 6.50
                entry_idx = i
        else:
            # Check exit
            cur_h = df['high'].iloc[i]
            cur_l = df['low'].iloc[i]
            cur_c = df['close'].iloc[i]
            age = i - entry_idx
            
            hit_tp = False
            hit_sl = False
            
            if entry_dir == "SELL":
                if cur_l <= tp_p: hit_tp = True
                elif cur_h >= sl_p: hit_sl = True
            elif entry_dir == "BUY":
                if cur_h >= tp_p: hit_tp = True
                elif cur_l <= sl_p: hit_sl = True
                
            if hit_tp:
                trades.append({'pnl': 8.50, 'dir': entry_dir, 'type': 'WIN', 'bars': age})
                in_pos = False
            elif hit_sl:
                trades.append({'pnl': -6.50, 'dir': entry_dir, 'type': 'LOSS', 'bars': age})
                in_pos = False
            elif age >= 24: # Time cut 6 jam jika floating terlalu lama
                pnl = (entry_p - cur_c) if entry_dir == "SELL" else (cur_c - entry_p)
                trades.append({'pnl': pnl, 'dir': entry_dir, 'type': 'TIME_EXIT', 'bars': age})
                in_pos = False
                
    return pd.DataFrame(trades)

# ==============================================================================
# SIMULASI 2: MULTI-TARGET RUNNER (0.02 Lot: 0.01 Lot TP $8.50 + 0.01 Lot Runner Trailing EMA20 H1)
# ==============================================================================
def run_multi_runner(df, conf_th=0.545):
    trades = []
    in_pos = False
    entry_p = 0.0
    entry_dir = ""
    entry_idx = 0
    tp1_p = 0.0
    sl_p = 0.0
    leg1_done = False
    leg1_pnl = 0.0
    bep_active = False
    
    for i in range(len(df) - 1):
        if not in_pos:
            p_buy = df['P_Buy'].iloc[i]
            p_sell = df['P_Sell'].iloc[i]
            p_noise = df['P_Noise'].iloc[i]
            
            if p_sell >= conf_th and p_sell > p_buy and p_sell > p_noise:
                in_pos = True
                entry_dir = "SELL"
                entry_p = df['close'].iloc[i]
                tp1_p = entry_p - 8.50
                sl_p = entry_p + 6.50
                entry_idx = i
                leg1_done = False
                bep_active = False
            elif p_buy >= conf_th and p_buy > p_sell and p_buy > p_noise:
                in_pos = True
                entry_dir = "BUY"
                entry_p = df['close'].iloc[i]
                tp1_p = entry_p + 8.50
                sl_p = entry_p - 6.50
                entry_idx = i
                leg1_done = False
                bep_active = False
        else:
            cur_h = df['high'].iloc[i]
            cur_l = df['low'].iloc[i]
            cur_c = df['close'].iloc[i]
            ema_h1 = df['EMA20_H1'].iloc[i]
            age = i - entry_idx
            
            # Check Leg 1 (Fixed TP 8.50)
            if not leg1_done:
                if entry_dir == "SELL":
                    if cur_l <= tp1_p:
                        leg1_done = True
                        leg1_pnl = 8.50
                        bep_active = True
                        sl_p = entry_p - 0.50 # Lock +$0.50 profit on runner
                    elif cur_h >= sl_p:
                        # Full stopout both legs (-$6.50 * 2 = -$13.00)
                        trades.append({'pnl': -13.00, 'dir': entry_dir, 'type': 'LOSS_FULL', 'bars': age})
                        in_pos = False
                        continue
                elif entry_dir == "BUY":
                    if cur_h >= tp1_p:
                        leg1_done = True
                        leg1_pnl = 8.50
                        bep_active = True
                        sl_p = entry_p + 0.50 # Lock +$0.50 profit on runner
                    elif cur_l <= sl_p:
                        trades.append({'pnl': -13.00, 'dir': entry_dir, 'type': 'LOSS_FULL', 'bars': age})
                        in_pos = False
                        continue
            else:
                # Leg 1 already WON! Now managing Leg 2 (Runner)
                leg2_exit = False
                leg2_pnl = 0.0
                if entry_dir == "SELL":
                    if cur_h >= sl_p: # BEP or trailing stop hit
                        leg2_exit = True
                        leg2_pnl = 0.50 if bep_active else (entry_p - sl_p)
                    elif cur_c > ema_h1 and cur_c < entry_p: # Close above EMA H1 during profit
                        leg2_exit = True
                        leg2_pnl = (entry_p - cur_c)
                    elif age >= 48: # Max hold 12 jam
                        leg2_exit = True
                        leg2_pnl = (entry_p - cur_c)
                elif entry_dir == "BUY":
                    if cur_l <= sl_p:
                        leg2_exit = True
                        leg2_pnl = 0.50 if bep_active else (sl_p - entry_p)
                    elif cur_c < ema_h1 and cur_c > entry_p:
                        leg2_exit = True
                        leg2_pnl = (cur_c - entry_p)
                    elif age >= 48:
                        leg2_exit = True
                        leg2_pnl = (cur_c - entry_p)
                        
                if leg2_exit:
                    total_pnl = leg1_pnl + leg2_pnl
                    trades.append({'pnl': total_pnl, 'dir': entry_dir, 'type': 'WIN_RUNNER', 'bars': age, 'leg2_pnl': leg2_pnl})
                    in_pos = False
                    
    return pd.DataFrame(trades)

# ==============================================================================
# SIMULASI 3: DYNAMIC HEADROOM TP (0.01 Lot, TP Mengikuti Jarak ke Support/Resistance)
# ==============================================================================
def run_dynamic_headroom(df, conf_th=0.545):
    trades = []
    in_pos = False
    entry_p = 0.0
    entry_dir = ""
    entry_idx = 0
    tp_p = 0.0
    sl_p = 0.0
    tp_target_usd = 8.50
    
    for i in range(len(df) - 1):
        if not in_pos:
            p_buy = df['P_Buy'].iloc[i]
            p_sell = df['P_Sell'].iloc[i]
            p_noise = df['P_Noise'].iloc[i]
            
            if p_sell >= conf_th and p_sell > p_buy and p_sell > p_noise:
                in_pos = True
                entry_dir = "SELL"
                entry_p = df['close'].iloc[i]
                sup_p = df['Swing_Low_50'].iloc[i]
                dist_sup = max(0.0, entry_p - sup_p)
                # Dynamic TP: 70% dari jarak ke support, minimal $8.50, maksimal $25.00
                tp_val = min(25.00, max(8.50, dist_sup * 0.70))
                tp_target_usd = tp_val
                tp_p = entry_p - tp_val
                sl_p = entry_p + 6.50
                entry_idx = i
            elif p_buy >= conf_th and p_buy > p_sell and p_buy > p_noise:
                in_pos = True
                entry_dir = "BUY"
                entry_p = df['close'].iloc[i]
                res_p = df['Swing_High_50'].iloc[i]
                dist_res = max(0.0, res_p - entry_p)
                tp_val = min(25.00, max(8.50, dist_res * 0.70))
                tp_target_usd = tp_val
                tp_p = entry_p + tp_val
                sl_p = entry_p - 6.50
                entry_idx = i
        else:
            cur_h = df['high'].iloc[i]
            cur_l = df['low'].iloc[i]
            cur_c = df['close'].iloc[i]
            age = i - entry_idx
            
            hit_tp = False
            hit_sl = False
            
            if entry_dir == "SELL":
                if cur_l <= tp_p: hit_tp = True
                elif cur_h >= sl_p: hit_sl = True
            elif entry_dir == "BUY":
                if cur_h >= tp_p: hit_tp = True
                elif cur_l <= sl_p: hit_sl = True
                
            if hit_tp:
                trades.append({'pnl': tp_target_usd, 'dir': entry_dir, 'type': 'WIN_HEADROOM', 'bars': age})
                in_pos = False
            elif hit_sl:
                trades.append({'pnl': -6.50, 'dir': entry_dir, 'type': 'LOSS', 'bars': age})
                in_pos = False
            elif age >= 32:
                pnl = (entry_p - cur_c) if entry_dir == "SELL" else (cur_c - entry_p)
                trades.append({'pnl': pnl, 'dir': entry_dir, 'type': 'TIME_EXIT', 'bars': age})
                in_pos = False
                
    return pd.DataFrame(trades)

# ==============================================================================
# SIMULASI 4: SUB-MODEL M5 MEAN-REVERSION SCALPER (Rebound Counter-Trend)
# ==============================================================================
# Diuji langsung pada candle M15 yang mengalami kondisi oversold ekstrim RSI < 25
def run_mean_reversion_scalper(df):
    trades = []
    in_pos = False
    entry_p = 0.0
    entry_dir = ""
    entry_idx = 0
    tp_p = 0.0
    sl_p = 0.0
    
    for i in range(len(df) - 1):
        if not in_pos:
            rsi = df['RSI_14'].iloc[i]
            c = df['close'].iloc[i]
            # Sinyal Rebound Buy jika RSI < 25 (Oversold parah) & bar sebelumnya wick bawah
            if rsi < 25.0 and df['low'].iloc[i] < df['low'].iloc[i-1]:
                in_pos = True
                entry_dir = "BUY_REBOUND"
                entry_p = c
                tp_p = entry_p + 3.50  # Scalp target cepat +$3.50 (+35 pips)
                sl_p = entry_p - 3.50  # SL ketat -$3.50
                entry_idx = i
            # Sinyal Rebound Sell jika RSI > 75 (Overbought parah)
            elif rsi > 75.0 and df['high'].iloc[i] > df['high'].iloc[i-1]:
                in_pos = True
                entry_dir = "SELL_REBOUND"
                entry_p = c
                tp_p = entry_p - 3.50
                sl_p = entry_p + 3.50
                entry_idx = i
        else:
            cur_h = df['high'].iloc[i]
            cur_l = df['low'].iloc[i]
            cur_c = df['close'].iloc[i]
            age = i - entry_idx
            
            hit_tp = False
            hit_sl = False
            if "BUY" in entry_dir:
                if cur_h >= tp_p: hit_tp = True
                elif cur_l <= sl_p: hit_sl = True
            elif "SELL" in entry_dir:
                if cur_l <= tp_p: hit_tp = True
                elif cur_h >= sl_p: hit_sl = True
                
            if hit_tp:
                trades.append({'pnl': 3.50, 'dir': entry_dir, 'type': 'WIN_SCALP', 'bars': age})
                in_pos = False
            elif hit_sl:
                trades.append({'pnl': -3.50, 'dir': entry_dir, 'type': 'LOSS_SCALP', 'bars': age})
                in_pos = False
            elif age >= 6: # Cut dalam 6 bar (1.5 jam)
                pnl = (cur_c - entry_p) if "BUY" in entry_dir else (entry_p - cur_c)
                trades.append({'pnl': pnl, 'dir': entry_dir, 'type': 'TIME_EXIT', 'bars': age})
                in_pos = False
                
    return pd.DataFrame(trades)

print("🧪 Menjalankan Benchmark Komparatif di Laboratorium...")
df_res_base = run_baseline(df_feat)
df_res_runner = run_multi_runner(df_feat)
df_res_headroom = run_dynamic_headroom(df_feat)
df_res_scalp = run_mean_reversion_scalper(df_feat)

def calc_metrics(res_df, name):
    if len(res_df) == 0:
        return {'Name': name, 'Trades': 0, 'Win Rate': '0%', 'Net PnL': '$0', 'PF': '0.0', 'Max DD': '$0'}
    n = len(res_df)
    wins = (res_df['pnl'] > 0).sum()
    wr = wins / n * 100
    net_pnl = res_df['pnl'].sum()
    gross_win = res_df.loc[res_df['pnl'] > 0, 'pnl'].sum()
    gross_loss = abs(res_df.loc[res_df['pnl'] < 0, 'pnl'].sum())
    pf = (gross_win / gross_loss) if gross_loss > 0 else 99.0
    
    # Calculate Max Drawdown
    equity = res_df['pnl'].cumsum()
    peak = equity.cummax()
    dd = peak - equity
    max_dd = dd.max()
    
    return {
        'Nama Sistem': name,
        'Total Trade': n,
        'Win Rate (%)': f"{wr:.2f}%",
        'Net Profit ($ USD)': f"${net_pnl:+.2f}",
        'Profit Factor': f"{pf:.2f}",
        'Max Drawdown ($)': f"${max_dd:.2f}"
    }

metrics = [
    calc_metrics(df_res_base, "1. BASELINE (0.01 Lot Fixed TP $8.50)"),
    calc_metrics(df_res_runner, "2. MULTI-RUNNER (0.02 Lot Split: TP1 + Trailing H1)"),
    calc_metrics(df_res_headroom, "3. DYNAMIC HEADROOM (0.01 Lot TP $8.50 - $25.00)"),
    calc_metrics(df_res_scalp, "4. M5 REBOUND SCALPER (Counter-Trend RSI<25)")
]

summary_df = pd.DataFrame(metrics)
print("\n" + "="*120)
print("HASIL BENCHMARK EMPIRIS 4 ARSITEKTUR SISTEM PADA 5.000 BAR OOS (~2.5 BULAN MT5)")
print("="*120)
print(summary_df.to_string(index=False))
print("="*120)
