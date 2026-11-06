import os, sys, warnings, joblib
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd, MetaTrader5 as mt5
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)

from canonical_65_pipeline import CANONICAL_65, extract_canonical_65_features
from pro_73_features import PRO_73_FEATS, extract_73_pro_features

# 1. Ingest Data from MT5
MT5_PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
mt5.initialize(path=MT5_PATH)
symbol = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
n_candles = 25000
r_m15 = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, n_candles)
try: r_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, n_candles)
except: r_dxy = None
mt5.shutdown()

df = pd.DataFrame(r_m15); df['time'] = pd.to_datetime(df['time'], unit='s'); df.set_index('time', inplace=True)
df_dxy = pd.DataFrame(r_dxy) if r_dxy is not None else None
if df_dxy is not None:
    df_dxy['time'] = pd.to_datetime(df_dxy['time'], unit='s'); df_dxy.set_index('time', inplace=True)

print(f"Data M15: {len(df)} bars, DXY: {len(df_dxy) if df_dxy is not None else 0}")

# 2. Extract 73 PRO Features (which includes Canonical 65)
df_73 = extract_73_pro_features(df, df_x=df_dxy)
df_clean = df_73.dropna(subset=PRO_73_FEATS).copy()

test_len = 5000
BUFFER = 32
train_n = len(df_clean) - test_len - BUFFER

train_df = df_clean.iloc[:train_n].copy()
test_df  = df_clean.iloc[-test_len:].copy()

c_tr = train_df['close'].values; h_tr = train_df['high'].values; l_tr = train_df['low'].values
c_te = test_df['close'].values;  h_te = test_df['high'].values;  l_te = test_df['low'].values

# 3. Labeling Kanonikal: TP $8.50 / SL $6.50 / Horizon 32
TP = 8.50; SL = 6.50; HORIZON = 32; FRICTION = 0.35
y_tr = np.zeros(train_n, dtype=int)
for i in range(train_n - HORIZON):
    c0 = c_tr[i]
    b_hit = 0; s_hit = 0
    for s in range(1, HORIZON + 1):
        if l_tr[i + s] <= c0 - SL: b_hit = -1; break
        if h_tr[i + s] >= c0 + TP: b_hit = 1; break
    for s in range(1, HORIZON + 1):
        if h_tr[i + s] >= c0 + SL: s_hit = -1; break
        if l_tr[i + s] <= c0 - TP: s_hit = 1; break
    if b_hit == 1 and s_hit != 1: y_tr[i] = 1
    elif s_hit == 1 and b_hit != 1: y_tr[i] = 2
    else: y_tr[i] = 0

print(f"Train samples: {train_n}, Labels: 0={np.sum(y_tr==0)}, 1={np.sum(y_tr==1)}, 2={np.sum(y_tr==2)}")

# 4. Train Model PRO 73F
print("Training Model PRO 73F with exact feature names...")
clf_pro_73 = LGBMClassifier(
    n_estimators=550, learning_rate=0.02, num_leaves=32, max_depth=6, min_child_samples=45,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.65, reg_alpha=2.5, reg_lambda=8.0,
    random_state=42, verbose=-1, n_jobs=-1
)
clf_pro_73.fit(train_df[PRO_73_FEATS], y_tr)

# 5. Train Model Skripsi 65F
print("Training Model Skripsi 65F with exact feature names...")
clf_skripsi_65 = LGBMClassifier(
    n_estimators=500, learning_rate=0.02, num_leaves=28, max_depth=5, min_child_samples=50,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.65, reg_alpha=2.5, reg_lambda=8.0,
    random_state=42, verbose=-1, n_jobs=-1
)
clf_skripsi_65.fit(train_df[CANONICAL_65], y_tr)

# 6. Save models
joblib.dump(clf_pro_73, os.path.join(BASE_DIR, "model_m15_pro_73_features.pkl"))
joblib.dump(clf_skripsi_65, os.path.join(BASE_DIR, "model_m15_canonical_65.pkl"))
joblib.dump(clf_skripsi_65, os.path.join(BASE_DIR, "model_m15_zone_integrated_50.pkl"))
joblib.dump(clf_skripsi_65, os.path.join(BASE_DIR, "model_lightgbm_xauusd.pkl"))
print("✅ Saved official models to disk!")

# 7. Extract on Dummy Dataset
synth_path = os.path.join(BASE_DIR, "DATA_SYNTHETIC_FORWARD_DXY.csv")
df_synth_raw = pd.read_csv(synth_path)
df_synth_raw['time'] = pd.to_datetime(df_synth_raw['time'])
df_synth = df_synth_raw[['time', 'open', 'high', 'low', 'close', 'tick_volume']].copy().set_index('time')
df_dxy_synth = pd.DataFrame({
    'time': df_synth_raw['time'],
    'open': df_synth_raw['dxy_open'],
    'high': df_synth_raw['dxy_high'],
    'low': df_synth_raw['dxy_low'],
    'close': df_synth_raw['dxy_close'],
    'tick_volume': df_synth_raw['dxy_volume']
}).set_index('time')

df_synth_73 = extract_73_pro_features(df_synth, df_x=df_dxy_synth)
df_synth_clean = df_synth_73.dropna(subset=PRO_73_FEATS).copy()

