# BAB II - TINJAUAN PUSTAKA


## 2.1 Penelitian Terdahulu (State of the Art)

Kajian penelitian terdahulu (state-of-the-art) memiliki peranan yang sangat fundamental dalam memetakan posisi kebaruan (novelty), menelusuri evolusi metodologi pemodelan deret waktu finansial (Financial Time Series Forecasting), serta mengidentifikasi kesenjangan penelitian (research gaps) yang belum terselesaikan secara tuntas oleh literatur ilmiah sebelumnya. Domain perdagangan emas spot dunia (XAUUSD) telah menarik atensi luas dari kalangan peneliti kecerdasan buatan, ekonometrika finansial, dan komputasi kuantitatif. Namun demikian, telaah kritis terhadap berbagai publikasi ilmiah terindeks bereputasi internasional menunjukkan bahwa pendekatan peramalan harga pasar konvensional kerap mengalami kendala struktural yang membatasi penerapan praktisnya pada lingkungan perdagangan frekuensi tinggi (intraday).


Untuk menyajikan pemetaan komprehensif, Tabel 2.1 menyajikan matriks perbandingan kritis antara 13 penelitian terdahulu terkemuka dalam domain peramalan finansial dan machine learning dengan penelitian yang dilakukan pada tugas akhir ini. Matriks komparasi ini menelaah secara objektif aspek objek instrumen, algoritma machine learning yang diterapkan, dimensi variabel fitur, metrik performa yang dilaporkan, serta kelemahan metodologis yang ditinggalkan untuk diselesaikan oleh penelitian ini.


Tabel 2.1 Matriks Komparasi Penelitian Terdahulu (State-of-the-Art)


Berdasarkan pemetaan komparasi pada Tabel 2.1, teridentifikasi empat kesenjangan penelitian (research gaps) utama:


- 1. Kesenjangan Formulasi Masalah (Regresi vs Klasifikasi): Penelitian terdahulu yang memaksakan regresi nominal terperangkap dalam persistensi lag semu (R^2 > 0.98), di mana model hanya membuntuti harga candle sebelumnya dan gagal mendeteksi titik belok tren. Penelitian ini secara ilmiah memformulasikan tugas ke dalam klasifikasi biner probabilitas diskrit.

- 2. Kesenjangan Integritas Temporal (Lookahead Bias): Banyak sistem yang mengklaim akurasi tinggi ternyata mengalami kebocoran data masa depan akibat deteksi Order Block secara retroaktif. Penelitian ini menerapkan delayed confirmation kausal t-2 murni.

- 3. Kesenjangan Konteks Intermarket dan Kalender Makro: Sebagian besar penelitian mengisolasi data XAUUSD tanpa memperhitungkan transmisi DXY dan kalender berita makro (NFP, CPI, FOMC). Penelitian ini mengintegrasikan 14 fitur DXY dan 3 proksi kalender makro secara tersinkronisasi.

- 4. Kesenjangan Pengujian Pasar Riil dan Arsitektur Sistem: Mayoritas literatur berhenti pada backtesting in-sample statis. Penelitian ini menguji sistem secara live forward testing melalui MetaTrader 5 API dengan arsitektur terstruktur Tiga Layer Sistem (ML Core, Confidence Gate, dan Risk Policy).


## 2.2 Landasan Teori


### 2.2.1 Pasar Komoditas Emas (XAUUSD) dan Karakteristik Deret Waktu Finansial

Perdagangan komoditas emas spot terhadap Dolar Amerika Serikat (XAUUSD) dalam bentuk kontrak Contract for Difference (CFD) merupakan instrumen derivatif finansial dengan perputaran likuiditas harian mencapai ratusan miliar dolar AS. Karakteristik pergerakan harga emas pada skala waktu intraday memiliki sifat ketakstasioneran (non-stationarity) dengan akar unit I(1). Oleh karena itu, data harga mentah harus ditransformasikan ke dalam imbal hasil logaritmis (log return) atau rasio geometris stasioner:


Rt = ln( Pt / Pt-1 )	(2.1)


dengan keterangan:
  • R_t : laju pengembalian logaritmis (log return) pada periode t
  • P_t : harga penutupan emas pada periode saat ini
  • P_(t-1) : harga penutupan emas pada satu periode sebelumnya



