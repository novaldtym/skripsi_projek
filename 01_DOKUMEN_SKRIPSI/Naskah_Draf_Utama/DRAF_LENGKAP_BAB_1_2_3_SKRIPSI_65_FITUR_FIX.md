# BAB I
PENDAHULUAN

## 1.1 Latar Belakang Masalah

Emas yang diperdagangkan terhadap Dolar Amerika Serikat dengan simbol XAUUSD merupakan instrumen keuangan yang merepresentasikan harga emas dalam denominasi Dolar AS. Dalam praktik perdagangan, XAUUSD umumnya tersedia melalui mekanisme pasar over-the-counter (OTC), dengan karakteristik perdagangan dan spesifikasi kontrak yang dapat berbeda antarpialang. Pergerakan harga XAUUSD dipengaruhi oleh berbagai faktor, antara lain kondisi penawaran dan permintaan emas, nilai tukar Dolar AS, ekspektasi kebijakan moneter, kondisi ekonomi global, serta dinamika aktivitas perdagangan pada berbagai kerangka waktu. Perubahan faktor-faktor tersebut dapat menyebabkan harga XAUUSD mengalami fluktuasi yang relatif tinggi, khususnya pada periode tertentu.

Salah satu pendekatan yang umum digunakan untuk menganalisis pergerakan harga adalah analisis teknikal melalui indikator, seperti Relative Strength Index (RSI), Moving Average Convergence Divergence (MACD), dan Bollinger Bands. Indikator tersebut mengolah data harga historis untuk menghasilkan informasi mengenai momentum, arah tren, dan volatilitas. Namun, indikator yang menggunakan perhitungan rata-rata harga dapat menunjukkan keterlambatan dalam merespons perubahan harga karena sebagian informasinya berasal dari data periode sebelumnya. Pada kondisi pasar yang bergerak mendatar (sideways), sinyal yang dihasilkan juga dapat mengalami perubahan berulang sehingga berpotensi menurunkan ketepatan interpretasi arah pergerakan harga. Oleh karena itu, penggunaan indikator teknikal perlu dievaluasi bersama informasi lain yang relevan dengan kondisi pasar.

.

Pendekatan lain yang berkembang dalam analisis harga adalah Smart Money Concepts (SMC) dan konsep yang berkaitan dengan Inner Circle Trader (ICT). Pendekatan tersebut menggunakan pola pergerakan harga, seperti Fair Value Gap (FVG), Order Block (OB), Break of Structure (BOS), Change of Character (CHoCH), dan Liquidity Sweep sebagai dasar interpretasi struktur pasar. Meskipun konsep-konsep tersebut banyak digunakan dalam analisis teknikal oleh praktisi, identifikasi polanya dapat melibatkan interpretasi subjektif apabila hanya dilakukan melalui pengamatan visual. Dalam penelitian komputasional, pola tersebut perlu diterjemahkan menjadi definisi operasional yang terukur, deterministik, dan dapat direplikasi berdasarkan data harga yang tersedia pada waktu pengamatan. Dengan demikian, penelitian ini tidak mengasumsikan bahwa pola tersebut secara langsung membuktikan aktivitas institusional, melainkan menggunakannya sebagai representasi matematis dari karakteristik pergerakan harga.

Selain informasi internal XAUUSD, pergerakan harga emas juga dapat dianalisis dengan mempertimbangkan hubungan intermarket, salah satunya melalui Indeks Dolar AS (DXY). Karena emas diperdagangkan dalam denominasi Dolar AS, perubahan nilai Dolar dapat berkaitan dengan perubahan harga emas. Meskipun demikian, hubungan tersebut tidak selalu bersifat negatif atau tetap pada setiap periode karena dapat dipengaruhi oleh kondisi pasar dan faktor ekonomi lainnya. Oleh sebab itu, informasi DXY dalam penelitian ini digunakan sebagai kelompok fitur intermarket yang diuji kontribusinya terhadap kinerja model, bukan sebagai penentu tunggal arah harga emas.

Informasi dari kerangka waktu yang lebih tinggi juga dapat digunakan untuk memberikan konteks terhadap pergerakan harga pada kerangka waktu utama. Dalam penelitian ini, data XAUUSD pada kerangka waktu H1 dan H4 digunakan untuk membentuk fitur konteks multi-timeframe. Penggunaan informasi tersebut diharapkan dapat membantu model mengenali kondisi tren yang tidak selalu terlihat dari data M15 saja. Namun, nilai pada kerangka waktu H1 dan H4 hanya dapat digunakan apabila lilin pada kerangka waktu tersebut telah selesai terbentuk pada waktu prediksi, sehingga tidak terjadi penggunaan informasi yang belum tersedia.

Berdasarkan permasalahan tersebut, penelitian ini mengidentifikasi beberapa kesenjangan yang menjadi dasar pelaksanaan penelitian:

Kesenjangan formulasi prediksi. Sebagian penelitian menggunakan pendekatan regresi untuk memperkirakan nilai harga pada periode berikutnya. Penelitian ini menggunakan pendekatan klasifikasi biner untuk memperkirakan arah perubahan harga XAUUSD pada horizon lima lilin M15 atau 75 menit. Pendekatan tersebut memungkinkan evaluasi terhadap kemampuan model dalam membedakan arah kenaikan dan arah penurunan atau kondisi harga yang tidak meningkat.

Kesenjangan representasi fitur. Penggunaan harga nominal secara langsung dapat menyebabkan model mempelajari rentang nilai yang spesifik terhadap periode pengamatan. Penelitian ini menggunakan fitur turunan dari data OHLC, indikator teknikal, struktur harga, dan informasi intermarket. Transformasi relatif digunakan pada fitur tertentu untuk mengurangi ketergantungan terhadap skala harga. Namun, sifat stasioner dan invarian skala setiap fitur tetap perlu ditinjau berdasarkan definisi matematisnya.

Kesenjangan integritas temporal. Rekayasa fitur pada data deret waktu perlu memperhatikan urutan ketersediaan informasi. Penggunaan data lilin yang belum selesai, pendeteksian pola dengan informasi masa depan, atau pembagian data yang mengabaikan horizon label dapat menimbulkan lookahead bias dan data leakage. Oleh karena itu, penelitian ini menetapkan waktu observasi berdasarkan lilin yang telah tertutup, menggunakan informasi historis untuk membentuk fitur, serta menerapkan pemotongan sampel pada batas partisi sesuai horizon target.

Kesenjangan evaluasi probabilitas. Evaluasi klasifikasi tidak hanya perlu mempertimbangkan ketepatan label, tetapi juga kualitas probabilitas yang dihasilkan model. Penelitian ini mengevaluasi kinerja model melalui metrik klasifikasi dan metrik probabilitas, serta menguji mekanisme selective prediction with reject option. Mekanisme tersebut memungkinkan model tidak mengeluarkan prediksi kelas ketika tingkat keyakinan yang ditetapkan belum terpenuhi.

G Berdasarkan kesenjangan tersebut, penelitian ini menerapkan algoritma Light Gradient Boosting Machine (LightGBM) untuk memprediksi probabilitas arah pergerakan harga XAUUSD pada kerangka waktu M15 dengan horizon prediksi lima lilin atau 75 menit (T+5). Model menggunakan 65 fitur kanonikal multidomain yang dibentuk dari data geometri candlestick, struktur harga dan indikator teknikal, informasi intermarket DXY, konteks multi-timeframe, serta proksi kalender ekonomi. Fitur-fitur tersebut disusun berdasarkan informasi yang telah tersedia pada waktu pengamatan.

Penelitian membandingkan dua konfigurasi utama, yaitu LightGBM Baseline dan LightGBM Tuned. LightGBM Baseline digunakan sebagai konfigurasi acuan, sedangkan LightGBM Tuned menggunakan hasil penyetelan hiperparameter dan regularisasi. Evaluasi dilakukan pada data uji yang dipisahkan secara kronologis dari data pelatihan dan validasi. Selain itu, kontribusi kelompok fitur dianalisis menggunakan Normalized Relative Feature Gain dan pengujian Leave-One-Domain-Out Ablation. Hasil penelitian digunakan untuk menilai kinerja klasifikasi dan kontribusi informasi fitur, bukan untuk menyimpulkan hubungan sebab-akibat atau menjamin keuntungan transaksi.

## 1.2 Rumusan Masalah

Berdasarkan latar belakang masalah yang telah diuraikan, permasalahan yang menjadi fokus penelitian ini meliputi hal-hal berikut.

Belum diketahui kinerja klasifikasi model LightGBM Baseline dalam memprediksi arah pergerakan harga XAUUSD pada kerangka waktu M15 dengan horizon prediksi 75 menit (T+5) menggunakan 65 fitur kanonikal multidomain yang dibangun berdasarkan prinsip kausalitas temporal.

Belum diketahui perbedaan kinerja klasifikasi model LightGBM Tuned setelah dilakukan penyetelan hiperparameter dan penerapan regularisasi dibandingkan dengan LightGBM Baseline pada data uji out-of-sample.

Belum diketahui kontribusi relatif kelompok fitur intermarket DXY, konteks multi-timeframe, dan proksi kalender ekonomi terhadap kinerja model LightGBM berdasarkan analisis Normalized Relative Feature Gain dan pengujian Leave-One-Domain-Out Ablation.

## 1.3 Batasan Masalah

Agar penelitian tetap terfokus pada ranah disiplin ilmu Teknik Informatika dan evaluasi pembelajaran mesin murni, batasan masalah ditetapkan sebagai berikut:

Objek penelitian dibatasi pada instrumen XAUUSD dengan kerangka waktu utama 15 menit (M15). Data yang digunakan berasal dari sumber data historis yang diperoleh melalui terminal MetaTrader 5 yang terhubung dengan server pialang.

