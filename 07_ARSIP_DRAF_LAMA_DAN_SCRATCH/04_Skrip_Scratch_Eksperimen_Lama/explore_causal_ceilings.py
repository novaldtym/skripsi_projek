import os, sys, warnings, importlib.util
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

BASE = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE)

import joblib
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
from sklearn.metrics import roc_auc_score, log_loss, accuracy_score
import real_macro_pipeline as rmp

# Load pre-fix leaky extractor safely from mempermudah
spec = importlib.util.spec_from_file_location(
    "old_rmp", os.path.join(BASE, "mempermudah", "real_macro_pipeline.py")
)
old_rmp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old_rmp)

TP = 8.50
SL = 6.50
FRICTION = 0.35
TEST_LEN = 5000
BUFFER = 96

mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
sym = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
n_total = 25032
r_m15 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, n_total)
r_h1  = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1, 0, 8000)
r_h4  = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4, 0, 2500)
mt5.symbol_select("DXY", True)
r_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, n_total)
mt5.shutdown()

def to_df(rates):
    d = pd.DataFrame(rates)
    d['time'] = pd.to_datetime(d['time'], unit='s')
    d.set_index('time', inplace=True)
    return d

df_m15 = to_df(r_m15); df_h1 = to_df(r_h1); df_h4 = to_df(r_h4); df_dxy = to_df(r_dxy)

# ---------------------------------------------------------------------------
# SECTION A: EXACT CONTROLLED LEAKAGE ABLATION ON OLD BACKUP REF 19 & REF 23
# ---------------------------------------------------------------------------
print("=" * 115)
print("  SECTION A: CONTROLLED LEAKAGE ABLATION ON PRE-FIX BACKUP REF 19 & REF 23 (OOS 5,000 BARS)")
print("=" * 115)

def build_old_ref23_matrix(df_in, h1_in, h4_in, dxy_in):
    f = old_rmp.extract_real_macro_features(df_in, df_h1=h1_in, df_h4=h4_in, df_dxy=dxy_in)
    c = f['close'].values; h = f['high'].values; l = f['low'].values; o = f['open'].values
    s_hi40 = f['high'].rolling(40, min_periods=20).max().values
    s_lo40 = f['low'].rolling(40, min_periods=20).min().values
    s_rng40 = np.maximum(s_hi40 - s_lo40, 0.01)
    pd_rat = np.clip((c - s_lo40) / s_rng40, 0.0, 1.0)
    atr14 = f['ATR_14'].values
    rng = np.maximum(h - l, 0.01)
    up_w = np.maximum(0.0, h - np.maximum(o, c)) / rng
    lo_w = np.maximum(0.0, np.minimum(o, c) - l) / rng
    f['PD_Array_Ratio'] = pd_rat
    f['Anti_FOMO_Exhaustion_Bull'] = np.where(c > o, np.maximum(0.0, (c - o) / (atr14 + 1e-6) - 1.0), 0.0)
    f['Anti_FOMO_Exhaustion_Bear'] = np.where(c < o, np.maximum(0.0, (o - c) / (atr14 + 1e-6) - 1.0), 0.0)
    f['Rejection_Wick_Floor'] = np.where(pd_rat < 0.35, lo_w, 0.0)
    f['Rejection_Wick_Ceiling'] = np.where(pd_rat > 0.65, up_w, 0.0)
    sh10 = f['high'].shift(1).rolling(10, min_periods=5).max().values
    sl10 = f['low'].shift(1).rolling(10, min_periods=5).min().values
    sb = np.where((h > sh10) & (c < sh10) & (up_w >= 0.30), 1.0, 0.0)
    sbu = np.where((l < sl10) & (c > sl10) & (lo_w >= 0.30), 1.0, 0.0)
    f['Liquidity_Sweep_Signal'] = sbu - sb
    cols23 = list(old_rmp.FEATS_PRO_73) + [
        'PD_Array_Ratio', 'Anti_FOMO_Exhaustion_Bull', 'Anti_FOMO_Exhaustion_Bear',
        'Rejection_Wick_Floor', 'Rejection_Wick_Ceiling', 'Liquidity_Sweep_Signal'
    ]
    return f, cols23

