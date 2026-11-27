import os, sys, time, warnings
BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
os.chdir(BASE_DIR)

import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
import ref25_ref26_engine as eng

warnings.filterwarnings("ignore")
np.random.seed(42)

print("=== MEMULAI RETRAINING SOLUSI 2: REGIME-ADAPTIVE TRIPLE BARRIER ===")
assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe")
to_df = lambda r: pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
df_m15_raw = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M15, 0, 45000))
df_h1_raw  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H1,  0, 25000))
df_h4_raw  = to_df(mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_H4,  0, 10000))
df_dxy_m15 = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_M15, 0, 45000))
df_dxy_h1  = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_H1,  0, 25000))
df_dxy_h4  = to_df(mt5.copy_rates_from_pos("DXY",    mt5.TIMEFRAME_H4,  0, 10000))
mt5.shutdown()

df_m15 = df_m15_raw[df_m15_raw.index <= df_m15_raw.index[-2]].copy()
df_m15 = df_m15[df_m15.index >= max(df_m15.index[0], df_dxy_m15.index[0])]
dxy_al = pd.merge_asof(
    pd.DataFrame({"time": df_m15.index}).sort_values("time"),
    df_dxy_m15.rename_axis("dt").reset_index().sort_values("dt"),
    left_on="time", right_on="dt", direction="backward"
).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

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
oo_i = n_total - 5000
tr_oos = np.arange(0, oo_i - 96)
te_oos = np.arange(oo_i, n_total)
cl_all = b["close"].values.astype(float)
hi_all = b["high"].values.astype(float)
lo_all = b["low"].values.astype(float)
gk_all = b["GK_Vol_Ratio"].values

# LABELING ADAPTIF:
# Jika GK_Vol_Ratio < 0.85 (pasar konsolidasi / chop): target RR dibuat simetris 1.2x agar peluang sideways diambil!
# Jika GK_Vol_Ratio >= 0.85 (pasar ekspansi tren): target RR dibiarkan 2.0x agar cuan tren maksimal!
rr_adaptive = np.where(gk_all < 0.85, 1.2, 2.0)
tb_adapt = np.maximum(zb * rr_adaptive, 1.0 * atr_u)
ts_adapt = np.maximum(zs * rr_adaptive, 1.0 * atr_u)

H_MAX = 48
y3_adapt = np.zeros(n_total, dtype=int)
for i in range(n_total - H_MAX):
    c0 = cl_all[i]; bh = 0; bk = 9999; sh = 0; sk = 9999
    for k in range(1, H_MAX + 1):
        if lo_all[i + k] <= c0 - zb[i]: bh = -1; bk = k; break
        if hi_all[i + k] >= c0 + tb_adapt[i]: bh =  1; bk = k; break
    for k in range(1, H_MAX + 1):
        if hi_all[i + k] >= c0 + zs[i]: sh = -1; sk = k; break
        if lo_all[i + k] <= c0 - ts_adapt[i]: sh =  1; sk = k; break
    if bh == 1 and sh != 1: y3_adapt[i] = 1
    elif sh == 1 and bh != 1: y3_adapt[i] = 2
    elif bh == 1 and sh == 1: y3_adapt[i] = 1 if bk <= sk else 2

print(f"Distribusi label baru: Noise(0)={np.sum(y3_adapt==0)}, Buy(1)={np.sum(y3_adapt==1)}, Sell(2)={np.sum(y3_adapt==2)}")

# Latih LightGBM Adaptif
X_tr = b.iloc[tr_oos][fcols].values
y_tr = y3_adapt[tr_oos]

clf_adapt = LGBMClassifier(
    n_estimators=400, learning_rate=0.03, num_leaves=24, max_depth=5,
    min_child_samples=40, subsample=0.8, colsample_bytree=0.8,
    random_state=42, n_jobs=4, verbose=-1
)
clf_adapt.fit(X_tr, y_tr)

# Evaluasi pada OOS 5.000 Candle
X_te = b.iloc[te_oos][fcols].values
y_te = y3_adapt[te_oos]
probs_te = clf_adapt.predict_proba(X_te)
p_buy_te = probs_te[:, 1]
p_sell_te = probs_te[:, 2]

# Simulasi Backtest OOS 5.000 candle
sig_te = np.zeros(len(te_oos), dtype=int)
for j in range(len(te_oos)):
    pb = p_buy_te[j]
    ps = p_sell_te[j]
    if (pb - ps) >= 0.08:
        sig_te[j] = 1
    elif (ps - pb) >= 0.08:
        sig_te[j] = -1

# Hitung trade OOS
trades_oos = []
i = 0
while i < len(te_oos) - H_MAX:
    s = sig_te[i]
    if s != 0:
        idx_global = te_oos[i]
        c0 = cl_all[idx_global]
        sl_u = zb[idx_global] if s == 1 else zs[idx_global]
        tp_u = tb_adapt[idx_global] if s == 1 else ts_adapt[idx_global]
        
        outcome = 0.0
        dur = H_MAX
        for k in range(1, H_MAX + 1):
            cur_hi = hi_all[idx_global + k]
            cur_lo = lo_all[idx_global + k]
            if s == 1:
                if cur_lo <= c0 - sl_u:
                    outcome = -sl_u
                    dur = k
                    break
                if cur_hi >= c0 + tp_u:
                    outcome = tp_u
                    dur = k
                    break
            else:
                if cur_hi >= c0 + sl_u:
                    outcome = -sl_u
                    dur = k
                    break
                if cur_lo <= c0 - tp_u:
                    outcome = tp_u
                    dur = k
                    break
        trades_oos.append({
            'outcome': outcome,
            'pnl': outcome, # 0.01 lot
            'is_win': outcome > 0,
            'dur': dur
        })
        i += max(1, dur)
    else:
        i += 1

df_tr_oos = pd.DataFrame(trades_oos)
n_tr = len(df_tr_oos)
w_tr = len(df_tr_oos[df_tr_oos['is_win']])
l_tr = n_tr - w_tr
wr_oos = w_tr / n_tr * 100
pnl_oos = df_tr_oos['pnl'].sum()
gross_win = df_tr_oos[df_tr_oos['pnl'] > 0]['pnl'].sum()
gross_loss = abs(df_tr_oos[df_tr_oos['pnl'] < 0]['pnl'].sum())
pf_oos = gross_win / gross_loss if gross_loss > 0 else 99.0

# Hitung Max Drawdown OOS
cum = df_tr_oos['pnl'].cumsum()
peak = cum.cummax()
dd = peak - cum
max_dd_oos = dd.max()

print("\n" + "="*75)
print("  HASIL BENCHMARK MODEL SOLUSI 2 (RETRAINED REGIME-ADAPTIVE):")
print("="*75)
print(f"Dataset: OOS 5.000 Candle M15 (September - November 2026)")
print(f"Total Trade: {n_tr} Trades")
print(f"Win Rate: {wr_oos:.2f}% ({w_tr} Menang / {l_tr} Kalah)")
print(f"Net PnL: ${pnl_oos:+.2f} USD")
print(f"Profit Factor: {pf_oos:.2f}")
print(f"Max Drawdown: ${max_dd_oos:.2f} USD")
print("="*75)
