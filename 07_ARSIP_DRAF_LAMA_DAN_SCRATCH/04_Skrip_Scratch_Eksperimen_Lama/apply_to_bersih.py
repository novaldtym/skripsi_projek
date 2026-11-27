r"""
apply_to_bersih.py
==================
Apply auditor text replacements to the CLEAN template:
  d:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF NASKAH SKRIPSI LENGKAP bersih.docx

Mapping (from scan of bersih.docx):
  P182: Heading 1 PENDAHULUAN
  P183: Heading 2 Latar Belakang
  P184-P196: Body latbel
  P197: Heading 2 Rumusan Masalah
  P198-P201: Body rumusan
  P202: Heading 2 Batasan Masalah
  P203-P214: Body batasan
  P215: Heading 2 Tujuan
  P216-P219: Body tujuan
  P220: Heading 2 Manfaat
  P221-P223: Body manfaat
  P225: Heading 2 Tahapan
  P226-P232: Body tahapan
  P234: Heading 2 Sistematika
  P235-P240: Body sistematika

  Bab II (approximate):
  P241: Heading 1 TINJAUAN PUSTAKA
  P242: Heading 2 2.1
  P243-...: body 2.1
  etc.

Strategy: use find_para_by_text_start to locate headings, then replace body ranges.
r"""

from docx import Document
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

SOURCE = r'd:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF NASKAH SKRIPSI LENGKAP bersih.docx'

doc = Document(SOURCE)
paras = doc.paragraphs
print(f"Loaded: {len(paras)} paragraphs, {len(doc.tables)} tables")

# ---------------------------------------------------------------------------
def safe_set_para_text(p, new_text):
    r"""Replace text in paragraph, preserve first run's font formatting.r"""
    if not new_text.strip():
        return
    runs = p.runs
    saved = {}
    if runs:
        r0 = runs[0]
        saved['bold'] = r0.bold
        saved['italic'] = r0.italic
        saved['font_name'] = r0.font.name
        saved['font_size'] = r0.font.size
    p_elem = p._element
    for r in p_elem.findall(qn('w:r')):
        p_elem.remove(r)
    new_r = OxmlElement('w:r')
    if saved:
        rPr = OxmlElement('w:rPr')
        if saved.get('font_name'):
            rFonts = OxmlElement('w:rFonts')
            rFonts.set(qn('w:ascii'), saved['font_name'])
            rFonts.set(qn('w:hAnsi'), saved['font_name'])
            rPr.append(rFonts)
        if saved.get('font_size'):
            try:
                sz = OxmlElement('w:sz')
                sz.set(qn('w:val'), str(int(saved['font_size'].pt * 2)))
                rPr.append(sz)
            except: pass
        if len(rPr):
            new_r.insert(0, rPr)
    t = OxmlElement('w:t')
    t.text = new_text
    t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
    new_r.append(t)
    p_elem.append(new_r)

def find_heading(paras, text_fragment, start_from=0):
    r"""Find paragraph index with style Heading X containing text_fragment.r"""
    for i in range(start_from, len(paras)):
        if 'Heading' in paras[i].style.name and text_fragment in paras[i].text:
            return i
    return -1

def find_para_start(paras, text_start, start_from=0):
    for i in range(start_from, len(paras)):
        if paras[i].text.strip().startswith(text_start):
            return i
    return -1

def find_para_containing(paras, fragment, start_from=0):
    for i in range(start_from, len(paras)):
        if fragment in paras[i].text:
            return i
    return -1

def replace_range(paras, start_idx, end_idx, new_texts):
    r"""Replace paragraphs [start_idx..end_idx] with new_texts. Never insert/delete.r"""
    para_count = end_idx - start_idx + 1
    text_count = len(new_texts)
    for offset in range(para_count):
        pi = start_idx + offset
        if offset < text_count:
            safe_set_para_text(paras[pi], new_texts[offset])
        else:
            safe_set_para_text(paras[pi], "")
    if text_count > para_count:
        overflow = " ".join(new_texts[para_count:])
        last = paras[end_idx].text
        safe_set_para_text(paras[end_idx], last + " " + overflow)

# ---------------------------------------------------------------------------
# AUDITOR TEXTS
# ---------------------------------------------------------------------------

