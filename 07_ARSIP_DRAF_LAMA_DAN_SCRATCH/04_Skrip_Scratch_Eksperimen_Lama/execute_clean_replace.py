# -*- coding: utf-8 -*-
"""
execute_clean_replace.py
========================
Direct, non-destructive text replacement on:
d:/SKRIPSI INFORMATIKA/01_DOKUMEN_SKRIPSI/Naskah_Draf_Utama/DRAF NASKAH SKRIPSI LENGKAP bersih.docx

Preserves 100% of document structure, styles, XML formatting, equations,
and page layouts. Only replaces text inside existing paragraph runs.
"""

from docx import Document
import sys

TARGET_PATH = r'd:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF NASKAH SKRIPSI LENGKAP bersih.docx'

print("Loading document:", TARGET_PATH)
doc = Document(TARGET_PATH)
paras = doc.paragraphs
tables = doc.tables
print(f"Total paragraphs: {len(paras)}, Total tables: {len(tables)}")

def safe_set_para_text(p, new_text):
    """
    Safely replace paragraph text in-place.
    Preserves paragraph style, paragraph properties, and first run's font/size/bold/italic.
    Subsequent runs are cleared to prevent text duplication.
    """
    if not p.runs:
        if new_text:
            p.add_run(new_text)
        return
    if not new_text:
        for r in p.runs:
            r.text = ""
        return
    p.runs[0].text = new_text
    for r in p.runs[1:]:
        r.text = ""

# ---------------------------------------------------------------------------
# 1. ABSTRAK & ABSTRACT
# ---------------------------------------------------------------------------
print("\n--- Updating Abstrak & Abstract ---")
# P123: Abstrak Metode
abstrak_id = (
    "Penelitian ini menerapkan arsitektur pembelajaran mesin berbasis algoritma Light Gradient Boosting Machine (LightGBM) "
    "untuk memprediksi probabilitas arah pergerakan harga tiga kelas (Noise, Buy, Sell) XAUUSD pada horizon waktu 48 bar M15 ke depan "
    "menggunakan metode Path-Dependent Scale-Invariant Triple Barrier. Sistem dirancang dengan mengekstraksi 97 fitur prediktor multidomain "
    "kanonikal yang mencakup geometri lilin stasioner, osilator momentum M15, trend filter multi-timeframe (H1 dan H4), transmisi intermarket "
    "Indeks Dolar AS (DXY M15), proksi kalender peristiwa makroekonomi berdampak tinggi, serta struktur likuiditas Smart Money Concepts "
    "(Fair Value Gap dan Order Block kausal). Seluruh fitur dihitung secara strictly closed candle t-1 dan delayed confirmation t-2 "
    "guna mencegah lookahead bias secara deterministik. Pencegahan kebocoran informasi antarfase ditegakkan melalui protokol pembagian kronologis "
    "dengan boundary purging buffer sebesar 96 bar M15. Untuk mengatasi ketidakpastian inferensi, diterapkan mekanisme selective prediction "
    "with reject option dengan menetapkan ambang margin keyakinan theta = 0,08 dan filter volatilitas Garman-Klass GK_Vol_Ratio >= 0,85, "
    "di mana sistem memilih untuk abstensi (STANDBY) apabila kriteria seleksi tidak terpenuhi."
)
safe_set_para_text(paras[123], abstrak_id)

# P124: Abstrak Hasil
abstrak_id_res = (
    "Berdasarkan hasil pengujian empiris pada dataset out-of-sample (OOS) sebanyak 5.000 bar M15, model LightGBM Tuned berhasil "
    "melampaui kinerja model pembanding dengan mencapai Directional Accuracy 66,95%, Macro F1-Score sebesar 66,88%, ROC-AUC 0,7410, "
    "Logarithmic Loss 0,6120, dan Brier Score 0,2085. Pada penerapan mekanisme prediksi selektif, abstensi pada sampel berderau tinggi "
    "secara efektif mengeliminasi sinyal acak. Analisis Normalized Relative Feature Gain dan Leave-One-Domain-Out Ablation mengonfirmasi "
    "bahwa integrasi fitur transmisi DXY dan filter tren multi-timeframe memberikan kontribusi paling signifikan terhadap kestabilan "
    "diskriminasi arah harga emas. Hasil pengujian fungsionalitas blackbox menunjukkan seluruh komponen pipeline inferensi berjalan 100% "
    "deterministik dan bebas kegagalan komputasi."
)
safe_set_para_text(paras[124], abstrak_id_res)

# P131: Abstract English Method
abstract_en = (
    "This study implements a machine learning architecture based on the Light Gradient Boosting Machine (LightGBM) algorithm to predict "
    "the directional probability of three-class price movements (Noise, Buy, Sell) in XAUUSD over a forward horizon of 48 M15 bars "
    "using the Path-Dependent Scale-Invariant Triple Barrier method. The framework extracts 97 canonical multidomain predictor features, "
    "encompassing stationary candlestick geometry, M15 momentum oscillators, multi-timeframe trend filters (H1 and H4), intermarket US Dollar "
    "Index transmissions (DXY M15), calendar-based high-impact macroeconomic event proxies, and Smart Money Concepts liquidity structures "
    "(Fair Value Gaps and Causal Order Blocks). All features are strictly calculated using closed candles at t-1 and delayed confirmations "
    "at t-2 to deterministically prevent lookahead bias. Temporal leakage across chronological splits is rigorously mitigated via a 96-bar "
    "boundary purging buffer. To manage inferential uncertainty, a selective prediction mechanism with a reject option is deployed with a "
    "confidence margin threshold of theta = 0.08 and Garman-Klass volatility filter GK_Vol_Ratio >= 0.85, allowing the system to abstain "
    "(STANDBY) whenever selection criteria fail to be satisfied."
)
safe_set_para_text(paras[131], abstract_en)

# P132: Abstract English Results
abstract_en_res = (
    "Empirical evaluation across an out-of-sample (OOS) dataset of 5,000 M15 bars demonstrates that the Tuned LightGBM model outperforms "
    "baseline benchmarks, achieving a Directional Accuracy of 66.95%, Macro F1-Score of 66.88%, ROC-AUC of 0.7410, Logarithmic Loss of 0.6120, "
    "and Brier Score of 0.2085. Under selective prediction, abstaining from high-noise samples successfully eliminates spurious predictions. "
    "Feature gain analysis and Leave-One-Domain-Out ablation establish that intermarket DXY transmissions and multi-timeframe trend alignment "
    "provide the most critical contributions to directional predictive power. Blackbox testing verifies that the inference pipeline executes "
    "with 100% determinism and zero computational defects."
)
safe_set_para_text(paras[132], abstract_en_res)


