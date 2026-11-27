import os, sys, warnings, time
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
import importlib.util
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

print("=" * 115)
print("  FORENSIC AUDIT & GENUINE ZERO-LEAKAGE CAUSAL FRONTIER RESEARCH")
print("=" * 115)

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

df_m15 = to_df(r_m15)
df_h1  = to_df(r_h1)
df_h4  = to_df(r_h4)
df_dxy = to_df(r_dxy)

t0 = time.time()
df_causal = rmp.extract_real_macro_features(df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy)
df_leaky  = old_rmp.extract_real_macro_features(df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy)
print(f"Feature extraction completed in {time.time() - t0:.2f}s | Bars={len(df_causal)}")

train_end = len(df_causal) - TEST_LEN - BUFFER
train_df = df_causal.iloc[:train_end].copy()
oos_df   = df_causal.iloc[-TEST_LEN:].copy()
oos_leaky = df_leaky.iloc[-TEST_LEN:].copy()
print(f"Train: {len(train_df)} bars ({train_df.index[0]} -> {train_df.index[-1]})")
print(f"Embargo: {BUFFER} bars | Sealed OOS: {len(oos_df)} bars ({oos_df.index[0]} -> {oos_df.index[-1]})")


def first_passage_outcomes(df_sub, tp=TP, sl=SL, max_wait=500):
    c = df_sub['close'].values; h = df_sub['high'].values; l = df_sub['low'].values
    n = len(c)
    b_res = np.zeros(n, dtype=np.int8)
    s_res = np.zeros(n, dtype=np.int8)
    b_dur = np.full(n, np.nan)
    s_dur = np.full(n, np.nan)
    for i in range(n - 1):
        c0 = c[i]
        lim = min(n - 1 - i, max_wait)
        for k in range(1, lim + 1):
            if l[i + k] <= c0 - sl:
                b_res[i] = -1; b_dur[i] = k; break
            if h[i + k] >= c0 + tp:
                b_res[i] = 1; b_dur[i] = k; break
        for k in range(1, lim + 1):
            if h[i + k] >= c0 + sl:
                s_res[i] = -1; s_dur[i] = k; break
            if l[i + k] <= c0 - tp:
                s_res[i] = 1; s_dur[i] = k; break
    return b_res, s_res, b_dur, s_dur


def simulate_probs(p_buy, p_sell, df_eval, mode="abs", th=0.545, p_hold=None,
                   tp=TP, sl=SL, friction=FRICTION, max_hold=None):
    c = df_eval['close'].values; h = df_eval['high'].values; l = df_eval['low'].values
    n = len(c)
    in_pos = False; pt = 0; ep = 0.0; entry_i = 0
    trades = []; eq = 500.0; eqs = [eq]
    for i in range(n):
        if in_pos:
            bars = i - entry_i
            if pt == 1:
                if l[i] <= ep - sl:
                    pnl = -sl - friction; eq += pnl; trades.append((pnl, -1, bars)); in_pos = False
                elif h[i] >= ep + tp:
                    pnl = tp - friction; eq += pnl; trades.append((pnl, 1, bars)); in_pos = False
                elif max_hold is not None and bars >= max_hold:
                    pnl = (c[i] - ep) - friction; eq += pnl; trades.append((pnl, 1 if pnl > 0.25 else -1, bars)); in_pos = False
            else:
                if h[i] >= ep + sl:
                    pnl = -sl - friction; eq += pnl; trades.append((pnl, -1, bars)); in_pos = False
                elif l[i] <= ep - tp:
                    pnl = tp - friction; eq += pnl; trades.append((pnl, 1, bars)); in_pos = False
                elif max_hold is not None and bars >= max_hold:
                    pnl = (ep - c[i]) - friction; eq += pnl; trades.append((pnl, 1 if pnl > 0.25 else -1, bars)); in_pos = False
        if not in_pos and i < n - 1:
            pb = float(p_buy[i]); ps = float(p_sell[i]); pn = float(p_hold[i]) if p_hold is not None else 0.0
            sig = 0
            if mode == "abs":
                if pb >= th and pb > ps and pb > pn: sig = 1
                elif ps >= th and ps > pb and ps > pn: sig = 2
            elif mode == "dir_ratio":
                s = pb + ps
                if s > 1e-9:
                    if (pb / s) >= th and pb > pn: sig = 1
                    elif (ps / s) >= th and ps > pn: sig = 2
            elif mode == "margin":
                if (pb - ps) >= th and pb > pn: sig = 1
                elif (ps - pb) >= th and ps > pn: sig = 2
            elif mode == "ovr":
                if pb >= th and pb > ps: sig = 1
                elif ps >= th and ps > pb: sig = 2
            if sig != 0:
                in_pos = True; pt = sig; ep = c[i]; entry_i = i
        eqs.append(eq)
    nt = len(trades)
    if nt == 0:
        return dict(trades=0, win=0, loss=0, wr=0.0, pf=0.0, pnl=0.0, dd=0.0, avg_bars=0.0)
    wins = sum(1 for t in trades if t[1] == 1)
    gw = sum(t[0] for t in trades if t[0] > 0)
    gl = abs(sum(t[0] for t in trades if t[0] <= 0))
    arr = np.array(eqs)
    dd = float(np.max(np.maximum.accumulate(arr) - arr))
    avg_bars = float(np.mean([t[2] for t in trades]))
    return dict(
        trades=nt, win=wins, loss=nt - wins, wr=wins / nt * 100.0,
        pf=(gw / gl if gl > 0 else 99.0), pnl=sum(t[0] for t in trades),
        dd=dd, avg_bars=avg_bars
    )


