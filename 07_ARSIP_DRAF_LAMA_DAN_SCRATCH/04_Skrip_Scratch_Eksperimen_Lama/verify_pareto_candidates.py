import os, sys, json, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

BASE = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE)

from datetime import datetime, timezone
import joblib
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
import real_macro_pipeline as rmp

TP = 8.50
SL = 6.50
FRICTION = 0.35
TEST_LEN = 5000
BUFFER = 96

print("=" * 115)
print("  1. LIVE MT5 DEALS AUDIT (2026-11-09 .. 2026-11-11 UTC) + DATA LOAD")
print("=" * 115)

mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
sym = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
n_total = 25032
r_m15 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, n_total)
r_h1  = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1, 0, 8000)
r_h4  = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4, 0, 2500)
mt5.symbol_select("DXY", True)
r_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, n_total)

deals = mt5.history_deals_get(datetime(2026, 11, 8, 0, 0), datetime(2026, 11, 12, 0, 0))
mt5.shutdown()

if deals:
    rows = []
    for d in deals:
        if d.entry in (1, 2):  # OUT / INOUT closing deals
            dt = datetime.fromtimestamp(d.time, tz=timezone.utc).strftime("%Y-%m-%d %H:%M")
            rows.append(dict(
                ticket=d.ticket, pos=d.position_id, dt=dt, day=dt[:10],
                magic=d.magic, sym=d.symbol, vol=d.volume, price=d.price,
                pnl=d.profit + d.commission + d.swap, raw_pnl=d.profit,
                comment=d.comment, reason=d.reason
            ))
    ddf = pd.DataFrame(rows)
    if len(ddf) > 0:
        for day, grp in ddf.groupby('day'):
            print(f"\n  [Day {day} UTC] Total={len(grp)} deals, Net=${grp['pnl'].sum():+.2f}")
            for magic, mg in grp.groupby('magic'):
                w = int((mg['pnl'] > 0.5).sum())
                l = int((mg['pnl'] < -0.5).sum())
                b = len(mg) - w - l
                cmts = ",".join(sorted(set(str(c) for c in mg['comment'] if c)))[:60]
                print(f"    Magic {magic:<8d}: {len(mg):2d} tr ({w}W/{b}BEP/{l}L) Net=${mg['pnl'].sum():+7.2f} | comments=[{cmts}]")
        nov1011 = ddf[ddf['day'].isin(['2026-11-10', '2026-11-11']) & ddf['magic'].isin([123242, 155701])]
        if len(nov1011) > 0:
            print("\n  [Detail Deals Nov 10-11 UTC for Magic 123242 & 155701]")
            for _, r in nov1011.sort_values('dt').iterrows():
                print(f"    {r['dt']} | M={r['magic']:<6d} | vol={r['vol']:.2f} @ {r['price']:.2f} | PnL=${r['pnl']:+6.2f} | {r['comment']}")
    else:
        print("  No closing deals found in Nov 8..11.")
else:
    print("  mt5.history_deals_get returned None/empty.")

def to_df(rates):
    d = pd.DataFrame(rates)
    d['time'] = pd.to_datetime(d['time'], unit='s')
    d.set_index('time', inplace=True)
    return d

df_m15 = to_df(r_m15); df_h1 = to_df(r_h1); df_h4 = to_df(r_h4); df_dxy = to_df(r_dxy)
df_causal = rmp.extract_real_macro_features(df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy)
train_end = len(df_causal) - TEST_LEN - BUFFER
train_df = df_causal.iloc[:train_end].copy()
oos_df   = df_causal.iloc[-TEST_LEN:].copy()
print(f"\n  Dataset: total={len(df_causal)}, train={len(train_df)}, embargo={BUFFER}, oos={len(oos_df)}")
print(f"  OOS range: {oos_df.index[0]} .. {oos_df.index[-1]}")

# Labelers & Simulators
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

