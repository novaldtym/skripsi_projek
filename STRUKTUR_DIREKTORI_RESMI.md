# Peta Klasifikasi & Struktur Direktori Resmi (`d:\SKRIPSI INFORMATIKA`)

Diperbarui: **25 November 2026** (Pasca-Audit Forensik & Penataan Anti-Leakage).

| Folder / Lokasi | Fungsi & Klasifikasi | Aturan Akses |
| :--- | :--- | :--- |
| **Root (`d:\SKRIPSI INFORMATIKA\`)** | **Produksi Live Server, Launcher & Dokumen Acuan Utama** (`Eksekusi_Otomatis_*.py`, `Web_Dashboard_Server.py`, `Supervisor_Trading_Bot.py`, `PUSH_UPDATE_KE_LAPTOP.py`, `ref25_ref26_engine.py`, `.pkl` aktif live `full_tr`, `models_registry_full.json`, `active_model_state.json`, `BUKU_BESAR_ACUAN_UTAMA_SKRIPSI.md`, `DRAF NASKAH SKRIPSI LENGKAP 1.docx`). | `.pkl` di root **HANYA untuk trading live ke depan**, HARAM untuk backtest mundur! |
| `01_DOKUMEN_SKRIPSI/` | **Naskah Resmi Skripsi (`DRAF NASKAH SKRIPSI LENGKAP bersih.docx`), Presentasi & Panduan Sidang.** | Naskah akademis resmi UPN "Veteran" Yogyakarta. |
| `02_AUDIT_EKSPERIMEN_REF27/` | **Paket Kanonis Paper Skripsi (TERKUNCI SHA-256).** Berisi `REPRODUCE_CANONICAL_REF27_EXPERIMENT.py`, `model_m15_skripsi_v27_oos_eval.pkl` (100% zero-leakage), `DATASET_SNAPSHOT_RAW/`, `05_KELUARAN_LOG_DAN_TABEL_BAB_IV.json`, `MANIFEST_DAN_CHECKSUM_SHA256.json`. | **READ-ONLY / LOCKED.** Jangan diubah atau ditimpa agar keutuhan SHA-256 terjaga. |
| `02_RISET_DAN_AUDIT_MODEL/` & `03_DATA_DAN_HASIL_EVALUASI/` | **Arsip Hasil Riset & Grafik Auditor Terdahulu** (Oktober–Awal November). | Arsip referensi historis. |
| `04_ARSIP_MODEL_DAN_NOTEBOOK/` | **Arsip Reset Forward Testing MT5 & Backup Notebook.** | Arsip ledger MT5 per tanggal reset. |
| **`05_LAB_BACKTEST_BERSIH_ZERO_LEAKAGE/`** | **Laboratorium Riset & Backtest Bebas Leakage** (`BACKTEST_ZEROLEAK_*.py`, `AUDIT_*.py`, plus **`anti_leakage_guard.py`**). | Wajib memakai `_oos_eval` / Walk-Forward strict purge 96 bar & melewati `anti_leakage_guard.py`. |
| **`06_KARANTINA_LEAKAGE_JANGAN_DIPAKAI/`** | **Karantina Skrip Backtest Bocor (`full_tr` in-sample)** (`[LEAKAGE_IN_SAMPLE]_*`). | **DILARANG DIPAKAI** sebagai tolok ukur performa OOS. Hanya arsip forensik. |
| **`07_ARSIP_DRAF_LAMA_DAN_SCRATCH/`** | **Arsip Draf Lama, Test Docx, Model Usang Non-Aktif, & Skrip Scratch Lama** (4 subfolder rapi: `01_Skrip_Scratch_Sementara_Root`, `02_Draf_Skripsi_Dan_Test_Docx_Lama`, `03_Model_Usang_NonAktif`, `04_Skrip_Scratch_Eksperimen_Lama`). | Arsip rapi agar tidak mencemari root dan folder riset aktif. |
| `.agents/rules/anti-leakage-audit.md` | **Aturan AI Permanen (Workspace Rule)** untuk memaksa audit 5-lapis sebelum menyatakan bebas leakage. | Dibaca & dipatuhi oleh AI pada setiap sesi. |
| `scratch/tmp/` | Folder sementara aktif yang dipakai oleh `Auto_Logger_Forward_Testing.py`. | Jangan dihapus saat bot aktif. |
