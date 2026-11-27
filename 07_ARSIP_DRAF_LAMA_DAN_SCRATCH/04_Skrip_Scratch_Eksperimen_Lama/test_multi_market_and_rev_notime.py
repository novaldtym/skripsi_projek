"""
Eksperimen Empiris untuk Pertanyaan Lanjutan User:
1) Reverse Psycho (+$8.50 / -$6.50) TANPA BATAS WAKTU (tahan sampai kena TP atau SL) pada trade riil MT5 & model lama.
2) Perbandingan Multi-Market di Exness MT5: XAUUSD vs USTEC (Nasdaq100) vs EURUSD vs USDJPY vs GBPUSD vs US500
   - Ukur rasio biaya spread vs ATR (seberapa berat biaya broker menggerus profit)
   - Ukur predictability kausal murni (T+5 ROC-AUC, Selective Acc) & 3-Class ATR-Zone LightGBM di OOS + WFA!
"""
import os, sys, time, datetime, warnings, joblib
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE); sys.path.insert(0, os.path.join(BASE, "scratch"))

import numpy as np, pandas as pd, MetaTrader5 as mt5
from lightgbm import LGBMClassifier
from sklearn.metrics import roc_auc_score, accuracy_score
import real_macro_pipeline as rmp

t0 = time.time()
assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")

# Part A: Reverse +8.5/-6.5 No Time Cut pada PRO 155701 & SKRIPSI 123242
sym_xau = "XAUUSDm" if mt5.symbol_info("XAUUSDm") else "XAUUSD"
df_m1  = to_df(mt5.copy_rates_from_pos(sym_xau, mt5.TIMEFRAME_M1, 0, 20000))
deals  = mt5.history_deals_get(datetime.datetime(2026, 11, 4, 17, 0), datetime.datetime(2026, 11, 13, 0, 0))

print("=" * 95)
print("PART A: REVERSE (+$8.50 / -$6.50) TANPA BATAS WAKTU (TAHAN SAMPAI TP ATAU SL TERSENTUH)")
print("=" * 95)
d_df = pd.DataFrame([d._asdict() for d in deals])
d_df["dt"] = pd.to_datetime(d_df["time"], unit="s")
d_df = d_df[d_df["symbol"].str.contains("XAU", na=False)].sort_values("dt")
for mag, lbl in [(155701, "PRO 155701"), (123242, "SKRIPSI 123242")]:
    opens = d_df[(d_df["magic"] == mag) & (d_df["entry"] == 0)]
    pnls = []; tp_c = 0; sl_c = 0; open_c = 0
    for _, row in opens.iterrows():
        d_rev = -1 if row["type"] == 0 else 1
        ep = float(row["price"])
        sub = df_m1[df_m1.index > row["dt"]]
        if len(sub) == 0: continue
        hi = sub["high"].values; lo = sub["low"].values; cl = sub["close"].values
        rp = None
        for k in range(len(sub)):
            if d_rev == 1:
                if lo[k] <= ep - 6.5: rp = -6.5; sl_c += 1; break
                if hi[k] >= ep + 8.5: rp =  8.5; tp_c += 1; break
            else:
                if hi[k] >= ep + 6.5: rp = -6.5; sl_c += 1; break
                if lo[k] <= ep - 8.5: rp =  8.5; tp_c += 1; break
        if rp is None:
            open_c += 1
            rp = (cl[-1] - ep) if d_rev == 1 else (ep - cl[-1])
        pnls.append(rp - 0.35)
    a = np.array(pnls)
    print(f"  [{lbl:14s}] {len(a):2d}tr | TP={tp_c} SL={sl_c} Open={open_c} | WR={(a>0).mean()*100:4.1f}% | Net=${a.sum():+6.2f}")

# Part B: Perbandingan Multi-Market (XAUUSD vs USTEC vs US500 vs EURUSD vs USDJPY vs GBPUSD)
print("\n" + "=" * 95)
print("PART B: KOMPARASI MULTI-MARKET DI EXNESS MT5 (50.000 BAR M15 -> 5.000 BAR OOS KAUSAL MURNI)")
print("=" * 95)
dxy_m15 = to_df(mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, 52000))

