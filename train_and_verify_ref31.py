# -*- coding: utf-8 -*-
"""
Zero-Leakage Trainer, Parity & Live-Slice Verifier, Clean Reset Initializer,
and Full Monthly/Weekly/Daily Performance Reporter for REF-31:
  1. SKRIPSI-V31-67F (1-Model 3-Class Softmax 67F, Magic 123243) -> model_m15_skripsi_v31.pkl
  2. PRO-V31-67F     (Dual Binary 67F, Magic 155731)              -> model_m15_pro_v31.pkl
"""
import os, sys, time, warnings
from datetime import datetime
warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import joblib
import numpy as np
import pandas as pd
import MetaTrader5 as mt5
from lightgbm import LGBMClassifier

BASE_DIR = r"d:\SKRIPSI INFORMATIKA"
sys.path.insert(0, BASE_DIR)
import ref29_pro_engine as r29
import ref31_engine as r31
from Auto_Logger_Forward_Testing import sync_mt5_trades_to_excel
from scratch.design_and_benchmark_v30 import fetch_rates, make_bin_labels, P_BIN, P_LGBM_M, H_MAX
from scratch.explain_dual_binary_mechanism import make_3class_b1
from scratch.forensic_fold1_and_ref31_master import sim_trace

MAGIC_SKRIPSI_V31 = 123243
MAGIC_PRO_V31 = 155731
MODEL_SK_OUT = os.path.join(BASE_DIR, "model_m15_skripsi_v31.pkl")
MODEL_PRO_OUT = os.path.join(BASE_DIR, "model_m15_pro_v31.pkl")
EXCEL_SK_OUT = os.path.join(BASE_DIR, "Laporan_Forward_Testing_Skripsi_V31.xlsx")
EXCEL_PRO_OUT = os.path.join(BASE_DIR, "Laporan_Forward_Testing_PRO_V31.xlsx")
REPORT_OUT = os.path.join(BASE_DIR, "LAPORAN_HARIAN_MINGGUAN_BULANAN_REF31.md")


def summarize_granularity(name, dft):
    dft = dft.copy()
    dft["dt"] = pd.to_datetime(dft["t"])
    dft["day"] = dft["dt"].dt.strftime("%Y-%m-%d")
    dft["wk"] = dft["dt"].dt.strftime("%Y-W%W")
    dft["ym"] = dft["dt"].dt.strftime("%Y-%m")

    mo = dft.groupby("ym").agg(
        tr=("net", "count"),
        wins=("net", lambda s: int((s > 0).sum())),
        losses=("net", lambda s: int((s <= 0).sum())),
        wr=("net", lambda s: round(100.0 * np.mean(s > 0), 2)),
        pnl=("net", "sum"),
    ).reset_index()

    wk = dft.groupby("wk").agg(
        start=("day", "min"),
        end=("day", "max"),
        tr=("net", "count"),
        wins=("net", lambda s: int((s > 0).sum())),
        wr=("net", lambda s: round(100.0 * np.mean(s > 0), 2)),
        pnl=("net", "sum"),
    ).reset_index()

    dy = dft.groupby("day").agg(
        tr=("net", "count"),
        wins=("net", lambda s: int((s > 0).sum())),
        losses=("net", lambda s: int((s <= 0).sum())),
        wr=("net", lambda s: round(100.0 * np.mean(s > 0), 2)),
        pnl=("net", "sum"),
    ).reset_index()

    best_mo = mo.loc[mo["pnl"].idxmax()]
    worst_mo = mo.loc[mo["pnl"].idxmin()]
    best_wk = wk.loc[wk["pnl"].idxmax()]
    worst_wk = wk.loc[wk["pnl"].idxmin()]
    best_dy = dy.loc[dy["pnl"].idxmax()]
    worst_dy = dy.loc[dy["pnl"].idxmin()]
    best_tr = float(dft["net"].max())
    worst_tr = float(dft["net"].min())

    print(f"\n=== GRANULARITY SUMMARY: {name} ===", flush=True)
    print(f"  Trades={len(dft)} | Total PnL=${dft['net'].sum():+.2f} | BestTrade=${best_tr:+.2f} | WorstTrade=${worst_tr:+.2f}", flush=True)
    print(f"  Months ({len(mo)}): Win={int((mo['pnl']>0).sum())}/{len(mo)} | Best={best_mo['ym']} (${best_mo['pnl']:+.2f}, {int(best_mo['tr'])}tr) | Worst={worst_mo['ym']} (${worst_mo['pnl']:+.2f}, {int(best_mo['tr'])}tr)", flush=True)
    print(f"  Weeks  ({len(wk)}): Win={int((wk['pnl']>0).sum())}/{len(wk)} | Best={best_wk['wk']} ({best_wk['start']}..{best_wk['end']}: ${best_wk['pnl']:+.2f}, {int(best_wk['tr'])}tr) | Worst={worst_wk['wk']} ({worst_wk['start']}..{worst_wk['end']}: ${worst_wk['pnl']:+.2f}, {int(worst_wk['tr'])}tr)", flush=True)
    print(f"  Days   ({len(dy)}): Win={int((dy['pnl']>0).sum())}/{len(dy)} | AvgTr/day={dy['tr'].mean():.2f} | AvgPnL/day=${dy['pnl'].mean():+.2f} | Best={best_dy['day']} (${best_dy['pnl']:+.2f}, {int(best_dy['tr'])}tr) | Worst={worst_dy['day']} (${worst_dy['pnl']:+.2f}, {int(worst_dy['tr'])}tr)", flush=True)
    print("  Monthly Table:", flush=True)
    for _, r in mo.iterrows():
        print(f"    {r['ym']} | Tr={int(r['tr']):3d} (W={int(r['wins']):2d}, L={int(r['losses']):2d}) | WR={r['wr']:5.2f}% | PnL=${r['pnl']:+8.2f}", flush=True)
    print("  Worst 5 Weeks:", flush=True)
    for _, r in wk.sort_values("pnl").head(5).iterrows():
        print(f"    {r['wk']} ({r['start']}..{r['end']}) | Tr={int(r['tr']):2d} | WR={r['wr']:5.1f}% | PnL=${r['pnl']:+7.2f}", flush=True)
    print("  Worst 5 Days:", flush=True)
    for _, r in dy.sort_values("pnl").head(5).iterrows():
        print(f"    {r['day']} | Tr={int(r['tr']):2d} (W={int(r['wins'])}, L={int(r['losses'])}) | PnL=${r['pnl']:+7.2f}", flush=True)
    return dict(mo=mo, wk=wk, dy=dy, best_tr=best_tr, worst_tr=worst_tr)