Target penelitian berupa klasifikasi biner arah perubahan harga pada horizon lima lilin M15 atau 75 menit (T+5). Label 1 diberikan apabila harga penutupan pada lima periode berikutnya lebih tinggi daripada harga penutupan pada waktu pengamatan, sedangkan label 0 diberikan apabila harga penutupan tersebut sama dengan atau lebih rendah daripada harga penutupan pada waktu pengamatan.

Algoritma utama yang diteliti adalah LightGBM dengan dua konfigurasi, yaitu LightGBM Baseline dan LightGBM Tuned. Perbandingan utama penelitian dilakukan terhadap kedua konfigurasi tersebut.

Rekayasa fitur dibatasi pada 65 fitur kanonikal sebagaimana didefinisikan dalam Tabel 3.1. Berdasarkan daftar fitur pada tabel tersebut, fitur dibagi menjadi empat kelompok fungsional, yaitu 43 fitur dasar XAUUSD, 14 fitur intermarket DXY, 6 fitur konteks multi-timeframe, dan 2 fitur proksi kalender ekonomi.

Fitur proksi kalender ekonomi dibatasi pada indikator penanggalan yang digunakan dalam program, yaitu Is_NFP_Week dan Is_CPI_Day. Fitur tersebut merupakan proksi berdasarkan aturan kalender dan bukan penanda tanggal rilis aktual. Penelitian tidak menggunakan nilai aktual rilis, nilai konsensus, maupun selisih antara nilai aktual dan konsensus.

Fitur dibentuk hanya dari data yang telah tersedia pada waktu pengamatan. Data lilin M15, H1, H4, dan DXY harus telah tertutup atau telah tersedia sesuai stempel waktu pengamatan. Fitur yang menggunakan pola tiga lilin dan Order Block harus mengikuti definisi waktu konfirmasi yang dijelaskan pada Bab III.

Pembagian dataset dilakukan secara kronologis tanpa pengacakan urutan waktu. Sebanyak 305 lilin pertama digunakan sebagai periode warm-up untuk perhitungan indikator. Lima observasi terakhir tidak dapat digunakan sebagai sampel berlabel karena memerlukan data lima periode berikutnya. Pemotongan sampel pada batas partisi dilakukan untuk mencegah tumpang tindih horizon label.

Evaluasi model dibatasi pada metrik ROC-AUC, Log Loss, Brier Score, Precision, Recall, Macro F1-Score, dan Directional Accuracy. Evaluasi tambahan mencakup selective prediction with reject option, Normalized Relative Feature Gain, serta Leave-One-Domain-Out Ablation.

Model yang digunakan dalam evaluasi data uji merupakan model dengan bobot yang telah dibekukan setelah proses pelatihan dan validasi. Tidak dilakukan pelatihan ulang menggunakan data uji.

Penelitian tidak berfokus pada perancangan eksekusi transaksi riil, penentuan ukuran lot, optimasi Stop Loss dan Take Profit, maupun pengukuran keuntungan portofolio sebagai tujuan utama penelitian.

Lingkungan pengembangan menggunakan Python dan pustaka pendukung pembelajaran mesin serta pengolahan data, termasuk LightGBM, pandas, NumPy, scikit-learn, dan pustaka MetaTrader5. Versi perangkat lunak yang digunakan dicantumkan berdasarkan lingkungan aktual saat eksperimen dilaksanakan.

## 1.4 Tujuan Penelitian

Tujuan penelitian ini disusun selaras dengan rumusan masalah, yaitu:

Mengukur dan menganalisis kinerja klasifikasi model LightGBM Baseline dalam memprediksi arah pergerakan harga XAUUSD pada kerangka waktu M15 dengan horizon prediksi 75 menit (T+5) menggunakan 65 fitur kanonikal multidomain.

Mengevaluasi perbedaan kinerja klasifikasi model LightGBM Tuned setelah dilakukan penyetelan hiperparameter dan penerapan regularisasi dibandingkan dengan LightGBM Baseline pada data uji out-of-sample.

Menganalisis kontribusi relatif kelompok fitur intermarket DXY, konteks multi-timeframe, dan proksi kalender ekonomi terhadap kinerja model LightGBM melalui analisis Normalized Relative Feature Gain dan pengujian Leave-One-Domain-Out Ablation.

## 1.5 Manfaat Penelitian

Penelitian ini diharapkan dapat memberikan manfaat sebagai berikut.

Manfaat teoretis. Penelitian ini diharapkan dapat memberikan kontribusi terhadap kajian penerapan pembelajaran mesin pada data deret waktu finansial, khususnya dalam klasifikasi arah harga XAUUSD. Kontribusi tersebut mencakup penerapan rekayasa fitur berbasis informasi temporal, pemanfaatan fitur multidomain, evaluasi probabilitas klasifikasi, dan analisis kontribusi kelompok fitur.

Manfaat praktis. Penelitian ini diharapkan menghasilkan model klasifikasi yang dapat digunakan sebagai bahan kajian atau pendukung analisis probabilitas arah pergerakan harga XAUUSD. Hasil penelitian juga dapat menjadi referensi bagi pengembang sistem dan peneliti yang mengkaji penerapan algoritma pembelajaran mesin pada data pasar keuangan.

## 1.6 Tahapan Penelitian

Metodologi pelaksanaan penelitian mengadaptasi kerangka kerja standar industri Cross-Industry Standard Process for Data Mining (CRISP-DM) yang disesuaikan secara khusus untuk domain deret waktu finansial:

## 1. Fase Pemahaman Masalah (Business & Research Understanding): Mengidentifikasi keterbatasan model regresi nominal dan kebocoran data pada literatur terdahulu, menetapkan target klasifikasi biner horizon 75 menit (T+5), serta merumuskan batasan penelitian murni pembelajaran mesin.

## 2. Fase Pemahaman Data (Data Understanding): Mengumpulkan data sekunder deret waktu historis tick dan candle level melalui antarmuka MetaTrader 5 API untuk instrumen XAUUSD (M15, H1, H4) dan Indeks Dolar AS (DXY M15) sebanyak 50.000 candle bar.

## 3. Fase Penyiapan Data (Data Preparation): Melakukan pra-pengolahan data, penyelarasan waktu intermarket berbasis forward fill tanpa backward fill, rekayasa 65 fitur kanonikal multidomain stasioner berbasis closed candle t-1 dan delayed confirmation t-2, pelabelan target T+5, pemisahan dataset kronologis (70:15:15), serta penegakan boundary purging buffer 10 bar antarsplit.

4. Fase Pemodelan (Modeling): Melatih model LightGBM Baseline menggunakan konfigurasi default, melakukan penyetelan hyperparameter defensif pada data validasi untuk membangun LightGBM Tuned, serta melatih model pembanding XGBoost dan Random Forest.

5. Fase Evaluasi (Evaluation): Mengevaluasi kinerja diskriminatif pada data uji out-of-sample menggunakan metrik klasifikasi statistik (ROC-AUC, Log Loss, Brier Score, Precision, Recall, Macro F1-Score), menguji kurva ambang keyakinan selektif (selective thresholding), serta melakukan analisis Normalized Relative Feature Gain dan Leave-One-Domain-Out Ablation.

6. Fase Penerapan dan Pengujian Sistem (Deployment and System Testing): Mengintegrasikan model yang telah dibekukan ke dalam modul inferensi untuk menghasilkan probabilitas prediksi berdasarkan data yang tersedia. Pengujian dilakukan untuk memeriksa kesesuaian proses pengambilan data, pembentukan fitur, pemanggilan model, penerapan aturan prediksi selektif, dan pencatatan hasil inferensi. Pengujian fungsional sistem dibedakan dari evaluasi kinerja prediksi model pada data uji.1.7 Sistematika Penulisan

Naskah skripsi ini disusun dalam lima bab dengan rincian isi sebagai berikut:

# BAB I PENDAHULUAN: Memuat latar belakang masalah, rumusan masalah, batasan masalah, tujuan penelitian, manfaat penelitian, tahapan penelitian, dan sistematika penulisan naskah skripsi.

# BAB II TINJAUAN PUSTAKA: Memuat kajian komprehensif landasan teori karakteristik deret waktu XAUUSD, transmisi intermarket DXY, analisis multi-timeframe, formalisasi matematis Smart Money Concepts, mitigasi lookahead bias, algoritma LightGBM, perbandingan XGBoost dan Random Forest, selective prediction with reject option, metrik evaluasi pembelajaran mesin, telaah 13 penelitian terdahulu, dan pemetaan posisi penelitian (research gaps).

# BAB III METODE PENELITIAN: Memuat metodologi penelitian CRISP-DM, spesifikasi dataset, pra-pengolahan dan boundary purging, taksonomi 65 fitur kanonikal, formulasi target T+5, simulasi perhitungan manual rekayasa fitur langkah-demi-langkah, konfigurasi pemodelan Baseline dan Tuned, simulasi perhitungan inferensi prediksi LightGBM manual langkah-demi-langkah, metrik evaluasi data science, rancangan pengujian sistem, dan rancangan antarmuka monitoring.

# BAB IV HASIL DAN PEMBAHASAN: Menyajikan hasil pengolahan data, hasil pelatihan model LightGBM Baseline dan LightGBM Tuned, evaluasi kinerja model pada data uji out-of-sample, hasil pengujian ambang prediksi selektif, analisis kontribusi fitur, hasil pengujian ablasi kelompok fitur, serta pembahasan terhadap hasil eksperimen berdasarkan tujuan penelitian.

# BAB V PENUTUP: Menyajikan kesimpulan komprehensif yang menjawab seluruh rumusan masalah penelitian secara tuntas serta saran-saran terarah bagi pengembangan riset ke depan.

