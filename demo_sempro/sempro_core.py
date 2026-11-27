# -*- coding: utf-8 -*-
"""
Shared Causal Feature, TreeSHAP XAI, and Validation Engine for Sempro Demo (REF-31).
Used uniformly by both Demo Version A (Streamlit + Plotly) and Version B (Flask + TradingView).
"""
import io
import os
import sys
import joblib
import numpy as np
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEMO_DIR = os.path.dirname(os.path.abspath(__file__))
SAMPLES_DIR = os.path.join(DEMO_DIR, "sample_packets")
CANONICAL_MODEL_PATH = os.path.join(DEMO_DIR, "model_skripsi_ref31_canonical_5k.pkl")
PRODUCTION_MODEL_PATH = os.path.join(BASE_DIR, "model_m15_skripsi_v31.pkl")

if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import ref31_engine as r31

CANONICAL_BAB4_METRICS = {
    "model_id": "SKRIPSI-V31-67F (REF-31)",
    "architecture": "Pure LightGBM 1-Stage 3-Class Softmax (67 Fitur Inti)",
    "partition": {
        "train_bars": 51526,
        "train_pct": 90.92,
        "train_range": "2024-07-01 s.d. 2026-09-03 22:30",
        "purge_bars": 96,
        "purge_pct": 0.17,
        "oos_bars": 5000,
        "oos_pct": 8.82,
        "oos_range": "2026-09-06 23:45 s.d. 2026-11-20 11:00",
        "buffer_bars": 48,
        "total_snapshot": 56670,
    },
    "benchmark_5k": [
        {"model": "LightGBM Tuned (REF-31, 67F)", "acc": 40.26, "f1": 37.19, "ovr_auc": 0.5489, "dir_auc": 0.5294, "logloss": 1.0780, "trades": 288, "wr": 45.83, "pnl": 471.95, "pf": 1.23, "dd": 139.64},
        {"model": "LightGBM Tuned (97F Lama)", "acc": 39.34, "f1": 35.99, "ovr_auc": 0.5464, "dir_auc": 0.5241, "logloss": 1.0782, "trades": 288, "wr": 45.14, "pnl": 328.29, "pf": 1.15, "dd": 139.22},
        {"model": "XGBoost (Depth 4, Hist)", "acc": 39.30, "f1": 36.41, "ovr_auc": 0.5465, "dir_auc": 0.5176, "logloss": 1.0783, "trades": 258, "wr": 44.19, "pnl": 234.79, "pf": 1.12, "dd": 171.43},
        {"model": "Random Forest (120 Trees)", "acc": 39.14, "f1": 35.90, "ovr_auc": 0.5326, "dir_auc": 0.4996, "logloss": 1.0809, "trades": 192, "wr": 45.31, "pnl": 258.36, "pf": 1.16, "dd": 209.16},
        {"model": "LightGBM Baseline (Default)", "acc": 39.36, "f1": 35.93, "ovr_auc": 0.5419, "dir_auc": 0.5305, "logloss": 1.0953, "trades": 339, "wr": 39.53, "pnl": 20.70, "pf": 1.01, "dd": 559.90},
        {"model": "Dummy (Prior)", "acc": 32.28, "f1": 16.27, "ovr_auc": 0.5000, "dir_auc": 0.5000, "logloss": 1.0976, "trades": 0, "wr": 0.00, "pnl": 0.00, "pf": 0.00, "dd": 0.00},
    ],
    "lodo_ablation": [
        {"variant": "All Features (67F Lengkap)", "ovr_auc": 0.5489, "f1": 37.19, "trades": 288, "wr": 45.83, "pnl": 471.95, "dd": 139.64, "pnl_20k": 1663.93, "win_m_20k": "10/11"},
        {"variant": "Tanpa Pilar DXY (55F)", "ovr_auc": 0.5558, "f1": 37.27, "trades": 297, "wr": 43.10, "pnl": 151.85, "dd": 131.23, "pnl_20k": 886.92, "win_m_20k": "9/11"},
        {"variant": "Tanpa Pilar MTF H1/H4 (52F)", "ovr_auc": 0.5211, "f1": 33.92, "trades": 318, "wr": 40.57, "pnl": -28.94, "dd": 223.24, "pnl_20k": 462.96, "win_m_20k": "4/11"},
        {"variant": "Tanpa Pilar Makro/Sesi (57F)", "ovr_auc": 0.5177, "f1": 33.67, "trades": 272, "wr": 45.96, "pnl": 426.27, "dd": 230.91, "pnl_20k": 1240.00, "win_m_20k": "7/11"},
        {"variant": "Tanpa Pilar M15 & SMC (35F)", "ovr_auc": 0.5424, "f1": 35.56, "trades": 287, "wr": 46.69, "pnl": 579.58, "dd": 160.19, "pnl_20k": 2164.76, "win_m_20k": "10/11"},
    ],
    "wfa_20k": {
        "folds_pos": "4 / 4 Fold Positif (Sim C Next-Open)",
        "months_green": "10 / 11 Bulan Hijau",
        "trades": 1262,
        "wr": 43.90,
        "pnl": 1663.93,
        "pf": 1.13,
        "dd": 446.66,
        "perm_p_value": 0.0202,
        "perm_beat_pct": 98.0,
    },
    "hyperparams_table": [
        {"Parameter": "max_depth", "Baseline": "-1 (Tak Terbatas)", "Tuned REF-31": "4", "Pengaruh Naik / Turun (Low-SNR)": "Terlalu dalam (>5) menghafal noise candle (overfit); depth 4 membatasi interaksi maks 4 syarat fitur."},
        {"Parameter": "num_leaves", "Baseline": "31", "Tuned REF-31": "16", "Pengaruh Naik / Turun (Low-SNR)": "Selaras depth=4 (2^4=16), menjaga struktur pohon ringkas dibanding 31 daun default."},
        {"Parameter": "min_child_samples", "Baseline": "20", "Tuned REF-31": "70", "Pengaruh Naik / Turun (Low-SNR)": "Turun ke 20 mudah membentuk aturan dari kebetulan statistik; terlalu tinggi (>150) membuat model tumpul."},
        {"Parameter": "learning_rate & n_estimators", "Baseline": "0.10 & 100", "Tuned REF-31": "0.025 & 220", "Pengaruh Naik / Turun (Low-SNR)": "Belajar 4x lebih halus dengan 220 pohon -> memperbaiki kalibrasi probabilitas (LogLoss turun 1,0953 -> 1,0780)."},
        {"Parameter": "subsample & colsample_bytree", "Baseline": "1.0 & 1.0", "Tuned REF-31": "0.80 & 0.60", "Pengaruh Naik / Turun (Low-SNR)": "Tiap pohon hanya membaca 80% baris & 60% acak fitur (~40/67), mencegah 1 fitur mendominasi semua pohon."},
        {"Parameter": "reg_alpha (L1) & reg_lambda (L2)", "Baseline": "0.0 & 0.0", "Tuned REF-31": "2.0 & 6.0", "Pengaruh Naik / Turun (Low-SNR)": "Menekan bobot prediksi terlalu yakin (overconfident) -> memangkas MaxDD OOS 5K dari $501,28 menjadi $139,62."},
        {"Parameter": "min_split_gain", "Baseline": "0.0", "Tuned REF-31": "0.02", "Pengaruh Naik / Turun (Low-SNR)": "Melarang cabang baru jika perbaikan loss < 0.02 sehingga membuang split noise murni."},
    ],
}

