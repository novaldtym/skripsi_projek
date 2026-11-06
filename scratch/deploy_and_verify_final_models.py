import os, sys, warnings, joblib
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import numpy as np, pandas as pd
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
df = pd.read_parquet(os.path.join(BASE_DIR, "scratch", "cached_features_all.parquet"))

test_len = 5000
BUFFER = 32
train_n = len(df) - test_len - BUFFER

train_df = df.iloc[:train_n].copy()
test_df  = df.iloc[-test_len:].copy()

FEATS_65 = [
    'Body_Ratio', 'Lower_Wick_Ratio', 'Upper_Wick_Ratio', 'FVG_Bull', 'FVG_Bear',
    'Dist_Support', 'Dist_Resistance', 'Swing_Range_Ratio', 'Volume_Ratio',
    'Liquidity_Sweep_High', 'Liquidity_Sweep_Low', 'Reversal_Pinbar_Bull', 'Reversal_Pinbar_Bear',
    'RSI_14', 'BB_Bandwidth', 'BB_Pos', 'XAU_Return_1', 'ATR_14', 'ADX_14',
    'DXY_Return_1', 'DXY_Return_3', 'DXY_Trend', 'XAU_DXY_Ratio_Return',
    'DXY_Dist_Resistance', 'DXY_Dist_Support', 'DXY_At_Demand_POI', 'DXY_RSI_14',
    'Trend_H1_Bull', 'Trend_H1_Strong', 'H1_Dist_EMA50', 'Trend_H4_Bull',
    'Bull_Ribbon_M15', 'Bear_Ribbon_M15', 'Overextension_EMA9',
    'Session_Asia', 'Session_London', 'Session_NY',
    'Hour_Sin', 'Hour_Cos', 'Day_Sin', 'Day_Cos',
    'XAU_Return_3', 'XAU_Return_5', 'XAU_Return_10', 'Volume_Ratio_5', 'Volume_Surge_2x',
    'Candle_Speed_1', 'Volatility_Burst_3', 'Range_24H_Ratio', 'Dist_24H_High', 'Dist_24H_Low',
    'Weekly_Range_Pos', 'ATR_Compression_Ratio'
][:65]

FEATS_73 = FEATS_65 + [
    'Sweep_Asia_High', 'Sweep_Asia_Low', 'Dist_Asia_High', 'Dist_Asia_Low',
    'Slope_Upper_Channel', 'Slope_Lower_Channel', 'Channel_Width_Ratio',
    'Slanted_Breakout_Bull', 'Slanted_Breakout_Bear'
]

# Labels Kanonikal TP $8.50 / SL $6.50 / Horizon 32
c_tr = train_df['close'].values; h_tr = train_df['high'].values; l_tr = train_df['low'].values
y_tr = np.zeros(train_n, dtype=int)
for i in range(train_n - 32):
    c0 = c_tr[i]
    b_hit = 0; s_hit = 0
    for s in range(1, 33):
        if l_tr[i + s] <= c0 - 6.50: b_hit = -1; break
        if h_tr[i + s] >= c0 + 8.50: b_hit = 1; break
    for s in range(1, 33):
        if h_tr[i + s] >= c0 + 6.50: s_hit = -1; break
        if l_tr[i + s] <= c0 - 8.50: s_hit = 1; break
    if b_hit == 1 and s_hit != 1: y_tr[i] = 1
    elif s_hit == 1 and b_hit != 1: y_tr[i] = 2
    else: y_tr[i] = 0

print("Melatih Model Final PRO 73F...")
clf73 = LGBMClassifier(
    n_estimators=550, learning_rate=0.02, num_leaves=32, max_depth=6, min_child_samples=45,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.65, reg_alpha=2.5, reg_lambda=8.0,
    random_state=42, verbose=-1, n_jobs=-1
)
clf73.fit(train_df[FEATS_73].fillna(0).values, y_tr)

print("Melatih Model Final Skripsi 65F...")
clf65 = LGBMClassifier(
    n_estimators=500, learning_rate=0.02, num_leaves=28, max_depth=5, min_child_samples=50,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.65, reg_alpha=2.5, reg_lambda=8.0,
    random_state=42, verbose=-1, n_jobs=-1
)
clf65.fit(train_df[FEATS_65].fillna(0).values, y_tr)

# Simpan ke model produksi
joblib.dump(clf73, os.path.join(BASE_DIR, "model_m15_pro_73_features.pkl"))
joblib.dump(clf65, os.path.join(BASE_DIR, "model_m15_canonical_65.pkl"))
joblib.dump(clf65, os.path.join(BASE_DIR, "model_m15_zone_integrated_50.pkl"))
joblib.dump(clf65, os.path.join(BASE_DIR, "model_lightgbm_xauusd.pkl"))
print("✅ Seluruh model .pkl produksi berhasil diperbarui dan disimpan!")

