"""
safe_text_replace.py
====================
Replace ONLY the text content of specific paragraphs in the backup docx,
preserving ALL formatting, structure, tables, equations, and page layout.

Strategy:
- Load backup (good structure, 663 paras, 13 tables)
- For each target paragraph range, do a MERGE of auditor text into existing paragraphs
  by overwriting run text. Never insert or delete paragraphs.
- Save directly to DRAF NASKAH SKRIPSI LENGKAP 2.docx
"""

import re
import shutil
from docx import Document
from docx.oxml.ns import qn
from lxml import etree

BACKUP = r'd:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF NASKAH SKRIPSI LENGKAP 2_BACKUP_BEFORE_AUDIT_FIX.docx'
TARGET = r'd:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF NASKAH SKRIPSI LENGKAP 2.docx'

doc = Document(BACKUP)
paras = doc.paragraphs

def safe_set_para_text(p, new_text):
    """
    Replace text in paragraph p with new_text.
    Keeps the first run's font/bold/italic/size.
    Does NOT delete or insert paragraph objects.
    """
    if not new_text.strip():
        return
    
    # Grab formatting from first run if available
    runs = p.runs
    saved = {}
    if runs:
        r0 = runs[0]
        saved['bold'] = r0.bold
        saved['italic'] = r0.italic
        saved['underline'] = r0.underline
        saved['font_name'] = r0.font.name
        saved['font_size'] = r0.font.size
        saved['color'] = r0.font.color.rgb if r0.font.color and r0.font.color.type else None
    
    # Remove all 'w:r' run elements inside the paragraph
    # but PRESERVE non-run elements (bookmarks, fields, etc.)
    p_elem = p._element
    runs_to_remove = p_elem.findall(qn('w:r'))
    for r in runs_to_remove:
        p_elem.remove(r)
    
    # Build a fresh run with new text
    from docx.oxml import OxmlElement
    new_r = OxmlElement('w:r')
    
    # Apply saved formatting via rPr
    if saved:
        rPr = OxmlElement('w:rPr')
        if saved.get('bold'):
            b = OxmlElement('w:b'); rPr.append(b)
        if saved.get('italic'):
            i = OxmlElement('w:i'); rPr.append(i)
        if saved.get('font_name'):
            rFonts = OxmlElement('w:rFonts')
            rFonts.set(qn('w:ascii'), saved['font_name'])
            rFonts.set(qn('w:hAnsi'), saved['font_name'])
            rPr.append(rFonts)
        if saved.get('font_size'):
            sz = OxmlElement('w:sz')
            sz.set(qn('w:val'), str(int(saved['font_size'].pt * 2)))
            rPr.append(sz)
        if len(rPr):
            new_r.insert(0, rPr)
    
    # Set the text
    t = OxmlElement('w:t')
    t.text = new_text
    if new_text.startswith(' ') or new_text.endswith(' '):
        t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
    new_r.append(t)
    p_elem.append(new_r)


def find_para_by_text_start(paras, text_start, start_from=0):
    """Find first paragraph index whose stripped text starts with text_start."""
    for i in range(start_from, len(paras)):
        if paras[i].text.strip().startswith(text_start):
            return i
    return -1


def find_para_containing(paras, text_fragment, start_from=0):
    """Find first paragraph index containing text_fragment."""
    for i in range(start_from, len(paras)):
        if text_fragment in paras[i].text:
            return i
    return -1


# =============================================================================
# AUDITOR TEXT — extracted from scratch files, cleaned of markdown headers
# =============================================================================

# BAB I — paragraph texts in order
# Each entry is the full text of one paragraph to inject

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

BAB1_BATASAN_INTRO = "Penelitian ini dibatasi agar pembahasan tetap berfokus pada penerapan algoritma pembelajaran mesin untuk klasifikasi probabilistik arah harga XAUUSD. Batasan penelitian ditetapkan sebagai berikut:"

BAB1_BATASAN = [
    "1. Objek penelitian adalah instrumen XAUUSD dengan kerangka waktu utama 15 menit (M15). Data historis diperoleh melalui terminal MetaTrader 5 yang terhubung dengan server penyedia data.",
    "2. Target penelitian berupa klasifikasi tiga kelas, yaitu Noise, Buy, dan Sell, yang dibentuk menggunakan metode Triple Barrier dengan horizon pengamatan maksimal 48 bar M15. Batas harga ditentukan berdasarkan ukuran volatilitas yang dihitung menggunakan Average True Range (ATR) dan aturan pembatas yang digunakan dalam eksperimen.",
    "3. Algoritma utama yang digunakan adalah LightGBM dalam dua konfigurasi, yaitu LightGBM Baseline dan LightGBM Tuned. Model pembanding meliputi Random Forest, XGBoost, dan Dummy Classifier.",
    "4. Fitur prediktor dibatasi pada inventaris fitur multidomain yang digunakan dalam eksperimen final. Berdasarkan pengelompokan yang tercantum dalam rancangan penelitian, fitur tersebut terdiri atas: Intermarket DXY sebanyak 12 fitur; Konteks multi-timeframe XAUUSD H1 dan H4 sebanyak 13 fitur; Kalender dan proksi kondisi makroekonomi sebanyak 11 fitur; SMC, geometri lilin, dan volatilitas mikrostruktur sebanyak 61 fitur. Jumlah keseluruhan fitur dan nama setiap fitur harus disesuaikan dengan inventaris fitur yang benar-benar digunakan dalam pelatihan serta inferensi model.",
    "5. Fitur kalender ekonomi yang digunakan merupakan proksi berbasis aturan penanggalan. Fitur tersebut tidak merepresentasikan nilai aktual rilis ekonomi, nilai konsensus, ataupun selisih antara nilai aktual dan konsensus.",
    "6. Seluruh fitur dibentuk berdasarkan informasi yang telah tersedia pada waktu prediksi. Data M15, H1, H4, dan DXY harus diselaraskan berdasarkan stempel waktu dan waktu penutupan lilin yang relevan.",
    "7. Dataset dibagi secara kronologis menjadi data pelatihan, bagian jeda antarsplit, data uji OOS, dan data tambahan untuk melengkapi horizon pembentukan label. Jumlah observasi dan rentang waktu setiap bagian mengikuti hasil verifikasi dataset final.",
    "8. Evaluasi model dibatasi pada metrik klasifikasi, antara lain Accuracy, Precision, Recall, Macro F1-Score, ROC-AUC, Log Loss, dan Brier Score, serta evaluasi prediksi selektif menggunakan cakupan prediksi dan metrik yang relevan.",
    "9. Model yang digunakan pada evaluasi data uji merupakan model yang telah selesai dilatih dan ditetapkan sebelum pengujian. Data uji tidak digunakan untuk melatih ulang model.",
    "10. Sistem menghasilkan rekomendasi BUY, SELL, atau STANDBY berdasarkan aturan prediksi selektif yang ditetapkan. Sistem digunakan sebagai sistem pendukung keputusan dan bukan sebagai jaminan hasil transaksi.",
    "11. Lingkungan pengembangan menggunakan Python beserta pustaka pendukung pengolahan data dan pembelajaran mesin. Versi perangkat lunak dicantumkan berdasarkan lingkungan eksperimen yang benar-benar digunakan.",
]