FEATURE_INFO = {
    "H4_Dist_EMA50": ("MTF H1/H4", "Jarak harga ke EMA-50 Timeframe H4 (jangkar tren besar)"),
    "Range_24H_Ratio": ("MTF H1/H4", "Posisi relatif harga dalam rentang 24 jam terakhir"),
    "DXY_H4_Trend_Z": ("DXY Kausal", "Z-Score tren DXY Timeframe H4 (tekanan dolar AS)"),
    "Macro_Volatility_Regime": ("Makro & Sesi", "Rasio volatilitas makro ATR14 vs basis ATR384"),
    "ATR_Pct": ("Makro & Sesi", "Persentase volatilitas ATR-14 terhadap harga emas"),
    "Weekly_Range_Pos": ("MTF H1/H4", "Posisi harga pada rentang perdagangan mingguan"),
    "Dist_PDL": ("MTF H1/H4", "Jarak kausal ke Previous Daily Low (satuan ATR)"),
    "Dist_PDH": ("MTF H1/H4", "Jarak kausal ke Previous Daily High (satuan ATR)"),
    "DXY_H1_Trend_Z": ("DXY Kausal", "Z-Score tren DXY Timeframe H1"),
    "Trend_H4_Bull": ("MTF H1/H4", "Arah momentum tren H4 (positif=bullish, negatif=bearish)"),
    "Dist_24H_Low": ("MTF H1/H4", "Jarak harga dari titik terendah 24 jam terakhir"),
    "Dist_24H_High": ("MTF H1/H4", "Jarak harga dari titik tertinggi 24 jam terakhir"),
    "MTF_Trend_Align": ("MTF H1/H4", "Konkordansi kekuatan tren H1 dan H4"),
    "GK_Vol_Ratio": ("Makro & Sesi", "Garman-Klass Volatility Ratio (filter pasar chop/aktif)"),
    "VarRatio_4_16": ("Makro & Sesi", "Variance Ratio 4-bar vs 16-bar (deteksi trending vs mean-revert)"),
    "XAU_DXY_Corr24": ("DXY Kausal", "Korelasi bergulir 24-bar XAUUSD terhadap DXY"),
    "XAU_DXY_Decouple_Z": ("DXY Kausal", "Z-Score divergensi jangka pendek XAUUSD vs DXY"),
    "VWAP_Session_Z": ("Makro & Sesi", "Deviasi harga terhadap VWAP harian (satuan ATR)"),
    "Hour_Sin": ("Makro & Sesi", "Sandi siklikal jam perdagangan (komponen Sinus)"),
    "Hour_Cos": ("Makro & Sesi", "Sandi siklikal jam perdagangan (komponen Kosinus)"),
}

