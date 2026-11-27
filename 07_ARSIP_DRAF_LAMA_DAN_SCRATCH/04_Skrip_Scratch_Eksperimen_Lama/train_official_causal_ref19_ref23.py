import os, sys, shutil, warnings
warnings.filterwarnings('ignore')
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

BASE = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE)
sys.path.insert(0, os.path.join(BASE, "scratch"))

import joblib
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score, log_loss
import real_macro_pipeline as rmp
from export_models_to_npz import export_pkl_to_npz

TP = 8.50
SL = 6.50
FRICTION = 0.35
HORIZON = 24
TEST_LEN = 5000
BUFFER = 48

PARAMS = dict(
    objective='multiclass', num_class=3,
    n_estimators=320, learning_rate=0.020,
    max_depth=4, num_leaves=15, min_child_samples=80,
    subsample=0.80, subsample_freq=1, colsample_bytree=0.70,
    reg_alpha=3.0, reg_lambda=8.0, min_split_gain=0.05,
    random_state=42, n_jobs=-1, verbose=-1
)


class Float64NumpyLGBM:
    def __init__(self, npz_path):
        d = np.load(npz_path)
        self.split_feat = d['split_feat']
        self.threshold = d['threshold'].astype(np.float64)
        self.left = d['left']
        self.right = d['right']
        self.leaf = d['leaf'].astype(np.float64)
        self.tree_starts = d['tree_starts']
        self.num_trees = len(self.tree_starts) - 1
        self.num_classes = int(d['num_classes'])

    def predict_proba(self, X):
        X = np.asarray(X, dtype=np.float64)
        if X.ndim == 1:
            X = X.reshape(1, -1)
        n = X.shape[0]
        res = np.zeros((n, self.num_classes), dtype=np.float64)
        sf = self.split_feat; th = self.threshold; lf = self.left; rt = self.right; lv = self.leaf
        ts = self.tree_starts; nc = self.num_classes; nt = self.num_trees
        for s in range(n):
            row = X[s]
            raw = np.zeros(nc, dtype=np.float64)
            for t in range(nt):
                curr = ts[t]
                while sf[curr] != -1:
                    val = row[sf[curr]]
                    if np.isnan(val) or val <= th[curr]:
                        curr = lf[curr]
                    else:
                        curr = rt[curr]
                raw[t % nc] += lv[curr]
            raw -= np.max(raw)
            ex = np.exp(raw)
            res[s] = ex / np.sum(ex)
        return res


def label_tb(df_sub, horizon=HORIZON):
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


def sim_pure_tpsl(probs, df_eval, th_pct=54.5, return_trades=False):
    c = df_eval['close'].values; h = df_eval['high'].values; l = df_eval['low'].values
    ts = df_eval.index; hrs = ts.hour.values
    n = len(c); th = th_pct / 100.0
    in_pos = False; pt = 0; ep = 0.0; open_t = None; open_p = 0.0
    trades = []; eq = 500.0; eqs = [eq]
    for i in range(n):
        if in_pos:
            if pt == 1:
                if l[i] <= ep - SL:
                    pnl = -SL - FRICTION; eq += pnl
                    trades.append((open_t, ts[i], 'BUY', ep, pnl, -1, open_p))
                    in_pos = False
                elif h[i] >= ep + TP:
                    pnl = TP - FRICTION; eq += pnl
                    trades.append((open_t, ts[i], 'BUY', ep, pnl, 1, open_p))
                    in_pos = False
            else:
                if h[i] >= ep + SL:
                    pnl = -SL - FRICTION; eq += pnl
                    trades.append((open_t, ts[i], 'SELL', ep, pnl, -1, open_p))
                    in_pos = False
                elif l[i] <= ep - TP:
                    pnl = TP - FRICTION; eq += pnl
                    trades.append((open_t, ts[i], 'SELL', ep, pnl, 1, open_p))
                    in_pos = False
        if not in_pos and i < n - 1:
            p0, p1, p2 = probs[i]
            eff_th = th + (0.05 if hrs[i] in (21, 22) else 0.0)
            if p1 >= eff_th and p1 > p2 and p1 > p0:
                in_pos = True; pt = 1; ep = c[i]; open_t = ts[i]; open_p = p1 * 100
            elif p2 >= eff_th and p2 > p1 and p2 > p0:
                in_pos = True; pt = 2; ep = c[i]; open_t = ts[i]; open_p = p2 * 100
        eqs.append(eq)
    nt = len(trades)
    if nt == 0:
        out = dict(trades=0, win=0, loss=0, wr=0.0, pf=0.0, pnl=0.0, dd=0.0)
        return (out, trades) if return_trades else out
    wins = sum(1 for t in trades if t[5] == 1)
    gw = sum(t[4] for t in trades if t[4] > 0)
    gl = abs(sum(t[4] for t in trades if t[4] <= 0))
    arr = np.array(eqs)
    dd = float(np.max(np.maximum.accumulate(arr) - arr))
    out = dict(trades=nt, win=wins, loss=nt - wins, wr=wins / nt * 100.0,
               pf=(gw / gl if gl > 0 else 99.0), pnl=sum(t[4] for t in trades), dd=dd)
    return (out, trades) if return_trades else out


