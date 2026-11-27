# PANDUAN AUDIT REPRODUSIBILITAS & PEMBUKTIAN KODE REF-27
**Untuk Tim Peneliti & Auditor Independen Skripsi Teknik Informatika UPNVY**
**Peneliti Utama:** Nouval Ditya Maheswara (NIM: 123230165)  
**Tanggal Penguncian Eksperimen Kanonis:** 15 November 2026

Dokumen ini disusun sebagai panduan resmi untuk mereplikasi, memverifikasi, dan mencocokkan setiap angka dalam **Bab I–V Naskah Skripsi**, **Tabel Bab IV**, **Berkas JSON**, dan **Berkas CSV Prediksi/Transaksi OOS REF-27** secara objektif dan matematis tanpa perkiraan (*zero estimation*).

---

## 1. PEMETAAN STATUS VERIFIKASI BUKTI PRIMER KANONIS

| Komponen Audit | Nilai Resmi Naskah Skripsi | Bukti Primer Kode & Log | Status Verifikasi |
| :--- | :--- | :--- | :---: |
| **Dimensi Fitur** | 97 Fitur Multidomain Kausal (NewDXY-97F) | `fcols` pada `ref25_ref26_engine.py` & `01_KONFIGURASI` | **TERVERIFIKASI** |
| **Target Prediksi** | Multikelas 3-Kelas ($H=48$ bar / 12 jam) | `y3` pada `02_PEMBENTUKAN_LABEL_3KELAS_DAN_SPLIT.py` | **TERVERIFIKASI** |
| **Pemisahan OOS** | 5.000 observasi berlabel valid | `te_oos = np.arange(oo_i, n_total - 48)` | **TERVERIFIKASI** |
| **Forward Buffer** | 48 candle masa depan tersedia penuh | Snapshot memiliki 48 bar lanjutan untuk bar terakhir OOS | **TERVERIFIKASI** |
| **Purging Buffer** | 96 observasi antarsplit (24 jam) | `tr_oos = np.arange(0, oo_i - 96)` | **TERVERIFIKASI** |
| **Model Acuan** | REF-27 (LightGBM Tuned Multikelas) | `clf_27 = LGBMClassifier(**P_LGBM_M)` | **TERVERIFIKASI** |
| **Directional AUC** | **0,5731** (Buy vs Sell OOS) | `tabel_4_2[4]['dir_auc']` di JSON & CSV | **TERVERIFIKASI** |
| **OvR-AUC** | **0,5454** (Macro OvR OOS) | `tabel_4_2[4]['ovr_auc']` di JSON & CSV | **TERVERIFIKASI** |
| **Macro F1-Score** | **36,08%** (Rata-rata 3-Kelas) | `tabel_4_2[4]['f1']` di JSON & CSV | **TERVERIFIKASI** |
| **Akurasi 3-Kelas** | **37,20%** (Forced Argmax) | `tabel_4_2[4]['acc']` di JSON & CSV | **TERVERIFIKASI** |
| **Log Loss** | **1,0934** (Penalti Entropi Terkalibrasi) | `tabel_4_2[4]['log_loss']` di JSON & CSV | **TERVERIFIKASI** |
| **Selective Signals**| **689 bar** (Prediction Coverage: 13,78%) | `(sg != 0).sum()` pada 5.000 bar OOS | **TERVERIFIKASI** |
| **Executed Trades** | **154 transaksi** (Execution Rate: 22,35%) | 154 baris pada `OOS_DETAIL_EKSEKUSI_TRANSAKSI.csv` | **TERVERIFIKASI** |
| **Win / Loss** | **71 Menang / 83 Kalah** (Win Rate: 46,10%) | Terhitung persis dari kolom `net_pnl` transaksi | **TERVERIFIKASI** |
| **Net PnL OOS** | **+$584,77** (Friksi Exness $0,35/oz) | `sum(net_pnl)` di JSON, CSV prediksi, & detail | **TERVERIFIKASI** |
| **Profit Factor** | **1,62** | Rasio Gross Win terhadap Gross Loss | **TERVERIFIKASI** |
| **Max Drawdown** | **$85,42** | Penurunan modal maksimal pada kurva ekuitas OOS | **TERVERIFIKASI** |
| **Time Exit Rate** | **3 dari 154 trade (1,9%)** | 98,1% trade selesai di TP/SL (durasi rata-rata 11,2 bar) | **TERVERIFIKASI** |

---

## 2. DAFTAR BERKAS DALAM PAKET AUDIT INI