def sim_pure(p_buy, p_sell, p_hold, df_eval, th=0.545, max_hold=None, friction=FRICTION):
    c = df_eval['close'].values; h = df_eval['high'].values; l = df_eval['low'].values
    n = len(c); in_pos = False; pt = 0; ep = 0.0; ei = 0; trades = []; eq = 500.0; eqs = [eq]
    for i in range(n):
        if in_pos:
            bars = i - ei
            if pt == 1:
                if l[i] <= ep - SL: pnl = -SL - friction; eq += pnl; trades.append((pnl, -1, bars)); in_pos = False
                elif h[i] >= ep + TP: pnl = TP - friction; eq += pnl; trades.append((pnl, 1, bars)); in_pos = False
                elif max_hold and bars >= max_hold: pnl = (c[i]-ep)-friction; eq+=pnl; trades.append((pnl, 1 if pnl>0.25 else -1, bars)); in_pos=False
            else:
                if h[i] >= ep + SL: pnl = -SL - friction; eq += pnl; trades.append((pnl, -1, bars)); in_pos = False
                elif l[i] <= ep - TP: pnl = TP - friction; eq += pnl; trades.append((pnl, 1, bars)); in_pos = False
                elif max_hold and bars >= max_hold: pnl = (ep-c[i])-friction; eq+=pnl; trades.append((pnl, 1 if pnl>0.25 else -1, bars)); in_pos=False
        if not in_pos and i < n - 1:
            pb = float(p_buy[i]); ps = float(p_sell[i]); pn = float(p_hold[i]) if p_hold is not None else 0.0
            if pb >= th and pb > ps and pb > pn: in_pos = True; pt = 1; ep = c[i]; ei = i
            elif ps >= th and ps > pb and ps > pn: in_pos = True; pt = 2; ep = c[i]; ei = i
        eqs.append(eq)
    nt = len(trades)
    if nt == 0: return dict(trades=0, win=0, loss=0, wr=0.0, pf=0.0, pnl=0.0, dd=0.0)
    w = sum(1 for t in trades if t[1]==1); gw = sum(t[0] for t in trades if t[0]>0); gl = abs(sum(t[0] for t in trades if t[0]<=0))
    arr = np.array(eqs); dd = float(np.max(np.maximum.accumulate(arr) - arr))
    return dict(trades=nt, win=w, loss=nt-w, wr=w/nt*100, pf=(gw/gl if gl>0 else 99), pnl=sum(t[0] for t in trades), dd=dd)

# Shift HTF by +1 bar duration to remove ONLY H1/H4 future-close peek while keeping identical old schema!
df_h1_closed = df_h1.copy(); df_h1_closed.index = df_h1_closed.index + pd.Timedelta(hours=1)
df_h4_closed = df_h4.copy(); df_h4_closed.index = df_h4_closed.index + pd.Timedelta(hours=4)

f_old_leaky, cols23_old = build_old_ref23_matrix(df_m15, df_h1, df_h4, df_dxy)
f_old_htf_fixed, _      = build_old_ref23_matrix(df_m15, df_h1_closed, df_h4_closed, df_dxy)

oos_lk  = f_old_leaky.iloc[-TEST_LEN:]
oos_fix = f_old_htf_fixed.iloc[-TEST_LEN:]

bk19 = joblib.load(os.path.join(BASE, "backup_pre_causal_fix", "model_m15_skripsi_65f_real_macro_v19.pkl"))
bk23 = joblib.load(os.path.join(BASE, "backup_pre_causal_fix", "model_m15_pro_79f_quant_trader_v23.pkl"))

for mname, mod, cols in [("Backup Ref19", bk19, list(old_rmp.FEATS_SKRIPSI_65)), ("Backup Ref23", bk23, cols23_old)]:
    p_lk  = mod.predict_proba(oos_lk[cols].values)
    p_fix = mod.predict_proba(oos_fix[cols].values)
    for tag, pr, mh in [
        ("LEAKY H1/H4  | H=8 close",  p_lk,  8),
        ("LEAKY H1/H4  | Pure TP/SL", p_lk,  None),
        ("CAUSAL H1/H4 | H=8 close",  p_fix, 8),
        ("CAUSAL H1/H4 | Pure TP/SL", p_fix, None),
    ]:
        r = sim_pure(pr[:,1], pr[:,2], pr[:,0], oos_lk, th=0.545, max_hold=mh)
        print(f"  {mname:13s} | {tag:25s} -> {r['trades']:4d} tr ({r['win']:3d}W/{r['loss']:3d}L) WR={r['wr']:5.1f}% PF={r['pf']:4.2f} Net=${r['pnl']:+8.2f} DD=${r['dd']:6.2f}")


