---
description: Protokol wajib anti-leakage saat audit model, backtest OOS, dan memverifikasi integritas kode trading skripsi/produksi.
---

# Protokol Anti-Leakage & Audit Integritas Model

1. **Pemisahan Ketat File Evaluasi vs File Produksi (`full_tr`):**
   - Model `.pkl` di root (`model_m15_skripsi_v27.pkl`, `model_m15_pro_v27.pkl`, `model_m15_pro_v28.pkl`, dll.) adalah **model produksi live** yang dilatih hingga bar terakhir (`full_tr`). **DILARANG KERAS** memuat file produksi tersebut untuk backtest OOS mundur!
   - Semua skrip riset dan backtest bersih wajib berada di `05_LAB_BACKTEST_BERSIH_ZERO_LEAKAGE/` dan wajib memanggil `anti_leakage_guard.assert_zero_leakage_model(...)` serta membuktikan `train_max_time < test_min_time` dengan `96` purge bar (24 jam pada M15).
   - Skrip lama yang terdeteksi memuat `full_tr` `.pkl` untuk backtest dikarantina di `06_KARANTINA_LEAKAGE_JANGAN_DIPAKAI/` dengan prefiks `[LEAKAGE_IN_SAMPLE]_`. Jangan pernah mengutip angkanya sebagai OOS bersih.

2. **Kunci Paket Audit Akademik (`02_AUDIT_EKSPERIMEN_REF27/`):**
   - Folder `02_AUDIT_EKSPERIMEN_REF27/` dan seluruh isinya adalah paket kanonis Skripsi yang terikat SHA-256 (`MANIFEST_DAN_CHECKSUM_SHA256.json`). Jangan dimodifikasi atau dicampur dengan eksperimen produksi.

3. **Protokol Audit 5-Lapis (Jika User Meminta "Cek Leakage / Audit Ulang"):**
   Jangan pernah hanya mengecek sintaks fitur (`shift(1)` / `merge_asof`) di permukaan. Selalu buktikan secara eksekusi nyata semua 5 hal berikut:
   1. **Identitas File & Hash:** Sebutkan path persis file `.pkl`, ukuran, `LastWriteTime`, dan `metadata['dataset']` / tanggal latihnya.
   2. **Batas Waktu & Purge Eksak:** Cetak `train_min_time .. train_max_time`, panjang purge bar (`>= 96` bar pada M15), `test_min_time .. test_max_time`, dan `assert len(intersect(train_idx, test_idx)) == 0`.
   3. **Konsistensi Engine Fitur:** Pastikan engine ekstraksi fitur (`ref25_ref26_engine.py`) saat training identik rumus 100% dengan engine saat testing/live.
   4. **Multi-Fold Walk-Forward:** Tolak menyimpulkan model unggul hanya dari 1 jendela 5.000 bar; wajib verifikasi minimal 3–4 fold Walk-Forward berurutan + True Unseen terbaru.
   5. **Sinkronisasi Catatan:** Bandingkan hasil eksekusi kode langsung vs angka di `BUKU_BESAR_ACUAN_UTAMA_SKRIPSI.md` dan `models_registry_full.json`.
