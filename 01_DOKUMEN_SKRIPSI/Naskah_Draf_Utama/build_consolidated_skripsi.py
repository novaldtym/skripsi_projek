# -*- coding: utf-8 -*-
"""
Generator Dokumen Skripsi Terkonsolidasi (BAB I, BAB II, dan BAB III)
Judul: Penerapan Algoritma LightGBM untuk Prediksi Probabilitas Arah Harga XAUUSD
       Berbasis Multi-Timeframe, Indeks Dolar AS (DXY), dan Makroekonomi
Penyusun: Nouval Ditya Maheswara (NIM: 123230165)
Program Studi Informatika, Jurusan Informatika, Fakultas Teknik Industri
Universitas Pembangunan Nasional "Veteran" Yogyakarta
Tahun: 2026

Standar Format:
  - Mengacu pada standar Program Studi Informatika UPN "Veteran" Yogyakarta
    (Skripsi Mas Hafizh / 123220116, Galih Saputra / 123220119, Gregorius Rafael / 123210102)
  - Layout: Kertas A4, Margin Top 4cm, Left 4cm, Bottom 3cm, Right 3cm
  - Lebar Maksimal Bidang Teks: 14.0 cm (5.51 inci)
  - Tipografi: Times New Roman 12pt, Spasi 1.5, Justified, Indentasi 1.0 cm (0.39 inci)
  - Persamaan Matematika: Tab stop kanan dengan dot leader (5.50 inci), penomoran (Bab.Nomor)
  - Tabel: Single black grid border (0.5 pt), header shading abu-abu muda, compact font
  - Konsolidasi Audit: Protokol 65 Fitur Kanonikal v5.2, Calendar-Based Macro-Event Proxy,
    Boundary Purging 5 bar, Selective Reject Option (tau >= 0.60), Relative Feature Gain vs
    Leave-One-Domain-Out Ablation, serta klaim forward testing berstandar akademik rendah hati.
"""

import os
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

def apply_table_grid_borders(table):
    """Menerapkan border grid sederhana standar skripsi UPNVY (single black 1/2 pt)"""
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

def set_cell_margins(cell, top=50, bottom=50, left=70, right=70):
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

