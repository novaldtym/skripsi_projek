# 🏛️ KATALOG SILSILAH & REGISTRY RESMI SELURUH MODEL AI (M15 & M5)
**Skripsi Sarjana Informatika — Peneliti: Nouval Ditya Maheswara (NIM: 123230165)**  
*Dokumen ini mencatat seluruh model biner (`.pkl`), skrip pelatihan (`.py`), generasi arsitektur, nomor referensi urut, dan perbedaan spesifik.*

---

## 📌 Ringkasan Cepat: Jawaban Langsung Dua Model

### 1. Apakah Model 73F Sekarang Berbeda dengan 73F Waktu Dulu?
**SANGAT BERBEDA SECARA ARSITEKTUR MAUPUN TUJUAN FITURNYA.**
- **73F Dulu (Ref: `REF-MDL-04` — 22 Oktober 2026):**
  - **Nama:** *Skripsi Additive 73F (Volatility & Session Extension)*
  - **Skrip:** `scratch/test_pro_and_additive.py`
  - **8 Fitur Tambahannya:** Fitur volatilitas dan range harian (`Range_24H_Ratio`, `Dist_24H_High`, `Dist_24H_Low`, `Weekly_Range_Pos`, `Overextension_EMA9`, `Candle_Shock_Expansion`, `ATR_Compression_Ratio`, `Box_Range_20_Points`).
  - **Labeling:** Horizon 5 bar tanpa evaluasi sekuensial *path-dependent intra-bar*.
- **73F Sekarang (Ref: `REF-MDL-12` — 29 Oktober 2026):**
  - **Nama:** *PRO 73F Geometric Multi-Scale Master (Champion)*
  - **Skrip:** `pro_73_features.py` & `scratch/train_and_deploy_both_champion_models.py`
  - **File Biner:** `model_m15_pro_73_features.pkl` (dan `model_candidate_proven_65f.pkl`)
  - **8 Fitur Tambahannya:** Murni fitur **Geometri Struktur Miring & Pola Kanal (Slanted Channel & Wedge)**:
    1. `Slope_Upper_Channel` (Kemiringan regresi atap/resistensi miring)
    2. `Slope_Lower_Channel` (Kemiringan regresi lantai/support miring)
    3. `Dist_Slanted_Resistance` (Jarak harga ke atap miring)
    4. `Dist_Slanted_Support` (Jarak harga ke lantai miring)
    5. `Slanted_Channel_Pos` (Posisi harga relatif di dalam kanal miring 0.0 - 1.0)
    6. `Is_Ascending_Channel` (Pola kanal naik)
    7. `Is_Descending_Channel` (Pola kanal turun)
    8. `Is_Falling_Wedge` (Pola falling wedge pembalikan)
  - **Labeling:** **Strict Path-Dependent Scalping Horizon 8 Bar (2 Jam)** dengan sanksi ketat: jika kena SL -$6.20 sebelum TP +$8.50, wajib dihukum menjadi Kelas 0 (Noise/Standby).

---

### 2. Apakah Model 65F Sekarang Berbeda dengan 65F Dulu?
**ARSITEKTUR FITURNYA SAMA (65 FITUR KANONIKAL), TETAPI BOBOT KECERDASAN POHON KEPUTUSANNYA (DECISION TREES) BERBEDA TOTAL.**
- **65F Dulu (Ref: `REF-MDL-09` — Generasi Awal s/d 27 Oktober 2026):**
  - **Kelemahan Fatal:** Dilatih dengan horizon 16 bar (4 jam) atau triple-barrier tanpa *path-dependency intra-bar*. Model belajar bahwa lilin pucuk hijau besar adalah sinyal BUY yang "menang" karena 4 jam kemudian harga naik lagi, padahal di lilin ke-1 atau ke-2 harga sempat anjlok -$5.00 dulu dan menyambar Stop Loss riil (-$6.50). Akibatnya model lama sering mengejar pucuk (*FOMO chasing*).