### 2.2.2 Transmisi Intermarket Indeks Dolar AS (DXY) dan Siklus Makroekonomi

Emas dinilai secara global dalam mata uang Dolar AS (USD). Hubungan ini melahirkan hukum korelasi keterbalikan (reverse correlation) di mana penguatan Indeks Dolar AS (DXY) cenderung menekan harga emas, dan pelemahan DXY memicu apresiasi harga emas (Sayegh & Accary, 2026). Selain itu, pergerakan intraday dipengaruhi oleh siklus rilis berita makroekonomi berdampak tinggi seperti Non-Farm Payrolls (NFP), Consumer Price Index (CPI), dan rapat Federal Open Market Committee (FOMC).



### 2.2.3 Mikrostruktur Pasar Smart Money Concepts (SMC) dan Kausalitas Price Action

Smart Money Concepts (SMC) adalah metodologi analisis aksi harga (price action) yang melacak jejak akumulasi dan distribusi modal institusi besar. Konsep ini mengidentifikasi struktur geometri pasar objektif: Order Block (OB) sebagai jejak order institusi, Fair Value Gap (FVG) sebagai ketidakseimbangan likuiditas, Break of Structure (BOS) sebagai penembusan tren kelanjutan, Change of Character (CHoCH) sebagai sinyal pembalikan tren, dan Liquidity Sweep sebagai pembersihan stop-loss trader ritel.



### 2.2.4 Kebocoran Data Masa Depan (Lookahead Bias) dalam Rekayasa Fitur Finansial

Lookahead bias adalah kebocoran informasi masa depan ke dalam data masa lalu yang merusak integritas ilmiah pemodelan deret waktu (López de Prado, 2018). Dalam penelitian ini, seluruh fitur dirancang secara kausal: Order Block menggunakan delayed confirmation t-2 (hanya aktif setelah dua lilin tertutup sempurna), indikator multi-timeframe H1/H4 dihitung berbasis shift-1, dan data DXY diselaraskan menggunakan forward fill tanpa backward fill.



### 2.2.5 Formulasi Masalah: Klasifikasi Biner Probabilitas Diskrit versus Regresi Nominal

Regresi nominal yang memprediksi nilai dolar masa depan rentan terhadap persistensi lag di mana model hanya menebak P_(t+1) mendekati P_t. Sebaliknya, tindakan di pasar finansial bersifat diskrit (BUY, SELL, STANDBY). Oleh karena itu, tugas peramalan diformulasikan ke dalam klasifikasi biner arah pergerakan harga pada horizon terstandardisasi 75 menit (lima candle M15 / T+5):


Yt = 1  jika  Closet+5 > Closet ;   0  jika  Closet+5 <= Closet	(2.2)


dengan keterangan:
  • Y_t : target label klasifikasi biner arah harga pada candle t
  • Close_t : harga penutupan emas pada candle saat ini
  • Close_(t+5) : harga penutupan emas lima candle (75 menit) ke depan
  • Nilai 1 : arah pergerakan naik (Bullish)
  • Nilai 0 : arah pergerakan turun atau stagnan (Bearish)



### 2.2.6 Algoritma Machine Learning Berbasis Pohon Keputusan (Tree-Based Models)

Algoritma berbasis pohon keputusan dan boosting merupakan standar emas untuk data tabular finansial karena ketahanannya terhadap pencilan (outliers) dan kemampuannya menangkap interaksi non-linear antar fitur.



#### 2.2.6.1 Light Gradient Boosting Machine (LightGBM)

LightGBM (Ke et al., 2017) menerapkan Gradient-based One-Side Sampling (GOSS) untuk mempertahankan sampel bergradien besar, Exclusive Feature Bundling (EFB) untuk memadatkan fitur jarang (sparse), dan Leaf-wise Tree Growth untuk meminimalkan fungsi kerugian secara lebih cepat dan presisi dibandingkan pohon level-wise konvensional.



#### 2.2.6.2 Extreme Gradient Boosting (XGBoost) dan Random Forest (RF)

