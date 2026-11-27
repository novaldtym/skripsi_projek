# KARANTINA — SKRIP BACKTEST TERKONTAMINASI LEAKAGE (`full_tr`)

Seluruh file di folder ini diberi prefiks `[LEAKAGE_IN_SAMPLE]_` dan **DILARANG DIPAKAI SEBAGAI ACUAN PERFORMA OOS**.

## Mengapa Dikarantina?
Skrip-skrip ini dibuat sejak 17 November 2026 malam (dan beberapa skrip turunan 24 November 2026) dengan keliru memuat file **model produksi live (`model_m15_skripsi_v27.pkl` / `model_m15_pro_v27.pkl`)** yang dilatih pada seluruh data (`full_tr`), lalu mengujinya pada `df_oos` yang berada di dalam rentang data latihnya sendiri.

Akibat kontaminasi *in-sample* (*memorization*) ini, muncul angka semu `+$1.828` s/d `+$2.428` (WR `57%–77%`) yang tidak mencerminkan kemampuan generalisasi OOS sebenarnya.

File-file ini disimpan **hanya sebagai bukti historis forensik**, jangan pernah dieksekusi untuk klaim performa baru.