# BAB II
TINJAUAN PUSTAKA

## 2.1 Emas Spot Dunia (XAUUSD) dan Karakteristik Deret Waktu Finansial

Pasar komoditas emas spot terhadap Dolar Amerika Serikat (dikenal secara universal dengan simbol XAUUSD) merupakan instrumen derivatif keuangan berlikuiditas tinggi yang diperdagangkan secara terdesentralisasi (Over-the-Counter / OTC) selama 24 jam sehari, lima hari seminggu. Pergerakan harga emas digerakkan secara berkesinambungan melintasi empat sesi perdagangan utama dunia: Sesi Sydney, Tokyo (Asia), London (Eropa), dan New York (Amerika Serikat). Karakteristik likuiditas yang melimpah ini menjadikan XAUUSD sebagai instrumen lindung nilai (safe haven asset) terdepan di dunia dalam menghadapi ketidakpastian geopolitik dan lonjakan inflasi global.

Secara ekonometrika dan komputasi deret waktu finansial (Financial Time Series), data harga pasar emas memiliki sifat fisik dan statistik yang sangat menantang bagi algoritma kecerdasan buatan, antara lain:

## 1. Ketakstasioneran (Non-Stationarity): Deret harga mentah P_t memiliki nilai rata-rata (mean) dan varians yang berubah secara konstan terhadap waktu, serta mengandung akar unit (unit root non-stationary I(1)). Penggunaan harga nominal mentah secara langsung ke dalam model machine learning berpotensi menimbulkan permasalahan metodologis karena menyebabkan korelasi lancung (spurious correlation). Oleh karena itu, harga mentah wajib ditransformasikan ke dalam bentuk stasioner I(0), salah satunya melalui imbal hasil logaritmik (log return):

Rt = ln ( Pt / Pt-1 ) = ln(Pt) - ln(Pt-1)	(2.1)

di mana:
  • R_t : imbal hasil logaritmik (log return) pada periode t
  • P_t : harga penutupan instrumen pada periode observasi t
  • P_(t-1) : harga penutupan instrumen pada periode observasi sebelumnya (t-1)

## 2. Rasio Sinyal terhadap Derau Rendah (Low Signal-to-Noise Ratio): Pada skala waktu intraday frekuensi menengah seperti timeframe 15 menit (M15), dinamika pergerakan harga didominasi oleh derau acak (random walk noise), pergeseran likuiditas sesaat, dan manipulasi spread broker. Pola pergerakan tren yang memiliki persistensi informasional hanya mencakup sebagian kecil dari keseluruhan data.

## 3. Leptokurtik dan Penggumpalan Volatilitas (Fat Tails & Volatility Clustering): Distribusi imbal hasil harga emas tidak mengikuti distribusi normal Gauss baku, melainkan memiliki ekor tebal (fat tails) dengan nilai kurtosis tinggi (leptokurtic). Selain itu, pasar finansial memperlihatkan fenomena penggumpalan volatilitas (volatility clustering), di mana periode berfluktuasi tinggi cenderung diikuti oleh fluktuasi tinggi berikutnya, dan periode tenang diikuti ketenangan serupa (Mandelbrot, 1963).

## 2.2 Transmisi Intermarket Indeks Dolar AS (DXY) dan Hubungan Keterbalikan Moneter

Dalam sistem moneter internasional, komoditas emas dinilai secara universal dalam satuan mata uang Dolar Amerika Serikat (USD per troy ounce). Keterikatan moneter ini melahirkan prinsip transmisi intermarket mendasar, di mana pergerakan harga emas spot berkorelasi negatif kuat terhadap Indeks Dolar Amerika Serikat (DXY). Indeks DXY merupakan rata-rata geometris terbobot yang mengukur kekuatan relatif mata uang USD terhadap sekeranjang enam mata uang utama dunia: Euro (EUR, bobot 57.6%), Yen Jepang (JPY, 13.6%), Pound Sterling (GBP, 11.9%), Dolar Kanada (CAD, 9.1%), Krona Swedia (SEK, 4.2%), dan Franc Swiss (CHF, 3.6%).

Secara teoretis, apresiasi tajam DXY (dolar menguat) menyebabkan emas menjadi relatif lebih mahal bagi pemegang mata uang non-dolar, sehingga menekan permintaan emas global dan memicu penurunan harga XAUUSD. Sebaliknya, depresiasi DXY membuka ruang apresiasi bagi harga emas (Sayegh & Accary, 2026). Dalam konteks mikrostruktur likuiditas, ketidakselarasan pembentukan titik ekstrem harga antara XAUUSD dan DXY memunculkan fenomena divergensi institusional yang dikenal sebagai Smart Money Tool (SMT) Divergence. Sebagai contoh, apabila harga emas mencetak level terendah baru yang lebih rendah (lower low) sementara Indeks DXY gagal mencetak level tertinggi baru yang lebih tinggi (failure to make higher high), kondisi ini mengindikasikan ketidaksediaan pelaku institusional untuk terus membeli Dolar, sehingga membuka potensi pembalikan arah bullish yang sangat tajam pada instrumen emas.

## 2.3 Analisis Konteks Multi-Timeframe dan Teori Fraktal Pasar

Pasar keuangan global beroperasi berdasarkan struktur geometri fraktal, di mana pola pergerakan harga pada kerangka waktu mikro (intraday) merupakan replika berskala kecil dari tren struktural pada kerangka waktu makro (Mandelbrot, 1997). Analisis deret waktu finansial yang mengisolasi observasi pada timeframe tunggal (single-timeframe M15) rentan terjebak dalam bias lokal (noise trap) karena tidak mempertimbangkan posisi harga terhadap benteng likuiditas pada kerangka waktu yang lebih tinggi.

Penelitian ini menerapkan kerangka analisis multi-timeframe terpadu dengan mengekstraksi jangkar tren mayor dari kerangka waktu 1 Jam (H1) dan 4 Jam (H4). Indikator Exponential Moving Average periode 50 (EMA 50) dan periode 200 (EMA 200) pada skala H1 dan H4 dihitung secara kausal untuk memetakan rezim pasar. Kondisi di mana harga penutupan berada di atas EMA 50 dan EMA 50 berada di atas EMA 200 pada skala H4 merepresentasikan rezim tren naik kuat (macro bullish regime), sehingga sinyal pembalikan arah minor pada kerangka waktu M15 dapat dikontekstualisasikan secara objektif oleh model machine learning.

## 2.4 Landasan Teori Indikator Teknis dan Osilator Momentum Deret Waktu Finansial

Indikator teknis dan osilator momentum merupakan transformasi matematis terhadap deret harga historis (Open, High, Low, Close) yang dirancang untuk mengekstrak informasi mengenai kecepatan perubahan harga, tingkat volatilitas relatif, dan kejenuhan tren. Dalam arsitektur 65 fitur kanonikal penelitian ini, indikator teknis dihitung secara kausal menggunakan data yang telah tertutup pada waktu observasi t untuk menghindari lookahead bias. Landasan matematis indikator teknis utama dirumuskan sebagai berikut:

## 1. Exponential Moving Average (EMA)

Exponential Moving Average (EMA) memberikan bobot secara eksponensial lebih besar pada observasi harga penutupan terkini dibandingkan rata-rata bergerak sederhana (SMA). Formulasi rekursif EMA adalah:

(2.5)

(2.6)

Keterangan: n adalah periode EMA; C_t adalah harga penutupan pada waktu t; dan α adalah faktor penghalusan (smoothing factor). Nilai awal EMA diinisialisasi menggunakan rata-rata sederhana pada periode warm-up.

## 2. Relative Strength Index (RSI)

Relative Strength Index (RSI) mengukur momentum pergerakan harga dengan membandingkan besaran kenaikan dan penurunan harga penutupan dalam rentang skala terstandardisasi 0 hingga 100:




(2.7)

(2.8)

Keterangan: AverageGain_n(t) dan AverageLoss_n(t) adalah rata-rata kenaikan dan penurunan harga selama n periode yang dihitung menggunakan metode perataan eksponensial Wilder untuk menjamin stabilitas deret.

## 3. Stochastic RSI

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

## 2.5 Teori Mikrostruktur Pasar dan Smart Money Concepts (SMC) Kausal

Paradigma Smart Money Concepts (SMC) dan Inner Circle Trader (ICT) mendalilkan bahwa fluktuasi harga di pasar keuangan modern tidak sepenuhnya berlangsung acak, melainkan dipandu oleh algoritma penyedia likuiditas antarbank (Interbank Price Delivery Algorithm / IPDA). Institusi keuangan berskala besar tidak dapat memasukkan volume transaksi ratusan ribu lot secara instan tanpa menggeser harga pasar secara drastis (market impact). Oleh sebab itu, institusi harus mengakumulasi atau mendistribusikan likuiditas secara bertahap pada area-area geometri tertentu. Dalam penelitian ini, konsep-konsep mikrostruktur SMC diformulasikan secara deterministik matematis ke dalam variabel komputasi:

### 2.5.1 Fair Value Gap (FVG)

Fair Value Gap merepresentasikan ketidakseimbangan likuiditas (price imbalance) dalam formasi tiga lilin berurutan di mana terdapat celah ruang kosong antara sumbu lilin pertama dan sumbu lilin ketiga akibat dorongan impulsif lilin kedua:

FVG_Bullt = 1  jika  Lowt > Hight-2 ;   0  lainnya	(2.2)

di mana:
  • FVG_Bull_t : indikator biner celah ketidakseimbangan pembelian (Bullish Imbalance)

FVG_Beart = 1  jika  Hight < Lowt-2 ;   0  lainnya	(2.3)