XGBoost (Chen & Guestrin, 2016) menerapkan pendekatan boosting dengan regularisasi Taylor order kedua dan skema level-wise. Random Forest (Breiman, 2001) menerapkan paradigma Bootstrap Aggregating (Bagging) dengan membangun ratusan pohon keputusan paralel berbasis subset data dan fitur acak.



### 2.2.7 Ambang Batas Keyakinan Selektif (Selective Confidence Thresholding / Reject Option)

Dalam kondisi pasar finansial yang sarat derau, probabilitas estimasi model kerap berada pada rentang abu-abu (40% - 60%). Memaksakan transaksi pada kondisi ini memicu kerugian spread. Penelitian ini menerapkan klasifikasi selektif (Reject Option):


Signalt = BUY jika P(Y=1) >= tau ;  SELL jika P(Y=0) >= tau ;  STANDBY lainnya	(2.3)


dengan keterangan:
  • Signal_t : keputusan operasional pada candle t
  • P(Y=1) : estimasi probabilitas kenaikan harga dari model LightGBM
  • P(Y=0) : estimasi probabilitas penurunan harga (1 - P(Y=1))
  • tau : ambang batas keyakinan selektif (tau = 0.60 untuk normal, tau = 0.65 untuk sniper)
  • STANDBY : opsi penolakan transaksi saat pasar ambigu (Reject Option)



### 2.2.8 Metrik Evaluasi Kinerja Klasifikasi Statistik dan Kinerja Finansial

Evaluasi dilakukan secara terpisah pada dua domain metrik independen:


- 1. Metrik Klasifikasi Statistik: Mencakup ROC-AUC, Log Loss, Brier Score, Precision, Recall, dan F1-Score.

LogLoss = - (1/N) * sum( yi * ln(pi) + (1 - yi) * ln(1 - pi) )	(2.4)


dengan keterangan:
  • N : jumlah total sampel pengujian
  • y_i : label aktual (0 atau 1) pada sampel ke-i
  • p_i : estimasi probabilitas model untuk kelas 1 pada sampel ke-i


Brier_Score = (1/N) * sum( (pi - yi)^2 )	(2.5)


dengan keterangan:
  • Brier_Score : ukuran kalibrasi probabilitas kuadratis (semakin mendekati 0 semakin presisi)


- 2. Metrik Kinerja Finansial Pasar Riil: Mencakup Directional Accuracy (persentase ketepatan arah pada horizon 75 menit), Win Rate (persentase transaksi untung), Profit Factor (rasio laba kotor terhadap rugi kotor), dan Maximum Drawdown (penurunan nilai ekuitas puncak ke lembah terdalam).

Profit_Factor = (Total Gross Profit) / (Total Gross Loss)	(2.6)


dengan keterangan:
  • Total Gross Profit : akumulasi dolar dari seluruh transaksi menang
  • Total Gross Loss : akumulasi dolar dari seluruh transaksi kalah (nilai absolut)


MDD = max [ (Peak - Equityt) / Peak ] * 100%	(2.7)


dengan keterangan:
  • MDD : Maximum Drawdown (penurunan nilai portofolio terdalam)
  • Peak : titik ekuitas saldo tertinggi historis
  • Equity_t : titik ekuitas terendah pasca-puncak pada periode t



### 2.2.9 Antarmuka Pemrograman Aplikasi MetaTrader 5 (MT5 Python API)

MetaTrader 5 Python API memungkinkan integrasi langsung antara model inferensi machine learning dan terminal perdagangan live broker. Sistem dapat menarik data candle M15 terbaru setiap 15 menit, mengekstrak 65 fitur kanonikal, menjalankan inferensi LightGBM, dan mengirimkan tiket pesanan pasar otomatis lengkap dengan batas Stop Loss dan Take Profit.


# BAB III - METODOLOGI PENELITIAN


## 3.1 Kerangka Kerja Penelitian (CRISP-DM)

Penelitian ini mengadopsi metodologi standar Cross-Industry Standard Process for Data Mining (CRISP-DM) yang disesuaikan secara khusus untuk komputasi deret waktu finansial kausal. Kerangka kerja terdiri atas 6 fase terstruktur:


- 1. Fase Pemahaman Domain (Business Understanding): Merumuskan masalah peramalan arah harga XAUUSD M15, menetapkan horizon diskrit 75 menit (T+5), dan memisahkan arsitektur Tiga Layer Sistem.

