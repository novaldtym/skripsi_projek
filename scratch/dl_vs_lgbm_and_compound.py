# -*- coding: utf-8 -*-
"""
Empirical Proof on Exact XAUUSD 117F 20K OOS:
  1. Pure LightGBM Binary (PRO-V30-117F) vs Deep Learning (PyTorch MLP & GRU Sequence Net)
  2. Retail $500 Account Compounding Simulation (0.01 lot base -> step-up lot scaling)
"""
import sys, time, warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import MetaTrader5 as mt5
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import TensorDataset, DataLoader
from sklearn.preprocessing import RobustScaler
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
import ref29_pro_engine as r29
from scratch.design_and_benchmark_v30 import (
    fetch_rates, extract_v30_extra_12, make_bin_labels, sim_window, P_BIN
)

torch.manual_seed(42)
np.random.seed(42)
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print("PyTorch device:", device, "| version:", torch.__version__, flush=True)

class TabularMLP(nn.Module):
    def __init__(self, in_dim):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(in_dim, 128), nn.BatchNorm1d(128), nn.SiLU(), nn.Dropout(0.35),
            nn.Linear(128, 64), nn.BatchNorm1d(64), nn.SiLU(), nn.Dropout(0.30),
            nn.Linear(64, 32), nn.SiLU(),
            nn.Linear(32, 2),
        )
    def forward(self, x):
        return self.net(x)

class SequenceGRU(nn.Module):
    def __init__(self, in_dim):
        super().__init__()
        self.proj = nn.Linear(in_dim, 64)
        self.gru = nn.GRU(64, 48, num_layers=1, batch_first=True)
        self.head = nn.Sequential(nn.Dropout(0.30), nn.Linear(48, 2))
    def forward(self, x_seq):
        z = torch.relu(self.proj(x_seq))
        out, _ = self.gru(z)
        return self.head(out[:, -1, :])

def fit_mlp(X_tr, yb_tr, ys_tr, X_te, epochs=12):
    sc = RobustScaler()
    Xtr_s = np.clip(sc.fit_transform(X_tr), -6.0, 6.0)
    Xte_s = np.clip(sc.transform(X_te), -6.0, 6.0)
    Y_tr = np.column_stack([yb_tr, ys_tr]).astype(np.float32)
    ds = TensorDataset(torch.tensor(Xtr_s, dtype=torch.float32), torch.tensor(Y_tr))
    dl = DataLoader(ds, batch_size=512, shuffle=True)
    m = TabularMLP(X_tr.shape[1]).to(device)
    opt = torch.optim.AdamW(m.parameters(), lr=1e-3, weight_decay=1e-3)
    loss_fn = nn.BCEWithLogitsLoss()
    m.train()
    for _ in range(epochs):
        for xb, ybatch in dl:
            xb, ybatch = xb.to(device), ybatch.to(device)
            opt.zero_grad(); loss = loss_fn(m(xb), ybatch); loss.backward(); opt.step()
    m.eval()
    with torch.no_grad():
        pr = torch.sigmoid(m(torch.tensor(Xte_s, dtype=torch.float32, device=device))).cpu().numpy()
    return pr[:, 0], pr[:, 1]