def build_generic_causal_features(df_m15, df_h1, df_h4, df_dxy):
    dxy_al = pd.merge_asof(
        pd.DataFrame({"time": df_m15.index}).sort_values("time"),
        df_dxy.rename_axis("dt").reset_index().sort_values("dt"),
        left_on="time", right_on="dt", direction="backward"
    ).set_index("time")[["open", "high", "low", "close", "tick_volume"]]
    f = rmp.extract_real_macro_features(df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=dxy_al).copy()
    # Pastikan semua fitur penting ternormalisasi ATR_Pct agar adil di instrumen harga berbeda (EURUSD 1.08 vs USTEC 25000!)
    c = f["close"].astype(float); h = f["high"].astype(float); l = f["low"].astype(float); o = f["open"].astype(float)
    atr_p = np.maximum(f["ATR_Pct"].astype(float), 1e-6)
    f["Rel_Range_1"] = (h - l) / np.maximum(c * atr_p, 1e-9)
    f["Body_ATR"] = (c - o) / np.maximum(c * atr_p, 1e-9)
    r1 = np.log(np.maximum(c / c.shift(1).fillna(c), 1e-9))
    r4 = np.log(np.maximum(c / c.shift(4).fillna(c), 1e-9))
    f["VarRatio_4_16"] = np.clip(r4.rolling(64, min_periods=16).var().fillna(4e-8) / (4.0 * np.maximum(r1.rolling(64, min_periods=16).var().fillna(1e-8), 1e-12)), 0.1, 4.0)
    f["Ret_Lag1_Z"] = r1 / np.maximum(atr_p, 1e-6)
    f["Ret_Lag4_Z"] = r4 / np.maximum(atr_p, 1e-6)
    return f

cands = ["XAUUSD", "USTEC", "US500", "EURUSD", "USDJPY", "GBPUSD"]
P_BIN = dict(objective="binary", n_estimators=220, learning_rate=0.025, max_depth=4, num_leaves=15,
             min_child_samples=80, subsample=0.8, subsample_freq=1, colsample_bytree=0.7,
             reg_alpha=2.5, reg_lambda=6.0, n_jobs=-1, verbose=-1, random_state=42)
P_M3  = dict(objective="multiclass", num_class=3, n_estimators=240, learning_rate=0.025, max_depth=4, num_leaves=15,
             min_child_samples=80, subsample=0.8, subsample_freq=1, colsample_bytree=0.7,
             reg_alpha=2.5, reg_lambda=6.0, n_jobs=-1, verbose=-1, random_state=42)

