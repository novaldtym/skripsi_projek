# -*- coding: utf-8 -*-
"""
Apple-to-Apple Zero-Leakage Benchmark:
Comparing EXISTING models (SKRIPSI-V27, PRO-V27 Live Root Engine, PRO-V27 Pre-Mutation Audit Engine, PRO-V28 Ensemble)
against PROPOSED REF-29 (PRO-LABA & PRO-PRESISI)
on IDENTICAL 4-Fold Walk-Forward (20K OOS), Fold 4 (5K Sep-Nov), Paper 5K (30 Aug-13 Nov), and Unseen (20-25 Nov).
Zero leakage: every training set ends strictly >= 96 purge bars before each evaluation window.
"""
import os, sys, warnings, importlib.util
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
from xgboost import XGBClassifier

BASE_DIR  = r"d:\SKRIPSI INFORMATIKA"
AUDIT_DIR = os.path.join(BASE_DIR, "02_AUDIT_EKSPERIMEN_REF27")

def load_mod(name, path):
    d = os.path.dirname(path)
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, d)
    spec.loader.exec_module(mod)
    sys.path.pop(0)
    return mod

eng_audit = load_mod("eng_audit", os.path.join(AUDIT_DIR, "ref25_ref26_engine.py"))
eng_root  = load_mod("eng_root",  os.path.join(BASE_DIR,  "ref25_ref26_engine.py"))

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

b_aud_all, f97, zb_aud_all, zs_aud_all, atr_all = eng_audit.extract_ref27_ref28_features(
    df_m15, df_h1=m_h1, df_h4=m_h4, df_dxy=dxy_al, df_dxy_h1=m_dh1, df_dxy_h4=m_dh4
)
b_rot_all, _, zb_rot_all, zs_rot_all, _ = eng_root.extract_ref27_ref28_features(
    df_m15, df_h1=m_h1, df_h4=m_h4, df_dxy=dxy_al, df_dxy_h1=m_dh1, df_dxy_h4=m_dh4
)

mid24_i = b_aud_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
ba = b_aud_all.iloc[mid24_i:].copy(); zb_a = zb_aud_all[mid24_i:]; zs_a = zs_aud_all[mid24_i:]; atr_u = atr_all[mid24_i:]
br = b_rot_all.iloc[mid24_i:].copy(); zb_r = zb_rot_all[mid24_i:]; zs_r = zs_rot_all[mid24_i:]

