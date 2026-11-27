# -*- coding: utf-8 -*-
"""
Skrip Eksekusi Revisi Total Naskah Skripsi Bab I, II, dan III
Sesuai Hasil Audit Pakar / Reviewer Akademik:
1. Penguncian Scope ke Data Science Murni (LightGBM Baseline vs Tuned, 65 Fitur, T+5 Directional Classification).
2. Penghapusan seluruh elemen trading bot (lot, SL/TP dolar, trailing BEP, daily loss, PF, MDD, broker execution).
3. Penyelarasan 3 Rumusan Masalah dan 3 Tujuan Penelitian Isomorfis.
4. Penurunan seluruh overclaim ilmiah (kebal overfit, zero leakage, leading signal).
5. Rekonsiliasi matematis 50.000 data bar (49.685 bar efektif + 305 warm-up window + 10 boundary purging buffer).
6. Rekonsiliasi Taksonomi 65 Fitur (41 Base + 13 DXY + 6 MTF + 5 Makro = 65 Fitur) antara narasi dan Tabel 3.1.
7. Penyempurnaan formula matematis FVG 3-candle kausal, OB kausal, dan kamus simbol matematis.
8. Reposisi Selective Prediction murni sebagai Classification with a Reject Option.
"""

import docx
from docx.shared import Pt

