# -*- coding: utf-8 -*-
import os, sys, warnings, importlib.util
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier

BASE_DIR  = r"d:\SKRIPSI INFORMATIKA"
AUDIT_DIR = os.path.join(BASE_DIR, "02_AUDIT_EKSPERIMEN_REF27")

def load_mod(name, path):
    d = os.path.dirname(path)
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, d); spec.loader.exec_module(mod); sys.path.pop(0)
    return mod

eng_audit = load_mod("eng_audit", os.path.join(AUDIT_DIR, "ref25_ref26_engine.py"))
eng_root  = load_mod("eng_root",  os.path.join(BASE_DIR,  "ref25_ref26_engine.py"))

assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
mt5.symbol_select("XAUUSD", True); mt5.symbol_select("DXY", True)
import time
def fetch(sym, tf, cnt):
    for _ in range(5):
        r = mt5.copy_rates_from_pos(sym, tf, 0, cnt)
        if r is not None and len(r) > 0:
            return pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
        time.sleep(0.5)
    raise RuntimeError(f"Failed MT5 {sym} {tf}")
m_m15 = fetch("XAUUSD", mt5.TIMEFRAME_M15, 75000)
m_h1  = fetch("XAUUSD", mt5.TIMEFRAME_H1,  35000)
m_h4  = fetch("XAUUSD", mt5.TIMEFRAME_H4,  12000)
m_dm15 = fetch("DXY",   mt5.TIMEFRAME_M15, 75000)
m_dh1  = fetch("DXY",   mt5.TIMEFRAME_H1,  35000)
m_dh4  = fetch("DXY",   mt5.TIMEFRAME_H4,  12000)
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

cl = ba["close"].values.astype(float); hi = ba["high"].values.astype(float); lo = ba["low"].values.astype(float)
X97_a = ba[f97].values.astype(float); X97_r = br[f97].values.astype(float)
gk_arr = ba["GK_Vol_Ratio"].values.astype(float)
H_MAX = 48; n_total = len(ba)

aug30_i  = ba.index.get_indexer([pd.Timestamp("2026-08-30 22:30:00")], method="bfill")[0]
sep06_i  = ba.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
unseen_i = ba.index.get_indexer([pd.Timestamp("2026-11-20 11:15:00")], method="bfill")[0]
folds = [("F1", sep06_i-15000, sep06_i-10000), ("F2", sep06_i-10000, sep06_i-5000), ("F3", sep06_i-5000, sep06_i), ("F4", sep06_i, sep06_i+5000)]

def make_y3(zb_v, zs_v):
    tb = np.maximum(zb_v * 2.0, 1.0 * atr_u); ts = np.maximum(zs_v * 2.0, 1.0 * atr_u)
    y3 = np.zeros(n_total, dtype=int)
    for i in range(n_total - H_MAX):
        c0 = cl[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
        for k in range(1, H_MAX + 1):
            if lo[i+k] <= c0 - zb_v[i]: bh = -1; bk = k; break
            if hi[i+k] >= c0 + tb[i]: bh =  1; bk = k; break
        for k in range(1, H_MAX + 1):
            if hi[i+k] >= c0 + zs_v[i]: sh = -1; sk = k; break
            if lo[i+k] <= c0 - ts[i]: sh =  1; sk = k; break
        if bh == 1 and sh != 1: y3[i] = 1
        elif sh == 1 and bh != 1: y3[i] = 2
        elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2
    return y3

y3_a = make_y3(zb_a, zs_a); y3_r = make_y3(zb_r, zs_r)

P_LGBM_M = dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025,
                max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1,
                colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)

c_aud = {}; c_rot = {}
for fn, fs, fe in folds:
    tr_f = np.arange(0, fs-96); te_f = np.arange(fs, fe)
    ma = LGBMClassifier(**P_LGBM_M).fit(X97_a[tr_f], y3_a[tr_f])
    mr = LGBMClassifier(**P_LGBM_M).fit(X97_r[tr_f], y3_r[tr_f])
    c_aud[fn] = (te_f, ma.predict_proba(X97_a[te_f]))
    c_rot[fn] = (te_f, mr.predict_proba(X97_r[te_f]))
    if fn=="F4":
        wu = np.arange(unseen_i, len(ba)-1)
        c_aud["Unseen"] = (wu, ma.predict_proba(X97_a[wu]))
        c_rot["Unseen"] = (wu, mr.predict_proba(X97_r[wu]))

tr_p = np.arange(0, aug30_i-96); wp = np.arange(aug30_i, aug30_i+5000)
map_ = LGBMClassifier(**P_LGBM_M).fit(X97_a[tr_p], y3_a[tr_p])
mrp  = LGBMClassifier(**P_LGBM_M).fit(X97_r[tr_p], y3_r[tr_p])
c_aud["Paper"] = (wp, map_.predict_proba(X97_a[wp]))
c_rot["Paper"] = (wp, mrp.predict_proba(X97_r[wp]))

