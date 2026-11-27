# -*- coding: utf-8 -*-
"""
Shared Canonical Feature & Inference Engine for:
  - [REF-30] PRO-V30-117F: Pure LightGBM Binary 117F (113F REF-29 + 4F Causal London/NY 30m Opening Range)

Zero Leakage & Clean Isolation Guarantees:
  - Semua H1/H4/DXY diselaraskan secara kausal (backward merge_asof).
  - 113 fitur REF-29 + 4 fitur level Opening Range 30m London (08:00 LDN) & NY (08:00 NY) = 117 fitur.
  - Reset harian per sesi menjamin kesetaraan bit-for-bit antara riwayat penuh dan slice live 1.200 bar.
  - Pure NumPy tree evaluator (zero C++ DLL / AVX crash saat runtime server).
"""
from zoneinfo import ZoneInfo
import numpy as np
import pandas as pd
import ref29_pro_engine as r29

_LDN_TZ = ZoneInfo("Europe/London")
_NY_TZ = ZoneInfo("America/New_York")

PRO_V30_EXTRA_4_COLS = [
    "V30_Dist_LDN_OR_Hi",
    "V30_Dist_LDN_OR_Lo",
    "V30_Dist_NY_OR_Hi",
    "V30_Dist_NY_OR_Lo",
]


def _compute_causal_or_4_features(df_index, high_arr, low_arr, close_arr, atr_arr):
    """
    Menghitung jarak kausal terhadap High/Low 30 menit pertama pembukaan sesi
    London (08:00-08:30 Europe/London) dan New York (08:00-08:30 America/New_York).
    Nilai baru aktif setelah candle kedua (08:15->08:30 waktu lokal) selesai terbentuk.
    """
    idx_utc = df_index.tz_localize("UTC") if df_index.tz is None else df_index.tz_convert("UTC")
    idx_ldn = idx_utc.tz_convert(_LDN_TZ)
    idx_ny = idx_utc.tz_convert(_NY_TZ)

    ldn_d = idx_ldn.date
    ldn_m = idx_ldn.hour * 60 + idx_ldn.minute
    ny_d = idx_ny.date
    ny_m = idx_ny.hour * 60 + idx_ny.minute

    n = len(df_index)
    dist_ldn_hi = np.zeros(n, dtype=np.float64)
    dist_ldn_lo = np.zeros(n, dtype=np.float64)
    dist_ny_hi = np.zeros(n, dtype=np.float64)
    dist_ny_lo = np.zeros(n, dtype=np.float64)

    cur_ld = None
    l_hi = -1e18
    l_lo = 1e18
    l_ready = False

    cur_nd = None
    n_hi = -1e18
    n_lo = 1e18
    n_ready = False

    for i in range(n):
        atr_i = max(float(atr_arr[i]), 0.25)
        c_i = float(close_arr[i])
        h_i = float(high_arr[i])
        l_i = float(low_arr[i])

        if ldn_d[i] != cur_ld:
            cur_ld = ldn_d[i]
            l_hi = -1e18
            l_lo = 1e18
            l_ready = False
        if 480 <= ldn_m[i] < 510:  # 08:00 .. 08:29 Europe/London
            if h_i > l_hi:
                l_hi = h_i
            if l_i < l_lo:
                l_lo = l_i
            if ldn_m[i] >= 495:  # 08:15 bar closes at 08:30 LDN
                l_ready = True
        if l_ready and ldn_m[i] >= 495:
            dist_ldn_hi[i] = np.clip((l_hi - c_i) / atr_i, -6.0, 6.0)
            dist_ldn_lo[i] = np.clip((c_i - l_lo) / atr_i, -6.0, 6.0)

        if ny_d[i] != cur_nd:
            cur_nd = ny_d[i]
            n_hi = -1e18
            n_lo = 1e18
            n_ready = False
        if 480 <= ny_m[i] < 510:  # 08:00 .. 08:29 America/New_York
            if h_i > n_hi:
                n_hi = h_i
            if l_i < n_lo:
                n_lo = l_i
            if ny_m[i] >= 495:  # 08:15 bar closes at 08:30 NY
                n_ready = True
        if n_ready and ny_m[i] >= 495:
            dist_ny_hi[i] = np.clip((n_hi - c_i) / atr_i, -6.0, 6.0)
            dist_ny_lo[i] = np.clip((c_i - n_lo) / atr_i, -6.0, 6.0)

    return {
        "V30_Dist_LDN_OR_Hi": dist_ldn_hi,
        "V30_Dist_LDN_OR_Lo": dist_ldn_lo,
        "V30_Dist_NY_OR_Hi": dist_ny_hi,
        "V30_Dist_NY_OR_Lo": dist_ny_lo,
    }


def extract_ref30_117_features(df_m15, df_h1=None, df_h4=None, df_dxy=None, df_dxy_h1=None, df_dxy_h4=None):
    """
    Membangun matriks fitur 117F (113 Fitur REF-29 + 4 Fitur Opening Range London/NY Kausal)
    beserta B1 Zone-SL untuk REF-30 PRO-V30-117F.
    """
    b, fcols113, sl_b1_buy, sl_b1_sell, atr_u = r29.extract_ref29_113_features(
        df_m15, df_h1=df_h1, df_h4=df_h4, df_dxy=df_dxy, df_dxy_h1=df_dxy_h1, df_dxy_h4=df_dxy_h4
    )
    or4 = _compute_causal_or_4_features(
        b.index,
        b["high"].values.astype(float),
        b["low"].values.astype(float),
        b["close"].values.astype(float),
        atr_u,
    )
    for col in PRO_V30_EXTRA_4_COLS:
        b[col] = np.nan_to_num(np.asarray(or4[col], dtype=float), nan=0.0, posinf=0.0, neginf=0.0)

    fcols117 = list(fcols113) + list(PRO_V30_EXTRA_4_COLS)
    return b, fcols117, sl_b1_buy, sl_b1_sell, atr_u


class ProV30OrBundle(r29.ProV29LabaBundle):
    """
    Kontainer resmi produksi REF-30 (PRO-V30-117F):
      - Dual Pure LightGBM Binary Classifiers (P_BUY & P_SELL) pada 117 Fitur Kausal Murni
      - Barrier B1_RR1.50 [eb05_DynRR_CD6]: EdgeMargin=0.05, pb>=0.36, ps>=0.35, 2-Strike CD6, DynRR, H=48.
    """
    def __init__(self, **kwargs):
        kwargs.setdefault("model_id", "PRO-V30-117F")
        kwargs.setdefault("ref_id", "REF-30")
        super().__init__(**kwargs)