SAMPLE_DESCRIPTIONS = {
    "01_sinyal_buy_profit_canonical_5k.csv": {
        "title": "Sampel 1 — Sinyal BUY Valid & Hit TP (Canonical 5K OOS)",
        "badge": "BUY -> TP HIT",
        "desc": "Contoh kondisi market bullish pada periode Out-of-Sample Sep–Nov 2026 dengan edge >= 5% yang menyentuh Take Profit dalam <= 48 bar.",
    },
    "02_sinyal_sell_profit_canonical_5k.csv": {
        "title": "Sampel 2 — Sinyal SELL Valid & Hit TP (Canonical 5K OOS)",
        "badge": "SELL -> TP HIT",
        "desc": "Contoh kondisi bearish pada periode Out-of-Sample Sep–Nov 2026 ketika tekanan tren mengonfirmasi arah turun hingga menyentuh TP.",
    },
    "03_sinyal_standby_chop_guard_5k.csv": {
        "title": "Sampel 3 — Filter STANDBY / Hold (Proteksi Edge Rendah)",
        "badge": "STANDBY (NO ENTRY)",
        "desc": "Contoh pasar ambigu di mana selisih |P_Buy - P_Sell| < 5% sehingga Decision Support System menolak masuk posisi untuk melindungi modal.",
    },
    "04_sinyal_loss_sl_honest_5k.csv": {
        "title": "Sampel 4 — Sinyal Terkena Stop Loss (Realitas Probabilistik)",
        "badge": "SL HIT (TRANSPARAN)",
        "desc": "Contoh trade valid dari Canonical 5K OOS yang berujung menyentuh B1 Zone-SL, menunjukkan pembatasan risiko terkendali oleh Zone-SL.",
    },
    "05_snapshot_terkini_mt5.csv": {
        "title": "Sampel 5 — Snapshot Historis Terbaru MT5 (Nov 2026)",
        "badge": "RECENT MARKET",
        "desc": "Rekaman 1.200+ bar M15 terbaru dari terminal MetaTrader 5 sebagai pembanding offline kondisi pasar terkini.",
    },
}