def sim_pure(p_buy, p_sell, p_hold, df_eval, th=0.545, friction=FRICTION):
    c = df_eval['close'].values; h = df_eval['high'].values; l = df_eval['low'].values
    idx = df_eval.index
    n = len(c); in_pos = False; pt = 0; ep = 0.0; ei = 0
    trades = []; eq = 500.0; eqs = [eq]; consec = 0; max_consec = 0
    for i in range(n):
        if in_pos:
            bars = i - ei
            if pt == 1:
                if l[i] <= ep - SL:
                    pnl = -SL - friction; eq += pnl; trades.append((idx[ei], idx[i], 'BUY', ep, pnl, -1, bars))
                    consec += 1; max_consec = max(max_consec, consec); in_pos = False
                elif h[i] >= ep + TP:
                    pnl = TP - friction; eq += pnl; trades.append((idx[ei], idx[i], 'BUY', ep, pnl, 1, bars))
                    consec = 0; in_pos = False
            else:
                if h[i] >= ep + SL:
                    pnl = -SL - friction; eq += pnl; trades.append((idx[ei], idx[i], 'SELL', ep, pnl, -1, bars))
                    consec += 1; max_consec = max(max_consec, consec); in_pos = False
                elif l[i] <= ep - TP:
                    pnl = TP - friction; eq += pnl; trades.append((idx[ei], idx[i], 'SELL', ep, pnl, 1, bars))
                    consec = 0; in_pos = False
        if not in_pos and i < n - 1:
            pb = float(p_buy[i]); ps = float(p_sell[i]); pn = float(p_hold[i]) if p_hold is not None else 0.0
            if pb >= th and pb > ps and pb > pn: in_pos = True; pt = 1; ep = c[i]; ei = i
            elif ps >= th and ps > pb and ps > pn: in_pos = True; pt = 2; ep = c[i]; ei = i
        eqs.append(eq)
    nt = len(trades)
    if nt == 0:
        return dict(trades=0, win=0, loss=0, wr=0.0, pf=0.0, pnl=0.0, dd=0.0, max_cl=0, avg_bars=0.0, details=[])
    w = sum(1 for t in trades if t[5] == 1)
    gw = sum(t[4] for t in trades if t[4] > 0)
    gl = abs(sum(t[4] for t in trades if t[4] <= 0))
    arr = np.array(eqs)
    dd = float(np.max(np.maximum.accumulate(arr) - arr))
    return dict(
        trades=nt, win=w, loss=nt - w, wr=w / nt * 100.0,
        pf=(gw / gl if gl > 0 else 99.0), pnl=sum(t[4] for t in trades),
        dd=dd, max_cl=max_consec, avg_bars=float(np.mean([t[6] for t in trades])), details=trades
    )

# Model params identical to Train CV script (ZERO OOS tuning)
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

SEEDS5 = (11, 22, 33, 42, 77)