di mana:
  • FVG_Bear_t : indikator biner celah ketidakseimbangan penjualan (Bearish Imbalance)

### 2.5.2 Order Block (OB) Kausal Berbasis Delayed Confirmation (t-2)

Order Block merupakan zona harga konsolidasi terakhir sebelum terjadinya pergerakan harga impulsif berskala besar yang digerakkan oleh penempatan order institusional. Untuk mencegah bias kebocoran data masa depan, penelitian ini menetapkan protokol delayed confirmation dua candle (t-2). Sebuah Bullish Order Block hanya dinyatakan aktif dan valid pada lilin t apabila lilin t-2 merupakan lilin turun (bearish) yang diikuti oleh lilin impulsif naik pada lilin t dengan rentang tubuh melebihi ambang volatilitas rata-rata:

OB_Bullt = 1  jika  (Closet-2 < Opent-2)  dan  (Closet > Opent)  dan  (|Closet - Opent| ≥ 1.5 × Mean_Body20) ;   0  lainnya	(2.4)

di mana:
  • OB_Bull_t : indikator biner zona penumpukan order beli institusional kausal
  • Mean_Body_20 : rata-rata ukuran absolut tubuh lilin selama 20 periode terakhir

### 2.5.3 Break of Structure (BOS) dan Change of Character (CHoCH)

Struktur pasar dipetakan melalui titik-titik ayunan ekstrem lokal (Swing High dan Swing Low) dalam jendela observasi 20 periode. Break of Structure (BOS) terjadi ketika harga penutupan menembus titik ayunan sebelumnya yang searah dengan tren utama, mengindikasikan kelanjutan tren (trend continuation). Sementara itu, Change of Character (CHoCH) menandai fase awal pembalikan arah struktural ketika harga menembus titik ayunan yang berlawanan dengan arah momentum historis.

### 2.5.4 Perburuan Likuiditas (Liquidity Sweep / Stop Hunt)

Perburuan likuiditas terjadi ketika harga bergerak menembus level tertinggi atau terendah sebelumnya melalui sumbu lilin (wick) untuk memicu order stop-loss pelaku pasar ritel dan mengaktifkan likuiditas pesanan beli/jual tertunda (breakout orders). Namun, sebelum lilin ditutup, harga ditarik kembali ke dalam rentang sebelumnya sehingga harga penutupan tetap berada di bawah level penembusan. Peristiwa ini merepresentasikan penolakan harga semu (false breakout) dan mengindikasikan potensi pembalikan arah harga yang segera.

## 2.6 Kebocoran Data Masa Depan (Lookahead Bias & Data Leakage) dan Protokol Boundary Purging

Lookahead bias (dikenal pula sebagai data leakage atau peeking bias) merupakan permasalahan metodologis yang serius dalam pemodelan deret waktu finansial, di mana informasi masa depan (t+n) secara tidak sengaja terintegrasi ke dalam komputasi matriks fitur pada waktu t (López de Prado, 2018). Fenomena ini menyebabkan model menghasilkan skor akurasi in-sample yang luar biasa tinggi (sering kali >80%), namun mengalami kegagalan total saat diuji pada data riil out-of-sample karena informasi masa depan tersebut mustahil tersedia di dunia nyata.

Dalam tugas klasifikasi dengan horizon multi-langkah ke depan (horizon T+5), label target observasi t dihitung berdasarkan harga penutupan pada t+5. Kondisi ini menimbulkan tumpang tindih informasional pada batas pemisahan partisi data latih dan data uji (boundary overlap). Guna menjamin pencegahan penggunaan informasi masa depan berdasarkan prosedur temporal yang ditetapkan secara matematis, penelitian ini menerapkan protokol Boundary Purging, yakni memangkas seluruh sampel observasi yang berada dalam rentang jendela horizon prediksi H pada batas partisi pemisahan data:

Purge_Set = { i  |  tsplit - H ≤ i ≤ tsplit + H }	(2.5)

di mana:
  • t_split : indeks titik pemisahan kronologis antarsplit data
  • H : lebar horizon target peramalan (H = 5 candle bar / 75 menit)

## 2.7 Formulasi Masalah: Klasifikasi Biner Probabilitas Arah Diskrit (T+5) versus Ilusi Regresi Nominal

Sebagian besar literatur peramalan harga pasar keuangan memperlakukan tugas prediksi sebagai regresi nilai kontinu untuk memproyeksikan harga nominal penutupan satu lilin ke depan (Close_(t+1)). Secara matematis, regresi nominal melatih model untuk meminimalkan fungsi kerugian Mean Squared Error (MSE):

min Σ [ P_(t+1) - P_hat_(t+1) ]^2

Pada data deret waktu finansial yang bersifat non-stasioner, formulasi regresi nominal menderita fenomena persistensi lag (lagged persistence). Karena harga pada t+1 berada sangat dekat dengan harga pada t, model regresi yang minim optimasi cukup mengeluarkan prediksi P_hat_(t+1) = P_t untuk meraih nilai koefisien determinasi R^2 yang sangat tinggi (>0.98) dan nilai Mean Absolute Percentage Error (MAPE) yang sangat kecil (<0.5%). Namun, model tersebut sesungguhnya tidak memiliki kapabilitas prediktif apa pun terhadap pembalikan arah pasar, melainkan hanya membuntuti harga kemarin (lag-1 persistence illusion) dan selalu terlambat saat terjadi volatilitas tinggi.

Bertolak belakang dengan regresi nominal, tindakan operasional di pasar finansial bersifat diskrit: pasar hanya dapat bergerak naik atau turun. Oleh karena itu, penelitian ini memformulasikan peramalan secara murni ke dalam tugas klasifikasi biner probabilitas arah pergerakan harga pada horizon terstandardisasi 75 menit (lima candle bar M15 / T+5):

Yt = 1  jika  Closet+5 > Closet ;   0  jika  Closet+5 ≤ Closet	(2.6)

di mana:
  • Y_t : variabel dependen target klasifikasi biner pada waktu t
  • Close_t : harga penutupan lilin pada waktu t
  • Close_(t+5) : harga penutupan lilin 5 periode (75 menit) ke depan
  • Nilai 1 : apresiasi arah harga (Arah Naik / Bullish)
  • Nilai 0 : depresiasi atau stagnansi arah harga (Arah Turun / Bearish)

## 2.8 Algoritma Pohon Keputusan dan Ensemble Learning

Algoritma berbasis pohon keputusan (Decision Trees) dan metode ansambel boosting merupakan standar industri terdepan dalam pemodelan data tabular berdimensi tinggi. Dibandingkan jaringan saraf tiruan (Deep Learning) yang membutuhkan komputasi masif dan rentan mengalami memorisasi derau (overfitting) pada data tabular berderau tinggi, model pohon keputusan memiliki invariansi alami terhadap transformasi monotonik fitur dan mampu memodelkan interaksi non-linear kompleks secara efisien.

### 2.8.1 Light Gradient Boosting Machine (LightGBM)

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

Untuk fungsi kerugian klasifikasi biner cross-entropy, nilai gradien g_i dan Hessian h_i dihitung secara analitik sebagai:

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

### 2.8.2 LightGBM Baseline versus LightGBM Tuned (In-Model Regularization)

Penelitian ini membandingkan kinerja model LightGBM dalam dua konfigurasi sistematis: (1) LightGBM Baseline, yakni model yang dilatih menggunakan konfigurasi hyperparameter bawaan tanpa modifikasi kedalaman maupun regularisasi; serta (2) LightGBM Tuned, yakni model yang dikonfigurasi melalui penyetelan defensif ketat pada data validasi dengan membatasi jumlah daun (num_leaves = 24), kedalaman pohon (max_depth = 5), ukuran sampel minimum per daun (min_child_samples = 50), serta penalti regularisasi L1 dan L2 (reg_alpha = 0.1, reg_lambda = 1.0). Pembatasan arsitektur ini memaksa pohon keputusan untuk mempelajari pola kausal global dan menolak memorisasi fluktuasi derau lokal.

### 2.8.3 Model Pembanding dalam Literatur: XGBoost dan Random Forest

Sebagai tolok ukur komparatif ilmiah (benchmarking), dibangun dua model pohon keputusan ansambel terkemuka lainnya: (1) Extreme Gradient Boosting (XGBoost) (Chen & Guestrin, 2016), yang menerapkan paradigma boosting berbasis skema pertumbuhan pohon level-wise dan pemangkasan simpul (pruning) konservatif; serta (2) Random Forest (Breiman, 2001), yang menerapkan paradigma bagging dengan membangun ratusan pohon keputusan acak secara independen melalui pencuplikan bootstrap dan pemungutan suara rata-rata probabilitas.

## 2.9 Prediksi Selektif dengan Opsi Tolak (Selective Prediction with Reject Option)

Dalam klasifikasi machine learning standar, prediksi ditentukan oleh ambang batas simetris 0.50 (arg max P(Y=1) > 0.50). Namun pada deret waktu finansial, pasar kerap berada dalam fase konsolidasi acak di mana estimasi probabilitas berada di sekitar rentang netral 0.51-0.54. Memaksakan prediksi pada kondisi ini mengakibatkan penurunan drastis pada keandalan sistem. Oleh karena itu, penelitian ini menerapkan Selective Prediction with Reject Option (López de Prado, 2018; Geifman & El-Yaniv, 2017).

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

## 2.10 Metrik Evaluasi Pembelajaran Mesin Data Science Murni

Evaluasi kinerja model difokuskan secara murni pada metrik evaluasi machine learning dan data science tabular berstandar internasional:

## 1. Akurasi (Accuracy): Proporsi total prediksi benar terhadap keseluruhan sampel data uji:

Akurasi = ( TP + TN ) / ( TP + TN + FP + FN )	(2.16)

## 2. Presisi (Precision): Ketepatan model saat memprediksi arah kenaikan harga:

Presisi = TP / ( TP + FP )	(2.17)

## 3. Recall (Sensitivitas): Kemampuan model menjaring seluruh peluang kenaikan harga aktual:

Recall = TP / ( TP + FN )	(2.18)

4. Macro F1-Score: Rata-rata harmonis tak terbobot dari F1-Score masing-masing kelas (Kelas 0 dan Kelas 1) guna mengevaluasi ketahanan diskriminasi model tanpa terdistorsi oleh ketidakseimbangan proporsi sampel kelas:

(2.26)

(2.25)

5. Logarithmic Loss (Log Loss): Penalti matematis terhadap ketidakpastian kalibrasi probabilitas:

LogLoss = - 1/N ∑ [ yi ln(pi) + (1 - yi) ln(1 - pi) ]	(2.20)

6. Brier Score: Kuadrat rata-rata selisih antara probabilitas keluaran model terhadap label biner riil:

Brier = 1/N ∑ ( pi - yi)²	(2.21)

7. ROC-AUC: Luas area di bawah kurva karakteristik operasi penerima untuk mengukur daya pisah model:

ROC_AUC = [ ∑ rank(pi) - npos(npos + 1)/2 ] / [ npos × nneg ]	(2.22)

## 2.11 Analisis Atribusi Fitur: Normalized Relative Feature Gain dan Leave-One-Domain-Out Ablation

Guna membedah transparansi kotak hitam (black-box) model pembelajaran mesin, penelitian ini menghitung atribusi kontribusi fitur berdasarkan Normalized Relative Feature Gain. Nilai ini mengukur akumulasi total penurunan fungsi kerugian (split gain) yang disumbangkan oleh fitur f di seluruh simpul pemisahan pohon dibagi dengan total split gain seluruh fitur:

Gain_norm(f) = [ ∑ ΔLt ] / [ ∑ ΔLtotal ] × 100%	(2.23)

di mana:
  • Delta L_t : penurunan nilai fungsi kerugian (gain) saat fitur f dipilih sebagai variabel pemisah

Di samping analisis feature gain, dilakukan pengujian Leave-One-Domain-Out Ablation, di mana masing-masing kelompok domain fitur (Intermarket DXY, Struktur Makroekonomi, atau Multi-Timeframe) dihilangkan secara bergantian dari dataset pelatihan guna membuktikan signifikansi empiris setiap domain terhadap stabilitas metrik ROC-AUC dan Log Loss.

## 2.12 Integrasi Inferensi API MetaTrader 5 (MT5 Python API) untuk Pencatatan Operasional

MetaTrader 5 (MT5) merupakan terminal transaksi finansial multi-aset standar global. Ketersediaan pustaka resmi Python MetaTrader5 memungkinkan integrasi langsung antara pipeline kecerdasan buatan berbasis Python dan terminal pasar live. Sistem memanfaatkan fungsi penarikan candle sinkron (copy_rates_from_pos) untuk mengekstrak 65 fitur kanonikal secara real-time pada closed candle M15, melakukan inferensi LightGBM beku (frozen model), dan mencatat seluruh distribusi probabilitas ke dalam file log transaksi operasional secara deterministik.

## 2.13 Penelitian Terdahulu dan Posisi Penelitian

Tinjauan kritis terhadap literatur ilmiah bereputasi internasional dalam domain peramalan harga finansial dan machine learning dipetakan pada Tabel 2.1. Matriks perbandingan ini menelaah secara objektif instrumen yang diteliti, algoritma yang digunakan, dimensi fitur, metrik evaluasi, serta kelemahan metodologis yang ditinggalkan untuk diselesaikan oleh penelitian ini.

Tabel 2.1 Matriks Komparasi Penelitian Terdahulu (State-of-the-Art) dan Posisi Penelitian


### 2.13.2 Analisis Kesenjangan Riset (Research Gaps)

Berdasarkan pemetaan matriks komparasi pada Tabel 2.1, teridentifikasi empat kesenjangan penelitian mendasar yang menjadi pijakan kokoh penelitian ini:

## 1. Kesenjangan Formulasi Masalah (Regresi Nominal vs Klasifikasi Probabilitas Diskrit): Penelitian terdahulu terjebak dalam regresi harga nominal yang rentan terhadap fenomena lagged persistence semu. Penelitian ini memformulasikan tugas peramalan secara murni ke dalam klasifikasi biner probabilitas arah pada horizon 75 menit (T+5).

## 2. Kesenjangan Integritas Temporal dan Kebocoran Data (Lookahead Bias): Banyak penelitian mengalami kebocoran data akibat penggunaan harga candle berjalan (intra-bar leakage) atau pelabelan struktur retroaktif. Penelitian ini menerapkan protokol kausal mutlak: closed candle t-1, delayed confirmation t-2 pada Order Block, causal forward fill pada DXY, serta penegakan boundary purging buffer 10 bar antarsplit.

## 3. Kesenjangan Dimensi Fitur Multidomain (Isolasi Aset Tunggal): Mayoritas literatur hanya memanfaatkan data internal XAUUSD secara terisolasi. Penelitian ini mengintegrasikan 65 fitur prediktif multidomain yang memadukan geometri candlestick, SMC kausal deterministik, transmisi intermarket DXY (13 fitur), konteks multi-timeframe H1 & H4 (6 fitur), dan struktur jangka panjang makroekonomi (5 fitur) yang seluruhnya bersifat stasioner.

4. Kesenjangan Evaluasi Probabilitas dan Opsi Tolak (Reject Option): Evaluasi konvensional mengabaikan kalibrasi probabilitas dan memaksakan prediksi pada ambang 0.50. Penelitian ini menerapkan Selective Prediction with Reject Option untuk memvalidasi peningkatan presisi model pada berbagai tingkat ambang keyakinan selektif tau in [0.50, 0.80].

# BAB III
METODE PENELITIAN

## 3.1 Kerangka Kerja Penelitian

Penelitian ini dilaksanakan dengan mengadopsi kerangka kerja standar industri Cross-Industry Standard Process for Data Mining (CRISP-DM) yang diadaptasi secara khusus untuk domain komputasi finansial dan pemodelan deret waktu kausal. Kerangka kerja CRISP-DM menyediakan alur penelitian yang terstruktur, berulang (iterative), dan terukur secara ilmiah, yang mencakup enam fase operasional:

## 1. Fase Pemahaman Masalah (Business & Research Understanding): Menganalisis karakteristik non-stasioner dan kerapatan derau tinggi pada instrumen XAUUSD, mengidentifikasi kelemahan mendasar model regresi nominal (lagged persistence), merumuskan horizon prediksi diskrit terstandardisasi 75 menit (lima candle bar / T+5), serta membatasi ruang lingkup penelitian murni pada evaluasi data science machine learning.

## 2. Fase Pemahaman dan Pengumpulan Data (Data Understanding & Collection): Mengumpulkan data sekunder deret waktu historis tick dan candle level melalui antarmuka resmi MetaTrader 5 Python API untuk pasangan instrumen XAUUSD (timeframe M15, H1, H4) dan Indeks Dolar AS (DXY M15) sebanyak 50.000 candle bar berurutan waktu.

## 3. Fase Pra-pengolahan Data & Rekayasa Fitur (Data Preparation & Feature Engineering): Membersihkan data anomali, melakukan penyelarasan waktu intermarket berbasis forward fill (ffill) tanpa backward fill, merekayasa 65 fitur kanonikal multidomain stasioner berbasis closed candle t-1 dan delayed confirmation t-2, menyusun variabel target biner arah pergerakan harga T+5, membagi dataset secara kronologis (70:15:15), serta menerapkan pemotongan batas partisi (boundary purging) sebesar 10 candle bar antarsplit.

4. Fase Pemodelan (Modeling & Hyperparameter Tuning): Melatih model klasifikasi LightGBM Baseline menggunakan konfigurasi default bawaan, melakukan penyetelan hyperparameter defensif dan regularisasi pada data validasi untuk menghasilkan model LightGBM Tuned, serta melatih model pembanding benchmark (XGBoost dan Random Forest) pada kondisi eksperimen yang setara.

5. Fase Evaluasi (Evaluation): Mengukur performa generalisasi model pada data uji independen out-of-sample menggunakan metrik klasifikasi statistik (ROC-AUC, Log Loss, Brier Score, Precision, Recall, Macro F1-Score), menganalisis kurva selective prediction with reject option pada rentang ambang keyakinan tau in [0.50, 0.80], menghitung atribusi informasi melalui Normalized Relative Feature Gain, serta melaksanakan uji ablasi Leave-One-Domain-Out.

6. Fase Penerapan & Pengujian Operasional (Deployment & Operational Testing): Membekukan bobot model terbaik (v5.2 Frozen Protocol), mengintegrasikannya ke dalam modul inferensi real-time via MetaTrader 5 API untuk mencatat log prediksi forward testing operasional, serta melakukan pengujian fungsionalitas blackbox sistem.

## 3.2 Pengumpulan Data (Data Collection)

### 3.2.1 Instrumen dan Sumber Data Deret Waktu Finansial

Dataset deret waktu finansial dihimpun secara otomatis melalui terminal perdagangan MetaTrader 5 yang terhubung ke server live broker Exness menggunakan pustaka Python MetaTrader5. Dataset mencakup empat rangkaian data terpadu:

## 1. XAUUSD Timeframe M15 (Primary Timeframe): Sebanyak 50.000 candle bar M15 (mencakup sekitar dua tahun perdagangan aktif 2024-2026). Setiap candle memuat atribut Open, High, Low, Close, Tick Volume, Spread, dan Timestamp Unix.

