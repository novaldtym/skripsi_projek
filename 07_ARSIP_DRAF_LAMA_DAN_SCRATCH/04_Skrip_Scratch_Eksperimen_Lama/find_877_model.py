# -*- coding: utf-8 -*-
import sys, os, joblib
import numpy as np
import pandas as pd

AUDIT_DIR = r"d:\SKRIPSI INFORMATIKA\02_AUDIT_EKSPERIMEN_REF27"
DATA_DIR  = os.path.join(AUDIT_DIR, "DATASET_SNAPSHOT_RAW")
BASE_DIR  = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, AUDIT_DIR)
sys.path.insert(0, BASE_DIR)

import ref25_ref26_engine as eng

to_df = lambda p: pd.read_csv(p).assign(time=lambda x: pd.to_datetime(x["time"])).set_index("time")
df_m15_raw = to_df(os.path.join(DATA_DIR, "XAUUSD_M15_snapshot.csv"))
df_h1_raw  = to_df(os.path.join(DATA_DIR, "XAUUSD_H1_snapshot.csv"))
df_h4_raw  = to_df(os.path.join(DATA_DIR, "XAUUSD_H4_snapshot.csv"))
df_dxy_m15 = to_df(os.path.join(DATA_DIR, "DXY_M15_snapshot.csv"))
df_dxy_h1  = to_df(os.path.join(DATA_DIR, "DXY_H1_snapshot.csv"))
df_dxy_h4  = to_df(os.path.join(DATA_DIR, "DXY_H4_snapshot.csv"))

