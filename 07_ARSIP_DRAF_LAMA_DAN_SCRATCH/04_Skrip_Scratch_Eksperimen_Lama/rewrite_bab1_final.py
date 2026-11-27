# -*- coding: utf-8 -*-
"""
Script untuk merevisi Bab I pada DRAF NASKAH SKRIPSI LENGKAP bersih.docx
Berdasarkan rekomendasi auditor Claude dengan penyesuaian keadaan sesungguhnya:
- Master 97 Fitur Kanonikal Multidomain (NewDXY-97F)
- Sitasi mutakhir 5 tahun terakhir (2021-2026) + seminal foundations
- Format baku UPN (Pernyataan Masalah, 7 sub-bab Bab I, isomorfisme tujuan)
- Selective Prediction masuk ke RM 3 & Tujuan 3
- Data empiris konkret (WGC 2024, volatilitas harian ekstrem Jan 2026)
- Pembaruan Daftar Pustaka di akhir dokumen
"""

import os
import shutil
import docx
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

p_src = r"d:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF NASKAH SKRIPSI LENGKAP bersih.docx"
p_dl = r"c:\Users\nouval\Downloads\DRAF NASKAH SKRIPSI LENGKAP bersih.docx"

def apply_revision(file_path):
    print(f"=== Memproses Berkas: {file_path} ===")
    if not os.path.exists(file_path):
        print(f"File tidak ditemukan: {file_path}")
        return
        
    # Backup sebelum rewrite
    bak_path = file_path.replace(".docx", "_BACKUP_PRE_BAB1.docx")
    shutil.copyfile(file_path, bak_path)
    print(f"Backup berhasil dibuat di: {bak_path}")
    
    doc = docx.Document(file_path)
    
    # 1. Update Abstrak (p.123) and Abstract (p.131) to 97 fitur
    p123 = doc.paragraphs[123]
    if "65 fitur" in p123.text:
        p123.text = p123.text.replace("65 fitur", "97 fitur")
        print("Updated Abstrak p.123 to 97 fitur")
    elif "97 fitur" not in p123.text:
        p123.text = p123.text.replace("fitur prediktor", "97 fitur prediktor")
        print("Ensured 97 fitur in Abstrak p.123")
        
    p131 = doc.paragraphs[131]
    if "65 canonical" in p131.text:
        p131.text = p131.text.replace("65 canonical", "97 canonical")
        print("Updated Abstract p.131 to 97 features")
    elif "97 canonical" not in p131.text:
        p131.text = p131.text.replace("canonical multidomain", "97 canonical multidomain")
        print("Ensured 97 features in Abstract p.131")

    # Locate Bab 1 start and Bab 2 start
    p_b1_start = None
    p_b2_start = None
    for i, p in enumerate(doc.paragraphs):
        txt = p.text.strip().upper()
        if "PENDAHULUAN" in txt and p.style.name.startswith("Heading 1"):
            p_b1_start = i
        if "TINJAUAN PUSTAKA" in txt and p.style.name.startswith("Heading 1"):
            p_b2_start = i
            break
            
    print(f"Bab 1 Heading 1 di indeks: {p_b1_start}, Bab 2 Heading 1 di indeks: {p_b2_start}")
    if p_b1_start is None or p_b2_start is None:
        raise ValueError("Gagal mendeteksi batas Bab 1 dan Bab 2!")

    # 1.1 Latar Belakang Masalah (7 paragraf padat, runtut, fakta konkret, sitasi 2021-2026)
    p_1_1 = [
        ("Emas yang diperdagangkan terhadap Dolar Amerika Serikat (XAUUSD) merupakan salah satu instrumen keuangan paling likuid di dunia dengan estimasi perputaran transaksi harian global mencapai US$361 miliar pada tahun 2024, di mana perdagangan over-the-counter (OTC) di pasar London mengalokasikan lebih dari US$180 miliar per hari (World Gold Council, 2024). Pergerakan harganya dipengaruhi secara simultan oleh penawaran dan permintaan fisik, ekspektasi kebijakan suku bunga acuan Federal Reserve, dinamika inflasi, serta sentimen lindung nilai (safe haven) geopolitik global (Herley et al., 2024). Karakteristik ini memicu fluktuasi harga yang dinamis dan non-ergodik, di mana volatilitas intraday dapat meningkat tajam saat ketidakpastian pasar meledak—seperti anomali kejatuhan harian hingga 9% pada awal tahun 2026 pasca pembentukan rekor tertinggi (Morningstar, 2026). Tingginya rasio derau terhadap sinyal (noise-to-signal ratio) serta kehadiran ekor tebal (fat tails) pada distribusi imbal hasil menjadikan peramalan arah pergerakan harga XAUUSD pada kerangka waktu intraday sebagai tantangan komputasional yang kompleks sekaligus sangat relevan bagi pengembangan sistem pendukung keputusan (decision support system).", "Normal"),
        ("Dalam praktik analisis pergerakan harga finansial, analisis teknikal konvensional berbasis osilator momentum seperti Relative Strength Index (RSI), Moving Average Convergence Divergence (MACD), dan Bollinger Bands banyak digunakan sebagai fitur masukan model peramalan harga emas (Dael, 2026; Zhang, 2024). Namun, karena indikator tersebut dihitung dari rata-rata pergerakan harga historis, sinyal yang dihasilkan cenderung mengalami keterlambatan (lagging), kurang konsisten pada rezim pasar mendatar (sideways), serta rentan menghasilkan performa semu yang sulit digeneralisasi pada data intraday berfrekuensi tinggi (Deep et al., 2024). Sebagai alternatif, pendekatan Smart Money Concepts (SMC) dan Inner Circle Trader (ICT) berkembang di kalangan praktisi untuk mengidentifikasi jejak ketidakseimbangan likuiditas institusional melalui pola struktural seperti Fair Value Gap (FVG), Order Block (OB), Break of Structure (BOS), Change of Character (CHoCH), dan Liquidity Sweep. Kendati demikian, pola-pola tersebut selama ini diidentifikasi secara visual dan subjektif. Penelitian ini mengatasi kelemahan tersebut dengan memformulasikan pola SMC secara deterministik-matematis berbasis aturan kausal lilin tertutup, memperlakukannya murni sebagai representasi geometri spasial mikrostruktur harga dan bukan sebagai klaim atas aktivitas institusi tertentu.", "Normal"),
        ("Selain informasi mikrostruktur internal XAUUSD, dinamika pasar modern menuntut integrasi informasi eksternal lintas pasar (intermarket) dan konteks tren lintas kerangka waktu (multi-timeframe). Karena harga emas berdenominasi Dolar AS, dinamika Indeks Dolar Amerika Serikat (DXY) memiliki korelasi transmisi yang erat, di mana hubungannya bergerak berlawanan arah pada kondisi bursa normal namun dapat bertransformasi menjadi searah saat terjadi tekanan likuiditas global ekstrem (Herley et al., 2024). Di samping itu, pengamatan pada kerangka waktu yang lebih tinggi (H1 dan H4) memberikan jangkar tren fraktal yang menyaring derau mikro pada kerangka waktu 15 menit (M15), sementara jadwal rilis peristiwa makroekonomi berdampak tinggi secara berkala memicu lonjakan volatilitas. Namun demikian, penggabungan fitur heterogen ini memiliki risiko tinggi terjadinya kebocoran informasi masa depan (lookahead bias). Oleh karena itu, seluruh variabel prediktor wajib direkayasa secara ketat hanya menggunakan lilin yang telah resmi ditutup pada t-1 (closed candle) dengan penyelarasan waktu as-of backward alignment guna menjamin kepatuhan kausalitas temporal (López de Prado, 2018).", "Normal"),
        ("Kelemahan mendasar pada pemodelan deret waktu finansial konvensional terletak pada formulasi target prediksi yang memaksakan regresi titik nominal (yt+1) atau klasifikasi arah satu langkah ke depan (Ct+1 > Ct). Pendekatan tersebut rentan menghasilkan akurasi semu akibat perilaku acak pasar (random walk) serta mengabaikan lintasan jalur pergerakan harga (path-dependency). Untuk mengatasi masalah ini, penelitian ini merumuskan target prediksi sebagai klasifikasi probabilistik tiga kelas (Noise = 0, Buy = 1, Sell = 2) menggunakan metode Path-Dependent Scale-Invariant Triple Barrier (López de Prado, 2018; Bieganowski & Ślepaczuk, 2024). Horizon waktu ditetapkan sebesar 48 bar M15 (ekuivalen 12 jam bursa), yang secara logis mencakup rotasi penuh satu siklus sesi perdagangan utama dunia (London hingga New York overlap) untuk memberikan ruang pembentukan momentum harga yang memadai. Guna menjamin integritas temporal pada evaluasi data uji, pembagian dataset kronologis ditegakkan dengan boundary purging buffer dan embargo sebesar 96 bar M15 (dua kali horizon prediksi) guna melenyapkan tumpang tindih label antarfase latih dan uji secara deterministik.", "Normal"),
        ("Persoalan kritis lainnya pada sistem klasifikasi finansial adalah keharusan memaksakan prediksi pada setiap langkah waktu, padahal pasar kerap berada dalam kondisi konsolidasi tanpa arah yang didominasi derau murni. Pemaksaan keputusan pada kondisi ketidakpastian tinggi memicu akumulasi transaksi salah (false positives). Untuk menyelesaikan persoalan ini, penelitian ini menerapkan paradigma Selective Prediction with Reject Option (Chow, 1970; Hendrickx et al., 2024), di mana sistem klasifikasi diberikan hak untuk abstensi (beralih ke status STANDBY) apabila selisih margin keyakinan directional model berada di bawah ambang batas toleransi (|P(Buy) - P(Sell)| < theta) atau ketika indikator volatilitas mengindikasikan dominasi derau. Mekanisme ini memastikan sistem hanya menerbitkan keputusan rekomendasi aktif BUY atau SELL ketika tingkat keyakinan directional model terbukti signifikan secara statistik.", "Normal"),
        ("Sejumlah penelitian terdahulu telah mengeksplorasi algoritma pembelajaran mesin untuk peramalan harga emas. Jabeur et al. (2024) menerapkan XGBoost dan nilai interaksi SHAP untuk memprediksi harga emas harian namun terbatas pada cakupan makro univariat tanpa resolusi intraday. Zhang (2024) membandingkan model Random Forest, SVR, dan XGBoost untuk memprediksi imbal hasil relatif emas dengan fitur teknikal konvensional, sedangkan Dael (2026) memprediksi arah emas berbasis walk-forward validation namun hanya mengandalkan fitur teknikal terisolasi. Sepengetahuan penulis, belum ada penelitian yang secara simultan menggabungkan: (1) formulasi klasifikasi tiga kelas berbasis Triple Barrier horizon 48 bar M15, (2) formalisasi deterministik pola SMC kausal bersama transmisi intermarket DXY, multi-timeframe H1/H4, dan dinamika makroekonomi, (3) protokol ketat pencegahan kebocoran temporal (closed candle t-1 dan purging buffer 96 bar), serta (4) evaluasi Selective Prediction with Reject Option dalam satu kerangka kerja komputasi yang terkalibrasi.", "Normal"),
        ("Berdasarkan kesenjangan tersebut, penelitian ini menerapkan algoritma Light Gradient Boosting Machine (LightGBM) untuk memprediksi probabilitas arah pergerakan harga XAUUSD M15. LightGBM dipilih karena efisiensi komputasi dan akurasinya yang superior pada data tabular berdimensi tinggi berkat mekanisme Gradient-based One-Side Sampling (GOSS) dan Exclusive Feature Bundling (EFB) (Ke et al., 2017), di mana algoritma berbasis pohon terbukti secara empiris masih mengungguli arsitektur deep learning pada dataset tabular heterogen (Grinsztajn et al., 2022). Kinerja diskriminatif model usulan (LightGBM Tuned) dievaluasi secara komparatif terhadap model pembanding (LightGBM Baseline, XGBoost, Random Forest, dan Dummy Classifier) pada data uji out-of-sample (OOS) kronologis. Selain itu, kontribusi masing-masing kelompok informasi dianalisis secara terukur melalui Normalized Relative Feature Gain dan pengujian ablasi Leave-One-Domain-Out (LODO) guna membuktikan signifikansi setiap domain prediktor secara objektif tanpa mengklaim hubungan sebab-akibat.", "Normal")
    ]
    
    # 1.2 Rumusan Masalah (Format Kalimat Pernyataan Baku UPN)
    p_1_2_pre = ("Berdasarkan latar belakang masalah yang telah diuraikan, rumusan masalah dalam penelitian ini dirumuskan ke dalam bentuk kalimat pernyataan sebagai berikut:", "Normal")
    p_1_2 = [
        ("1. Tingginya volatilitas dan derau acak pada pergerakan harga intraday XAUUSD M15 memerlukan perancangan sistem klasifikasi probabilistik tiga kelas (Noise, Buy, Sell) berbasis metode Triple Barrier dengan horizon 48 bar M15 serta rekayasa Master 97 Fitur Kanonikal Multidomain yang disinkronkan secara kausal pada formasi closed candle t-1 bebas kebocoran masa depan (lookahead bias).", "Normal"),
        ("2. Potensi bias overfitting pada data tabular deret waktu finansial menuntut evaluasi kinerja generalisasi diskriminatif dan kualitas estimasi probabilitas model LightGBM Tuned dibandingkan dengan model baseline (LightGBM Baseline, Random Forest, XGBoost, dan Dummy Classifier) pada data uji out-of-sample (OOS) kronologis dengan protokol purging buffer 96 bar.", "Normal"),
        ("3. Ketiadaan penyaringan ketidakpastian memicu keputusan berlebih (false positives) pada kondisi pasar konsolidasi, sehingga mekanisme prediksi selektif (Selective Prediction with Reject Option) yang menghasilkan keputusan rekomendasi BUY, SELL, atau STANDBY perlu dievaluasi efektivitasnya berdasarkan tingkat cakupan (coverage) dan akurasi selektif yang dihasilkan.", "Normal"),
        ("4. Kebutuhan pembuktian signifikansi masing-masing domain informasi menuntut analisis kontribusi fitur prediktor secara kuantitatif melalui Normalized Relative Feature Gain serta pengujian ablasi Leave-One-Domain-Out (LODO) pada domain intermarket DXY, konteks multi-timeframe H1/H4, dinamika makroekonomi, serta mikrostruktur SMC dan geometri harga.", "Normal")
    ]
    
    # 1.3 Batasan Masalah
    p_1_3_pre = ("Penelitian ini dibatasi agar pembahasan tetap terfokus pada ranah keilmuan Teknik Informatika dan penerapan algoritma pembelajaran mesin untuk klasifikasi deret waktu finansial. Batasan masalah ditetapkan sebagai berikut:", "Normal")
    p_1_3 = [
        ("1. Objek penelitian adalah instrumen emas spot dunia terhadap Dolar AS (XAUUSD) dengan kerangka waktu utama 15 menit (M15). Data historis diperoleh melalui terminal MetaTrader 5 dari server broker Exness pada rentang waktu kronologis 1 Juli 2024 s.d. 13 November 2026. Data Indeks Dolar AS (DXY) diperoleh dari instrumen DXY pada broker yang sama dan diselaraskan secara kausal (as-of backward alignment).", "List Paragraph"),
        ("2. Target prediksi berupa klasifikasi probabilistik tiga kelas, yaitu Noise (0), Buy (1), dan Sell (2), yang dibentuk menggunakan metode Path-Dependent Scale-Invariant Triple Barrier dengan batas atas Take Profit (TP), batas bawah Stop Loss (SL), dan batas horizon waktu 48 bar M15 (12 jam bursa).", "List Paragraph"),
        ("3. Algoritma pembelajaran mesin yang digunakan adalah Light Gradient Boosting Machine (LightGBM) dalam dua konfigurasi (LightGBM Baseline dan LightGBM Tuned), serta dievaluasi terhadap tiga model pembanding: XGBoost Classifier, Random Forest Classifier, dan Dummy Classifier.", "List Paragraph"),
        ("4. Fitur prediktor dibatasi pada inventaris Master 97 Fitur Kanonikal Multidomain (NewDXY-97F) yang dirancang hanya menggunakan informasi yang tersedia pada waktu keputusan prediksi. Fitur terbagi ke dalam empat domain resmi: Intermarket DXY Upgraded (12 fitur); Konteks Multi-Timeframe XAUUSD H1 dan H4 (13 fitur); Dinamika Makroekonomi dan Sesi Bursa (11 fitur); serta Mikrostruktur Internal SMC, Geometri Candlestick, dan Volatilitas (61 fitur).", "List Paragraph"),
        ("5. Fitur makroekonomi dan sesi bursa (11 fitur) dibentuk dari 4 proksi kalender peristiwa berdampak tinggi (NFP, CPI, PPI, FOMC), 3 penanda jarak temporal rilis berita kausal, 2 penanda sesi bursa utama (London, New York, Asia overlap), serta 2 fitur volatilitas rezim makro. Seluruh data makro diselaraskan secara kausal dengan stempel waktu broker MT5 bebas kebocoran masa depan (lookahead bias).", "List Paragraph"),
        ("6. Seluruh fitur dihitung secara deterministik hanya menggunakan nilai lilin yang telah resmi ditutup pada t-1 (closed candle) dengan konfirmasi t-2. Penyelarasan data antar-timeframe dan antar-instrumen menerapkan backward merge_asof tanpa interpolasi masa depan (zero lookahead leakage).", "List Paragraph"),
        ("7. Dataset mencakup total 56.205 bar M15 yang dipartisi secara kronologis murni: Data Latih sebanyak 51.061 bar M15 (90,85%), jeda Purging Buffer dan Embargo sebanyak 96 bar M15 (dua kali horizon prediksi), Data Uji Out-of-Sample (OOS) sebanyak 5.000 bar M15 (8,90%), serta Forward Buffer sebanyak 48 bar M15. Pengujian pada satu jendela OOS kronologis menjadi batasan generalisasi model.", "List Paragraph"),
        ("8. Evaluasi model pembelajaran mesin dibatasi pada metrik evaluasi data science standar: Directional Accuracy, Precision, Recall, Macro F1-Score, ROC-AUC, serta metrik kalibrasi probabilitas Logarithmic Loss dan Brier Score. Evaluasi prediksi selektif diukur melalui tingkat cakupan (coverage) dan akurasi selektif pada variasi ambang keyakinan.", "List Paragraph"),
        ("9. Model klasifikasi yang diuji merupakan model statis yang telah selesai dilatih dan dibekukan bobotnya tanpa pelatihan ulang (no continuous retraining) pada data uji OOS. Sistem menghasilkan rekomendasi BUY, SELL, atau STANDBY berdasarkan aturan prediksi selektif.", "List Paragraph"),
        ("10. Keluaran sistem berfungsi murni sebagai Decision Support System (DSS) inferensi probabilitas terkalibrasi dan tidak menjamin kepastian keuntungan finansial di pasar riil. Penelitian ini tidak memodelkan eksekusi perdagangan spekulatif berleverage tinggi.", "List Paragraph"),
        ("11. Lingkungan komputasi dan eksperimen menggunakan bahasa pemrograman Python 3.11/3.13 beserta pustaka LightGBM, XGBoost, Scikit-Learn, Pandas, NumPy, Joblib, dan antarmuka MetaTrader 5 API.", "List Paragraph")
    ]
    
    # 1.4 Tujuan Penelitian (Isomorfisme 1-ke-1 simetris dengan 1.2)
    p_1_4_pre = ("Tujuan penelitian ini disusun secara isomorfis (berkorespondensi satu-ke-satu) dengan rumusan masalah yang telah ditetapkan, yaitu:", "Normal")
    p_1_4 = [
        ("1. Merancang dan mengimplementasikan arsitektur sistem klasifikasi probabilistik tiga kelas (Noise, Buy, Sell) untuk arah harga XAUUSD M15 menggunakan metode Triple Barrier horizon 48 bar M15 serta rekayasa Master 97 Fitur Kanonikal Multidomain berbasis formasi closed candle t-1 bebas kebocoran informasi masa depan.", "Normal"),
        ("2. Melatih dan mengevaluasi kinerja generalisasi diskriminatif serta kualitas estimasi probabilitas model LightGBM Tuned dan membandingkannya secara objektif terhadap model baseline (LightGBM Baseline, Random Forest, XGBoost, dan Dummy Classifier) pada data uji out-of-sample (OOS) kronologis dengan protokol purging buffer 96 bar.", "Normal"),
        ("3. Mengevaluasi efektivitas mekanisme prediksi selektif (Selective Prediction with Reject Option) dalam memitigasi derau pasar konsolidasi berdasarkan tingkat cakupan (coverage) keputusan dan akurasi selektif rekomendasi BUY, SELL, atau STANDBY yang diterbitkan.", "Normal"),
        ("4. Menganalisis kontribusi relatif dan signifikansi keempat domain fitur prediktor secara kuantitatif melalui perhitungan Normalized Relative Feature Gain serta studi eksperimen ablasi Leave-One-Domain-Out (LODO).", "Normal")
    ]
    
    # 1.5 Manfaat Penelitian
    p_1_5_pre = ("Penelitian ini diharapkan dapat memberikan kontribusi nyata dalam dua dimensi manfaat sebagai berikut:", "Normal")
    p_1_5 = [
        ("Manfaat Teoretis: Penelitian ini diharapkan memberikan kontribusi akademis bagi pengembangan ilmu kecerdasan buatan dan data science finansial, khususnya dalam pembuktian empiris bahwa integrasi fitur multidomain kausal (SMC, DXY, MTF, dan Makroekonomi) bersama penegakan integritas temporal purging buffer 96 bar dan selective prediction with reject option mampu meningkatkan keandalan generalisasi model gradient boosting pada deret waktu finansial non-stasioner tanpa menderita kebocoran data (data leakage).", "Normal"),
        ("Manfaat Praktis: Penelitian ini menghasilkan purwarupa Decision Support System (DSS) inferensi probabilistik otomatis berbasis MetaTrader 5 API yang dapat dimanfaatkan oleh analis kuantitatif dan pengembang sistem finansial untuk menyaring derau konsolidasi serta memperoleh rekomendasi arah harga yang memiliki landasan probabilitas terkalibrasi dan pembatas risiko terukur. Keluaran model tidak dimaksudkan sebagai jaminan keuntungan finansial di masa depan.", "Normal")
    ]
    
    # 1.6 Tahapan Penelitian
    p_1_6_pre = ("Penelitian ini mengadopsi kerangka kerja standar Cross-Industry Standard Process for Data Mining (CRISP-DM) yang disesuaikan dengan metodologi kausal deret waktu finansial. Tahapan penelitian terbagi atas enam fase terstruktur sebagai berikut:", "Normal")
    p_1_6 = [
        ("1. Fase Pemahaman Masalah (Business & Research Understanding): Mengidentifikasi karakteristik pergerakan harga XAUUSD intraday, merumuskan permasalahan klasifikasi probabilistik tiga kelas, menetapkan horizon Triple Barrier 48 bar M15, dan menyusun batasan penelitian yang ketat.", "Normal"),
        ("2. Fase Pemahaman Data (Data Understanding): Mengumpulkan data sekunder deret waktu historis XAUUSD M15, H1, H4, kuotasi DXY M15, serta kalender makroekonomi dari broker Exness. Memeriksa konsistensi stempel waktu, kelengkapan atribut OHLCV, dan distribusi data.", "Normal"),
        ("3. Fase Penyiapan Data & Rekayasa Fitur (Data Preparation & Feature Engineering): Membersihkan data anomali, melakukan penyelarasan waktu antar-instrumen (as-of backward merge), merekayasa Master 97 Fitur Kanonikal Multidomain pada closed candle t-1, melabeli data dengan Triple Barrier, serta mempartisi dataset secara kronologis dengan jeda purging buffer 96 bar.", "Normal"),
        ("4. Fase Pemodelan (Modeling & Hyperparameter Tuning): Melatih arsitektur LightGBM Baseline, menyetel hiperparameter defensif anti-overfitting (LightGBM Tuned), serta melatih tiga model pembanding (Random Forest, XGBoost, dan Dummy Classifier).", "Normal"),
        ("5. Fase Evaluasi Model & Studi Ablasi (Evaluation & Feature Ablation): Mengukur kinerja diskriminatif (Accuracy, Macro F1, ROC-AUC) dan kalibrasi probabilitas (Log Loss, Brier Score) pada data uji OOS. Mengevaluasi mekanisme Selective Prediction (tau), menghitung Normalized Feature Gain, serta mengeksekusi uji ablasi LODO.", "Normal"),
        ("6. Fase Penerapan Sistem & Pengujian Lapangan (Deployment & Forward Testing): Mengintegrasikan model terpilih ke dalam purwarupa modul inferensi otomatis terhubung ke MetaTrader 5 API. Menguji kestabilan fungsionalitas kotak hitam (blackbox testing), latensi inferensi, dan validasi operasional real-time.", "Normal")
    ]
    
    # 1.7 Sistematika Penulisan
    p_1_7_pre = ("Naskah skripsi ini disusun ke dalam lima bab utama yang saling terintegrasi secara sistematis sebagai berikut:", "Normal")
    p_1_7 = [
        ("BAB I PENDAHULUAN, memuat latar belakang masalah, rumusan masalah berbentuk kalimat pernyataan, batasan masalah, tujuan penelitian yang isomorfis, manfaat teoretis dan praktis, tahapan metodologis penelitian berbasis CRISP-DM, serta sistematika penulisan naskah.", "List Paragraph"),
        ("BAB II TINJAUAN PUSTAKA, menyajikan landasan teori mengenai karakteristik deret waktu finansial emas XAUUSD, transmisi intermarket DXY, analisis multi-timeframe fraktal, indikator teknikal momentum, formalisasi deterministik Smart Money Concepts, prinsip pencegahan kebocoran data temporal, algoritma LightGBM dan model pembanding, paradigma selective prediction with reject option, metrik evaluasi data science, serta tabel sintesis penelitian terdahulu.", "List Paragraph"),
        ("BAB III METODE PENELITIAN, menjelaskan alur kerja penelitian komprehensif, sumber dan akuisisi data, protokol partisi kronologis dan purging buffer, taksonomi Master 97 Fitur Kanonikal Multidomain, formulasi pelabelan Triple Barrier tiga kelas, konfigurasi hiperparameter model, perancangan evaluasi prediksi selektif dan ablasi LODO, serta arsitektur sistem inferensi MetaTrader 5 API.", "List Paragraph"),
        ("BAB IV HASIL PENGUJIAN DAN PEMBAHASAN, menyajikan hasil statistik deskriptif data, hasil pelatihan dan evaluasi komparatif model pada data uji out-of-sample (OOS), evaluasi trade-off ambang keyakinan selektif, analisis Normalized Relative Feature Gain, hasil pengujian ablasi kelompok fitur LODO, hasil pengujian fungsionalitas kotak hitam, validasi forward testing sistem real-time, serta pembahasan ilmiah temuan penelitian.", "List Paragraph"),
        ("BAB V PENUTUP, menyajikan kesimpulan penelitian yang menjawab keempat butir rumusan masalah dan tujuan penelitian secara tuntas berdasarkan fakta empiris, serta saran akademis dan teknis untuk pengembangan penelitian di masa mendatang.", "List Paragraph")
    ]
    
    # Assembly
    all_b1_items = []
    
    # 1.1 Heading and content (Heading 2 in Word auto-numbers, so use raw title)
    all_b1_items.append(("Latar Belakang Masalah", "Heading 2"))
    for txt, st in p_1_1:
        all_b1_items.append((txt, st))
        
    # 1.2 Heading and content
    all_b1_items.append(("Rumusan Masalah", "Heading 2"))
    all_b1_items.append(p_1_2_pre)
    for txt, st in p_1_2:
        all_b1_items.append((txt, st))
        
    # 1.3 Heading and content
    all_b1_items.append(("Batasan Masalah", "Heading 2"))
    all_b1_items.append(p_1_3_pre)
    for txt, st in p_1_3:
        all_b1_items.append((txt, st))
        
    # 1.4 Heading and content
    all_b1_items.append(("Tujuan Penelitian", "Heading 2"))
    all_b1_items.append(p_1_4_pre)
    for txt, st in p_1_4:
        all_b1_items.append((txt, st))
        
    # 1.5 Heading and content
    all_b1_items.append(("Manfaat Penelitian", "Heading 2"))
    all_b1_items.append(p_1_5_pre)
    for txt, st in p_1_5:
        all_b1_items.append((txt, st))
        
    # 1.6 Heading and content
    all_b1_items.append(("Tahapan Penelitian", "Heading 2"))
    all_b1_items.append(p_1_6_pre)
    for txt, st in p_1_6:
        all_b1_items.append((txt, st))
        
    # 1.7 Heading and content
    all_b1_items.append(("Sistematika Penulisan", "Heading 2"))
    all_b1_items.append(p_1_7_pre)
    for txt, st in p_1_7:
        all_b1_items.append((txt, st))
        
    print(f"Total paragraf baru Bab 1 yang dirancang: {len(all_b1_items)}")
    
    # Paragraphs to overwrite: from p_b1_start + 1 to p_b2_start - 1
    existing_b1_indices = list(range(p_b1_start + 1, p_b2_start))
    print(f"Jumlah paragraf Bab 1 lama: {len(existing_b1_indices)}")
    
    num_to_overwrite = min(len(all_b1_items), len(existing_b1_indices))
    for k in range(num_to_overwrite):
        idx = existing_b1_indices[k]
        txt, st = all_b1_items[k]
        p = doc.paragraphs[idx]
        p.text = txt
        try:
            p.style = doc.styles[st]
        except Exception as e:
            pass
        # Set standard formatting
        for run in p.runs:
            run.font.name = "Times New Roman"
            if st != "Heading 2":
                run.font.size = Pt(12)
            
    # If new has more items than existing
    if len(all_b1_items) > len(existing_b1_indices):
        last_p = doc.paragraphs[existing_b1_indices[-1]]
        for k in range(num_to_overwrite, len(all_b1_items)):
            txt, st = all_b1_items[k]
            new_p = last_p.insert_paragraph_before(txt)
            try:
                new_p.style = doc.styles[st]
            except:
                pass
            for run in new_p.runs:
                run.font.name = "Times New Roman"
                if st != "Heading 2":
                    run.font.size = Pt(12)
            last_p = new_p
    # If new has fewer items than existing, remove extra paragraphs from XML cleanly in reverse order
    elif len(all_b1_items) < len(existing_b1_indices):
        for k in range(len(existing_b1_indices) - 1, num_to_overwrite - 1, -1):
            idx = existing_b1_indices[k]
            p_to_del = doc.paragraphs[idx]
            p_to_del._element.getparent().remove(p_to_del._element)
            
    print("Bab 1 berhasil ditimpa dan dirapikan secara sempurna!")
    
    # 2. Update Daftar Pustaka di akhir dokumen
    new_refs = [
        "Bieganowski, B., & Ślepaczuk, R. (2024). Supervised autoencoder MLP for financial time series forecasting. Working Papers Faculty of Economic Sciences, University of Warsaw, no. 3/2024 (439), pp. 1-38.",
        "Chow, C. K. (1970). On optimum recognition error and reject tradeoff. IEEE Transactions on Information Theory, vol. 16, no. 1, pp. 41-46.",
        "Dael, F. (2026). Gold price direction prediction using machine learning with walk-forward validation. Sakarya University Journal of Computer and Information Sciences, vol. 9, no. 4, pp. 1209-1219.",
        "Deep, A., Monico, C., Shirvani, A., Rachev, S., & Fabozzi, F. J. (2024). Assessing the impact of technical indicators on machine learning models for stock price prediction. arXiv preprint arXiv:2412.15448, pp. 1-24.",
        "Grinsztajn, L., Oyallon, E., & Varoquaux, G. (2022). Why do tree-based models still outperform deep learning on typical tabular data? Advances in Neural Information Processing Systems (NeurIPS 2022), vol. 35, pp. 507-520.",
        "Hendrickx, K., Perini, L., Van der Plas, D., Meert, W., & Davis, J. (2024). Machine learning with a reject option: A survey. Machine Learning, vol. 113, no. 5, pp. 3073-3110.",
        "Herley, M. D., Orlowski, L. T., & Ritter, M. A. (2024). US dollar exchange rate elasticity of gold returns at different federal fund rate zones. Economies, vol. 12, no. 9, art. 229, pp. 1-18.",
        "Jabeur, S. B., Mefteh-Wali, S., & Viviani, J.-L. (2024). Forecasting gold price with the XGBoost algorithm and SHAP interaction values. Annals of Operations Research, vol. 334, no. 1, pp. 679-699.",
        "Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q., & Liu, T.-Y. (2017). LightGBM: A highly efficient gradient boosting decision tree. Advances in Neural Information Processing Systems (NeurIPS 2017), vol. 30, pp. 3146-3154.",
        "López de Prado, M. (2018). Advances in Financial Machine Learning. John Wiley & Sons, Hoboken, New Jersey.",
        "Morningstar. (2026). Why are gold and silver plunging? Market volatility and liquidity dynamics. Morningstar Research Report, London.",
        "World Gold Council. (2024). Gold market primer: Market size, turnover and OTC liquidity structure. Goldhub Market Research Report, London.",
        "Zhang, R. (2024). Gold price relative return prediction with machine learning models. Proceedings of the 2nd International Conference on Data Analysis and Machine Learning (DAML 2024), pp. 579-584."
    ]
    
    p_dp = None
    for i, p in enumerate(doc.paragraphs):
        if "DAFTAR PUSTAKA" in p.text.strip().upper() and p.style.name.startswith("Heading 1"):
            p_dp = i
            break
            
    if p_dp is not None:
        existing_dp_texts = [doc.paragraphs[j].text.strip() for j in range(p_dp + 1, len(doc.paragraphs))]
        print(f"Jumlah entri pustaka awal: {len(existing_dp_texts)}")
        
        added_count = 0
        for nr in new_refs:
            author_key = nr.split("(")[0].strip()
            year_key = nr.split("(")[1].split(")")[0].strip() if "(" in nr and ")" in nr else ""
            already = any(author_key[:10].lower() in et.lower() and year_key in et for et in existing_dp_texts)
            if not already:
                np = doc.add_paragraph(nr, style="Normal")
                for run in np.runs:
                    run.font.name = "Times New Roman"
                    run.font.size = Pt(12)
                added_count += 1
                print(f"Pustaka baru disisipkan: {author_key} ({year_key})")
        print(f"Total referensi baru ditambahkan: {added_count}")
        
    doc.save(file_path)
    print(f"Dokumen berhasil disimpan ke: {file_path}")

if __name__ == "__main__":
    apply_revision(p_src)
    # Copy to Downloads as well
    try:
        shutil.copyfile(p_src, p_dl)
        print(f"Salinan otomatis berhasil disinkronkan ke Downloads: {p_dl}")
    except Exception as e:
        print(f"Catatan copy Downloads: {e}")