def sim_mc(idx_range, probs_arr, zb_v, zs_v, rr=2.0, mg=0.08, gk_min=0.85, use_max_atr=True, tp_floor_atr=True):
    nets=[]; n_tp=0; dir_hits=[]; c48_hits=[]
    i=0; n=len(idx_range)
    while i < n - 1:
        g_i = idx_range[i]; pn, pb, ps = probs_arr[i]; diff = pb - ps
        if abs(diff) < mg or gk_arr[g_i] < gk_min: i += 1; continue
        if pb > ps and pb > pn: s = 1
        elif ps > pb and ps > pn: s = -1
        else: i += 1; continue
        sd = float(zb_v[g_i] if s==1 else zs_v[g_i])
        td = max(sd * rr, float(atr_u[g_i])) if tp_floor_atr else (sd * rr)
        en = cl[g_i]; ex = min(g_i+H_MAX, len(cl)-1); rp = (cl[ex]-en) if s==1 else (en-cl[ex]); reason="TIME"
        for j in range(g_i+1, min(g_i+H_MAX+1, len(cl))):
            fav = (hi[j]-en) if s==1 else (en-lo[j]); adv = (lo[j]-en) if s==1 else (en-hi[j])
            if adv <= -sd: rp=-sd; ex=j; reason="SL"; break
            if fav >= td:  rp=td;  ex=j; reason="TP"; break
        nets.append(rp - 0.35)
        if reason=="TP": n_tp+=1
        end48 = min(g_i+48, len(cl)-1)
        c48_hits.append(1 if ((cl[end48]-en) if s==1 else (en-cl[end48])) > 0 else 0)
        b11 = max(float(atr_u[g_i])*1.5, 10.0)
        for j in range(g_i+1, end48+1):
            fv = (hi[j]-en) if s==1 else (en-lo[j]); av = (lo[j]-en) if s==1 else (en-hi[j])
            if av <= -b11: dir_hits.append(0); break
            if fv >= b11:  dir_hits.append(1); break
        i = (ex - idx_range[0]) + 1
    arr = np.array(nets, dtype=float)
    gw = float(arr[arr>0].sum()); gl = float(-arr[arr<=0].sum())
    eq = np.cumsum(arr); pk = np.maximum.accumulate(np.insert(eq,0,0.0))[1:]
    return dict(Tr=len(arr), TP=n_tp, WR=round(100*n_tp/len(arr),2), PnL=round(float(arr.sum()),2),
                PF=round(gw/max(gl,1e-9),2), DD=round(float(np.max(np.maximum(0.0, pk-eq))),2),
                C48=round(100*np.mean(c48_hits),2), D11=round(100*np.mean(dir_hits),2) if dir_hits else 0)

def rep(name, cd, zb_v, zs_v, rr, mg, gk_min, tp_fl):
    fs_s=[]; tp_t=0; tr_t=0; pnl_t=0.0; pf_c=0; wdd=0.0; c48_l=[]; d11_l=[]
    for fn,_,_ in folds:
        r = sim_mc(*cd[fn], zb_v, zs_v, rr=rr, mg=mg, gk_min=gk_min, tp_floor_atr=tp_fl)
        fs_s.append(f"{fn}:{r['TP']}/{r['Tr']}({r['WR']}%)={r['PnL']:+.0f}")
        tp_t+=r["TP"]; tr_t+=r["Tr"]; pnl_t+=r["PnL"]; c48_l.append(r["C48"]); d11_l.append(r["D11"])
        if r["PnL"]>0: pf_c+=1
        wdd = max(wdd, r["DD"])
    rp = sim_mc(*cd["Paper"], zb_v, zs_v, rr=rr, mg=mg, gk_min=gk_min, tp_floor_atr=tp_fl)
    ru = sim_mc(*cd["Unseen"], zb_v, zs_v, rr=rr, mg=mg, gk_min=gk_min, tp_floor_atr=tp_fl)
    print(f"\n[{name}] {' | '.join(fs_s)}", flush=True)
    print(f"  -> 20K_StrictWR={100*tp_t/max(tr_t,1):.2f}% PnL20K={pnl_t:+.2f} Pos={pf_c}/4 WorstDD={wdd:.0f} | Dir1:1~{np.mean(d11_l):.1f}% C48~{np.mean(c48_l):.1f}% || Pap5K={rp['TP']}/{rp['Tr']}({rp['WR']}%)={rp['PnL']:+.2f} PF={rp['PF']} || Unseen={ru['TP']}/{ru['Tr']}({ru['WR']}%)={ru['PnL']:+.2f}", flush=True)

rep("SKRIPSI-V27 CANONICAL (P_LGBM_M, Audit, RR2.0, mg0.08, GK0.85)", c_aud, zb_a, zs_a, 2.0, 0.08, 0.85, True)
rep("PRO-V27 LIVE SAAT INI (P_LGBM_M, Root *100 Cap16, RR2.2, mg0.07, GK0)", c_rot, zb_r, zs_r, 2.2, 0.07, 0.00, False)
rep("PRO-V27 PRE-MUTASI (P_LGBM_M, Audit Uncapped, RR2.2, mg0.07, GK0)", c_aud, zb_a, zs_a, 2.2, 0.07, 0.00, True)
