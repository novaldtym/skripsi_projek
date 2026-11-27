# -*- coding: utf-8 -*-
"""
MASTER CANONICAL REF-27 EXPERIMENT & UNIFIED VERIFICATION PIPELINE
------------------------------------------------------------------
Peneliti : Nouval Ditya Maheswara (NIM 123230165)
Instansi : Teknik Informatika, UPN "Veteran" Yogyakarta (2026)

Jaminan Integritas Saintifik & Bukti Forensik:
1. 100% Self-Contained dari DATASET_SNAPSHOT_RAW: Dapat direproduksi tanpa koneksi MetaTrader 5 aktif.
2. 5.000 Bar OOS 100% Berlabel Valid: Bar terakhir OOS memiliki 48 candle masa depan penuh di snapshot.
   Tidak ada satu pun label default 0 (Noise) artifisial.
3. Kausalitas Temporal Zero-Leakage:
   - Penyelarasan HTF H1 & H4 menggunakan shift(1) dan ketersediaan waktu penutupan (close time).
   - Penyelarasan DXY menggunakan merge_asof backward tanpa backward fill (.bfill()).
   - Purging buffer 96 bar antarsplit data latih dan data uji OOS.
4. Simulasi Transaksi Berdisiplin Penuh:
   - Non-overlapping single position.
   - Hard Time Exit pada lilin ke-48 (sinkron dengan horizon pelabelan H=48).
   - Friksi spread Exness $0.35/oz (mencakup spread pasar $0.135 + slippage $0.215).
5. Output Atomik & Sinkron 100%:
   - JSON metrik Bab IV
   - CSV prediksi OOS 5.000 bar lengkap
   - CSV detail transaksi tereksekusi
   - Model PKL pra-OOS bersih
   - Manifest SHA-256 Checksum seluruh artefak
"""
import os, sys, time, json, hashlib, warnings, joblib
warnings.filterwarnings("ignore")

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(SCRIPT_DIR) if os.path.exists(os.path.join(os.path.dirname(SCRIPT_DIR), "ref25_ref26_engine.py")) else SCRIPT_DIR
if SCRIPT_DIR not in sys.path: sys.path.insert(0, SCRIPT_DIR)
if BASE_DIR not in sys.path: sys.path.insert(0, BASE_DIR)

import numpy as np
import pandas as pd
from scipy.stats import kurtosis, skew
from lightgbm import LGBMClassifier
from xgboost import XGBClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.dummy import DummyClassifier
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score, log_loss

import ref25_ref26_engine as eng

t0 = time.time()
np.random.seed(42)

AUDIT_DIR = SCRIPT_DIR
DATA_DIR  = os.path.join(AUDIT_DIR, "DATASET_SNAPSHOT_RAW")
if not os.path.exists(DATA_DIR):
    DATA_DIR = os.path.join(BASE_DIR, "02_AUDIT_EKSPERIMEN_REF27", "DATASET_SNAPSHOT_RAW")

print("=== [1/7] MEMUAT DATASET DARI SNAPSHOT MENTAH CSV ===")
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

print(f"Data M15 XAUUSD: {len(df_m15)} bar ({df_m15.index[0]} s/d {df_m15.index[-1]})")

print("\n=== [2/7] EKSTRAKSI TAKSONOMI 97 FITUR KAUSAL MULTIDOMAIN ===")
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
print(f"Total bar dataset riset (sejak 2024-07-01): {n_total} bar ({b.index[0]} s/d {b.index[-1]})")
assert len(fcols) == 97, f"Jumlah fitur harus 97, didapatkan {len(fcols)}"

# VERIFIKASI AUDIT KAUSALITAS INDEPENDEN: Memastikan 100% data DXY aligned dan matriks fitur bebas NaN
assert dxy_al.loc[dxy_al.index >= "2024-07-01"].isna().sum().sum() == 0, "DXY Alignment memiliki nilai NaN pada periode riset!"
assert b.loc[b.index >= "2024-07-01", fcols].isna().sum().sum() == 0, "Matriks 97 fitur memiliki nilai NaN pada periode riset!"
print("Assertion Kausalitas Lolos: 0 NaN pada DXY Alignment dan 0 NaN pada seluruh matriks 97 fitur sejak 2024-07-01.")

H_MAX = 48
# OOS dikunci tepat 5.000 bar dan memiliki forward data 48 candle lengkap di snapshot
oo_i = n_total - 5048
te_oos = np.arange(oo_i, n_total - H_MAX) # Tepat 5.000 bar
tr_oos = np.arange(0, oo_i - 96)          # Data latih bebas leakage dengan 96 bar purge buffer
df_oos = b.iloc[te_oos].copy()
df_prices_extended = b.iloc[oo_i : n_total].copy() # 5.048 bar (5.000 bar OOS + 48 bar Forward Buffer)