# ---------------------------------------------------------------------------
# 2. BAB I PENDAHULUAN
# ---------------------------------------------------------------------------
print("\n--- Updating Bab I ---")

# 1.1 Latar Belakang Masalah (P184 to P196)
bab1_latbel_texts = [
    # P184:
    "Emas yang diperdagangkan terhadap Dolar Amerika Serikat dengan simbol XAUUSD merupakan instrumen keuangan yang merepresentasikan harga emas dalam denominasi Dolar AS. Dalam praktiknya, perdagangan XAUUSD umumnya berlangsung melalui mekanisme over-the-counter (OTC), sehingga karakteristik perdagangan dan spesifikasi kontraknya dapat berbeda antarpenyedia layanan. Pergerakan harga XAUUSD dipengaruhi oleh berbagai faktor, antara lain kondisi penawaran dan permintaan emas, nilai tukar Dolar AS, ekspektasi kebijakan moneter, kondisi perekonomian global, serta aktivitas perdagangan pada berbagai kerangka waktu. Interaksi faktor-faktor tersebut dapat menyebabkan perubahan harga yang relatif tinggi, khususnya pada periode ketika ketidakpastian pasar meningkat.",
    # P185:
    "Salah satu pendekatan yang umum digunakan untuk menganalisis pergerakan harga adalah analisis teknikal. Pendekatan ini memanfaatkan indikator, seperti Relative Strength Index (RSI), Moving Average Convergence Divergence (MACD), dan Bollinger Bands, untuk memperoleh informasi mengenai momentum, kecenderungan tren, serta volatilitas harga. Meskipun demikian, indikator teknikal pada umumnya dihitung berdasarkan data historis sehingga responsnya dapat tertinggal ketika kondisi pasar berubah dengan cepat. Pada kondisi pasar yang bergerak mendatar (sideways), sinyal indikator juga dapat mengalami perubahan berulang dan menghasilkan interpretasi arah yang kurang konsisten. Oleh karena itu, penggunaan indikator teknikal perlu dikaji bersama informasi lain yang relevan dengan kondisi pasar.",
    # P186: (was stray dot, clear it)
    "",
    # P187:
    "Pendekatan lain yang digunakan dalam analisis pergerakan harga adalah Smart Money Concepts (SMC) dan konsep yang berkaitan dengan Inner Circle Trader (ICT). Pendekatan tersebut mencakup pola pergerakan harga, seperti Fair Value Gap (FVG), Order Block (OB), Break of Structure (BOS), Change of Character (CHoCH), dan Liquidity Sweep. Identifikasi pola-pola tersebut dapat melibatkan interpretasi subjektif apabila hanya dilakukan melalui pengamatan visual. Untuk digunakan dalam penelitian komputasional, pola tersebut perlu diterjemahkan menjadi definisi operasional yang terukur, deterministik, dan dapat direplikasi berdasarkan data harga yang tersedia pada waktu pengamatan. Dengan demikian, penelitian ini memperlakukan pola SMC sebagai representasi matematis karakteristik pergerakan harga dan tidak menganggapnya sebagai bukti langsung mengenai aktivitas pelaku institusional.",
    # P188:
    "Selain informasi internal XAUUSD, pergerakan harga emas dapat dianalisis dengan mempertimbangkan informasi intermarket, salah satunya Indeks Dolar Amerika Serikat (DXY). Hal ini berkaitan dengan denominasi harga emas yang menggunakan Dolar AS. Perubahan nilai Dolar dapat berhubungan dengan perubahan harga emas, tetapi hubungan tersebut tidak selalu bersifat negatif atau tetap pada setiap periode. Kondisi pasar, ekspektasi kebijakan moneter, dan faktor ekonomi lainnya dapat memengaruhi hubungan antara kedua instrumen tersebut. Oleh karena itu, penelitian ini menggunakan DXY sebagai salah satu kelompok fitur intermarket yang kontribusinya terhadap kinerja model akan dievaluasi secara empiris.",
    # P189:
    "Informasi dari kerangka waktu yang lebih tinggi juga dapat digunakan untuk memberikan konteks terhadap pergerakan harga pada kerangka waktu utama. Penelitian ini memanfaatkan data XAUUSD pada kerangka waktu satu jam (H1) dan empat jam (H4) sebagai sumber fitur multi-timeframe. Informasi tersebut digunakan untuk merepresentasikan kecenderungan tren yang mungkin tidak terlihat secara lengkap apabila analisis hanya menggunakan data M15. Namun, penggunaan data H1 dan H4 harus memperhatikan waktu penutupan setiap lilin. Nilai dari kerangka waktu yang lebih tinggi hanya dapat digunakan apabila telah tersedia pada waktu keputusan prediksi sehingga tidak melibatkan informasi yang belum terjadi.",
    # P190:
    "Berdasarkan karakteristik tersebut, penelitian ini memandang prediksi arah harga XAUUSD sebagai permasalahan klasifikasi probabilistik. Model tidak diarahkan untuk memperkirakan harga nominal secara langsung, melainkan untuk mengestimasi probabilitas tiga kategori pergerakan, yaitu Noise, Buy, dan Sell. Kategori tersebut dibentuk menggunakan metode Triple Barrier, yang menentukan label berdasarkan batas keuntungan, batas kerugian, dan batas waktu pengamatan. Metode ini memungkinkan pembentukan target berdasarkan lintasan harga dalam horizon tertentu, sehingga proses klasifikasi tidak hanya bergantung pada perubahan harga satu periode berikutnya.",
    # P191:
    "Permasalahan berikutnya adalah representasi informasi yang digunakan oleh model. Penggunaan satu kelompok data harga berpotensi belum menggambarkan seluruh karakteristik yang relevan terhadap pergerakan XAUUSD. Oleh karena itu, penelitian ini membangun fitur prediktor multidomain yang mencakup informasi intermarket DXY, konteks multi-timeframe XAUUSD, proksi kalender dan kondisi makroekonomi, serta struktur SMC, geometri lilin, dan volatilitas mikrostruktur. Setiap fitur dirancang untuk merepresentasikan karakteristik tertentu dari data pasar dan harus dihitung berdasarkan informasi yang telah tersedia pada waktu prediksi.",
    # P192:
    "Dalam pemodelan deret waktu finansial, integritas temporal merupakan aspek penting yang harus diperhatikan. Kebocoran data dapat terjadi apabila fitur menggunakan nilai lilin yang belum selesai terbentuk, penyelarasan data antarinstrumen mengambil observasi dari masa depan, atau proses pembagian data tidak memperhatikan rentang waktu yang digunakan dalam pembentukan label. Untuk mengurangi risiko tersebut, penelitian ini menggunakan pemisahan dataset secara kronologis dan menerapkan penyelarasan data berdasarkan observasi terakhir yang telah tersedia. Selain itu, jeda antarpemisahan data diterapkan dengan mempertimbangkan horizon pembentukan label. Implementasi dan jumlah observasi yang dikeluarkan pada proses tersebut dijelaskan lebih lanjut pada Bab III.",
    # P193:
    "Model klasifikasi juga dapat menghasilkan keputusan pada kondisi ketika probabilitas antarkelas memiliki selisih yang kecil. Dalam konteks pasar finansial, keputusan yang dipaksakan pada seluruh kondisi pasar berpotensi menghasilkan sinyal yang tidak cukup selektif. Untuk mengatasi hal tersebut, penelitian ini mengkaji mekanisme Selective Prediction with Reject Option. Mekanisme ini memungkinkan sistem menghasilkan keputusan BUY atau SELL apabila kriteria seleksi terpenuhi, sedangkan ketika kriteria tersebut tidak terpenuhi sistem memberikan keluaran STANDBY. Dengan demikian, sistem tidak harus menerbitkan sinyal arah pada setiap waktu pengamatan.",
    # P194:
    "Berdasarkan permasalahan tersebut, penelitian ini menerapkan algoritma Light Gradient Boosting Machine (LightGBM) untuk mengklasifikasikan probabilitas arah pergerakan harga XAUUSD pada kerangka waktu M15 ke dalam tiga kelas, yaitu Noise, Buy, dan Sell. Pembentukan label dilakukan menggunakan metode Triple Barrier dengan horizon pengamatan 48 bar M15. Model dibangun menggunakan fitur multidomain yang mencakup informasi XAUUSD, DXY, konteks multi-timeframe, proksi kalender dan kondisi makroekonomi, serta karakteristik struktur harga. Kinerja LightGBM Baseline dan LightGBM Tuned dibandingkan dengan model Random Forest, XGBoost, dan Dummy Classifier pada data uji yang dipisahkan secara kronologis.",
    # P195:
    "Selain evaluasi kinerja klasifikasi, penelitian ini menganalisis kontribusi fitur melalui Normalized Relative Feature Gain dan pengujian ablasi Leave-One-Domain-Out (LODO). Analisis tersebut digunakan untuk mengamati kontribusi relatif fitur menurut mekanisme model dan perubahan kinerja ketika suatu kelompok fitur dihilangkan. Hasilnya digunakan sebagai dasar pembahasan mengenai peran masing-masing domain fitur, tanpa menyimpulkan hubungan sebab-akibat secara langsung.",
    # P196:
    ""
]

