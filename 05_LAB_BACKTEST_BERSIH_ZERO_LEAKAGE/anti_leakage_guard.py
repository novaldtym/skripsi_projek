# -*- coding: utf-8 -*-
"""
Hard Anti-Leakage Guardrail untuk Seluruh Skrip Backtest & Riset.
Wajib dipanggil di awal setiap skrip evaluasi OOS / Walk-Forward.
Akan MEMBLOKIR (raise ValueError) jika model yang diload mengandung kontaminasi in-sample!
"""
import os
import hashlib
import pandas as pd


def assert_zero_leakage_model(model_obj, model_path, test_start_time, purge_hours=24):
    """
    Memastikan model yang dipakai untuk backtest TIDAK dilatih hingga melewati batas test_start_time.
    Mengecek `metadata['dataset']['end']` / `metadata['train_end_time']` dan nama file produksi `full_tr`.
    """
    fname = os.path.basename(model_path).lower()
    test_ts = pd.Timestamp(test_start_time)
    meta = getattr(model_obj, "metadata", None) if not isinstance(model_obj, dict) else model_obj.get("metadata")

    train_end_str = None
    if isinstance(meta, dict):
        train_end_str = meta.get("train_end_time") or (meta.get("dataset") or {}).get("end")

    # 1. Blokir jika nama file jelas merupakan model produksi live tanpa atribut train_end_time eksplisit < test_start
    if train_end_str is None:
        if "oos_eval" not in fname and "pre_oos" not in fname and "wf_fold" not in fname:
            raise ValueError(
                f"[ANTI-LEAKAGE BLOCK] Model '{model_path}' tidak memiliki metadata 'train_end_time' / 'dataset.end' "
                f"dan bukan bundel '*_oos_eval.pkl' atau '*_pre_oos.pkl'. DILARANG dipakai untuk backtest!"
            )
        return True

    train_end_ts = pd.Timestamp(train_end_str)
    required_cutoff = test_ts - pd.Timedelta(hours=purge_hours)
    if train_end_ts > required_cutoff:
        raise ValueError(
            f"[ANTI-LEAKAGE BLOCK] KONTAMINASI IN-SAMPLE TERDETEKSI pada '{model_path}'!\n"
            f"  - Batas akhir data latih model : {train_end_ts}\n"
            f"  - Batas awal data uji OOS       : {test_ts}\n"
            f"  - Jeda purge wajib minimal      : {purge_hours} jam (harus <= {required_cutoff})\n"
            f"  -> File ini adalah bundel PRODUKSI LIVE (full_tr), HARAM dipakai backtest mundur!"
        )
    return True


def file_sha256_short(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()[:16]