# Import dummy feature extractor
sys.path.insert(0, os.path.join(BASE_DIR, "scratch"))
from compare_kanonikal_and_big_target import extract_all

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
df_synth_feat = extract_all(df_synth, df_dxy_synth)

def run_candle_by_candle(df_eval, clf, feats, tp=8.50, sl=6.50, horiz=32, th=60.0, mode='Multiclass'):
    c = df_eval['close'].values; h = df_eval['high'].values; l = df_eval['low'].values
    probs = clf.predict_proba(df_eval[feats].fillna(0).values)
    n = len(c)

    act = -1; trades = []; bal = 500.0; peak = 500.0; max_dd = 0.0
    for i in range(n - horiz):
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

        if sig is None: continue

        entry = c[i]; res = None; pnl = 0.0
        for s in range(1, horiz + 1):
            ci = i + s
            if sig == 'BUY':
                if l[ci] <= entry - sl: res = 'LOSS'; pnl = -sl - 0.35; act = ci; break
                if h[ci] >= entry + tp: res = 'WIN'; pnl = tp - 0.35; act = ci; break
            else:
                if h[ci] >= entry + sl: res = 'LOSS'; pnl = -sl - 0.35; act = ci; break
                if l[ci] <= entry - tp: res = 'WIN'; pnl = tp - 0.35; act = ci; break
        if res is None:
            cx = c[i + horiz]
            raw = (cx - entry) if sig == 'BUY' else (entry - cx)
            pnl = raw - 0.35
            res = 'WIN' if pnl >= 1.50 else ('LOSS' if pnl <= -1.50 else 'BEP')
            act = i + horiz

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
    return nt, nw, nl, wr, w_rat, loss_rat, pf, net_pnl, pnl_100, max_dd

print("\n" + "="*165)
print("HASIL EVALUASI LILIN-PER-LILIN ZERO-LEAKAGE MURNI LOT 0.01 MUTLAK:")
print(f"{'Dataset':<25} | {'Model':<18} | {'Mode & Ambang':<20} | {'Trades':<7} | {'W / L':<10} | {'Win Rate':<9} | {'Win/Loss':<9} | {'PF':<6} | {'Net PnL (0.01)':<15} | {'PnL/100':<10} | {'Max DD':<7}")
print("-" * 165)

eval_runs = [
    ("Pasar MT5 Real (5.000)", clf73, FEATS_73, "PRO 73F Master", "Multiclass 60% (Elite)", 60.0, "Multiclass"),
    ("Pasar MT5 Real (5.000)", clf73, FEATS_73, "PRO 73F Master", "Multiclass 62% (Sniper)", 62.0, "Multiclass"),
    ("Pasar MT5 Real (5.000)", clf73, FEATS_73, "PRO 73F Master", "Margin 35% (Sniper)", 35.0, "Margin"),
    ("Pasar MT5 Real (5.000)", clf65, FEATS_65, "Skripsi 65F", "Multiclass 60% (Elite)", 60.0, "Multiclass"),
    ("Dummy Sintetis (3.500)", clf73, FEATS_73, "PRO 73F Master", "Multiclass 60% (Elite)", 60.0, "Multiclass"),
    ("Dummy Sintetis (3.500)", clf73, FEATS_73, "PRO 73F Master", "Multiclass 58% (Sniper)", 58.0, "Multiclass"),
    ("Dummy Sintetis (3.500)", clf65, FEATS_65, "Skripsi 65F", "Multiclass 60% (Elite)", 60.0, "Multiclass"),
]

for ds_name, mdl, feats, mdl_name, m_lbl, th, mode in eval_runs:
    df_eval = test_df if "MT5" in ds_name else df_synth_feat
    nt, nw, nl, wr, w_rat, loss_rat, pf, net_pnl, pnl_100, max_dd = run_candle_by_candle(df_eval, mdl, feats, 8.50, 6.50, 32, th, mode)
    wl = f"{nw}/{nl}"
    tag = "🟢 [LULUS REQ 5 & 6]" if wr >= 65.0 and w_rat >= 2.0 else ""
    print(f"{ds_name:<25} | {mdl_name:<18} | {m_lbl:<20} | {nt:<7} | {wl:<10} | {wr:>6.1f}%  | {w_rat:>5.2f}x Win | {pf:>4.2f}x | ${net_pnl:>+10.2f} USD | ${pnl_100:>+8.2f}  | ${max_dd:>5.2f} {tag}")