## 2. XAUUSD Timeframe H1 (Intermediate Context): Sebanyak 10.000 candle bar H1 yang ditarik sinkron untuk mengekstrak indikator tren per jam (EMA 50 H1).

## 3. XAUUSD Timeframe H4 (Macro Structural Context): Sebanyak 5.000 candle bar H4 yang ditarik sinkron untuk mengekstrak jangkar tren makro harian (EMA 50 H4 dan EMA 200 H4).

4. Indeks Dolar Amerika Serikat (DXY M15): Sebanyak 50.000 candle bar M15 instrumen Indeks Dolar AS yang tersinkronisasi pada zona waktu broker yang sama.

### 3.2.2 Proksi Struktur Makroekonomi Berbasis Kalender Siklus

Guna merefleksikan rezim volatilitas makroekonomi tanpa menimbulkan kebocoran data (leakage), informasi rilis berita ekonomi global tidak dimasukkan sebagai angka aktual deviasi konsensus, melainkan diklasifikasikan sebagai Calendar-Based Macro-Event Proxy (proksi berbasis penanggalan siklus kalender):

## 1. Is_NFP_Week (Pekan Non-Farm Payrolls): Bernilai 1 jika tanggal lilin berada di antara tanggal 1 hingga 7 pada bulan berjalan dan hari lilin berada di antara hari Senin hingga Jumat pertama.

## 2. Is_CPI_Day (Hari Rilis Indeks Harga Konsumen): Bernilai 1 jika tanggal lilin berada di antara tanggal 10 hingga 15 setiap bulannya pada hari kerja aktif.

## 3. Is_FOMC_Week (Pekan Rapat Kebijakan Suku Bunga The Fed): Bernilai 1 jika tanggal lilin berada pada pekan ketiga setiap bulan berjalan.

## 3.3 Pra-pengolahan Data dan Penyelarasan Temporal

### 3.3.1 Penyelarasan Waktu Intermarket (Causal Forward Fill)

Data XAUUSD M15 ditetapkan sebagai indeks waktu acuan utama (primary temporal index). Penyelarasan data deret waktu Indeks Dolar DXY terhadap indeks waktu XAUUSD dilakukan secara kausal menggunakan metode forward fill (ffill). Nilai DXY pada waktu t hanya diisi oleh nilai penutupan lilin DXY terakhir yang telah tersedia di masa lampau. Sistem melarang keras penggunaan backward fill (bfill) guna mencegah terjadinya perembesan harga masa depan ke masa lalu.

### 3.3.2 Pembagian Dataset Kronologis (Time-Series Split)

Mengingat struktur dependensi waktu pada data finansial, pembagian dataset dilakukan secara kronologis berurutan waktu tanpa pengacakan masa depan (no future shuffling) dengan proporsi 70 : 15 : 15 dari total 50.000 candle bar M15:

## 1. Data Latih (Training Set ~70%): Sebanyak 34.785 candle bar M15 awal yang dialokasikan bagi algoritma untuk mempelajari pola hubungan fitur dan struktur pohon keputusan.

## 2. Data Validasi (Validation Set ~15%): Sebanyak 7.450 candle bar M15 tengah yang dialokasikan untuk penyetelan hyperparameter defensif dan seleksi ambang batas keyakinan.

## 3. Data Uji Out-of-Sample (Test Set ~15%): Sebanyak 7.450 candle bar M15 akhir yang disisihkan secara mutlak dari proses pelatihan sebagai instrumen pengujian performa generalisasi model.

### 3.3.3 Protokol Boundary Purging Antarsplit

Sebanyak 305 candle bar pertama dialokasikan sebagai warm-up window guna menjamin konvergensi perhitungan indikator jangka panjang (seperti EMA 200). Selain itu, guna mengeliminasi tumpang tindih label target T+5 pada titik transisi pemisahan data latih-validasi dan validasi-uji, diterapkan boundary purging buffer sebesar 10 candle bar (150 menit) pada setiap batas partisi:

Indeks_Purge = { t  |  tsplit - 5 ≤ t ≤ tsplit + 5 }	(3.1)

di mana:
  • t_split : stempel waktu batas partisi pemisahan data kronologis

## 3.4 Rekayasa Fitur Multidomain (Master 65 Fitur Kanonikal v5.2)

Penelitian ini merancang arsitektur rekayasa fitur komprehensif yang memadukan Master 65 Fitur Kanonikal Multidomain dari empat kelompok fungsional. Seluruh fitur bersifat stasioner, invarian skala, dan bebas dari nilai nominal dolar mentah. Tabel 3.1 menyajikan taksonomi lengkap 65 fitur kanonikal.

Tabel 3.1 Taksonomi Lengkap Master 65 Fitur Kanonikal Multidomain (v5.2 Frozen Protocol)


## 3.5 Formulasi Target Prediksi (Labeling Formulation)

Target prediksi didefinisikan secara deterministik sebagai klasifikasi biner arah penutupan harga pada horizon terstandardisasi 75 menit (ekuivalen 5 candle bar M15 / T+5):

(3.2)

Keterangan:
• Y_t: label target biner pada waktu observasi t
• C_t: harga penutupan lilin M15 pada waktu observasi t
• C_(t+5): harga penutupan lima lilin M15 (horizon 75 menit) setelah waktu observasi
• Y_t = 1: harga mengalami kenaikan (apresiasi arah harga / Bullish)
• Y_t = 0: harga tidak mengalami kenaikan (stagnan atau mengalami penurunan / Non-increasing)

Kelas 0 mencakup dua kondisi, yaitu harga penutupan pada waktu t+5 lebih rendah daripada harga penutupan pada waktu t, atau kedua harga tersebut bernilai sama. Oleh karena itu, kelas 0 dalam penelitian ini secara metodologis diinterpretasikan sebagai kategori non-increasing atau tidak mengalami peningkatan, bukan hanya sebagai kondisi bearish.

## 3.6 Simulasi Perhitungan Manual Rekayasa Fitur

Guna memberikan transparansi komputasional dan pembuktian matematis yang dapat direplikasi mengenai bagaimana sistem mentransformasikan data mentah deret waktu menjadi matriks fitur kausal (mengacu pada standar penulisan skripsi Informatika UPNVY sebagaimana disimulasikan oleh Hafizh, 2026), subbab ini menyajikan simulasi perhitungan manual langkah-demi-langkah terhadap 5 (lima) sampel candle bar M15 historis riil. Tabel 3.2 merangkum data historis harga XAUUSD dan Indeks Dolar AS pada sesi perdagangan New York.

Tabel 3.2 Sampel Data Historis Deret Waktu XAUUSD M15 dan DXY untuk Simulasi Manual


Berdasarkan sampel data historis pada Tabel 3.2, berikut adalah proses kalkulasi matematis manual langkah-demi-langkah untuk mengekstrak fitur kanonikal utama:

### 3.6.1 Perhitungan Geometri Candlestick pada Bar Observasi t

Pada bar observasi t (21:30 WIB), diketahui atribut lilin: Open = 4040.00, High = 4045.00, Low = 4039.50, Close = 4044.00, dan konstanta eps = 1e-6. Kalkulasi rasio geometri lilin dilakukan sebagai berikut:

## 1. Rentang Lilin Total (Total Range): Total_Range = High_t - Low_t = 4045.00 - 4039.50 = 5.50 USD.

## 2. Rentang Tubuh Lilin (Body Absolute): Body_Abs = |Close_t - Open_t| = |4044.00 - 4040.00| = 4.00 USD.

## 3. Rasio Kepadatan Tubuh (Body_Ratio): Body_Ratio_t = Body_Abs / (Total_Range + eps) = 4.00 / (5.50 + 0.000001) = 0.7273 (Kepadatan tubuh 72.73% mencerminkan dominasi pembeli).

4. Rasio Sumbu Atas (Upper_Wick_Ratio): Upper_Wick = High_t - max(Open_t, Close_t) = 4045.00 - 4044.00 = 1.00 USD.
Upper_Wick_Ratio_t = 1.00 / 5.50 = 0.1818 (Penolakan tekanan jual sebesar 18.18%).

5. Rasio Sumbu Bawah (Lower_Wick_Ratio): Lower_Wick = min(Open_t, Close_t) - Low_t = 4040.00 - 4039.50 = 0.50 USD.
Lower_Wick_Ratio_t = 0.50 / 5.50 = 0.0909 (Penolakan tekanan beli bawah sebesar 9.09%).

### 3.6.2 Perhitungan True Range dan Volatilitas Relatif (ATR_14_Pct)

True Range (TR) pada bar t dihitung berdasarkan nilai maksimum dari tiga selisih harga: (1) High_t - Low_t; (2) |High_t - Close_(t-1)|; dan (3) |Low_t - Close_(t-1)|. Dengan Close_(t-1) = 4040.00:

TR_t = max( 4045.00 - 4039.50, |4045.00 - 4040.00|, |4039.50 - 4040.00| ) = max( 5.50, 5.00, 0.50 ) = 5.50 USD.

Diasumsikan nilai rata-rata True Range 14 periode sebelumnya bernilai 3.85 USD. Nilai Average True Range (ATR_14) dimutakhirkan menggunakan formula perataan eksponensial Wilder:

ATR_14 = [ (13 × 3.85) + 5.50 ] / 14 = [ 50.05 + 5.50 ] / 14 = 55.55 / 14 = 3.9678 USD.

Normalisasi persentase volatilitas terhadap harga penutupan bar t menghasilkan:

ATR_14_Pct = ATR_14 / Close_t = 3.9678 / 4044.00 = 0.000981 (Volatilitas pasar berada pada rasio 0.0981%).

