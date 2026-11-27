import os, sys, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

sys.path.insert(0, r"d:\SKRIPSI INFORMATIKA")
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score, log_loss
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

df_m15 = to_df(r_m15)
df_h1  = to_df(r_h1)
df_h4  = to_df(r_h4)
df_dxy = to_df(r_dxy)

df_feats = rmp.extract_real_macro_features(df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy)

TEST_LEN = 5000
BUFFER = 48
TRAIN_LEN = len(df_feats) - TEST_LEN - BUFFER
train_df = df_feats.iloc[:TRAIN_LEN].copy()

print(f"STRICT TRAIN-ONLY PURGED CV R&D: Train={len(train_df)} ({train_df.index[0]} -> {train_df.index[-1]}) | OOS untouched!")


def label_tb(df_sub, horizon=16, structural_soft_weight=False):
    c = df_sub['close'].values
    h = df_sub['high'].values
    l = df_sub['low'].values
    n = len(c)
    y = np.zeros(n, dtype=int)
    w = np.ones(n, dtype=np.float64)

    piv_sup = df_sub['Pivot_Sup_Dist_ATR'].values
    piv_res = df_sub['Pivot_Res_Dist_ATR'].values
    fvg_b   = df_sub['Dist_Active_FVG_Bull'].values
    fvg_s   = df_sub['Dist_Active_FVG_Bear'].values
    ob_b    = df_sub['Dist_Active_OB_Bull'].values
    ob_s    = df_sub['Dist_Active_OB_Bear'].values
    sw_b    = df_sub['Sweep_Rej_Bull_Score'].values
    sw_s    = df_sub['Sweep_Rej_Bear_Score'].values
    proj_l  = df_sub['Dist_Projected_Lower'].values
    proj_u  = df_sub['Dist_Projected_Upper'].values

    for i in range(n - horizon):
        c0 = c[i]
        b_hit = 0; b_bar = 999
        s_hit = 0; s_bar = 999
        for s in range(1, horizon + 1):
            if l[i + s] <= c0 - SL:
                b_hit = -1; b_bar = s; break
            if h[i + s] >= c0 + TP:
                b_hit = 1; b_bar = s; break
        for s in range(1, horizon + 1):
            if h[i + s] >= c0 + SL:
                s_hit = -1; s_bar = s; break
            if l[i + s] <= c0 - TP:
                s_hit = 1; s_bar = s; break

        if b_hit == 1 and s_hit != 1:
            y[i] = 1
        elif s_hit == 1 and b_hit != 1:
            y[i] = 2
        elif b_hit == 1 and s_hit == 1:
            y[i] = 1 if b_bar < s_bar else (2 if s_bar < b_bar else 0)
        else:
            y[i] = 0

        if structural_soft_weight:
            near_b = (piv_sup[i] <= 0.75) or (0.0 <= ob_b[i] <= 0.6) or (0.0 <= fvg_b[i] <= 0.6) or (abs(proj_l[i]) <= 0.75) or (sw_b[i] > 0.2)
            near_s = (piv_res[i] <= 0.75) or (0.0 <= ob_s[i] <= 0.6) or (0.0 <= fvg_s[i] <= 0.6) or (abs(proj_u[i]) <= 0.75) or (sw_s[i] > 0.2)
            if y[i] == 1:
                w[i] = 1.25 if near_b else (0.85 if piv_sup[i] > 1.3 else 1.0)
            elif y[i] == 2:
                w[i] = 1.25 if near_s else (0.85 if piv_res[i] > 1.3 else 1.0)
            else:
                w[i] = 1.0
    return y, w


def sim_pure(probs, df_eval, th_pct=50.0):
    c = df_eval['close'].values; h = df_eval['high'].values; l = df_eval['low'].values
    hrs = df_eval.index.hour.values
    n = len(c); th = th_pct / 100.0
    in_pos = False; pt = 0; ep = 0.0
    trades = []; eq = 500.0; eqs = [eq]
    for i in range(n):
        if in_pos:
            if pt == 1:
                if l[i] <= ep - SL:
                    pnl = -SL - FRICTION; eq += pnl; trades.append((1, -1, pnl)); in_pos = False
                elif h[i] >= ep + TP:
                    pnl = TP - FRICTION; eq += pnl; trades.append((1, 1, pnl)); in_pos = False
            else:
                if h[i] >= ep + SL:
                    pnl = -SL - FRICTION; eq += pnl; trades.append((2, -1, pnl)); in_pos = False
                elif l[i] <= ep - TP:
                    pnl = TP - FRICTION; eq += pnl; trades.append((2, 1, pnl)); in_pos = False
        if not in_pos and i < n - 1:
            p0, p1, p2 = probs[i]
            eff_th = th + (0.05 if hrs[i] in (21, 22) else 0.0)
            if p1 >= eff_th and p1 > p2 and p1 > p0:
                in_pos = True; pt = 1; ep = c[i]
            elif p2 >= eff_th and p2 > p1 and p2 > p0:
                in_pos = True; pt = 2; ep = c[i]
        eqs.append(eq)
    nt = len(trades)
    if nt == 0:
        return dict(trades=0, win=0, loss=0, wr=0.0, pf=0.0, pnl=0.0, dd=0.0)
    wins = sum(1 for t in trades if t[1] == 1)
    gw = sum(t[2] for t in trades if t[2] > 0)
    gl = abs(sum(t[2] for t in trades if t[2] <= 0))
    arr = np.array(eqs)
    dd = float(np.max(np.maximum.accumulate(arr) - arr))
    return dict(trades=nt, win=wins, loss=nt - wins, wr=wins / nt * 100.0,
                pf=(gw / gl if gl > 0 else 99.0), pnl=sum(t[2] for t in trades), dd=dd)