# Add 16 PRO causal features for REF-29 (97 + 16 = 113)
c_s = ba["close"].astype(float); h_s = ba["high"].astype(float); l_s = ba["low"].astype(float); o_s = ba["open"].astype(float)
atr_s = pd.Series(atr_u, index=ba.index).clip(lower=1e-6); rng = (h_s - l_s).clip(lower=1e-6)
prev_lo8 = l_s.shift(1).rolling(8, min_periods=1).min(); prev_hi8 = h_s.shift(1).rolling(8, min_periods=1).max()
tr = pd.concat([h_s - l_s, (h_s - c_s.shift(1)).abs(), (l_s - c_s.shift(1)).abs()], axis=1).max(axis=1)
atr5 = tr.rolling(5, min_periods=1).mean(); atr50 = tr.rolling(50, min_periods=1).mean().clip(lower=1e-6)
hr = ba.index.hour.astype(float) + ba.index.minute.astype(float) / 60.0
extra_feats = {
    "PRO_Spring_Bull_1b":    ((l_s < prev_lo8) & (c_s > prev_lo8)).astype(float) * ((c_s - l_s) / rng),
    "PRO_Upthrust_Bear_1b":  ((h_s > prev_hi8) & (c_s < prev_hi8)).astype(float) * ((h_s - c_s) / rng),
    "PRO_ATR5_50_Ratio":     (atr5 / atr50).clip(0.2, 4.0),
    "PRO_Efficiency_6":      ((c_s - c_s.shift(6)).abs() / rng.rolling(6, min_periods=1).sum().clip(lower=1e-6)).fillna(0.0),
    "PRO_Efficiency_16":     ((c_s - c_s.shift(16)).abs() / rng.rolling(16, min_periods=1).sum().clip(lower=1e-6)).fillna(0.0),
    "PRO_Dist_Hi20_ATR":     ((h_s.rolling(20, min_periods=1).max() - c_s) / atr_s).clip(0.0, 8.0),
    "PRO_Dist_Lo20_ATR":     ((c_s - l_s.rolling(20, min_periods=1).min()) / atr_s).clip(0.0, 8.0),
    "PRO_Hour_Sin":          np.sin(2.0 * np.pi * hr / 24.0),
    "PRO_Hour_Cos":          np.cos(2.0 * np.pi * hr / 24.0),
    "PRO_LDN_Session":       ((ba.index.hour >= 6) & (ba.index.hour <= 11)).astype(float),
    "PRO_NY_Session":        ((ba.index.hour >= 12) & (ba.index.hour <= 17)).astype(float),
    "PRO_Ret2_ATR":          ((c_s - c_s.shift(2)) / atr_s).fillna(0.0).clip(-5.0, 5.0),
    "PRO_Ret6_ATR":          ((c_s - c_s.shift(6)) / atr_s).fillna(0.0).clip(-6.0, 6.0),
    "PRO_Wick_Asym":         (((c_s - o_s).abs() / rng) * np.sign(c_s - o_s)).fillna(0.0),
}
extra_feats["PRO_Spring_Bull_3b"]   = pd.Series(extra_feats["PRO_Spring_Bull_1b"], index=ba.index).rolling(3, min_periods=1).max()
extra_feats["PRO_Upthrust_Bear_3b"] = pd.Series(extra_feats["PRO_Upthrust_Bear_1b"], index=ba.index).rolling(3, min_periods=1).max()
for k, v in extra_feats.items():
    ba[k] = np.nan_to_num(np.asarray(v, dtype=float), nan=0.0, posinf=0.0, neginf=0.0)
f113 = list(f97) + list(extra_feats.keys())

cl = ba["close"].values.astype(float); hi = ba["high"].values.astype(float); lo = ba["low"].values.astype(float)
X97_a = ba[f97].values.astype(float); X97_r = br[f97].values.astype(float); X113 = ba[f113].values.astype(float)
gk_arr = ba["GK_Vol_Ratio"].values.astype(float); vr_arr = ba["VarRatio_4_16"].values.astype(float); mtf_arr = ba["MTF_Trend_Align"].values.astype(float)
H_MAX = 48; n_total = len(ba)

# Windows
aug30_i  = ba.index.get_indexer([pd.Timestamp("2026-08-30 22:30:00")], method="bfill")[0]
sep06_i  = ba.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
unseen_i = ba.index.get_indexer([pd.Timestamp("2026-11-20 11:15:00")], method="bfill")[0]
folds = [("F1", sep06_i-15000, sep06_i-10000), ("F2", sep06_i-10000, sep06_i-5000), ("F3", sep06_i-5000, sep06_i), ("F4", sep06_i, sep06_i+5000)]

