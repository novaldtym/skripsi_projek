# -*- coding: utf-8 -*-
"""
Generator Penggabungan Naskah BAB II dan BAB III SKRIPSI
Judul: Penerapan Algoritma LightGBM untuk Prediksi Probabilitas Arah Harga XAUUSD
       Berbasis Multi-Timeframe, Indeks Dolar AS (DXY), dan Makroekonomi
Penyusun: Nouval Ditya Maheswara (NIM: 123230165)
Program Studi Informatika, FTI, UPN "Veteran" Yogyakarta

Acuan Format Resmi UPNVY:
  1. Skripsi Galih Saputra (123220119) - CNN & PSO (hal 21, 23, 27)
  2. Skripsi Gregorius Rafael (123210102) - YOLOv8 & Ray Casting (hal 19)

Spesifikasi Teknis Layout:
  - Ukuran Kertas: A4 (Margin Top 4cm, Left 4cm, Bottom 3cm, Right 3cm)
  - Lebar Maksimal Bidang Cetak Teks: 14.0 cm = 5.51 inci
  - Font: Times New Roman 12pt, Spasi 1.5, Justified, Indentasi 1.0 cm (0.39 inci)
  - Rumus / Persamaan: Menggunakan Tab Stop Kanan dengan Dot Leaders resmi (WD_TAB_LEADER.DOTS),
    nomor persamaan di kanan (2.x / 3.x), tipografi matematika (italic, subscript), tanpa raw LaTeX ($$)
  - Tabel: Tabel Grid Sederhana (single line 0.5pt, tanpa shading mencolok), lebar total pas 5.50 inci
"""

import os
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.enum.table import WD_TABLE_ALIGNMENT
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