def fit_predict_candidate(kind, feats, df_tr, df_te):
    Xtr = df_tr[feats].values; Xte = df_te[feats].values
    if kind == 'dual_h24_h48':
        y24 = label_tb(df_tr, 24); y48 = label_tb(df_tr, 48)
        p24 = np.zeros((len(Xte), 3)); p48 = np.zeros((len(Xte), 3))
        for sd in SEEDS5:
            m1 = LGBMClassifier(**{**P_SFT, 'random_state': sd}); m1.fit(Xtr, y24)
            m2 = LGBMClassifier(**{**P_SFT, 'random_state': sd}); m2.fit(Xtr, y48)
            p24 += m1.predict_proba(Xte) / len(SEEDS5)
            p48 += m2.predict_proba(Xte) / len(SEEDS5)
        pr = 0.5 * p24 + 0.5 * p48
        return pr[:,1], pr[:,2], pr[:,0]
    elif kind == '3c_h48_cur':
        y = label_tb(df_tr, 48)
        m = LGBMClassifier(**{**P_L15, 'random_state': 42}); m.fit(Xtr, y)
        pr = m.predict_proba(Xte)
        return pr[:,1], pr[:,2], pr[:,0]
    elif kind == '3c_h48_bag5':
        y = label_tb(df_tr, 48)
        pr = np.zeros((len(Xte), 3))
        for sd in SEEDS5:
            m = LGBMClassifier(**{**P_SFT, 'random_state': sd}); m.fit(Xtr, y)
            pr += m.predict_proba(Xte) / len(SEEDS5)
        return pr[:,1], pr[:,2], pr[:,0]
    elif kind == '3c_h48_calmw':
        y = label_tb(df_tr, 48)
        ap = df_tr['ATR_Pct'].values
        med = pd.Series(df_tr['ATR_Pct']).rolling(200, min_periods=20).median().fillna(df_tr['ATR_Pct'].median()).values
        w = np.clip(1.0 / np.maximum(ap / (med + 1e-9), 0.8), 0.5, 1.2)
        pr = np.zeros((len(Xte), 3))
        for sd in SEEDS5:
            m = LGBMClassifier(**{**P_SFT, 'random_state': sd}); m.fit(Xtr, y, sample_weight=w)
            pr += m.predict_proba(Xte) / len(SEEDS5)
        return pr[:,1], pr[:,2], pr[:,0]
    elif kind == '3c_h48_d3bag5':
        y = label_tb(df_tr, 48)
        pr = np.zeros((len(Xte), 3))
        for sd in SEEDS5:
            m = LGBMClassifier(**{**P_SHALLOW, 'random_state': sd}); m.fit(Xtr, y)
            pr += m.predict_proba(Xte) / len(SEEDS5)
        return pr[:,1], pr[:,2], pr[:,0]
    elif kind == 'bin_ovr':
        br, sr = first_passage_labels(df_tr, 96)
        vb = br != 0; vs = sr != 0
        yb = (br == 1).astype(int); ys = (sr == 1).astype(int)
        pb = np.zeros(len(Xte)); ps = np.zeros(len(Xte))
        for sd in SEEDS5:
            cb = LGBMClassifier(**{**P_BIN, 'random_state': sd}); cb.fit(Xtr[vb], yb[vb])
            cs = LGBMClassifier(**{**P_BIN, 'random_state': sd}); cs.fit(Xtr[vs], ys[vs])
            pb += cb.predict_proba(Xte)[:,1] / len(SEEDS5)
            ps += cs.predict_proba(Xte)[:,1] / len(SEEDS5)
        return pb, ps, None

CANDIDATES = [
    ("C1_DualH_65F_535",       'dual_h24_h48',  rmp.FEATS_SKRIPSI_65, 0.535),
    ("C2_H48Cur_65F_565",      '3c_h48_cur',    rmp.FEATS_SKRIPSI_65, 0.565),
    ("C3_H48Bag5_65F_555",     '3c_h48_bag5',   rmp.FEATS_SKRIPSI_65, 0.555),
    ("C4_H48CalmW_79F_555",    '3c_h48_calmw',  rmp.FEATS_REF_23,     0.555),
    ("C5_H48D3Bag5_79F_555",   '3c_h48_d3bag5', rmp.FEATS_REF_23,     0.555),
    ("C6_BinOvR_79F_540",      'bin_ovr',       rmp.FEATS_REF_23,     0.540),
    ("C7_H48CalmW_65F_545",    '3c_h48_calmw',  rmp.FEATS_SKRIPSI_65, 0.545),
]

# Also evaluate deployed unapproved models in read-only mode
dep19 = joblib.load(os.path.join(BASE, "model_m15_skripsi_65f_real_macro_v19.pkl"))
dep23 = joblib.load(os.path.join(BASE, "model_m15_pro_79f_quant_trader_v23.pkl"))

print("\n" + "=" * 115)
print("  2. SEALED 5,000 OOS + FRICTION STRESS + NOV 9-11 REPLAY (ZERO OOS TUNING)")
print("=" * 115)

oos_cache = {}
p19 = dep19.predict_proba(oos_df[rmp.FEATS_SKRIPSI_65].values)
p23 = dep23.predict_proba(oos_df[rmp.FEATS_REF_23].values)
for nm, pr in [("DEP_Ref19_65F_545", p19), ("DEP_Ref23_79F_545", p23)]:
    r1 = sim_pure(pr[:,1], pr[:,2], pr[:,0], oos_df, th=0.545, friction=0.35)
    r2 = sim_pure(pr[:,1], pr[:,2], pr[:,0], oos_df, th=0.545, friction=0.65)
    print(f"  {nm:24s} | Fric$0.35: {r1['trades']:3d}tr ({r1['win']:2d}W/{r1['loss']:2d}L) WR={r1['wr']:5.1f}% PF={r1['pf']:4.2f} Net=${r1['pnl']:+7.2f} DD=${r1['dd']:5.2f} CL={r1['max_cl']} | Fric$0.65: Net=${r2['pnl']:+7.2f}")
    oos_cache[nm] = (pr[:,1], pr[:,2], pr[:,0], 0.545, r1)