- 2. Fase Pengumpulan Data (Data Understanding): Menghimpun data sekunder 50.000 candle M15 XAUUSD, 10.000 bar H1, 5.000 bar H4, dan 50.000 bar DXY via API MetaTrader 5 broker teregulasi.

- 3. Fase Pra-pengolahan Data & Rekayasa Fitur (Data Preparation): Sinkronisasi waktu forward fill (ffill), rekayasa 65 fitur kanonikal anti-leakage, pembentukan target biner T+5, dan split kronologis 80:20.

- 4. Fase Pemodelan (Modeling): Melatih LightGBM teroptimasi defensif dengan pembobotan kelas seimbang, serta melatih model pembanding XGBoost dan Random Forest.

- 5. Fase Evaluasi (Evaluation): Evaluasi statistik out-of-sample (ROC-AUC, Log Loss, Brier Score, F1-Score) dan evaluasi kurva ambang keyakinan selektif.

- 6. Fase Penerapan Pasar Riil (Deployment & Forward Testing): Menghubungkan model beku (v5.2 Frozen Protocol) ke bot MetaTrader 5 API pada akun terstandardisasi $500.00 USD dan mencatat log transaksi riil.


## 3.2 Pengumpulan Data (Data Collection)


### 3.2.1 Instrumen dan Sumber Data Deret Waktu Finansial

Data sekunder dihimpun secara otomatis dari terminal MetaTrader 5 broker Exness menggunakan antarmuka Python MT5 API:


- 1. XAUUSD Timeframe M15: Sebanyak 50.000 candle bar (mencakup 2 tahun perdagangan aktif 2024-2026).

- 2. XAUUSD Timeframe H1 & H4: Sebanyak 10.000 candle bar H1 dan 5.000 candle bar H4 untuk ekstraksi jangkar tren jangka panjang.

- 3. Indeks Dolar AS (DXY M15): Sebanyak 50.000 candle bar M15 tersinkronisasi pada zona waktu broker yang sama.


### 3.2.2 Proksi Kalender Siklus Makroekonomi (Calendar-Based Macro-Event Proxy)

Variabel peristiwa berita makroekonomi diformulasikan sebagai proksi siklus kalender berbasis tanggal dan hari kerja tanpa angka aktual:


- 1. Is_NFP_Week: Bernilai 1 jika tanggal berada di rentang 1-7 dan hari kerja Senin-Jumat pada pekan pertama setiap bulan.

- 2. Is_CPI_Day: Bernilai 1 jika tanggal berada di rentang 10-15 pada hari kerja aktif setiap bulan.

- 3. Is_FOMC_Week: Bernilai 1 jika tanggal berada pada pekan ketiga setiap bulan berjalan.


## 3.3 Pra-pengolahan Data dan Penyelarasan Waktu

Data XAUUSD M15 ditetapkan sebagai indeks waktu acuan. Penyelarasan data DXY dilakukan dengan forward fill (ffill) kausal tanpa backward fill (bfill). Dataset bersih dibagi secara kronologis (time-series split) tanpa pengacakan masa depan:


- 1. Data Latih (Training Set 80%): Mencakup ~40.000 candle bar awal untuk pelatihan dan optimasi pohon keputusan.

- 2. Data Uji Out-of-Sample (Test Set 20%): Mencakup ~10.000 candle bar akhir untuk validasi murni performa generalisasi model.


## 3.4 Rekayasa Fitur Multidomain (Master 65 Fitur Kanonikal v5.2)

Penelitian ini merancang 65 fitur prediktif multidomain kausal yang terbagi ke dalam 9 kelompok informasi. Tabel 3.1 menyajikan daftar lengkap 65 fitur kanonikal beserta formula dan mekanisme proteksi kausalitasnya.


Tabel 3.1 Master 65 Fitur Kanonikal Multidomain (v5.2 Frozen Protocol)



### 3.4.1 Formulasi Matematis Fitur Geometri Candlestick M15

Fitur geometri candlestick mengkuantifikasi kepadatan tubuh dan proporsi sumbu penolakan harga:


Body_Ratiot = |Closet - Opent| / ( Hight - Lowt + eps )	(3.2)