BAB1_LATBEL = [
    "Emas yang diperdagangkan terhadap Dolar Amerika Serikat dengan simbol XAUUSD merupakan instrumen keuangan yang merepresentasikan harga emas dalam denominasi Dolar AS. Dalam praktiknya, perdagangan XAUUSD umumnya berlangsung melalui mekanisme over-the-counter (OTC), sehingga karakteristik perdagangan dan spesifikasi kontraknya dapat berbeda antarpenyedia layanan. Pergerakan harga XAUUSD dipengaruhi oleh berbagai faktor, antara lain kondisi penawaran dan permintaan emas, nilai tukar Dolar AS, ekspektasi kebijakan moneter, kondisi perekonomian global, serta aktivitas perdagangan pada berbagai kerangka waktu. Interaksi faktor-faktor tersebut dapat menyebabkan perubahan harga yang relatif tinggi, khususnya pada periode ketika ketidakpastian pasar meningkat.",
    "Salah satu pendekatan yang umum digunakan untuk menganalisis pergerakan harga adalah analisis teknikal. Pendekatan ini memanfaatkan indikator, seperti Relative Strength Index (RSI), Moving Average Convergence Divergence (MACD), dan Bollinger Bands, untuk memperoleh informasi mengenai momentum, kecenderungan tren, serta volatilitas harga. Meskipun demikian, indikator teknikal pada umumnya dihitung berdasarkan data historis sehingga responsnya dapat tertinggal ketika kondisi pasar berubah dengan cepat. Pada kondisi pasar yang bergerak mendatar (sideways), sinyal indikator juga dapat mengalami perubahan berulang dan menghasilkan interpretasi arah yang kurang konsisten. Oleh karena itu, penggunaan indikator teknikal perlu dikaji bersama informasi lain yang relevan dengan kondisi pasar.",
    "Pendekatan lain yang digunakan dalam analisis pergerakan harga adalah Smart Money Concepts (SMC) dan konsep yang berkaitan dengan Inner Circle Trader (ICT). Pendekatan tersebut mencakup pola pergerakan harga, seperti Fair Value Gap (FVG), Order Block (OB), Break of Structure (BOS), Change of Character (CHoCH), dan Liquidity Sweep. Identifikasi pola-pola tersebut dapat melibatkan interpretasi subjektif apabila hanya dilakukan melalui pengamatan visual. Untuk digunakan dalam penelitian komputasional, pola tersebut perlu diterjemahkan menjadi definisi operasional yang terukur, deterministik, dan dapat direplikasi berdasarkan data harga yang tersedia pada waktu pengamatan. Dengan demikian, penelitian ini memperlakukan pola SMC sebagai representasi matematis karakteristik pergerakan harga dan tidak menganggapnya sebagai bukti langsung mengenai aktivitas pelaku institusional.",
    "Selain informasi internal XAUUSD, pergerakan harga emas dapat dianalisis dengan mempertimbangkan informasi intermarket, salah satunya Indeks Dolar Amerika Serikat (DXY). Hal ini berkaitan dengan denominasi harga emas yang menggunakan Dolar AS. Perubahan nilai Dolar dapat berhubungan dengan perubahan harga emas, tetapi hubungan tersebut tidak selalu bersifat negatif atau tetap pada setiap periode. Kondisi pasar, ekspektasi kebijakan moneter, dan faktor ekonomi lainnya dapat memengaruhi hubungan antara kedua instrumen tersebut. Oleh karena itu, penelitian ini menggunakan DXY sebagai salah satu kelompok fitur intermarket yang kontribusinya terhadap kinerja model akan dievaluasi secara empiris.",
    "Informasi dari kerangka waktu yang lebih tinggi juga dapat digunakan untuk memberikan konteks terhadap pergerakan harga pada kerangka waktu utama. Penelitian ini memanfaatkan data XAUUSD pada kerangka waktu satu jam (H1) dan empat jam (H4) sebagai sumber fitur multi-timeframe. Informasi tersebut digunakan untuk merepresentasikan kecenderungan tren yang mungkin tidak terlihat secara lengkap apabila analisis hanya menggunakan data M15. Namun, penggunaan data H1 dan H4 harus memperhatikan waktu penutupan setiap lilin. Nilai dari kerangka waktu yang lebih tinggi hanya dapat digunakan apabila telah tersedia pada waktu keputusan prediksi sehingga tidak melibatkan informasi yang belum terjadi.",
    "Berdasarkan karakteristik tersebut, penelitian ini memandang prediksi arah harga XAUUSD sebagai permasalahan klasifikasi probabilistik. Model tidak diarahkan untuk memperkirakan harga nominal secara langsung, melainkan untuk mengestimasi probabilitas tiga kategori pergerakan, yaitu Noise, Buy, dan Sell. Kategori tersebut dibentuk menggunakan metode Triple Barrier, yang menentukan label berdasarkan batas keuntungan, batas kerugian, dan batas waktu pengamatan. Metode ini memungkinkan pembentukan target berdasarkan lintasan harga dalam horizon tertentu, sehingga proses klasifikasi tidak hanya bergantung pada perubahan harga satu periode berikutnya.",
    "Permasalahan berikutnya adalah representasi informasi yang digunakan oleh model. Penggunaan satu kelompok data harga berpotensi belum menggambarkan seluruh karakteristik yang relevan terhadap pergerakan XAUUSD. Oleh karena itu, penelitian ini membangun fitur prediktor multidomain yang mencakup informasi intermarket DXY, konteks multi-timeframe XAUUSD, proksi kalender dan kondisi makroekonomi, serta struktur SMC, geometri lilin, dan volatilitas mikrostruktur. Setiap fitur dirancang untuk merepresentasikan karakteristik tertentu dari data pasar dan harus dihitung berdasarkan informasi yang telah tersedia pada waktu prediksi.",
    "Dalam pemodelan deret waktu finansial, integritas temporal merupakan aspek penting yang harus diperhatikan. Kebocoran data dapat terjadi apabila fitur menggunakan nilai lilin yang belum selesai terbentuk, penyelarasan data antarinstrumen mengambil observasi dari masa depan, atau proses pembagian data tidak memperhatikan rentang waktu yang digunakan dalam pembentukan label. Untuk mengurangi risiko tersebut, penelitian ini menggunakan pemisahan dataset secara kronologis dan menerapkan penyelarasan data berdasarkan observasi terakhir yang telah tersedia. Selain itu, jeda antarpemisahan data diterapkan dengan mempertimbangkan horizon pembentukan label. Implementasi dan jumlah observasi yang dikeluarkan pada proses tersebut dijelaskan lebih lanjut pada Bab III.",
    "Model klasifikasi juga dapat menghasilkan keputusan pada kondisi ketika probabilitas antarkelas memiliki selisih yang kecil. Dalam konteks pasar finansial, keputusan yang dipaksakan pada seluruh kondisi pasar berpotensi menghasilkan sinyal yang tidak cukup selektif. Untuk mengatasi hal tersebut, penelitian ini mengkaji mekanisme Selective Prediction with Reject Option. Mekanisme ini memungkinkan sistem menghasilkan keputusan BUY atau SELL apabila kriteria seleksi terpenuhi, sedangkan ketika kriteria tersebut tidak terpenuhi sistem memberikan keluaran STANDBY. Dengan demikian, sistem tidak harus menerbitkan sinyal arah pada setiap waktu pengamatan.",
    "Berdasarkan permasalahan tersebut, penelitian ini menerapkan algoritma Light Gradient Boosting Machine (LightGBM) untuk mengklasifikasikan probabilitas arah pergerakan harga XAUUSD pada kerangka waktu M15 ke dalam tiga kelas, yaitu Noise, Buy, dan Sell. Pembentukan label dilakukan menggunakan metode Triple Barrier dengan horizon pengamatan 48 bar M15. Model dibangun menggunakan fitur multidomain yang mencakup informasi XAUUSD, DXY, konteks multi-timeframe, proksi kalender dan kondisi makroekonomi, serta karakteristik struktur harga. Kinerja LightGBM Baseline dan LightGBM Tuned dibandingkan dengan model Random Forest, XGBoost, dan Dummy Classifier pada data uji yang dipisahkan secara kronologis.",
    "Selain evaluasi kinerja klasifikasi, penelitian ini menganalisis kontribusi fitur melalui Normalized Relative Feature Gain dan pengujian ablasi Leave-One-Domain-Out (LODO). Analisis tersebut digunakan untuk mengamati kontribusi relatif fitur menurut mekanisme model dan perubahan kinerja ketika suatu kelompok fitur dihilangkan. Hasilnya digunakan sebagai dasar pembahasan mengenai peran masing-masing domain fitur, tanpa menyimpulkan hubungan sebab-akibat secara langsung.",
]