print(f"Partisi Data Latih: {len(tr_oos)} bar ({b.index[tr_oos[0]]} s/d {b.index[tr_oos[-1]]})")
print(f"Jeda Purging Buffer: 96 bar ({b.index[tr_oos[-1]+1]} s/d {b.index[oo_i-1]})")
print(f"Partisi Data Uji OOS: {len(te_oos)} bar ({b.index[te_oos[0]]} s/d {b.index[te_oos[-1]]})")
print(f"Forward Buffer Tersedia untuk OOS: {n_total - 1 - te_oos[-1]} bar (tepat memenuhi horizon H={H_MAX})")

print("\n=== [3/7] PELABELAN 3-KELAS TRIPLE BARRIER FORWARD HORIZON PENUH ===")
cl_all = b["close"].values.astype(float)
hi_all = b["high"].values.astype(float)
lo_all = b["low"].values.astype(float)

tb = np.maximum(zb * 2.0, 1.0 * atr_u)
ts = np.maximum(zs * 2.0, 1.0 * atr_u)
y3 = np.zeros(n_total, dtype=int)

for i in range(n_total - H_MAX):
    c0 = cl_all[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
    # Evaluasi Path-Dependent Barrier untuk Peluang BUY
    for k in range(1, H_MAX + 1):
        if lo_all[i + k] <= c0 - zb[i]: bh = -1; bk = k; break # Proteksi Konservatif: Evaluasi SL lebih dulu
        if hi_all[i + k] >= c0 + tb[i]: bh =  1; bk = k; break
    # Evaluasi Path-Dependent Barrier untuk Peluang SELL
    for k in range(1, H_MAX + 1):
        if hi_all[i + k] >= c0 + zs[i]: sh = -1; sk = k; break # Proteksi Konservatif: Evaluasi SL lebih dulu
        if lo_all[i + k] <= c0 - ts[i]: sh =  1; sk = k; break
        
    if bh == 1 and sh != 1: y3[i] = 1
    elif sh == 1 and bh != 1: y3[i] = 2
    elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2

y_te = y3[te_oos]
dist_oos = pd.Series(y_te).value_counts().to_dict()
print(f"Distribusi Label OOS (100% Valid): Noise(0)={dist_oos.get(0,0)}, Buy(1)={dist_oos.get(1,0)}, Sell(2)={dist_oos.get(2,0)}")

print("\n=== [4/7] PENYUSUNAN TABEL 4.1 STATISTIK DESKRIPTIF DATA ===")
xau_c = b["close"].astype(float)
xau_lr = np.log(xau_c / xau_c.shift(1)).dropna()
dxy_sub = dxy_al.reindex(b.index).ffill()
dxy_c = dxy_sub["close"].astype(float)
dxy_lr = np.log(dxy_c / dxy_c.shift(1)).dropna()

# Konversi spread broker MT5 yang benar: Digits=3, Point=0.001
spr_usd = b["spread"].astype(float) * 0.001 if "spread" in b.columns else pd.Series(0.135, index=b.index)

def desc_row(nm, s):
    arr = s.values.astype(float)
    return dict(attr=nm, mean=round(float(np.mean(arr)), 6), std=round(float(np.std(arr)), 6),
                min=round(float(np.min(arr)), 6), max=round(float(np.max(arr)), 6),
                kurt=round(float(kurtosis(arr)), 2), skew=round(float(skew(arr)), 2))

tabel_4_1 = [
    desc_row("XAUUSD Close ($)", xau_c),
    desc_row("XAUUSD Log-Return M15", xau_lr),
    desc_row("DXY Close (Poin)", dxy_c),
    desc_row("DXY Log-Return M15", dxy_lr),
    desc_row("Spread Broker ($/oz)", spr_usd),
]
print("Tabel 4.1 Statistik Deskriptif:")
for r in tabel_4_1: print(" ", r)

print("\n=== [5/7] PELATIHAN MODEL & PENYUSUNAN TABEL 4.2 KOMPARASI DISKRIMINATIF ===")
Xmat = b[fcols].values.astype(float)

P_LGBM_M = dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025,
                max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1,
                colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)
P_XGB_M  = dict(objective="multi:softprob", num_class=3, n_estimators=180, learning_rate=0.03,
                max_depth=4, min_child_weight=50, subsample=0.8, colsample_bytree=0.6,
                reg_alpha=2.0, reg_lambda=6.0, tree_method="hist", n_jobs=-1, verbosity=0, random_state=42)

