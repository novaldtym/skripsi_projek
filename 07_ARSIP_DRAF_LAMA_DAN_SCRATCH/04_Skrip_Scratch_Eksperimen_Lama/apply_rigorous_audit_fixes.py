# -*- coding: utf-8 -*-
"""
Script Pemutakhiran Komprehensif Naskah Skripsi DRAF NASKAH SKRIPSI LENGKAP 2.docx
Berdasarkan Hasil Audit Independen (AUDIT_PENULISAN_DAN_SUBSTANSI_DRAF_SKRIPSI.docx).

Mengunci seluruh data numerik, formula matematis, taksonomi 97 fitur, 
protokol purged CV 96-bar, multiclass softmax, dan hiperparameter resmi REF-27.
"""
import os, sys, shutil
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

doc_path = r"d:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF NASKAH SKRIPSI LENGKAP 2.docx"
doc = docx.Document(doc_path)
print(f"Loaded document: {doc_path} ({len(doc.paragraphs)} paragraphs, {len(doc.tables)} tables)")

# ==============================================================================
# 1. PENETAPAN PAGE BREAK PADA SETIAP AWAL BAGIAN UTAMA
# ==============================================================================
page_break_keywords = [
    "ABSTRAK", "ABSTRACT", "DAFTAR ISI", "DAFTAR TABEL", "DAFTAR GAMBAR",
    "BAB I\nPENDAHULUAN", "BAB II\nTINJAUAN PUSTAKA DAN LANDASAN TEORI",
    "BAB III\nMETODE PENELITIAN", "BAB IV\nHASIL PENGUJIAN DAN PEMBAHASAN",
    "BAB V\nPENUTUP", "DAFTAR PUSTAKA"
]

for p in doc.paragraphs:
    txt = p.text.strip()
    for kw in page_break_keywords:
        if txt == kw or (kw.startswith("BAB ") and txt.startswith(kw[:5]) and "PENDAHULUAN" in txt and "BAB I" in kw):
            p.paragraph_format.page_break_before = True
            break
        elif kw == "ABSTRAK" and txt == "ABSTRAK":
            p.paragraph_format.page_break_before = True
            break
        elif kw == "ABSTRACT" and txt == "ABSTRACT":
            p.paragraph_format.page_break_before = True
            break
        elif kw == "DAFTAR TABEL" and txt == "DAFTAR TABEL":
            p.paragraph_format.page_break_before = True
            break
        elif kw == "DAFTAR GAMBAR" and txt == "DAFTAR GAMBAR":
            p.paragraph_format.page_break_before = True
            break
        elif kw.startswith("BAB II") and txt.startswith("BAB II"):
            p.paragraph_format.page_break_before = True
            break
        elif kw.startswith("BAB III") and txt.startswith("BAB III"):
            p.paragraph_format.page_break_before = True
            break
        elif kw.startswith("BAB IV") and txt.startswith("BAB IV"):
            p.paragraph_format.page_break_before = True
            break
        elif kw.startswith("BAB V") and txt.startswith("BAB V"):
            p.paragraph_format.page_break_before = True
            break
        elif kw == "DAFTAR PUSTAKA" and txt == "DAFTAR PUSTAKA":
            p.paragraph_format.page_break_before = True
            break

# ==============================================================================
# 2. PENGGANTIAN TEKS GLOBAL UNTUK KONSISTENSI DATA NUMERIK & ISTILAH
# ==============================================================================
global_text_replacements = [
    ("56.087 bar", "56.205 bar"),
    ("56.087", "56.205"),
    ("51.108 bar", "51.061 bar"),
    ("51.108", "51.061"),
    ("multidomain multidomain", "multidomain"),
    ("(70:15:15)", "(51.061 bar data latih, 96 bar purging, 5.000 bar data uji OOS, dan 48 bar forward buffer)"),
    ("rasio kronologis 70:15:15", "partisi kronologis kausal (51.061 bar latih, 96 bar purging, 5.000 bar uji OOS, dan 48 bar buffer)"),
    ("terobosan mutlak", "pendekatan usulan"),
    ("terbukti bebas celah", "terverifikasi kausal tanpa kebocoran data"),
    ("sukses luar biasa", "menghasilkan peningkatan performa"),
    ("pijakan kokoh", "landasan empiris"),
    ("keunggulan mutlak", "keunggulan performa"),
    ("sangat fatal", "dapat membiaskan evaluasi"),
]