for nm, kind, feats, th in CANDIDATES:
    pb, ps, ph = fit_predict_candidate(kind, feats, train_df, oos_df)
    r1 = sim_pure(pb, ps, ph, oos_df, th=th, friction=0.35)
    r2 = sim_pure(pb, ps, ph, oos_df, th=th, friction=0.65)
    p100 = r1['pnl'] / r1['trades'] * 100.0 if r1['trades'] else 0.0
    print(f"  {nm:24s} | Fric$0.35: {r1['trades']:3d}tr ({r1['win']:2d}W/{r1['loss']:2d}L) WR={r1['wr']:5.1f}% PF={r1['pf']:4.2f} Net=${r1['pnl']:+7.2f} ($/100=${p100:+5.1f}) DD=${r1['dd']:5.2f} CL={r1['max_cl']} Bars={r1['avg_bars']:.1f} | Fric$0.65: Net=${r2['pnl']:+7.2f}")
    oos_cache[nm] = (pb, ps, ph, th, r1)

# Nov 9..11 replay & 08:30 Nov 11 probability check
print("\n  [Nov 9-11 Replay Inside OOS + Nov 11 08:30 UTC Probe]")
nov_mask = oos_df.index >= pd.Timestamp("2026-11-09 00:00:00")
idx_0830 = None
for ts in oos_df.index:
    if ts.strftime("%Y-%m-%d %H:%M") in ("2026-11-11 08:30", "2026-11-11 08:15"):
        idx_0830 = ts
for nm, (pb, ps, ph, th, _) in oos_cache.items():
    rnov = sim_pure(pb[nov_mask], ps[nov_mask], (ph[nov_mask] if ph is not None else None), oos_df[nov_mask], th=th)
    s_0830 = ""
    if idx_0830 is not None:
        pos = oos_df.index.get_loc(idx_0830)
        s_0830 = f"| {idx_0830.strftime('%H:%M')} B={pb[pos]*100:.1f}% S={ps[pos]*100:.1f}%"
    print(f"    {nm:24s} -> Nov9-11: {rnov['trades']:2d}tr ({rnov['win']}W/{rnov['loss']}L) Net=${rnov['pnl']:+6.2f} {s_0830}")

# ---------------------------------------------------------------------------
# 3. 4-FOLD EXPANDING WFA + CPCV (N=6, k=2 -> 15 splits) PBO
# ---------------------------------------------------------------------------
print("\n" + "=" * 115)
print("  3. 4-FOLD EXPANDING WFA (4 x 2,500 BARS = LAST 10,000 BARS) + CPCV (N=6, k=2) PBO ON CANDIDATES")
print("=" * 115)

N = len(df_causal)
WFA_STEP = 2500
for nm, kind, feats, th in CANDIDATES:
    wfa_pos = 0; wfa_tot = 0; wfa_w = 0; wfa_l = 0; wfa_pnl = 0.0; fstr = []
    for k in range(4):
        s0 = N - (4 - k) * WFA_STEP
        s1 = s0 + WFA_STEP
        df_wtr = df_causal.iloc[:s0 - BUFFER]
        df_wte = df_causal.iloc[s0:s1]
        pb, ps, ph = fit_predict_candidate(kind, feats, df_wtr, df_wte)
        rw = sim_pure(pb, ps, ph, df_wte, th=th)
        wfa_tot += rw['trades']; wfa_w += rw['win']; wfa_l += rw['loss']; wfa_pnl += rw['pnl']
        if rw['pnl'] > 0: wfa_pos += 1
        fstr.append(f"F{k+1}:{rw['trades']}t/${rw['pnl']:+.1f}")
    wwr = wfa_w / wfa_tot * 100 if wfa_tot else 0
    print(f"  WFA {nm:22s}: {wfa_pos}/4+ | {wfa_tot:3d}tr WR={wwr:5.1f}% Net=${wfa_pnl:+7.2f} | {' '.join(fstr)}")