# Multiclass 3-class label (identical to REPRODUCE_CANONICAL_REF27_EXPERIMENT.py)
def make_y3(zb_v, zs_v, rr=2.0, H=48):
    tb = np.maximum(zb_v * rr, 1.0 * atr_u); ts = np.maximum(zs_v * rr, 1.0 * atr_u)
    y3 = np.zeros(n_total, dtype=int)
    for i in range(n_total - H):
        c0 = cl[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
        for k in range(1, H + 1):
            if lo[i+k] <= c0 - zb_v[i]: bh = -1; bk = k; break
            if hi[i+k] >= c0 + tb[i]: bh =  1; bk = k; break
        for k in range(1, H + 1):
            if hi[i+k] >= c0 + zs_v[i]: sh = -1; sk = k; break
            if lo[i+k] <= c0 - ts[i]: sh =  1; sk = k; break
        if bh == 1 and sh != 1: y3[i] = 1
        elif sh == 1 and bh != 1: y3[i] = 2
        elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2
    return y3

y3_a = make_y3(zb_a, zs_a, rr=2.0, H=H_MAX)
y3_r = make_y3(zb_r, zs_r, rr=2.0, H=H_MAX)

def sim_mc(idx_range, probs_arr, zb_v, zs_v, rr=2.0, mg=0.08, gk_min=0.85):
    nets=[]; n_tp=0; n_sl=0; dir_hits=[]; close48_hits=[]
    i=0; n=len(idx_range)
    while i < n - 1:
        g_i = idx_range[i]; pn, pb, ps = probs_arr[i]
        diff = pb - ps
        if abs(diff) < mg or gk_arr[g_i] < gk_min: i += 1; continue
        if pb > ps and pb > pn: s = 1
        elif ps > pb and ps > pn: s = -1
        else: i += 1; continue
        sd = float(zb_v[g_i] if s==1 else zs_v[g_i]); td = sd * rr
        en = cl[g_i]; ex = min(g_i+H_MAX, len(cl)-1); rp = (cl[ex]-en) if s==1 else (en-cl[ex]); reason="TIME"
        for j in range(g_i+1, min(g_i+H_MAX+1, len(cl))):
            fav = (hi[j]-en) if s==1 else (en-lo[j]); adv = (lo[j]-en) if s==1 else (en-hi[j])
            if adv <= -sd: rp=-sd; ex=j; reason="SL"; break
            if fav >= td:  rp=td;  ex=j; reason="TP"; break
        nets.append(rp - 0.35)
        if reason=="TP": n_tp+=1
        elif reason=="SL": n_sl+=1
        # Measure pure direction at 1:1 and close48
        end48 = min(g_i+48, len(cl)-1)
        c48 = (cl[end48]-en) if s==1 else (en-cl[end48])
        close48_hits.append(1 if c48 > 0 else 0)
        b11 = max(float(atr_u[g_i])*1.5, 10.0)
        for j in range(g_i+1, end48+1):
            fv = (hi[j]-en) if s==1 else (en-lo[j]); av = (lo[j]-en) if s==1 else (en-hi[j])
            if av <= -b11: dir_hits.append(0); break
            if fv >= b11:  dir_hits.append(1); break
        i = (ex - idx_range[0]) + 1
    arr = np.array(nets, dtype=float)
    if len(arr)==0: return dict(Tr=0,TP=0,WR=0,PnL=0,PF=0,DD=0,C48=0,D11=0)
    gw = float(arr[arr>0].sum()); gl = float(-arr[arr<=0].sum())
    eq = np.cumsum(arr); pk = np.maximum.accumulate(np.insert(eq,0,0.0))[1:]
    return dict(Tr=len(arr), TP=n_tp, WR=round(100*n_tp/len(arr),2), PnL=round(float(arr.sum()),2),
                PF=round(gw/max(gl,1e-9),2), DD=round(float(np.max(np.maximum(0.0, pk-eq))),2),
                C48=round(100*np.mean(close48_hits),2), D11=round(100*np.mean(dir_hits),2) if dir_hits else 0)

P_MC_LGB = dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.03,
                max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1,
                colsample_bytree=0.6, reg_alpha=1.5, reg_lambda=5.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)
P_MC_XGB = dict(objective="multi:softprob", num_class=3, n_estimators=180, learning_rate=0.03,
                max_depth=4, min_child_weight=25, subsample=0.8, colsample_bytree=0.6,
                reg_alpha=1.5, reg_lambda=5.0, tree_method="hist", eval_metric="mlogloss", n_jobs=-1, random_state=42)