BAB1_RUMUSAN = [
    "Berdasarkan latar belakang yang telah diuraikan, rumusan masalah dalam penelitian ini dinyatakan sebagai berikut:",
    "1. Pergerakan harga XAUUSD pada kerangka waktu intraday memiliki karakteristik volatilitas dan perubahan pola yang memerlukan perancangan sistem klasifikasi probabilistik tiga kelas, yaitu Noise, Buy, dan Sell, menggunakan metode Triple Barrier dengan horizon pengamatan 48 bar M15 serta fitur prediktor multidomain yang dibentuk berdasarkan informasi yang tersedia pada waktu prediksi.",
    "2. Kinerja generalisasi dan kualitas estimasi probabilitas model LightGBM Tuned perlu dievaluasi dan dibandingkan dengan LightGBM Baseline, Random Forest, XGBoost, dan Dummy Classifier pada data uji out-of-sample menggunakan metrik evaluasi klasifikasi yang sesuai.",
    "3. Kontribusi relatif kelompok fitur intermarket DXY, konteks multi-timeframe XAUUSD, proksi kalender dan kondisi makroekonomi, serta struktur SMC, geometri harga, dan volatilitas mikrostruktur perlu dianalisis melalui Normalized Relative Feature Gain dan pengujian ablasi Leave-One-Domain-Out.",
]

BAB1_BATASAN = [
    "Penelitian ini dibatasi agar pembahasan tetap berfokus pada penerapan algoritma pembelajaran mesin untuk klasifikasi probabilistik arah harga XAUUSD. Batasan penelitian ditetapkan sebagai berikut:",
    "Objek penelitian adalah instrumen XAUUSD dengan kerangka waktu utama 15 menit (M15). Data historis diperoleh melalui terminal MetaTrader 5 yang terhubung dengan server penyedia data.",
    "Target penelitian berupa klasifikasi tiga kelas, yaitu Noise, Buy, dan Sell, yang dibentuk menggunakan metode Triple Barrier dengan horizon pengamatan maksimal 48 bar M15. Batas harga ditentukan berdasarkan ukuran volatilitas yang dihitung menggunakan Average True Range (ATR) dan aturan pembatas yang digunakan dalam eksperimen.",
    "Algoritma utama yang digunakan adalah LightGBM dalam dua konfigurasi, yaitu LightGBM Baseline dan LightGBM Tuned. Model pembanding meliputi Random Forest, XGBoost, dan Dummy Classifier.",
    "Fitur prediktor dibatasi pada inventaris fitur multidomain yang digunakan dalam eksperimen final. Berdasarkan pengelompokan yang tercantum dalam rancangan penelitian, fitur tersebut terdiri atas: Intermarket DXY sebanyak 12 fitur; Konteks multi-timeframe XAUUSD H1 dan H4 sebanyak 13 fitur; Kalender dan proksi kondisi makroekonomi sebanyak 11 fitur; SMC, geometri lilin, dan volatilitas mikrostruktur sebanyak 61 fitur. Total keseluruhan 97 fitur.",
    "Fitur kalender ekonomi yang digunakan merupakan proksi berbasis aturan penanggalan. Fitur tersebut tidak merepresentasikan nilai aktual rilis ekonomi, nilai konsensus, ataupun selisih antara nilai aktual dan konsensus.",
    "Seluruh fitur dibentuk berdasarkan informasi yang telah tersedia pada waktu prediksi. Data M15, H1, H4, dan DXY harus diselaraskan berdasarkan stempel waktu dan waktu penutupan lilin yang relevan.",
    "Dataset dibagi secara kronologis menjadi data pelatihan, bagian jeda antarsplit, data uji OOS, dan data tambahan untuk melengkapi horizon pembentukan label. Jumlah observasi dan rentang waktu setiap bagian mengikuti hasil verifikasi dataset final.",
    "Evaluasi model dibatasi pada metrik klasifikasi, antara lain Accuracy, Precision, Recall, Macro F1-Score, ROC-AUC, Log Loss, dan Brier Score, serta evaluasi prediksi selektif menggunakan cakupan prediksi dan metrik yang relevan.",
    "Model yang digunakan pada evaluasi data uji merupakan model yang telah selesai dilatih dan ditetapkan sebelum pengujian. Data uji tidak digunakan untuk melatih ulang model.",
    "Sistem menghasilkan rekomendasi BUY, SELL, atau STANDBY berdasarkan aturan prediksi selektif yang ditetapkan. Sistem digunakan sebagai sistem pendukung keputusan dan bukan sebagai jaminan hasil transaksi.",
    "Lingkungan pengembangan menggunakan Python beserta pustaka pendukung pengolahan data dan pembelajaran mesin. Versi perangkat lunak dicantumkan berdasarkan lingkungan eksperimen yang benar-benar digunakan.",
]

BAB1_TUJUAN = [
    "Tujuan penelitian ini disusun berdasarkan rumusan masalah sebagai berikut:",
    "1. Merancang dan mengimplementasikan sistem klasifikasi probabilistik tiga kelas untuk arah pergerakan harga XAUUSD menggunakan metode Triple Barrier dengan horizon 48 bar M15 dan fitur prediktor multidomain.",
    "2. Melatih dan mengevaluasi model LightGBM Tuned serta membandingkan kinerja generalisasi dan kualitas estimasi probabilitasnya dengan LightGBM Baseline, Random Forest, XGBoost, dan Dummy Classifier pada data uji out-of-sample.",
    "3. Menganalisis kontribusi relatif kelompok fitur intermarket DXY, konteks multi-timeframe XAUUSD, proksi kalender dan kondisi makroekonomi, serta struktur SMC dan geometri harga melalui Normalized Relative Feature Gain dan pengujian ablasi Leave-One-Domain-Out.",
]

BAB1_MANFAAT = [
    "Penelitian ini diharapkan dapat memberikan manfaat sebagai berikut.",
    "Manfaat teoretis. Penelitian ini diharapkan dapat memberikan kontribusi terhadap kajian penerapan algoritma pembelajaran mesin pada data deret waktu finansial, khususnya dalam klasifikasi probabilistik arah harga XAUUSD. Kajian tersebut mencakup pembentukan target klasifikasi berbasis lintasan harga, rekayasa fitur multidomain, evaluasi kualitas estimasi probabilitas, serta analisis kontribusi kelompok fitur.",
    "Manfaat praktis. Penelitian ini diharapkan menghasilkan model klasifikasi yang dapat digunakan sebagai bahan kajian dan pendukung analisis probabilitas arah pergerakan harga XAUUSD. Hasil penelitian juga dapat menjadi referensi bagi pengembang sistem dan peneliti yang mengkaji penerapan pembelajaran mesin pada data pasar finansial. Keluaran model tidak dimaksudkan sebagai jaminan keuntungan ataupun pengganti pertimbangan risiko dalam pengambilan keputusan transaksi.",
]

