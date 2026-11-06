# -*- coding: utf-8 -*-
"""
Script Pembangun Lengkap Dokumen Skripsi Terkonsolidasi (BAB I, BAB II, dan BAB III)
Model Kanonikal 65 Fitur Multidomain In-Model Intelligence (v5.2)
Terkalibrasi 100% Sesuai Rekomendasi Bimbingan 1, Masukan Dosen, dan Kode Aktual.
"""

import os
import sys
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

def apply_table_grid_borders(table):
    tblPr = table._tbl.tblPr
    borders_xml = (
        f'<w:tblBorders {nsdecls("w")}>\n'
        f'  <w:top w:val="single" w:sz="4" w:space="0" w:color="000000"/>\n'
        f'  <w:left w:val="single" w:sz="4" w:space="0" w:color="000000"/>\n'
        f'  <w:bottom w:val="single" w:sz="4" w:space="0" w:color="000000"/>\n'
        f'  <w:right w:val="single" w:sz="4" w:space="0" w:color="000000"/>\n'
        f'  <w:insideH w:val="single" w:sz="4" w:space="0" w:color="000000"/>\n'
        f'  <w:insideV w:val="single" w:sz="4" w:space="0" w:color="000000"/>\n'
        f'</w:tblBorders>'
    )
    tblPr.append(parse_xml(borders_xml))

def set_cell_margins(cell, top=40, bottom=40, left=55, right=55):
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

