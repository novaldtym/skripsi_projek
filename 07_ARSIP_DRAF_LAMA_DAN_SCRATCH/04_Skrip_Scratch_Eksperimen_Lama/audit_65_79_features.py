import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

BASE = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE)

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
from sklearn.metrics import roc_auc_score
import real_macro_pipeline as rmp

mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
sym = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x['time'], unit='s')).set_index('time')
df_m15 = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 25032))
df_h1  = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1, 0, 8000))
df_h4  = to_df(mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4, 0, 2500))
mt5.symbol_select("DXY", True)
df_dxy = to_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 25032))
mt5.shutdown()

df_c = rmp.extract_real_macro_features(df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy)
train_df = df_c.iloc[:len(df_c) - 5000 - 96].copy()

c = train_df['close'].values; h = train_df['high'].values; l = train_df['low'].values
n = len(c); TP = 8.50; SL = 6.50
br = np.zeros(n, dtype=np.int8); sr = np.zeros(n, dtype=np.int8)
y48 = np.zeros(n, dtype=int)
for i in range(n - 96):
    c0 = c[i]
    for k in range(1, 97):
        if l[i+k] <= c0 - SL: br[i] = -1; break
        if h[i+k] >= c0 + TP: br[i] = 1;  break
    for k in range(1, 97):
        if h[i+k] >= c0 + SL: sr[i] = -1; break
        if l[i+k] <= c0 - TP: sr[i] = 1;  break
    bh = bb = sh = sb = 0
    for k in range(1, 49):
        if l[i+k] <= c0 - SL: bh = -1; bb = k; break
        if h[i+k] >= c0 + TP: bh = 1;  bb = k; break
    for k in range(1, 49):
        if h[i+k] >= c0 + SL: sh = -1; sb = k; break
        if l[i+k] <= c0 - TP: sh = 1;  sb = k; break
    if bh == 1 and sh != 1: y48[i] = 1
    elif sh == 1 and bh != 1: y48[i] = 2
    elif bh == 1 and sh == 1: y48[i] = 1 if bb < sb else (2 if sb < bb else 0)

# 3-fold gain importance on train
feats79 = list(rmp.FEATS_REF_23)
gains = np.zeros(len(feats79))
splits = np.zeros(len(feats79))
X = train_df[feats79].values
fsz = n // 3
for f in range(3):
    v0 = f * fsz; v1 = (f+1)*fsz if f < 2 else n
    tr = np.concatenate([a for a in [np.arange(0, max(0, v0-96)), np.arange(min(n, v1+96), n)] if len(a)>0])
    m = LGBMClassifier(objective='multiclass', num_class=3, n_estimators=360, learning_rate=0.018,
                       max_depth=4, num_leaves=12, min_child_samples=120, subsample=0.75, subsample_freq=1,
                       colsample_bytree=0.55, reg_alpha=2.0, reg_lambda=10.0, random_state=42, n_jobs=-1, verbose=-1)
    m.fit(X[tr], y48[tr])
    gains += m.booster_.feature_importance(importance_type='gain') / 3.0
    splits += m.booster_.feature_importance(importance_type='split') / 3.0

vb = br != 0; vs = sr != 0; yb = (br == 1).astype(int); ys = (sr == 1).astype(int)
s65 = set(rmp.FEATS_SKRIPSI_65); s73 = set(rmp.FEATS_PRO_73)

rows = []
for idx, col in enumerate(feats79):
    v = train_df[col].values.astype(float)
    fin = np.isfinite(v)
    nnan = int((~fin).sum())
    nuq = int(pd.Series(v[fin]).nunique())
    z_pct = float((v[fin] == 0).mean() * 100.0) if fin.sum() else 100.0
    nz_pct = 100.0 - z_pct
    ab = roc_auc_score(yb[vb & fin], v[vb & fin]) if (vb & fin).sum() > 100 else 0.5
    as_ = roc_auc_score(ys[vs & fin], v[vs & fin]) if (vs & fin).sum() > 100 else 0.5
    max_auc = max(ab, 1-ab, as_, 1-as_) * 100.0
    grp = "65F" if col in s65 else ("73F" if col in s73 else "79F")
    rows.append(dict(idx=idx+1, grp=grp, col=col, nunique=nuq, zero_pct=z_pct, nan=nnan, auc=max_auc, gain=gains[idx], splits=splits[idx]))

rdf = pd.DataFrame(rows)
print("=" * 120)
print("  COMPLETE 79-FEATURE AUDIT ON TRAIN DATA (19,936 BARS)")
print("=" * 120)
for _, r in rdf.sort_values('gain', ascending=True).iterrows():
    kind = "BIN" if r['nunique'] <= 2 else ("DISC" if r['nunique'] <= 15 else "CONT")
    tag = "DEAD" if r['splits'] < 1 else ("LOW" if r['splits'] < 5 else "OK")
    print(f"  {r['idx']:2d} [{r['grp']}] {r['col']:28s} | {kind:4s} uniq={r['nunique']:5d} zero={r['zero_pct']:5.1f}% nan={r['nan']:2d} | AUC={r['auc']:5.2f}% | splits={r['splits']:5.1f} gain={r['gain']:7.1f} [{tag}]")

# High collinearity pairs
corr = train_df[feats79].corr().abs()
print("\n  [Highly Collinear Feature Pairs |r| >= 0.90]")
for i in range(len(feats79)):
    for j in range(i+1, len(feats79)):
        val = corr.iloc[i, j]
        if pd.notna(val) and val >= 0.90:
            print(f"    |r|={val:.3f} : {feats79[i]}  <-->  {feats79[j]}")