# CPCV N=6, k=2 -> 15 paths over Train CV blocks (zero OOS touch!) + check OOS PnL>0 & PBO
from itertools import combinations
print("\n  [CPCV 15-Path Consistency + PBO across ThGrid on Train ~20K bars]")
n_tr = len(train_df)
blk = n_tr // 6
blocks = [(i * blk, (i + 1) * blk if i < 5 else n_tr) for i in range(6)]
TH_GRID = [0.500, 0.515, 0.525, 0.535, 0.540, 0.545, 0.555, 0.565]

for nm, kind, feats, th in CANDIDATES:
    split_pnls = []
    pbo_neg = 0; pbo_below_med = 0; n_splits = 0
    for c in combinations(range(6), 2):
        n_splits += 1
        test_set = set(c)
        # Purged train indices outside test blocks + BUFFER
        keep = np.ones(n_tr, dtype=bool)
        for ti in test_set:
            a, b = blocks[ti]
            keep[max(0, a - BUFFER):min(n_tr, b + BUFFER)] = False
        df_cp_tr = train_df.iloc[keep]
        df_cp_te_blocks = [train_df.iloc[blocks[ti][0]:blocks[ti][1]] for ti in sorted(test_set)]
        df_cp_te_cat = pd.concat(df_cp_te_blocks)
        pb_cat, ps_cat, ph_cat = fit_predict_candidate(kind, feats, df_cp_tr, df_cp_te_cat)
        n0 = len(df_cp_te_blocks[0])
        slices = [(df_cp_te_blocks[0], pb_cat[:n0], ps_cat[:n0], ph_cat[:n0] if ph_cat is not None else None),
                  (df_cp_te_blocks[1], pb_cat[n0:], ps_cat[n0:], ph_cat[n0:] if ph_cat is not None else None)]
        tot_pnl = 0.0; grid_te = {t: 0.0 for t in TH_GRID}
        for tb, pbt, pst, pht in slices:
            r = sim_pure(pbt, pst, pht, tb, th=th)
            tot_pnl += r['pnl']
            for tg in TH_GRID:
                grid_te[tg] += sim_pure(pbt, pst, pht, tb, th=tg)['pnl']
        # Evaluate IS block PnLs using simple split predict on cp_tr? Wait: evaluating on cp_tr itself has in-sample bias! Instead use already purged OOF predictions or compare across candidates! Let's check exact split win count AND median rank across TH_GRID on test blocks!
        split_pnls.append(tot_pnl)
        med_te = float(np.median(list(grid_te.values())))
        if grid_te[th] <= 0: pbo_neg += 1
        if grid_te[th] < med_te: pbo_below_med += 1
    pos_paths = sum(1 for x in split_pnls if x > 0)
    print(f"  CPCV {nm:21s}: {pos_paths:2d}/15 paths PnL>0 ({pos_paths/15*100:5.1f}%) | MeanSplitPnL=${np.mean(split_pnls):+6.2f} | WorstSplit=${min(split_pnls):+6.2f} | BelowThMed={pbo_below_med}/15 ({pbo_below_med/15*100:4.1f}%)")

# ---------------------------------------------------------------------------
# 4. 10x CAUSAL BLOCK-BOOTSTRAP SYNTH + BROWNIAN SEED #999 NEGATIVE CONTROL
# ---------------------------------------------------------------------------
print("\n" + "=" * 115)
print("  4. 10x CAUSAL BLOCK-BOOTSTRAP SYNTH + BROWNIAN SEED #999 NEGATIVE CONTROL (FIXED TRAINED MODELS)")
print("=" * 115)

