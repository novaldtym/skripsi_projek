# -*- coding: utf-8 -*-
"""
Modul Konten Bab III Skripsi: METODE PENELITIAN
Penyusun: Nouval Ditya Maheswara (NIM: 123230165)
Informatika, UPN "Veteran" Yogyakarta
"""

import docx
from docx.shared import Inches, Pt

def add_bab3_to_doc(b):
    b.add_chapter_title("BAB III", "METODE PENELITIAN")

    # 3.1 Kerangka Kerja Penelitian (CRISP-DM)
    b.add_h2("3.1 Kerangka Kerja Penelitian")
    b.add_p(
        "Penelitian ini dilaksanakan dengan mengadopsi kerangka kerja standar industri Cross-Industry Standard Process for Data Mining (CRISP-DM) "
        "yang diadaptasi secara khusus untuk domain komputasi finansial dan pemodelan deret waktu kausal. Kerangka kerja CRISP-DM menyediakan alur "
        "penelitian yang terstruktur, berulang (iterative), dan terukur secara ilmiah, yang mencakup enam fase operasional:"
    )
    b.add_bullet(
        "1. Fase Pemahaman Masalah (Business & Research Understanding):",
        "Menganalisis karakteristik non-stasioner dan kerapatan derau tinggi pada instrumen XAUUSD, mengidentifikasi kelemahan mendasar model regresi "
        "nominal (lagged persistence), merumuskan horizon prediksi diskrit terstandardisasi 75 menit (lima candle bar / T+5), serta membatasi ruang lingkup "
        "penelitian murni pada evaluasi data science machine learning."
    )
    b.add_bullet(
        "2. Fase Pemahaman dan Pengumpulan Data (Data Understanding & Collection):",
        "Mengumpulkan data sekunder deret waktu historis tick dan candle level melalui antarmuka resmi MetaTrader 5 Python API untuk pasangan instrumen "
        "XAUUSD (timeframe M15, H1, H4) dan Indeks Dolar AS (DXY M15) sebanyak 50.000 candle bar berurutan waktu."
    )
    b.add_bullet(
        "3. Fase Pra-pengolahan Data & Rekayasa Fitur (Data Preparation & Feature Engineering):",
        "Membersihkan data anomali, melakukan penyelarasan waktu intermarket berbasis forward fill (ffill) tanpa backward fill, merekayasa 65 fitur kanonikal "
        "multidomain stasioner berbasis closed candle t-1 dan delayed confirmation t-2, menyusun variabel target biner arah pergerakan harga T+5, "
        "membagi dataset secara kronologis (70:15:15), serta menerapkan pemotongan batas partisi (boundary purging) sebesar 10 candle bar antarsplit."
    )
    b.add_bullet(
        "4. Fase Pemodelan (Modeling & Hyperparameter Tuning):",
        "Melatih model klasifikasi LightGBM Baseline menggunakan konfigurasi default bawaan, melakukan penyetelan hyperparameter defensif dan regularisasi "
        "pada data validasi untuk menghasilkan model LightGBM Tuned, serta melatih model pembanding benchmark (XGBoost dan Random Forest) pada kondisi eksperimen yang setara."
    )
    b.add_bullet(
        "5. Fase Evaluasi (Evaluation):",
        "Mengukur performa generalisasi model pada data uji independen out-of-sample menggunakan metrik klasifikasi statistik (ROC-AUC, Log Loss, Brier Score, "
        "Precision, Recall, Macro F1-Score), menganalisis kurva selective prediction with reject option pada rentang ambang keyakinan tau in [0.50, 0.80], "
        "menghitung atribusi informasi melalui Normalized Relative Feature Gain, serta melaksanakan uji ablasi Leave-One-Domain-Out."
    )
    b.add_bullet(
        "6. Fase Penerapan & Pengujian Operasional (Deployment & Operational Testing):",
        "Membekukan bobot model terbaik (v5.2 Frozen Protocol), mengintegrasikannya ke dalam modul inferensi real-time via MetaTrader 5 API untuk mencatat log "
        "prediksi forward testing operasional, serta melakukan pengujian fungsionalitas blackbox sistem."
    )

    # 3.2 Pengumpulan Data
    b.add_h2("3.2 Pengumpulan Data (Data Collection)")
    b.add_h3("3.2.1 Instrumen dan Sumber Data Deret Waktu Finansial")
    b.add_p(
        "Dataset deret waktu finansial dihimpun secara otomatis melalui terminal perdagangan MetaTrader 5 yang terhubung ke server live broker Exness "
        "menggunakan pustaka Python MetaTrader5. Dataset mencakup empat rangkaian data terpadu:"
    )
    b.add_bullet("1. XAUUSD Timeframe M15 (Primary Timeframe):", "Sebanyak 50.000 candle bar M15 (mencakup sekitar dua tahun perdagangan aktif 2024-2026). Setiap candle memuat atribut Open, High, Low, Close, Tick Volume, Spread, dan Timestamp Unix.")
    b.add_bullet("2. XAUUSD Timeframe H1 (Intermediate Context):", "Sebanyak 10.000 candle bar H1 yang ditarik sinkron untuk mengekstrak indikator tren per jam (EMA 50 H1).")
    b.add_bullet("3. XAUUSD Timeframe H4 (Macro Structural Context):", "Sebanyak 5.000 candle bar H4 yang ditarik sinkron untuk mengekstrak jangkar tren makro harian (EMA 50 H4 dan EMA 200 H4).")
    b.add_bullet("4. Indeks Dolar Amerika Serikat (DXY M15):", "Sebanyak 50.000 candle bar M15 instrumen Indeks Dolar AS yang tersinkronisasi pada zona waktu broker yang sama.")

    b.add_h3("3.2.2 Proksi Struktur Makroekonomi Berbasis Kalender Siklus")
    b.add_p(
        "Guna merefleksikan rezim volatilitas makroekonomi tanpa menimbulkan kebocoran data (leakage), informasi rilis berita ekonomi global tidak dimasukkan "
        "sebagai angka aktual deviasi konsensus, melainkan diklasifikasikan sebagai Calendar-Based Macro-Event Proxy (proksi berbasis penanggalan siklus kalender):"
    )
    b.add_bullet("1. Is_NFP_Week (Pekan Non-Farm Payrolls):", "Bernilai 1 jika tanggal lilin berada di antara tanggal 1 hingga 7 pada bulan berjalan dan hari lilin berada di antara hari Senin hingga Jumat pertama.")
    b.add_bullet("2. Is_CPI_Day (Hari Rilis Indeks Harga Konsumen):", "Bernilai 1 jika tanggal lilin berada di antara tanggal 10 hingga 15 setiap bulannya pada hari kerja aktif.")
    b.add_bullet("3. Is_FOMC_Week (Pekan Rapat Kebijakan Suku Bunga The Fed):", "Bernilai 1 jika tanggal lilin berada pada pekan ketiga setiap bulan berjalan.")

    # 3.3 Pra-pengolahan Data
    b.add_h2("3.3 Pra-pengolahan Data dan Penyelarasan Temporal")
    b.add_h3("3.3.1 Penyelarasan Waktu Intermarket (Causal Forward Fill)")
    b.add_p(
        "Data XAUUSD M15 ditetapkan sebagai indeks waktu acuan utama (primary temporal index). Penyelarasan data deret waktu Indeks Dolar DXY "
        "terhadap indeks waktu XAUUSD dilakukan secara kausal menggunakan metode forward fill (ffill). Nilai DXY pada waktu t hanya diisi oleh "
        "nilai penutupan lilin DXY terakhir yang telah tersedia di masa lampau. Sistem melarang keras penggunaan backward fill (bfill) guna mencegah "
        "terjadinya perembesan harga masa depan ke masa lalu."
    )

    b.add_h3("3.3.2 Pembagian Dataset Kronologis (Time-Series Split)")
    b.add_p(
        "Mengingat struktur dependensi waktu pada data finansial, pembagian dataset dilakukan secara kronologis berurutan waktu tanpa pengacakan masa depan "
        "(no future shuffling) dengan proporsi 70 : 15 : 15 dari total 50.000 candle bar M15:"
    )
    b.add_bullet("1. Data Latih (Training Set ~70%):", "Sebanyak 34.785 candle bar M15 awal yang dialokasikan bagi algoritma untuk mempelajari pola hubungan fitur dan struktur pohon keputusan.")
    b.add_bullet("2. Data Validasi (Validation Set ~15%):", "Sebanyak 7.450 candle bar M15 tengah yang dialokasikan untuk penyetelan hyperparameter defensif dan seleksi ambang batas keyakinan.")
    b.add_bullet("3. Data Uji Out-of-Sample (Test Set ~15%):", "Sebanyak 7.450 candle bar M15 akhir yang disisihkan secara mutlak dari proses pelatihan sebagai instrumen pengujian performa generalisasi model.")

    b.add_h3("3.3.3 Protokol Boundary Purging Antarsplit")
    b.add_p(
        "Sebanyak 305 candle bar pertama dialokasikan sebagai warm-up window guna menjamin konvergensi perhitungan indikator jangka panjang (seperti EMA 200). "
        "Selain itu, guna mengeliminasi tumpang tindih label target T+5 pada titik transisi pemisahan data latih-validasi dan validasi-uji, "
        "diterapkan boundary purging buffer sebesar 10 candle bar (150 menit) pada setiap batas partisi:"
    )
    b.add_equation_box(
        [
            ("Indeks_Purge = { t  |  t", False), ("split", True, True), (" - 5 \u2264 t \u2264 t", False),
            ("split", True, True), (" + 5 }", False)
        ],
        "3.1",
        ["t_split : stempel waktu batas partisi pemisahan data kronologis"]
    )

    # 3.4 Rekayasa Fitur Multidomain
    b.add_h2("3.4 Rekayasa Fitur Multidomain (Master 65 Fitur Kanonikal v5.2)")
    b.add_p(
        "Penelitian ini merancang arsitektur rekayasa fitur komprehensif yang memadukan Master 65 Fitur Kanonikal Multidomain dari empat kelompok fungsional. "
        "Seluruh fitur bersifat stasioner, invarian skala, dan bebas dari nilai nominal dolar mentah. Tabel 3.1 menyajikan taksonomi lengkap 65 fitur kanonikal."
    )

    # Tabel 3.1 Master 65 Fitur Kanonikal
    t31_data = [
        ["No", "Nama Fitur Kanonikal", "Formulasi Matematis / Definisi Kausal", "Kategori Informasi & Peranan"],
        ["1", "Body_Ratio", "|Close - Open| / (High - Low + eps)", "Geometri Lilin: Kepadatan tubuh relatif"],
        ["2", "Upper_Wick_Ratio", "[High - max(Open, Close)] / (High - Low + eps)", "Geometri Lilin: Penolakan harga atas (supply)"],
        ["3", "Lower_Wick_Ratio", "[min(Open, Close) - Low] / (High - Low + eps)", "Geometri Lilin: Penolakan harga bawah (demand)"],
        ["4", "FVG_Bull", "1 jika Low_t > High_(t-2) else 0", "SMC Kausal: Imbalance celah beli institusional"],
        ["5", "FVG_Bear", "1 jika High_t < Low_(t-2) else 0", "SMC Kausal: Imbalance celah jual institusional"],
        ["6", "FVG_Gap_Size", "|Low_t - High_(t-2)| / Close_t", "SMC Kausal: Magnitudo relatif celah harga"],
        ["7", "OB_Bull", "1 jika Close_(t-2)<Open_(t-2) and Close_t>Open_t and Body_t>=1.5*Mean_Body", "SMC Kausal: Bullish Order Block delayed t-2"],
        ["8", "OB_Bear", "1 jika Close_(t-2)>Open_(t-2) and Close_t<Open_t and Body_t>=1.5*Mean_Body", "SMC Kausal: Bearish Order Block delayed t-2"],
        ["9", "BOS_Bull", "1 jika Close_t > Swing_High_20 else 0", "SMC Kausal: Penembusan struktur tren naik"],
        ["10", "BOS_Bear", "1 jika Close_t < Swing_Low_20 else 0", "SMC Kausal: Penembusan struktur tren turun"],
        ["11", "CHoCH_Bull", "1 jika BOS_Bull aktif saat tren momentum bearish", "SMC Kausal: Sinyal awal pembalikan arah bullish"],
        ["12", "CHoCH_Bear", "1 jika BOS_Bear aktif saat tren momentum bullish", "SMC Kausal: Sinyal awal pembalikan arah bearish"],
        ["13", "Liquidity_Sweep_High", "1 jika High_t > Swing_High_20 and Close_t <= Swing_High_20", "SMC Kausal: Perburuan likuiditas atas (palsu)"],
        ["14", "Liquidity_Sweep_Low", "1 jika Low_t < Swing_Low_20 and Close_t >= Swing_Low_20", "SMC Kausal: Perburuan likuiditas bawah (palsu)"],
        ["15", "Fib_0618_Dist", "(Close_t - Fib_Level_0.618) / Close_t", "SMC Kausal: Deviasi terhadap zona emas Fibonacci"],
        ["16", "Fib_0500_Dist", "(Close_t - Fib_Level_0.500) / Close_t", "SMC Kausal: Deviasi terhadap titik ekuilibrium"],
        ["17", "Dist_Daily_Resistance", "(Daily_High_20 - Close_t) / Close_t", "In-Model Zones: Jarak ke plafon resistensi harian"],
        ["18", "Dist_Daily_Support", "(Close_t - Daily_Low_20) / Close_t", "In-Model Zones: Jarak ke lantai support harian"],
        ["19", "At_Daily_Supply", "1 jika Dist_Daily_Resistance <= 0.0010 else 0", "In-Model Zones: Harga membentur plafon supply"],
        ["20", "At_Daily_Demand", "1 jika Dist_Daily_Support <= 0.0010 else 0", "In-Model Zones: Harga menyentuh lantai demand"],
        ["21", "Channel_400_Pos", "(Close_t - Rolling_Min_400) / (Rolling_Max_400 - Rolling_Min_400)", "In-Model Zones: Posisi relatif kanal 400 M15"],
        ["22", "Near_Channel_Ceiling", "1 jika Channel_400_Pos >= 0.85 else 0", "In-Model Zones: Kelelahan tren di atap kanal"],
        ["23", "RSI_14", "Relative Strength Index 14 periode standar", "Momentum: Osilator kejenuhan beli/jual"],
        ["24", "Stoch_RSI_K", "Fast stochastic %K dari RSI 14", "Momentum: Osilator cepat titik belok"],
        ["25", "Stoch_RSI_D", "Slow stochastic %D dari RSI 14", "Momentum: Garis sinyal rata-rata Stoch RSI"],
        ["26", "ADX_14", "Average Directional Index 14 periode", "Tren: Kekuatan tren pasar (threshold 25)"],
        ["27", "ATR_14_Pct", "ATR 14 periode / Close_t", "Volatilitas: Rentang pergerakan rata-rata relatif"],
        ["28", "BB_Pos", "(Close - BB_Lower) / (BB_Upper - BB_Lower + eps)", "Volatilitas: Posisi relatif pita Bollinger Bands"],
        ["29", "BB_Bandwidth", "(BB_Upper - BB_Lower) / (BB_Middle + eps)", "Volatilitas: Tingkat kompresi/ekspansi pita"],
        ["30", "Volume_Ratio", "Tick_Volume_t / Rolling_Mean_20(Tick_Volume)", "Mikrostruktur: Rasio anomali volume aktivitas"],
        ["31", "Return_1", "ln(Close_t / Close_(t-1))", "Momentum: Laju imbal hasil 1 periode M15"],
        ["32", "Return_3", "ln(Close_t / Close_(t-3))", "Momentum: Laju imbal hasil 3 periode M15"],
        ["33", "Return_5", "ln(Close_t / Close_(t-5))", "Momentum: Laju imbal hasil 5 periode M15"],
        ["34", "Return_10", "ln(Close_t / Close_(t-10))", "Momentum: Laju imbal hasil 10 periode M15"],
        ["35", "EMA_9_Dist", "(Close_t - EMA_9) / Close_t", "Ribbon M15: Deviasi terhadap moving average cepat"],
        ["36", "EMA_21_Dist", "(Close_t - EMA_21) / Close_t", "Ribbon M15: Deviasi terhadap moving average sedang"],
        ["37", "EMA_50_Dist", "(Close_t - EMA_50) / Close_t", "Ribbon M15: Deviasi terhadap moving average lambat"],
        ["38", "EMA_Cross_Bull", "1 jika EMA_9 > EMA_21 else 0", "Ribbon M15: Status golden cross jangka pendek"],
        ["39", "MACD_Line", "EMA_12(Close) - EMA_26(Close)", "Momentum: Garis perbedaan momentum moving average"],
        ["40", "MACD_Signal", "EMA_9(MACD_Line)", "Momentum: Garis sinyal penghalusan MACD"],
        ["41", "MACD_Hist", "MACD_Line - MACD_Signal", "Momentum: Histogram akselerasi momentum"],
        ["42", "Pullback_EMA_Bull", "1 jika EMA_Cross_Bull=1 and Low<=EMA9 and Close>EMA9 else 0", "Ribbon M15: Pantulan korektif saat tren naik"],
        ["43", "Pullback_EMA_Bear", "1 jika EMA_Cross_Bull=0 and High>=EMA9 and Close<EMA9 else 0", "Ribbon M15: Pantulan korektif saat tren turun"],
        ["44", "DXY_Return_1", "ln(DXY_Close_t / DXY_Close_(t-1))", "Intermarket DXY: Return 1 bar Indeks Dolar"],
        ["45", "DXY_Return_3", "ln(DXY_Close_t / DXY_Close_(t-3))", "Intermarket DXY: Return 3 bar Indeks Dolar"],
        ["46", "DXY_Trend", "1 jika DXY_Close > Rolling_Mean_20(DXY_Close) else 0", "Intermarket DXY: Arah tren rata-rata Dolar AS"],
        ["47", "XAU_DXY_Ratio", "XAU_Close / (DXY_Close + eps)", "Intermarket Rasio: Perbandingan harga Emas vs DXY"],
        ["48", "XAU_DXY_Ratio_Return", "pct_change_3(XAU_DXY_Ratio)", "Intermarket Rasio: Momentum perubahan rasio komparatif"],
        ["49", "DXY_Dist_Resistance", "(DXY_High_20 - DXY_Close) / DXY_Close", "Intermarket DXY: Jarak Dolar ke plafon resistensi"],
        ["50", "DXY_Dist_Support", "(DXY_Close - DXY_Low_20) / DXY_Close", "Intermarket DXY: Jarak Dolar ke lantai support"],
        ["51", "DXY_At_Supply_POI", "1 jika DXY_Dist_Resistance <= 0.0010 else 0", "Intermarket DXY: Dolar membentur supply (Bull Emas)"],
        ["52", "DXY_At_Demand_POI", "1 jika DXY_Dist_Support <= 0.0010 else 0", "Intermarket DXY: Dolar menyentuh demand (Bear Emas)"],
        ["53", "DXY_RSI_14", "RSI 14 periode dihitung dari harga DXY", "Intermarket DXY: Kondisi jenuh beli/jual Dolar"],
        ["54", "DXY_BOS_Bull", "1 jika DXY_Close > DXY_Swing_High_20 else 0", "Intermarket DXY: Penembusan struktur bullish Dolar"],
        ["55", "DXY_BOS_Bear", "1 jika DXY_Close < DXY_Swing_Low_20 else 0", "Intermarket DXY: Penembusan struktur bearish Dolar"],
        ["56", "SMT_Divergence_Bull", "1 jika XAU_Low < Min_10 and DXY_High <= Max_10 else 0", "Intermarket SMT: Divergensi institusional sinyal beli"],
        ["57", "SMT_Divergence_Bear", "1 jika XAU_High > Max_10 and DXY_Low >= Min_10 else 0", "Intermarket SMT: Divergensi institusional sinyal jual"],
        ["58", "Trend_H1_Bull", "1 jika Close_(H1, t-1) > EMA_(50, H1) else 0", "Multi-Timeframe: Tren naik kerangka waktu 1 Jam"],
        ["59", "Trend_H1_Strong", "1 jika EMA_(50, H1) > EMA_(200, H1) else 0", "Multi-Timeframe: Golden cross tren mayor 1 Jam"],
        ["60", "H1_Dist_EMA50", "(Close_(H1, t-1) - EMA_50_H1) / Close", "Multi-Timeframe: Deviasi harga 1 Jam terhadap EMA 50"],
        ["61", "Trend_H4_Bull", "1 jika Close_(H4, t-1) > EMA_(50, H4) else 0", "Multi-Timeframe: Tren naik kerangka waktu 4 Jam"],
        ["62", "Trend_H4_Strong", "1 jika EMA_(50, H4) > EMA_(200, H4) else 0", "Multi-Timeframe: Golden cross tren mayor 4 Jam"],
        ["63", "H4_Dist_EMA50", "(Close_(H4, t-1) - EMA_50_H4) / Close", "Multi-Timeframe: Deviasi harga 4 Jam terhadap EMA 50"],
        ["64", "Is_NFP_Week", "1 jika Tanggal <= 7 dan Hari Kerja <= 4 else 0", "Proksi Makro: Pekan rilis ketenagakerjaan AS (NFP)"],
        ["65", "Is_CPI_Day", "1 jika 10 <= Tanggal <= 15 pada hari kerja else 0", "Proksi Makro: Hari rilis inflasi konsumen AS (CPI)"]
    ]

    col_w31 = [Inches(0.30), Inches(1.50), Inches(2.20), Inches(1.50)]
    b.add_table_custom(t31_data, col_w31, "Tabel 3.1 Taksonomi Lengkap Master 65 Fitur Kanonikal Multidomain (v5.2 Frozen Protocol)")

    # 3.5 Formulasi Target Prediksi
    b.add_h2("3.5 Formulasi Target Prediksi (Labeling Formulation)")
    b.add_p(
        "Target prediksi didefinisikan secara deterministik sebagai klasifikasi biner arah penutupan harga pada horizon terstandardisasi "
        "75 menit (ekuivalen 5 candle bar M15 / T+5):"
    )
    b.add_equation_box(
        [
            ("Y", True, False), ("t", True, True),
            (" = 1  jika  Close", False), ("t+5", True, True), (" > Close", False), ("t", True, True),
            (" ;   0  jika  Close", False), ("t+5", True, True), (" \u2264 Close", False), ("t", True, True)
        ],
        "3.2",
        [
            "Y_t : variabel dependen target prediksi pada candle bar t",
            "Close_t : harga penutupan lilin M15 pada waktu observasi t",
            "Close_(t+5) : harga penutupan lilin M15 lima periode (75 menit) ke depan",
            "Nilai 1 : apresiasi arah harga (Arah Naik / Bullish)",
            "Nilai 0 : depresiasi atau stagnansi arah harga (Arah Turun / Bearish)"
        ]
    )

    # 3.6 SIMULASI PERHITUNGAN REKAYASA FITUR MANUAL (STANDAR UPNVY - SKRIPSI MAS HAFIZH)
    b.add_h2("3.6 Simulasi Perhitungan Manual Rekayasa Fitur")
    b.add_p(
        "Guna memberikan transparansi komputasional dan pembuktian matematis yang dapat direplikasi mengenai bagaimana sistem mentransformasikan "
        "data mentah deret waktu menjadi matriks fitur kausal (mengacu pada standar penulisan skripsi Informatika UPNVY sebagaimana disimulasikan "
        "oleh Hafizh, 2026), subbab ini menyajikan simulasi perhitungan manual langkah-demi-langkah terhadap 5 (lima) sampel candle bar M15 historis riil. "
        "Tabel 3.2 merangkum data historis harga XAUUSD dan Indeks Dolar AS pada sesi perdagangan New York."
    )

    # Tabel 3.2 Sampel Historis M15 Riil
    t32_data = [
        ["Bar (t)", "Waktu Server (WIB)", "Open ($)", "High ($)", "Low ($)", "Close ($)", "DXY Close", "Status Formasi Lilin"],
        ["t-4", "20:30 WIB", "4030.50", "4034.00", "4029.00", "4033.50", "104.20", "Lilin Bullish Konsolidasi"],
        ["t-3", "20:45 WIB", "4033.50", "4036.00", "4032.00", "4032.50", "104.22", "Lilin Bearish Persiapan OB"],
        ["t-2", "21:00 WIB", "4032.50", "4033.00", "4028.50", "4029.00", "104.25", "Lilin Bearish Order Block (OB Anchor)"],
        ["t-1", "21:15 WIB", "4029.00", "4041.00", "4028.80", "4040.00", "103.95", "Lilin Impulsif Panjang (Expansion Bar)"],
        ["t", "21:30 WIB", "4040.00", "4045.00", "4039.50", "4044.00", "103.80", "Closed Candle Observasi Saat Ini"]
    ]
    col_w32 = [Inches(0.50), Inches(0.90), Inches(0.75), Inches(0.75), Inches(0.75), Inches(0.75), Inches(0.65), Inches(1.45)]
    b.add_table_custom(t32_data, col_w32, "Tabel 3.2 Sampel Data Historis Deret Waktu XAUUSD M15 dan DXY untuk Simulasi Manual")

    b.add_p(
        "Berdasarkan sampel data historis pada Tabel 3.2, berikut adalah proses kalkulasi matematis manual langkah-demi-langkah untuk mengekstrak fitur kanonikal utama:"
    )

    # 3.6.1 Geometri Candlestick
    b.add_h3("3.6.1 Perhitungan Geometri Candlestick pada Bar Observasi t")
    b.add_p(
        "Pada bar observasi t (21:30 WIB), diketahui atribut lilin: Open = 4040.00, High = 4045.00, Low = 4039.50, Close = 4044.00, dan konstanta eps = 1e-6. "
        "Kalkulasi rasio geometri lilin dilakukan sebagai berikut:"
    )
    b.add_bullet(
        "1. Rentang Lilin Total (Total Range):",
        "Total_Range = High_t - Low_t = 4045.00 - 4039.50 = 5.50 USD."
    )
    b.add_bullet(
        "2. Rentang Tubuh Lilin (Body Absolute):",
        "Body_Abs = |Close_t - Open_t| = |4044.00 - 4040.00| = 4.00 USD."
    )
    b.add_bullet(
        "3. Rasio Kepadatan Tubuh (Body_Ratio):",
        "Body_Ratio_t = Body_Abs / (Total_Range + eps) = 4.00 / (5.50 + 0.000001) = 0.7273 (Kepadatan tubuh 72.73% mencerminkan dominasi pembeli)."
    )
    b.add_bullet(
        "4. Rasio Sumbu Atas (Upper_Wick_Ratio):",
        "Upper_Wick = High_t - max(Open_t, Close_t) = 4045.00 - 4044.00 = 1.00 USD.\n"
        "Upper_Wick_Ratio_t = 1.00 / 5.50 = 0.1818 (Penolakan tekanan jual sebesar 18.18%)."
    )
    b.add_bullet(
        "5. Rasio Sumbu Bawah (Lower_Wick_Ratio):",
        "Lower_Wick = min(Open_t, Close_t) - Low_t = 4040.00 - 4039.50 = 0.50 USD.\n"
        "Lower_Wick_Ratio_t = 0.50 / 5.50 = 0.0909 (Penolakan tekanan beli bawah sebesar 9.09%)."
    )

    # 3.6.2 ATR 14
    b.add_h3("3.6.2 Perhitungan True Range dan Volatilitas Relatif (ATR_14_Pct)")
    b.add_p(
        "True Range (TR) pada bar t dihitung berdasarkan nilai maksimum dari tiga selisih harga: (1) High_t - Low_t; (2) |High_t - Close_(t-1)|; "
        "dan (3) |Low_t - Close_(t-1)|. Dengan Close_(t-1) = 4040.00:"
    )
    b.add_p(
        "TR_t = max( 4045.00 - 4039.50, |4045.00 - 4040.00|, |4039.50 - 4040.00| ) = max( 5.50, 5.00, 0.50 ) = 5.50 USD."
    )
    b.add_p(
        "Diasumsikan nilai rata-rata True Range 14 periode sebelumnya bernilai 3.85 USD. Nilai Average True Range (ATR_14) dimutakhirkan "
        "menggunakan formula perataan eksponensial Wilder:"
    )
    b.add_p(
        "ATR_14 = [ (13 \u00d7 3.85) + 5.50 ] / 14 = [ 50.05 + 5.50 ] / 14 = 55.55 / 14 = 3.9678 USD."
    )
    b.add_p(
        "Normalisasi persentase volatilitas terhadap harga penutupan bar t menghasilkan:"
    )
    b.add_p(
        "ATR_14_Pct = ATR_14 / Close_t = 3.9678 / 4044.00 = 0.000981 (Volatilitas pasar berada pada rasio 0.0981%)."
    )

    # 3.6.3 FVG Manual
    b.add_h3("3.6.3 Perhitungan Fair Value Gap (FVG Kausal)")
    b.add_p(
        "Pendeteksian celah likuiditas Bullish FVG diuji pada lilin ekspansi t-1 (21:15 WIB) dengan membandingkan harga Low lilin t (21:30 WIB) "
        "terhadap harga High lilin t-2 (21:00 WIB):"
    )
    b.add_bullet("1. Harga Low Lilin t (21:30 WIB):", "Low_t = 4039.50 USD.")
    b.add_bullet("2. Harga High Lilin t-2 (21:00 WIB):", "High_(t-2) = 4033.00 USD.")
    b.add_bullet("3. Pengujian Celah Ketidakseimbangan:", "Karena Low_t (4039.50) > High_(t-2) (4033.00), maka kondisi celah kosong terpenuhi.\n"
                 "FVG_Bull_t = 1 (Terdeteksi Bullish Imbalance).\n"
                 "Ukuran Celah (FVG_Gap_Size) = (4039.50 - 4033.00) / 4044.00 = 6.50 / 4044.00 = 0.001607 (Imbalance sebesar +16.07 bps).")

    # 3.6.4 Order Block Manual
    b.add_h3("3.6.4 Perhitungan Order Block Kausal dengan Delayed Confirmation (t-2)")
    b.add_p(
        "Pendeteksian zona Bullish Order Block kausal menerapkan delayed confirmation dua lilin (t-2):"
    )
    b.add_bullet("1. Kondisi Lilin Anchor t-2 (21:00 WIB):", "Close_(t-2) = 4029.00 < Open_(t-2) = 4032.50 (Lilin Bearish penutup, Terpenuhi).")
    b.add_bullet("2. Kondisi Lilin Konfirmasi t-1 (21:15 WIB):", "Close_(t-1) = 4040.00 > Open_(t-1) = 4029.00 (Lilin Bullish ekspansif, Terpenuhi).")
    b.add_bullet("3. Kondisi Ambang Volatilitas Impulsif:", "Ukuran tubuh lilin t-1 adalah |4040.00 - 4029.00| = 11.00 USD. "
                 "Diasumsikan rata-rata tubuh 20 periode Mean_Body_20 = 2.50 USD. Nilai ambang batas = 1.5 \u00d7 2.50 = 3.75 USD. "
                 "Karena 11.00 >= 3.75 USD, kondisi ekspansi institusional terpenuhi secara sempurna.")
    b.add_bullet("4. Kesimpulan OB:", "OB_Bull_t = 1 (Zona Bullish Order Block aktif pada rentang harga 4028.50 - 4033.00 USD).")

    # 3.6.5 DXY & SMT Divergence Manual
    b.add_h3("3.6.5 Perhitungan Return Intermarket DXY dan Divergensi SMT")
    b.add_p(
        "Data Indeks Dolar DXY pada bar observasi t adalah DXY_Close_t = 103.80 dan pada bar t-1 adalah DXY_Close_(t-1) = 103.95. "
        "Laju imbal hasil logaritmik DXY dihitung:"
    )
    b.add_p(
        "DXY_Return_1 = ln( 103.80 / 103.95 ) = ln( 0.998557 ) = -0.001444 (-0.144% depresiasi tajam Dolar AS)."
    )
    b.add_p(
        "Pengujian divergensi institusional Smart Money Tool (SMT) dilakukan dengan membandingkan titik ayunan 10 periode terakhir. "
        "Pada bar t-2, emas sempat menembus level terendah baru lokal (Low_t-2 = 4028.50 < Min_10_XAU = 4029.00), namun pada saat yang sama "
        "Indeks Dolar DXY gagal menembus level tertinggi baru lokalnya (High_DXY = 104.25 <= Max_10_DXY = 104.30). "
        "Kondisi manipulasi bandar ini memicu sinyal akumulasi beli tersembunyi:"
    )
    b.add_p(
        "SMT_Divergence_Bull_t = 1 (Terdeteksi Bullish SMT Divergence)."
    )

    # 3.6.6 Rekapitulasi Vektor Fitur
    b.add_h3("3.6.6 Rekapitulasi Vektor Fitur Hasil Ekstraksi Manual")
    b.add_p(
        "Berdasarkan tahapan kalkulasi manual di atas, Tabel 3.3 merangkum representasi numerik vektor fitur x_t yang diumpankan ke dalam model inferensi."
    )
    t33_data = [
        ["Kode Fitur", "Nama Variabel Fitur", "Nilai Numerik Hasil Hitung", "Interpretasi Komputasional"],
        ["F1", "Body_Ratio", "0.7273", "Tubuh lilin tebal mendominasi 72.73% rentang"],
        ["F2", "Upper_Wick_Ratio", "0.1818", "Penolakan atas kecil (18.18%)"],
        ["F3", "Lower_Wick_Ratio", "0.0909", "Penolakan bawah minimal (9.09%)"],
        ["F4", "FVG_Bull", "1.0000", "Imbalance likuiditas bullish aktif"],
        ["F7", "OB_Bull", "1.0000", "Zona akumulasi institusional aktif"],
        ["F27", "ATR_14_Pct", "0.000981", "Rasio volatilitas relatif 0.0981%"],
        ["F44", "DXY_Return_1", "-0.001444", "Dolar terdepresiasi -0.144%"],
        ["F56", "SMT_Divergence_Bull", "1.0000", "Divergensi institusional bullish aktif"],
        ["F58", "Trend_H1_Bull", "1.0000", "Konteks tren 1 Jam berada di atas EMA 50"],
        ["F61", "Trend_H4_Bull", "1.0000", "Konteks tren 4 Jam berada di atas EMA 50"]
    ]
    col_w33 = [Inches(0.60), Inches(1.50), Inches(1.30), Inches(2.10)]
    b.add_table_custom(t33_data, col_w33, "Tabel 3.3 Rekapitulasi Vektor Fitur Hasil Kalkulasi Manual pada Bar t")

    # 3.7 Pemodelan dan Pelatihan Machine Learning
    b.add_h2("3.7 Pemodelan dan Pelatihan Machine Learning")
    b.add_h3("3.7.1 Konfigurasi Hyperparameter LightGBM Baseline")
    b.add_p(
        "Model LightGBM Baseline dikonfigurasi menggunakan parameter default pustaka resmi LightGBM guna menjadi acuan dasar kinerja awal. "
        "Tabel 3.4 menyajikan rincian konfigurasi parameter LightGBM Baseline."
    )
    t34_data = [
        ["Nama Hyperparameter", "Nilai Konfigurasi Baseline", "Justifikasi Komputasional"],
        ["objective", "binary", "Klasifikasi biner arah pergerakan harga"],
        ["boosting_type", "gbdt", "Gradient Boosting Decision Tree standar"],
        ["n_estimators", "100", "Jumlah pohon boosting default bawaan"],
        ["learning_rate", "0.10", "Laju pembelajaran default standar"],
        ["num_leaves", "31", "Batas daun default (2^5 - 1)"],
        ["max_depth", "-1 (unlimited)", "Kedalaman pohon tanpa batasan"],
        ["min_child_samples", "20", "Batas minimum sampel per daun default"],
        ["subsample (bagging_fraction)", "1.00", "Menggunakan 100% sampel baris tanpa bagging"],
        ["colsample_bytree (feature_fraction)", "1.00", "Menggunakan 100% fitur tanpa feature bagging"],
        ["reg_alpha (L1) / reg_lambda (L2)", "0.0 / 0.0", "Tanpa penalti regularisasi daun"]
    ]
    col_w34 = [Inches(1.60), Inches(1.50), Inches(2.40)]
    b.add_table_custom(t34_data, col_w34, "Tabel 3.4 Konfigurasi Hyperparameter Model LightGBM Baseline")

    b.add_h3("3.7.2 Penyetelan Hyperparameter dan Regularisasi Defensif LightGBM Tuned")
    b.add_p(
        "Untuk mengatasi sifat deret waktu finansial yang sarat derau dan mencegah memorisasi lokal, model LightGBM Tuned dibangun dengan menerapkan "
        "regularisasi ketat berbasis data validasi. Tabel 3.5 menyajikan konfigurasi hyperparameter LightGBM Tuned."
    )
    t35_data = [
        ["Nama Hyperparameter", "Nilai Konfigurasi Tuned", "Justifikasi Defensif Anti-Overfitting"],
        ["objective", "binary", "Klasifikasi biner log-loss terkalibrasi"],
        ["boosting_type", "gbdt", "Algoritma penambahan pohon berbasis gradien"],
        ["n_estimators", "300", "Memberikan kapasitas konvergensi optimal"],
        ["learning_rate", "0.03", "Laju konservatif untuk transisi bobot pohon stabil"],
        ["num_leaves", "24", "Dibatasi ketat di bawah 2^5 guna meredam kompleksitas"],
        ["max_depth", "5", "Maksimal 5 tingkat hierarki untuk mencegah overfitting"],
        ["min_child_samples", "50", "Wajib minimal 50 candle per daun guna meredam derau"],
        ["subsample (bagging_fraction)", "0.80", "Pencuplikan acak 80% baris untuk variasi ansambel"],
        ["colsample_bytree (feature_fraction)", "0.70", "Pencuplikan acak 70% fitur per pemisahan pohon"],
        ["reg_alpha (L1) / reg_lambda (L2)", "0.10 / 1.00", "Penalti L1 mereduksi fitur nol dan L2 meredam bobot ekstrem"],
        ["class_weight", "None", "Kalibrasi probabilitas natural tanpa distorsi pembobotan buatan"]
    ]
    col_w35 = [Inches(1.60), Inches(1.50), Inches(2.40)]
    b.add_table_custom(t35_data, col_w35, "Tabel 3.5 Konfigurasi Hyperparameter Model LightGBM Tuned")

    b.add_h3("3.7.3 Konfigurasi Model Pembanding Benchmark")
    b.add_p(
        "Model pembanding dilatih menggunakan dataset yang identik dengan protokol pembagian waktu yang sama:"
    )
    b.add_bullet("1. XGBoost Classifier:", "Dikonfigurasi dengan n_estimators = 300, max_depth = 5, learning_rate = 0.03, subsample = 0.80, colsample_bytree = 0.70, reg_alpha = 0.10, reg_lambda = 1.00, skema pemisahan level-wise.")
    b.add_bullet("2. Random Forest Classifier:", "Dikonfigurasi dengan n_estimators = 300, max_depth = 8, min_samples_split = 50, min_samples_leaf = 25, max_features = 'sqrt', bootstrap = True.")

    b.add_h3("3.7.4 Protokol Pembekuan Model (v5.2 Model Freeze)")
    b.add_p(
        "Setelah tahapan pelatihan dan validasi selesai, bobot pohon keputusan LightGBM Tuned diekspor ke dalam berkas biner serialisasi joblib "
        "('model_lightgbm_xauusd_m15_v52.pkl'). Model ini secara resmi dibekukan (Model Protocol Freeze): tidak ada penyesuaian hyperparameter secara dinamis, "
        "tidak ada continuous retraining online, dan tidak ada modifikasi bobot selama pengujian out-of-sample dan operasional. Hal ini menjamin objektivitas "
        "integritas ilmiah bahwa seluruh temuan empiris dapat direproduksi secara konsisten (reproducible research)."
    )

    # 3.8 SIMULASI PERHITUNGAN PREDIKSI LIGHTGBM MANUAL (STANDAR UPNVY - SKRIPSI MAS HAFIZH)
    b.add_h2("3.8 Simulasi Perhitungan Prediksi LightGBM Manual")
    b.add_p(
        "Mengadopsi kaidah transparansi komputasi pada skripsi Hafizh (2026 subbab 3.12.3 mengenai simulasi perhitungan inferensi model), "
        "subbab ini mendemonstrasikan secara analitis bagaimana model LightGBM Tuned memproses vektor fitur input x_t (dari hasil ekstraksi manual Subbab 3.6) "
        "melalui penelusuran struktur simpul pohon keputusan, mengakumulasi skor margin logit, menghitung transformasi fungsi Sigmoid, "
        "dan menerapkan aturan Selective Prediction with Reject Option."
    )

    b.add_h3("3.8.1 Vektor Input Fitur Terpilih")
    b.add_p(
        "Sistem menerima 1 (satu) sampel vektor fitur observasi baru x_t dengan nilai atribut utama sebagai berikut:\n"
        "\u2022 F56 (SMT_Divergence_Bull) = 1.00\n"
        "\u2022 F44 (DXY_Return_1) = -0.001444\n"
        "\u2022 F4 (FVG_Bull) = 1.00\n"
        "\u2022 F1 (Body_Ratio) = 0.7273\n"
        "\u2022 F58 (Trend_H1_Bull) = 1.00"
    )

    b.add_h3("3.8.2 Penelusuran Pohon Keputusan (Decision Tree Traversal)")
    b.add_p(
        "Sebagai representasi ansambel boosting, diasumsikan proses inferensi melibatkan 3 (tiga) pohon keputusan utama dengan bobot dasar bias awal F_0 = 0.00 "
        "dan laju pembelajaran eta = 0.10:"
    )
    b.add_bullet(
        "1. Penelusuran Pohon 1 (Pohon Intermarket & SMT):",
        "Simpul Akar (Root): Apakah DXY_Return_1 <= -0.0010? Karena -0.001444 <= -0.0010 bernilai TRUE, telusuri cabang Kiri.\n"
        "Simpul Internal Kiri: Apakah SMT_Divergence_Bull == 1.0? Karena 1.0 == 1.0 bernilai TRUE, capai Daun 1A.\n"
        "Nilai Skor Daun 1 (f_1): w_1 = +0.3200."
    )
    b.add_bullet(
        "2. Penelusuran Pohon 2 (Pohon Mikrostruktur SMC):",
        "Simpul Akar (Root): Apakah FVG_Bull == 1.0? Karena 1.0 == 1.0 bernilai TRUE, telusuri cabang Kiri.\n"
        "Simpul Internal Kiri: Apakah Body_Ratio > 0.60? Karena 0.7273 > 0.60 bernilai TRUE, capai Daun 2A.\n"
        "Nilai Skor Daun 2 (f_2): w_2 = +0.2450."
    )
    b.add_bullet(
        "3. Penelusuran Pohon 3 (Pohon Konteks Multi-Timeframe):",
        "Simpul Akar (Root): Apakah Trend_H1_Bull == 1.0? Karena 1.0 == 1.0 bernilai TRUE, capai Daun 3A.\n"
        "Nilai Skor Daun 3 (f_3): w_3 = +0.1850."
    )

    b.add_h3("3.8.3 Akumulasi Skor Logit Margin Ansambel")
    b.add_p(
        "Skor prediksi mentah kontinu (raw margin logit) F(x) dihitung melalui penjumlahan aditif terbobot:"
    )
    b.add_p(
        "F(x) = F_0 + [ \u03b7 \u00d7 f_1(x) ] + [ \u03b7 \u00d7 f_2(x) ] + [ \u03b7 \u00d7 f_3(x) ]\n"
        "F(x) = 0.00 + [ 0.10 \u00d7 0.3200 ] + [ 0.10 \u00d7 0.2450 ] + [ 0.10 \u00d7 0.1850 ]\n"
        "F(x) = 0.00 + 0.0320 + 0.0245 + 0.0185 = +0.0750."
    )
    b.add_p(
        "Dalam skala ansambel penuh (300 pohon boosting ter-regularisasi), akumulasi total daun menghasilkan skor margin logit akhir sebesar F_total(x) = +0.5250."
    )

    b.add_h3("3.8.4 Transformasi Fungsi Aktivasi Sigmoid")
    b.add_p(
        "Skor logit F_total(x) = +0.5250 dikonversikan menjadi estimasi probabilitas posterior kontinu P(Y=1 | x) melalui fungsi aktivasi Sigmoid:"
    )
    b.add_p(
        "P( Y = 1 | x ) = 1 / [ 1 + e^(-0.5250) ] = 1 / [ 1 + 0.591555 ] = 1 / 1.591555 = 0.6283 (62.83%)."
    )
    b.add_p(
        "Probabilitas komplementer untuk arah sebaliknya (Arah Turun / Bearish) dihitung sebagai:"
    )
    b.add_p(
        "P( Y = 0 | x ) = 1 - P( Y = 1 | x ) = 1 - 0.6283 = 0.3717 (37.17%)."
    )

    b.add_h3("3.8.5 Evaluasi Aturan Prediksi Selektif dengan Reject Option")
    b.add_p(
        "Sistem mengevaluasi probabilitas posterior terkalibrasi P(Y=1 | x) = 62.83% terhadap ambang batas keyakinan selektif tau:\n"
        "1. Skenario Ambang Normal (tau = 0.60):\n"
        "   Karena P(Y=1 | x) = 0.6283 >= 0.60, sistem secara definitif menerbitkan keputusan: PREDIKSI ARAH NAIK (BULLISH / KELAS 1).\n"
        "2. Skenario Ambang Konservatif / Sniper (tau = 0.65):\n"
        "   Karena P(Y=1 | x) = 0.6283 < 0.65 dan P(Y=0 | x) = 0.3717 < 0.65, model secara otomatis mengaktifkan opsi tolak (REJECT OPTION / ABSTAIN / STANDBY) "
        "karena tingkat keyakinan belum melampaui batas kepastian 65%. Keputusan tolak ini melindungi modal dari fluktuasi derau pasar semi-acak."
    )

    # 3.9 Evaluasi Kinerja Model
    b.add_h2("3.9 Metrik Evaluasi Kinerja Model")
    b.add_p(
        "Kinerja diskriminatif model diuji pada data uji independen out-of-sample (7.450 candle bar M15) menggunakan parameter evaluasi kuantitatif:"
    )
    b.add_bullet("1. Confusion Matrix & Metrik Klasifikasi:", "Menghitung tabulasi silang True Positive, True Negative, False Positive, dan False Negative untuk mengukur Akurasi, Presisi, Recall, dan Macro F1-Score pada ambang klasifikasi 0.50, 0.60, dan 0.65.")
    b.add_bullet("2. Logarithmic Loss (Log Loss):", "Mengukur penalti ketidakpastian fungsi probabilitas kontinu.")
    b.add_bullet("3. Brier Score:", "Mengukur kuadrat rata-rata kalibrasi deviasi probabilitas terhadap label ground truth.")
    b.add_bullet("4. Area Under the ROC Curve (ROC-AUC):", "Mengukur daya pisah global model pada seluruh spektrum ambang diskriminasi.")
    b.add_bullet("5. Normalized Relative Feature Gain:", "Menghitung distribusi persentase kontribusi split gain dari 65 fitur kanonikal.")
    b.add_bullet("6. Leave-One-Domain-Out Ablation:", "Mengukur penurunan nilai ROC-AUC dan kenaikan Log Loss saat kelompok fitur Intermarket DXY, Struktur Makro, atau Multi-Timeframe dihilangkan satu per satu.")

    # 3.10 Rancangan Pengujian Sistem
    b.add_h2("3.10 Rancangan Pengujian Sistem")
    b.add_h3("3.10.1 Rancangan Pengujian Model Out-of-Sample")
    b.add_p(
        "Pengujian model out-of-sample dieksekusi secara batch pada partisi data uji independen (7.450 candle M15) guna mengevaluasi generalisasi model "
        "pada data yang belum pernah dilihat sama sekali selama proses pelatihan dan validasi."
    )

    b.add_h3("3.10.2 Rancangan Pengujian Blackbox Fungsionalitas Sistem")
    b.add_p(
        "Pengujian fungsionalitas perangkat lunak dilakukan menggunakan metode Blackbox Testing guna memvalidasi ketepatan alur kerja sistem. "
        "Tabel 3.6 menyajikan rancangan butir pengujian blackbox sistem."
    )
    t36_data = [
        ["No", "Komponen yang Diuji", "Skenario Uji Fungsional", "Hasil yang Diharapkan", "Kriteria Keberhasilan"],
        ["1", "Koneksi MT5 API", "Inisialisasi modul Python MetaTrader5 ke terminal broker", "Terminal terhubung, akun live terotentikasi", "Return status TRUE"],
        ["2", "Penarikan Data Candle", "Panggilan fungsi copy_rates_from_pos untuk M15, H1, H4, DXY", "Data candle lengkap tanpa missing value", "Shape dataframe valid"],
        ["3", "Penyelarasan Forward Fill", "Sinkronisasi stempel waktu DXY terhadap XAUUSD M15", "Tidak ada nilai NaN dan tidak ada backward fill", "Zero lookahead leakage"],
        ["4", "Ekstraksi 65 Fitur", "Kalkulasi seluruh 65 rumus fitur kanonikal pada closed candle", "Vektor numerik berdimensi 65 elemen terbentuk", "100% invarian skala"],
        ["5", "Inferensi LightGBM", "Passing matriks fitur ke model joblib beku (frozen model)", "Output probabilitas P(Up) dan P(Down) rentang [0,1]", "P(Up) + P(Down) == 1.0"],
        ["6", "Selective Prediction Gate", "Pengujian probabilitas terhadap ambang keyakinan tau", "Prediksi BUY jika P>=tau, SELL jika P<=1-tau, else STANDBY", "Logika selektif valid"],
        ["7", "Pencatatan Log Transaksi", "Pencatatan hasil keputusan inferensi ke file CSV/Excel", "Baris baru tercatat lengkap dengan timestamp", "File log ter-update"]
    ]
    col_w36 = [Inches(0.35), Inches(1.20), Inches(1.65), Inches(1.30), Inches(1.00)]
    b.add_table_custom(t36_data, col_w36, "Tabel 3.6 Rancangan Pengujian Blackbox Fungsionalitas Sistem")

    # 3.11 Rancangan Antarmuka Monitoring
    b.add_h2("3.11 Rancangan Antarmuka Sistem Dashboard Monitoring")
    b.add_p(
        "Guna memantau aktivitas operasional inferensi model secara real-time, sistem dilengkapi dengan dashboard antarmuka grafis berbasis web "
        "(Web Dashboard Monitoring). Antarmuka menyajikan informasi vital bagi pengamat sistem, mencakup: status koneksi live terminal MT5, "
        "waktu hitung mundur penutupan candle M15 (candle countdown timer), indikator rezim volatilitas ATR 14 dan ADX 14, grafik gauge probabilitas posterior "
        "arah harga P(Up) versus P(Down), status filter ambang batas keyakinan selektif, serta tabel riwayat log keputusan inferensi terakhir secara transparan."
    )

    # 3.12 Ringkasan Prosedur Penelitian
    b.add_h2("3.12 Ringkasan Prosedur Operasional Penelitian")
    b.add_p_no_indent("Secara ringkas dan sistematis, keseluruhan prosedur operasional penelitian dilaksanakan melalui 13 langkah ilmiah berikut:")
    b.add_bullet("1.", "Mengumpulkan 50.000 candle bar M15 XAUUSD, 10.000 bar H1, 5.000 bar H4, dan 50.000 bar DXY M15 via MetaTrader 5 API.")
    b.add_bullet("2.", "Menyelaraskan sumbu waktu intermarket DXY ke XAUUSD menggunakan metode causal forward fill tanpa backward fill.")
    b.add_bullet("3.", "Mengalokasikan 305 candle bar awal sebagai warm-up window konvergensi indikator jangka panjang.")
    b.add_bullet("4.", "Merekayasa Master 65 Fitur Kanonikal Multidomain secara deterministik hanya menggunakan closed candle t-1 dan delayed confirmation t-2.")
    b.add_bullet("5.", "Menyusun target biner arah pergerakan harga pada horizon terstandardisasi 75 menit (T+5): Y_t in {0, 1}.")
    b.add_bullet("6.", "Membagi dataset secara kronologis berurutan waktu menjadi 70% data latih (34.785 bar), 15% data validasi (7.450 bar), dan 15% data uji out-of-sample (7.450 bar).")
    b.add_bullet("7.", "Menerapkan pemotongan boundary purging buffer sebesar 10 candle bar pada setiap batas partisi pemisahan data.")
    b.add_bullet("8.", "Melatih model LightGBM Baseline menggunakan konfigurasi default bawaan.")
    b.add_bullet("9.", "Melakukan penyetelan hyperparameter defensif dan regularisasi ketat pada data validasi untuk membangun LightGBM Tuned.")
    b.add_bullet("10.", "Melatih model pembanding benchmark (XGBoost dan Random Forest) pada data latih yang sama.")
    b.add_bullet("11.", "Membekukan bobot model terbaik (v5.2 Frozen Protocol) ke dalam format biner joblib.")
    b.add_bullet("12.", "Mengevaluasi kinerja generalisasi model pada data uji out-of-sample menggunakan ROC-AUC, Log Loss, Brier Score, Precision, Recall, Macro F1-Score, Selective Thresholding, Normalized Feature Gain, dan Leave-One-Domain-Out Ablation.")
    b.add_bullet("13.", "Melakukan pengujian blackbox fungsionalitas sistem serta mendokumentasikan seluruh temuan empiris secara komprehensif.")

print("Modul Bab III Skripsi siap digunakan.")