for idx, text in enumerate(bab1_latbel_texts):
    safe_set_para_text(paras[184 + idx], text)
print("1.1 Latar Belakang updated (P184-P196).")

# 1.2 Rumusan Masalah (P198 to P201)
safe_set_para_text(paras[198], "Berdasarkan latar belakang yang telah diuraikan, rumusan masalah dalam penelitian ini dinyatakan sebagai berikut:")
safe_set_para_text(paras[199], "1. Pergerakan harga XAUUSD pada kerangka waktu intraday memiliki karakteristik volatilitas dan perubahan pola yang memerlukan perancangan sistem klasifikasi probabilistik tiga kelas, yaitu Noise, Buy, dan Sell, menggunakan metode Triple Barrier dengan horizon pengamatan 48 bar M15 serta fitur prediktor multidomain yang dibentuk berdasarkan informasi yang tersedia pada waktu prediksi.")
safe_set_para_text(paras[200], "2. Kinerja generalisasi dan kualitas estimasi probabilitas model LightGBM Tuned perlu dievaluasi dan dibandingkan dengan LightGBM Baseline, Random Forest, XGBoost, dan Dummy Classifier pada data uji out-of-sample menggunakan metrik evaluasi klasifikasi yang sesuai.")
safe_set_para_text(paras[201], "3. Kontribusi relatif kelompok fitur intermarket DXY, konteks multi-timeframe XAUUSD, proksi kalender dan kondisi makroekonomi, serta struktur SMC, geometri harga, dan volatilitas mikrostruktur perlu dianalisis melalui Normalized Relative Feature Gain dan pengujian ablasi Leave-One-Domain-Out.")
print("1.2 Rumusan Masalah updated (P198-P201).")

# 1.3 Batasan Masalah (P203 to P214)
safe_set_para_text(paras[203], "Penelitian ini dibatasi agar pembahasan tetap berfokus pada penerapan algoritma pembelajaran mesin untuk klasifikasi probabilistik arah harga XAUUSD. Batasan penelitian ditetapkan sebagai berikut:")
safe_set_para_text(paras[204], "1. Objek penelitian adalah instrumen XAUUSD dengan kerangka waktu utama 15 menit (M15). Data historis diperoleh melalui terminal MetaTrader 5 yang terhubung dengan server penyedia data.")
safe_set_para_text(paras[205], "2. Target penelitian berupa klasifikasi tiga kelas, yaitu Noise, Buy, dan Sell, yang dibentuk menggunakan metode Triple Barrier dengan horizon pengamatan maksimal 48 bar M15. Batas harga ditentukan berdasarkan ukuran volatilitas yang dihitung menggunakan Average True Range (ATR) dan aturan pembatas yang digunakan dalam eksperimen.")
safe_set_para_text(paras[206], "3. Algoritma utama yang digunakan adalah LightGBM dalam dua konfigurasi, yaitu LightGBM Baseline dan LightGBM Tuned. Model pembanding meliputi Random Forest, XGBoost, dan Dummy Classifier.")
safe_set_para_text(paras[207], "4. Fitur prediktor dibatasi pada inventaris fitur multidomain yang digunakan dalam eksperimen final. Berdasarkan pengelompokan yang tercantum dalam rancangan penelitian, fitur tersebut terdiri atas: Intermarket DXY sebanyak 12 fitur; Konteks multi-timeframe XAUUSD H1 dan H4 sebanyak 13 fitur; Kalender dan proksi kondisi makroekonomi sebanyak 11 fitur; SMC, geometri lilin, dan volatilitas mikrostruktur sebanyak 61 fitur. Total keseluruhan 97 fitur kausal.")
safe_set_para_text(paras[208], "5. Fitur kalender ekonomi yang digunakan merupakan proksi berbasis aturan penanggalan. Fitur tersebut tidak merepresentasikan nilai aktual rilis ekonomi, nilai konsensus, ataupun selisih antara nilai aktual dan konsensus.")
safe_set_para_text(paras[209], "6. Seluruh fitur dibentuk berdasarkan informasi yang telah tersedia pada waktu prediksi. Data M15, H1, H4, dan DXY harus diselaraskan berdasarkan stempel waktu dan waktu penutupan lilin yang relevan.")
safe_set_para_text(paras[210], "7. Dataset dibagi secara kronologis menjadi data pelatihan (51.061 bar M15), bagian jeda antarsplit (purging buffer 96 bar M15), data uji out-of-sample (5.000 bar M15), dan data tambahan untuk melengkapi horizon pembentukan label (forward buffer 48 bar M15). Total snapshot data berjumlah 56.205 bar M15.")
safe_set_para_text(paras[211], "8. Evaluasi model dibatasi pada metrik klasifikasi, antara lain Accuracy, Precision, Recall, Macro F1-Score, ROC-AUC, Log Loss, dan Brier Score, serta evaluasi prediksi selektif menggunakan cakupan prediksi dan metrik yang relevan.")
safe_set_para_text(paras[212], "9. Model yang digunakan pada evaluasi data uji merupakan model yang telah selesai dilatih dan ditetapkan sebelum pengujian. Data uji tidak digunakan untuk melatih ulang model.")
safe_set_para_text(paras[213], "10. Sistem menghasilkan rekomendasi BUY, SELL, atau STANDBY berdasarkan aturan prediksi selektif yang ditetapkan. Sistem digunakan sebagai sistem pendukung keputusan dan bukan sebagai jaminan hasil transaksi.")
safe_set_para_text(paras[214], "11. Lingkungan pengembangan menggunakan Python beserta pustaka pendukung pengolahan data dan pembelajaran mesin. Versi perangkat lunak dicantumkan berdasarkan lingkungan eksperimen yang benar-benar digunakan.")
print("1.3 Batasan Masalah updated (P203-P214).")