1. **`DATASET_SNAPSHOT_RAW/`**: Snapshot data historis mentah XAUUSD (M15, H1, H4) dan DXY (M15, H1, H4) dalam format CSV agar seluruh pipeline dapat dieksekusi secara independen tanpa terminal MetaTrader 5 aktif.
2. **`REPRODUCE_CANONICAL_REF27_EXPERIMENT.py`**: Skrip master satu-pintu (*single entry point*) yang mengeksekusi pipeline end-to-end dari snapshot CSV mentah, merekayasa 97 fitur, membentuk label forward valid, melatih model, menjalankan simulasi transaksi, hingga menghasilkan seluruh tabel JSON, CSV, dan manifest SHA-256.
3. **`01_KONFIGURASI_EKSPERIMEN_DAN_DAFTAR_97_FITUR.json`**: Konfigurasi lengkap dataset, hyperparameter LightGBM, aturan selective prediction, dan tabel taksonomi seluruh 97 fitur yang telah diselaraskan dengan formula kode aktual.
4. **`02_PEMBENTUKAN_LABEL_3KELAS_DAN_SPLIT.py`**: Implementasi Triple Barrier ($H=48$, $R:R = 1:2.0$) dan pembagian chronological train/validation/OOS dengan 96-bar buffer serta 48-bar forward labeling buffer.
5. **`03_PELATIHAN_LIGHTGBM_DAN_PREDIKSI.py`**: Algoritma LightGBM Tuned (objective multiclass, Softmax, Log Loss) dan estimasi probabilitas OOS.
6. **`04_SELECTIVE_PREDICTION_DAN_SIMULASI_TRANSAKSI.py`**: Aturan seleksi Chow 1970 ($|P(Buy) - P(Sell)| \ge 0.08$, $GK \ge 0.85$), pembatasan Hard Time Exit 48 bar, dan simulasi transaksi dengan friksi spread Exness $0.35.
7. **`05_KELUARAN_LOG_DAN_TABEL_BAB_IV.json`**: Berkas keluaran json kanonis yang memuat seluruh data angka Tabel 4.1 hingga 4.5.
8. **`OOS_5000_PREDIKSI_DAN_TRANSAKSI_REF27.csv`**: Log 5.000 bar OOS lengkap dengan probabilitas float penuh ketiga kelas, margin, sinyal selective, dan status transaksi bar-demi-bar.
9. **`OOS_DETAIL_EKSEKUSI_TRANSAKSI.csv`**: Log kronologis 154 transaksi tereksekusi beserta harga entry, SL, TP, exit, durasi candle, alasan penutupan, dan Net PnL.
10. **`model_m15_skripsi_v27_oos_eval.pkl`**: Berkas model LightGBM Tuned murni yang dilatih hanya pada data sebelum OOS (`tr_oos`), dapat dimuat langsung dengan `joblib.load()`.
11. **`model_m15_skripsi_v27.pkl`**: Bundle produksi untuk live trading forward testing (dilatih pada seluruh data historis).
12. **`real_macro_pipeline.py` & `ref25_ref26_engine.py`**: Mesin pembangun 85 fitur dasar dan 12 fitur intermarket DXY terbarukan.
13. **`MANIFEST_DAN_CHECKSUM_SHA256.json`**: Hash SHA-256 untuk setiap berkas snapshot input dan seluruh berkas bukti keluaran.

---

## 3. CARA MENJALANKAN REPRODUKSI INDEPENDEN

### Prasyarat:
Python 3.10+ dengan pustaka: `numpy`, `pandas`, `lightgbm`, `xgboost`, `scikit-learn`, `scipy`, `joblib`.

### Eksekusi Satu Perintah:
```bash
python REPRODUCE_CANONICAL_REF27_EXPERIMENT.py
```
Skrip akan berjalan selama ~40 detik dan memperbarui seluruh berkas bukti secara atomik tanpa membutuhkan koneksi MetaTrader 5.

---

## 4. JAWABAN ILMIAH & REKONSILIASI PENUH ATAS CATATAN AUDITOR

### 1. Rekonsiliasi Perbedaan Angka JSON vs CSV
* **Penyebab Awal:** Eksekusi sebelumnya menggunakan live MT5 terminal yang datanya terus bertambah sehingga jendela 5.000 bar bergeser beberapa candle dibanding run awal.
* **Tindakan Peneliti:** Dataset kini **dikunci mati pada snapshot CSV mentah** di `DATASET_SNAPSHOT_RAW/`. Seluruh JSON Bab IV, CSV prediksi 5.000 bar, dan CSV rincian transaksi dihasilkan secara serentak dari **satu run kanonis yang sama**. Angka Net PnL (+$584,77), jumlah transaksi (154), dan metrik klasifikasi kini **100% identik dan konsisten di seluruh dokumen**.

### 2. Penyelesaian Masalah 48 Label Terakhir
* **Solusi Peneliti:** Dataset snapshot memiliki 56.205 bar. Partisi OOS 5.000 bar ditetapkan dari bar ke-51.157 hingga ke-56.157 (`2026-08-30 22:30` s/d `2026-11-13 09:45`). Sebanyak 48 bar setelahnya (`2026-11-13 10:00` s/d `2026-11-13 21:45`) dialokasikan sebagai *Forward Labeling Buffer*. Dengan demikian, **seluruh 5.000 observasi OOS memiliki evaluasi masa depan penuh 48 candle**. Tidak ada satu pun bar yang berlabel default 0 (Noise).

### 3. Sinkronisasi Simulasi Transaksi dengan Hard Time Exit 48 Bar
* Skrip simulasi `04_SELECTIVE_PREDICTION_DAN_SIMULASI_TRANSAKSI.py` dan skrip kanonis master telah disinkronkan dengan menerapkan pembatasan waktu lilin ke-48 (`max_h = 48`). Dari 154 transaksi, 151 transaksi (98,1%) terselesaikan oleh TP/SL dan hanya 3 transaksi (1,9%) yang ditutup oleh `TIME_EXIT_BAR48`.

### 4. Spesifikasi Spread Broker Exness & Friksi $0,35
* Broker Exness untuk simbol XAUUSD memiliki `Digits = 3` dan `Point = 0,001`. Rata-rata spread aktual pada Tabel 4.1 dihitung dengan konversi `spread * 0.001` sehingga tercatat sebesar **$0,135/oz**. Friksi simulasi sebesar **$0,35/oz** merupakan asumsi biaya pulang-pergi konservatif (mencakup spread pasar $0,135 + penyangga slippage $0,215).

### 5. Keutuhan Taksonomi Fitur DXY
* Rumus pada `01_KONFIGURASI_EKSPERIMEN_DAN_DAFTAR_97_FITUR.json` dan Tabel 3.1 Naskah Skripsi telah disinkronkan persis dengan persamaan matematika pada `ref25_ref26_engine.py`.