BAB1_TAHAPAN = [
    "Penelitian ini menggunakan kerangka Cross-Industry Standard Process for Data Mining (CRISP-DM) yang disesuaikan dengan karakteristik pemodelan deret waktu finansial. Tahapan penelitian terdiri atas enam fase berikut:",
    "1. Pemahaman masalah. Tahap ini dilakukan dengan mengidentifikasi karakteristik pergerakan harga XAUUSD, merumuskan permasalahan klasifikasi probabilistik tiga kelas, menentukan horizon pembentukan label, dan menetapkan batasan penelitian.",
    "2. Pemahaman data. Tahap ini meliputi pengumpulan dan pemeriksaan data historis XAUUSD pada kerangka waktu M15, H1, dan H4, serta data DXY yang digunakan sebagai informasi intermarket. Pemeriksaan dilakukan terhadap kelengkapan data, urutan waktu, atribut harga, dan kesesuaian stempel waktu.",
    "3. Penyiapan data dan rekayasa fitur. Tahap ini meliputi pembersihan data, penyelarasan waktu antarinstrumen, pembentukan fitur prediktor, pembentukan label menggunakan metode Triple Barrier, serta pembagian dataset secara kronologis. Seluruh proses harus memperhatikan batas informasi yang tersedia pada waktu prediksi.",
    "4. Pemodelan. Tahap ini meliputi pelatihan LightGBM Baseline, penyetelan hiperparameter LightGBM Tuned, dan pelatihan model pembanding. Seluruh model dievaluasi menggunakan protokol pembagian data yang telah ditetapkan.",
    "5. Evaluasi. Tahap ini dilakukan dengan mengukur kinerja klasifikasi dan kualitas estimasi probabilitas pada data uji OOS. Selain itu, dilakukan evaluasi prediksi selektif, analisis kontribusi fitur, dan pengujian ablasi kelompok fitur.",
    "6. Penerapan dan pengujian sistem. Model yang telah ditetapkan diintegrasikan ke dalam modul inferensi. Pengujian dilakukan untuk memeriksa proses pengambilan data, pembentukan fitur, pemanggilan model, penerapan aturan prediksi selektif, dan pencatatan keluaran sistem.",
]

BAB1_SISTEMATIKA = [
    "Naskah tugas akhir ini disusun ke dalam lima bab sebagai berikut:",
    "BAB I PENDAHULUAN, menjelaskan latar belakang masalah, rumusan masalah, batasan masalah, tujuan penelitian, manfaat penelitian, tahapan penelitian, dan sistematika penulisan.",
    "BAB II TINJAUAN PUSTAKA DAN LANDASAN TEORI, membahas teori yang mendasari penelitian, karakteristik deret waktu finansial, informasi intermarket DXY, analisis multi-timeframe, indikator teknikal, SMC, integritas temporal, algoritma LightGBM, model pembanding, prediksi selektif, metrik evaluasi, serta penelitian terdahulu.",
    "BAB III METODE PENELITIAN, menjelaskan kerangka kerja penelitian, pengumpulan data, prapemrosesan, penyelarasan temporal, pembentukan fitur, formulasi label, konfigurasi model, proses pelatihan, dan rancangan evaluasi.",
    "BAB IV HASIL DAN PEMBAHASAN, menyajikan hasil pengolahan data, pelatihan model, evaluasi kinerja, pengujian prediksi selektif, analisis kontribusi fitur, dan pembahasan hasil eksperimen.",
    "BAB V PENUTUP, berisi kesimpulan berdasarkan tujuan dan rumusan masalah serta saran untuk penelitian selanjutnya.",
]

BAB2_21 = [
    "XAUUSD merupakan simbol yang umum digunakan untuk menunjukkan harga emas terhadap Dolar Amerika Serikat. Data harga XAUUSD dalam penelitian ini diperlakukan sebagai deret waktu finansial yang tersusun berdasarkan interval pengamatan 15 menit (M15). Setiap observasi merepresentasikan informasi harga pada suatu interval waktu dan mencakup atribut Open, High, Low, Close, serta atribut tambahan yang tersedia dari sumber data.",
    "Deret waktu finansial memiliki karakteristik yang berbeda dari data yang diasumsikan independen dan identik distribusinya. Karakteristik tersebut antara lain perubahan rata-rata dan varians dari waktu ke waktu, fluktuasi ekstrem, serta pengelompokan volatilitas. Kondisi tersebut menyebabkan pemodelan harga finansial memerlukan perhatian terhadap transformasi data, pemilihan fitur, dan metode evaluasi yang mempertahankan urutan waktu.",
    "Beberapa karakteristik deret waktu finansial yang relevan dengan penelitian ini: (1) Ketakstasioneran (Non-Stationarity) — kondisi ketika karakteristik statistik deret waktu berubah sepanjang waktu; transformasi log return Rt = ln(Pt/Pt-1) umum digunakan untuk merepresentasikan perubahan relatif harga. (2) Rasio Sinyal terhadap Derau (SNR) — data harga intraday mengandung fluktuasi jangka pendek yang tidak selalu mencerminkan kecenderungan arah berkelanjutan. (3) Ekor Tebal dan Pengelompokan Volatilitas — imbal hasil finansial menunjukkan frekuensi perubahan ekstrem lebih besar dari asumsi distribusi normal, dengan periode volatilitas tinggi cenderung berklaster.",
]

BAB2_22 = [
    "Indeks Dolar Amerika Serikat (DXY) merupakan indeks yang menggambarkan nilai relatif Dolar AS terhadap sekeranjang mata uang utama. Dalam penelitian ini, DXY digunakan sebagai sumber informasi intermarket karena harga emas XAUUSD dinyatakan dalam denominasi Dolar AS. Perubahan nilai Dolar dapat berkaitan dengan perubahan harga emas, sehingga informasi DXY berpotensi memberikan konteks tambahan dalam analisis arah harga.",
    "Hubungan antara DXY dan XAUUSD tidak harus selalu bergerak berlawanan pada setiap periode. Hubungan tersebut dapat berubah mengikuti kondisi pasar, ekspektasi suku bunga, permintaan aset lindung nilai, dan faktor ekonomi lainnya. Oleh sebab itu, penelitian ini tidak menetapkan DXY sebagai penentu langsung arah harga emas; kontribusinya dievaluasi melalui proses pemodelan serta pengujian ablasi Leave-One-Domain-Out.",
]

BAB2_23 = [
    "Analisis multi-timeframe merupakan pendekatan yang menggunakan informasi dari beberapa kerangka waktu untuk memperoleh gambaran pergerakan harga pada skala yang berbeda. Dalam penelitian ini, M15 digunakan sebagai kerangka waktu utama, sedangkan H1 dan H4 digunakan untuk membentuk fitur konteks tren.",
    "Penggunaan kerangka waktu yang lebih tinggi bertujuan memberikan informasi tambahan mengenai kecenderungan pergerakan harga yang mungkin tidak terlihat pada pengamatan M15. Meskipun demikian, penggunaan data H1 dan H4 harus memperhatikan waktu penutupan lilin — nilai penutupan H1 hanya dapat digunakan setelah interval H1 terkait selesai terbentuk, sehingga fitur multi-timeframe harus berasal dari lilin yang telah selesai dan tersedia pada waktu keputusan.",
]

