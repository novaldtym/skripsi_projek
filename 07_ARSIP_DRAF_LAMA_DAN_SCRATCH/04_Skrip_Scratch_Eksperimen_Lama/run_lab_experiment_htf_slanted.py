import os, sys, json, time, warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score, log_loss

AUDIT_DIR = r"d:\SKRIPSI INFORMATIKA\02_AUDIT_EKSPERIMEN_REF27"
DATA_DIR  = os.path.join(AUDIT_DIR, "DATASET_SNAPSHOT_RAW")
BASE_DIR  = r"d:\SKRIPSI INFORMATIKA"

sys.path.insert(0, AUDIT_DIR)
sys.path.insert(0, BASE_DIR)
import ref25_ref26_engine as eng
import real_macro_pipeline as rmp

print("=== MEMULAI EKSPERIMEN LAB: MULTI-TIMEFRAME SLANTED CHANNEL ===")
t0 = time.time()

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

# 1. Ekstraksi Fitur Dasar 97F Kanonikal
b_all, fcols97, zb_all, zs_all, atr_all = eng.extract_ref27_ref28_features(
    df_m15, df_h1=df_h1_raw, df_h4=df_h4_raw,
    df_dxy=dxy_al, df_dxy_h1=df_dxy_h1, df_dxy_h4=df_dxy_h4
)

# 2. Ekstraksi Geometri Kanal H1 Kausal Zero-Leakage (Window 48 Jam)
print("Mengekstraksi fitur H1 Slanted Ray Kanal Miring...")
df_h1_slanted = rmp.extract_slanted_ray_features(df_h1_raw.copy(), window=48)
h1_shifted = df_h1_slanted[["Dist_Projected_Upper", "Dist_Projected_Lower", "Slanted_Position", "Slanted_Slope_ATR"]].shift(1).copy()
h1_shifted.columns = ["H1_Dist_Proj_Upper", "H1_Dist_Proj_Lower", "H1_Slanted_Position", "H1_Slanted_Slope"]

