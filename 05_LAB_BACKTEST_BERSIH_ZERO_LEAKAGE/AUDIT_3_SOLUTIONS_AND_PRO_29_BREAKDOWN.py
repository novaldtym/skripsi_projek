# -*- coding: utf-8 -*-
"""
Zero-Leakage Evaluation:
PART 1: Test the 3 proposed solutions (Separately & Combined) on REF-29 PRO-LABA & PRO-PRESISI:
  - Baseline: REF-29 113F (no extra filters/limit/microstructure)
  - Sol 1 (Microstructure Proxy): Causal MT5 Tick-Volume Imbalance / Volume-Z / Spread-Burst (+6 features -> 119F)
    (Note: Real Orderbook DOM & Actual-vs-Forecast Macro releases are NOT in MT5 OHLCV history)
  - Sol 2 (Weak-Zone Pruning): Cut Sesi LATE (18-23 UTC) & GK < 0.75 + higher Edge
  - Sol 3 (Patient Entry Timing): Pullback Limit Entry (0.25*ATR discount, wait up to 2 bars)
  - Combo (Sol 1 + 2 + 3)
PART 2: Exact Month-by-Month, Daily, and Time-to-100-Trades Breakdown for REF-29 PRO-LABA (0.01 lot, zero leakage)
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
for s in ["XAUUSD", "DXY"]: mt5.symbol_select(s, True)
def fetch(sym, tf, cnt):
    for _ in range(5):
        r = mt5.copy_rates_from_pos(sym, tf, 0, cnt)
        if r is not None and len(r) > 0:
            return pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
        time.sleep(0.4)
    raise RuntimeError(sym)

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

b_all, f97, zb_all, zs_all, atr_all = eng_audit.extract_ref27_ref28_features(
    df_m15, df_h1=m_h1, df_h4=m_h4, df_dxy=dxy_al, df_dxy_h1=m_dh1, df_dxy_h4=m_dh4
)
mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
b = b_all.iloc[mid24_i:].copy(); zb = zb_all[mid24_i:]; zs = zs_all[mid24_i:]; atr_u = atr_all[mid24_i:]

c_s = b["close"].astype(float); h_s = b["high"].astype(float); l_s = b["low"].astype(float); o_s = b["open"].astype(float)
tv_s = b["tick_volume"].astype(float) if "tick_volume" in b.columns else pd.Series(1.0, index=b.index)
sp_s = b["spread"].astype(float) if "spread" in b.columns else pd.Series(135.0, index=b.index)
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

# Sol 1: 6 Causal Microstructure Proxies (Tick Volume Imbalance, Volume Z, Spread Shock)
tv_m48 = tv_s.rolling(48, min_periods=8).mean(); tv_s48 = tv_s.rolling(48, min_periods=8).std().clip(lower=1e-6)
sp_m48 = sp_s.rolling(48, min_periods=8).mean().clip(lower=1e-6)
clv = ((2.0 * c_s - h_s - l_s) / rng).fillna(0.0)
micro6 = {
    "MIC_TickVol_Z48":       ((tv_s - tv_m48) / tv_s48).fillna(0.0).clip(-4.0, 5.0),
    "MIC_Vol_Pressure_1b":   (clv * (tv_s / tv_m48.clip(lower=1e-6))).fillna(0.0).clip(-5.0, 5.0),
    "MIC_Vol_Pressure_4b":   (clv * (tv_s / tv_m48.clip(lower=1e-6))).rolling(4, min_periods=1).mean().fillna(0.0).clip(-4.0, 4.0),
    "MIC_Vol_Efficiency":    ((c_s - o_s).abs() / (rng * (tv_s / tv_m48.clip(lower=1e-6)).clip(lower=0.1))).fillna(0.0).clip(0.0, 5.0),
    "MIC_Spread_Ratio":      (sp_s / sp_m48).fillna(1.0).clip(0.2, 5.0),
    "MIC_Effort_NoResult":   ((tv_s / tv_m48.clip(lower=1e-6)) * (1.0 - (c_s - o_s).abs() / rng)).fillna(0.0).clip(0.0, 5.0),
}
for k, v in {**extra16, **micro6}.items():
    b[k] = np.nan_to_num(np.asarray(v, dtype=float), nan=0.0, posinf=0.0, neginf=0.0)
f113 = list(f97) + list(extra16.keys())
f119 = f113 + list(micro6.keys())

cl = b["close"].values.astype(float); hi = b["high"].values.astype(float); lo = b["low"].values.astype(float)
X113 = b[f113].values.astype(float); X119 = b[f119].values.astype(float)
gk_arr = b["GK_Vol_Ratio"].values.astype(float); vr_arr = b["VarRatio_4_16"].values.astype(float); mtf_arr = b["MTF_Trend_Align"].values.astype(float)
hr_arr = b.index.hour.values; ts_arr = b.index
H_MAX = 48; n_total = len(b)

aug30_i  = b.index.get_indexer([pd.Timestamp("2026-08-30 22:30:00")], method="bfill")[0]
sep06_i  = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
unseen_i = b.index.get_indexer([pd.Timestamp("2026-11-20 11:15:00")], method="bfill")[0]
folds = [("F1", sep06_i-15000, sep06_i-10000), ("F2", sep06_i-10000, sep06_i-5000), ("F3", sep06_i-5000, sep06_i), ("F4", sep06_i, sep06_i+5000)]

sl_B1 = lambda i: (max(1.2*zb[i], 10.0), max(1.2*zs[i], 10.0))
tp_B1 = lambda i: (max(max(1.2*zb[i], 10.0)*1.5, atr_u[i]), max(max(1.2*zs[i], 10.0)*1.5, atr_u[i]))
sl_T  = lambda i: (float(np.clip(1.5*atr_u[i], 12.0, 24.0)), float(np.clip(1.5*atr_u[i], 12.0, 24.0)))
tp_T  = lambda i: (float(np.clip(1.5*atr_u[i], 12.0, 24.0)*1.35), float(np.clip(1.5*atr_u[i], 12.0, 24.0)*1.35))

P_BIN = dict(objective="binary", n_estimators=240, learning_rate=0.025, max_depth=4, num_leaves=16,
             min_child_samples=70, subsample=0.8, subsample_freq=1, colsample_bytree=0.55,
             reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)

def prep_cache(Xuse, sl_fn, tp_fn):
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
        cb = LGBMClassifier(**P_BIN).fit(Xuse[tr_f], yb[tr_f]); cs = LGBMClassifier(**P_BIN).fit(Xuse[tr_f], ys[tr_f])
        ca[fn] = (te_f, cb.predict_proba(Xuse[te_f])[:,1], cs.predict_proba(Xuse[te_f])[:,1])
        if fn=="F4":
            wu = np.arange(unseen_i, len(b)-1)
            ca["Unseen"] = (wu, cb.predict_proba(Xuse[wu])[:,1], cs.predict_proba(Xuse[wu])[:,1])
    tr_p = np.arange(0, aug30_i-96); wp = np.arange(aug30_i, aug30_i+5000)
    cbp = LGBMClassifier(**P_BIN).fit(Xuse[tr_p], yb[tr_p]); csp = LGBMClassifier(**P_BIN).fit(Xuse[tr_p], ys[tr_p])
    ca["Paper"] = (wp, cbp.predict_proba(Xuse[wp])[:,1], csp.predict_proba(Xuse[wp])[:,1])
    return ca

def sim_trades(idx_r, pb_a, ps_a, sl_fn, tp_fn, tb, ts, em, prune=False, pull_atr=0.0):
    logs=[]; i=0; n=len(idx_r); st_d=0; st_c=0; last_l=-999
    while i < n - 1:
        g_i = idx_r[i]; pb, ps = pb_a[i], ps_a[i]; diff = pb - ps
        if diff >= em and pb >= tb: s = 1
        elif -diff >= em and ps >= ts: s = -1
        else: i += 1; continue
        if s==st_d and st_c>=2 and (i-last_l)<6: i += 1; continue
        if prune:
            if hr_arr[g_i] >= 18 or gk_arr[g_i] < 0.75: i += 1; continue
        en_i = g_i; en = cl[g_i]
        if pull_atr > 0:
            disc = pull_atr * float(atr_u[g_i])
            lp = (en - disc) if s==1 else (en + disc)
            ok = False
            for k in range(1, min(3, len(cl)-g_i)):
                if (s==1 and lo[g_i+k] <= lp) or (s==-1 and hi[g_i+k] >= lp):
                    en = lp; en_i = g_i + k; ok = True; break
            if not ok: i += 1; continue
        sb, ss = sl_fn(g_i); tbv, tsv = tp_fn(g_i); sd = sb if s==1 else ss; td = tbv if s==1 else tsv
        aligned = (s==1 and mtf_arr[g_i]>0) or (s==-1 and mtf_arr[g_i]<0)
        if vr_arr[g_i] >= 1.05 and aligned and abs(diff) >= 0.08: td = max(td, sd * 1.65)
        elif gk_arr[g_i] < 0.70 and not aligned: td = min(td, sd * 1.25)
        ex = min(en_i+H_MAX, len(cl)-1); rp = (cl[ex]-en) if s==1 else (en-cl[ex]); reason="TIME"
        for j in range(en_i+1, min(en_i+H_MAX+1, len(cl))):
            fav = (hi[j]-en) if s==1 else (en-lo[j]); adv = (lo[j]-en) if s==1 else (en-hi[j])
            if adv <= -sd: rp=-sd; ex=j; reason="SL"; break
            if fav >= td:  rp=td;  ex=j; reason="TP"; break
        net = rp - 0.35
        logs.append(dict(t=ts_arr[g_i], ex_t=ts_arr[ex], s=s, reason=reason, pnl=net))
        if net<=0: st_c=(st_c+1) if st_d==s else 1; st_d=s; last_l=ex-idx_r[0]
        else: st_d=0; st_c=0
        i = (ex - idx_r[0]) + 1
    return pd.DataFrame(logs)

def summarize(df_l):
    if len(df_l)==0: return dict(Tr=0,TP=0,WR=0,PnL=0,DD=0,PF=0)
    arr = df_l["pnl"].values; gw = float(arr[arr>0].sum()); gl = float(-arr[arr<=0].sum())
    eq = np.cumsum(arr); pk = np.maximum.accumulate(np.insert(eq,0,0.0))[1:]
    tp = int((df_l["reason"]=="TP").sum())
    return dict(Tr=len(arr), TP=tp, WR=round(100*tp/len(arr),2), PnL=round(float(arr.sum()),2),
                PF=round(gw/max(gl,1e-9),2), DD=round(float(np.max(np.maximum(0.0, pk-eq))),2))

print("=== [PART 1] EKSPERIMEN TERPISAH & GABUNGAN 3 SOLUSI PADA PRO-LABA & PRO-PRESISI ===", flush=True)
c_b1_113 = prep_cache(X113, sl_B1, tp_B1)
c_b1_119 = prep_cache(X119, sl_B1, tp_B1)
c_pr_113 = prep_cache(X113, sl_T,  tp_T)
c_pr_119 = prep_cache(X119, sl_T,  tp_T)

def run_suite(title, cache_113, cache_119, sl_fn, tp_fn, tb, ts, em):
    print(f"\n--- {title} ---", flush=True)
    configs = [
        ("0. Baseline (113F Polos)",                    cache_113, False, 0.00),
        ("1. +Sol 1 (Microstructure Vol/Spread 119F)",  cache_119, False, 0.00),
        ("2. +Sol 2 (Prune LATE>=18 & GK<0.75)",        cache_113, True,  0.00),
        ("3. +Sol 3 (Patient Pullback Limit 0.25 ATR)", cache_113, False, 0.25),
        ("4. +Gabungan (Sol 1 + Sol 2 + Sol 3)",        cache_119, True,  0.25),
    ]
    out_baseline = None
    for lbl, ca, prn, pull in configs:
        dfs = [sim_trades(*ca[fn], sl_fn, tp_fn, tb, ts, em, prune=prn, pull_atr=pull) for fn,_,_ in folds]
        df20 = pd.concat(dfs, ignore_index=True)
        rp = summarize(sim_trades(*ca["Paper"],  sl_fn, tp_fn, tb, ts, em, prune=prn, pull_atr=pull))
        ru = summarize(sim_trades(*ca["Unseen"], sl_fn, tp_fn, tb, ts, em, prune=prn, pull_atr=pull))
        pos = sum(1 for d in dfs if d["pnl"].sum()>0)
        wdd = max(summarize(d)["DD"] for d in dfs)
        s20 = summarize(df20)
        print(f"  [{lbl:43s}] 20K={s20['TP']:3d}/{s20['Tr']:4d} ({s20['WR']:5.2f}%) PnL=${s20['PnL']:+8.2f} Pos={pos}/4 DD=${wdd:5.0f} | Pap5K={rp['WR']:5.2f}% ${rp['PnL']:+6.2f} | Uns={ru['Tr']:2d}tr ${ru['PnL']:+6.2f}", flush=True)
        if lbl.startswith("0."): out_baseline = (df20, dfs, rp, ru)
    return out_baseline

df20_laba, dfs_laba, rp_laba, ru_laba = run_suite("PRO-LABA (B1_RR1.50 eb05_DynRR_CD6)", c_b1_113, c_b1_119, sl_B1, tp_B1, 0.36, 0.35, 0.05)
df20_pres, _,        _,       _       = run_suite("PRO-PRESISI Balance (Tol12_24 eb06_DynRR_CD6)", c_pr_113, c_pr_119, sl_T, tp_T, 0.37, 0.36, 0.06)

print("\n=== [PART 2] BEDAH BULANAN, HARIAN, & WAKTU 100 TRADE PERTAMA: REF-29 PRO-LABA (0.01 LOT) ===", flush=True)
df20_laba["ym"] = df20_laba["t"].dt.to_period("M").astype(str)
for ym, g in df20_laba.groupby("ym"):
    s = summarize(g)
    wins = int((g["pnl"]>0).sum()); losses = int((g["pnl"]<=0).sum())
    print(f"  {ym} | Tr={s['Tr']:3d} ({wins:2d}W/{losses:2d}L) | StrictWR={s['WR']:5.2f}% | NetWR={100*wins/s['Tr']:5.2f}% | PnL=${s['PnL']:+7.2f} | DD=${s['DD']:5.2f} | PF={s['PF']:4.2f}", flush=True)

total_days = (df20_laba["t"].max() - df20_laba["t"].min()).days
trading_days = df20_laba["t"].dt.date.nunique()
print(f"\n  Rentang 20K OOS : {df20_laba['t'].min()} s/d {df20_laba['t'].max()} ({total_days} hari kalender, {trading_days} hari aktif trade)")
print(f"  Total 20K OOS   : {len(df20_laba)} trade | PnL=${df20_laba['pnl'].sum():+.2f} | Avg PnL/bln(10m)=${df20_laba['pnl'].sum()/10.0:+.2f}")
print(f"  Rata-rata Harian: {len(df20_laba)/220.0:.2f} trade/hari bursa | PnL/hari bursa=${df20_laba['pnl'].sum()/220.0:+.2f}")
t100_days = (df20_laba.iloc[99]["ex_t"] - df20_laba.iloc[0]["t"]).days
print(f"  100 Trade Pertama (dari Jan 2026): selesai tgl {df20_laba.iloc[99]['ex_t']} ({t100_days} hari kalender, PnL 100tr=${df20_laba.iloc[:100]['pnl'].sum():+.2f})")
df_f4 = dfs_laba[3]
if len(df_f4) >= 100:
    f4_100 = (df_f4.iloc[99]["ex_t"] - df_f4.iloc[0]["t"]).days
    print(f"  100 Trade di Fold 4 (Sep-Nov)   : selesai dlm {f4_100} hari kalender (PnL 100tr=${df_f4.iloc[:100]['pnl'].sum():+.2f})")