def classify_feature_domain(feat_name):
    if feat_name in FEATURE_INFO:
        return FEATURE_INFO[feat_name][0]
    if "DXY" in feat_name and not feat_name.startswith("Macro_"):
        return "DXY Kausal"
    if any(k in feat_name for k in ["H1_", "H4_", "MTF_", "HTF_", "Weekly_", "24H_", "Dist_PDH", "Dist_PDL"]):
        return "MTF H1/H4"
    if any(k in feat_name for k in ["Macro_", "GK_", "VarRatio", "Hour_", "Day_", "VWAP_"]):
        return "Makro & Sesi"
    return "M15 / SMC"


def describe_feature(feat_name):
    if feat_name in FEATURE_INFO:
        return FEATURE_INFO[feat_name][1]
    return f"Fitur kausal {feat_name} pada domain {classify_feature_domain(feat_name)}"


def load_demo_model(use_production_model=False):
    if use_production_model and os.path.exists(PRODUCTION_MODEL_PATH):
        obj = joblib.load(PRODUCTION_MODEL_PATH)
        return {
            "kind": "production",
            "label": "Production SKRIPSI-V31-67F (Trained s.d. 26 Nov 2026)",
            "bundle": obj,
            "lgbm_clf": None,
            "feature_cols": list(obj.feature_cols),
        }
    if os.path.exists(CANONICAL_MODEL_PATH):
        obj = joblib.load(CANONICAL_MODEL_PATH)
        return {
            "kind": "canonical",
            "label": "Canonical REF-31 5K OOS Model (Trained <= 03 Sep 2026, Zero Leakage)",
            "bundle": obj["bundle"],
            "lgbm_clf": obj.get("lgbm_clf"),
            "feature_cols": list(obj["feature_cols"]),
        }
    obj = joblib.load(PRODUCTION_MODEL_PATH)
    return {
        "kind": "production",
        "label": "Production SKRIPSI-V31-67F (Fallback)",
        "bundle": obj,
        "lgbm_clf": None,
        "feature_cols": list(obj.feature_cols),
    }


def list_sample_packets():
    os.makedirs(SAMPLES_DIR, exist_ok=True)
    items = []
    for fname in sorted(os.listdir(SAMPLES_DIR)):
        if not fname.endswith(".csv"):
            continue
        meta = SAMPLE_DESCRIPTIONS.get(
            fname,
            {"title": fname, "badge": "CSV PACKET", "desc": "Paket data sampel M15 XAUUSD + DXY."},
        )
        items.append({"filename": fname, "path": os.path.join(SAMPLES_DIR, fname), **meta})
    return items


def parse_csv_packet(file_or_path):
    if isinstance(file_or_path, (str, os.PathLike)):
        df = pd.read_csv(file_or_path)
    elif isinstance(file_or_path, (bytes, bytearray)):
        df = pd.read_csv(io.BytesIO(file_or_path))
    else:
        df = pd.read_csv(file_or_path)

    cols_lower = {c.lower().strip(): c for c in df.columns}
    ren = {}
    for req in ["time", "open", "high", "low", "close"]:
        if req not in df.columns and req in cols_lower:
            ren[cols_lower[req]] = req
    if ren:
        df = df.rename(columns=ren)

    missing = [c for c in ["time", "open", "high", "low", "close"] if c not in df.columns]
    if missing:
        raise ValueError(f"Kolom wajib tidak ditemukan di CSV: {missing}")

    if "tick_volume" not in df.columns:
        df["tick_volume"] = df[cols_lower["volume"]] if "volume" in cols_lower else 100.0

    df["time"] = pd.to_datetime(df["time"])
    df = df.sort_values("time").drop_duplicates(subset=["time"]).reset_index(drop=True)
    return df


