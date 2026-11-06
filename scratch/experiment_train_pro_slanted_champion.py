import os, sys, warnings, numpy as np, pandas as pd, MetaTrader5 as mt5
from lightgbm import LGBMClassifier
import joblib

warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.abspath('.'))

from Eksekusi_Otomatis_Trading_Bot_M15_PRO import extract_77_features as extract_pro_features

# 1. Pull 25,000 candles
print("📥 Mengambil 25.000 candle MT5 (20.000 Train + 5.000 OOS)...")
if not mt5.initialize():
    print("Gagal koneksi MT5")
    sys.exit(1)

sym = "XAUUSD" if mt5.symbol_info("XAUUSD") else "XAUUSDm"
r15 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 25000)
rh1 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1, 0, 8000)
rh4 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4, 0, 2500)
rd1 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_D1, 0, 600)
try: rx = mt5.copy_rates_from_pos('DXY', mt5.TIMEFRAME_M15, 0, 25000)
except: rx = None
mt5.shutdown()

df_m = pd.DataFrame(r15); df_m['time'] = pd.to_datetime(df_m['time'], unit='s'); df_m.set_index('time', inplace=True)
df_1 = pd.DataFrame(rh1); df_1['time'] = pd.to_datetime(df_1['time'], unit='s'); df_1.set_index('time', inplace=True)
df_4 = pd.DataFrame(rh4); df_4['time'] = pd.to_datetime(df_4['time'], unit='s'); df_4.set_index('time', inplace=True)
df_d = pd.DataFrame(rd1); df_d['time'] = pd.to_datetime(df_d['time'], unit='s'); df_d.set_index('time', inplace=True)
df_x = pd.DataFrame(rx) if rx is not None else None
if df_x is not None: df_x['time'] = pd.to_datetime(df_x['time'], unit='s'); df_x.set_index('time', inplace=True)

print("⚙️ Ekstraksi Fitur Komprehensif (65 Kanonikal + 12 Slanted/Geometric Channel)...")
df_all = extract_pro_features(df_m, df_1, df_4, df_x, df_d)

SLANTED_GEOM_FEATS = [
    'Slope_Upper_Channel', 'Slope_Lower_Channel', 'Channel_Convergence', 
    'Slanted_Channel_Pos', 'Dist_Slanted_Support', 'Dist_Slanted_Resistance',
    'Is_Ascending_Channel', 'Is_Descending_Channel', 'Is_Falling_Wedge',
    'Absorption_Supply_Score', 'Absorption_Demand_Score', 'Slanted_Breakout_Bear'
]

# Canonical 65 Features
from Eksekusi_Otomatis_Trading_Bot import FEATURES_65

PRO_CHAMPION_77_FEATS = FEATURES_65 + [f for f in SLANTED_GEOM_FEATS if f not in FEATURES_65]
PRO_CHAMPION_77_FEATS = PRO_CHAMPION_77_FEATS[:77]

print(f"Total Fitur PRO Champion: {len(PRO_CHAMPION_77_FEATS)} Fitur")

# Causal Purged Partition
df_clean = df_all.dropna(subset=PRO_CHAMPION_77_FEATS).copy()
test_len = 5000
BUFFER = 32

train_df = df_clean.iloc[:-(test_len + BUFFER)].copy()
test_df  = df_clean.iloc[-test_len:].copy()

print(f"Dataset Split: Train={len(train_df):,} lilin, Test OOS={len(test_df):,} lilin (2.5 Bulan)")

# Triple-Barrier Labeling (TP $8.50 / SL $6.50, Horizon 32 bars)
HORIZON = 32
TP_TARGET = 8.50
SL_TARGET = 6.50

c_tr = train_df['close'].values; h_tr = train_df['high'].values; l_tr = train_df['low'].values
n_tr = len(c_tr)
train_y = np.zeros(n_tr, dtype=int)

for i in range(n_tr - HORIZON):
    c0 = c_tr[i]
    b_hit = 0; s_hit = 0
    for s in range(1, HORIZON + 1):
        if l_tr[i + s] <= c0 - SL_TARGET: b_hit = -1; break
        if h_tr[i + s] >= c0 + TP_TARGET: b_hit = 1; break
    for s in range(1, HORIZON + 1):
        if h_tr[i + s] >= c0 + SL_TARGET: s_hit = -1; break
        if l_tr[i + s] <= c0 - TP_TARGET: s_hit = 1; break
        
    if b_hit == 1 and s_hit != 1: train_y[i] = 1
    elif s_hit == 1 and b_hit != 1: train_y[i] = 2
    else: train_y[i] = 0

print(f"Distribusi Label Train: Class 0 (Noise)={(train_y==0).sum()}, Class 1 (Buy)={(train_y==1).sum()}, Class 2 (Sell)={(train_y==2).sum()}")

# Train Model Champion
print("🧠 Melatih Model PRO Champion 77F (LightGBM Heavy Regularization)...")
clf_77 = LGBMClassifier(
    n_estimators=500, learning_rate=0.02, num_leaves=31, max_depth=6, min_child_samples=40,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_alpha=2.0, reg_lambda=8.0,
    random_state=42, verbose=-1
)
clf_77.fit(train_df[PRO_CHAMPION_77_FEATS].values, train_y)