def cls_metrics(name, p3, y_true):
    yp = np.argmax(p3, axis=1)
    msk = np.isin(y_true, [1, 2]); yd = (y_true[msk] == 1).astype(int)
    pd_ = p3[msk, 1] / np.maximum(p3[msk, 1] + p3[msk, 2], 1e-9)
    y_ohe = np.eye(3)[y_true]
    brier = round(float(np.mean(np.sum((p3 - y_ohe) ** 2, axis=1))), 4)
    return dict(
        model=name,
        acc=round(accuracy_score(y_true, yp) * 100.0, 2),
        f1=round(f1_score(y_true, yp, average="macro") * 100.0, 2),
        ovr_auc=round(roc_auc_score(y_true, p3, multi_class="ovr", average="macro"), 4),
        dir_auc=round(roc_auc_score(yd, pd_), 4),
        log_loss=round(log_loss(y_true, np.clip(p3, 1e-6, 1 - 1e-6)), 4),
        brier_score=brier,
    )

# Pelatihan HANYA pada data latih sebelum OOS (tr_oos)
clf_dum = DummyClassifier(strategy="prior").fit(Xmat[tr_oos], y3[tr_oos])
clf_rf  = RandomForestClassifier(n_estimators=120, max_depth=8, min_samples_leaf=40, n_jobs=-1, random_state=42).fit(Xmat[tr_oos], y3[tr_oos])
clf_xgb = XGBClassifier(**P_XGB_M).fit(Xmat[tr_oos], y3[tr_oos])
clf_def = LGBMClassifier(objective="multiclass", num_class=3, n_jobs=-1, verbose=-1, random_state=42).fit(Xmat[tr_oos], y3[tr_oos])
clf_27  = LGBMClassifier(**P_LGBM_M).fit(Xmat[tr_oos], y3[tr_oos])

# Verifikasi urutan kelas eksplisit [0, 1, 2] sebelum komparasi & blending
assert np.array_equal(clf_27.classes_, [0, 1, 2]), f"Urutan kelas clf_27 tidak sesuai: {clf_27.classes_}"
assert np.array_equal(clf_xgb.classes_, [0, 1, 2]), f"Urutan kelas clf_xgb tidak sesuai: {clf_xgb.classes_}"
assert np.array_equal(clf_dum.classes_, [0, 1, 2]), f"Urutan kelas clf_dum tidak sesuai: {clf_dum.classes_}"
assert np.array_equal(clf_rf.classes_, [0, 1, 2]), f"Urutan kelas clf_rf tidak sesuai: {clf_rf.classes_}"
assert np.array_equal(clf_def.classes_, [0, 1, 2]), f"Urutan kelas clf_def tidak sesuai: {clf_def.classes_}"
assert np.array_equal(clf_27.classes_, clf_xgb.classes_), "Classes order mismatch between LightGBM and XGBoost!"
print(f"Pemeriksaan Classes_: SELURUH 5 MODEL MEMILIKI URUTAN KELAS IDENTIK [0, 1, 2]")

p27 = clf_27.predict_proba(Xmat[te_oos])
pxg = clf_xgb.predict_proba(Xmat[te_oos])
p28 = 0.60 * p27 + 0.40 * pxg

tabel_4_2 = [
    cls_metrics("Dummy (Prior)", clf_dum.predict_proba(Xmat[te_oos]), y_te),
    cls_metrics("Random Forest (120 Trees)", clf_rf.predict_proba(Xmat[te_oos]), y_te),
    cls_metrics("XGBoost (Depth 4, Hist)", pxg, y_te),
    cls_metrics("LightGBM Baseline (Default)", clf_def.predict_proba(Xmat[te_oos]), y_te),
    cls_metrics("LightGBM Tuned REF-27 (Usulan Skripsi)", p27, y_te),
    cls_metrics("PRO-V28 Ensemble (60% LGBM + 40% XGB)", p28, y_te),
]
print("Tabel 4.2 Evaluasi Model OOS:")
for r in tabel_4_2: print(" ", r)

print("\n=== [6/7] SIMULASI TRANSAKSI SELEKTIF & PENYUSUNAN TABEL 4.3 - 4.5 ===")
gk_oos = b["GK_Vol_Ratio"].values[te_oos]

