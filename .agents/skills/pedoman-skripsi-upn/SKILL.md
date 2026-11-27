---
name: pedoman-skripsi-upn
description: Panduan dan standar baku tata tulis serta struktur penulisan skripsi / tugas akhir Program Studi S1 Informatika, Jurusan Informatika, Fakultas Teknik Industri, UPN "Veteran" Yogyakarta. Berisi kaidah 7 sub-bab Bab I, rumusan masalah berbentuk kalimat pernyataan, isomorfisme tujuan, metodologi CRISP-DM, dan aturan tipografi baku.
---

# PANDUAN DAN STANDAR STRUKTUR PENULISAN SKRIPSI INFORMATIKA
## Program Studi S1 Informatika, Fakultas Teknik Industri, UPN "Veteran" Yogyakarta

Panduan ini disusun berdasarkan telaah empiris dan komparatif terhadap 14 naskah skripsi resmi mahasiswa Program Studi Informatika UPN "Veteran" Yogyakarta (misal: Panji Arif Jafarudin 123220091, Ikhsan Syahri Ramadhan 123220024, Agreswara Putri Wijaya 123220182, Anugraha Galih Saputra 123220119, Hafizh Mas, dll.).

---

## 1. STRUKTUR ANATOMI DOKUMEN TUGAS AKHIR

Naskah Skripsi S1 Informatika UPN "Veteran" Yogyakarta terbagi atas tiga bagian utama:

### A. Bagian Awal (Penomoran Romawi Kecil: i, ii, iii, dst.)
1. **Halaman Sampul Depan (Cover)**
2. **Halaman Judul**
3. **Halaman Pengesahan Dosen Pembimbing dan Dosen Penguji**
4. **Surat Pernyataan Keaslian dan Bebas Plagiarisme**
5. **Kata Pengantar**
6. **Abstrak (Bahasa Indonesia)** & **Abstract (Bahasa Inggris)**
7. **Daftar Isi**
8. **Daftar Tabel**
9. **Daftar Gambar**
10. **Daftar Lampiran** / **Daftar Simbol dan Singkatan**

### B. Bagian Utama (Penomoran Angka Arab: 1, 2, 3, dst.)
* **BAB I: PENDAHULUAN** (Wajib memuat 7 sub-bab standar 1.1 s.d. 1.7)
* **BAB II: TINJAUAN PUSTAKA DAN LANDASAN TEORI**
* **BAB III: METODE PENELITIAN** (Standar alur kerja CRISP-DM atau Software Engineering)
* **BAB IV: HASIL PENGUJIAN DAN PEMBAHASAN**
* **BAB V: KESIMPULAN DAN SARAN**

### C. Bagian Akhir
1. **Daftar Pustaka** (Standar APA / Harvard / IEEE, terurut alfabetis atau urutan sitasi konsisten)
2. **Lampiran** (Kode sumber penting, konfigurasi hiperparameter, pembuktian matematis, ledger transaksi / log pengujian)

---

## 2. ATURAN BAKU BAB I PENDAHULUAN (7 SUB-BAB MUTLAK)

Di Program Studi Informatika UPN "Veteran" Yogyakarta, Bab I wajib memiliki **7 sub-bab baku**:

```mermaid
flowchart TD
    B1["BAB I PENDAHULUAN"] --> S1["1.1 Latar Belakang Masalah"]
    B1 --> S2["1.2 Rumusan Masalah"]
    B1 --> S3["1.3 Batasan Masalah"]
    B1 --> S4["1.4 Tujuan Penelitian"]
    B1 --> S5["1.5 Manfaat Penelitian"]
    B1 --> S6["1.6 Tahapan Penelitian"]
    B1 --> S7["1.7 Sistematika Penulisan"]
```

### 1.1 Latar Belakang Masalah
Disusun menggunakan teknik **Piramida Terbalik (*Inverted Pyramid*)**:
1. **Fenomena Global / Domain Masalah**: Uraikan konteks luas permasalahan yang dihadapi (misalnya dinamika pasar keuangan global XAUUSD, volatilitas tinggi, sifat non-linear dan derau tinggi).
2. **Kelemahan Pendekatan Konvensional / Literatur Terdahulu**: Paparkan kelemahan metode yang ada (regresi nominal, ketiadaan filter derau, pelanggaran invariansi skala, lookahead bias).
3. **Kesenjangan Riset (*Research Gap*)**: Jabarkan celah spesifik yang belum terjawab pada penelitian-penelitian sebelumnya.
4. **Solusi Usulan**: Kenalkan metode usulan (misal: LightGBM dengan 97 fitur multi-domain kausal, selective decision thresholding, dan purging temporal).
5. **Tabel Matriks Penelitian Terdahulu**: Sajikan komparasi artikel/skripsi rujukan terkemuka beserta kebaruan (*novelty*) penelitian ini.

