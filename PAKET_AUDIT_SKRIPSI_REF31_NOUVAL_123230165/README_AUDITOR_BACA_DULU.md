# Paket Audit Resmi Skripsi Informatika — Protokol `REF-31` (`SKRIPSI-V31-67F`)

**Peneliti:** Nouval Ditya Maheswara (`NIM: 123230165`, S1 Informatika UPN "Veteran" Yogyakarta)  
**Tanggal Pemaketan:** 27 November 2026  

## Struktur Isi Paket

### `01_Naskah_Dan_Dossier/`
- `DRAF NASKAH SKRIPSI LENGKAP bersih.docx` — Naskah skripsi final (`Bab I – Bab V`, 61 halaman teraudit Word COM, 51 persamaan native Word OMML `<m:oMath>`, 13 tabel teraudit, `0` temuan usang/overclaim, `0` sitasi hilang).
- `DOSSIER_AUDIT_MODEL_SKRIPSI_REF31.md` — Dokumen acuan tunggal (*Single Source of Truth*) dengan protokol eksekusi utama **`Sim C` (`open[t+1] + spread MT5 aktual + $0,20 slippage`)** + pemisahan eksplisit 5 lapis aturan.
- `DOSSIER_PERSIAPAN_AUDIT_SKRIPSI_REF31.md` — Ringkasan bukti audit otomatis dan checklist 21 item.
- `REKAP_PENYESUAIAN_DRAF_BERSIH_REF31.md` & `LAPORAN_HARIAN_MINGGUAN_BULANAN_REF31.md`.
- `BUKTI_HASIL_AUDIT_OTOMATIS_NASKAH.txt` — Log pemeriksaan otomatis bebas teks/angka usang & XML `.docx`.

### `02_Data_Uji_Dan_Rekap_Performa/`
- `01_Data_Uji_Canonical_5K_OOS_5000_Bar_dan_Prediksi.csv` — Tepat **`5.000` bar OOS** (`2026-09-06 23:45` – `2026-11-20 11:00`) beserta harga, spread, DXY, jarak SL/TP B1, *ground truth*, Softmax `Noise/Buy/Sell`, `Edge`, dan sinyal DSS.
- `02_Data_Snapshot_Kanonikal_Full_56670_Bar_Split.csv` — Seluruh **`56.670` bar snapshot** beserta partisi (`TRAIN_51526`, `PURGE_96`, `OOS_5K`, `FORWARD_BUFFER_48`).
- `02B_Data_Unseen_387_Bar_Nov20_Nov26.csv` & `02C_Data_Unseen_339_Bar_PostBuffer_Nov23_Nov26.csv` — Data *unseen* terekonsiliasi lengkap.
- `raw_data/` — Data mentah MT5 offline (`raw_XAUUSD_M15_pool_plus_warmup.csv.gz`, `raw_XAUUSD_H1.csv`, `raw_XAUUSD_H4.csv`, `raw_DXY_M15.csv.gz`, `raw_DXY_H1.csv`, `raw_DXY_H4.csv`, `macro_calendar_events_2024_2026.csv`).
- `feature_matrices/` — Matriks lengkap **67 Fitur** (`04_Matriks_Fitur_67F_Canonical_5K_OOS.csv`, `05_Matriks_Fitur_67F_Train_51526.csv.gz`, `audit_missing_zero_67f.csv`).
- `csv_tabel_bab4/` — Seluruh tabel (`Tabel_4_1..4_6`, `PreSplit_Tuning_Validation.csv`, `Controlled_Permutation_5000_Summary.csv`, seluruh *trade log* `Sim C` `5K`, `20K`, `Unseen 387b`, `Unseen 339b`, & referensi `Sim A`).
- `03_Rekap_Performa_Lengkap_Bab_IV_REF31.xlsx` — Workbook Excel 16 sheet.
- `paket_sampel_sempro_5_csv/` — 5 sampel CSV untuk antarmuka evaluator demo.

### `03_Kode_Sumber_Dan_Model_REF31/` (**100% Mandiri — Zero `scratch.*` / `Auto_Logger` Imports**)
- Engine fitur (`ref31_engine.py`, `real_macro_pipeline.py`, `ref29_pro_engine.py`, `ref31_audit_core.py`).
- Model beku (`model_skripsi_ref31_canonical_5k.pkl` & `model_m15_skripsi_v31.pkl`) + `demo_sempro/`.
- **Cara Verifikasi Mandiri (100% Offline, Tanpa MT5) dari root folder paket:**
  1. `python 03_Kode_Sumber_Dan_Model_REF31/verify_audit_numbers.py` *(validasi metrik CSV & seluruh trade log Sim C/Sim A/Unseen)*
  2. `python 03_Kode_Sumber_Dan_Model_REF31/run_anti_leakage_and_repro_suite.py` *(ekstrak ulang 67 fitur dari `raw_data/`, uji Prefix Invariance, Future Perturbation, Slice Parity `6.383e-09`, Pure NumPy Parity, dan re-training LGBM offline)*