# Cache multiclass audit & root models
c_aud = {}; c_rot = {}; c_v28 = {}
for fn, fs, fe in folds:
    tr_f = np.arange(0, fs-96); te_f = np.arange(fs, fe)
    ma = LGBMClassifier(**P_MC_LGB).fit(X97_a[tr_f], y3_a[tr_f])
    mr = LGBMClassifier(**P_MC_LGB).fit(X97_r[tr_f], y3_r[tr_f])
    mx = XGBClassifier(**P_MC_XGB).fit(X97_a[tr_f], y3_a[tr_f])
    c_aud[fn] = (te_f, ma.predict_proba(X97_a[te_f]))
    c_rot[fn] = (te_f, mr.predict_proba(X97_r[te_f]))
    c_v28[fn] = (te_f, 0.6*ma.predict_proba(X97_a[te_f]) + 0.4*mx.predict_proba(X97_a[te_f]))
    if fn=="F4":
        wu = np.arange(unseen_i, len(ba)-1)
        c_aud["Unseen"] = (wu, ma.predict_proba(X97_a[wu]))
        c_rot["Unseen"] = (wu, mr.predict_proba(X97_r[wu]))
        c_v28["Unseen"] = (wu, 0.6*ma.predict_proba(X97_a[wu]) + 0.4*mx.predict_proba(X97_a[wu]))

tr_p = np.arange(0, aug30_i-96); wp = np.arange(aug30_i, aug30_i+5000)
map_ = LGBMClassifier(**P_MC_LGB).fit(X97_a[tr_p], y3_a[tr_p])
mrp  = LGBMClassifier(**P_MC_LGB).fit(X97_r[tr_p], y3_r[tr_p])
mxp  = XGBClassifier(**P_MC_XGB).fit(X97_a[tr_p], y3_a[tr_p])
c_aud["Paper"] = (wp, map_.predict_proba(X97_a[wp]))
c_rot["Paper"] = (wp, mrp.predict_proba(X97_r[wp]))
c_v28["Paper"] = (wp, 0.6*map_.predict_proba(X97_a[wp]) + 0.4*mxp.predict_proba(X97_a[wp]))

def report_mc(name, cache_d, zb_v, zs_v, rr, mg, gk_min):
    fs_s=[]; tp_t=0; tr_t=0; pnl_t=0.0; pf_c=0; wdd=0.0; c48_l=[]; d11_l=[]
    for fn,_,_ in folds:
        r = sim_mc(*cache_d[fn], zb_v, zs_v, rr=rr, mg=mg, gk_min=gk_min)
        fs_s.append(f"{fn}:{r['TP']}/{r['Tr']}({r['WR']}%)={r['PnL']:+.0f}")
        tp_t+=r["TP"]; tr_t+=r["Tr"]; pnl_t+=r["PnL"]; c48_l.append(r["C48"]); d11_l.append(r["D11"])
        if r["PnL"]>0: pf_c+=1
        wdd = max(wdd, r["DD"])
    rp = sim_mc(*cache_d["Paper"], zb_v, zs_v, rr=rr, mg=mg, gk_min=gk_min)
    ru = sim_mc(*cache_d["Unseen"], zb_v, zs_v, rr=rr, mg=mg, gk_min=gk_min)
    print(f"\n[{name}] {' | '.join(fs_s)}", flush=True)
    print(f"  -> 20K_StrictWR={100*tp_t/max(tr_t,1):.2f}% PnL20K={pnl_t:+.2f} Pos={pf_c}/4 WorstDD={wdd:.0f} | Dir1:1~{np.mean(d11_l):.1f}% C48~{np.mean(c48_l):.1f}% || Pap5K={rp['TP']}/{rp['Tr']}({rp['WR']}%)={rp['PnL']:+.2f} PF={rp['PF']} || Unseen={ru['TP']}/{ru['Tr']}({ru['WR']}%)={ru['PnL']:+.2f}", flush=True)

print("=== HEAD-TO-HEAD BASELINE LAMA (97F) VS RENCANA REF-29 (113F) — 100% ZERO-LEAKAGE ===", flush=True)
report_mc("1. SKRIPSI-V27 (Paper 97F Audit, RR2.0, mg0.08, GK0.85)",         c_aud, zb_a, zs_a, rr=2.0, mg=0.08, gk_min=0.85)
report_mc("2. PRO-V27 SAAT INI LIVE (Root *100 Cap16, RR2.2, mg0.07, GK0)",  c_rot, zb_r, zs_r, rr=2.2, mg=0.07, gk_min=0.00)
report_mc("3. PRO-V27 PRE-MUTASI (Audit Uncapped, RR2.2, mg0.07, GK0)",    c_aud, zb_a, zs_a, rr=2.2, mg=0.07, gk_min=0.00)
report_mc("4. PRO-V28 ENSEMBLE (60LGB+40XGB Audit, RR2.0, mg0.05, GK0.70)",  c_v28, zb_a, zs_a, rr=2.0, mg=0.05, gk_min=0.70)