def run_trades_canonical(df_s, sig, tp_v, sl_v, friction=0.35, max_h=48, df_prices=None):
    dp = df_prices if df_prices is not None else df_s
    c_ = dp["close"].values; h_ = dp["high"].values; l_ = dp["low"].values
    t_ = dp.index.astype(str).values
    n_sig = len(sig)
    n_p = len(c_)
    raw = []; bars = []; details = []
    i = 0
    while i < n_sig:
        if i >= n_p:
            break
        s = int(sig[i])
        if s == 0:
            i += 1
            continue
        side_str = "BUY" if s == 1 else "SELL"
        en = c_[i]; td = float(tp_v[i]); sd = float(sl_v[i])
        sl_p = (en - sd) if s == 1 else (en + sd)
        tp_p = (en + td) if s == 1 else (en - td)
        
        ex = min(i + max_h, n_p - 1)
        rp = (c_[ex] - en) if s == 1 else (en - c_[ex])
        reason = "TIME_EXIT_BAR48" if ex == i + max_h else "WINDOW_END_LIQUIDATION"
        exit_p = c_[ex]
        
        for j in range(i + 1, min(i + max_h + 1, n_p)):
            if s == 1:
                if l_[j] <= en - sd: rp = -sd; ex = j; reason = "STOP_LOSS"; exit_p = sl_p; break
                if h_[j] >= en + td: rp =  td; ex = j; reason = "TAKE_PROFIT"; exit_p = tp_p; break
            else:
                if h_[j] >= en + sd: rp = -sd; ex = j; reason = "STOP_LOSS"; exit_p = sl_p; break
                if l_[j] <= en - td: rp =  td; ex = j; reason = "TAKE_PROFIT"; exit_p = tp_p; break
                
        net = rp - friction
        raw.append(rp); bars.append(i)
        details.append({
            "trade_id": len(details) + 1,
            "entry_bar": i, "entry_time": t_[i], "side": side_str,
            "entry_price": round(en, 3), "sl_price": round(sl_p, 3), "tp_price": round(tp_p, 3),
            "exit_bar": ex, "exit_time": t_[ex], "exit_price": round(exit_p, 3),
            "duration_bars": ex - i, "reason": reason,
            "gross_pnl": round(rp, 2), "friction": friction, "net_pnl": round(net, 2),
            "gross_pnl_raw": float(rp), "net_pnl_raw": float(net)
        })
        i = ex + 1 # Non-overlapping single position
    return np.array(raw, dtype=float), np.array(bars, dtype=int), details

def summ_perf(raw, friction=0.35, tot_bars=5000):
    if len(raw) == 0:
        return dict(trades=0, win=0, loss=0, wr=0.0, pnl=0.0, pf=0.0, dd=0.0, tr_mo=0.0)
    a = raw - friction; eq = np.cumsum(a); pk = np.maximum.accumulate(np.insert(eq, 0, 0.0))[1:]
    w = int((a > 0).sum()); l = int((a <= 0).sum())
    ws = float(a[a > 0].sum()); ls = float(-a[a <= 0].sum())
    return dict(
        trades=int(len(a)), win=w, loss=l,
        wr=round(100.0 * w / len(a), 2),
        pnl=round(float(a.sum()), 2),
        pf=round(ws / ls if ls > 1e-9 else 99.0, 2),
        dd=round(float(np.max(np.maximum(0.0, pk - eq))), 2),
        tr_mo=round(len(a) / (tot_bars / (4.0 * 24.0 * 21.0)), 1)
    )

tabel_4_3_conv_a = []
tabel_4_3 = [] # PROTOKOL UTAMA SKRIPSI: KONVENSI B (FORWARD BUFFER SETTLEMENT)
ref27_trade_details_conv_a = []
ref27_trade_details = []
ref27_raw_trades = None

for lbl, mg_v, gk_v in [
    ("Forced Directional Buy/Sell — Margin >= 0, tanpa GK Gate", 0.00, 0.00),
    ("Margin >= 0,04 + GK >= 0,75 (Aktif)",                      0.04, 0.75),
    ("Margin >= 0,06 + GK >= 0,80 (Moderat)",                    0.06, 0.80),
    ("Margin >= 0,08 + GK >= 0,85 (REF-27 Resmi)",               0.08, 0.85),
    ("Margin >= 0,10 + GK >= 0,85 (Selektif Ketat)",             0.10, 0.85),
]:
    sg_ = np.where((p27[:, 1] - p27[:, 2] >= mg_v) & (gk_oos >= gk_v), 1,
                   np.where((p27[:, 2] - p27[:, 1] >= mg_v) & (gk_oos >= gk_v), -1, 0))
    tp_ = np.where(sg_==1, tb[te_oos], ts[te_oos])
    sl_ = np.where(sg_==1, zb[te_oos], zs[te_oos])

    # Konvensi A (Sensitivitas): Jendela Tertutup Strictly 5.000 Bar (Window-End Liquidation)
    rw_a, br_a, dt_a = run_trades_canonical(
        df_oos, sg_, tp_, sl_, friction=0.35, max_h=48, df_prices=df_oos
    )
    cov = round(100.0 * float((sg_ != 0).mean()), 2)
    s_a = summ_perf(rw_a, 0.35, tot_bars=len(te_oos))
    conv_rate_a = round(100.0 * s_a["trades"] / max((sg_ != 0).sum(), 1), 2)
    tabel_4_3_conv_a.append({"label": lbl, "signals": int((sg_ != 0).sum()), "cov_pct": cov, "conversion_rate_pct": conv_rate_a, **s_a})

    # Konvensi B (Hasil Utama): Penyelesaian Menggunakan 48 Bar Buffer Forward (5.048 Bar Harga)
    rw_b, br_b, dt_b = run_trades_canonical(
        df_oos, sg_, tp_, sl_, friction=0.35, max_h=48, df_prices=df_prices_extended
    )
    s_b = summ_perf(rw_b, 0.35, tot_bars=len(te_oos))
    conv_rate_b = round(100.0 * s_b["trades"] / max((sg_ != 0).sum(), 1), 2)
    tabel_4_3.append({"label": lbl, "signals": int((sg_ != 0).sum()), "cov_pct": cov, "conversion_rate_pct": conv_rate_b, **s_b})

    if mg_v == 0.08 and gk_v == 0.85:
        ref27_trade_details_conv_a = dt_a
        ref27_trade_details = dt_b # Utama = Konvensi B
        ref27_raw_trades = rw_b