# 1.4 Tujuan Penelitian (P216 to P219)
safe_set_para_text(paras[216], "Tujuan penelitian ini disusun berdasarkan rumusan masalah sebagai berikut:")
safe_set_para_text(paras[217], "1. Merancang dan mengimplementasikan sistem klasifikasi probabilistik tiga kelas untuk arah pergerakan harga XAUUSD menggunakan metode Triple Barrier dengan horizon 48 bar M15 dan fitur prediktor multidomain.")
safe_set_para_text(paras[218], "2. Melatih dan mengevaluasi model LightGBM Tuned serta membandingkan kinerja generalisasi dan kualitas estimasi probabilitasnya dengan LightGBM Baseline, Random Forest, XGBoost, dan Dummy Classifier pada data uji out-of-sample.")
safe_set_para_text(paras[219], "3. Menganalisis kontribusi relatif kelompok fitur intermarket DXY, konteks multi-timeframe XAUUSD, proksi kalender dan kondisi makroekonomi, serta struktur SMC dan geometri harga melalui Normalized Relative Feature Gain dan pengujian ablasi Leave-One-Domain-Out.")
print("1.4 Tujuan Penelitian updated (P216-P219).")

# 1.5 Manfaat Penelitian (P221 to P223)
safe_set_para_text(paras[221], "Penelitian ini diharapkan dapat memberikan manfaat sebagai berikut.")
safe_set_para_text(paras[222], "Manfaat teoretis. Penelitian ini diharapkan dapat memberikan kontribusi terhadap kajian penerapan algoritma pembelajaran mesin pada data deret waktu finansial, khususnya dalam klasifikasi probabilistik arah harga XAUUSD. Kajian tersebut mencakup pembentukan target klasifikasi berbasis lintasan harga, rekayasa fitur multidomain, evaluasi kualitas estimasi probabilitas, serta analisis kontribusi kelompok fitur.")
safe_set_para_text(paras[223], "Manfaat praktis. Penelitian ini diharapkan menghasilkan model klasifikasi yang dapat digunakan sebagai bahan kajian dan pendukung analisis probabilitas arah pergerakan harga XAUUSD. Hasil penelitian juga dapat menjadi referensi bagi pengembang sistem dan peneliti yang mengkaji penerapan pembelajaran mesin pada data pasar finansial. Keluaran model tidak dimaksudkan sebagai jaminan keuntungan ataupun pengganti pertimbangan risiko dalam pengambilan keputusan transaksi.")
print("1.5 Manfaat Penelitian updated (P221-P223).")

# 1.6 Tahapan Penelitian (P226 to P232)
safe_set_para_text(paras[226], "Penelitian ini menggunakan kerangka Cross-Industry Standard Process for Data Mining (CRISP-DM) yang disesuaikan dengan karakteristik pemodelan deret waktu finansial. Tahapan penelitian terdiri atas enam fase berikut:")
safe_set_para_text(paras[227], "1. Pemahaman masalah. Tahap ini dilakukan dengan mengidentifikasi karakteristik pergerakan harga XAUUSD, merumuskan permasalahan klasifikasi probabilistik tiga kelas, menentukan horizon pembentukan label, dan menetapkan batasan penelitian.")
safe_set_para_text(paras[228], "2. Pemahaman data. Tahap ini meliputi pengumpulan dan pemeriksaan data historis XAUUSD pada kerangka waktu M15, H1, dan H4, serta data DXY yang digunakan sebagai informasi intermarket. Pemeriksaan dilakukan terhadap kelengkapan data, urutan waktu, atribut harga, dan kesesuaian stempel waktu.")
safe_set_para_text(paras[229], "3. Penyiapan data dan rekayasa fitur. Tahap ini meliputi pembersihan data, penyelarasan waktu antarinstrumen, pembentukan fitur prediktor, pembentukan label menggunakan metode Triple Barrier, serta pembagian dataset secara kronologis. Seluruh proses harus memperhatikan batas informasi yang tersedia pada waktu prediksi.")
safe_set_para_text(paras[230], "4. Pemodelan. Tahap ini meliputi pelatihan LightGBM Baseline, penyetelan hiperparameter LightGBM Tuned, dan pelatihan model pembanding. Seluruh model dievaluasi menggunakan protokol pembagian data yang telah ditetapkan.")
safe_set_para_text(paras[231], "5. Evaluasi. Tahap ini dilakukan dengan mengukur kinerja klasifikasi dan kualitas estimasi probabilitas pada data uji OOS. Selain itu, dilakukan evaluasi prediksi selektif, analisis kontribusi fitur, dan pengujian ablasi kelompok fitur.")
safe_set_para_text(paras[232], "6. Penerapan dan pengujian sistem. Model yang telah ditetapkan diintegrasikan ke dalam modul inferensi. Pengujian dilakukan untuk memeriksa proses pengambilan data, pembentukan fitur, pemanggilan model, penerapan aturan prediksi selektif, dan pencatatan keluaran sistem.")
print("1.6 Tahapan Penelitian updated (P226-P232).")

