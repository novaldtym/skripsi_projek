# -*- coding: utf-8 -*-
"""
Scientific Root-Cause Diagnosis (Zero-Leakage, 20K OOS Jan-Nov 2026):
1. Loss Anatomy on REF-29 (PRO-LABA & PRO-PRESISI):
   - % Pure Wrong Direction (hit SL & never hit TP / Close48 wrong)
   - % Swept SL First then hit TP inside 48h ("timing/SL problem")
   - % Time Expired
   - Accuracy by Confidence Decile, Session, MTF Alignment, and GK Volatility
2. Random Coin-Flip PnL vs REF-29 PnL (does +3.5-5.5% directional edge matter?)
3. Available Intermarket Symbols in MT5 (XAGUSD, EURUSD, USDJPY, US500, etc.)
4. Timeframe Noise Test: Does predicting on H1 (1-Hour candles) break the M15 directional ceiling (>55-60%)?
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
for sym in ["XAUUSD", "DXY", "XAGUSD", "EURUSD", "USDJPY", "US500", "USOIL", "BTCUSD"]:
    info = mt5.symbol_info(sym)
    r = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 50000) if info else None
    print(f"MT5 Symbol {sym:7s}: exists={info is not None} | 50k_M15={(len(r), str(pd.to_datetime(r[0]['time'], unit='s'))) if r is not None and len(r)>0 else None}", flush=True)

mt5.symbol_select("XAUUSD", True); mt5.symbol_select("DXY", True)
def fetch(sym, tf, cnt):
    for _ in range(5):
        r = mt5.copy_rates_from_pos(sym, tf, 0, cnt)
        if r is not None and len(r) > 0:
            return pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
        time.sleep(0.5)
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
ba = b_all.iloc[mid24_i:].copy(); zb = zb_all[mid24_i:]; zs = zs_all[mid24_i:]; atr_u = atr_all[mid24_i:]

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
X113 = ba[f113].values.astype(float)
gk_arr = ba["GK_Vol_Ratio"].values.astype(float); mtf_arr = ba["MTF_Trend_Align"].values.astype(float)
hours_arr = ba.index.hour.values
H_MAX = 48; n_total = len(ba)

sep06_i = ba.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
folds = [("F1", sep06_i-15000, sep06_i-10000), ("F2", sep06_i-10000, sep06_i-5000), ("F3", sep06_i-5000, sep06_i), ("F4", sep06_i, sep06_i+5000)]

P_BIN = dict(objective="binary", n_estimators=240, learning_rate=0.025, max_depth=4, num_leaves=16,
             min_child_samples=70, subsample=0.8, subsample_freq=1, colsample_bytree=0.55,
             reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)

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

# Train and run anatomy on Tol12_24_RR1.35 [eb07_CD6] AND Random Coin-Flip with IDENTICAL Tol12_24 SL/TP!
records = []; rand_pnls = []
rng_np = np.random.default_rng(42)
for fn, fs, fe in folds:
    tr_f = np.arange(0, fs-96); te_f = np.arange(fs, fe)
    cb = LGBMClassifier(**P_BIN).fit(X113[tr_f], yb[tr_f]); cs = LGBMClassifier(**P_BIN).fit(X113[tr_f], ys[tr_f])
    pb_a = cb.predict_proba(X113[te_f])[:,1]; ps_a = cs.predict_proba(X113[te_f])[:,1]

    # Model trades
    i=0; n=len(te_f); st_d=0; st_c=0; last_l=-999
    while i < n - 1:
        g_i = te_f[i]; pb, ps = pb_a[i], ps_a[i]; diff = pb - ps
        if diff >= 0.07 and pb >= 0.39: s = 1; p_win = pb
        elif -diff >= 0.07 and ps >= 0.37: s = -1; p_win = ps
        else: i += 1; continue
        if s == st_d and st_c >= 2 and (i - last_l) < 6: i += 1; continue
        sb, ss = sl_T(g_i); tbv, tsv = tp_T(g_i); sd = sb if s==1 else ss; td = tbv if s==1 else tsv
        en = cl[g_i]; ex = min(g_i+H_MAX, len(cl)-1); rp = (cl[ex]-en) if s==1 else (en-cl[ex]); reason="TIME"
        for j in range(g_i+1, min(g_i+H_MAX+1, len(cl))):
            fav = (hi[j]-en) if s==1 else (en-lo[j]); adv = (lo[j]-en) if s==1 else (en-hi[j])
            if adv <= -sd: rp=-sd; ex=j; reason="SL"; break
            if fav >= td:  rp=td;  ex=j; reason="TP"; break
        end48 = min(g_i+48, len(cl)-1)
        favs = (hi[g_i+1:end48+1]-en) if s==1 else (en-lo[g_i+1:end48+1])
        mfe48 = float(np.max(favs)) if len(favs) else 0.0
        c48_ok = (((cl[end48]-en) if s==1 else (en-cl[end48])) > 0)
        aligned = ((s==1 and mtf_arr[g_i]>0) or (s==-1 and mtf_arr[g_i]<0))
        hr_i = hours_arr[g_i]
        sess = "ASIA" if hr_i < 6 else ("LDN" if hr_i < 12 else ("NY" if hr_i < 18 else "LATE"))
        records.append(dict(fold=fn, s=s, reason=reason, pnl=rp-0.35, mfe_ge_tp=(mfe48>=td), c48_ok=c48_ok,
                            aligned=aligned, gk=gk_arr[g_i], sess=sess, edge=abs(diff), p_win=p_win))
        if rp-0.35 <= 0: st_c=(st_c+1) if st_d==s else 1; st_d=s; last_l=ex-te_f[0]
        else: st_d=0; st_c=0
        i = (ex - te_f[0]) + 1

    # Random Coin-Flip with IDENTICAL Tol12_24 barriers and cooldown cadence (every ~15 bars)
    i = 0
    while i < n - 1:
        g_i = te_f[i]
        if rng_np.random() < 0.08:
            s = int(rng_np.choice([-1, 1]))
            sb, ss = sl_T(g_i); tbv, tsv = tp_T(g_i); sd = sb if s==1 else ss; td = tbv if s==1 else tsv
            en = cl[g_i]; ex = min(g_i+H_MAX, len(cl)-1); rp = (cl[ex]-en) if s==1 else (en-cl[ex]); reason="TIME"
            for j in range(g_i+1, min(g_i+H_MAX+1, len(cl))):
                fav = (hi[j]-en) if s==1 else (en-lo[j]); adv = (lo[j]-en) if s==1 else (en-hi[j])
                if adv <= -sd: rp=-sd; ex=j; reason="SL"; break
                if fav >= td:  rp=td;  ex=j; reason="TP"; break
            rand_pnls.append((rp-0.35, reason=="TP"))
            i = (ex - te_f[0]) + 1
        else:
            i += 1

df_rec = pd.DataFrame(records)
print(f"\n=== [1] KOIN FLIP VS REF-29 PRO-PRESISI (Tol12_24 RR1.35, IDENTIK SL/TP, 20K OOS) ===")
rp_arr = np.array([x[0] for x in rand_pnls]); rw_arr = np.array([x[1] for x in rand_pnls])
print(f"  Random Coin-Flip (50/50) | N={len(rp_arr)} | StrictWR={100*rw_arr.mean():.2f}% | PnL20K=${rp_arr.sum():+.2f}")
print(f"  REF-29 PRO-PRESISI Ketat | N={len(df_rec)} | StrictWR={100*(df_rec['reason']=='TP').mean():.2f}% | PnL20K=${df_rec['pnl'].sum():+.2f}")

sl_df = df_rec[df_rec["reason"]=="SL"]; tm_df = df_rec[df_rec["reason"]=="TIME"]; tp_df = df_rec[df_rec["reason"]=="TP"]
print(f"\n=== [2] ANATOMI KEGAGALAN PADA {len(df_rec)} TRADE (TP={len(tp_df)}, SL={len(sl_df)}, TIME={len(tm_df)}) ===")
print(f"  - SL tapi MFE sempat >= TP (Kena SL dulu lalu balik TP!): {int(sl_df['mfe_ge_tp'].sum())}/{len(sl_df)} ({100*sl_df['mfe_ge_tp'].mean():.2f}%)")
print(f"  - SL dan Close48 juga SALAH (Murni salah arah!)        : {int((~sl_df['c48_ok']).sum())}/{len(sl_df)} ({100*(~sl_df['c48_ok']).mean():.2f}%)")
print(f"  - SL tapi Close48 masih benar (Arah benar, timing/SL)   : {int(sl_df['c48_ok'].sum())}/{len(sl_df)} ({100*sl_df['c48_ok'].mean():.2f}%)")

print("\n=== [3] AKURASI & PNL PER KONDISI (MTF Alignment, Sesi, Volatilitas GK, Edge Keyakinan) ===")
for lbl, msk in [
    ("Aligned H1/H4 (MTF Searah)", df_rec["aligned"]),
    ("Counter H1/H4 (Lawan Arus)", ~df_rec["aligned"]),
    ("Sesi ASIA (00-05 UTC)",      df_rec["sess"]=="ASIA"),
    ("Sesi LONDON (06-11 UTC)",    df_rec["sess"]=="LDN"),
    ("Sesi NY (12-17 UTC)",        df_rec["sess"]=="NY"),
    ("Sesi LATE (18-23 UTC)",      df_rec["sess"]=="LATE"),
    ("Vol Rendah (GK < 0.75)",     df_rec["gk"] < 0.75),
    ("Vol Sehat (GK 0.75-1.30)",   (df_rec["gk"]>=0.75) & (df_rec["gk"]<=1.30)),
    ("Vol Tinggi (GK > 1.30)",     df_rec["gk"] > 1.30),
    ("Edge Sedang (0.07-0.10)",    df_rec["edge"] < 0.10),
    ("Edge Tinggi (>= 0.12)",      df_rec["edge"] >= 0.12),
    ("Top Setup: Aligned + GK>=0.75 + Edge>=0.10", df_rec["aligned"] & (df_rec["gk"]>=0.75) & (df_rec["edge"]>=0.10)),
]:
    sub = df_rec[msk]
    if len(sub)==0: continue
    print(f"  {lbl:42s} | N={len(sub):4d} | StrictWR={100*(sub['reason']=='TP').mean():5.2f}% | C48={100*sub['c48_ok'].mean():5.2f}% | PnL=${sub['pnl'].sum():+7.2f}")

# 4. Higher-Timeframe Noise Test: Predict H1 (1-hour) XAUUSD direction!
print("\n=== [4] UJI TIMEFRAME H1 (1 JAM) VS M15: APAKAH NOISE TURUN DI H1? ===")
h1 = m_h1[m_h1.index >= pd.Timestamp("2024-07-01")].copy()
dh1 = m_dh1.reindex(h1.index, method="ffill").fillna(method="bfill")
c1 = h1["close"].astype(float); hi1 = h1["high"].astype(float); lo1 = h1["low"].astype(float)
tr1 = pd.concat([hi1-lo1, (hi1-c1.shift(1)).abs(), (lo1-c1.shift(1)).abs()], axis=1).max(axis=1)
atr1 = tr1.rolling(14, min_periods=1).mean().clip(lower=1e-6)
dc1 = dh1["close"].astype(float)
fh1 = pd.DataFrame(index=h1.index)
for k in [1, 2, 4, 8, 12, 24]:
    fh1[f"ret_{k}"] = (c1 - c1.shift(k)) / atr1
    fh1[f"dxy_ret_{k}"] = (dc1 - dc1.shift(k)) / dc1.shift(k).clip(lower=1e-6)
fh1["dist_ema20"] = (c1 - c1.ewm(span=20, adjust=False).mean()) / atr1
fh1["dist_ema50"] = (c1 - c1.ewm(span=50, adjust=False).mean()) / atr1
fh1["atr_ratio"]  = atr1 / tr1.rolling(48, min_periods=1).mean().clip(lower=1e-6)
fh1["hr_sin"] = np.sin(2*np.pi*h1.index.hour/24.0); fh1["hr_cos"] = np.cos(2*np.pi*h1.index.hour/24.0)
fh1 = fh1.fillna(0.0)
X_h1 = fh1.values.astype(float); c1_arr = c1.values
sep_h1 = h1.index.get_indexer([pd.Timestamp("2026-09-06 23:00:00")], method="bfill")[0]
# Walk-forward 4 folds on H1 (each 1250 H1 bars ~ 5000 M15 bars = 5000 H1 total)
for h_bar in [4, 12, 24]:
    y_h1 = np.zeros(len(c1_arr), dtype=int)
    y_h1[:-h_bar] = (c1_arr[h_bar:] > c1_arr[:-h_bar]).astype(int)
    ps = []; ys_t = []
    for k in range(4):
        fe_h = sep_h1 + (k-2)*1250; fs_h = fe_h - 1250
        tr_h = np.arange(0, fs_h - 48); te_h = np.arange(fs_h, fe_h - h_bar)
        if len(tr_h) < 500: continue
        m = LGBMClassifier(n_estimators=180, learning_rate=0.03, max_depth=3, num_leaves=8, min_child_samples=50, reg_lambda=5.0, verbose=-1, random_state=42).fit(X_h1[tr_h], y_h1[tr_h])
        ps.append(m.predict_proba(X_h1[te_h])[:,1]); ys_t.append(y_h1[te_h])
    pc = np.concatenate(ps); yc = np.concatenate(ys_t)
    acc_all = 100*np.mean((pc>=0.5)==yc)
    m55 = (pc>=0.55)|(pc<=0.45); m60 = (pc>=0.60)|(pc<=0.40)
    print(f"  H1 Pure-Dir H={h_bar:2d} jam: All={acc_all:.2f}% (N={len(yc)}) | Conf>=55%={100*np.mean((pc[m55]>=0.5)==yc[m55]):.2f}% (N={int(m55.sum())}) | Conf>=60%={100*np.mean((pc[m60]>=0.5)==yc[m60]) if m60.sum() else 0:.2f}% (N={int(m60.sum())})")
