import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
from sklearn.metrics import accuracy_score, roc_auc_score, log_loss
import real_macro_pipeline as rmp

TP = 8.50
SL = 6.50
FRICTION = 0.35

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

df_feats = rmp.extract_real_macro_features(to_df(r_m15), df_h1=to_df(r_h1), df_h4=to_df(r_h4), df_dxy=to_df(r_dxy))
TEST_LEN = 5000
BUFFER = 48
train_df = df_feats.iloc[:len(df_feats) - TEST_LEN - BUFFER].copy()

# Check pairwise correlation > 0.95 on train_df
corr_m = train_df[rmp.FEATS_REF_23].corr().abs()
high_pairs = []
cols = rmp.FEATS_REF_23
for i in range(len(cols)):
    for j in range(i + 1, len(cols)):
        if corr_m.iloc[i, j] > 0.95:
            high_pairs.append((cols[i], cols[j], float(corr_m.iloc[i, j])))
print(f"Redundant pairs |r|>0.95 in 79F on Train: {high_pairs}")


def label_tb(df_sub, horizon=24):
    c = df_sub['close'].values; h = df_sub['high'].values; l = df_sub['low'].values
    n = len(c); y = np.zeros(n, dtype=int)
    for i in range(n - horizon):
        c0 = c[i]; b_hit = 0; b_bar = 999; s_hit = 0; s_bar = 999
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


def sim_pure(probs, df_eval, th_pct=54.5):
    c = df_eval['close'].values; h = df_eval['high'].values; l = df_eval['low'].values
    hrs = df_eval.index.hour.values
    n = len(c); th = th_pct / 100.0
    in_pos = False; pt = 0; ep = 0.0; trades = []
    for i in range(n):
        if in_pos:
            if pt == 1:
                if l[i] <= ep - SL: trades.append(-SL - FRICTION); in_pos = False
                elif h[i] >= ep + TP: trades.append(TP - FRICTION); in_pos = False
            else:
                if h[i] >= ep + SL: trades.append(-SL - FRICTION); in_pos = False
                elif l[i] <= ep - TP: trades.append(TP - FRICTION); in_pos = False
        if not in_pos and i < n - 1:
            p0, p1, p2 = probs[i]
            eff_th = th + (0.05 if hrs[i] in (21, 22) else 0.0)
            if p1 >= eff_th and p1 > p2 and p1 > p0: in_pos = True; pt = 1; ep = c[i]
            elif p2 >= eff_th and p2 > p1 and p2 > p0: in_pos = True; pt = 2; ep = c[i]
    nt = len(trades)
    wins = sum(1 for x in trades if x > 0)
    return nt, wins, nt - wins, sum(trades)


C1 = dict(objective='multiclass', num_class=3, n_estimators=320, learning_rate=0.020,
          max_depth=4, num_leaves=15, min_child_samples=80, subsample=0.80, subsample_freq=1,
          colsample_bytree=0.70, reg_alpha=3.0, reg_lambda=8.0, min_split_gain=0.05, random_state=42, n_jobs=-1, verbose=-1)

C2 = dict(objective='multiclass', num_class=3, n_estimators=360, learning_rate=0.018,
          max_depth=4, num_leaves=12, min_child_samples=100, subsample=0.75, subsample_freq=1,
          colsample_bytree=0.60, reg_alpha=4.0, reg_lambda=12.0, min_split_gain=0.05, random_state=42, n_jobs=-1, verbose=-1)

C3 = dict(objective='multiclass', num_class=3, n_estimators=400, learning_rate=0.020,
          max_depth=3, num_leaves=7, min_child_samples=120, subsample=0.75, subsample_freq=1,
          colsample_bytree=0.60, reg_alpha=4.0, reg_lambda=12.0, min_split_gain=0.05, random_state=42, n_jobs=-1, verbose=-1)

for name, hz, params in [
    ("H24-C1(d4,L15)", 24, C1),
    ("H32-C1(d4,L15)", 32, C1),
    ("H24-C2(d4,L12)", 24, C2),
    ("H32-C2(d4,L12)", 32, C2),
    ("H24-C3(d3,L7)",  24, C3),
]:
    y_all = label_tb(train_df, horizon=hz)
    n = len(train_df); k = 5; fsz = n // k
    print(f"\n=== {name} ===")
    for tag, feats in [("Ref19-65F", rmp.FEATS_SKRIPSI_65), ("Ref23-79F", rmp.FEATS_REF_23)]:
        X_all = train_df[feats].values
        probs = np.zeros((n, 3))
        splits = np.zeros(len(feats))
        for f in range(k):
            vs = f * fsz; ve = (f + 1) * fsz if f < k - 1 else n
            tr = []
            if vs - BUFFER > 0: tr.append(np.arange(0, vs - BUFFER))
            if ve + BUFFER < n: tr.append(np.arange(ve + BUFFER, n))
            tr = np.concatenate(tr)
            clf = LGBMClassifier(**params)
            clf.fit(X_all[tr], y_all[tr])
            probs[vs:ve] = clf.predict_proba(X_all[vs:ve])
            splits += clf.booster_.feature_importance(importance_type='split')
        auc = roc_auc_score(y_all, probs, multi_class='ovr') * 100
        ll  = log_loss(y_all, probs)
        acc = accuracy_score(y_all, np.argmax(probs, axis=1)) * 100
        print(f"  [{tag}] Acc={acc:.2f}% AUC={auc:.2f}% LL={ll:.4f} | zero_feats={int(np.sum(splits==0))}")
        for th in [52.0, 53.5, 54.5, 55.5, 56.5, 57.5]:
            tt = tw = tl = posf = 0; tpnl = 0.0
            for f in range(k):
                vs = f * fsz; ve = (f + 1) * fsz if f < k - 1 else n
                nt, w, l, pnl = sim_pure(probs[vs:ve], train_df.iloc[vs:ve], th)
                tt += nt; tw += w; tl += l; tpnl += pnl
                if pnl > 0: posf += 1
            wr = tw / tt * 100 if tt else 0
            gw = tw * (TP - FRICTION); gl = tl * (SL + FRICTION)
            pf = gw / gl if gl > 0 else 0
            print(f"    TH={th:>4.1f}% -> {tt:>4} tr ({tw:>3}W/{tl:>3}L) WR={wr:>5.1f}% PF={pf:>4.2f} Net=${tpnl:>+8.2f} PosF={posf}/5")