def fetch_mt5_realtime_packet(n_bars=1200):
    try:
        import MetaTrader5 as mt5
    except ImportError as exc:
        raise RuntimeError(f"Library MetaTrader5 tidak terpasang: {exc}")

    mt5_paths = [
        r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe",
        r"C:\Program Files\MetaTrader 5\terminal64.exe",
    ]
    ok = mt5.initialize()
    if not ok:
        for mp in mt5_paths:
            if os.path.exists(mp) and mt5.initialize(path=mp):
                ok = True
                break
    if not ok:
        raise RuntimeError(f"Gagal terhubung ke terminal MetaTrader 5: {mt5.last_error()}")

    try:
        sym_xau = "XAUUSD" if mt5.symbol_info("XAUUSD") else ("XAUUSDm" if mt5.symbol_info("XAUUSDm") else "GOLD")
        mt5.symbol_select(sym_xau, True)
        mt5.symbol_select("DXY", True)

        r_xau = mt5.copy_rates_from_pos(sym_xau, mt5.TIMEFRAME_M15, 0, n_bars + 5)
        if r_xau is None or len(r_xau) < 200:
            raise RuntimeError(f"Data MT5 {sym_xau} M15 kurang atau gagal diambil.")
        dx = pd.DataFrame(r_xau)
        dx["time"] = pd.to_datetime(dx["time"], unit="s")
        # Ambil bar yang sudah tertutup penuh (exclude bar running paling akhir)
        dx = dx.iloc[:-1].tail(n_bars).reset_index(drop=True)

        r_dxy = mt5.copy_rates_from_pos("DXY", mt5.TIMEFRAME_M15, 0, n_bars + 50)
        if r_dxy is not None and len(r_dxy) > 20:
            dd = pd.DataFrame(r_dxy)
            dd["time"] = pd.to_datetime(dd["time"], unit="s")
            dd = dd.sort_values("time")
            aligned = pd.merge_asof(
                dx[["time"]].sort_values("time"),
                dd[["time", "open", "high", "low", "close"]].rename(
                    columns={"open": "dxy_open", "high": "dxy_high", "low": "dxy_low", "close": "dxy_close"}
                ),
                on="time",
                direction="backward",
            )
            for c in ["dxy_open", "dxy_high", "dxy_low", "dxy_close"]:
                dx[c] = aligned[c].ffill().fillna(100.0).values
        dx["split_role"] = "context"
        dx.loc[len(dx) - 1, "split_role"] = "target_signal"
        return dx[["time", "open", "high", "low", "close", "tick_volume", "dxy_open", "dxy_high", "dxy_low", "dxy_close", "split_role"]]
    finally:
        mt5.shutdown()


def _extract_local_contributions(model_ctx, row_df, signal_str, pb, ps):
    lgbm_clf = model_ctx.get("lgbm_clf")
    feats = model_ctx["feature_cols"]
    if lgbm_clf is None:
        return []

    # Tentukan kelas yang dijelaskan: BUY=1, SELL=2, atau kelas dominan saat STANDBY
    target_cls = 1 if signal_str == "BUY" else (2 if signal_str == "SELL" else (1 if pb >= ps else 2))
    target_cls_name = "BUY (Kelas 1)" if target_cls == 1 else "SELL (Kelas 2)"

    X_arr = row_df[feats].values.astype(float)
    raw_contrib = lgbm_clf.booster_.predict(X_arr, pred_contrib=True)[0]
    n_f = len(feats)
    stride = n_f + 1
    if len(raw_contrib) == 3 * stride:
        cls_contrib = raw_contrib[target_cls * stride : target_cls * stride + n_f]
    elif len(raw_contrib) == stride:
        cls_contrib = raw_contrib[:n_f]
    else:
        return []

    row_vals = row_df[feats].iloc[0]
    order = np.argsort(np.abs(cls_contrib))[::-1][:10]
    out = []
    for rank_i, idx_f in enumerate(order, 1):
        fname = feats[idx_f]
        val = float(row_vals[fname])
        cval = float(cls_contrib[idx_f])
        out.append({
            "rank": rank_i,
            "feature": fname,
            "domain": classify_feature_domain(fname),
            "description": describe_feature(fname),
            "value": round(val, 5),
            "contribution": round(cval, 5),
            "abs_contribution": round(abs(cval), 5),
            "target_class": target_cls_name,
        })
    return out