print("Tabel 4.3 Selective Gate Trade-Off (HASIL UTAMA - Konvensi B Forward Buffer Settlement):")
for r in tabel_4_3: print(" ", r)

print("\nTabel 4.3 Sensitivitas Batas Jendela (Konvensi A - Window-End Liquidation):")
for r in tabel_4_3_conv_a: print(" ", r)

# Tabel 4.4: Top 15 Normalized Feature Gain
gains = clf_27.booster_.feature_importance(importance_type="gain").astype(float)
gains_pct = 100.0 * gains / np.maximum(gains.sum(), 1e-9)
order = np.argsort(gains_pct)[::-1][:15]
acc = 0.0; tabel_4_4 = []
for rank, ix in enumerate(order, 1):
    gp = float(gains_pct[ix]); acc += gp
    tabel_4_4.append({"rank": rank, "feature": fcols[ix], "gain_pct": round(gp, 2), "cum_pct": round(acc, 2)})

# Tabel 4.5: Leave-One-Domain-Out Ablation on 97F (Strictly Mutually Exclusive Partition & Forward Buffer)
d_dxy = list(eng.NEW_DXY_12_COLS)
d_mtf = [c for c in fcols if c not in set(d_dxy) and any(k in c for k in ["H1_", "H4_", "MTF_", "HTF_", "Weekly_", "24H_", "Dist_PDH", "Dist_PDL"])]
d_mak = [c for c in fcols if c not in set(d_dxy) and c not in set(d_mtf) and any(k in c for k in ["Macro_", "Hour_", "Day_", "VWAP_Session", "Dist_Asia_"])]
d_smc = [c for c in fcols if c not in set(d_dxy) and c not in set(d_mtf) and c not in set(d_mak)]

DOMS = {
    "DXY_Intermarket_12F":              d_dxy,
    "XAU_MTF_dan_Konteks_Rentang_13F": d_mtf,
    "Makro_Kalender_11F":               d_mak,
    "SMC_Geom_Vol_61F":                 d_smc,
}
tabel_4_5 = []
tabel_4_5_conv_a = []
for dname, drop_list in [("All_97F (Model Penuh REF-27)", [])] + [(f"Ablasi {k}", v) for k, v in DOMS.items()]:
    sub = [c for c in fcols if c not in set(drop_list)]
    Xm_ = b[sub].values.astype(float)
    cl_ = LGBMClassifier(**P_LGBM_M).fit(Xm_[tr_oos], y3[tr_oos])
    po_ = cl_.predict_proba(Xm_[te_oos])
    ml_ = cls_metrics(dname, po_, y_te)
    sg_ = np.where((po_[:, 1] - po_[:, 2] >= 0.08) & (gk_oos >= 0.85), 1,
                   np.where((po_[:, 2] - po_[:, 1] >= 0.08) & (gk_oos >= 0.85), -1, 0))
    # Utama: Konvensi B dengan 48 Bar Forward Buffer
    rw_b, _, _ = run_trades_canonical(df_oos, sg_, np.where(sg_==1, tb[te_oos], ts[te_oos]), np.where(sg_==1, zb[te_oos], zs[te_oos]), 0.35, 48, df_prices=df_prices_extended)
    tabel_4_5.append({"config": dname, "n_feats": len(sub), **ml_, **summ_perf(rw_b, 0.35, tot_bars=len(te_oos))})
    # Sensitivitas: Konvensi A
    rw_a, _, _ = run_trades_canonical(df_oos, sg_, np.where(sg_==1, tb[te_oos], ts[te_oos]), np.where(sg_==1, zb[te_oos], zs[te_oos]), 0.35, 48, df_prices=df_oos)
    tabel_4_5_conv_a.append({"config": dname, "n_feats": len(sub), **ml_, **summ_perf(rw_a, 0.35, tot_bars=len(te_oos))})

