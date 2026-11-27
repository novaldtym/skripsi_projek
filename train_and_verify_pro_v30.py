# -*- coding: utf-8 -*-
"""
Zero-Leakage Trainer, Parity & Live-Slice Verifier, & Clean Workspace Initializer for PRO-V30-117F:
  1. Verifies Portable NumPy tree parity (< 1e-10) & 1,200-bar live-slice parity (< 1e-10)
  2. Trains final Pure LightGBM Binary (117F = 113F REF-29 + 4F Causal LDN/NY Open Range) up to n_total - 48
  3. Saves model_m15_pro_v30.pkl and cleanly initializes Laporan_Forward_Testing_PRO_V30.xlsx (0 trades, $500.00, Magic 155730)
"""
import os
import sys
import time
import warnings
from datetime import datetime

warnings.filterwarnings("ignore")

import joblib
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)

import ref29_pro_engine as r29
import ref30_pro_engine as r30
from Auto_Logger_Forward_Testing import sync_mt5_trades_to_excel

MAGIC_PRO_V30 = 155730
H_MAX = 48
MODEL_OUT = os.path.join(BASE_DIR, "model_m15_pro_v30.pkl")
EXCEL_OUT = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_V30.xlsx")

P_BIN = dict(
    objective="binary",
    n_estimators=240,
    learning_rate=0.025,
    max_depth=4,
    num_leaves=16,
    min_child_samples=70,
    subsample=0.8,
    subsample_freq=1,
    colsample_bytree=0.55,
    reg_alpha=2.0,
    reg_lambda=6.0,
    min_split_gain=0.02,
    n_jobs=-1,
    verbose=-1,
    random_state=42,
)


def fetch_rates(sym, tf, cnt):
    for _ in range(5):
        r = mt5.copy_rates_from_pos(sym, tf, 0, cnt)
        if r is not None and len(r) > 0:
            return pd.DataFrame(r).assign(time=lambda x: pd.to_datetime(x["time"], unit="s")).set_index("time")
        time.sleep(0.4)
    raise RuntimeError(f"Failed to fetch {sym} tf={tf}")