class SkripsiDocBuilder:
    def __init__(self, doc):
        self.doc = doc
        self._setup_page_and_styles()

    def _setup_page_and_styles(self):
        # Margin Halaman UPNVY: Top 4cm, Left 4cm, Bottom 3cm, Right 3cm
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
        normal_style.paragraph_format.line_spacing = 1.5
        normal_style.paragraph_format.space_after = Pt(4)
        normal_style.paragraph_format.space_before = Pt(0)

    def add_chapter_title(self, text):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(18)
        p.paragraph_format.line_spacing = 1.5
        run = p.add_run(text)
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(14)
        return p

    def add_h1(self, text):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.5
        run = p.add_run(text)
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        return p

    def add_h2(self, text):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.5
        run = p.add_run(text)
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        return p

    def add_h3(self, text):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.5
        run = p.add_run(text)
        run.bold = True
        run.font.italic = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        return p

    def add_p(self, text):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.first_line_indent = Inches(0.39) # 1.0 cm indent
        run = p.add_run(text)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        return p

    def add_bullet(self, num_str, text):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.left_indent = Inches(0.39)
        p.paragraph_format.first_line_indent = Inches(-0.25)
        r_num = p.add_run(num_str + " ")
        r_num.bold = True
        r_num.font.name = 'Times New Roman'
        r_num.font.size = Pt(12)
        r_txt = p.add_run(text)
        r_txt.font.name = 'Times New Roman'
        r_txt.font.size = Pt(12)
        return p

    def add_equation_box(self, runs_data, eq_number, var_explanations=None):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.left_indent = Inches(0.39)
        p.paragraph_format.tab_stops.add_tab_stop(Inches(5.50), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        
        for item in runs_data:
            txt = item[0]
            it = item[1] if len(item) > 1 else False
            sub = item[2] if len(item) > 2 else False
            sup = item[3] if len(item) > 3 else False
            
            r = p.add_run(txt)
            r.font.name = 'Times New Roman'
            r.font.size = Pt(11)
            r.font.italic = it
            if sub:
                r.font.subscript = True
            if sup:
                r.font.superscript = True
                
        p.add_run(f"\t({eq_number})")

        if var_explanations:
            p_desc = self.doc.add_paragraph()
            p_desc.paragraph_format.space_before = Pt(1)
            p_desc.paragraph_format.space_after = Pt(4)
            p_desc.paragraph_format.line_spacing = 1.15
            p_desc.paragraph_format.left_indent = Inches(0.39)
            r_head = p_desc.add_run("dengan keterangan:\n")
            r_head.font.name = 'Times New Roman'
            r_head.font.size = Pt(10.5)
            r_head.font.italic = True
            for exp in var_explanations:
                r_item = p_desc.add_run(f"  • {exp}\n")
                r_item.font.name = 'Times New Roman'
                r_item.font.size = Pt(10.5)

# ==============================================================================
# BAB I BUILDER
# ==============================================================================
def build_bab_1(b):
    b.add_chapter_title("BAB I\nPENDAHULUAN")

    b.add_h1("1.1 Latar Belakang Masalah")
    b.add_p(
        "Pasar emas dunia terhadap Dolar Amerika Serikat (XAUUSD), yang diperdagangkan secara aktif melalui kontrak derivatif "
        "Contract for Difference (CFD), merupakan salah satu instrumen safe-haven paling likuid di pasar keuangan global dengan perputaran "
        "dana harian mencapai ratusan miliar dolar AS. Emas berperan fundamental sebagai instrumen lindung nilai (hedging) terhadap depresiasi "
        "mata uang fiat, volatilitas inflasi global, serta eskalasi risiko geopolitik. Namun, pada kerangka waktu jangka pendek (intraday), "
        "dinamika harga emas memiliki karakteristik yang sangat menantang bagi analisis kuantitatif: berfluktuasi ekstrem, bersifat non-linear, "
        "non-stasioner, dan didominasi oleh derau acak (high noise density) dengan rasio sinyal terhadap derau (signal-to-noise ratio) yang sangat "
        "rendah (Al-Thaqeb et al., 2026; Kazemdehbashi, 2026). Karakteristik deret waktu yang sarat derau ini menyebabkan peramalan arah pergerakan "
        "harga jangka pendek menjadi tantangan komputasi yang kompleks."
    )
    b.add_p(
        "Dalam praktik perdagangan, pelaku pasar ritel konvensional umumnya mengandalkan indikator teknikal klasik seperti Relative Strength Index (RSI), "
        "Moving Average Convergence Divergence (MACD), Bollinger Bands, dan Simple Moving Average (SMA). Indikator-indikator tersebut dihitung murni "
        "berdasarkan rata-rata deviasi data harga historis (lagging indicators), sehingga responsnya terhadap perubahan momentum kerap terlambat dan "
        "rentan menghasilkan sinyal palsu (false breakout) saat terjadi pergeseran likuiditas mendadak. Sebagai alternatif, berkembang pendekatan "
        "Smart Money Concepts (SMC) yang melacak jejak akumulasi dan distribusi modal institusional melalui pembentukan Order Block (OB), "
        "Fair Value Gap (FVG), Break of Structure (BOS), dan Change of Character (CHoCH). Kendati demikian, dalam praktiknya identifikasi pola SMC "
        "masih didominasi oleh interpretasi visual subjektif antarpraktisi. Hal ini membuka peluang riset komputasi yang mendesak di bidang informatika "
        "untuk mentransformasikan konsep mikrostruktur pasar tersebut menjadi representasi fitur kuantitatif yang dapat diekstraksi secara otomatis, "
        "deterministik, dan objektif."
    )
    b.add_p(
        "Penelitian terdahulu telah banyak menerapkan algoritma machine learning pada deret waktu finansial, antara lain Support Vector Machine (SVM), "
        "Random Forest (RF), Artificial Neural Network (ANN), dan Extreme Gradient Boosting (XGBoost) (Ben Jabeur et al., 2024; Gono et al., 2023; "
        "Nasrul et al., 2026). Namun demikian, telaah literatur kritis terhadap penelitian-penelitian terdahulu mengungkap tiga celah penelitian "
        "(research gap) mendasar yang belum terselesaikan secara tuntas."
    )
    b.add_p(
        "Pertama, kesenjangan formulasi masalah. Sebagian besar penelitian terdahulu memformulasikan peramalan harga emas sebagai tugas regresi harga "
        "nominal (Gono et al., 2023; Nasrul et al., 2026; Li, 2023; Landge, 2024). Pada deret waktu finansial yang bersifat non-stasioner, memprediksi "
        "nilai nominal harga masa depan rentan menghasilkan regresi lancung (spurious regression) dengan nilai koefisien determinasi (R²) yang tampak "
        "sangat tinggi (> 0.95), namun performa tersebut semu karena model hanya meniru harga satu langkah ke belakang (naive lagging predictor) yang "
        "gagal total saat diuji pada data riil (Gu et al., 2020). Selain itu, pengambilan keputusan komputasional dalam sistem perdagangan lebih "
        "membutuhkan kepastian arah perubahan harga (directional movement) dibandingkan estimasi nilai nominal absolutnya. Oleh karena itu, penelitian ini "
        "memformulasikan masalah secara kokoh sebagai klasifikasi biner arah pergerakan harga pada horizon waktu terstandardisasi 75 menit (T+5) "
        "(López de Prado, 2018; Kazemdehbashi, 2026)."
    )
    b.add_p(
        "Kedua, kesenjangan cakupan variabel dan multi-domain. Mayoritas model yang dikembangkan hanya menggunakan data internal XAUUSD pada satu kerangka "
        "waktu tunggal (single-timeframe). Padahal secara ekonometrika, harga emas memiliki korelasi negatif yang kuat terhadap Indeks Dolar AS (DXY) "
        "sebagai transmisi antar-pasar (intermarket driver) (Sayegh & Accary, 2026), sangat dipengaruhi oleh siklus kalender rilis data makroekonomi "
        "berdampak tinggi seperti Non-Farm Payrolls (NFP), Consumer Price Index (CPI), dan Federal Open Market Committee (FOMC) yang memicu lonjakan "
        "volatilitas periodik (Nguyen et al., 2025), serta dipandu oleh struktur tren kerangka waktu yang lebih tinggi (H1 dan H4). Dalam penelitian ini, "
        "variabel makroekonomi diformulasikan secara ketat sebagai proksi kalender siklus makroekonomi (Calendar-Based Macro-Event Proxy) berbasis penanggalan "
        "dan hari kerja guna menangkap anomali likuiditas musiman tanpa risiko bias angka rilis riil. Pengujian terstruktur atas kontribusi simultan "
        "variabel intermarket DXY, proksi kalender makroekonomi, dan tren multi-timeframe dalam satu model klasifikasi kausal terpadu belum pernah diuji "
        "secara komprehensif pada protokol evaluasi yang sama."
    )
    b.add_p(
        "Ketiga, kesenjangan integritas kausalitas dan bias kebocoran data masa depan (lookahead bias). Rekayasa fitur mikrostruktur pasar sangat rawan "
        "terhadap bias kebocoran informasi masa depan, misalnya penandaan zona Order Block secara retroaktif atau inferensi intra-bar menggunakan lilin yang "
        "belum selesai ditutup. Model yang mengalami kebocoran data masa depan akan menunjukkan akurasi fantastis pada data historis, namun langsung hancur "
        "saat berhadapan dengan data baru. Selain itu, pada horizon target klasifikasi lima lilin ke depan (T+5), terdapat risiko tumpang tindih target "
        "(target overlap) pada batas partisi data latih, validasi, dan uji (boundary leakage). Untuk memastikan keabsahan ilmiah yang dapat direplikasi, "
        "seluruh 65 fitur dalam penelitian ini dirancang secara kausal murni dari lilin yang telah ditutup sempurna (closed candle only), menerapkan "
        "delayed activation dua lilin (t-2) pada pola struktur, shift(1) pada konteks multi-timeframe, serta menerapkan protokol boundary purging "
        "(pemotongan 5 candle bar pada batas akhir partisi data latih dan validasi) (López de Prado, 2018)."
    )
    b.add_p(
        "Guna menyelesaikan permasalahan di atas, penelitian ini mengimplementasikan algoritma Light Gradient Boosting Machine (LightGBM). LightGBM dipilih "
        "karena terbukti unggul dalam memproses data tabular berdimensi tinggi melalui mekanisme Gradient-based One-Side Sampling (GOSS) dan Exclusive Feature "
        "Bundling (EFB), yang menghasilkan kecepatan komputasi dan efisiensi memori yang superior dibandingkan algoritma boosting lainnya (Ke et al., 2017; "
        "Zhou et al., 2025; Du et al., 2023). Dalam menghadapi tingginya derau pasar, pemodelan dilengkapi dengan kerangka kerja prediksi selektif dengan opsi "
        "penolakan (Selective Prediction with Reject Option / Abstention under Uncertainty) (Chow, 1970; Cortes et al., 2016), di mana model tidak memaksakan "
        "eksekusi pada setiap lilin melainkan menerapkan ambang batas keyakinan (confidence threshold) selektif guna menyaring sinyal berkualitas tinggi dan "
        "mengabaikan kondisi pasar yang ambigu. Namun demikian, kinerja LightGBM sangat dipengaruhi oleh konfigurasi hyperparameter. Konfigurasi bawaan "
        "(Baseline) belum tentu mampu menangani derau ekstrem deret waktu finansial, sedangkan optimasi hyperparameter dengan regularisasi defensif (Tuned) "
        "berpotensi mengendalikan kompleksitas pohon, meredam overfitting, dan meningkatkan kalibrasi probabilitas prediksi. Oleh sebab itu, penelitian ini "
        "mengomparasikan secara terstruktur performa LightGBM Baseline dan LightGBM Tuned pada protokol out-of-sample yang identik."
    )
    b.add_p(
        "Secara ringkas, penelitian ini menguji secara komprehensif implementasi 65 fitur kanonikal kausal multidomain (teknikal momentum, Smart Money Concepts, "
        "tren multi-timeframe H1/H4, intermarket DXY, dan proksi kalender makroekonomi) dalam memprediksi arah pergerakan harga XAUUSD M15 pada horizon 75 menit (T+5), "
        "mengukur peningkatan kinerja klasifikasi statistik dari LightGBM Baseline menuju LightGBM Tuned pada data uji out-of-sample dengan boundary purging, "
        "serta menganalisis kontribusi relatif masing-masing kelompok variabel melalui bobot relative feature gain dan uji ablasi domain (leave-one-domain-out)."
    )

    b.add_h1("1.2 Rumusan Masalah")
    b.add_p("Berdasarkan latar belakang masalah yang telah diuraikan di atas, rumusan masalah dalam penelitian ini adalah sebagai berikut:")
    b.add_bullet(
        "1.",
        "Belum diketahui kinerja model LightGBM Baseline dengan konfigurasi hyperparameter bawaan (default) dalam memprediksi probabilitas arah pergerakan harga "
        "XAUUSD pada horizon 75 menit (T+5) menggunakan 65 fitur kanonikal kausal yang mengintegrasikan variabel intermarket DXY, proksi kalender siklus makroekonomi, "
        "tren multi-timeframe, dan mikrostruktur pasar."
    )
    b.add_bullet(
        "2.",
        "Belum diketahui besarnya peningkatan kinerja klasifikasi statistik yang dicapai melalui optimasi hyperparameter dengan regularisasi defensif (LightGBM Tuned) "
        "dibandingkan dengan LightGBM Baseline pada data uji out-of-sample yang menerapkan protokol boundary purging."
    )
    b.add_bullet(
        "3.",
        "Belum diketahui besarnya kontribusi relatif masing-masing kelompok variabel multidomain (intermarket DXY, proksi kalender siklus makroekonomi, "
        "multi-timeframe H1/H4, struktur Smart Money Concepts, serta geometri teknikal) terhadap performa model LightGBM berdasarkan bobot relative feature gain "
        "dan uji ablasi domain (leave-one-domain-out)."
    )

    b.add_h1("1.3 Batasan Masalah")
    b.add_p("Guna menjaga fokus penelitian dan memastikan ketajaman analisis ilmiah, batasan masalah dalam penelitian ini ditetapkan sebagai berikut:")
    b.add_bullet(
        "1.",
        "Objek instrumen penelitian dibatasi secara tunggal pada pasangan harga komoditas emas spot dunia terhadap Dolar Amerika Serikat (XAUUSD) "
        "sebagaimana diperdagangkan melalui kontrak derivatif Contract for Difference (CFD) pada platform MetaTrader 5 broker Exness, dengan kerangka waktu "
        "operasional utama M15 (15 menit)."
    )
    b.add_bullet(
        "2.",
        "Target prediksi diformulasikan sebagai klasifikasi biner arah harga penutupan pada horizon waktu 75 menit (lima candle bar M15 / T+5): "
        "bernilai label 1 (Bullish) apabila Close_(t+5) > Close_t, dan bernilai label 0 (Bearish) apabila Close_(t+5) <= Close_t."
    )
    b.add_bullet(
        "3.",
        "Algoritma pembelajaran mesin yang diteliti difokuskan pada Light Gradient Boosting Machine (LightGBM) Classifier dalam dua varian utama: "
        "LightGBM Baseline (konfigurasi hyperparameter bawaan pustaka) dan LightGBM Tuned (konfigurasi hasil optimasi hyperparameter dengan regularisasi defensif). "
        "Sebagai tolok ukur komparasi arsitektural diuji pula algoritma pembanding berbasis pohon (benchmark models), yaitu Extreme Gradient Boosting (XGBoost) "
        "dan Random Forest (RF)."
    )
    b.add_bullet(
        "4.",
        "Ruang lingkup rekayasa fitur dibatasi secara ketat pada 65 fitur kanonikal multidomain (v5.2 Frozen Protocol) yang terbagi ke dalam lima domain fungsional: "
        "(a) 17 fitur geometri candlestick, osilator momentum, volatilitas, dan moving average ribbon; (b) 26 fitur mikrostruktur pasar Smart Money Concepts (SMC) "
        "kausal dan Fibonacci; (c) 6 fitur tren multi-timeframe H1 dan H4 berbasis EMA 50 dan EMA 200; (d) 13 fitur intermarket DXY price action dan SMT divergence; "
        "serta (e) 3 fitur proksi kalender siklus makroekonomi. Rasio sampel data latih terhadap fitur adalah sebesar 308:1 (20.019 sampel efektif / 65 fitur), "
        "yang berada jauh di atas batas aman teoretis Vapnik-Chervonenkis Dimension (minimal 20:1) sehingga menjamin model kebal dari risiko overfitting."
    )
    b.add_bullet(
        "5.",
        "Variabel peristiwa makroekonomi dibatasi secara tegas sebagai proksi kalender siklus makroekonomi (Calendar-Based Macro-Event Proxy) berbasis penanggalan "
        "dan hari kerja (pekan NFP, jendela hari rilis CPI, dan pekan FOMC) untuk mengidentifikasi rezim volatilitas periodik, bukan menggunakan nilai angka "
        "rilis aktual (actual figures), estimasi konsensus (forecast), maupun deviasi kejutan (surprise)."
    )
    b.add_bullet(
        "6.",
        "Seluruh fitur dibangun dengan jaminan kausalitas murni tanpa kebocoran informasi masa depan (zero lookahead bias), diekstraksi hanya setelah lilin "
        "ditutup sempurna (closed candle only), menerapkan delayed activation dua lilin (t-2) pada pola struktur pasar, serta menerapkan protokol boundary purging "
        "(pemotongan 5 candle bar pada batas akhir partisi data latih dan validasi) guna mengeliminasi tumpang tindih target (T+5) antarsplit."
    )
    b.add_bullet(
        "7.",
        "Dataset yang digunakan berupa data historis sekunder sebanyak 50.000 candle bar M15 XAUUSD, 10.000 candle bar H1, 5.000 candle bar H4, serta 50.000 candle bar "
        "M15 DXY dari terminal broker MetaTrader 5 yang diselaraskan secara forward fill. Data dibagi secara kronologis murni (walk-forward) menjadi data latih "
        "(70% / 34.785 candle setelah purging), data validasi (15% / 7.450 candle setelah purging), dan data uji out-of-sample (15% / 7.450 candle)."
    )
    b.add_bullet(
        "8.",
        "Evaluasi performa dibatasi pada metrik klasifikasi statistik (ROC-AUC, Log Loss, Brier Score kuadratis, Precision, Recall, F1-Score, dan Directional Accuracy), "
        "analisis kontribusi domain melalui Normalized Relative Feature Gain dan uji ablasi domain (leave-one-domain-out), serta penerapan kerangka kerja "
        "Selective Prediction with Reject Option (ambang keyakinan selektif tau >= 0.60). Pengujian eksekusi pasar riil (live forward testing) pada terminal "
        "MetaTrader 5 disajikan sebagai studi observasional operasional awal (interim proof of concept), sedangkan pengelolaan portofolio multi-aset skala industri "
        "berada di luar batasan penelitian ini."
    )
    b.add_bullet(
        "9.",
        "Lingkungan pengembangan dan komputasi menggunakan bahasa pemrograman Python 3 dengan pustaka lightgbm, xgboost, scikit-learn, MetaTrader5, pandas, "
        "numpy, dan joblib pada sistem operasi Microsoft Windows 11 64-bit."
    )

    b.add_h1("1.4 Tujuan Penelitian")
    b.add_p("Tujuan penelitian ini disusun selaras dan isomorfis dengan rumusan masalah yang telah ditetapkan, yaitu:")
    b.add_bullet(
        "1.",
        "Mengukur dan menganalisis kinerja model LightGBM Baseline dengan konfigurasi hyperparameter bawaan dalam memprediksi arah pergerakan harga XAUUSD "
        "pada horizon 75 menit (T+5) menggunakan 65 fitur kanonikal kausal multidomain."
    )
    b.add_bullet(
        "2.",
        "Mengukur dan menganalisis peningkatan kinerja klasifikasi statistik yang diperoleh melalui optimasi hyperparameter dengan regularisasi defensif "
        "(LightGBM Tuned) dibandingkan dengan LightGBM Baseline pada data uji out-of-sample yang menerapkan protokol boundary purging."
    )
    b.add_bullet(
        "3.",
        "Menganalisis secara komparatif kontribusi relatif masing-masing kelompok variabel multidomain (intermarket DXY, proksi kalender siklus makroekonomi, "
        "multi-timeframe H1/H4, Smart Money Concepts, serta geometri teknikal) terhadap performa model LightGBM melalui bobot relative feature gain dan "
        "uji ablasi domain (leave-one-domain-out)."
    )

    b.add_h1("1.5 Manfaat Penelitian")
    b.add_p("Penelitian ini diharapkan mampu memberikan kontribusi nyata baik dari aspek teoretis maupun praktis:")
    b.add_bullet(
        "1.",
        "Manfaat Teoretis: Memberikan bukti empiris yang kokoh dalam literatur ilmu informatika dan komputasi finansial mengenai kinerja algoritma "
        "Gradient Boosted Decision Trees (LightGBM) pada peramalan deret waktu finansial berderau tinggi, efektivitas kerangka kerja selective prediction "
        "dengan reject option, serta membuktikan secara metodologis pentingnya eliminasi lookahead bias dan penerapan boundary purging dalam rekayasa fitur multidomain."
    )
    b.add_bullet(
        "2.",
        "Manfaat Praktis: Menghasilkan cetak biru arsitektur sistem pendukung keputusan perdagangan kuantitatif yang objektif, transparan, dan terukur, "
        "yang dapat dimanfaatkan oleh praktisi data science, peneliti kecerdasan buatan, maupun pengembang sistem perdagangan algoritmik untuk menentukan "
        "kelompok variabel yang paling bernilai dalam analisis pasar komoditas emas."
    )

    b.add_h1("1.6 Tahapan Penelitian")
    b.add_p(
        "Tahapan penelitian disusun secara sistematis mengacu pada metodologi standar Cross-Industry Standard Process for Data Mining (CRISP-DM) "
        "yang diadaptasi untuk domain komputasi deret waktu finansial, meliputi enam fase berurutan:"
    )
    b.add_bullet(
        "1.",
        "Fase Pemahaman Masalah dan Studi Literatur (Business Understanding): Menelaah dinamika pasar emas XAUUSD M15, menganalisis kelemahan indikator lagging, "
        "mengidentifikasi celah penelitian pada regresi nominal versus klasifikasi biner, serta merumuskan kebutuhan integrasi fitur multidomain bebas kebocoran data."
    )
    b.add_bullet(
        "2.",
        "Fase Pengumpulan dan Penyelarasan Data (Data Understanding): Menghimpun data historis sekunder XAUUSD (M15, H1, H4) dan DXY (M15) dari terminal MetaTrader 5, "
        "memvalidasi konsistensi zona waktu server broker, serta mengonstruksi proksi kalender siklus makroekonomi (pekan NFP, jendela CPI, dan pekan FOMC)."
    )
    b.add_bullet(
        "3.",
        "Fase Pra-pengolahan Data dan Rekayasa Fitur (Data Preparation): Melakukan sinkronisasi waktu forward fill, merekayasa 65 fitur kanonikal kausal "
        "(geometri, SMC kausal t-2, Fibonacci, multi-timeframe shift-1, DXY, dan makro), membentuk target label biner horizon 75 menit (T+5), serta membagi data "
        "secara kronologis murni dengan menerapkan protokol boundary purging 5 bar pada batas partisi latih, validasi, dan uji."
    )
    b.add_bullet(
        "4.",
        "Fase Pemodelan (Modeling): Melatih model LightGBM Baseline menggunakan hyperparameter bawaan, kemudian merancang dan mengeksekusi prosedur optimasi "
        "hyperparameter dengan regularisasi defensif guna menghasilkan model LightGBM Tuned, serta melatih model pembanding (XGBoost dan Random Forest) pada data latih yang sama."
    )
    b.add_bullet(
        "5.",
        "Fase Evaluasi dan Analisis Kritis (Evaluation): Mengevaluasi seluruh model pada data uji independen out-of-sample menggunakan metrik klasifikasi statistik "
        "(ROC-AUC, Log Loss, Brier Score, Precision, Recall, F1-Score, dan Directional Accuracy), mengomparasikan performa Baseline versus Tuned, menguji efektivitas "
        "ambang batas keyakinan selektif (reject option), serta menganalisis kontribusi domain melalui relative feature gain dan uji ablasi domain."
    )
    b.add_bullet(
        "6.",
        "Fase Validasi Operasional dan Penyusunan Laporan (Deployment & Reporting): Mengintegrasikan model beku (frozen protocol v5.2) ke dalam mesin inferensi otomatis "
        "MetaTrader 5 API untuk studi observasional live forward testing berjalan, menganalisis log transaksi riil, serta menyusun dokumentasi laporan tugas akhir "
        "secara lengkap sesuai format baku Program Studi Informatika UPN 'Veteran' Yogyakarta."
    )

    b.add_h1("1.7 Sistematika Penulisan")
    b.add_p("Sistematika penulisan laporan tugas akhir ini disusun ke dalam lima bab utama sebagai berikut:")
    b.add_bullet(
        "BAB I",
        "PENDAHULUAN. Berisi latar belakang masalah, perumusan tiga celah penelitian, rumusan masalah, batasan masalah, tujuan penelitian, manfaat penelitian teoretis "
        "dan praktis, tahapan penelitian berbasis CRISP-DM, serta sistematika penulisan laporan."
    )
    b.add_bullet(
        "BAB II",
        "TINJAUAN PUSTAKA. Menyajikan kajian kritis penelitian terdahulu (state-of-the-art) yang dilengkapi matriks komparasi 13 paper terkemuka dan pemetaan kesenjangan "
        "penelitian, serta landasan teori komprehensif mengenai instrumen XAUUSD, transmisi intermarket DXY, proksi kalender makro, mikrostruktur Smart Money Concepts kausal, "
        "pencegahan lookahead bias dan boundary purging, formulasi klasifikasi biner, algoritma LightGBM beserta regularisasi defensif dan model pembanding, kerangka "
        "Selective Prediction with Reject Option, metrik evaluasi klasifikasi statistik dan finansial, serta antarmuka MetaTrader 5 API."
    )
    b.add_bullet(
        "BAB III",
        "METODOLOGI PENELITIAN. Menguraikan diagram alur penelitian, prosedur pengumpulan data deret waktu finansial dan proksi kalender makro, prapengolahan data dan "
        "protokol boundary purging 5 bar, formulasi matematika rinci untuk 65 fitur kanonikal multidomain (Tabel 3.1), formulasi target biner T+5, konfigurasi LightGBM Baseline "
        "dan prosedur optimasi LightGBM Tuned, arsitektur Tiga Layer Sistem (ML Core, Confidence Gate, Execution Engine), lingkungan perangkat lunak komputasi, serta rancangan "
        "evaluasi statistik, analisis feature gain, uji ablasi, dan pengujian operasional forward testing."
    )
    b.add_bullet(
        "BAB IV",
        "HASIL DAN PEMBAHASAN. Memaparkan hasil pengujian empiris LightGBM Baseline (menjawab rumusan masalah 1), analisis perbandingan kinerja Baseline versus Tuned "
        "serta model benchmark (menjawab rumusan masalah 2), analisis kontribusi domain variabel melalui relative feature gain dan uji ablasi domain (menjawab rumusan masalah 3), "
        "evaluasi kurva ambang keyakinan selektif, serta pembahasan hasil observasi pengujian operasional live forward testing pada pasar nyata."
    )
    b.add_bullet(
        "BAB V",
        "PENUTUP. Menyajikan kesimpulan komprehensif yang menjawab ketiga rumusan masalah penelitian secara berurutan dan objektif, serta menyajikan saran-saran pengembangan "
        "ilmiah bagi penelitian selanjutnya di masa mendatang."
    )

# ==============================================================================
# BAB II BUILDER
# ==============================================================================
def build_bab_2(b):
    b.add_chapter_title("BAB II\nTINJAUAN PUSTAKA")

    b.add_h1("2.1 Penelitian Terdahulu (State of the Art)")
    b.add_p(
        "Kajian penelitian terdahulu (state-of-the-art) memiliki peranan yang sangat fundamental dalam memetakan posisi akademik, "
        "mengidentifikasi kesenjangan metodologis, serta menegaskan orisinalitas dan kebaruan (novelty) dari penelitian yang dilakukan. "
        "Peramalan deret waktu finansial, khususnya pada komoditas emas dunia (XAUUSD), telah menarik perhatian luas dari komunitas riset "
        "informatika dan data science global melalui berbagai pendekatan machine learning dan deep learning."
    )
    b.add_p(
        "Untuk menyajikan pemetaan komprehensif, Tabel 2.1 menyajikan matriks perbandingan kritis antara 13 penelitian terdahulu "
        "terkemuka dalam domain peramalan finansial dan machine learning dengan penelitian yang dilakukan pada tugas akhir ini. "
        "Matriks komparasi ini menelaah secara objektif aspek objek instrumen, algoritma machine learning yang diterapkan, dimensi variabel fitur, "
        "metrik performa yang dilaporkan, serta kelemahan metodologis yang ditinggalkan untuk diselesaikan oleh penelitian ini."
    )

    # TABEL 2.1 MATRIKS PENELITIAN TERDAHULU (GRID SEDERHANA, LEBAR TOTAL 5.50 INCI)
    p_t21_title = b.doc.add_paragraph()
    p_t21_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_t21_title.paragraph_format.space_before = Pt(8)
    p_t21_title.paragraph_format.space_after = Pt(4)
    r_t21 = p_t21_title.add_run("Tabel 2.1 Matriks Komparasi Penelitian Terdahulu (State-of-the-Art)")
    r_t21.bold = True
    r_t21.font.name = 'Times New Roman'
    r_t21.font.size = Pt(11)

    t21_data = [
        ["No", "Peneliti (Tahun)", "Objek & Metode", "Variabel / Fitur Masukan", "Kelemahan & Research Gap"],
        # 1
        ["1", "Al-Thaqeb et al. (2026)", "XAUUSD (D1)\nRandom Forest, SVM", "Harga OHLCV historis dan indikator teknikal klasik (RSI, MACD)", "Hanya menggunakan data harian (D1), mengabaikan volatilitas intraday, dan fitur berpotensi lagging."],
        # 2
        ["2", "Ben Jabeur et al. (2024)", "Emas Spot Harian\nXGBoost + SHAP", "Indeks risiko geopolitik (GPR), volatilitas VIX, dan data makro global", "Berorientasi regresi nominal jangka panjang, tidak dapat diaplikasikan pada eksekusi intraday M15."],
        # 3
        ["3", "Gono et al. (2023)", "XAUUSD (H1)\nLSTM, Bi-LSTM, GRU", "Harga Close historis dan moving average", "Memformulasikan sebagai regresi nominal harga yang rentan spurious correlation (R² semu tinggi)."],
        # 4
        ["4", "Nasrul et al. (2026)", "Emas Logam Mulia\nSVR & Random Forest", "Data penutupan harga emas domestik harian", "Dimensi fitur sangat kecil (univariat), tidak menangkap dinamika intermarket mata uang global."],
        # 5
        ["5", "Kazemdehbashi (2026)", "Forex & Emas M15\nLightGBM, CatBoost", "Indikator teknikal osilator dan price action dasar", "Belum mengintegrasikan proksi siklus kalender makro dan analisis multi-timeframe terstruktur."],
        # 6
        ["6", "Nguyen et al. (2025)", "Forex Majors (M30)\nEnsemble Stacking", "Data rilis kalender ekonomi berdampak tinggi (NFP, CPI)", "Rilis berita riil dimasukkan tanpa memperhitungkan slippage dan potensi lookahead bias pada menit rilis."],
        # 7
        ["7", "Sayegh & Accary (2026)", "XAUUSD & EURUSD\nWavelet + GBDT", "Indeks Dolar AS (DXY) dan harga minyak mentah WTI", "Hanya menguji korelasi intermarket tanpa pemodelan kausalitas mikrostruktur Smart Money Concepts."],
        # 8
        ["8", "Du et al. (2023)", "Komoditas Berjangka\nLightGBM + Optuna", "Data tabular teknikal dan volume order book", "Fokus pada pasar berjangka Cina, tidak memperhitungkan struktur likuiditas instrumen emas global."],
        # 9
        ["9", "Zhou et al. (2025)", "Saham Finansial\nXGBoost, LightGBM", "Data fundamental perusahaan dan rasio keuangan", "Domain data tabular statis kuartalan, tidak kompatibel dengan karakteristik deret waktu mikrostruktur cepat."],
        # 10
        ["10", "Li (2023)", "XAUUSD Intraday\nARIMA-GARCH + MLP", "Return logaritmis dan estimasi volatilitas GARCH", "Model linear statistik gagal menangkap pola asimetris non-linear dari intervensi institusional pasar."],
        # 11
        ["11", "Landge (2024)", "Emas Spot (M5)\nDeep Neural Network", "Data tick harga bid/ask dan spread", "Kebutuhan komputasi terlampau berat, rentan overfitting pada derau mikro, dan tanpa manajemen risiko."],
        # 12
        ["12", "Cortes et al. (2016)", "Teori Machine Learning\nSelective Classification", "Formulasi umum klasifikasi dengan Reject Option", "Teori murni komputasi umum, belum pernah diuji secara empiris pada eksekusi trading emas riil."],
        # 13
        ["13", "López de Prado (2018)", "Financial ML Theory\nTriple Barrier & Purging", "Metodologi pelabelan dan pencegahan kebocoran data", "Karya metodologis fondasional, menyisakan celah implementasi spesifik pada 65 fitur multidomain."],
        # 14 (Model Penelitian Ini)
        ["14", "Penelitian Ini (Nouval, 2026)", "XAUUSD M15 (T+5)\nLightGBM Baseline vs Tuned", "Master 65 Fitur Kanonikal: SMC Kausal, MTF H1/H4, DXY M15, dan Proksi Makro", "Menyelesaikan seluruh celah: klasifikasi biner, zero lookahead bias dengan boundary purging, integrasi 5 domain, dan uji out-of-sample."]
    ]

    col_widths_t21 = [Inches(0.35), Inches(1.10), Inches(1.10), Inches(1.40), Inches(1.55)] # Total = 5.50 inci
    t21 = b.doc.add_table(rows=len(t21_data), cols=5)
    apply_table_grid_borders(t21)

    for row_idx, row in enumerate(t21.rows):
        is_header = (row_idx == 0)
        is_current_research = (row_idx == len(t21_data) - 1)
        for col_idx, cell in enumerate(row.cells):
            cell.width = col_widths_t21[col_idx]
            set_cell_margins(cell, top=40, bottom=40, left=50, right=50)
            if is_header:
                set_cell_shading(cell, "F2F2F2")
            elif is_current_research:
                set_cell_shading(cell, "EAEAEA")

            cell_text = t21_data[row_idx][col_idx]
            p_cell = cell.paragraphs[0]
            p_cell.alignment = WD_ALIGN_PARAGRAPH.CENTER if (is_header or col_idx == 0) else WD_ALIGN_PARAGRAPH.LEFT
            p_cell.paragraph_format.line_spacing = 1.05
            p_cell.paragraph_format.space_before = Pt(0)
            p_cell.paragraph_format.space_after = Pt(0)
            r_c = p_cell.add_run(cell_text)
            r_c.font.name = 'Times New Roman'
            r_c.font.size = Pt(9.5 if not is_header else 10)
            if is_header or is_current_research:
                r_c.bold = True

    b.add_p(
        "Berdasarkan pemetaan komparasi pada Tabel 2.1, teridentifikasi empat kesenjangan penelitian utama yang menjadi landasan orisinalitas skripsi ini:"
    )
    b.add_bullet(
        "1. Kesenjangan Formulasi Masalah (Regresi vs Klasifikasi):",
        "Penelitian terdahulu yang memaksakan regresi nominal harga menghasilkan R² semu akibat persistensi lag terakhir. Skripsi ini memformulasikan "
        "arah harga secara murni sebagai klasifikasi biner probabilitas diskrit pada horizon terstandardisasi 75 menit (T+5)."
    )
    b.add_bullet(
        "2. Kesenjangan Integritas Temporal (Lookahead Bias & Purging):",
        "Banyak sistem mengklaim akurasi tinggi akibat kebocoran data masa depan pada penandaan Order Block dan tumpang tindih target antarsplit. "
        "Penelitian ini menerapkan kausalitas murni (closed candle only, delayed activation t-2, MTF shift-1) serta boundary purging 5 bar pada batas partisi latih-validasi-uji."
    )
    b.add_bullet(
        "3. Kesenjangan Konteks Intermarket dan Kalender Makro:",
        "Sebagian besar penelitian mengisolasi XAUUSD dari dinamika global. Skripsi ini mengintegrasikan transmisi Indeks Dolar AS (DXY) secara simetris, "
        "konteks tren multi-timeframe H1 dan H4, serta proksi kalender siklus makroekonomi (pekan NFP, jendela hari CPI, pekan FOMC)."
    )
    b.add_bullet(
        "4. Kesenjangan Evaluasi Selektif dan Transparansi Domain:",
        "Mayoritas literatur mengevaluasi model pada seluruh data tanpa membedakan kondisi pasar sarat derau. Skripsi ini menerapkan kerangka Selective Prediction "
        "with Reject Option (ambang keyakinan tau >= 0.60) serta membongkar kontribusi domain melalui relative feature gain dan uji ablasi domain."
    )

    b.add_h1("2.2 Landasan Teori")
    b.add_h2("2.2.1 Pasar Komoditas Emas (XAUUSD) dan Karakteristik Deret Waktu Finansial")
    b.add_p(
        "Perdagangan komoditas emas spot terhadap Dolar Amerika Serikat (XAUUSD) dalam bentuk kontrak derivatif CFD memiliki sifat likuiditas tanpa henti "
        "selama 24 jam sehari dari Senin hingga Jumat. Pergerakan harga emas dipengaruhi oleh hukum penawaran dan permintaan global, tingkat suku bunga riil "
        "Federal Reserve, ekspektasi inflasi, serta ketegangan geopolitik. Dalam komputasi finansial, deret waktu harga penutupan dinyatakan dalam laju "
        "pengembalian logaritmis (log returns) guna mentransformasikan data non-stasioner menjadi mendekati stasioner:"
    )
    b.add_equation_box(
        [
            ("R", True, False), ("t", True, True),
            (" = ln ( P", False), ("t", True, True),
            (" / P", False), ("t-1", True, True), (" )", False)
        ],
        "2.1",
        [
            "R_t : laju pengembalian logaritmis (log return) pada periode t",
            "P_t : harga penutupan lilin pada periode t",
            "P_(t-1) : harga penutupan lilin pada periode t-1"
        ]
    )

    b.add_h2("2.2.2 Transmisi Intermarket Indeks Dolar AS (DXY) dan Siklus Makroekonomi")
    b.add_p(
        "Emas dinilai secara global dalam mata uang Dolar AS (USD). Hubungan ini melahirkan hukum korelasi keterbalikan (invers): ketika Dolar AS menguat, "
        "daya beli mata uang lain terhadap emas melemah sehingga harga emas cenderung tertekan, dan sebaliknya. Indeks Dolar AS (DXY) mengukur kekuatan USD "
        "terhadap enam mata uang utama dunia (EUR, JPY, GBP, CAD, SEK, CHF). Oleh karena itu, pergerakan teknikal DXY pada kerangka waktu yang sama (M15) "
        "memberikan informasi intermarket mendahului (leading signal) yang sangat krusial bagi pergerakan harga emas."
    )
    b.add_p(
        "Selain korelasi mata uang, dinamika harga emas dipengaruhi secara tajam oleh siklus peristiwa makroekonomi berkala dari otoritas moneter Amerika Serikat. "
        "Peristiwa berdampak tinggi (high-impact economic news) yang memiliki pengaruh sistemik terkuat mencakup: (a) Non-Farm Payrolls (NFP) yang mencerminkan "
        "kesehatan tenaga kerja AS; (b) Consumer Price Index (CPI) yang mencerminkan laju inflasi riil; serta (c) pengumuman suku bunga dan konferensi pers Federal "
        "Open Market Committee (FOMC). Dalam penelitian ini, peristiwa tersebut tidak dimodelkan menggunakan angka rilis aktual karena berisiko kebocoran waktu menit rilis, "
        "melainkan dikonstruksi sebagai Calendar-Based Macro-Event Proxy berbasis tanggal dan hari kerja guna mendeteksi anomali likuiditas musiman secara kausal murni."
    )

    b.add_h2("2.2.3 Mikrostruktur Pasar Smart Money Concepts (SMC) dan Kausalitas Price Action")
    b.add_p(
        "Smart Money Concepts (SMC) adalah metodologi analisis aksi harga (price action) yang melacak jejak transaksi pelaku pasar berskala institusional "
        "(seperti bank sentral, bank investasi global, dan dana lindung nilai kuantitatif). Institusi keuangan tidak dapat mengeksekusi posisi besar sekaligus "
        "tanpa menggeser harga secara drastis, sehingga mereka memanfaatkan zona likuiditas ritel (stop-loss orders). Komponen inti SMC yang diformulasikan secara komputasi meliputi:"
    )
    b.add_bullet(
        "1. Order Block (OB):",
        "Zona lilin berlawanan arah terakhir sebelum terjadinya lonjakan harga yang sangat impulsif, yang mengindikasikan penumpukan order beli atau jual institusi."
    )
    b.add_bullet(
        "2. Fair Value Gap (FVG):",
        "Ketidakseimbangan likuiditas tiga candle bar berurutan di mana terjadi kekosongan harga (imbalance) antara sumbu candle pertama dan candle ketiga."
    )
    b.add_bullet(
        "3. Break of Structure (BOS) & Change of Character (CHoCH):",
        "Penembusan struktur puncak (Swing High) atau lembah (Swing Low) sebelumnya yang mengonfirmasi kelanjutan atau pembalikan arah tren harga institusional."
    )

    b.add_h2("2.2.4 Kebocoran Data Masa Depan (Lookahead Bias) dalam Rekayasa Fitur Finansial")
    b.add_p(
        "Lookahead bias adalah cacat metodologis fatal dalam rekayasa fitur di mana informasi masa depan bocor ke dalam data masa lalu. "
        "Hal ini terjadi apabila fitur pada candle t dihitung menggunakan harga penutupan, tertinggi, atau terendah dari candle t+1 atau candle t yang belum selesai dibentuk. "
        "Dalam penelitian ini, seluruh 65 fitur dihitung secara kausal murni hanya setelah candle bar t tertutup sempurna (closed candle only). "
        "Pola Order Block menerapkan delayed activation dua bar (t-2), dan konteks multi-timeframe H1 serta H4 menerapkan pergeseran waktu eksplisit shift(1)."
    )
    b.add_p(
        "Selain kebocoran intra-bar, kebocoran temporal dapat terjadi pada batas pemisahan data (boundary leakage). Karena horizon target klasifikasi "
        "adalah lima bar ke depan (T+5), lima candle terakhir pada set latih secara teoretis membaca harga awal set validasi, dan lima bar terakhir validasi "
        "membaca awal set uji. Untuk mengeliminasi kebocoran ini secara tuntas, skripsi ini menerapkan teknik Boundary Purging dengan memotong 5 candle bar "
        "pada batas akhir partisi data latih dan validasi sehingga target overlap bernilai tepat nol (López de Prado, 2018)."
    )

    b.add_h2("2.2.5 Formulasi Masalah: Klasifikasi Biner Probabilitas Diskrit versus Regresi Nominal")
    b.add_p(
        "Regresi nominal yang memprediksi nilai harga masa depan rentan terhadap persistensi lag di mana model hanya mempelajari pemetaan identitas "
        "P_(t+1) = P_t + epsilon. Sebaliknya, klasifikasi biner probabilitas diskrit memfokuskan pembelajaran mesin pada estimasi kecenderungan arah (directional propensity). "
        "Target didefinisikan secara baku pada horizon 75 menit (lima bar M15 / T+5):"
    )
    b.add_equation_box(
        [
            ("Y", True, False), ("t", True, True),
            (" = 1  jika  Close", False), ("t+5", True, True), (" > Close", False), ("t", True, True),
            (" ;   0  jika  Close", False), ("t+5", True, True), (" <= Close", False), ("t", True, True)
        ],
        "2.2",
        [
            "Y_t : target label klasifikasi biner arah harga pada candle t",
            "Close_t : harga penutupan lilin pada bar t",
            "Close_(t+5) : harga penutupan lilin 5 periode (75 menit) ke depan",
            "Kelas 1 (Up / Bullish) : apresiasi harga",
            "Kelas 0 (Down / Bearish) : depresiasi atau stagnansi harga"
        ]
    )

    b.add_h2("2.2.6 Algoritma Machine Learning Berbasis Pohon Keputusan (Tree-Based Models)")
    b.add_p(
        "Algoritma berbasis pohon keputusan dan boosting merupakan standar emas untuk data tabular berstruktur deret waktu finansial "
        "karena kekebalannya terhadap pencilan (outliers), tidak memerlukan penskalaan linear variabel, serta kemampuannya menangkap interaksi "
        "non-linear berdimensi tinggi secara otomatis (Gu, Kelly, & Xiu, 2020)."
    )
    b.add_h3("2.2.6.1 Light Gradient Boosting Machine (LightGBM)")
    b.add_p(
        "LightGBM (Ke et al., 2017) menerapkan Gradient-based One-Side Sampling (GOSS) untuk mempertahankan sampel dengan gradien besar dan mengambil "
        "sampel acak dari data bergradien kecil guna mempercepat komputasi gain pemisahan pohon tanpa mengorbankan akurasi. Selain itu, Exclusive Feature "
        "Bundling (EFB) menggabungkan fitur-fitur yang saling eksklusif ke dalam satu bundel fitur guna mereduksi dimensi komputasi secara masif. "
        "LightGBM membangun pohon keputusan secara vertikal berbasis daun (leaf-wise tree growth) dengan pembatasan kedalaman maksimal guna meminimalkan "
        "loss fungsi tujuan secara jauh lebih efisien dibandingkan pemodelan tingkat demi tingkat (level-wise)."
    )
    b.add_h3("2.2.6.2 Konfigurasi Bawaan (Baseline) versus Optimasi Regularisasi Defensif (Tuned)")
    b.add_p(
        "Secara teoretis, LightGBM Baseline menggunakan konfigurasi parameter bawaan pabrik (default parameters, seperti learning_rate = 0.1, num_leaves = 31, "
        "dan n_estimators = 100). Pada data deret waktu yang sarat derau ekstrem, konfigurasi bawaan ini berisiko membangun pohon keputusan yang terlampau kompleks "
        "sehingga menghafal derau lokal data latih. Sebaliknya, optimasi hyperparameter dengan regularisasi defensif (LightGBM Tuned) menerapkan pembatasan "
        "kedalaman pohon (max_depth = 5, num_leaves = 24), menaikkan batas sampel daun (min_child_samples = 50), memperkecil laju pembelajaran (learning_rate = 0.015), "
        "menerapkan subsampling baris dan kolom (80%), serta menyuntikkan penalti regularisasi L1 dan L2 guna menghasilkan model yang tergeneralisasi kuat pada data baru."
    )
    b.add_h3("2.2.6.3 Extreme Gradient Boosting (XGBoost) dan Random Forest (RF)")
    b.add_p(
        "Sebagai tolok ukur komparasi arsitektural (benchmarking), skripsi ini menguji dua algoritma pohon terkemuka lainnya: XGBoost (Chen & Guestrin, 2016) "
        "yang menerapkan ekspansi Taylor orde kedua pada fungsi loss dan penalti kompleksitas daun eksplisit; serta Random Forest (Breiman, 2001) yang mengadopsi "
        "paradigma bagging dengan membangun ratusan pohon keputusan independen yang dirata-ratakan guna memangkas variansi estimasi model."
    )

    b.add_h2("2.2.7 Ambang Batas Keyakinan Selektif (Selective Confidence Thresholding / Reject Option)")
    b.add_p(
        "Dalam kondisi pasar finansial yang sarat derau, probabilitas estimasi model kerap berada pada kisaran ambigu di sekitar 50% yang mencerminkan "
        "ketidakpastian acak pasar efisien (Efficient Market Hypothesis). Berdasarkan teori Selective Prediction with Reject Option (Chow, 1970; Cortes et al., 2016), "
        "sistem klasifikasi cerdas berhak menolak memberikan prediksi (abstention) saat keyakinan model rendah, dan hanya menerbitkan sinyal transaksi "
        "apabila probabilitas estimasi melampaui ambang batas keyakinan selektif (confidence threshold tau):"
    )
    b.add_equation_box(
        [
            ("Signal", False, False), ("t", True, True),
            (" = BUY  jika  P(Y=1) >= tau ;  SELL  jika  P(Y=0) >= tau ;  STANDBY  lainnya", False)
        ],
        "2.3",
        [
            "Signal_t : keputusan operasional pada candle t",
            "P(Y=1) : estimasi probabilitas arah naik (Bullish) dari model LightGBM",
            "P(Y=0) : estimasi probabilitas arah turun (Bearish) dari model LightGBM",
            "tau : ambang batas keyakinan selektif optimal (ditetapkan tau >= 0.60 atau 60%)",
            "STANDBY : opsi penolakan prediksi (reject option) untuk melindungi modal"
        ]
    )

    b.add_h2("2.2.8 Metrik Evaluasi Kinerja Klasifikasi Statistik dan Kinerja Finansial")
    b.add_p(
        "Guna menjamin integritas evaluasi yang objektif, pengujian dilakukan secara terpisah pada dua domain metrik independen:"
    )
    b.add_h3("2.2.8.1 Metrik Klasifikasi Statistik: ROC-AUC, Log Loss, Brier Score, Precision, Recall, F1")
    b.add_p(
        "Metrik klasifikasi statistik mengukur ketepatan diskriminatif dan kalibrasi probabilitas model pada data uji out-of-sample independen. "
        "Logarithmic Loss (Log Loss) mengukur penalti atas ketidakpastian estimasi probabilitas:"
    )
    b.add_equation_box(
        [
            ("LogLoss = - ( 1 / N ) * sum [ y", False), ("i", True, True),
            (" * ln(p", False), ("i", True, True), (") + ( 1 - y", False), ("i", True, True),
            (") * ln(1 - p", False), ("i", True, True), (") ]", False)
        ],
        "2.4",
        [
            "N : jumlah total sampel data uji out-of-sample",
            "y_i : label aktual biner (0 atau 1) pada sampel ke-i",
            "p_i : estimasi probabilitas model bahwa sampel ke-i bernilai kelas 1"
        ]
    )
    b.add_p(
        "Brier Score mengukur keakuratan kuadratis kalibrasi probabilitas terhadap label riil:"
    )
    b.add_equation_box(
        [
            ("BrierScore = ( 1 / N ) * sum [ ( p", False), ("i", True, True),
            (" - y", False), ("i", True, True), (" )^2 ]", False)
        ],
        "2.5",
        [
            "BrierScore : ukuran kalibrasi kuadratis (semakin mendekati 0 semakin sempurna)",
            "p_i : estimasi probabilitas model pada sampel ke-i",
            "y_i : label aktual biner pada sampel ke-i"
        ]
    )

    b.add_h3("2.2.8.2 Evaluasi Kontribusi Domain: Relative Feature Gain versus Uji Ablasi Domain")
    b.add_p(
        "Sesuai standar forensik komputasi, kontribusi masing-masing kelompok variabel dianalisis melalui dua metode pelengkap: "
        "(1) Relative Feature Gain bawaan LightGBM yang menghitung persentase kontribusi penurunan loss dari setiap pemisahan cabang pohon per domain:"
    )
    b.add_equation_box(
        [
            ("RelativeGain", False, False), ("i", True, True),
            (" = [ Gain", False), ("i", True, True),
            (" / ( sum [ Gain", False), ("k", True, True), (" ] ) ] * 100%", False)
        ],
        "2.6",
        [
            "RelativeGain_i : persentase bobot kontribusi informasi dari fitur ke-i",
            "Gain_i : akumulasi total penurunan loss pohon keputusan oleh fitur ke-i",
            "sum(Gain_k) : total seluruh gain pemisahan cabang dari 65 fitur kanonikal"
        ]
    )
    b.add_p(
        "dan (2) Uji Ablasi Domain (Leave-One-Domain-Out Ablation Study) di mana model dilatih ulang dari nol secara independen tanpa domain tertentu "
        "(misalnya tanpa SMC, tanpa DXY, atau tanpa proksi makro) guna mengukur penurunan performa statistik objektif yang ditimbulkan oleh ketiadaan domain tersebut."
    )

    b.add_h3("2.2.8.3 Metrik Kinerja Finansial Pasar Riil: Win Rate, Profit Factor, Maximum Drawdown")
    b.add_p(
        "Untuk studi observasional forward testing, digunakan metrik kinerja finansial standar perbankan kuantitatif. "
        "Profit Factor mengukur rasio keuntungan kotor terhadap kerugian kotor:"
    )
    b.add_equation_box(
        [
            ("ProfitFactor = ( Total Gross Profit ) / ( Total Gross Loss )", False)
        ],
        "2.7",
        [
            "Total Gross Profit : akumulasi dolar dari seluruh transaksi menang",
            "Total Gross Loss : akumulasi nilai absolut dolar dari seluruh transaksi kalah"
        ]
    )
    b.add_p(
        "Maximum Drawdown (MDD) mengukur kedalaman penurunan nilai modal terbesar dari puncak saldo portofolio:"
    )
    b.add_equation_box(
        [
            ("MDD = max [ ( Peak - Equity", False), ("t", True, True),
            (" ) / Peak ] * 100%", False)
        ],
        "2.8",
        [
            "MDD : Maximum Drawdown (persentase penurunan modal terdalam)",
            "Peak : nilai saldo ekuitas tertinggi historis yang pernah tercapai",
            "Equity_t : saldo ekuitas portofolio riil pada waktu t"
        ]
    )

    b.add_h2("2.2.9 Antarmuka Pemrograman Aplikasi MetaTrader 5 (MT5 Python API)")
    b.add_p(
        "MetaTrader 5 Python API memungkinkan integrasi langsung antara model inferensi machine learning berbasis Python dengan terminal broker "
        "perdagangan live. API ini menyediakan modul penarikan data historis tick dan candle (rates_get), inspeksi spread dan slippage real-time, "
        "serta eksekusi order instan dengan pengiriman tiket Stop Loss dan Take Profit secara terprogram tanpa intervensi manual manusia."
    )

# ==============================================================================
# BAB III BUILDER
# ==============================================================================
def build_bab_3(b):
    b.add_chapter_title("BAB III\nMETODOLOGI PENELITIAN")

    b.add_h1("3.1 Kerangka Kerja Penelitian (CRISP-DM)")
    b.add_p(
        "Penelitian ini mengadopsi metodologi standar Cross-Industry Standard Process for Data Mining (CRISP-DM) yang disesuaikan secara khusus "
        "untuk pemodelan komputasi deret waktu finansial. Kerangka kerja penelitian terstruktur ke dalam enam fase berurutan:"
    )
    b.add_bullet(
        "1. Fase Pemahaman Domain (Business Understanding):",
        "Merumuskan masalah peramalan arah harga XAUUSD M15, menganalisis kelemahan indikator lagging, menetapkan formulasi klasifikasi biner pada horizon 75 menit (T+5), "
        "serta merancang hipotesis pengujian kontribusi fitur multidomain kausal."
    )
    b.add_bullet(
        "2. Fase Pengumpulan Data (Data Understanding):",
        "Menghimpun data sekunder 50.000 candle M15 XAUUSD, 10.000 candle H1, 5.000 candle H4, dan 50.000 candle M15 DXY broker Exness melalui MetaTrader 5 API "
        "serta menyusun fitur proksi kalender siklus makroekonomi."
    )
    b.add_bullet(
        "3. Fase Pra-pengolahan Data & Rekayasa Fitur (Data Preparation):",
        "Sinkronisasi waktu forward fill, ekstraksi 65 fitur kanonikal kausal murni, pelabelan biner T+5, pembagian partisi kronologis walk-forward, "
        "dan penerapan protokol Boundary Purging 5 bar pada batas akhir train dan validation."
    )
    b.add_bullet(
        "4. Fase Pemodelan (Modeling):",
        "Melatih LightGBM Baseline dengan hyperparameter bawaan, mengeksekusi optimasi hyperparameter dengan regularisasi defensif (LightGBM Tuned), "
        "melatih model pembanding (XGBoost dan Random Forest), serta membekukan artefak model resmi (v5.2 Frozen Protocol)."
    )
    b.add_bullet(
        "5. Fase Evaluasi (Evaluation):",
        "Evaluasi statistik out-of-sample (ROC-AUC, Log Loss, Brier Score, Precision, Recall, F1, Accuracy), pengujian kurva Selective Confidence Thresholding (Reject Option), "
        "serta analisis bobot relative feature gain dan uji ablasi domain leave-one-domain-out."
    )
    b.add_bullet(
        "6. Fase Penerapan Pasar Riil (Deployment & Forward Testing):",
        "Menghubungkan model beku ke dalam daemon eksekusi live MetaTrader 5 API, menguji kestabilan arsitektur Tiga Layer Sistem, dan mencatat log transaksi riil "
        "sebagai studi observasional forward testing berjalan."
    )

    b.add_h1("3.2 Pengumpulan Data (Data Collection)")
    b.add_h2("3.2.1 Instrumen dan Sumber Data Deret Waktu Finansial")
    b.add_p(
        "Data sekunder dihimpun secara otomatis dari terminal MetaTrader 5 broker Exness menggunakan antarmuka resmi pustaka Python MetaTrader5. "
        "Data yang dikumpulkan mencakup empat aliran deret waktu historis pada zona waktu server broker yang sama (GMT+2 / GMT+3 saat DST):"
    )
    b.add_bullet(
        "1. XAUUSD Timeframe M15:",
        "Sebanyak 50.000 candle bar (mencakup 2 tahun perdagangan aktif 2024-2026) sebagai deret waktu operasional utama sistem."
    )
    b.add_bullet(
        "2. XAUUSD Timeframe H1 & H4:",
        "Sebanyak 10.000 candle bar H1 dan 5.000 candle bar H4 untuk ekstraksi konteks makro tren multi-timeframe."
    )
    b.add_bullet(
        "3. Indeks Dolar AS (DXY M15):",
        "Sebanyak 50.000 candle bar M15 tersinkronisasi pada zona waktu broker yang sama untuk transmisi intermarket."
    )

    b.add_h2("3.2.2 Proksi Kalender Siklus Makroekonomi (Calendar-Based Macro-Event Proxy)")
    b.add_p(
        "Variabel peristiwa berita makroekonomi diformulasikan sebagai proksi siklus kalender berbasis tanggal dan hari (Calendar-Based Macro-Event Proxy), "
        "bukan angka rilis riil, guna menangkap pola anomali likuiditas periodik secara kausal murni:"
    )
    b.add_bullet(
        "1. Is_NFP_Week:",
        "Bernilai 1 jika tanggal berada di rentang 1-7 dan hari kerja aktif Senin-Jumat pada pekan rilis Non-Farm Payrolls, dan 0 lainnya."
    )
    b.add_bullet(
        "2. Is_CPI_Day:",
        "Bernilai 1 jika tanggal berada di rentang 10-15 pada hari kerja aktif setiap bulan berjalan saat laporan inflasi AS dipublikasikan, dan 0 lainnya."
    )
    b.add_bullet(
        "3. Is_FOMC_Week:",
        "Bernilai 1 jika tanggal berada pada pekan ketiga setiap bulan berjalan saat rapat suku bunga Federal Reserve diadakan, dan 0 lainnya."
    )

    b.add_h1("3.3 Pra-pengolahan Data dan Penyelarasan Waktu")
    b.add_p(
        "Data XAUUSD M15 ditetapkan sebagai indeks waktu acuan (primary timeline index). Penyelarasan data DXY M15 dilakukan dengan metode forward fill (ffill) "
        "untuk menangani jeda waktu libur lokal perbankan AS. Penyelarasan timeframe H1 dan H4 dilakukan dengan menggabungkan nilai close candle yang telah ditutup "
        "sempurna pada bar M15 terkait menggunakan teknik shift(1)."
    )
    b.add_p(
        "Pembagian dataset dilakukan secara kronologis murni (walk-forward chronological splitting) tanpa pengacakan (no shuffle) guna menjaga struktur temporal deret waktu:"
    )
    b.add_bullet(
        "1. Data Latih (Training Set 70%):",
        "Mencakup 34.785 candle bar awal (setelah dipangkas 5 bar purging) untuk pelatihan model dan pembentukan pohon keputusan."
    )
    b.add_bullet(
        "2. Data Validasi (Validation Set 15%):",
        "Mencakup 7.450 candle bar (setelah dipangkas 5 bar purging) untuk tuning hyperparameter defensif dan kalibrasi ambang batas keyakinan."
    )
    b.add_bullet(
        "3. Data Uji Out-of-Sample (Test Set 15%):",
        "Mencakup 7.450 candle bar akhir sebagai data buta murni (unseen data) untuk validasi performa statistik independen."
    )
    b.add_p(
        "Pencegahan kebocoran batas partisi (Boundary Purging) diterapkan secara ketat: karena target klasifikasi berjarak lima lilin ke depan (T+5), "
        "lima bar terakhir partisi data latih dan lima bar terakhir partisi validasi dipotong permanen dari dataset. Dengan teknik purging ini, target overlap "
        "antarsplit bernilai tepat 0 bar, menjamin 100% bebas dari kebocoran temporal lintas partisi."
    )

    b.add_h1("3.4 Rekayasa Fitur Multidomain (Master 65 Fitur Kanonikal v5.2)")
    b.add_p(
        "Penelitian ini merancang 65 fitur prediktif multidomain kausal yang terbagi ke dalam 5 domain fungsional terstruktur: "
        "(1) 17 fitur Geometri, Momentum, Volatilitas, dan Ribbon; (2) 26 fitur Mikrostruktur Smart Money Concepts (SMC) kausal dan Fibonacci; "
        "(3) 6 fitur Konteks Multi-Timeframe H1 dan H4; (4) 13 fitur Intermarket DXY Price Action dan SMT Divergence; serta (5) 3 fitur Proksi Siklus Kalender Makroekonomi. "
        "Tabel 3.1 menyajikan daftar lengkap 65 fitur kanonikal beserta formula dan mekanisme proteksi kausalitasnya."
    )

    # TABEL 3.1 MASTER 65 FITUR (GRID SEDERHANA, TOTAL LEBAR 5.50 INCI)
    p_t31_title = b.doc.add_paragraph()
    p_t31_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_t31_title.paragraph_format.space_before = Pt(8)
    p_t31_title.paragraph_format.space_after = Pt(4)
    r_t31 = p_t31_title.add_run("Tabel 3.1 Master 65 Fitur Kanonikal Multidomain (v5.2 Frozen Protocol)")
    r_t31.bold = True
    r_t31.font.name = 'Times New Roman'
    r_t31.font.size = Pt(11)

    t31_data = [
        ["No", "Nama Fitur & Domain", "Formulasi / Logika Matematis", "Proteksi Kausalitas Anti-Leakage"],
        # 1-3
        ["1", "Body_Ratio (Geometri M15)", "|Close - Open| / (High - Low + eps)", "Dihitung setelah bar t tertutup sempurna"],
        ["2", "Lower_Wick_Ratio (Geometri M15)", "(min(Open, Close) - Low) / (Range + eps)", "Kausal murni lilin t"],
        ["3", "Upper_Wick_Ratio (Geometri M15)", "(High - max(Open, Close)) / (Range + eps)", "Kausal murni lilin t"],
        # 4-6
        ["4", "Range_ATR_Ratio (Geometri M15)", "(High - Low) / (ATR_14 + eps)", "Kausal murni lilin t"],
        ["5", "Body_ATR_Ratio (Geometri M15)", "|Close - Open| / (ATR_14 + eps)", "Kausal murni lilin t"],
        ["6", "Candle_Direction (Geometri M15)", "sign(Close - Open) -> {-1, 0, 1}", "Kausal murni lilin t"],
        # 7-10
        ["7", "FVG_Bull (SMC Kausal M15)", "Low_t > High_(t-2)", "Evaluasi bar t tertutup, t-2 terkonfirmasi"],
        ["8", "FVG_Bear (SMC Kausal M15)", "High_t < Low_(t-2)", "Evaluasi bar t tertutup, t-2 terkonfirmasi"],
        ["9", "FVG_Bull_Size (SMC Kausal M15)", "max(0, Low_t - High_(t-2)) / ATR_14", "Normalisasi berbasis ATR masa lalu"],
        ["10", "FVG_Bear_Size (SMC Kausal M15)", "max(0, Low_(t-2) - High_t) / ATR_14", "Normalisasi berbasis ATR masa lalu"],
        # 11-13
        ["11", "OB_Bull (SMC Kausal M15)", "Close_(t-2)<Open_(t-2) & Close>Open & Exp", "Delayed confirmation t-2 bar (bebas lookahead)"],
        ["12", "OB_Bear (SMC Kausal M15)", "Close_(t-2)>Open_(t-2) & Close<Open & Exp", "Delayed confirmation t-2 bar (bebas lookahead)"],
        ["13", "Dist_OB_Bull (SMC Kausal M15)", "(Close_t - OB_Bull_Price) / ATR_14", "Jarak terukur terhadap level OB terkonfirmasi"],
        # 14-17
        ["14", "Dist_OB_Bear (SMC Kausal M15)", "(OB_Bear_Price - Close_t) / ATR_14", "Jarak terukur terhadap level OB terkonfirmasi"],
        ["15", "Swing_High_20 (SMC Kausal M15)", "max(High_(t-20)...High_(t-1))", "Jendela bergerak masa lalu murni"],
        ["16", "Swing_Low_20 (SMC Kausal M15)", "min(Low_(t-20)...Low_(t-1))", "Jendela bergerak masa lalu murni"],
        ["17", "Dist_Swing_High_20 (SMC M15)", "(Swing_High_20 - Close_t) / ATR_14", "Normalisasi jarak ATR"],
        # 18-21
        ["18", "Dist_Swing_Low_20 (SMC M15)", "(Close_t - Swing_Low_20) / ATR_14", "Normalisasi jarak ATR"],
        ["19", "BOS_Bull (SMC Kausal M15)", "Close_t > Swing_High_20", "Penembusan struktur terkonfirmasi"],
        ["20", "BOS_Bear (SMC Kausal M15)", "Close_t < Swing_Low_20", "Penembusan struktur terkonfirmasi"],
        ["21", "CHoCH_Bull (SMC Kausal M15)", "BOS_Bull terjadi pasca tren Bearish", "Kausal murni berbasis histori"],
        # 22-25
        ["22", "CHoCH_Bear (SMC Kausal M15)", "BOS_Bear terjadi pasca tren Bullish", "Kausal murni berbasis histori"],
        ["23", "Liq_Sweep_High (SMC Kausal)", "High_t > Swing_High_20 & Close_t < Swing_H", "Sweep sumbu penolakan atas lilin tertutup"],
        ["24", "Liq_Sweep_Low (SMC Kausal)", "Low_t < Swing_Low_20 & Close_t > Swing_L", "Sweep sumbu penolakan bawah lilin tertutup"],
        ["25", "Fibo_Level_382 (Fibonacci M15)", "Low_20 + 0.382 * (High_20 - Low_20)", "Level rasio masa lalu murni"],
        # 26-29
        ["26", "Fibo_Level_500 (Fibonacci M15)", "Low_20 + 0.500 * (High_20 - Low_20)", "Level equilibrium tengah masa lalu"],
        ["27", "Fibo_Level_618 (Fibonacci M15)", "Low_20 + 0.618 * (High_20 - Low_20)", "Level golden ratio masa lalu"],
        ["28", "Fibo_Dist_500 (Fibonacci M15)", "(Close_t - Fibo_Level_500) / ATR_14", "Jarak relatif terhadap equilibrium"],
        ["29", "Fibo_Dist_618 (Fibonacci M15)", "(Close_t - Fibo_Level_618) / ATR_14", "Jarak relatif terhadap golden ratio"],
        # 30-32 (Makro Proxy)
        ["30", "Is_NFP_Week (Makro Proxy)", "1 jika tanggal 1-7 & hari kerja, else 0", "Proksi siklus kalender kausal deterministik"],
        ["31", "Is_CPI_Day (Makro Proxy)", "1 jika tanggal 10-15 & hari kerja, else 0", "Proksi siklus kalender kausal deterministik"],
        ["32", "Is_FOMC_Week (Makro Proxy)", "1 jika pekan ke-3 & hari kerja, else 0", "Proksi siklus kalender kausal deterministik"],
        # 33-36 (Teknikal Momentum)
        ["33", "RSI_14 (Osilator M15)", "100 - (100 / (1 + RS_14))", "Kausal murni lilin t tertutup"],
        ["34", "RSI_Slope_3 (Osilator M15)", "(RSI_14_t - RSI_14_(t-3)) / 3.0", "Delta kemiringan momentum 3 bar"],
        ["35", "MACD_Line (Osilator M15)", "EMA_12(Close) - EMA_26(Close)", "Kausal murni"],
        ["36", "MACD_Signal (Osilator M15)", "EMA_9(MACD_Line)", "Kausal murni"],
        # 37-40
        ["37", "MACD_Hist (Osilator M15)", "MACD_Line - MACD_Signal", "Kausal murni"],
        ["38", "Stoch_K_14 (Osilator M15)", "(Close - Low_14) / (High_14 - Low_14) * 100", "Kausal murni"],
        ["39", "Stoch_D_3 (Osilator M15)", "SMA_3(Stoch_K_14)", "Kausal murni"],
        ["40", "ATR_14 (Volatilitas M15)", "Wilder_MA_14(True_Range)", "Ukuran volatilitas absolut masa lalu"],
        # 41-44
        ["41", "ATR_Ratio (Volatilitas M15)", "ATR_14 / SMA_50(ATR_14)", "Volatilitas relatif terhadap rata-rata"],
        ["42", "BB_Bandwidth (Volatilitas M15)", "(Upper_BB - Lower_BB) / Middle_BB", "Kompresi / ekspansi Bollinger Band"],
        ["43", "BB_Percent_B (Volatilitas M15)", "(Close - Lower_BB) / (Upper_BB - Lower_BB)", "Posisi harga relatif di dalam pita BB"],
        ["44", "ADX_14 (Tren M15)", "Wilder_MA_14(DX)", "Kekuatan tren arah pasar murni"],
        # 45-48 (MA Ribbon)
        ["45", "Dist_EMA_9 (MA Ribbon M15)", "(Close_t - EMA_9) / ATR_14", "Normalisasi jarak ATR"],
        ["46", "Dist_EMA_21 (MA Ribbon M15)", "(Close_t - EMA_21) / ATR_14", "Normalisasi jarak ATR"],
        ["47", "Dist_EMA_50 (MA Ribbon M15)", "(Close_t - EMA_50) / ATR_14", "Normalisasi jarak ATR"],
        ["48", "Dist_EMA_200 (MA Ribbon M15)", "(Close_t - EMA_200) / ATR_14", "Normalisasi jarak tren utama"],
        # 49-50
        ["49", "Spread_EMA_9_21 (MA Ribbon)", "(EMA_9 - EMA_21) / ATR_14", "Spread ribbon jangka pendek"],
        ["50", "Spread_EMA_50_200 (MA Ribbon)", "(EMA_50 - EMA_200) / ATR_14", "Spread ribbon tren makro"],
        # 51-53 (MTF H1)
        ["51", "H1_Trend_EMA50 (Multi-Timeframe)", "sign(Close_H1_shift1 - EMA50_H1)", "Kausal murni lilin H1 tertutup sempurna"],
        ["52", "H1_Dist_EMA50 (Multi-Timeframe)", "(Close_H1_shift1 - EMA50_H1) / ATR_H1", "Kausal murni lilin H1 tertutup sempurna"],
        ["53", "H1_RSI_14 (Multi-Timeframe)", "RSI_14 pada lilin H1 tertutup", "Kausal murni lilin H1 tertutup sempurna"],
        # 54-56 (MTF H4)
        ["54", "H4_Trend_EMA50 (Multi-Timeframe)", "sign(Close_H4_shift1 - EMA50_H4)", "Kausal murni lilin H4 tertutup sempurna"],
        ["55", "H4_Dist_EMA50 (Multi-Timeframe)", "(Close_H4_shift1 - EMA50_H4) / ATR_H4", "Kausal murni lilin H4 tertutup sempurna"],
        ["56", "H4_RSI_14 (Multi-Timeframe)", "RSI_14 pada lilin H4 tertutup", "Kausal murni lilin H4 tertutup sempurna"],
        # 57-61 (Intermarket DXY)
        ["57", "DXY_Return_M15 (Intermarket)", "ln(DXY_Close_t / DXY_Close_(t-1))", "Kausal murni feed DXY M15"],
        ["58", "DXY_RSI_14 (Intermarket)", "RSI 14 periode pada DXY M15", "Kausal murni feed DXY M15"],
        ["59", "DXY_Dist_EMA50 (Intermarket)", "(DXY_Close_t - DXY_EMA50) / DXY_ATR", "Kausal murni feed DXY M15"],
        ["60", "DXY_Dist_Support (Intermarket)", "(DXY_Close_t - DXY_Low_20) / DXY_ATR", "Kausal murni feed DXY M15"],
        ["61", "DXY_Dist_Res (Intermarket)", "(DXY_High_20 - DXY_Close_t) / DXY_ATR", "Kausal murni feed DXY M15"],
        # 62-65 (SMT Divergence)
        ["62", "SMT_Bearish_Div (SMT Divergence)", "XAUUSD Higher High tapi DXY Higher Low", "Anomali korelasi intermarket kausal"],
        ["63", "SMT_Bullish_Div (SMT Divergence)", "XAUUSD Lower Low tapi DXY Lower High", "Anomali korelasi intermarket kausal"],
        ["64", "Rolling_Corr_XAU_DXY_20", "Pearson_Corr(XAU_Ret_20, DXY_Ret_20)", "Korelasi bergulir 20 periode masa lalu"],
        ["65", "Rolling_Corr_XAU_DXY_50", "Pearson_Corr(XAU_Ret_50, DXY_Ret_50)", "Korelasi bergulir 50 periode masa lalu"]
    ]

    col_widths_t31 = [Inches(0.35), Inches(1.50), Inches(2.25), Inches(1.40)] # Total = 5.50 inci
    t31 = b.doc.add_table(rows=len(t31_data), cols=4)
    apply_table_grid_borders(t31)

    for row_idx, row in enumerate(t31.rows):
        is_header = (row_idx == 0)
        for col_idx, cell in enumerate(row.cells):
            cell.width = col_widths_t31[col_idx]
            set_cell_margins(cell, top=30, bottom=30, left=45, right=45)
            if is_header:
                set_cell_shading(cell, "F2F2F2")

            cell_text = t31_data[row_idx][col_idx]
            p_cell = cell.paragraphs[0]
            p_cell.alignment = WD_ALIGN_PARAGRAPH.CENTER if (is_header or col_idx == 0) else WD_ALIGN_PARAGRAPH.LEFT
            p_cell.paragraph_format.line_spacing = 1.05
            p_cell.paragraph_format.space_before = Pt(0)
            p_cell.paragraph_format.space_after = Pt(0)
            r_c = p_cell.add_run(cell_text)
            r_c.font.name = 'Times New Roman'
            r_c.font.size = Pt(9.0 if not is_header else 9.5)
            if is_header:
                r_c.bold = True

    b.add_h2("3.4.1 Formulasi Matematis Fitur Geometri Candlestick M15")
    b.add_p(
        "Fitur geometri candlestick mengkuantifikasi kepadatan tubuh dan proporsi sumbu penolakan harga pada bar t yang telah tertutup:"
    )
    b.add_equation_box(
        [
            ("Body_Ratio", False, False), ("t", True, True),
            (" = | Close", False), ("t", True, True), (" - Open", False), ("t", True, True),
            (" | / ( High", False), ("t", True, True), (" - Low", False), ("t", True, True), (" + eps )", False)
        ],
        "3.1",
        [
            "Body_Ratio_t : rasio kepadatan tubuh lilin pada bar t (rentang 0.0 s.d. 1.0)",
            "Close_t, Open_t : harga penutupan dan pembukaan lilin bar t",
            "High_t, Low_t : harga tertinggi dan terendah lilin bar t",
            "eps : konstanta kestabilan numerik (1e-6)"
        ]
    )
    b.add_equation_box(
        [
            ("Lower_Wick_Ratio", False, False), ("t", True, True),
            (" = [ min(Open", False), ("t", True, True), (", Close", False), ("t", True, True),
            (") - Low", False), ("t", True, True), (" ] / ( High", False), ("t", True, True),
            (" - Low", False), ("t", True, True), (" + eps )", False)
        ],
        "3.2",
        [
            "Lower_Wick_Ratio_t : rasio panjang sumbu bawah lilin (dorongan beli / demand rejection)"
        ]
    )
    b.add_equation_box(
        [
            ("Upper_Wick_Ratio", False, False), ("t", True, True),
            (" = [ High", False), ("t", True, True), (" - max(Open", False), ("t", True, True),
            (", Close", False), ("t", True, True), (") ] / ( High", False), ("t", True, True),
            (" - Low", False), ("t", True, True), (" + eps )", False)
        ],
        "3.3",
        [
            "Upper_Wick_Ratio_t : rasio panjang sumbu atas lilin (tekanan jual / supply rejection)"
        ]
    )
    b.add_equation_box(
        [
            ("Body_ATR_Ratio", False, False), ("t", True, True),
            (" = | Close", False), ("t", True, True), (" - Open", False), ("t", True, True),
            (" | / ( ATR_14", False), ("t", True, True), (" + eps )", False)
        ],
        "3.4",
        [
            "Body_ATR_Ratio_t : rasio ukuran tubuh lilin terhadap rata-rata volatilitas normal"
        ]
    )

    b.add_h2("3.4.2 Formulasi Matematis Mikrostruktur Smart Money Concepts (SMC) Kausal")
    b.add_p(
        "Fair Value Gap (FVG) dihitung membandingkan celah harga antara bar t dan bar t-2:"
    )
    b.add_equation_box(
        [
            ("FVG_Bull", False, False), ("t", True, True),
            (" = 1  jika  Low", False), ("t", True, True), (" > High", False), ("t-2", True, True),
            (" ;   0  lainnya", False)
        ],
        "3.5",
        [
            "FVG_Bull_t : indikator biner celah ketidakseimbangan likuiditas pembelian institusi",
            "Low_t : harga terendah lilin bar t yang telah selesai ditutup",
            "High_(t-2) : harga tertinggi lilin bar t-2 yang telah terkonfirmasi"
        ]
    )
    b.add_p(
        "Order Block kausal menerapkan protokol delayed confirmation dua lilin (t-2) sebelum ekspansi harga impulsif:"
    )
    b.add_equation_box(
        [
            ("OB_Bull", False, False), ("t", True, True),
            (" = 1  jika  (Close", False), ("t-2", True, True), (" < Open", False), ("t-2", True, True),
            (")  dan  (Close", False), ("t", True, True), (" > Open", False), ("t", True, True),
            (")  dan  (|Close", False), ("t", True, True), (" - Open", False), ("t", True, True),
            ("| >= 1.5 * Mean_Body_20) ;  0  lainnya", False)
        ],
        "3.6",
        [
            "OB_Bull_t : indikator biner zona penumpukan order beli institusional",
            "Mean_Body_20 : rata-rata ukuran tubuh lilin selama 20 periode terakhir"
        ]
    )

    b.add_h1("3.5 Formulasi Target Prediksi (Labeling Formulation)")
    b.add_p(
        "Target prediksi didefinisikan secara baku sebagai klasifikasi biner arah penutupan harga pada horizon waktu terstandardisasi 75 menit "
        "(lima candle bar M15 / T+5):"
    )
    b.add_equation_box(
        [
            ("Y", True, False), ("t", True, True),
            (" = 1  jika  Close", False), ("t+5", True, True), (" > Close", False), ("t", True, True),
            (" ;   0  jika  Close", False), ("t+5", True, True), (" <= Close", False), ("t", True, True)
        ],
        "3.7",
        [
            "Y_t : target label klasifikasi biner arah harga pada candle t",
            "Close_t : harga penutupan lilin pada waktu t",
            "Close_(t+5) : harga penutupan lilin 5 periode (75 menit) ke depan",
            "Nilai 1 : apresiasi harga (arah naik / Bullish)",
            "Nilai 0 : depresiasi atau stagnansi harga (arah turun / Bearish)"
        ]
    )

    b.add_h1("3.6 Pemodelan dan Pelatihan Machine Learning (Modeling & Tuning)")
    b.add_h2("3.6.1 Konfigurasi LightGBM Baseline (Default Parameters)")
    b.add_p(
        "Model LightGBM Baseline dilatih menggunakan pengaturan hyperparameter bawaan dari pustaka LightGBM untuk menjadi titik acuan dasar "
        "(benchmark awal): n_estimators = 100, learning_rate = 0.1, num_leaves = 31, min_child_samples = 20, subsample = 1.0, colsample_bytree = 1.0, "
        "reg_alpha = 0.0, reg_lambda = 0.0, dan objective = 'binary'. Model ini dilatih pada 34.785 sampel data latih yang sama tanpa penyesuaian penalti."
    )

    b.add_h2("3.6.2 Prosedur Optimasi Hyperparameter dan Konfigurasi LightGBM Tuned (Defensive Regularization)")
    b.add_p(
        "Guna mengatasi tantangan derau ekstrem deret waktu finansial, dilakukan optimasi hyperparameter dengan kerangka regularisasi defensif "
        "(defensive regularization) menggunakan data validasi independen (7.450 sampel). Konfigurasi optimal yang terpilih adalah:"
    )
    b.add_bullet("1. n_estimators = 800:", "Jumlah pohon boosting maksimal untuk konvergensi loss dengan laju lambat.")
    b.add_bullet("2. learning_rate = 0.015:", "Laju pembelajaran konservatif untuk mencegah overshooting pada gradien derau.")
    b.add_bullet("3. max_depth = 5 & num_leaves = 24:", "Pembatasan kedalaman dan jumlah daun secara ketat guna membatasi kompleksitas pohon.")
    b.add_bullet("4. min_child_samples = 50:", "Batas minimum sampel per daun untuk meredam memorisasi derau lokal.")
    b.add_bullet("5. subsample = 0.8 & colsample_bytree = 0.8:", "Bagging baris dan kolom 80% per iterasi guna mendiversifikasi struktur pohon.")
    b.add_bullet("6. reg_alpha = 0.1 & reg_lambda = 1.0:", "Penalti regularisasi L1 (Lasso) dan L2 (Ridge) untuk menekan bobot daun ekstrem.")
    b.add_bullet("7. class_weight = 'balanced':", "Penyeimbangan bobot kelas otomatis guna mengantisipasi sedikitnya ketidakseimbangan kelas arah harga.")

    b.add_h2("3.6.3 Model Pembanding (Benchmark Models: XGBoost & Random Forest)")
    b.add_p(
        "Sebagai tolok ukur keunggulan komparatif algoritma, dilatih dua model pembanding pada dataset dan protokol evaluasi yang identik:"
    )
    b.add_bullet("1. XGBoost Classifier:", "Dikonfigurasi dengan n_estimators=600, max_depth=5, learning_rate=0.02, subsample=0.8, colsample_bytree=0.8, reg_alpha=0.1, reg_lambda=1.0.")
    b.add_bullet("2. Random Forest Classifier:", "Dikonfigurasi dengan n_estimators=500, max_depth=8, min_samples_split=50, min_samples_leaf=25, max_features='sqrt', bootstrap=True.")

    b.add_h2("3.6.4 Protokol Pembekuan Model (v5.2 Model Protocol Freeze)")
    b.add_p(
        "Model terbaik diekspor ke dalam berkas joblib 'model_lightgbm_xauusd_m15_v52.pkl' dan dibekukan secara resmi (Frozen Model): "
        "tidak ada penambahan fitur baru, tidak ada retraining adaptif dinamis, dan tidak ada perubahan bobot selama validasi out-of-sample dan forward testing. "
        "Hal ini menjamin integritas pembuktian ilmiah yang konsisten, deterministik, dan dapat direplikasi secara independen."
    )

    b.add_h1("3.7 Perancangan Arsitektur Tiga Layer Sistem")
    b.add_p(
        "Guna memisahkan kecerdasan buatan dari manajemen risiko eksekusi finansial, sistem dirancang ke dalam arsitektur Tiga Layer Sistem:"
    )
    b.add_bullet(
        "1. Layer A (Machine Learning Core):",
        "Mengekstrak 65 fitur kanonikal dan menghasilkan estimasi probabilitas P(Up) dan P(Down) pada horizon 75 menit."
    )
    b.add_bullet(
        "2. Layer B (Selective Confidence & Safety Gate):",
        "Menyaring sinyal berkualitas tinggi: ambang keyakinan selektif tau >= 0.60 (60%), filter spread maksimal 35 poin, "
        "dan filter volatilitas ekstrem. Jika keyakinan < 0.60, sistem mengambil opsi penolakan (STANDBY)."
    )
    b.add_equation_box(
        [
            ("Signal", False, False), ("t", True, True),
            (" = BUY  jika  P(Up) >= 0.60 ;  SELL  jika  P(Down) >= 0.60 ;  STANDBY  lainnya", False)
        ],
        "3.8",
        [
            "Signal_t : instruksi sinyal Layer B yang diteruskan ke Layer C",
            "P(Up) : probabilitas prediksi arah naik (Bullish) dari model LightGBM Tuned",
            "P(Down) : probabilitas prediksi arah turun (Bearish) dari model LightGBM Tuned",
            "0.60 : ambang batas keyakinan minimum (60%) yang terbukti optimal pada validasi"
        ]
    )
    b.add_bullet(
        "3. Layer C (Capital Preservation & Dynamic Execution):",
        "Mengeksekusi order mikro (0.01 lot) via MetaTrader 5 API dengan penempatan Stop Loss presisi (maksimal risiko -$6.50 USD per trade), "
        "Take Profit adaptif berbasis Risk-Reward Ratio (RRR) 1:1.8 s.d. 1:2.0, trailing BEP (+0.20 USD), dan proteksi batasan kerugian harian maksimal (Daily Loss Limit)."
    )

    b.add_h1("3.8 Lingkungan Pengembangan Perangkat Lunak dan Komputasi")
    b.add_p("Eksperimen komputasi dan implementasi sistem dibangun pada spesifikasi lingkungan kerja sebagai berikut:")
    b.add_bullet("1. Perangkat Keras:", "Prosesor AMD Ryzen 7 / Intel Core i7 64-bit multi-core, RAM 16 GB DDR4, Penyimpanan SSD NVMe 512 GB.")
    b.add_bullet("2. Sistem Operasi:", "Microsoft Windows 11 Pro 64-bit.")
    b.add_bullet("3. Perangkat Lunak & Pustaka:", "Python 3.11/3.13, lightgbm, xgboost, scikit-learn, MetaTrader5 API, pandas, numpy, scipy, dan joblib.")
    b.add_bullet("4. Terminal Perdagangan:", "MetaTrader 5 Terminal broker Exness terhubung ke server perdagangan live.")

    b.add_h1("3.9 Metode Pengujian dan Metrik Evaluasi")
    b.add_h2("3.9.1 Pengujian Statistik Out-of-Sample")
    b.add_p(
        "Kinerja diskriminatif model diuji pada data uji out-of-sample (7.450 candle bar M15 independen) menggunakan metrik standar data science: "
        "Receiver Operating Characteristic - Area Under Curve (ROC-AUC), Logarithmic Loss (Log Loss), Brier Score kuadratis, Precision, Recall, "
        "F1-Score, dan Directional Accuracy. Pengujian ini menjawab Rumusan Masalah 1 (kinerja Baseline) dan Rumusan Masalah 2 (peningkatan kinerja Tuned)."
    )

    b.add_h2("3.9.2 Analisis Kontribusi Fitur: Relative Feature Gain dan Uji Ablasi Domain")
    b.add_p(
        "Untuk menjawab Rumusan Masalah 3, kontribusi variabel diuji melalui dua metode pelengkap: (1) Perhitungan bobot Relative Feature Gain "
        "dari seluruh pohon LightGBM guna mengetahui akumulasi penurunan loss per domain fitur (Teknikal, SMC, MTF, DXY, dan Makro); serta "
        "(2) Uji Ablasi Domain (Leave-One-Domain-Out Ablation Study) di mana model dilatih ulang dari awal tanpa kelompok fitur tertentu "
        "(65 -> 65 - SMC -> 65 - DXY -> 65 - Makro) guna membuktikan signifikansi kontribusi empiris masing-masing domain terhadap metrik performa."
    )

    b.add_h2("3.9.3 Pengujian Ambang Batas Keyakinan Selektif (Selective Confidence Thresholding)")
    b.add_p(
        "Diuji kurva trade-off antara ambang keyakinan (tau = 0.50, 0.55, 0.60, 0.65, 0.70) terhadap tingkat akurasi terarah (directional accuracy) "
        "dan persentase ketercakupan sampel (coverage rate) guna memvalidasi efektivitas opsi penolakan (reject option) dalam meredam derau pasar."
    )

    b.add_h2("3.9.4 Studi Observasi Validasi Operasional (Interim Live Forward Testing)")
    b.add_p(
        "Pengujian operasional live forward testing dieksekusi secara otomatis melalui MetaTrader 5 API pada akun perdagangan riil broker Exness. "
        "Sesuai standar kejujuran ilmiah akademik, hasil forward testing diposisikan sebagai studi observasional awal yang sedang berjalan (interim observational progress) "
        "untuk memverifikasi stabilitas eksekusi tanpa delay, ketahanan manajemen risiko, serta ketiadaan slippage yang merusak model, "
        "bukan sebagai klaim absolut sebelum target 100 trade jangka panjang terpenuhi."
    )

# ==============================================================================
# MAIN EXECUTION ROUTINE
# ==============================================================================
def main():
    base_dir = r"d:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama"
    os.makedirs(base_dir, exist_ok=True)

    # 1. Dokumen Mandiri: DRAF_BAB_1_SKRIPSI_REVISI_TERKINI_65_FITUR.docx
    doc_bab1 = docx.Document()
    b1 = SkripsiDocBuilder(doc_bab1)
    build_bab_1(b1)
    path_bab1 = os.path.join(base_dir, "DRAF_BAB_1_SKRIPSI_REVISI_TERKINI_65_FITUR.docx")
    doc_bab1.save(path_bab1)
    print(f"[BERHASIL] Bab 1 Mandiri tersimpan: {path_bab1}")

    # 2. Dokumen Terkonsolidasi: DRAF_LENGKAP_BAB_1_2_3_SKRIPSI_65_FITUR.docx
    doc_full = docx.Document()
    b_full = SkripsiDocBuilder(doc_full)
    
    # Tambahkan BAB I
    build_bab_1(b_full)
    doc_full.add_page_break()
    
    # Tambahkan BAB II
    build_bab_2(b_full)
    doc_full.add_page_break()
    
    # Tambahkan BAB III
    build_bab_3(b_full)
    
    path_full = os.path.join(base_dir, "DRAF_LENGKAP_BAB_1_2_3_SKRIPSI_65_FITUR.docx")
    doc_full.save(path_full)
    print(f"[BERHASIL] Dokumen Terkonsolidasi Bab 1, 2, dan 3 tersimpan: {path_full}")

    # 3. Dokumen Markdown Lengkap: DRAF_LENGKAP_BAB_1_2_3_SKRIPSI_65_FITUR.md
    md_lines = []
    for p in doc_full.paragraphs:
        t = p.text.strip()
        if not t:
            continue
        if t.startswith("BAB I") or t.startswith("BAB II") or t.startswith("BAB III"):
            md_lines.append("\n# " + t.replace("\n", " - ") + "\n")
        elif t.startswith("1.") or t.startswith("2.") or t.startswith("3."):
            first_word = t.split()[0]
            parts = first_word.split('.')
            if len(parts) == 2:
                md_lines.append("\n## " + t + "\n")
            elif len(parts) == 3:
                md_lines.append("\n### " + t + "\n")
            elif len(parts) == 4:
                md_lines.append("\n#### " + t + "\n")
            else:
                md_lines.append(t + "\n")
        elif p.paragraph_format.left_indent is not None and p.paragraph_format.first_line_indent is not None:
            md_lines.append("- " + t)
        else:
            md_lines.append(t + "\n")

    path_md = os.path.join(base_dir, "DRAF_LENGKAP_BAB_1_2_3_SKRIPSI_65_FITUR.md")
    with open(path_md, 'w', encoding='utf-8') as f:
        f.write("\n\n".join(md_lines))
    print(f"[BERHASIL] Dokumen Markdown Terkonsolidasi tersimpan: {path_md}")

if __name__ == '__main__':
    main()