BAB2_25_INTRO = [
    "Penelitian ini menggunakan sejumlah pola struktur harga yang dikenal dalam pendekatan Smart Money Concepts (SMC). Pola tersebut diterjemahkan menjadi variabel komputasi berdasarkan kondisi harga yang dapat diamati, dengan definisi matematis yang jelas, aturan waktu konfirmasi, dan batas pengamatan yang dapat direplikasi.",
    "Penggunaan istilah seperti akumulasi institusional atau perburuan likuiditas perlu dibatasi karena data OHLC saja tidak cukup untuk memastikan identitas atau niat pelaku pasar. Oleh karena itu, fitur SMC dalam penelitian ini diperlakukan sebagai indikator pola geometri dan struktur harga, bukan sebagai bukti aktivitas institusional.",
]

BAB2_26 = [
    "Kebocoran data (data leakage) terjadi ketika informasi yang seharusnya tidak tersedia pada waktu pelatihan atau prediksi ikut digunakan dalam pembentukan fitur, pemrosesan data, atau evaluasi model. Dalam pemodelan deret waktu, salah satu bentuk kebocoran yang perlu diperhatikan adalah penggunaan informasi dari periode setelah waktu keputusan.",
    "Pada penelitian ini, integritas temporal dijaga melalui pembentukan fitur berdasarkan data yang telah tersedia, penyelarasan data intermarket secara kronologis, serta pemisahan dataset berdasarkan urutan waktu. Karena label dibentuk menggunakan lintasan harga hingga horizon tertentu, pembagian data perlu memperhatikan kemungkinan tumpang tindih rentang label di sekitar batas partisi.",
    "Penerapan purging dimaksudkan untuk mengeluarkan observasi yang rentang informasi labelnya berpotensi beririsan dengan bagian data lain. Lebar purging ditentukan berdasarkan definisi horizon label dan indeks partisi yang benar-benar digunakan, berjumlah 96 bar M15.",
]

BAB2_27 = [
    "Penelitian ini memformulasikan prediksi arah harga sebagai permasalahan klasifikasi probabilistik tiga kelas menggunakan metode Triple Barrier. Metode ini menentukan label berdasarkan batas pertama yang tersentuh selama horizon pengamatan: batas keuntungan (TP), batas kerugian (SL), atau batas waktu (horizon 48 bar M15).",
    "Label ditentukan berdasarkan batas yang pertama kali tersentuh. Apabila tidak terdapat batas arah yang tersentuh hingga batas vertikal, label ditentukan sebagai Noise (kelas 0). Apabila batas TP tersentuh lebih dahulu, label adalah Buy (kelas 1). Apabila batas SL tersentuh lebih dahulu, label adalah Sell (kelas 2). Jika batas atas dan bawah terindikasi tersentuh dalam lilin yang sama, penelitian menetapkan aturan konservatif yang konsisten untuk menangani kondisi tersebut.",
]

BAB2_29 = [
    "Prediksi selektif merupakan pendekatan klasifikasi yang memungkinkan model menolak memberikan keputusan apabila kriteria kelayakan prediksi tidak terpenuhi, berdasarkan teori Chow (1970) Selective Prediction with Reject Option. Dalam penelitian ini, mekanisme tersebut digunakan untuk membedakan keluaran prediksi model dari keputusan akhir sistem pendukung keputusan.",
    "Sistem menghasilkan keputusan BUY apabila selisih P(Buy|x) - P(Sell|x) >= theta dan filter volatilitas terpenuhi; SELL apabila P(Sell|x) - P(Buy|x) >= theta dan filter terpenuhi; STANDBY apabila kriteria tidak terpenuhi. Nilai ambang yang digunakan adalah theta = 0,08 dan ambang fitur volatilitas = 0,85, ditetapkan berdasarkan data validasi.",
    "Perlu diperhatikan bahwa keluaran Softmax merupakan probabilitas prediksi model, tetapi tidak otomatis berarti probabilitas tersebut telah terkalibrasi. Klaim kalibrasi memerlukan pengujian tersendiri seperti reliability diagram atau Expected Calibration Error.",
]

BAB3_31 = [
    "Penelitian ini menggunakan kerangka Cross-Industry Standard Process for Data Mining (CRISP-DM) yang disesuaikan dengan kebutuhan pemodelan klasifikasi pada data deret waktu finansial. Kerangka tersebut digunakan untuk mengorganisasi tahapan penelitian secara sistematis, mulai dari pemahaman masalah hingga evaluasi dan pengujian sistem.",
    "Tahapan penelitian terdiri atas enam fase. Fase pertama adalah pemahaman masalah, yaitu mengidentifikasi karakteristik data XAUUSD dan merumuskan permasalahan klasifikasi probabilistik tiga kelas. Fase kedua adalah pemahaman data, yaitu mengumpulkan dan memeriksa data historis XAUUSD, DXY, serta data pada kerangka waktu yang berbeda. Fase ketiga adalah penyiapan data, meliputi pemeriksaan kualitas data, penyelarasan stempel waktu, pembentukan fitur prediktor, pembentukan label menggunakan metode Triple Barrier, dan pembagian dataset secara kronologis. Fase keempat adalah pemodelan, yaitu melatih LightGBM Baseline, LightGBM Tuned, dan model pembanding. Fase kelima adalah evaluasi, yaitu mengukur kinerja klasifikasi, kualitas estimasi probabilitas, dan kontribusi kelompok fitur. Fase keenam adalah penerapan dan pengujian sistem.",
]

BAB3_32 = [
    "Data yang digunakan dalam penelitian ini merupakan data sekunder deret waktu finansial yang diperoleh melalui terminal MetaTrader 5 menggunakan pustaka Python MetaTrader5. Instrumen utama yang digunakan adalah XAUUSD pada kerangka waktu 15 menit (M15). Data tambahan meliputi XAUUSD pada kerangka waktu satu jam (H1) dan empat jam (H4), serta Indeks Dolar Amerika Serikat (DXY) sebagai sumber informasi intermarket.",
    "Setiap observasi XAUUSD M15 memuat atribut harga Open, High, Low, dan Close, serta atribut tambahan yang tersedia dari sumber data. Data tersebut digunakan sebagai dasar pembentukan fitur prediktor dan label target. Total snapshot data penelitian ini mencakup 56.205 bar M15 (periode 1 Juli 2024 s.d. 13 November 2026). Data pelatihan berjumlah 51.061 bar (90,85%), purging buffer 96 bar (0,17%), data uji OOS 5.000 bar (8,90%), dan forward buffer 48 bar (0,08%).",
]