BAB1_TUJUAN = [
    "Tujuan penelitian ini disusun berdasarkan rumusan masalah sebagai berikut:",
    "1. Merancang dan mengimplementasikan sistem klasifikasi probabilistik tiga kelas untuk arah pergerakan harga XAUUSD menggunakan metode Triple Barrier dengan horizon 48 bar M15 dan fitur prediktor multidomain.",
    "2. Melatih dan mengevaluasi model LightGBM Tuned serta membandingkan kinerja generalisasi dan kualitas estimasi probabilitasnya dengan LightGBM Baseline, Random Forest, XGBoost, dan Dummy Classifier pada data uji out-of-sample.",
    "3. Menganalisis kontribusi relatif kelompok fitur intermarket DXY, konteks multi-timeframe XAUUSD, proksi kalender dan kondisi makroekonomi, serta struktur SMC dan geometri harga melalui Normalized Relative Feature Gain dan pengujian ablasi Leave-One-Domain-Out.",
]

BAB1_MANFAAT = [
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

# BAB II replacements — only the prose sections auditor specified
BAB2_21 = [
    "XAUUSD merupakan simbol yang umum digunakan untuk menunjukkan harga emas terhadap Dolar Amerika Serikat. Data harga XAUUSD dalam penelitian ini diperlakukan sebagai deret waktu finansial yang tersusun berdasarkan interval pengamatan 15 menit (M15). Setiap observasi merepresentasikan informasi harga pada suatu interval waktu dan mencakup atribut Open, High, Low, Close, serta atribut tambahan yang tersedia dari sumber data.",
    "Deret waktu finansial memiliki karakteristik yang berbeda dari data yang diasumsikan independen dan identik distribusinya. Karakteristik tersebut antara lain perubahan rata-rata dan varians dari waktu ke waktu, fluktuasi ekstrem, serta pengelompokan volatilitas. Kondisi tersebut menyebabkan pemodelan harga finansial memerlukan perhatian terhadap transformasi data, pemilihan fitur, dan metode evaluasi yang mempertahankan urutan waktu.",
    "Beberapa karakteristik deret waktu finansial yang relevan dengan penelitian ini adalah sebagai berikut.",
    "1. Ketakstasioneran (Non-Stationarity). Ketakstasioneran merupakan kondisi ketika karakteristik statistik suatu deret waktu, seperti rata-rata dan varians, berubah sepanjang waktu. Harga nominal dapat menunjukkan kecenderungan tren sehingga pemodelan langsung terhadap harga perlu dilakukan secara hati-hati. Transformasi yang umum digunakan adalah imbal hasil logaritmik (log return). Transformasi tersebut menyatakan perubahan relatif harga dalam bentuk logaritmik namun tidak secara otomatis menjamin bahwa deret menjadi stasioner, sehingga sifat statistik hasil transformasi tetap perlu diperiksa.",
    "2. Rasio Sinyal terhadap Derau (Signal-to-Noise Ratio). Data harga intraday dapat mengandung fluktuasi jangka pendek yang tidak selalu mencerminkan kecenderungan arah yang berkelanjutan. Kondisi ini menyulitkan pemisahan antara pola yang memiliki informasi prediktif dan variasi harga yang bersifat sementara. Oleh karena itu, penelitian ini menggunakan sejumlah fitur untuk merepresentasikan momentum, tren, volatilitas, dan struktur harga.",
    "3. Ekor Tebal dan Pengelompokan Volatilitas (Fat Tails and Volatility Clustering). Imbal hasil instrumen finansial dapat menunjukkan frekuensi perubahan ekstrem yang lebih besar dibandingkan asumsi distribusi normal. Selain itu, volatilitas sering memperlihatkan pola pengelompokan, yaitu periode dengan fluktuasi tinggi cenderung diikuti periode dengan fluktuasi tinggi, sedangkan periode dengan fluktuasi rendah cenderung diikuti kondisi serupa. Karakteristik ini menjadi salah satu alasan penggunaan fitur volatilitas dalam penelitian.",
]

BAB2_22 = [
    "Indeks Dolar Amerika Serikat (DXY) merupakan indeks yang menggambarkan nilai relatif Dolar AS terhadap sekeranjang mata uang utama. Dalam penelitian ini, DXY digunakan sebagai sumber informasi intermarket karena harga emas XAUUSD dinyatakan dalam denominasi Dolar AS. Perubahan nilai Dolar dapat berkaitan dengan perubahan harga emas, sehingga informasi DXY berpotensi memberikan konteks tambahan dalam analisis arah harga.",
    "Hubungan antara DXY dan XAUUSD tidak harus selalu bergerak berlawanan pada setiap periode. Hubungan tersebut dapat berubah mengikuti kondisi pasar, ekspektasi suku bunga, permintaan aset lindung nilai, dan faktor ekonomi lainnya. Oleh sebab itu, penelitian ini tidak menetapkan DXY sebagai penentu langsung arah harga emas. Informasi DXY direpresentasikan dalam bentuk fitur prediktor dan kontribusinya dievaluasi melalui proses pemodelan serta pengujian ablasi.",
    "Fitur DXY yang digunakan mencakup informasi perubahan harga, tren, volatilitas, dan hubungan bergulir antara imbal hasil XAUUSD dan DXY. Seluruh fitur tersebut harus dibentuk dengan memperhatikan kesesuaian waktu agar nilai DXY yang digunakan pada suatu observasi tidak berasal dari informasi yang belum tersedia pada waktu prediksi.",
]

BAB2_23 = [
    "Analisis multi-timeframe merupakan pendekatan yang menggunakan informasi dari beberapa kerangka waktu untuk memperoleh gambaran pergerakan harga pada skala yang berbeda. Dalam penelitian ini, M15 digunakan sebagai kerangka waktu utama, sedangkan H1 dan H4 digunakan untuk membentuk fitur konteks tren.",
    "Penggunaan kerangka waktu yang lebih tinggi bertujuan memberikan informasi tambahan mengenai kecenderungan pergerakan harga yang mungkin tidak terlihat pada pengamatan M15. Salah satu indikator yang digunakan untuk merepresentasikan kecenderungan tersebut adalah Exponential Moving Average (EMA). Perbandingan harga penutupan terhadap EMA serta hubungan antara EMA periode berbeda dapat digunakan untuk membentuk variabel yang menggambarkan kondisi tren.",
    "Meskipun demikian, penggunaan data H1 dan H4 harus memperhatikan waktu penutupan lilin. Sebagai contoh, nilai penutupan H1 hanya dapat digunakan setelah interval H1 terkait selesai terbentuk. Dengan demikian, fitur multi-timeframe pada waktu keputusan tertentu harus berasal dari lilin H1 dan H4 yang telah selesai dan tersedia pada waktu tersebut.",
]

BAB2_25_INTRO = [
    "Penelitian ini menggunakan sejumlah pola struktur harga yang dikenal dalam pendekatan Smart Money Concepts (SMC). Pola tersebut diterjemahkan menjadi variabel komputasi berdasarkan kondisi harga yang dapat diamati. Dengan demikian, setiap fitur SMC harus memiliki definisi matematis yang jelas, aturan waktu konfirmasi, dan batas pengamatan yang dapat direplikasi.",
    "Penggunaan istilah seperti akumulasi institusional, distribusi institusional, atau perburuan likuiditas perlu dibatasi. Data OHLC saja tidak cukup untuk memastikan identitas atau niat pelaku pasar. Oleh karena itu, fitur SMC dalam penelitian ini diperlakukan sebagai indikator pola geometri dan struktur harga, bukan sebagai bukti aktivitas institusional.",
]

BAB2_26 = [
    "Kebocoran data (data leakage) terjadi ketika informasi yang seharusnya tidak tersedia pada waktu pelatihan atau prediksi ikut digunakan dalam pembentukan fitur, pemrosesan data, atau evaluasi model. Dalam pemodelan deret waktu, salah satu bentuk kebocoran yang perlu diperhatikan adalah penggunaan informasi dari periode setelah waktu keputusan.",
    "Pada penelitian ini, integritas temporal dijaga melalui pembentukan fitur berdasarkan data yang telah tersedia, penyelarasan data intermarket secara kronologis, serta pemisahan dataset berdasarkan urutan waktu. Selain itu, karena label dibentuk menggunakan lintasan harga hingga horizon tertentu, pembagian data perlu memperhatikan kemungkinan tumpang tindih rentang label di sekitar batas partisi.",
    "Penerapan purging dimaksudkan untuk mengeluarkan observasi yang rentang informasi labelnya berpotensi beririsan dengan bagian data lain. Lebar purging harus ditentukan berdasarkan definisi horizon label dan indeks partisi yang benar-benar digunakan. Prosedur ini mengurangi risiko tumpang tindih label, tetapi tidak menghilangkan seluruh bentuk ketergantungan statistik yang secara alami terdapat pada deret waktu.",
]

BAB2_27 = [
    "Penelitian ini memformulasikan prediksi arah harga sebagai permasalahan klasifikasi probabilistik tiga kelas. Pendekatan ini digunakan untuk mengelompokkan lintasan harga berdasarkan batas keuntungan, batas kerugian, dan batas waktu pengamatan. Metode yang digunakan adalah Triple Barrier, yang menentukan label berdasarkan batas pertama yang tersentuh selama horizon pengamatan.",
    "Label ditentukan berdasarkan batas yang pertama kali tersentuh sesuai aturan pelabelan yang digunakan. Apabila tidak terdapat batas arah yang tersentuh hingga batas vertikal, label ditentukan sebagai Noise. Jika batas atas dan batas bawah terindikasi tersentuh dalam lilin yang sama, urutan intralilin tidak dapat diketahui hanya dari data OHLC. Oleh karena itu, penelitian harus menetapkan aturan konservatif yang konsisten untuk menangani kondisi tersebut.",
]

BAB2_29 = [
    "Prediksi selektif merupakan pendekatan klasifikasi yang memungkinkan model menolak memberikan keputusan apabila kriteria kelayakan prediksi tidak terpenuhi. Dalam penelitian ini, mekanisme tersebut digunakan untuk membedakan keluaran prediksi model dari keputusan akhir sistem pendukung keputusan.",
    "Nilai ambang yang tercantum pada rancangan penelitian adalah 0,08 untuk margin probabilitas dan 0,85 untuk ambang fitur volatilitas. Kedua nilai tersebut harus dijelaskan berdasarkan proses penetapannya. Apabila dipilih melalui pengujian, jelaskan bahwa proses pemilihan dilakukan pada data validasi dan bukan dengan mengoptimalkan hasil pada data uji.",
    "Perlu diperhatikan bahwa keluaran Softmax merupakan probabilitas prediksi model, tetapi tidak otomatis berarti probabilitas tersebut telah terkalibrasi. Klaim kalibrasi memerlukan pengujian tersendiri.",
]

# BAB III key prose replacements
BAB3_31 = [
    "Penelitian ini menggunakan kerangka Cross-Industry Standard Process for Data Mining (CRISP-DM) yang disesuaikan dengan kebutuhan pemodelan klasifikasi pada data deret waktu finansial. Kerangka tersebut digunakan untuk mengorganisasi tahapan penelitian secara sistematis, mulai dari pemahaman masalah hingga evaluasi dan pengujian sistem.",
    "Tahapan penelitian terdiri atas enam fase. Fase pertama adalah pemahaman masalah, yaitu mengidentifikasi karakteristik data XAUUSD dan merumuskan permasalahan klasifikasi probabilistik tiga kelas. Fase kedua adalah pemahaman data, yaitu mengumpulkan dan memeriksa data historis XAUUSD, DXY, serta data pada kerangka waktu yang berbeda.",
    "Fase ketiga adalah penyiapan data, yang meliputi pemeriksaan kualitas data, penyelarasan stempel waktu, pembentukan fitur prediktor, pembentukan label menggunakan metode Triple Barrier, dan pembagian dataset secara kronologis. Fase keempat adalah pemodelan, yaitu melatih LightGBM Baseline, LightGBM Tuned, dan model pembanding. Fase kelima adalah evaluasi, yaitu mengukur kinerja klasifikasi, kualitas estimasi probabilitas, dan kontribusi kelompok fitur. Fase keenam adalah penerapan dan pengujian sistem, yaitu mengintegrasikan model ke dalam modul inferensi serta menguji kesesuaian proses pengambilan data, pembentukan fitur, prediksi, dan pencatatan keluaran.",
]

BAB3_32 = [
    "Data yang digunakan dalam penelitian ini merupakan data sekunder deret waktu finansial yang diperoleh melalui terminal MetaTrader 5 menggunakan pustaka Python MetaTrader5. Instrumen utama yang digunakan adalah XAUUSD pada kerangka waktu 15 menit (M15). Data tambahan meliputi XAUUSD pada kerangka waktu satu jam (H1) dan empat jam (H4), serta Indeks Dolar Amerika Serikat (DXY) sebagai sumber informasi intermarket.",
    "Setiap observasi XAUUSD M15 memuat atribut harga Open, High, Low, dan Close, serta atribut tambahan yang tersedia dari sumber data. Data tersebut digunakan sebagai dasar pembentukan fitur prediktor dan label target. Data H1 dan H4 digunakan untuk membentuk fitur konteks multi-timeframe, sedangkan DXY digunakan untuk membentuk fitur intermarket.",
    "Data dikumpulkan dalam satu snapshot penelitian dan diperiksa berdasarkan urutan waktu, kelengkapan observasi, duplikasi stempel waktu, serta kesesuaian atribut harga. Total snapshot data penelitian ini mencakup 56.205 bar M15 (periode 1 Juli 2024 s.d. 13 November 2026). Data pelatihan berjumlah 51.061 bar, purging buffer 96 bar, data uji OOS 5.000 bar, dan forward buffer 48 bar.",
]

BAB3_322 = [
    "Penelitian ini menggunakan fitur berbasis kalender sebagai proksi untuk merepresentasikan periode yang berpotensi berkaitan dengan perubahan kondisi pasar. Fitur tersebut dibentuk berdasarkan aturan penanggalan dan bukan berdasarkan nilai aktual pengumuman ekonomi.",
    "Fitur proksi kalender yang digunakan meliputi Is_NFP_Week, Is_CPI_Day, dan Is_FOMC_Week. Setiap fitur diberikan nilai biner sesuai dengan aturan kalender yang diterapkan dalam program. Nilai 1 menunjukkan bahwa observasi berada pada periode kalender yang memenuhi kriteria, sedangkan nilai 0 menunjukkan bahwa observasi tidak memenuhi kriteria.",
    "Fitur tersebut tidak merepresentasikan nilai aktual rilis, nilai konsensus, maupun selisih antara nilai aktual dan konsensus. Oleh karena itu, interpretasi fitur dibatasi sebagai proksi waktu kalender dan tidak digunakan untuk menyimpulkan dampak aktual suatu pengumuman ekonomi terhadap harga.",
]

BAB3_331 = [
    "Data XAUUSD M15 digunakan sebagai indeks waktu acuan dalam proses penyelarasan data intermarket. Data DXY diselaraskan terhadap indeks waktu tersebut menggunakan pendekatan backward as-of alignment. Pendekatan ini memilih observasi DXY terakhir yang memiliki stempel waktu tidak lebih baru daripada waktu pengamatan XAUUSD.",
    "Dengan aturan tersebut, apabila tidak tersedia observasi DXY dengan stempel waktu yang sama, sistem menggunakan observasi DXY terakhir yang telah tersedia. Penyelarasan ini tidak menggunakan observasi yang berasal dari waktu setelah keputusan prediksi. Proses penyelarasan tercatat menghasilkan 56.195 bar kecocokan tepat waktu, 10 observasi terisi jeda as-of dengan keterlambatan maksimum 75 menit, dan 0 observasi terisi melintasi hari atau akhir pekan.",
]

BAB3_333 = [
    "Dataset dibagi secara kronologis untuk mempertahankan urutan waktu antara data pelatihan dan data pengujian. Pembagian dilakukan dengan menempatkan data pelatihan pada bagian awal periode pengamatan, diikuti oleh bagian jeda antarsplit (purging buffer 96 bar), kemudian data uji out-of-sample sebanyak 5.000 bar, dan forward buffer 48 bar untuk melengkapi pembentukan label.",
    "Pemisahan kronologis digunakan agar evaluasi model dilakukan pada observasi yang berada setelah periode data pelatihan. Data uji tidak digunakan dalam proses pelatihan maupun penyetelan hiperparameter.",
]

BAB3_334_PURGING = [
    "Pada pembentukan label menggunakan metode Triple Barrier, label suatu observasi bergantung pada lintasan harga setelah waktu observasi hingga batas horizon yang ditentukan. Oleh karena itu, pemisahan dataset perlu memperhatikan kemungkinan irisan rentang informasi label pada batas antara data pelatihan dan data pengujian.",
    "Untuk mengurangi risiko tersebut, penelitian menerapkan purging, yaitu mengeluarkan observasi tertentu di sekitar batas partisi sesuai rentang informasi label yang digunakan. Jumlah observasi purging yang diterapkan adalah 96 bar M15, dihitung berdasarkan rentang indeks eksplisit: Purge_Set = {i | i_split - 47 <= i <= i_split + 48}, sehingga N_purge = 48 + 48 = 96 bar M15.",
]

BAB3_341 = [
    "Rekayasa fitur dilakukan untuk mengubah data historis menjadi representasi numerik yang dapat digunakan oleh algoritma pembelajaran mesin. Fitur dibangun berdasarkan karakteristik harga, volatilitas, struktur pasar, dan informasi intermarket yang relevan terhadap pergerakan XAUUSD.",
    "Penelitian ini menggunakan fitur multidomain yang dikelompokkan berdasarkan sumber dan karakteristik informasinya. Berdasarkan rancangan pengelompokan, fitur dibagi menjadi empat domain: Intermarket DXY (12 fitur), Konteks Multi-Timeframe XAUUSD H1 dan H4 (13 fitur), Kalender dan Rezim Makroekonomi (11 fitur), serta SMC, Geometri Candlestick, dan Volatilitas Mikrostruktur (61 fitur). Total keseluruhan berjumlah 97 fitur kausal stasioner.",
    "Setiap fitur memiliki nama, definisi operasional, rumus, sumber data, serta aturan ketersediaan temporal. Pembentukan fitur harus mempertahankan urutan waktu dan tidak menggunakan informasi yang belum tersedia pada waktu keputusan prediksi.",
]

BAB3_355 = [
    "Waktu keputusan model dibedakan dari waktu pembentukan data fitur. Apabila prediksi dilakukan pada awal pembentukan bar t, maka fitur yang digunakan harus berasal dari informasi yang telah tersedia sebelum bar tersebut dimulai. Dengan demikian, data OHLC bar yang sedang berjalan tidak dapat digunakan sebagai fitur pada keputusan awal bar.",
    "Secara konseptual, vektor fitur untuk keputusan pada waktu t dinyatakan sebagai fungsi dari data yang telah tersedia hingga bar sebelumnya (D <= t-1). Label target tetap dibentuk menggunakan lintasan harga setelah waktu keputusan sampai batas horizon 48 bar M15 yang ditetapkan.",
    "Penyelarasan data DXY dilakukan dengan pendekatan backward as-of alignment, sehingga data intermarket yang digunakan tidak berasal dari waktu setelah keputusan prediksi. Seluruh proses pembentukan fitur dan penyelarasan data perlu diperiksa berdasarkan stempel waktu aktual untuk memastikan kesesuaian antara waktu data dan waktu keputusan.",
]

BAB3_38 = [
    "Proses inferensi dilakukan dengan memasukkan vektor fitur ke dalam model yang telah selesai dilatih. Model menghasilkan skor logit untuk masing-masing kelas, yaitu Noise, Buy, dan Sell. Skor tersebut selanjutnya ditransformasikan menjadi probabilitas menggunakan fungsi Softmax tiga kelas. Probabilitas kelas memenuhi: P(Noise|x) + P(Buy|x) + P(Sell|x) = 1.",
    "Sebagai contoh simulasi matematis: misalkan skor logit adalah z = [0.15, 0.65, -0.40]. Setelah transformasi Softmax diperoleh P(Noise) sekitar 31,00%, P(Buy) sekitar 51,11%, dan P(Sell) sekitar 17,89%. Contoh tersebut merupakan ilustrasi komputasi, bukan hasil eksperimen aktual.",
    "Probabilitas yang dihasilkan kemudian digunakan sebagai masukan bagi mekanisme prediksi selektif. Sistem menghasilkan keputusan BUY atau SELL apabila selisih margin probabilitas antara kelas Buy dan Sell memenuhi ambang yang ditetapkan dan fitur volatilitas memenuhi kriteria filter. Apabila kriteria tidak terpenuhi, sistem mengeluarkan keputusan STANDBY.",
]


# =============================================================================
# HELPER: replace paragraphs in a range with new texts
# =============================================================================

def replace_range(paras, start_idx, end_idx, new_texts):
    """
    For paragraphs in [start_idx, end_idx], replace their text with new_texts list.
    - If more new_texts than paragraphs: extra text is merged into last para.
    - If fewer new_texts: remaining paragraphs get empty string (cleared).
    Does NOT add or remove paragraph objects.
    """
    para_count = end_idx - start_idx + 1
    text_count = len(new_texts)
    
    for offset in range(para_count):
        pi = start_idx + offset
        if offset < text_count:
            safe_set_para_text(paras[pi], new_texts[offset])
        else:
            # Clear excess paragraphs
            safe_set_para_text(paras[pi], "")
    
    # If we have more texts than paragraphs, merge overflow into last para
    if text_count > para_count:
        overflow = " ".join(new_texts[para_count:])
        # Append to last para text
        last_text = paras[end_idx].text
        safe_set_para_text(paras[end_idx], last_text + " " + overflow)


# =============================================================================
# EXECUTE REPLACEMENTS — using paragraph indices from backup scan
# =============================================================================

print("Loading backup document...")
print(f"Total paragraphs: {len(paras)}, Total tables: {len(doc.tables)}")

# --- BAB I LATAR BELAKANG: P225 to P237 (before 1.2 heading at P238) ---
# From scan: P225 starts latbel, P238 is "1.2 Rumusan Masalah"
# Body paragraphs: P225-P237 (13 paragraphs, we have 11 auditor texts)
print("\nReplacing 1.1 Latar Belakang (P225-P237)...")
p_latbel_start = find_para_by_text_start(paras, "Emas yang diperdagangkan", 220)
p_latbel_end = find_para_by_text_start(paras, "1.2", 220) - 1
print(f"  Found: P{p_latbel_start} to P{p_latbel_end}")
if p_latbel_start > 0 and p_latbel_end > p_latbel_start:
    replace_range(paras, p_latbel_start, p_latbel_end, BAB1_LATBEL)

# --- 1.2 RUMUSAN MASALAH body: P239-P245 ---
print("Replacing 1.2 Rumusan Masalah...")
p_rm_head = find_para_by_text_start(paras, "1.2", 220)
p_rm_start = p_rm_head + 1
p_rm_end = find_para_by_text_start(paras, "1.3", p_rm_start) - 1
print(f"  Found: P{p_rm_start} to P{p_rm_end}")
if p_rm_start > 0 and p_rm_end > p_rm_start:
    replace_range(paras, p_rm_start, p_rm_end, BAB1_RUMUSAN)

# --- 1.3 BATASAN MASALAH body: P247-P258 ---
print("Replacing 1.3 Batasan Masalah...")
p_bm_head = find_para_by_text_start(paras, "1.3", 220)
p_bm_start = p_bm_head + 1
p_bm_end = find_para_by_text_start(paras, "1.4", p_bm_start) - 1
print(f"  Found: P{p_bm_start} to P{p_bm_end}")
if p_bm_start > 0 and p_bm_end > p_bm_start:
    all_batasan = [BAB1_BATASAN_INTRO] + BAB1_BATASAN
    replace_range(paras, p_bm_start, p_bm_end, all_batasan)

# --- 1.4 TUJUAN body ---
print("Replacing 1.4 Tujuan Penelitian...")
p_tj_head = find_para_by_text_start(paras, "1.4", 220)
p_tj_start = p_tj_head + 1
p_tj_end = find_para_by_text_start(paras, "1.5", p_tj_start) - 1
print(f"  Found: P{p_tj_start} to P{p_tj_end}")
if p_tj_start > 0 and p_tj_end > p_tj_start:
    replace_range(paras, p_tj_start, p_tj_end, BAB1_TUJUAN)

# --- 1.5 MANFAAT body ---
print("Replacing 1.5 Manfaat Penelitian...")
p_mf_head = find_para_by_text_start(paras, "1.5", 220)
p_mf_start = p_mf_head + 1
p_mf_end = find_para_by_text_start(paras, "1.6", p_mf_start) - 1
print(f"  Found: P{p_mf_start} to P{p_mf_end}")
if p_mf_start > 0 and p_mf_end > p_mf_start:
    replace_range(paras, p_mf_start, p_mf_end, BAB1_MANFAAT)

# --- 1.6 TAHAPAN body ---
print("Replacing 1.6 Tahapan Penelitian...")
p_tp_head = find_para_by_text_start(paras, "1.6", 220)
p_tp_start = p_tp_head + 1
p_tp_end = find_para_by_text_start(paras, "1.7", p_tp_start) - 1
print(f"  Found: P{p_tp_start} to P{p_tp_end}")
if p_tp_start > 0 and p_tp_end > p_tp_start:
    replace_range(paras, p_tp_start, p_tp_end, BAB1_TAHAPAN)

# --- 1.7 SISTEMATIKA body ---
print("Replacing 1.7 Sistematika Penulisan...")
p_sp_head = find_para_by_text_start(paras, "1.7", 220)
p_sp_start = p_sp_head + 1
p_sp_end = find_para_by_text_start(paras, "BAB II", p_sp_start) - 1
if p_sp_end < p_sp_start:
    # Try alternate end marker
    p_sp_end = find_para_by_text_start(paras, "2.1", p_sp_start) - 2
print(f"  Found: P{p_sp_start} to P{p_sp_end}")
if p_sp_start > 0 and p_sp_end > p_sp_start:
    replace_range(paras, p_sp_start, p_sp_end, BAB1_SISTEMATIKA)

# =============================================================================
# BAB II replacements
# =============================================================================

# 2.1 body
print("\nReplacing 2.1 body...")
p_21_head = find_para_by_text_start(paras, "2.1", 280)
p_21_start = p_21_head + 1
p_21_end = find_para_by_text_start(paras, "2.2", p_21_start) - 1
print(f"  Found: P{p_21_start} to P{p_21_end}")
if p_21_start > 0 and p_21_end > p_21_start:
    replace_range(paras, p_21_start, p_21_end, BAB2_21)

# 2.2 body
print("Replacing 2.2 body...")
p_22_head = find_para_by_text_start(paras, "2.2", 285)
p_22_start = p_22_head + 1
p_22_end = find_para_by_text_start(paras, "2.3", p_22_start) - 1
print(f"  Found: P{p_22_start} to P{p_22_end}")
if p_22_start > 0 and p_22_end > p_22_start:
    replace_range(paras, p_22_start, p_22_end, BAB2_22)

# 2.3 body
print("Replacing 2.3 body...")
p_23_head = find_para_by_text_start(paras, "2.3", 290)
p_23_start = p_23_head + 1
p_23_end = find_para_by_text_start(paras, "2.4", p_23_start) - 1
print(f"  Found: P{p_23_start} to P{p_23_end}")
if p_23_start > 0 and p_23_end > p_23_start:
    replace_range(paras, p_23_start, p_23_end, BAB2_23)

# 2.5 intro (just first 2 paragraphs after heading)
print("Replacing 2.5 intro...")
p_25_head = find_para_by_text_start(paras, "2.5", 325)
p_25_start = p_25_head + 1
# Replace just the intro paragraphs - find next subheading 2.5.1
p_25_sub = find_para_by_text_start(paras, "2.5.1", p_25_start)
if p_25_sub < 0:
    p_25_sub = find_para_by_text_start(paras, "Fair Value", p_25_start)
p_25_end = p_25_sub - 1 if p_25_sub > 0 else p_25_start + 2
print(f"  Found: P{p_25_start} to P{p_25_end}")
if p_25_start > 0 and p_25_end >= p_25_start:
    replace_range(paras, p_25_start, p_25_end, BAB2_25_INTRO)

# 2.6 body
print("Replacing 2.6 body...")
p_26_head = find_para_by_text_start(paras, "2.6", 340)
p_26_start = p_26_head + 1
p_26_end = find_para_by_text_start(paras, "2.7", p_26_start) - 1
print(f"  Found: P{p_26_start} to P{p_26_end}")
if p_26_start > 0 and p_26_end > p_26_start:
    replace_range(paras, p_26_start, p_26_end, BAB2_26)

# 2.7 body
print("Replacing 2.7 body...")
p_27_head = find_para_by_text_start(paras, "2.7", 350)
p_27_start = p_27_head + 1
p_27_end = find_para_by_text_start(paras, "2.8", p_27_start) - 1
print(f"  Found: P{p_27_start} to P{p_27_end}")
if p_27_start > 0 and p_27_end > p_27_start:
    replace_range(paras, p_27_start, p_27_end, BAB2_27)

# 2.9 body (Selective Prediction)
print("Replacing 2.9 body...")
p_29_head = find_para_by_text_start(paras, "2.9", 385)
p_29_start = p_29_head + 1
p_29_end = find_para_by_text_start(paras, "2.10", p_29_start) - 1
print(f"  Found: P{p_29_start} to P{p_29_end}")
if p_29_start > 0 and p_29_end > p_29_start:
    replace_range(paras, p_29_start, p_29_end, BAB2_29)

# =============================================================================
# BAB III replacements
# =============================================================================

# 3.1 body
print("\nReplacing 3.1 body...")
p_31_head = find_para_by_text_start(paras, "3.1", 425)
p_31_start = p_31_head + 1
p_31_end = find_para_by_text_start(paras, "3.2", p_31_start) - 1
print(f"  Found: P{p_31_start} to P{p_31_end}")
if p_31_start > 0 and p_31_end > p_31_start:
    replace_range(paras, p_31_start, p_31_end, BAB3_31)

# 3.2 body (awal, sebelum 3.2.1 or 3.2.2)
print("Replacing 3.2 intro body...")
p_32_head = find_para_by_text_start(paras, "3.2", 437)
p_32_start = p_32_head + 1
p_322_head = find_para_by_text_start(paras, "3.2.2", p_32_start)
if p_322_head < 0:
    p_322_head = find_para_by_text_start(paras, "3.2.1", p_32_start)
p_32_end = p_322_head - 1 if p_322_head > 0 else p_32_start + 3
print(f"  Found: P{p_32_start} to P{p_32_end}")
if p_32_start > 0 and p_32_end >= p_32_start:
    replace_range(paras, p_32_start, p_32_end, BAB3_32)

# 3.2.2 body
print("Replacing 3.2.2 body...")
p_322_head = find_para_by_text_start(paras, "3.2.2", 440)
if p_322_head < 0:
    p_322_head = find_para_containing(paras, "Proksi", 440)
p_322_start = p_322_head + 1
p_322_end = find_para_by_text_start(paras, "3.3", p_322_start) - 1
print(f"  Found: P{p_322_start} to P{p_322_end}")
if p_322_start > 0 and p_322_end >= p_322_start:
    replace_range(paras, p_322_start, p_322_end, BAB3_322)

# 3.3.1 body
print("Replacing 3.3.1 body...")
p_331_head = find_para_by_text_start(paras, "3.3.1", 450)
if p_331_head < 0:
    p_331_head = find_para_containing(paras, "Penyelarasan", 450)
p_331_start = p_331_head + 1
p_331_end = find_para_by_text_start(paras, "3.3.2", p_331_start) - 1
print(f"  Found: P{p_331_start} to P{p_331_end}")
if p_331_start > 0 and p_331_end >= p_331_start:
    replace_range(paras, p_331_start, p_331_end, BAB3_331)

# 3.3.3 Pembagian Dataset
print("Replacing 3.3.3 Pembagian Dataset body...")
p_333_head = find_para_by_text_start(paras, "3.3.3", 453)
if p_333_head < 0:
    p_333_head = find_para_containing(paras, "Pembagian Dataset", 453)
p_333_start = p_333_head + 1
p_333_end = find_para_by_text_start(paras, "3.3.4", p_333_start) - 1
if p_333_end < p_333_start:
    p_333_end = find_para_containing(paras, "Purging", p_333_start) - 1
print(f"  Found: P{p_333_start} to P{p_333_end}")
if p_333_start > 0 and p_333_end >= p_333_start:
    replace_range(paras, p_333_start, p_333_end, BAB3_333)

# 3.3.4 / Boundary Purging
print("Replacing 3.3.4 Purging body...")
p_334_head = find_para_by_text_start(paras, "3.3.4", 455)
if p_334_head < 0:
    p_334_head = find_para_containing(paras, "Boundary Purging", 455)
if p_334_head < 0:
    p_334_head = find_para_containing(paras, "Purging", 455)
p_334_start = p_334_head + 1
p_334_end = find_para_by_text_start(paras, "3.4", p_334_start) - 1
print(f"  Found: P{p_334_start} to P{p_334_end}")
if p_334_start > 0 and p_334_end >= p_334_start:
    replace_range(paras, p_334_start, p_334_end, BAB3_334_PURGING)

# 3.4.1 Pengantar Rekayasa Fitur
print("Replacing 3.4.1 body...")
p_341_head = find_para_by_text_start(paras, "3.4.1", 462)
if p_341_head < 0:
    p_341_head = find_para_by_text_start(paras, "3.4", 462)
p_341_start = p_341_head + 1
p_341_end = find_para_by_text_start(paras, "3.4.2", p_341_start) - 1
if p_341_end < p_341_start:
    p_341_end = p_341_start + 3
print(f"  Found: P{p_341_start} to P{p_341_end}")
if p_341_start > 0 and p_341_end >= p_341_start:
    replace_range(paras, p_341_start, p_341_end, BAB3_341)

# 3.5.5 Decision Timing
print("Replacing 3.5.5 Decision Timing body...")
p_355_head = find_para_by_text_start(paras, "3.5.5", 500)
if p_355_head < 0:
    p_355_head = find_para_containing(paras, "Decision Timing", 500)
if p_355_head < 0:
    p_355_head = find_para_containing(paras, "Waktu Keputusan", 500)
p_355_start = p_355_head + 1
p_355_end = find_para_by_text_start(paras, "3.6", p_355_start) - 1
if p_355_end < p_355_start:
    p_355_end = p_355_start + 3
print(f"  Found: P{p_355_start} to P{p_355_end}")
if p_355_start > 0 and p_355_end >= p_355_start:
    replace_range(paras, p_355_start, p_355_end, BAB3_355)

# 3.8 Inferensi intro
print("Replacing 3.8 Inferensi intro body...")
p_38_head = find_para_by_text_start(paras, "3.8", 523)
p_38_start = p_38_head + 1
p_38_end = find_para_by_text_start(paras, "3.9", p_38_start) - 1
if p_38_end < p_38_start:
    p_38_end = p_38_start + 3
print(f"  Found: P{p_38_start} to P{p_38_end}")
if p_38_start > 0 and p_38_end >= p_38_start:
    replace_range(paras, p_38_start, p_38_end, BAB3_38)

# =============================================================================
# NUMBER FIXES — global string replacement in all paragraphs
# =============================================================================
print("\nApplying number fixes globally...")
number_fixes = [
    ("56.087", "56.205"),
    ("51.108", "51.061"),
    ("70:15:15", "kronologis (90,85% pelatihan : 0,17% purging : 8,90% OOS : 0,08% forward buffer)"),
    ("DXY (13 fitur)", "DXY (12 fitur)"),
    ("MTF H1 & H4 (6 fitur)", "MTF H1 & H4 (13 fitur)"),
    ("makroekonomi (5 fitur)", "kalender dan siklus makroekonomi (11 fitur)"),
    ("num_leaves=24", "num_leaves=16"),
]

for para in doc.paragraphs:
    txt = para.text
    for old, new in number_fixes:
        if old in txt:
            # Replace in runs
            for run in para.runs:
                if old in run.text:
                    run.text = run.text.replace(old, new)
            print(f"  Fixed: '{old}' -> '{new}' in: {txt[:60]}")

# Fix table hyperparameters
print("\nFixing table hyperparameters (objective: binary -> multiclass)...")
for table in doc.tables:
    for row in table.rows:
        for cell in row.cells:
            for para in cell.paragraphs:
                for run in para.runs:
                    if "binary" in run.text and "objective" not in run.text:
                        pass  # skip if not objective row
                    if run.text.strip() in ["binary", "binary (log-loss)", "Klasifikasi biner log-loss", "Klasifikasi biner"]:
                        print(f"  Table fix: '{run.text}' -> multiclass")
                        run.text = run.text.replace("binary", "multiclass (num_class = 3)")
                    if "Klasifikasi biner log-loss" in run.text:
                        run.text = run.text.replace("Klasifikasi biner log-loss", "Klasifikasi probabilistik 3-kelas: Noise (0), Buy (1), Sell (2)")
                    if "num_leaves=24" in run.text:
                        run.text = run.text.replace("num_leaves=24", "num_leaves=16")
                    if "alpha=0.1" in run.text:
                        run.text = run.text.replace("alpha=0.1", "reg_alpha=2.00")

# =============================================================================
# SAVE
# =============================================================================
print(f"\nSaving to: {TARGET}")
doc.save(TARGET)

# Verify
doc2 = Document(TARGET)
print(f"\nVerification:")
print(f"  Total paragraphs: {len(doc2.paragraphs)} (expected ~663)")
print(f"  Total tables: {len(doc2.tables)} (expected 13)")
print("DONE.")