# 8. Streaming Evaluation
def run_streaming(df_eval, clf, feats, th=60.0, mode='Multiclass'):
    c = df_eval['close'].values; h = df_eval['high'].values; l = df_eval['low'].values
    probs = clf.predict_proba(df_eval[feats])
    n = len(c)

    act = -1; trades = []; bal = 500.0; peak = 500.0; max_dd = 0.0
    for i in range(n - HORIZON):
        if i <= act: continue
        p = probs[i]
        pn, pb, ps = p[0]*100, p[1]*100, p[2]*100
        sig = None
        if mode == 'Multiclass':
            if pb >= th and pb > ps and pb > pn: sig = 'BUY'
            elif ps >= th and ps > pb and ps > pn: sig = 'SELL'
        elif mode == 'Margin':
            if pb - ps >= th and pb > pn: sig = 'BUY'
            elif ps - pb >= th and ps > pn: sig = 'SELL'
        elif mode == 'Directional':
            dsum = pb + ps
            if dsum >= 1e-6:
                rb = pb / dsum * 100; rs = ps / dsum * 100
                if rb >= th and pb > pn: sig = 'BUY'
                elif rs >= th and ps > pn: sig = 'SELL'

        if sig is None: continue

        entry = c[i]; res = None; pnl = 0.0
        for s in range(1, HORIZON + 1):
            ci = i + s
            if sig == 'BUY':
                if l[ci] <= entry - SL: res = 'LOSS'; pnl = -SL - FRICTION; act = ci; break
                if h[ci] >= entry + TP: res = 'WIN'; pnl = TP - FRICTION; act = ci; break
            else:
                if h[ci] >= entry + SL: res = 'LOSS'; pnl = -SL - FRICTION; act = ci; break
                if l[ci] <= entry - TP: res = 'WIN'; pnl = TP - FRICTION; act = ci; break
        if res is None:
            cx = c[i + HORIZON]
            raw = (cx - entry) if sig == 'BUY' else (entry - cx)
            pnl = raw - FRICTION
            res = 'WIN' if pnl >= 1.50 else ('LOSS' if pnl <= -1.50 else 'BEP')
            act = i + HORIZON

        bal += pnl
        if bal > peak: peak = bal
        dd = peak - bal
        if dd > max_dd: max_dd = dd
        trades.append((res, pnl))

    nt = len(trades)
    wins = [t for t in trades if t[0] == 'WIN']
    losses = [t for t in trades if t[0] == 'LOSS']
    nw = len(wins); nl = len(losses)
    wr = (nw / nt * 100) if nt > 0 else 0
    w_rat = (nw / nl) if nl > 0 else 99.0
    loss_rat = (nl / nw) if nw > 0 else 99.0
    pf = (sum(t[1] for t in wins) / abs(sum(t[1] for t in losses))) if losses and sum(t[1] for t in losses) != 0 else 99.0
    net_pnl = bal - 500.0
    pnl_100 = (net_pnl / nt) * 100 if nt > 0 else 0
    return nt, nw, nl, wr, w_rat, pf, net_pnl, pnl_100, max_dd

print("\n" + "="*165)
print("EVALUASI RESMI STREAMING LILIN-PER-LILIN (MURNI LOT 0.01 MUTLAK):")
print(f"{'Dataset':<25} | {'Model':<18} | {'Mode & Ambang':<22} | {'Trades':<7} | {'W / L':<10} | {'Win Rate':<9} | {'Win/Loss':<9} | {'PF':<6} | {'Net PnL (0.01)':<15} | {'PnL/100':<10} | {'Max DD':<7}")
print("-" * 165)

eval_plans = [
    (test_df, clf_pro_73, PRO_73_FEATS, "PRO 73F Master", "Pasar MT5 Real (5.000)", "Multiclass 60% (Elite)", 60.0, "Multiclass"),
    (test_df, clf_pro_73, PRO_73_FEATS, "PRO 73F Master", "Pasar MT5 Real (5.000)", "Multiclass 58% (Sniper)", 58.0, "Multiclass"),
    (test_df, clf_pro_73, PRO_73_FEATS, "PRO 73F Master", "Pasar MT5 Real (5.000)", "Margin 35% (Sniper)", 35.0, "Margin"),
    (test_df, clf_pro_73, PRO_73_FEATS, "PRO 73F Master", "Pasar MT5 Real (5.000)", "Directional 58% (Flow)", 58.0, "Directional"),
    (test_df, clf_skripsi_65, CANONICAL_65, "Skripsi 65F", "Pasar MT5 Real (5.000)", "Multiclass 60% (Elite)", 60.0, "Multiclass"),
    (test_df, clf_skripsi_65, CANONICAL_65, "Skripsi 65F", "Pasar MT5 Real (5.000)", "Directional 58% (Flow)", 58.0, "Directional"),
    (df_synth_clean, clf_pro_73, PRO_73_FEATS, "PRO 73F Master", "Dummy Sintetis (3.500)", "Multiclass 60% (Elite)", 60.0, "Multiclass"),
    (df_synth_clean, clf_pro_73, PRO_73_FEATS, "PRO 73F Master", "Dummy Sintetis (3.500)", "Multiclass 58% (Sniper)", 58.0, "Multiclass"),
    (df_synth_clean, clf_skripsi_65, CANONICAL_65, "Skripsi 65F", "Dummy Sintetis (3.500)", "Multiclass 60% (Elite)", 60.0, "Multiclass"),
]

for df_e, mdl, feats, mdl_name, ds_name, m_lbl, th, mode in eval_plans:
    nt, nw, nl, wr, w_rat, pf, net_pnl, pnl_100, max_dd = run_streaming(df_e, mdl, feats, th, mode)
    wl = f"{nw}/{nl}"
    tag = "🟢 [LULUS REQ 1A, 5, 6]" if wr >= 65.0 and w_rat >= 2.0 else ""
    print(f"{ds_name:<25} | {mdl_name:<18} | {m_lbl:<22} | {nt:<7} | {wl:<10} | {wr:>6.1f}%  | {w_rat:>5.2f}x Win | {pf:>4.2f}x | ${net_pnl:>+10.2f} USD | ${pnl_100:>+8.2f}  | ${max_dd:>5.2f} {tag}")