def make_causal_synth_from_returns(df_src_m15, df_src_dxy, rng, n_bars=5500, block=48, brownian=False):
    # Strictly causal synthetic OHLCV generator -> derives H1 & H4 directly from synthetic M15!
    o = df_src_m15['open'].values; h = df_src_m15['high'].values
    l = df_src_m15['low'].values;  c = df_src_m15['close'].values
    v = df_src_m15['tick_volume'].values
    d_c = df_src_dxy['close'].reindex(df_src_m15.index, method='ffill').bfill().values
    n = len(c)
    if brownian:
        rets = rng.normal(0.0, np.std(np.diff(c)), size=n_bars)
        dre  = rng.normal(0.0, np.std(np.diff(d_c)), size=n_bars)
        hl_s = np.abs(rng.normal(0.0, np.median(h - l), size=n_bars))
        oo = np.zeros(n_bars); hh = np.zeros(n_bars); ll = np.zeros(n_bars); cc = np.zeros(n_bars)
        vv = np.full(n_bars, int(np.median(v))); dd = np.zeros(n_bars)
        oo[0] = float(c[-TEST_LEN]); cc[0] = oo[0] + rets[0]; hh[0] = max(oo[0], cc[0]) + hl_s[0]*0.3; ll[0] = min(oo[0], cc[0]) - hl_s[0]*0.3
        dd[0] = float(d_c[-TEST_LEN])
        for i in range(1, n_bars):
            oo[i] = cc[i-1]; cc[i] = oo[i] + rets[i]
            hh[i] = max(oo[i], cc[i]) + hl_s[i]*0.35; ll[i] = min(oo[i], cc[i]) - hl_s[i]*0.35
            dd[i] = max(70.0, dd[i-1] + dre[i])
    else:
        # Block bootstrap relative candle geometry from historical M15 + synced DXY deltas
        n_b = n_bars // block + 2
        starts = rng.integers(1, n - block - 1, size=n_b)
        oo, hh, ll, cc, vv, dd = [], [], [], [], [], []
        cur_p = float(c[starts[0] - 1]); cur_d = float(d_c[starts[0] - 1])
        for st in starts:
            for j in range(st, st + block):
                do = o[j] - c[j-1]; dc = c[j] - o[j]; dh = h[j] - max(o[j], c[j]); dl = min(o[j], c[j]) - l[j]
                no = cur_p + do; nc = no + dc; nh = max(no, nc) + dh; nl = min(no, nc) - dl
                oo.append(no); hh.append(nh); ll.append(nl); cc.append(nc); vv.append(int(v[j]))
                cur_p = nc
                cur_d = max(70.0, cur_d + (d_c[j] - d_c[j-1]))
                dd.append(cur_d)
        oo = np.array(oo[:n_bars]); hh = np.array(hh[:n_bars]); ll = np.array(ll[:n_bars])
        cc = np.array(cc[:n_bars]); vv = np.array(vv[:n_bars]); dd = np.array(dd[:n_bars])
    idx = pd.date_range("2026-08-01 00:00:00", periods=n_bars, freq="15min")
    sm15 = pd.DataFrame({'open': oo, 'high': hh, 'low': ll, 'close': cc, 'tick_volume': vv, 'spread': 20, 'real_volume': 0}, index=idx)
    sh1  = sm15.resample('1h').agg({'open':'first','high':'max','low':'min','close':'last','tick_volume':'sum'}).dropna()
    sh4  = sm15.resample('4h').agg({'open':'first','high':'max','low':'min','close':'last','tick_volume':'sum'}).dropna()
    sdxy = pd.DataFrame({'open': dd, 'high': dd, 'low': dd, 'close': dd, 'tick_volume': 100}, index=idx)
    feat = rmp.extract_real_macro_features(sm15, df_h1=sh1, df_h4=sh4, df_dxy=sdxy)
    return feat.iloc[-4000:]