m15_times = pd.DataFrame({"time": b_all.index}).sort_values("time")
h1_al = pd.merge_asof(
    m15_times,
    h1_shifted.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time").fillna(0.0)

b_all["H1_Dist_Proj_Upper"] = h1_al["H1_Dist_Proj_Upper"].values
b_all["H1_Dist_Proj_Lower"] = h1_al["H1_Dist_Proj_Lower"].values
b_all["H1_Slanted_Position"] = h1_al["H1_Slanted_Position"].values
b_all["H1_Slanted_Slope"] = h1_al["H1_Slanted_Slope"].values

# Fitur Interaksi Multiskala: Deteksi Jebakan Atap H1 saat M15 Mengira di Lantai
b_all["Macro_Roof_Micro_Floor_Trap"] = np.where(
    (b_all["H1_Slanted_Position"] > 0.70) & (b_all["Slanted_Position"] < 0.30), 1.0, 0.0
)

new_geom_cols = ["H1_Dist_Proj_Upper", "H1_Dist_Proj_Lower", "H1_Slanted_Position", "H1_Slanted_Slope", "Macro_Roof_Micro_Floor_Trap"]
fcols_upgraded = fcols97 + new_geom_cols

mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
b = b_all.iloc[mid24_i:].copy()
zb = zb_all[mid24_i:].copy()
zs = zs_all[mid24_i:].copy()
atr_u = atr_all[mid24_i:].copy()

n_total = len(b)
H_MAX = 48
oo_i = n_total - 5000 - H_MAX
te_oos = np.arange(oo_i, oo_i + 5000)
tr_end = oo_i - 96
tr_idx = np.arange(0, tr_end)

df_prices_ext = b.iloc[oo_i : n_total].copy()
c_ext = df_prices_ext["close"].values
h_ext = df_prices_ext["high"].values
l_ext = df_prices_ext["low"].values
n_p = len(c_ext)

# Labels R:R 1:2.0 Path-Dependent Triple Barrier (H=48)
tb = np.maximum(zb * 2.0, 1.0 * atr_u)
ts = np.maximum(zs * 2.0, 1.0 * atr_u)
y3 = np.zeros(n_total, dtype=int)
for i in range(n_total - H_MAX):
    c0 = b["close"].values[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
    for k in range(1, H_MAX + 1):
        if b["low"].values[i + k] <= c0 - zb[i]: bh = -1; bk = k; break
        if b["high"].values[i + k] >= c0 + tb[i]: bh =  1; bk = k; break
    for k in range(1, H_MAX + 1):
        if b["high"].values[i + k] >= c0 + zs[i]: sh = -1; sk = k; break
        if b["low"].values[i + k] <= c0 - ts[i]: sh =  1; sk = k; break
    if bh == 1 and sh != 1: y3[i] = 1
    elif sh == 1 and bh != 1: y3[i] = 2
    elif bh == 1 and sh == 1: y3[i] = 1 if bk <= sk else 2

y_tr = y3[tr_idx]
y_te = y3[te_oos]

P_LGBM_M = dict(objective="multiclass", num_class=3, n_estimators=220, learning_rate=0.025,
                max_depth=4, num_leaves=16, min_child_samples=70, subsample=0.8, subsample_freq=1,
                colsample_bytree=0.6, reg_alpha=2.0, reg_lambda=6.0, min_split_gain=0.02, n_jobs=-1, verbose=-1, random_state=42)

# Training Model 1: BASELINE 97F
print("\nMelatih Model Baseline REF-27 (97 Fitur)...")
clf_base = LGBMClassifier(**P_LGBM_M).fit(b[fcols97].iloc[tr_idx].values, y_tr)
p_base = clf_base.predict_proba(b[fcols97].iloc[te_oos].values)

# Training Model 2: UPGRADED 102F (Multi-Scale Geometric Channel)
print("Melatih Model Challenger REF-27+HTF (102 Fitur: +5 Fitur Geometri H1)...")
clf_up = LGBMClassifier(**P_LGBM_M).fit(b[fcols_upgraded].iloc[tr_idx].values, y_tr)
p_up = clf_up.predict_proba(b[fcols_upgraded].iloc[te_oos].values)

# Feature Importance of New Features
imp_up = pd.Series(clf_up.feature_importances_, index=fcols_upgraded).sort_values(ascending=False)
print("\nTop 15 Feature Importances (Model 102F):")
print(imp_up.head(15))
print("\nRanking Fitur Geometri H1 Baru:")
for f in new_geom_cols:
    rank = list(imp_up.index).index(f) + 1
    print(f"  - {f}: Splits={imp_up[f]} (Rank {rank} dari {len(fcols_upgraded)})")

# Evaluasi OOS Simulasi Finansial
zb_oos = zb[te_oos]
zs_oos = zs[te_oos]
gk_oos = b["GK_Vol_Ratio"].iloc[te_oos].values
atr_oos = (b["ATR_Pct"].iloc[te_oos].values * b["close"].iloc[te_oos].values)

def simulate_strategy(p3, label, margin=0.08, gk_min=0.70, rr=2.0):
    p_buy = p3[:, 1]; p_sell = p3[:, 2]
    sig = np.where((p_buy - p_sell >= margin) & (gk_oos >= gk_min), 1,
          np.where((p_sell - p_buy >= margin) & (gk_oos >= gk_min), -1, 0))
    trades = []
    i = 0; n = len(sig); friction = 0.35
    while i < n:
        if sig[i] == 0: i += 1; continue
        s = int(sig[i]); en = c_ext[i]
        cur_atr = max(float(atr_oos[i]), 2.50)
        sl_d = float(zb_oos[i]) if s == 1 else float(zs_oos[i])
        tp_d = max(sl_d * rr, 1.0 * cur_atr)
        sl_p = en - sl_d if s == 1 else en + sl_d
        tp_p = en + tp_d if s == 1 else en - tp_d
        res = 0.0; ex_b = -1
        if s == 1:
            if l_ext[i] <= sl_p: res = -sl_d; ex_b = i
        else:
            if h_ext[i] >= sl_p: res = -sl_d; ex_b = i
        if ex_b == -1:
            for k in range(i + 1, min(i + 49, n_p)):
                if s == 1:
                    if l_ext[k] <= sl_p: res = -sl_d; ex_b = k; break
                    if h_ext[k] >= tp_p: res =  tp_d; ex_b = k; break
                else:
                    if h_ext[k] >= sl_p: res = -sl_d; ex_b = k; break
                    if l_ext[k] <= tp_p: res =  tp_d; ex_b = k; break # wait, tp_d or tp_p? tp_p!
        if ex_b == -1:
            ex_b = min(i + 48, n_p - 1)
            res = (c_ext[ex_b] - en) if s == 1 else (en - c_ext[ex_b])
        trades.append(res - friction)
        i = ex_b + 1
    tr = np.array(trades)
    w = (tr > 0).sum(); l = (tr <= 0).sum()
    wr = w / len(tr) * 100 if len(tr) > 0 else 0
    pnl = tr.sum()
    gross_w = tr[tr > 0].sum() if (tr > 0).any() else 0.0
    gross_l = -tr[tr <= 0].sum() if (tr <= 0).any() else 1.0
    pf = gross_w / gross_l
    eq = np.cumsum(tr); pk = np.maximum.accumulate(np.insert(eq, 0, 0))[1:]
    dd = float(np.max(np.maximum(0, pk - eq))) if len(tr) > 0 else 0
    return dict(label=label, trades=len(tr), win=w, loss=l, wr=wr, pnl=pnl, pf=pf, dd=dd)

print("\n=== HASIL PERBANDINGAN BENCHMARK OOS 5.000 BAR ===")
res_base_skripsi = simulate_strategy(p_base, "BASELINE REF-27 (Skripsi R:R 1:2.0)", margin=0.08, gk_min=0.70, rr=2.0)
res_up_skripsi   = simulate_strategy(p_up,   "UPGRADED 102F (Skripsi R:R 1:2.0)", margin=0.08, gk_min=0.70, rr=2.0)

res_base_pro = simulate_strategy(p_base, "BASELINE REF-27 (PRO R:R 1:2.2)", margin=0.07, gk_min=0.00, rr=2.2)
res_up_pro   = simulate_strategy(p_up,   "UPGRADED 102F (PRO R:R 1:2.2)", margin=0.07, gk_min=0.00, rr=2.2)

df_comp = pd.DataFrame([res_base_skripsi, res_up_skripsi, res_base_pro, res_up_pro])
print(df_comp.to_string(index=False))

# Simpan model challenger untuk pengujian live candle 19 Nov
joblib.dump(clf_up, os.path.join(BASE_DIR, "scratch", "model_lab_test_102f.pkl"))
print("\nModel lab berhasil disimpan ke scratch/model_lab_test_102f.pkl")
print(f"Total waktu eksperimen: {time.time() - t0:.1f} detik")
