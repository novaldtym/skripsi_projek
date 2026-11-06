# -*- coding: utf-8 -*-
"""
Modul Konten Bab II Skripsi: TINJAUAN PUSTAKA
Penyusun: Nouval Ditya Maheswara (NIM: 123230165)
Informatika, UPN "Veteran" Yogyakarta
"""

import docx
from docx.shared import Inches, Pt

def add_bab2_to_doc(b):
    b.add_chapter_title("BAB II", "TINJAUAN PUSTAKA")

    # 2.1 XAUUSD & Karakteristik Deret Waktu Finansial
    b.add_h2("2.1 Emas Spot Dunia (XAUUSD) dan Karakteristik Deret Waktu Finansial")
    b.add_p(
        "Pasar komoditas emas spot terhadap Dolar Amerika Serikat (dikenal secara universal dengan simbol XAUUSD) merupakan "
        "instrumen derivatif keuangan berlikuiditas tinggi yang diperdagangkan secara terdesentralisasi (Over-the-Counter / OTC) "
        "selama 24 jam sehari, lima hari seminggu. Pergerakan harga emas digerakkan secara berkesinambungan melintasi empat sesi perdagangan "
        "utama dunia: Sesi Sydney, Tokyo (Asia), London (Eropa), dan New York (Amerika Serikat). Karakteristik likuiditas yang melimpah ini "
        "menjadikan XAUUSD sebagai instrumen lindung nilai (safe haven asset) terdepan di dunia dalam menghadapi ketidakpastian geopolitik "
        "dan lonjakan inflasi global."
    )
    b.add_p(
        "Secara ekonometrika dan komputasi deret waktu finansial (Financial Time Series), data harga pasar emas memiliki sifat fisik "
        "dan statistik yang sangat menantang bagi algoritma kecerdasan buatan, antara lain:"
    )
    b.add_bullet(
        "1. Ketakstasioneran (Non-Stationarity):",
        "Deret harga mentah P_t memiliki nilai rata-rata (mean) dan varians yang berubah secara konstan terhadap waktu, serta mengandung "
        "akar unit (unit root non-stationary I(1)). Penggunaan harga nominal mentah secara langsung ke dalam model machine learning "
        "dilarang secara ilmiah karena menyebabkan korelasi lancung (spurious correlation). Oleh karena itu, harga mentah wajib ditransformasikan "
        "ke dalam bentuk stasioner I(0), salah satunya melalui imbal hasil logaritmik (log return):"
    )
    b.add_equation_box(
        [
            ("R", True, False), ("t", True, True),
            (" = ln ( P", False), ("t", True, True), (" / P", False), ("t-1", True, True), (" ) = ln(P", False),
            ("t", True, True), (") - ln(P", False), ("t-1", True, True), (")", False)
        ],
        "2.1",
        [
            "R_t : imbal hasil logaritmik (log return) pada periode t",
            "P_t : harga penutupan instrumen pada periode observasi t",
            "P_(t-1) : harga penutupan instrumen pada periode observasi sebelumnya (t-1)"
        ]
    )
    b.add_bullet(
        "2. Rasio Sinyal terhadap Derau Rendah (Low Signal-to-Noise Ratio):",
        "Pada skala waktu intraday frekuensi menengah seperti timeframe 15 menit (M15), dinamika pergerakan harga didominasi oleh derau acak "
        "(random walk noise), pergeseran likuiditas sesaat, dan manipulasi spread broker. Pola pergerakan tren yang memiliki persistensi "
        "informasional hanya mencakup sebagian kecil dari keseluruhan data."
    )
    b.add_bullet(
        "3. Leptokurtik dan Penggumpalan Volatilitas (Fat Tails & Volatility Clustering):",
        "Distribusi imbal hasil harga emas tidak mengikuti distribusi normal Gauss baku, melainkan memiliki ekor tebal (fat tails) dengan nilai "
        "kurtosis tinggi (leptokurtic). Selain itu, pasar finansial memperlihatkan fenomena penggumpalan volatilitas (volatility clustering), "
        "di mana periode berfluktuasi tinggi cenderung diikuti oleh fluktuasi tinggi berikutnya, dan periode tenang diikuti ketenangan serupa (Mandelbrot, 1963)."
    )

    # 2.2 Transmisi Intermarket DXY
    b.add_h2("2.2 Transmisi Intermarket Indeks Dolar AS (DXY) dan Hubungan Keterbalikan Moneter")
    b.add_p(
        "Dalam sistem moneter internasional, komoditas emas dinilai secara universal dalam satuan mata uang Dolar Amerika Serikat (USD per troy ounce). "
        "Keterikatan moneter ini melahirkan prinsip transmisi intermarket mendasar, di mana pergerakan harga emas spot berkorelasi negatif kuat "
        "terhadap Indeks Dolar Amerika Serikat (DXY). Indeks DXY merupakan rata-rata geometris terbobot yang mengukur kekuatan relatif mata uang USD "
        "terhadap sekeranjang enam mata uang utama dunia: Euro (EUR, bobot 57.6%), Yen Jepang (JPY, 13.6%), Pound Sterling (GBP, 11.9%), "
        "Dolar Kanada (CAD, 9.1%), Krona Swedia (SEK, 4.2%), dan Franc Swiss (CHF, 3.6%)."
    )
    b.add_p(
        "Secara teoretis, apresiasi tajam DXY (dolar menguat) menyebabkan emas menjadi relatif lebih mahal bagi pemegang mata uang non-dolar, "
        "sehingga menekan permintaan emas global dan memicu penurunan harga XAUUSD. Sebaliknya, depresiasi DXY membuka ruang apresiasi "
        "bagi harga emas (Sayegh & Accary, 2026). Dalam konteks mikrostruktur likuiditas, ketidakselarasan pembentukan titik ekstrem harga "
        "antara XAUUSD dan DXY memunculkan fenomena divergensi institusional yang dikenal sebagai Smart Money Tool (SMT) Divergence. "
        "Sebagai contoh, apabila harga emas mencetak level terendah baru yang lebih rendah (lower low) sementara Indeks DXY gagal mencetak "
        "level tertinggi baru yang lebih tinggi (failure to make higher high), kondisi ini mengindikasikan ketidaksediaan pelaku institusional "
        "untuk terus membeli Dolar, sehingga membuka potensi pembalikan arah bullish yang sangat tajam pada instrumen emas."
    )

    # 2.3 Analisis Konteks Multi-Timeframe
    b.add_h2("2.3 Analisis Konteks Multi-Timeframe dan Teori Fraktal Pasar")
    b.add_p(
        "Pasar keuangan global beroperasi berdasarkan struktur geometri fraktal, di mana pola pergerakan harga pada kerangka waktu mikro "
        "(intraday) merupakan replika berskala kecil dari tren struktural pada kerangka waktu makro (Mandelbrot, 1997). "
        "Analisis deret waktu finansial yang mengisolasi observasi pada timeframe tunggal (single-timeframe M15) rentan terjebak dalam bias lokal "
        "(noise trap) karena tidak mempertimbangkan posisi harga terhadap benteng likuiditas pada kerangka waktu yang lebih tinggi."
    )
    b.add_p(
        "Penelitian ini menerapkan kerangka analisis multi-timeframe terpadu dengan mengekstraksi jangkar tren mayor dari kerangka waktu "
        "1 Jam (H1) dan 4 Jam (H4). Indikator Exponential Moving Average periode 50 (EMA 50) dan periode 200 (EMA 200) pada skala H1 dan H4 "
        "dihitung secara kausal untuk memetakan rezim pasar. Kondisi di mana harga penutupan berada di atas EMA 50 dan EMA 50 berada di atas EMA 200 "
        "pada skala H4 merepresentasikan rezim tren naik kuat (macro bullish regime), sehingga sinyal pembalikan arah minor pada kerangka waktu M15 "
        "dapat dikontekstualisasikan secara objektif oleh model machine learning."
    )

    # 2.4 Mikrostruktur SMC
    b.add_h2("2.4 Teori Mikrostruktur Pasar dan Smart Money Concepts (SMC) Kausal")
    b.add_p(
        "Paradigma Smart Money Concepts (SMC) dan Inner Circle Trader (ICT) mendalilkan bahwa fluktuasi harga di pasar keuangan modern "
        "tidak sepenuhnya berlangsung acak, melainkan dipandu oleh algoritma penyedia likuiditas antarbank (Interbank Price Delivery Algorithm / IPDA). "
        "Institusi keuangan berskala besar tidak dapat memasukkan volume transaksi ratusan ribu lot secara instan tanpa menggeser harga pasar "
        "secara drastis (market impact). Oleh sebab itu, institusi harus mengakumulasi atau mendistribusikan likuiditas secara bertahap pada area-area "
        "geometri tertentu. Dalam penelitian ini, konsep-konsep mikrostruktur SMC diformulasikan secara deterministik matematis ke dalam variabel komputasi:"
    )

    # 2.4.1 FVG
    b.add_h3("2.4.1 Fair Value Gap (FVG)")
    b.add_p(
        "Fair Value Gap merepresentasikan ketidakseimbangan likuiditas (price imbalance) dalam formasi tiga lilin berurutan di mana "
        "terdapat celah ruang kosong antara sumbu lilin pertama dan sumbu lilin ketiga akibat dorongan impulsif lilin kedua:"
    )
    b.add_equation_box(
        [
            ("FVG_Bull", True, False), ("t", True, True),
            (" = 1  jika  Low", False), ("t", True, True), (" > High", False), ("t-2", True, True),
            (" ;   0  lainnya", False)
        ],
        "2.2",
        ["FVG_Bull_t : indikator biner celah ketidakseimbangan pembelian (Bullish Imbalance)"]
    )
    b.add_equation_box(
        [
            ("FVG_Bear", True, False), ("t", True, True),
            (" = 1  jika  High", False), ("t", True, True), (" < Low", False), ("t-2", True, True),
            (" ;   0  lainnya", False)
        ],
        "2.3",
        ["FVG_Bear_t : indikator biner celah ketidakseimbangan penjualan (Bearish Imbalance)"]
    )

    # 2.4.2 Order Block
    b.add_h3("2.4.2 Order Block (OB) Kausal Berbasis Delayed Confirmation (t-2)")
    b.add_p(
        "Order Block merupakan zona harga konsolidasi terakhir sebelum terjadinya pergerakan harga impulsif berskala besar yang digerakkan "
        "oleh penempatan order institusional. Untuk mencegah bias kebocoran data masa depan, penelitian ini menetapkan protokol delayed confirmation "
        "dua candle (t-2). Sebuah Bullish Order Block hanya dinyatakan aktif dan valid pada lilin t apabila lilin t-2 merupakan lilin turun (bearish) "
        "yang diikuti oleh lilin impulsif naik pada lilin t dengan rentang tubuh melebihi ambang volatilitas rata-rata:"
    )
    b.add_equation_box(
        [
            ("OB_Bull", True, False), ("t", True, True),
            (" = 1  jika  (Close", False), ("t-2", True, True), (" < Open", False), ("t-2", True, True),
            (")  dan  (Close", False), ("t", True, True), (" > Open", False), ("t", True, True),
            (")  dan  (|Close", False), ("t", True, True), (" - Open", False), ("t", True, True),
            ("| \u2265 1.5 \u00d7 Mean_Body", False), ("20", True, True), (") ;   0  lainnya", False)
        ],
        "2.4",
        [
            "OB_Bull_t : indikator biner zona penumpukan order beli institusional kausal",
            "Mean_Body_20 : rata-rata ukuran absolut tubuh lilin selama 20 periode terakhir"
        ]
    )

    # 2.4.3 BOS & CHoCH
    b.add_h3("2.4.3 Break of Structure (BOS) dan Change of Character (CHoCH)")
    b.add_p(
        "Struktur pasar dipetakan melalui titik-titik ayunan ekstrem lokal (Swing High dan Swing Low) dalam jendela observasi 20 periode. "
        "Break of Structure (BOS) terjadi ketika harga penutupan menembus titik ayunan sebelumnya yang searah dengan tren utama, mengindikasikan "
        "kelanjutan tren (trend continuation). Sementara itu, Change of Character (CHoCH) menandai fase awal pembalikan arah struktural ketika "
        "harga menembus titik ayunan yang berlawanan dengan arah momentum historis."
    )

    # 2.4.4 Liquidity Sweep
    b.add_h3("2.4.4 Perburuan Likuiditas (Liquidity Sweep / Stop Hunt)")
    b.add_p(
        "Perburuan likuiditas terjadi ketika harga bergerak menembus level tertinggi atau terendah sebelumnya melalui sumbu lilin (wick) "
        "untuk memicu order stop-loss pelaku pasar ritel dan mengaktifkan likuiditas pesanan beli/jual tertunda (breakout orders). Namun, sebelum lilin ditutup, "
        "harga ditarik kembali ke dalam rentang sebelumnya sehingga harga penutupan tetap berada di bawah level penembusan. Peristiwa ini "
        "merepresentasikan penolakan harga semu (false breakout) dan mengindikasikan potensi pembalikan arah harga yang segera."
    )

    # 2.5 Lookahead Bias & Purging
    b.add_h2("2.5 Kebocoran Data Masa Depan (Lookahead Bias & Data Leakage) dan Protokol Boundary Purging")
    b.add_p(
        "Lookahead bias (dikenal pula sebagai data leakage atau peeking bias) merupakan kecacatan metodologis paling fatal dalam pemodelan "
        "deret waktu finansial, di mana informasi masa depan (t+n) secara tidak sengaja terintegrasi ke dalam komputasi matriks fitur pada waktu t "
        "(L\u00f3pez de Prado, 2018). Fenomena ini menyebabkan model menghasilkan skor akurasi in-sample yang luar biasa tinggi (sering kali >80%), "
        "namun mengalami kegagalan total saat diuji pada data riil out-of-sample karena informasi masa depan tersebut mustahil tersedia di dunia nyata."
    )
    b.add_p(
        "Dalam tugas klasifikasi dengan horizon multi-langkah ke depan (horizon T+5), label target observasi t dihitung berdasarkan harga penutupan pada t+5. "
        "Kondisi ini menimbulkan tumpang tindih informasional pada batas pemisahan partisi data latih dan data uji (boundary overlap). Guna menjamin "
        "zero lookahead bias secara matematis, penelitian ini menerapkan protokol Boundary Purging, yakni memangkas seluruh sampel observasi yang berada "
        "dalam rentang jendela horizon prediksi H pada batas partisi pemisahan data:"
    )
    b.add_equation_box(
        [
            ("Purge_Set = { i  |  t", False), ("split", True, True), (" - H \u2264 i \u2264 t", False),
            ("split", True, True), (" + H }", False)
        ],
        "2.5",
        [
            "t_split : indeks titik pemisahan kronologis antarsplit data",
            "H : lebar horizon target peramalan (H = 5 candle bar / 75 menit)"
        ]
    )

    # 2.6 Formulasi Masalah
    b.add_h2("2.6 Formulasi Masalah: Klasifikasi Biner Probabilitas Arah Diskrit (T+5) versus Ilusi Regresi Nominal")
    b.add_p(
        "Sebagian besar literatur peramalan harga pasar keuangan memperlakukan tugas prediksi sebagai regresi nilai kontinu untuk memproyeksikan "
        "harga nominal penutupan satu lilin ke depan (Close_(t+1)). Secara matematis, regresi nominal melatih model untuk meminimalkan fungsi kerugian "
        "Mean Squared Error (MSE):"
    )
    b.add_p(
        "min \u03a3 [ P_(t+1) - P_hat_(t+1) ]^2"
    )
    b.add_p(
        "Pada data deret waktu finansial yang bersifat non-stasioner, formulasi regresi nominal menderita fenomena persistensi lag (lagged persistence). "
        "Karena harga pada t+1 berada sangat dekat dengan harga pada t, model regresi yang minim optimasi cukup mengeluarkan prediksi P_hat_(t+1) = P_t "
        "untuk meraih nilai koefisien determinasi R^2 yang sangat tinggi (>0.98) dan nilai Mean Absolute Percentage Error (MAPE) yang sangat kecil (<0.5%). "
        "Namun, model tersebut sesungguhnya tidak memiliki kapabilitas prediktif apa pun terhadap pembalikan arah pasar, melainkan hanya membuntuti "
        "harga kemarin (lag-1 persistence illusion) dan selalu terlambat saat terjadi volatilitas tinggi."
    )
    b.add_p(
        "Bertolak belakang dengan regresi nominal, tindakan operasional di pasar finansial bersifat diskrit: pasar hanya dapat bergerak naik atau turun. "
        "Oleh karena itu, penelitian ini memformulasikan peramalan secara murni ke dalam tugas klasifikasi biner probabilitas arah pergerakan harga "
        "pada horizon terstandardisasi 75 menit (lima candle bar M15 / T+5):"
    )
    b.add_equation_box(
        [
            ("Y", True, False), ("t", True, True),
            (" = 1  jika  Close", False), ("t+5", True, True), (" > Close", False), ("t", True, True),
            (" ;   0  jika  Close", False), ("t+5", True, True), (" \u2264 Close", False), ("t", True, True)
        ],
        "2.6",
        [
            "Y_t : variabel dependen target klasifikasi biner pada waktu t",
            "Close_t : harga penutupan lilin pada waktu t",
            "Close_(t+5) : harga penutupan lilin 5 periode (75 menit) ke depan",
            "Nilai 1 : apresiasi arah harga (Arah Naik / Bullish)",
            "Nilai 0 : depresiasi atau stagnansi arah harga (Arah Turun / Bearish)"
        ]
    )

    # 2.7 Algoritma Pohon & LightGBM
    b.add_h2("2.7 Algoritma Pohon Keputusan dan Ensemble Learning")
    b.add_p(
        "Algoritma berbasis pohon keputusan (Decision Trees) dan metode ansambel boosting merupakan standar industri terdepan dalam pemodelan data tabular "
        "berdimensi tinggi. Dibandingkan jaringan saraf tiruan (Deep Learning) yang membutuhkan komputasi masif dan rentan mengalami memorisasi derau (overfitting) "
        "pada data tabular berderau tinggi, model pohon keputusan memiliki invariansi alami terhadap transformasi monotonik fitur dan mampu memodelkan "
        "interaksi non-linear kompleks secara efisien."
    )

    # 2.7.1 LightGBM Detail
    b.add_h3("2.7.1 Light Gradient Boosting Machine (LightGBM)")
    b.add_p(
        "LightGBM adalah kerangka kerja Gradient Boosting Decision Tree (GBDT) open-source berkinerja tinggi yang dikembangkan oleh Microsoft Research "
        "(Ke et al., 2017). Secara matematis, proses boosting membangun ansambel aditif K pohon regresi f_k(x) guna meminimalkan fungsi kerugian "
        "logaritmik ter-regularisasi:"
    )
    b.add_equation_box(
        [
            ("L", True, False), ("(t)", False, True),
            (" = \u2211 l( y", False), ("i", True, True), (", y_hat", False), ("i", True, True),
            ("(t-1)", False, True), (" + f", False), ("t", True, True), ("(x", False), ("i", True, True),
            (") ) + \u03a9( f", False), ("t", True, True), (")", False)
        ],
        "2.7",
        [
            "L^(t) : fungsi tujuan (objective loss function) pada iterasi boosting ke-t",
            "l(y_i, y_hat_i) : fungsi kerugian logaritmik (binary log-loss)",
            "Omega(f_t) : suku penalti regularisasi kompleksitas pohon"
        ]
    )
    b.add_p("Penalti regularisasi pohon Omega(f_t) diformulasikan untuk mengendalikan jumlah daun T dan bobot daun w:")
    b.add_equation_box(
        [
            ("\u03a9( f", False), ("t", True, True), (") = \u03b3 T + \u00bd \u03bb \u2211 w", False),
            ("j", True, True), ("\u00b2 + \u03b1 \u2211 |w", False), ("j", True, True), ("|", False)
        ],
        "2.8",
        [
            "T : total jumlah daun dalam satu pohon keputusan",
            "w_j : nilai bobot prediksi pada daun ke-j",
            "gamma, lambda, alpha : parameter regularisasi penalti pemisahan, penalti L2, dan penalti L1"
        ]
    )
    b.add_p("Melalui pendekatan aproksimasi deret Taylor orde kedua, fungsi tujuan disederhanakan menjadi:")
    b.add_equation_box(
        [
            ("L", True, False), ("(t)", False, True),
            (" \u2248 \u2211 [ g", False), ("i", True, True), (" f", False), ("t", True, True),
            ("(x", False), ("i", True, True), (") + \u00bd h", False), ("i", True, True),
            (" f", False), ("t", True, True), ("\u00b2(x", False), ("i", True, True),
            (") ] + \u03a9( f", False), ("t", True, True), (")", False)
        ],
        "2.9",
        [
            "g_i : gradien turunan pertama fungsi kerugian terhadap prediksi sebelumnya",
            "h_i : turunan kedua (Hessian) fungsi kerugian terhadap prediksi sebelumnya"
        ]
    )
    b.add_p("Untuk fungsi kerugian klasifikasi biner cross-entropy, nilai gradien g_i dan Hessian h_i dihitung secara analitik sebagai:")
    b.add_equation_box(
        [("g", True, False), ("i", True, True), (" = p", False), ("i", True, True), (" - y", False), ("i", True, True)],
        "2.10",
        ["p_i : estimasi probabilitas sigmoid model pada sampel ke-i, y_i : label aktual {0, 1}"]
    )
    b.add_equation_box(
        [("h", True, False), ("i", True, True), (" = p", False), ("i", True, True), (" ( 1 - p", False), ("i", True, True), (" )", False)],
        "2.11",
        ["h_i : bobot kelengkungan Hessian yang merepresentasikan varians estimasi"]
    )
    b.add_p("Berdasarkan gradien dan Hessian tersebut, nilai bobot daun optimal w_j* dan penurunan kerugian pemisahan daun (Split Gain G) dihitung:")
    b.add_equation_box(
        [
            ("w", True, False), ("j", True, True), ("* = - [ \u2211 g", False), ("i", True, True),
            (" ] / [ \u2211 h", False), ("i", True, True), (" + \u03bb ]", False)
        ],
        "2.12",
        ["w_j* : nilai skor prediksi optimal yang ditetapkan pada simpul daun j"]
    )
    b.add_equation_box(
        [
            ("G = \u00bd [ ( \u2211 g", False), ("L", True, True), (")\u00b2 / ( \u2211 h", False), ("L", True, True),
            (" + \u03bb ) + ( \u2211 g", False), ("R", True, True), (")\u00b2 / ( \u2211 h", False), ("R", True, True),
            (" + \u03bb ) - ( \u2211 g", False), ("I", True, True), (")\u00b2 / ( \u2211 h", False), ("I", True, True),
            (" + \u03bb ) ] - \u03b3", False)
        ],
        "2.13",
        [
            "G : perolehan informasi (split gain) dari pembelahan simpul",
            "Index L, R, I : himpunan sampel anak kiri, anak kanan, dan simpul induk"
        ]
    )
    b.add_p(
        "Keunggulan efisiensi komputasi LightGBM dibandingkan algoritma boosting konvensional bertumpu pada dua teknik terobosan: "
        "(1) Gradient-based One-Side Sampling (GOSS), yang mempertahankan seluruh sampel bergradien besar dan melakukan penarikan sampel acak terbobot "
        "terhadap sampel bergradien kecil; serta (2) Exclusive Feature Bundling (EFB), yang menggabungkan fitur-fitur eksklusif yang jarang bernilai tidak-nol "
        "bersamaan ke dalam satu bundel fitur terpadu, mereduksi kompleksitas pencarian titik pisah secara dramatis."
    )

    # 2.7.2 Baseline vs Tuned
    b.add_h3("2.7.2 LightGBM Baseline versus LightGBM Tuned (In-Model Regularization)")
    b.add_p(
        "Penelitian ini membandingkan kinerja model LightGBM dalam dua konfigurasi sistematis: "
        "(1) LightGBM Baseline, yakni model yang dilatih menggunakan konfigurasi hyperparameter bawaan tanpa modifikasi kedalaman maupun regularisasi; serta "
        "(2) LightGBM Tuned, yakni model yang dikonfigurasi melalui penyetelan defensif ketat pada data validasi dengan membatasi jumlah daun (num_leaves = 24), "
        "kedalaman pohon (max_depth = 5), ukuran sampel minimum per daun (min_child_samples = 50), serta penalti regularisasi L1 dan L2 (reg_alpha = 0.1, reg_lambda = 1.0). "
        "Pembatasan arsitektur ini memaksa pohon keputusan untuk mempelajari pola kausal global dan menolak memorisasi fluktuasi derau lokal."
    )

    # 2.7.3 Benchmark Models
    b.add_h3("2.7.3 Model Pembanding: XGBoost dan Random Forest")
    b.add_p(
        "Sebagai tolok ukur komparatif ilmiah (benchmarking), dibangun dua model pohon keputusan ansambel terkemuka lainnya: "
        "(1) Extreme Gradient Boosting (XGBoost) (Chen & Guestrin, 2016), yang menerapkan paradigma boosting berbasis skema pertumbuhan pohon level-wise "
        "dan pemangkasan simpul (pruning) konservatif; serta (2) Random Forest (Breiman, 2001), yang menerapkan paradigma bagging dengan membangun ratusan "
        "pohon keputusan acak secara independen melalui pencuplikan bootstrap dan pemungutan suara rata-rata probabilitas."
    )

    # 2.8 Selective Prediction with Reject Option
    b.add_h2("2.8 Prediksi Selektif dengan Opsi Tolak (Selective Prediction with Reject Option)")
    b.add_p(
        "Dalam klasifikasi machine learning standar, prediksi ditentukan oleh ambang batas simetris 0.50 (arg max P(Y=1) > 0.50). Namun pada deret waktu finansial, "
        "pasar kerap berada dalam fase konsolidasi acak di mana estimasi probabilitas berada di sekitar rentang netral 0.51-0.54. Memaksakan prediksi pada kondisi ini "
        "mengakibatkan penurunan drastis pada keandalan sistem. Oleh karena itu, penelitian ini menerapkan Selective Prediction with Reject Option (L\u00f3pez de Prado, 2018; Geifman & El-Yaniv, 2017)."
    )
    b.add_p(
        "Skor logit mentah dari ansambel LightGBM F(x) ditransformasikan menjadi probabilitas posterior kontinu melalui fungsi Sigmoid:"
    )
    b.add_equation_box(
        [
            ("P( Y = 1 | x ) = \u03c3( F(x) ) = 1 / [ 1 + e", False), ("-F(x)", False, False, True), (" ]", False)
        ],
        "2.14",
        ["P(Y=1 | x) : estimasi probabilitas posterior terjadinya kenaikan harga (Bullish)"]
    )
    b.add_p("Fungsi keputusan selektif dengan opsi tolak didefinisikan terhadap ambang batas keyakinan tau in [0.50, 0.80]:")
    b.add_equation_box(
        [
            ("c_hat(x) = { 1, jika P(Y=1|x) \u2265 \u03c4 ;  0, jika P(Y=0|x) \u2265 \u03c4 ;  Reject, jika max(P, 1-P) < \u03c4 }", False)
        ],
        "2.15",
        [
            "c_hat(x) : keputusan prediksi akhir model",
            "tau : ambang batas keyakinan minimum (selective confidence threshold)",
            "Reject : opsi penolakan / abstain (STANDBY) untuk menghindari derau pasar acak"
        ]
    )

    # 2.9 Metrik Evaluasi Data Science
    b.add_h2("2.9 Metrik Evaluasi Pembelajaran Mesin Data Science Murni")
    b.add_p(
        "Evaluasi kinerja model difokuskan secara murni pada metrik evaluasi machine learning dan data science tabular berstandar internasional:"
    )
    b.add_bullet("1. Akurasi (Accuracy):", "Proporsi total prediksi benar terhadap keseluruhan sampel data uji:")
    b.add_equation_box([("Akurasi = ( TP + TN ) / ( TP + TN + FP + FN )", False)], "2.16")
    b.add_bullet("2. Presisi (Precision):", "Ketepatan model saat memprediksi arah kenaikan harga:")
    b.add_equation_box([("Presisi = TP / ( TP + FP )", False)], "2.17")
    b.add_bullet("3. Recall (Sensitivitas):", "Kemampuan model menjaring seluruh peluang kenaikan harga aktual:")
    b.add_equation_box([("Recall = TP / ( TP + FN )", False)], "2.18")
    b.add_bullet("4. Macro F1-Score:", "Rata-rata harmonis antara Presisi dan Recall berbobot seimbang:")
    b.add_equation_box([("F1_Macro = 2 \u00d7 ( Presisi \u00d7 Recall ) / ( Presisi + Recall )", False)], "2.19")
    b.add_bullet("5. Logarithmic Loss (Log Loss):", "Penalti matematis terhadap ketidakpastian kalibrasi probabilitas:")
    b.add_equation_box(
        [
            ("LogLoss = - 1/N \u2211 [ y", False), ("i", True, True), (" ln(p", False), ("i", True, True),
            (") + (1 - y", False), ("i", True, True), (") ln(1 - p", False), ("i", True, True), (") ]", False)
        ],
        "2.20"
    )
    b.add_bullet("6. Brier Score:", "Kuadrat rata-rata selisih antara probabilitas terkalibrasi terhadap label biner riil:")
    b.add_equation_box(
        [
            ("Brier = 1/N \u2211 ( p", False), ("i", True, True), (" - y", False), ("i", True, True), (")\u00b2", False)
        ],
        "2.21"
    )
    b.add_bullet("7. ROC-AUC:", "Luas area di bawah kurva karakteristik operasi penerima untuk mengukur daya pisah model:")
    b.add_equation_box(
        [
            ("ROC_AUC = [ \u2211 rank(p", False), ("i", True, True), (") - n", False), ("pos", True, True),
            ("(n", False), ("pos", True, True), (" + 1)/2 ] / [ n", False), ("pos", True, True),
            (" \u00d7 n", False), ("neg", True, True), (" ]", False)
        ],
        "2.22"
    )

    # 2.10 Feature Gain & Ablasi
    b.add_h2("2.10 Analisis Atribusi Fitur: Normalized Relative Feature Gain dan Leave-One-Domain-Out Ablation")
    b.add_p(
        "Guna membedah transparansi kotak hitam (black-box) model pembelajaran mesin, penelitian ini menghitung atribusi kontribusi fitur "
        "berdasarkan Normalized Relative Feature Gain. Nilai ini mengukur akumulasi total penurunan fungsi kerugian (split gain) yang disumbangkan "
        "oleh fitur f di seluruh simpul pemisahan pohon dibagi dengan total split gain seluruh fitur:"
    )
    b.add_equation_box(
        [
            ("Gain_norm(f) = [ \u2211 \u0394L", False), ("t", True, True), (" ] / [ \u2211 \u0394L", False),
            ("total", True, True), (" ] \u00d7 100%", False)
        ],
        "2.23",
        ["Delta L_t : penurunan nilai fungsi kerugian (gain) saat fitur f dipilih sebagai variabel pemisah"]
    )
    b.add_p(
        "Di samping analisis feature gain, dilakukan pengujian Leave-One-Domain-Out Ablation, di mana masing-masing kelompok domain fitur "
        "(Intermarket DXY, Struktur Makroekonomi, atau Multi-Timeframe) dihilangkan secara bergantian dari dataset pelatihan guna membuktikan "
        "signifikansi empiris setiap domain terhadap stabilitas metrik ROC-AUC dan Log Loss."
    )

    # 2.11 MT5 API
    b.add_h2("2.11 Integrasi Inferensi API MetaTrader 5 (MT5 Python API) untuk Pencatatan Operasional")
    b.add_p(
        "MetaTrader 5 (MT5) merupakan terminal transaksi finansial multi-aset standar global. Ketersediaan pustaka resmi Python MetaTrader5 "
        "memungkinkan integrasi langsung antara pipeline kecerdasan buatan berbasis Python dan terminal pasar live. Sistem memanfaatkan fungsi "
        "penarikan candle sinkron (copy_rates_from_pos) untuk mengekstrak 65 fitur kanonikal secara real-time pada closed candle M15, melakukan inferensi "
        "LightGBM beku (frozen model), dan mencatat seluruh distribusi probabilitas ke dalam file log transaksi operasional secara deterministik."
    )

    # 2.12 Penelitian Terdahulu
    b.add_h2("2.12 Penelitian Terdahulu dan Posisi Penelitian")
    b.add_p(
        "Tinjauan kritis terhadap literatur ilmiah bereputasi internasional dalam domain peramalan harga finansial dan machine learning "
        "dipetakan pada Tabel 2.1. Matriks perbandingan ini menelaah secara objektif instrumen yang diteliti, algoritma yang digunakan, dimensi fitur, "
        "metrik evaluasi, serta kelemahan metodologis yang ditinggalkan untuk diselesaikan oleh penelitian ini."
    )

    # Tabel 2.1 Matriks Komparasi 13 Penelitian Terdahulu
    t21_data = [
        ["No", "Peneliti & Tahun", "Instrumen & Skala", "Algoritma", "Dimensi Fitur", "Metrik & Hasil", "Kelemahan Metodologis & Kesenjangan Riset"],
        ["1", "Sayegh & Accary (2026)", "XAUUSD Intraday", "Analisis Korelasi Intermarket DXY", "Fitur Regresi DXY Linear", "R = -0.74 korelasi negatif", "Hanya analisis statistik linear statis; tidak memodelkan interaksi non-linear dan tidak ada arsitektur ML."],
        ["2", "Li (2023)", "XAUUSD Daily", "LSTM & BiLSTM", "12 Indikator Teknikal Tunggal", "RMSE: 14.21, R^2: 0.91", "Regresi harga nominal tunggal (spurious regression); menderita persistensi lag dan tidak ada evaluasi horizon intraday."],
        ["3", "Nasrul et al. (2026)", "Forex & Emas M15", "Random Forest & SVM", "20 Indikator Klasik (RSI, MACD)", "Akurasi: 56.4%, F1: 0.54", "Mengabaikan transmisi intermarket DXY dan makroekonomi; fitur lagging memicu whipsaw pada konsolidasi."],
        ["4", "Gono et al. (2023)", "Komoditas Emas H1", "XGBoost & CatBoost", "18 Fitur OHLCV Mentah", "ROC-AUC: 0.582, Acc: 54.8%", "Menggunakan harga nominal mentah yang melanggar stasioneritas; tidak ada penanganan boundary purging antarsplit."],
        ["5", "López de Prado (2018)", "Ekuitas & Berjangka S&P 500", "Ensemble Tree & Purged CV", "Fitur Mikrostruktur Finansial", "Sharpe Ratio & Purged AUC", "Fokus metodologi kuantitatif umum; tidak mengkaji pasar komoditas XAUUSD maupun formalisasi SMC."],
        ["6", "Ke et al. (2017)", "Tabular Benchmark Microsoft", "LightGBM (GOSS & EFB)", "Tabular Berdimensi Tinggi", "Speed 20x vs XGBoost, AUC setara", "Kajian komputasi data mining umum; belum diterapkan pada domain deret waktu finansial berkadar derau tinggi."],
        ["7", "Fischer & Krauss (2018)", "S&P 500 Deret Waktu", "Deep LSTM Networks", "Lagged Returns Multi-aset", "Directional Acc: 54.3%", "Komputasi sangat lambat; model rentan overfitting pada derau tabular dan tidak mampu menjelaskan atribusi fitur."],
        ["8", "Gu, Kelly, & Xiu (2020)", "Pasar Modal AS (Empirical Asset Pricing)", "GBDT, Random Forest, NN", "900+ Karakteristik Finansial", "R^2 OOS: GBDT unggul atas Linear", "Fokus pada return saham individual skala bulanan; tidak mengkaji dinamika mikrostruktur intraday komoditas emas."],
        ["9", "Sezer et al. (2020)", "Survei Global Financial ML", "Review Komparatif 150+ Paper", "Deep Learning vs Tree Models", "Sintesis Literatur Keuangan", "Menemukan mayoritas literatur menderita data leakage, lookahead bias, dan ketiadaan validasi out-of-sample murni."],
        ["10", "Zhang et al. (2021)", "Forex EURUSD M15", "CNN-Attention & GRU", "Fitur Matriks Candlestick 2D", "Akurasi: 58.1%", "Arsitektur kompleks sulit direproduksi; tidak mempertimbangkan hubungan intermarket dan tidak ada opsi reject."],
        ["11", "Chen & Guestrin (2016)", "Benchmark Kaggle & Tabular", "XGBoost Regularized", "Fitur Tabular Multi-domain", "Akurasi & Split Gain Unggul", "Pohon level-wise memakan memori besar dan waktu komputasi pelatihan jauh lebih lambat dibanding LightGBM."],
        ["12", "Arévalo et al. (2017)", "Indeks Saham Intraday", "Dynamic Neural Network", "Osilator Momentum Klasik", "Profitabilitas Backtest Statis", "Mencampuradukkan inferensi model dengan aturan simulasi perdagangan tanpa memisahkan evaluasi data science murni."],
        ["13", "Patel et al. (2015)", "Saham & Derivatif India", "SVM, Random Forest, ANN", "10 Indikator Teknikal Standar", "Akurasi: 58% - 61%", "Uji coba terbatas pada single-asset; tidak menguji ketahanan model pada data out-of-sample lintas rezim volatilitas."],
        ["14", "Penelitian Ini (2026)", "XAUUSD M15 (50.000 Candle)", "LightGBM Baseline vs Tuned", "Master 65 Fitur Kanonikal Multidomain", "ROC-AUC, Log Loss, Brier, F1, Selective Prediction", "Solusi Terpadu: 65 fitur stasioner bebas leakage (closed candle t-1, OB t-2), boundary purging, intermarket DXY, MTF H1/H4, makro, dan selective reject option."]
    ]

    col_w21 = [Inches(0.30), Inches(1.05), Inches(0.85), Inches(0.85), Inches(0.80), Inches(0.80), Inches(0.85)]
    b.add_table_custom(t21_data, col_w21, "Tabel 2.1 Matriks Komparasi Penelitian Terdahulu (State-of-the-Art) dan Posisi Penelitian")

    b.add_h3("2.12.2 Analisis Kesenjangan Riset (Research Gaps)")
    b.add_p(
        "Berdasarkan pemetaan matriks komparasi pada Tabel 2.1, teridentifikasi empat kesenjangan penelitian mendasar yang menjadi pijakan kokoh penelitian ini:"
    )
    b.add_bullet(
        "1. Kesenjangan Formulasi Masalah (Regresi Nominal vs Klasifikasi Probabilitas Diskrit):",
        "Penelitian terdahulu terjebak dalam regresi harga nominal yang rentan terhadap fenomena lagged persistence semu. Penelitian ini memformulasikan "
        "tugas peramalan secara murni ke dalam klasifikasi biner probabilitas arah pada horizon 75 menit (T+5)."
    )
    b.add_bullet(
        "2. Kesenjangan Integritas Temporal dan Kebocoran Data (Lookahead Bias):",
        "Banyak penelitian mengalami kebocoran data akibat penggunaan harga candle berjalan (intra-bar leakage) atau pelabelan struktur retroaktif. "
        "Penelitian ini menerapkan protokol kausal mutlak: closed candle t-1, delayed confirmation t-2 pada Order Block, causal forward fill pada DXY, "
        "serta penegakan boundary purging buffer 10 bar antarsplit."
    )
    b.add_bullet(
        "3. Kesenjangan Dimensi Fitur Multidomain (Isolasi Aset Tunggal):",
        "Mayoritas literatur hanya memanfaatkan data internal XAUUSD secara terisolasi. Penelitian ini mengintegrasikan 65 fitur prediktif multidomain "
        "yang memadukan geometri candlestick, SMC kausal deterministik, transmisi intermarket DXY (13 fitur), konteks multi-timeframe H1 & H4 (6 fitur), "
        "dan struktur jangka panjang makroekonomi (5 fitur) yang seluruhnya bersifat stasioner."
    )
    b.add_bullet(
        "4. Kesenjangan Evaluasi Probabilitas dan Opsi Tolak (Reject Option):",
        "Evaluasi konvensional mengabaikan kalibrasi probabilitas dan memaksakan prediksi pada ambang 0.50. Penelitian ini menerapkan Selective Prediction "
        "with Reject Option untuk memvalidasi peningkatan presisi model pada berbagai tingkat ambang keyakinan selektif tau in [0.50, 0.80]."
    )

print("Modul Bab II Skripsi siap digunakan.")
