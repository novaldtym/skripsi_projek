# -*- coding: utf-8 -*-
"""
Tests exact tuning levers directly derived from AUDIT_FORENSIC_WIN_LOSS_ANATOMY_20K:
1. SL Floor $11 vs $8 vs $2.5 (sl_bucket <=$11 gave near $0 PnL across ~590 trades)
2. Pullback Limit $1.50 / $2.00 (cuts LOSS_KEJILAT_SL_DULUAN & PARSIAL)
3. RR 2.5 / 2.8 / 3.0 (68.9% wins reached >= 1.5x TP, Avg MFE48 = $71.74!)
4. Late-Stage BEP Rescue at >=1.5x or >=1.7x SL (cuts -$2,793 FLOATING_BESAR_BALIK_SL)
5. Asymmetric BUY/SELL confidence + 2-Strike Cooldown (BUY WR 32.7% vs SELL WR 37.5%)
"""
import os, sys, warnings, importlib.util
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier

BASE_DIR  = r"d:\SKRIPSI INFORMATIKA"
AUDIT_DIR = os.path.join(BASE_DIR, "02_AUDIT_EKSPERIMEN_REF27")

spec = importlib.util.spec_from_file_location("eng_audit", os.path.join(AUDIT_DIR, "ref25_ref26_engine.py"))
eng_audit = importlib.util.module_from_spec(spec)
sys.path.insert(0, AUDIT_DIR)
spec.loader.exec_module(eng_audit)
sys.path.pop(0)

assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
m_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
m_m15 = m_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 75000))
m_h1  = m_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1,  0, 35000))
m_h4  = m_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4,  0, 12000))
m_dm15 = m_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 75000))
m_dh1  = m_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_H1,  0, 35000))
m_dh4  = m_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_H4,  0, 12000))
mt5.shutdown()

