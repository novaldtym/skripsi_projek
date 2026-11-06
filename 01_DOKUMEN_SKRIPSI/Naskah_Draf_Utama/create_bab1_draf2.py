import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
import os

def create_bab1_draf2():
    doc = docx.Document()

    # 1. Page Margins (Standar Skripsi UPNVY: Top 4cm, Left 4cm, Bottom 3cm, Right 3cm)
    # 4 cm = 1.575 in, 3 cm = 1.181 in
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(1.575)
        section.left_margin = Inches(1.575)
        section.bottom_margin = Inches(1.181)
        section.right_margin = Inches(1.181)
        section.page_width = Inches(8.27)   # A4
        section.page_height = Inches(11.69) # A4

    # 2. Styles
    style_normal = doc.styles['Normal']
    style_normal.font.name = 'Times New Roman'
    style_normal.font.size = Pt(12)
    style_normal.font.color.rgb = RGBColor(0, 0, 0)
    style_normal.paragraph_format.line_spacing = 1.5
    style_normal.paragraph_format.space_after = Pt(0)
    style_normal.paragraph_format.space_before = Pt(0)

    def add_title(text):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(12)
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.line_spacing = 1.5
        run = p.add_run(text)
        run.bold = True
        run.font.size = Pt(14)
        run.font.name = 'Times New Roman'
        return p

    def add_heading_1(text):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.line_spacing = 1.5
        run = p.add_run(text)
        run.bold = True
        run.font.size = Pt(12)
        run.font.name = 'Times New Roman'
        return p

    def add_body_p(text, indent=True):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.space_before = Pt(0)
        if indent:
            p.paragraph_format.first_line_indent = Inches(0.39) # 1 cm indent
        run = p.add_run(text)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        return p

    # --- JUDUL BAB ---
    add_title("BAB I\nPENDAHULUAN")

    # =========================================================================
    # 1.1 LATAR BELAKANG MASALAH
    # =========================================================================
    add_heading_1("1.1 Latar Belakang Masalah")

    add_body_p(
        "Pasar perdagangan komoditas emas dunia terhadap Dolar Amerika Serikat (XAUUSD) dalam bentuk kontrak "
        "derivatif Contract for Difference (CFD) merupakan salah satu instrumen finansial safe-haven paling likuid "
        "di bursa perdagangan global dengan perputaran likuiditas harian melampaui ratusan miliar dolar AS. "
        "Perannya yang vital sebagai instrumen lindung nilai terhadap depresiasi mata uang fiat, volatilitas inflasi global, "
        "serta eskalasi risiko geopolitik menjadikan pergerakan harga emas sangat dinamis dan sensitif terhadap sentimen makroekonomi. "
        "Namun demikian, tingginya likuiditas dan keterlibatan pelaku pasar berskala institusional "
        "(seperti bank sentral, hedge funds kuantitatif, dan liquidity providers) mengakibatkan dinamika pergerakan harga emas "
        "pada skala waktu jangka pendek (intraday) memiliki karakteristik yang sangat menantang: berfluktuasi ekstrem, "
        "bersifat non-linear, non-stasioner, serta didominasi oleh derau acak (high noise density) dengan rasio sinyal terhadap derau "
        "(signal-to-noise ratio) yang sangat rendah (Al-Thaqeb et al., 2026; Kazemdehbashi, 2026)."
    )

    add_body_p(
        "Dalam menghadapi kompleksitas pasar intraday tersebut, mayoritas pelaku pasar ritel secara konvensional "
        "mengandalkan analisis teknikal klasik yang didasarkan pada indikator-indikator lagging seperti Relative Strength Index (RSI), "
        "Moving Average Convergence Divergence (MACD), Bollinger Bands, maupun Simple Moving Average (SMA). "
        "Kelemahan fundamental dari indikator-indikator matematis konvensional tersebut terletak pada sifat perhitungannya yang murni reaktif, "
        "yaitu hanya menghitung rata-rata deviasi harga masa lalu. Ketika terjadi pergeseran momentum yang agresif atau lonjakan volatilitas mendadak, "
        "indikator teknikal klasik kerap terlambat merespons perubahan tren dan menghasilkan sinyal palsu (false breakout) "
        "yang berujung pada likuidasi posisi trader ritel akibat perangkap likuiditas institusional (stop-loss hunting / liquidity sweep)."
    )

    add_body_p(
        "Sebagai respon atas kelemahan indikator lagging konvensional, berkembang metodologi analisis aksi harga (price action) "
        "berbasis mikrostruktur pasar yang dikenal sebagai Smart Money Concepts (SMC) dan Inner Circle Trader (ICT). "
        "Pendekatan ini berfokus pada pelacakan jejak-jejak modal institusional melalui identifikasi struktur geometri pasar yang spesifik, "
        "antara lain: Order Block (OB) sebagai jejak konsolidasi akumulasi dan distribusi order institusi sebelum terjadinya ekspansi harga yang impulsif; "
        "Fair Value Gap (FVG) sebagai area ketidakseimbangan likuiditas (price imbalance) yang cenderung akan ditutup kembali (rebalance); "
        "serta struktur Break of Structure (BOS) dan Change of Character (CHoCH) sebagai indikator formal pergeseran struktur tren pasar. "
        "Meskipun metodologi SMC menawarkan fondasi logika pasar yang rasional, penerapannya oleh para praktisi pasar selama ini masih dilakukan secara "
        "manual, subjektif, dan sangat rentan terhadap distorsi emosi psikologis manusia (seperti fear of missing out dan revenge trading). "
        "Kondisi ini membuka peluang riset yang sangat strategis dalam bidang Teknik Informatika untuk mengonversi konsep geometri pasar tersebut "
        "menjadi variabel kuantitatif terstandardisasi yang dapat diekstraksi secara otomatis dan objektif menggunakan algoritma kecerdasan buatan."
    )

    add_body_p(
        "Pemanfaatan teknologi Machine Learning dan Data Mining dalam pemodelan deret waktu finansial (Financial Time Series) "
        "telah berkembang pesat melalui penerapan berbagai algoritma mutakhir seperti Support Vector Machine (SVM), Random Forest (RF), "
        "Artificial Neural Network (ANN), hingga Extreme Gradient Boosting (XGBoost) (Ben Jabeur et al., 2024; Gono et al., 2023; Nasrul et al., 2026). "
        "Akan tetapi, telaah kritis dan audit ilmiah terhadap literatur penelitian terkini mengungkap adanya empat kesenjangan penelitian "
        "(research gaps) dan kelemahan metodologis mendasar yang belum terjawab secara tuntas:"
    )

    add_body_p(
        "Pertama, kekeliruan mendasar dalam memformulasikan tugas peramalan antara regresi harga nominal versus klasifikasi probabilitas arah pergerakan diskrit. "
        "Sebagian besar penelitian terdahulu (seperti Gono et al., 2023; Nasrul et al., 2026; Li, 2023; Landge, 2024) memaksakan peramalan harga emas ke dalam "
        "tugas regresi nominal (memprediksi nilai nominal dolar P_t+h). Pada data deret waktu finansial yang memiliki sifat non-stasioner dengan unit root I(1), "
        "regresi nominal rentan terjebak dalam fenomena regresi palsu (spurious regression). Model regresi tampak menghasilkan koefisien determinasi yang fantastis "
        "(R^2 > 0.99), namun hal tersebut merupakan ilusi semu akibat sifat lagged persistence yang menyebabkan model hanya membuntuti harga penutupan lilin sebelumnya (y_t ≈ y_t-1). "
        "Ketika diuji dalam eksekusi perdagangan riil, model regresi nominal selalu terlambat mengantisipasi pembalikan tren dan menghasilkan kerugian kumulatif yang masif. "
        "Sebagaimana ditegaskan oleh pakar ekonometrika kuantitatif modern (López de Prado, 2018; Kazemdehbashi, 2026; Al-Thaqeb et al., 2026), "
        "tindakan perdagangan di pasar modal pada hakikatnya bersifat diskrit (BUY, SELL, atau STANDBY). Oleh karena itu, formulasi yang valid secara sains "
        "adalah merumuskan masalah sebagai klasifikasi biner probabilitas arah pergerakan harga diskrit pada horizon waktu terstandardisasi, "
        "yang dilengkapi dengan mekanisme penapisan keyakinan selektif (selective prediction / reject option)."
    )

    add_body_p(
        "Kedua, permasalahan kebocoran data masa depan (lookahead bias / data leakage) pada rekayasa fitur mikrostruktur pasar. "
        "Banyak penelitian dan skrip peramalan pasar yang mengklaim akurasi sangat tinggi secara tidak sengaja menggunakan data lilin masa depan "
        "dalam proses pembentukan fitur—misalnya menandai Order Block secara retroaktif setelah pantulan masa depan terjadi, "
        "atau membaca harga tertinggi/terendah lilin yang belum ditutup sempurna (intra-bar leakage). Model yang mengalami kebocoran temporal "
        "akan tampak berkinerja sempurna pada pengujian historis in-sample, namun langsung hancur ketika dihadapkan pada data out-of-sample akibat pergeseran distribusi "
        "(distribution shift). Oleh karena itu, diperlukan perancangan fitur kausal murni berbasis delayed confirmation yang menjamin 100% ketiadaan informasi masa depan."
    )

    add_body_p(
        "Ketiga, isolasi data internal aset tunggal serta pengabaian konteks intermarket DXY dan proksi siklus makroekonomi. "
        "Sebagian besar model yang dikembangkan dalam literatur hanya memanfaatkan data historis internal XAUUSD secara terisolasi pada satu timeframe operasional. "
        "Model tersebut mengabaikan fakta ekonometrika fundamental bahwa harga emas spot memiliki korelasi keterbalikan yang sangat kuat terhadap pergerakan "
        "Indeks Dolar Amerika Serikat (DXY) (Sayegh & Accary, 2026). Penguatan tajam DXY hampir selalu memicu penurunan harga emas dunia, dan sebaliknya. "
        "Selain itu, pasar emas sangat rentan terhadap guncangan siklus rilis kalender ekonomi berdampak tinggi (High-Impact Macroeconomic Events) "
        "seperti Non-Farm Payrolls (NFP), Consumer Price Index (CPI), dan Federal Open Market Committee (FOMC) (Nguyen et al., 2025). "
        "Model yang buta terhadap struktur intermarket DXY dan proksi kalender makroekonomi akan kerap mengalami kegagalan prediksi pada saat terjadi pergeseran rezim likuiditas global."
    )

    add_body_p(
        "Keempat, kerancuan metodologis antara evaluasi kemampuan prediktif model machine learning dan kebijakan eksekusi risiko finansial (scope creep). "
        "Banyak penelitian menggabungkan metrik akurasi statistik machine learning secara rancu dengan metrik keuntungan finansial, atau membebani model "
        "dengan arsitektur perangkat lunak sekunder (seperti retraining otomatis tanpa batas dan scalping multi-timeframe simultan) yang justru "
        "merusak konsistensi pembuktian ilmiah dan reproduksibilitas eksperimen. Diperlukan pemisahan arsitektur yang tegas antara lapisan inti inferensi machine learning, "
        "lapisan kebijakan penyaringan keyakinan selektif, dan lapisan manajemen risiko modal independen."
    )

    add_body_p(
        "Guna memecahkan rangkaian permasalahan tersebut, penelitian ini mengusulkan rancang bangun sistem prediksi berbasis algoritma "
        "Light Gradient Boosting Machine (LightGBM) menggunakan pendekatan multidomain 65 fitur kanonikal bebas kebocoran data masa depan "
        "pada skala waktu operasional 15 menit (M15). Algoritma LightGBM dipilih karena keunggulan arsitekturalnya dalam menangani data tabular finansial berdimensi tinggi. "
        "LightGBM menerapkan teknik Gradient-based One-Side Sampling (GOSS) untuk mempertahankan instans dengan gradien kesalahan besar serta Exclusive Feature Bundling (EFB) "
        "untuk mereduksi dimensi fitur tanpa kehilangan informasi esensial (Ke et al., 2017). Mekanisme pertumbuhan pohon berbasis daun (Leaf-wise Tree Growth) "
        "yang dioptimasi secara teratur memungkinkan LightGBM mencapai konvergensi log-loss yang lebih optimal dengan kecepatan pelatihan 10 hingga 20 kali lebih cepat "
        "dan efisiensi memori yang jauh lebih unggul dibandingkan Random Forest maupun XGBoost (Zhou et al., 2025; Du et al., 2023)."
    )

    add_body_p(
        "Penelitian ini mengadopsi arsitektur terstruktur Tiga Layer Sistem: "
        "(1) Layer A (Machine Learning Core): mengekstraksi 65 fitur multidomain mencakup geometri lilin M15, pola SMC kausal (OB, FVG, BOS, CHoCH, Sweep), "
        "Fibonacci dinamis, osilator momentum & volatilitas (RSI, ATR, BB, ADX), intermarket DXY baseline, proksi kalender makro (NFP, CPI, FOMC), "
        "jangkar tren multi-timeframe H1/H4 (EMA 50 & 200 berbasis shift kausal), zona spasial SMC, pita tren dinamis M15 (EMA 9/26 Ribbon), "
        "serta DXY Price Action dan Smart Money Tool (SMT) Divergence untuk menghasilkan estimasi probabilitas arah terkalibrasi pada horizon waktu 75 menit (T+5); "
        "(2) Layer B (Selective Confidence & Safety Filter): menerapkan ambang batas keyakinan selektif (Selective Threshold >= 60% untuk entri normal dan >= 65% untuk sniper entri) "
        "yang dipadukan dengan filter pengaman operasional (Live Hard News Guard, Max Spread, dan Zone Clearance) guna mengeliminasi sinyal berkualitas rendah; serta "
        "(3) Layer C (Capital Preservation & Dynamic Execution): mengeksekusi order mikro (lot 0.01) terintegrasi MetaTrader 5 API dengan perlindungan Stop Loss ketat (-$6.50), "
        "Take Profit adaptif sniper (+$11.00), proteksi penguncian impas otomatis (Auto Break-Even +$0.20 saat running +$2.50), dan Multi-Tier Trailing Lock."
    )

    add_body_p(
        "Untuk menjamin integritas ilmiah dan standar akademik yang dapat direplikasi, penelitian ini memberlakukan Protokol Pembekuan Model (Model Protocol Freeze) "
        "dengan ketentuan bahwa arsitektur 65 fitur kanonikal v5.2 dibekukan pasca-validasi tanpa penambahan fitur baru dan tanpa retraining dinamis. "
        "Hasil prediksi kemudian diuji secara empiris pada data uji independen out-of-sample dan pengujian forward testing pasar riil berjalan. "
        "Melalui pendekatan komprehensif ini, penelitian ini diharapkan dapat memberikan kontribusi ilmiah yang kokoh dalam bidang Teknik Informatika dan "
        "Computational Finance, membuktikan efektivitas algoritma LightGBM dalam klasifikasi deret waktu finansial multidomain, serta menghasilkan artefak sistem "
        "prediksi yang objektif, kausal, dan teruji di pasar keuangan global."
    )

    # =========================================================================
    # 1.2 RUMUSAN MASALAH
    # =========================================================================
    add_heading_1("1.2 Rumusan Masalah")
    add_body_p(
        "Berdasarkan latar belakang masalah yang telah diuraikan, rumusan masalah dalam penelitian skripsi ini dirumuskan sebagai berikut:",
        indent=False
    )
    rm_items = [
        "Bagaimana merancang dan mengimplementasikan pipeline rekayasa fitur multidomain (65 fitur kanonikal) yang mengintegrasikan geometri candlestick M15, "
        "mikrostruktur Smart Money Concepts kausal, tren multi-timeframe H1/H4, ribbon dinamis EMA 9/26, intermarket Indeks Dolar AS (DXY) Price Action & SMT POI, "
        "serta proksi kalender siklus makroekonomi tanpa menimbulkan bias kebocoran data masa depan (lookahead bias)?",
        
        "Bagaimana menerapkan dan mengoptimasi algoritma LightGBM Classifier untuk menghasilkan estimasi probabilitas arah pergerakan harga emas XAUUSD "
        "yang terkalibrasi pada horizon waktu 75 menit (lima candle M15 / T+5), serta bagaimana kinerja prediktifnya jika dibandingkan dengan algoritma pembanding "
        "(XGBoost dan Random Forest) yang dioptimasi pada kondisi pengujian yang adil (fair benchmark) berdasarkan metrik evaluasi klasifikasi statistik?",
        
        "Bagaimana efektivitas dan kinerja penerapan model LightGBM ketika diintegrasikan dengan mekanisme ambang batas keyakinan selektif (selective confidence threshold >= 60% dan >= 65%) "
        "serta kebijakan manajemen risiko asimetris independen (Fixed Stop Loss, Adaptive Take Profit, Auto Break-Even, dan Multi-Tier Trailing Lock) "
        "pada pengujian forward testing pasar riil MetaTrader 5?"
    ]
    for i, item in enumerate(rm_items, 1):
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.left_indent = Inches(0.39)
        p.paragraph_format.first_line_indent = Inches(-0.25)
        p.paragraph_format.space_after = Pt(4)
        run_num = p.add_run(f"{i}. ")
        run_num.bold = True
        run_num.font.name = 'Times New Roman'
        run_num.font.size = Pt(12)
        run_text = p.add_run(item)
        run_text.font.name = 'Times New Roman'
        run_text.font.size = Pt(12)

    # =========================================================================
    # 1.3 BATASAN MASALAH
    # =========================================================================
    add_heading_1("1.3 Batasan Masalah")
    add_body_p(
        "Agar pembahasan dalam penelitian ini tetap terfokus, mendalam, dan terarah sesuai dengan ruang lingkup keilmuan Teknik Informatika "
        "serta mencegah perluasan ruang lingkup (scope creep), ditetapkan batasan-batasan masalah sebagai berikut:",
        indent=False
    )
    bm_items = [
        "Objek instrumen finansial yang diteliti dibatasi secara spesifik pada pasangan mata uang komoditas Emas spot terhadap Dolar Amerika Serikat (XAUUSD) "
        "dalam bentuk kontrak Contract for Difference (CFD) yang diselesaikan secara tunai (cash-settled) tanpa serah terima fisik komoditas.",
        
        "Skala waktu operasional utama (primary operational timeframe) difokuskan tunggal pada timeframe 15 menit (M15) sebagai representasi horizon intraday swing yang stabil. "
        "Data pada skala waktu yang lebih tinggi (H1 dan H4) digunakan murni secara kausal (shift-1) sebagai konfirmasi konteks tren makroekonomi.",
        
        "Variabel masukan (fitur independen) dibatasi pada 65 fitur kanonikal multidomain (v5.2 Frozen Protocol) yang terbagi ke dalam: "
        "Geometri Candlestick (Fitur 1–3), Struktur SMC & Imbalance Kausal (Fitur 4–15), Fibonacci Dinamis (Fitur 16–19), "
        "Osilator & Volatilitas (Fitur 20–25), Intermarket DXY Baseline & Proksi Kalender Makro (Fitur 26–32), Konteks Multi-Timeframe H1/H4 (Fitur 33–38), "
        "Dinamika Lilin & Anchor Spasial (Fitur 39–44), Integrasi Zona Spasial SMC (Fitur 45–50), Ribbon Dinamis EMA 9/26 M15 (Fitur 51–56), "
        "serta DXY Price Action & SMT POI (Fitur 57–65).",
        
        "Variabel berita makroekonomi (NFP, CPI, FOMC) pada pembentukan model Layer A diklasifikasikan secara formal sebagai Calendar-Based Macro-Event Proxy "
        "(proksi siklus kalender berbasis tanggal dan hari), bukan sebagai kalender rilis angka aktual. Data rilis aktual dipisahkan sebagai filter pengaman operasional live.",
        
        "Algoritma machine learning utama yang diteliti adalah Light Gradient Boosting Machine (LightGBM) Classifier, dengan algoritma pembanding "
        "terbatas pada Extreme Gradient Boosting (XGBoost) Classifier dan Random Forest (RF) Classifier yang sama-sama dioptimasi pada dataset dan protokol evaluasi yang identik.",
        
        "Target prediksi didefinisikan secara baku sebagai klasifikasi biner arah pergerakan harga pada horizon waktu 75 menit (ekuivalen lima candle M15 / T+5): "
        "label 1 merepresentasikan penutupan harga naik (Close_t+5 > Close_t) dan label 0 merepresentasikan penutupan harga turun atau stagnan (Close_t+5 <= Close_t). "
        "Model dibekukan secara statis (Frozen Canonical Model) pasca-validasi tanpa mekanisme retraining adaptif dinamis.",
        
        "Pengujian penerapan model pada pasar riil (live forward testing) dilakukan secara otomatis melalui MetaTrader 5 Python API pada akun forward testing "
        "dengan saldo evaluasi awal $500.00 USD, ukuran lot tetap terkontrol (0.01 lot), Stop Loss tetap 65 pip (-$6.50), Take Profit adaptif normal 85 pip (+8.50) "
        "dan sniper 110 pip (+11.00), serta kebijakan Auto Break-Even (+$0.20 saat profit floating mencapai +$2.50).",
        
        "Lingkungan pengembangan perangkat lunak dan komputasi menggunakan bahasa pemrograman Python 3 dengan pustaka utama: "
        "lightgbm, scikit-learn, MetaTrader5, pandas, numpy, joblib, dan openpyxl."
    ]
    for i, item in enumerate(bm_items, 1):
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.left_indent = Inches(0.39)
        p.paragraph_format.first_line_indent = Inches(-0.25)
        p.paragraph_format.space_after = Pt(4)
        run_num = p.add_run(f"{i}. ")
        run_num.bold = True
        run_num.font.name = 'Times New Roman'
        run_num.font.size = Pt(12)
        run_text = p.add_run(item)
        run_text.font.name = 'Times New Roman'
        run_text.font.size = Pt(12)

    # =========================================================================
    # 1.4 TUJUAN PENELITIAN
    # =========================================================================
    add_heading_1("1.4 Tujuan Penelitian")
    add_body_p("Tujuan yang hendak dicapai dalam penelitian skripsi ini adalah:", indent=False)
    tp_items = [
        "Membangun dan memvalidasi pipeline rekayasa fitur multidomain (65 fitur kanonikal) yang mengintegrasikan data teknikal M15, "
        "struktur mikro Smart Money Concepts, tren multi-timeframe H1/H4, ribbon intraday EMA 9/26, intermarket DXY, dan proksi kalender makro "
        "secara sinkron dan bebas dari kebocoran data masa depan (lookahead bias).",
        
        "Mengembangkan dan menganalisis kinerja model LightGBM Classifier dalam menghasilkan estimasi probabilitas arah pergerakan harga XAUUSD "
        "pada horizon waktu 75 menit (T+5), serta membuktikan keunggulan komparatifnya terhadap algoritma XGBoost dan Random Forest "
        "berdasarkan metrik evaluasi klasifikasi statistik (ROC-AUC, Log Loss, Brier Score, Precision, Recall, dan F1-Score).",
        
        "Mengevaluasi kinerja operasional model LightGBM yang dipadukan dengan ambang keyakinan selektif (confidence gate >= 60% dan >= 65%) "
        "dan arsitektur manajemen risiko asimetris (Fixed SL, Adaptive Sniper TP, Auto Break-Even, dan Trailing Lock) "
        "melalui pengujian forward testing pasar riil terintegrasi MetaTrader 5 API."
    ]
    for i, item in enumerate(tp_items, 1):
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.left_indent = Inches(0.39)
        p.paragraph_format.first_line_indent = Inches(-0.25)
        p.paragraph_format.space_after = Pt(4)
        run_num = p.add_run(f"{i}. ")
        run_num.bold = True
        run_num.font.name = 'Times New Roman'
        run_num.font.size = Pt(12)
        run_text = p.add_run(item)
        run_text.font.name = 'Times New Roman'
        run_text.font.size = Pt(12)

    # =========================================================================
    # 1.5 MANFAAT PENELITIAN
    # =========================================================================
    add_heading_1("1.5 Manfaat Penelitian")
    add_body_p(
        "Hasil dari penelitian tugas akhir ini diharapkan dapat memberikan kontribusi dan manfaat yang nyata, "
        "baik secara teoretis maupun praktis, sebagai berikut:",
        indent=False
    )
    
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run("1. Manfaat Teoretis (Akademik & Keilmuan Teknik Informatika):")
    r.bold = True
    r.font.name = 'Times New Roman'
    add_body_p(
        "a. Memberikan kontribusi ilmiah dalam bidang Applied Machine Learning dan Data Mining pada deret waktu finansial (Financial Time Series), "
        "khususnya mengenai efektivitas algoritma Gradient Boosting berbasis histogram (LightGBM) dalam memproses data tabular berdimensi tinggi "
        "dan mengatasi tantangan non-stasioneritas pasar.",
        indent=True
    )
    add_body_p(
        "b. Menyajikan bukti empiris mengenai keunggulan formulasi klasifikasi probabilitas arah diskrit terkalibrasi dibandingkan pendekatan regresi harga nominal "
        "yang selama ini rentan terhadap ilusi spurious regression dan lagging bias pada pemodelan harga komoditas.",
        indent=True
    )
    add_body_p(
        "c. Menjadi rujukan akademik mengenai protokol perancangan fitur kausal anti-leakage yang ketat pada integrasi data lintas-domain "
        "(Smart Money Concepts, Multi-Timeframe, Intermarket DXY, dan Proksi Makroekonomi).",
        indent=True
    )

    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run("2. Manfaat Praktis (Praktisi, Trader Ritel, & Industri Finansial):")
    r.bold = True
    r.font.name = 'Times New Roman'
    add_body_p(
        "a. Menyediakan sistem pendukung keputusan (Decision Support System) dan otomasi perdagangan yang rasional, disiplin, dan objektif "
        "guna mengeliminasi bias psikologis emosional (seperti greed, fear, dan overtrading) yang kerap merugikan pelaku pasar ritel.",
        indent=True
    )
    add_body_p(
        "b. Menghadirkan model penyaringan sinyal berkualitas tinggi melalui mekanisme seleksi keyakinan (Selective Threshold >= 60% dan Sniper >= 65%) "
        "sehingga sistem mampu menahan diri dan berada pada posisi standby ketika kondisi pasar tidak memiliki arah yang jelas (choppy/sideways).",
        indent=True
    )
    add_body_p(
        "c. Memberikan referensi implementasi integrasi MetaTrader 5 API dengan arsitektur manajemen risiko modal asimetris (Fixed SL, Adaptive TP, dan Auto Break-Even) "
        "yang efektif menjaga keutuhan modal dan membatasi drawdown pada kondisi pasar global yang bergejolak.",
        indent=True
    )

    # =========================================================================
    # 1.6 TAHAPAN PENELITIAN
    # =========================================================================
    add_heading_1("1.6 Tahapan Penelitian")
    add_body_p(
        "Penelitian tugas akhir ini dilaksanakan melalui serangkaian tahapan terstruktur yang mengadopsi kerangka kerja "
        "standar industri Cross-Industry Standard Process for Data Mining (CRISP-DM) yang telah disesuaikan secara khusus "
        "untuk kebutuhan komputasi rekayasa sistem perdagangan algoritmik finansial kausal. Tahapan penelitian diuraikan sebagai berikut:",
        indent=False
    )
    tahapan_items = [
        "Fase Studi Literatur dan Identifikasi Masalah: Melakukan telaah teoretis mendalam terhadap literatur ilmiah terkini mengenai "
        "algoritma Gradient Boosting (LightGBM, XGBoost, Random Forest), mikrostruktur pasar Smart Money Concepts (Order Block, FVG, BOS, CHoCH), "
        "dinamika transmisi intermarket Indeks Dolar AS (DXY), proksi siklus kalender makroekonomi (NFP, CPI, FOMC), "
        "serta prinsip-prinsip evaluasi klasifikasi deret waktu finansial guna merumuskan research gap yang kokoh dan bebas dari kerancuan regresi nominal.",
        
        "Fase Pengumpulan Data (Data Collection): Mengumpulkan data sekunder deret waktu finansial melalui penarikan candle historis pada terminal MetaTrader 5 broker teregulasi "
        "pada instrumen emas XAUUSD untuk timeframe M15 (50.000 candle), timeframe H1 (10.000 candle), dan timeframe H4 (5.000 candle). "
        "Selain itu, dihimpun pula data historis Indeks Dolar AS (DXY) sebanyak 50.000 candle M15 yang tersinkronisasi sempurna pada zona waktu server broker yang sama.",
        
        "Fase Pra-pengolahan Data dan Rekayasa Fitur (Data Preparation & Feature Engineering): Membersihkan data dari anomali dan missing values, "
        "menyelaraskan stempel waktu lintas pasar menggunakan ffill tanpa future backfill, serta mengonstruksi 65 variabel fitur prediktif multidomain. "
        "Seluruh fitur dirancang secara kausal murni (delayed confirmation t-2 untuk Order Block dan shift-1 untuk data MTF H1/H4). "
        "Tahap ini juga mencakup pembentukan label biner target arah penutupan harga pada horizon 75 menit (T+5), dilanjutkan dengan pembagian dataset secara kronologis (time-series split) "
        "menjadi data latih, data validasi, dan data uji independen out-of-sample.",
        
        "Fase Pemodelan dan Pelatihan Model (Modeling): Melatih model klasifikasi LightGBM dengan skema Leaf-wise Tree Growth, "
        "mengaktifkan row bagging 80% per iterasi (subsample=0.8, subsample_freq=1), menerapkan colsample_bytree 80%, serta melakukan hyperparameter tuning sistematis. "
        "Model pembanding (XGBoost Classifier dan Random Forest Classifier) turut dilatih dan dioptimasi menggunakan dataset dan prosedur yang setara guna memastikan perbandingan yang adil (fair benchmark).",
        
        "Fase Evaluasi Model Komparatif & Analisis Kepentingan Fitur: Mengevaluasi dan membandingkan performa prediktif model LightGBM Tuned terhadap "
        "XGBoost dan Random Forest pada dataset uji independen out-of-sample menggunakan metrik evaluasi klasifikasi statistik (ROC-AUC, Log Loss, Brier Score, Precision, Recall, F1-Score). "
        "Tahap ini juga mencakup analisis kontribusi domain fitur berdasarkan Normalized Relative Feature Gain guna membuktikan kontribusi empiris masing-masing pilar fitur.",
        
        "Fase Pembangunan Sistem Tiga Layer & Integrasi Eksekusi (System Development): Mengembangkan sistem terintegrasi yang memisahkan Layer A (ML Core), "
        "Layer B (Selective Confidence & Safety Filter), dan Layer C (Capital Preservation & Dynamic Execution via MetaTrader 5 API). "
        "Model dibekukan secara resmi (v5.2 Frozen Protocol) untuk menjamin stabilitas evaluasi tanpa overfitting retraining dinamis.",
        
        "Fase Pengujian Forward Testing Pasar Riil (Deployment & Verification): Menguji operasional sistem pada kondisi pasar riil berjalan (live forward testing) "
        "melalui MetaTrader 5 API pada akun terstandardisasi $500.00 USD, mencatat data primer log transaksi operasional secara real-time dan otomatis, memverifikasi keselarasan arah model terhadap pasar, "
        "serta mengevaluasi metrik kinerja finansial (Win Rate, Profit Factor, Maximum Drawdown, Return on Investment).",
        
        "Fase Penyusunan Dokumentasi dan Laporan Skripsi: Menyusun laporan skripsi secara menyeluruh dan sistematis sesuai dengan kaidah ilmiah "
        "dan format baku yang berlaku di Program Studi Informatika, Fakultas Teknik Industri, UPN 'Veteran' Yogyakarta."
    ]
    for i, item in enumerate(tahapan_items, 1):
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.left_indent = Inches(0.39)
        p.paragraph_format.first_line_indent = Inches(-0.25)
        p.paragraph_format.space_after = Pt(4)
        run_num = p.add_run(f"{i}. ")
        run_num.bold = True
        run_num.font.name = 'Times New Roman'
        run_num.font.size = Pt(12)
        run_text = p.add_run(item)
        run_text.font.name = 'Times New Roman'
        run_text.font.size = Pt(12)

    # =========================================================================
    # 1.7 SISTEMATIKA PENULISAN
    # =========================================================================
    add_heading_1("1.7 Sistematika Penulisan")
    add_body_p(
        "Sistematika penulisan laporan tugas akhir ini disusun ke dalam lima bab utama sebagai berikut:",
        indent=False
    )
    sistematika_items = [
        "BAB I PENDAHULUAN: Bab ini memuat latar belakang masalah mengenai volatilitas pasar emas XAUUSD, kelemahan analisis teknikal klasik, "
        "potensi algoritma LightGBM dan mikrostruktur Smart Money Concepts kausal, pemisahan tegas klasifikasi arah versus regresi nominal, "
        "rumusan masalah, batasan masalah, tujuan penelitian, manfaat penelitian, tahapan penelitian, serta sistematika penulisan laporan skripsi.",
        
        "BAB II TINJAUAN PUSTAKA: Bab ini menyajikan landasan teoretis yang komprehensif mengenai instrumen emas spot XAUUSD, "
        "transmisi intermarket Indeks Dolar AS (DXY), proksi siklus kalender makroekonomi, mikrostruktur pasar Smart Money Concepts (Order Block, FVG, BOS, CHoCH, Sweep), "
        "formulasi matematis algoritma machine learning (LightGBM, XGBoost, Random Forest), kajian literatur penelitian terdahulu (state-of-the-art) dan research gap, "
        "serta metrik evaluasi klasifikasi statistik dan kinerja perdagangan kuantitatif.",
        
        "BAB III METODE PENELITIAN: Bab ini menguraikan secara mendalam rancangan alur penelitian, prosedur pengumpulan data multi-sumber, "
        "rekayasa 65 fitur kanonikal multidomain bebas lookahead bias, pembentukan target arah horizon 75 menit (T+5), pembagian dataset kronologis, "
        "prosedur pelatihan dan optimasi hyperparameter model LightGBM serta model pembanding, rancangan arsitektur Tiga Layer Sistem (ML Core, Confidence Gate, dan Risk Policy), "
        "protokol pembekuan model (Frozen Protocol), serta desain pengujian forward testing pasar riil terintegrasi MetaTrader 5 API.",
        
        "BAB IV HASIL DAN PEMBAHASAN: Bab ini menyajikan hasil eksperimen rekayasa fitur kausal, hasil pelatihan dan optimasi model, "
        "perbandingan kinerja komparatif antara LightGBM Tuned, XGBoost Tuned, dan Random Forest Tuned pada data uji independen out-of-sample, "
        "analisis feature importance berbasis Normalized Relative Feature Gain, analisis empiris pengaruh ambang keyakinan terhadap directional accuracy, "
        "serta evaluasi hasil pengujian forward testing pasar riil pada terminal MetaTrader 5.",
        
        "BAB V KESIMPULAN DAN SARAN: Bab ini memuat kesimpulan menyeluruh yang menjawab secara tuntas seluruh rumusan masalah penelitian "
        "berdasarkan temuan empiris yang diperoleh, serta menyajikan saran-saran strategis bagi pengembangan sistem dan penelitian lanjutan di masa mendatang."
    ]
    for i, item in enumerate(sistematika_items, 1):
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.left_indent = Inches(0.39)
        p.paragraph_format.first_line_indent = Inches(-0.25)
        p.paragraph_format.space_after = Pt(4)
        run_num = p.add_run(f"{i}. ")
        run_num.bold = True
        run_num.font.name = 'Times New Roman'
        run_num.font.size = Pt(12)
        run_text = p.add_run(item)
        run_text.font.name = 'Times New Roman'
        run_text.font.size = Pt(12)

    # Output paths
    base_dir = r"d:\SKRIPSI INFORMATIKA"
    path_utama = os.path.join(base_dir, "01_DOKUMEN_SKRIPSI", "Naskah_Draf_Utama", "DRAF_BAB_1_SKRIPSI_DRAF_2_REVISI_AUDIT_65_FITUR.docx")
    path_arsip = os.path.join(base_dir, "01_DOKUMEN_SKRIPSI", "Arsip_Revisi_Lama", "DRAF_BAB_1_SKRIPSI_REVISI_FINAL_DRAF_2.docx")
    path_standar = os.path.join(base_dir, "01_DOKUMEN_SKRIPSI", "Naskah_Draf_Utama", "DRAF_BAB_1_SKRIPSI_NOUVAL_TERBARU_STANDAR_UPNVY.docx")

    os.makedirs(os.path.dirname(path_utama), exist_ok=True)
    os.makedirs(os.path.dirname(path_arsip), exist_ok=True)

    doc.save(path_utama)
    doc.save(path_arsip)
    doc.save(path_standar)

    print("[SUCCESS] Draf 2 Bab 1 (Sub-bab 1.1 s/d 1.7 Murni Tanpa Tabel) berhasil dibuat dan disimpan ke:")
    print(f"  1. {path_utama}")
    print(f"  2. {path_arsip}")
    print(f"  3. {path_standar}")
    return path_utama

if __name__ == '__main__':
    create_bab1_draf2()