BAB3_322 = [
    "Penelitian ini menggunakan fitur berbasis kalender sebagai proksi untuk merepresentasikan periode yang berpotensi berkaitan dengan perubahan kondisi pasar. Fitur tersebut dibentuk berdasarkan aturan penanggalan dan bukan berdasarkan nilai aktual pengumuman ekonomi.",
    "Fitur proksi kalender yang digunakan meliputi Is_NFP_Week, Is_CPI_Day, dan Is_FOMC_Week. Setiap fitur diberikan nilai biner (1 jika memenuhi kriteria kalender, 0 jika tidak). Fitur tersebut tidak merepresentasikan nilai aktual rilis, nilai konsensus, maupun selisih antara nilai aktual dan konsensus; interpretasinya dibatasi sebagai proksi waktu kalender.",
]

BAB3_331 = [
    "Data XAUUSD M15 digunakan sebagai indeks waktu acuan dalam proses penyelarasan data intermarket. Data DXY diselaraskan menggunakan pendekatan backward as-of alignment, yang memilih observasi DXY terakhir dengan stempel waktu tidak lebih baru dari waktu pengamatan XAUUSD. Proses penyelarasan tercatat menghasilkan 56.195 bar kecocokan tepat waktu, 10 observasi terisi jeda as-of dengan keterlambatan maksimum 75 menit, dan 0 observasi terisi melintasi hari atau akhir pekan.",
]

BAB3_333 = [
    "Dataset dibagi secara kronologis untuk mempertahankan urutan waktu antara data pelatihan dan data pengujian. Pembagian menempatkan data pelatihan pada bagian awal (51.061 bar M15), diikuti purging buffer 96 bar, kemudian data uji out-of-sample 5.000 bar, dan forward buffer 48 bar. Data uji tidak digunakan dalam proses pelatihan maupun penyetelan hiperparameter.",
]

BAB3_334_PURGING = [
    "Pada pembentukan label menggunakan metode Triple Barrier, label suatu observasi bergantung pada lintasan harga setelah waktu observasi hingga batas horizon 48 bar M15. Oleh karena itu, pemisahan dataset perlu memperhatikan kemungkinan irisan rentang informasi label pada batas partisi.",
    "Penelitian menerapkan purging dengan mengeluarkan 96 bar M15 di sekitar batas partisi. Jumlah tersebut dihitung berdasarkan rentang indeks eksplisit: Purge_Set = {i | i_split - 47 <= i <= i_split + 48}, sehingga N_purge = 48 + 48 = 96 bar M15. Prosedur ini mengurangi risiko tumpang tindih label tetapi tidak menghilangkan seluruh bentuk ketergantungan statistik yang secara alami terdapat pada deret waktu.",
]

BAB3_341 = [
    "Rekayasa fitur dilakukan untuk mengubah data historis menjadi representasi numerik yang dapat digunakan oleh algoritma pembelajaran mesin. Fitur dibangun berdasarkan karakteristik harga, volatilitas, struktur pasar, dan informasi intermarket yang relevan terhadap pergerakan XAUUSD.",
    "Penelitian ini menggunakan fitur multidomain yang dikelompokkan menjadi empat domain: Intermarket DXY (12 fitur), Konteks Multi-Timeframe XAUUSD H1 dan H4 (13 fitur), Kalender dan Rezim Makroekonomi (11 fitur), serta SMC, Geometri Candlestick, dan Volatilitas Mikrostruktur (61 fitur). Total keseluruhan berjumlah 97 fitur kausal stasioner. Setiap fitur harus dibentuk berdasarkan informasi yang tersedia pada waktu keputusan prediksi (D <= t-1).",
]

BAB3_355 = [
    "Waktu keputusan model dibedakan dari waktu pembentukan data fitur. Apabila prediksi dilakukan pada awal pembentukan bar t, maka fitur yang digunakan harus berasal dari informasi yang telah tersedia sebelum bar tersebut dimulai sehingga data OHLC bar yang sedang berjalan tidak dapat digunakan. Secara konseptual: X_t = f(D <= t-1). Label target dibentuk menggunakan lintasan harga setelah waktu keputusan sampai batas horizon 48 bar M15. Penyelarasan data DXY dilakukan dengan pendekatan backward as-of alignment sehingga data intermarket yang digunakan tidak berasal dari waktu setelah keputusan prediksi.",
]

BAB3_38 = [
    "Proses inferensi dilakukan dengan memasukkan vektor fitur ke dalam model yang telah selesai dilatih. Model menghasilkan skor logit untuk masing-masing kelas (Noise, Buy, Sell) yang kemudian ditransformasikan menjadi probabilitas menggunakan fungsi Softmax tiga kelas: P(Y=k|x) = exp(z_k) / [exp(z_0) + exp(z_1) + exp(z_2)], dengan P(Noise|x) + P(Buy|x) + P(Sell|x) = 1.",
    "Sebagai contoh simulasi matematis: misalkan skor logit z = [0.15, 0.65, -0.40], maka setelah transformasi Softmax diperoleh P(Noise) sekitar 31,00%, P(Buy) sekitar 51,11%, dan P(Sell) sekitar 17,89%. Contoh tersebut merupakan ilustrasi komputasi, bukan hasil eksperimen aktual.",
    "Probabilitas yang dihasilkan kemudian digunakan sebagai masukan mekanisme prediksi selektif. Sistem menghasilkan BUY atau SELL apabila selisih margin probabilitas memenuhi ambang theta = 0,08 dan filter volatilitas GK_Vol_Ratio >= 0,85 terpenuhi; apabila tidak, sistem mengeluarkan STANDBY.",
]

# ---------------------------------------------------------------------------
# EXECUTE REPLACEMENTS on bersih.docx
# ---------------------------------------------------------------------------

# BAB I
print("\n=== BAB I ===")
# 1.1 Latar Belakang — P184 to before Rumusan (P197 heading)
p_rm_head = find_heading(paras, "Rumusan", 182)
p_latbel_start = 184
p_latbel_end = p_rm_head - 1
print(f"1.1 Latbel: P{p_latbel_start} to P{p_latbel_end}")
replace_range(paras, p_latbel_start, p_latbel_end, BAB1_LATBEL)

# 1.2 Rumusan Masalah body
p_bm_head = find_heading(paras, "Batasan", p_rm_head + 1)
p_rm_start = p_rm_head + 1
p_rm_end = p_bm_head - 1
print(f"1.2 Rumusan: P{p_rm_start} to P{p_rm_end}")
replace_range(paras, p_rm_start, p_rm_end, BAB1_RUMUSAN)