print("Tabel 4.5 LODO Ablation (Utama - Konvensi B):")
for r in tabel_4_5: print(" ", r)

print("\n=== [7/7] EKSPOR ARTEFAK HASIL ATOMIK & PERHITUNGAN CHECKSUM SHA-256 ===")
metrics_out = {
    "audit_metadata": {
        "model_id": "SKRIPSI-V27", "ref_id": "REF-27",
        "description": "Hasil kanonis resmi skripsi terverifikasi tanpa kebocoran data dan 100% valid forward horizon.",
        "execution_timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "python_version": sys.version.split()[0],
    },
    "dataset": {
        "n_total": n_total, "start": str(b.index[0]), "end": str(b.index[-1]),
        "train_bars": len(tr_oos), "train_start": str(b.index[tr_oos[0]]), "train_end": str(b.index[tr_oos[-1]]),
        "purge_bars": 96,
        "oos_bars": len(te_oos), "oos_start": str(b.index[te_oos[0]]), "oos_end": str(b.index[te_oos[-1]]),
        "oos_label_distribution": dist_oos,
        "forward_buffer_bars": n_total - 1 - te_oos[-1]
    },
    "tabel_4_1": tabel_4_1,
    "tabel_4_2": tabel_4_2,
    "tabel_4_3": tabel_4_3,
    "tabel_4_3_sensitivitas_konvensi_a": tabel_4_3_conv_a,
    "tabel_4_4": tabel_4_4,
    "tabel_4_5": tabel_4_5,
    "tabel_4_5_sensitivitas_konvensi_a": tabel_4_5_conv_a,
}

# Custom JSON Serializer untuk menangani tipe data Numpy secara aman
class NumpyJSONEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, (np.integer, np.int64, np.int32)):
            return int(obj)
        elif isinstance(obj, (np.floating, np.float64, np.float32)):
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        return super(NumpyJSONEncoder, self).default(obj)

# Simpan JSON
json_thesis_path = os.path.join(BASE_DIR, "ref27_thesis_metrics.json")
json_audit_path  = os.path.join(AUDIT_DIR, "05_KELUARAN_LOG_DAN_TABEL_BAB_IV.json")
for jp in [json_thesis_path, json_audit_path]:
    with open(jp, "w", encoding="utf-8") as f:
        json.dump(metrics_out, f, indent=2, cls=NumpyJSONEncoder)

# Simpan CSV Detail Prediksi OOS 5.000 Bar
sg_ref27 = np.where((p27[:, 1] - p27[:, 2] >= 0.08) & (gk_oos >= 0.85), 1,
                    np.where((p27[:, 2] - p27[:, 1] >= 0.08) & (gk_oos >= 0.85), -1, 0))

# Peta transaksi ke bar OOS
in_trade_arr = np.zeros(len(te_oos), dtype=int)
trade_side_arr = ["NONE"] * len(te_oos)
entry_p_arr = np.zeros(len(te_oos), dtype=float)
sl_p_arr = np.zeros(len(te_oos), dtype=float)
tp_p_arr = np.zeros(len(te_oos), dtype=float)
exit_p_arr = np.zeros(len(te_oos), dtype=float)
exit_reason_arr = [""] * len(te_oos)
net_pnl_arr = np.zeros(len(te_oos), dtype=float)

for td in ref27_trade_details:
    eb = td["entry_bar"]
    xb = td["exit_bar"]
    for bar_k in range(eb, min(xb + 1, len(te_oos))):
        in_trade_arr[bar_k] = 1
    trade_side_arr[eb] = td["side"]
    entry_p_arr[eb] = td["entry_price"]
    sl_p_arr[eb] = td["sl_price"]
    tp_p_arr[eb] = td["tp_price"]
    exit_p_arr[eb] = td["exit_price"]
    exit_reason_arr[eb] = td["reason"]
    net_pnl_arr[eb] = td["net_pnl"]

df_oos_pred = pd.DataFrame({
    "timestamp": df_oos.index.astype(str),
    "close": np.round(df_oos["close"].values, 3),
    "high": np.round(df_oos["high"].values, 3),
    "low": np.round(df_oos["low"].values, 3),
    "actual_label_y3": y_te,
    "actual_label_name": [("Noise" if y == 0 else ("Buy" if y == 1 else "Sell")) for y in y_te],
    "proba_noise": p27[:, 0], # Presisi float penuh (tanpa pembulatan perusak normalisasi)
    "proba_buy": p27[:, 1],
    "proba_sell": p27[:, 2],
    "prob_margin": np.abs(p27[:, 1] - p27[:, 2]),
    "gk_vol_ratio": np.round(gk_oos, 4),
    "selective_signal": sg_ref27,
    "selective_signal_name": [("BUY" if s == 1 else ("SELL" if s == -1 else "STANDBY")) for s in sg_ref27],
    "is_in_trade": in_trade_arr,
    "trade_side": trade_side_arr,
    "entry_price": entry_p_arr,
    "sl_price": sl_p_arr,
    "tp_price": tp_p_arr,
    "exit_price": exit_p_arr,
    "exit_reason": exit_reason_arr,
    "net_pnl_usd": net_pnl_arr,
})
csv_pred_path = os.path.join(AUDIT_DIR, "OOS_5000_PREDIKSI_DAN_TRANSAKSI_REF27.csv")
df_oos_pred.to_csv(csv_pred_path, index=False)