for p in doc.paragraphs:
    for old_s, new_s in global_text_replacements:
        if old_s in p.text:
            p.text = p.text.replace(old_s, new_s)

# ==============================================================================
# 3. KOREKSI KHUSUS PARAGRAF BAB I (PENDAHULUAN)
# ==============================================================================
for p in doc.paragraphs:
    # Koreksi P270 (Fase Pemahaman Data)
    if "sebanyak 50.000 candle bar" in p.text and "Data Understanding" in p.text:
        p.text = p.text.replace("sebanyak 50.000 candle bar", "sebanyak 56.205 bar lilin M15 (periode 1 Juli 2024 hingga 13 November 2026)")
    # Koreksi P271 (Fase Penyiapan Data)
    if "Data Preparation" in p.text and "70:15:15" in p.text:
        p.text = (
            "3. Fase Penyiapan Data (Data Preparation): Melakukan pra-pengolahan data, penyelarasan waktu intermarket "
            "berbasis backward merge_asof tanpa lookahead bias, rekayasa 97 fitur multidomain stasioner berbasis closed candle t-1 "
            "dan delayed confirmation t-2, pelabelan target Triple Barrier H=48, partisi dataset kronologis (51.061 bar data latih, "
            "jeda purging buffer 96 bar, 5.000 bar data uji OOS, dan 48 bar forward buffer), serta pengujian redundansi fitur."
        )

# ==============================================================================
# 4. KOREKSI KHUSUS BAB II (TINJAUAN PUSTAKA)
# ==============================================================================
for idx, p in enumerate(doc.paragraphs):
    txt = p.text.strip()
    
    # Koreksi Persamaan 2.5 (Purging Set)
    if "Purge_Set = {" in txt and "(2.5)" in txt:
        p.text = "\tPurge_Set = { i  |  tsplit - H_barrier ≤ i ≤ tsplit + H_embargo }\t(2.5)"
    
    # Keterangan Persamaan 2.5
    if "• t_split : indeks titik pemisahan" in txt and "H : lebar horizon" in txt:
        p.text = (
            "di mana:\n"
            "  • t_split : indeks titik pemisahan kronologis antarsplit data\n"
            "  • H_barrier : lebar horizon batas pelabelan ke depan (H = 48 bar M15 / 12 jam)\n"
            "  • H_embargo : lebar masa karantina autokorelasi serial (48 bar M15), sehingga total buffer perbatasan adalah 48 + 48 = 96 bar lilin M15 (24 jam bursa)."
        )

    # Koreksi Persamaan Triple Barrier First-Touch (Persamaan 2.6 - 2.8)
    if "τ_TP = inf {" in txt and "P_{t+Δt} ≥ P_t + TP_t" in txt:
        p.text = (
            "Untuk skenario simulasi arah kenaikan (BUY):\n"
            "\tτ_TP_Buy = inf { Δt ∈ (0, H] | High_{t+Δt} ≥ Close_t + TP_Buy_t }\n"
            "\tτ_SL_Buy = inf { Δt ∈ (0, H] | Low_{t+Δt} ≤ Close_t - SL_Buy_t }\n\n"
            "Untuk skenario simulasi arah penurunan (SELL):\n"
            "\tτ_TP_Sell = inf { Δt ∈ (0, H] | Low_{t+Δt} ≤ Close_t - TP_Sell_t }\n"
            "\tτ_SL_Sell = inf { Δt ∈ (0, H] | High_{t+Δt} ≥ Close_t + SL_Sell_t }"
        )
    
    # Koreksi Gradien & Hessian Multiclass Softmax (P373, P374, P375)
    if "estimasi probabilitas sigmoid model pada sampel ke-i, y_i : label aktual {0, 1}" in txt:
        p.text = (
            "di mana:\n"
            "  • p_{i,k} : estimasi probabilitas posterior Softmax model untuk kelas k pada sampel ke-i\n"
            "  • y_{i,k} : label ground truth one-hot encoding ({0, 1}) untuk kelas k pada sampel ke-i"
        )
    
    # Koreksi Hyperparameter Tuned di Bab II (P383)
    if "num_leaves = 24" in txt and "max_depth = 5" in txt:
        p.text = (
            "Penelitian ini membandingkan kinerja model LightGBM dalam dua konfigurasi sistematis: "
            "(1) LightGBM Baseline, yakni model yang dilatih menggunakan konfigurasi hyperparameter bawaan tanpa modifikasi kedalaman maupun regularisasi; serta "
            "(2) LightGBM Tuned (REF-27), yakni model yang dikonfigurasi melalui penyetelan defensif ketat pada data validasi dengan membatasi jumlah daun "
            "(num_leaves = 16), kedalaman pohon (max_depth = 4), laju pembelajaran konservatif (learning_rate = 0.025), jumlah estimator optimal "
            "(n_estimators = 220), ukuran sampel minimum per daun (min_child_samples = 70), subsample baris 0.80, colsample fitur 0.60, serta penalti "
            "regularisasi L1 dan L2 yang kuat (reg_alpha = 2.0, reg_lambda = 6.0, min_split_gain = 0.02). Pembatasan arsitektur ini memaksa pohon keputusan "
            "untuk mempelajari pola kausal global dan menolak memorisasi fluktuasi derau lokal."
        )

    # Koreksi Subbab 2.9 (Selective Prediction with Reject Option: Ganti Sigmoid dengan Softmax)
    if "Skor logit mentah dari ansambel LightGBM F(x) ditransformasikan menjadi probabilitas posterior kontinu melalui fungsi Sigmoid:" in txt:
        p.text = (
            "Skor logit mentah dari ansambel LightGBM untuk ketiga kelas (z_0 untuk Noise, z_1 untuk Buy, dan z_2 untuk Sell) "
            "ditransformasikan menjadi distribusi probabilitas posterior terkalibrasi melalui fungsi aktivasi Softmax multikelas:"
        )

    if "P( Y = 1 | x ) = σ( F(x) )" in txt:
        p.text = (
            "\tP( Y = k | x ) = e^(z_k(x)) / [ ∑_{j=0}^{2} e^(z_j(x)) ],   k ∈ {0, 1, 2}\t(2.14)"
        )

    if "c_hat(x) = { 1, jika P(Y=1|x) ≥ τ" in txt:
        p.text = (
            "\tc_hat(x) = \n"
            "\t  BUY,      jika P(Y=1|x) - P(Y=2|x) ≥ τ_margin  dan  GK_Vol_Ratio ≥ τ_GK\n"
            "\t  SELL,     jika P(Y=2|x) - P(Y=1|x) ≥ τ_margin  dan  GK_Vol_Ratio ≥ τ_GK\n"
            "\t  STANDBY,  selain kondisi di atas (opsi tolak / reject option)\t(2.15)"
        )

    # Koreksi Subbab 2.13 (Penambahan 2.13.1 sebelum Tabel 2.1)
    if txt == "2.13 Penelitian Terdahulu dan Posisi Penelitian":
        p.text = "2.13 Penelitian Terdahulu dan Pemetaan Posisi Penelitian"
    if "Tinjauan kritis terhadap literatur ilmiah bereputasi internasional dalam domain peramalan" in txt and not txt.startswith("2.13.1"):
        p.text = "2.13.1 Telaah Kritis Literatur Penelitian Terdahulu\n" + p.text

