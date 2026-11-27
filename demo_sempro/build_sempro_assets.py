# -*- coding: utf-8 -*-
"""
Builder aset demo Sempro REF-31 (model_skripsi_ref31_canonical_5k.pkl + 5 paket sampel CSV).
Menjamin Zero Leakage penuh saat mengevaluasi sampel Canonical 5K OOS (06 Sep – 20 Nov 2026)
karena model khusus demo dilatih ketat hanya sampai 03 Sep 2026 (train_n=51.526, purge=96).
"""
import os
import sys
import warnings
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import joblib
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier
from sklearn.metrics import roc_auc_score, f1_score, accuracy_score

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
DEMO_DIR = os.path.join(BASE_DIR, "demo_sempro")
SAMPLES_DIR = os.path.join(DEMO_DIR, "sample_packets")
sys.path.insert(0, BASE_DIR)

import ref31_engine as r31
import sempro_core as sc
from scratch.design_and_benchmark_v30 import fetch_rates, P_LGBM_M, H_MAX
from scratch.explain_dual_binary_mechanism import make_3class_b1
from scratch.forensic_fold1_and_ref31_master import sim_trace


def export_packet(df_xau, dxy_al, idx_sig, out_name, include_future=True):
    start_i = max(0, idx_sig - 1199)
    end_i = min(len(df_xau) - 1, idx_sig + (48 if include_future else 0))
    sub_x = df_xau.iloc[start_i : end_i + 1].copy()
    sub_d = dxy_al.reindex(sub_x.index).ffill().fillna(100.0)

    out = pd.DataFrame({
        "time": sub_x.index.strftime("%Y-%m-%d %H:%M:%S"),
        "open": np.round(sub_x["open"].values, 3),
        "high": np.round(sub_x["high"].values, 3),
        "low": np.round(sub_x["low"].values, 3),
        "close": np.round(sub_x["close"].values, 3),
        "tick_volume": sub_x["tick_volume"].values.astype(int),
        "dxy_open": np.round(sub_d["open"].values, 4),
        "dxy_high": np.round(sub_d["high"].values, 4),
        "dxy_low": np.round(sub_d["low"].values, 4),
        "dxy_close": np.round(sub_d["close"].values, 4),
    })
    sig_pos = idx_sig - start_i
    roles = ["context"] * len(out)
    roles[sig_pos] = "target_signal"
    for k in range(sig_pos + 1, len(out)):
        roles[k] = "future_validation"
    out["split_role"] = roles

    out_path = os.path.join(SAMPLES_DIR, out_name)
    out.to_csv(out_path, index=False)
    return out_path, sig_pos