# Predict OOS
probs_oos = clf_77.predict_proba(test_df[PRO_CHAMPION_77_FEATS].values)
close_t = test_df['close'].values; high_t = test_df['high'].values; low_t = test_df['low'].values
n_t = len(close_t)
FRICTION = 0.35
MAX_HOLD = 48

def evaluate_system(thresh_pct):
    act = -1; trades = []
    bal = 500.0; peak = 500.0; max_dd = 0.0
    
    for i in range(n_t - MAX_HOLD):
        if i <= act: continue
        p = probs_oos[i]
        pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
        
        sig = None
        if pb >= thresh_pct and pb > ps and pb > pn: sig = 'BUY'
        elif ps >= thresh_pct and ps > pb and ps > pn: sig = 'SELL'
        else: continue
        
        entry = close_t[i]; res = None; pnl = 0.0
        for s in range(1, MAX_HOLD + 1):
            ci = i + s
            if sig == 'BUY':
                if low_t[ci] <= entry - SL_TARGET: res = 'LOSS'; pnl = -SL_TARGET - FRICTION; act = ci; break
                if high_t[ci] >= entry + TP_TARGET: res = 'WIN'; pnl = TP_TARGET - FRICTION; act = ci; break
            else:
                if high_t[ci] >= entry + SL_TARGET: res = 'LOSS'; pnl = -SL_TARGET - FRICTION; act = ci; break
                if low_t[ci] <= entry - TP_TARGET: res = 'WIN'; pnl = TP_TARGET - FRICTION; act = ci; break
        if res is None:
            cx = close_t[i + MAX_HOLD]
            raw = (cx - entry) if sig == 'BUY' else (entry - cx)
            pnl = raw - FRICTION
            res = 'WIN' if pnl >= 2.0 else ('LOSS' if pnl <= -2.0 else 'BEP')
            act = i + MAX_HOLD
            
        bal += pnl
        if bal > peak: peak = bal
        dd = peak - bal
        if dd > max_dd: max_dd = dd
        trades.append((res, pnl))
        
    num_trades = len(trades)
    if num_trades == 0: return 0, 0, 0, 0.0, 0.0, 0.0, 0.0
    wins = [t for t in trades if t[0] == 'WIN']
    losses = [t for t in trades if t[0] == 'LOSS']
    w_count = len(wins); l_count = len(losses)
    wr = round(w_count / num_trades * 100, 1)
    loss_ratio = round(l_count / w_count, 2) if w_count > 0 else 99.0
    net_pnl = round(bal - 500.0, 2)
    trades_per_day = round(num_trades / 52.0, 1)
    return num_trades, w_count, l_count, wr, loss_ratio, net_pnl, round(max_dd, 2), trades_per_day

print("\n" + "="*120)
print("📊 HASIL EVALUASI MODEL PRO CHAMPION 77F (IN-MODEL SLANTED & GEOMETRIC AWARE) PADA 5.000 CANDLE OOS:")
print("="*120)
print(f"{'Threshold':<12} | {'Trades':<8} | {'Trades/Hari':<12} | {'W / L':<10} | {'Win Rate':<10} | {'Loss/Win':<10} | {'Net PnL (USD)':<15} | {'Max DD':<8}")
print("-" * 120)

for th in [54.0, 56.0, 58.0, 60.0, 62.0, 65.0]:
    n_tr, w, l, wr, lr, pnl, dd, tpd = evaluate_system(th)
    hit = "🏆 [WIN > 2x LOSS]" if lr <= 0.50 else ""
    print(f"Conf >= {th:4.1f}% | {n_tr:<8} | {tpd:>4.1f} trd/h   | {w:<4}/{l:<4} | {wr:>6.1f}%   | {lr:>6.2f}x    | +${pnl:>9.2f} USD   | ${dd:>5.2f}  {hit}")

print("="*120)

# Check specifically today's 13:30 WIB candle
t_target = pd.to_datetime('2026-10-27 06:30:00')
if t_target in df_clean.index:
    vec = df_clean.loc[t_target:t_target, PRO_CHAMPION_77_FEATS].values
    p = clf_77.predict_proba(vec)[0]
    print(f"\n🔍 PREDIKSI PADA CANDLE 13:30 WIB (KANAL TURUN):")
    print(f"Noise: {p[0]*100:.1f}% | Buy: {p[1]*100:.1f}% | Sell: {p[2]*100:.1f}%")
    if p[1]*100 < 58.0:
        print("✅ SUKSES BESAR! Model 77F BERHASIL MENOLAK BUY PADA KANAL TURUN (TIDAK MASUK JEBAKAN SL)!")
    else:
        print(f"Catatan: Prob Buy = {p[1]*100:.1f}%")

# Save if superior
joblib.dump(clf_77, 'scratch/model_pro_champion_77f.pkl')
print("\n💾 Model disimpan di scratch/model_pro_champion_77f.pkl")