# ==============================================================================
# 5. KOREKSI KHUSUS BAB III (METODE PENELITIAN)
# ==============================================================================
for p in doc.paragraphs:
    txt = p.text.strip()
    
    # Koreksi P432 (Pengumpulan Data)
    if "Data Understanding & Collection" in txt and "50.000 candle bar" in txt:
        p.text = p.text.replace("50.000 candle bar berurutan waktu", "56.205 candle bar M15 berurutan waktu (1 Juli 2024 hingga 13 November 2026)")
    
    # Koreksi P433 (Pra-pengolahan Data)
    if "Data Preparation & Feature Engineering" in txt and "70:15:15" in txt:
        p.text = (
            "3. Fase Pra-pengolahan Data & Rekayasa Fitur (Data Preparation & Feature Engineering): Membersihkan data anomali, "
            "melakukan penyelarasan waktu intermarket berbasis backward merge_asof tanpa lookahead bias, merekayasa 97 fitur multidomain "
            "stasioner berbasis closed candle t-1 dan delayed confirmation t-2, menyusun variabel target klasifikasi tiga kelas Triple Barrier "
            "(Noise, Buy, Sell) H=48, membagi dataset secara kronologis (51.061 bar data latih, jeda purging buffer 96 bar, 5.000 bar data uji OOS, "
            "dan 48 bar forward buffer), serta menerapkan pemotongan batas partisi (boundary purging) sebesar 96 candle bar antarsplit."
        )

    # Koreksi P442 (Data M15)
    if txt.startswith("1. XAUUSD Timeframe M15 (Primary Timeframe): Sebanyak 50.000 candle bar"):
        p.text = (
            "1. XAUUSD Timeframe M15 (Primary Timeframe): Sebanyak 56.205 candle bar M15 (1 Juli 2024 hingga 13 November 2026). "
            "Setiap candle memuat atribut Open, High, Low, Close, Tick Volume, Spread, dan Timestamp Unix."
        )

    # Koreksi P455 - P458 (Skema Pembagian Data)
    if "Sebanyak 34.785 candle bar M15 awal yang dialokasikan" in txt or ("Data Latih (Training Set ~70%)" in txt and "34.785" in txt):
        p.text = (
            "Pembagian dataset dilakukan secara kronologis sekuensial tanpa pengacakan (shuffling) guna mempertahankan integritas deret waktu:\n"
            "1. Data Latih (Training Set): Sebanyak 51.061 candle bar M15 (periode 1 Juli 2024 pukul 00:00 hingga 27 Agustus 2026 pukul 20:15 WIB) "
            "yang dialokasikan untuk proses pembelajaran model dan penyetelan hiperparameter melalui skema 5-Fold Purged & Embargoed Cross-Validation.\n"
            "2. Jeda Karantina (Boundary Purging & Embargo Buffer): Sebanyak 96 candle bar M15 (periode 27 Agustus 2026 pukul 20:30 hingga 30 Agustus 2026 pukul 22:15 WIB) "
            "yang dibuang secara fisik guna mencegah kebocoran label horizon maju (48 bar) dan autokorelasi serial (48 bar).\n"
            "3. Data Uji Out-of-Sample (OOS Test Set): Sebanyak tepat 5.000 candle bar M15 (periode 30 Agustus 2026 pukul 22:30 hingga 13 November 2026 pukul 09:45 WIB) "
            "yang sepenuhnya diisolasi dan belum pernah dilihat oleh model selama proses pelatihan.\n"
            "4. Forward Horizon Buffer: Sebanyak 48 candle bar M15 (13 November 2026 pukul 10:00 hingga 21:45 WIB) yang dialokasikan semata-mata untuk melengkapi "
            "evaluasi batas first-touch Triple Barrier bagi bar-bar terakhir pada data uji OOS."
        )

    # Koreksi P461 (Rumus Purge 3.1)
    if "Indeks_Purge = {" in txt and "(3.1)" in txt:
        p.text = "\tIndeks_Purge = { t  |  tsplit - 48 ≤ t ≤ tsplit + 48 }\t(3.1)"
    if "• t_split : stempel waktu batas partisi" in txt:
        p.text = (
            "di mana:\n"
            "  • t_split : stempel waktu batas partisi pemisahan data kronologis\n"
            "  • Rentang [tsplit - 48, tsplit + 48] mencakup total 96 candle bar M15 (24 jam perdagangan penuh) yang menjamin isolasi mutlak antara himpunan latih dan uji."
        )

    # Koreksi Taksonomi 4 Domain di Bab III
    if "Tabel 3.1 Taksonomi Lengkap Master 97 Fitur" in txt:
        p.text = (
            "Tabel 3.1 Taksonomi Lengkap Master 97 Fitur Multidomain Kausal (NewDXY-97F Protocol)\n"
            "Fitur dikelompokkan ke dalam 4 domain representatif: (1) Intermarket DXY Upgraded (12 Fitur), "
            "(2) Multi-Timeframe XAUUSD H1 & H4 Kausal (13 Fitur), (3) Dinamika Makroekonomi & Sesi Bursa (11 Fitur), "
            "dan (4) Mikrostruktur Internal SMC, Geometri Lilin, & Ekonometrika Derau (61 Fitur). Total = 97 Fitur Stasioner."
        )

    # Koreksi Rumus Barrier Dinamis R:R 1:2.0
    if "Metode pelabelan Path-Dependent Scale-Invariant Triple-Barrier menetapkan batas dinamis" in txt:
        p.text = (
            "Metode pelabelan Path-Dependent Scale-Invariant Triple-Barrier menetapkan batas dinamis adaptif terhadap volatilitas lokal:\n"
            "\tZoneSL = min( 1.50 × ATR_14, max( 0.75 × ATR_14, $2.50 ) )\n"
            "\tStopLoss (SL) = ZoneSL\n"
            "\tTakeProfit (TP) = max( 2.0 × ZoneSL, 1.0 × ATR_14 )\n"
            "Formulasi ini menjamin rasio Risk-to-Reward (R:R) 1:2,0 yang invarian terhadap skala harga absolut emas."
        )

    # Koreksi Benchmark Models di Bab III (P521, P522)
    if "XGBoost Classifier: Dikonfigurasi dengan n_estimators = 300" in txt:
        p.text = (
            "1. XGBoost Classifier: Dikonfigurasi dengan objective multi:softprob (3-kelas), n_estimators = 180, "
            "max_depth = 4, learning_rate = 0.03, subsample = 0.80, colsample_bytree = 0.60, reg_alpha = 2.0, "
            "reg_lambda = 6.0, tree_method = 'hist', random_state = 42."
        )
    if "Random Forest Classifier: Dikonfigurasi dengan n_estimators = 300" in txt:
        p.text = (
            "2. Random Forest Classifier: Dikonfigurasi dengan n_estimators = 120, max_depth = 8, "
            "min_samples_leaf = 40, max_features = 'sqrt', bootstrap = True, random_state = 42."
        )

    # Koreksi Subbab 3.8 Simulasi Inferensi Manual (Ganti M=300 & Sigmoid dengan M=220 & Softmax)
    if "M = 300 pada LightGBM Tuned" in txt:
        p.text = (
            "Keterangan:\n"
            "• z_k(x): skor mentah (raw margin logit) untuk kelas k ∈ {0: Noise, 1: Buy, 2: Sell} setelah seluruh 220 pohon boosting diproses\n"
            "• z_0,k: bias awal model (prior log-odds kelas k)\n"
            "• η: laju pembelajaran (learning rate = 0.025)\n"
            "• M: total jumlah pohon keputusan dalam model ansambel (M = 220 pada LightGBM Tuned)\n"
            "• f_{m,k}(x): nilai daun keluaran pohon keputusan ke-m untuk kelas k"
        )
    
    if txt == "3.8.4 Transformasi Fungsi Aktivasi Sigmoid":
        p.text = "3.8.4 Transformasi Fungsi Aktivasi Softmax Multikelas (3-Kelas)"
    
    if "Skor logit F_total(x) = +0.5250 dikonversikan menjadi estimasi probabilitas posterior" in txt:
        p.text = (
            "Setelah menelusuri seluruh 220 pohon keputusan boosting, diperoleh akumulasi skor logit mentah untuk ketiga kelas sebagai berikut:\n"
            "\tz_0 (Noise) = +0.1500\n"
            "\tz_1 (Buy)   = +0.6500\n"
            "\tz_2 (Sell)  = -0.4000\n\n"
            "Skor logit mentah ini ditransformasikan ke dalam distribusi probabilitas posterior terkalibrasi melalui fungsi Softmax:\n"
            "\tP( Y = k | x ) = e^(z_k) / [ e^(z_0) + e^(z_1) + e^(z_2) ]\n\n"
            "Perhitungan nilai eksponensial:\n"
            "\te^(z_0) = e^(0.1500) = 1.1618\n"
            "\te^(z_1) = e^(0.6500) = 1.9155\n"
            "\te^(z_2) = e^(-0.4000) = 0.6703\n"
            "\tJumlah Normalisasi = 1.1618 + 1.9155 + 0.6703 = 3.7476\n\n"
            "Maka diperoleh distribusi probabilitas posterior estimasi model:\n"
            "\tP( Noise ) = 1.1618 / 3.7476 = 0.3100 (31,00%)\n"
            "\tP( Buy )   = 1.9155 / 3.7476 = 0.5111 (51,11%)\n"
            "\tP( Sell )  = 0.6703 / 3.7476 = 0.1789 (17,89%)\n"
            "Total probabilitas posterior: 31,00% + 51,11% + 17,89% = 100,00%."
        )
    
    if "P( Y = 1 | x ) = 1 / [ 1 + e^(-0.5250) ]" in txt:
        p.text = "" # Dikosongkan karena sudah terintegrasi rapi di atas
    if "Probabilitas komplementer untuk arah sebaliknya (Arah Turun / Bearish)" in txt:
        p.text = "" # Dikosongkan

    if "3.8.5 Evaluasi Aturan Prediksi Selektif dengan Reject Option" in txt:
        p.text = (
            "3.8.5 Evaluasi Aturan Prediksi Selektif dengan Reject Option\n"
            "Mekanisme Selective Prediction with Reject Option (Teori Chow 1970) mengevaluasi selisih probabilitas terarah "
            "dan ambang batas volatilitas Garman-Klass:\n"
            "1. Pengujian Margin Keyakinan: |P(Buy) - P(Sell)| = |0.5111 - 0.1789| = 0.3322. "
            "Karena 0.3322 ≥ 0.08 (ambang batas margin), sinyal dinyatakan valid dan bukan derau acak.\n"
            "2. Pengujian Filter Volatilitas: Nilai GK_Vol_Ratio observasi saat ini sebesar 1.12. "
            "Karena 1.12 ≥ 0.85 (ambang batas volatilitas), pasar memiliki likuiditas sehat.\n"
            "Keputusan Akhir: Model merekomendasikan sinyal eksekusi BUY dengan keyakinan tinggi."
        )