# ---------------------------------------------------------------------------
# PART 1: PHYSICAL MARKET REALITY + BACKUP LEAKY VS CAUSAL COMPARISON
# ---------------------------------------------------------------------------
print("\n" + "=" * 115)
print("  PART 1: PHYSICAL XAUUSD OOS REALITY & BACKUP MODEL FORENSICS")
print("=" * 115)

b_res, s_res, b_dur, s_dur = first_passage_outcomes(oos_df)
valid_b = b_res != 0; valid_s = s_res != 0
all_durs = np.concatenate([b_dur[valid_b], s_dur[valid_s]])
p_tp_buy = np.mean(b_res[valid_b] == 1) * 100
p_tp_sell = np.mean(s_res[valid_s] == 1) * 100
mean_d = float(np.mean(all_durs)); med_d = float(np.median(all_durs))
print(f"OOS Unconditional Pure TP $8.50 / SL $6.50 Resolution ({TEST_LEN} bars ~ {TEST_LEN/96:.1f} trading days):")
print(f"  Random BUY Hit TP-first  : {p_tp_buy:.2f}% (Resolved={valid_b.sum()}/{TEST_LEN})")
print(f"  Random SELL Hit TP-first : {p_tp_sell:.2f}% (Resolved={valid_s.sum()}/{TEST_LEN})")
print(f"  Breakeven WR w/ $0.35 fric: {6.85 / (8.15 + 6.85) * 100:.2f}% | Required WR for 2:1 W/L: 66.67%")
print(f"  Duration to hit TP or SL : Mean = {mean_d:.2f} bars ({mean_d*15/60:.2f}h) | Median = {med_d:.1f} bars | P25={np.percentile(all_durs,25):.0f} P75={np.percentile(all_durs,75):.0f}")
print(f"  Physical MAX trades in 5,000 bars at max_pos=1: ~{int(5000 / mean_d)} trades ({(5000/mean_d)/(TEST_LEN/96):.1f}/day if entered 100% of open slots)")
print(f"  At 100% slot occupancy & 66.7% WR -> Physical Max PnL = ~${int(5000/mean_d) * (0.667*8.15 - 0.333*6.85):.0f} USD")

# Evaluate Backup Models under Leaky vs Causal Pipeline
bk19 = joblib.load(os.path.join(BASE, "backup_pre_causal_fix", "model_m15_skripsi_65f_real_macro_v19.pkl"))
bk23 = joblib.load(os.path.join(BASE, "backup_pre_causal_fix", "model_m15_pro_79f_quant_trader_v23.pkl"))