class DocConsolidator:
    def __init__(self):
        self.doc = docx.Document()
        self._setup_page()

    def _setup_page(self):
        for section in self.doc.sections:
            section.top_margin = Inches(1.57)      # 4.0 cm
            section.left_margin = Inches(1.57)     # 4.0 cm
            section.bottom_margin = Inches(1.18)   # 3.0 cm
            section.right_margin = Inches(1.18)    # 3.0 cm
            section.page_width = Inches(8.27)      # A4
            section.page_height = Inches(11.69)    # A4

        normal_style = self.doc.styles['Normal']
        normal_style.font.name = 'Times New Roman'
        normal_style.font.size = Pt(12)
        normal_style.font.color.rgb = RGBColor(0, 0, 0)
        normal_style.paragraph_format.line_spacing = 1.15
        normal_style.paragraph_format.space_after = Pt(3)
        normal_style.paragraph_format.space_before = Pt(0)

    def add_chapter_title(self, line1, line2):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(14)
        p.paragraph_format.line_spacing = 1.15
        r1 = p.add_run(line1 + "\n")
        r1.bold = True
        r1.font.name = 'Times New Roman'
        r1.font.size = Pt(14)
        r2 = p.add_run(line2)
        r2.bold = True
        r2.font.name = 'Times New Roman'
        r2.font.size = Pt(14)
        return p

    def add_h2(self, text):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.15
        run = p.add_run(text)
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        return p

    def add_h3(self, text):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.15
        run = p.add_run(text)
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        return p

    def add_p(self, text):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.first_line_indent = Inches(0.39) # 1.0 cm
        run = p.add_run(text)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        return p

    def add_p_no_indent(self, text):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_after = Pt(3)
        run = p.add_run(text)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        return p

    def add_compact(self, text, bullet_symbol="• "):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.left_indent = Inches(0.39)
        p.paragraph_format.first_line_indent = Inches(-0.20)
        r_pre = p.add_run(bullet_symbol)
        r_pre.bold = True
        r_pre.font.name = 'Times New Roman'
        r_pre.font.size = Pt(12)
        r_txt = p.add_run(text)
        r_txt.font.name = 'Times New Roman'
        r_txt.font.size = Pt(12)
        return p

    def add_equation_box(self, runs_data, eq_number=None):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(5)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.left_indent = Inches(0.39)
        if eq_number:
            p.paragraph_format.tab_stops.add_tab_stop(Inches(5.50), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        
        for item in runs_data:
            txt = item[0]
            it = item[1] if len(item) > 1 else False
            sub = item[2] if len(item) > 2 else False
            sup = item[3] if len(item) > 3 else False
            bld = item[4] if len(item) > 4 else False
            
            r = p.add_run(txt)
            r.font.name = 'Times New Roman'
            r.font.size = Pt(11.5)
            r.font.italic = it
            r.bold = bld
            if sub:
                r.font.subscript = True
            if sup:
                r.font.superscript = True
                
        if eq_number:
            p.add_run(f"\t({eq_number})")
        return p

    def add_table_custom(self, table_data, col_widths, caption=None):
        if caption:
            p_cap = self.doc.add_paragraph()
            p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_cap.paragraph_format.space_before = Pt(8)
            p_cap.paragraph_format.space_after = Pt(3)
            r_cap = p_cap.add_run(caption)
            r_cap.bold = True
            r_cap.font.name = 'Times New Roman'
            r_cap.font.size = Pt(11)

        t = self.doc.add_table(rows=len(table_data), cols=len(col_widths))
        apply_table_grid_borders(t)

        for row_idx, row in enumerate(t.rows):
            is_header = (row_idx == 0)
            for col_idx, cell in enumerate(row.cells):
                cell.width = col_widths[col_idx]
                set_cell_margins(cell, top=35, bottom=35, left=50, right=50)
                if is_header:
                    set_cell_shading(cell, "F2F2F2")

                cell_text = table_data[row_idx][col_idx]
                p_cell = cell.paragraphs[0]
                p_cell.alignment = WD_ALIGN_PARAGRAPH.CENTER if (is_header or col_idx == 0) else WD_ALIGN_PARAGRAPH.LEFT
                p_cell.paragraph_format.line_spacing = 1.05
                p_cell.paragraph_format.space_before = Pt(0)
                p_cell.paragraph_format.space_after = Pt(0)
                r_c = p_cell.add_run(cell_text)
                r_c.font.name = 'Times New Roman'
                r_c.font.size = Pt(9.5 if not is_header else 10)
                if is_header:
                    r_c.bold = True

        p_spacer = self.doc.add_paragraph()
        p_spacer.paragraph_format.space_before = Pt(0)
        p_spacer.paragraph_format.space_after = Pt(3)

def run_consolidation():
    b = DocConsolidator()

    # ==========================================
    # BAB I: PENDAHULUAN
    # ==========================================
    b.add_chapter_title("BAB I", "PENDAHULUAN")
    
    b.add_h2("1.1 Latar Belakang Masalah")
    b.add_p("Pasar komoditas emas dunia terhadap Dolar Amerika Serikat (XAUUSD) merupakan salah satu instrumen derivatif paling likuid dan aktif diperdagangkan di pasar keuangan global. Volatilitas XAUUSD yang tinggi menghadirkan peluang sekaligus risiko finansial yang signifikan bagi pelaku pasar. Dalam praktiknya, pergerakan harga emas dipengaruhi oleh interaksi kompleks antarfaktor teknikal mikrostruktur, sentimen makroekonomi global, dan aliran likuiditas antar-pasar (intermarket).")
    b.add_p("Pelaku pasar ritel umumnya mengandalkan analisis teknikal konvensional seperti Relative Strength Index (RSI), Moving Average Convergence Divergence (MACD), dan Bollinger Bands. Namun, indikator-indikator berbasis rata-rata bergerak tersebut bersifat lagging (tertinggal) dan sering kali menghasilkan sinyal palsu (whipsaw) pada fase konsolidasi pasar.")
    b.add_p("Sebagai alternatif, paradigma Smart Money Concepts (SMC) dan Inner Circle Trader (ICT) berkembang luas di kalangan praktisi pasar. Paradigma ini menekankan pada pembacaan jejak aktivitas institusional melalui konsep Fair Value Gap (FVG), Order Block (OB), Break of Structure (BOS), Change of Character (CHoCH), dan Liquidity Sweep. Kendati demikian, dalam praktiknya analisis SMC/ICT pada komunitas ritel didominasi oleh interpretasi visual yang subjektif dan bias cherry-picking pasca-fakta. Dalam disiplin Teknik Informatika, konsep-konsep mikrostruktur likuiditas ini perlu diformulasikan secara matematis, invarian skala, dan deterministik agar dapat diekstraksi secara komputasional tanpa bias interpretasi manusia.")
    b.add_p("Selain dinamika internal emas, pergerakan XAUUSD terikat kuat secara intermarket dengan Indeks Dolar AS (DXY) karena emas dihargai dalam mata uang Dolar AS. Melemahnya Dolar AS secara empiris mendorong penguatan harga emas, dan sebaliknya. Perbedaan pembentukan swing antara XAUUSD dan DXY juga memunculkan fenomena divergensi institusional atau Smart Money Tool (SMT) Divergence.")
    b.add_p("Di sisi makroekonomi, struktur pergerakan harga emas pada skala jangka panjang (Daily dan H4) menciptakan batas-batas penahan likuiditas struktural yang membatasi ruang jelajah harga intraday. Penelitian deret waktu finansial yang mengisolasi diri pada kerangka waktu tunggal (single-timeframe M15) rentan terjebak dalam perangkap derau (noise trap) karena tidak mempertimbangkan bias tren multi-timeframe yang lebih tinggi.")
    b.add_p("Berbagai penelitian terdahulu telah menerapkan algoritma machine learning seperti Support Vector Machine (SVM), Artificial Neural Network (ANN), dan Random Forest untuk memprediksi deret waktu finansial. Namun, mayoritas penelitian sebelumnya menghadapi empat kelemahan metodologis mendasar:")
    b.add_p("Pertama, formulasi prediksi sering kali diarahkan pada regresi harga nominal (Close_t+1) atau klasifikasi biner titik waktu tetap (Close_t+5 > Close_t). Formulasi titik waktu ini menderita Path-Independence Fallacy, di mana model mengabaikan risiko fluktuasi intrabar yang dapat memicu eksekusi Stop Loss sebelum target waktu tercapai.")
    b.add_p("Kedua, fitur yang digunakan sering kali menggunakan harga nominal absolut (misalnya $4.150 USD) yang melanggar hukum stasioneritas machine learning berbasis pohon. Algoritma pohon keputusan tidak mampu melakukan ekstrapolasi nilai di luar rentang data historis latih.")
    b.add_p("Ketiga, kerentanan kebocoran informasi masa depan (lookahead bias) dan data leakage akibat ketiadaan boundary purging saat pembagian data deret waktu kronologis.")
    b.add_p("Keempat, evaluasi model sering kali dikaburkan oleh aturan trading bot heuristik eksternal (seperti trailing stop ketat dan filter aturan if-else buatan), sehingga performa yang tercatat bukan mencerminkan kapabilitas murni algoritma machine learning.")
    b.add_p("Untuk menjawab kesenjangan tersebut, penelitian ini menerapkan algoritma Light Gradient Boosting Machine (LightGBM) untuk memprediksi arah pergerakan harga XAUUSD timeframe M15 dengan formulasi multi-kelas berbasis Triple-Barrier Method (López de Prado, 2018). Model dilatih menggunakan 65 fitur kanonikal multidomain yang mencakup geometri candlestick, SMC kausal deterministik, zona struktur harga terintegrasi dalam model (In-Model Intelligence), indikator teknikal momentum-volatilitas, konteks multi-timeframe (H1 dan H4), intermarket DXY, dan makroekonomi.")
    b.add_p("Integritas temporal ditegakkan secara ketat melalui penggunaan closed candle (t-1), delayed activation t-2 pada pola order block, dan penegakan boundary purging sebesar 32 candle M15 (8 jam buffer) pada batas partisi data untuk memastikan zero leakage.")
    b.add_p("Penelitian ini membandingkan kinerja LightGBM Baseline (konfigurasi bawaan) dengan LightGBM Tuned (hasil regularisasi dan optimasi hyperparameter), serta model pembanding XGBoost dan Random Forest. Selain itu, diterapkan selective prediction with reject option untuk mengukur hubungan antara ambang batas keyakinan model dan presisi klasifikasi, serta normalized relative feature gain dan leave-one-domain-out ablation untuk menganalisis kontribusi relatif antardomain fitur.")

    b.add_h2("1.2 Rumusan Masalah")
    b.add_p_no_indent("Berdasarkan latar belakang yang telah diuraikan, rumusan masalah dalam penelitian ini difokuskan pada pengujian performa prediktif model machine learning sebagai berikut:")
    b.add_compact("Bagaimanakah kinerja klasifikasi model LightGBM Baseline dalam memprediksi arah pergerakan harga XAUUSD pada horizon 75 menit menggunakan 65 fitur multidomain?", "1. ")
    b.add_compact("Bagaimanakah perubahan kinerja klasifikasi model LightGBM setelah dilakukan optimasi hyperparameter dan regularisasi (LightGBM Tuned) dibandingkan dengan konfigurasi Baseline serta model benchmark (XGBoost dan Random Forest)?", "2. ")
    b.add_compact("Bagaimanakah kontribusi relatif kelompok fitur multidomain terhadap kinerja model LightGBM berdasarkan analisis Normalized Relative Feature Gain dan pengujian Leave-One-Domain-Out Ablation?", "3. ")

    b.add_h2("1.3 Batasan Masalah")
    b.add_p_no_indent("Untuk menjaga fokus penelitian agar terarah pada pengujian performa prediktif algoritma machine learning dan terbebas dari bias implementasi sekunder, batasan masalah ditentukan sebagai berikut:")
    b.add_compact("Objek instrumen penelitian dibatasi pada pasangan mata uang emas dunia terhadap Dolar AS (XAUUSD) yang diperoleh melalui MetaTrader 5 broker Exness pada timeframe utama 15 menit (M15).", "1. ")
    b.add_compact("Target penelitian diformulasikan sebagai klasifikasi multi-kelas 3-class berbasis Triple-Barrier Method (López de Prado, 2018) pada horizon 5 candle M15 (75 menit) dengan batas Take Profit (+$8.50) dan Stop Loss (-$6.50). Tiga kelas target didefinisikan sebagai: Kelas 1 (BUY Alpha) jika mencapai TP beli sebelum SL; Kelas 2 (SELL Alpha) jika mencapai TP jual sebelum SL; dan Kelas 0 (NOISE / STANDBY) jika menyentuh SL terlebih dahulu atau melewati batas waktu 75 menit tanpa menyentuh kedua barrier.", "2. ")
    b.add_compact("Algoritma utama yang diteliti adalah LightGBM Classifier dalam dua konfigurasi: LightGBM Baseline (parameter default bawaan) dan LightGBM Tuned (parameter hasil optimasi dan regularisasi). Model benchmark yang digunakan sebagai pembanding adalah XGBoost Classifier dan Random Forest Classifier.", "3. ")
    b.add_compact("Rekayasa fitur dibatasi pada 65 fitur kanonikal multidomain yang seluruhnya bersifat stasioner, invarian skala, dan bebas dari nilai nominal dolar mentah, terbagi ke dalam 7 kelompok domain:", "4. ")
    b.add_compact("Geometri Candlestick (3 fitur);", "   a. ")
    b.add_compact("Smart Money Concepts (SMC) dan Fibonacci Stasioner (16 fitur);", "   b. ")
    b.add_compact("In-Model Price Action Zones / In-Model Intelligence (6 fitur);", "   c. ")
    b.add_compact("Indikator Teknikal Momentum, Volatilitas, dan Moving Average Ribbon (16 fitur);", "   d. ")
    b.add_compact("Multi-Timeframe XAUUSD H1 dan H4 (6 fitur);", "   e. ")
    b.add_compact("Intermarket Indeks Dolar DXY dan SMT Divergence (13 fitur);", "   f. ")
    b.add_compact("Proksi Makroekonomi Struktur Jangka Panjang Daily dan H4 (5 fitur).", "   g. ")
    b.add_compact("Variabel makroekonomi dibatasi pada proksi posisi struktur harga jangka panjang Daily dan H4 (Macro D1 Pos, Macro H4 Pos, Channel 400 Pos, serta jarak terhadap Support/Resistance Daily) dan intermarket DXY. Penelitian tidak menggunakan nilai rilis data ekonomi aktual, angka forecast, surprise rate, maupun kalender biner statis.", "5. ")
    b.add_compact("Seluruh fitur dihitung secara deterministik hanya menggunakan closed candle yang telah tertutup sempurna pada waktu observasi t (t-1). Untuk fitur Order Block diterapkan delayed activation t-2, dan seluruh data multi-timeframe menggunakan shift kausal. Boundary purging diterapkan sebesar buffer 32 candle M15 (8 jam) pada batas partisi data latih dan validasi untuk memastikan nol tumpang tindih temporal terhadap lookback window fitur.", "6. ")
    b.add_compact("Pembagian dataset dilakukan secara kronologis berurutan tanpa pengacakan (no shuffle) menjadi data latih (training), data validasi (validation), dan data uji independen out-of-sample (test set).", "7. ")
    b.add_compact("Evaluasi model difokuskan pada metrik standar evaluasi machine learning multi-kelas: Multiclass ROC-AUC (One-vs-Rest), Log Loss, Brier Score, Macro Precision, Macro Recall, Macro F1-Score, dan Directional Accuracy. Analisis komparatif mencakup selective thresholding, normalized relative feature gain, dan leave-one-domain-out ablation.", "8. ")
    b.add_compact("Model beroperasi dengan bobot beku (frozen static model) tanpa mekanisme retraining online selama masa pengujian out-of-sample dan operasional, guna menjamin integritas kausalitas dan mencegah kebocoran informasi masa depan.", "9. ")
    b.add_compact("Pengujian operasional (forward testing) melalui MetaTrader 5 diposisikan sebagai studi observasional operasional untuk memvalidasi inferensi deterministik sistem secara real-time tanpa intervensi filter aturan bot heuristik eksternal (Zero Heuristic Intervention / In-Model Intelligence murni). Pengujian tidak ditujukan untuk mengklaim profitabilitas portofolio finansial jangka panjang.", "10. ")
    b.add_compact("Lingkungan komputasi dan implementasi dibangun menggunakan bahasa pemrograman Python 3.13 dan pustaka ilmiah: LightGBM, XGBoost, scikit-learn, MetaTrader5, pandas, numpy, scipy, dan joblib.", "11. ")

    b.add_h2("1.4 Tujuan Penelitian")
    b.add_p_no_indent("Berdasarkan rumusan masalah yang telah ditetapkan, tujuan penelitian ini adalah:")
    b.add_compact("Mengukur, menganalisis, dan mendokumentasikan kinerja klasifikasi model LightGBM Baseline dalam memprediksi arah pergerakan harga XAUUSD pada horizon 75 menit menggunakan 65 fitur multidomain.", "1. ")
    b.add_compact("Menganalisis perbandingan perubahan kinerja klasifikasi model LightGBM setelah dilakukan optimasi hyperparameter dan regularisasi (LightGBM Tuned) terhadap konfigurasi Baseline serta model benchmark XGBoost dan Random Forest pada data uji out-of-sample.", "2. ")
    b.add_compact("Menganalisis kontribusi relatif masing-masing kelompok fitur multidomain terhadap proses pengambilan keputusan model LightGBM melalui Normalized Relative Feature Gain dan uji Leave-One-Domain-Out Ablation.", "3. ")

    b.add_h2("1.5 Manfaat Penelitian")
    b.add_p_no_indent("Penelitian ini diharapkan memberikan kontribusi nyata sebagai berikut:")
    b.add_compact("Manfaat Teoretis: Memberikan kontribusi ilmiah dalam bidang data science dan applied machine learning mengenai metodologi prediksi deret waktu finansial yang bebas lookahead bias, formulasi matematis konsep SMC/ICT yang terukur, dan penerapan Triple-Barrier Method multi-kelas untuk mengatasi Path-Independence Fallacy.", "1. ")
    b.add_compact("Manfaat Praktis: Menghasilkan arsitektur sistem pendukung keputusan (Decision Support System) yang transparan, terkalibrasi, dan mampu menyajikan probabilitas keyakinan arah pasar secara objektif bagi analis pasar dan pengembang sistem kuantitatif.", "2. ")

    b.add_h2("1.6 Tahapan Penelitian")
    b.add_p_no_indent("Metodologi pelaksanaan penelitian mengadaptasi standar industri CRISP-DM (Cross-Industry Standard Process for Data Mining) yang disesuaikan untuk deret waktu finansial:")
    b.add_compact("Pemahaman Masalah (Business/Research Understanding): Mengidentifikasi masalah kebocoran data, merumuskan target Triple-Barrier 3-kelas, dan menetapkan horizon 75 menit.", "1. ")
    b.add_compact("Pemahaman Data (Data Understanding): Mengumpulkan data XAUUSD M15, H1, H4, dan DXY M15 dari terminal MetaTrader 5 broker Exness.", "2. ")
    b.add_compact("Persiapan Data (Data Preparation): Sinkronisasi timeline, rekayasa 65 fitur stasioner, pelabelan Triple-Barrier, pembagian kronologis train/val/test, dan penerapan boundary purging 32 bar.", "3. ")
    b.add_compact("Pemodelan (Modeling): Melatih model LightGBM Baseline, melakukan tuning hyperparameter untuk LightGBM Tuned, serta melatih model pembanding XGBoost dan Random Forest.", "4. ")
    b.add_compact("Evaluasi (Evaluation): Evaluasi komparatif metrik klasifikasi (AUC, F1, Log Loss, Brier Score), analisis selective thresholding, feature gain, dan leave-one-domain-out ablation.", "5. ")
    b.add_compact("Penerapan & Pengujian Operasional (Deployment & Operational Testing): Menghubungkan model beku ke terminal MetaTrader 5 via Python API untuk mencatat inferensi live deterministik secara forward testing.", "6. ")

    b.add_h2("1.7 Sistematika Penulisan")
    b.add_p_no_indent("Sistematika penulisan naskah skripsi ini disusun dalam lima bab:")
    b.add_compact("BAB I PENDAHULUAN: Berisi latar belakang masalah, rumusan masalah, batasan masalah, tujuan penelitian, manfaat penelitian, tahapan penelitian, dan sistematika penulisan.", "• ")
    b.add_compact("BAB II TINJAUAN PUSTAKA: Membahas landasan teori XAUUSD, DXY, multi-timeframe, formalisasi matematis SMC/ICT, Triple-Barrier Method 3-kelas, algoritma LightGBM, XGBoost, Random Forest, selective prediction, metrik evaluasi multi-kelas, feature gain dan ablasi, serta studi penelitian terdahulu.", "• ")
    b.add_compact("BAB III METODOLOGI PENELITIAN: Membahas prosedur penelitian operasional, protokol data, rekayasa 65 fitur kanonikal, boundary purging, konfigurasi model Baseline dan Tuned, selective thresholding, rancangan pengujian komparatif, dan arsitektur pengujian operasional.", "• ")
    b.add_compact("BAB IV HASIL DAN PEMBAHASAN: Menyajikan temuan empiris pengujian model, perbandingan Baseline vs Tuned, perbandingan benchmark, analisis selective thresholding, feature gain, uji ablasi domain, dan evaluasi pengujian operasional.", "• ")
    b.add_compact("BAB V PENUTUP: Menyajikan kesimpulan komprehensif yang menjawab seluruh rumusan masalah penelitian serta saran terarah untuk pengembangan penelitian selanjutnya.", "• ")

    # ==========================================
    # BAB II: TINJAUAN PUSTAKA
    # ==========================================
    b.doc.add_page_break()
    b.add_chapter_title("BAB II", "TINJAUAN PUSTAKA")

    b.add_h2("2.1 XAUUSD dan Karakteristik Deret Waktu Finansial")
    b.add_p("XAUUSD merupakan simbol perdagangan derivatif yang merepresentasikan nilai satu troy ounce emas murni (XAU) dalam denominasi Dolar Amerika Serikat (USD). Deret waktu finansial XAUUSD memiliki karakteristik non-stasioner, distribusi leptokurtik (fat-tailed), serta penggumpalan volatilitas (volatility clustering).")
    b.add_p("Untuk menganalisis dinamika harga secara matematis, perubahan harga dinyatakan dalam bentuk imbal hasil logaritmik (log return):")
    b.add_equation_box([
        ("R", True), ("t", True, True),
        (" = ln ( P", False), ("t", True, True), (" / P", False), ("t-1", True, True), (")", False)
    ], "2.1")
    b.add_p_no_indent("di mana Rt adalah imbal hasil logaritmik, Pt adalah harga penutupan periode t, dan Pt-1 adalah harga penutupan periode sebelumnya.")

    b.add_h2("2.2 Indeks Dolar AS dan Informasi Intermarket")
    b.add_p("Indeks Dolar AS (DXY) mengukur nilai tukar Dolar AS terhadap sekeranjang enam mata uang utama dunia. Karena emas dihargai dalam dolar, hubungan intermarket XAUUSD dan DXY secara teoritis dan empiris menunjukkan korelasi negatif yang kuat. Informasi arah tren, momentum RSI, dan posisi support/resistance DXY memberikan konfirmasi intermarket bagi pergerakan emas.")

    b.add_h2("2.3 Analisis Multi-Timeframe")
    b.add_p("Analisis multi-timeframe merupakan metodologi analisis di mana pergerakan harga pada kerangka waktu eksekusi (M15) dikontekstualisasikan dengan tren kerangka waktu yang lebih tinggi (H1 dan H4). Integrasi multi-timeframe membedakan antara pergerakan korektif sesaat dengan gelombang ekspansi tren utama.")

    b.add_h2("2.4 Smart Money Concepts dan Formalisasi Matematis ICT")
    b.add_p("Smart Money Concepts (SMC) dan Inner Circle Trader (ICT) adalah paradigma analisis aksi harga yang melacak akumulasi dan distribusi likuiditas pelaku pasar institusional. Dalam analisis ritel, konsep ini sering dikritik karena sarat interpretasi visual subjektif. Dalam penelitian ini, seluruh konsep SMC diterjemahkan ke dalam aturan algoritmik deterministik kausal:")
    b.add_h3("2.4.1 Fair Value Gap (FVG)")
    b.add_p("FVG merepresentasikan ketidakseimbangan harga 3 lilin. FVG Bullish terjadi jika Low candle t lebih tinggi dari High candle t-2: FVG_Bull = 1 jika Low_t > High_t-2, dan 0 lainnya.")
    b.add_h3("2.4.2 Order Block (OB)")
    b.add_p("Order Block merepresentasikan jejak akumulasi institusional sebelum pergerakan impulsif. Untuk mencegah lookahead bias, OB diformulasikan dengan delayed activation t-2, di mana lilin berlawanan arah pada t-2 dikonfirmasi oleh lilin impulsif pada t.")
    b.add_h3("2.4.3 Break of Structure (BOS) dan Change of Character (CHoCH)")
    b.add_p("BOS terjadi ketika harga menembus level swing high/low sebelumnya searah tren. CHoCH menandai pembalikan arah struktur pasar ketika penembusan swing berlawanan dengan arah momentum historis 20 periode.")
    b.add_h3("2.4.4 Liquidity Sweep")
    b.add_p("Liquidity Sweep mendeteksi penolakan palsu (false breakout) di mana sumbu lilin (wick) menembus batas swing high/low tetapi harga penutupan kembali berada di dalam area batas.")

    b.add_h2("2.5 Lookahead Bias, Data Leakage, dan Boundary Purging")
    b.add_p("Lookahead bias terjadi apabila informasi masa depan yang belum terjadi pada waktu t digunakan dalam rekayasa fitur. Data leakage terjadi jika terdapat tumpang tindih target antarpembagian data. Untuk mengeliminasi risiko ini, penelitian menerapkan: (1) closed candle kausal (t-1), (2) delayed activation t-2, dan (3) boundary purging sebesar 32 candle M15 (8 jam buffer) pada batas partisi data latih dan validasi.")

    b.add_h2("2.6 Formulasi Target Klasifikasi Multi-Kelas Berbasis Triple-Barrier Method")
    b.add_p("Penelitian ini mengadopsi Triple-Barrier Method (López de Prado, 2018) untuk melenyapkan Path-Independence Fallacy pada pelabelan titik waktu tetap. Target ditentukan oleh batas Take Profit (+$8.50), Stop Loss (-$6.50), dan batas waktu 5 candle M15 (75 menit):")
    b.add_equation_box([
        ("Y", True), ("t", True, True),
        (" = 1  jika  High", False), ("t+k", True, True), (" \u2265 P", False), ("0", True, True),
        (" + TP  sebelum  Low", False), ("t+k", True, True), (" \u2264 P", False), ("0", True, True), (" - SL  (k \u2264 5)   [BUY Alpha]", False)
    ], "2.2a")
    b.add_equation_box([
        ("Y", True), ("t", True, True),
        (" = 2  jika  Low", False), ("t+k", True, True), (" \u2264 P", False), ("0", True, True),
        (" - TP  sebelum  High", False), ("t+k", True, True), (" \u2265 P", False), ("0", True, True), (" + SL  (k \u2264 5)   [SELL Alpha]", False)
    ], "2.2b")
    b.add_equation_box([
        ("Y", True), ("t", True, True),
        (" = 0  jika menyentuh SL terlebih dahulu atau melewati batas waktu 75 menit   [NOISE / STANDBY]", False)
    ], "2.2c")
    b.add_p("Formulasi ini menghasilkan Risk-to-Reward Ratio (RRR) positif 1.31:1 ($8.50 TP vs $6.50 SL).")

    b.add_h2("2.7 Light Gradient Boosting Machine (LightGBM)")
    b.add_p("LightGBM merupakan algoritma boosting pohon keputusan berbasis Gradient-based One-Side Sampling (GOSS) dan Exclusive Feature Bundling (EFB) dengan pertumbuhan pohon leaf-wise. Algoritma ini meminimalkan multiclass log loss secara efisien pada dataset berdimensi tinggi.")
    b.add_h3("2.7.1 LightGBM Baseline")
    b.add_p("LightGBM Baseline menggunakan parameter default: n_estimators = 100, learning_rate = 0.1, num_leaves = 31, min_child_samples = 20, subsample = 1.0, colsample_bytree = 1.0, reg_alpha = 0, reg_lambda = 0, objective = 'multiclass', num_class = 3.")
    b.add_h3("2.7.2 LightGBM Tuned")
    b.add_p("LightGBM Tuned menerapkan regularisasi ketat untuk mengatasi overfitting pada data berderau: n_estimators = 300, learning_rate = 0.03, num_leaves = 24, min_child_samples = 50, subsample = 0.8, subsample_freq = 1, colsample_bytree = 0.7, reg_alpha = 0.1, reg_lambda = 1.0, class_weight = None (Natural Probability Calibration), objective = 'multiclass', num_class = 3.")
    b.add_p("Pilihan `class_weight = None` terbukti krusial secara ilmiah. Penggunaan pembobotan buatan `class_weight = balanced` pada data finansial terbukti melipatgandakan bobot derau pasar hingga mendistorsi estimasi probabilitas dan memicu false signal pada fase konsolidasi.")

    b.add_h2("2.8 Model Pembanding: XGBoost dan Random Forest")
    b.add_p("XGBoost menerapkan pemangkasan pohon level-wise dan regularisasi Hessian kuadrat. Random Forest menerapkan bagging pohon independen. Keduanya digunakan sebagai tolok ukur komparatif untuk menguji keunggulan komputasi dan akurasi LightGBM.")

    b.add_h2("2.9 Selective Prediction dengan Reject Option")
    b.add_p("Untuk menjawab bagaimana model mengubah fitur menjadi keputusan probabilitas, pohon LightGBM menghasilkan margin mentah (log-odds) zk(x) untuk setiap kelas k in {0, 1, 2}. Margin mentah dikonversikan menjadi probabilitas terkalibrasi melalui fungsi Softmax:")
    b.add_equation_box([
        ("P(Y = k | x) = exp( z", False), ("k", True, True), ("(x) ) / \u2211 exp( z", False), ("j", True, True), ("(x) )", False)
    ], "2.3")
    b.add_p("Mekanisme Selective Prediction with Reject Option menetapkan aturan keputusan berbasis ambang batas theta:")
    b.add_equation_box([
        ("Decision(x) = BUY jika P(Y=1) \u2265 \u03b8 ;   SELL jika P(Y=2) \u2265 \u03b8 ;   STANDBY lainnya", False)
    ], "2.4")
    b.add_p("Pengujian dilakukan pada rentang ambang keyakinan theta in {0.50, 0.55, 0.58, 0.60, 0.62, 0.65}.")

    b.add_h2("2.10 Metrik Evaluasi Data Science Murni")
    b.add_p("Penelitian menggunakan metrik standar klasifikasi pembelajaran mesin: Multiclass ROC-AUC One-vs-Rest, Log Loss, Brier Score, Macro Precision, Macro Recall, Macro F1-Score, dan Directional Accuracy. Evaluasi tidak menggunakan metrik portofolio atau saldo dolar broker.")

    b.add_h2("2.11 Feature Gain dan Ablation Study")
    b.add_p("Kontribusi fitur diukur melalui Normalized Relative Feature Gain. Pengujian Leave-One-Domain-Out Ablation dilakukan dengan melatih ulang model setelah mengeliminasi satu kelompok fitur untuk mengukur dampak kausal domain tersebut terhadap performa model.")

    b.add_h2("2.12 MetaTrader 5 Python API")
    b.add_p("Pustaka MetaTrader5 memfasilitasi integrasi langsung antara model inferensi Python dan terminal perdagangan untuk penarikan data bar historis dan eksekusi forward testing.")

    b.add_h2("2.13 Penelitian Terdahulu dan Posisi Penelitian")
    b.add_p("Tabel 2.1 menyajikan pemetaan komparatif posisi penelitian terhadap literatur terdahulu, menyoroti orisinalitas dalam integrasi 65 fitur multidomain, Triple-Barrier 3-kelas, dan eliminasi lookahead bias.")

    # Matriks Penelitian Terdahulu
    t21_data = [
        ["Peneliti & Tahun", "Metode & Model", "Instrumen & TF", "Fitur yang Digunakan", "Kelemahan / Research Gap yang Dijawab"],
        ["Prastyo et al. (2025)", "Random Forest Regressor", "XAUUSD Daily", "Fitur teknikal nominal", "Extrapolation failure saat harga cetak ATH; R2 negatif (-1.97). Dijawab: LightGBM leaf-wise & fitur rasio stasioner."],
        ["Gono et al. (2023)", "SVM & Linear Regression", "Forex Intraday", "Single-timeframe internal", "Terjebak noise single timeframe. Dijawab: Fusi multi-timeframe H1/H4."],
        ["Nasrul et al. (2021)", "ANN Backpropagation", "XAUUSD H1", "RSI, MACD, Stochastic", "Prediksi titik waktu (Path-Independence Fallacy). Dijawab: Triple-Barrier Method 3-kelas."],
        ["Penelitian Ini (2026)", "LightGBM Multiclass Tuned", "XAUUSD M15", "65 Fitur Multidomain Stasioner", "Mengatasi Path-Independence Fallacy, zero lookahead bias, in-model intelligence tanpa bot filter eksternal."]
    ]
    col_widths_t21 = [Inches(1.10), Inches(1.15), Inches(0.95), Inches(1.20), Inches(1.80)]
    b.add_table_custom(t21_data, col_widths_t21, "Tabel 2.1 Matriks Penelitian Terdahulu dan Posisi Penelitian")

    # ==========================================
    # BAB III: METODOLOGI PENELITIAN
    # ==========================================
    b.doc.add_page_break()
    b.add_chapter_title("BAB III", "METODOLOGI PENELITIAN")

    b.add_h2("3.1 Tahapan Penelitian")
    b.add_p("Metodologi penelitian dirancang secara sistematis mengikuti kerangka kerja CRISP-DM untuk deret waktu finansial yang mengedepankan kausalitas temporal tanpa kebocoran informasi.")

    b.add_h2("3.2 Pengumpulan Data")
    b.add_p("Data deret waktu diambil dari server MetaTrader 5 broker Exness, mencakup: (1) XAUUSD M15 sebanyak 25.000 candle, (2) XAUUSD H1 sebanyak 8.000 candle, (3) XAUUSD H4 sebanyak 2.500 candle, dan (4) DXY M15 sebanyak 25.000 candle.")

    b.add_h2("3.3 Prapengolahan dan Penyelarasan Data")
    b.add_p("Penyelarasan dilakukan dengan menetapkan XAUUSD M15 sebagai sumbu waktu utama. Data H1 dan H4 diselaraskan menggunakan closed candle t-1. Dataset dibagi secara kronologis berurutan: 70% data latih, 15% data validasi, dan 15% data uji out-of-sample independen. Boundary purging sebesar 32 candle M15 (8 jam buffer) diterapkan pada batas partisi untuk menjamin nol tumpang tindih temporal.")

    b.add_h2("3.4 Rekayasa Fitur")
    b.add_p("Penelitian merancang 65 fitur kanonikal multidomain yang seluruhnya stasioner dan invarian skala. Ringkasan taksonomi 65 fitur disajikan pada Tabel 3.1.")

    # TABEL 3.1 65 FITUR KANONIKAL
    t31_data = [
        ["No", "Nama Fitur", "Kategori Domain", "Formulasi Matematis Ringkas", "Tipe Data"],
        ["1-3", "Body_Ratio, Lower/Upper_Wick_Ratio", "Geometri Candlestick", "|Close - Open| / (High - Low + eps)", "Rasio [0, 1]"],
        ["4-5", "FVG_Bull, FVG_Bear", "Smart Money Concepts", "Low_t > High_t-2 ; High_t < Low_t-2", "Biner {0, 1}"],
        ["6-7", "Dist_Support, Dist_Resistance", "SMC S&R Stasioner", "(Close - SwingLow20)/Close ; (SwingHigh20 - Close)/Close", "Relatif >= 0"],
        ["8-9", "BOS_Bull, BOS_Bear", "SMC Trend Breakout", "Close_t > max(High_20) ; Close_t < min(Low_20)", "Biner {0, 1}"],
        ["10-11", "CHoCH_Bull, CHoCH_Bear", "SMC Rezim Reversal", "Break swing berlawanan tren momentum 20", "Biner {0, 1}"],
        ["12-13", "Liquidity_Sweep_High/Low", "SMC False Breakout", "High > SwingHigh & Close < SwingHigh", "Biner {0, 1}"],
        ["14-15", "Order_Block_Bull/Bear", "SMC Kausal (t-2)", "BearCandle_t-2 & ImpulsiveBull_t", "Biner {0, 1}"],
        ["16-19", "Fibo_Pos_100, Fibo_Dist_382/500/618", "Fibonacci Retracement", "(Close - FiboLevel) / Close", "Rasio Relatif"],
        ["20-22", "RSI_14, BB_Bandwidth, BB_Pos", "Teknikal Momentum & Vol", "RSI 14 ; 4*sigma/SMA ; (Close - LowerBB)/(4*sigma)", "Numerik"],
        ["23-27", "XAU_Return_1, ATR_14, ADX_14, Volume_Ratio, Swing_Range_Ratio", "Volatilitas & Rentang", "ln(Pt/Pt-1) ; ATR14 ; ADX14 ; Vol/SMA(Vol) ; (High20 - Low20)/Close", "Numerik Stasioner"],
        ["28-33", "Zone_A_Bounce_Bull/Bear, Zone_B_Prox_Bull/Bear, Zone_Clearance_Safe_Bull/Bear", "In-Model Intelligence Zones", "Konfirmasi rejection dan ruang jelajah target dalam bobot model", "Biner {0, 1}"],
        ["34-39", "EMA_9_Cross_26_Bull, Dist_EMA9/26, Spread_EMA_9_26, Pullback_EMA_Bull/Bear", "Moving Average Ribbon", "Persilangan EMA, deviasi relatif EMA terhdap Close, dan konfirmasi pullback", "Numerik & Biner"],
        ["40-43", "DXY_Return_1/3, DXY_Trend, XAU_DXY_Ratio_Return", "Intermarket DXY Makro", "Return 1 & 3 bar DXY, rezim tren DXY, dan return rasio XAU/DXY", "Numerik Stasioner"],
        ["44-48", "DXY_Dist_Resistance/Support, DXY_At_Supply/Demand_POI, DXY_RSI_14", "Intermarket DXY Price Action", "Jarak S&R DXY, proksimitas POI likuiditas DXY, dan RSI 14 DXY", "Numerik & Biner"],
        ["49-52", "DXY_BOS_Bull/Bear, SMT_Divergence_Bull/Bear", "Intermarket SMT Divergence", "Break struktur DXY dan divergensi XAU vs DXY (Smart Money Tool)", "Biner {0, 1}"],
        ["53-58", "Trend_H1/H4_Bull, Trend_H1/H4_Strong, H1/H4_Dist_EMA50", "Multi-Timeframe Context", "Rezim tren EMA50 H1/H4, golden cross EMA50/200, dan deviasi relatif", "Numerik & Biner"],
        ["59-63", "Macro_D1_Pos, Dist_Macro_D1_Resistance/Support, Macro_H4_Pos, Channel_400_Pos", "Proksi Makro Jangka Panjang", "Posisi rentang Daily/H4 dan kanal regresi 400 bar M15 invarian skala", "Rasio Relatif [0, 1]"],
        ["64-65", "Stoch_RSI_K, Stoch_RSI_D", "Osilator Siklus Ekstrem", "Stochastic of RSI periode 14", "Skala [0, 100]"]
    ]
    col_widths_t31 = [Inches(0.60), Inches(1.50), Inches(1.20), Inches(2.20), Inches(0.90)]
    b.add_table_custom(t31_data, col_widths_t31, "Tabel 3.1 Taksonomi 65 Fitur Kanonikal Multidomain In-Model Intelligence")

    b.add_h2("3.5 Formulasi Target")
    b.add_p("Target penelitian menggunakan formulasi Triple-Barrier Method 3-kelas: Kelas 1 (BUY Alpha) jika High mencapai TP +$8.50 sebelum Low menyentuh SL -$6.50 dalam 5 candle; Kelas 2 (SELL Alpha) jika Low mencapai TP -$8.50 sebelum High menyentuh SL +$6.50 dalam 5 candle; dan Kelas 0 (NOISE / STANDBY) jika menyentuh batas risiko atau melewati batas waktu 75 menit.")

    b.add_h2("3.6 Pemodelan")
    b.add_p("Eksperimen pemodelan membandingkan konfigurasi LightGBM Baseline dan LightGBM Tuned:")

    # TABEL 3.2 PARAMETER BASELINE
    t32_data = [
        ["Hyperparameter", "Nilai Konfigurasi Baseline"],
        ["Algoritma", "LightGBM Classifier"],
        ["n_estimators", "100"],
        ["learning_rate", "0.10"],
        ["num_leaves", "31"],
        ["min_child_samples", "20"],
        ["subsample (bagging_fraction)", "1.00"],
        ["colsample_bytree (feature_fraction)", "1.00"],
        ["reg_alpha (L1) / reg_lambda (L2)", "0.0 / 0.0"],
        ["class_weight", "None (Natural Frequency)"],
        ["objective / num_class", "'multiclass' / 3"]
    ]
    col_widths_t32 = [Inches(2.70), Inches(2.70)]
    b.add_table_custom(t32_data, col_widths_t32, "Tabel 3.2 Konfigurasi Parameter LightGBM Baseline")

    # TABEL 3.3 PARAMETER TUNED
    t33_data = [
        ["Hyperparameter", "Nilai Konfigurasi Tuned"],
        ["Algoritma", "LightGBM Classifier"],
        ["n_estimators", "300"],
        ["learning_rate", "0.03"],
        ["num_leaves", "24"],
        ["min_child_samples", "50"],
        ["subsample (bagging_fraction)", "0.80 (subsample_freq = 1)"],
        ["colsample_bytree (feature_fraction)", "0.70"],
        ["reg_alpha (L1) / reg_lambda (L2)", "0.10 / 1.00"],
        ["class_weight", "None (Natural Probability Calibration)"],
        ["objective / num_class", "'multiclass' / 3"]
    ]
    col_widths_t33 = [Inches(2.70), Inches(2.70)]
    b.add_table_custom(t33_data, col_widths_t33, "Tabel 3.3 Konfigurasi Parameter LightGBM Tuned")

    b.add_h3("3.6.5 Protokol Pembekuan Model (Zero Online Retraining)")
    b.add_p("Model dibekukan (frozen static weights) setelah proses pelatihan pada data latih dan validasi selesai. Penelitian secara tegas meniadakan fitur retraining online selama pengujian out-of-sample dan forward testing operasional guna menjaga kepatuhan kausalitas temporal dan mencegah data leakage.")

    b.add_h2("3.7 Selective Prediction dengan Reject Option")
    b.add_p("Probabilitas kelas dihasilkan melalui fungsi Softmax. Keputusan transaksi hanya dieksekusi jika P(BUY) >= theta atau P(SELL) >= theta, sedangkan probabilitas di bawah ambang diklasifikasikan sebagai STANDBY. Ambang batas diuji pada nilai theta in {0.50, 0.55, 0.58, 0.60, 0.62, 0.65}.")

    b.add_h2("3.8 Analisis Kontribusi Fitur dan Uji Ablasi")
    b.add_p("Kontribusi relatif fitur dihitung menggunakan Normalized Relative Feature Gain. Pengujian Leave-One-Domain-Out Ablation dilakukan pada 7 kelompok domain untuk mengukur signifikansi independen tiap kelompok informasi.")

    b.add_h2("3.9 Lingkungan Pengembangan")
    b.add_p("Pengembangan dilakukan pada sistem operasi Windows 11 menggunakan Python 3.13, Visual Studio Code, terminal MetaTrader 5 Exness, serta pustaka LightGBM, XGBoost, scikit-learn, pandas, dan numpy.")

    b.add_h2("3.10 Rancangan Pengujian")
    b.add_p("Rancangan pengujian terdiri atas 6 eksperimen terstruktur:")
    b.add_compact("Pengujian Kinerja LightGBM Baseline pada data uji out-of-sample;", "1. ")
    b.add_compact("Pengujian Komparasi Kinerja LightGBM Baseline vs LightGBM Tuned;", "2. ")
    b.add_compact("Pengujian Komparasi Terhadap Model Benchmark (XGBoost dan Random Forest);", "3. ")
    b.add_compact("Pengujian Selective Prediction pada berbagai variasi ambang batas keyakinan (theta);", "4. ")
    b.add_compact("Analisis Normalized Relative Feature Gain dan Uji Leave-One-Domain-Out Ablation;", "5. ")
    b.add_compact("Pengujian Operasional Forward Testing Murni (Zero Heuristic Intervention / In-Model Intelligence) melalui terminal MetaTrader 5 sebagai studi observasional.", "6. ")

    b.add_h2("3.11 Ringkasan Prosedur Penelitian")
    b.add_p_no_indent("Secara ringkas, prosedur operasional penelitian dilaksanakan melalui langkah-langkah berikut:")
    b.add_compact("Mengunduh data historis XAUUSD M15, H1, H4, dan DXY M15 dari MetaTrader 5 broker Exness.", "1. ")
    b.add_compact("Menetapkan timeline XAUUSD M15 sebagai basis waktu utama dan menyelaraskan seluruh data dengan forward-fill kausal.", "2. ")
    b.add_compact("Mengekstraksi 65 fitur kanonikal multidomain stasioner hanya menggunakan closed candle lampau.", "3. ")
    b.add_compact("Menerapkan pelabelan target Triple-Barrier Method 3-kelas (TP $8.50, SL $6.50, horizon 75 menit).", "4. ")
    b.add_compact("Membagi dataset secara kronologis (70% Train, 15% Val, 15% Test) dan menerapkan boundary purging 32 bar.", "5. ")
    b.add_compact("Melatih model LightGBM Baseline dengan parameter default.", "6. ")
    b.add_compact("Melakukan tuning hyperparameter dan regularisasi untuk membangun LightGBM Tuned.", "7. ")
    b.add_compact("Melatih model pembanding XGBoost dan Random Forest sebagai tolok ukur benchmark.", "8. ")
    b.add_compact("Mengevaluasi kinerja seluruh model pada data uji out-of-sample menggunakan metrik data science.", "9. ")
    b.add_compact("Menguji pengaruh ambang keyakinan selective prediction (Reject Option).", "10. ")
    b.add_compact("Menghitung Normalized Relative Feature Gain dan melaksanakan Leave-One-Domain-Out Ablation.", "11. ")
    b.add_compact("Mengintegrasikan model beku ke terminal MetaTrader 5 untuk pengujian operasional murni (In-Model Intelligence) secara forward testing.", "12. ")
    b.add_compact("Mendokumentasikan seluruh temuan empiris ke dalam naskah skripsi Bab IV dan Bab V.", "13. ")

    # Simpan output berkas DOCX
    out_dir = r"d:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama"
    out_docx = os.path.join(out_dir, "DRAF_LENGKAP_BAB_1_2_3_SKRIPSI_65_FITUR.docx")
    b.doc.save(out_docx)
    print(f"[SUCCESS] Berkas DOCX Terkonsolidasi berhasil diperbarui: {out_docx}")

    # Simpan output berkas Markdown (.md)
    out_md = os.path.join(out_dir, "DRAF_LENGKAP_BAB_1_2_3_SKRIPSI_65_FITUR.md")
    md_lines = []
    for p in b.doc.paragraphs:
        t = p.text.strip()
        if not t:
            continue
        if t.startswith("BAB I") or t.startswith("BAB II") or t.startswith("BAB III"):
            md_lines.append(f"\n# {t.replace(chr(10), ' - ')}\n")
        elif t.startswith("1.") or t.startswith("2.") or t.startswith("3."):
            first_tok = t.split()[0]
            parts = first_tok.split('.')
            if len(parts) == 2 and parts[1].isdigit():
                md_lines.append(f"\n## {t}\n")
            elif len(parts) == 3 and parts[1].isdigit() and parts[2].isdigit():
                md_lines.append(f"\n### {t}\n")
            elif len(parts) == 4 and parts[1].isdigit() and parts[2].isdigit() and parts[3].isdigit():
                md_lines.append(f"\n#### {t}\n")
            elif len(parts) == 2 and parts[1] == '':
                md_lines.append(f"- **{first_tok}** {t[len(first_tok):].strip()}")
            else:
                md_lines.append(t + "\n")
        elif p.paragraph_format.left_indent is not None and p.paragraph_format.first_line_indent is not None:
            md_lines.append(f"- {t}")
        else:
            md_lines.append(f"{t}\n")

    with open(out_md, 'w', encoding='utf-8') as f:
        f.write("\n\n".join(md_lines))
    print(f"[SUCCESS] Berkas Markdown Terkonsolidasi berhasil diperbarui: {out_md}")

if __name__ == '__main__':
    run_consolidation()