df_m15 = df_m15_raw[df_m15_raw.index >= max(df_m15_raw.index[0], df_dxy_m15.index[0])].copy()
dxy_al = pd.merge_asof(
    pd.DataFrame({"time": df_m15.index}).sort_values("time"),
    df_dxy_m15.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

b_all, fcols, zb_all, zs_all, atr_all = eng.extract_ref27_ref28_features(
    df_m15, df_h1=df_h1_raw, df_h4=df_h4_raw,
    df_dxy=dxy_al, df_dxy_h1=df_dxy_h1, df_dxy_h4=df_dxy_h4
)
mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
b = b_all.iloc[mid24_i:].copy()
zb = zb_all[mid24_i:].copy()
zs = zs_all[mid24_i:].copy()
atr_u = atr_all[mid24_i:].copy()

n_total = len(b)
H_MAX = 48
oo_i = n_total - 5000 - H_MAX
te_oos = np.arange(oo_i, oo_i + 5000)
df_oos = b.iloc[te_oos].copy()

cl = df_oos["close"].values
hi = df_oos["high"].values
lo = df_oos["low"].values
atr_oos = pd.Series(atr_u[te_oos], index=df_oos.index).values
gk_oos = df_oos["GK_Vol_Ratio"].values
n_bars = len(df_oos)

# Check all available models
models_to_check = [
    ("Eval Pre-OOS", os.path.join(AUDIT_DIR, "model_m15_skripsi_v27_oos_eval.pkl")),
    ("Prod Bundle V27", os.path.join(AUDIT_DIR, "model_m15_skripsi_v27.pkl")),
    ("Prod Base V27", os.path.join(BASE_DIR, "model_m15_skripsi_v27.pkl")),
    ("PRO V28", os.path.join(BASE_DIR, "model_m15_pro_v28.pkl")),
]

def run_test(pb, ps, name):
    sg = np.where((pb - ps >= 0.08) & (gk_oos >= 0.85), 1,
         np.where((ps - pb >= 0.08) & (gk_oos >= 0.85), -1, 0))
    trades = []
    holding_until = -1
    for i in range(n_bars - 48):
        if i <= holding_until: continue
        s = sg[i]
        if s == 0: continue
        side = "BUY" if s == 1 else "SELL"
        en_close = cl[i]
        cur_atr = max(atr_oos[i], 2.50)
        sl_dist = 6.50
        tp_dist = 8.45 # 6.5 * 1.3
        pb_dist = cur_atr * 0.35
        limit_p = en_close - pb_dist if side == "BUY" else en_close + pb_dist
        sl_p = limit_p - sl_dist if side == "BUY" else limit_p + sl_dist
        tp_p = limit_p + tp_dist if side == "BUY" else limit_p - tp_dist
        filled = False; fill_bar = -1
        for w in range(1, 4):
            if i + w >= n_bars: break
            if side == "BUY" and lo[i + w] <= limit_p: filled = True; fill_bar = i + w; break
            elif side == "SELL" and hi[i + w] >= limit_p: filled = True; fill_bar = i + w; break
        if not filled: continue
        exit_res = None; exit_pnl = 0.0; exit_bar = fill_bar
        for k in range(fill_bar, min(fill_bar + 48, n_bars)):
            h_ = hi[k]; l_ = lo[k]
            if side == "BUY":
                if l_ <= sl_p: exit_res = "LOSS"; exit_pnl = -sl_dist - 0.35; exit_bar = k; break
                elif h_ >= tp_p: exit_res = "WIN"; exit_pnl = tp_dist - 0.35; exit_bar = k; break
            else:
                if h_ >= sl_p: exit_res = "LOSS"; exit_pnl = -sl_dist - 0.35; exit_bar = k; break
                elif l_ <= tp_p: exit_res = "WIN"; exit_pnl = tp_dist - 0.35; exit_bar = k; break
        if exit_res is None:
            c_exit = cl[min(fill_bar + 48, n_bars - 1)]
            raw_diff = (c_exit - limit_p) if side == "BUY" else (limit_p - c_exit)
            exit_pnl = raw_diff - 0.35
            exit_res = "WIN" if exit_pnl > 0 else "LOSS"
            exit_bar = min(fill_bar + 48, n_bars - 1)
        holding_until = exit_bar
        trades.append({"res": exit_res, "pnl": exit_pnl})
    df_t = pd.DataFrame(trades)
    if len(df_t) == 0: return
    w = (df_t["res"] == "WIN").sum()
    l = (df_t["res"] == "LOSS").sum()
    wr = 100.0 * w / len(df_t)
    pnl = df_t["pnl"].sum()
    print(f"{name:25s} | Trades: {len(df_t)} | {w}W / {l}L | WR: {wr:.2f}% | PnL: ${pnl:+.2f}")

for mname, mpath in models_to_check:
    if not os.path.exists(mpath): continue
    try:
        obj = joblib.load(mpath)
        if hasattr(obj, "predict_proba"):
            p = obj.predict_proba(df_oos[fcols].values.astype(float))
        elif hasattr(obj, "model_s1"):
            p = obj.model_s1.predict_proba(df_oos[fcols].values.astype(float))
        else:
            continue
        pb, ps = p[:, 1], p[:, 2]
        run_test(pb, ps, mname)
    except Exception as e:
        print(f"Error {mname}: {e}")

# Check ensemble (0.6 * LGBM + 0.4 * XGB)
try:
    from xgboost import XGBClassifier
    from lightgbm import LGBMClassifier
    P_XGB_M  = dict(objective="multi:softprob", num_class=3, n_estimators=180, learning_rate=0.03,
                    max_depth=4, min_child_weight=50, subsample=0.8, colsample_bytree=0.6,
                    reg_alpha=2.0, reg_lambda=6.0, tree_method="hist", n_jobs=-1, verbosity=0, random_state=42)
    P_LGBM_M = dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025,
                    max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1,
                    colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)
    Xmat = b[fcols].values.astype(float)
    # create labels y3
    c_ = b["close"].values; h_ = b["high"].values; l_ = b["low"].values
    y3 = np.zeros(len(b), dtype=int)
    for i in range(len(b) - H_MAX):
        en = c_[i]; s_b = zb[i]; s_s = zs[i]; t_b = tb[i]; t_s = ts[i]
        b_hit = False; s_hit = False
        for j in range(i+1, min(i+1+H_MAX, len(b))):
            if l_[j] <= en - s_b: break
            if h_[j] >= en + t_b: b_hit = True; break
        for j in range(i+1, min(i+1+H_MAX, len(b))):
            if h_[j] >= en + s_s: break
            if l_[j] <= en - t_s: s_hit = True; break
        if b_hit and not s_hit: y3[i] = 1
        elif s_hit and not b_hit: y3[i] = 2
    tr_oos = np.arange(0, oo_i - 96)
    clf_27 = LGBMClassifier(**P_LGBM_M).fit(Xmat[tr_oos], y3[tr_oos])
    clf_xgb = XGBClassifier(**P_XGB_M).fit(Xmat[tr_oos], y3[tr_oos])
    p27 = clf_27.predict_proba(Xmat[te_oos])
    pxg = clf_xgb.predict_proba(Xmat[te_oos])
    p28 = 0.60 * p27 + 0.40 * pxg
    run_test(p27[:, 1], p27[:, 2], "Trained LGBM Pre-OOS")
    run_test(pxg[:, 1], pxg[:, 2], "Trained XGB Pre-OOS")
    run_test(p28[:, 1], p28[:, 2], "Trained PRO-V28 Ensemble")
except Exception as e:
    print(f"Error ensemble test: {e}")