# Align column list of leaky pipeline
f65_old = list(old_rmp.FEATS_SKRIPSI_65)
f23_old = list(old_rmp.FEATS_PRO_79) if hasattr(old_rmp, 'FEATS_PRO_79') else list(bk23.feature_name_) if hasattr(bk23, 'feature_name_') else None
print("\nPre-Fix Backup Models on 5,000 OOS bars:")
p19_lk = bk19.predict_proba(oos_leaky[f65_old].values)
# Feature names of bk23 backup
f23_names = bk23.booster_.feature_name() if hasattr(bk23, 'booster_') else rmp.FEATS_REF_23
# Some old names in rmp might match mempermudah columns
print(f"  bk19 n_features={bk19.n_features_in_} | bk23 n_features={bk23.n_features_in_}")
for label, probs, df_e, max_h in [
    ("Backup Ref19 | LEAKY mempermudah | H=8 close",  p19_lk, oos_df, 8),
    ("Backup Ref19 | LEAKY mempermudah | Pure TP/SL", p19_lk, oos_df, None),
]:
    r = simulate_probs(probs[:,1], probs[:,2], df_e, "abs", 0.545, probs[:,0], max_hold=max_h)
    print(f"  {label:46s} -> {r['trades']:4d} tr ({r['win']:3d}W/{r['loss']:3d}L) WR={r['wr']:5.1f}% PF={r['pf']:4.2f} Net=${r['pnl']:+8.2f} DD=${r['dd']:6.2f} AvgBars={r['avg_bars']:.1f}")

# Check bk19 on CAUSAL oos_df (mapping columns available)
avail_65 = [c for c in rmp.FEATS_SKRIPSI_65]
if set(f65_old) == set(avail_65):
    p19_ca = bk19.predict_proba(oos_df[f65_old].values)
    r = simulate_probs(p19_ca[:,1], p19_ca[:,2], oos_df, "abs", 0.545, p19_ca[:,0], max_hold=None)
    print(f"  {'Backup Ref19 | CAUSAL features   | Pure TP/SL':46s} -> {r['trades']:4d} tr ({r['win']:3d}W/{r['loss']:3d}L) WR={r['wr']:5.1f}% PF={r['pf']:4.2f} Net=${r['pnl']:+8.2f} DD=${r['dd']:6.2f} AvgBars={r['avg_bars']:.1f}")

if all(c in oos_leaky.columns for c in f23_names):
    p23_lk = bk23.predict_proba(oos_leaky[f23_names].values)
    for label, probs, max_h in [
        ("Backup Ref23 | LEAKY mempermudah | H=8 close",  p23_lk, 8),
        ("Backup Ref23 | LEAKY mempermudah | Pure TP/SL", p23_lk, None),
    ]:
        r = simulate_probs(probs[:,1], probs[:,2], oos_df, "abs", 0.545, probs[:,0], max_hold=max_h)
        print(f"  {label:46s} -> {r['trades']:4d} tr ({r['win']:3d}W/{r['loss']:3d}L) WR={r['wr']:5.1f}% PF={r['pf']:4.2f} Net=${r['pnl']:+8.2f} DD=${r['dd']:6.2f} AvgBars={r['avg_bars']:.1f}")
else:
    missing23 = [c for c in f23_names if c not in oos_leaky.columns]
    print(f"  Backup Ref23 old columns differ from causal schema: missing={missing23[:5]}")


# ---------------------------------------------------------------------------
# PART 2: GENUINE ZERO-LEAKAGE CAUSAL RESEARCH ON PURGED 5-FOLD CV
# ---------------------------------------------------------------------------
print("\n" + "=" * 115)
print("  PART 2: CAUSAL MODEL ARCHITECTURES ON TRAIN PURGED 5-FOLD CV (NO OOS PEEKING)")
print("=" * 115)

def label_tb(df_sub, horizon=24):
    c = df_sub['close'].values; h = df_sub['high'].values; l = df_sub['low'].values
    n = len(c); y = np.zeros(n, dtype=int)
    for i in range(n - horizon):
        c0 = c[i]; b_hit = 0; b_bar = 9999; s_hit = 0; s_bar = 9999
        for s in range(1, horizon + 1):
            if l[i + s] <= c0 - SL: b_hit = -1; b_bar = s; break
            if h[i + s] >= c0 + TP: b_hit = 1;  b_bar = s; break
        for s in range(1, horizon + 1):
            if h[i + s] >= c0 + SL: s_hit = -1; s_bar = s; break
            if l[i + s] <= c0 - TP: s_hit = 1;  s_bar = s; break
        if b_hit == 1 and s_hit != 1: y[i] = 1
        elif s_hit == 1 and b_hit != 1: y[i] = 2
        elif b_hit == 1 and s_hit == 1:
            y[i] = 1 if b_bar < s_bar else (2 if s_bar < b_bar else 0)
    return y