def _simulate_forward_validation(df_raw, target_idx, dec, h_max=48):
    sig = dec["signal"]
    future = df_raw.iloc[target_idx + 1 : target_idx + 1 + h_max].copy()
    if len(future) == 0:
        return {"has_future": False, "bars_available": 0, "status": "BELUM_ADA_DATA_DEPAN"}

    entry_px = float(df_raw.iloc[target_idx]["close"])
    sl_usd = float(dec["sl_usd"])
    tp_usd = float(dec["tp_usd"])
    if sig == "STANDBY":
        max_up = float(future["high"].max() - entry_px)
        max_dn = float(entry_px - future["low"].min())
        return {
            "has_future": True,
            "bars_available": len(future),
            "status": "STANDBY_NO_TRADE",
            "entry_price": round(entry_px, 2),
            "sl_price": None,
            "tp_price": None,
            "exit_bar_offset": None,
            "exit_time": None,
            "exit_price": None,
            "pnl_usd": 0.0,
            "summary": f"Model memilih STANDBY (tidak entry). Pergerakan 48 bar setelahnya: naik +${max_up:.2f} / turun -${max_dn:.2f}.",
        }

    is_buy = (sig == "BUY")
    sl_px = entry_px - sl_usd if is_buy else entry_px + sl_usd
    tp_px = entry_px + tp_usd if is_buy else entry_px - tp_usd

    outcome = "TIMECUT_48"
    exit_offset = len(future)
    exit_px = float(future.iloc[-1]["close"])
    exit_time = str(future.iloc[-1]["time"])

    for step_i, (_, frow) in enumerate(future.iterrows(), 1):
        hi_f = float(frow["high"])
        lo_f = float(frow["low"])
        if is_buy:
            hit_sl = lo_f <= sl_px
            hit_tp = hi_f >= tp_px
        else:
            hit_sl = hi_f >= sl_px
            hit_tp = lo_f <= tp_px

        if hit_sl:
            outcome = "SL_HIT"
            exit_offset = step_i
            exit_px = sl_px
            exit_time = str(frow["time"])
            break
        if hit_tp:
            outcome = "TP_HIT"
            exit_offset = step_i
            exit_px = tp_px
            exit_time = str(frow["time"])
            break

    raw_pnl = (exit_px - entry_px) if is_buy else (entry_px - exit_px)
    net_pnl = raw_pnl - 0.35
    label_map = {
        "TP_HIT": f"TP TERCAPAI pada bar +{exit_offset} ({exit_time}) -> Net +${net_pnl:.2f}",
        "SL_HIT": f"SL TERSENTUH pada bar +{exit_offset} ({exit_time}) -> Net -${abs(net_pnl):.2f}",
        "TIMECUT_48": f"TIME-CUT H={len(future)} ({exit_time}) -> Net ${net_pnl:+.2f}",
    }
    return {
        "has_future": True,
        "bars_available": len(future),
        "status": outcome,
        "entry_price": round(entry_px, 2),
        "sl_price": round(sl_px, 2),
        "tp_price": round(tp_px, 2),
        "exit_bar_offset": exit_offset,
        "exit_time": exit_time,
        "exit_price": round(exit_px, 2),
        "pnl_usd": round(net_pnl, 2),
        "summary": label_map[outcome],
    }


def resolve_default_target_idx(df_raw):
    if "split_role" in df_raw.columns:
        hits = df_raw.index[df_raw["split_role"].astype(str) == "target_signal"].tolist()
        if hits:
            return int(hits[0])
    return max(0, len(df_raw) - 1)