# 1.3 Batasan Masalah body
p_tj_head = find_heading(paras, "Tujuan", p_bm_head + 1)
p_bm_start = p_bm_head + 1
p_bm_end = p_tj_head - 1
print(f"1.3 Batasan: P{p_bm_start} to P{p_bm_end}")
replace_range(paras, p_bm_start, p_bm_end, BAB1_BATASAN)

# 1.4 Tujuan body
p_mf_head = find_heading(paras, "Manfaat", p_tj_head + 1)
p_tj_start = p_tj_head + 1
p_tj_end = p_mf_head - 1
print(f"1.4 Tujuan: P{p_tj_start} to P{p_tj_end}")
replace_range(paras, p_tj_start, p_tj_end, BAB1_TUJUAN)

# 1.5 Manfaat body
p_th_head = find_heading(paras, "Tahapan", p_mf_head + 1)
p_mf_start = p_mf_head + 1
p_mf_end = p_th_head - 1
print(f"1.5 Manfaat: P{p_mf_start} to P{p_mf_end}")
replace_range(paras, p_mf_start, p_mf_end, BAB1_MANFAAT)

# 1.6 Tahapan body
p_si_head = find_heading(paras, "Sistematika", p_th_head + 1)
p_th_start = p_th_head + 1
p_th_end = p_si_head - 1
print(f"1.6 Tahapan: P{p_th_start} to P{p_th_end}")
replace_range(paras, p_th_start, p_th_end, BAB1_TAHAPAN)

# 1.7 Sistematika body
p_bab2_head = find_heading(paras, "TINJAUAN", p_si_head + 1)
if p_bab2_head < 0:
    p_bab2_head = find_heading(paras, "Emas Spot", p_si_head + 1)
p_si_start = p_si_head + 1
p_si_end = p_bab2_head - 1
print(f"1.7 Sistematika: P{p_si_start} to P{p_si_end}")
replace_range(paras, p_si_start, p_si_end, BAB1_SISTEMATIKA)

# BAB II
print("\n=== BAB II ===")
bab2_start = p_bab2_head if p_bab2_head > 0 else 240

p_21_head = find_heading(paras, "Emas", bab2_start)
if p_21_head < 0:
    p_21_head = find_heading(paras, "2.1", bab2_start)
p_22_head = find_heading(paras, "Transmisi", p_21_head + 1)
if p_22_head < 0:
    p_22_head = find_heading(paras, "2.2", p_21_head + 1)
p_23_head = find_heading(paras, "Multi-Timeframe", p_22_head + 1)
if p_23_head < 0:
    p_23_head = find_heading(paras, "Analisis Konteks", p_22_head + 1)
p_24_head = find_heading(paras, "Indikator", p_23_head + 1)
p_25_head = find_heading(paras, "Mikrostruktur", p_24_head + 1)
if p_25_head < 0:
    p_25_head = find_heading(paras, "Smart Money", p_24_head + 1)
p_26_head = find_heading(paras, "Kebocoran", p_25_head + 1)
if p_26_head < 0:
    p_26_head = find_heading(paras, "Leakage", p_25_head + 1)
p_27_head = find_heading(paras, "Formulasi", p_26_head + 1)
if p_27_head < 0:
    p_27_head = find_heading(paras, "Triple Barrier", p_26_head + 1)
p_28_head = find_heading(paras, "LightGBM", p_27_head + 1)
p_29_head = find_heading(paras, "Prediksi Selektif", p_28_head + 1)
if p_29_head < 0:
    p_29_head = find_heading(paras, "Selective", p_28_head + 1)
p_210_head = find_heading(paras, "Metrik", p_29_head + 1)

print(f"2.1 head: P{p_21_head}, 2.2: P{p_22_head}, 2.3: P{p_23_head}")
print(f"2.5 head: P{p_25_head}, 2.6: P{p_26_head}, 2.7: P{p_27_head}")
print(f"2.9 head: P{p_29_head}")

if p_21_head > 0 and p_22_head > p_21_head:
    replace_range(paras, p_21_head + 1, p_22_head - 1, BAB2_21)
    print(f"  2.1 replaced P{p_21_head+1} to P{p_22_head-1}")

if p_22_head > 0 and p_23_head > p_22_head:
    replace_range(paras, p_22_head + 1, p_23_head - 1, BAB2_22)
    print(f"  2.2 replaced")

if p_23_head > 0 and p_24_head > p_23_head:
    replace_range(paras, p_23_head + 1, p_24_head - 1, BAB2_23)
    print(f"  2.3 replaced")

if p_25_head > 0 and p_26_head > p_25_head:
    # Only replace intro paragraphs before first sub-heading
    p_251 = find_heading(paras, "Fair Value", p_25_head + 1)
    p_intro_end = (p_251 - 1) if p_251 > p_25_head else (p_25_head + 2)
    replace_range(paras, p_25_head + 1, p_intro_end, BAB2_25_INTRO)
    print(f"  2.5 intro replaced P{p_25_head+1} to P{p_intro_end}")

if p_26_head > 0 and p_27_head > p_26_head:
    replace_range(paras, p_26_head + 1, p_27_head - 1, BAB2_26)
    print(f"  2.6 replaced")

if p_27_head > 0 and p_28_head > p_27_head:
    replace_range(paras, p_27_head + 1, p_28_head - 1, BAB2_27)
    print(f"  2.7 replaced")

if p_29_head > 0 and p_210_head > p_29_head:
    replace_range(paras, p_29_head + 1, p_210_head - 1, BAB2_29)
    print(f"  2.9 replaced")

# BAB III
print("\n=== BAB III ===")
p_bab3 = find_heading(paras, "METODE", bab2_start + 50)
if p_bab3 < 0:
    p_bab3 = find_heading(paras, "Metode Penelitian", bab2_start + 50)

p_31_head = find_heading(paras, "Kerangka", p_bab3)
p_32_head = find_heading(paras, "Pengumpulan", p_31_head + 1)
p_33_head = find_heading(paras, "Prapemrosesan", p_32_head + 1)
if p_33_head < 0:
    p_33_head = find_heading(paras, "Praproses", p_32_head + 1)
p_34_head = find_heading(paras, "Rekayasa Fitur", p_33_head + 1)
p_35_head = find_heading(paras, "Formulasi Target", p_34_head + 1)
if p_35_head < 0:
    p_35_head = find_heading(paras, "Labeling", p_34_head + 1)
p_38_head = find_heading(paras, "Simulasi Perhitungan Prediksi", p_35_head + 1)
if p_38_head < 0:
    p_38_head = find_heading(paras, "Inferensi", p_35_head + 1)

print(f"3.1: P{p_31_head}, 3.2: P{p_32_head}, 3.3: P{p_33_head}")
print(f"3.4: P{p_34_head}, 3.5: P{p_35_head}, 3.8: P{p_38_head}")

