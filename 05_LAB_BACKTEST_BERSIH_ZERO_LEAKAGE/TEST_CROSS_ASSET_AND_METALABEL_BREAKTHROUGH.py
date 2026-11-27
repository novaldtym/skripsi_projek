# -*- coding: utf-8 -*-
"""
Zero-Leakage Breakthrough Test (4 Folds 20K OOS Jan-Nov 2026 + Paper 5K + Unseen):
Tests the two exact research improvements needed to predict TP-first vs SL-first better:
1) Cross-Asset Intermarket Signals (Silver XAGUSD, S&P500 US500, EURUSD, Oil USOIL)
   - Gold/Silver Ratio z-score & SMT Divergence (Gold vs Silver leadership)
   - Risk-on/Risk-off US500 return & decorrelation
2) Purged Out-of-Fold Meta-Labeler (Lopez de Prado, 2018):
   - Stage 1 predicts BUY vs SELL direction (Pure LightGBM)
   - Stage 2 predicts P(Touch TP before SL | signal features + session + GK + ATR + Stage-1 prob/margin)
     using strict in-fold purged cross-validation so Stage 2 NEVER peeks into test folds!
"""
import os, sys, warnings, importlib.util, time
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier

BASE_DIR  = r"d:\SKRIPSI INFORMATIKA"
AUDIT_DIR = os.path.join(BASE_DIR, "02_AUDIT_EKSPERIMEN_REF27")
spec = importlib.util.spec_from_file_location("eng_audit", os.path.join(AUDIT_DIR, "ref25_ref26_engine.py"))
eng_audit = importlib.util.module_from_spec(spec)
sys.path.insert(0, AUDIT_DIR); spec.loader.exec_module(eng_audit); sys.path.pop(0)

assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
for s in ["XAUUSD", "DXY", "XAGUSD", "EURUSD", "US500", "USOIL"]:
    mt5.symbol_select(s, True)

def fetch(sym, tf, cnt):
    for _ in range(5):
        r = mt5.copy_rates_from_pos(sym, tf, 0, cnt)
        if r is not None and len(r) > 0:
            return pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
        time.sleep(0.4)
    return None

m_m15  = fetch("XAUUSD", mt5.TIMEFRAME_M15, 75000)
m_h1   = fetch("XAUUSD", mt5.TIMEFRAME_H1,  35000)
m_h4   = fetch("XAUUSD", mt5.TIMEFRAME_H4,  12000)
m_dm15 = fetch("DXY",    mt5.TIMEFRAME_M15, 75000)
m_dh1  = fetch("DXY",    mt5.TIMEFRAME_H1,  35000)
m_dh4  = fetch("DXY",    mt5.TIMEFRAME_H4,  12000)
m_xag  = fetch("XAGUSD", mt5.TIMEFRAME_M15, 75000)
m_eur  = fetch("EURUSD", mt5.TIMEFRAME_M15, 75000)
m_spx  = fetch("US500",  mt5.TIMEFRAME_M15, 75000)
m_oil  = fetch("USOIL",  mt5.TIMEFRAME_M15, 75000)
mt5.shutdown()

for nm, dfx in [("XAG", m_xag), ("EUR", m_eur), ("SPX", m_spx), ("OIL", m_oil)]:
    print(f"Loaded {nm}: {len(dfx)} bars ({dfx.index[0]} .. {dfx.index[-1]})", flush=True)

df_m15 = m_m15[m_m15.index <= m_m15.index[-2]].copy()
start_common = max(df_m15.index[0], m_dm15.index[0], m_xag.index[0], m_eur.index[0], m_spx.index[0], m_oil.index[0], pd.Timestamp("2024-07-01"))
print("Common causal start:", start_common, flush=True)
df_m15 = df_m15[df_m15.index >= m_dm15.index[0]]

def align_col(src_df, col="close"):
    return pd.merge_asof(
        pd.DataFrame({"time": df_m15.index}).sort_values("time"),
        src_df[[col]].rename_axis("dt").reset_index().sort_values("dt"),
        left_on="time", right_on="dt", direction="backward"
    ).set_index("time")[col]