def main():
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
    df_feats = rmp.extract_real_macro_features(df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy)

    train_df = df_feats.iloc[:len(df_feats) - TEST_LEN - BUFFER].copy()
    test_df  = df_feats.iloc[-TEST_LEN:].copy()
    y_train  = label_tb(train_df, horizon=HORIZON)
    y_test   = label_tb(test_df,  horizon=HORIZON)

    # Backup legacy models before overwriting
    bkp_dir = os.path.join(BASE, "backup_pre_causal_fix")
    os.makedirs(bkp_dir, exist_ok=True)
    for stem in ["model_m15_skripsi_65f_real_macro_v19", "model_m15_pro_79f_quant_trader_v23"]:
        for ext in [".pkl", ".npz"]:
            src = os.path.join(BASE, stem + ext)
            dst = os.path.join(bkp_dir, stem + ext)
            if os.path.exists(src) and not os.path.exists(dst):
                shutil.copy2(src, dst)

    print("=" * 115)
    print(f"OFFICIAL PURE CAUSAL TRAINING (H={HORIZON}, d4/L15) | Train={len(train_df)} | Embargo={BUFFER} | OOS={len(test_df)}")
    print("=" * 115)

    specs = [
        ("SKRIPSI-65F-V19", rmp.FEATS_SKRIPSI_65, "model_m15_skripsi_65f_real_macro_v19"),
        ("PRO-79F-V23",     rmp.FEATS_REF_23,     "model_m15_pro_79f_quant_trader_v23"),
    ]

    for tag, feats, stem in specs:
        X_tr = train_df[feats].values
        X_te = test_df[feats].values
        clf = LGBMClassifier(**PARAMS)
        clf.fit(X_tr, y_train)

        pkl_path = os.path.join(BASE, stem + ".pkl")
        npz_path = os.path.join(BASE, stem + ".npz")
        joblib.dump(clf, pkl_path)
        n_nodes, n_trees = export_pkl_to_npz(pkl_path, npz_path)

        # Parity test pkl vs npz float64
        p_pkl = clf.predict_proba(X_te)
        npz_m = Float64NumpyLGBM(npz_path)
        p_npz = npz_m.predict_proba(X_te)
        max_diff = float(np.max(np.abs(p_pkl - p_npz)))
        assert max_diff < 1e-12, f"PARITY FAILED: {max_diff}"

        acc = accuracy_score(y_test, np.argmax(p_npz, axis=1)) * 100
        f1m = f1_score(y_test, np.argmax(p_npz, axis=1), average='macro') * 100
        auc = roc_auc_score(y_test, p_npz, multi_class='ovr') * 100
        ll  = log_loss(y_test, p_npz)

        print(f"\n[{tag}] {len(feats)}F | Trees={n_trees} Nodes={n_nodes} | PKL-vs-NPZ max|diff|={max_diff:.3e}")
        print(f"  OOS 5000 ML Metrics -> Acc={acc:.2f}% | MacroF1={f1m:.2f}% | ROC-AUC={auc:.2f}% | LogLoss={ll:.4f}")
        for th in [52.0, 53.5, 54.5, 55.5, 56.5, 57.5]:
            r = sim_pure_tpsl(p_npz, test_df, th_pct=th)
            mark = " <-- CV PICK" if th == 54.5 else ""
            print(f"    TH={th:>4.1f}% -> {r['trades']:>3} tr ({r['win']:>3}W/{r['loss']:>3}L) | WR={r['wr']:>5.1f}% | PF={r['pf']:>4.2f} | Net=${r['pnl']:>+8.2f} | MaxDD=${r['dd']:>6.2f}{mark}")

        # Complete feature utilization audit
        sp = clf.booster_.feature_importance(importance_type='split')
        gn = clf.booster_.feature_importance(importance_type='gain')
        nz = (train_df[feats] != 0).mean().values * 100.0
        rows = sorted(zip(sp, gn, nz, feats))
        zero_cnt = sum(1 for s, _, _, _ in rows if s == 0)
        print(f"  FULL FEATURE UTILIZATION ({len(feats)} features, total splits={int(sp.sum())}, zero_split_feats={zero_cnt}):")
        for s, g, nz_pct, fname in rows:
            print(f"    {fname:<28} | splits={int(s):>4} | gain={g:>9.1f} | non_zero={nz_pct:>6.2f}%")

        # Replay Nov 9 - Nov 11
        nov_mask = test_df.index >= "2026-11-09 00:00:00"
        nov_df = test_df[nov_mask]
        nov_p  = p_npz[nov_mask]
        rn, t_list = sim_pure_tpsl(nov_p, nov_df, th_pct=54.5, return_trades=True)
        print(f"\n  [Nov 9 - Nov 11 OOS Replay @ TH=54.5%] -> {rn['trades']} trades ({rn['win']}W/{rn['loss']}L) | WR={rn['wr']:.1f}% | Net=${rn['pnl']:+.2f}")
        for ot, ct, side, ep, pnl, res, cp in t_list:
            print(f"    {str(ot)} -> {str(ct)} | {side:<4} @ {ep:.2f} | conf={cp:.1f}% | PnL=${pnl:+.2f}")

        print(f"  [Nov 11 04:00 - 09:45 UTC Bar Probabilities for {tag}]")
        n11 = (nov_df.index >= "2026-11-11 04:00:00") & (nov_df.index <= "2026-11-11 09:45:00")
        for ts_b, pr_b, row_b in zip(nov_df.index[n11], nov_p[n11], nov_df[n11].itertuples()):
            print(f"    {str(ts_b)} | C={row_b.close:.2f} (L={row_b.low:.2f}) | HOLD={pr_b[0]*100:5.1f}% BUY={pr_b[1]*100:5.1f}% SELL={pr_b[2]*100:5.1f}% | SupATR={row_b.Pivot_Sup_Dist_ATR:.2f} ProjLo={row_b.Dist_Projected_Lower:.2f} FVG_B={row_b.Dist_Active_FVG_Bull:.2f}")


if __name__ == "__main__":
    main()