if p_31_head > 0 and p_32_head > p_31_head:
    replace_range(paras, p_31_head + 1, p_32_head - 1, BAB3_31)
    print("  3.1 replaced")

if p_32_head > 0 and p_33_head > p_32_head:
    # Find 3.2.2 sub-heading
    p_322 = find_heading(paras, "Proksi", p_32_head + 1)
    if p_322 < 0:
        p_322 = find_heading(paras, "Makro", p_32_head + 1)
    p_321_end = (p_322 - 1) if (p_322 > p_32_head and p_322 < p_33_head) else (p_32_head + 3)
    replace_range(paras, p_32_head + 1, p_321_end, BAB3_32)
    print(f"  3.2 replaced P{p_32_head+1} to P{p_321_end}")
    if p_322 > 0 and p_322 < p_33_head:
        replace_range(paras, p_322 + 1, p_33_head - 1, BAB3_322)
        print(f"  3.2.2 replaced")

if p_33_head > 0 and p_34_head > p_33_head:
    # Find sub-headings within 3.3
    p_331 = find_heading(paras, "Penyelarasan", p_33_head + 1)
    p_333 = find_heading(paras, "Pembagian Dataset", p_33_head + 1)
    if p_333 < 0:
        p_333 = find_heading(paras, "Partisi", p_33_head + 1)
    p_334 = find_heading(paras, "Purging", p_33_head + 1)
    if p_334 < 0:
        p_334 = find_para_containing(paras, "Boundary Purging", p_33_head)
    
    print(f"  3.3.1: P{p_331}, 3.3.3: P{p_333}, 3.3.4: P{p_334}")
    
    if p_331 > 0:
        p_331_end = (p_333 - 1) if p_333 > p_331 else (p_331 + 2)
        p_331_end = min(p_331_end, p_34_head - 1)
        replace_range(paras, p_331 + 1, p_331_end, BAB3_331)
        print(f"  3.3.1 replaced")
    
    if p_333 > 0:
        p_333_end = (p_334 - 1) if p_334 > p_333 else (p_333 + 2)
        p_333_end = min(p_333_end, p_34_head - 1)
        replace_range(paras, p_333 + 1, p_333_end, BAB3_333)
        print(f"  3.3.3 replaced")
    
    if p_334 > 0:
        p_334_end = p_34_head - 1
        replace_range(paras, p_334 + 1, p_334_end, BAB3_334_PURGING)
        print(f"  3.3.4 replaced")

if p_34_head > 0 and p_35_head > p_34_head:
    # Find 3.4.1 intro
    p_341 = find_heading(paras, "Pengantar", p_34_head + 1)
    if p_341 < 0:
        p_341 = p_34_head  # use 3.4 itself
    p_342 = find_heading(paras, "Geometri", p_34_head + 1)
    p_intro_end = (p_342 - 1) if p_342 > p_34_head else (p_34_head + 3)
    p_intro_end = min(p_intro_end, p_35_head - 1)
    replace_range(paras, p_34_head + 1, p_intro_end, BAB3_341)
    print(f"  3.4 intro replaced")

# 3.5.5 Decision Timing
if p_35_head > 0:
    p_355 = find_heading(paras, "Waktu Keputusan", p_35_head + 1)
    if p_355 < 0:
        p_355 = find_heading(paras, "Decision Timing", p_35_head + 1)
    if p_355 > 0:
        p_356 = find_heading(paras, "Simulasi", p_355 + 1)
        if p_356 < 0:
            p_356 = find_heading(paras, "3.6", p_355 + 1)
        p_355_end = (p_356 - 1) if p_356 > p_355 else (p_355 + 2)
        p_355_end = min(p_355_end, p_38_head - 1 if p_38_head > 0 else p_355_end)
        replace_range(paras, p_355 + 1, p_355_end, BAB3_355)
        print(f"  3.5.5 replaced P{p_355+1} to P{p_355_end}")

# 3.8 Inferensi/Simulasi intro
if p_38_head > 0:
    p_39_head = find_heading(paras, "Evaluasi", p_38_head + 1)
    p_38_end = (p_39_head - 1) if p_39_head > p_38_head else (p_38_head + 4)
    # Only replace the intro prose (not the tree traversal sub-headings)
    p_381 = find_heading(paras, "Vektor Input", p_38_head + 1)
    if p_381 < 0:
        p_381 = find_heading(paras, "Penelusuran Pohon", p_38_head + 1)
    p_intro_end = (p_381 - 1) if p_381 > p_38_head else p_38_end
    replace_range(paras, p_38_head + 1, p_intro_end, BAB3_38)
    print(f"  3.8 intro replaced P{p_38_head+1} to P{p_intro_end}")

# ---------------------------------------------------------------------------
# GLOBAL NUMBER FIXES
# ---------------------------------------------------------------------------
print("\n=== Number fixes ===")
number_fixes = [
    ("56.087", "56.205"),
    ("51.108", "51.061"),
    ("70:15:15", "kronologis (90,85% pelatihan, 0,17% purging, 8,90% OOS, 0,08% forward buffer)"),
    ("DXY (13 fitur)", "DXY (12 fitur)"),
    ("MTF H1 & H4 (6 fitur)", "MTF H1 & H4 (13 fitur)"),
    ("makroekonomi (5 fitur)", "kalender dan siklus makroekonomi (11 fitur)"),
    ("num_leaves=24", "num_leaves=16"),
    ("7.500 candle bar", "5.000 bar M15"),
    ("7,500 candle bars", "5,000 OOS bars"),
]
for para in doc.paragraphs:
    for old, new in number_fixes:
        if old in para.text:
            for run in para.runs:
                if old in run.text:
                    run.text = run.text.replace(old, new)
            print(f"  Fixed '{old}' in: {para.text[:55]}")

# Table fixes
print("\n=== Table fixes ===")
for ti, table in enumerate(doc.tables):
    for row in table.rows:
        for cell in row.cells:
            for para in cell.paragraphs:
                for run in para.runs:
                    if run.text.strip() in ["binary", "binary (log-loss)"]:
                        print(f"  T{ti} fix objective: '{run.text}'")
                        run.text = "multiclass (num_class = 3)"
                    if "Klasifikasi biner log-loss" in run.text:
                        run.text = run.text.replace("Klasifikasi biner log-loss",
                            "Klasifikasi probabilistik 3-kelas: Noise (0), Buy (1), Sell (2)")
                    if "num_leaves=24" in run.text:
                        run.text = run.text.replace("num_leaves=24", "num_leaves=16")

# ---------------------------------------------------------------------------
# SAVE
# ---------------------------------------------------------------------------
print(f"\nSaving to: {SOURCE}")
doc.save(SOURCE)

doc2 = Document(SOURCE)
print(f"Done. {len(doc2.paragraphs)} paragraphs, {len(doc2.tables)} tables")