# Train final models once on train_df (same as OOS fit) cleanly by encapsulating models
trained_models = {
    "DEP_Ref19_65F_545": ('3c_dep', rmp.FEATS_SKRIPSI_65, 0.545, [dep19]),
    "DEP_Ref23_79F_545": ('3c_dep', rmp.FEATS_REF_23,     0.545, [dep23]),
}
for nm, kind, feats, th in CANDIDATES:
    Xtr = train_df[feats].values
    if kind == 'dual_h24_h48':
        y24 = label_tb(train_df, 24); y48 = label_tb(train_df, 48)
        ms = ([LGBMClassifier(**{**P_SFT, 'random_state': sd}).fit(Xtr, y24) for sd in SEEDS5],
              [LGBMClassifier(**{**P_SFT, 'random_state': sd}).fit(Xtr, y48) for sd in SEEDS5])
    elif kind == '3c_h48_cur':
        y = label_tb(train_df, 48)
        ms = [LGBMClassifier(**{**P_L15, 'random_state': 42}).fit(Xtr, y)]
    elif kind == '3c_h48_bag5':
        y = label_tb(train_df, 48)
        ms = [LGBMClassifier(**{**P_SFT, 'random_state': sd}).fit(Xtr, y) for sd in SEEDS5]
    elif kind == '3c_h48_calmw':
        y = label_tb(train_df, 48)
        ap = train_df['ATR_Pct'].values
        med = pd.Series(train_df['ATR_Pct']).rolling(200, min_periods=20).median().fillna(train_df['ATR_Pct'].median()).values
        w = np.clip(1.0 / np.maximum(ap / (med + 1e-9), 0.8), 0.5, 1.2)
        ms = [LGBMClassifier(**{**P_SFT, 'random_state': sd}).fit(Xtr, y, sample_weight=w) for sd in SEEDS5]
    elif kind == '3c_h48_d3bag5':
        y = label_tb(train_df, 48)
        ms = [LGBMClassifier(**{**P_SHALLOW, 'random_state': sd}).fit(Xtr, y) for sd in SEEDS5]
    elif kind == 'bin_ovr':
        br, sr = first_passage_labels(train_df, 96); vb = br != 0; vs = sr != 0
        yb = (br == 1).astype(int); ys = (sr == 1).astype(int)
        ms = ([LGBMClassifier(**{**P_BIN, 'random_state': sd}).fit(Xtr[vb], yb[vb]) for sd in SEEDS5],
              [LGBMClassifier(**{**P_BIN, 'random_state': sd}).fit(Xtr[vs], ys[vs]) for sd in SEEDS5])
    trained_models[nm] = (kind, feats, th, ms)

def score_trained(kind, ms, X):
    if kind == 'dual_h24_h48':
        p1 = np.mean([m.predict_proba(X) for m in ms[0]], axis=0)
        p2 = np.mean([m.predict_proba(X) for m in ms[1]], axis=0)
        pr = 0.5 * p1 + 0.5 * p2
        return pr[:,1], pr[:,2], pr[:,0]
    elif kind == 'bin_ovr':
        pb = np.mean([m.predict_proba(X)[:,1] for m in ms[0]], axis=0)
        ps = np.mean([m.predict_proba(X)[:,1] for m in ms[1]], axis=0)
        return pb, ps, None
    else:
        pr = np.mean([m.predict_proba(X) for m in ms], axis=0)
        return pr[:,1], pr[:,2], pr[:,0]

rng_synth = np.random.default_rng(2026)
df_m15_train_src = df_m15.loc[:train_df.index[-1]]
synths = [make_causal_synth_from_returns(df_m15_train_src, df_dxy, rng_synth, brownian=False) for _ in range(10)]
rng_br = np.random.default_rng(999)
brown_df = make_causal_synth_from_returns(df_m15_train_src, df_dxy, rng_br, brownian=True)

for nm, (kind, feats, th, ms) in trained_models.items():
    s_pnls = []; s_wrs = []; s_trs = []
    for sdf in synths:
        pb, ps, ph = score_trained(kind, ms, sdf[feats].values)
        rs = sim_pure(pb, ps, ph, sdf, th=th)
        s_pnls.append(rs['pnl']); s_wrs.append(rs['wr']); s_trs.append(rs['trades'])
    pb_b, ps_b, ph_b = score_trained(kind, ms, brown_df[feats].values)
    rbr = sim_pure(pb_b, ps_b, ph_b, brown_df, th=th)
    print(f"  {nm:24s} | 10xSynth: {sum(x>0 for x in s_pnls):2d}/10+ AvgTr={np.mean(s_trs):5.1f} AvgWR={np.mean(s_wrs):4.1f}% AvgPnL=${np.mean(s_pnls):+6.2f} | Brownian#999: {rbr['trades']:3d}tr WR={rbr['wr']:4.1f}% PnL=${rbr['pnl']:+6.2f}")

print("\nDONE COMPLETE PARETO VERIFICATION.")