def label_binary_fps(df_sub, max_wait=96):
    # First-passage TP before SL independently for BUY and SELL
    b_res, s_res, _, _ = first_passage_outcomes(df_sub, TP, SL, max_wait=max_wait)
    yb = (b_res == 1).astype(int)
    ys = (s_res == 1).astype(int)
    valid_b = (b_res != 0)
    valid_s = (s_res != 0)
    return yb, ys, valid_b, valid_s

def eval_purged_cv_3c(feats, horizon, params, seeds=(42,)):
    y_all = label_tb(train_df, horizon=horizon)
    X_all = train_df[feats].values
    n = len(train_df); k = 5; fsz = n // k
    probs = np.zeros((n, 3), dtype=np.float64)
    splits = np.zeros(len(feats))
    for f in range(k):
        vs = f * fsz; ve = (f + 1) * fsz if f < k - 1 else n
        tr_parts = []
        if vs - BUFFER > 0: tr_parts.append(np.arange(0, vs - BUFFER))
        if ve + BUFFER < n: tr_parts.append(np.arange(ve + BUFFER, n))
        tr = np.concatenate(tr_parts)
        p_fold = np.zeros((ve - vs, 3), dtype=np.float64)
        for sd in seeds:
            pm = dict(params); pm['random_state'] = sd
            clf = LGBMClassifier(**pm)
            clf.fit(X_all[tr], y_all[tr])
            p_fold += clf.predict_proba(X_all[vs:ve]) / len(seeds)
            splits += clf.booster_.feature_importance(importance_type='split') / len(seeds)
        probs[vs:ve] = p_fold
    return y_all, probs, splits

def eval_purged_cv_ovr(feats, max_wait, params, seeds=(42,)):
    yb, ys, vb, vs_mask = label_binary_fps(train_df, max_wait=max_wait)
    X_all = train_df[feats].values
    n = len(train_df); k = 5; fsz = n // k
    pb_oof = np.zeros(n, dtype=np.float64)
    ps_oof = np.zeros(n, dtype=np.float64)
    splits = np.zeros(len(feats))
    for f in range(k):
        vs = f * fsz; ve = (f + 1) * fsz if f < k - 1 else n
        tr_parts = []
        if vs - BUFFER > 0: tr_parts.append(np.arange(0, vs - BUFFER))
        if ve + BUFFER < n: tr_parts.append(np.arange(ve + BUFFER, n))
        tr = np.concatenate(tr_parts)
        tr_b = tr[vb[tr]]
        tr_s = tr[vs_mask[tr]]
        pb_f = np.zeros(ve - vs, dtype=np.float64)
        ps_f = np.zeros(ve - vs, dtype=np.float64)
        for sd in seeds:
            pm = dict(params); pm['random_state'] = sd
            cb = LGBMClassifier(**pm); cb.fit(X_all[tr_b], yb[tr_b])
            cs = LGBMClassifier(**pm); cs.fit(X_all[tr_s], ys[tr_s])
            pb_f += cb.predict_proba(X_all[vs:ve])[:, 1] / len(seeds)
            ps_f += cs.predict_proba(X_all[vs:ve])[:, 1] / len(seeds)
            splits += (cb.booster_.feature_importance(importance_type='split') +
                       cs.booster_.feature_importance(importance_type='split')) / (2.0 * len(seeds))
        pb_oof[vs:ve] = pb_f
        ps_oof[vs:ve] = ps_f
    return yb, ys, vb, vs_mask, pb_oof, ps_oof, splits

def report_cv_sweep(tag, pb, ps, ph, mode_list):
    n = len(train_df); k = 5; fsz = n // k
    print(f"\n  [{tag}]")
    for mode, th in mode_list:
        tt = tw = tl = posf = 0; tpnl = 0.0; max_dd = 0.0; ab = []
        for f in range(k):
            vs = f * fsz; ve = (f + 1) * fsz if f < k - 1 else n
            r = simulate_probs(pb[vs:ve], ps[vs:ve], train_df.iloc[vs:ve], mode=mode, th=th,
                               p_hold=(ph[vs:ve] if ph is not None else None))
            tt += r['trades']; tw += r['win']; tl += r['loss']; tpnl += r['pnl']
            if r['pnl'] > 0: posf += 1
            if r['dd'] > max_dd: max_dd = r['dd']
            if r['trades'] > 0: ab.append(r['avg_bars'])
        wr = tw / tt * 100 if tt else 0
        gw = tw * (TP - FRICTION); gl = tl * (SL + FRICTION)
        pf = gw / gl if gl > 0 else 0
        pnl100 = (tpnl / tt * 100) if tt else 0
        print(f"    {mode:9s} th={th:>5.3f} -> Tr={tt:>4} ({tw:>3}W/{tl:>3}L) WR={wr:>5.1f}% PF={pf:>4.2f} Net=${tpnl:>+8.2f} ($/100=${pnl100:>+6.1f}) Folds+={posf}/5 AvgBars={np.mean(ab) if ab else 0:.1f}")