df_m15 = m_m15[m_m15.index <= m_m15.index[-2]].copy()
df_m15 = df_m15[df_m15.index >= max(df_m15.index[0], m_dm15.index[0])]
dxy_al = pd.merge_asof(
    pd.DataFrame({"time": df_m15.index}).sort_values("time"),
    m_dm15.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

b_all, fcols, zb_orig_all, zs_orig_all, atr_all = eng_audit.extract_ref27_ref28_features(
    df_m15, df_h1=m_h1, df_h4=m_h4, df_dxy=dxy_al, df_dxy_h1=m_dh1, df_dxy_h4=m_dh4
)
mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
b = b_all.iloc[mid24_i:].copy()
zb_orig = zb_orig_all[mid24_i:]; zs_orig = zs_orig_all[mid24_i:]; atr_u = atr_all[mid24_i:]

cl = b["close"].values.astype(float); hi = b["high"].values.astype(float); lo = b["low"].values.astype(float)
Xmat = b[fcols].values.astype(float)
H_MAX = 48
n_total = len(b)
tb20 = np.maximum(zb_orig * 2.0, 1.0 * atr_u); ts20 = np.maximum(zs_orig * 2.0, 1.0 * atr_u)
y3 = np.zeros(n_total, dtype=int)
for i in range(n_total - H_MAX):
    c0 = cl[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
    for k in range(1, H_MAX + 1):
        if lo[i + k] <= c0 - zb_orig[i]: bh = -1; bk = k; break
        if hi[i + k] >= c0 + tb20[i]: bh =  1; bk = k; break
    for k in range(1, H_MAX + 1):
        if hi[i + k] >= c0 + zs_orig[i]: sh = -1; sk = k; break
        if lo[i + k] <= c0 - ts20[i]: sh =  1; sk = k; break
    if bh == 1 and sh != 1: y3[i] = 1
    elif sh == 1 and bh != 1: y3[i] = 2
    elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2

P_LGBM = dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025,
              max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1,
              colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)

sep06_i = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
unseen_i = b.index.get_indexer([pd.Timestamp("2026-11-20 11:15:00")], method="bfill")[0]
folds = [
    ("Fold1", sep06_i - 15000, sep06_i - 10000),
    ("Fold2", sep06_i - 10000, sep06_i - 5000),
    ("Fold3", sep06_i - 5000,  sep06_i),
    ("Fold4", sep06_i,         sep06_i + 5000),
]

fold_models = {}
for fn, fs, fe in folds:
    tr_f = np.arange(0, fs - 96)
    fold_models[fn] = LGBMClassifier(**P_LGBM).fit(Xmat[tr_f], y3[tr_f])

def run_sim(idx_range, probs, mg_buy=0.07, mg_sell=0.07, sl_floor=2.5, rr=2.2, cd_strikes=0, cd_bars=0, limit_disc=0.0, bep_trig_sl=0.0, sl_mult=1.0):
    trades = []; i = 0; n = len(idx_range)
    st_dir = 0; st_cnt = 0; last_loss_pos = -999
    while i < n - 1:
        g_i = idx_range[i]
        pb, ps = probs[i, 1], probs[i, 2]
        diff = pb - ps
        if diff >= mg_buy: s = 1
        elif -diff >= mg_sell: s = -1
        else: i += 1; continue

        if cd_strikes > 0 and s == st_dir and st_cnt >= cd_strikes and (i - last_loss_pos) < cd_bars:
            i += 1; continue

        atr_c = float(atr_u[g_i])
        raw_sl = float(zb_orig[g_i] if s == 1 else zs_orig[g_i]) * sl_mult
        sd = max(raw_sl, sl_floor)
        td = max(sd * rr, atr_c)

        en_idx = g_i; en = cl[g_i]
        if limit_disc > 0.0:
            lim_p = en - limit_disc if s == 1 else en + limit_disc
            filled = False
            for k in range(1, min(3, len(cl) - g_i)):
                if (s == 1 and lo[g_i + k] <= lim_p) or (s == -1 and hi[g_i + k] >= lim_p):
                    en = lim_p; en_idx = g_i + k; filled = True; break
            if not filled:
                i += 1; continue

        ex = min(en_idx + H_MAX, len(cl) - 1)
        rp = (cl[ex] - en) if s == 1 else (en - cl[ex])
        cur_sl = -sd; peak_f = 0.0
        for j in range(en_idx + 1, min(en_idx + H_MAX + 1, len(cl))):
            fav = (hi[j] - en) if s == 1 else (en - lo[j])
            adv = (lo[j] - en) if s == 1 else (en - hi[j])
            if fav > peak_f: peak_f = fav
            if adv <= cur_sl: rp = cur_sl; ex = j; break
            if fav >= td: rp = td; ex = j; break
            if bep_trig_sl > 0.0 and peak_f >= sd * bep_trig_sl:
                cur_sl = max(cur_sl, 1.0)

        net = rp - 0.35; trades.append(net)
        if net <= 0:
            st_cnt = (st_cnt + 1) if st_dir == s else 1; st_dir = s; last_loss_pos = (ex - idx_range[0])
        else:
            st_dir = 0; st_cnt = 0
        i = (ex - idx_range[0]) + 1

    arr = np.array(trades, dtype=float)
    if len(arr) == 0: return dict(tr=0, w=0, wr=0.0, pnl=0.0, pf=0.0, dd=0.0)
    w = int((arr > 0).sum()); gw = float(arr[arr > 0].sum()); gl = float(-arr[arr <= 0].sum())
    eq = np.cumsum(arr); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    return dict(tr=len(arr), w=w, wr=round(100*w/len(arr),2), pnl=round(float(arr.sum()),2), pf=round(gw/max(gl,1e-9),2), dd=round(float(np.max(np.maximum(0.0, pk - eq))),2))

tests = [
    ("0_Base_Uncap_RR2.2",             dict()),
    ("1_CD6_Only",                     dict(cd_strikes=2, cd_bars=6)),
    ("2_Pullback1.5_Only",             dict(mg_buy=0.06, mg_sell=0.06, limit_disc=1.5)),
    ("3_Pullback1.5_CD6",              dict(mg_buy=0.06, mg_sell=0.06, limit_disc=1.5, cd_strikes=2, cd_bars=6)),
    ("4_Pullback2.0_CD6",              dict(mg_buy=0.06, mg_sell=0.06, limit_disc=2.0, cd_strikes=2, cd_bars=6)),
    ("5_Floor11_CD6_RR2.2",            dict(sl_floor=11.0, cd_strikes=2, cd_bars=6)),
    ("6_Floor11_Pull1.5_CD6",          dict(mg_buy=0.06, mg_sell=0.06, sl_floor=11.0, limit_disc=1.5, cd_strikes=2, cd_bars=6)),
    ("7_CD6_RR2.6",                    dict(rr=2.6, cd_strikes=2, cd_bars=6)),
    ("8_Pull1.5_CD6_RR2.6",            dict(mg_buy=0.06, mg_sell=0.06, limit_disc=1.5, rr=2.6, cd_strikes=2, cd_bars=6)),
    ("9_CD6_LateBEP1.6_RR2.6",         dict(rr=2.6, cd_strikes=2, cd_bars=6, bep_trig_sl=1.6)),
    ("10_Pull1.5_CD6_AsymBuy09_Sel06", dict(mg_buy=0.09, mg_sell=0.06, limit_disc=1.5, cd_strikes=2, cd_bars=6)),
    ("11_CD6_AsymBuy09_Sel065",        dict(mg_buy=0.09, mg_sell=0.065, cd_strikes=2, cd_bars=6)),
    ("12_CD6_SLmult1.25_RR2.2",        dict(sl_mult=1.25, cd_strikes=2, cd_bars=6)),
    ("13_Pull1.5_CD6_SLmult1.25_RR2.4",dict(mg_buy=0.06, mg_sell=0.06, limit_disc=1.5, sl_mult=1.25, rr=2.4, cd_strikes=2, cd_bars=6)),
]

wf = []; un = []
for fn, fs, fe in folds:
    te_f = np.arange(fs, fe)
    pr = fold_models[fn].predict_proba(Xmat[te_f])
    for tname, kw in tests:
        r = run_sim(te_f, pr, **kw); r["cand"] = tname; r["fold"] = fn; wf.append(r)
    if fn == "Fold4":
        wi = np.arange(unseen_i, len(b) - 1)
        pr_w = fold_models[fn].predict_proba(Xmat[wi])
        for tname, kw in tests:
            r = run_sim(wi, pr_w, **kw); r["cand"] = tname; un.append(r)

df = pd.DataFrame(wf)
piv = df.pivot(index="cand", columns="fold", values="pnl")[["Fold1","Fold2","Fold3","Fold4"]].round(2)
agg = df.groupby("cand", as_index=False).agg(tr=("tr","sum"), w=("w","sum"), pnl_20k=("pnl","sum"), worst_dd=("dd","max"), pos=("pnl", lambda s: int((s>0).sum())))
agg["wr"] = (100*agg["w"]/agg["tr"]).round(2)
df_u = pd.DataFrame(un)[["cand","tr","wr","pnl","pf"]].rename(columns={"tr":"u_tr","wr":"u_wr","pnl":"u_pnl","pf":"u_pf"})
res = agg.merge(piv, on="cand").merge(df_u, on="cand").sort_values("pnl_20k", ascending=False)
print(res[["cand","tr","wr","Fold1","Fold2","Fold3","Fold4","pnl_20k","pos","worst_dd","u_tr","u_wr","u_pnl"]].to_string(index=False))