# ---------------------------------------------------------------------------
# SECTION B: CAUSAL DATA + SINGLE/MULTI-MODEL PARETO ON PURGED 5-FOLD CV
# ---------------------------------------------------------------------------
print("\n" + "=" * 115)
print("  SECTION B: GENUINE CAUSAL PARETO FRONTIER (TRAIN PURGED 5-FOLD CV -> SEALED OOS VALIDATION)")
print("=" * 115)

df_causal = rmp.extract_real_macro_features(df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy)
train_end = len(df_causal) - TEST_LEN - BUFFER
train_df = df_causal.iloc[:train_end].copy()
oos_df   = df_causal.iloc[-TEST_LEN:].copy()

def label_tb(df_sub, horizon=48):
    c = df_sub['close'].values; h = df_sub['high'].values; l = df_sub['low'].values
    n = len(c); y = np.zeros(n, dtype=int)
    for i in range(n - horizon):
        c0 = c[i]; bh = bb = sh = sb = 0
        for s in range(1, horizon + 1):
            if l[i+s] <= c0 - SL: bh = -1; bb = s; break
            if h[i+s] >= c0 + TP: bh = 1;  bb = s; break
        for s in range(1, horizon + 1):
            if h[i+s] >= c0 + SL: sh = -1; sb = s; break
            if l[i+s] <= c0 - TP: sh = 1;  sb = s; break
        if bh == 1 and sh != 1: y[i] = 1
        elif sh == 1 and bh != 1: y[i] = 2
        elif bh == 1 and sh == 1: y[i] = 1 if bb < sb else (2 if sb < bb else 0)
    return y

def first_passage_labels(df_sub, max_wait=96):
    c = df_sub['close'].values; h = df_sub['high'].values; l = df_sub['low'].values
    n = len(c); br = np.zeros(n, dtype=np.int8); sr = np.zeros(n, dtype=np.int8)
    for i in range(n - 1):
        c0 = c[i]; lim = min(n - 1 - i, max_wait)
        for k in range(1, lim + 1):
            if l[i+k] <= c0 - SL: br[i] = -1; break
            if h[i+k] >= c0 + TP: br[i] = 1;  break
        for k in range(1, lim + 1):
            if h[i+k] >= c0 + SL: sr[i] = -1; break
            if l[i+k] <= c0 - TP: sr[i] = 1;  break
    return br, sr

# 1. Inspect top causal univariate correlations / AUCs on TRAIN ONLY
br_tr, sr_tr = first_passage_labels(train_df, max_wait=96)
vb = br_tr != 0; vs = sr_tr != 0
yb_tr = (br_tr == 1).astype(int); ys_tr = (sr_tr == 1).astype(int)

print("\nTop 15 Single Features by Unbiased Train AUC (Predicting Causal First-Passage BUY or SELL):")
aucs = []
for col in rmp.FEATS_REF_23:
    v = train_df[col].values.astype(float)
    mb = vb & np.isfinite(v)
    ms = vs & np.isfinite(v)
    if mb.sum() < 100 or len(np.unique(yb_tr[mb])) < 2:
        ab = 0.5
    else:
        ab = roc_auc_score(yb_tr[mb], v[mb]); ab = max(ab, 1-ab)
    if ms.sum() < 100 or len(np.unique(ys_tr[ms])) < 2:
        as_ = 0.5
    else:
        as_ = roc_auc_score(ys_tr[ms], v[ms]); as_ = max(as_, 1-as_)
    aucs.append((max(ab, as_), ab, as_, int(np.isnan(v).sum()), col))
aucs.sort(reverse=True)
for mx, ab, as_, nnan, col in aucs[:15]:
    print(f"  {col:26s}: maxAUC={mx*100:.2f}% (BUY={ab*100:.2f}%, SELL={as_*100:.2f}%, NaN={nnan})")

