# -*- coding: utf-8 -*-
"""
Modul Konten Bab I Skripsi: PENDAHULUAN
Penyusun: Nouval Ditya Maheswara (NIM: 123230165)
Informatika, UPN "Veteran" Yogyakarta
"""

def add_bab1_to_doc(b):
    b.add_chapter_title("BAB I", "PENDAHULUAN")
    
    # 1.1 Latar Belakang Masalah
    b.add_h2("1.1 Latar Belakang Masalah")
    b.add_p(
        "Pasar komoditas emas dunia terhadap Dolar Amerika Serikat (XAUUSD) merupakan salah satu instrumen derivatif paling likuid dan "
        "paling aktif diperdagangkan di pasar keuangan global dengan volume transaksi harian mencapai triliunan dolar. Karakteristik "
        "volatilitas harga emas yang sangat tinggi menghadirkan peluang keuntungan sekaligus risiko finansial yang signifikan bagi pelaku pasar. "
        "Dalam dinamika pasar riil, pergerakan harga emas digerakkan oleh interaksi komputasional yang kompleks antara aksi harga mikrostruktur "
        "intraday, transmisi nilai tukar mata uang antar-pasar (intermarket), sentimen kebijakan moneter global, serta bias likuiditas multi-timeframe."
    )
    b.add_p(
        "Sebagian besar pelaku pasar konvensional mengandalkan indikator analisis teknikal klasik seperti Relative Strength Index (RSI), "
        "Moving Average Convergence Divergence (MACD), dan Bollinger Bands untuk memprediksi arah tren harga. Namun, indikator-indikator berbasis "
        "rata-rata bergerak (moving averages) tersebut memiliki kelemahan matematis mendasar, yakni bersifat lagging (tertinggal) dan lambat merespons "
        "perubahan rezim pasar mendadak. Pada kondisi konsolidasi (sideways), indikator lagging kerap menghasilkan sinyal palsu (whipsaw) berulang yang "
        "menurunkan keandalan inferensi komputasional."
    )
    b.add_p(
        "Sebagai respon terhadap keterbatasan tersebut, paradigma Smart Money Concepts (SMC) dan Inner Circle Trader (ICT) berkembang luas. "
        "Paradigma ini menekankan pelacakan jejak likuiditas institusional melalui entitas geometri pasar seperti Fair Value Gap (FVG), "
        "Order Block (OB), Break of Structure (BOS), Change of Character (CHoCH), dan Perburuan Likuiditas (Liquidity Sweep). Kendati demikian, "
        "analisis SMC pada literatur praktisi ritel didominasi oleh interpretasi visual subjektif dan rentan terhadap bias cherry-picking pasca-fakta. "
        "Dalam ranah Teknik Informatika, entitas aksi harga mikrostruktur tersebut wajib diformulasikan secara matematis, invarian skala, "
        "dan deterministik berbasis algoritma komputasi kausal murni tanpa campur tangan intuisi manusia."
    )
    b.add_p(
        "Di samping dinamika internal harga emas, XAUUSD terikat secara hukum ekonomi moneter dengan Indeks Dolar AS (DXY) karena emas "
        "dinilai secara universal dalam mata uang Dolar AS. Melemahnya Dolar AS secara empiris mendorong penguatan harga emas global, dan sebaliknya. "
        "Ketidakselarasan pembentukan titik puncak dan lembah (swing high/low) antara harga emas dan Indeks Dolar melahirkan fenomena divergensi "
        "institusional yang dikenal sebagai Smart Money Tool (SMT) Divergence. Selain itu, dinamika tren jangka panjang pada kerangka waktu yang "
        "lebih tinggi (Daily dan H4) bertindak sebagai jangkar penahan likuiditas struktural yang membatasi ruang fluktuasi intraday. "
        "Penelitian deret waktu finansial yang hanya beroperasi pada kerangka waktu tunggal (single-timeframe M15) rentan terjebak dalam perangkap derau (noise trap) "
        "akibat buta terhadap bias struktur tren mayor."
    )
    b.add_p(
        "Berbagai literatur ilmiah telah menerapkan algoritma machine learning seperti Support Vector Machine (SVM), Artificial Neural Network (ANN), "
        "dan Random Forest untuk memprediksi deret waktu finansial. Namun, telaah kritis terhadap penelitian terdahulu mengungkap empat kesenjangan "
        "metodologis yang belum terselesaikan:"
    )
    b.add_bullet(
        "1. Kesenjangan Formulasi Masalah (Regresi Nominal versus Klasifikasi Diskrit):",
        "Sebagian besar penelitian terdahulu memperlakukan peramalan sebagai regresi harga nominal (Close_(t+1)). Pada data finansial non-stasioner, "
        "regresi nominal rentan terjebak dalam regresi lancung (spurious regression) dengan nilai R^2 semu yang tinggi (>0.98) akibat persistensi lag, "
        "di mana model hanya membuntuti harga candle sebelumnya sehingga selalu terlambat saat terjadi pembalikan arah pasar."
    )
    b.add_bullet(
        "2. Kesenjangan Fitur Nominal dan Pelanggaran Invariansi Skala:",
        "Banyak penelitian menggunakan harga nominal absolut (misalnya $4.150 USD) sebagai fitur input. Pohon keputusan (decision tree) tidak mampu "
        "melakukan ekstrapolasi nilai di luar rentang numerik data historis latih. Fitur wajib ditransformasikan menjadi representasi stasioner "
        "invarian skala seperti laju pengembalian logaritmis (log return), rasio geometris lilin, dan deviasi relatif terhadap rata-rata bergerak."
    )
    b.add_bullet(
        "3. Kesenjangan Integritas Temporal (Lookahead Bias & Data Leakage):",
        "Klaim akurasi sangat tinggi pada penelitian terdahulu kerap dipicu oleh kebocoran informasi masa depan (data leakage). Kebocoran terjadi "
        "akibat deteksi pola struktur secara retroaktif setelah lilin masa depan terbentuk, penggunaan closed candle yang belum tuntas (intra-bar leakage), "
        "serta ketiadaan pemotongan batas partisi (boundary purging) yang memicu tumpang tindih label target prediksi antarpartisi data."
    )
    b.add_bullet(
        "4. Kesenjangan Prediksi Ambang Simetris dan Ketiadaan Opsi Tolak (Reject Option):",
        "Mayoritas penelitian memaksakan klasifikasi biner pada ambang simetris 0.50 tanpa memperhitungkan tingkat kepastian probabilitas. "
        "Pada kondisi pasar acak (random walk / sideways), model memaksakan prediksi pada probabilitas rendah (51%-53%) yang berakibat fatal. "
        "Penerapan selective prediction with reject option menjadi kebutuhan mutlak agar model hanya memprediksi saat tingkat keyakinan terkalibrasi tinggi."
    )
    b.add_p(
        "Guna menuntaskan kesenjangan tersebut, penelitian ini menerapkan algoritma Light Gradient Boosting Machine (LightGBM) untuk memprediksi "
        "arah pergerakan harga XAUUSD pada timeframe M15 dengan horizon prediksi terstandardisasi 75 menit (lima candle bar / T+5). "
        "Model dilatih menggunakan Master 65 Fitur Kanonikal Multidomain yang mencakup: (1) 41 Base Features (geometri candlestick, SMC kausal deterministik, "
        "momentum, dan volatilitas); (2) 13 fitur intermarket Indeks Dolar DXY dan SMT Divergence; (3) 6 fitur konteks multi-timeframe H1 dan H4; serta "
        "(4) 5 fitur proksi makroekonomi struktur jangka panjang."
    )
    b.add_p(
        "Integritas kausalitas dijamin secara ketat dengan prinsip zero lookahead bias: closed candle kausal (t-1), delayed activation t-2 pada pendeteksian "
        "struktur Order Block, causal forward fill pada penyelarasan DXY, dan boundary purging buffer antarsplit. Penelitian ini membandingkan kinerja "
        "LightGBM Baseline (parameter bawaan) dengan LightGBM Tuned (hasil optimasi hyperparameter defensif), serta mengevaluasi kontribusi relatif fitur "
        "melalui Normalized Relative Feature Gain dan pengujian Leave-One-Domain-Out Ablation."
    )

    # 1.2 Rumusan Masalah
    b.add_h2("1.2 Rumusan Masalah")
    b.add_p_no_indent("Berdasarkan latar belakang masalah yang telah diuraikan, rumusan masalah dalam penelitian ini dirumuskan dalam bentuk pernyataan masalah sebagai berikut:")
    b.add_bullet(
        "1.",
        "Tingginya volatilitas, sifat non-linear, dan derau (noise) pada pergerakan harga intraday XAUUSD memerlukan perancangan model klasifikasi probabilistik 3-kelas menggunakan algoritma LightGBM Baseline pada horizon 75 menit (T+5) dengan mengintegrasikan fitur kanonikal multidomain yang dibangun secara kausal."
    )
    b.add_bullet(
        "2.",
        "Kebutuhan akan peningkatan ketahanan generalisasi dan kalibrasi probabilitas posterior menuntut penerapan skema optimasi hyperparameter dan regularisasi defensif (LightGBM Tuned) guna mengungguli konfigurasi Baseline serta model benchmark (XGBoost dan Random Forest) pada data uji out-of-sample."
    )
    b.add_bullet(
        "3.",
        "Kompleksitas fusi multi-sumber menuntut pembuktian empiris mengenai kontribusi relatif kelompok fitur intermarket DXY, proksi kalender makroekonomi, dan konteks multi-timeframe terhadap kinerja diskriminatif model melalui analisis Normalized Relative Feature Gain dan pengujian Leave-One-Domain-Out (LODO) Ablation."
    )

    # 1.3 Batasan Masalah
    b.add_h2("1.3 Batasan Masalah")
    b.add_p_no_indent("Agar penelitian tetap terfokus pada ranah disiplin ilmu Teknik Informatika dan evaluasi pembelajaran mesin murni, batasan masalah ditetapkan sebagai berikut:")
    b.add_bullet("1.", "Objek instrumen penelitian dibatasi pada pasangan komoditas emas spot dunia terhadap Dolar AS (XAUUSD) pada kerangka waktu operasional utama 15 menit (M15).")
    b.add_bullet("2.", "Target prediksi diformulasikan sebagai klasifikasi biner arah harga pada horizon 75 menit (lima candle bar M15 / T+5): bernilai label 1 apabila Close_(t+5) > Close_t (Arah Naik / Bullish) dan bernilai label 0 apabila Close_(t+5) <= Close_t (Arah Turun atau Stagnan / Bearish).")
    b.add_bullet("3.", "Algoritma utama yang diteliti adalah Light Gradient Boosting Machine (LightGBM) dalam dua konfigurasi: LightGBM Baseline (parameter default bawaan) dan LightGBM Tuned (parameter hasil optimasi dan regularisasi defensif). Model pembanding benchmark adalah Extreme Gradient Boosting (XGBoost) dan Random Forest (RF).")
    b.add_bullet("4.", "Rekayasa fitur dibatasi secara ketat pada Master 65 Fitur Kanonikal Multidomain yang bersifat stasioner, invarian skala, dan bebas dari nilai nominal dolar mentah, terbagi ke dalam empat kelompok fungsional: (a) 41 Base Features (geometri candlestick, SMC kausal, momentum, volatilitas); (b) 13 fitur intermarket Indeks Dolar DXY dan SMT Divergence; (c) 6 fitur konteks multi-timeframe H1 dan H4; serta (d) 5 fitur proksi makroekonomi struktur jangka panjang.")
    b.add_bullet("5.", "Variabel makroekonomi direpresentasikan melalui proksi posisi struktur harga jangka panjang Daily dan H4 (Macro D1 Pos, Macro H4 Pos, Channel 400 Pos, dan jarak terhadap Support/Resistance Daily) serta penanggalan siklus kalender ekonomi (NFP Week, CPI Day, FOMC Week) berbasis informasi masa lalu. Penelitian tidak menggunakan nilai angka rilis aktual, angka konsensus, atau persentase deviasi kejutan.")
    b.add_bullet("6.", "Seluruh fitur dihitung secara deterministik hanya menggunakan candle yang telah tertutup sempurna pada waktu observasi t (closed candle t-1). Fitur Order Block menerapkan delayed confirmation t-2, data multi-timeframe menggunakan shift kausal, dan penyelarasan DXY menggunakan causal forward fill tanpa lookahead.")
    b.add_bullet("7.", "Pembagian dataset dilakukan secara kronologis berurutan tanpa pengacakan masa depan (no future shuffling) menjadi data latih (70% / 34.785 candle), data validasi (15% / 7.450 candle), dan data uji independen out-of-sample (15% / 7.450 candle). Sebanyak 305 candle awal dialokasikan sebagai warm-up window indikator jangka panjang, serta 10 candle dipangkas sebagai boundary purging buffer antarsplit dari total 50.000 candle bar M15.")
    b.add_bullet("8.", "Evaluasi model difokuskan murni pada metrik data science dan evaluasi machine learning: Area Under the Receiver Operating Characteristic Curve (ROC-AUC), Logarithmic Loss (Log Loss), Brier Score, Precision, Recall, Macro F1-Score, dan Directional Accuracy. Analisis komparatif mencakup selective prediction with reject option, normalized relative feature gain, dan leave-one-domain-out ablation.")
    b.add_bullet("9.", "Model beroperasi dengan bobot beku (frozen static model) tanpa mekanisme retraining online adaptif selama masa pengujian out-of-sample guna menjamin integritas kausalitas dan keterulangan eksperimen ilmiah (reproducibility).")
    b.add_bullet("10.", "Penelitian tidak membahas perancangan eksekusi order transaksi perdagangan riil, penentuan ukuran lot, batas moneter Stop Loss atau Take Profit, trailing stop dinamis, Maximum Drawdown moneter, Profit Factor, maupun optimasi saldo portofolio finansial sebagai tujuan utama penelitian.")
    b.add_bullet("11.", "Lingkungan pengembangan perangkat lunak dibangun menggunakan bahasa pemrograman Python 3.13 dan pustaka ilmiah: LightGBM, XGBoost, scikit-learn, MetaTrader5 API, pandas, numpy, scipy, dan joblib.")

    # 1.4 Tujuan Penelitian
    b.add_h2("1.4 Tujuan Penelitian")
    b.add_p_no_indent("Tujuan penelitian disusun selaras dan isomorfis dengan rumusan masalah yang telah ditetapkan, yaitu:")
    b.add_bullet("1.", "Mengukur, menganalisis, dan mendokumentasikan kinerja klasifikasi model LightGBM Baseline dalam memprediksi arah pergerakan harga XAUUSD pada horizon 75 menit (T+5) menggunakan 65 fitur kanonikal multidomain yang dibangun secara kausal.")
    b.add_bullet("2.", "Mengukur dan mengevaluasi besarnya peningkatan kinerja klasifikasi yang dicapai melalui optimasi hyperparameter dan regularisasi defensif pada model LightGBM Tuned dibandingkan dengan LightGBM Baseline serta model benchmark (XGBoost dan Random Forest) pada data uji out-of-sample.")
    b.add_bullet("3.", "Menganalisis kontribusi relatif kelompok fitur intermarket DXY, makroekonomi struktur jangka panjang, dan multi-timeframe terhadap kinerja model LightGBM melalui analisis Normalized Relative Feature Gain dan pengujian Leave-One-Domain-Out Ablation.")

    # 1.5 Manfaat Penelitian
    b.add_h2("1.5 Manfaat Penelitian")
    b.add_p_no_indent("Penelitian ini diharapkan memberikan kontribusi nyata dari aspek teoretis maupun praktis:")
    b.add_bullet(
        "1. Manfaat Teoretis:",
        "Memberikan sumbangsih ilmiah dalam bidang Teknik Informatika, data science, dan financial machine learning terkait metodologi rekayasa fitur kausal yang bebas dari kebocoran data masa depan (zero lookahead bias), formalisasi matematis aksi harga mikrostruktur Smart Money Concepts (SMC) yang deterministik, formulasi klasifikasi probabilitas arah horizon diskrit T+5, serta penerapan selective prediction with reject option pada deret waktu berkadar derau tinggi."
    )
    b.add_bullet(
        "2. Manfaat Praktis:",
        "Menghasilkan kerangka arsitektur Sistem Pendukung Keputusan (Decision Support System) yang transparan, terkalibrasi, dan berbasis data ilmiah objektif, yang dapat dimanfaatkan oleh pengembang sistem kuantitatif, analis data finansial, dan peneliti komputasi pasar keuangan untuk memantau probabilitas arah pergerakan pasar secara presisi."
    )

    # 1.6 Tahapan Penelitian
    b.add_h2("1.6 Tahapan Penelitian")
    b.add_p(
        "Metodologi pelaksanaan penelitian mengadaptasi kerangka kerja standar industri Cross-Industry Standard Process for Data Mining (CRISP-DM) "
        "yang disesuaikan secara khusus untuk domain deret waktu finansial:"
    )
    b.add_bullet("1. Fase Pemahaman Masalah (Business & Research Understanding):", "Mengidentifikasi keterbatasan model regresi nominal dan kebocoran data pada literatur terdahulu, menetapkan target klasifikasi biner horizon 75 menit (T+5), serta merumuskan batasan penelitian murni pembelajaran mesin.")
    b.add_bullet("2. Fase Pemahaman Data (Data Understanding):", "Mengumpulkan data sekunder deret waktu historis tick dan candle level melalui antarmuka MetaTrader 5 API untuk instrumen XAUUSD (M15, H1, H4) dan Indeks Dolar AS (DXY M15) sebanyak 50.000 candle bar.")
    b.add_bullet("3. Fase Penyiapan Data (Data Preparation):", "Melakukan pra-pengolahan data, penyelarasan waktu intermarket berbasis forward fill tanpa backward fill, rekayasa 65 fitur kanonikal multidomain stasioner berbasis closed candle t-1 dan delayed confirmation t-2, pelabelan target T+5, pemisahan dataset kronologis (70:15:15), serta penegakan boundary purging buffer 10 bar antarsplit.")
    b.add_bullet("4. Fase Pemodelan (Modeling):", "Melatih model LightGBM Baseline menggunakan konfigurasi default, melakukan penyetelan hyperparameter defensif pada data validasi untuk membangun LightGBM Tuned, serta melatih model pembanding XGBoost dan Random Forest.")
    b.add_bullet("5. Fase Evaluasi (Evaluation):", "Mengevaluasi kinerja diskriminatif pada data uji out-of-sample menggunakan metrik klasifikasi statistik (ROC-AUC, Log Loss, Brier Score, Precision, Recall, Macro F1-Score), menguji kurva ambang keyakinan selektif (selective thresholding), serta melakukan analisis Normalized Relative Feature Gain dan Leave-One-Domain-Out Ablation.")
    b.add_bullet("6. Fase Penerapan & Pengujian Operasional (Deployment & Operational Testing):", "Membekukan bobot model (frozen model), mengintegrasikannya ke dalam skrip inferensi MetaTrader 5 Python API untuk pencatatan log keputusan real-time, serta memvalidasi inferensi deterministik sistem secara forward testing.")

    # 1.7 Sistematika Penulisan
    b.add_h2("1.7 Sistematika Penulisan")
    b.add_p_no_indent("Naskah skripsi ini disusun dalam lima bab dengan rincian isi sebagai berikut:")
    b.add_bullet("BAB I PENDAHULUAN:", "Memuat latar belakang masalah, rumusan masalah, batasan masalah, tujuan penelitian, manfaat penelitian, tahapan penelitian, dan sistematika penulisan naskah skripsi.")
    b.add_bullet("BAB II TINJAUAN PUSTAKA:", "Memuat kajian komprehensif landasan teori karakteristik deret waktu XAUUSD, transmisi intermarket DXY, analisis multi-timeframe, formalisasi matematis Smart Money Concepts, mitigasi lookahead bias, algoritma LightGBM, perbandingan XGBoost dan Random Forest, selective prediction with reject option, metrik evaluasi pembelajaran mesin, telaah 13 penelitian terdahulu, dan pemetaan posisi penelitian (research gaps).")
    b.add_bullet("BAB III METODE PENELITIAN:", "Memuat metodologi penelitian CRISP-DM, spesifikasi dataset, pra-pengolahan dan boundary purging, taksonomi 65 fitur kanonikal, formulasi target T+5, simulasi perhitungan manual rekayasa fitur langkah-demi-langkah, konfigurasi pemodelan Baseline dan Tuned, simulasi perhitungan inferensi prediksi LightGBM manual langkah-demi-langkah, metrik evaluasi data science, rancangan pengujian sistem, dan rancangan antarmuka monitoring.")
    b.add_bullet("BAB IV HASIL DAN PEMBAHASAN:", "Menyajikan hasil eksperimen empiris komparasi performa model Baseline, Tuned, dan Benchmark, evaluasi kurva selective thresholding, analisis feature gain, temuan uji ablasi domain, hasil pengujian sistem, serta pembahasan mendalam atas temuan komputasional yang diperoleh.")
    b.add_bullet("BAB V PENUTUP:", "Menyajikan kesimpulan komprehensif yang menjawab seluruh rumusan masalah penelitian secara tuntas serta saran-saran terarah bagi pengembangan riset ke depan.")

print("Modul Bab I Skripsi siap digunakan.")