dengan keterangan:
  • Body_Ratio_t : rasio kepadatan tubuh lilin pada bar t (rentang 0.0 s.d. 1.0)
  • Close_t, Open_t : harga penutupan dan pembukaan lilin bar t
  • High_t, Low_t : harga tertinggi dan terendah lilin bar t
  • eps : konstanta kestabilan numerik (1e-6) untuk menghindari pembagian nol


Lower_Wick_Ratiot = [ min(Opent, Closet) - Lowt] / ( Hight - Lowt + eps )	(3.3)


dengan keterangan:
  • Lower_Wick_Ratio_t : rasio panjang sumbu bawah lilin (dorongan beli / demand rejection)


Upper_Wick_Ratiot = [ Hight - max(Opent, Closet) ] / ( Hight - Lowt + eps )	(3.4)


dengan keterangan:
  • Upper_Wick_Ratio_t : rasio panjang sumbu atas lilin (tekanan jual / supply rejection)



### 3.4.2 Formulasi Matematis Mikrostruktur Smart Money Concepts (SMC) Kausal

Fair Value Gap (FVG) dihitung membandingkan celah harga antara bar t dan bar t-2:


FVG_Bullt = 1  jika  Lowt > Hight-2 ;   0  lainnya	(3.5)


dengan keterangan:
  • FVG_Bull_t : indikator biner celah ketidakseimbangan likuiditas pembelian (Bullish Imbalance)


Order Block kausal menerapkan protokol delayed confirmation dua lilin (t-2) sebelum ekspansi:


OB_Bullt = 1  jika  (Closet-2 < Opent-2)  dan  (Closet > Opent)  dan  (|Closet - Opent| >= 1.5 * Mean_Body20) ;   0  lainnya	(3.6)


dengan keterangan:
  • OB_Bull_t : indikator biner zona penumpukan order beli institusional
  • Mean_Body_20 : rata-rata ukuran tubuh lilin selama 20 periode terakhir



## 3.5 Formulasi Target Prediksi (Labeling Formulation)

Target prediksi didefinisikan secara baku sebagai klasifikasi biner arah penutupan harga pada horizon waktu terstandardisasi 75 menit (lima candle bar M15 / T+5):


Yt = 1  jika  Closet+5 > Closet ;   0  jika  Closet+5 <= Closet	(3.7)


dengan keterangan:
  • Y_t : target label klasifikasi biner arah harga pada candle t
  • Close_t : harga penutupan lilin pada waktu t
  • Close_(t+5) : harga penutupan lilin 5 periode (75 menit) ke depan
  • Nilai 1 : apresiasi harga (arah naik / Bullish)
  • Nilai 0 : depresiasi atau stagnansi harga (arah turun / Bearish)



## 3.6 Pemodelan dan Pelatihan Machine Learning (Modeling & Tuning)


### 3.6.1 Arsitektur Model Utama LightGBM dan Regularisasi Defensif

Pelatihan LightGBM menerapkan konfigurasi defensif anti-overfitting guna mengendalikan kompleksitas pohon pada data sarat derau:


- 1. n_estimators = 800: Jumlah pohon boosting maksimal untuk konvergensi loss.

- 2. learning_rate = 0.015: Laju pembelajaran konservatif.

- 3. max_depth = 5 & num_leaves = 24: Pembatasan kedalaman dan jumlah daun secara ketat.

- 4. min_child_samples = 50: Batas minimum sampel per daun untuk meredam derau lokal.

- 5. subsample = 0.8 & colsample_bytree = 0.8: Bagging baris dan kolom 80% per iterasi.

- 6. reg_alpha = 0.1 & reg_lambda = 1.0: Penalti regularisasi L1 dan L2.

- 7. class_weight = 'balanced': Penyeimbangan bobot kelas otomatis.


### 3.6.2 Model Pembanding (Benchmark Models)

Model pembanding dilatih pada dataset yang identik dengan protokol evaluasi yang setara:


- 1. XGBoost Classifier: Dikonfigurasi dengan n_estimators=600, max_depth=5, learning_rate=0.02, subsample=0.8, colsample_bytree=0.8, reg_alpha=0.1, reg_lambda=1.0.