# REF-29 Pure LightGBM Binary 113F
P_BIN = dict(objective="binary", n_estimators=240, learning_rate=0.025, max_depth=4, num_leaves=16,
             min_child_samples=70, subsample=0.8, subsample_freq=1, colsample_bytree=0.55,
             reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)

def run_ref29(name, sl_fn, tp_fn, tb, ts, em, dyn_rr):
    yb = np.zeros(n_total, dtype=int); ys = np.zeros(n_total, dtype=int)
    for i in range(n_total - H_MAX):
        c0 = cl[i]; sb, ss = sl_fn(i); tbb, tss = tp_fn(i)
        for k in range(1, H_MAX+1):
            if lo[i+k] <= c0-sb: break
            if hi[i+k] >= c0+tbb: yb[i]=1; break
        for k in range(1, H_MAX+1):
            if hi[i+k] >= c0+ss: break
            if lo[i+k] <= c0-tss: ys[i]=1; break
    ca = {}
    for fn, fs, fe in folds:
        tr_f = np.arange(0, fs-96); te_f = np.arange(fs, fe)
        cb = LGBMClassifier(**P_BIN).fit(X113[tr_f], yb[tr_f]); cs = LGBMClassifier(**P_BIN).fit(X113[tr_f], ys[tr_f])
        ca[fn] = (te_f, cb.predict_proba(X113[te_f])[:,1], cs.predict_proba(X113[te_f])[:,1])
        if fn=="F4":
            wu = np.arange(unseen_i, len(ba)-1)
            ca["Unseen"] = (wu, cb.predict_proba(X113[wu])[:,1], cs.predict_proba(X113[wu])[:,1])
    cbp = LGBMClassifier(**P_BIN).fit(X113[tr_p], yb[tr_p]); csp = LGBMClassifier(**P_BIN).fit(X113[tr_p], ys[tr_p])
    ca["Paper"] = (wp, cbp.predict_proba(X113[wp])[:,1], csp.predict_proba(X113[wp])[:,1])

    def sim29(idx_r, pb_a, ps_a):
        nets=[]; n_tp=0; dir_hits=[]; c48_hits=[]
        i=0; n=len(idx_r); st_d=0; st_c=0; last_l=-999
        while i < n - 1:
            g_i = idx_r[i]; pb, ps = pb_a[i], ps_a[i]; diff = pb - ps
            if diff >= em and pb >= tb: s = 1
            elif -diff >= em and ps >= ts: s = -1
            else: i += 1; continue
            if s == st_d and st_c >= 2 and (i - last_l) < 6: i += 1; continue
            sb, ss = sl_fn(g_i); tbv, tsv = tp_fn(g_i)
            sd = sb if s==1 else ss; td = tbv if s==1 else tsv
            if dyn_rr:
                aligned = (s==1 and mtf_arr[g_i]>0) or (s==-1 and mtf_arr[g_i]<0)
                if vr_arr[g_i] >= 1.05 and aligned and abs(diff) >= 0.08: td = max(td, sd * 1.65)
                elif gk_arr[g_i] < 0.70 and not aligned: td = min(td, sd * 1.25)
            en = cl[g_i]; ex = min(g_i+H_MAX, len(cl)-1); rp = (cl[ex]-en) if s==1 else (en-cl[ex]); reason="TIME"
            for j in range(g_i+1, min(g_i+H_MAX+1, len(cl))):
                fav = (hi[j]-en) if s==1 else (en-lo[j]); adv = (lo[j]-en) if s==1 else (en-hi[j])
                if adv <= -sd: rp=-sd; ex=j; reason="SL"; break
                if fav >= td:  rp=td;  ex=j; reason="TP"; break
            net = rp - 0.35; nets.append(net)
            if reason=="TP": n_tp+=1
            end48 = min(g_i+48, len(cl)-1)
            c48_hits.append(1 if ((cl[end48]-en) if s==1 else (en-cl[end48])) > 0 else 0)
            b11 = max(float(atr_u[g_i])*1.5, 10.0)
            for j in range(g_i+1, end48+1):
                fv = (hi[j]-en) if s==1 else (en-lo[j]); av = (lo[j]-en) if s==1 else (en-hi[j])
                if av <= -b11: dir_hits.append(0); break
                if fv >= b11:  dir_hits.append(1); break
            if net <= 0: st_c=(st_c+1) if st_d==s else 1; st_d=s; last_l=ex-idx_r[0]
            else: st_d=0; st_c=0
            i = (ex - idx_r[0]) + 1
        arr = np.array(nets, dtype=float)
        gw = float(arr[arr>0].sum()); gl = float(-arr[arr<=0].sum())
        eq = np.cumsum(arr); pk = np.maximum.accumulate(np.insert(eq,0,0.0))[1:]
        return dict(Tr=len(arr), TP=n_tp, WR=round(100*n_tp/len(arr),2), PnL=round(float(arr.sum()),2),
                    PF=round(gw/max(gl,1e-9),2), DD=round(float(np.max(np.maximum(0.0, pk-eq))),2),
                    C48=round(100*np.mean(c48_hits),2), D11=round(100*np.mean(dir_hits),2) if dir_hits else 0)

    fs_s=[]; tp_t=0; tr_t=0; pnl_t=0.0; pf_c=0; wdd=0.0; c48_l=[]; d11_l=[]
    for fn,_,_ in folds:
        r = sim29(*ca[fn])
        fs_s.append(f"{fn}:{r['TP']}/{r['Tr']}({r['WR']}%)={r['PnL']:+.0f}")
        tp_t+=r["TP"]; tr_t+=r["Tr"]; pnl_t+=r["PnL"]; c48_l.append(r["C48"]); d11_l.append(r["D11"])
        if r["PnL"]>0: pf_c+=1
        wdd = max(wdd, r["DD"])
    rp = sim29(*ca["Paper"]); ru = sim29(*ca["Unseen"])
    print(f"\n[{name}] {' | '.join(fs_s)}", flush=True)
    print(f"  -> 20K_StrictWR={100*tp_t/max(tr_t,1):.2f}% PnL20K={pnl_t:+.2f} Pos={pf_c}/4 WorstDD={wdd:.0f} | Dir1:1~{np.mean(d11_l):.1f}% C48~{np.mean(c48_l):.1f}% || Pap5K={rp['TP']}/{rp['Tr']}({rp['WR']}%)={rp['PnL']:+.2f} PF={rp['PF']} || Unseen={ru['TP']}/{ru['Tr']}({ru['WR']}%)={ru['PnL']:+.2f}", flush=True)

sl_B1 = lambda i: (max(1.2*zb_a[i], 10.0), max(1.2*zs_a[i], 10.0))
tp_B1 = lambda i: (max(max(1.2*zb_a[i], 10.0)*1.5, atr_u[i]), max(max(1.2*zs_a[i], 10.0)*1.5, atr_u[i]))
sl_T  = lambda i: (float(np.clip(1.5*atr_u[i], 12.0, 24.0)), float(np.clip(1.5*atr_u[i], 12.0, 24.0)))
tp_T  = lambda i: (float(np.clip(1.5*atr_u[i], 12.0, 24.0)*1.35), float(np.clip(1.5*atr_u[i], 12.0, 24.0)*1.35))

run_ref29("5. REF-29 PRO-LABA (113F B1_RR1.50 eb05_DynRR_CD6)",         sl_B1, tp_B1, 0.36, 0.35, 0.05, True)
run_ref29("6. REF-29 PRO-PRESISI Balance (113F Tol12_24 eb06_DynRR_CD6)", sl_T,  tp_T,  0.37, 0.36, 0.06, True)
run_ref29("7. REF-29 PRO-PRESISI Ketat (113F Tol12_24 eb07_CD6)",         sl_T,  tp_T,  0.39, 0.37, 0.07, False)