# Simpan CSV Detail Transaksi Konvensi A dan Konvensi B
df_trades_a = pd.DataFrame(ref27_trade_details_conv_a)
df_trades_a.to_csv(os.path.join(AUDIT_DIR, "OOS_DETAIL_TRANSAKSI_KONVENSI_A.csv"), index=False)

df_trades_b = pd.DataFrame(ref27_trade_details)
df_trades_b.to_csv(os.path.join(AUDIT_DIR, "OOS_DETAIL_TRANSAKSI_KONVENSI_B.csv"), index=False)
df_trades_b.to_csv(os.path.join(AUDIT_DIR, "OOS_DETAIL_EKSEKUSI_TRANSAKSI.csv"), index=False)

# Simpan Model PKL
p27_eval_path = os.path.join(AUDIT_DIR, "model_m15_skripsi_v27_oos_eval.pkl")
joblib.dump(clf_27, p27_eval_path, compress=3)

# Bundle Produksi (Dilatih pada seluruh data historis untuk live forward testing)
full_tr = np.arange(0, n_total - H_MAX)
final_lgb = LGBMClassifier(**P_LGBM_M).fit(Xmat[full_tr], y3[full_tr])
bundle_27 = eng.SingleStageScaleInvBundle(
    model_id="SKRIPSI-V27", ref_id="REF-27", feature_cols=fcols,
    stage1_lgbm=final_lgb, stage1_xgb=None, weights_s1=(1.0, 0.0),
    rr=2.0, margin_thr=0.08, gk_min=0.85, friction=0.35, metadata=metrics_out
)
p27_prod_path = os.path.join(BASE_DIR, "model_m15_skripsi_v27.pkl")
p27_prod_audit = os.path.join(AUDIT_DIR, "model_m15_skripsi_v27.pkl")
joblib.dump(bundle_27, p27_prod_path, compress=3)
joblib.dump(bundle_27, p27_prod_audit, compress=3)

# Hitung SHA-256 Checksum
def get_sha256(filepath):
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()