def execute_revisions():
    docx_path = r"d:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF_LENGKAP_BAB_1_2_3_SKRIPSI_65_FITUR.docx"
    doc = docx.Document(docx_path)
    print(f"Loaded document: {len(doc.paragraphs)} paragraphs, {len(doc.tables)} tables.")

    def set_run_text(p, text, bold=False, italic=False):
        if len(p.runs) == 0:
            r = p.add_run(text)
        else:
            r = p.runs[0]
            r.text = text
            for extra in p.runs[1:]:
                extra.text = ""
        r.font.name = "Times New Roman"
        r.font.size = Pt(12)
        r.font.bold = bold
        r.font.italic = italic

    def set_numbered_text(p, num_prefix, body_text):
        if len(p.runs) >= 2:
            r0 = p.runs[0]
            r0.text = num_prefix
            r0.font.name = "Times New Roman"
            r0.font.size = Pt(12)
            r0.font.bold = True
            
            r1 = p.runs[1]
            r1.text = body_text
            r1.font.name = "Times New Roman"
            r1.font.size = Pt(12)
            r1.font.bold = False
            for extra in p.runs[2:]:
                extra.text = ""
        else:
            p.text = ""
            r0 = p.add_run(num_prefix)
            r0.font.name = "Times New Roman"
            r0.font.size = Pt(12)
            r0.font.bold = True
            r1 = p.add_run(body_text)
            r1.font.name = "Times New Roman"
            r1.font.size = Pt(12)
            r1.font.bold = False

    # ==========================================
    # BAB I: PENDAHULUAN
    # ==========================================
    
    # P10: Penurunan overclaim lookahead & leakage
    p10_text = (
        "Ketiga, kerentanan kebocoran informasi masa depan (lookahead bias) dan data leakage pada pemrosesan deret waktu "
        "finansial yang tidak menerapkan pemisahan temporal yang ketat serta ketiadaan pemotongan batas partisi (boundary purging)."
    )
    set_run_text(doc.paragraphs[10], p10_text)

    # P11: Kelemahan keempat (Fokus ke data science murni)
    p11_text = (
        "Keempat, evaluasi model klasifikasi sering kali tidak menguji signifikansi kontribusi relatif antardomain fitur secara "
        "terisolasi, serta mengabaikan evaluasi opsi tolak (reject option) untuk mengukur presisi prediksi pada tingkat keyakinan probabilitas yang terkalibrasi."
    )
    set_run_text(doc.paragraphs[11], p11_text)

    # P12: Solusi yang diusulkan
    p12_text = (
        "Untuk menjawab kesenjangan tersebut, penelitian ini menerapkan algoritma Light Gradient Boosting Machine (LightGBM) "
        "untuk melakukan klasifikasi arah pergerakan harga XAUUSD pada timeframe M15 dengan horizon prediksi 75 menit (lima candle bar / T+5). "
        "Model dilatih menggunakan 65 fitur kanonikal multidomain stasioner yang terbagi ke dalam empat kelompok informasi: "
        "(1) 41 Base Features mencakup geometri candlestick, indikator momentum-volatilitas, dan formalisasi matematis Smart Money Concepts (SMC); "
        "(2) 13 fitur intermarket Indeks Dolar AS (DXY); "
        "(3) 6 fitur konteks multi-timeframe H1 dan H4; serta "
        "(4) 5 fitur proksi makroekonomi struktur jangka panjang."
    )
    set_run_text(doc.paragraphs[12], p12_text)

    # P13: Pencegahan kebocoran informasi (diksi rendah hati)
    p13_text = (
        "Mekanisme pencegahan kebocoran informasi masa depan diterapkan secara konsisten melalui penggunaan informasi candle penutupan "
        "lampau (t-1), delayed activation t-2 pada pendeteksian struktur pasar, serta penerapan boundary purging pada batas partisi data "
        "latih dan validasi guna mengurangi risiko tumpang tindih label target prediksi T+5."
    )
    set_run_text(doc.paragraphs[13], p13_text)

    # P14: Ruang lingkup komparasi Bab I
    p14_text = (
        "Penelitian ini membandingkan kinerja model LightGBM Baseline (konfigurasi hyperparameter bawaan) dengan LightGBM Tuned "
        "(hasil penyetelan hyperparameter dan regularisasi berbasis data validasi). Selain itu, diterapkan mekanisme selective prediction "
        "with reject option guna menganalisis karakteristik presisi model pada berbagai ambang batas keyakinan, serta analisis "
        "Normalized Relative Feature Gain dan pengujian Leave-One-Domain-Out Ablation untuk mengukur kontribusi relatif kelompok fitur "
        "terhadap performa model."
    )
    set_run_text(doc.paragraphs[14], p14_text)

    # 1.2 Rumusan Masalah (P16 - P19) -> 3 Rumusan Masalah Isomorfis Deklaratif
    p16_text = (
        "Berdasarkan latar belakang masalah yang telah diuraikan, rumusan masalah dalam penelitian ini adalah sebagai berikut:"
    )
    set_run_text(doc.paragraphs[16], p16_text)

    set_numbered_text(doc.paragraphs[17], "1. ", 
        "Belum diketahui kinerja model LightGBM Baseline dengan konfigurasi hyperparameter bawaan dalam melakukan klasifikasi arah pergerakan harga XAUUSD pada horizon 75 menit (T+5) menggunakan 65 fitur yang dibangun secara kausal."
    )
    set_numbered_text(doc.paragraphs[18], "2. ", 
        "Belum diketahui besarnya peningkatan kinerja klasifikasi yang diperoleh melalui optimasi hyperparameter pada model LightGBM Tuned dibandingkan dengan LightGBM Baseline pada data uji out-of-sample."
    )
    set_numbered_text(doc.paragraphs[19], "3. ", 
        "Belum diketahui kontribusi relatif kelompok fitur intermarket DXY, makroekonomi, dan multi-timeframe terhadap kinerja model LightGBM dalam melakukan klasifikasi arah pergerakan harga XAUUSD."
    )

    # 1.3 Batasan Masalah (P21 - P39) -> Scope Kunci Data Science Tanpa Trading
    p21_text = (
        "Agar penelitian tetap terfokus pada permasalahan klasifikasi arah harga XAUUSD dan terbebas dari perluasan lingkup sekunder, batasan masalah ditetapkan sebagai berikut:"
    )
    set_run_text(doc.paragraphs[21], p21_text)

    set_numbered_text(doc.paragraphs[22], "1. ", 
        "Objek instrumen penelitian dibatasi pada pasangan harga komoditas emas spot terhadap Dolar AS (XAUUSD) yang diperoleh melalui platform MetaTrader 5 pada kerangka waktu operasional utama 15 menit (M15)."
    )
    set_numbered_text(doc.paragraphs[23], "2. ", 
        "Target penelitian diformulasikan sebagai klasifikasi arah harga pada horizon 75 menit atau lima candle M15 (T+5), berdasarkan perubahan harga penutupan antara waktu t dan t+5: bernilai label 1 apabila Close_(t+5) > Close_t (arah naik / Up) dan bernilai label 0 apabila Close_(t+5) <= Close_t (arah tidak naik / Non-increasing/Down-or-Flat)."
    )
    set_numbered_text(doc.paragraphs[24], "3. ", 
        "Algoritma utama yang diteliti adalah LightGBM Classifier dalam dua konfigurasi: LightGBM Baseline dengan konfigurasi hyperparameter bawaan dan LightGBM Tuned dengan konfigurasi hyperparameter hasil penyetelan menggunakan data validasi."
    )
    set_numbered_text(doc.paragraphs[25], "4. ", 
        "Rekayasa fitur dibatasi pada 65 fitur kanonikal multidomain stasioner yang terbagi ke dalam empat kelompok informasi fungsional: (a) 41 Base Features mencakup geometri candlestick, SMC deterministik, momentum, dan volatilitas; (b) 13 fitur intermarket Indeks Dolar DXY; (c) 6 fitur multi-timeframe H1 dan H4; serta (d) 5 fitur proksi makroekonomi struktur jangka panjang."
    )
    set_numbered_text(doc.paragraphs[26], "a. ", "Base Features: Geometri candlestick, Smart Money Concepts deterministik, Fibonacci stasioner, osilator momentum, volatilitas, dan Moving Average Ribbon (41 fitur);")
    set_numbered_text(doc.paragraphs[27], "b. ", "Intermarket Indeks Dolar DXY dan SMT Divergence (13 fitur);")
    set_numbered_text(doc.paragraphs[28], "c. ", "Multi-Timeframe Context XAUUSD H1 dan H4 berbasis EMA 50 dan EMA 200 (6 fitur);")
    set_numbered_text(doc.paragraphs[29], "d. ", "Proksi Makroekonomi Struktur Jangka Panjang Daily dan H4 (5 fitur).")
    
    # Clear redundant sub-bullet paragraphs if any
    set_run_text(doc.paragraphs[30], "")
    set_run_text(doc.paragraphs[31], "")
    set_run_text(doc.paragraphs[32], "")

    set_numbered_text(doc.paragraphs[33], "5. ", 
        "Variabel makroekonomi direpresentasikan menggunakan proksi posisi struktur harga jangka panjang Daily dan H4 (Macro D1 Pos, Macro H4 Pos, Channel 400 Pos, serta jarak terhadap Support/Resistance Daily) dan intermarket DXY berbasis informasi kausal yang tersedia hingga waktu observasi."
    )
    set_numbered_text(doc.paragraphs[34], "6. ", 
        "Seluruh fitur dihitung secara deterministik hanya menggunakan closed candle yang telah tertutup sempurna pada waktu observasi t (t-1). Fitur Order Block menerapkan delayed activation t-2, dan boundary purging diterapkan pada batas partisi data untuk mengurangi risiko tumpang tindih target prediksi T+5."
    )
    set_numbered_text(doc.paragraphs[35], "7. ", 
        "Pembagian dataset dilakukan secara kronologis berurutan tanpa pengacakan menjadi data latih (70% / 34.785 candle), data validasi (15% / 7.450 candle), dan data uji out-of-sample (15% / 7.450 candle). Sebanyak 305 candle bar pertama dialokasikan sebagai warm-up window indikator jangka panjang, serta 10 candle bar dipangkas sebagai boundary purging buffer antarsplit, dari total 50.000 candle bar M15 yang dikumpulkan."
    )
    set_numbered_text(doc.paragraphs[36], "8. ", 
        "Evaluasi model difokuskan murni pada metrik data science dan evaluasi pembelajaran mesin: Multiclass/Binary ROC-AUC, Log Loss, Brier Score, Precision, Recall, F1-Score, dan Directional Accuracy. Analisis komparatif mencakup selective prediction with reject option, normalized relative feature gain, dan leave-one-domain-out ablation."
    )
    set_numbered_text(doc.paragraphs[37], "9. ", 
        "Analisis kontribusi fitur dilakukan melalui Normalized Relative Feature Gain untuk mengestimasi proporsi relatif gain dalam model, serta uji Leave-One-Domain-Out Ablation untuk mengukur perubahan performa klasifikasi ketika kelompok fitur tertentu dihilangkan."
    )
    set_numbered_text(doc.paragraphs[38], "10. ", 
        "Penelitian tidak membahas perancangan eksekusi order trading riil, penentuan ukuran lot, batas Stop Loss atau Take Profit moneter, trailing stop, Daily Loss Limit, rasio Profit Factor, Maximum Drawdown, maupun optimasi saldo portofolio finansial sebagai tujuan utama penelitian."
    )
    set_numbered_text(doc.paragraphs[39], "11. ", 
        "Lingkungan pengembangan perangkat lunak dibangun menggunakan bahasa pemrograman Python 3.13 dan pustaka ilmiah: LightGBM, scikit-learn, MetaTrader5, pandas, numpy, scipy, dan joblib."
    )

    # 1.4 Tujuan Penelitian (P41 - P44) -> 3 Tujuan Isomorfis 1-to-1
    p41_text = (
        "Tujuan penelitian ini disusun selaras dan isomorfis dengan rumusan masalah yang telah ditetapkan, yaitu:"
    )
    set_run_text(doc.paragraphs[41], p41_text)

    set_numbered_text(doc.paragraphs[42], "1. ", 
        "Mengukur dan menganalisis kinerja model LightGBM Baseline dengan konfigurasi hyperparameter bawaan dalam melakukan klasifikasi arah pergerakan harga XAUUSD pada horizon 75 menit (T+5) menggunakan 65 fitur yang dibangun secara kausal."
    )
    set_numbered_text(doc.paragraphs[43], "2. ", 
        "Mengukur dan menganalisis besarnya peningkatan kinerja klasifikasi yang diperoleh melalui optimasi hyperparameter pada model LightGBM Tuned dibandingkan dengan LightGBM Baseline pada data uji out-of-sample."
    )
    set_numbered_text(doc.paragraphs[44], "3. ", 
        "Menganalisis kontribusi relatif kelompok fitur intermarket DXY, makroekonomi, dan multi-timeframe terhadap kinerja model LightGBM melalui analisis Normalized Relative Feature Gain dan pengujian Leave-One-Domain-Out Ablation."
    )

    # ==========================================
    # BAB II: TINJAUAN PUSTAKA
    # ==========================================

    # P72: DXY Intermarket (Turunkan overclaim leading signal)
    p72_text = (
        "Indeks Dolar AS (DXY) mengukur nilai tukar Dolar AS terhadap sekeranjang enam mata uang utama dunia. Karena komoditas emas diperdagangkan dalam denominasi Dolar AS (XAUUSD), hubungan intermarket keduanya secara teoretis dan empiris menunjukkan korelasi negatif yang signifikan. DXY digunakan sebagai variabel intermarket untuk memberikan konteks makroekonomi moneter bagi dinamika harga emas."
    )
    set_run_text(doc.paragraphs[72], p72_text)

    # P76: SMC sebagai price action deterministik
    p76_text = (
        "Smart Money Concepts (SMC) dan Inner Circle Trader (ICT) merupakan pendekatan analisis pergerakan harga (price action) yang memanfaatkan geometri struktur pasar, seperti Fair Value Gap (FVG), Order Block (OB), Break of Structure (BOS), dan Change of Character (CHoCH), sebagai representasi dinamika penawaran dan permintaan pasar. Dalam penelitian Teknik Informatika ini, konsep-konsep tersebut ditransformasikan ke dalam aturan algoritmik deterministik kausal agar dapat diekstraksi secara komputasional tanpa bias interpretasi visual subjektif."
    )
    set_run_text(doc.paragraphs[76], p76_text)

    # P78: Formula FVG 3-candle kausal
    p78_text = (
        "FVG merepresentasikan ketidakseimbangan harga dalam formasi tiga candle berurutan (candle t-2, candle impulsif t-1, dan candle t). FVG Bullish terjadi apabila Low candle t berada lebih tinggi dari High candle t-2: FVG_Bull_t = 1 jika Low_t > High_(t-2), dan 0 untuk kondisi lainnya. Sebaliknya, FVG Bearish terjadi apabila High candle t berada lebih rendah dari Low candle t-2: FVG_Bear_t = 1 jika High_t < Low_(t-2), dan 0 untuk kondisi lainnya."
    )
    set_run_text(doc.paragraphs[78], p78_text)

    # P80: Formula OB kausal tanpa Exp
    p80_text = (
        "Order Block (OB) merepresentasikan zona harga sebelum terjadi pergerakan impulsif. Untuk mencegah lookahead bias, OB diformulasikan dengan delayed activation t-2: OB Bullish teridentifikasi pada candle t apabila candle t-2 berarah bearish (Close_(t-2) < Open_(t-2)) dan diikuti oleh candle impulsif bullish pada waktu t di mana ukuran badan candle melampaui 1.5 kali rata-rata badan 20 candle sebelumnya: |Close_t - Open_t| >= 1.5 * MeanBody_20."
    )
    set_run_text(doc.paragraphs[80], p80_text)

    # P86: Lookahead bias & boundary purging (diksi akademik)
    p86_text = (
        "Lookahead bias terjadi apabila informasi masa depan yang belum tersedia pada waktu prediksi t digunakan dalam rekayasa fitur. Data leakage terjadi apabila terdapat tumpang tindih target antarpembagian data. Untuk mengeliminasi risiko tersebut, penelitian menerapkan: (1) closed candle kausal (t-1), (2) delayed activation t-2 pada pola struktur, dan (3) boundary purging pada batas partisi data latih dan validasi guna mengurangi risiko ketergantungan label target horizon T+5."
    )
    set_run_text(doc.paragraphs[86], p86_text)

    # P87 - P92: 2.6 Formulasi Target Klasifikasi Horizon T+5
    p87_heading = "2.6 Formulasi Target Klasifikasi Arah Harga Horizon 75 Menit (T+5)"
    set_run_text(doc.paragraphs[87], p87_heading, bold=True)

    p88_text = (
        "Target prediksi diformulasikan sebagai tugas klasifikasi arah pergerakan harga penutupan pada horizon 75 menit (lima candle bar M15 ke depan atau T+5). Formulasi ini membandingkan harga penutupan waktu t+5 terhadap waktu observasi t:"
    )
    set_run_text(doc.paragraphs[88], p88_text)

    p89_text = "Y_t = 1   jika   Close_(t+5) > Close_t   [Arah Naik / Up]	(2.2a)"
    set_run_text(doc.paragraphs[89], p89_text)

    p90_text = "Y_t = 0   jika   Close_(t+5) <= Close_t   [Arah Tidak Naik / Non-increasing/Down-or-Flat]	(2.2b)"
    set_run_text(doc.paragraphs[90], p90_text)

    p91_text = "" # Cleared redundant formula line
    set_run_text(doc.paragraphs[91], p91_text)

    p92_text = (
        "Pemberian label 0 didefinisikan secara presisi sebagai kondisi Non-increasing (harga turun atau flat), sehingga mencakup kasus di mana harga penutupan t+5 sama persis dengan harga penutupan t secara matematis konsisten. Horizon 75 menit (T+5) dipilih guna menyaring derau mikrofluktuasi intrabar sekaligus menangkap pembentukan struktur pergerakan arah jangka menengah M15."
    )
    set_run_text(doc.paragraphs[92], p92_text)

    # P94: LightGBM
    p94_text = (
        "LightGBM merupakan algoritma boosting pohon keputusan berbasis Gradient-based One-Side Sampling (GOSS) dan Exclusive Feature Bundling (EFB) dengan strategi pertumbuhan pohon leaf-wise. Algoritma ini dipilih karena memiliki efisiensi komputasi yang tinggi pada data tabular multidimensi serta kemampuan menangani hubungan non-linear antartata fitur secara efektif."
    )
    set_run_text(doc.paragraphs[94], p94_text)

    # P98: LightGBM Tuned
    p98_text = (
        "LightGBM Tuned menerapkan penyetelan hyperparameter sistematis dan regularisasi ketat berdasarkan performa pada data validasi: n_estimators = 300, learning_rate = 0.03, num_leaves = 24, min_child_samples = 50, subsample = 0.8, subsample_freq = 1, colsample_bytree = 0.7, reg_alpha = 0.1, reg_lambda = 1.0, dan penyesuaian bobot kelas."
    )
    set_run_text(doc.paragraphs[98], p98_text)

    # P100 - P101: Reposisi Sub-bab 2.8 (Dari XGBoost/RF ke Optimasi Hyperparameter)
    p100_heading = "2.8 Metodologi Penyetelan Hyperparameter dan Regularisasi Pohon"
    set_run_text(doc.paragraphs[100], p100_heading, bold=True)

    p101_text = (
        "Penyetelan hyperparameter pada model LightGBM Tuned dilakukan secara sistematis pada data validasi kronologis (tanpa menyentuh data uji out-of-sample). Parameter ruang pencarian mencakup laju pembelajaran (learning rate), kedalaman daun (num_leaves), regularisasi penalti L1 (reg_alpha) dan L2 (reg_lambda), serta fraksi pemilihan sampel dan fitur (subsample dan colsample_bytree) guna meminimalkan log loss validasi dan mencegah overfitting."
    )
    set_run_text(doc.paragraphs[101], p101_text)

    # P102 - P107: 2.9 Selective Prediction dengan Reject Option
    p102_heading = "2.9 Selective Prediction dengan Reject Option"
    set_run_text(doc.paragraphs[102], p102_heading, bold=True)

    p103_text = (
        "Dalam tugas klasifikasi finansial, model tidak selalu diharuskan memberikan prediksi pada kondisi ketidakpastian tinggi. Kerangka kerja Selective Prediction with Reject Option (Chow, 1970; Cortes et al., 2016) memungkinkan model untuk menahan prediksi (abstain/reject) apabila probabilitas posterior kelas berada di bawah ambang batas keyakinan tau:"
    )
    set_run_text(doc.paragraphs[103], p103_text)

    p105_text = "Decision(x) = Prediksi Kelas 1 jika P(Y=1 | x) >= tau ; Prediksi Kelas 0 jika P(Y=0 | x) >= tau ; Reject (Abstain) lainnya\t(2.4)"
    set_run_text(doc.paragraphs[105], p105_text)

    p106_text = ""
    set_run_text(doc.paragraphs[106], p106_text)

    p107_text = (
        "Evaluasi dilakukan dengan memvariasikan ambang batas keyakinan tau in {0.50, 0.55, 0.58, 0.60, 0.62, 0.65} untuk menganalisis hubungan trade-off antara tingkat cakupan prediksi (coverage rate) dan presisi klasifikasi model."
    )
    set_run_text(doc.paragraphs[107], p107_text)

    # P109: Metrik Data Science
    p109_text = (
        "Evaluasi kinerja model difokuskan murni pada metrik data science dan evaluasi pembelajaran mesin: Area Under the ROC Curve (ROC-AUC), Log Loss (Cross-Entropy Loss), Brier Score kuadratis, Precision, Recall, Macro F1-Score, dan Directional Accuracy. Evaluasi tidak menggunakan metrik transaksi finansial atau saldo modal broker."
    )
    set_run_text(doc.paragraphs[109], p109_text)

    # P111: Feature Gain & Ablation
    p111_text = (
        "Kontribusi fitur diukur melalui Normalized Relative Feature Gain yang merepresentasikan proporsi relatif nilai gain yang diatribusikan kepada masing-masing fitur dalam pembentukan pohon LightGBM. Selanjutnya, pengujian Leave-One-Domain-Out Ablation dilakukan dengan melatih ulang model setelah mengeliminasi satu kelompok fitur untuk mengukur perubahan performa klasifikasi yang dihasilkan."
    )
    set_run_text(doc.paragraphs[111], p111_text)

    # Table 0: Matriks Penelitian Terdahulu
    t0 = doc.tables[0]
    t0.rows[4].cells[0].text = "Penelitian Ini (2026)"
    t0.rows[4].cells[1].text = "LightGBM Classifier (Baseline vs Tuned)"
    t0.rows[4].cells[2].text = "XAUUSD M15"
    t0.rows[4].cells[3].text = "65 Fitur Multidomain Stasioner (Base, DXY, MTF, Makro)"
    t0.rows[4].cells[4].text = (
        "Klasifikasi arah harga horizon T+5 bebas lookahead bias, analisis kontribusi DXY/Makro/MTF, dan selective prediction reject option."
    )
    for c in t0.rows[4].cells:
        for p in c.paragraphs:
            p.runs[0].font.name = "Times New Roman"
            p.runs[0].font.size = Pt(10)

    # ==========================================
    # BAB III: METODOLOGI PENELITIAN
    # ==========================================

    # P123: Pengumpulan Data
    p123_text = (
        "Data deret waktu dikumpulkan dari terminal MetaTrader 5 broker Exness, mencakup: (1) XAUUSD M15 sebanyak 50.000 candle bar; "
        "(2) XAUUSD H1 sebanyak 10.000 candle bar; (3) XAUUSD H4 sebanyak 5.000 candle bar; serta (4) DXY M15 sebanyak 50.000 candle bar. "
        "Seluruh data diselaraskan ke sumbu waktu M15 menggunakan metode forward-fill kausal."
    )
    set_run_text(doc.paragraphs[123], p123_text)

    # P125: Prapengolahan dan Rekonsiliasi Data 50.000 Candle
    p125_text = (
        "Penyelarasan data menetapkan XAUUSD M15 sebagai basis waktu utama. Dari total 50.000 candle bar historis, sebanyak 305 candle bar pertama "
        "dialokasikan sebagai warm-up window guna menginisialisasi indikator jangka panjang (EMA 200 H1/H4 dan rentang kanal regresi 400 bar). "
        "Sisa 49.685 candle bar dibagi secara kronologis murni (walk-forward) tanpa pengacakan menjadi: data latih (70% / 34.785 candle), "
        "data validasi (15% / 7.450 candle), dan data uji out-of-sample (15% / 7.450 candle). Protokol boundary purging sebesar 5 candle bar "
        "diterapkan pada batas akhir data latih dan batas akhir data validasi (total 10 bar) guna mengeliminasi tumpang tindih label target prediksi T+5 antarsplit."
    )
    set_run_text(doc.paragraphs[125], p125_text)

    # P127: Rekayasa 65 Fitur Taksonomi
    p127_text = (
        "Penelitian merancang 65 fitur kanonikal multidomain stasioner yang seluruhnya bebas dari nilai nominal dolar mentah, terbagi ke dalam empat pilar fungsional: "
        "(1) 41 Base Features mencakup geometri candlestick, SMC deterministik (FVG, OB, BOS, CHoCH, Sweep), Fibonacci stasioner, osilator momentum, volatilitas, dan Moving Average Ribbon; "
        "(2) 13 fitur intermarket Indeks Dolar DXY dan SMT Divergence; "
        "(3) 6 fitur konteks multi-timeframe XAUUSD H1 dan H4; serta "
        "(4) 5 fitur proksi makroekonomi struktur jangka panjang Daily dan H4. "
        "Ringkasan taksonomi lengkap disajikan pada Tabel 3.1."
    )
    set_run_text(doc.paragraphs[127], p127_text)

    # Table 1: Tabel 3.1 Taksonomi 65 Fitur (Rekonsiliasi Total)
    t1 = doc.tables[1]
    # Update table headers and rows
    t1_data = [
        ("No", "Nama Fitur", "Kategori Domain", "Formulasi Matematis Ringkas", "Tipe Data"),
        ("1-3", "Body_Ratio, Lower/Upper_Wick_Ratio", "Geometri Candlestick (Base)", "|Close - Open| / (High - Low + eps)", "Rasio [0, 1]"),
        ("4-5", "FVG_Bull, FVG_Bear", "SMC 3-Candle Kausal (Base)", "Low_t > High_(t-2) ; High_t < Low_(t-2)", "Biner {0, 1}"),
        ("6-7", "Dist_Support, Dist_Resistance", "SMC S&R Stasioner (Base)", "(Close - SwingLow20)/Close ; (SwingHigh20 - Close)/Close", "Relatif >= 0"),
        ("8-9", "BOS_Bull, BOS_Bear", "SMC Trend Breakout (Base)", "Close_t > max(High_20) ; Close_t < min(Low_20)", "Biner {0, 1}"),
        ("10-11", "CHoCH_Bull, CHoCH_Bear", "SMC Rezim Reversal (Base)", "Break swing berlawanan arah momentum historis 20 bar", "Biner {0, 1}"),
        ("12-13", "Liquidity_Sweep_High/Low", "SMC False Breakout (Base)", "High > SwingHigh & Close < SwingHigh", "Biner {0, 1}"),
        ("14-15", "Order_Block_Bull/Bear", "SMC Kausal Delayed (Base)", "BearCandle_(t-2) & ImpulsiveBull_t (|Body| >= 1.5*MeanBody20)", "Biner {0, 1}"),
        ("16-19", "Fibo_Pos_100, Fibo_Dist_382/500/618", "Fibonacci Retracement (Base)", "(Close - FiboLevel) / Close", "Rasio Relatif"),
        ("20-22", "RSI_14, BB_Bandwidth, BB_Pos", "Teknikal Momentum & Vol (Base)", "RSI 14 ; 4*sigma/SMA ; (Close - LowerBB)/(4*sigma)", "Numerik Stasioner"),
        ("23-27", "XAU_Return_1, ATR_14, ADX_14, Volume_Ratio, Swing_Range_Ratio", "Volatilitas & Rentang (Base)", "ln(Pt/Pt-1) ; ATR14 ; ADX14 ; Vol/SMA(Vol) ; (High20 - Low20)/Close", "Numerik Stasioner"),
        ("28-33", "Zone_A_Bounce_Bull/Bear, Zone_B_Prox_Bull/Bear, Zone_Clearance_Safe_Bull/Bear", "In-Model Zones (Base)", "Konfirmasi rejection dan ruang jelajah target dalam bobot model", "Biner {0, 1}"),
        ("34-39", "EMA_9_Cross_26_Bull, Dist_EMA9/26, Spread_EMA_9_26, Pullback_EMA_Bull/Bear", "Moving Average Ribbon (Base)", "Persilangan EMA, deviasi relatif EMA terhadap Close, dan konfirmasi pullback", "Numerik & Biner"),
        ("40-43", "DXY_Return_1/3, DXY_Trend, XAU_DXY_Ratio_Return", "Intermarket DXY (Pilar 2)", "Return 1 & 3 bar DXY, rezim tren DXY, dan return rasio XAU/DXY", "Numerik Stasioner"),
        ("44-48", "DXY_Dist_Resistance/Support, DXY_At_Supply/Demand_POI, DXY_RSI_14", "Intermarket DXY Price Action", "Jarak S&R DXY, proksimitas POI likuiditas DXY, dan RSI 14 DXY", "Numerik & Biner"),
        ("49-52", "DXY_BOS_Bull/Bear, SMT_Divergence_Bull/Bear", "Intermarket SMT Divergence", "Break struktur DXY dan divergensi XAU vs DXY (Smart Money Tool)", "Biner {0, 1}"),
        ("53-58", "Trend_H1/H4_Bull, Trend_H1/H4_Strong, H1/H4_Dist_EMA50", "Multi-Timeframe H1/H4 (Pilar 3)", "Rezim tren EMA50 H1/H4, golden cross EMA50/200, dan deviasi relatif", "Numerik & Biner"),
        ("59-63", "Macro_D1_Pos, Dist_Macro_D1_Resistance/Support, Macro_H4_Pos, Channel_400_Pos", "Proksi Makro Struktur (Pilar 4)", "Posisi rentang Daily/H4 dan kanal regresi 400 bar M15 invarian skala", "Rasio Relatif [0, 1]"),
        ("64-65", "Stoch_RSI_K, Stoch_RSI_D", "Osilator Siklus Ekstrem (Base)", "Stochastic of RSI periode 14", "Skala [0, 100]")
    ]
    for r_idx, r_data in enumerate(t1_data):
        row = t1.rows[r_idx]
        for c_idx, val in enumerate(r_data):
            row.cells[c_idx].text = val
            for p in row.cells[c_idx].paragraphs:
                p.runs[0].font.name = "Times New Roman"
                p.runs[0].font.size = Pt(9.5)

    # P131: Formulasi Target Bab III
    p131_text = (
        "Target klasifikasi diformulasikan secara deterministik pada horizon 75 menit (lima candle bar M15 / T+5): "
        "Y_t = 1 apabila Close_(t+5) > Close_t (Arah Naik / Up), dan Y_t = 0 apabila Close_(t+5) <= Close_t (Arah Tidak Naik / Non-increasing/Down-or-Flat). "
        "Formulasi biner ini secara objektif mengevaluasi kemampuan algoritma LightGBM dalam memprediksi arah pergerakan harga tanpa bias eksekusi eksternal."
    )
    set_run_text(doc.paragraphs[131], p131_text)

    # P133: Pemodelan Bab III
    p133_text = (
        "Eksperimen pemodelan difokuskan pada perbandingan kinerja antara LightGBM Baseline (hyperparameter bawaan pustaka) "
        "dengan LightGBM Tuned (hasil penyetelan hyperparameter dan regularisasi berbasis data validasi). "
        "Konfigurasi hyperparameter kedua model disajikan pada Tabel 3.2 dan Tabel 3.3."
    )
    set_run_text(doc.paragraphs[133], p133_text)

    # P139: Protokol Pembekuan Model
    p139_text = (
        "Setelah proses pelatihan dan penyetelan hyperparameter pada data latih dan data validasi selesai, bobot model dibekukan (frozen static weights). "
        "Model dievaluasi pada data uji out-of-sample tanpa mekanisme retraining online guna menjamin keabsahan evaluasi independen dan mencegah kebocoran temporal."
    )
    set_run_text(doc.paragraphs[139], p139_text)

    # P141: Selective Prediction Bab III
    p141_text = (
        "Probabilitas posterior kelas dihasilkan melalui fungsi sigmoid/softmax dari margin pohon keputusan. Pada kerangka kerja Selective Prediction with Reject Option, "
        "prediksi hanya dikeluarkan apabila tingkat keyakinan kelas melampaui ambang batas tau in {0.50, 0.55, 0.58, 0.60, 0.62, 0.65}, "
        "sedangkan observasi dengan keyakinan di bawah ambang batas diklasifikasikan sebagai Abstain/Reject. Hal ini bertujuan mengukur kurva peningkatan presisi model."
    )
    set_run_text(doc.paragraphs[141], p141_text)

    # P143: Analisis Kontribusi Fitur & Ablasi
    p143_text = (
        "Kontribusi fitur diukur melalui Normalized Relative Feature Gain yang diagregasikan per kelompok domain. Uji Leave-One-Domain-Out Ablation "
        "dilaksanakan secara sistematis dengan mengeliminasi satu kelompok fitur (Intermarket DXY, Multi-Timeframe, dan Makroekonomi) secara bergantian "
        "untuk mengukur perubahan nilai ROC-AUC dan Log Loss pada data uji out-of-sample."
    )
    set_run_text(doc.paragraphs[143], p143_text)

    # P147 - P153: 3.10 Rancangan Pengujian (Hapus XGBoost/RF & Live Trading)
    p147_text = "Rancangan pengujian dalam penelitian ini terdiri atas lima tahapan eksperimen terstruktur:"
    set_run_text(doc.paragraphs[147], p147_text)

    set_numbered_text(doc.paragraphs[148], "1. ", "Pengujian Kinerja Model LightGBM Baseline pada data uji out-of-sample;")
    set_numbered_text(doc.paragraphs[149], "2. ", "Pengujian Peningkatan Kinerja Model LightGBM Tuned dibandingkan LightGBM Baseline;")
    set_numbered_text(doc.paragraphs[150], "3. ", "Pengujian Karakteristik Selective Prediction with Reject Option pada berbagai ambang batas keyakinan tau;")
    set_numbered_text(doc.paragraphs[151], "4. ", "Analisis Atribusi Fitur melalui Normalized Relative Feature Gain per kelompok domain;")
    set_numbered_text(doc.paragraphs[152], "5. ", "Pengujian Leave-One-Domain-Out Ablation untuk mengukur kontribusi relatif kelompok fitur DXY, Makroekonomi, dan Multi-Timeframe terhadap kinerja model.")
    set_run_text(doc.paragraphs[153], "") # Cleared redundant 6th point

    # P155 - P168: 3.11 Ringkasan Prosedur Penelitian (Sesuai 3 RM Isomorfis)
    set_numbered_text(doc.paragraphs[156], "1. ", "Mengumpulkan data historis XAUUSD M15, H1, H4, dan DXY M15 dari MetaTrader 5 broker Exness sebanyak 50.000 candle bar.")
    set_numbered_text(doc.paragraphs[157], "2. ", "Menyelaraskan sumbu waktu ke M15 dan mengalokasikan 305 bar pertama sebagai warm-up window indikator jangka panjang.")
    set_numbered_text(doc.paragraphs[158], "3. ", "Mengekstraksi 65 fitur kanonikal multidomain stasioner secara kausal hanya menggunakan closed candle lampau (t-1).")
    set_numbered_text(doc.paragraphs[159], "4. ", "Menyusun label target biner arah pergerakan harga horizon 75 menit (T+5): label 1 (Up) dan label 0 (Non-increasing).")
    set_numbered_text(doc.paragraphs[160], "5. ", "Membagi dataset secara kronologis (70% Train / 34.785 bar, 15% Val / 7.450 bar, 15% Test / 7.450 bar) dengan boundary purging 10 bar buffer.")
    set_numbered_text(doc.paragraphs[161], "6. ", "Melatih model LightGBM Baseline menggunakan konfigurasi hyperparameter bawaan.")
    set_numbered_text(doc.paragraphs[162], "7. ", "Melakukan penyetelan hyperparameter sistematis dan regularisasi pada data validasi untuk membangun LightGBM Tuned.")
    set_numbered_text(doc.paragraphs[163], "8. ", "Membekukan bobot model (frozen model) setelah proses pelatihan dan validasi tuntas.")
    set_numbered_text(doc.paragraphs[164], "9. ", "Mengevaluasi kinerja komparatif LightGBM Baseline vs Tuned pada data uji out-of-sample menggunakan metrik data science (ROC-AUC, Log Loss, Brier Score, F1, Accuracy).")
    set_numbered_text(doc.paragraphs[165], "10. ", "Menguji karakteristik Selective Prediction with Reject Option pada ambang keyakinan tau in {0.50, 0.55, 0.58, 0.60, 0.62, 0.65}.")
    set_numbered_text(doc.paragraphs[166], "11. ", "Menghitung Normalized Relative Feature Gain untuk memetakan distribusi kontribusi informasi antardomain.")
    set_numbered_text(doc.paragraphs[167], "12. ", "Melaksanakan pengujian Leave-One-Domain-Out Ablation untuk mengukur signifikansi kelompok fitur DXY, Makroekonomi, dan Multi-Timeframe.")
    set_numbered_text(doc.paragraphs[168], "13. ", "Mendokumentasikan seluruh temuan empiris ke dalam naskah skripsi Bab IV dan Bab V.")

    doc.save(docx_path)
    print("SUCCESS: Updated DRAF_LENGKAP_BAB_1_2_3_SKRIPSI_65_FITUR.docx cleanly!")

if __name__ == "__main__":
    execute_revisions()