- 2. Random Forest Classifier: Dikonfigurasi dengan n_estimators=500, max_depth=8, min_samples_split=50, min_samples_leaf=25, max_features='sqrt', bootstrap=True.


### 3.6.3 Protokol Pembekuan Model (v5.2 Model Protocol Freeze)

Model terbaik diekspor ke dalam berkas joblib 'model_lightgbm_xauusd_m15_v52.pkl' dan dibekukan secara resmi: tidak ada penambahan fitur baru, tidak ada retraining adaptif dinamis, dan tidak ada perubahan bobot selama forward testing. Hal ini menjamin integritas pembuktian ilmiah yang konsisten dan dapat direplikasi.



## 3.7 Perancangan Arsitektur Tiga Layer Sistem

Guna memisahkan kecerdasan buatan dari manajemen risiko eksekusi finansial, sistem dirancang ke dalam arsitektur Tiga Layer Sistem:


- 1. Layer A (Machine Learning Core): Mengekstrak 65 fitur kanonikal dan menghasilkan estimasi probabilitas P(Up) dan P(Down) pada horizon 75 menit.

- 2. Layer B (Selective Confidence & Safety Gate): Menyaring sinyal berkualitas tinggi: ambang keyakinan selektif P >= 60% (Normal) dan P >= 65% (Sniper), filter spread broker <= 3.5 pip, serta pembekuan eksekusi 30 menit sebelum dan sesudah berita makro berdampak tinggi (News Guard).

Signalt = BUY jika P(Up) >= 0.60 ;  SELL jika P(Down) >= 0.60 ;  STANDBY lainnya	(3.8)


dengan keterangan:
  • Signal_t : instruksi sinyal Layer B yang diteruskan ke Layer C
  • P(Up) : probabilitas prediksi kelas 1 (arah naik)
  • P(Down) : probabilitas prediksi kelas 0 (arah turun)
  • Ambang 0.60 : batas seleksi normal (0.65 untuk penembak sniper)


- 3. Layer C (Capital Preservation & Dynamic Execution): Mengeksekusi order mikro (0.01 lot) via MetaTrader 5 API dengan perlindungan Stop Loss tetap 65 pip (-$6.50 USD), Take Profit adaptif 85-110 pip (+$8.50 s/d +$11.00 USD), penguncian impas otomatis (Auto Break-Even +$0.20 saat running +$2.50), dan Multi-Tier Trailing Lock.


## 3.8 Lingkungan Pengembangan Perangkat Lunak dan Komputasi

- 1. Perangkat Keras: Prosesor AMD Ryzen 7 / Intel Core i7 64-bit, RAM 16 GB, SSD NVMe 512 GB.

- 2. Sistem Operasi: Microsoft Windows 11 Pro 64-bit.

- 3. Perangkat Lunak & Pustaka: Python 3.11/3.13, lightgbm, xgboost, scikit-learn, MetaTrader5 API, pandas, numpy, joblib.

- 4. Terminal Perdagangan: MetaTrader 5 Exness Terminal terhubung ke server live broker.


## 3.9 Metode Pengujian dan Metrik Evaluasi


### 3.9.1 Pengujian Statistik Out-of-Sample

Kinerja diskriminatif model diuji pada data uji out-of-sample (~10.000 candle bar M15) menggunakan ROC-AUC, Log Loss, Brier Score, Precision, Recall, dan F1-Score pada ambang batas 50%, 60%, dan 65%.



### 3.9.2 Pengujian Pasar Riil Berjalan (Live Forward Testing)

Pengujian operasional live forward testing dieksekusi secara otomatis melalui MetaTrader 5 API pada akun terstandardisasi modal $500.00 USD. Seluruh aktivitas transaksi direkam ke dalam berkas log 'evaluasi_skenario_trade.csv'. Hingga saat ini, sistem telah mencatat 41 transaksi riil berjalan dengan tingkat ketahanan modal yang stabil (75.6% win/BEP non-loss rate dan total keuntungan bersih +$32.84 USD). Setiap posisi tertutup dianalisis secara diagnostik menggunakan Post-Trade Evaluator Engine guna membedah penyebab pencapaian Take Profit maupun pemicu terjadinya Stop Loss.
