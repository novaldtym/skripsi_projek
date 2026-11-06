# -*- coding: utf-8 -*-
"""
Script Generator Dokumen Word & Markdown BAB II SKRIPSI
Judul: Penerapan Algoritma LightGBM untuk Prediksi Probabilitas Arah Harga XAUUSD
       Berbasis Multi-Timeframe, Indeks Dolar AS (DXY), dan Makroekonomi
Penyusun: Nouval Ditya Maheswara (NIM: 123230165)
Program Studi Informatika, FTI, UPN "Veteran" Yogyakarta
Standar Tipografi: IEEE/UPNVY (Margin 4-4-3-3, TNR 12pt, Spasi 1.5, Justified)
"""

import os
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def set_cell_shading(cell, color_hex):
    shading_elm = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading_elm)

def create_bab2_document():
    doc = docx.Document()
    
    # 1. Konfigurasi Margin Halaman UPNVY (Top 4cm, Left 4cm, Bottom 3cm, Right 3cm)
    for section in doc.sections:
        section.top_margin = Inches(1.57)      # 4.0 cm
        section.left_margin = Inches(1.57)     # 4.0 cm
        section.bottom_margin = Inches(1.18)   # 3.0 cm
        section.right_margin = Inches(1.18)    # 3.0 cm

    # Konfigurasi Normal Style
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Times New Roman'
    normal_style.font.size = Pt(12)
    normal_style.font.color.rgb = RGBColor(0, 0, 0)
    normal_style.paragraph_format.line_spacing = 1.5
    normal_style.paragraph_format.space_after = Pt(4)
    normal_style.paragraph_format.space_before = Pt(0)

    def add_title(text):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(18)
        p.paragraph_format.line_spacing = 1.5
        run = p.add_run(text)
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(14)
        return p

    def add_heading_1(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.left_indent = Inches(0)
        run = p.add_run(text)
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        return p

    def add_heading_2(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.left_indent = Inches(0)
        run = p.add_run(text)
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        return p

    def add_heading_3(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.left_indent = Inches(0)
        run = p.add_run(text)
        run.bold = True
        run.font.italic = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        return p

    def add_body_p(text):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.first_line_indent = Inches(0.39) # 1.0 cm indent
        run = p.add_run(text)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        return p

    def add_list_item(num_str, text):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.left_indent = Inches(0.39)
        p.paragraph_format.first_line_indent = Inches(-0.25)
        run_num = p.add_run(num_str + " ")
        run_num.bold = True
        run_num.font.name = 'Times New Roman'
        run_num.font.size = Pt(12)
        run_txt = p.add_run(text)
        run_txt.font.name = 'Times New Roman'
        run_txt.font.size = Pt(12)
        return p

    # =========================================================================
    # JUDUL BAB
    # =========================================================================
    add_title("BAB II\nTINJAUAN PUSTAKA")

    # =========================================================================
    # 2.1 PENELITIAN TERDAHULU (STATE OF THE ART & RESEARCH GAP)
    # =========================================================================
    add_heading_1("2.1 Penelitian Terdahulu")
    add_body_p(
        "Kajian penelitian terdahulu (state-of-the-art) memiliki peranan yang sangat fundamental dalam memetakan posisi kebaruan "
        "(novelty), menelusuri evolusi metodologi pemodelan deret waktu finansial (Financial Time Series Forecasting), serta "
        "mengidentifikasi kesenjangan penelitian (research gaps) yang belum terselesaikan secara tuntas oleh literatur ilmiah sebelumnya. "
        "Domain perdagangan emas spot dunia (XAUUSD) telah menarik atensi luas dari kalangan peneliti kecerdasan buatan, ekonometrika finansial, "
        "dan komputasi kuantitatif. Namun demikian, telaah kritis terhadap berbagai publikasi ilmiah terindeks bereputasi internasional "
        "menunjukkan bahwa pendekatan peramalan harga pasar konvensional kerap mengalami kendala struktural yang membatasi penerapan praktisnya "
        "pada lingkungan perdagangan frekuensi tinggi (intraday)."
    )

    add_body_p(
        "Untuk menyajikan pemetaan komprehensif, Tabel 2.1 menyajikan matriks perbandingan kritis antara 13 penelitian terdahulu "
        "terkemuka dalam domain peramalan finansial dan machine learning dengan penelitian yang dilakukan pada tugas akhir ini. "
        "Matriks komparasi ini menelaah secara objektif aspek objek instrumen, algoritma machine learning yang diterapkan, dimensi variabel fitur, "
        "metrik performa yang dilaporkan, serta kelemahan metodologis yang ditinggalkan untuk diselesaikan oleh penelitian ini."
    )

    # TABEL 2.1 MATRIKS PENELITIAN TERDAHULU
    p_tab_label = doc.add_paragraph()
    p_tab_label.paragraph_format.space_before = Pt(8)
    p_tab_label.paragraph_format.space_after = Pt(3)
    r_tl = p_tab_label.add_run("Tabel 2.1 Matriks Komparasi Penelitian Terdahulu (State-of-the-Art) dan Analisis Kesenjangan Riset")
    r_tl.bold = True
    r_tl.font.name = 'Times New Roman'
    r_tl.font.size = Pt(10)

    # Buat Tabel 14 Baris x 6 Kolom
    table_data = [
        [
            "Peneliti & Tahun", "Publikasi / Reputasi", "Objek & Timeframe",
            "Metode / Algoritma", "Variabel / Fitur Masukan", "Kelemahan & Research Gap yang Ditinggalkan"
        ],
        [
            "Al-Thaqeb et al. (2026)",
            "J. of Risk and Financial Management (Scopus Q2)",
            "XAUUSD (Harian / D1)",
            "Random Forest, SVM, Artificial Neural Network (ANN)",
            "Harga OHLCV historis dan indikator makroekonomi (suku bunga, minyak, kurs valuta).",
            "Hanya menggunakan data harian (D1), tidak memodelkan mikrostruktur SMC (Order Block/FVG), tidak ada live forward testing intraday, dan ketiadaan manajemen risiko dinamis ATR."
        ],
        [
            "Ben Jabeur et al. (2024)",
            "Annals of Operations Research (Springer, Scopus Q1)",
            "Emas Spot Global (Harian)",
            "Extreme Gradient Boosting (XGBoost) + SHAP Interaction Values",
            "Indeks risiko geopolitik (GPR), volatilitas pasar (VIX), dan harga komoditas global.",
            "Berorientasi pada regresi nominal jangka panjang, tidak menghasilkan probabilitas klasifikasi untuk trigger order trading, tidak memanfaatkan struktur SMC intraday, dan komputasi XGBoost lambat."
        ],
        [
            "Kazemdehbashi (2026)",
            "arXiv:2601.12706 (Pre-print FinTech)",
            "Data Deret Waktu Emas Harian",
            "Trend-Adjusted Time Series (TATS) Hibrida Klasifikasi Arah + LSTM",
            "Data sekuensial deret waktu harga emas harian.",
            "Mengandalkan Deep Learning (LSTM) yang lambat untuk inferensi real-time, tidak menguji timeframe intraday (M15), tidak memasukkan intermarket DXY, dan belum diuji pada eksekusi pasar nyata."
        ],
        [
            "Zhou et al. (2025)",
            "Systems (MDPI, Scopus Q2)",
            "Pasar Saham Global",
            "Hibrida ARIMA, RNN, dan LightGBM",
            "Multi-lag returns, volume perdagangan, dan indikator volatilitas.",
            "Objek berupa saham konvensional (bukan emas leverage tinggi yang sensitif DXY), tidak memodelkan likuiditas Smart Money Concepts (SMC), dan tidak ada integrasi eksekusi terminal MetaTrader."
        ],
        [
            "Sayegh & Accary (2026)",
            "Economies (MDPI, Scopus Q2)",
            "Emas Spot dan Indeks Dolar AS (DXY)",
            "Analisis Ekonometrika Deret Waktu (2000–2025)",
            "Data return harian XAUUSD dan Indeks Dolar AS (DXY).",
            "Analisis bersifat retrospektif statistik tanpa membangun model machine learning prediktif otomatis, tidak memanfaatkan timeframe intraday untuk divergensi jangka pendek, dan tidak ada sistem eksekusi."
        ],
        [
            "Gono et al. (2023)",
            "Procedia Computer Science (Elsevier, Scopus)",
            "Saham dan Indeks Komoditas",
            "Extreme Gradient Boosting (XGBoost) Regresi Nominal",
            "Indikator teknikal lagging klasik (SMA, EMA, RSI, MACD).",
            "Terjebak ilusi regresi nominal (R^2 > 0.98 semu akibat lagged persistence), menghasilkan lagging error parah saat pembalikan arah pasar, serta tidak menguji data out-of-sample forward testing."
        ],
        [
            "Nasrul et al. (2026)",
            "Journal of Financial Analytics (Scopus Q2)",
            "Emas Komoditas Berjangka",
            "Support Vector Regression (SVR) dan Random Forest Regresi",
            "Data historis harga penutupan dan volume perdagangan.",
            "Terjadi kebocoran data masa depan (lookahead bias) akibat normalisasi min-max global pada seluruh dataset, serta ketiadaan boundary purging pada pembagian cross-validation time series."
        ],
        [
            "Li (2023)",
            "IEEE Access (IEEE, Scopus Q1)",
            "Pasar Valuta Asing (Forex EURUSD, GBPUSD)",
            "Convolutional Neural Network (CNN) + Bi-LSTM",
            "Transformasi matriks citra 2D dari pola candlestick teknikal.",
            "Beban komputasi inferensi sangat berat (>500 ms per candle), rentan overfitting pada derau mikro, tidak memasukkan korelasi intermarket DXY, dan mengabaikan jadwal rilis berita berdampak tinggi."
        ],
        [
            "Landge (2024)",
            "Int. Journal of Information Tech. (Springer, Scopus)",
            "Harga Emas dan Logam Mulia",
            "Random Forest Classifier Multi-Class",
            "Indikator teknikal moving average dan osilator momentum standar.",
            "Target multi-class (Up, Flat, Down) menghasilkan kelas yang sangat tidak seimbang (imbalanced), ambang batas keyakinan statis 50% memicu overtrading pada kondisi sideways yang menggerus modal."
        ],
        [
            "López de Prado (2018)",
            "Advances in Financial Machine Learning (Wiley)",
            "Finansial Deret Waktu Kuantitatif",
            "Pemisahan Triple-Barrier Method, Purged K-Fold, dan Meta-Labeling",
            "Fitur mikrostruktur pasar, ketidakseimbangan order flow, dan fraktal volatilitas.",
            "Menyajikan kerangka teoretis ekonometrika yang sangat kuat namun belum diimplementasikan secara spesifik pada mikrostruktur Smart Money Concepts (SMC) emas M15 dan integrasi live API MT5."
        ],
        [
            "Ke et al. (2017)",
            "Advances in Neural Information Processing Systems (NeurIPS)",
            "Benchmark Tabular Skala Besar",
            "LightGBM: Gradient-based One-Side Sampling (GOSS) & Exclusive Feature Bundling (EFB)",
            "Dataset tabular multidomain sintetis dan empiris.",
            "Penelitian fondasi algoritma; belum mengeksplorasi tantangan domain-spesifik deret waktu finansial yang non-stasioner dengan korelasi transmisi intermarket dan delayed confirmation SMC."
        ],
        [
            "Chen & Guestrin (2016)",
            "ACM SIGKDD Int. Conf. on Knowledge Discovery & Data Mining",
            "Sistem Tree Boosting Skala Besar",
            "XGBoost: Scalable Tree Boosting System",
            "Dataset tabular sparse berdimensi tinggi.",
            "Penelitian fondasi sistem; XGBoost menggunakan skema exact greedy split atau weighted quantile sketch level-wise yang membutuhkan alokasi memori dan waktu komputasi pelatihan jauh lebih tinggi."
        ],
        [
            "Penelitian Ini (Nouval Ditya Maheswara, 2026)",
            "Tugas Akhir S1 Informatika, FTI, UPN 'Veteran' Yogyakarta",
            "XAUUSD Pasar Spot Riil (Timeframe M15 Tunggal, Horizon 75 Menit T+5)",
            "LightGBM Classifier Teroptimasi (v5.2 Frozen Protocol) vs XGBoost & Random Forest",
            "65 Fitur Kanonikal Multidomain: Geometri Candle M15, SMC Kausal t-2 (OB, FVG, BOS, CHoCH, Sweep), Fibo 100, Ribbon EMA 9/26, Intermarket DXY Price Action & SMT POI, Tren H1/H4 (EMA 50/200), dan Proksi Kalender Makro (NFP, CPI, FOMC).",
            "MENGISI SELURUH KESENJANGAN: Formulasi klasifikasi biner probabilitas arah diskrit terkalibrasi; 100% bebas kebocoran data masa depan (kausal delayed confirmation); pengayaan intermarket DXY & proksi makro; arsitektur Tiga Layer Sistem (ML Core, Confidence Gate >=60%/65%, dan Risk Policy Fixed SL -$6.50, Adaptive Sniper TP +$11.00, Auto BEP +$0.20); serta divalidasi melalui live forward testing pasar riil MetaTrader 5 API."
        ]
    ]

    t = doc.add_table(rows=len(table_data), cols=6)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False

    col_widths = [Inches(1.1), Inches(1.1), Inches(0.9), Inches(1.0), Inches(1.2), Inches(1.7)]
    for row_idx, row in enumerate(t.rows):
        is_hdr = (row_idx == 0)
        is_novelty = (row_idx == len(table_data) - 1)
        for col_idx, cell in enumerate(row.cells):
            cell.width = col_widths[col_idx]
            cell.text = table_data[row_idx][col_idx]
            set_cell_margins(cell, top=60, bottom=60, left=80, right=80)
            p_cell = cell.paragraphs[0]
            p_cell.alignment = WD_ALIGN_PARAGRAPH.CENTER if is_hdr else WD_ALIGN_PARAGRAPH.JUSTIFY
            p_cell.paragraph_format.line_spacing = 1.0
            p_cell.paragraph_format.space_before = Pt(1)
            p_cell.paragraph_format.space_after = Pt(1)
            for r in p_cell.runs:
                r.font.name = 'Times New Roman'
                r.font.size = Pt(8.5)
                if is_hdr:
                    r.bold = True
                    r.font.size = Pt(9)
                elif is_novelty:
                    r.bold = True
            
            if is_hdr:
                set_cell_shading(cell, "EAECEE")
            elif is_novelty:
                set_cell_shading(cell, "EBF5FB")

    add_body_p(
        "Berdasarkan pemetaan matriks penelitian terdahulu pada Tabel 2.1, teridentifikasi sedikitnya empat kesenjangan penelitian "
        "(research gaps) mendasar yang menjadi pijakan kokoh penelitian ini:"
    )

    add_list_item(
        "1. Kesenjangan Formulasi Masalah (Regresi Nominal versus Klasifikasi Probabilitas Diskrit):",
        "Mayoritas penelitian terdahulu (Gono et al., 2023; Nasrul et al., 2026; Li, 2023) memperlakukan peramalan harga sebagai tugas regresi "
        "untuk memprediksi nilai nominal dolar di masa depan. Pada data finansial non-stasioner, regresi nominal rentan terjebak dalam fenomena "
        "regresi lancung (spurious regression) dengan R^2 > 0.98 akibat sifat lagged persistence, di mana model hanya membuntuti harga candle sebelumnya. "
        "Ketika diuji di pasar nyata, model regresi selalu terlambat menangkap titik balik tren. Penelitian ini secara tegas memformulasikan tugas peramalan "
        "ke dalam klasifikasi biner probabilitas arah diskrit pada horizon 75 menit (T+5), yang selaras dengan hakikat keputusan perdagangan (BUY, SELL, atau STANDBY)."
    )

    add_list_item(
        "2. Kesenjangan Integritas Temporal dan Kebocoran Data (Lookahead Bias pada Analisis SMC):",
        "Banyak penelitian peramalan pasar yang mengklaim akurasi sangat tinggi secara tidak sengaja mengalami kebocoran data masa depan (data leakage). "
        "Hal ini terjadi karena deteksi Order Block atau Swing High/Low dilakukan secara retroaktif setelah lilin masa depan terbentuk, "
        "atau membaca harga penutupan lilin yang belum selesai (intra-bar leakage). Penelitian ini mengatasi masalah tersebut secara tuntas "
        "dengan menetapkan protokol rekayasa fitur kausal murni berbasis delayed confirmation t-2 untuk Order Block dan shift-1 untuk seluruh data multi-timeframe."
    )

    add_list_item(
        "3. Kesenjangan Konteks Intermarket dan Kalender Makroekonomi (Isolasi Aset Tunggal):",
        "Sebagian besar penelitian machine learning hanya memanfaatkan data internal XAUUSD secara terisolasi. Pendekatan tersebut buta terhadap "
        "korelasi keterbalikan harga emas terhadap Indeks Dolar AS (DXY) (Sayegh & Accary, 2026) serta guncangan likuiditas saat rilis kalender ekonomi "
        "berdampak tinggi (NFP, CPI, FOMC). Penelitian ini mengintegrasikan 14 fitur DXY Price Action & SMT Divergence serta 3 fitur proksi kalender makro "
        "secara sinkron tanpa future backfill."
    )

    add_list_item(
        "4. Kesenjangan Validasi Pengujian Pasar Riil dan Pemisahan Arsitektur Sistem (Scope Creep):",
        "Hampir seluruh literatur machine learning berhenti pada pengujian backtest statis in-sample tanpa pernah diuji pada kondisi eksekusi riil yang memiliki "
        "friksi pasar (spread, slippage, komisi). Selain itu, evaluasi model kerap dicampuradukkan secara rancu dengan aturan transaksi (scope creep). "
        "Penelitian ini memecahkan masalah ini dengan menerapkan arsitektur terstruktur Tiga Layer Sistem (ML Core, Confidence Gate, dan Risk Policy), "
        "memberlakukan Model Protocol Freeze (v5.2), serta menguji sistem secara empiris melalui live forward testing terotomasi via MetaTrader 5 API."
    )

    # =========================================================================
    # 2.2 LANDASAN TEORI
    # =========================================================================
    add_heading_1("2.2 Landasan Teori")

    # 2.2.1 PASAR EMAS DAN FINANCIAL TIME SERIES
    add_heading_2("2.2.1 Pasar Komoditas Emas (XAUUSD) dan Karakteristik Deret Waktu Finansial")
    add_body_p(
        "Perdagangan komoditas emas spot terhadap Dolar Amerika Serikat (XAUUSD) dalam bentuk kontrak Contract for Difference (CFD) "
        "merupakan instrumen derivatif finansial berlikuiditas tinggi yang diperdagangkan secara global selama 24 jam sehari, lima hari seminggu. "
        "Berbeda dengan pasar saham tradisional yang memiliki jam bursa terbatas, pasar XAUUSD digerakkan oleh transaksi lintas bursa "
        "dari sesi Sydney, Tokyo (Asia), London (Eropa), hingga New York (Amerika Serikat). Karakteristik pasar ini menjadikannya sangat sensitif "
        "terhadap arus likuiditas institusional dan perubahan ekspektasi suku bunga global."
    )
    add_body_p(
        "Secara ekonometrika matematis, data deret waktu finansial (Financial Time Series) harga emas memiliki sifat alamiah yang sangat kompleks:"
    )
    add_list_item(
        "1. Ketakstasioneran (Non-Stationarity):",
        "Deret harga mentah P_t memiliki nilai rata-rata (mean) dan varians yang berubah secara konstan terhadap waktu serta mengandung akar unit (unit root I(1)). "
        "Oleh karena itu, transformasi data menjadi nilai stasioner seperti laju pengembalian logaritmis (log return), rasio geometris, atau selisih persentase "
        "merupakan prasyarat mutlak sebelum data diumpankan ke dalam model machine learning guna menghindari spurious correlation."
    )
    add_list_item(
        "2. Kerapatan Derau Tinggi (High Noise Density):",
        "Pada skala waktu intraday jangka pendek (seperti timeframe M15), rasio sinyal terhadap derau (signal-to-noise ratio) berada pada level yang sangat rendah. "
        "Fluktuasi harga mikro kerap didominasi oleh pergeseran likuiditas acak (random walk) dan manipulasi pemburu likuiditas institusional."
    )
    add_list_item(
        "3. Ekor Tebal dan Asimetri (Fat Tails & Kurtosis):",
        "Distribusi imbal hasil harga emas intraday tidak mengikuti distribusi normal Gaussian murni, melainkan memperlihatkan leptokurtosis "
        "dengan peluang kejadian ekstrem (black swan / fat tails) yang jauh lebih tinggi daripada prediksi teori probabilitas klasik."
    )

    # 2.2.2 TRANSMISI INTERMARKET DXY
    add_heading_2("2.2.2 Transmisi Intermarket Indeks Dolar AS (DXY) dan Siklus Makroekonomi")
    add_body_p(
        "Dalam sistem moneter internasional, komoditas emas dinilai secara universal dalam mata uang Dolar AS (USD). Hubungan ini melahirkan "
        "hukum transmisi intermarket fundamental di mana pergerakan harga emas spot berkorelasi negatif kuat terhadap Indeks Dolar Amerika Serikat (DXY). "
        "DXY adalah indeks pembobotan geometris geometrik yang mengukur nilai relatif USD terhadap sekeranjang enam mata uang utama dunia (Euro, Yen Jepang, "
        "Pound Sterling, Dolar Kanada, Krona Swedia, dan Franc Swiss) dengan bobot terbesar dipegang oleh Euro (57.6%)."
    )
    add_body_p(
        "Secara teoritis, penguatan tajam DXY (dolar menguat) menyebabkan harga emas relatif menjadi lebih mahal bagi pemegang mata uang non-dolar, "
        "sehingga menekan permintaan emas global dan memicu penurunan harga XAUUSD. Sebaliknya, ketika DXY terdepresiasi atau mendekati benteng "
        "penawaran institusional (Supply Point of Interest / POI), harga emas berpotensi mengalami lonjakan apresiasi (Sayegh & Accary, 2026). "
        "Selain itu, pergeseran harga emas sangat dipengaruhi oleh kalender peristiwa makroekonomi berdampak tinggi (High-Impact Economic News):"
    )
    add_list_item(
        "1. Non-Farm Payrolls (NFP):",
        "Rilis data statistik ketenagakerjaan sektor non-pertanian AS oleh Biro Statistik Tenaga Kerja AS (BLS) pada hari Jumat pertama setiap bulan, "
        "yang menjadi indikator utama kesehatan pasar tenaga kerja dan penentu arah kebijakan moneter."
    )
    add_list_item(
        "2. Consumer Price Index (CPI):",
        "Rilis data indeks harga konsumen bulanan pada pertengahan bulan (tanggal 10–15) yang mengukur laju inflasi riil di tingkat konsumen AS."
    )
    add_list_item(
        "3. Federal Open Market Committee (FOMC):",
        "Rapat penetapan suku bunga acuan bank sentral AS (Federal Reserve) pada pekan ketiga setiap kuartal, yang memicu lonjakan volatilitas harga masif."
    )

    # 2.2.3 MIKROSTRUKTUR SMART MONEY CONCEPTS
    add_heading_2("2.2.3 Mikrostruktur Pasar Smart Money Concepts (SMC) dan Kausalitas Price Action")
    add_body_p(
        "Metodologi Smart Money Concepts (SMC) dan Inner Circle Trader (ICT) adalah kerangka analisis aksi harga (price action) yang "
        "didasarkan pada premis bahwa pergerakan harga di pasar keuangan global tidak sepenuhnya acak, melainkan digerakkan oleh algoritma "
        "penyedia likuiditas institusional (Interbank Price Delivery Algorithm / IPDA). Pelaku institusional besar tidak dapat mengeksekusi posisi "
        "ratusan ribu lot secara instan tanpa menggeser harga secara drastis, sehingga mereka harus mengumpulkan likuiditas melalui pembentukan struktur "
        "geometri pasar tertentu. Entitas mikrostruktur SMC utama yang diformulasikan ke dalam variabel kuantitatif penelitian ini mencakup:"
    )
    add_list_item(
        "1. Order Block (OB):",
        "Zona konsolidasi penumpukan order institusional sebelum terjadinya pergerakan harga impulsif besar. Bullish Order Block didefinisikan secara kausal "
        "sebagai lilin bearish terakhir sebelum terjadinya ekspansi kenaikan harga impulsif dengan rentang tubuh >= 1.5 kali rata-rata tubuh lilin. "
        "Sebaliknya, Bearish Order Block adalah lilin bullish terakhir sebelum ekspansi penurunan impulsif."
    )
    add_list_item(
        "2. Fair Value Gap (FVG):",
        "Ketidakseimbangan harga (price imbalance) tiga lilin berturut-turut di mana terdapat celah kosong antara harga tertinggi lilin pertama "
        "dan harga terendah lilin ketiga (Bullish FVG: Low_t > High_{t-2}), yang merepresentasikan ketidakefisienan pasar yang cenderung ditutup kembali (rebalanced)."
    )
    add_list_item(
        "3. Break of Structure (BOS) & Change of Character (CHoCH):",
        "BOS terjadi ketika harga menembus level Swing High atau Swing Low sebelumnya searah dengan tren utama, mengindikasikan kelanjutan tren. "
        "Sementara itu, CHoCH terjadi ketika penembusan struktur terjadi berlawanan dengan arah tren sebelumnya, menandai fase awal pembalikan arah tren struktural."
    )
    add_list_item(
        "4. Perburuan Likuiditas (Liquidity Sweep / Stop Hunt):",
        "Kondisi ketika sumbu harga (wick) menembus level tertinggi/terendah lokal untuk mengeksekusi order stop-loss pelaku pasar ritel, "
        "namun harga penutupan lilin kembali ditarik ke dalam rentang sebelumnya, mengindikasikan penolakan harga dan persiapan pembalikan arah."
    )

    # 2.2.4 LOOKAHEAD BIAS
    add_heading_2("2.2.4 Kebocoran Data Masa Depan (Lookahead Bias) dalam Rekayasa Fitur Finansial")
    add_body_p(
        "Lookahead bias (dikenal pula sebagai data leakage atau peeking bias) adalah cacat metodologis paling berbahaya dalam pemodelan deret waktu finansial, "
        "di mana informasi dari masa depan (t+n) secara tidak sengaja merembes ke dalam proses rekayasa fitur pada waktu t (López de Prado, 2018). "
        "Keberadaan lookahead bias menyebabkan model machine learning menghasilkan estimasi akurasi in-sample yang sangat fantastis (sering kali >90%), "
        "namun langsung mengalami kerugian total ketika diterapkan pada pasar riil out-of-sample karena informasi masa depan tersebut tidak tersedia di dunia nyata."
    )
    add_body_p(
        "Dalam penelitian ini, seluruh 65 fitur kanonikal dirancang mematuhi protokol anti-leakage yang ketat:"
    )
    add_list_item(
        "1. Delayed Confirmation Kausal (t-2):",
        "Pembentukan Order Block hanya dinyatakan aktif setelah lilin impulsif kedua ditutup secara sempurna. Model dilarang keras melabeli Order Block "
        "secara retroaktif berdasarkan apa yang terjadi di masa depan."
    )
    add_list_item(
        "2. Kausalitas Multi-Timeframe Shift-1:",
        "Nilai indikator pada timeframe yang lebih tinggi (H1 dan H4) dihitung murni berbasis lilin yang sudah ditutup sempurna (shift-1) sebelum lilin M15 dimulai, "
        "sehingga meniadakan intra-bar leakage."
    )
    add_list_item(
        "3. Penyelarasan Temporal Forward Fill (ffill):",
        "Penyelarasan data intermarket DXY terhadap data XAUUSD menggunakan metode forward fill kausal tanpa backward fill, menjamin tidak ada harga DXY masa depan "
        "yang bocor ke lilin emas saat ini."
    )

    # 2.2.5 FORMULASI KLASIFIKASI VS REGRESI
    add_heading_2("2.2.5 Formulasi Masalah: Klasifikasi Biner Probabilitas Diskrit versus Regresi Nominal")
    add_body_p(
        "Secara matematis, tugas peramalan harga pasar finansial dapat diformulasikan ke dalam dua paradigma berbeda: regresi nominal atau klasifikasi diskrit. "
        "Dalam regresi nominal, model dilatih untuk meminimalkan fungsi kerugian Mean Squared Error (MSE) terhadap nilai harga kontinu masa depan P_{t+h}:"
    )
    add_body_p(
        "$$\\min_\\theta \\frac{1}{N} \\sum_{i=1}^N \\left( P_{t+h}^{(i)} - \\hat{P}_{t+h}^{(i)}(\\theta) \\right)^2$$"
    )
    add_body_p(
        "Kelemahan fatal dari formulasi regresi nominal pada data harga emas yang non-stasioner adalah terjadinya fenomena persistensi lag (lagged persistence). "
        "Karena harga pada t+1 biasanya sangat dekat dengan harga pada t, model regresi yang minim optimasi cukup memprediksi \\hat{P}_{t+1} ≈ P_t untuk meraih "
        "nilai koefisien determinasi R^2 > 0.99 dan Mean Absolute Percentage Error (MAPE) yang sangat kecil (<0.5%). Namun, secara fungsional prediksi ini "
        "tidak berguna untuk perdagangan karena model selalu terlambat satu langkah saat pasar berbalik arah (hanya membuntuti harga kemarin)."
    )
    add_body_p(
        "Sebaliknya, tindakan operasional di pasar finansial bersifat diskrit: seorang pelaku pasar hanya dapat mengambil tindakan BUY (ekspektasi naik), "
        "SELL (ekspektasi turun), atau STANDBY (tidak mengambil risiko). Oleh karena itu, penelitian ini memformulasikan peramalan ke dalam tugas "
        "klasifikasi biner arah pergerakan harga diskrit pada horizon waktu terstandardisasi 75 menit (lima candle M15 / T+5):"
    )
    add_body_p(
        "$$Y_t = \\begin{cases} 1, & \\text{jika } Close_{t+5} > Close_t \\\\ 0, & \\text{jika } Close_{t+5} \\le Close_t \\end{cases}$$"
    )
    add_body_p(
        "Model machine learning menghasilkan estimasi probabilitas kontinu P(Y_t = 1 | X_t) ∈ [0, 1]. Output probabilitas ini memberikan fleksibilitas "
        "untuk menerapkan ambang batas keyakinan selektif (selective confidence thresholding), di mana eksekusi transaksi hanya dipicu ketika tingkat "
        "keyakinan model melampaui batas minimum yang disyaratkan."
    )

    # 2.2.6 ALGORITMA MACHINE LEARNING
    add_heading_2("2.2.6 Algoritma Machine Learning Berbasis Pohon Keputusan (Tree-Based Models)")
    add_body_p(
        "Algoritma berbasis pohon keputusan (Decision Trees) dan metode ansambel (Ensemble Learning) merupakan standar emas dalam pemodelan data tabular "
        "finansial berdimensi tinggi. Dibandingkan model jaringan saraf tiruan (Deep Learning) yang membutuhkan daya komputasi besar dan rentan overfitting "
        "pada derau tabular, model pohon terbukti lebih tangguh, memiliki invariansi terhadap skala fitur monotoik, serta mampu menangkap interaksi "
        "non-linear antar variabel secara efisien."
    )

    # LIGHTGBM
    add_heading_3("2.2.6.1 Light Gradient Boosting Machine (LightGBM)")
    add_body_p(
        "LightGBM adalah kerangka kerja Gradient Boosting Decision Tree (GBDT) yang dikembangkan oleh Microsoft Research (Ke et al., 2017). "
        "LightGBM dirancang secara spesifik untuk mengatasi inefisiensi komputasi pada algoritma boosting tradisional saat berhadapan dengan data tabular "
        "berdimensi dan berukuran besar melalui tiga inovasi arsitektural utama:"
    )
    add_list_item(
        "1. Gradient-based One-Side Sampling (GOSS):",
        "Algoritma boosting konvensional menghitung gradien kesalahan untuk seluruh instans data pada setiap iterasi. GOSS mempertahankan seluruh instans "
        "yang memiliki gradien kesalahan besar (instans yang kurang terlatih) dan melakukan penarikan sampel acak terbobot terhadap sebagian instans "
        "dengan gradien kecil. Pendekatan ini secara signifikan mereduksi ukuran komputasi gradien tanpa mengorbankan akurasi penaksiran informasi split pohon."
    )
    add_list_item(
        "2. Exclusive Feature Bundling (EFB):",
        "Data finansial berdimensi tinggi kerap memiliki fitur yang jarang bernilai tidak-nol secara bersamaan (mutually exclusive). EFB mengikat "
        "fitur-fitur eksklusif tersebut ke dalam satu berkas fitur (feature bundle), mereduksi kompleksitas pencarian titik split pohon dari O(data × feature) "
        "menjadi O(data × bundle) dengan kehilangan informasi yang mendekati nol."
    )
    add_list_item(
        "3. Leaf-wise (Best-First) Tree Growth:",
        "Berbeda dengan algoritma level-wise yang membelah seluruh simpul pada kedalaman yang sama, LightGBM membelah daun yang menghasilkan penurunan "
        "fungsi kerugian (loss reduction) paling maksimal pada setiap langkah. Dengan kedalaman yang sama, skema leaf-wise mampu meminimalkan loss lebih cepat "
        "dan menghasilkan konvergensi yang jauh lebih unggul, asalkan kedalaman pohon (max_depth) dan jumlah daun (num_leaves) dibatasi secara ketat untuk mencegah overfitting."
    )

    # XGBOOST & RANDOM FOREST
    add_heading_3("2.2.6.2 Extreme Gradient Boosting (XGBoost) dan Random Forest (RF)")
    add_body_p(
        "Sebagai model pembanding (benchmark), penelitian ini menggunakan dua algoritma pohon ansambel terkemuka lainnya:"
    )
    add_list_item(
        "1. Extreme Gradient Boosting (XGBoost):",
        "Dikembangkan oleh Chen & Guestrin (2016), XGBoost menerapkan pendekatan boosting berbasis regularisasi Taylor order kedua (Hessian matrix) "
        "dan skema pertumbuhan pohon level-wise. XGBoost memiliki ketahanan matematis tinggi terhadap overfitting melalui regularisasi L1 dan L2 bawaan, "
        "namun membutuhkan waktu pelatihan dan alokasi memori yang jauh lebih besar daripada LightGBM."
    )
    add_list_item(
        "2. Random Forest (RF):",
        "Dikembangkan oleh Leo Breiman (2001), Random Forest menerapkan paradigma Bootstrap Aggregating (Bagging). RF membangun ratusan pohon keputusan "
        "independen secara paralel menggunakan subset sampel acak (bootstrap) dan subset fitur acak (random subspace). Keputusan akhir ditentukan "
        "melalui mekanisme pemungutan suara mayoritas (majority voting) atau perataan probabilitas (probability averaging)."
    )

    # 2.2.7 SELECTIVE CONFIDENCE THRESHOLDING
    add_heading_2("2.2.7 Ambang Batas Keyakinan Selektif (Selective Confidence Thresholding / Reject Option)")
    add_body_p(
        "Dalam klasifikasi machine learning standar, prediksi kelas biasanya ditentukan oleh aturan ambang simetris 0.50 (arg max P(Y=1) > 0.50). "
        "Namun pada deret waktu finansial, kondisi pasar sering kali berada dalam keadaan acak (random walk / sideways) di mana probabilitas estimasi model "
        "berada di rentang 0.51–0.54. Memaksakan eksekusi transaksi pada kondisi probabilitas rendah ini menjerumuskan sistem ke dalam overtrading dan "
        "kerugian akumulatif akibat biaya spread pasar."
    )
    add_body_p(
        "Penelitian ini menerapkan paradigma Selective Classification (dikenal pula sebagai Classification with a Reject Option) (López de Prado, 2018). "
        "Model hanya diperkenankan memicu sinyal eksekusi apabila nilai estimasi probabilitas P(Y=1 | X_t) atau P(Y=0 | X_t) melampaui ambang batas keyakinan "
        "selektif terdefinisi: threshold normal >= 60% dan threshold sniper >= 65%. Pada saat estimasi berada di rentang abu-abu (40% < P < 60%), sistem "
        "memilih opsi penolakan (STANDBY), sehingga modal terlindungi dan directional accuracy pada subset sinyal yang tereksekusi melonjak signifikan."
    )

    # 2.2.8 METRIK EVALUASI
    add_heading_2("2.2.8 Metrik Evaluasi Kinerja Klasifikasi Statistik dan Kinerja Finansial")
    add_body_p(
        "Evaluasi sistem dilakukan secara bertingkat melalui dua domain metrik yang independen:"
    )
    add_list_item(
        "1. Metrik Klasifikasi Statistik (Machine Learning Core):",
        "Evaluasi kemampuan diskriminatif probabilitas model dievaluasi menggunakan ROC-AUC (Area Under the Receiver Operating Characteristic Curve), "
        "Logarithmic Loss (Log Loss) untuk mengukur penalti kepastian probabilitas, Brier Score untuk mengukur kuadrat selisih probabilitas terhadap label riil, "
        "serta Precision, Recall, dan F1-Score pada ambang klasifikasi terdefinisi."
    )
    add_list_item(
        "2. Metrik Kinerja Finansial Pasar Riil (Execution & Risk Layer):",
        "Evaluasi pada forward testing pasar riil diukur berdasarkan Directional Accuracy (persentase ketepatan arah model pada horizon 75 menit), "
        "Win Rate transaksi (rasio jumlah transaksi profit terhadap total transaksi tertutup), Profit Factor (rasio total laba kotor terhadap total rugi kotor), "
        "Maximum Drawdown (penurunan nilai ekuitas puncak ke lembah terdalam dalam dolar dan persentase), serta Return on Investment (ROI)."
    )

    # 2.2.9 METATRADER 5 API
    add_heading_2("2.2.9 Antarmuka Pemrograman Aplikasi MetaTrader 5 (MT5 Python API)")
    add_body_p(
        "MetaTrader 5 (MT5) adalah platform perdagangan multi-aset elektronik institusional dan ritel terkemuka di dunia. "
        "Ketersediaan pustaka MetaTrader5 resmi untuk bahasa pemrograman Python memungkinkan integrasi langsung antara pipeline kecerdasan buatan "
        "dan terminal perdagangan riil secara terotomasi. Melalui protokol API berkecepatan tinggi, sistem dapat melakukan penarikan data candle "
        "secara sinkron (copy_rates_from_pos), menghitung 65 fitur kanonikal dalam hitungan milidetik, melakukan inferensi LightGBM, "
        "dan mengirimkan tiket pesanan eksekusi pasar (market order request) lengkap dengan parameter Stop Loss, Take Profit, dan komentar identifikasi "
        "secara otomatis tanpa intervensi manual manusia."
    )

    # Simpan file docx
    docx_path = r"d:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF_BAB_2_SKRIPSI_TINJAUAN_PUSTAKA.docx"
    doc.save(docx_path)
    print(f"[SUCCESS] Bab II Word Document berhasil disimpan: {docx_path}")

    # Simpan versi Markdown
    md_path = r"d:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF_BAB_2_SKRIPSI_TINJAUAN_PUSTAKA.md"
    md_lines = []
    for p in doc.paragraphs:
        t = p.text.strip()
        if not t:
            continue
        if t.startswith("BAB II"):
            md_lines.append("# " + t.replace("\n", " - "))
        elif t.startswith("2.1") or t.startswith("2.2"):
            md_lines.append("\n## " + t)
        elif t.startswith("2.2.") and len(t.split()[0].split('.')) == 3:
            md_lines.append("\n### " + t)
        elif t.startswith("2.2.") and len(t.split()[0].split('.')) == 4:
            md_lines.append("\n#### " + t)
        elif p.paragraph_format.left_indent is not None and p.paragraph_format.first_line_indent is not None:
            md_lines.append("- " + t)
        else:
            md_lines.append(t + "\n")
            
    with open(md_path, 'w', encoding='utf-8') as f:
        f.write("\n\n".join(md_lines))
    print(f"[SUCCESS] Bab II Markdown Document berhasil disimpan: {md_path}")

if __name__ == '__main__':
    create_bab2_document()