- **65F Sekarang (Ref: `REF-MDL-11` — 29 Oktober 2026 12:15 WIB):**
  - **Skrip:** `canonical_65_pipeline.py` & `scratch/train_and_deploy_both_champion_models.py`
  - **File Biner:** `model_m15_zone_integrated_50.pkl` & `model_m15_canonical_65.pkl`
  - **Perbaikan Murni In-Model:** Menggunakan **Strict Path-Dependent Labeling** (Horizon 8 bar, SL -$6.20). Begitu harga memicu koreksi yang menyambar SL dalam 8 lilin, titik tersebut dilabeli Kelas 0 (Noise). Pohon keputusan LightGBM sekarang secara cerdas **MENOLAK BUY di lilin pucuk** dan **MENAHAN DIRI saat noise tinggi**, tanpa bantuan rule/filter manual dari luar.

---

## 📋 Tabel Katalog Silsilah Lengkap Model AI (Kronologis Urut)

| No. Ref | ID Model Resmi | Generasi | Timeframe & Fitur | File Biner Model (`.pkl`) | Skrip Pelatih / Sumber (`.py`) | Metode Labeling & Target | Status & Peruntukan |
| :---: | :--- | :---: | :---: | :--- | :--- | :--- | :--- |
| **REF-MDL-01** | `M5-SCALP-44F` | **GEN-1** | M5 (44 Fitur) | `model_lightgbm_xauusd_m5.pkl` (2.0 MB) | `train_and_save_final_50_features_model.py` | Binary Classification (0=Down, 1=Up) | **Diarsipkan** (Model M5 Non-Skripsi) |
| **REF-MDL-02** | `M15-BASE-50F` | **GEN-1** | M15 (50 Fitur) | `model_m15_pro_57_features.pkl` (2.0 MB) | `train_and_save_final_50_features_model.py` | Binary Classification | **Diarsipkan** (Baseline Awal M15) |
| **REF-MDL-03** | `M15-ICT-72F` | **GEN-2** | M15 (72 Fitur) | `model_m15_ict_enhanced.pkl` (2.0 MB) | `train_and_save_pro_77_features.py` | Binary Classification + ICT Smart Money | **Diarsipkan** (Eksperimen ICT Awal) |
| **REF-MDL-04** | `SKRIPSI-ADD-73F` | **GEN-2** | M15 (73 Fitur: 65F + 8 Volatilitas) | *(In-Memory Object / Scratch)* | `scratch/test_pro_and_additive.py` (22 Okt) | Triple-Barrier Standar Horizon 5 Bar | **Diarsipkan** (Prototipe 73F Pertama) |
| **REF-MDL-05** | `PRO-V6-77F` | **GEN-3** | M15 (65 Fitur) | `model_m15_pro_77_features.pkl` & `model_m15_pro_pattern_aware.pkl` (4.9 MB) | `train_and_save_pro_v54_master_77_features.py` | Triple-Barrier 3-Class (Noise, Buy, Sell) | **Diarsipkan** (Model PRO V6 27 Okt) |
| **REF-MDL-06** | `PRO-TB-77F` | **GEN-3** | M15 (77 Fitur) | `model_m15_pro_triple_barrier_77.pkl` (5.2 MB) | `retrain_and_deploy_both_triple_barrier_models.py` | Triple-Barrier Marcos Lopez de Prado | **Diarsipkan** (Eksperimen Barrier 77F) |
| **REF-MDL-07** | `PRO-CORE-89F` | **GEN-3** | M15 (89 Fitur) | `model_m15_pro_triple_barrier_89.pkl` & `model_m15_pro_headroom_aware_89.pkl` (5.3 MB) | `scratch/test_pro_89_core_pattern.py` | Triple-Barrier 3-Class Horizon 10 Bar | **Diarsipkan** (Pola Kompleks 89 Fitur) |
| **REF-MDL-08** | `PRO-ZERO-54F` | **GEN-3** | M15 (54 Fitur) | `model_m15_pro_causal_zero_leakage.pkl` (4.4 MB) | `causal_clean_features.py` | Causal Clean Zero-Leakage | **Diarsipkan** (Audit Bebas Kebocoran) |
| **REF-MDL-09** | `SKRIPSI-65F-LEGACY` | **GEN-3** | M15 (65 Fitur) | `model_lightgbm_xauusd.pkl` (Versi Awal) | `train_and_save_final_65_features_model.py` | Horizon 16 Bar (Non-Path Dependent) | **Diarsipkan** (Penyebab Loss Reli Pucuk) |
| **REF-MDL-10** | `CHAMPION-25K-65F` | **GEN-4** | M15 (65 Fitur) | `model_champion_regularized_25k.pkl` (1.0 MB) | `train_master_model_production.py` (28 Okt) | 25.000 Candle Regularized Training | **Diarsipkan** (Model Transisi Regularisasi) |
| **REF-MDL-11** | `SKRIPSI-65F-PATHDEP` | **GEN-5** | M15 (65 Fitur Kanonikal) | `model_m15_zone_integrated_50.pkl` & `model_m15_canonical_65.pkl` (3.7 MB) | `scratch/train_and_deploy_both_champion_models.py` (29 Okt 12:15 WIB) | **Strict Path-Dependent Horizon 8 Bar (SL -$6.20, TP +$8.50)** | **AKTIF LIVE SKRIPSI** (Port 48901, Magic 123242) |
| **REF-MDL-12** | `PRO-73F-GEOM-CHAMP` | **GEN-5** | M15 (73 Fitur: 65F + 8 Geometri Kanal Miring) | `model_m15_pro_73_features.pkl` & `model_candidate_proven_65f.pkl` (4.8 MB) | `scratch/train_and_deploy_both_champion_models.py` (29 Okt 12:15 WIB) | **Strict Path-Dependent Horizon 8 Bar + Geometri Multi-Scale** | **AKTIF LIVE PRO** (Port 48903, Magic 155701) |