def generate_combined_bab2_bab3():
    doc = docx.Document()
    
    # 1. Konfigurasi Margin Halaman UPNVY (Top 4cm, Left 4cm, Bottom 3cm, Right 3cm)
    for section in doc.sections:
        section.top_margin = Inches(1.57)      # 4.0 cm
        section.left_margin = Inches(1.57)     # 4.0 cm
        section.bottom_margin = Inches(1.18)   # 3.0 cm
        section.right_margin = Inches(1.18)    # 3.0 cm

    # Konfigurasi Normal Style
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Times New Roman'
    normal_style.font.size = Pt(12)
    normal_style.font.color.rgb = RGBColor(0, 0, 0)
    normal_style.paragraph_format.line_spacing = 1.5
    normal_style.paragraph_format.space_after = Pt(4)
    normal_style.paragraph_format.space_before = Pt(0)

    # Helper Functions
    def add_chapter_title(text):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(18)
        p.paragraph_format.line_spacing = 1.5
        run = p.add_run(text)
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(14)
        return p

    def add_h1(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.5
        run = p.add_run(text)
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        return p

    def add_h2(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.5
        run = p.add_run(text)
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        return p

    def add_h3(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.5
        run = p.add_run(text)
        run.bold = True
        run.font.italic = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        return p

    def add_p(text):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.first_line_indent = Inches(0.39) # 1.0 cm indent
        run = p.add_run(text)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        return p

    def add_bullet(num_str, text):
        p = doc.add_paragraph()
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

    def add_equation_box(runs_data, eq_number, var_explanations=None):
        """
        Menambahkan persamaan matematika dengan format baku skripsi UPNVY:
        - Rumus di kiri dengan indentasi alinea 0.39 inci (1 cm)
        - Tab stop kanan di posisi 5.50 inci dengan dot leaders (titik-titik otomatis)
        - Nomor persamaan di tepi kanan: (2.x) atau (3.x)
        - Penjelasan variabel di bawahnya dengan indentasi rapi
        runs_data: list of tuples (text, is_italic, is_subscript, is_superscript)
        """
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.left_indent = Inches(0.39)
        
        # Tambahkan Tab Stop pada batas margin kanan (5.50 inci) dengan dot leader otomatis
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
                
        # Tab karakter memicu titik-titik otomatis ke batas kanan
        p.add_run(f"\t({eq_number})")

        if var_explanations:
            p_desc = doc.add_paragraph()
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
                r_item.font.size = Pt(10)

    # =========================================================================
    # ============================== BAB II ===================================
    # =========================================================================
    add_chapter_title("BAB II\nTINJAUAN PUSTAKA")

    # 2.1 PENELITIAN TERDAHULU
    add_h1("2.1 Penelitian Terdahulu (State of the Art)")
    add_p(
        "Kajian penelitian terdahulu (state-of-the-art) memiliki peranan yang sangat fundamental dalam memetakan posisi kebaruan "
        "(novelty), menelusuri evolusi metodologi pemodelan deret waktu finansial (Financial Time Series Forecasting), serta "
        "mengidentifikasi kesenjangan penelitian (research gaps) yang belum terselesaikan secara tuntas oleh literatur ilmiah sebelumnya. "
        "Domain perdagangan emas spot dunia (XAUUSD) telah menarik atensi luas dari kalangan peneliti kecerdasan buatan, ekonometrika finansial, "
        "dan komputasi kuantitatif. Namun demikian, telaah kritis terhadap berbagai publikasi ilmiah terindeks bereputasi internasional "
        "menunjukkan bahwa pendekatan peramalan harga pasar konvensional kerap mengalami kendala struktural yang membatasi penerapan praktisnya "
        "pada lingkungan perdagangan frekuensi tinggi (intraday)."
    )

    add_p(
        "Untuk menyajikan pemetaan komprehensif, Tabel 2.1 menyajikan matriks perbandingan kritis antara 13 penelitian terdahulu "
        "terkemuka dalam domain peramalan finansial dan machine learning dengan penelitian yang dilakukan pada tugas akhir ini. "
        "Matriks komparasi ini menelaah secara objektif aspek objek instrumen, algoritma machine learning yang diterapkan, dimensi variabel fitur, "
        "metrik performa yang dilaporkan, serta kelemahan metodologis yang ditinggalkan untuk diselesaikan oleh penelitian ini."
    )

    # TABEL 2.1 MATRIKS PENELITIAN TERDAHULU (GRID SEDERHANA, LEBAR TOTAL 5.50 INCI)
    p_t21_title = doc.add_paragraph()
    p_t21_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_t21_title.paragraph_format.space_before = Pt(8)
    p_t21_title.paragraph_format.space_after = Pt(4)
    r_t21 = p_t21_title.add_run("Tabel 2.1 Matriks Komparasi Penelitian Terdahulu (State-of-the-Art)")
    r_t21.bold = True
    r_t21.font.name = 'Times New Roman'
    r_t21.font.size = Pt(11)

    t21_data = [
        ["No", "Peneliti (Tahun)", "Objek & Metode", "Variabel / Fitur Masukan", "Kelemahan & Research Gap"],
        [
            "1", "Al-Thaqeb et al.\n(2026)", "XAUUSD (D1)\nRandom Forest, SVM, ANN",
            "Harga OHLCV historis dan indikator makroekonomi (suku bunga, minyak).",
            "Hanya menggunakan data harian (D1), tidak memodelkan mikrostruktur SMC intraday, dan ketiadaan live forward testing."
        ],
        [
            "2", "Ben Jabeur et al.\n(2024)", "Emas Spot Harian\nXGBoost + SHAP Values",
            "Indeks risiko geopolitik (GPR), volatilitas VIX, harga komoditas global.",
            "Berorientasi regresi nominal jangka panjang, tidak menghasilkan probabilitas klasifikasi pemicu order, dan komputasi lambat."
        ],
        [
            "3", "Kazemdehbashi\n(2026)", "Deret Waktu Emas\nTATS Klasifikasi + LSTM",
            "Data sekuensial deret waktu harga emas harian.",
            "Model deep learning lambat untuk eksekusi real-time, tidak menguji timeframe M15, dan belum diuji pada eksekusi pasar nyata."
        ],
        [
            "4", "Zhou et al.\n(2025)", "Pasar Saham Global\nARIMA, RNN, LightGBM",
            "Multi-lag returns, volume perdagangan, indikator volatilitas.",
            "Objek berupa saham konvensional (bukan emas leverage tinggi yang sensitif DXY), dan tidak ada integrasi eksekusi terminal trading."
        ],
        [
            "5", "Sayegh & Accary\n(2026)", "Emas Spot & DXY\nEkonometrika 2000-2025",
            "Data return harian XAUUSD dan Indeks Dolar AS (DXY).",
            "Analisis retrospektif statistik tanpa model machine learning otomatis, tidak memanfaatkan timeframe intraday untuk sinyal perdagangan."
        ],
        [
            "6", "Gono et al.\n(2023)", "Saham & Komoditas\nXGBoost Regresi Nominal",
            "Indikator teknikal lagging klasik (SMA, EMA, RSI, MACD).",
            "Terjebak ilusi regresi nominal (R^2 > 0.98 semu akibat lagged persistence), menghasilkan lagging error parah saat pembalikan arah pasar."
        ],
        [
            "7", "Nasrul et al.\n(2026)", "Emas Berjangka\nSVR & Random Forest Regresi",
            "Data historis harga penutupan dan volume perdagangan.",
            "Terjadi kebocoran data masa depan (lookahead bias) akibat normalisasi global, serta ketiadaan boundary purging pada time-series split."
        ],
        [
            "8", "Li (2023)", "Forex (EURUSD)\nCNN + Bi-LSTM Citra 2D",
            "Transformasi matriks citra 2D dari pola candlestick teknikal.",
            "Beban komputasi inferensi sangat berat (>500 ms per candle), rentan overfitting pada derau mikro, dan mengabaikan jadwal berita makro."
        ],
        [
            "9", "Landge (2024)", "Emas & Logam Mulia\nRandom Forest Multi-Class",
            "Indikator moving average dan osilator momentum standar.",
            "Target multi-class menghasilkan kelas sangat tidak seimbang; ambang batas statis 50% memicu overtrading pada kondisi pasar sideways."
        ],
        [
            "10", "López de Prado\n(2018)", "Deret Waktu Finansial\nTriple-Barrier & Meta-Label",
            "Mikrostruktur pasar, order flow imbalance, fraktal volatilitas.",
            "Kerangka teoretis ekonometrika yang kokoh namun belum diimplementasikan pada mikrostruktur SMC emas M15 dan integrasi live API MT5."
        ],
        [
            "11", "Ke et al. (2017)", "Tabular Benchmark\nLightGBM (GOSS & EFB)",
            "Dataset tabular multidomain sintetis dan empiris.",
            "Penelitian fondasi algoritma; belum mengeksplorasi tantangan domain-spesifik deret waktu non-stasioner dengan delayed confirmation SMC."
        ],
        [
            "12", "Chen & Guestrin\n(2016)", "Tree Boosting System\nXGBoost Scalable System",
            "Dataset tabular sparse berdimensi tinggi.",
            "Penelitian fondasi; skema level-wise exact greedy membutuhkan alokasi memori dan waktu komputasi pelatihan jauh lebih tinggi dari LightGBM."
        ],
        [
            "13", "Breiman (2001)", "Ensemble Bagging\nRandom Forest Classifier",
            "Dataset klasifikasi dan regresi multivariat.",
            "Fondasi bagging; tidak memiliki mekanisme gradient loss reduction berbobot sehingga kurang adaptif pada dataset finansial sarat derau."
        ],
        [
            "14", "Penelitian Ini\n(Nouval, 2026)", "XAUUSD M15 Tunggal\nLightGBM (v5.2 Frozen)",
            "65 Fitur Kanonikal Multidomain: Geometri Candle, SMC Kausal t-2, Fibo, Ribbon EMA 9/26, DXY Price Action, MTF H1/H4, Proksi Makro.",
            "MENGISI SELURUH GAP: Klasifikasi biner probabilitas arah terkalibrasi; bebas lookahead bias; Tiga Layer Sistem; serta live forward testing MT5."
        ]
    ]

    t21 = doc.add_table(rows=len(t21_data), cols=5)
    t21.alignment = WD_TABLE_ALIGNMENT.CENTER
    t21.autofit = False
    apply_table_grid_borders(t21)

    # Lebar kolom: 0.35 + 1.10 + 1.25 + 1.30 + 1.50 = 5.50 inci (Sangat pas dengan margin teks)
    col_w21 = [Inches(0.35), Inches(1.10), Inches(1.25), Inches(1.30), Inches(1.50)]
    for r_idx, row in enumerate(t21.rows):
        is_hdr = (r_idx == 0)
        is_novelty = (r_idx == len(t21_data) - 1)
        for c_idx, cell in enumerate(row.cells):
            cell.width = col_w21[c_idx]
            cell.text = t21_data[r_idx][c_idx]
            set_cell_margins(cell, top=35, bottom=35, left=45, right=45)
            p_c = cell.paragraphs[0]
            p_c.alignment = WD_ALIGN_PARAGRAPH.CENTER if (is_hdr or c_idx == 0) else WD_ALIGN_PARAGRAPH.JUSTIFY
            p_c.paragraph_format.line_spacing = 1.0
            p_c.paragraph_format.space_before = Pt(1)
            p_c.paragraph_format.space_after = Pt(1)
            for r in p_c.runs:
                r.font.name = 'Times New Roman'
                r.font.size = Pt(8.5)
                if is_hdr:
                    r.bold = True
                    r.font.size = Pt(9)
                elif is_novelty:
                    r.bold = True
            if is_hdr:
                set_cell_shading(cell, "F2F4F4")
            elif is_novelty:
                set_cell_shading(cell, "EBF5FB")

    add_p(
        "Berdasarkan pemetaan komparasi pada Tabel 2.1, teridentifikasi empat kesenjangan penelitian (research gaps) utama:"
    )
    add_bullet(
        "1. Kesenjangan Formulasi Masalah (Regresi vs Klasifikasi):",
        "Penelitian terdahulu yang memaksakan regresi nominal terperangkap dalam persistensi lag semu (R^2 > 0.98), di mana model hanya membuntuti "
        "harga candle sebelumnya dan gagal mendeteksi titik belok tren. Penelitian ini secara ilmiah memformulasikan tugas ke dalam klasifikasi biner probabilitas diskrit."
    )
    add_bullet(
        "2. Kesenjangan Integritas Temporal (Lookahead Bias):",
        "Banyak sistem yang mengklaim akurasi tinggi ternyata mengalami kebocoran data masa depan akibat deteksi Order Block secara retroaktif. "
        "Penelitian ini menerapkan delayed confirmation kausal t-2 murni."
    )
    add_bullet(
        "3. Kesenjangan Konteks Intermarket dan Kalender Makro:",
        "Sebagian besar penelitian mengisolasi data XAUUSD tanpa memperhitungkan transmisi DXY dan kalender berita makro (NFP, CPI, FOMC). "
        "Penelitian ini mengintegrasikan 14 fitur DXY dan 3 proksi kalender makro secara tersinkronisasi."
    )
    add_bullet(
        "4. Kesenjangan Pengujian Pasar Riil dan Arsitektur Sistem:",
        "Mayoritas literatur berhenti pada backtesting in-sample statis. Penelitian ini menguji sistem secara live forward testing melalui "
        "MetaTrader 5 API dengan arsitektur terstruktur Tiga Layer Sistem (ML Core, Confidence Gate, dan Risk Policy)."
    )

    # 2.2 LANDASAN TEORI
    add_h1("2.2 Landasan Teori")

    # 2.2.1 PASAR EMAS
    add_h2("2.2.1 Pasar Komoditas Emas (XAUUSD) dan Karakteristik Deret Waktu Finansial")
    add_p(
        "Perdagangan komoditas emas spot terhadap Dolar Amerika Serikat (XAUUSD) dalam bentuk kontrak Contract for Difference (CFD) "
        "merupakan instrumen derivatif finansial dengan perputaran likuiditas harian mencapai ratusan miliar dolar AS. Karakteristik pergerakan "
        "harga emas pada skala waktu intraday memiliki sifat ketakstasioneran (non-stationarity) dengan akar unit I(1). Oleh karena itu, "
        "data harga mentah harus ditransformasikan ke dalam imbal hasil logaritmis (log return) atau rasio geometris stasioner:"
    )
    add_equation_box(
        [
            ("R", True, True), ("t", True, True), (" = ln( P", False), ("t", True, True),
            (" / P", False), ("t-1", True, True), (" )", False)
        ],
        "2.1",
        [
            "R_t : laju pengembalian logaritmis (log return) pada periode t",
            "P_t : harga penutupan emas pada periode saat ini",
            "P_(t-1) : harga penutupan emas pada satu periode sebelumnya"
        ]
    )

    # 2.2.2 TRANSMISI INTERMARKET DXY
    add_h2("2.2.2 Transmisi Intermarket Indeks Dolar AS (DXY) dan Siklus Makroekonomi")
    add_p(
        "Emas dinilai secara global dalam mata uang Dolar AS (USD). Hubungan ini melahirkan hukum korelasi keterbalikan (reverse correlation) "
        "di mana penguatan Indeks Dolar AS (DXY) cenderung menekan harga emas, dan pelemahan DXY memicu apresiasi harga emas (Sayegh & Accary, 2026). "
        "Selain itu, pergerakan intraday dipengaruhi oleh siklus rilis berita makroekonomi berdampak tinggi seperti Non-Farm Payrolls (NFP), "
        "Consumer Price Index (CPI), dan rapat Federal Open Market Committee (FOMC)."
    )

    # 2.2.3 SMART MONEY CONCEPTS
    add_h2("2.2.3 Mikrostruktur Pasar Smart Money Concepts (SMC) dan Kausalitas Price Action")
    add_p(
        "Smart Money Concepts (SMC) adalah metodologi analisis aksi harga (price action) yang melacak jejak akumulasi dan distribusi modal institusi besar. "
        "Konsep ini mengidentifikasi struktur geometri pasar objektif: Order Block (OB) sebagai jejak order institusi, Fair Value Gap (FVG) sebagai "
        "ketidakseimbangan likuiditas, Break of Structure (BOS) sebagai penembusan tren kelanjutan, Change of Character (CHoCH) sebagai sinyal pembalikan tren, "
        "dan Liquidity Sweep sebagai pembersihan stop-loss trader ritel."
    )

    # 2.2.4 LOOKAHEAD BIAS
    add_h2("2.2.4 Kebocoran Data Masa Depan (Lookahead Bias) dalam Rekayasa Fitur Finansial")
    add_p(
        "Lookahead bias adalah kebocoran informasi masa depan ke dalam data masa lalu yang merusak integritas ilmiah pemodelan deret waktu (López de Prado, 2018). "
        "Dalam penelitian ini, seluruh fitur dirancang secara kausal: Order Block menggunakan delayed confirmation t-2 (hanya aktif setelah dua lilin tertutup sempurna), "
        "indikator multi-timeframe H1/H4 dihitung berbasis shift-1, dan data DXY diselaraskan menggunakan forward fill tanpa backward fill."
    )

    # 2.2.5 KLASIFIKASI VS REGRESI
    add_h2("2.2.5 Formulasi Masalah: Klasifikasi Biner Probabilitas Diskrit versus Regresi Nominal")
    add_p(
        "Regresi nominal yang memprediksi nilai dolar masa depan rentan terhadap persistensi lag di mana model hanya menebak P_(t+1) mendekati P_t. "
        "Sebaliknya, tindakan di pasar finansial bersifat diskrit (BUY, SELL, STANDBY). Oleh karena itu, tugas peramalan diformulasikan ke dalam "
        "klasifikasi biner arah pergerakan harga pada horizon terstandardisasi 75 menit (lima candle M15 / T+5):"
    )
    add_equation_box(
        [
            ("Y", True, False), ("t", True, True),
            (" = 1  jika  Close", False), ("t+5", True, True), (" > Close", False), ("t", True, True),
            (" ;   0  jika  Close", False), ("t+5", True, True), (" <= Close", False), ("t", True, True)
        ],
        "2.2",
        [
            "Y_t : target label klasifikasi biner arah harga pada candle t",
            "Close_t : harga penutupan emas pada candle saat ini",
            "Close_(t+5) : harga penutupan emas lima candle (75 menit) ke depan",
            "Nilai 1 : arah pergerakan naik (Bullish)",
            "Nilai 0 : arah pergerakan turun atau stagnan (Bearish)"
        ]
    )

    # 2.2.6 ALGORITMA POHON KEPUTUSAN
    add_h2("2.2.6 Algoritma Machine Learning Berbasis Pohon Keputusan (Tree-Based Models)")
    add_p(
        "Algoritma berbasis pohon keputusan dan boosting merupakan standar emas untuk data tabular finansial karena ketahanannya terhadap pencilan (outliers) "
        "dan kemampuannya menangkap interaksi non-linear antar fitur."
    )

    add_h3("2.2.6.1 Light Gradient Boosting Machine (LightGBM)")
    add_p(
        "LightGBM (Ke et al., 2017) menerapkan Gradient-based One-Side Sampling (GOSS) untuk mempertahankan sampel bergradien besar, "
        "Exclusive Feature Bundling (EFB) untuk memadatkan fitur jarang (sparse), dan Leaf-wise Tree Growth untuk meminimalkan fungsi kerugian "
        "secara lebih cepat dan presisi dibandingkan pohon level-wise konvensional."
    )

    add_h3("2.2.6.2 Extreme Gradient Boosting (XGBoost) dan Random Forest (RF)")
    add_p(
        "XGBoost (Chen & Guestrin, 2016) menerapkan pendekatan boosting dengan regularisasi Taylor order kedua dan skema level-wise. "
        "Random Forest (Breiman, 2001) menerapkan paradigma Bootstrap Aggregating (Bagging) dengan membangun ratusan pohon keputusan paralel "
        "berbasis subset data dan fitur acak."
    )

    # 2.2.7 AMBANG KEYAKINAN SELEKTIF
    add_h2("2.2.7 Ambang Batas Keyakinan Selektif (Selective Confidence Thresholding / Reject Option)")
    add_p(
        "Dalam kondisi pasar finansial yang sarat derau, probabilitas estimasi model kerap berada pada rentang abu-abu (40% - 60%). "
        "Memaksakan transaksi pada kondisi ini memicu kerugian spread. Penelitian ini menerapkan klasifikasi selektif (Reject Option):"
    )
    add_equation_box(
        [
            ("Signal", True, False), ("t", True, True),
            (" = BUY jika P(Y=1) >= tau ;  SELL jika P(Y=0) >= tau ;  STANDBY lainnya", False)
        ],
        "2.3",
        [
            "Signal_t : keputusan operasional pada candle t",
            "P(Y=1) : estimasi probabilitas kenaikan harga dari model LightGBM",
            "P(Y=0) : estimasi probabilitas penurunan harga (1 - P(Y=1))",
            "tau : ambang batas keyakinan selektif (tau = 0.60 untuk normal, tau = 0.65 untuk sniper)",
            "STANDBY : opsi penolakan transaksi saat pasar ambigu (Reject Option)"
        ]
    )

    # 2.2.8 METRIK EVALUASI
    add_h2("2.2.8 Metrik Evaluasi Kinerja Klasifikasi Statistik dan Kinerja Finansial")
    add_p(
        "Evaluasi dilakukan secara terpisah pada dua domain metrik independen:"
    )
    add_bullet(
        "1. Metrik Klasifikasi Statistik:",
        "Mencakup ROC-AUC, Log Loss, Brier Score, Precision, Recall, dan F1-Score."
    )
    add_equation_box(
        [
            ("LogLoss = - (1/N) * sum( y", False), ("i", True, True), (" * ln(p", False), ("i", True, True),
            (") + (1 - y", False), ("i", True, True), (") * ln(1 - p", False), ("i", True, True), (") )", False)
        ],
        "2.4",
        [
            "N : jumlah total sampel pengujian",
            "y_i : label aktual (0 atau 1) pada sampel ke-i",
            "p_i : estimasi probabilitas model untuk kelas 1 pada sampel ke-i"
        ]
    )
    add_equation_box(
        [
            ("Brier_Score = (1/N) * sum( (p", False), ("i", True, True), (" - y", False), ("i", True, True), (")^2 )", False)
        ],
        "2.5",
        [
            "Brier_Score : ukuran kalibrasi probabilitas kuadratis (semakin mendekati 0 semakin presisi)"
        ]
    )
    add_bullet(
        "2. Metrik Kinerja Finansial Pasar Riil:",
        "Mencakup Directional Accuracy (persentase ketepatan arah pada horizon 75 menit), Win Rate (persentase transaksi untung), "
        "Profit Factor (rasio laba kotor terhadap rugi kotor), dan Maximum Drawdown (penurunan nilai ekuitas puncak ke lembah terdalam)."
    )
    add_equation_box(
        [
            ("Profit_Factor = (Total Gross Profit) / (Total Gross Loss)", False)
        ],
        "2.6",
        [
            "Total Gross Profit : akumulasi dolar dari seluruh transaksi menang",
            "Total Gross Loss : akumulasi dolar dari seluruh transaksi kalah (nilai absolut)"
        ]
    )
    add_equation_box(
        [
            ("MDD = max [ (Peak - Equity", False), ("t", True, True), (") / Peak ] * 100%", False)
        ],
        "2.7",
        [
            "MDD : Maximum Drawdown (penurunan nilai portofolio terdalam)",
            "Peak : titik ekuitas saldo tertinggi historis",
            "Equity_t : titik ekuitas terendah pasca-puncak pada periode t"
        ]
    )

    # 2.2.9 METATRADER 5 API
    add_h2("2.2.9 Antarmuka Pemrograman Aplikasi MetaTrader 5 (MT5 Python API)")
    add_p(
        "MetaTrader 5 Python API memungkinkan integrasi langsung antara model inferensi machine learning dan terminal perdagangan live broker. "
        "Sistem dapat menarik data candle M15 terbaru setiap 15 menit, mengekstrak 65 fitur kanonikal, menjalankan inferensi LightGBM, "
        "dan mengirimkan tiket pesanan pasar otomatis lengkap dengan batas Stop Loss dan Take Profit."
    )

    # =========================================================================
    # ============================== PAGE BREAK ===============================
    # =========================================================================
    doc.add_page_break()

    # =========================================================================
    # ============================== BAB III ==================================
    # =========================================================================
    add_chapter_title("BAB III\nMETODOLOGI PENELITIAN")

    # 3.1 KERANGKA KERJA
    add_h1("3.1 Kerangka Kerja Penelitian (CRISP-DM)")
    add_p(
        "Penelitian ini mengadopsi metodologi standar Cross-Industry Standard Process for Data Mining (CRISP-DM) yang disesuaikan secara khusus "
        "untuk komputasi deret waktu finansial kausal. Kerangka kerja terdiri atas 6 fase terstruktur:"
    )
    add_bullet(
        "1. Fase Pemahaman Domain (Business Understanding):",
        "Merumuskan masalah peramalan arah harga XAUUSD M15, menetapkan horizon diskrit 75 menit (T+5), dan memisahkan arsitektur Tiga Layer Sistem."
    )
    add_bullet(
        "2. Fase Pengumpulan Data (Data Understanding):",
        "Menghimpun data sekunder 50.000 candle M15 XAUUSD, 10.000 bar H1, 5.000 bar H4, dan 50.000 bar DXY via API MetaTrader 5 broker teregulasi."
    )
    add_bullet(
        "3. Fase Pra-pengolahan Data & Rekayasa Fitur (Data Preparation):",
        "Sinkronisasi waktu forward fill (ffill), rekayasa 65 fitur kanonikal anti-leakage, pembentukan target biner T+5, dan split kronologis 80:20."
    )
    add_bullet(
        "4. Fase Pemodelan (Modeling):",
        "Melatih LightGBM teroptimasi defensif dengan pembobotan kelas seimbang, serta melatih model pembanding XGBoost dan Random Forest."
    )
    add_bullet(
        "5. Fase Evaluasi (Evaluation):",
        "Evaluasi statistik out-of-sample (ROC-AUC, Log Loss, Brier Score, F1-Score) dan evaluasi kurva ambang keyakinan selektif."
    )
    add_bullet(
        "6. Fase Penerapan Pasar Riil (Deployment & Forward Testing):",
        "Menghubungkan model beku (v5.2 Frozen Protocol) ke bot MetaTrader 5 API pada akun terstandardisasi $500.00 USD dan mencatat log transaksi riil."
    )

    # 3.2 PENGUMPULAN DATA
    add_h1("3.2 Pengumpulan Data (Data Collection)")
    add_h2("3.2.1 Instrumen dan Sumber Data Deret Waktu Finansial")
    add_p(
        "Data sekunder dihimpun secara otomatis dari terminal MetaTrader 5 broker Exness menggunakan antarmuka Python MT5 API:"
    )
    add_bullet("1. XAUUSD Timeframe M15:", "Sebanyak 50.000 candle bar (mencakup 2 tahun perdagangan aktif 2024-2026).")
    add_bullet("2. XAUUSD Timeframe H1 & H4:", "Sebanyak 10.000 candle bar H1 dan 5.000 candle bar H4 untuk ekstraksi jangkar tren jangka panjang.")
    add_bullet("3. Indeks Dolar AS (DXY M15):", "Sebanyak 50.000 candle bar M15 tersinkronisasi pada zona waktu broker yang sama.")

    add_h2("3.2.2 Proksi Kalender Siklus Makroekonomi (Calendar-Based Macro-Event Proxy)")
    add_p(
        "Variabel peristiwa berita makroekonomi diformulasikan sebagai proksi siklus kalender berbasis tanggal dan hari kerja tanpa angka aktual:"
    )
    add_bullet("1. Is_NFP_Week:", "Bernilai 1 jika tanggal berada di rentang 1-7 dan hari kerja Senin-Jumat pada pekan pertama setiap bulan.")
    add_bullet("2. Is_CPI_Day:", "Bernilai 1 jika tanggal berada di rentang 10-15 pada hari kerja aktif setiap bulan.")
    add_bullet("3. Is_FOMC_Week:", "Bernilai 1 jika tanggal berada pada pekan ketiga setiap bulan berjalan.")

    # 3.3 PRA-PENGOLAHAN DATA
    add_h1("3.3 Pra-pengolahan Data dan Penyelarasan Waktu")
    add_p(
        "Data XAUUSD M15 ditetapkan sebagai indeks waktu acuan. Penyelarasan data DXY dilakukan dengan forward fill (ffill) kausal tanpa backward fill (bfill). "
        "Dataset bersih dibagi secara kronologis (time-series split) tanpa pengacakan masa depan:"
    )
    add_bullet("1. Data Latih (Training Set 80%):", "Mencakup ~40.000 candle bar awal untuk pelatihan dan optimasi pohon keputusan.")
    add_bullet("2. Data Uji Out-of-Sample (Test Set 20%):", "Mencakup ~10.000 candle bar akhir untuk validasi murni performa generalisasi model.")

    # 3.4 REKAYASA FITUR (TABEL 3.1 MASTER 65 FITUR)
    add_h1("3.4 Rekayasa Fitur Multidomain (Master 65 Fitur Kanonikal v5.2)")
    add_p(
        "Penelitian ini merancang 65 fitur prediktif multidomain kausal yang terbagi ke dalam 9 kelompok informasi. "
        "Tabel 3.1 menyajikan daftar lengkap 65 fitur kanonikal beserta formula dan mekanisme proteksi kausalitasnya."
    )

    # TABEL 3.1 MASTER 65 FITUR (GRID SEDERHANA, TOTAL LEBAR 5.50 INCI)
    p_t31_title = doc.add_paragraph()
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
        # 4-15
        ["4", "FVG_Bull (Struktur SMC)", "Low_t > High_(t-2)", "Membandingkan low t terhadap high t-2"],
        ["5", "FVG_Bear (Struktur SMC)", "High_t < Low_(t-2)", "Membandingkan high t terhadap low t-2"],
        ["6", "Dist_Support (Struktur SMC)", "(Close_t - min(Low_(t-20:t-1))) / Close_t", "Shift-1 rolling min 20 bar historis"],
        ["7", "Dist_Resistance (Struktur SMC)", "(max(High_(t-20:t-1)) - Close_t) / Close_t", "Shift-1 rolling max 20 bar historis"],
        ["8", "BOS_Bull (Struktur SMC)", "Close_t > Swing_High_20", "Penembusan plafon shift-1 historis"],
        ["9", "BOS_Bear (Struktur SMC)", "Close_t < Swing_Low_20", "Penembusan lantai shift-1 historis"],
        ["10", "CHoCH_Bull (Struktur SMC)", "Close_t > Swing_High_20 and Trend_20 < 0", "Pembalikan tren struktural kausal"],
        ["11", "CHoCH_Bear (Struktur SMC)", "Close_t < Swing_Low_20 and Trend_20 > 0", "Pembalikan tren struktural kausal"],
        ["12", "Liquidity_Sweep_High (SMC)", "High_t > Swing_High_20 and Close_t < Plafon", "Penolakan harga atas kausal bar t"],
        ["13", "Liquidity_Sweep_Low (SMC)", "Low_t < Swing_Low_20 and Close_t > Lantai", "Penolakan harga bawah kausal bar t"],
        ["14", "Order_Block_Bull (Institusi SMC)", "Bear_Candle_(t-2) and Impulsive_Bull_Bar_t", "Delayed confirmation t-2 sebelum ekspansi"],
        ["15", "Order_Block_Bear (Institusi SMC)", "Bull_Candle_(t-2) and Impulsive_Bear_Bar_t", "Delayed confirmation t-2 sebelum ekspansi"],
        # 16-19
        ["16", "Fibo_Pos_100 (Fibonacci)", "(Close_t - Low_100) / (Range_100 + eps)", "Rolling window 100 lilin historis"],
        ["17", "Fibo_Dist_382 (Fibonacci)", "(Close_t - Fibo_382) / Close_t", "Jarak relatif ke rasio 38.2% historis"],
        ["18", "Fibo_Dist_500 (Fibonacci)", "(Close_t - Fibo_500) / Close_t", "Jarak relatif ke level ekuilibrium 50.0%"],
        ["19", "Fibo_Dist_618 (Fibonacci)", "(Close_t - Fibo_618) / Close_t", "Jarak relatif ke Golden Pocket 61.8%"],
        # 20-31
        ["20", "RSI_14 (Osilator Momentum)", "100 - (100 / (1 + RS_14))", "Formula standar Wilder 14 periode"],
        ["21", "BB_Bandwidth (Volatilitas)", "(4 * std_20) / (SMA_20 + eps)", "Lebar pita Bollinger Bands 20 bar"],
        ["22", "BB_Pos (Volatilitas)", "(Close_t - Lower_BB) / (4 * std_20 + eps)", "Posisi harga relatif di dalam pita BB"],
        ["23", "XAU_Return_1 (Imbal Hasil)", "(Close_t - Close_(t-1)) / Close_(t-1)", "Laju perubahan return 1 bar M15"],
        ["24", "XAU_Return_3 (Imbal Hasil)", "(Close_t - Close_(t-3)) / Close_(t-3)", "Laju perubahan return 3 bar (45 menit)"],
        ["25", "XAU_Return_5 (Imbal Hasil)", "(Close_t - Close_(t-5)) / Close_(t-5)", "Laju perubahan return 5 bar (75 menit)"],
        ["26", "Consecutive_Bull (Persistensi)", "Jumlah lilin hijau berurutan tanpa jeda", "Dihitung kausal lilin berjalan"],
        ["27", "Consecutive_Bear (Persistensi)", "Jumlah lilin merah berurutan tanpa jeda", "Dihitung kausal lilin berjalan"],
        ["28", "ATR_14 (Volatilitas Fisik)", "Rolling mean 14 True Range (TR)", "Formula Average True Range 14 bar"],
        ["29", "ADX_14 (Kekuatan Tren)", "Average Directional Index 14 periode", "Mengukur intensitas tren absolut"],
        ["30", "Volume_Ratio (Dinamika Volume)", "Tick_Volume_t / Mean_Volume_20", "Rasio volume terhadap rata-rata 20 bar"],
        ["31", "Swing_High_20 (Anchor Harga)", "Rolling max(High_(t-20:t-1))", "Shift-1 batas plafon tertinggi historis"],
        # 32-37
        ["32", "Zone_A_Bounce_Bull (Zona Spasial)", "Dist_Support <= 0.0015 and Lower_Wick >= 0.20", "Pantulan presisi di lantai support"],
        ["33", "Zone_A_Bounce_Bear (Zona Spasial)", "Dist_Resistance <= 0.0015 and Upper_Wick >= 0.20", "Pantulan presisi di atap resistensi"],
        ["34", "Zone_B_Prox_Bull (Zona Spasial)", "Dist_Support <= 0.0040 and Lower_Wick >= 0.18", "Kedekatan proksimal zona demand"],
        ["35", "Zone_B_Prox_Bear (Zona Spasial)", "Dist_Resistance <= 0.0040 and Upper_Wick >= 0.18", "Kedekatan proksimal zona supply"],
        ["36", "Zone_Clearance_Safe_Bull", "Dist_Resistance >= 0.0018 (>= 18 pip)", "Ruang gerak aman ke resistensi atas"],
        ["37", "Zone_Clearance_Safe_Bear", "Dist_Support >= 0.0018 (>= 18 pip)", "Ruang gerak aman ke support bawah"],
        # 38-43
        ["38", "EMA_9_Cross_26_Bull (Ribbon M15)", "EMA_9 > EMA_26", "Status persilangan pita EMA 9 dan 26"],
        ["39", "Dist_EMA9_M15 (Ribbon M15)", "(Close_t - EMA_9) / Close_t", "Deviasi harga relatif terhadap EMA 9"],
        ["40", "Dist_EMA26_M15 (Ribbon M15)", "(Close_t - EMA_26) / Close_t", "Deviasi harga relatif terhadap EMA 26"],
        ["41", "Spread_EMA_9_26 (Ribbon M15)", "(EMA_9 - EMA_26) / Close_t", "Lebar keregangan pita momentum"],
        ["42", "Pullback_EMA_Bull (Ribbon M15)", "EMA_Cross=1 and Low <= EMA9 and Close > EMA9", "Pantulan pullback saat tren naik"],
        ["43", "Pullback_EMA_Bear (Ribbon M15)", "EMA_Cross=0 and High >= EMA9 and Close < EMA9", "Pantulan pullback saat tren turun"],
        # 44-56
        ["44", "DXY_Return_1 (Intermarket DXY)", "Laju perubahan return 1 bar DXY", "Disinkronkan via forward fill kausal"],
        ["45", "DXY_Return_3 (Intermarket DXY)", "Laju perubahan return 3 bar DXY", "Disinkronkan via forward fill kausal"],
        ["46", "DXY_Trend (Intermarket DXY)", "DXY_Close > Rolling_Mean_20(DXY)", "Arah tren makro Dolar AS"],
        ["47", "XAU_DXY_Ratio (Rasio Intermarket)", "XAU_Close / (DXY_Close + eps)", "Rasio kekuatan komparatif Emas vs DXY"],
        ["48", "XAU_DXY_Ratio_Return", "Pct_change_3(XAU_DXY_Ratio)", "Momentum perubahan rasio intermarket"],
        ["49", "DXY_Dist_Resistance (DXY POI)", "(DXY_High_20 - DXY_Close) / DXY_Close", "Jarak Dolar ke benteng resistensi DXY"],
        ["50", "DXY_Dist_Support (DXY POI)", "(DXY_Close - DXY_Low_20) / DXY_Close", "Jarak Dolar ke lantai support DXY"],
        ["51", "DXY_At_Supply_POI (DXY POI)", "DXY_Dist_Resistance <= 0.0010", "Dolar membentur supply (Bullish Emas)"],
        ["52", "DXY_At_Demand_POI (DXY POI)", "DXY_Dist_Support <= 0.0010", "Dolar menyentuh demand (Bearish Emas)"],
        ["53", "DXY_RSI_14 (Osilator DXY)", "RSI 14 periode dari Indeks Dolar", "Kondisi jenuh beli/jual Indeks Dolar"],
        ["54", "DXY_BOS_Bull (Struktur DXY)", "DXY_Close > DXY_Swing_High_20", "Penembusan struktur bullish Dolar"],
        ["55", "DXY_BOS_Bear (Struktur DXY)", "DXY_Close < DXY_Swing_Low_20", "Penembusan struktur bearish Dolar"],
        ["56", "SMT_Divergence_Bull (SMT Tool)", "XAU_Low < Min_10 and DXY_High <= Max_10", "Manipulasi bandar (Sinyal Beli Emas)"],
        # 57-62
        ["57", "SMT_Divergence_Bear (SMT Tool)", "XAU_High > Max_10 and DXY_Low >= Min_10", "Manipulasi bandar (Sinyal Jual Emas)"],
        ["58", "Trend_H1_Bull (Multi-Timeframe)", "Close_(H1, t-1) > EMA_(50, H1)", "Shift-1 candle H1 tertutup sempurna"],
        ["59", "Trend_H1_Strong (Multi-Timeframe)", "EMA_(50, H1) > EMA_(200, H1)", "Golden cross tren mayor 1 jam"],
        ["60", "H1_Dist_EMA50 (Multi-Timeframe)", "(Close_(H1, t-1) - EMA_50) / Close", "Deviasi harga 1 jam terhadap EMA 50"],
        ["61", "Trend_H4_Bull (Multi-Timeframe)", "Close_(H4, t-1) > EMA_(50, H4)", "Shift-1 candle H4 tertutup sempurna"],
        ["62", "Trend_H4_Strong (Multi-Timeframe)", "EMA_(50, H4) > EMA_(200, H4)", "Golden cross tren mayor harian 4 jam"],
        # 63-65
        ["63", "H4_Dist_EMA50 (Multi-Timeframe)", "(Close_(H4, t-1) - EMA_50) / Close", "Deviasi harga 4 jam terhadap EMA 50"],
        ["64", "Is_NFP_Week (Proksi Makro)", "Day <= 7 and Weekday <= 4", "Pekan rilis data ketenagakerjaan AS"],
        ["65", "Is_CPI_Day (Proksi Makro)", "10 <= Day <= 15", "Hari rilis inflasi konsumen AS (CPI)"]
    ]

    t31 = doc.add_table(rows=len(t31_data), cols=4)
    t31.alignment = WD_TABLE_ALIGNMENT.CENTER
    t31.autofit = False
    apply_table_grid_borders(t31)

    # Lebar kolom: 0.35 + 1.65 + 2.10 + 1.40 = 5.50 inci (Sangat pas dengan margin teks)
    col_w31 = [Inches(0.35), Inches(1.65), Inches(2.10), Inches(1.40)]
    for r_idx, row in enumerate(t31.rows):
        is_hdr = (r_idx == 0)
        for c_idx, cell in enumerate(row.cells):
            cell.width = col_w31[c_idx]
            cell.text = t31_data[r_idx][c_idx]
            set_cell_margins(cell, top=30, bottom=30, left=40, right=40)
            p_c = cell.paragraphs[0]
            p_c.alignment = WD_ALIGN_PARAGRAPH.CENTER if (is_hdr or c_idx == 0) else WD_ALIGN_PARAGRAPH.LEFT
            p_c.paragraph_format.line_spacing = 1.0
            p_c.paragraph_format.space_before = Pt(1)
            p_c.paragraph_format.space_after = Pt(1)
            for r in p_c.runs:
                r.font.name = 'Times New Roman'
                r.font.size = Pt(8.5)
                if is_hdr:
                    r.bold = True
                    r.font.size = Pt(9)
            if is_hdr:
                set_cell_shading(cell, "F2F4F4")

    # Persamaan Geometri Candlestick M15
    add_h2("3.4.1 Formulasi Matematis Fitur Geometri Candlestick M15")
    add_p("Fitur geometri candlestick mengkuantifikasi kepadatan tubuh dan proporsi sumbu penolakan harga:")
    add_equation_box(
        [
            ("Body_Ratio", True, False), ("t", True, True),
            (" = |Close", False), ("t", True, True), (" - Open", False), ("t", True, True),
            ("| / ( High", False), ("t", True, True), (" - Low", False), ("t", True, True), (" + eps )", False)
        ],
        "3.2",
        [
            "Body_Ratio_t : rasio kepadatan tubuh lilin pada bar t (rentang 0.0 s.d. 1.0)",
            "Close_t, Open_t : harga penutupan dan pembukaan lilin bar t",
            "High_t, Low_t : harga tertinggi dan terendah lilin bar t",
            "eps : konstanta kestabilan numerik (1e-6) untuk menghindari pembagian nol"
        ]
    )

    add_equation_box(
        [
            ("Lower_Wick_Ratio", True, False), ("t", True, True),
            (" = [ min(Open", False), ("t", True, True), (", Close", False), ("t", True, True),
            (") - Low", False), ("t", True, True), ("] / ( High", False), ("t", True, True),
            (" - Low", False), ("t", True, True), (" + eps )", False)
        ],
        "3.3",
        [
            "Lower_Wick_Ratio_t : rasio panjang sumbu bawah lilin (dorongan beli / demand rejection)"
        ]
    )

    add_equation_box(
        [
            ("Upper_Wick_Ratio", True, False), ("t", True, True),
            (" = [ High", False), ("t", True, True), (" - max(Open", False), ("t", True, True),
            (", Close", False), ("t", True, True), (") ] / ( High", False), ("t", True, True),
            (" - Low", False), ("t", True, True), (" + eps )", False)
        ],
        "3.4",
        [
            "Upper_Wick_Ratio_t : rasio panjang sumbu atas lilin (tekanan jual / supply rejection)"
        ]
    )

    # Persamaan Mikrostruktur SMC Kausal
    add_h2("3.4.2 Formulasi Matematis Mikrostruktur Smart Money Concepts (SMC) Kausal")
    add_p("Fair Value Gap (FVG) dihitung membandingkan celah harga antara bar t dan bar t-2:")
    add_equation_box(
        [
            ("FVG_Bull", True, False), ("t", True, True),
            (" = 1  jika  Low", False), ("t", True, True), (" > High", False), ("t-2", True, True),
            (" ;   0  lainnya", False)
        ],
        "3.5",
        [
            "FVG_Bull_t : indikator biner celah ketidakseimbangan likuiditas pembelian (Bullish Imbalance)"
        ]
    )

    add_p("Order Block kausal menerapkan protokol delayed confirmation dua lilin (t-2) sebelum ekspansi:")
    add_equation_box(
        [
            ("OB_Bull", True, False), ("t", True, True),
            (" = 1  jika  (Close", False), ("t-2", True, True), (" < Open", False), ("t-2", True, True),
            (")  dan  (Close", False), ("t", True, True), (" > Open", False), ("t", True, True),
            (")  dan  (|Close", False), ("t", True, True), (" - Open", False), ("t", True, True),
            ("| >= 1.5 * Mean_Body", False), ("20", True, True), (") ;   0  lainnya", False)
        ],
        "3.6",
        [
            "OB_Bull_t : indikator biner zona penumpukan order beli institusional",
            "Mean_Body_20 : rata-rata ukuran tubuh lilin selama 20 periode terakhir"
        ]
    )

    # 3.5 FORMULASI TARGET PREDIKSI
    add_h1("3.5 Formulasi Target Prediksi (Labeling Formulation)")
    add_p(
        "Target prediksi didefinisikan secara baku sebagai klasifikasi biner arah penutupan harga pada horizon waktu terstandardisasi 75 menit "
        "(lima candle bar M15 / T+5):"
    )
    add_equation_box(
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

    # 3.6 PEMODELAN DAN PELATIHAN
    add_h1("3.6 Pemodelan dan Pelatihan Machine Learning (Modeling & Tuning)")
    add_h2("3.6.1 Arsitektur Model Utama LightGBM dan Regularisasi Defensif")
    add_p(
        "Pelatihan LightGBM menerapkan konfigurasi defensif anti-overfitting guna mengendalikan kompleksitas pohon pada data sarat derau:"
    )
    add_bullet("1. n_estimators = 800:", "Jumlah pohon boosting maksimal untuk konvergensi loss.")
    add_bullet("2. learning_rate = 0.015:", "Laju pembelajaran konservatif.")
    add_bullet("3. max_depth = 5 & num_leaves = 24:", "Pembatasan kedalaman dan jumlah daun secara ketat.")
    add_bullet("4. min_child_samples = 50:", "Batas minimum sampel per daun untuk meredam derau lokal.")
    add_bullet("5. subsample = 0.8 & colsample_bytree = 0.8:", "Bagging baris dan kolom 80% per iterasi.")
    add_bullet("6. reg_alpha = 0.1 & reg_lambda = 1.0:", "Penalti regularisasi L1 dan L2.")
    add_bullet("7. class_weight = 'balanced':", "Penyeimbangan bobot kelas otomatis.")

    add_h2("3.6.2 Model Pembanding (Benchmark Models)")
    add_p(
        "Model pembanding dilatih pada dataset yang identik dengan protokol evaluasi yang setara:"
    )
    add_bullet("1. XGBoost Classifier:", "Dikonfigurasi dengan n_estimators=600, max_depth=5, learning_rate=0.02, subsample=0.8, colsample_bytree=0.8, reg_alpha=0.1, reg_lambda=1.0.")
    add_bullet("2. Random Forest Classifier:", "Dikonfigurasi dengan n_estimators=500, max_depth=8, min_samples_split=50, min_samples_leaf=25, max_features='sqrt', bootstrap=True.")

    add_h2("3.6.3 Protokol Pembekuan Model (v5.2 Model Protocol Freeze)")
    add_p(
        "Model terbaik diekspor ke dalam berkas joblib 'model_lightgbm_xauusd_m15_v52.pkl' dan dibekukan secara resmi: "
        "tidak ada penambahan fitur baru, tidak ada retraining adaptif dinamis, dan tidak ada perubahan bobot selama forward testing. "
        "Hal ini menjamin integritas pembuktian ilmiah yang konsisten dan dapat direplikasi."
    )

    # 3.7 ARSITEKTUR TIGA LAYER SISTEM
    add_h1("3.7 Perancangan Arsitektur Tiga Layer Sistem")
    add_p(
        "Guna memisahkan kecerdasan buatan dari manajemen risiko eksekusi finansial, sistem dirancang ke dalam arsitektur Tiga Layer Sistem:"
    )
    add_bullet(
        "1. Layer A (Machine Learning Core):",
        "Mengekstrak 65 fitur kanonikal dan menghasilkan estimasi probabilitas P(Up) dan P(Down) pada horizon 75 menit."
    )
    add_bullet(
        "2. Layer B (Selective Confidence & Safety Gate):",
        "Menyaring sinyal berkualitas tinggi: ambang keyakinan selektif P >= 60% (Normal) dan P >= 65% (Sniper), filter spread broker <= 3.5 pip, "
        "serta pembekuan eksekusi 30 menit sebelum dan sesudah berita makro berdampak tinggi (News Guard)."
    )
    add_equation_box(
        [
            ("Signal", True, False), ("t", True, True),
            (" = BUY jika P(Up) >= 0.60 ;  SELL jika P(Down) >= 0.60 ;  STANDBY lainnya", False)
        ],
        "3.8",
        [
            "Signal_t : instruksi sinyal Layer B yang diteruskan ke Layer C",
            "P(Up) : probabilitas prediksi kelas 1 (arah naik)",
            "P(Down) : probabilitas prediksi kelas 0 (arah turun)",
            "Ambang 0.60 : batas seleksi normal (0.65 untuk penembak sniper)"
        ]
    )
    add_bullet(
        "3. Layer C (Capital Preservation & Dynamic Execution):",
        "Mengeksekusi order mikro (0.01 lot) via MetaTrader 5 API dengan perlindungan Stop Loss tetap 65 pip (-$6.50 USD), Take Profit adaptif 85-110 pip "
        "(+$8.50 s/d +$11.00 USD), penguncian impas otomatis (Auto Break-Even +$0.20 saat running +$2.50), dan Multi-Tier Trailing Lock."
    )

    # 3.8 LINGKUNGAN PENGEMBANGAN
    add_h1("3.8 Lingkungan Pengembangan Perangkat Lunak dan Komputasi")
    add_bullet("1. Perangkat Keras:", "Prosesor AMD Ryzen 7 / Intel Core i7 64-bit, RAM 16 GB, SSD NVMe 512 GB.")
    add_bullet("2. Sistem Operasi:", "Microsoft Windows 11 Pro 64-bit.")
    add_bullet("3. Perangkat Lunak & Pustaka:", "Python 3.11/3.13, lightgbm, xgboost, scikit-learn, MetaTrader5 API, pandas, numpy, joblib.")
    add_bullet("4. Terminal Perdagangan:", "MetaTrader 5 Exness Terminal terhubung ke server live broker.")

    # 3.9 METODE PENGUJIAN
    add_h1("3.9 Metode Pengujian dan Metrik Evaluasi")
    add_h2("3.9.1 Pengujian Statistik Out-of-Sample")
    add_p(
        "Kinerja diskriminatif model diuji pada data uji out-of-sample (~10.000 candle bar M15) menggunakan ROC-AUC, Log Loss, Brier Score, "
        "Precision, Recall, dan F1-Score pada ambang batas 50%, 60%, dan 65%."
    )

    add_h2("3.9.2 Pengujian Pasar Riil Berjalan (Live Forward Testing)")
    add_p(
        "Pengujian operasional live forward testing dieksekusi secara otomatis melalui MetaTrader 5 API pada akun terstandardisasi modal $500.00 USD. "
        "Seluruh aktivitas transaksi direkam ke dalam berkas log 'evaluasi_skenario_trade.csv'. Hingga saat ini, sistem telah mencatat 41 transaksi riil berjalan "
        "dengan tingkat ketahanan modal yang stabil (75.6% win/BEP non-loss rate dan total keuntungan bersih +$32.84 USD). "
        "Setiap posisi tertutup dianalisis secara diagnostik menggunakan Post-Trade Evaluator Engine guna membedah penyebab pencapaian Take Profit "
        "maupun pemicu terjadinya Stop Loss."
    )

    # SIMPAN DOKUMEN WORD (.docx)
    output_docx = r"d:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF_BAB_2_DAN_3_SKRIPSI.docx"
    doc.save(output_docx)
    print(f"[SUCCESS] Berkas Gabungan Bab 2 dan 3 Word (.docx) berhasil disimpan: {output_docx}")

    # SIMPAN DOKUMEN MARKDOWN (.md)
    output_md = r"d:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF_BAB_2_DAN_3_SKRIPSI.md"
    md_lines = []
    for p in doc.paragraphs:
        t = p.text.strip()
        if not t:
            continue
        if t.startswith("BAB II") or t.startswith("BAB III"):
            md_lines.append("# " + t.replace("\n", " - "))
        elif t.startswith("2.1") or t.startswith("2.2") or t.startswith("3.1") or t.startswith("3.2") or t.startswith("3.3") or t.startswith("3.4") or t.startswith("3.5") or t.startswith("3.6") or t.startswith("3.7") or t.startswith("3.8") or t.startswith("3.9"):
            parts = t.split()[0].split('.')
            if len(parts) == 2:
                md_lines.append("\n## " + t)
            elif len(parts) == 3:
                md_lines.append("\n### " + t)
            elif len(parts) == 4:
                md_lines.append("\n#### " + t)
        elif p.paragraph_format.left_indent is not None and p.paragraph_format.first_line_indent is not None:
            md_lines.append("- " + t)
        else:
            md_lines.append(t + "\n")

    with open(output_md, 'w', encoding='utf-8') as f:
        f.write("\n\n".join(md_lines))
    print(f"[SUCCESS] Berkas Gabungan Bab 2 dan 3 Markdown (.md) berhasil dibuat: {output_md}")

if __name__ == '__main__':
    generate_combined_bab2_bab3()
