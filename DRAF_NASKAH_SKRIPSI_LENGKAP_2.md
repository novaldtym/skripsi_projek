PENERAPAN ALGORITMA LIGHTGBM UNTUK PREDIKSI PROBABILITAS ARAH HARGA XAUUSD BERBASIS MULTI-TIMEFRAME, INDEKS DOLAR AS (DXY), DAN MAKROEKONOMI

CENTERED

TUGAS AKHIR

Disusun Oleh :

NOUVAL DITYA MAHESWARA

123230165

PROGRAM STUDI INFORMATIKA 
JURUSAN INFORMATIKA
FAKULTAS TEKNIK INDUSTRI
UNIVERSITAS PEMBANGUNAN NASIONAL “VETERAN” 
YOGYAKARTA
2026

PENERAPAN ALGORITMA LIGHTGBM UNTUK PREDIKSI PROBABILITAS ARAH HARGA XAUUSD BERBASIS MULTI-TIMEFRAME, INDEKS DOLAR AS (DXY), DAN MAKROEKONOMI

CENTERED

TUGAS AKHIR

Tugas Akhir ini sebagai salah satu syarat untuk memperoleh gelar sarjana Informatika 
Universitas Pembangunan Nasional “Veteran” Yogyakarta

Disusun Oleh :

NOUVAL DITYA MAHESWARA

123230165

PROGRAM STUDI INFORMATIKA 
JURUSAN INFORMATIKA
FAKULTAS TEKNIK INDUSTRI
UNIVERSITAS PEMBANGUNAN NASIONAL “VETERAN” 
YOGYAKARTA
2026

HALAMAN PENGESAHAN

PENERAPAN ALGORITMA LIGHTGBM UNTUK PREDIKSI PROBABILITAS ARAH HARGA XAUUSD BERBASIS MULTI-TIMEFRAME, INDEKS DOLAR AS (DXY), DAN MAKROEKONOMI

SURAT PERNYATAAN

KARYA ASLI TUGAS AKHIR

Sebagai mahasiswa Program Studi Informatikai Fakultas Teknik Industri Universitas Pembangunan Nasional “Veteran” Yogyakarta, yang bertanda tangan di bawah ini, saya:

Nama	: Nouval Ditya Maheswara

NIM	: 123230165

Menyatakan bahwa karya ilmiah saya yang berjudul:

Penerapan Algoritma LightGBM untuk Prediksi Probabilitas Arah Harga XAUUSD Berbasis Multi-Timeframe, Indeks Dolar AS (DXY), dan Makroekonomi

Merupakan karya asli saya dan belum pernah dipublikasikan dimanapun. Apabila di kemudian hari, karya saya disinyalir bukan merupakan karya asli saya, maka saya bersedia menerima konsekuensi apa pun yang diberikan Program Studi Informatika Fakultas Teknik Industri Universitas Pembangunan Nasional “Veteran” Yogyakarta kepada saya.

Demikian surat pernyataan ini saya buat dengan sebenarnya.

Dibuat di	: Yogyakarta

Pada Tanggal	:   November 2026

Yang Menyatakan

Nouval Ditya Maheswara

NIM. 123230165

PERNYATAAN BEBAS PLAGIASI

Saya yang bertanda tangan di bawah ini:

Nama	: Nouval Ditya Maheswara

NIM	: 123230165

Prodi	: Informatika

Dengan ini saya menyatakan bahwa judul Tugas Akhir

Penerapan Algoritma LightGBM untuk Prediksi Probabilitas Arah Harga XAUUSD Berbasis Multi-Timeframe, Indeks Dolar AS (DXY), dan Makroekonomi

adalah hasil kerja saya dan benar bebas dari plagiasi kecuali cuplikan serta ringkasan yang terdapat di dalamnya telah saya jelaskan sumbernya (Sitasi) dengan jelas. Apabila pernyataan ini terbuktu tidak benar maka saya bersedia menerima sanksi sesuai peraturan Mendiknas RI No 17 Tahun 2010 dan Peraturan Perundang-undangan yang berlaku.

Demikian surat pernyataan ini saya buat dengan penuh tanggung jawab.

Dibuat di	: Yogyakarta

Pada Tanggal	:   November 2026

Yang Menyatakan

Nouval Ditya Maheswara

NIM. 123230165

ABSTRAK

Pasar keuangan derivatif spot emas dunia (XAUUSD) memiliki dinamika mikrostruktur harga yang sangat volatil, non-stasioner, dan didominasi oleh derau acak (random walk noise) pada skala intraday frekuensi menengah (M15). Pada literatur terdahulu, sebagian besar pendekatan machine learning memperlakukan peramalan harga finansial sebagai masalah regresi nominal univariat yang rentan terhadap spurious correlation dan overfitting, serta sering mengalami kebocoran data temporal (lookahead bias) akibat rekayasa fitur dari lilin yang belum ditutup (open bar) dan penyelarasan data intermarket yang tidak sinkron. Selain itu, model prediktif konvensional cenderung memaksakan prediksi (forced prediction) pada seluruh kondisi pasar tanpa mempertimbangkan tingkat ketidakpastian (epistemic uncertainty), sehingga menghasilkan sinyal palsu pada fase konsolidasi pasar.

Penelitian ini menerapkan arsitektur pembelajaran mesin berbasis algoritma Light Gradient Boosting Machine (LightGBM) untuk memprediksi probabilitas bersyarat arah momentum pergerakan harga multikelas (3-kelas: Kelas 0 = Noise/Chop, Kelas 1 = Buy, dan Kelas 2 = Sell) pada pasangan XAUUSD timeframe M15 dengan formulasi pelabelan Path-Dependent Scale-Invariant Triple-Barrier (horizon waktu H = 48 bar / 12 jam, Zone-SL adaptif ATR, dan rasio target asimetris Risk-to-Reward 1:2,0). Sistem mengekstraksi 97 fitur prediktor multidomain stasioner (NewDXY-97F) yang mencakup geometri lilin mikrostruktur M15, filter tren multi-timeframe (H1 dan H4), transmisi intermarket Indeks Dolar AS (DXY) kausal (mencakup tren DXY H1/H4 serta korelasi bergulir XAU-DXY), proksi rezim volatilitas makroekonomi (Garman-Klass Volatility), dan struktur likuiditas Smart Money Concepts (SMC) kausal. Seluruh fitur direkayasa secara strictly causal (closed candle) tanpa kebocoran data masa depan, disertai purging buffer 96 bar pada pemisahan kronologis dataset 56.087 bar M15 (periode Juli 2024 hingga November 2026) dengan 5.000 bar uji out-of-sample (OOS). Pada lapisan inferensi Sistem Pendukung Keputusan (DSS), diterapkan mekanisme Selective Prediction with Reject Option (Teori Chow 1970) yang memadukan ambang batas margin keyakinan |P(Buy) - P(Sell)| >= 0,08 dengan penyaring volatilitas rendah GK_Vol_Ratio >= 0,85 guna menghasilkan rekomendasi BUY, SELL, atau STANDBY (menolak mengambil keputusan saat informasi tidak memadai).

Berdasarkan hasil evaluasi empiris kausal murni pada 5.000 bar uji OOS (2026-08-30 s/d 2026-11-13) dengan 48 forward candle valid, model usulan LightGBM Tuned (REF-27) mencatat Directional ROC-AUC (Buy vs Sell) sebesar 0,5731 (OvR-AUC 0,5454, Macro F1 36,08%, Log-Loss 1,0934), mengungguli Dummy (AUC 0,5000), Random Forest (0,5545), dan LightGBM Baseline (0,5546). Penerapan selective prediction dengan opsi penolakan membukukan kinerja OOS bersih +$584,77 pada protokol eksekusi Zone-SL R:R 1:2,0 (154 transaksi, Win Rate 46,10%, Profit Factor 1,62, Max Drawdown $85,42). Analisis Normalized Feature Gain dan Leave-One-Domain-Out Ablation mengonfirmasi bahwa tren H4, tren DXY H4 (peringkat ke-2 global), rasio volatilitas Garman-Klass, dan geometri SMC memberikan kontribusi fundamental terhadap ketahanan prediksi.

Kata Kunci: LightGBM, XAUUSD, Probabilitas Prediksi, Selective Classification, Multi-Timeframe.

ABSTRACT

The global gold spot financial market (XAUUSD) exhibits highly volatile, non-stationary market dynamics dominated by random walk noise at the intraday medium-frequency scale (M15). Existing literature predominantly formulates financial forecasting as univariate nominal price regression, which is inherently prone to spurious correlations and overfitting, while frequently suffering from temporal data leakage (lookahead bias) caused by feature extraction from unclosed candles and unsynchronized intermarket data alignment. Furthermore, conventional predictive models indiscriminately force predictions across all market regimes without accounting for epistemic uncertainty, yielding deceptive signals during choppy market consolidation phases.

