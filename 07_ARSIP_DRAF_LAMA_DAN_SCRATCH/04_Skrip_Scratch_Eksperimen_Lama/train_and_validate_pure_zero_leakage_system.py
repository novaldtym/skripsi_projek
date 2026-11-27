import sys, os, time, warnings, joblib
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

print("="*110)
print("🛡️ RETRAIN RESMI: MODEL SKRIPSI 65F & PRO 89F MURNI ZERO-LEAKAGE (BEBAS LOOKAHEAD)")
print("="*110)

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

from Eksekusi_Otomatis_Trading_Bot import extract_65_features, FEATURES_65
from Eksekusi_Otomatis_Trading_Bot_M15_PRO import extract_77_features, FEATURES_89

print("⚙️ Mengekstrak Fitur 65F dan 89F dengan Causal Shift(1) Resmi...")
df_65 = extract_65_features(df, df_h1, df_h4, df_dxy)
df_89 = extract_77_features(df, df_h1, df_h4, df_dxy)

# Partisi Data: 20.000 Train, 5.000 Test OOS (~2.5 Bulan Terakhir)
train_65 = df_65.iloc[:-5000].copy(); test_65 = df_65.iloc[-5000:].copy()
train_89 = df_89.iloc[:-5000].copy(); test_89 = df_89.iloc[-5000:].copy()

print(f"Data Train: {len(train_65):,} candle | Data Test OOS: {len(test_65):,} candle ({test_65.index[0]} s/d {test_65.index[-1]})")

# Fungsi Target Triple Barrier 3-Class
def compute_3class(dframe, horizon=5, tp_val=8.50, sl_val=6.50):
    closes = dframe['close'].values; highs = dframe['high'].values; lows = dframe['low'].values
    n = len(closes)
    y = np.zeros(n, dtype=int)
    for i in range(n - horizon):
        p0 = closes[i]
        buy_tp = p0 + tp_val; buy_sl = p0 - sl_val
        buy_out = 0
        for s in range(1, horizon + 1):
            if highs[i+s] >= buy_tp: buy_out = 1; break
            elif lows[i+s] <= buy_sl: buy_out = -1; break
        sell_tp = p0 - tp_val; sell_sl = p0 + sl_val
        sell_out = 0
        for s in range(1, horizon + 1):
            if lows[i+s] <= sell_tp: sell_out = 1; break
            elif highs[i+s] >= sell_sl: sell_out = -1; break
        if buy_out == 1 and sell_out != 1: y[i] = 1
        elif sell_out == 1 and buy_out != 1: y[i] = 2
        else: y[i] = 0
    return y

# Uji Coba Berbagai Konfigurasi Target untuk Menemukan Alpha Murni Sejati
# Kita uji TP $3.50, $4.50, $6.50, $8.50 dengan SL $6.50 (memberi nafas XAUUSD)
target_configs = [
    (3.50, 6.50, 5, "TP $3.50 / SL $6.50 (Scalp Agresif)"),
    (4.50, 6.50, 5, "TP $4.50 / SL $6.50 (Optimal Realistis)"),
    (6.50, 6.50, 5, "TP $6.50 / SL $6.50 (RRR 1:1 Seimbang)"),
    (8.50, 6.50, 5, "TP $8.50 / SL $6.50 (Status Quo Skripsi)"),
    (8.50, 6.50, 10, "TP $8.50 / SL $6.50 (PRO Horizon 10 Bar)"),
]

print("\n" + "="*115)
print("🔬 PENGUJIAN OOS KOMPREHENSIF PADA MODEL BERSIH ZERO-LEAKAGE:")
print("="*115)
print(f"{'Nama Konfigurasi':<35} | {'Model':<10} | {'Win Rate':<10} | {'Total Trades':<13} | {'PF':<7} | {'Net PnL (USD)':<14} | {'MaxDD':<8}")
print("-" * 115)

best_models = {}

for tp_v, sl_v, hor, name in target_configs:
    for m_type in ['SKRIPSI_65F', 'PRO_89F']:
        feats = FEATURES_65 if m_type == 'SKRIPSI_65F' else FEATURES_89
        tr_df = train_65 if m_type == 'SKRIPSI_65F' else train_89
        te_df = test_65 if m_type == 'SKRIPSI_65F' else test_89
        
        y_tr = compute_3class(tr_df, horizon=hor, tp_val=tp_v, sl_val=sl_v)
        y_te = compute_3class(te_df, horizon=hor, tp_val=tp_v, sl_val=sl_v)
        
        # Regularized model to prevent overfitting
        clf = LGBMClassifier(
            n_estimators=200, learning_rate=0.03, num_leaves=20, max_depth=6,
            min_child_samples=50, subsample=0.8, colsample_bytree=0.8,
            class_weight='balanced', random_state=42, verbose=-1,
            objective='multiclass', num_class=3
        )
        clf.fit(tr_df[feats].values, y_tr)
        
        # Evaluasi OOS murni tanpa filter eksternal
        probs = clf.predict_proba(te_df[feats].values)
        closes = te_df['close'].values; highs = te_df['high'].values; lows = te_df['low'].values
        n = len(te_df)
        
        wins = 0; losses = 0; pnl = 0.0; spread_slip = 0.35
        pnl_series = [0.0]
        i = 0
        while i < n - hor - 1:
            p_noise = probs[i][0]; p_buy = probs[i][1]; p_sell = probs[i][2]
            
            # Pure model entry threshold: 45% conviction
            sig = None
            if p_buy >= 0.45 and p_buy > p_sell and p_buy > p_noise: sig = "BUY"
            elif p_sell >= 0.45 and p_sell > p_buy and p_sell > p_noise: sig = "SELL"
            
            if sig:
                p0 = closes[i]; hit = None; held = 0
                for s in range(1, hor + 1):
                    h = highs[i+s]; l = lows[i+s]; held = s
                    if sig == "BUY":
                        if l <= (p0 - sl_v): hit = "LOSS"; break
                        if h >= (p0 + tp_v): hit = "WIN"; break
                    else:
                        if h >= (p0 + sl_v): hit = "LOSS"; break
                        if l <= (p0 - tp_v): hit = "WIN"; break
                
                trade_pnl = 0.0
                if hit == "WIN":
                    wins += 1
                    trade_pnl = tp_v - spread_slip
                elif hit == "LOSS":
                    losses += 1
                    trade_pnl = -sl_v - spread_slip
                else:
                    diff = (closes[i+hor] - p0 - spread_slip) if sig == "BUY" else (p0 - closes[i+hor] - spread_slip)
                    if diff > 0: wins += 1; trade_pnl = diff
                    else: losses += 1; trade_pnl = diff
                    
                pnl += trade_pnl
                pnl_series.append(pnl)
                i += max(1, held)
            else:
                i += 1
                
        tot = wins + losses
        wr = (wins / tot * 100) if tot > 0 else 0
        gw = wins * tp_v; gl = losses * sl_v
        pf = (gw / gl) if gl > 0 else 0
        
        # Max DD
        eq = np.array(pnl_series)
        peak = np.maximum.accumulate(eq)
        dd = peak - eq
        max_dd = np.max(dd) if len(dd) > 0 else 0
        
        print(f"{name:<35} | {m_type:<10} | {wr:<9.1f}% | {tot:<13} | {pf:<6.2f} | ${pnl:<13.2f} | ${max_dd:<7.2f}")
        
        best_models[(name, m_type)] = (clf, pnl, pf, wr, tot)