# ==============================================================================
# 6. PEMUTAKHIRAN TABEL 3.4 & TABEL 3.5 (HIPERPARAMETER MULTIKELAS RESMI)
# ==============================================================================
print("Updating Table 4 (Table 3.4) & Table 5 (Table 3.5)...")
# Table 4: LightGBM Baseline (Tabel 3.4)
t4 = doc.tables[4]
t4_data = [
    ["Nama Hyperparameter", "Nilai Konfigurasi Baseline", "Justifikasi Komputasional"],
    ["objective", "multiclass (num_class = 3)", "Klasifikasi probabilistik 3-kelas: Noise (0), Buy (1), Sell (2)"],
    ["boosting_type", "gbdt", "Gradient Boosting Decision Tree standar"],
    ["n_estimators", "100", "Jumlah pohon boosting default bawaan"],
    ["learning_rate", "0.10", "Laju pembelajaran default standar"],
    ["num_leaves", "31", "Batas daun default (2^5 - 1) tanpa regularisasi"],
    ["max_depth", "-1 (unlimited)", "Kedalaman pohon tanpa batasan hierarki"],
    ["min_child_samples", "20", "Batas minimum sampel per daun default"],
    ["subsample (bagging_fraction)", "1.00", "Menggunakan 100% sampel baris tanpa bagging"],
    ["colsample_bytree (feature_fraction)", "1.00", "Menggunakan 100% fitur tanpa feature bagging"],
    ["reg_alpha (L1) / reg_lambda (L2)", "0.0 / 0.0", "Tanpa penalti regularisasi daun"]
]
for r_idx, row in enumerate(t4.rows):
    if r_idx < len(t4_data):
        for c_idx, cell in enumerate(row.cells):
            cell.text = t4_data[r_idx][c_idx]