for sym in cands:
    si = mt5.symbol_info(sym)
    if si is None:
        print(f"  [{sym}] tidak tersedia."); continue
    mt5.symbol_select(sym, True)
    r15 = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_M15, 0, 50000)
    r1h = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H1,  0, 15000)
    r4h = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_H4,  0, 5000)
    if r15 is None or len(r15) < 20000:
        print(f"  [{sym}] data kurang ({0 if r15 is None else len(r15)})."); continue
    dm15, dh1, dh4 = to_df(r15), to_df(r1h), to_df(r4h)
    dm15 = dm15[dm15.index <= dm15.index[-2]]
    dm15 = dm15[dm15.index >= max(dm15.index[0], dxy_m15.index[0])]
    feat = build_generic_causal_features(dm15, dh1, dh4, dxy_m15)
    # Pilih hanya fitur invarian skala (buang nominal absolut USD yg bias ke harga 4000)
    SCALE_FREE = [col for col in feat.columns if col not in ("open","high","low","close","tick_volume","spread","real_volume","ATR_14")]
    for col in SCALE_FREE:
        feat[col] = feat[col].replace([np.inf, -np.inf], np.nan).fillna(0.0)

    c_arr = feat["close"].values.astype(float); h_arr = feat["high"].values.astype(float); l_arr = feat["low"].values.astype(float)
    atr_px = np.maximum(feat["ATR_Pct"].values * c_arr, 1e-9)
    med_atr_px = float(np.median(atr_px[-5000:]))
    spread_px = si.spread * si.point
    spread_atr_pct = (spread_px / med_atr_px) * 100.0 if med_atr_px > 0 else 99.0
    var_ratio_med = float(np.median(feat["VarRatio_4_16"].values[-5000:]))

    # 1) Uji T+5 Biner Murni (apakah lebih gampang ditebak arahnya daripada XAU?)
    y_t5 = (np.roll(c_arr, -5) > c_arr).astype(int)
    oo = len(feat) - 5000
    X_tr, y_tr5 = feat[SCALE_FREE].iloc[:oo - 48].values, y_t5[:oo - 48]
    X_te, y_te5 = feat[SCALE_FREE].iloc[oo:-5].values, y_t5[oo:-5]
    clf5 = LGBMClassifier(**P_BIN).fit(X_tr, y_tr5)
    p5 = clf5.predict_proba(X_te)[:, 1]
    auc5 = roc_auc_score(y_te5, p5)
    acc5 = accuracy_score(y_te5, (p5 >= 0.5).astype(int)) * 100.0
    sel_m = np.maximum(p5, 1.0 - p5) >= 0.58
    sel_acc = accuracy_score(y_te5[sel_m], (p5[sel_m] >= 0.5).astype(int)) * 100.0 if sel_m.sum() >= 20 else 0.0

    # 2) Uji 3-Class ATR-Scaled Triple Barrier (TP = 1.6*ATR, SL = 1.1*ATR, H = 32, dikurangi spread riil broker!)
    # Diukur dalam kelipatan "R" (Net ATR Profit / Trade, agar adil membandingkan Nasdaq vs Forex vs Gold)
    tp_a = 1.6 * atr_px; sl_a = 1.1 * atr_px
    y3 = np.zeros(len(feat), dtype=int)
    for i in range(len(feat) - 32):
        c0 = c_arr[i]; bh = 0; bk = 999; sh = 0; sk = 999
        for k in range(1, 33):
            if l_arr[i+k] <= c0 - sl_a[i]: bh = -1; bk = k; break
            if h_arr[i+k] >= c0 + tp_a[i]: bh =  1; bk = k; break
        for k in range(1, 33):
            if h_arr[i+k] >= c0 + sl_a[i]: sh = -1; sk = k; break
            if l_arr[i+k] <= c0 - tp_a[i]: sh =  1; sk = k; break
        if bh == 1 and sh != 1: y3[i] = 1
        elif sh == 1 and bh != 1: y3[i] = 2
        elif bh == 1 and sh == 1: y3[i] = 1 if bk < sk else 2

    # 3-Fold WFA sederhana pada bagian akhir untuk cek konsistensi antar-periode
    cuts = [int(oo * r) for r in (0.60, 0.80)] + [oo]
    wfa_r = []; oos_wr = 0.0; oos_tr = 0; oos_pf = 0.0
    for fi, ci in enumerate(cuts):
        ei = cuts[fi + 1] if fi + 1 < len(cuts) else len(feat)
        cm3 = LGBMClassifier(**P_M3).fit(feat[SCALE_FREE].iloc[:ci - 48].values, y3[:ci - 48])
        pm3 = cm3.predict_proba(feat[SCALE_FREE].iloc[ci:ei].values)
        gap = pm3[:, 1] - pm3[:, 2]
        sig = np.where(gap >= 0.08, 1, np.where(gap <= -0.08, -1, 0))
        pnls_r = []; idx_i = 0; nc = ei - ci
        c_s, h_s, l_s, tp_s, sl_s = c_arr[ci:ei], h_arr[ci:ei], l_arr[ci:ei], tp_a[ci:ei], sl_a[ci:ei]
        while idx_i < nc - 1:
            s = sig[idx_i]
            if s == 0: idx_i += 1; continue
            en = c_s[idx_i]; td = tp_s[idx_i]; sd = sl_s[idx_i]; end = min(nc - 1, idx_i + 32); ex = end
            rp = (c_s[end] - en) if s == 1 else (en - c_s[end])
            for j in range(idx_i + 1, end + 1):
                if s == 1:
                    if l_s[j] <= en - sd: rp = -sd; ex = j; break
                    if h_s[j] >= en + td: rp =  td; ex = j; break
                else:
                    if h_s[j] >= en + sd: rp = -sd; ex = j; break
                    if l_s[j] <= en - td: rp =  td; ex = j; break
            # Hitung dalam satuan Risk-Unit R (net setelah potong spread riil!)
            pnls_r.append((rp - spread_px) / sd)
            idx_i = ex + 1
        arr_r = np.array(pnls_r) if pnls_r else np.array([0.0])
        wfa_r.append(round(float(arr_r.sum()), 1))
        if fi == len(cuts) - 1 and len(pnls_r) > 0:
            oos_tr = len(arr_r); oos_wr = float((arr_r > 0).mean()) * 100.0
            gw = float(arr_r[arr_r > 0].sum()); gl = float(-arr_r[arr_r <= 0].sum())
            oos_pf = gw / gl if gl > 1e-9 else 99.0

    print(f"  [{sym:6s}] MedATR={med_atr_px:.5g} Spread={spread_px:.5g} ({spread_atr_pct:4.1f}% ATR) | VarRatio={var_ratio_med:.2f} | T+5 AUC={auc5:.4f} Acc={acc5:4.1f}% Sel58={sel_acc:4.1f}%({int(sel_m.sum())}) | 3-Class ATR WFA(R)={wfa_r} OOS={oos_tr}tr WR={oos_wr:.1f}% PF={oos_pf:.2f}")

mt5.shutdown()
print(f"\nCompleted in {time.time()-t0:.1f}s.")