---

## 🔍 Detail Spesifikasi Per Generasi (Genealogi)

### Generasi 1: Klasifikasi Biner Konvensional (September - Awal Oktober 2026)
- **Karakter:** Model memprediksi secara biner apakah harga 1 bar ke depan naik (1) atau turun (0).
- **Kelemahan:** Mengabaikan volatilitas, tidak ada kelas *Noise/Sideways*, serta tidak memperhitungkan jarak TP/SL riil.

### Generasi 2: Eksperimen Penambahan Fitur ICT & Volatilitas (Oktober 2026)
- **Karakter:** Peneliti mulai mengintegrasikan konsep Smart Money Concepts (SMC) dan volatilitas harian (`NEW_TRADER_8`).
- **Tonggak Sejarah:** Lahirnya model 73F pertama (`REF-MDL-04`), yang membuktikan bahwa penambahan fitur harus didukung oleh metode pelabelan target yang benar.

### Generasi 3: Triple-Barrier Method & Dual-Engine V6 (27 Oktober 2026)
- **Karakter:** Mengadopsi Triple-Barrier Method Marcos Lopez de Prado (3 kelas: Class 0=Noise, Class 1=Buy, Class 2=Sell).
- **Kelemahan yang Ditemukan:** Horizon evaluasi terlalu panjang (16 bar) dan tidak memeriksa urutan kejadian intra-bar. Harga yang naik setelah menyambar Stop Loss tetap dilabeli "Win".

### Generasi 4: Regularisasi & Dataset Panjang (28 Oktober 2026)
- **Karakter:** Pelatihan model dengan dataset 25.000 candle dan regularisasi ketat (`model_champion_regularized_25k.pkl`) untuk mencegah overfitting.

### Generasi 5: Strict Path-Dependent Scalping & Geometri Miring (29 Oktober 2026 - Generasi Terkini)
- **Karakter:** 
  1. **Strict Path-Dependent Target:** Horizon disinkronkan ke 8 lilin M15 (2 jam). Evaluasi sekuensial lilin-demi-lilin: jika harga menyentuh -$6.20 terlebih dahulu sebelum +$8.50, maka wajib diberi label **Class 0 (Noise/Standby)**.
  2. **Diferensiasi Sempurna:**
     - Akun Skripsi menjalankan **`REF-MDL-11` (65F Kanonikal)**.
     - Akun PRO menjalankan **`REF-MDL-12` (73F Geometric Master)**.
  3. **Keunggulan Riil:** 100% kecerdasan tertanam di dalam model (*in-model intelligence*), bebas dari filter eksternal manual, menolak membeli di pucuk ekspansi, dan disiplin menahan diri di pasar sideways.