### 3.6.3 Perhitungan Fair Value Gap (FVG Kausal)

Pendeteksian celah likuiditas Bullish FVG diuji pada lilin ekspansi t-1 (21:15 WIB) dengan membandingkan harga Low lilin t (21:30 WIB) terhadap harga High lilin t-2 (21:00 WIB):

## 1. Harga Low Lilin t (21:30 WIB): Low_t = 4039.50 USD.

## 2. Harga High Lilin t-2 (21:00 WIB): High_(t-2) = 4033.00 USD.

## 3. Pengujian Celah Ketidakseimbangan: Karena Low_t (4039.50) > High_(t-2) (4033.00), maka kondisi celah kosong terpenuhi.
FVG_Bull_t = 1 (Terdeteksi Bullish Imbalance).
Ukuran Celah (FVG_Gap_Size) = (4039.50 - 4033.00) / 4044.00 = 6.50 / 4044.00 = 0.001607 (Imbalance sebesar +16.07 bps).

### 3.6.4 Perhitungan Order Block Kausal dengan Delayed Confirmation (t-2)

Pendeteksian zona Bullish Order Block kausal menerapkan delayed confirmation dua lilin (t-2):

## 1. Kondisi Lilin Anchor t-2 (21:00 WIB): Close_(t-2) = 4029.00 < Open_(t-2) = 4032.50 (Lilin Bearish penutup, Terpenuhi).

## 2. Kondisi Lilin Konfirmasi t-1 (21:15 WIB): Close_(t-1) = 4040.00 > Open_(t-1) = 4029.00 (Lilin Bullish ekspansif, Terpenuhi).

## 3. Kondisi Ambang Volatilitas Impulsif: Ukuran tubuh lilin t-1 adalah |4040.00 - 4029.00| = 11.00 USD. Diasumsikan rata-rata tubuh 20 periode Mean_Body_20 = 2.50 USD. Nilai ambang batas = 1.5 × 2.50 = 3.75 USD. Karena 11.00 >= 3.75 USD, kondisi ekspansi institusional telah memenuhi kriteria yang ditetapkan.

4. Kesimpulan OB: OB_Bull_t = 1 (Zona Bullish Order Block aktif pada rentang harga 4028.50 - 4033.00 USD).

### 3.6.5 Perhitungan Return Intermarket DXY dan Divergensi SMT

Data Indeks Dolar DXY pada bar observasi t adalah DXY_Close_t = 103.80 dan pada bar t-1 adalah DXY_Close_(t-1) = 103.95. Laju imbal hasil logaritmik DXY dihitung:

DXY_Return_1 = ln( 103.80 / 103.95 ) = ln( 0.998557 ) = -0.001444 (-0.144% depresiasi tajam Dolar AS).

Pengujian divergensi institusional Smart Money Tool (SMT) dilakukan dengan membandingkan titik ayunan 10 periode terakhir. Pada bar t-2, emas sempat menembus level terendah baru lokal (Low_t-2 = 4028.50 < Min_10_XAU = 4029.00), namun pada saat yang sama Indeks Dolar DXY gagal menembus level tertinggi baru lokalnya (High_DXY = 104.25 <= Max_10_DXY = 104.30). Kondisi pola pergerakan harga yang memenuhi kriteria penembusan semu ini memicu sinyal akumulasi beli tersembunyi:

SMT_Divergence_Bull_t = 1 (Terdeteksi Bullish SMT Divergence).

### 3.6.6 Rekapitulasi Vektor Fitur Hasil Ekstraksi Manual

Berdasarkan tahapan kalkulasi manual di atas, Tabel 3.3 merangkum representasi numerik vektor fitur x_t yang diumpankan ke dalam model inferensi.

Tabel 3.3 Rekapitulasi Vektor Fitur Hasil Kalkulasi Manual pada Bar t


## 3.7 Pemodelan dan Pelatihan Machine Learning

### 3.7.1 Konfigurasi Hyperparameter LightGBM Baseline

Model LightGBM Baseline dikonfigurasi menggunakan parameter default pustaka resmi LightGBM guna menjadi acuan dasar kinerja awal. Tabel 3.4 menyajikan rincian konfigurasi parameter LightGBM Baseline.

Tabel 3.4 Konfigurasi Hyperparameter Model LightGBM Baseline


### 3.7.2 Penyetelan Hyperparameter dan Regularisasi Defensif LightGBM Tuned

Untuk mengatasi sifat deret waktu finansial yang sarat derau dan mencegah memorisasi lokal, model LightGBM Tuned dibangun dengan menerapkan regularisasi ketat berbasis data validasi. Tabel 3.5 menyajikan konfigurasi hyperparameter LightGBM Tuned.

Tabel 3.5 Konfigurasi Hyperparameter Model LightGBM Tuned


### 3.7.3 Konfigurasi Model Pembanding Benchmark

Model pembanding dilatih menggunakan dataset yang identik dengan protokol pembagian waktu yang sama:

## 1. XGBoost Classifier: Dikonfigurasi dengan n_estimators = 300, max_depth = 5, learning_rate = 0.03, subsample = 0.80, colsample_bytree = 0.70, reg_alpha = 0.10, reg_lambda = 1.00, skema pemisahan level-wise.

## 2. Random Forest Classifier: Dikonfigurasi dengan n_estimators = 300, max_depth = 8, min_samples_split = 50, min_samples_leaf = 25, max_features = 'sqrt', bootstrap = True.

### 3.7.4 Protokol Pembekuan Model (v5.2 Model Freeze)

Setelah tahapan pelatihan dan validasi selesai, bobot pohon keputusan LightGBM Tuned diekspor ke dalam berkas biner serialisasi joblib ('model_lightgbm_xauusd_m15_v52.pkl'). Model ini secara resmi dibekukan (Model Protocol Freeze): tidak ada penyesuaian hyperparameter secara dinamis, tidak ada continuous retraining online, dan tidak ada modifikasi bobot selama pengujian out-of-sample dan operasional. Hal ini menjamin objektivitas integritas ilmiah bahwa seluruh temuan empiris dapat direproduksi secara konsisten (reproducible research).

## 3.8 Simulasi Perhitungan Prediksi LightGBM Manual

Mengadopsi kaidah transparansi komputasi pada skripsi Hafizh (2026 subbab 3.12.3 mengenai simulasi perhitungan inferensi model), subbab ini mendemonstrasikan secara analitis bagaimana model LightGBM Tuned memproses vektor fitur input x_t (dari hasil ekstraksi manual Subbab 3.6) melalui penelusuran struktur simpul pohon keputusan, mengakumulasi skor margin logit, menghitung transformasi fungsi Sigmoid, dan menerapkan aturan Selective Prediction with Reject Option.

### 3.8.1 Vektor Input Fitur Terpilih

Sistem menerima 1 (satu) sampel vektor fitur observasi baru x_t dengan nilai atribut utama sebagai berikut:
• F56 (SMT_Divergence_Bull) = 1.00
• F44 (DXY_Return_1) = -0.001444
• F4 (FVG_Bull) = 1.00
• F1 (Body_Ratio) = 0.7273
• F58 (Trend_H1_Bull) = 1.00

### 3.8.2 Penelusuran Pohon Keputusan (Decision Tree Traversal)

Formulasi umum akumulasi margin ansambel boosting (Gradient Boosted Trees) dinyatakan sebagai berikut:

(3.4)

Keterangan:
• F_M(x): skor mentah (raw margin logit) setelah seluruh M pohon keputusan diproses
• F_0: bias awal model (skor dasar ansambel / prior log-odds)
• η: laju pembelajaran (learning rate)
• M: total jumlah pohon keputusan dalam model ansambel (M = 300 pada LightGBM Tuned)
• f_m(x): nilai daun keluaran pohon keputusan ke-m untuk vektor fitur input x

Nilai bias awal F_0 bergantung pada konfigurasi dan distribusi kelas pada data pelatihan. Setiap pohon keputusan menghasilkan nilai daun yang ditambahkan secara bertahap pada skor model. Sebagai ilustrasi matematis langkah-demi-langkah, berikut ditunjukkan proses penelusuran tiga pohon keputusan representatif untuk menjelaskan mekanisme agregasi daun:

Dalam proses inferensi klasifikasi biner dengan fungsi objektif logistik pada LightGBM, skor prediksi mentah (raw margin logit) dihitung melalui akumulasi aditif bertahap dari seluruh pohon keputusan yang telah dilatih. Formulasi umum akumulasi margin ansambel dinyatakan sebagai berikut:

## 1. Penelusuran Pohon 1 (Pohon Intermarket & SMT): Simpul Akar (Root): Apakah DXY_Return_1 <= -0.0010? Karena -0.001444 <= -0.0010 bernilai TRUE, telusuri cabang Kiri.
Simpul Internal Kiri: Apakah SMT_Divergence_Bull == 1.0? Karena 1.0 == 1.0 bernilai TRUE, capai Daun 1A.
Nilai Skor Daun 1 (f_1): w_1 = +0.3200.

## 2. Penelusuran Pohon 2 (Pohon Mikrostruktur SMC): Simpul Akar (Root): Apakah FVG_Bull == 1.0? Karena 1.0 == 1.0 bernilai TRUE, telusuri cabang Kiri.
Simpul Internal Kiri: Apakah Body_Ratio > 0.60? Karena 0.7273 > 0.60 bernilai TRUE, capai Daun 2A.
Nilai Skor Daun 2 (f_2): w_2 = +0.2450.

## 3. Penelusuran Pohon 3 (Pohon Konteks Multi-Timeframe): Simpul Akar (Root): Apakah Trend_H1_Bull == 1.0? Karena 1.0 == 1.0 bernilai TRUE, capai Daun 3A.
Nilai Skor Daun 3 (f_3): w_3 = +0.1850.