# Table 5: LightGBM Tuned REF-27 (Tabel 3.5)
t5 = doc.tables[5]
t5_data = [
    ["Nama Hyperparameter", "Nilai Konfigurasi Tuned (REF-27)", "Justifikasi Defensif Anti-Overfitting"],
    ["objective", "multiclass (num_class = 3)", "Klasifikasi probabilistik 3-kelas dengan fungsi rugi multiclass log-loss"],
    ["boosting_type", "gbdt", "Algoritma penambahan pohon berbasis gradien dan hessian"],
    ["n_estimators", "220", "Titik konvergensi optimal hasil early stopping pada 5-Fold Purged CV"],
    ["learning_rate", "0.025", "Laju pembelajaran konservatif untuk mencegah overshooting gradien"],
    ["num_leaves", "16", "Dibatasi ketat di bawah 2^4 guna meredam kompleksitas pohon asimetris"],
    ["max_depth", "4", "Maksimal 4 tingkat hierarki untuk mencegah overfitting pada derau mikro"],
    ["min_child_samples", "70", "Wajib minimal 70 candle per daun guna meredam volatilitas lokal"],
    ["subsample (bagging_fraction)", "0.80", "Pencuplikan acak 80% baris dengan subsample_freq = 1"],
    ["colsample_bytree (feature_fraction)", "0.60", "Pencuplikan acak 60% fitur per pohon untuk dekorasi fitur"],
    ["reg_alpha (L1) / reg_lambda (L2)", "2.00 / 6.00", "Penalti L1 kuat mereduksi fitur tidak relevan, L2 meredam bobot ekstrem"],
    ["min_split_gain", "0.02", "Ambang batas minimal perolehan informasi sebelum pembelahan simpul"]
]
for r_idx, row in enumerate(t5.rows):
    if r_idx < len(t5_data):
        for c_idx, cell in enumerate(row.cells):
            cell.text = t5_data[r_idx][c_idx]

# Simpan Dokumen
doc.save(doc_path)
print(f"Successfully applied all rigorous audit fixes to: {doc_path}")