# 2. Test strong causal configurations on Purged 5-Fold CV + Pareto sweep!
n = len(train_df); k = 5; fsz = n // k

def run_3c_cv(feats, horizon, params, seeds=(42,), sample_w=None):
    y = label_tb(train_df, horizon=horizon)
    X = train_df[feats].values
    oof = np.zeros((n, 3), dtype=np.float64)
    for f in range(k):
        v0 = f*fsz; v1 = (f+1)*fsz if f < k-1 else n
        tr = np.concatenate([a for a in [np.arange(0, max(0, v0-BUFFER)), np.arange(min(n, v1+BUFFER), n)] if len(a)>0])
        pf = np.zeros((v1-v0, 3), dtype=np.float64)
        for sd in seeds:
            pm = dict(params); pm['random_state'] = sd
            clf = LGBMClassifier(**pm)
            if sample_w is not None:
                clf.fit(X[tr], y[tr], sample_weight=sample_w[tr])
            else:
                clf.fit(X[tr], y[tr])
            pf += clf.predict_proba(X[v0:v1]) / len(seeds)
        oof[v0:v1] = pf
    return y, oof

def run_bin_cv(feats, max_wait, params, seeds=(42,)):
    X = train_df[feats].values
    pbo = np.zeros(n); pso = np.zeros(n)
    for f in range(k):
        v0 = f*fsz; v1 = (f+1)*fsz if f < k-1 else n
        tr = np.concatenate([a for a in [np.arange(0, max(0, v0-BUFFER)), np.arange(min(n, v1+BUFFER), n)] if len(a)>0])
        trb = tr[vb[tr]]; trs = tr[vs[tr]]
        pbf = np.zeros(v1-v0); psf = np.zeros(v1-v0)
        for sd in seeds:
            pm = dict(params); pm['random_state'] = sd
            cb = LGBMClassifier(**pm); cb.fit(X[trb], yb_tr[trb])
            cs = LGBMClassifier(**pm); cs.fit(X[trs], ys_tr[trs])
            pbf += cb.predict_proba(X[v0:v1])[:,1] / len(seeds)
            psf += cs.predict_proba(X[v0:v1])[:,1] / len(seeds)
        pbo[v0:v1] = pbf; pso[v0:v1] = psf
    return pbo, pso

def sweep_cv(label, pb, ps, ph, th_list):
    print(f"\n  [{label}]")
    best_score = (-1e9, None)
    for th in th_list:
        tt = tw = tl = posf = 0; tpnl = 0.0; mdd = 0.0
        for f in range(k):
            v0 = f*fsz; v1 = (f+1)*fsz if f < k-1 else n
            r = sim_pure(pb[v0:v1], ps[v0:v1], (ph[v0:v1] if ph is not None else None), train_df.iloc[v0:v1], th=th)
            tt += r['trades']; tw += r['win']; tl += r['loss']; tpnl += r['pnl']
            if r['pnl'] > 0: posf += 1
            if r['dd'] > mdd: mdd = r['dd']
        wr = tw/tt*100 if tt else 0
        gw = tw*(TP-FRICTION); gl = tl*(SL+FRICTION)
        pf = gw/gl if gl else 0
        p100 = tpnl/tt*100 if tt else 0
        per5k = tt * (5000.0 / n)
        print(f"    th={th*100:>5.1f}% -> AllCV={tt:>4d}tr (~{per5k:>3.0f}/5K) | {tw:>3d}W/{tl:>3d}L | WR={wr:5.1f}% | PF={pf:4.2f} | Net=${tpnl:+8.2f} ($/100=${p100:+5.1f}) | Folds+={posf}/5 | WorstFoldDD=${mdd:5.2f}")

P_L15 = dict(objective='multiclass', num_class=3, n_estimators=320, learning_rate=0.020,
             max_depth=4, num_leaves=15, min_child_samples=80, subsample=0.80, subsample_freq=1,
             colsample_bytree=0.70, reg_alpha=3.0, reg_lambda=8.0, min_split_gain=0.05, n_jobs=-1, verbose=-1)