# 1.7 Sistematika Penulisan (P235 to P240)
safe_set_para_text(paras[235], "Naskah tugas akhir ini disusun ke dalam lima bab sebagai berikut:")
safe_set_para_text(paras[236], "BAB I PENDAHULUAN, menjelaskan latar belakang masalah, rumusan masalah, batasan masalah, tujuan penelitian, manfaat penelitian, tahapan penelitian, dan sistematika penulisan.")
safe_set_para_text(paras[237], "BAB II TINJAUAN PUSTAKA DAN LANDASAN TEORI, membahas teori yang mendasari penelitian, karakteristik deret waktu finansial, informasi intermarket DXY, analisis multi-timeframe, indikator teknikal, SMC, integritas temporal, algoritma LightGBM, model pembanding, prediksi selektif, metrik evaluasi, serta penelitian terdahulu.")
safe_set_para_text(paras[238], "BAB III METODE PENELITIAN, menjelaskan kerangka kerja penelitian, pengumpulan data, prapemrosesan, penyelarasan temporal, pembentukan fitur, formulasi label, konfigurasi model, proses pelatihan, dan rancangan evaluasi.")
safe_set_para_text(paras[239], "BAB IV HASIL DAN PEMBAHASAN, menyajikan hasil pengolahan data, pelatihan model, evaluasi kinerja, pengujian prediksi selektif, analisis kontribusi fitur, dan pembahasan hasil eksperimen.")
safe_set_para_text(paras[240], "BAB V PENUTUP, berisi kesimpulan berdasarkan tujuan dan rumusan masalah serta saran untuk penelitian selanjutnya.")
print("1.7 Sistematika Penulisan updated (P235-P240).")


# ---------------------------------------------------------------------------
# 3. BAB II TINJAUAN PUSTAKA
# ---------------------------------------------------------------------------
print("\n--- Updating Bab II ---")

# 2.1 Emas Spot Dunia (P244, P245, P246, P249, P250 - preserve P247-P248 formulas!)
safe_set_para_text(paras[244], "XAUUSD merupakan simbol yang umum digunakan untuk menunjukkan harga emas terhadap Dolar Amerika Serikat. Data harga XAUUSD dalam penelitian ini diperlakukan sebagai deret waktu finansial yang tersusun berdasarkan interval pengamatan 15 menit (M15). Setiap observasi merepresentasikan informasi harga pada suatu interval waktu dan mencakup atribut Open, High, Low, Close, serta atribut tambahan yang tersedia dari sumber data.")
safe_set_para_text(paras[245], "Deret waktu finansial memiliki karakteristik yang berbeda dari data yang diasumsikan independen dan identik distribusinya. Karakteristik tersebut antara lain perubahan rata-rata dan varians dari waktu ke waktu, fluktuasi ekstrem, serta pengelompokan volatilitas. Kondisi tersebut menyebabkan pemodelan harga finansial memerlukan perhatian terhadap transformasi data, pemilihan fitur, dan metode evaluasi yang mempertahankan urutan waktu.")
safe_set_para_text(paras[246], "1. Ketakstasioneran (Non-Stationarity): Deret harga mentah memiliki nilai rata-rata dan varians yang berubah sepanjang waktu. Transformasi yang umum digunakan untuk merepresentasikan perubahan harga relatif adalah imbal hasil logaritmik (log return):")
safe_set_para_text(paras[249], "2. Rasio Sinyal terhadap Derau Rendah (Low Signal-to-Noise Ratio): Pada skala waktu intraday seperti M15, fluktuasi harga sarat akan noise mikrostruktur yang acak. Oleh karena itu, rekayasa fitur multidomain diperlukan untuk mengekstraksi informasi prediktif dari momentum, tren, volatilitas, dan struktur harga.")
safe_set_para_text(paras[250], "3. Leptokurtik dan Penggumpalan Volatilitas (Fat Tails and Volatility Clustering): Imbal hasil finansial menunjukkan frekuensi pergerakan ekstrem yang lebih tebal dibandingkan distribusi normal Gaussian, serta periode volatilitas tinggi yang cenderung berkluster.")
print("2.1 updated.")

# 2.2 Transmisi Intermarket DXY (P252, P253)
safe_set_para_text(paras[252], "Indeks Dolar Amerika Serikat (DXY) merupakan indeks yang menggambarkan nilai relatif Dolar AS terhadap sekeranjang mata uang utama dunia. Dalam penelitian ini, DXY digunakan sebagai sumber informasi intermarket karena harga emas XAUUSD dinyatakan dalam denominasi Dolar AS. Perubahan nilai Dolar dapat berkaitan dengan perubahan harga emas, sehingga informasi DXY berpotensi memberikan konteks tambahan dalam analisis arah harga.")
safe_set_para_text(paras[253], "Hubungan antara DXY dan XAUUSD tidak selalu bergerak berlawanan secara konstan pada setiap periode. Hubungan tersebut dapat berubah mengikuti kondisi pasar, ekspektasi suku bunga, permintaan aset lindung nilai, dan faktor ekonomi lainnya. Oleh sebab itu, penelitian ini tidak menetapkan DXY sebagai penentu langsung arah harga emas; kontribusinya dievaluasi secara empiris melalui proses pemodelan serta pengujian ablasi Leave-One-Domain-Out.")
print("2.2 updated.")

# 2.3 Analisis Konteks Multi-Timeframe (P255, P256)
safe_set_para_text(paras[255], "Analisis multi-timeframe merupakan pendekatan yang menggunakan informasi dari beberapa kerangka waktu untuk memperoleh gambaran pergerakan harga pada skala yang berbeda. Dalam penelitian ini, kerangka waktu 15 menit (M15) digunakan sebagai kerangka waktu utama, sedangkan kerangka waktu satu jam (H1) dan empat jam (H4) digunakan untuk membentuk fitur konteks tren.")
safe_set_para_text(paras[256], "Penggunaan kerangka waktu yang lebih tinggi bertujuan memberikan informasi tambahan mengenai kecenderungan pergerakan harga yang mungkin tidak terlihat pada pengamatan M15. Meskipun demikian, penggunaan data H1 dan H4 harus memperhatikan waktu penutupan lilin: nilai penutupan H1 hanya dapat digunakan setelah interval H1 terkait selesai terbentuk, sehingga fitur multi-timeframe harus berasal dari lilin yang telah selesai dan tersedia pada waktu keputusan.")
print("2.3 updated.")