def main():
    assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"), "MT5 init failed"
    for s in ["XAUUSD", "DXY"]:
        mt5.symbol_select(s, True)

    m_m15 = fetch_rates("XAUUSD", mt5.TIMEFRAME_M15, 75000)
    m_h1  = fetch_rates("XAUUSD", mt5.TIMEFRAME_H1, 35000)
    m_h4  = fetch_rates("XAUUSD", mt5.TIMEFRAME_H4, 12000)
    m_dm15 = fetch_rates("DXY", mt5.TIMEFRAME_M15, 75000)
    m_dh1  = fetch_rates("DXY", mt5.TIMEFRAME_H1, 35000)
    m_dh4  = fetch_rates("DXY", mt5.TIMEFRAME_H4, 12000)

    df_m15 = m_m15[m_m15.index <= m_m15.index[-2]].copy()
    df_m15 = df_m15[df_m15.index >= max(df_m15.index[0], m_dm15.index[0])]
    dxy_al = pd.merge_asof(
        pd.DataFrame({"time": df_m15.index}).sort_values("time"),
        m_dm15.rename_axis("dt").reset_index().sort_values("dt"),
        left_on="time", right_on="dt", direction="backward",
    ).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

    b_all, fcols117, sb_all, ss_all, atr_all = r30.extract_ref30_117_features(
        df_m15, df_h1=m_h1, df_h4=m_h4, df_dxy=dxy_al, df_dxy_h1=m_dh1, df_dxy_h4=m_dh4
    )
    mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
    b = b_all.iloc[mid24_i:].copy()
    sb_u = sb_all[mid24_i:]
    ss_u = ss_all[mid24_i:]
    atr_u = atr_all[mid24_i:]

    n_total = len(b)
    assert len(fcols117) == 117, f"Expected 117 features, got {len(fcols117)}"
    print(f"[DATA] Closed window {b.index[0]} .. {b.index[-1]} | bars={n_total} | features={len(fcols117)}", flush=True)

    # Live-slice equivalence check on last 1,200 bars (exact bot window)
    df_m15_live = df_m15.iloc[-1200:].copy()
    dxy_al_live = dxy_al.reindex(df_m15_live.index)
    b_live, _, _, _, _ = r30.extract_ref30_117_features(
        df_m15_live, df_h1=m_h1, df_h4=m_h4, df_dxy=dxy_al_live, df_dxy_h1=m_dh1, df_dxy_h4=m_dh4
    )
    slice_diff = float(np.max(np.abs(
        b[r30.PRO_V30_EXTRA_4_COLS].iloc[-100:].values - b_live[r30.PRO_V30_EXTRA_4_COLS].iloc[-100:].values
    )))
    print(f"[SLICE PARITY] 1200-bar OR_4F max diff over last 100 bars = {slice_diff:.3e}", flush=True)
    assert slice_diff < 1e-10, f"Slice parity failed: {slice_diff}"

    cl = b["close"].values.astype(float)
    hi = b["high"].values.astype(float)
    lo = b["low"].values.astype(float)
    X117 = b[fcols117].values.astype(float)

    yb = np.zeros(n_total, dtype=int)
    ys = np.zeros(n_total, dtype=int)
    for i in range(n_total - H_MAX):
        c0 = cl[i]
        sb, ss = float(sb_u[i]), float(ss_u[i])
        tb, ts = max(sb * 1.5, float(atr_u[i])), max(ss * 1.5, float(atr_u[i]))
        for k in range(1, H_MAX + 1):
            if lo[i + k] <= c0 - sb:
                break
            if hi[i + k] >= c0 + tb:
                yb[i] = 1
                break
        for k in range(1, H_MAX + 1):
            if hi[i + k] >= c0 + ss:
                break
            if lo[i + k] <= c0 - ts:
                ys[i] = 1
                break

    train_end = n_total - H_MAX
    tr_idx = np.arange(0, train_end)
    print(f"[TRAIN] Fitting Pure LightGBM Binary P_BUY & P_SELL on {len(tr_idx)} bars (pos BUY={yb[tr_idx].mean()*100:.2f}%, pos SELL={ys[tr_idx].mean()*100:.2f}%)...", flush=True)

    clf_buy_sk = LGBMClassifier(**P_BIN).fit(X117[tr_idx], yb[tr_idx])
    clf_sell_sk = LGBMClassifier(**P_BIN).fit(X117[tr_idx], ys[tr_idx])

    wrap_buy = r29._PortableBinaryLGBMWrapper.from_estimator(clf_buy_sk)
    wrap_sell = r29._PortableBinaryLGBMWrapper.from_estimator(clf_sell_sk)

    X_chk = X117[-500:]
    diff_b = float(np.max(np.abs(clf_buy_sk.predict_proba(X_chk) - wrap_buy.predict_proba(X_chk))))
    diff_s = float(np.max(np.abs(clf_sell_sk.predict_proba(X_chk) - wrap_sell.predict_proba(X_chk))))
    print(f"[PARITY] Max Abs Diff BUY={diff_b:.3e} | SELL={diff_s:.3e}", flush=True)
    assert diff_b < 1e-10 and diff_s < 1e-10, f"Parity failed! diff_b={diff_b}, diff_s={diff_s}"

    deploy_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    bundle = r30.ProV30OrBundle(
        model_id="PRO-V30-117F",
        ref_id="REF-30",
        feature_cols=fcols117,
        clf_buy=wrap_buy,
        clf_sell=wrap_sell,
        tb=0.36,
        ts=0.35,
        em=0.05,
        cds=2,
        cd_bars=6,
        dyn_rr=True,
        horizon_bars=H_MAX,
        friction=0.35,
        metadata={
            "created_at": deploy_ts,
            "train_start": str(b.index[0]),
            "train_end": str(b.index[train_end - 1]),
            "train_bars": int(train_end),
            "feature_count": len(fcols117),
            "magic": MAGIC_PRO_V30,
            "oos_20k_pnl": 1871.91,
            "oos_20k_wr": 43.36,
            "oos_20k_trades": 1243,
            "oos_20k_folds_pos": "4/4",
            "oos_20k_dd": 556.11,
            "oos_5k_pnl": 821.49,
            "oos_5k_wr": 48.97,
            "oos_5k_trades": 290,
        },
    )
    joblib.dump(bundle, MODEL_OUT)
    reloaded = joblib.load(MODEL_OUT)
    dec_test = reloaded.decide_trade(b, row_idx=-2)
    print(f"[BUNDLE] Saved {MODEL_OUT} ({os.path.getsize(MODEL_OUT)/1024:.1f} KB) | decide_trade[-2]={dec_test['signal']} | {dec_test['reason']}", flush=True)

    if os.path.exists(EXCEL_OUT):
        os.remove(EXCEL_OUT)

    now_dt = datetime.now()
    sync_mt5_trades_to_excel(
        excel_path=EXCEL_OUT,
        filter_new_model_only=True,
        magic_number=MAGIC_PRO_V30,
        model_label="Model PRO V30 117F Pure LightGBM Binary + LDN/NY Open Range",
        threshold_label="Ref 30 Pure LGBM Binary 117F (Margin >= 5%, P_Buy>=36%/P_Sell>=35%, CD6, H48)",
        sheet_title="Trade_History_PRO",
        summary_sheet_title="Ringkasan_Statistik_PRO",
        start_date=now_dt,
        starting_balance=500.0,
        silent=False,
    )
    mt5.shutdown()
    print(f"[DONE] Clean isolated PRO-V30-117F ready! Magic={MAGIC_PRO_V30} | Deploy={deploy_ts}", flush=True)


if __name__ == "__main__":
    main()