def run_causal_inference(df_raw, target_idx=None, use_production_model=False):
    if target_idx is None:
        target_idx = resolve_default_target_idx(df_raw)
    target_idx = int(np.clip(target_idx, 120, len(df_raw) - 1))

    # Strict Causal Slice: model NEVER sees bars > target_idx
    df_causal = df_raw.iloc[: target_idx + 1].copy()
    df_m15 = df_causal[["time", "open", "high", "low", "close", "tick_volume"]].copy()
    df_m15["time"] = pd.to_datetime(df_m15["time"])
    df_m15 = df_m15.set_index("time")

    df_dxy = None
    if all(c in df_causal.columns for c in ["dxy_open", "dxy_high", "dxy_low", "dxy_close"]):
        df_dxy = df_causal[["time", "dxy_open", "dxy_high", "dxy_low", "dxy_close"]].rename(
            columns={"dxy_open": "open", "dxy_high": "high", "dxy_low": "low", "dxy_close": "close"}
        )
        df_dxy["tick_volume"] = 100.0
        df_dxy["time"] = pd.to_datetime(df_dxy["time"])
        df_dxy = df_dxy.set_index("time")

    b_feats, f67, _, _, _ = r31.extract_ref31_67_features(df_m15, df_dxy=df_dxy)
    model_ctx = load_demo_model(use_production_model=use_production_model)
    bundle = model_ctx["bundle"]

    dec = bundle.decide_trade(b_feats, row_idx=-1)
    pr = bundle.predict_proba(b_feats.iloc[-1:])[0]
    p0, pb, ps = float(pr[0]), float(pr[1]), float(pr[2])

    target_row = df_raw.iloc[target_idx]
    entry_px = float(target_row["close"])
    sl_usd = float(dec["sl_usd"])
    tp_usd = float(dec["tp_usd"])
    sig = dec["signal"]
    sl_px = (entry_px - sl_usd) if sig == "BUY" else ((entry_px + sl_usd) if sig == "SELL" else None)
    tp_px = (entry_px + tp_usd) if sig == "BUY" else ((entry_px - tp_usd) if sig == "SELL" else None)

    contribs = _extract_local_contributions(model_ctx, b_feats.iloc[-1:], sig, pb, ps)
    fwd = _simulate_forward_validation(df_raw, target_idx, dec, h_max=48)

    # Context window (last 90 bars before & including signal) + optional 48 future bars for chart
    ctx_start = max(0, target_idx - 89)
    ctx_df = df_raw.iloc[ctx_start : target_idx + 1].copy()
    fut_df = df_raw.iloc[target_idx + 1 : target_idx + 49].copy()

    return {
        "model_label": model_ctx["label"],
        "model_kind": model_ctx["kind"],
        "target_idx": int(target_idx),
        "total_rows": int(len(df_raw)),
        "causal_bars_used": int(len(df_causal)),
        "signal_time": str(target_row["time"]),
        "close_price": round(entry_px, 2),
        "dxy_close": round(float(target_row["dxy_close"]), 3) if "dxy_close" in target_row and pd.notna(target_row["dxy_close"]) else None,
        "decision": {
            "signal": sig,
            "buy_pct": round(pb * 100.0, 2),
            "sell_pct": round(ps * 100.0, 2),
            "noise_pct": round(p0 * 100.0, 2),
            "edge_pct": round(abs(pb - ps) * 100.0, 2),
            "sl_usd": round(sl_usd, 2),
            "tp_usd": round(tp_usd, 2),
            "rr_ratio": round(tp_usd / max(sl_usd, 1e-9), 2),
            "sl_price": round(sl_px, 2) if sl_px is not None else None,
            "tp_price": round(tp_px, 2) if tp_px is not None else None,
            "reason": dec["reason"],
            "gk_vol_ratio": round(float(b_feats["GK_Vol_Ratio"].iloc[-1]), 3),
            "mtf_align": round(float(b_feats["MTF_Trend_Align"].iloc[-1]), 3),
            "h4_dist_ema50": round(float(b_feats["H4_Dist_EMA50"].iloc[-1]), 5),
            "dxy_h4_trend_z": round(float(b_feats["DXY_H4_Trend_Z"].iloc[-1]), 3),
        },
        "top_features": contribs,
        "forward_validation": fwd,
        "context_candles": ctx_df[["time", "open", "high", "low", "close", "tick_volume"]].assign(
            time=lambda d: d["time"].astype(str)
        ).to_dict(orient="records"),
        "future_candles": fut_df[["time", "open", "high", "low", "close", "tick_volume"]].assign(
            time=lambda d: d["time"].astype(str)
        ).to_dict(orient="records"),
    }