checksums = {
    "SNAPSHOT_INPUT_CSV": {
        "XAUUSD_M15": {"sha256": get_sha256(os.path.join(DATA_DIR, "XAUUSD_M15_snapshot.csv")), "bytes": os.path.getsize(os.path.join(DATA_DIR, "XAUUSD_M15_snapshot.csv"))},
        "XAUUSD_H1":  {"sha256": get_sha256(os.path.join(DATA_DIR, "XAUUSD_H1_snapshot.csv")), "bytes": os.path.getsize(os.path.join(DATA_DIR, "XAUUSD_H1_snapshot.csv"))},
        "XAUUSD_H4":  {"sha256": get_sha256(os.path.join(DATA_DIR, "XAUUSD_H4_snapshot.csv")), "bytes": os.path.getsize(os.path.join(DATA_DIR, "XAUUSD_H4_snapshot.csv"))},
        "DXY_M15":    {"sha256": get_sha256(os.path.join(DATA_DIR, "DXY_M15_snapshot.csv")), "bytes": os.path.getsize(os.path.join(DATA_DIR, "DXY_M15_snapshot.csv"))},
        "DXY_H1":     {"sha256": get_sha256(os.path.join(DATA_DIR, "DXY_H1_snapshot.csv")), "bytes": os.path.getsize(os.path.join(DATA_DIR, "DXY_H1_snapshot.csv"))},
        "DXY_H4":     {"sha256": get_sha256(os.path.join(DATA_DIR, "DXY_H4_snapshot.csv")), "bytes": os.path.getsize(os.path.join(DATA_DIR, "DXY_H4_snapshot.csv"))},
    },
    "SOURCE_CODE_AND_CONFIG": {
        "REPRODUCE_CANONICAL_REF27_EXPERIMENT.py": {"sha256": get_sha256(__file__), "bytes": os.path.getsize(__file__)},
        "ref25_ref26_engine.py": {"sha256": get_sha256(os.path.join(AUDIT_DIR, "ref25_ref26_engine.py")), "bytes": os.path.getsize(os.path.join(AUDIT_DIR, "ref25_ref26_engine.py"))},
        "real_macro_pipeline.py": {"sha256": get_sha256(os.path.join(AUDIT_DIR, "real_macro_pipeline.py")), "bytes": os.path.getsize(os.path.join(AUDIT_DIR, "real_macro_pipeline.py"))},
        "01_KONFIGURASI_EKSPERIMEN_DAN_DAFTAR_97_FITUR.json": {"sha256": get_sha256(os.path.join(AUDIT_DIR, "01_KONFIGURASI_EKSPERIMEN_DAN_DAFTAR_97_FITUR.json")), "bytes": os.path.getsize(os.path.join(AUDIT_DIR, "01_KONFIGURASI_EKSPERIMEN_DAN_DAFTAR_97_FITUR.json"))},
        "Eksekusi_Otomatis_Trading_Bot.py": {"sha256": get_sha256(os.path.join(AUDIT_DIR, "Eksekusi_Otomatis_Trading_Bot.py")), "bytes": os.path.getsize(os.path.join(AUDIT_DIR, "Eksekusi_Otomatis_Trading_Bot.py"))},
    },
    "OUTPUT_EVIDENCE": {
        "05_KELUARAN_LOG_DAN_TABEL_BAB_IV.json": {"sha256": get_sha256(json_audit_path), "bytes": os.path.getsize(json_audit_path)},
        "OOS_5000_PREDIKSI_DAN_TRANSAKSI_REF27.csv": {"sha256": get_sha256(csv_pred_path), "bytes": os.path.getsize(csv_pred_path)},
        "OOS_DETAIL_EKSEKUSI_TRANSAKSI.csv": {"sha256": get_sha256(os.path.join(AUDIT_DIR, "OOS_DETAIL_EKSEKUSI_TRANSAKSI.csv")), "bytes": os.path.getsize(os.path.join(AUDIT_DIR, "OOS_DETAIL_EKSEKUSI_TRANSAKSI.csv"))},
        "OOS_DETAIL_TRANSAKSI_KONVENSI_A.csv": {"sha256": get_sha256(os.path.join(AUDIT_DIR, "OOS_DETAIL_TRANSAKSI_KONVENSI_A.csv")), "bytes": os.path.getsize(os.path.join(AUDIT_DIR, "OOS_DETAIL_TRANSAKSI_KONVENSI_A.csv"))},
        "OOS_DETAIL_TRANSAKSI_KONVENSI_B.csv": {"sha256": get_sha256(os.path.join(AUDIT_DIR, "OOS_DETAIL_TRANSAKSI_KONVENSI_B.csv")), "bytes": os.path.getsize(os.path.join(AUDIT_DIR, "OOS_DETAIL_TRANSAKSI_KONVENSI_B.csv"))},
        "model_m15_skripsi_v27_oos_eval.pkl": {"sha256": get_sha256(p27_eval_path), "bytes": os.path.getsize(p27_eval_path)},
        "model_m15_skripsi_v27.pkl": {"sha256": get_sha256(p27_prod_audit), "bytes": os.path.getsize(p27_prod_audit)},
    }
}
manifest_path = os.path.join(AUDIT_DIR, "MANIFEST_DAN_CHECKSUM_SHA256.json")
with open(manifest_path, "w", encoding="utf-8") as f:
    json.dump(checksums, f, indent=2)

print("\n=== RINGKASAN RESMI KANONIKAL REF-27 ===")
print(f"Dataset Total    : {n_total} bar")
print(f"Rentang OOS      : {b.index[te_oos[0]]} s/d {b.index[te_oos[-1]]} (5.000 bar)")
print(f"REF-27 Akurasi   : {tabel_4_2[4]['acc']}%")
print(f"REF-27 Macro F1  : {tabel_4_2[4]['f1']}%")
print(f"REF-27 OvR-AUC   : {tabel_4_2[4]['ovr_auc']}")
print(f"REF-27 Dir-AUC   : {tabel_4_2[4]['dir_auc']}")
print(f"REF-27 Log Loss  : {tabel_4_2[4]['log_loss']}")
print(f"Selective Sinyal : {tabel_4_3[3]['signals']} bar (Coverage: {tabel_4_3[3]['cov_pct']}%)")
print(f"Transaksi Nyata  : {tabel_4_3[3]['trades']} trades (Conversion Rate: {tabel_4_3[3]['conversion_rate_pct']}%)")
print(f"Menang / Kalah   : {tabel_4_3[3]['win']} W / {tabel_4_3[3]['loss']} L (Win Rate: {tabel_4_3[3]['wr']}%)")
print(f"Net Profit OOS   : +${tabel_4_3[3]['pnl']}")
print(f"Profit Factor    : {tabel_4_3[3]['pf']}")
print(f"Max Drawdown     : ${tabel_4_3[3]['dd']}")
print(f"Waktu eksekusi   : {time.time()-t0:.1f}s")
