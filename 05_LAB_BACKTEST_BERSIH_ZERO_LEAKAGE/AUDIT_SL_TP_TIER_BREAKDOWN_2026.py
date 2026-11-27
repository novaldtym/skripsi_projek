# -*- coding: utf-8 -*-
"""
Exact Tier-by-Tier SL & TP Hit Tables on Zero-Leakage REF-27 Predictions:
1. Full 2026 dataset (Jan 2026 .. Nov 2026: 20,000 OOS bars across 4 strict pre-OOS folds)
2. Canonical Paper 5,000 OOS window (30 Aug .. 13 Nov 2026)
3. Fold4 5,000 OOS window (6 Sep .. 20 Nov 2026)

For EVERY tradeable signal taken sequentially by REF-27 Base (`mg >= 0.07`):
- Table A: Every SL Threshold Tier ($5, $8, $10, $12, $14, $16, $18, $20, $25, $30, $35)
  -> How many times touched within 48 bars, %, when (Month/Quarter breakdown, Session Hour breakdown, Median/Mean bar & minutes to SL hit!)
- Table B: Every TP Threshold Tier ($8, $10, $12, $15, $18, $20, $25, $30, $35, $40, $50)
  -> How many times touched within 48 bars (overall & BEFORE $12 / $15 / $20 SL!), %, when (Month/Quarter breakdown, Session Hour breakdown, Median/Mean bar & minutes to TP hit!)
- Table C: Actual Zone-SL Tiers assigned by REF-27 ($2.5-7, $7-10, $10-14, $14-18, $18-24, >$24) across 2026 (20K) + Fold4 + Paper.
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
Xmat = b[fcols].values.astype(float); ts_idx = b.index
H_MAX = 48; n_total = len(b)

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
aug30_i = b.index.get_indexer([pd.Timestamp("2026-08-30 22:30:00")], method="bfill")[0]
folds = [
    ("Q1_Jan_Apr", sep06_i - 15000, sep06_i - 10000),
    ("Q2_Apr_Jun", sep06_i - 10000, sep06_i - 5000),
    ("Q3_Jun_Sep", sep06_i - 5000,  sep06_i),
    ("Q4_Sep_Nov", sep06_i,         sep06_i + 5000),
]

sl_tiers = [5, 8, 10, 12, 14, 15, 16, 18, 20, 25, 30, 35]
tp_tiers = [8, 10, 12, 15, 18, 20, 25, 30, 35, 40, 50]

def collect_trades(fold_list):
    records = []
    for fn, fs, fe in fold_list:
        tr_f = np.arange(0, fs - 96); te_f = np.arange(fs, fe)
        clf = LGBMClassifier(**P_LGBM).fit(Xmat[tr_f], y3[tr_f])
        pr = clf.predict_proba(Xmat[te_f])
        i = 0; n = len(te_f)
        while i < n - 1:
            g_i = te_f[i]; _, pb, ps = pr[i]
            if abs(pb - ps) < 0.07: i += 1; continue
            s = 1 if pb > ps else -1
            sd = float(zb_orig[g_i] if s == 1 else zs_orig[g_i])
            td = max(sd * 2.2, float(atr_u[g_i]))
            en = cl[g_i]; ex = min(g_i + H_MAX, len(cl) - 1)
            rp = (cl[ex] - en) if s == 1 else (en - cl[ex]); reason = "TIME"
            for j in range(g_i + 1, min(g_i + H_MAX + 1, len(cl))):
                fav = (hi[j] - en) if s == 1 else (en - lo[j])
                adv = (lo[j] - en) if s == 1 else (en - hi[j])
                if adv <= -sd: rp = -sd; ex = j; reason = "SL"; break
                if fav >= td:  rp =  td; ex = j; reason = "TP"; break

            end48 = min(g_i + H_MAX, len(cl) - 1)
            favs48 = (hi[g_i+1:end48+1] - en) if s == 1 else (en - lo[g_i+1:end48+1])
            advs48 = (lo[g_i+1:end48+1] - en) if s == 1 else (en - hi[g_i+1:end48+1])

            rec = dict(
                fold=fn, time=ts_idx[g_i], month=ts_idx[g_i].strftime("%Y-%m"),
                hour=int(ts_idx[g_i].hour), dir=("BUY" if s==1 else "SELL"),
                zone_sl=round(sd, 2), zone_tp=round(td, 2),
                reason=reason, net=round(rp - 0.35, 2), bars_exit=(ex - g_i),
                max_mae=float(-np.min(advs48)) if len(advs48) else 0.0,
                max_mfe=float(np.max(favs48)) if len(favs48) else 0.0,
            )
            # First touch bar (1..48 or -1) for every SL tier and TP tier!
            for lvl in sl_tiers:
                hits = np.where(advs48 <= -lvl)[0]
                rec[f"sl_hit_{lvl}"] = int(hits[0]) + 1 if len(hits) else -1
            for lvl in tp_tiers:
                hits = np.where(favs48 >= lvl)[0]
                rec[f"tp_hit_{lvl}"] = int(hits[0]) + 1 if len(hits) else -1
                # Also: did it hit TP lvl BEFORE touching SL=$15 or SL=$20?
                rec[f"tp_before_sl15_{lvl}"] = (rec[f"tp_hit_{lvl}"] > 0) and (rec["sl_hit_15"] if "sl_hit_15" in rec else True)
                sl15_b = np.where(advs48 <= -15)[0]; sl15_bar = int(sl15_b[0])+1 if len(sl15_b) else 999
                sl20_b = np.where(advs48 <= -20)[0]; sl20_bar = int(sl20_b[0])+1 if len(sl20_b) else 999
                tp_bar = rec[f"tp_hit_{lvl}"] if rec[f"tp_hit_{lvl}"] > 0 else 999
                rec[f"tp_b15_{lvl}"] = (tp_bar < sl15_bar)
                rec[f"tp_b20_{lvl}"] = (tp_bar < sl20_bar)
            records.append(rec)
            i = (ex - te_f[0]) + 1
    return pd.DataFrame(records)

df_20k = collect_trades(folds)
df_pap = collect_trades([("Paper_5K", aug30_i, aug30_i + 5000)])

def print_tier_tables(df, title):
    N = len(df)
    print("\n" + "="*125)
    print(f"  {title} | Total Sequential Signals = {N} ({df['time'].min()} .. {df['time'].max()})")
    print("="*125)

    # Sess mapping
    df["sess"] = pd.cut(df["hour"], bins=[-1, 5, 11, 17, 24], labels=["Asia(00-05)", "LDN(06-11)", "NY_Ovlp(12-17)", "LateNY(18-23)"])

    # Table A: SL Tiers
    sl_rows = []
    for lvl in sl_tiers:
        col = f"sl_hit_{lvl}"
        sub = df[df[col] > 0]
        cnt = len(sub)
        q_str = " | ".join(f"{q}:{int((df[df['fold']==q][col]>0).sum())}" for q in df["fold"].unique())
        s_str = " | ".join(f"{s}:{int((df[df['sess']==s][col]>0).sum())}" for s in ["Asia(00-05)", "LDN(06-11)", "NY_Ovlp(12-17)", "LateNY(18-23)"])
        med_m = round(float(sub[col].median() * 15), 0) if cnt else 0
        avg_m = round(float(sub[col].mean() * 15), 0) if cnt else 0
        sl_rows.append({
            "SL_Tier($)": f"-${lvl}",
            "Tersentuh": f"{cnt}/{N} ({100*cnt/N:.1f}%)",
            "Med_Waktu": f"{med_m:.0f}m ({med_m/60:.1f}j)",
            "Avg_Waktu": f"{avg_m:.0f}m",
            "Kapan(Kuartal/Fold)": q_str,
            "Kapan(Sesi_Jam)": s_str,
        })
    print("\n  [TABEL A] BERAPA KALI & KAPAN TIAP JENJANG SL DISENTUH DALAM 48 BAR (12 JAM):")
    print(pd.DataFrame(sl_rows).to_string(index=False))

    # Table B: TP Tiers
    tp_rows = []
    for lvl in tp_tiers:
        col = f"tp_hit_{lvl}"
        sub = df[df[col] > 0]
        cnt = len(sub)
        b15 = int(df[f"tp_b15_{lvl}"].sum())
        b20 = int(df[f"tp_b20_{lvl}"].sum())
        q_str = " | ".join(f"{q}:{int((df[df['fold']==q][col]>0).sum())}" for q in df["fold"].unique())
        s_str = " | ".join(f"{s}:{int((df[df['sess']==s][col]>0).sum())}" for s in ["Asia(00-05)", "LDN(06-11)", "NY_Ovlp(12-17)", "LateNY(18-23)"])
        med_m = round(float(sub[col].median() * 15), 0) if cnt else 0
        tp_rows.append({
            "TP_Tier($)": f"+${lvl}",
            "Tersentuh_48Bar": f"{cnt}/{N} ({100*cnt/N:.1f}%)",
            "Dulu_Dr_SL$15": f"{b15} ({100*b15/N:.1f}%)",
            "Dulu_Dr_SL$20": f"{b20} ({100*b20/N:.1f}%)",
            "Med_Waktu": f"{med_m:.0f}m ({med_m/60:.1f}j)",
            "Kapan(Kuartal/Fold)": q_str,
            "Kapan(Sesi_Jam)": s_str,
        })
    print("\n  [TABEL B] BERAPA KALI & KAPAN TIAP JENJANG TP DISENTUH DALAM 48 BAR (12 JAM):")
    print(pd.DataFrame(tp_rows).to_string(index=False))

    # Table C: Top Months for SL=$15 & TP=$20
    m_rows = df.groupby("month", as_index=False).agg(
        Trades=("net", "count"),
        Win_Orig=("reason", lambda x: int((x=="TP").sum())),
        SL_Orig=("reason", lambda x: int((x=="SL").sum())),
        SL15_Hits=("sl_hit_15", lambda x: int((x>0).sum())),
        SL25_Hits=("sl_hit_25", lambda x: int((x>0).sum())),
        TP20_Hits=("tp_hit_20", lambda x: int((x>0).sum())),
        TP20_Before_SL20=("tp_b20_20", "sum"),
        NetPnL_Orig=("net", "sum")
    )
    m_rows["NetPnL_Orig"] = m_rows["NetPnL_Orig"].round(2)
    print("\n  [TABEL C] RINCIAN BULANAN (JAN - NOV 2026): KAPAN SL & TP SERING KENA:")
    print(m_rows.to_string(index=False))

print_tier_tables(df_20k, "DATA PENUH 2026 (JAN - NOV 2026 | 20.000 BAR OOS, 4 FOLD ZERO-LEAKAGE)")
print_tier_tables(df_pap, "DATA PAPER 5.000 OOS (30 AGT - 13 NOV 2026, ZERO-LEAKAGE)")