def eval_purged_5fold(feats, hz, sw, lgb_params):
    y_all, w_all = label_tb(train_df, horizon=hz, structural_soft_weight=sw)
    X_all = train_df[feats].values
    n = len(train_df)
    k = 5
    fold_size = n // k
    probs_oof = np.full((n, 3), np.nan)
    val_mask = np.zeros(n, dtype=bool)
    splits_acc = np.zeros(len(feats))

    for f in range(k):
        vs = f * fold_size
        ve = (f + 1) * fold_size if f < k - 1 else n
        tr_idx = []
        if vs - BUFFER > 0:
            tr_idx.append(np.arange(0, vs - BUFFER))
        if ve + BUFFER < n:
            tr_idx.append(np.arange(ve + BUFFER, n))
        tr_idx = np.concatenate(tr_idx)
        va_idx = np.arange(vs, ve)

        clf = LGBMClassifier(**lgb_params)
        clf.fit(X_all[tr_idx], y_all[tr_idx], sample_weight=w_all[tr_idx])
        probs_oof[va_idx] = clf.predict_proba(X_all[va_idx])
        val_mask[va_idx] = True
        splits_acc += clf.booster_.feature_importance(importance_type='split')

    # Fold simulation separately (never stitch across purged fold boundaries!)
    fold_stats = {}
    for th in [45.0, 48.0, 50.0, 52.0, 54.5, 57.0]:
        tot_t = 0; tot_w = 0; tot_pnl = 0.0; pos_folds = 0
        gw = 0.0; gl = 0.0
        for f in range(k):
            vs = f * fold_size
            ve = (f + 1) * fold_size if f < k - 1 else n
            r = sim_pure(probs_oof[vs:ve], train_df.iloc[vs:ve], th_pct=th)
            tot_t += r['trades']; tot_w += r['win']; tot_pnl += r['pnl']
            if r['pnl'] > 0: pos_folds += 1
            gw += r['win'] * (TP - FRICTION)
            gl += r['loss'] * (SL + FRICTION)
        wr = tot_w / tot_t * 100.0 if tot_t else 0.0
        pf = gw / gl if gl > 0 else (99.0 if tot_w > 0 else 0.0)
        fold_stats[th] = (tot_t, tot_w, tot_t - tot_w, wr, pf, tot_pnl, pos_folds)

    auc = roc_auc_score(y_all, probs_oof, multi_class='ovr') * 100
    ll  = log_loss(y_all, probs_oof)
    acc = accuracy_score(y_all, np.argmax(probs_oof, axis=1)) * 100
    return dict(dist=(int(np.sum(y_all==0)), int(np.sum(y_all==1)), int(np.sum(y_all==2))),
                acc=acc, auc=auc, ll=ll, fold_stats=fold_stats, splits=splits_acc)


BASE_PARAMS = dict(
    objective='multiclass', num_class=3,
    n_estimators=260, learning_rate=0.025,
    max_depth=5, num_leaves=23, min_child_samples=60,
    subsample=0.80, subsample_freq=1, colsample_bytree=0.75,
    reg_alpha=1.5, reg_lambda=4.0,
    random_state=42, n_jobs=-1, verbose=-1
)

REG_PARAMS = dict(
    objective='multiclass', num_class=3,
    n_estimators=320, learning_rate=0.02,
    max_depth=4, num_leaves=15, min_child_samples=80,
    subsample=0.80, subsample_freq=1, colsample_bytree=0.70,
    reg_alpha=3.0, reg_lambda=8.0, min_split_gain=0.05,
    random_state=42, n_jobs=-1, verbose=-1
)

configs = [
    ("H=8  Unweighted Base",  8,  False, BASE_PARAMS),
    ("H=12 Unweighted Base",  12, False, BASE_PARAMS),
    ("H=16 Unweighted Base",  16, False, BASE_PARAMS),
    ("H=24 Unweighted Base",  24, False, BASE_PARAMS),
    ("H=16 SoftStruct Base",  16, True,  BASE_PARAMS),
    ("H=16 Unweighted Reg",   16, False, REG_PARAMS),
    ("H=24 Unweighted Reg",   24, False, REG_PARAMS),
]

for cname, hz, sw, params in configs:
    print(f"\n=== {cname} ===")
    for tag, feats in [("Ref19-65F", rmp.FEATS_SKRIPSI_65), ("Ref23-79F", rmp.FEATS_REF_23)]:
        res = eval_purged_5fold(feats, hz, sw, params)
        print(f"  [{tag}] Dist(H/B/S)={res['dist']} | CV Acc={res['acc']:.2f}% ROC-AUC={res['auc']:.2f}% LogLoss={res['ll']:.4f}")
        for th, st in res['fold_stats'].items():
            t, w, l, wr, pf, pnl, pf_cnt = st
            print(f"    TH={th:>4.1f}% -> {t:>4} tr ({w:>4}W/{l:>4}L) WR={wr:>5.1f}% PF={pf:>4.2f} Net=${pnl:>+8.2f} PosFolds={pf_cnt}/5")
        zero_s = int(np.sum(res['splits'] == 0))
        low_s  = sorted(zip(res['splits'], feats))[:5]
        print(f"    AvgSplits/Fold={res['splits'].sum()/5:.0f} | zero_feats={zero_s} | bottom5={[(f, int(s)) for s,f in low_s]}")