def fit_gru(X_all, tr_idx, te_idx, yb, ys, seq_len=12, epochs=8):
    sc = RobustScaler()
    sc.fit(X_all[tr_idx])
    Xs = np.clip(sc.transform(X_all), -6.0, 6.0).astype(np.float32)
    def make_seq(idxs):
        arr = np.zeros((len(idxs), seq_len, Xs.shape[1]), dtype=np.float32)
        for k, ix in enumerate(idxs):
            s0 = max(0, ix - seq_len + 1)
            sl = Xs[s0:ix + 1]
            arr[k, -len(sl):, :] = sl
        return arr
    # subsample every 2nd bar in train for fast clean epoch pass
    tr_sub = tr_idx[tr_idx >= seq_len][::2]
    Xseq_tr = make_seq(tr_sub)
    Y_tr = np.column_stack([yb[tr_sub], ys[tr_sub]]).astype(np.float32)
    dl = DataLoader(TensorDataset(torch.tensor(Xseq_tr), torch.tensor(Y_tr)), batch_size=256, shuffle=True)
    m = SequenceGRU(Xs.shape[1]).to(device)
    opt = torch.optim.AdamW(m.parameters(), lr=1e-3, weight_decay=1e-3)
    loss_fn = nn.BCEWithLogitsLoss()
    m.train()
    for _ in range(epochs):
        for xb, ybatch in dl:
            xb, ybatch = xb.to(device), ybatch.to(device)
            opt.zero_grad(); loss = loss_fn(m(xb), ybatch); loss.backward(); opt.step()
    m.eval()
    Xseq_te = make_seq(te_idx)
    with torch.no_grad():
        pr = torch.sigmoid(m(torch.tensor(Xseq_te, device=device))).cpu().numpy()
    return pr[:, 0], pr[:, 1]

t0 = time.time()
assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
for s in ["XAUUSD", "DXY"]: mt5.symbol_select(s, True)
m_m15 = fetch_rates("XAUUSD", mt5.TIMEFRAME_M15, 75000)
m_h1  = fetch_rates("XAUUSD", mt5.TIMEFRAME_H1, 35000)
m_h4  = fetch_rates("XAUUSD", mt5.TIMEFRAME_H4, 12000)
m_dm15 = fetch_rates("DXY", mt5.TIMEFRAME_M15, 75000)
m_dh1  = fetch_rates("DXY", mt5.TIMEFRAME_H1, 35000)
m_dh4  = fetch_rates("DXY", mt5.TIMEFRAME_H4, 12000)
mt5.shutdown()

df_m15 = m_m15[m_m15.index <= m_m15.index[-2]].copy()
df_m15 = df_m15[df_m15.index >= max(df_m15.index[0], m_dm15.index[0])]
dxy_al = pd.merge_asof(
    pd.DataFrame({"time": df_m15.index}).sort_values("time"),
    m_dm15.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward",
).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

b_all, f113, sb_all, ss_all, atr_all = r29.extract_ref29_113_features(
    df_m15, df_h1=m_h1, df_h4=m_h4, df_dxy=dxy_al, df_dxy_h1=m_dh1, df_dxy_h4=m_dh4
)
v30 = extract_v30_extra_12(b_all)
for k, v in v30.items():
    b_all[k] = np.nan_to_num(np.asarray(v, dtype=float), nan=0.0, posinf=0.0, neginf=0.0)
or_cols = ["V30_Dist_LDN_OR_Hi", "V30_Dist_LDN_OR_Lo", "V30_Dist_NY_OR_Hi", "V30_Dist_NY_OR_Lo"]
f117 = f113 + or_cols

std_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
b = b_all.iloc[std_i:].copy()
sb_b1 = sb_all[std_i:].astype(float); ss_b1 = ss_all[std_i:].astype(float); atr_u = atr_all[std_i:].astype(float)
sep06_i = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
folds = [("F1", sep06_i-15000, sep06_i-10000), ("F2", sep06_i-10000, sep06_i-5000), ("F3", sep06_i-5000, sep06_i), ("F4", sep06_i, sep06_i+5000)]

cl = b["close"].values.astype(float); op = b["open"].values.astype(float)
hi = b["high"].values.astype(float); lo = b["low"].values.astype(float)
hi_sh = np.maximum(op, cl) + 1.5 * np.maximum(0.0, hi - np.maximum(op, cl))
lo_sh = np.minimum(op, cl) - 1.5 * np.maximum(0.0, np.minimum(op, cl) - lo)
zb_v27 = b["Zone_SL_Buy_USD_V27"].values.astype(float); zs_v27 = b["Zone_SL_Sell_USD_V27"].values.astype(float)
vr_arr = b["VarRatio_4_16"].values.astype(float); mtf_arr = b["MTF_Trend_Align"].values.astype(float); gk_arr = b["GK_Vol_Ratio"].values.astype(float)
tb_b1 = np.maximum(sb_b1 * 1.5, atr_u); ts_b1 = np.maximum(ss_b1 * 1.5, atr_u)
yb, ys = make_bin_labels(cl, hi, lo, sb_b1, ss_b1, tb_b1, ts_b1)
X117 = b[f117].values.astype(float)