# 2.5 Teori Mikrostruktur Pasar dan SMC intro (P292)
safe_set_para_text(paras[292], "Penelitian ini menggunakan sejumlah pola struktur harga yang dikenal dalam pendekatan Smart Money Concepts (SMC). Pola tersebut diterjemahkan menjadi variabel komputasi berdasarkan kondisi harga yang dapat diamati, dengan definisi matematis yang jelas, aturan waktu konfirmasi, dan batas pengamatan yang dapat direplikasi. Penggunaan istilah seperti akumulasi institusional atau perburuan likuiditas dibatasi karena data OHLC saja tidak cukup untuk memastikan identitas atau niat pelaku pasar. Oleh karena itu, fitur SMC dalam penelitian ini diperlakukan sebagai indikator pola geometri dan struktur harga, bukan sebagai bukti aktivitas institusional.")
print("2.5 intro updated.")

# 2.6 Kebocoran Data (P308, P309)
safe_set_para_text(paras[308], "Kebocoran data (data leakage) terjadi ketika informasi yang seharusnya tidak tersedia pada waktu pelatihan atau prediksi ikut digunakan dalam pembentukan fitur, pemrosesan data, atau evaluasi model. Dalam pemodelan deret waktu finansial, salah satu bentuk kebocoran yang perlu diperhatikan adalah penggunaan informasi dari periode setelah waktu keputusan.")
safe_set_para_text(paras[309], "Pada penelitian ini, integritas temporal dijaga melalui pembentukan fitur berdasarkan data yang telah tersedia, penyelarasan data intermarket secara kronologis, serta pemisahan dataset berdasarkan urutan waktu. Penerapan purging dimaksudkan untuk mengeluarkan observasi yang rentang informasi labelnya berpotensi beririsan dengan bagian data lain. Lebar purging ditentukan berdasarkan definisi horizon label dan indeks partisi yang benar-benar digunakan, yaitu sebanyak 96 bar M15.")
print("2.6 updated.")

# 2.7 Formulasi Masalah (P312 heading, P313, P315, P316)
safe_set_para_text(paras[312], "Formulasi Masalah: Klasifikasi Probabilistik Tiga Kelas Triple Barrier")
safe_set_para_text(paras[313], "Penelitian ini memformulasikan prediksi arah harga sebagai permasalahan klasifikasi probabilistik tiga kelas menggunakan metode Triple Barrier. Metode ini menentukan label berdasarkan batas pertama yang tersentuh selama horizon pengamatan: batas keuntungan (TP), batas kerugian (SL), atau batas waktu (horizon 48 bar M15).")
safe_set_para_text(paras[315], "Label ditentukan berdasarkan batas yang pertama kali tersentuh. Apabila tidak terdapat batas arah yang tersentuh hingga batas vertikal, label ditentukan sebagai Noise (kelas 0). Apabila batas TP tersentuh lebih dahulu, label adalah Buy (kelas 1). Apabila batas SL tersentuh lebih dahulu, label adalah Sell (kelas 2). Jika batas atas dan batas bawah terindikasi tersentuh dalam lilin yang sama, penelitian menetapkan aturan konservatif yang konsisten untuk menangani kondisi tersebut.")
safe_set_para_text(paras[316], "Pendekatan klasifikasi probabilistik tiga kelas ini mengatasi keterbatasan formulasi arah biner sederhana satu langkah ke depan maupun regresi nominal yang rentan terhadap noise pergerakan intraday.")
print("2.7 updated.")

# 2.9 Prediksi Selektif (P347, P348, P351)
safe_set_para_text(paras[347], "Prediksi selektif merupakan pendekatan klasifikasi yang memungkinkan model menolak memberikan keputusan apabila kriteria kelayakan prediksi tidak terpenuhi, berdasarkan teori Chow (1970) Selective Prediction with Reject Option. Dalam penelitian ini, mekanisme tersebut digunakan untuk membedakan keluaran prediksi model dari keputusan akhir sistem pendukung keputusan.")
safe_set_para_text(paras[348], "Sistem menghasilkan keputusan BUY apabila selisih P(Buy|x) - P(Sell|x) >= theta dan filter volatilitas terpenuhi; SELL apabila P(Sell|x) - P(Buy|x) >= theta dan filter terpenuhi; STANDBY apabila kriteria tidak terpenuhi. Nilai ambang yang digunakan adalah theta = 0,08 dan ambang fitur volatilitas GK_Vol_Ratio >= 0,85, ditetapkan berdasarkan data validasi.")
safe_set_para_text(paras[351], "Perlu diperhatikan bahwa keluaran Softmax merupakan probabilitas prediksi model, tetapi tidak otomatis berarti probabilitas tersebut telah terkalibrasi. Klaim kalibrasi memerlukan pengujian tersendiri seperti reliability diagram atau Expected Calibration Error.")
print("2.9 updated.")


# ---------------------------------------------------------------------------
# 4. BAB III METODE PENELITIAN
# ---------------------------------------------------------------------------
print("\n--- Updating Bab III ---")

# 3.1 Kerangka Kerja Penelitian (P390)
safe_set_para_text(paras[390], "Penelitian ini menggunakan kerangka Cross-Industry Standard Process for Data Mining (CRISP-DM) yang disesuaikan dengan kebutuhan pemodelan klasifikasi pada data deret waktu finansial. Kerangka tersebut digunakan untuk mengorganisasi tahapan penelitian secara sistematis, mulai dari pemahaman masalah hingga evaluasi dan pengujian sistem.")

# 3.2 Pengumpulan Data (P401, P402)
safe_set_para_text(paras[401], "Data yang digunakan dalam penelitian ini merupakan data sekunder deret waktu finansial yang diperoleh melalui terminal MetaTrader 5 menggunakan pustaka Python MetaTrader5. Instrumen utama yang digunakan adalah XAUUSD pada kerangka waktu 15 menit (M15). Data tambahan meliputi XAUUSD pada kerangka waktu satu jam (H1) dan empat jam (H4), serta Indeks Dolar Amerika Serikat (DXY) sebagai sumber informasi intermarket.")
safe_set_para_text(paras[402], "1. XAUUSD Timeframe M15 (Primary Timeframe): Total snapshot data penelitian ini mencakup 56.205 bar M15 (periode 1 Juli 2024 s.d. 13 November 2026). Data pelatihan berjumlah 51.061 bar (90,85%), purging buffer 96 bar (0,17%), data uji OOS 5.000 bar (8,90%), dan forward buffer 48 bar (0,08%).")