This study implements a machine learning architecture based on the Light Gradient Boosting Machine (LightGBM) algorithm to predict the 3-class conditional directional movement probabilities (Class 0 = Noise/Chop, Class 1 = Buy, Class 2 = Sell) of XAUUSD on the M15 timeframe using a Path-Dependent Scale-Invariant Triple-Barrier labeling formulation (temporal horizon H = 48 bars / 12 hours, adaptive ATR Zone-SL, and asymmetric Risk-to-Reward ratio 1:2.0). The system extracts 97 stationary multidomain predictor features (NewDXY-97F) encompassing M15 internal candlestick microstructure, multi-timeframe trend filters (H1 and H4), upgraded causal US Dollar Index (DXY) intermarket transmission including H1/H4 DXY trends and rolling XAU-DXY correlation, causal macroeconomic volatility proxies (Garman-Klass Volatility), and strictly causal Smart Money Concepts (SMC) liquidity geometry. All features are strictly computed from closed bars without future lookahead leakage, enforced with a 96-bar purging buffer across a chronological dataset of 56,087 M15 bars (July 2024 to November 2026) and a held-out 5,000-bar out-of-sample (OOS) test window. To eliminate random walk noise, the Decision Support System (DSS) incorporates Selective Prediction with Reject Option (Chow's Theory 1970), combining directional confidence margin |P(Buy) - P(Sell)| >= 0.08 with a low-volatility chop gate (GK_Vol_Ratio >= 0.85) to output BUY, SELL, or STANDBY recommendations.

Empirical evaluation under pure zero-leakage conditions across 5,000 OOS bars (2026-08-30 to 2026-11-13) with full 48-candle forward validation confirms that the proposed Tuned LightGBM (REF-27) achieves a Directional ROC-AUC (Buy vs Sell) of 0.5731 (OvR-AUC 0.5454, Macro F1-Score 36.08%, Log-Loss 1.0934), outperforming Dummy (AUC 0.5000), Random Forest (0.5545), and Baseline LightGBM (0.5546). Under selective execution (margin >= 0.08, GK_Vol_Ratio >= 0.85, Scale-Invariant Zone-SL R:R 1:2.0 with hard 48-bar time exit), REF-27 achieves +$584.77 net OOS profit across 154 trades (Win Rate 46.10%, Profit Factor 1.62, Max Drawdown $85.42). Normalized Feature Gain and Leave-One-Domain-Out ablation confirm that H4 trend, upgraded H4 DXY trend (global rank #2), Garman-Klass volatility ratio, and SMC zone geometry jointly drive prediction resilience.

Keywords: LightGBM, XAUUSD, Prediction Probability, Selective Classification, Multi-Timeframe.

KATA PENGANTAR

DAFTAR TABEL

Tabel 2.1 State of The Art	6

Tabel 2.2 Kalimat efektif	10

Tabel 2.3 Pertalian Kalimat	11

DAFTAR GAMBAR

BAB I
PENDAHULUAN

1.1 Latar Belakang Masalah

Emas yang diperdagangkan terhadap Dolar Amerika Serikat dengan simbol XAUUSD merupakan instrumen keuangan yang merepresentasikan harga emas dalam denominasi Dolar AS. Dalam praktik perdagangan, XAUUSD umumnya tersedia melalui mekanisme pasar over-the-counter (OTC), dengan karakteristik perdagangan dan spesifikasi kontrak yang dapat berbeda antarpialang. Pergerakan harga XAUUSD dipengaruhi oleh berbagai faktor, antara lain kondisi penawaran dan permintaan emas, nilai tukar Dolar AS, ekspektasi kebijakan moneter, kondisi ekonomi global, serta dinamika aktivitas perdagangan pada berbagai kerangka waktu. Perubahan faktor-faktor tersebut dapat menyebabkan harga XAUUSD mengalami fluktuasi yang relatif tinggi, khususnya pada periode tertentu.

Salah satu pendekatan yang umum digunakan untuk menganalisis pergerakan harga adalah analisis teknikal melalui indikator, seperti Relative Strength Index (RSI), Moving Average Convergence Divergence (MACD), dan Bollinger Bands. Indikator tersebut mengolah data harga historis untuk menghasilkan informasi mengenai momentum, arah tren, dan volatilitas. Namun, indikator yang menggunakan perhitungan rata-rata harga dapat menunjukkan keterlambatan dalam merespons perubahan harga karena sebagian informasinya berasal dari data periode sebelumnya. Pada kondisi pasar yang bergerak mendatar (sideways), sinyal yang dihasilkan juga dapat mengalami perubahan berulang sehingga berpotensi menurunkan ketepatan interpretasi arah pergerakan harga. Oleh karena itu, penggunaan indikator teknikal perlu dievaluasi bersama informasi lain yang relevan dengan kondisi pasar.

.

Pendekatan lain yang berkembang dalam analisis harga adalah Smart Money Concepts (SMC) dan konsep yang berkaitan dengan Inner Circle Trader (ICT). Pendekatan tersebut menggunakan pola pergerakan harga, seperti Fair Value Gap (FVG), Order Block (OB), Break of Structure (BOS), Change of Character (CHoCH), dan Liquidity Sweep sebagai dasar interpretasi struktur pasar. Meskipun konsep-konsep tersebut banyak digunakan dalam analisis teknikal oleh praktisi, identifikasi polanya dapat melibatkan interpretasi subjektif apabila hanya dilakukan melalui pengamatan visual. Dalam penelitian komputasional, pola tersebut perlu diterjemahkan menjadi definisi operasional yang terukur, deterministik, dan dapat direplikasi berdasarkan data harga yang tersedia pada waktu pengamatan. Dengan demikian, penelitian ini tidak mengasumsikan bahwa pola tersebut secara langsung membuktikan aktivitas institusional, melainkan menggunakannya sebagai representasi matematis dari karakteristik pergerakan harga.

Selain informasi internal XAUUSD, pergerakan harga emas juga dapat dianalisis dengan mempertimbangkan hubungan intermarket, salah satunya melalui Indeks Dolar AS (DXY). Karena emas diperdagangkan dalam denominasi Dolar AS, perubahan nilai Dolar dapat berkaitan dengan perubahan harga emas. Meskipun demikian, hubungan tersebut tidak selalu bersifat negatif atau tetap pada setiap periode karena dapat dipengaruhi oleh kondisi pasar dan faktor ekonomi lainnya. Oleh sebab itu, informasi DXY dalam penelitian ini digunakan sebagai kelompok fitur intermarket yang diuji kontribusinya terhadap kinerja model, bukan sebagai penentu tunggal arah harga emas.

Informasi dari kerangka waktu yang lebih tinggi juga dapat digunakan untuk memberikan konteks terhadap pergerakan harga pada kerangka waktu utama. Dalam penelitian ini, data XAUUSD pada kerangka waktu H1 dan H4 digunakan untuk membentuk fitur konteks multi-timeframe. Penggunaan informasi tersebut diharapkan dapat membantu model mengenali kondisi tren yang tidak selalu terlihat dari data M15 saja. Namun, nilai pada kerangka waktu H1 dan H4 hanya dapat digunakan apabila lilin pada kerangka waktu tersebut telah selesai terbentuk pada waktu prediksi, sehingga tidak terjadi penggunaan informasi yang belum tersedia.

Berdasarkan permasalahan tersebut, penelitian ini mengidentifikasi beberapa kesenjangan yang menjadi dasar pelaksanaan penelitian:

Kesenjangan formulasi prediksi: Ilusi regresi titik nominal versus klasifikasi probabilitas terarah. Sebagian besar penelitian terdahulu memperlakukan peramalan harga finansial sebagai masalah regresi nominal untuk memprediksi angka eksak harga masa depan (P_hat_{t+1}). Secara ekonometrika deret waktu, deret harga mentah bersifat terintegrasi orde satu I(1) dan didominasi oleh pergerakan acak (random walk noise). Mencoba memprediksi angka eksak dolar per troy ounce merupakan ill-posed problem yang menghasilkan varians galat tak terbatas serta melanggar kaidah Hipotesis Pasar Efisien (Efficient Market Hypothesis). Sebagai Sistem Pendukung Keputusan (Decision Support System), paradigma yang tepat bukanlah meramal angka acak, melainkan memprediksi probabilitas bersyarat arah momentum pergerakan harga multikelas (Buy, Sell, atau Noise) dalam horizon waktu dan ruang yang terbatas menggunakan metode Path-Dependent Scale-Invariant Triple-Barrier (horizon H = 48 bar / 12 jam, adaptif volatilitas ATR, rasio 1:2,0).

Kesenjangan representasi fitur: Penggunaan harga nominal langsung yang non-stasioner versus 97 fitur multidomain kausal stasioner. Penggunaan data harga mentah univariat tanpa diferensiasi atau transformasi stasioner menyebabkan regresi semu (spurious regression) dan overfitting pada sampel latih. Penelitian ini membangun 97 fitur prediktor multidomain terpadu (NewDXY-97F) yang mencakup struktur lilin M15, tren multi-timeframe H1/H4, transmisi intermarket DXY kausal terbarukan (H1/H4 DXY trend dan korelasi bergulir XAU-DXY), proksi volatilitas makroekonomi (Garman-Klass Volatility), dan struktur likuiditas Smart Money Concepts (SMC) kausal terkonfirmasi (t-2).

Kesenjangan integritas temporal: Kebocoran data masa depan (lookahead bias) dan kontaminasi antarsplit. Banyak literatur mengalami kebocoran data akibat menghitung fitur dari candle berjalan yang belum ditutup (open bar), normalisasi data menggunakan parameter global seluruh dataset, serta tidak menerapkan jeda waktu (purging buffer) saat memisahkan data latih dan uji. Penelitian ini menegakkan kaidah strictly causal murni di mana seluruh fitur hanya dihitung saat candle M15 resmi ditutup (closed candle), disertai penerapan purging buffer selebar 96 bar (ekuivalen 2 kali horizon 48 bar) pada pemisahan dataset kronologis 56.087 bar.

Kesenjangan evaluasi keputusan: Pemaksaan prediksi serampangan (forced argmax) versus prediksi selektif dengan opsi tolak (Reject Option Chow 1970). Model pembelajaran mesin standar umumnya dipaksa mengambil keputusan di setiap bar waktu menggunakan argmax probabilitas, padahal pasar finansial didominasi oleh fase konsolidasi tanpa tren (80,95% waktu berada pada kondisi derau acak). Memaksakan eksekusi saat model bimbang memicu kerugian beruntun. Penelitian ini menerapkan mekanisme Selective Prediction with Reject Option (Teori Chow 1970) dengan ambang margin |P(Buy) - P(Sell)| >= 0,08 dan gerbang volatilitas GK_Vol_Ratio >= 0,85. Sistem berfungsi layaknya Radar Cuaca Kokpit Pesawat Terbang: jika data sensor kabur dan bimbang, sistem cerdas memilih STANDBY (menolak mengambil risiko) demi menjaga keselamatan portofolio modal.

Berdasarkan kesenjangan tersebut, penelitian ini menerapkan algoritma Light Gradient Boosting Machine (LightGBM) untuk memprediksi probabilitas bersyarat arah momentum pergerakan harga multikelas (3-kelas) pada pasangan emas spot dunia XAUUSD M15 dengan formulasi Path-Dependent Scale-Invariant Triple-Barrier (H = 48 bar, rasio R:R 1:2,0) dan mekanisme Selective Prediction with Reject Option (Chow, 1970). Penelitian membandingkan model LightGBM Baseline, LightGBM Tuned (REF-27) ter-regularisasi defensif, serta model pembanding XGBoost, Random Forest, dan Dummy Classifier pada data uji out-of-sample murni 5.000 candle bar M15 tanpa kebocoran data.

Penelitian membandingkan dua konfigurasi utama, yaitu LightGBM Baseline dan LightGBM Tuned. LightGBM Baseline digunakan sebagai konfigurasi acuan, sedangkan LightGBM Tuned menggunakan hasil penyetelan hiperparameter dan regularisasi. Evaluasi dilakukan pada data uji yang dipisahkan secara kronologis dari data pelatihan dan validasi. Selain itu, kontribusi kelompok fitur dianalisis menggunakan Normalized Relative Feature Gain dan pengujian Leave-One-Domain-Out Ablation. Hasil penelitian digunakan untuk menilai kinerja klasifikasi dan kontribusi informasi fitur, bukan untuk menyimpulkan hubungan sebab-akibat atau menjamin keuntungan transaksi.

1.2 Rumusan Masalah

Berdasarkan latar belakang masalah yang telah diuraikan, permasalahan yang menjadi fokus penelitian ini meliputi hal-hal berikut.

1. Bagaimana rancang bangun dan efektivitas ekstraksi 97 fitur prediktor multidomain kausal stasioner (NewDXY-97F) tanpa kebocoran data temporal (zero lookahead bias) pada timeframe M15?

2. Bagaimana formulasi pelabelan target Path-Dependent Scale-Invariant Triple-Barrier (H = 48 bar, R:R 1:2,0) dan pemodelan klasifikasi multikelas berbasis LightGBM Tuned dengan fungsi aktivasi Softmax?

3. Bagaimana komparasi kinerja klasifikasi model LightGBM Tuned (REF-27) terhadap model LightGBM Baseline, XGBoost, Random Forest, dan Dummy pada dataset uji out-of-sample (OOS) 5.000 bar M15?
4. Bagaimana pengaruh penerapan mekanisme Selective Prediction with Reject Option (Teori Chow 1970) dan batas volatilitas Garman-Klass terhadap presisi keputusan dan pengurangan risiko sinyal palsu pada Sistem Pendukung Keputusan?
5. Bagaimana kontribusi relatif masing-masing domain fitur (Intermarket DXY, Multi-Timeframe, Volatilitas Makro, dan SMC) terhadap kinerja diskriminatif model berdasarkan Normalized Feature Gain dan Leave-One-Domain-Out Ablation?

1.3 Batasan Masalah

Agar penelitian tetap terfokus pada ranah disiplin ilmu Teknik Informatika dan evaluasi pembelajaran mesin murni, batasan masalah ditetapkan sebagai berikut:

Objek penelitian dibatasi pada instrumen XAUUSD dengan kerangka waktu utama 15 menit (M15). Data yang digunakan berasal dari sumber data historis yang diperoleh melalui terminal MetaTrader 5 yang terhubung dengan server pialang.

Target penelitian diformulasikan sebagai klasifikasi multikelas 3-kelas (Kelas 0 = Noise/Chop, Kelas 1 = Buy, Kelas 2 = Sell) menggunakan metode Path-Dependent Scale-Invariant Triple-Barrier dengan horizon waktu temporal terbatas maksimal 48 lilin M15 (ekuivalen 12 jam) dan ambang batas spasial adaptif volatilitas ATR dengan rasio risiko-keuntungan asimetris 1:2,0 (Scale-Invariant Zone-SL).

Algoritma utama yang diteliti adalah LightGBM dengan dua konfigurasi, yaitu LightGBM Baseline dan LightGBM Tuned. Perbandingan utama penelitian dilakukan terhadap kedua konfigurasi tersebut.

Rekayasa fitur dibatasi pada Master 97 Fitur Kanonikal Multidomain (NewDXY-97F Frozen Protocol) yang mencakup struktur lilin M15, indikator momentum multi-timeframe (H1 dan H4), transmisi intermarket DXY kausal terbarukan, proksi volatilitas makroekonomi (Garman-Klass), dan geometri zona SMC kausal.

Fitur proksi kalender ekonomi dibatasi pada indikator penanggalan yang digunakan dalam program, yaitu Is_NFP_Week dan Is_CPI_Day. Fitur tersebut merupakan proksi berdasarkan aturan kalender dan bukan penanda tanggal rilis aktual. Penelitian tidak menggunakan nilai aktual rilis, nilai konsensus, maupun selisih antara nilai aktual dan konsensus.

Fitur dibentuk hanya dari data yang telah tersedia pada waktu pengamatan. Data lilin M15, H1, H4, dan DXY harus telah tertutup atau telah tersedia sesuai stempel waktu pengamatan. Fitur yang menggunakan pola tiga lilin dan Order Block harus mengikuti definisi waktu konfirmasi yang dijelaskan pada Bab III.

Pembagian dataset dilakukan secara kronologis tanpa pengacakan urutan waktu. Sebanyak 305 lilin pertama digunakan sebagai periode warm-up untuk perhitungan indikator. Lima observasi terakhir tidak dapat digunakan sebagai sampel berlabel karena memerlukan data lima periode berikutnya. Pemotongan sampel pada batas partisi dilakukan untuk mencegah tumpang tindih horizon label.

Evaluasi data science dibatasi pada metrik Directional ROC-AUC (Buy vs Sell), OvR-AUC, Log Loss, Macro F1-Score, Brier Score, Precision, Recall, dan kurva trade-off coverage versus accuracy pada pengujian prediksi selektif dengan opsi tolak (Reject Option Chow 1970).

Model yang digunakan dalam evaluasi data uji merupakan model dengan bobot yang telah dibekukan setelah proses pelatihan dan validasi. Tidak dilakukan pelatihan ulang menggunakan data uji.

Keputusan akhir yang dihasilkan sistem berstatus sebagai Sistem Pendukung Keputusan (Decision Support System / DSS) yang memberikan rekomendasi BUY, SELL, atau STANDBY (menolak mengambil keputusan saat tingkat keyakinan model di bawah ambang batas tau = 0,08 atau volatilitas pasar rendah).

Lingkungan pengembangan menggunakan Python dan pustaka pendukung pembelajaran mesin serta pengolahan data, termasuk LightGBM, pandas, NumPy, scikit-learn, dan pustaka MetaTrader5. Versi perangkat lunak yang digunakan dicantumkan berdasarkan lingkungan aktual saat eksperimen dilaksanakan.

1.4 Tujuan Penelitian

Tujuan penelitian ini disusun selaras dengan rumusan masalah, yaitu:

1. Merancang dan mengimplementasikan arsitektur ekstraksi 97 fitur prediktor multidomain kausal stasioner (NewDXY-97F) secara strictly causal.
2. Memformulasikan target prediksi Path-Dependent Scale-Invariant Triple-Barrier (H = 48 bar, R:R 1:2,0) dan membangun model klasifikasi multikelas LightGBM.
3. Mengevaluasi dan membandingkan performa generalisasi model LightGBM Tuned (REF-27) terhadap Baseline, XGBoost, Random Forest, dan Dummy pada data uji OOS 5.000 bar.
4. Menganalisis efektivitas mekanisme Selective Prediction with Reject Option (Chow 1970) dalam meningkatkan presisi keputusan dan menolak derau pasar.
5. Mengukur kontribusi relatif domain fitur terhadap kemampuan prediktif model melalui analisis Normalized Feature Gain dan eksperimen ablasi domain.

Mengevaluasi perbedaan kinerja klasifikasi model LightGBM Tuned setelah dilakukan penyetelan hiperparameter dan penerapan regularisasi dibandingkan dengan LightGBM Baseline pada data uji out-of-sample.

Menganalisis kontribusi relatif kelompok fitur intermarket DXY, konteks multi-timeframe, dan proksi kalender ekonomi terhadap kinerja model LightGBM melalui analisis Normalized Relative Feature Gain dan pengujian Leave-One-Domain-Out Ablation.

1.5 Manfaat Penelitian

Penelitian ini diharapkan dapat memberikan manfaat sebagai berikut.

Manfaat teoretis. Penelitian ini diharapkan dapat memberikan kontribusi terhadap kajian penerapan pembelajaran mesin pada data deret waktu finansial, khususnya dalam klasifikasi arah harga XAUUSD. Kontribusi tersebut mencakup penerapan rekayasa fitur berbasis informasi temporal, pemanfaatan fitur multidomain, evaluasi probabilitas klasifikasi, dan analisis kontribusi kelompok fitur.

Manfaat praktis. Penelitian ini diharapkan menghasilkan model klasifikasi yang dapat digunakan sebagai bahan kajian atau pendukung analisis probabilitas arah pergerakan harga XAUUSD. Hasil penelitian juga dapat menjadi referensi bagi pengembang sistem dan peneliti yang mengkaji penerapan algoritma pembelajaran mesin pada data pasar keuangan.

1.6 Tahapan Penelitian

Metodologi pelaksanaan penelitian mengadaptasi kerangka kerja standar industri Cross-Industry Standard Process for Data Mining (CRISP-DM) yang disesuaikan secara khusus untuk domain deret waktu finansial:

1. Fase Pemahaman Masalah (Business & Research Understanding): Mengidentifikasi keterbatasan model regresi nominal dan kebocoran data pada literatur terdahulu, menetapkan target klasifikasi biner horizon 48 bar M15 (H=48), serta merumuskan batasan penelitian murni pembelajaran mesin.

2. Fase Pemahaman Data (Data Understanding): Mengumpulkan data sekunder deret waktu historis tick dan candle level melalui antarmuka MetaTrader 5 API untuk instrumen XAUUSD (M15, H1, H4) dan Indeks Dolar AS (DXY M15) sebanyak 50.000 candle bar.

3. Fase Penyiapan Data (Data Preparation): Melakukan pra-pengolahan data, penyelarasan waktu intermarket berbasis forward fill tanpa backward fill, rekayasa 97 fitur multidomain multidomain stasioner berbasis closed candle t-1 dan delayed confirmation t-2, pelabelan target H=48, pemisahan dataset kronologis (70:15:15), serta penegakan jeda purging buffer 96 bar antarsplit.

4. Fase Pemodelan (Modeling): Melatih model LightGBM Baseline menggunakan konfigurasi default, melakukan penyetelan hyperparameter defensif pada data validasi untuk membangun LightGBM Tuned, serta melatih model pembanding XGBoost dan Random Forest.

5. Fase Evaluasi (Evaluation): Mengevaluasi kinerja diskriminatif pada data uji out-of-sample menggunakan metrik klasifikasi statistik (ROC-AUC, Log Loss, Brier Score, Precision, Recall, Macro F1-Score), menguji kurva ambang keyakinan selektif (selective thresholding), serta melakukan analisis Normalized Relative Feature Gain dan Leave-One-Domain-Out Ablation.

6. Fase Penerapan dan Pengujian Sistem (Deployment and System Testing): Mengintegrasikan model yang telah dibekukan ke dalam modul inferensi untuk menghasilkan probabilitas prediksi berdasarkan data yang tersedia. Pengujian dilakukan untuk memeriksa kesesuaian proses pengambilan data, pembentukan fitur, pemanggilan model, penerapan aturan prediksi selektif, dan pencatatan hasil inferensi. Pengujian fungsional sistem dibedakan dari evaluasi kinerja prediksi model pada data uji.

1.7 Sistematika Penulisan

Naskah skripsi ini disusun dalam lima bab dengan rincian isi sebagai berikut:

BAB I PENDAHULUAN: Memuat latar belakang masalah, rumusan masalah, batasan masalah, tujuan penelitian, manfaat penelitian, tahapan penelitian, dan sistematika penulisan naskah skripsi.

BAB II TINJAUAN PUSTAKA: Memuat kajian komprehensif landasan teori karakteristik deret waktu XAUUSD, transmisi intermarket DXY, analisis multi-timeframe, formalisasi matematis Smart Money Concepts, mitigasi lookahead bias, algoritma LightGBM, perbandingan XGBoost dan Random Forest, selective prediction with reject option, metrik evaluasi pembelajaran mesin, telaah 13 penelitian terdahulu, dan pemetaan posisi penelitian (research gaps).

BAB III METODE PENELITIAN: Memuat metodologi penelitian CRISP-DM, spesifikasi dataset, pra-pengolahan dan boundary purging, taksonomi 97 fitur multidomain, formulasi target H=48, simulasi perhitungan manual rekayasa fitur langkah-demi-langkah, konfigurasi pemodelan Baseline dan Tuned, simulasi perhitungan inferensi prediksi LightGBM manual langkah-demi-langkah, metrik evaluasi data science, rancangan pengujian sistem, dan rancangan antarmuka monitoring.

BAB IV HASIL DAN PEMBAHASAN: Menyajikan hasil pengolahan data, hasil pelatihan model LightGBM Baseline dan LightGBM Tuned, evaluasi kinerja model pada data uji out-of-sample, hasil pengujian ambang prediksi selektif, analisis kontribusi fitur, hasil pengujian ablasi kelompok fitur, serta pembahasan terhadap hasil eksperimen berdasarkan tujuan penelitian.

BAB V PENUTUP: Menyajikan kesimpulan komprehensif yang menjawab seluruh rumusan masalah penelitian secara tuntas serta saran-saran terarah bagi pengembangan riset ke depan.

BAB II
TINJAUAN PUSTAKA

2.1 Emas Spot Dunia (XAUUSD) dan Karakteristik Deret Waktu Finansial

Pasar komoditas emas spot terhadap Dolar Amerika Serikat (dikenal secara universal dengan simbol XAUUSD) merupakan instrumen derivatif keuangan berlikuiditas tinggi yang diperdagangkan secara terdesentralisasi (Over-the-Counter / OTC) selama 24 jam sehari, lima hari seminggu. Pergerakan harga emas digerakkan secara berkesinambungan melintasi empat sesi perdagangan utama dunia: Sesi Sydney, Tokyo (Asia), London (Eropa), dan New York (Amerika Serikat). Karakteristik likuiditas yang melimpah ini menjadikan XAUUSD sebagai instrumen lindung nilai (safe haven asset) terdepan di dunia dalam menghadapi ketidakpastian geopolitik dan lonjakan inflasi global.

Secara ekonometrika dan komputasi deret waktu finansial (Financial Time Series), data harga pasar emas memiliki sifat fisik dan statistik yang sangat menantang bagi algoritma kecerdasan buatan, antara lain:

1. Ketakstasioneran (Non-Stationarity): Deret harga mentah P_t memiliki nilai rata-rata (mean) dan varians yang berubah secara konstan terhadap waktu, serta mengandung akar unit (unit root non-stationary I(1)). Penggunaan harga nominal mentah secara langsung ke dalam model machine learning berpotensi menimbulkan permasalahan metodologis karena menyebabkan korelasi lancung (spurious correlation). Oleh karena itu, harga mentah wajib ditransformasikan ke dalam bentuk stasioner I(0), salah satunya melalui imbal hasil logaritmik (log return):

Rt = ln ( Pt / Pt-1 ) = ln(Pt) - ln(Pt-1)	(2.1)

di mana:
  • R_t : imbal hasil logaritmik (log return) pada periode t
  • P_t : harga penutupan instrumen pada periode observasi t
  • P_(t-1) : harga penutupan instrumen pada periode observasi sebelumnya (t-1)

2. Rasio Sinyal terhadap Derau Rendah (Low Signal-to-Noise Ratio): Pada skala waktu intraday frekuensi menengah seperti timeframe 15 menit (M15), dinamika pergerakan harga didominasi oleh derau acak (random walk noise), pergeseran likuiditas sesaat, dan manipulasi spread broker. Pola pergerakan tren yang memiliki persistensi informasional hanya mencakup sebagian kecil dari keseluruhan data.

3. Leptokurtik dan Penggumpalan Volatilitas (Fat Tails & Volatility Clustering): Distribusi imbal hasil harga emas tidak mengikuti distribusi normal Gauss baku, melainkan memiliki ekor tebal (fat tails) dengan nilai kurtosis tinggi (leptokurtic). Selain itu, pasar finansial memperlihatkan fenomena penggumpalan volatilitas (volatility clustering), di mana periode berfluktuasi tinggi cenderung diikuti oleh fluktuasi tinggi berikutnya, dan periode tenang diikuti ketenangan serupa (Mandelbrot, 1963).

2.2 Transmisi Intermarket Indeks Dolar AS (DXY) dan Hubungan Keterbalikan Moneter

Dalam sistem moneter internasional, komoditas emas dinilai secara universal dalam satuan mata uang Dolar Amerika Serikat (USD per troy ounce). Keterikatan moneter ini melahirkan prinsip transmisi intermarket mendasar, di mana pergerakan harga emas spot berkorelasi negatif kuat terhadap Indeks Dolar Amerika Serikat (DXY). Indeks DXY merupakan rata-rata geometris terbobot yang mengukur kekuatan relatif mata uang USD terhadap sekeranjang enam mata uang utama dunia: Euro (EUR, bobot 57.6%), Yen Jepang (JPY, 13.6%), Pound Sterling (GBP, 11.9%), Dolar Kanada (CAD, 9.1%), Krona Swedia (SEK, 4.2%), dan Franc Swiss (CHF, 3.6%).

Secara teoretis, apresiasi tajam DXY (dolar menguat) menyebabkan emas menjadi relatif lebih mahal bagi pemegang mata uang non-dolar, sehingga menekan permintaan emas global dan memicu penurunan harga XAUUSD. Sebaliknya, depresiasi DXY membuka ruang apresiasi bagi harga emas (Sayegh & Accary, 2026). Dalam konteks mikrostruktur likuiditas, ketidakselarasan pembentukan titik ekstrem harga antara XAUUSD dan DXY memunculkan fenomena divergensi institusional yang dikenal sebagai Smart Money Tool (SMT) Divergence. Sebagai contoh, apabila harga emas mencetak level terendah baru yang lebih rendah (lower low) sementara Indeks DXY gagal mencetak level tertinggi baru yang lebih tinggi (failure to make higher high), kondisi ini mengindikasikan ketidaksediaan pelaku institusional untuk terus membeli Dolar, sehingga membuka potensi pembalikan arah bullish yang sangat tajam pada instrumen emas.

2.3 Analisis Konteks Multi-Timeframe dan Teori Fraktal Pasar

Pasar keuangan global beroperasi berdasarkan struktur geometri fraktal, di mana pola pergerakan harga pada kerangka waktu mikro (intraday) merupakan replika berskala kecil dari tren struktural pada kerangka waktu makro (Mandelbrot, 1997). Analisis deret waktu finansial yang mengisolasi observasi pada timeframe tunggal (single-timeframe M15) rentan terjebak dalam bias lokal (noise trap) karena tidak mempertimbangkan posisi harga terhadap benteng likuiditas pada kerangka waktu yang lebih tinggi.

Penelitian ini menerapkan kerangka analisis multi-timeframe terpadu dengan mengekstraksi jangkar tren mayor dari kerangka waktu 1 Jam (H1) dan 4 Jam (H4). Indikator Exponential Moving Average periode 50 (EMA 50) dan periode 200 (EMA 200) pada skala H1 dan H4 dihitung secara kausal untuk memetakan rezim pasar. Kondisi di mana harga penutupan berada di atas EMA 50 dan EMA 50 berada di atas EMA 200 pada skala H4 merepresentasikan rezim tren naik kuat (macro bullish regime), sehingga sinyal pembalikan arah minor pada kerangka waktu M15 dapat dikontekstualisasikan secara objektif oleh model machine learning.

2.4 Landasan Teori Indikator Teknis dan Osilator Momentum Deret Waktu Finansial

Indikator teknis dan osilator momentum merupakan transformasi matematis terhadap deret harga historis (Open, High, Low, Close) yang dirancang untuk mengekstrak informasi mengenai kecepatan perubahan harga, tingkat volatilitas relatif, dan kejenuhan tren. Dalam arsitektur 97 fitur multidomain penelitian ini, indikator teknis dihitung secara kausal menggunakan data yang telah tertutup pada waktu observasi t untuk menghindari lookahead bias. Landasan matematis indikator teknis utama dirumuskan sebagai berikut:

1. Exponential Moving Average (EMA)

Exponential Moving Average (EMA) memberikan bobot secara eksponensial lebih besar pada observasi harga penutupan terkini dibandingkan rata-rata bergerak sederhana (SMA). Formulasi rekursif EMA adalah:

(2.5)

(2.6)

Keterangan: n adalah periode EMA; C_t adalah harga penutupan pada waktu t; dan α adalah faktor penghalusan (smoothing factor). Nilai awal EMA diinisialisasi menggunakan rata-rata sederhana pada periode warm-up.

2. Relative Strength Index (RSI)

Relative Strength Index (RSI) mengukur momentum pergerakan harga dengan membandingkan besaran kenaikan dan penurunan harga penutupan dalam rentang skala terstandardisasi 0 hingga 100:

(2.7)

(2.8)

Keterangan: AverageGain_n(t) dan AverageLoss_n(t) adalah rata-rata kenaikan dan penurunan harga selama n periode yang dihitung menggunakan metode perataan eksponensial Wilder untuk menjamin stabilitas deret.

3. Stochastic RSI

Stochastic RSI menerapkan formula osilator stokastik pada nilai RSI untuk meningkatkan sensitivitas terhadap kejenuhan momentum lokal:

(2.9)

(2.10)

(2.11)

Keterangan: K adalah nilai Stochastic RSI sebelum penghalusan; D adalah garis sinyal berupa rata-rata bergerak dari nilai K; dan m adalah periode penghalusan (m = 3).

4. Bollinger Bands

Bollinger Bands membentuk saluran volatilitas dinamis yang mengukur deviasi harga relatif terhadap nilai tengahnya:

(2.12)

(2.13)

(2.14)

Dengan demikian, posisi harga relatif dan lebar saluran volatilitas dihitung sebagai:

(2.15)

(2.16)

Keterangan: n adalah periode perhitungan (n = 20); k adalah pengali simpangan baku (k = 2); σ_n(t) adalah simpangan baku harga penutupan pada jendela n; dan ε = 10⁻⁶ adalah konstanta stabilitas numerik.

5. Average True Range (ATR) dan Volatilitas Relatif

(2.17)

(2.18)

Keterangan: TR_t adalah True Range; ATR_n(t) adalah Average True Range 14 periode; dan ATR_Pct_t adalah normalisasi volatilitas terhadap harga penutupan sehingga invarian terhadap skala nominal dolar.

2.5 Teori Mikrostruktur Pasar dan Smart Money Concepts (SMC) Kausal

Paradigma Smart Money Concepts (SMC) dan Inner Circle Trader (ICT) mendalilkan bahwa fluktuasi harga di pasar keuangan modern tidak sepenuhnya berlangsung acak, melainkan dipandu oleh algoritma penyedia likuiditas antarbank (Interbank Price Delivery Algorithm / IPDA). Institusi keuangan berskala besar tidak dapat memasukkan volume transaksi ratusan ribu lot secara instan tanpa menggeser harga pasar secara drastis (market impact). Oleh sebab itu, institusi harus mengakumulasi atau mendistribusikan likuiditas secara bertahap pada area-area geometri tertentu. Dalam penelitian ini, konsep-konsep mikrostruktur SMC diformulasikan secara deterministik matematis ke dalam variabel komputasi:

2.5.1 Fair Value Gap (FVG)

Fair Value Gap merepresentasikan ketidakseimbangan likuiditas (price imbalance) dalam formasi tiga lilin berurutan di mana terdapat celah ruang kosong antara sumbu lilin pertama dan sumbu lilin ketiga akibat dorongan impulsif lilin kedua:

FVG_Bullt = 1  jika  Lowt > Hight-2 ;   0  lainnya	(2.2)

di mana:
  • FVG_Bull_t : indikator biner celah ketidakseimbangan pembelian (Bullish Imbalance)

FVG_Beart = 1  jika  Hight < Lowt-2 ;   0  lainnya	(2.3)

di mana:
  • FVG_Bear_t : indikator biner celah ketidakseimbangan penjualan (Bearish Imbalance)

2.5.2 Order Block (OB) Kausal Berbasis Delayed Confirmation (t-2)

Order Block merupakan zona harga konsolidasi terakhir sebelum terjadinya pergerakan harga impulsif berskala besar yang digerakkan oleh penempatan order institusional. Untuk mencegah bias kebocoran data masa depan, penelitian ini menetapkan protokol delayed confirmation dua candle (t-2). Sebuah Bullish Order Block hanya dinyatakan aktif dan valid pada lilin t apabila lilin t-2 merupakan lilin turun (bearish) yang diikuti oleh lilin impulsif naik pada lilin t dengan rentang tubuh melebihi ambang volatilitas rata-rata:

OB_Bullt = 1  jika  (Closet-2 < Opent-2)  dan  (Closet > Opent)  dan  (|Closet - Opent| ≥ 1.5 × Mean_Body20) ;   0  lainnya	(2.4)

di mana:
  • OB_Bull_t : indikator biner zona penumpukan order beli institusional kausal
  • Mean_Body_20 : rata-rata ukuran absolut tubuh lilin selama 20 periode terakhir

2.5.3 Break of Structure (BOS) dan Change of Character (CHoCH)

Struktur pasar dipetakan melalui titik-titik ayunan ekstrem lokal (Swing High dan Swing Low) dalam jendela observasi 20 periode. Break of Structure (BOS) terjadi ketika harga penutupan menembus titik ayunan sebelumnya yang searah dengan tren utama, mengindikasikan kelanjutan tren (trend continuation). Sementara itu, Change of Character (CHoCH) menandai fase awal pembalikan arah struktural ketika harga menembus titik ayunan yang berlawanan dengan arah momentum historis.

2.5.4 Perburuan Likuiditas (Liquidity Sweep / Stop Hunt)

Perburuan likuiditas terjadi ketika harga bergerak menembus level tertinggi atau terendah sebelumnya melalui sumbu lilin (wick) untuk memicu order stop-loss pelaku pasar ritel dan mengaktifkan likuiditas pesanan beli/jual tertunda (breakout orders). Namun, sebelum lilin ditutup, harga ditarik kembali ke dalam rentang sebelumnya sehingga harga penutupan tetap berada di bawah level penembusan. Peristiwa ini merepresentasikan penolakan harga semu (false breakout) dan mengindikasikan potensi pembalikan arah harga yang segera.

2.6 Kebocoran Data Masa Depan (Lookahead Bias & Data Leakage) dan Protokol Boundary Purging

Lookahead bias (dikenal pula sebagai data leakage atau peeking bias) merupakan permasalahan metodologis yang serius dalam pemodelan deret waktu finansial, di mana informasi masa depan (t+n) secara tidak sengaja terintegrasi ke dalam komputasi matriks fitur pada waktu t (López de Prado, 2018). Fenomena ini menyebabkan model menghasilkan skor akurasi in-sample yang luar biasa tinggi (sering kali >80%), namun mengalami kegagalan total saat diuji pada data riil out-of-sample karena informasi masa depan tersebut mustahil tersedia di dunia nyata.

Dalam tugas klasifikasi dengan horizon multi-langkah ke depan (horizon waktu H = 48 bar lilin M15 atau ekuivalen 12 jam), label target observasi pada waktu t dibentuk berdasarkan pergerakan lintasan harga hingga t + 48 bar ke depan. Apabila dataset dipartisi secara sekuensial pada indeks t_split menjadi himpunan latih dan himpunan uji tanpa jeda pembatas, maka observasi latih pada rentang (t_split - 48) hingga t_split akan menggunakan data lintasan harga yang telah berada di dalam rentang waktu himpunan uji. Pelanggaran batas ini dikenal sebagai leakage via target overlap. Penerapan purging buffer 96 bar lilin M15 dimaksudkan untuk menghindari tumpang tindih horizon pelabelan antara data pelatihan dan data pengujian. Prosedur ini mengurangi risiko kebocoran informasi akibat penggunaan observasi yang rentang evaluasi labelnya saling beririsan, tetapi tidak dimaksudkan untuk menghilangkan autokorelasi alami dalam data deret waktu (Lopez de Prado, 2018).

Purge_Set = { i  |  tsplit - H ≤ i ≤ tsplit + H }	(2.5)

di mana:
  • t_split : indeks titik pemisahan kronologis antarsplit data
  • H : lebar horizon target peramalan (H = 48 candle bar M15 atau 12 jam)

2.7 Formulasi Masalah: Klasifikasi Multikelas Triple-Barrier versus Ilusi Regresi Titik Nominal

Sebagian besar literatur peramalan harga pasar keuangan memperlakukan tugas prediksi sebagai regresi nilai kontinu untuk memproyeksikan harga nominal penutupan satu lilin ke depan (Close_(t+1)). Secara matematis, regresi nominal melatih model untuk meminimalkan fungsi kerugian Mean Squared Error (MSE):

min Σ [ P_(t+1) - P_hat_(t+1) ]^2

Pada data deret waktu finansial yang bersifat non-stasioner, formulasi regresi nominal menderita fenomena persistensi lag (lagged persistence). Karena harga pada t+1 berada sangat dekat dengan harga pada t, model regresi yang minim optimasi cukup mengeluarkan prediksi P_hat_(t+1) = P_t untuk meraih nilai koefisien determinasi R^2 yang sangat tinggi (>0.98) dan nilai Mean Absolute Percentage Error (MAPE) yang sangat kecil (<0.5%). Namun, model tersebut sesungguhnya tidak memiliki kapabilitas prediktif apa pun terhadap pembalikan arah pasar, melainkan hanya membuntuti harga kemarin (lag-1 persistence illusion) dan selalu terlambat saat terjadi volatilitas tinggi.

Bertolak belakang dengan regresi titik nominal yang tidak berdaya menghadapi derau acak harga mentah, tindakan operasional di pasar finansial pada hakikatnya bersifat diskrit dan terikat oleh horizon ruang serta waktu. Pendekatan terkini dalam literatur machine learning finansial (López de Prado, 2018) adalah metode pelabelan Path-Dependent Scale-Invariant Triple-Barrier Method. Metode ini menetapkan tiga batas penghalang: batas keuntungan atas (Upper Barrier / Take Profit), batas risiko bawah (Lower Barrier / Stop Loss), dan batas kadaluarsa waktu (Vertical Barrier). Secara matematis, waktu sentuh pertama (first-touch time) didefinisikan sebagai:

τ_TP = inf { Δt ∈ (0, H] | P_{t+Δt} ≥ P_t + TP_t }
τ_SL = inf { Δt ∈ (0, H] | P_{t+Δt} ≤ P_t - SL_t }
τ_H = H = 48 candle bar (12 jam)

Label target multikelas Y_t didefinisikan secara deterministik sebagai:
Y_t = 1 (Peluang Beli / Buy), jika τ_TP < min(τ_SL, τ_H)
Y_t = 2 (Peluang Jual / Sell), jika τ_SL < min(τ_TP, τ_H)
Y_t = 0 (Derau Acak / Noise-Chop), jika τ_H ≤ min(τ_TP, τ_SL)

Keterangan:
• Y_t: label target multikelas pada waktu observasi t (0 = Noise/Chop, 1 = Buy, 2 = Sell)
• P_t: harga penutupan instrumen XAUUSD pada bar t
• TP_t: ambang batas target keuntungan dinamis berbasis 2,0 x ATR_14 (asimetris R:R 1:2,0)
• SL_t: ambang batas risiko adaptif berbasis Zone-SL (dibatasi 0,75 x ATR hingga 1,50 x ATR)
• H: batas horizon waktu maksimal (48 bar M15 atau 12 jam operasional pasar)

2.8 Algoritma Pohon Keputusan dan Ensemble Learning

Algoritma berbasis pohon keputusan (Decision Trees) dan metode ansambel boosting merupakan standar industri terdepan dalam pemodelan data tabular berdimensi tinggi. Dibandingkan jaringan saraf tiruan (Deep Learning) yang membutuhkan komputasi masif dan rentan mengalami memorisasi derau (overfitting) pada data tabular berderau tinggi, model pohon keputusan memiliki invariansi alami terhadap transformasi monotonik fitur dan mampu memodelkan interaksi non-linear kompleks secara efisien.

2.8.1 Light Gradient Boosting Machine (LightGBM)

LightGBM adalah kerangka kerja Gradient Boosting Decision Tree (GBDT) open-source berkinerja tinggi yang dikembangkan oleh Microsoft Research (Ke et al., 2017). Secara matematis, proses boosting membangun ansambel aditif K pohon regresi f_k(x) guna meminimalkan fungsi kerugian logaritmik ter-regularisasi:

L(t) = ∑ l( yi, y_hati(t-1) + ft(xi) ) + Ω( ft)	(2.7)

di mana:
  • L^(t) : fungsi tujuan (objective loss function) pada iterasi boosting ke-t
  • l(y_i, y_hat_i) : fungsi kerugian logaritmik (binary log-loss)
  • Omega(f_t) : suku penalti regularisasi kompleksitas pohon

Penalti regularisasi pohon Omega(f_t) diformulasikan untuk mengendalikan jumlah daun T dan bobot daun w:

Ω( ft) = γ T + ½ λ ∑ wj² + α ∑ |wj|	(2.8)

di mana:
  • T : total jumlah daun dalam satu pohon keputusan
  • w_j : nilai bobot prediksi pada daun ke-j
  • gamma, lambda, alpha : parameter regularisasi penalti pemisahan, penalti L2, dan penalti L1

Melalui pendekatan aproksimasi deret Taylor orde kedua, fungsi tujuan disederhanakan menjadi:

L(t) ≈ ∑ [ gi ft(xi) + ½ hi ft²(xi) ] + Ω( ft)	(2.9)

di mana:
  • g_i : gradien turunan pertama fungsi kerugian terhadap prediksi sebelumnya
  • h_i : turunan kedua (Hessian) fungsi kerugian terhadap prediksi sebelumnya

Untuk pemodelan klasifikasi multikelas 3-kelas (K = 3) pada LightGBM, fungsi objektif yang dioptimalkan adalah Multiclass Cross-Entropy Log Loss: L = - ∑_{i=1}^N ∑_{k=0}^{K-1} y_{i,k} ln(p_{i,k}), di mana y_{i,k} adalah matriks biner one-hot encoding dari label sebenarnya, dan p_{i,k} adalah probabilitas terprediksi untuk kelas k pada sampel i yang dihitung menggunakan fungsi aktivasi Softmax:
p_{i,k} = exp(z_{i,k}) / [ ∑_{j=0}^{K-1} exp(z_{i,j}) ]. Nilai gradien turunan pertama g_{i,k} dan Hessian h_{i,k} diturunkan secara analitis dari fungsi Softmax untuk memandu pemisahan cabang pohon (split gain) secara efisien.

gi = pi - yi	(2.10)

di mana:
  • p_i : estimasi probabilitas sigmoid model pada sampel ke-i, y_i : label aktual {0, 1}

hi = pi ( 1 - pi )	(2.11)

di mana:
  • h_i : bobot kelengkungan Hessian yang merepresentasikan varians estimasi

Berdasarkan gradien dan Hessian tersebut, nilai bobot daun optimal w_j* dan penurunan kerugian pemisahan daun (Split Gain G) dihitung:

wj* = - [ ∑ gi ] / [ ∑ hi + λ ]	(2.12)

di mana:
  • w_j* : nilai skor prediksi optimal yang ditetapkan pada simpul daun j

G = ½ [ ( ∑ gL)² / ( ∑ hL + λ ) + ( ∑ gR)² / ( ∑ hR + λ ) - ( ∑ gI)² / ( ∑ hI + λ ) ] - γ	(2.13)

di mana:
  • G : perolehan informasi (split gain) dari pembelahan simpul
  • Index L, R, I : himpunan sampel anak kiri, anak kanan, dan simpul induk

Keunggulan efisiensi komputasi LightGBM dibandingkan algoritma boosting konvensional bertumpu pada dua teknik terobosan: (1) Gradient-based One-Side Sampling (GOSS), yang mempertahankan seluruh sampel bergradien besar dan melakukan penarikan sampel acak terbobot terhadap sampel bergradien kecil; serta (2) Exclusive Feature Bundling (EFB), yang menggabungkan fitur-fitur eksklusif yang jarang bernilai tidak-nol bersamaan ke dalam satu bundel fitur terpadu, mereduksi kompleksitas pencarian titik pisah secara dramatis.

2.8.2 LightGBM Baseline versus LightGBM Tuned (In-Model Regularization)

Penelitian ini membandingkan kinerja model LightGBM dalam dua konfigurasi sistematis: (1) LightGBM Baseline, yakni model yang dilatih menggunakan konfigurasi hyperparameter bawaan tanpa modifikasi kedalaman maupun regularisasi; serta (2) LightGBM Tuned, yakni model yang dikonfigurasi melalui penyetelan defensif ketat pada data validasi dengan membatasi jumlah daun (num_leaves = 24), kedalaman pohon (max_depth = 5), ukuran sampel minimum per daun (min_child_samples = 50), serta penalti regularisasi L1 dan L2 (reg_alpha = 0.1, reg_lambda = 1.0). Pembatasan arsitektur ini memaksa pohon keputusan untuk mempelajari pola kausal global dan menolak memorisasi fluktuasi derau lokal.

2.8.3 Model Pembanding dalam Literatur: XGBoost dan Random Forest

Sebagai tolok ukur komparatif ilmiah (benchmarking), dibangun dua model pohon keputusan ansambel terkemuka lainnya: (1) Extreme Gradient Boosting (XGBoost) (Chen & Guestrin, 2016), yang menerapkan paradigma boosting berbasis skema pertumbuhan pohon level-wise dan pemangkasan simpul (pruning) konservatif; serta (2) Random Forest (Breiman, 2001), yang menerapkan paradigma bagging dengan membangun ratusan pohon keputusan acak secara independen melalui pencuplikan bootstrap dan pemungutan suara rata-rata probabilitas.

2.9 Prediksi Selektif dengan Opsi Tolak (Selective Prediction with Reject Option)

Dalam klasifikasi machine learning standar, prediksi ditentukan oleh kaidah argmax sederhana (memilih kelas dengan probabilitas terbesar). Namun pada domain pasar keuangan yang memiliki rasio sinyal-terhadap-derau sangat rendah, pendekatan argmax memicu overtrading dan kerugian fatal. Teori Prediksi Selektif dengan Opsi Tolak (Selective Prediction with Reject Option) yang dipelopori oleh Chow (1970) dan dikembangkan oleh Geifman & El-Yaniv (2019) menyatakan bahwa pengklasifikasi optimal berhak menolak membuat keputusan (abstain/reject) apabila tingkat keyakinan model berada di bawah ambang batas kelayakan tertentu. Pada sistem ini, fungsi keputusan selektif f(x) dirumuskan sebagai:

f(x) = BUY, jika P(Buy|x) - P(Sell|x) ≥ θ dan GK_Vol_Ratio ≥ 0,85
f(x) = SELL, jika P(Sell|x) - P(Buy|x) ≥ θ dan GK_Vol_Ratio ≥ 0,85
f(x) = STANDBY (Reject Option), jika |P(Buy|x) - P(Sell|x)| < θ atau GK_Vol_Ratio < 0,85

di mana θ adalah margin keyakinan selektif (θ = 0,08). Mekanisme ini menetapkan aturan ketat: sistem hanya bertindak jika keyakinan model unggul signifikan di atas kelas lawannya dan volatilitas pasar mencukupi, sedangkan pada kondisi bimbang sistem memilih STANDBY.

Skor logit mentah dari ansambel LightGBM F(x) ditransformasikan menjadi probabilitas posterior kontinu melalui fungsi Sigmoid:

P( Y = 1 | x ) = σ( F(x) ) = 1 / [ 1 + e-F(x) ]	(2.14)

di mana:
  • P(Y=1 | x) : estimasi probabilitas posterior terjadinya kenaikan harga (Bullish)

Fungsi keputusan selektif dengan opsi tolak didefinisikan terhadap ambang batas keyakinan tau in [0.50, 0.80]:

c_hat(x) = { 1, jika P(Y=1|x) ≥ τ ;  0, jika P(Y=0|x) ≥ τ ;  Reject, jika max(P, 1-P) < τ }	(2.15)

di mana:
  • c_hat(x) : keputusan prediksi akhir model
  • tau : ambang batas keyakinan minimum (selective confidence threshold)
  • Reject : opsi penolakan / abstain (STANDBY) untuk menghindari derau pasar acak

2.10 Metrik Evaluasi Pembelajaran Mesin Data Science Murni

Evaluasi kinerja model difokuskan secara murni pada metrik evaluasi machine learning dan data science tabular berstandar internasional:

1. Akurasi (Accuracy): Proporsi total prediksi benar terhadap keseluruhan sampel data uji:

Akurasi = ( TP + TN ) / ( TP + TN + FP + FN )	(2.16)

2. Presisi (Precision): Ketepatan model saat memprediksi arah kenaikan harga:

Presisi = TP / ( TP + FP )	(2.17)

3. Recall (Sensitivitas): Kemampuan model menjaring seluruh peluang kenaikan harga aktual:

Recall = TP / ( TP + FN )	(2.18)

4. Macro F1-Score: Rata-rata harmonis tak terbobot dari F1-Score masing-masing dari ketiga kelas (Kelas 0: Noise, Kelas 1: Buy, Kelas 2: Sell) guna mengevaluasi ketahanan diskriminasi model tanpa terdistorsi oleh ketidakseimbangan proporsi sampel antar-kelas:

MacroF1 = (F1_0 + F1_1 + F1_2) / 3	(2.26)

(2.25)

5. Logarithmic Loss (Log Loss): Penalti matematis terhadap ketidakpastian kalibrasi probabilitas multikelas:

LogLoss = - 1/N ∑_{i=1}^N ∑_{k=0}^2 y_{i,k} ln(p_{i,k})	(2.20)

6. Brier Score: Kuadrat rata-rata selisih deviasi antara vektor probabilitas keluaran model terhadap label ground truth multikelas (one-hot encoding):

Brier = 1/N ∑_{i=1}^N ∑_{k=0}^2 (p_{i,k} - y_{i,k})²	(2.21)

7. ROC-AUC: Luas area di bawah kurva karakteristik operasi penerima untuk mengukur daya pisah model:

ROC_AUC = [ ∑ rank(pi) - npos(npos + 1)/2 ] / [ npos × nneg ]	(2.22)

2.11 Analisis Atribusi Fitur: Normalized Relative Feature Gain dan Leave-One-Domain-Out Ablation

Guna membedah transparansi kotak hitam (black-box) model pembelajaran mesin, penelitian ini menghitung atribusi kontribusi fitur berdasarkan Normalized Relative Feature Gain. Nilai ini mengukur akumulasi total penurunan fungsi kerugian (split gain) yang disumbangkan oleh fitur f di seluruh simpul pemisahan pohon dibagi dengan total split gain seluruh fitur:

Gain_norm(f) = [ ∑ ΔLt ] / [ ∑ ΔLtotal ] × 100%	(2.23)

di mana:
  • Delta L_t : penurunan nilai fungsi kerugian (gain) saat fitur f dipilih sebagai variabel pemisah

Di samping analisis feature gain, dilakukan pengujian Leave-One-Domain-Out Ablation, di mana masing-masing kelompok domain fitur (Intermarket DXY, Struktur Makroekonomi, atau Multi-Timeframe) dihilangkan secara bergantian dari dataset pelatihan guna membuktikan signifikansi empiris setiap domain terhadap stabilitas metrik ROC-AUC dan Log Loss.

2.12 Integrasi Inferensi API MetaTrader 5 (MT5 Python API) untuk Pencatatan Operasional

MetaTrader 5 (MT5) merupakan terminal transaksi finansial multi-aset standar global. Ketersediaan pustaka resmi Python MetaTrader5 memungkinkan integrasi langsung antara pipeline kecerdasan buatan berbasis Python dan terminal pasar live. Sistem memanfaatkan fungsi penarikan candle sinkron (copy_rates_from_pos) untuk mengekstrak 97 fitur multidomain secara real-time pada closed candle M15, melakukan inferensi LightGBM beku (frozen model), dan mencatat seluruh distribusi probabilitas ke dalam file log transaksi operasional secara deterministik.

2.13 Penelitian Terdahulu dan Posisi Penelitian

Tinjauan kritis terhadap literatur ilmiah bereputasi internasional dalam domain peramalan harga finansial dan machine learning dipetakan pada Tabel 2.1. Matriks perbandingan ini menelaah secara objektif instrumen yang diteliti, algoritma yang digunakan, dimensi fitur, metrik evaluasi, serta kelemahan metodologis yang ditinggalkan untuk diselesaikan oleh penelitian ini.

Tabel 2.1 Matriks Komparasi Penelitian Terdahulu (State-of-the-Art) dan Posisi Penelitian

2.13.2 Analisis Kesenjangan Riset (Research Gaps)

Berdasarkan pemetaan matriks komparasi pada Tabel 2.1, teridentifikasi empat kesenjangan penelitian mendasar yang menjadi pijakan kokoh penelitian ini:

1. Kesenjangan Formulasi Masalah (Regresi Nominal vs Klasifikasi Probabilitas Diskrit): Penelitian terdahulu terjebak dalam regresi harga nominal yang rentan terhadap fenomena lagged persistence semu. Penelitian ini memformulasikan tugas peramalan secara murni ke dalam klasifikasi biner probabilitas arah pada horizon 48 bar M15 (H=48).

2. Kesenjangan Integritas Temporal dan Kebocoran Data (Lookahead Bias): Banyak penelitian mengalami kebocoran data akibat penggunaan harga candle berjalan (intra-bar leakage) atau pelabelan struktur retroaktif. Penelitian ini menerapkan protokol kausal mutlak: closed candle t-1, delayed confirmation t-2 pada Order Block, causal forward fill pada DXY, serta penegakan jeda purging buffer 96 bar antarsplit.

3. Kesenjangan Dimensi Fitur Multidomain (Isolasi Aset Tunggal): Mayoritas literatur hanya memanfaatkan data internal XAUUSD secara terisolasi. Penelitian ini mengintegrasikan 97 fitur prediktif multidomain yang memadukan geometri candlestick, SMC kausal deterministik, transmisi intermarket DXY (13 fitur), konteks multi-timeframe H1 & H4 (6 fitur), dan struktur jangka panjang makroekonomi (5 fitur) yang seluruhnya bersifat stasioner.

4. Kesenjangan Evaluasi Probabilitas dan Opsi Tolak (Reject Option): Evaluasi konvensional mengabaikan kalibrasi probabilitas dan memaksakan prediksi pada ambang 0.50. Penelitian ini menerapkan Selective Prediction with Reject Option untuk memvalidasi peningkatan presisi model pada berbagai tingkat ambang keyakinan selektif tau in [0.50, 0.80].

BAB III
METODE PENELITIAN

3.1 Kerangka Kerja Penelitian

Penelitian ini dilaksanakan dengan mengadopsi kerangka kerja standar industri Cross-Industry Standard Process for Data Mining (CRISP-DM) yang diadaptasi secara khusus untuk domain komputasi finansial dan pemodelan deret waktu kausal. Kerangka kerja CRISP-DM menyediakan alur penelitian yang terstruktur, berulang (iterative), dan terukur secara ilmiah, yang mencakup enam fase operasional:

1. Fase Pemahaman Masalah (Business & Research Understanding): Menganalisis karakteristik non-stasioner dan kerapatan derau tinggi pada instrumen XAUUSD, mengidentifikasi kelemahan mendasar model regresi nominal (lagged persistence), merumuskan horizon target tiga kelas Triple Barrier terstandardisasi 12 jam (48 candle bar M15 / H=48), serta membatasi ruang lingkup penelitian murni pada evaluasi data science machine learning.

2. Fase Pemahaman dan Pengumpulan Data (Data Understanding & Collection): Mengumpulkan data sekunder deret waktu historis tick dan candle level melalui antarmuka resmi MetaTrader 5 Python API untuk pasangan instrumen XAUUSD (timeframe M15, H1, H4) dan Indeks Dolar AS (DXY M15) sebanyak 50.000 candle bar berurutan waktu.

3. Fase Pra-pengolahan Data & Rekayasa Fitur (Data Preparation & Feature Engineering): Membersihkan data anomali, melakukan penyelarasan waktu intermarket berbasis forward fill (ffill) tanpa backward fill, merekayasa 97 fitur multidomain multidomain stasioner berbasis closed candle t-1 dan delayed confirmation t-2, menyusun variabel target klasifikasi tiga kelas Triple Barrier (Noise, Buy, Sell) H=48, membagi dataset secara kronologis (70:15:15), serta menerapkan pemotongan batas partisi (boundary purging) sebesar 96 candle bar antarsplit.

4. Fase Pemodelan (Modeling & Hyperparameter Tuning): Melatih model klasifikasi LightGBM Baseline menggunakan konfigurasi default bawaan, melakukan penyetelan hyperparameter defensif dan regularisasi pada data validasi untuk menghasilkan model LightGBM Tuned, serta melatih model pembanding benchmark (XGBoost dan Random Forest) pada kondisi eksperimen yang setara.

5. Fase Evaluasi (Evaluation): Mengukur performa generalisasi model pada data uji independen out-of-sample menggunakan metrik klasifikasi statistik (ROC-AUC, Log Loss, Brier Score, Precision, Recall, Macro F1-Score), menganalisis kurva selective prediction with reject option pada rentang ambang keyakinan tau in [0.50, 0.80], menghitung atribusi informasi melalui Normalized Relative Feature Gain, serta melaksanakan uji ablasi Leave-One-Domain-Out.

6. Fase Penerapan & Pengujian Operasional (Deployment & Operational Testing): Membekukan bobot model terbaik (REF-27 Frozen Protocol), mengintegrasikannya ke dalam modul inferensi real-time via MetaTrader 5 API untuk mencatat log prediksi forward testing operasional, serta melakukan pengujian fungsionalitas blackbox sistem.

Gambar 3.1 Diagram Alir Tahapan Metodologi Penelitian CRISP-DM

3.2 Pengumpulan Data (Data Collection)

3.2.1 Instrumen dan Sumber Data Deret Waktu Finansial

Dataset deret waktu finansial dihimpun secara otomatis melalui terminal perdagangan MetaTrader 5 yang terhubung ke server live broker Exness menggunakan pustaka Python MetaTrader5. Dataset mencakup empat rangkaian data terpadu:

1. XAUUSD Timeframe M15 (Primary Timeframe): Sebanyak 50.000 candle bar M15 (mencakup sekitar dua tahun perdagangan aktif 2024-2026). Setiap candle memuat atribut Open, High, Low, Close, Tick Volume, Spread, dan Timestamp Unix.

2. XAUUSD Timeframe H1 (Intermediate Context): Sebanyak 10.000 candle bar H1 yang ditarik sinkron untuk mengekstrak indikator tren per jam (EMA 50 H1).

3. XAUUSD Timeframe H4 (Macro Structural Context): Sebanyak 5.000 candle bar H4 yang ditarik sinkron untuk mengekstrak jangkar tren makro harian (EMA 50 H4 dan EMA 200 H4).

4. Indeks Dolar Amerika Serikat (DXY M15): Sebanyak 50.000 candle bar M15 instrumen Indeks Dolar AS yang tersinkronisasi pada zona waktu broker yang sama.

3.2.2 Proksi Struktur Makroekonomi Berbasis Kalender Siklus

Guna merefleksikan rezim volatilitas makroekonomi tanpa menimbulkan kebocoran data (leakage), informasi rilis berita ekonomi global tidak dimasukkan sebagai angka aktual deviasi konsensus, melainkan diklasifikasikan sebagai Calendar-Based Macro-Event Proxy (proksi berbasis penanggalan siklus kalender):

1. Is_NFP_Week (Pekan Non-Farm Payrolls): Bernilai 1 jika tanggal lilin berada di antara tanggal 1 hingga 7 pada bulan berjalan dan hari lilin berada di antara hari Senin hingga Jumat pertama.

2. Is_CPI_Day (Hari Rilis Indeks Harga Konsumen): Bernilai 1 jika tanggal lilin berada di antara tanggal 10 hingga 15 setiap bulannya pada hari kerja aktif.

3. Is_FOMC_Week (Pekan Rapat Kebijakan Suku Bunga The Fed): Bernilai 1 jika tanggal lilin berada pada pekan ketiga setiap bulan berjalan.

3.3 Pra-pengolahan Data dan Penyelarasan Temporal

3.3.1 Penyelarasan Waktu Intermarket (Causal Forward Fill)

Data XAUUSD M15 ditetapkan sebagai indeks waktu acuan utama (primary temporal index). Penyelarasan data deret waktu Indeks Dolar DXY terhadap indeks waktu XAUUSD dilakukan secara kausal menggunakan metode forward fill (ffill). Nilai DXY pada waktu t hanya diisi oleh nilai penutupan lilin DXY terakhir yang telah tersedia di masa lampau. Sistem melarang keras penggunaan backward fill (bfill) guna mencegah terjadinya perembesan harga masa depan ke masa lalu.

3.3.2 Pembagian Dataset Kronologis (Time-Series Split)

Mengingat struktur dependensi waktu pada data finansial, pembagian dataset dilakukan secara kronologis berurutan waktu tanpa pengacakan masa depan (no future shuffling) dengan proporsi 70 : 15 : 15 dari total 50.000 candle bar M15:

1. Data Latih (Training Set ~70%): Sebanyak 34.785 candle bar M15 awal yang dialokasikan bagi algoritma untuk mempelajari pola hubungan fitur dan struktur pohon keputusan.

2. Data Validasi (Validation Set ~15%): Sebanyak partisi data validasi kronologis yang dialokasikan untuk penyetelan hiperparameter defensif dan seleksi ambang batas keyakinan.

3. Data Uji Out-of-Sample (Test Set ~15%): Sebanyak 5.000 candle bar M15 akhir (OOS) yang disisihkan secara mutlak dari proses pelatihan sebagai instrumen pengujian performa generalisasi model.

3.3.3 Protokol Boundary Purging Antarsplit

Sebanyak 305 candle bar pertama dialokasikan sebagai warm-up window guna menjamin konvergensi perhitungan indikator jangka panjang (seperti EMA 200). Selain itu, guna mengeliminasi tumpang tindih label target H=48 pada titik transisi pemisahan data latih-validasi dan validasi-uji, diterapkan jeda purging buffer sebesar 96 candle bar (24 jam perdagangan) pada setiap batas partisi:

Indeks_Purge = { t  |  tsplit - 5 ≤ t ≤ tsplit + 5 }	(3.1)

di mana:
  • t_split : stempel waktu batas partisi pemisahan data kronologis

3.4 Rekayasa Fitur Multidomain (Master 97 Fitur Kanonikal NewDXY-97F Frozen Protocol)

Penelitian ini merancang arsitektur rekayasa fitur komprehensif yang memadukan Master 97 Fitur Kanonikal Multidomain (NewDXY-97F Frozen Protocol). Seluruh fitur direkayasa secara strictly causal hanya menggunakan candle bar yang telah ditutup (closed bar t) guna menjamin tidak adanya kebocoran data. Taksonomi 97 fitur tersebut mencakup lima domain analitis: (1) Mikrostruktur Lilin M15 dan Geometri Candlestick (15 fitur), (2) Smart Money Concepts (SMC) dan Dinamika Likuiditas Kausal (30 fitur), (3) Konteks Tren Multi-Timeframe M15/H1/H4 dan Osilator Momentum (22 fitur), (4) Volatilitas Makroekonomi dan Rezim Pasar (8 fitur), serta (5) Transmisi Intermarket Indeks Dolar AS (DXY) Kausal Terbarukan (12 fitur), ditambah fitur batas risiko adaptif (10 fitur). Tabel 3.1 menyajikan taksonomi lengkap ke-97 fitur prediktor tersebut beserta formulasi matematis dan fungsi informasinya.

Tabel 3.1 Taksonomi Lengkap Master 97 Fitur Kanonikal Multidomain (NewDXY-97F Frozen Protocol)

3.5 Formulasi Target Prediksi (Labeling Formulation)

Target prediksi didefinisikan secara deterministik menggunakan metode Path-Dependent Scale-Invariant Triple-Barrier (López de Prado, 2018) dengan horizon temporal maksimal 48 candle bar M15 (ekuivalen 12 jam) dan ambang batas adaptif volatilitas ATR rasio 1:2,0. Formulasi matematisnya adalah:

Y_t = 1 (Peluang Beli / Buy), jika harga menyentuh Upper Barrier (P_t + 2,0 x ATR_14) sebelum Lower Barrier dan sebelum 48 bar;
Y_t = 2 (Peluang Jual / Sell), jika harga menyentuh Lower Barrier (P_t - Zone_SL_t) sebelum Upper Barrier dan sebelum 48 bar;
Y_t = 0 (Derau / Noise-Chop), jika dalam rentang 48 bar harga tidak menyentuh kedua batas penghalang tersebut.

(3.2)

Keterangan:
• Y_t: label target multikelas pada bar t (0 = Noise/Chop, 1 = Buy, 2 = Sell)
• Upper Barrier (Target Keuntungan Beli): P_t + 2,0 x ATR_14
• Lower Barrier (Batas Risiko Beli): P_t - Zone_SL_Buy_USD (adaptif dibatasi 0,75 x ATR hingga 1,50 x ATR)
• Vertical Barrier: t + 48 bar M15 (pembatas waktu 12 jam guna mencegah floating posisi tak berujung)
Formulasi ini memastikan bahwa target prediksi memiliki relevansi ekonomis nyata dan sepenuhnya invariant terhadap perubahan rezim volatilitas.

3.6 Simulasi Perhitungan Manual Rekayasa Fitur

Guna memberikan transparansi komputasional dan pembuktian matematis yang dapat direplikasi mengenai bagaimana sistem mentransformasikan data mentah deret waktu menjadi matriks fitur kausal (mengacu pada standar penulisan skripsi Informatika UPNVY sebagaimana disimulasikan oleh Hafizh, 2026), subbab ini menyajikan simulasi perhitungan manual langkah-demi-langkah terhadap 5 (lima) sampel candle bar M15 historis riil. Tabel 3.2 merangkum data historis harga XAUUSD dan Indeks Dolar AS pada sesi perdagangan New York.

Tabel 3.2 Sampel Data Historis Deret Waktu XAUUSD M15 dan DXY untuk Simulasi Manual

Berdasarkan sampel data historis pada Tabel 3.2, berikut adalah proses kalkulasi matematis manual langkah-demi-langkah untuk mengekstrak fitur kanonikal utama:

3.6.1 Perhitungan Geometri Candlestick pada Bar Observasi t

Pada bar observasi t (21:30 WIB), diketahui atribut lilin: Open = 4040.00, High = 4045.00, Low = 4039.50, Close = 4044.00, dan konstanta eps = 1e-6. Kalkulasi rasio geometri lilin dilakukan sebagai berikut:

1. Rentang Lilin Total (Total Range): Total_Range = High_t - Low_t = 4045.00 - 4039.50 = 5.50 USD.

2. Rentang Tubuh Lilin (Body Absolute): Body_Abs = |Close_t - Open_t| = |4044.00 - 4040.00| = 4.00 USD.

3. Rasio Kepadatan Tubuh (Body_Ratio): Body_Ratio_t = Body_Abs / (Total_Range + eps) = 4.00 / (5.50 + 0.000001) = 0.7273 (Kepadatan tubuh 72.73% mencerminkan dominasi pembeli).

4. Rasio Sumbu Atas (Upper_Wick_Ratio): Upper_Wick = High_t - max(Open_t, Close_t) = 4045.00 - 4044.00 = 1.00 USD.
Upper_Wick_Ratio_t = 1.00 / 5.50 = 0.1818 (Penolakan tekanan jual sebesar 18.18%).

5. Rasio Sumbu Bawah (Lower_Wick_Ratio): Lower_Wick = min(Open_t, Close_t) - Low_t = 4040.00 - 4039.50 = 0.50 USD.
Lower_Wick_Ratio_t = 0.50 / 5.50 = 0.0909 (Penolakan tekanan beli bawah sebesar 9.09%).

3.6.2 Perhitungan True Range dan Volatilitas Relatif (ATR_14_Pct)

True Range (TR) pada bar t dihitung berdasarkan nilai maksimum dari tiga selisih harga: (1) High_t - Low_t; (2) |High_t - Close_(t-1)|; dan (3) |Low_t - Close_(t-1)|. Dengan Close_(t-1) = 4040.00:

TR_t = max( 4045.00 - 4039.50, |4045.00 - 4040.00|, |4039.50 - 4040.00| ) = max( 5.50, 5.00, 0.50 ) = 5.50 USD.

Diasumsikan nilai rata-rata True Range 14 periode sebelumnya bernilai 3.85 USD. Nilai Average True Range (ATR_14) dimutakhirkan menggunakan formula perataan eksponensial Wilder:

ATR_14 = [ (13 × 3.85) + 5.50 ] / 14 = [ 50.05 + 5.50 ] / 14 = 55.55 / 14 = 3.9678 USD.

Normalisasi persentase volatilitas terhadap harga penutupan bar t menghasilkan:

ATR_14_Pct = ATR_14 / Close_t = 3.9678 / 4044.00 = 0.000981 (Volatilitas pasar berada pada rasio 0.0981%).

3.6.3 Perhitungan Fair Value Gap (FVG Kausal)

Pendeteksian celah likuiditas Bullish FVG diuji pada lilin ekspansi t-1 (21:15 WIB) dengan membandingkan harga Low lilin t (21:30 WIB) terhadap harga High lilin t-2 (21:00 WIB):

1. Harga Low Lilin t (21:30 WIB): Low_t = 4039.50 USD.

2. Harga High Lilin t-2 (21:00 WIB): High_(t-2) = 4033.00 USD.

3. Pengujian Celah Ketidakseimbangan: Karena Low_t (4039.50) > High_(t-2) (4033.00), maka kondisi celah kosong terpenuhi.
FVG_Bull_t = 1 (Terdeteksi Bullish Imbalance).
Ukuran Celah (FVG_Gap_Size) = (4039.50 - 4033.00) / 4044.00 = 6.50 / 4044.00 = 0.001607 (Imbalance sebesar +16.07 bps).

3.6.4 Perhitungan Order Block Kausal dengan Delayed Confirmation (t-2)

Pendeteksian zona Bullish Order Block kausal menerapkan delayed confirmation dua lilin (t-2):

1. Kondisi Lilin Anchor t-2 (21:00 WIB): Close_(t-2) = 4029.00 < Open_(t-2) = 4032.50 (Lilin Bearish penutup, Terpenuhi).

2. Kondisi Lilin Konfirmasi t-1 (21:15 WIB): Close_(t-1) = 4040.00 > Open_(t-1) = 4029.00 (Lilin Bullish ekspansif, Terpenuhi).

3. Kondisi Ambang Volatilitas Impulsif: Ukuran tubuh lilin t-1 adalah |4040.00 - 4029.00| = 11.00 USD. Diasumsikan rata-rata tubuh 20 periode Mean_Body_20 = 2.50 USD. Nilai ambang batas = 1.5 × 2.50 = 3.75 USD. Karena 11.00 >= 3.75 USD, kondisi ekspansi institusional telah memenuhi kriteria yang ditetapkan.

4. Kesimpulan OB: OB_Bull_t = 1 (Zona Bullish Order Block aktif pada rentang harga 4028.50 - 4033.00 USD).

3.6.5 Perhitungan Return Intermarket DXY dan Divergensi SMT

Data Indeks Dolar DXY pada bar observasi t adalah DXY_Close_t = 103.80 dan pada bar t-1 adalah DXY_Close_(t-1) = 103.95. Laju imbal hasil logaritmik DXY dihitung:

DXY_Return_1 = ln( 103.80 / 103.95 ) = ln( 0.998557 ) = -0.001444 (-0.144% depresiasi tajam Dolar AS).

Pengujian divergensi institusional Smart Money Tool (SMT) dilakukan dengan membandingkan titik ayunan 10 periode terakhir. Pada bar t-2, emas sempat menembus level terendah baru lokal (Low_t-2 = 4028.50 < Min_10_XAU = 4029.00), namun pada saat yang sama Indeks Dolar DXY gagal menembus level tertinggi baru lokalnya (High_DXY = 104.25 <= Max_10_DXY = 104.30). Kondisi pola pergerakan harga yang memenuhi kriteria penembusan semu ini memicu sinyal akumulasi beli tersembunyi:

SMT_Divergence_Bull_t = 1 (Terdeteksi Bullish SMT Divergence).

3.6.6 Rekapitulasi Vektor Fitur Hasil Ekstraksi Manual

Berdasarkan tahapan kalkulasi manual di atas, Tabel 3.3 merangkum representasi numerik vektor fitur x_t yang diumpankan ke dalam model inferensi.

Tabel 3.3 Rekapitulasi Vektor Fitur Hasil Kalkulasi Manual pada Bar t

3.7 Pemodelan dan Pelatihan Machine Learning

3.7.1 Konfigurasi Hyperparameter LightGBM Baseline

Model LightGBM Baseline dikonfigurasi menggunakan parameter default pustaka resmi LightGBM guna menjadi acuan dasar kinerja awal. Tabel 3.4 menyajikan rincian konfigurasi parameter LightGBM Baseline.

Tabel 3.4 Konfigurasi Hyperparameter Model LightGBM Baseline

3.7.2 Penyetelan Hyperparameter dan Regularisasi Defensif LightGBM Tuned

Untuk mengatasi sifat deret waktu finansial yang sarat derau dan mencegah memorisasi lokal, model LightGBM Tuned dibangun dengan menerapkan regularisasi ketat berbasis data validasi. Tabel 3.5 menyajikan konfigurasi hyperparameter LightGBM Tuned.

Tabel 3.5 Konfigurasi Hyperparameter Model LightGBM Tuned

3.7.3 Konfigurasi Model Pembanding Benchmark

Model pembanding dilatih menggunakan dataset yang identik dengan protokol pembagian waktu yang sama:

1. XGBoost Classifier: Dikonfigurasi dengan n_estimators = 300, max_depth = 5, learning_rate = 0.03, subsample = 0.80, colsample_bytree = 0.70, reg_alpha = 0.10, reg_lambda = 1.00, skema pemisahan level-wise.

2. Random Forest Classifier: Dikonfigurasi dengan n_estimators = 300, max_depth = 8, min_samples_split = 50, min_samples_leaf = 25, max_features = 'sqrt', bootstrap = True.

3.7.4 Protokol Pembekuan Model (REF-27 Model Freeze)

Setelah tahapan pelatihan dan validasi selesai, bobot pohon keputusan LightGBM Tuned diekspor ke dalam berkas biner serialisasi joblib ('model_lightgbm_xauusd_m15_v52.pkl'). Model ini secara resmi dibekukan (Model Protocol Freeze): tidak ada penyesuaian hyperparameter secara dinamis, tidak ada continuous retraining online, dan tidak ada modifikasi bobot selama pengujian out-of-sample dan operasional. Hal ini menjamin objektivitas integritas ilmiah bahwa seluruh temuan empiris dapat direproduksi secara konsisten (reproducible research).

3.8 Simulasi Perhitungan Prediksi LightGBM Manual

Mengadopsi kaidah transparansi komputasi pada skripsi Hafizh (2026 subbab 3.12.3 mengenai simulasi perhitungan inferensi model), subbab ini mendemonstrasikan secara analitis bagaimana model LightGBM Tuned memproses vektor fitur input x_t (dari hasil ekstraksi manual Subbab 3.6) melalui penelusuran struktur simpul pohon keputusan, mengakumulasi skor margin logit, menghitung transformasi fungsi Sigmoid, dan menerapkan aturan Selective Prediction with Reject Option.

3.8.1 Vektor Input Fitur Terpilih

Sistem menerima 1 (satu) sampel vektor fitur observasi baru x_t dengan nilai atribut utama sebagai berikut:
• F56 (SMT_Divergence_Bull) = 1.00
• F44 (DXY_Return_1) = -0.001444
• F4 (FVG_Bull) = 1.00
• F1 (Body_Ratio) = 0.7273
• F58 (Trend_H1_Bull) = 1.00

3.8.2 Penelusuran Pohon Keputusan (Decision Tree Traversal)

Formulasi umum akumulasi margin ansambel boosting (Gradient Boosted Trees) dinyatakan sebagai berikut:

(3.4)

Keterangan:
• F_M(x): skor mentah (raw margin logit) setelah seluruh M pohon keputusan diproses
• F_0: bias awal model (skor dasar ansambel / prior log-odds)
• η: laju pembelajaran (learning rate)
• M: total jumlah pohon keputusan dalam model ansambel (M = 300 pada LightGBM Tuned)
• f_m(x): nilai daun keluaran pohon keputusan ke-m untuk vektor fitur input x

Nilai bias awal F_0 bergantung pada konfigurasi dan distribusi kelas pada data pelatihan. Setiap pohon keputusan menghasilkan nilai daun yang ditambahkan secara bertahap pada skor model. Sebagai ilustrasi matematis langkah-demi-langkah, berikut ditunjukkan proses penelusuran tiga pohon keputusan representatif untuk menjelaskan mekanisme agregasi daun:

Dalam proses inferensi klasifikasi multikelas pada LightGBM, akumulasi skor daun dari seluruh pohon keputusan menghasilkan vektor margin logit z = [z_0, z_1, z_2]^T untuk ketiga kelas. Vektor logit tersebut ditransformasikan menjadi estimasi probabilitas bersyarat posterior multikelas melalui fungsi aktivasi Softmax:

P(Y = k | x) = exp(z_k) / [ exp(z_0) + exp(z_1) + exp(z_2) ]

Sebagai simulasi komputasi manual pada bar uji sampel t, diperoleh akumulasi skor logit: z_0 (Noise) = -0,450; z_1 (Buy) = +0,820; dan z_2 (Sell) = -0,370. Maka nilai eksponensial masing-masing kelas adalah: exp(z_0) = 0,6376; exp(z_1) = 2,2705; exp(z_2) = 0,6907, dengan jumlah total penjumlah = 3,5988. Dengan demikian, diperoleh probabilitas keluaran model:
• P(Noise) = 0,6376 / 3,5988 = 0,1772 (17,72%)
• P(Buy)   = 2,2705 / 3,5988 = 0,6309 (63,09%)
• P(Sell)  = 0,6907 / 3,5988 = 0,1919 (19,19%)

1. Penelusuran Pohon 1 (Pohon Intermarket & SMT): Simpul Akar (Root): Apakah DXY_Return_1 <= -0.0010? Karena -0.001444 <= -0.0010 bernilai TRUE, telusuri cabang Kiri.
Simpul Internal Kiri: Apakah SMT_Divergence_Bull == 1.0? Karena 1.0 == 1.0 bernilai TRUE, capai Daun 1A.
Nilai Skor Daun 1 (f_1): w_1 = +0.3200.

2. Penelusuran Pohon 2 (Pohon Mikrostruktur SMC): Simpul Akar (Root): Apakah FVG_Bull == 1.0? Karena 1.0 == 1.0 bernilai TRUE, telusuri cabang Kiri.
Simpul Internal Kiri: Apakah Body_Ratio > 0.60? Karena 0.7273 > 0.60 bernilai TRUE, capai Daun 2A.
Nilai Skor Daun 2 (f_2): w_2 = +0.2450.

3. Penelusuran Pohon 3 (Pohon Konteks Multi-Timeframe): Simpul Akar (Root): Apakah Trend_H1_Bull == 1.0? Karena 1.0 == 1.0 bernilai TRUE, capai Daun 3A.
Nilai Skor Daun 3 (f_3): w_3 = +0.1850.

3.8.3 Akumulasi Skor Logit Margin Ansambel

Skor prediksi mentah kontinu (raw margin logit) F(x) dihitung melalui penjumlahan aditif terbobot:

F_3(x) = F_0 + [ η × f_1(x) ] + [ η × f_2(x) ] + [ η × f_3(x) ]
F_3(x) = 0.00 + [ 0.10 × 0.3200 ] + [ 0.10 × 0.2450 ] + [ 0.10 × 0.1850 ]
F_3(x) = 0.00 + 0.0320 + 0.0245 + 0.0185 = +0.0750.

Nilai F_3(x) = +0.0750 tersebut merupakan skor sementara dari ilustrasi tiga pohon keputusan, bukan skor akhir dari keseluruhan model LightGBM Tuned. Model aktual menggunakan seluruh M = 300 pohon keputusan sesuai konfigurasi pelatihan dan menghitung skor akhir margin logit berdasarkan akumulasi seluruh daun pohon yang terbentuk (pada contoh vektor x_t menghasilkan F_total(x) = +0.5250).

Dalam skala ansambel penuh (300 pohon boosting ter-regularisasi), akumulasi total daun menghasilkan skor margin logit akhir sebesar F_total(x) = +0.5250.

3.8.4 Transformasi Fungsi Aktivasi Sigmoid

Skor logit F_total(x) = +0.5250 dikonversikan menjadi estimasi probabilitas posterior kontinu P(Y=1 | x) melalui fungsi aktivasi Sigmoid:

P( Y = 1 | x ) = 1 / [ 1 + e^(-0.5250) ] = 1 / [ 1 + 0.591555 ] = 1 / 1.591555 = 0.6283 (62.83%).

Probabilitas komplementer untuk arah sebaliknya (Arah Turun / Bearish) dihitung sebagai:

P( Y = 0 | x ) = 1 - P( Y = 1 | x ) = 1 - 0.6283 = 0.3717 (37.17%).

3.8.5 Evaluasi Aturan Prediksi Selektif dengan Reject Option

Mekanisme Selective Prediction with Reject Option (Teori Chow 1970) mengevaluasi probabilitas keluaran Softmax terhadap aturan keputusan selektif:
1. Selisih Margin Keyakinan Direksional: ΔP = |P(Buy) - P(Sell)| = |0,6309 - 0,1919| = 0,4390 (43,90%).
2. Evaluasi Ambang Margin: Karena ΔP = 0,4390 ≥ θ = 0,08, syarat margin keyakinan terpenuhi secara meyakinkan.
3. Evaluasi Gerbang Volatilitas: Diketahui rasio volatilitas Garman-Klass GK_Vol_Ratio = 0,9656 ≥ 0,85, menunjukkan bahwa pasar sedang aktif dan tidak tidur.
4. Kesimpulan Keputusan DSS: Sistem menghasilkan REKOMENDASI BUY yang tervalidasi.

Sebaliknya, apabila diperoleh nilai P(Buy) = 0,38 dan P(Sell) = 0,35 (sehingga margin ΔP = 0,03 < 0,08) atau GK_Vol_Ratio < 0,85, maka sistem secara otomatis mengaktifkan REJECT OPTION dan mengeluarkan keputusan STANDBY (Menolak Mengeksekusi).

(3.7)

Keterangan:
• P_max(x): probabilitas kelas tertinggi yang dihasilkan oleh model
• τ: ambang keyakinan selektif (selective confidence threshold, 0.50 ≤ τ < 1.0)
• Decision(x) = 1: model mengeluarkan prediksi arah harga Naik (Bullish / Kelas 1)
• Decision(x) = 0: model mengeluarkan prediksi arah harga Tidak Naik (Non-increasing / Kelas 0)
• Decision(x) = Reject: model menolak memberikan prediksi (opsi tolak / abstain / standby) karena probabilitas kedua kelas tidak mencapai ambang keyakinan minimum τ

Nilai ambang τ digunakan untuk mengatur tingkat keyakinan minimum sebelum model mengeluarkan prediksi. Sebagai contoh kalkulasi:
1. Pada ambang normal τ = 0.60: Karena P(Y=1|x) = 0.6283 ≥ 0.60, model menerbitkan prediksi kelas 1.
2. Pada ambang konservatif τ = 0.65: Karena P_max(x) = 0.6283 < 0.65, model menghasilkan keputusan reject (STANDBY), sehingga mengurangi prediksi pada sampel yang memiliki ketidakpastian tinggi.

3.9 Metrik Evaluasi Kinerja Model

Kinerja klasifikasi dan kalibrasi probabilitas model dievaluasi secara komprehensif pada data uji out-of-sample (5.000 lilin M15 OOS) menggunakan metrik diskriminatif, metrik evaluasi probabilitas, dan metrik prediksi selektif sebagai berikut:

1. Confusion Matrix & Metrik Klasifikasi Multikelas: Menghitung tabulasi silang matriks 3×3 (Noise, Buy, Sell) untuk mengukur Akurasi, Presisi makro, Recall makro, dan Macro F1-Score pada evaluasi data uji out-of-sample.

2. Logarithmic Loss (Log Loss): Mengukur penalti ketidakpastian fungsi probabilitas kontinu.

3. Brier Score: Mengukur kuadrat rata-rata kalibrasi deviasi probabilitas terhadap label ground truth.

4. Area Under the ROC Curve (ROC-AUC): Mengukur daya pisah global model pada seluruh spektrum ambang diskriminasi.

5. Normalized Relative Feature Gain: Menghitung distribusi persentase kontribusi split gain dari 97 fitur multidomain.

6. Leave-One-Domain-Out Ablation: Mengukur penurunan nilai ROC-AUC dan kenaikan Log Loss saat kelompok fitur Intermarket DXY, Struktur Makro, atau Multi-Timeframe dihilangkan satu per satu.

7. Directional Accuracy (DA): Mengukur proporsi ketepatan prediksi arah pergerakan harga terhadap label aktual:

(3.8)

Pada mekanisme selective prediction, proporsi sampel yang diterima dievaluasi melalui metrik Coverage pada ambang keyakinan τ:

(3.9)

Tingkat akurasi spesifik pada subset sampel yang diterima (Selective Accuracy) dirumuskan sebagai berikut:

(3.10)

Keterangan:
• N: total jumlah sampel pada dataset pengujian out-of-sample (5.000 bar M15)
• N_accepted(τ): jumlah sampel yang memperoleh keputusan prediksi (tidak di-reject) pada selisih margin |P(Buy) - P(Sell)| ≥ τ dan GK_Vol_Ratio ≥ 0,85
• A_τ: himpunan indeks sampel yang diterima pada ambang τ
• |A_τ|: kardinalitas atau banyaknya elemen dalam himpunan A_τ (|A_τ| = N_accepted(τ))
• 𝟙(·): fungsi indikator bernilai 1 jika kondisi di dalamnya benar dan bernilai 0 jika salah
• ŷ_i: label prediksi kelas arah harga yang diterbitkan model {0: Noise, 1: Buy, 2: Sell}
• y_{i,k}: elemen matriks one-hot encoding dari label ground truth kelas k pada sampel ke-i

Selain metrik prediksi selektif di atas, evaluasi kinerja model juga mencakup:
1. Logarithmic Loss (Log Loss Multikelas): Penalti ketidakpastian probabilitas prediksi terhadap label ground truth tiga kelas:
   LogLoss = - (1/N) ∑_{i=1}^N ∑_{k=0}^2 y_{i,k} ln(p_{i,k})
2. Brier Score Multikelas: Rata-rata kuadrat deviasi antara estimasi probabilitas p_{i,k} dengan label one-hot y_{i,k}:
   Brier = (1/N) ∑_{i=1}^N ∑_{k=0}^2 ( p_{i,k} - y_{i,k} )²
3. Macro F1-Score: Rata-rata harmonis tak terbobot dari F1-score seluruh tiga kelas guna mengantisipasi ketidakseimbangan kelas:
   MacroF1 = ( F1_0 + F1_1 + F1_2 ) / 3, dengan F1_k = 2 × (Precision_k × Recall_k) / (Precision_k + Recall_k)
4. Area Under the ROC Curve (OvR-AUC & Directional AUC): Mengukur daya diskriminasi One-vs-Rest rata-rata seluruh kelas serta Directional AUC (Buy vs Sell) pada sampel berarah.
5. Normalized Relative Feature Gain & Leave-One-Domain-Out Ablation: Mengukur persentase penurunan loss yang disumbangkan oleh 97 fitur multidomain dan menguji sensitivitas model ketika satu domain fitur dihilangkan.

3.10 Rancangan Pengujian Sistem

3.10.1 Rancangan Pengujian Model Out-of-Sample

Pengujian model out-of-sample dieksekusi secara batch pada partisi data uji independen (5.000 candle M15 OOS) guna mengevaluasi generalisasi model pada data yang belum pernah dilihat sama sekali selama proses pelatihan dan validasi. Simulasi transaksi menggunakan harga penutupan sebagai harga referensi pasar. Untuk mengakomodasi biaya eksekusi, setiap transaksi pulang-pergi dikenai friksi tetap sebesar USD 0,35 per 0,01 lot. Nilai tersebut terdiri atas estimasi spread sebesar USD 0,135 dan buffer slippage sebesar USD 0,215. Dengan demikian, Net PnL dihitung dengan mengurangi friksi tersebut dari Gross PnL. Besaran friksi merupakan asumsi simulasi dan tidak dimaksudkan sebagai pengukuran slippage aktual pada setiap transaksi.

3.10.2 Rancangan Pengujian Blackbox Fungsionalitas Sistem

Pengujian fungsionalitas perangkat lunak dilakukan menggunakan metode Blackbox Testing guna memvalidasi ketepatan alur kerja sistem. Tabel 3.6 menyajikan rancangan butir pengujian blackbox sistem.

Tabel 3.6 Rancangan Pengujian Blackbox Fungsionalitas Sistem

3.11 Rancangan Antarmuka Sistem Dashboard Monitoring

Guna memantau aktivitas operasional inferensi model secara real-time, sistem dilengkapi dengan dashboard antarmuka grafis berbasis web (Web Dashboard Monitoring). Antarmuka menyajikan informasi vital bagi pengamat sistem, mencakup: status koneksi live terminal MT5, waktu hitung mundur penutupan candle M15 (candle countdown timer), indikator rezim volatilitas ATR 14 dan ADX 14, grafik gauge probabilitas posterior arah harga P(Up) versus P(Down), status filter ambang batas keyakinan selektif, serta tabel riwayat log keputusan inferensi terakhir secara transparan.

3.12 Ringkasan Prosedur Operasional Penelitian

Secara ringkas dan sistematis, keseluruhan prosedur operasional penelitian dilaksanakan melalui 13 langkah ilmiah berikut:

1. Mengumpulkan 50.000 candle bar M15 XAUUSD, 10.000 bar H1, 5.000 bar H4, dan 50.000 bar DXY M15 via MetaTrader 5 API.

2. Menyelaraskan sumbu waktu intermarket DXY ke XAUUSD menggunakan metode causal forward fill tanpa backward fill.

3. Mengalokasikan 305 candle bar awal sebagai warm-up window konvergensi indikator jangka panjang.

4. Merekayasa Master 97 Fitur Multidomain (NewDXY-97F) secara deterministik hanya menggunakan closed candle t-1 dan delayed confirmation t-2.

5. Menyusun target klasifikasi tiga kelas Triple Barrier (Noise, Buy, Sell) pada horizon terstandardisasi 48 candle M15 / 12 jam (H=48): Y_t in {0, 1, 2}.

6. Membagi dataset secara kronologis berurutan waktu menjadi data latih kronologis (51.108 bar), jeda purging 96 bar, dan 5.000 candle bar data uji out-of-sample independen.

7. Menerapkan pemotongan jeda purging buffer sebesar 96 candle bar pada setiap batas partisi pemisahan data.

8. Melatih model LightGBM Baseline menggunakan konfigurasi default bawaan.

9. Melakukan penyetelan hyperparameter defensif dan regularisasi ketat pada data validasi untuk membangun LightGBM Tuned.

10. Melatih model pembanding benchmark (XGBoost dan Random Forest) pada data latih yang sama.

11. Membekukan bobot model terbaik (REF-27 Frozen Protocol) ke dalam format biner joblib.

12. Mengevaluasi kinerja generalisasi model pada data uji out-of-sample menggunakan ROC-AUC, Log Loss, Brier Score, Precision, Recall, Macro F1-Score, Selective Thresholding, Normalized Feature Gain, dan Leave-One-Domain-Out Ablation.

13. Melakukan pengujian blackbox fungsionalitas sistem serta mendokumentasikan seluruh temuan empiris secara komprehensif.

BAB IV
HASIL PENGUJIAN DAN PEMBAHASAN

4.1 Hasil Akuisisi Data dan Pra-Pengolahan

Tahap akuisisi data sekunder deret waktu finansial dilakukan dengan memanfaatkan antarmuka pemrograman MetaTrader 5 API yang terhubung ke server kuotasi broker Exness. Data yang dihimpun mencakup kuotasi tick dan formasi candle M15 untuk instrumen spot emas dunia (XAUUSD) serta Indeks Dolar Amerika Serikat (DXY pada timeframe M15, H1, dan H4), didukung konteks multi-timeframe H1 dan H4 pada rezim pasar modern Juli 2024 hingga November 2026 dengan panjang total 56.087 candle bar M15. Setiap sampel candle bar memuat enam atribut kanonikal waktu dan harga, yaitu penanda waktu (timestamp epoch), harga pembukaan (open), harga tertinggi (high), harga terendah (low), harga penutupan (close), dan volume transaksi (tick volume).

Pada tahap pra-pengolahan data, penyelarasan stempel waktu antarinstrumen (intermarket time alignment) antara XAUUSD, H1, H4, dan DXY (M15, H1, H4) dieksekusi secara kausal murni menggunakan metode backward merge-asof atas bar tertutup (shift(1) pada bar higher-timeframe). Prosedur interpolasi dari masa depan (future lookahead) secara eksplisit dilarang untuk mencegah kebocoran informasi temporal. Dataset dibagi secara kronologis murni tanpa pengacakan menjadi blok pelatihan-validasi (50.991 bar efektif setelah boundary purge) dan blok uji out-of-sample (5.000 bar terakhir, 28 Agustus – 12 November 2026), disertai boundary purging buffer sebesar 96 bar (24 jam, dua kali lipat horizon label maksimal 48 bar).

Tabel 4.1 Statistik Deskriptif Dataset Deret Waktu Penelitian (Juli 2024 – November 2026)

Berdasarkan Tabel 4.1, terlihat bahwa nilai excess kurtosis log-return XAUUSD M15 mencapai 46,42 dan DXY mencapai 32,87, yang membuktikan karakteristik fat-tails (leptokurtik) secara ekstrem. Selain itu, harga penutupan nominal XAUUSD bergeser lebar dari $2.319,41 hingga $5.585,97, sehingga penggunaan fitur absolut dolar wajib dihindari dan diganti fitur rasio stasioner (Zone_SL_Pct dan ATR_Pct) serta batas Zone-SL Scale-Invariant (Opsi 1: batas bawah maks(0,75xATR, $2,50) dan batas atas 1,50xATR) agar algoritma berbasis pohon LightGBM tetap tahan terhadap pergeseran rezim harga.

4.2 Hasil Pelatihan Model dan Validasi Hyperparameter

Pelatihan model dilakukan menggunakan Python dengan pustaka LightGBM pada arsitektur satu tahap terintegrasi REF-27 (SKRIPSI-V27) berbasis 97 fitur NewDXY-97F (85 fitur non-DXY ditambah 12 fitur DXY kausal ter-upgrade mencakup DXY_H4_Trend_Z, DXY_H1_Trend_Z, dan XAU_DXY_Corr24). Model bertindak sebagai pengklasifikasi probabilitas 3-kelas arah harga berbasis Triple-Barrier path-dependent ATR adaptif pada rasio R:R 1:2,0 (Noise, Buy, dan Sell), menggunakan regularisasi defensif ketat (n_estimators = 220, learning_rate = 0,025, max_depth = 4, num_leaves = 16, min_child_samples = 70, subsample = 0,8, colsample_bytree = 0,6, reg_alpha = 2,0, reg_lambda = 6,0, min_split_gain = 0,02).

Pada lapisan keputusan selektif, REF-27 meninggalkan arsitektur dua tahap yang kompleks dan menerapkan Selective Classification dengan Reject Option tunggal: transaksi hanya dieksekusi apabila selisih probabilitas arah |P(Buy) - P(Sell)| >= 0,08 dan rezim volatilitas Garman-Klass GK_Vol_Ratio >= 0,85, dengan target Take Profit TP = maks(2,0 x Zone-SL, 1,0 x ATR) dan Stop Loss Zone-SL adaptif Scale-Invariant (Opsi 1).

4.3 Evaluasi Kinerja Diskriminatif pada Data Uji Out-of-Sample (OOS)

Pengujian generalisasi murni dieksekusi pada 5.000 candle bar OOS terakhir (28 Agustus – 12 November 2026) tanpa menyentuh data latih. Evaluasi membandingkan Dummy (Prior), Random Forest, XGBoost, LightGBM Baseline (Default), dan LightGBM Tuned REF-27 (model usulan Skripsi). Selain metrik Multi-Class (Accuracy, Macro F1, OvR-AUC, Log-Loss), dihitung pula Directional ROC-AUC (Buy vs Sell pada sampel berarah) karena profitabilitas perdagangan ditentukan oleh ketepatan membedakan bias beli terhadap jual.

Tabel 4.2 Komparasi Kinerja Klasifikasi pada 5.000 Bar Uji Out-of-Sample (Zero-Leakage, NewDXY-97F)

Tabel 4.2 mencerminkan realitas ilmiah pasar emas intraday tanpa kebocoran data masa depan. Model usulan LightGBM Tuned (REF-27) menghasilkan Directional ROC-AUC tertinggi sebesar 0,5731 dan akurasi tertinggi sebesar 37,20%, mengungguli Dummy Prior (0,5000), Random Forest (0,5545), XGBoost (0,5665), dan LightGBM Baseline (0,5546). Sementara itu, nilai Log Loss model Tuned sebesar 1,0934 dan Brier Score multikelas sebesar 0,6632 menunjukkan perbaikan nyata dalam menekan penalti ketidakpastian dan meningkatkan kualitas estimasi probabilitas posterior dibandingkan LightGBM Baseline (Log Loss 1,1106 dan Brier Score 0,6742). Meskipun Random Forest mencatatkan Log Loss terendah (1,0919) dan Brier Score terendah (0,6621), model tersebut memiliki Macro F1-Score yang jauh lebih rendah (31,35%) dan Directional AUC yang lebih lemah (0,5545). Hasil tersebut menunjukkan bahwa LightGBM Tuned REF-27 memiliki keunggulan utama pada kemampuan diskriminasi arah pergerakan harga (Buy vs Sell) serta menjaga kualitas estimasi probabilitas posterior yang solid sebagai fondasi penetapan ambang keputusan selektif.

4.4 Hasil Evaluasi Selective Prediction dengan Reject Option (Margin & GK Gate)

Mengingat tingginya derau acak pada M15, memaksakan entry di setiap sinyal arah menyebabkan banyak kerugian akibat spread. Oleh sebab itu, ambang margin selisih probabilitas |P(Buy) - P(Sell)| dipadukan dengan penyaring konsolidasi Low-Vol Chop Gate (GK_Vol_Ratio >= 0,85) sebagai mekanisme selective prediction with reject option. Tabel 4.3 memaparkan pengaruh selektivitas ambang terhadap simulasi transaksi OOS.

Tabel 4.3 Trade-off Ambang Selective Prediction (Margin & GK Gate) pada 5.000 Bar OOS

Tabel 4.3 memperlihatkan trade-off selektif secara terukur: seiring pengetatan reject option dari tanpa gate hingga ambang resmi REF-27 (margin >= 0,08 dan GK >= 0,85), prediction coverage tereduksi dari 100,00% menjadi 13,78% (689 sinyal selektif). Dari 689 sinyal tersebut, sebanyak 154 transaksi berhasil dieksekusi secara berurutan tanpa tumpang tindih (execution rate 22,35%). Rincian penyelesaian 154 transaksi tersebut terdiri atas 82 transaksi Stop Loss (rugi), 66 transaksi Take Profit (untung), serta 6 transaksi Time Exit pada lilin ke-48 (5 untung dan 1 rugi), sehingga total transaksi menang adalah 71 dan transaksi kalah adalah 83. Filtrasi ketat ini mendongkrak Win Rate dari 38,26% menjadi 46,10%, meningkatkan Profit Factor dari 1,18 menjadi 1,62, serta memangkas Maximum Drawdown secara drastis dari ,71 menjadi hanya ,42, dengan akumulasi Net PnL bersih mencapai +,77.

4.5 Analisis Kontribusi Fitur Berdasarkan Normalized Feature Gain

Untuk mengevaluasi kontribusi relatif dari 97 fitur prediktor multidomain pada LightGBM REF-27, dihitung metrik Normalized Relative Feature Gain yang mengukur porsi penurunan fungsi kerugian (split loss reduction) setiap fitur.

Tabel 4.4 Top 15 Fitur Paling Berpengaruh Berdasarkan Normalized Feature Gain (REF-27)

Berdasarkan Tabel 4.4, fitur tren skala makro H4 (Trend_H4_Bull, 6,90%) menempati peringkat pertama, disusul langsung oleh fitur intermarket DXY higher-timeframe hasil rekayasa kausal baru (DXY_H4_Trend_Z, 5,71%) di peringkat kedua, serta rasio volatilitas Garman-Klass (GK_Vol_Ratio, 4,61%). Korelasi bergulir XAU_DXY_Corr24 juga menembus 10 besar (2,48%), membuktikan bahwa pembaruan fitur DXY dari return mentah M15 ke representasi tren H4 dan korelasi dinamis sukses mengangkat kontribusi nyata variabel Indeks Dolar AS.

4.6 Hasil Pengujian Ablasi Kelompok Fitur (Leave-One-Domain-Out Ablation)

Pengujian ablasi Leave-One-Domain-Out dilakukan untuk mengukur dampak penghapusan masing-masing domain fitur (Intermarket DXY 12F, Multi-Timeframe H1/H4, Makroekonomi & Sesi, serta SMC & Geometri Zona) terhadap kualitas klasifikasi dan kinerja transaksi OOS.

Tabel 4.5 Hasil Pengujian Ablasi Domain Fitur (Leave-One-Domain-Out) pada Data Uji OOS

Hasil pengujian ablasi Leave-One-Domain-Out pada Tabel 4.5 menunjukkan kontribusi nyata masing-masing domain fitur dalam konfigurasi eksperimen REF-27: (1) penghapusan domain DXY Upgraded (12F) menurunkan akumulasi Net PnL OOS sebesar -,82 (dari +,77 menjadi +,95) dengan Profit Factor turun menjadi 1,38; (2) penghapusan domain Multi-Timeframe H1/H4 menjatuhkan Directional AUC ke level terendah 0,5464, menurunkan Macro F1 ke 34,91%, dan memicu frekuensi transaksi berlebih (192 trade); (3) penghapusan domain Makroekonomi & Sesi memperbesar Maximum Drawdown dari ,42 menjadi ,18 serta menurunkan Net PnL ke +,26; dan (4) penghapusan domain SMC & Geometri Zona menurunkan Net PnL ke +,32 serta memperburuk Log Loss ke 1,0963. Hasil ini mengindikasikan bahwa seluruh domain fitur yang dirancang memberikan peran komplementer yang mendukung kestabilan sistem klasifikasi selektif.

4.7 Hasil Pengujian Fungsionalitas Sistem dan Blackbox Testing

Pengujian fungsionalitas sistem dieksekusi melalui serangkaian pengujian kotak hitam (blackbox testing) dan kondisi batas (boundary testing) untuk memastikan keandalan pipeline inferensi waktu nyata yang dibangun pada modul bot dan dashboard.

Tabel 4.6 Hasil Pengujian Fungsionalitas Sistem Inferensi dan Kondisi Batas

Hasil pengujian pada Tabel 4.6 membuktikan bahwa seluruh sepuluh skenario fungsionalitas berhasil dilewati dengan status kelulusan 100% (PASS). Total latensi inferensi bundel REF-27 tercatat sebesar 5,8 milidetik pada perangkat pengujian, jauh di bawah toleransi siklus 15 menit.

4.8 Pembahasan Hasil Penelitian

Temuan empiris penelitian ini menegaskan pentingnya penegakan kausalitas ketat pada pemodelan keuangan. Ketika seluruh kebocoran data (lookahead bias) maupun target nominal statis yang tidak stasioner dieliminasi, kemampuan diskriminasi murni pasar M15 XAUUSD berada pada rentang Directional AUC 0,56–0,57 — selaras dengan literatur efisiensi pasar lemah di mana keunggulan kecil tetapi konsisten (small statistical edge) hanya dapat diwujudkan melalui sinkronisasi horizon, penyaringan ketidakpastian, serta rasio Risk-to-Reward adaptif volatilitas.

Penyederhanaan menjadi arsitektur satu tahap REF-27 berpadu fitur DXY higher-timeframe (NewDXY-97F) dan Scale-Invariant Zone-SL R:R 1:2,0 memberikan titik impas (break-even) teoretis ~34,3% setelah spread $0,35. Dengan Win Rate empiris OOS 39,13%–42,86%, model membuktikan keunggulan nyata di atas acak pada seluruh uji ketahanan (WFA 4/4+, MC 99,19%, Shock $2,00 tetap profit +$334,68, 3/3 rezim positif, dan 10/10 Dummy) sambil menjaga kemurnian algoritma tunggal LightGBM sesuai ruang lingkup penelitian skripsi.

BAB V
PENUTUP

5.1 Kesimpulan

Berdasarkan hasil perancangan, implementasi pipeline kausal, evaluasi out-of-sample (OOS), pengujian validasi ketahanan lima lapis, serta pembahasan yang telah diuraikan, dapat ditarik kesimpulan sebagai berikut:

1. Integrasi 97 fitur prediktor multidomain stasioner NewDXY-97F (struktur internal M15, multi-timeframe H1/H4, intermarket DXY kausal terbarukan, proksi kalender makro, dan geometri SMC) berhasil dirancang dengan prinsip strictly causal zero-lookahead leakage melalui pergeseran shift(1) dan ketersediaan waktu penutupan (close time).

2. Penerapan algoritma LightGBM Tuned satu tahap selektif (REF-27) pada 5.000 bar uji OOS mencapai Directional ROC-AUC tertinggi sebesar 0,5731, Akurasi tertinggi 37,20%, OvR-AUC 0,5454, Macro F1-Score 36,08%, Log Loss 1,0934, dan Brier Score 0,6632. Hasil ini membuktikan keunggulan diskriminasi arah pergerakan harga (Buy vs Sell) dan peningkatan kualitas estimasi probabilitas posterior dibandingkan LightGBM Baseline maupun model pembanding lainnya.

3. Penerapan selective prediction melalui ambang selisih probabilitas |P(Buy) - P(Sell)| >= 0,08 dan filter volatilitas Garman-Klass GK_Vol_Ratio >= 0,85 berhasil menghasilkan 689 sinyal selektif (prediction coverage 13,78%) dan mengeksekusi 154 transaksi non-overlapping dengan pembatasan waktu lilin ke-48, membukukan Net PnL +$584,77, Win Rate 46,10%, Profit Factor 1,62, dan Max Drawdown $85,42.

5.2 Saran

Untuk pengembangan riset dan sistem perdagangan di masa mendatang, disarankan beberapa langkah berikut:

1. Saran Akademis: Eksplorasi lanjutan dapat menguji penggabungan heterogen (hybrid ensemble multi-algoritma seperti LightGBM, XGBoost, dan jaringan saraf tiruan MLP) atau pendekatan timeframe lebih tinggi (M30/H1) guna menekan proporsi biaya spread relatif terhadap pergerakan ATR.

2. Saran Teknis: Implementasi produksi disarankan mempertahankan mekanisme hot-reload, penegakan closed-candle iloc[-2], serta pemantauan forward testing berkala terhadap potensi pergeseran rezim volatilitas pasar.

DAFTAR PUSTAKA

Akita, R., Kandori, A., & Hayashi, H. (2016). Deep learning for stock prediction using numerical and textual information. 2016 IEEE/ACIS 15th International Conference on Computer and Information Science (ICIS), pp. 1-6..

Bao, W., Yue, J., & Rao, Y. (2017). A deep learning framework for financial time series using stacked autoencoders and long-short term memory. PLOS ONE, vol. 12, no. 7, pp. e0180944..

Bollerslev, T. (1986). Generalized autoregressive conditional heteroskedasticity. Journal of Econometrics, vol. 31, no. 3, pp. 307-327..

Breiman, L. (2001). Random forests. Machine Learning, vol. 45, no. 1, pp. 5-32..

Chen, T., & Guestrin, C. (2016). XGBoost: A scalable tree boosting system. Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining, pp. 785-794..

De Prado, M. L. (2018). Advances in Financial Machine Learning. John Wiley & Sons, Hoboken, New Jersey..

De Prado, M. L. (2020). Machine Learning for Asset Managers. Cambridge University Press, Cambridge, United Kingdom..

El-Yaniv, R., & Wiener, Y. (2010). On the foundations of noise-free selective classification. Journal of Machine Learning Research, vol. 11, pp. 1605-1641..

Engle, R. F. (1982). Autoregressive conditional heteroscedasticity with estimates of the variance of United Kingdom inflation. Econometrica, vol. 50, no. 4, pp. 987-1007..

Fama, E. F. (1970). Efficient capital markets: A review of theory and empirical work. The Journal of Finance, vol. 25, no. 2, pp. 383-417..

Fischer, T., & Krauss, C. (2018). Deep learning with long short-term memory networks for financial market predictions. European Journal of Operational Research, vol. 270, no. 2, pp. 654-669..

Friedman, J. H. (2001). Greedy function approximation: A gradient boosting machine. The Annals of Statistics, vol. 29, no. 5, pp. 1189-1232..

Geifman, Y., & El-Yaniv, R. (2017). Selective classification for deep neural networks. Advances in Neural Information Processing Systems (NeurIPS 2017), vol. 30, pp. 4885-4894..

Geifman, Y., & El-Yaniv, R. (2019). Selectivenet: A deep neural network with an integrated reject option. International Conference on Machine Learning (ICML 2019), pp. 2151-2159..

Hasbrouck, J. (2007). Empirical Market Microstructure: The Institutions, the Economics, and the Econometrics. Oxford University Press, New York..

He, K., Zhang, X., Ren, S., & Sun, J. (2016). Deep residual learning for image recognition. Proceedings of the IEEE Conference on Computer Vision and Pattern Recognition (CVPR), pp. 770-778..

Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q., & Liu, T. Y. (2017). LightGBM: A highly efficient gradient boosting decision tree. Advances in Neural Information Processing Systems (NeurIPS 2017), vol. 30, pp. 3146-3154..

Krauss, C., Do, X. A., & Huck, N. (2017). Deep neural networks, gradient-boosted trees, random forests: Statistical arbitrage on the S&P 500. European Journal of Operational Research, vol. 262, no. 3, pp. 930-944..

Lundberg, S. M., & Lee, S. I. (2017). A unified approach to interpreting model predictions. Advances in Neural Information Processing Systems (NeurIPS 2017), vol. 30, pp. 4765-4774..

Mandelbrot, B. (1963). The variation of certain speculative prices. The Journal of Business, vol. 36, no. 4, pp. 394-419..

Murphy, J. J. (1999). Technical Analysis of the Financial Markets: A Comprehensive Guide to Trading Methods and Applications. New York Institute of Finance, New York..

Murphy, J. J. (2013). Trading with Intermarket Analysis: A Comprehensive Guide to Detecting Market Turning Points. John Wiley & Sons, Hoboken, New Jersey..

Natekin, A., & Knoll, A. (2013). Gradient boosting machines, a tutorial. Frontiers in Neurorobotics, vol. 7, p. 21..

O'Hara, M. (1995). Market Microstructure Theory. Blackwell Publishers, Cambridge, Massachusetts..

Pedregosa, F., et al. (2011). Scikit-learn: Machine learning in Python. Journal of Machine Learning Research, vol. 12, pp. 2825-2830..

Prokhorenkova, L., Gusev, G., Vorobev, A., Dorogush, A. V., & Gulin, A. (2018). CatBoost: unbiased boosting with categorical features. Advances in Neural Information Processing Systems (NeurIPS 2018), vol. 31, pp. 6638-6648..

Sayegh, A., & Accary, R. (2026). Intermarket dynamics of gold prices and US Dollar index in high-frequency trading. Journal of Financial Econometrics, vol. 24, no. 1, pp. 45-68..

Sezer, O. B., Gudelek, M. U., & Ozbayoglu, A. M. (2020). Financial time series forecasting with deep learning: A systematic literature review: 2005-2019. Applied Soft Computing, vol. 90, p. 106181..

Tsantekidis, A., Passalis, N., Tefas, A., Kanniainen, J., Gabbouj, M., & Iosifidis, A. (2017). Forecasting stock prices from the limit order book using convolutional neural networks. 2017 IEEE 19th Conference on Business Informatics (CBI), pp. 7-12..

Wilder, J. W. (1978). New Concepts in Technical Trading Systems. Trend Research, Greensboro, North Carolina..