def main():
    t0 = time.time()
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

    b_all, f67, sb_all, ss_all, atr_all = r31.extract_ref31_67_features(
        df_m15, df_h1=m_h1, df_h4=m_h4, df_dxy=dxy_al, df_dxy_h1=m_dh1, df_dxy_h4=m_dh4
    )
    mid24_i = b_all.index.get_indexer([pd.Timestamp("2024-07-01")], method="bfill")[0]
    b = b_all.iloc[mid24_i:].copy()
    sb_u = sb_all[mid24_i:].astype(float)
    ss_u = ss_all[mid24_i:].astype(float)
    atr_u = atr_all[mid24_i:].astype(float)
    n_total = len(b)
    assert len(f67) == 67

    # 1. Live-slice 1,200-bar parity check
    df_m15_live = df_m15.iloc[-1200:].copy()
    dxy_al_live = dxy_al.reindex(df_m15_live.index)
    b_live, _, _, _, _ = r31.extract_ref31_67_features(
        df_m15_live, df_h1=m_h1, df_h4=m_h4, df_dxy=dxy_al_live, df_dxy_h1=m_dh1, df_dxy_h4=m_dh4
    )
    slice_diff = float(np.max(np.abs(b[f67].iloc[-100:].values - b_live[f67].iloc[-100:].values)))
    print(f"[SLICE PARITY] 1200-bar 67F max diff (last 100 bars) = {slice_diff:.3e}", flush=True)
    assert slice_diff < 1e-6, f"Slice parity failed: {slice_diff}"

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
    yb, ys = make_bin_labels(cl, hi, lo, sb_u, ss_u, tb_u, ts_u)
    y3 = make_3class_b1(cl, hi, lo, sb_u, ss_u, tb_u, ts_u)

    # 2. Walk-Forward OOS 20K + Unseen Full Granularity Reports (Monthly / Weekly / Daily)
    sep06_i = b.index.get_indexer([pd.Timestamp("2026-09-06 23:45:00")], method="bfill")[0]
    unseen_i = b.index.get_indexer([pd.Timestamp("2026-11-20 11:15:00")], method="bfill")[0]
    folds = [("F1", sep06_i-15000, sep06_i-10000), ("F2", sep06_i-10000, sep06_i-5000), ("F3", sep06_i-5000, sep06_i), ("F4", sep06_i, sep06_i+5000)]

    i_l, pb_bin_l, ps_bin_l, pb_m3_l, ps_m3_l = [], [], [], [], []
    for fn, fs, fe in folds:
        tr = np.arange(0, fs - 96); te = np.arange(fs, fe)
        i_l.append(te)
        cb_f = LGBMClassifier(**P_BIN).fit(X67[tr], yb[tr])
        cs_f = LGBMClassifier(**P_BIN).fit(X67[tr], ys[tr])
        pb_bin_l.append(cb_f.predict_proba(X67[te])[:, 1])
        ps_bin_l.append(cs_f.predict_proba(X67[te])[:, 1])

        cm_f = LGBMClassifier(**P_LGBM_M).fit(X67[tr], y3[tr])
        prm = cm_f.predict_proba(X67[te])
        pb_m3_l.append(prm[:, 1])
        ps_m3_l.append(prm[:, 2])

    i20 = np.concatenate(i_l)
    r_pro20 = sim_trace(i20, np.concatenate(pb_bin_l), np.concatenate(ps_bin_l), cl, hi, lo, hi_sh, lo_sh, sb_u, ss_u, atr_u, vr, mtf, gk, b.index)
    r_sk20  = sim_trace(i20, np.concatenate(pb_m3_l), np.concatenate(ps_m3_l), cl, hi, lo, hi_sh, lo_sh, sb_u, ss_u, atr_u, vr, mtf, gk, b.index)

    sum_pro = summarize_granularity("PRO-V31-67F (DualBinary 67F, 20K OOS Jan-Nov 2026)", r_pro20["df"])
    sum_sk  = summarize_granularity("SKRIPSI-V31-67F (1-Model 3-Class 67F, 20K OOS Jan-Nov 2026)", r_sk20["df"])

    # Write detailed report markdown (Monthly, Weekly, Daily)
    md_lines = [
        "# LAPORAN DETAIL BULANAN, MINGGUAN, & HARIAN `REF-31` (`20.000` BAR OOS: JAN–NOV 2026)",
        "",
        f"*Periode Pengujian Out-of-Sample Walk-Forward:* `{b.index[folds[0][1]]}` s.d. `{b.index[folds[-1][2]-1]}` (`0,01` lot, friction `\\$0,35/trade`)",
        "",
    ]
    for title_s, st_s in [("1. PRO-V31-67F (`Dual Binary 67F`, Live Magic `155731`)", sum_pro), ("2. SKRIPSI-V31-67F (`1-Model 3-Class 67F`, Live Magic `123243`)", sum_sk)]:
        mo, wk, dy = st_s["mo"], st_s["wk"], st_s["dy"]
        md_lines += [
            f"## {title_s}",
            f"- **Rentang Hasil Per Trade:** Paling Bagus `+{st_s['best_tr']:.2f} USD` | Paling Jelek `{st_s['worst_tr']:.2f} USD`",
            f"- **Bulanan:** `{int((mo['pnl']>0).sum())}/{len(mo)}` Bulan Hijau | Terbaik `{mo.loc[mo['pnl'].idxmax(),'ym']}` (`+${mo['pnl'].max():.2f}`) | Terburuk `{mo.loc[mo['pnl'].idxmin(),'ym']}` (`${mo['pnl'].min():+.2f}`)",
            f"- **Mingguan:** `{int((wk['pnl']>0).sum())}/{len(wk)}` Minggu Hijau | Terbaik `{wk.loc[wk['pnl'].idxmax(),'wk']}` (`+${wk['pnl'].max():.2f}`) | Terburuk `{wk.loc[wk['pnl'].idxmin(),'wk']}` (`${wk['pnl'].min():+.2f}`)",
            f"- **Harian Aktif:** `{int((dy['pnl']>0).sum())}/{len(dy)}` Hari Hijau | Rata-rata `{dy['tr'].mean():.2f}` tr/hari (`${dy['pnl'].mean():+.2f}/hari`) | Terbaik `{dy.loc[dy['pnl'].idxmax(),'day']}` (`+${dy['pnl'].max():.2f}`) | Terburuk `{dy.loc[dy['pnl'].idxmin(),'day']}` (`${dy['pnl'].min():+.2f}`)",
            "",
            "### Rekap Bulanan",
            "| Bulan | Trade | Win / Loss | WR | PnL (USD) |",
            "| :--- | :---: | :---: | :---: | :---: |",
        ]
        for _, r in mo.iterrows():
            md_lines.append(f"| `{r['ym']}` | {int(r['tr'])} | {int(r['wins'])} / {int(r['losses'])} | {r['wr']:.2f}% | `\\${r['pnl']:+.2f}` |")
        md_lines += [
            "",
            "### Daftar Lengkap Mingguan (Urut Kronologis)",
            "| Minggu | Rentang Tanggal | Trade | Win | WR | PnL (USD) |",
            "| :--- | :--- | :---: | :---: | :---: | :---: |",
        ]
        for _, r in wk.iterrows():
            md_lines.append(f"| `{r['wk']}` | `{r['start']}..{r['end']}` | {int(r['tr'])} | {int(r['wins'])} | {r['wr']:.1f}% | `\\${r['pnl']:+.2f}` |")
        md_lines += [
            "",
            "### Daftar Lengkap Harian (Hari Aktif Trading)",
            "| Tanggal | Trade | Win / Loss | WR | PnL (USD) |",
            "| :--- | :---: | :---: | :---: | :---: |",
        ]
        for _, r in dy.iterrows():
            md_lines.append(f"| `{r['day']}` | {int(r['tr'])} | {int(r['wins'])} / {int(r['losses'])} | {r['wr']:.1f}% | `\\${r['pnl']:+.2f}` |")
        md_lines.append("")

    with open(REPORT_OUT, "w", encoding="utf-8") as rf:
        rf.write("\n".join(md_lines))
    print(f"[REPORT] Saved full monthly/weekly/daily report -> {REPORT_OUT}", flush=True)

    # 3. Train final production bundles on closed history up to n_total - H_MAX
    end_tr = n_total - H_MAX
    print(f"\n[TRAIN] Training final REF-31 bundles on 0..{end_tr-1} ({end_tr} bars, closed {b.index[0]} .. {b.index[end_tr-1]})", flush=True)

    clf_3cls = LGBMClassifier(**P_LGBM_M).fit(X67[:end_tr], y3[:end_tr])
    clf_buy  = LGBMClassifier(**P_BIN).fit(X67[:end_tr], yb[:end_tr])
    clf_sell = LGBMClassifier(**P_BIN).fit(X67[:end_tr], ys[:end_tr])

    wrap_m3 = r31._PortableMulticlassLGBMWrapper.from_estimator(clf_3cls)
    wrap_b  = r29._PortableBinaryLGBMWrapper.from_estimator(clf_buy)
    wrap_s  = r29._PortableBinaryLGBMWrapper.from_estimator(clf_sell)

    # Parity check against LGBMClassifier
    X_chk = X67[-500:]
    d_m3 = float(np.max(np.abs(clf_3cls.predict_proba(X_chk) - wrap_m3.predict_proba(X_chk))))
    d_b  = float(np.max(np.abs(clf_buy.predict_proba(X_chk)[:, 1] - wrap_b.predict_proba(X_chk)[:, 1])))
    d_s  = float(np.max(np.abs(clf_sell.predict_proba(X_chk)[:, 1] - wrap_s.predict_proba(X_chk)[:, 1])))
    print(f"[NUMPY PARITY] 3-Class={d_m3:.3e} | DualBin BUY={d_b:.3e} | DualBin SELL={d_s:.3e}", flush=True)
    assert max(d_m3, d_b, d_s) < 1e-10

    sk_bundle  = r31.SkripsiV31MulticlassBundle(wrap_m3, f67, margin_thr=0.05, p_buy_min=0.36, p_sell_min=0.35, h_max=H_MAX)
    pro_bundle = r31.ProV31DualBinaryBundle(wrap_b, wrap_s, f67, margin_thr=0.05, p_buy_min=0.36, p_sell_min=0.35, h_max=H_MAX)

    joblib.dump(sk_bundle, MODEL_SK_OUT)
    joblib.dump(pro_bundle, MODEL_PRO_OUT)
    print(f"[SAVED] {MODEL_SK_OUT} ({os.path.getsize(MODEL_SK_OUT)/1024:.1f} KB)", flush=True)
    print(f"[SAVED] {MODEL_PRO_OUT} ({os.path.getsize(MODEL_PRO_OUT)/1024:.1f} KB)", flush=True)

    # 4. Initialize CLEAN $500.00 Excel Ledgers (0 trades, start_date = now)
    start_dt = datetime.now().replace(microsecond=0)
    start_str = start_dt.strftime("%Y-%m-%d %H:%M:%S")
    for p_xl in [EXCEL_SK_OUT, EXCEL_PRO_OUT]:
        if os.path.exists(p_xl):
            os.remove(p_xl)

    sync_mt5_trades_to_excel(
        excel_path=EXCEL_SK_OUT,
        filter_new_model_only=True,
        magic_number=MAGIC_SKRIPSI_V31,
        model_label="Model Skripsi V31 Pure LightGBM 3-Class 67F (REF-31 B1_RR1.50 CD6)",
        sheet_title="Trade_History_Skripsi",
        summary_sheet_title="Ringkasan_Statistik_Skripsi",
        start_date=start_dt,
        silent=False,
    )
    sync_mt5_trades_to_excel(
        excel_path=EXCEL_PRO_OUT,
        filter_new_model_only=True,
        magic_number=MAGIC_PRO_V31,
        model_label="Model PRO V31 Pure LightGBM Dual Binary 67F (REF-31 B1_RR1.50 CD6)",
        sheet_title="Trade_History_PRO",
        summary_sheet_title="Ringkasan_Statistik_PRO",
        start_date=start_dt,
        silent=False,
    )
    mt5.shutdown()
    print(f"\n[START_DATE_TOKEN] {start_str}", flush=True)
    print(f"Done in {time.time()-t0:.1f}s.", flush=True)

if __name__ == "__main__":
    main()