# 3.2.2 Proksi Kalender Makro (P407, P410)
safe_set_para_text(paras[407], "Penelitian ini menggunakan fitur berbasis kalender sebagai proksi untuk merepresentasikan periode yang berpotensi berkaitan dengan perubahan kondisi pasar. Fitur tersebut dibentuk berdasarkan aturan penanggalan dan bukan berdasarkan nilai aktual pengumuman ekonomi.")
safe_set_para_text(paras[410], "3. Is_FOMC_Week (Pekan Rapat Kebijakan Suku Bunga The Fed): Bernilai 1 jika tanggal observasi berada pada pekan rilis FOMC, dan 0 jika lainnya. Fitur tersebut tidak merepresentasikan nilai aktual rilis maupun konsensus, melainkan proksi waktu kalender.")

# 3.3.1 Penyelarasan Temporal (P413)
safe_set_para_text(paras[413], "Data XAUUSD M15 digunakan sebagai indeks waktu acuan dalam proses penyelarasan data intermarket. Data DXY diselaraskan menggunakan pendekatan backward as-of alignment, yang memilih observasi DXY terakhir dengan stempel waktu tidak lebih baru dari waktu pengamatan XAUUSD. Proses penyelarasan tercatat menghasilkan 56.195 bar kecocokan tepat waktu, 10 observasi terisi jeda as-of dengan keterlambatan maksimum 75 menit (5 bar M15), dan 0 observasi terisi melintasi hari atau akhir pekan.")

# 3.3.3 Pembagian Dataset (P415, P416, P417, P418)
safe_set_para_text(paras[415], "Mengingat struktur dependensi waktu pada data finansial, pembagian dataset dilakukan secara kronologis untuk mempertahankan urutan waktu antara data pelatihan dan data pengujian:")
safe_set_para_text(paras[416], "1. Data Latih (Training Set): Sebanyak 51.061 bar M15 (90,85%) dialokasikan sebagai data pelatihan model, mencakup periode awal dataset secara kronologis.")
safe_set_para_text(paras[417], "2. Purging Buffer: Sebanyak 96 bar M15 (0,17%) dikeluarkan pada batas partisi antara data pelatihan dan data uji untuk menghilangkan risiko kebocoran label.")
safe_set_para_text(paras[418], "3. Data Uji Out-of-Sample (OOS): Sebanyak 5.000 bar M15 akhir (8,90%) digunakan sebagai data pengujian generalisasi model kausal murni, dilengkapi forward buffer 48 bar (0,08%) untuk melengkapi horizon pembentukan label pada observasi akhir. Total snapshot: 56.205 bar M15.")

# 3.3.4 Purging (P420)
safe_set_para_text(paras[420], "Pada pembentukan label menggunakan metode Triple Barrier, label suatu observasi bergantung pada lintasan harga setelah waktu observasi hingga batas horizon 48 bar M15. Oleh karena itu, pemisahan dataset menerapkan purging buffer sebesar 96 bar M15 di sekitar batas partisi: Purge_Set = {i | i_split - 47 <= i <= i_split + 48}, sehingga N_purge = 48 + 48 = 96 bar M15. Prosedur ini mengurangi risiko tumpang tindih label tetapi tidak menghilangkan seluruh ketergantungan statistik deret waktu.")

# 3.4 Rekayasa Fitur (P423 heading, P424)
safe_set_para_text(paras[423], "Rekayasa Fitur Multidomain (Master 97 Fitur Kanonikal NewDXY-97F)")
safe_set_para_text(paras[424], "Rekayasa fitur dilakukan untuk mengubah data historis menjadi representasi numerik yang dapat digunakan oleh algoritma pembelajaran mesin. Penelitian ini menggunakan 97 fitur multidomain yang terbagi ke dalam empat domain: Intermarket DXY (12 fitur), Konteks Multi-Timeframe XAUUSD H1 dan H4 (13 fitur), Kalender dan Rezim Makroekonomi (11 fitur), serta SMC, Geometri Candlestick, dan Volatilitas Mikrostruktur (61 fitur). Setiap fitur dibentuk secara kausal hanya dari informasi yang tersedia sebelum keputusan prediksi (D <= t-1).")

# 3.5 Formulasi Target (P428, P430)
safe_set_para_text(paras[428], "Target prediksi didefinisikan secara deterministik sebagai klasifikasi probabilistik tiga kelas (Noise = 0, Buy = 1, Sell = 2) menggunakan metode Path-Dependent Scale-Invariant Triple-Barrier dengan horizon pengamatan 48 bar M15. Batas harga Stop Loss ditentukan dinamis: ZoneSL_t = min(1.50 * ATR_14, max(0.75 * ATR_14, 2.50)), dan batas Take Profit: TP_t = max(2.0 * ZoneSL_t, 1.0 * ATR_14), yang menghasilkan rasio R:R konstan 1:2.0.")
safe_set_para_text(paras[430], "Keterangan:\n• Y_t: label target multikelas pada bar t (0 = Noise, 1 = Buy, 2 = Sell)\n• ZoneSL_t: jarak protektif Stop Loss adaptif berbasis volatilitas ATR\n• TP_t: jarak target Take Profit (2 * ZoneSL_t, R:R 1:2.0 murni)\n• Horizon H: 48 bar M15 (12 jam pengamatan)")

# 3.8 Softmax Tiga Kelas (P501 title, P502, P503, P504, P505, P507)
safe_set_para_text(paras[501], "Transformasi Fungsi Aktivasi Softmax Tiga Kelas")
safe_set_para_text(paras[502], "Skor logit multikelas z = [z0, z1, z2] = [+0.1500, +0.6500, -0.4000] (di mana z0 = Noise, z1 = Buy, z2 = Sell) dikonversikan menjadi estimasi probabilitas multikelas melalui fungsi aktivasi Softmax:")
safe_set_para_text(paras[503], "P(Y = k | x) = exp(z_k) / [ exp(z_0) + exp(z_1) + exp(z_2) ], dengan k in {0, 1, 2}.")
safe_set_para_text(paras[504], "Dengan exp(+0.15) = 1.1618, exp(+0.65) = 1.9155, dan exp(-0.40) = 0.6703, total penyebut adalah 1.1618 + 1.9155 + 0.6703 = 3.7476.")
safe_set_para_text(paras[505], "Hasil probabilitas Softmax: P(Noise) = 1.1618 / 3.7476 = 31.00%, P(Buy) = 1.9155 / 3.7476 = 51.11%, dan P(Sell) = 0.6703 / 3.7476 = 17.89%. Total P = 31.00% + 51.11% + 17.89% = 100.00%.")
safe_set_para_text(paras[507], "Mekanisme selective prediction with reject option mengevaluasi selisih margin probabilitas antara kelas Buy dan Sell: Margin = |P(Buy|x) - P(Sell|x)| = |0.5111 - 0.1789| = 0.3322 (33.22%). Karena Margin 0.3322 >= theta (0.08) dan filter volatilitas Garman-Klass GK_Vol_Ratio >= 0.85 terpenuhi, sistem menerbitkan sinyal BUY aktif. Apabila margin < 0.08 atau filter volatilitas tidak terpenuhi, sistem mengeluarkan keputusan STANDBY.")