def eval_model_family(name, kind):
    t_s = time.time()
    fp = []; nets = []; tot_tr = tot_tp = 0
    for fn, fs, fe in folds:
        tr = np.arange(0, fs - 96); te = np.arange(fs, fe)
        if kind == "lgbm":
            cb = LGBMClassifier(**P_BIN).fit(X117[tr], yb[tr])
            cs = LGBMClassifier(**P_BIN).fit(X117[tr], ys[tr])
            pb, ps = cb.predict_proba(X117[te])[:, 1], cs.predict_proba(X117[te])[:, 1]
        elif kind == "mlp":
            pb, ps = fit_mlp(X117[tr], yb[tr], ys[tr], X117[te], epochs=12)
        else:
            pb, ps = fit_gru(X117, tr, te, yb, ys, seq_len=12, epochs=8)
        r = sim_window(te, pb, ps, cl, hi, lo, hi_sh, lo_sh, zb_v27, zs_v27, atr_u, vr_arr, mtf_arr, gk_arr, b.index)
        fp.append(r["PnL"]); nets.append(r["nets"]); tot_tr += r["Tr"]; tot_tp += round(r["Tr"]*r["WR"]/100.0)
    cat = np.concatenate(nets)
    eq = np.cumsum(cat); pk = np.maximum(0.0, np.maximum.accumulate(eq))
    dd = float(np.max(np.maximum(0.0, pk - eq)))
    gw = float(cat[cat > 0].sum()); gl = float(-cat[cat <= 0].sum())
    pf = round(gw / max(gl, 1e-9), 2); wr = round(100.0 * tot_tp / max(tot_tr, 1), 2)
    print(f"{name:28s} | Tr={tot_tr:4d} WR={wr:5.2f}% PnL=${cat.sum():+8.2f} PF={pf:4.2f} DD=${dd:7.2f} Folds={sum(1 for x in fp if x>0)}/4 {[round(x,1) for x in fp]} | time={time.time()-t_s:.1f}s", flush=True)
    return cat

nets_lgb = eval_model_family("LightGBM (PRO-V30-117F)", "lgbm")
nets_mlp = eval_model_family("Deep Learning MLP (PyTorch)", "mlp")
nets_gru = eval_model_family("Deep Learning GRU (Seq12)", "gru")

# Compounding Simulation for $500 retail capital on PRO-V30-117F
print("\n--- [$500 Retail Compounding Check on 20K OOS (~10.5 months, PRO-V30-117F)] ---", flush=True)
for lbl, step_mode in [
    ("Flat 0.01 lot (tanpa compounding)", "flat"),
    ("Compounding Konservatif (0.01 per $750 equity)", "c750"),
    ("Compounding Moderat (0.01 per $500 equity)", "c500"),
]:
    eq = 500.0; pk = 500.0; mdd_pct = 0.0; blown = False
    for r in nets_lgb:
        if step_mode == "flat":
            lot_mult = 1.0
        elif step_mode == "c750":
            lot_mult = max(1, int(eq // 750.0))
        else:
            lot_mult = max(1, int(eq // 500.0))
        eq += r * lot_mult
        if eq > pk: pk = eq
        dd_p = 100.0 * (pk - eq) / max(pk, 1e-6)
        if dd_p > mdd_pct: mdd_pct = dd_p
        if eq <= 50.0: blown = True; break
    print(f"  {lbl:48s} | End=${eq:8.2f} (Return {((eq-500)/500)*100:+6.1f}%) | MaxDD={mdd_pct:5.1f}% | Blown={blown}", flush=True)