P_SFT = dict(objective='multiclass', num_class=3, n_estimators=360, learning_rate=0.018,
             max_depth=4, num_leaves=12, min_child_samples=120, subsample=0.75, subsample_freq=1,
             colsample_bytree=0.55, reg_alpha=2.0, reg_lambda=10.0, min_split_gain=0.02, n_jobs=-1, verbose=-1)

P_SHALLOW = dict(objective='multiclass', num_class=3, n_estimators=450, learning_rate=0.015,
                 max_depth=3, num_leaves=7, min_child_samples=150, subsample=0.75, subsample_freq=1,
                 colsample_bytree=0.50, reg_alpha=2.0, reg_lambda=15.0, min_split_gain=0.02, n_jobs=-1, verbose=-1)

P_BIN = dict(objective='binary', n_estimators=400, learning_rate=0.015,
             max_depth=3, num_leaves=7, min_child_samples=150, subsample=0.75, subsample_freq=1,
             colsample_bytree=0.50, reg_alpha=2.0, reg_lambda=15.0, min_split_gain=0.02, n_jobs=-1, verbose=-1)

# Volatility-downweight extreme whipsaw noise bars (> 2.5 ATR expansion where $6.5 SL is < 1 candle)
atr_rel = train_df['ATR_Pct'].values / (pd.Series(train_df['ATR_Pct']).rolling(200, min_periods=20).median().fillna(train_df['ATR_Pct'].median()).values + 1e-9)
w_calm = np.clip(1.0 / np.maximum(atr_rel, 0.8), 0.5, 1.2)

for fn, fl in [("65F", rmp.FEATS_SKRIPSI_65), ("79F", rmp.FEATS_REF_23)]:
    _, p_h48 = run_3c_cv(fl, 48, P_L15, seeds=(42,))
    sweep_cv(f"3C-H48-Cur-{fn}", p_h48[:,1], p_h48[:,2], p_h48[:,0], [0.485, 0.500, 0.515, 0.525, 0.535, 0.545, 0.555, 0.565, 0.575])

    _, p_h48_bag = run_3c_cv(fl, 48, P_SFT, seeds=(11, 22, 33, 42, 77))
    sweep_cv(f"3C-H48-Bag5-{fn}", p_h48_bag[:,1], p_h48_bag[:,2], p_h48_bag[:,0], [0.485, 0.500, 0.515, 0.525, 0.535, 0.545, 0.555, 0.565, 0.575])

    _, p_h48_sh = run_3c_cv(fl, 48, P_SHALLOW, seeds=(11, 22, 33, 42, 77))
    sweep_cv(f"3C-H48-D3Bag5-{fn}", p_h48_sh[:,1], p_h48_sh[:,2], p_h48_sh[:,0], [0.485, 0.500, 0.515, 0.525, 0.535, 0.545, 0.555, 0.565])

    _, p_h48_wc = run_3c_cv(fl, 48, P_SFT, seeds=(11, 22, 33, 42, 77), sample_w=w_calm)
    sweep_cv(f"3C-H48-Bag5-CalmW-{fn}", p_h48_wc[:,1], p_h48_wc[:,2], p_h48_wc[:,0], [0.485, 0.500, 0.515, 0.525, 0.535, 0.545, 0.555, 0.565])

    pb_sh, ps_sh = run_bin_cv(fl, 96, P_BIN, seeds=(11, 22, 33, 42, 77))
    sweep_cv(f"BinOvR-W96-D3Bag5-{fn}", pb_sh, ps_sh, None, [0.480, 0.500, 0.520, 0.540, 0.555, 0.570, 0.585])

    # Dual-Consensus: 3C-H24 + 3C-H48 blend (pure probability average across horizons!)
    _, p_h24_bag = run_3c_cv(fl, 24, P_SFT, seeds=(11, 22, 33, 42, 77))
    p_blend = 0.5 * p_h24_bag + 0.5 * p_h48_bag
    sweep_cv(f"DualHorizon(H24+H48)-{fn}", p_blend[:,1], p_blend[:,2], p_blend[:,0], [0.485, 0.500, 0.515, 0.525, 0.535, 0.545, 0.555, 0.565])

print("\nDONE PURGED CV EXPLORATION.")