### 1.2 Rumusan Masalah (Format Baku: Pernyataan Masalah)
> [!IMPORTANT]
> **Kaidah Khusus UPN Informatika**: Rumusan masalah diformulasikan sebagai **PERNYATAAN MASALAH (*Problem Statements*)**, bukan kalimat tanya bertanda tanya (`?`). Rumusan masalah harus secara presisi mengidentifikasi tantangan komputasional dan kesenjangan ilmiah yang diselesaikan.

*Contoh Format Pernyataan:*
1. Tingginya volatilitas dan derau (*noise*) pada pergerakan harga intraday memerlukan rekayasa fitur multi-domain (teknikal M15/H1/H4, intermarket DXY, dan kalender makro) yang disinkronkan secara kausal tanpa kebocoran data (*lookahead bias*).
2. Perilaku pasar sideways menyebabkan klasifikasi deterministik rentan memicu *false positive*, sehingga diperlukan model klasifikasi probabilistik terkalibrasi berbasis LightGBM dengan bobot kelas seimbang dan optimasi hyperparameter defensif.
3. Ketiadaan penyaringan ketidakpastian memicu transaksi berlebih (*overtrading*), sehingga diperlukan mekanisme gerbang seleksi (*Selective Decision Thresholding*) berbasis margin keyakinan dan Gini Coefficient.
4. Kebutuhan eksekusi terotomasi yang konsisten menuntut arsitektur bot eksekusi MetaTrader 5 API dengan perlindungan sinkronisasi ganda (*dual synchronization guard*), Dynamic ATR, dan aturan *time-cut* berbasis hitungan candle tertutup.
5. Pembuktian keandalan empiris menuntut evaluasi komparatif terhadap model benchmark serta analisis ablasi Leave-One-Domain-Out (LODO).

### 1.3 Batasan Masalah
Membatasi ruang lingkup penelitian agar fokus pada ranah keilmuan Teknik Informatika dan tidak meluas ke spekulasi finansial murni:
* Objek data dan timeframe spesifik (misal XAUUSD M15, 50.000 candle).
* Taksonomi fitur terstandarisasi (misal Master 97 Fitur Kanonikal Multidomain).
* Horizon target prediksi (misal 5 candle / 75 menit).
* Arsitektur model yang diuji (LightGBM, XGBoost, Random Forest, Dummy).
* Lingkungan komputasi (Python 3.13/3.14, pustaka machine learning, MetaTrader 5 API).

### 1.4 Tujuan Penelitian (Isomorfisme 1-ke-1)
Tujuan penelitian harus **isomorfis (berkorespondensi satu-satu secara simetris)** dengan butir-butir pada Rumusan Masalah menggunakan kata kerja operasional terukur (Merancang, Mengembangkan, Mengimplementasikan, Menganalisis, Menguji).

### 1.5 Manfaat Penelitian
Terbagi tegas ke dalam dua dimensi:
1. **Manfaat Teoretis**: Kontribusi bagi pengembangan ilmu kecerdasan buatan, data science, dan rekayasa perangkat lunak finansial di lingkungan akademik.
2. **Manfaat Praktis**: Manfaat terapan bagi praktisi sistem kuantitatif, analis data, dan pengembang sistem pendukung keputusan.

### 1.6 Tahapan Penelitian
Menjabarkan alur metodologis penelitian secara runtut mengadaptasi kerangka kerja **CRISP-DM**:
1. *Fase Pemahaman Masalah (Business & Research Understanding)*
2. *Fase Pemahaman Data (Data Understanding)*
3. *Fase Penyiapan Data (Data Preparation & Feature Engineering)*
4. *Fase Pemodelan (Modeling & Hyperparameter Tuning)*
5. *Fase Evaluasi (Evaluation & Model Validation)*
6. *Fase Penerapan & Pengujian (Deployment & Forward Testing)*

### 1.7 Sistematika Penulisan
Penjelasan naratif ringkas mengenai isi dan fokus bahasan untuk masing-masing Bab I hingga Bab V.

---

## 3. PEDOMAN BAB II s.d. BAB V