# Candidate parameter grids
P_CUR = dict(objective='multiclass', num_class=3, n_estimators=320, learning_rate=0.020,
             max_depth=4, num_leaves=15, min_child_samples=80, subsample=0.80, subsample_freq=1,
             colsample_bytree=0.70, reg_alpha=3.0, reg_lambda=8.0, min_split_gain=0.05, n_jobs=-1, verbose=-1)

P_MID = dict(objective='multiclass', num_class=3, n_estimators=350, learning_rate=0.020,
             max_depth=5, num_leaves=20, min_child_samples=50, subsample=0.80, subsample_freq=1,
             colsample_bytree=0.65, reg_alpha=1.5, reg_lambda=4.0, min_split_gain=0.02, n_jobs=-1, verbose=-1)

P_BIN = dict(objective='binary', n_estimators=320, learning_rate=0.020,
             max_depth=4, num_leaves=14, min_child_samples=60, subsample=0.80, subsample_freq=1,
             colsample_bytree=0.65, reg_alpha=1.5, reg_lambda=5.0, min_split_gain=0.02, n_jobs=-1, verbose=-1)

P_BIN_DEEP = dict(objective='binary', n_estimators=380, learning_rate=0.018,
                  max_depth=5, num_leaves=22, min_child_samples=45, subsample=0.80, subsample_freq=1,
                  colsample_bytree=0.60, reg_alpha=1.0, reg_lambda=4.0, min_split_gain=0.01, n_jobs=-1, verbose=-1)

FEATS_65 = rmp.FEATS_SKRIPSI_65
FEATS_79 = rmp.FEATS_REF_23

# Test 3-Class H=24, H=48, H=72 with P_CUR vs P_MID + 3 decision modes
for hz, pm, nm in [
    (24, P_CUR, "3C-H24-CurReg"),
    (48, P_CUR, "3C-H48-CurReg"),
    (48, P_MID, "3C-H48-MidReg"),
    (72, P_MID, "3C-H72-MidReg"),
]:
    for fn, fl in [("65F", FEATS_65), ("79F", FEATS_79)]:
        y3, pr3, sp3 = eval_purged_cv_3c(fl, hz, pm, seeds=(42, 101, 202))
        report_cv_sweep(f"{nm}-{fn} (zero_f={int(np.sum(sp3==0))})",
                        pr3[:,1], pr3[:,2], pr3[:,0],
                        [("abs", 0.50), ("abs", 0.52), ("abs", 0.545),
                         ("dir_ratio", 0.54), ("dir_ratio", 0.56), ("dir_ratio", 0.58), ("dir_ratio", 0.60),
                         ("margin", 0.08), ("margin", 0.12), ("margin", 0.16)])

# Test Binary First-Passage OvR
for mw, pm, nm in [
    (96,  P_BIN,      "BinOvR-W96-LowD"),
    (96,  P_BIN_DEEP, "BinOvR-W96-MidD"),
    (240, P_BIN,      "BinOvR-W240-LowD"),
]:
    for fn, fl in [("65F", FEATS_65), ("79F", FEATS_79)]:
        yb, ys, vb, vs_m, pb_o, ps_o, spb = eval_purged_cv_ovr(fl, mw, pm, seeds=(42, 101, 202))
        auc_b = roc_auc_score(yb[vb], pb_o[vb]) * 100
        auc_s = roc_auc_score(ys[vs_m], ps_o[vs_m]) * 100
        report_cv_sweep(f"{nm}-{fn} (AUC_B={auc_b:.2f}% AUC_S={auc_s:.2f}% zero_f={int(np.sum(spb==0))})",
                        pb_o, ps_o, None,
                        [("ovr", 0.46), ("ovr", 0.48), ("ovr", 0.50), ("ovr", 0.52), ("ovr", 0.54), ("ovr", 0.56),
                         ("margin", 0.06), ("margin", 0.10), ("margin", 0.14)])
