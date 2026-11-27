# -*- coding: utf-8 -*-
"""
Forensic Win/Loss Anatomy across 4-Fold Walk-Forward (20,000 OOS bars, Zero-Leakage).
Breaks down exact W/L per fold, loss root causes (pure wrong direction, wick-out SL first,
floating reversal / TP too far, time-exit), win MFE/MAE, session, margin bucket, and SL bucket.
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
zb_orig = zb_orig_all[mid24_i:]
zs_orig = zs_orig_all[mid24_i:]
atr_u   = atr_all[mid24_i:]

cl = b["close"].values.astype(float); hi = b["high"].values.astype(float); lo = b["low"].values.astype(float)
Xmat = b[fcols].values.astype(float)
ts_idx = b.index
gk_arr = b["GK_Vol_Ratio"].values.astype(float)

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
    ("Fold1_Jan_Apr", sep06_i - 15000, sep06_i - 10000),
    ("Fold2_Apr_Jun", sep06_i - 10000, sep06_i - 5000),
    ("Fold3_Jun_Sep", sep06_i - 5000,  sep06_i),
    ("Fold4_Sep_Nov", sep06_i,         sep06_i + 5000),
]

# Pre-train each fold ONCE
fold_models = {}
for fn, fs, fe in folds:
    tr_f = np.arange(0, fs - 96)
    assert tr_f.max() <= fs - 97
    fold_models[fn] = LGBMClassifier(**P_LGBM).fit(Xmat[tr_f], y3[tr_f])

def sim_detailed(idx_range, probs, mg=0.07, gk_min=0.0, sl_floor=2.5, rr=2.2, cd_strikes=0, cd_bars=0, limit_disc=0.0, fold_name=""):
    logs = []
    i = 0; n = len(idx_range)
    st_dir = 0; st_cnt = 0; last_loss_pos = -999
    while i < n - 1:
        g_i = idx_range[i]
        pb, ps = probs[i, 1], probs[i, 2]
        m_val = abs(pb - ps)
        if m_val < mg or gk_arr[g_i] < gk_min:
            i += 1; continue
        s = 1 if pb > ps else -1
        if cd_strikes > 0 and s == st_dir and st_cnt >= cd_strikes and (i - last_loss_pos) < cd_bars:
            i += 1; continue

        atr_c = float(atr_u[g_i])
        raw_sl = float(zb_orig[g_i] if s == 1 else zs_orig[g_i])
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
        reason = "TIME_EXIT"
        mfe_before_exit = 0.0; mae_before_exit = 0.0
        for j in range(en_idx + 1, min(en_idx + H_MAX + 1, len(cl))):
            fav = (hi[j] - en) if s == 1 else (en - lo[j])
            adv = (lo[j] - en) if s == 1 else (en - hi[j])
            if fav > mfe_before_exit: mfe_before_exit = fav
            if adv < mae_before_exit: mae_before_exit = adv
            if adv <= -sd: rp = -sd; ex = j; reason = "STOP_LOSS"; break
            if fav >= td:  rp =  td; ex = j; reason = "TAKE_PROFIT"; break

        # Full 48-bar horizon path AFTER entry (for forensic post-mortem ONLY)
        end48 = min(en_idx + H_MAX, len(cl) - 1)
        favs_48 = (hi[en_idx+1:end48+1] - en) if s == 1 else (en - lo[en_idx+1:end48+1])
        advs_48 = (lo[en_idx+1:end48+1] - en) if s == 1 else (en - hi[en_idx+1:end48+1])
        mfe48 = float(np.max(favs_48)) if len(favs_48) else 0.0
        mae48 = float(np.min(advs_48)) if len(advs_48) else 0.0
        # Did price reach original TP within 48 bars after SL without hitting 1.5*SL or 2.0*SL?
        hit_tp_later_15 = False; hit_tp_later_20 = False
        b15 = False; b20 = False
        for fv, av in zip(favs_48, advs_48):
            if av <= -1.5 * sd: b15 = True
            if av <= -2.0 * sd: b20 = True
            if fv >= td and not b15: hit_tp_later_15 = True
            if fv >= td and not b20: hit_tp_later_20 = True

        net = rp - 0.35
        # Root-cause classification
        if net > 0:
            cause = "WIN_TP_PENUH" if reason == "TAKE_PROFIT" else "WIN_TIME_EXIT"
        else:
            if reason == "TIME_EXIT":
                cause = "LOSS_TIME_EXIT"
            elif mfe_before_exit >= 1.0 * sd:
                cause = "LOSS_FLOATING_BESAR_BALIK_SL"
            elif hit_tp_later_15:
                cause = "LOSS_KEJILAT_SL_PADAHAL_TP_1.5xSL"
            elif hit_tp_later_20:
                cause = "LOSS_KEJILAT_SL_PADAHAL_TP_2.0xSL"
            elif mfe_before_exit >= 0.5 * sd or mfe48 >= 1.0 * sd:
                cause = "LOSS_ARAH_SEMPAT_BENAR_PARSIAL"
            else:
                cause = "LOSS_SALAH_PREDIKSI_MURNI"

        logs.append(dict(
            fold=fold_name, time=ts_idx[en_idx], hour_srv=int(ts_idx[en_idx].hour),
            dir=("BUY" if s==1 else "SELL"), margin=round(m_val,4), gk=round(float(gk_arr[g_i]),3),
            atr=round(atr_c,2), sl_usd=round(sd,2), tp_usd=round(td,2),
            reason=reason, cause=cause, net=round(net,2),
            mfe_exit=round(mfe_before_exit,2), mae_exit=round(mae_before_exit,2),
            mfe48=round(mfe48,2), mae48=round(mae48,2),
            bars_held=(ex - en_idx)
        ))
        if net <= 0:
            st_cnt = (st_cnt + 1) if st_dir == s else 1; st_dir = s; last_loss_pos = (ex - idx_range[0])
        else:
            st_dir = 0; st_cnt = 0
        i = (ex - idx_range[0]) + 1
    return pd.DataFrame(logs)

cands = [
    ("1_PRO_Base (mg0.07, Uncap, RR2.2)",       dict(mg=0.07, gk_min=0.0,  sl_floor=2.5,  rr=2.2)),
    ("2_PRO_Floor8 (mg0.07, Flr8, RR2.2)",      dict(mg=0.07, gk_min=0.0,  sl_floor=8.0,  rr=2.2)),
    ("3_PRO_Pullback1.5 (mg0.06, Uncap, RR2.2)",dict(mg=0.06, gk_min=0.0,  sl_floor=2.5,  rr=2.2, limit_disc=1.5)),
    ("4_PRO_2StrikeCD6 (mg0.07, Uncap, CD6)",   dict(mg=0.07, gk_min=0.0,  sl_floor=2.5,  rr=2.2, cd_strikes=2, cd_bars=6)),
    ("5_Paper_Gate (mg0.08, gk0.85, RR2.0)",    dict(mg=0.08, gk_min=0.85, sl_floor=2.5,  rr=2.0)),
]

all_dfs = {}
for cname, kw in cands:
    parts = []
    print("\n" + "="*105)
    print(f"KANDIDAT: {cname}")
    print("="*105)
    fold_summaries = []
    for fn, fs, fe in folds:
        te_f = np.arange(fs, fe)
        pr = fold_models[fn].predict_proba(Xmat[te_f])
        df_f = sim_detailed(te_f, pr, fold_name=fn, **kw)
        parts.append(df_f)
        arr = df_f["net"].values
        w = int((arr > 0).sum()); l = int((arr <= 0).sum())
        gw = float(arr[arr > 0].sum()); gl = float(-arr[arr <= 0].sum())
        eq = np.cumsum(arr); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
        dd = float(np.max(np.maximum(0.0, pk - eq))) if len(arr) else 0
        fold_summaries.append(dict(
            Fold=fn, Trades=len(arr), Win=w, Loss=l, WR_pct=round(100*w/max(len(arr),1),2),
            AvgWin=round(float(arr[arr>0].mean()) if w else 0,2),
            AvgLoss=round(float(-arr[arr<=0].mean()) if l else 0,2),
            NetPnL=round(float(arr.sum()),2), PF=round(gw/max(gl,1e-9),2), MaxDD=round(dd,2)
        ))
    df_20k = pd.concat(parts, ignore_index=True)
    all_dfs[cname] = df_20k
    arr = df_20k["net"].values
    w = int((arr > 0).sum()); l = int((arr <= 0).sum())
    gw = float(arr[arr > 0].sum()); gl = float(-arr[arr <= 0].sum())
    fold_summaries.append(dict(
        Fold="TOTAL_20K_OOS", Trades=len(arr), Win=w, Loss=l, WR_pct=round(100*w/len(arr),2),
        AvgWin=round(float(arr[arr>0].mean()),2), AvgLoss=round(float(-arr[arr<=0].mean()),2),
        NetPnL=round(float(arr.sum()),2), PF=round(gw/max(gl,1e-9),2), MaxDD=max(x["MaxDD"] for x in fold_summaries)
    ))
    print(pd.DataFrame(fold_summaries).to_string(index=False))

    print("\n  --- ANATOMI PENYEBAB MENANG & KALAH (20.000 BAR OOS) ---")
    anat = df_20k.groupby("cause", as_index=False).agg(
        Count=("net", "count"),
        Pct=("net", lambda x: round(100.0 * len(x) / len(df_20k), 2)),
        Total_PnL=("net", "sum"),
        Avg_PnL=("net", "mean"),
        Avg_SL=("sl_usd", "mean"),
        Avg_MFE48=("mfe48", "mean"),
        Avg_Bars=("bars_held", "mean"),
    ).sort_values("Count", ascending=False)
    for c in ["Total_PnL", "Avg_PnL", "Avg_SL", "Avg_MFE48", "Avg_Bars"]:
        anat[c] = anat[c].round(2)
    print(anat.to_string(index=False))

# Deep diagnostic on PRO_Base & 2StrikeCD6: by Direction, Margin Bucket, SL Size Bucket, and Time Session + Left-on-table MFE48 on Wins!
for target in ["1_PRO_Base (mg0.07, Uncap, RR2.2)", "4_PRO_2StrikeCD6 (mg0.07, Uncap, CD6)"]:
    d = all_dfs[target].copy()
    print("\n" + "#"*105)
    print(f"DEEP BREAKDOWN FOR: {target}")
    print("#"*105)
    print("\n[A] BUY vs SELL:")
    print(d.groupby("dir").agg(Tr=("net","count"), W=("net",lambda x:(x>0).sum()), L=("net",lambda x:(x<=0).sum()),
                               WR=("net",lambda x:round(100*(x>0).mean(),2)), PnL=("net","sum"), AvgPnL=("net","mean")).round(2).to_string())

    d["sl_bucket"] = pd.cut(d["sl_usd"], bins=[0, 7.0, 11.0, 16.0, 24.0, 999.0], labels=["<=7", "7-11", "11-16", "16-24", ">24"])
    print("\n[B] SL SIZE BUCKET ($):")
    print(d.groupby("sl_bucket", observed=False).agg(Tr=("net","count"), W=("net",lambda x:(x>0).sum()), L=("net",lambda x:(x<=0).sum()),
                               WR=("net",lambda x:round(100*(x>0).mean(),2)), PnL=("net","sum"), AvgPnL=("net","mean")).round(2).to_string())

    d["mg_bucket"] = pd.cut(d["margin"], bins=[0.069, 0.09, 0.12, 0.16, 1.0], labels=["0.07-0.09", "0.09-0.12", "0.12-0.16", ">0.16"])
    print("\n[C] CONFIDENCE MARGIN BUCKET:")
    print(d.groupby("mg_bucket", observed=False).agg(Tr=("net","count"), W=("net",lambda x:(x>0).sum()), L=("net",lambda x:(x<=0).sum()),
                               WR=("net",lambda x:round(100*(x>0).mean(),2)), PnL=("net","sum"), AvgPnL=("net","mean")).round(2).to_string())

    # Session (Exness MT5 GMT+0/+2/+3 -> print raw hour blocks 4h)
    d["sess_blk"] = pd.cut(d["hour_srv"], bins=[-1, 5, 11, 17, 24], labels=["00-05_Asia", "06-11_LDN_Open", "12-17_NY_Overlap", "18-23_LateNY"])
    print("\n[D] SESSION BLOCK (Server Hour):")
    print(d.groupby("sess_blk", observed=False).agg(Tr=("net","count"), W=("net",lambda x:(x>0).sum()), L=("net",lambda x:(x<=0).sum()),
                               WR=("net",lambda x:round(100*(x>0).mean(),2)), PnL=("net","sum"), AvgPnL=("net","mean")).round(2).to_string())

    wins = d[d["net"] > 0]
    print(f"\n[E] WIN TRADE POTENTIAL LEFT ON TABLE (Avg TP taken={wins['tp_usd'].mean():.2f}, Avg MFE48={wins['mfe48'].mean():.2f}, Pct wins where MFE48 >= 1.5*TP={100*(wins['mfe48']>=1.5*wins['tp_usd']).mean():.1f}%, Avg MAE on Wins={wins['mae_exit'].mean():.2f})")