### 3.8.3 Akumulasi Skor Logit Margin Ansambel

Skor prediksi mentah kontinu (raw margin logit) F(x) dihitung melalui penjumlahan aditif terbobot:

F_3(x) = F_0 + [ η × f_1(x) ] + [ η × f_2(x) ] + [ η × f_3(x) ]
F_3(x) = 0.00 + [ 0.10 × 0.3200 ] + [ 0.10 × 0.2450 ] + [ 0.10 × 0.1850 ]
F_3(x) = 0.00 + 0.0320 + 0.0245 + 0.0185 = +0.0750.

Nilai F_3(x) = +0.0750 tersebut merupakan skor sementara dari ilustrasi tiga pohon keputusan, bukan skor akhir dari keseluruhan model LightGBM Tuned. Model aktual menggunakan seluruh M = 300 pohon keputusan sesuai konfigurasi pelatihan dan menghitung skor akhir margin logit berdasarkan akumulasi seluruh daun pohon yang terbentuk (pada contoh vektor x_t menghasilkan F_total(x) = +0.5250).

Dalam skala ansambel penuh (300 pohon boosting ter-regularisasi), akumulasi total daun menghasilkan skor margin logit akhir sebesar F_total(x) = +0.5250.

### 3.8.4 Transformasi Fungsi Aktivasi Sigmoid

Skor logit F_total(x) = +0.5250 dikonversikan menjadi estimasi probabilitas posterior kontinu P(Y=1 | x) melalui fungsi aktivasi Sigmoid:

P( Y = 1 | x ) = 1 / [ 1 + e^(-0.5250) ] = 1 / [ 1 + 0.591555 ] = 1 / 1.591555 = 0.6283 (62.83%).

Probabilitas komplementer untuk arah sebaliknya (Arah Turun / Bearish) dihitung sebagai:

P( Y = 0 | x ) = 1 - P( Y = 1 | x ) = 1 - 0.6283 = 0.3717 (37.17%).

### 3.8.5 Evaluasi Aturan Prediksi Selektif dengan Reject Option

Mekanisme selective prediction with reject option digunakan untuk menentukan apakah model mengeluarkan prediksi kelas atau menolak memberikan prediksi. Keputusan didasarkan pada probabilitas kelas tertinggi yang dihasilkan model dan ambang keyakinan τ.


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

## 3.9 Metrik Evaluasi Kinerja Model

Kinerja klasifikasi dan kalibrasi probabilitas model dievaluasi secara komprehensif pada data uji out-of-sample (7.450 lilin M15) menggunakan metrik diskriminatif, metrik evaluasi probabilitas, dan metrik prediksi selektif sebagai berikut:

## 1. Confusion Matrix & Metrik Klasifikasi: Menghitung tabulasi silang True Positive, True Negative, False Positive, dan False Negative untuk mengukur Akurasi, Presisi, Recall, dan Macro F1-Score pada ambang klasifikasi 0.50, 0.60, dan 0.65.

## 2. Logarithmic Loss (Log Loss): Mengukur penalti ketidakpastian fungsi probabilitas kontinu.

## 3. Brier Score: Mengukur kuadrat rata-rata kalibrasi deviasi probabilitas terhadap label ground truth.

4. Area Under the ROC Curve (ROC-AUC): Mengukur daya pisah global model pada seluruh spektrum ambang diskriminasi.

5. Normalized Relative Feature Gain: Menghitung distribusi persentase kontribusi split gain dari 65 fitur kanonikal.

6. Leave-One-Domain-Out Ablation: Mengukur penurunan nilai ROC-AUC dan kenaikan Log Loss saat kelompok fitur Intermarket DXY, Struktur Makro, atau Multi-Timeframe dihilangkan satu per satu.

7. Directional Accuracy (DA): Mengukur proporsi ketepatan prediksi arah pergerakan harga terhadap label aktual:

(3.8)

Pada mekanisme selective prediction, proporsi sampel yang diterima dievaluasi melalui metrik Coverage pada ambang keyakinan τ:

(3.9)

Tingkat akurasi spesifik pada subset sampel yang diterima (Selective Accuracy) dirumuskan sebagai berikut:

(3.10)

Keterangan:
• N: total jumlah sampel pada dataset pengujian out-of-sample
• N_accepted(τ): jumlah sampel yang memperoleh keputusan prediksi (tidak di-reject) pada ambang keyakinan τ
• A_τ: himpunan indeks sampel yang diterima pada ambang τ, yaitu A_τ = {i | P_max(x_i) ≥ τ}
• |A_τ|: kardinalitas atau banyaknya elemen dalam himpunan A_τ (|A_τ| = N_accepted(τ))
• 𝟙(·): fungsi indikator bernilai 1 jika kondisi di dalamnya benar dan bernilai 0 jika salah
• ŷ_i: label prediksi arah harga yang diterbitkan model
• y_i: label ground truth arah harga aktual pada sampel ke-i

Selain metrik prediksi selektif di atas, evaluasi kinerja model juga mencakup:
1. Logarithmic Loss (Log Loss): Penalti ketidakpastian probabilitas prediksi terhadap label ground truth:
   LogLoss = - (1/N) ∑ [ y_i ln(p_i) + (1 - y_i) ln(1 - p_i) ]
2. Brier Score: Rata-rata kuadrat deviasi antara estimasi probabilitas p_i dengan label biner y_i:
   Brier = (1/N) ∑ ( p_i - y_i )²
3. Macro F1-Score: Rata-rata harmonis tak terbobot dari F1-score masing-masing kelas guna mengantisipasi ketidakseimbangan kelas:
   MacroF1 = ( F1_0 + F1_1 ) / 2, dengan F1_k = 2 × (Precision_k × Recall_k) / (Precision_k + Recall_k)
4. Area Under the ROC Curve (ROC-AUC): Mengukur daya diskriminasi global model pada seluruh rentang ambang keputusan.
5. Normalized Relative Feature Gain & Leave-One-Domain-Out Ablation: Mengukur persentase penurunan loss yang disumbangkan oleh kelompok fitur kanonikal dan menguji sensitivitas model ketika satu kelompok fitur dihilangkan.

## 3.10 Rancangan Pengujian Sistem

### 3.10.1 Rancangan Pengujian Model Out-of-Sample

Pengujian model out-of-sample dieksekusi secara batch pada partisi data uji independen (7.450 candle M15) guna mengevaluasi generalisasi model pada data yang belum pernah dilihat sama sekali selama proses pelatihan dan validasi.

### 3.10.2 Rancangan Pengujian Blackbox Fungsionalitas Sistem

Pengujian fungsionalitas perangkat lunak dilakukan menggunakan metode Blackbox Testing guna memvalidasi ketepatan alur kerja sistem. Tabel 3.6 menyajikan rancangan butir pengujian blackbox sistem.

Tabel 3.6 Rancangan Pengujian Blackbox Fungsionalitas Sistem


## 3.11 Rancangan Antarmuka Sistem Dashboard Monitoring

Guna memantau aktivitas operasional inferensi model secara real-time, sistem dilengkapi dengan dashboard antarmuka grafis berbasis web (Web Dashboard Monitoring). Antarmuka menyajikan informasi vital bagi pengamat sistem, mencakup: status koneksi live terminal MT5, waktu hitung mundur penutupan candle M15 (candle countdown timer), indikator rezim volatilitas ATR 14 dan ADX 14, grafik gauge probabilitas posterior arah harga P(Up) versus P(Down), status filter ambang batas keyakinan selektif, serta tabel riwayat log keputusan inferensi terakhir secara transparan.

## 3.12 Ringkasan Prosedur Operasional Penelitian

Secara ringkas dan sistematis, keseluruhan prosedur operasional penelitian dilaksanakan melalui 13 langkah ilmiah berikut:

## 1. Mengumpulkan 50.000 candle bar M15 XAUUSD, 10.000 bar H1, 5.000 bar H4, dan 50.000 bar DXY M15 via MetaTrader 5 API.

## 2. Menyelaraskan sumbu waktu intermarket DXY ke XAUUSD menggunakan metode causal forward fill tanpa backward fill.

## 3. Mengalokasikan 305 candle bar awal sebagai warm-up window konvergensi indikator jangka panjang.

4. Merekayasa Master 65 Fitur Kanonikal Multidomain secara deterministik hanya menggunakan closed candle t-1 dan delayed confirmation t-2.

5. Menyusun target biner arah pergerakan harga pada horizon terstandardisasi 75 menit (T+5): Y_t in {0, 1}.

6. Membagi dataset secara kronologis berurutan waktu menjadi 70% data latih (34.785 bar), 15% data validasi (7.450 bar), dan 15% data uji out-of-sample (7.450 bar).

7. Menerapkan pemotongan boundary purging buffer sebesar 10 candle bar pada setiap batas partisi pemisahan data.

8. Melatih model LightGBM Baseline menggunakan konfigurasi default bawaan.

9. Melakukan penyetelan hyperparameter defensif dan regularisasi ketat pada data validasi untuk membangun LightGBM Tuned.

10. Melatih model pembanding benchmark (XGBoost dan Random Forest) pada data latih yang sama.

11. Membekukan bobot model terbaik (v5.2 Frozen Protocol) ke dalam format biner joblib.

12. Mengevaluasi kinerja generalisasi model pada data uji out-of-sample menggunakan ROC-AUC, Log Loss, Brier Score, Precision, Recall, Macro F1-Score, Selective Thresholding, Normalized Feature Gain, dan Leave-One-Domain-Out Ablation.

13. Melakukan pengujian blackbox fungsionalitas sistem serta mendokumentasikan seluruh temuan empiris secara komprehensif.