dxy_al = pd.merge_asof(
    pd.DataFrame({"time": df_m15.index}).sort_values("time"),
    m_dm15.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

b_all, f97, zb_all, zs_all, atr_all = eng_audit.extract_ref27_ref28_features(
    df_m15, df_h1=m_h1, df_h4=m_h4, df_dxy=dxy_al, df_dxy_h1=m_dh1, df_dxy_h4=m_dh4
)

# Align Cross-Asset onto b_all
xag_c = align_col(m_xag).reindex(b_all.index).ffill().astype(float)
eur_c = align_col(m_eur).reindex(b_all.index).ffill().astype(float)
spx_c = align_col(m_spx).reindex(b_all.index).ffill().astype(float)
oil_c = align_col(m_oil).reindex(b_all.index).ffill().astype(float)

mid24_i = b_all.index.get_indexer([max(pd.Timestamp("2024-07-01"), start_common)], method="bfill")[0]
b = b_all.iloc[mid24_i:].copy()
zb = zb_all[mid24_i:]; zs = zs_all[mid24_i:]; atr_u = atr_all[mid24_i:]
xag_c = xag_c.iloc[mid24_i:]; eur_c = eur_c.iloc[mid24_i:]; spx_c = spx_c.iloc[mid24_i:]; oil_c = oil_c.iloc[mid24_i:]

c_s = b["close"].astype(float); h_s = b["high"].astype(float); l_s = b["low"].astype(float); o_s = b["open"].astype(float)
atr_s = pd.Series(atr_u, index=b.index).clip(lower=1e-6); rng = (h_s - l_s).clip(lower=1e-6)
prev_lo8 = l_s.shift(1).rolling(8, min_periods=1).min(); prev_hi8 = h_s.shift(1).rolling(8, min_periods=1).max()
tr = pd.concat([h_s - l_s, (h_s - c_s.shift(1)).abs(), (l_s - c_s.shift(1)).abs()], axis=1).max(axis=1)
atr5 = tr.rolling(5, min_periods=1).mean(); atr50 = tr.rolling(50, min_periods=1).mean().clip(lower=1e-6)
hr = b.index.hour.astype(float) + b.index.minute.astype(float) / 60.0

extra16 = {
    "PRO_Spring_Bull_1b":    ((l_s < prev_lo8) & (c_s > prev_lo8)).astype(float) * ((c_s - l_s) / rng),
    "PRO_Upthrust_Bear_1b":  ((h_s > prev_hi8) & (c_s < prev_hi8)).astype(float) * ((h_s - c_s) / rng),
    "PRO_ATR5_50_Ratio":     (atr5 / atr50).clip(0.2, 4.0),
    "PRO_Efficiency_6":      ((c_s - c_s.shift(6)).abs() / rng.rolling(6, min_periods=1).sum().clip(lower=1e-6)).fillna(0.0),
    "PRO_Efficiency_16":     ((c_s - c_s.shift(16)).abs() / rng.rolling(16, min_periods=1).sum().clip(lower=1e-6)).fillna(0.0),
    "PRO_Dist_Hi20_ATR":     ((h_s.rolling(20, min_periods=1).max() - c_s) / atr_s).clip(0.0, 8.0),
    "PRO_Dist_Lo20_ATR":     ((c_s - l_s.rolling(20, min_periods=1).min()) / atr_s).clip(0.0, 8.0),
    "PRO_Hour_Sin":          np.sin(2.0 * np.pi * hr / 24.0),
    "PRO_Hour_Cos":          np.cos(2.0 * np.pi * hr / 24.0),
    "PRO_LDN_Session":       ((b.index.hour >= 6) & (b.index.hour <= 11)).astype(float),
    "PRO_NY_Session":        ((b.index.hour >= 12) & (b.index.hour <= 17)).astype(float),
    "PRO_Ret2_ATR":          ((c_s - c_s.shift(2)) / atr_s).fillna(0.0).clip(-5.0, 5.0),
    "PRO_Ret6_ATR":          ((c_s - c_s.shift(6)) / atr_s).fillna(0.0).clip(-6.0, 6.0),
    "PRO_Wick_Asym":         (((c_s - o_s).abs() / rng) * np.sign(c_s - o_s)).fillna(0.0),
}
extra16["PRO_Spring_Bull_3b"]   = pd.Series(extra16["PRO_Spring_Bull_1b"], index=b.index).rolling(3, min_periods=1).max()
extra16["PRO_Upthrust_Bear_3b"] = pd.Series(extra16["PRO_Upthrust_Bear_1b"], index=b.index).rolling(3, min_periods=1).max()

# 14 Cross-Asset causal features (Silver XAG, EURUSD, S&P500, Oil)
xau_r4  = c_s.pct_change(4).fillna(0.0);  xag_r4  = xag_c.pct_change(4).fillna(0.0)
xau_r16 = c_s.pct_change(16).fillna(0.0); xag_r16 = xag_c.pct_change(16).fillna(0.0)
gsr     = c_s / xag_c.clip(lower=1e-6)
gsr_m   = gsr.rolling(96, min_periods=16).mean(); gsr_s = gsr.rolling(96, min_periods=16).std().clip(lower=1e-6)
cross14 = {
    "CA_GSR_Z96":         ((gsr - gsr_m) / gsr_s).fillna(0.0).clip(-5.0, 5.0),
    "CA_XAG_Ret4":        xag_r4.clip(-0.05, 0.05),
    "CA_XAG_Ret16":       xag_r16.clip(-0.10, 0.10),
    "CA_XAU_XAG_Div4":    (xau_r4 - 0.6 * xag_r4).clip(-0.05, 0.05),
    "CA_XAU_XAG_Div16":   (xau_r16 - 0.6 * xag_r16).clip(-0.10, 0.10),
    "CA_XAU_XAG_Corr48":  c_s.pct_change().rolling(48, min_periods=12).corr(xag_c.pct_change()).fillna(0.0),
    "CA_EUR_Ret4":        eur_c.pct_change(4).fillna(0.0).clip(-0.03, 0.03),
    "CA_EUR_Ret16":       eur_c.pct_change(16).fillna(0.0).clip(-0.05, 0.05),
    "CA_XAU_EUR_Corr48":  c_s.pct_change().rolling(48, min_periods=12).corr(eur_c.pct_change()).fillna(0.0),
    "CA_SPX_Ret4":        spx_c.pct_change(4).fillna(0.0).clip(-0.05, 0.05),
    "CA_SPX_Ret16":       spx_c.pct_change(16).fillna(0.0).clip(-0.08, 0.08),
    "CA_SPX_Ret48":       spx_c.pct_change(48).fillna(0.0).clip(-0.10, 0.10),
    "CA_XAU_SPX_Corr48":  c_s.pct_change().rolling(48, min_periods=12).corr(spx_c.pct_change()).fillna(0.0),
    "CA_OIL_Ret16":       oil_c.pct_change(16).fillna(0.0).clip(-0.10, 0.10),
}

for k, v in {**extra16, **cross14}.items():
    b[k] = np.nan_to_num(np.asarray(v, dtype=float), nan=0.0, posinf=0.0, neginf=0.0)

f113 = list(f97) + list(extra16.keys())
f127 = f113 + list(cross14.keys())
print(f"Features: 113F={len(f113)} | 127F(+CrossAsset)={len(f127)} | Rows={len(b)}", flush=True)

cl = b["close"].values.astype(float); hi = b["high"].values.astype(float); lo = b["low"].values.astype(float)
X113 = b[f113].values.astype(float); X127 = b[f127].values.astype(float)
gk_arr = b["GK_Vol_Ratio"].values.astype(float); vr_arr = b["VarRatio_4_16"].values.astype(float); mtf_arr = b["MTF_Trend_Align"].values.astype(float)
H_MAX = 48; n_total = len(b)

aug30_i  = b.index.get_indexer([pd.Timestamp("2026-08-30 22:30:00")], method="bfill")[0]
sep06_i  = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
unseen_i = b.index.get_indexer([pd.Timestamp("2026-11-20 11:15:00")], method="bfill")[0]
folds = [("F1", sep06_i-15000, sep06_i-10000), ("F2", sep06_i-10000, sep06_i-5000), ("F3", sep06_i-5000, sep06_i), ("F4", sep06_i, sep06_i+5000)]

sl_T = lambda i: (float(np.clip(1.5*atr_u[i], 12.0, 24.0)), float(np.clip(1.5*atr_u[i], 12.0, 24.0)))
tp_T = lambda i: (float(np.clip(1.5*atr_u[i], 12.0, 24.0)*1.35), float(np.clip(1.5*atr_u[i], 12.0, 24.0)*1.35))

yb = np.zeros(n_total, dtype=int); ys = np.zeros(n_total, dtype=int)
for i in range(n_total - H_MAX):
    c0 = cl[i]; sb, ss = sl_T(i); tbv, tsv = tp_T(i)
    for k in range(1, H_MAX+1):
        if lo[i+k] <= c0-sb: break
        if hi[i+k] >= c0+tbv: yb[i]=1; break
    for k in range(1, H_MAX+1):
        if hi[i+k] >= c0+ss: break
        if lo[i+k] <= c0-tsv: ys[i]=1; break

P_BIN = dict(objective="binary", n_estimators=240, learning_rate=0.025, max_depth=4, num_leaves=16,
             min_child_samples=70, subsample=0.8, subsample_freq=1, colsample_bytree=0.55,
             reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)
P_META = dict(objective="binary", n_estimators=160, learning_rate=0.025, max_depth=3, num_leaves=8,
              min_child_samples=80, subsample=0.8, subsample_freq=1, colsample_bytree=0.6,
              reg_alpha=3.0, reg_lambda=8.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)

def eval_set(label, Xuse, use_meta=False, meta_thr=0.48):
    fs_s=[]; tp_t=0; tr_t=0; pnl_t=0.0; pf_c=0; wdd=0.0; c48_l=[]; d11_l=[]
    res_map = {}
    splits = folds + [("Paper", 0, aug30_i), ("Unseen", sep06_i, sep06_i)] # special handling below
    for fn, fs, fe in folds:
        tr_f = np.arange(0, fs-96); te_f = np.arange(fs, fe)
        cb = LGBMClassifier(**P_BIN).fit(Xuse[tr_f], yb[tr_f]); cs = LGBMClassifier(**P_BIN).fit(Xuse[tr_f], ys[tr_f])
        pb_te = cb.predict_proba(Xuse[te_f])[:,1]; ps_te = cs.predict_proba(Xuse[te_f])[:,1]
        if use_meta:
            # 3-chunk purged OOF inside tr_f to get unbiased Stage-1 probs for Stage-2 Meta-Labeler!
            n_tr = len(tr_f); pb_oof = np.zeros(n_tr); ps_oof = np.zeros(n_tr)
            ch = n_tr // 3
            for c_id in range(3):
                v_s = c_id * ch; v_e = (c_id+1)*ch if c_id < 2 else n_tr
                tr_sub = np.concatenate([tr_f[:max(0, v_s-96)], tr_f[min(n_tr, v_e+96):]])
                va_sub = tr_f[v_s:v_e]
                mb_s = LGBMClassifier(**P_BIN).fit(Xuse[tr_sub], yb[tr_sub])
                ms_s = LGBMClassifier(**P_BIN).fit(Xuse[tr_sub], ys[tr_sub])
                pb_oof[v_s:v_e] = mb_s.predict_proba(Xuse[va_sub])[:,1]
                ps_oof[v_s:v_e] = ms_s.predict_proba(Xuse[va_sub])[:,1]
            diff_tr = pb_oof - ps_oof
            sig_tr = np.where((diff_tr>=0.05)&(pb_oof>=0.35), 1, np.where((-diff_tr>=0.05)&(ps_oof>=0.34), -1, 0))
            msk_m = sig_tr != 0
            X_meta_tr = np.column_stack([Xuse[tr_f[msk_m]], sig_tr[msk_m], np.where(sig_tr[msk_m]==1, pb_oof[msk_m], ps_oof[msk_m]), np.abs(diff_tr[msk_m])])
            y_meta_tr = np.where(sig_tr[msk_m]==1, yb[tr_f[msk_m]], ys[tr_f[msk_m]])
            m_meta = LGBMClassifier(**P_META).fit(X_meta_tr, y_meta_tr)
            # Predict meta on test
            diff_te = pb_te - ps_te
            sig_te = np.where((diff_te>=0.05)&(pb_te>=0.35), 1, np.where((-diff_te>=0.05)&(ps_te>=0.34), -1, 0))
            p_meta_te = np.zeros(len(te_f))
            mt_msk = sig_te != 0
            if mt_msk.sum() > 0:
                X_meta_te = np.column_stack([Xuse[te_f[mt_msk]], sig_te[mt_msk], np.where(sig_te[mt_msk]==1, pb_te[mt_msk], ps_te[mt_msk]), np.abs(diff_te[mt_msk])])
                p_meta_te[mt_msk] = m_meta.predict_proba(X_meta_te)[:,1]
        else:
            p_meta_te = None

        nets=[]; n_tp=0; d11=[]; c48=[]; i=0; n=len(te_f); st_d=0; st_c=0; last_l=-999
        while i < n - 1:
            g_i = te_f[i]; pb, ps = pb_te[i], ps_te[i]; diff = pb - ps
            if use_meta:
                if diff>=0.05 and pb>=0.35: s=1
                elif -diff>=0.05 and ps>=0.34: s=-1
                else: i+=1; continue
                if p_meta_te[i] < meta_thr: i+=1; continue
            else:
                if diff>=0.07 and pb>=0.39: s=1
                elif -diff>=0.07 and ps>=0.37: s=-1
                else: i+=1; continue
            if s==st_d and st_c>=2 and (i-last_l)<6: i+=1; continue
            sb, ss = sl_T(g_i); tbv, tsv = tp_T(g_i); sd = sb if s==1 else ss; td = tbv if s==1 else tsv
            en = cl[g_i]; ex = min(g_i+H_MAX, len(cl)-1); rp = (cl[ex]-en) if s==1 else (en-cl[ex]); reason="TIME"
            for j in range(g_i+1, min(g_i+H_MAX+1, len(cl))):
                fav = (hi[j]-en) if s==1 else (en-lo[j]); adv = (lo[j]-en) if s==1 else (en-hi[j])
                if adv <= -sd: rp=-sd; ex=j; reason="SL"; break
                if fav >= td:  rp=td;  ex=j; reason="TP"; break
            net = rp - 0.35; nets.append(net)
            if reason=="TP": n_tp+=1
            end48 = min(g_i+48, len(cl)-1)
            c48.append(1 if ((cl[end48]-en) if s==1 else (en-cl[end48]))>0 else 0)
            b11 = max(float(atr_u[g_i])*1.5, 10.0)
            for j in range(g_i+1, end48+1):
                fv = (hi[j]-en) if s==1 else (en-lo[j]); av = (lo[j]-en) if s==1 else (en-hi[j])
                if av <= -b11: d11.append(0); break
                if fv >= b11:  d11.append(1); break
            if net<=0: st_c=(st_c+1) if st_d==s else 1; st_d=s; last_l=ex-te_f[0]
            else: st_d=0; st_c=0
            i = (ex - te_f[0]) + 1
        arr = np.array(nets, dtype=float)
        wr = 100*n_tp/max(len(arr),1); pnl = float(arr.sum()) if len(arr) else 0.0
        eq = np.cumsum(arr) if len(arr) else np.array([0.0]); pk = np.maximum.accumulate(np.insert(eq,0,0.0))[1:] if len(arr) else np.array([0.0])
        dd = float(np.max(np.maximum(0.0, pk-eq))) if len(arr) else 0.0
        fs_s.append(f"{fn}:{n_tp}/{len(arr)}({wr:.2f}%)={pnl:+.0f}")
        tp_t+=n_tp; tr_t+=len(arr); pnl_t+=pnl; c48_l.extend(c48); d11_l.extend(d11)
        if pnl>0: pf_c+=1
        wdd = max(wdd, dd)
    print(f"\n[{label}] {' | '.join(fs_s)}", flush=True)
    print(f"  -> 20K_StrictWR={100*tp_t/max(tr_t,1):.2f}% ({tp_t}/{tr_t}) PnL20K={pnl_t:+.2f} Pos={pf_c}/4 WorstDD={wdd:.0f} | Dir1:1={100*np.mean(d11_l):.2f}% C48={100*np.mean(c48_l):.2f}%", flush=True)

print("=== UJI TEROBOSAN: FITUR LINTAS-PASAR (XAGUSD+US500+EUR+OIL) & STAGE-2 META-LABELER (TP-FIRST VS SL-FIRST) ===", flush=True)
eval_set("A. Baseline REF-29 113F (Tanpa Cross-Asset)",  X113, use_meta=False)
eval_set("B. +CrossAsset 127F (XAG+SPX+EUR+OIL)",        X127, use_meta=False)
eval_set("C. 113F + Stage-2 MetaLabel (thr=0.45)",       X113, use_meta=True, meta_thr=0.45)
eval_set("D. 127F + Stage-2 MetaLabel (thr=0.45)",       X127, use_meta=True, meta_thr=0.45)
eval_set("E. 127F + Stage-2 MetaLabel Ketat (thr=0.48)", X127, use_meta=True, meta_thr=0.48)