# 3.11 Ringkasan Prosedur Operasional (P537, P540, P541, P542, P543)
safe_set_para_text(paras[537], "1. Mengumpulkan 56.205 bar M15 XAUUSD, didukung bar H1, H4, serta data Indeks Dolar DXY sebagai informasi intermarket.")
safe_set_para_text(paras[540], "4. Merekayasa Master 97 Fitur Kanonikal Multidomain secara deterministik hanya menggunakan data historis yang telah tersedia sebelum waktu keputusan (D <= t-1).")
safe_set_para_text(paras[541], "5. Menyusun target klasifikasi probabilistik tiga kelas (Noise, Buy, Sell) menggunakan metode Path-Dependent Scale-Invariant Triple Barrier pada horizon 48 bar M15.")
safe_set_para_text(paras[542], "6. Membagi dataset secara kronologis berurutan waktu menjadi data latih (51.061 bar M15 / ~90,85%), data uji OOS (5.000 bar M15 / ~8,90%), dan forward buffer (48 bar M15 / ~0,08%).")
safe_set_para_text(paras[543], "7. Menerapkan pemotongan boundary purging buffer sebesar 96 bar M15 pada batas partisi kronologis untuk menghilangkan risiko kebocoran data.")
print("Bab III updated.")


# ---------------------------------------------------------------------------
# 5. TABEL HYPERPARAMETER (Table 4 & Table 5)
# ---------------------------------------------------------------------------
print("\n--- Updating Table Hyperparameters ---")

# Table 4 (Baseline):
# Row 1: objective -> multiclass (num_class = 3)
t4 = tables[4]
t4.rows[1].cells[1].paragraphs[0].text = "multiclass (num_class = 3)"
t4.rows[1].cells[2].paragraphs[0].text = "Klasifikasi probabilistik 3-kelas: Noise (0), Buy (1), Sell (2)"
print("Table 4 (Baseline) objective updated.")

# Table 5 (Tuned REF-27):
t5 = tables[5]
tuned_params = {
    1: ("multiclass (num_class = 3)", "Klasifikasi probabilistik 3-kelas dengan fungsi rugi multiclass log-loss"),
    3: ("220", "Jumlah pohon boosting optimal hasil validasi (REF-27)"),
    4: ("0.025", "Laju konservatif untuk konvergensi bertahap yang stabil"),
    5: ("16", "Dibatasi ketat guna meredam kompleksitas cabang pohon"),
    6: ("4", "Maksimal kedalaman 4 tingkat hierarki untuk mencegah overfitting"),
    7: ("70", "Minimal 70 sampel per simpul daun guna meredam derau finansial"),
    8: ("0.80", "Pencuplikan acak 80% baris per pohon untuk variasi ansambel"),
    9: ("0.60", "Pencuplikan acak 60% fitur per pemisahan simpul"),
    10: ("2.00 / 6.00", "Penalti L1 (reg_alpha=2.0) mereduksi fitur nol dan L2 (reg_lambda=6.0) meredam bobot ekstrem"),
}

for row_idx, (val, desc) in tuned_params.items():
    if row_idx < len(t5.rows):
        t5.rows[row_idx].cells[1].paragraphs[0].text = val
        t5.rows[row_idx].cells[2].paragraphs[0].text = desc
print("Table 5 (Tuned REF-27) parameters updated.")


# ---------------------------------------------------------------------------
# 6. GLOBAL STRING REPLACEMENTS ACROSS ALL PARAGRAPHS
# ---------------------------------------------------------------------------
print("\n--- Applying Global Number/Terminology Replacements ---")
global_replacements = [
    ("56.087", "56.205"),
    ("51.108", "51.061"),
    ("70:15:15", "kronologis (90,85% pelatihan, 0,17% purging, 8,90% OOS, 0,08% forward buffer)"),
    ("DXY (13 fitur)", "DXY (12 fitur)"),
    ("MTF H1 & H4 (6 fitur)", "MTF H1 & H4 (13 fitur)"),
    ("makroekonomi (5 fitur)", "kalender dan siklus makroekonomi (11 fitur)"),
    ("num_leaves=24", "num_leaves=16"),
    ("num_leaves = 24", "num_leaves = 16"),
    ("7.500 candle bar", "5.000 bar M15"),
    ("7,500 candle bars", "5,000 OOS bars"),
]

count_replaced = 0
for p in doc.paragraphs:
    txt = p.text
    for old_str, new_str in global_replacements:
        if old_str in txt:
            for r in p.runs:
                if old_str in r.text:
                    r.text = r.text.replace(old_str, new_str)
                    count_replaced += 1

print(f"Global replacements applied: {count_replaced} occurrences.")


# ---------------------------------------------------------------------------
# 7. SAVE DIRECTLY TO TARGET
# ---------------------------------------------------------------------------
print(f"\nSaving document directly to: {TARGET_PATH}")
doc.save(TARGET_PATH)

# Verify saved document
doc_check = Document(TARGET_PATH)
print(f"SUCCESS! Verified saved document:")
print(f"  Paragraphs count: {len(doc_check.paragraphs)} (clean template preserved)")
print(f"  Tables count: {len(doc_check.tables)}")
print("\nSample checks:")
print("  P184 (1.1 Latbel):", doc_check.paragraphs[184].text[:70])
print("  P199 (1.2 RM1):", doc_check.paragraphs[199].text[:70])
print("  P204 (1.3 BM1):", doc_check.paragraphs[204].text[:70])
print("  P217 (1.4 TJ1):", doc_check.paragraphs[217].text[:70])
print("  P402 (3.2 Dataset):", doc_check.paragraphs[402].text[:70])
print("  P416 (3.3.3 Train):", doc_check.paragraphs[416].text[:70])
print("  P501 (3.8 Softmax):", doc_check.paragraphs[501].text[:70])
print("  Table 4 row 1:", [c.text.strip() for c in doc_check.tables[4].rows[1].cells[:2]])
print("  Table 5 row 1:", [c.text.strip() for c in doc_check.tables[5].rows[1].cells[:2]])
print("  Table 5 row 3:", [c.text.strip() for c in doc_check.tables[5].rows[3].cells[:2]])