### BAB II: Tinjauan Pustaka dan Landasan Teori
* **2.1 Kajian Teori Dasar**: Konsep deret waktu finansial, mikrostruktur pasar, indikator teknikal, transmisi intermarket, dan kalender ekonomi.
* **2.2 Algoritma Pembelajaran Mesin**: Arsitektur LightGBM (*leaf-wise tree growth*, GOSS, EFB), perbandingan matematis dengan XGBoost dan Random Forest.
* **2.3 Integritas Temporal**: Mitigasi kebocoran informasi (*data leakage*), purging boundary, dan kalibrasi probabilitas.
* **2.4 Penelitian Terdahulu**: Matriks komparasi minimal 10–14 artikel jurnal terakreditasi / naskah skripsi bereputasi, diakhiri dengan sintesis kebaruan (*novelty*).

### BAB III: Metode Penelitian
* Kerangka kerja penelitian terstruktur.
* Desain data: sumber data, pemisahan dataset kronologis (*Train/Val/Test*), boundary purging buffer.
* Rekayasa Fitur: formalisasi matematis setiap fitur masukan (bebas lookahead bias).
* Formulasi Target Prediksi: penetapan horizon diskrit dan ambang batas kelas.
* Konfigurasi Model: rancangan hyperparameter, bobot kelas, dan prosedur penyetelan.
* Metrik Evaluasi: akurasi arah, ROC-AUC, Log Loss, Brier Score, Macro F1-Score, Profit Factor, Max Drawdown.
* Arsitektur Sistem Eksekusi & Antarmuka: rancangan koneksi API, sinkronisasi candle, dan manajemen risiko dinamis.

### BAB IV: Hasil Pengujian dan Pembahasan
* Statistik deskriptif data eksperimen (Tabel 4.1).
* Hasil komparasi performa model usulan vs model benchmark (Tabel 4.2).
* Analisis gerbang ambang keputusan selektif (*Selective Decision Thresholding*) (Tabel 4.3).
* Analisis Normalized Relative Feature Gain (Tabel 4.4).
* Analisis ablasi Leave-One-Domain-Out (LODO) (Tabel 4.5).
* Pembahasan komprehensif mengaitkan temuan empiris dengan teori dan rumusan masalah.

### BAB V: Kesimpulan dan Saran
* **5.1 Kesimpulan**: Pernyataan tegas dan padat yang menjawab seluruh poin rumusan masalah secara tuntas berdasarkan data empiris Bab IV.
* **5.2 Saran**: Rekomendasi terarah bagi pengembangan sistem komputasi di masa mendatang.

---

## 4. ATURAN TATA TULIS & FORMAT TIPOGRAFI UPNVY

| Parameter | Ketentuan Baku |
|---|---|
| **Jenis Huruf** | Times New Roman, ukuran 12 pt (Teks Utama). Judul Bab 14 pt Tebal Kapital. |
| **Spasi Teks** | 1,5 spasi (*line spacing 1.5 lines*), teks rata kiri-kanan (*justify*). |
| **Margin Kertas** | Format 4-4-3-3: Kiri 4 cm, Atas 4 cm, Kanan 3 cm, Bawah 3 cm. Kertas A4 (80 gram). |
| **Indentasi** | Paragraf baru menjorok ke dalam 1 tab (1,0 cm atau 1,27 cm). Paragraf awal setelah judul sub-bab dapat tanpa indentasi. |
| **Penomoran Halaman** | Angka Arab di pojok kanan atas, kecuali halaman awal bab baru di tengah bawah. |
| **Format Tabel** | Format tabel terbuka ilmiah (*open table*): garis horizontal hanya pada header dan penutup tabel, tanpa garis vertikal. Judul tabel di atas tabel. |
| **Format Gambar** | Judul gambar di bawah gambar, posisi di tengah (*center*). |
| **Format Persamaan** | Ditulis rapi menggunakan rumus KaTeX / Equation Editor, dengan nomor persamaan di sisi kanan `(2.1)`, `(3.1)`. |
| **Gaya Sitasi** | Menggunakan format APA atau IEEE secara konsisten di seluruh naskah. |

---

## 5. DEMARKASI TAHAPAN: SEMINAR PROPOSAL VS SIDANG SKRIPSI

* **Seminar Proposal (Sempro)**:
  - Ruang lingkup formal: **BAB I, BAB II, dan BAB III**.
  - Fokus uji kelayakan: Kejelasan rumusan masalah sebagai kalimat pernyataan, landasan teori yang kokoh, matriks *state-of-the-art*, integritas kausalitas metodologi (bebas kebocoran masa depan), serta rancangan eksperimen dan arsitektur sistem.
* **Sidang Skripsi / Pendadaran (Ujian Akhir)**:
  - Ruang lingkup formal: **BAB I hingga BAB V** secara terpadu.
  - Fokus uji: Validitas hasil pengujian empiris Bab IV, interpretasi mendalam atas temuan data, kesesuaian kesimpulan Bab V, serta demonstrasi aplikasi/bot inferensi operasional.