def main():
    os.makedirs(SAMPLES_DIR, exist_ok=True)
    assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe") or mt5.initialize(), "MT5 init gagal"
    for s in ["XAUUSD", "DXY"]:
        mt5.symbol_select(s, True)

    m_m15 = fetch_rates("XAUUSD", mt5.TIMEFRAME_M15, 75000)
    m_h1 = fetch_rates("XAUUSD", mt5.TIMEFRAME_H1, 35000)
    m_h4 = fetch_rates("XAUUSD", mt5.TIMEFRAME_H4, 12000)
    m_dm15 = fetch_rates("DXY", mt5.TIMEFRAME_M15, 75000)
    m_dh1 = fetch_rates("DXY", mt5.TIMEFRAME_H1, 35000)
    m_dh4 = fetch_rates("DXY", mt5.TIMEFRAME_H4, 12000)
    mt5.shutdown()

    df_m15 = m_m15[m_m15.index <= m_m15.index[-2]].copy()
    df_m15 = df_m15[df_m15.index >= max(df_m15.index[0], m_dm15.index[0])]
    dxy_al = pd.merge_asof(
        pd.DataFrame({"time": df_m15.index}).sort_values("time"),
        m_dm15.rename_axis("dt").reset_index().sort_values("dt"),
        left_on="time", right_on="dt", direction="backward",
    ).set_index("time")[["open", "high", "low", "close", "tick_volume"]]

    b_all, f67, sb_all, ss_all, atr_all = r31.extract_ref31_67_features(
        df_m15, df_h1=m_h1, df_h4=m_h4, df_dxy=dxy_al, df_dxy_h1=m_dh1, df_dxy_h4=m_dh4
    )
    mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
    b = b_all.iloc[mid24_i:].copy()
    df_sub = df_m15.iloc[mid24_i:].copy()
    dxy_sub = dxy_al.iloc[mid24_i:].copy()

    sb_u = sb_all[mid24_i:].astype(float)
    ss_u = ss_all[mid24_i:].astype(float)
    atr_u = atr_all[mid24_i:].astype(float)
    cl = b["close"].values.astype(float)
    op = b["open"].values.astype(float)
    hi = b["high"].values.astype(float)
    lo = b["low"].values.astype(float)
    hi_sh = np.maximum(op, cl) + 1.5 * np.maximum(0.0, hi - np.maximum(op, cl))
    lo_sh = np.minimum(op, cl) - 1.5 * np.maximum(0.0, np.minimum(op, cl) - lo)
    vr = b["VarRatio_4_16"].values.astype(float)
    mtf = b["MTF_Trend_Align"].values.astype(float)
    gk = b["GK_Vol_Ratio"].values.astype(float)
    X67 = b[f67].values.astype(float)

    tb_u = np.maximum(sb_u * 1.5, atr_u)
    ts_u = np.maximum(ss_u * 1.5, atr_u)
    y3 = make_3class_b1(cl, hi, lo, sb_u, ss_u, tb_u, ts_u)

    sep06_i = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
    tr4 = np.arange(0, sep06_i - 96)
    te4 = np.arange(sep06_i, sep06_i + 5000)

    print(f"[CANONICAL SPLIT] Train={len(tr4)} ({b.index[0]}..{b.index[tr4[-1]]}) | OOS5K={len(te4)} ({b.index[te4[0]]}..{b.index[te4[-1]]})")
    clf_c = LGBMClassifier(**P_LGBM_M).fit(X67[tr4], y3[tr4])
    pr5 = clf_c.predict_proba(X67[te4])
    ovr = roc_auc_score(y3[te4], pr5, multi_class="ovr")
    f1m = f1_score(y3[te4], np.argmax(pr5, axis=1), average="macro") * 100.0
    acc = accuracy_score(y3[te4], np.argmax(pr5, axis=1)) * 100.0
    r5 = sim_trace(te4, pr5[:, 1], pr5[:, 2], cl, hi, lo, hi_sh, lo_sh, sb_u, ss_u, atr_u, vr, mtf, gk, b.index)
    print(f"[CANONICAL 5K VERIFIED] Acc={acc:.2f}% F1={f1m:.2f}% OvR={ovr:.4f} | Tr={r5['Tr']} WR={r5['WR']:.2f}% PnL=${r5['PnL']:+.2f} PF={r5['PF']} DD=${r5['DD']:.2f}")

    # Verify pred_contrib shape
    pc_chk = clf_c.booster_.predict(X67[te4[:1]], pred_contrib=True)[0]
    assert len(pc_chk) == 3 * (len(f67) + 1), f"Unexpected pred_contrib len={len(pc_chk)}"

    wrap_c = r31._PortableMulticlassLGBMWrapper.from_estimator(clf_c)
    bundle_c = r31.SkripsiV31MulticlassBundle(wrap_c, f67, margin_thr=0.05, p_buy_min=0.36, p_sell_min=0.35, h_max=H_MAX)
    joblib.dump(
        {
            "bundle": bundle_c,
            "lgbm_clf": clf_c,
            "feature_cols": list(f67),
            "train_end": str(b.index[tr4[-1]]),
            "oos_start": str(b.index[te4[0]]),
            "oos_end": str(b.index[te4[-1]]),
        },
        sc.CANONICAL_MODEL_PATH,
    )
    print(f"[SAVED MODEL] {sc.CANONICAL_MODEL_PATH} ({os.path.getsize(sc.CANONICAL_MODEL_PATH)/1024:.1f} KB)")

    # Select 4 real, distinct OOS cases by scanning te4 directly using run_causal_inference rules
    dft = r5["df"]
    # Pick strong TP BUY, strong TP SELL, SL LOSS, and STANDBY bar
    buy_wins = dft[(dft["dir"] == 1) & (dft["net"] > 10.0)].sort_values("net", ascending=False)
    sell_wins = dft[(dft["dir"] == -1) & (dft["net"] > 10.0)].sort_values("net", ascending=False)
    losses = dft[(dft["net"] < -5.0)].sort_values("net", ascending=True)

    # Map timestamps back to b index, ensuring CSV self-contained forward validation agrees
    def find_valid_idx(candidates_df, wanted_sig):
        for _, row in candidates_df.iterrows():
            ts = pd.Timestamp(row["t"])
            ix = int(b.index.get_indexer([ts])[0])
            if ix < sep06_i + 10 or ix > sep06_i + 4950:
                continue
            # Check CSV self-contained inference (resampled H1/H4) matches direction
            tmp_csv, tpos = export_packet(df_sub, dxy_sub, ix, "_tmp_check.csv", include_future=True)
            df_tmp = sc.parse_csv_packet(tmp_csv)
            res = sc.run_causal_inference(df_tmp, target_idx=tpos, use_production_model=False)
            os.remove(tmp_csv)
            if res["decision"]["signal"] == wanted_sig:
                if wanted_sig in ("BUY", "SELL") and res["forward_validation"]["status"] in ("TP_HIT", "SL_HIT"):
                    return ix, res
        raise RuntimeError(f"Tidak menemukan sampel cocok untuk {wanted_sig}")

    # Pick BUY TP_HIT, SELL TP_HIT, SL_HIT, and STANDBY
    ix_buy, res_buy = find_valid_idx(buy_wins[buy_wins["net"] > 12], "BUY")
    # Ensure TP_HIT for BUY & SELL
    for _, rw in buy_wins.iterrows():
        ts = pd.Timestamp(rw["t"])
        ix = int(b.index.get_indexer([ts])[0])
        if ix < sep06_i + 10 or ix > sep06_i + 4950: continue
        tmp_csv, tpos = export_packet(df_sub, dxy_sub, ix, "_tmp_check.csv", include_future=True)
        res = sc.run_causal_inference(sc.parse_csv_packet(tmp_csv), target_idx=tpos, use_production_model=False)
        os.remove(tmp_csv)
        if res["decision"]["signal"] == "BUY" and res["forward_validation"]["status"] == "TP_HIT":
            ix_buy, res_buy = ix, res
            break

    ix_sell, res_sell = None, None
    for _, rw in sell_wins.iterrows():
        ts = pd.Timestamp(rw["t"])
        ix = int(b.index.get_indexer([ts])[0])
        if ix < sep06_i + 10 or ix > sep06_i + 4950: continue
        tmp_csv, tpos = export_packet(df_sub, dxy_sub, ix, "_tmp_check.csv", include_future=True)
        res = sc.run_causal_inference(sc.parse_csv_packet(tmp_csv), target_idx=tpos, use_production_model=False)
        os.remove(tmp_csv)
        if res["decision"]["signal"] == "SELL" and res["forward_validation"]["status"] == "TP_HIT":
            ix_sell, res_sell = ix, res
            break

    ix_loss, res_loss = None, None
    for _, rw in losses.iterrows():
        ts = pd.Timestamp(rw["t"])
        ix = int(b.index.get_indexer([ts])[0])
        if ix < sep06_i + 10 or ix > sep06_i + 4950: continue
        tmp_csv, tpos = export_packet(df_sub, dxy_sub, ix, "_tmp_check.csv", include_future=True)
        res = sc.run_causal_inference(sc.parse_csv_packet(tmp_csv), target_idx=tpos, use_production_model=False)
        os.remove(tmp_csv)
        if res["decision"]["signal"] in ("BUY", "SELL") and res["forward_validation"]["status"] == "SL_HIT":
            ix_loss, res_loss = ix, res
            break

    # Find STANDBY bar with very small |Buy - Sell| near middle of 5K
    diffs = np.abs(pr5[:, 1] - pr5[:, 2])
    sb_cands = np.argsort(diffs)[:50]
    ix_sb, res_sb = None, None
    for k in sb_cands:
        ix = int(te4[k])
        if ix < sep06_i + 100 or ix > sep06_i + 4900: continue
        tmp_csv, tpos = export_packet(df_sub, dxy_sub, ix, "_tmp_check.csv", include_future=True)
        res = sc.run_causal_inference(sc.parse_csv_packet(tmp_csv), target_idx=tpos, use_production_model=False)
        os.remove(tmp_csv)
        if res["decision"]["signal"] == "STANDBY" and res["decision"]["edge_pct"] < 3.0:
            ix_sb, res_sb = ix, res
            break

    exports = [
        (ix_buy, "01_sinyal_buy_profit_canonical_5k.csv", True, res_buy),
        (ix_sell, "02_sinyal_sell_profit_canonical_5k.csv", True, res_sell),
        (ix_sb, "03_sinyal_standby_chop_guard_5k.csv", True, res_sb),
        (ix_loss, "04_sinyal_loss_sl_honest_5k.csv", True, res_loss),
        (len(df_sub) - 1, "05_snapshot_terkini_mt5.csv", False, None),
    ]
    for ix, fn, inc_f, rs in exports:
        p_out, _ = export_packet(df_sub, dxy_sub, ix, fn, include_future=inc_f)
        if rs:
            print(f"[EXPORTED] {fn:42s} | t={rs['signal_time']} | {rs['decision']['signal']:7s} | P_B={rs['decision']['buy_pct']}% P_S={rs['decision']['sell_pct']}% | Val={rs['forward_validation']['status']} (${rs['forward_validation']['pnl_usd']:+.2f})")
        else:
            print(f"[EXPORTED] {fn:42s} | t={df_sub.index[ix]} (Recent offline snapshot)")


if __name__ == "__main__":
    main()
