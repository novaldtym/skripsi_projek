# -*- coding: utf-8 -*-
"""
Script Pembangun Master Final Naskah Skripsi Lengkap (BAB I - BAB V)
Sesuai Template Resmi UPN "Veteran" Yogyakarta 2026.
Output: d:/SKRIPSI INFORMATIKA/DRAF NASKAH SKRIPSI LENGKAP 1.docx
"""

import os
import zipfile
import shutil
import re
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import nsdecls, qn
import latex2mathml.converter
import lxml.etree as etree

from build_full_skripsi_content import add_bab4_content, add_bab5_content, add_daftar_pustaka_content

# File Paths
DOTX_PATH = r"d:/SKRIPSI INFORMATIKA/TEMPLATE RESMI LAPORAN TUGAS AKHIR (REV JULI 2026).dotx"
SOURCE_DOCX = r"d:/SKRIPSI INFORMATIKA/01_DOKUMEN_SKRIPSI/Naskah_Draf_Utama/DRAF_LENGKAP_BAB_1_2_3_SKRIPSI_65_FITUR_FIX.docx"
FLOWCHART_IMG = r"d:/SKRIPSI INFORMATIKA/01_DOKUMEN_SKRIPSI/Naskah_Draf_Utama/gambar_3_1_flowchart_penelitian.png"
OUTPUT_DOCX = r"d:/SKRIPSI INFORMATIKA/DRAF NASKAH SKRIPSI LENGKAP 1.docx"

JUDUL_UPPER = "PENERAPAN ALGORITMA LIGHTGBM UNTUK PREDIKSI PROBABILITAS ARAH HARGA XAUUSD BERBASIS MULTI-TIMEFRAME, INDEKS DOLAR AS (DXY), DAN MAKROEKONOMI"
JUDUL_TITLE = "Penerapan Algoritma LightGBM untuk Prediksi Probabilitas Arah Harga XAUUSD Berbasis Multi-Timeframe, Indeks Dolar AS (DXY), dan Makroekonomi"
NAMA_MHS = "NOUVAL DITYA MAHESWARA"
NAMA_TITLE = "Nouval Ditya Maheswara"
NIM_MHS = "123230165"
TAHUN = "2026"

W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

def convert_dotx_to_docx():
    print("1. Mengonversi template DOTX ke format DOCX...")
    temp_docx = OUTPUT_DOCX + ".tmp.docx"
    with zipfile.ZipFile(DOTX_PATH, 'r') as zin:
        with zipfile.ZipFile(temp_docx, 'w') as zout:
            for item in zin.infolist():
                data = zin.read(item.filename)
                if item.filename == '[Content_Types].xml':
                    data = data.replace(
                        b'application/vnd.openxmlformats-officedocument.wordprocessingml.template.main+xml',
                        b'application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml'
                    )
                zout.writestr(item, data)
    shutil.move(temp_docx, OUTPUT_DOCX)
    print("   Selesai: DOCX base siap.")

def update_frontmatter(doc):
    print("2. Mengisi metadata resmi pada Front Matter template...")
    # Cover & Judul
    doc.paragraphs[0].text = JUDUL_UPPER
    doc.paragraphs[0].runs[0].font.name = 'Times New Roman'
    doc.paragraphs[0].runs[0].font.size = Pt(14)
    doc.paragraphs[0].runs[0].bold = True
    doc.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER

    if len(doc.paragraphs) > 13:
        doc.paragraphs[13].text = NAMA_MHS
        if doc.paragraphs[13].runs:
            doc.paragraphs[13].runs[0].font.name = 'Times New Roman'
            doc.paragraphs[13].runs[0].font.size = Pt(12)
            doc.paragraphs[13].runs[0].bold = True
        doc.paragraphs[13].alignment = WD_ALIGN_PARAGRAPH.CENTER

    if len(doc.paragraphs) > 14:
        doc.paragraphs[14].text = NIM_MHS
        if doc.paragraphs[14].runs:
            doc.paragraphs[14].runs[0].font.name = 'Times New Roman'
            doc.paragraphs[14].runs[0].font.size = Pt(12)
            doc.paragraphs[14].runs[0].bold = True
        doc.paragraphs[14].alignment = WD_ALIGN_PARAGRAPH.CENTER

    if len(doc.paragraphs) > 22:
        doc.paragraphs[22].text = doc.paragraphs[22].text.replace("202X", TAHUN)

    if len(doc.paragraphs) > 23:
        doc.paragraphs[23].text = JUDUL_UPPER
        if doc.paragraphs[23].runs:
            doc.paragraphs[23].runs[0].font.name = 'Times New Roman'
            doc.paragraphs[23].runs[0].font.size = Pt(14)
            doc.paragraphs[23].runs[0].bold = True
        doc.paragraphs[23].alignment = WD_ALIGN_PARAGRAPH.CENTER

    if len(doc.paragraphs) > 36:
        doc.paragraphs[36].text = NAMA_MHS
        if doc.paragraphs[36].runs:
            doc.paragraphs[36].runs[0].font.name = 'Times New Roman'
            doc.paragraphs[36].runs[0].font.size = Pt(12)
            doc.paragraphs[36].runs[0].bold = True
        doc.paragraphs[36].alignment = WD_ALIGN_PARAGRAPH.CENTER

    if len(doc.paragraphs) > 37:
        doc.paragraphs[37].text = NIM_MHS
        if doc.paragraphs[37].runs:
            doc.paragraphs[37].runs[0].font.name = 'Times New Roman'
            doc.paragraphs[37].runs[0].font.size = Pt(12)
            doc.paragraphs[37].runs[0].bold = True
        doc.paragraphs[37].alignment = WD_ALIGN_PARAGRAPH.CENTER

    if len(doc.paragraphs) > 45:
        doc.paragraphs[45].text = doc.paragraphs[45].text.replace("202X", TAHUN)

    # Pengesahan
    if len(doc.paragraphs) > 51:
        doc.paragraphs[51].text = JUDUL_UPPER
        if doc.paragraphs[51].runs:
            doc.paragraphs[51].runs[0].font.name = 'Times New Roman'
            doc.paragraphs[51].runs[0].font.size = Pt(12)
            doc.paragraphs[51].runs[0].bold = True
        doc.paragraphs[51].alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Surat Pernyataan
    for idx in range(88, min(145, len(doc.paragraphs))):
        p = doc.paragraphs[idx]
        t = p.text
        if "Nama\t:" in t or t.strip() == "Nama	:":
            p.text = f"Nama\t: {NAMA_TITLE}"
        elif "NIM\t:" in t or t.strip() == "NIM	:":
            p.text = f"NIM\t: {NIM_MHS}"
        elif "Judul Capitalize Each Word Bold" in t:
            p.text = JUDUL_TITLE
            if p.runs:
                p.runs[0].bold = True
        elif "Pada Tanggal\t:" in t:
            p.text = "Pada Tanggal\t:   November 2026"
        elif "………………………………………………" in t or "………………………….." in t or "…………………………………" in t:
            p.text = NAMA_TITLE
            if p.runs:
                p.runs[0].bold = True
        elif "NIM." in t:
            p.text = f"NIM. {NIM_MHS}"

    # Abstrak Bahasa Indonesia (3 paragraf lengkap + Kata Kunci)
    for idx in range(145, min(170, len(doc.paragraphs))):
        p = doc.paragraphs[idx]
        if "Abstrak memuat tiga bagian utama" in p.text:
            p.text = (
                "Pasar keuangan derivatif spot emas dunia (XAUUSD) memiliki dinamika mikrostruktur harga yang sangat volatil, "
                "non-stasioner, dan didominasi oleh derau acak (random walk noise) pada skala intraday frekuensi menengah (M15). "
                "Pada literatur terdahulu, sebagian besar pendekatan machine learning mengandalkan pemodelan regresi harga nominal "
                "secara univariat yang rentan terhadap spurious correlation dan overfitting, serta sering mengalami kebocoran data "
                "temporal (lookahead bias) akibat rekayasa fitur dari candle yang belum ditutup (open bar) dan penyelarasan data "
                "intermarket yang tidak sinkron. Selain itu, model prediktif konvensional cenderung memaksakan prediksi pada seluruh "
                "kondisi pasar tanpa mempertimbangkan tingkat ketidakpastian (epistemic uncertainty), sehingga menghasilkan sinyal palsu "
                "pada kondisi pasar berkonsolidasi."
            )
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        elif "Abstrak ditulis dengan menggunakan bahasa Indonesia" in p.text:
            p.text = (
                "Penelitian ini menerapkan arsitektur pembelajaran mesin berbasis algoritma Light Gradient Boosting Machine (LightGBM) "
                "untuk memprediksi probabilitas arah pergerakan harga 3-kelas (Noise, Buy, dan Sell) pada pasangan XAUUSD timeframe M15. "
                "Sistem mengekstraksi 97 fitur prediktor multidomain stasioner (NewDXY-97F) yang meliputi struktur internal M15, filter tren multi-timeframe "
                "(H1 dan H4), transmisi intermarket Indeks Dolar AS (DXY) kausal terbarukan mencakup tren DXY H1/H4 serta korelasi bergulir XAU-DXY, "
                "proxy makroekonomi kausal beserta rezim volatilitas, dan geometri zona Smart Money Concepts (SMC) dengan Zone-SL adaptif ATR (Scale-Invariant Opsi 1, "
                "rasio Risk-to-Reward 1:2,0). Seluruh fitur ditegakkan secara strictly causal (closed candle) tanpa kebocoran data masa depan, disertai "
                "purging buffer 96 bar pada pemisahan kronologis dataset 56.087 bar M15 (periode Juli 2024 hingga November 2026) dengan 5.000 bar uji "
                "out-of-sample (OOS). Pada sisi keputusan selektif, arsitektur tunggal terintegrasi REF-27 (SKRIPSI-V27) memadukan margin probabilitas arah "
                "|P(Buy) - P(Sell)| >= 0,08 dengan penyaring konsolidasi rendah GK_Vol_Ratio >= 0,85."
            )
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        elif "Pada akhir abstrak, dicantumkan kata kunci" in p.text:
            p.text = (
                "Berdasarkan hasil evaluasi empiris kausal murni pada 5.000 bar uji OOS (snapshot terbarukan 56.087 bar), model usulan LightGBM Tuned (REF-27) "
                "mencatat Directional AUC (Buy vs Sell) sebesar 0,5628 (OvR-AUC 0,5387, Macro F1 35,29%, Log-Loss 1,0946), mengungguli Dummy (AUC 0,5000), "
                "Random Forest (0,5552), dan XGBoost (0,5567). Penerapan selective prediction (margin >= 0,08, GK_Vol_Ratio >= 0,85, Zone-SL adaptif R:R 1:2,0) "
                "membukukan kinerja OOS bersih +$449,83 (161 transaksi, Win Rate 39,13%, Profit Factor 1,40, Max Drawdown $139,10; serta +$588,78 PF 1,58 pada "
                "benchmark penuh 56.082 bar). Uji ketahanan berlapis meloloskan Walk-Forward Analysis 4/4 lipatan positif (Sum +$1.684,5), Monte Carlo 10.000 simulasi "
                "P(Profit > 0) = 99,19% (VaR95 $227,16, RoR $250 = 2,92%), 3/3 rezim positif (Bull, Bear, Chop), serta mengungguli 10 dari 10 uji kontrol acak "
                "(10-Dummy Zero-Overlap). Analisis Normalized Feature Gain dan Leave-One-Domain-Out Ablation mengonfirmasi bahwa tren H4, tren DXY H4 ter-upgrade "
                "(peringkat ke-2 global), rezim volatilitas makro, dan struktur zona SMC memberikan kontribusi signifikan terhadap ketahanan prediksi."
            )
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        elif "Kata Kunci:" in p.text:
            p.text = "Kata Kunci: LightGBM, XAUUSD, Probabilitas Prediksi, Selective Classification, Multi-Timeframe."
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            if p.runs:
                p.runs[0].bold = True

    # Abstract Bahasa Inggris (3 paragraf lengkap italic + Keywords)
    for idx in range(170, min(200, len(doc.paragraphs))):
        p = doc.paragraphs[idx]
        if "The abstract consists of three main parts" in p.text:
            p_en1 = p.insert_paragraph_before(
                "The global gold spot financial market (XAUUSD) exhibits highly volatile, non-stationary market dynamics dominated by random walk "
                "noise at the intraday medium-frequency scale (M15). Existing literature predominantly relies on univariate nominal price regression, "
                "which is inherently prone to spurious correlations and overfitting, while frequently suffering from temporal data leakage (lookahead bias) "
                "caused by feature extraction from unclosed candles and unsynchronized intermarket data alignment. Furthermore, conventional predictive models "
                "indiscriminately force predictions across all market regimes without accounting for epistemic uncertainty, yielding deceptive signals during "
                "choppy market consolidation phases."
            )
            p_en1.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            if p_en1.runs:
                p_en1.runs[0].italic = True
                p_en1.runs[0].font.name = 'Times New Roman'
                p_en1.runs[0].font.size = Pt(12)

            p_en2 = p.insert_paragraph_before(
                "This study implements a machine learning architecture based on the Light Gradient Boosting Machine (LightGBM) algorithm to "
                "predict the 3-class directional movement probabilities (Noise, Buy, and Sell) of XAUUSD on the M15 timeframe. The system "
                "extracts 97 stationary multidomain predictor features (NewDXY-97F) encompassing M15 internal market structure, multi-timeframe trend filters "
                "(H1 and H4), upgraded causal US Dollar Index (DXY) intermarket features including H1/H4 DXY trends and rolling XAU-DXY correlation, "
                "causal macroeconomic and volatility regime proxies, and Smart Money Concepts (SMC) zone geometry under Scale-Invariant ATR Zone-SL (R:R 1:2.0). "
                "All features are strictly computed causally from closed bars without future lookahead leakage, enforced with a 96-bar purging buffer across a "
                "chronological dataset of 56,087 M15 bars (July 2024 to November 2026) and a held-out 5,000-bar out-of-sample (OOS) test window. To filter "
                "random walk noise, the single-stage REF-27 architecture combines directional probability margin |P(Buy) - P(Sell)| >= 0.08 with a "
                "low-volatility chop gate (GK_Vol_Ratio >= 0.85)."
            )
            p_en2.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            if p_en2.runs:
                p_en2.runs[0].italic = True
                p_en2.runs[0].font.name = 'Times New Roman'
                p_en2.runs[0].font.size = Pt(12)

            p.text = (
                "Empirical evaluation under pure zero-leakage conditions across 5,000 OOS bars (56,087-bar dataset) confirms that the proposed Tuned LightGBM (REF-27) "
                "achieves a Directional ROC-AUC (Buy vs Sell) of 0.5628 (OvR-AUC 0.5387, Macro F1-Score 35.29%, Log-Loss 1.0946), outperforming Dummy (AUC 0.5000), "
                "Random Forest (0.5552), and XGBoost (0.5567). Under selective execution (margin >= 0.08, GK_Vol_Ratio >= 0.85, Scale-Invariant Zone-SL R:R 1:2.0), "
                "REF-27 achieves +$449.83 net OOS profit across 161 trades (Win Rate 39.13%, Profit Factor 1.40, Max Drawdown $139.10; and +$588.78, PF 1.58 on the "
                "full-sweep 56,082-bar benchmark). Multi-layer robustness checks pass 4/4 positive Walk-Forward Analysis folds (Sum +$1,684.5), 10,000 Monte Carlo "
                "simulations with P(Profit > 0) = 99.19% (VaR95 $227.16, RoR $250 = 2.92%), positive PnL across all three market regimes (Bull, Bear, Chop), and "
                "outperform 10 out of 10 shifted random-target dummy stress tests. Normalized Feature Gain and Leave-One-Domain-Out ablation confirm that H4 trend, "
                "upgraded H4 DXY trend (global rank #2), macro volatility regimes, and SMC zone geometry jointly drive prediction resilience."
            )
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            if p.runs:
                p.runs[0].italic = True
                p.runs[0].font.name = 'Times New Roman'
                p.runs[0].font.size = Pt(12)

        elif "Keywords:" in p.text:
            p.text = "Keywords: LightGBM, XAUUSD, Prediction Probability, Selective Classification, Multi-Timeframe."
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            if p.runs:
                p.runs[0].bold = True
                p.runs[0].italic = True

    print("   Selesai: Front Matter resmi terisi penuh.")

def clean_equation_element(elem):
    """Membersihkan paragraf rumus: rata tengah, nomor persamaan rata kanan tanpa titik-titik sama sekali."""
    full_text = ''.join(elem.itertext())
    has_eq_num = bool(re.search(r'\([1-5]\.\d+\)', full_text))
    pPr = elem.pPr
    tabs = list(pPr.iter(f"{W_NS}tabs")) if pPr is not None else []
    
    if has_eq_num or tabs:
        # 1. Ganti w:tabs dengan tab 3.05" (center) dan 6.10" (right) TANPA LEADER DOTS
        if pPr is not None:
            for old_t in tabs:
                pPr.remove(old_t)
            new_tabs = parse_xml('<w:tabs xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:tab w:val="center" w:pos="4392"/><w:tab w:val="right" w:pos="8784"/></w:tabs>')
            pPr.append(new_tabs)
        
        # 2. Sisipkan run tab di awal sebelum rumus
        non_pPr_children = [c for c in elem if c.tag != f"{W_NS}pPr"]
        if non_pPr_children:
            first_c = non_pPr_children[0]
            first_has_tab = bool(list(first_c.iter(f"{W_NS}tab"))) or ('\t' in ''.join(first_c.itertext()))
            if not first_has_tab:
                tab_run = parse_xml('<w:r xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:tab/></w:r>')
                first_c.addprevious(tab_run)
                
        # 3. Bersihkan titik-titik (....) dan pastikan run nomor rumus diawali \t
        for r in elem.iter(f"{W_NS}r"):
            for t in r.iter(f"{W_NS}t"):
                if t.text:
                    t.text = re.sub(r'\.{2,}', '', t.text)
                    if re.search(r'\([1-5]\.\d+\)', t.text):
                        t.text = t.text.strip()
                        has_tab_in_r = bool(list(r.iter(f"{W_NS}tab")))
                        if not has_tab_in_r and not t.text.startswith('\t'):
                            t.text = '\t' + t.text

def main():
    convert_dotx_to_docx()
    doc = docx.Document(OUTPUT_DOCX)
    update_frontmatter(doc)

    print("3. Membersihkan isi body bawaan template...")
    bab1_idx = 227
    while len(doc._body._element) > bab1_idx + 1:
        doc._body._element.remove(doc._body._element[bab1_idx])

    print("4. Membaca naskah Bab I - III yang telah diaudit dan menyalin ke template...")
    src = docx.Document(SOURCE_DOCX)

    # Identifikasi posisi paragraf penting di dokumen sumber
    idx_1_7_insert = 50 # Sebelum 'Naskah skripsi ini disusun dalam lima bab...'
    idx_flowchart_insert = None
    for i, p in enumerate(src.paragraphs):
        if p.text.strip().startswith("3.2 Pengumpulan Data (Data Collection)"):
            idx_flowchart_insert = i
            break

    print(f"   Posisi sisip 1.7 Sistematika Penulisan: sebelum paragraf {idx_1_7_insert}")
    print(f"   Posisi sisip Gambar 3.1 Flowchart: sebelum paragraf {idx_flowchart_insert}")

    # Salin setiap elemen body dari src ke doc
    p_counter = 0
    for elem in src._body._element:
        tag = elem.tag.split('}')[-1]
        
        # Jika elemen adalah paragraf
        if tag == 'p':
            # Bersihkan concatenasi liar '.1.7 Sistematika Penulisan' di ujung P49 jika ada
            if p_counter == 49:
                for t in elem.iter(f"{W_NS}t"):
                    if t.text and '1.7 Sistematika Penulisan' in t.text:
                        t.text = t.text.replace('1.7 Sistematika Penulisan', '').strip()

            # Sisipkan Subbab 1.7 Sistematika Penulisan tepat sebelum P50
            if p_counter == idx_1_7_insert:
                print("   Menyisipkan Subbab 1.7 Sistematika Penulisan (Heading 2)...")
                p_h17 = parse_xml(
                    '<w:p xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                    '  <w:pPr><w:pStyle w:val="Heading2"/><w:spacing w:before="240" w:after="80" w:line="276" w:lineRule="auto"/></w:pPr>'
                    '  <w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:b/><w:sz w:val="24"/></w:rPr>'
                    '    <w:t>1.7 Sistematika Penulisan</w:t>'
                    '  </w:r>'
                    '</w:p>'
                )
                doc._body._element.insert(-1, p_h17)

            # Sisipkan Gambar 3.1 Flowchart sebelum 3.2
            if p_counter == idx_flowchart_insert:
                print("   Menyisipkan Gambar 3.1 Flowchart Penelitian...")
                p_img = doc.add_paragraph()
                p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_img.paragraph_format.space_before = Pt(10)
                p_img.paragraph_format.space_after = Pt(4)
                r_img = p_img.add_run()
                r_img.add_picture(FLOWCHART_IMG, width=Inches(6.0))

                p_cap = doc.add_paragraph()
                p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_cap.paragraph_format.space_before = Pt(2)
                p_cap.paragraph_format.space_after = Pt(10)
                r_cap = p_cap.add_run("Gambar 3.1 Diagram Alir Tahapan Metodologi Penelitian CRISP-DM")
                r_cap.font.name = 'Times New Roman'
                r_cap.font.size = Pt(10.5)
                r_cap.bold = True

            # Clone elemen dan bersihkan rumus jika ada
            clone = parse_xml(etree.tostring(elem, encoding='unicode'))
            clean_equation_element(clone)
            doc._body._element.insert(-1, clone)
            p_counter += 1

        elif tag == 'tbl':
            clone = parse_xml(etree.tostring(elem, encoding='unicode'))
            doc._body._element.insert(-1, clone)

    print(f"   Penyalinan Bab I - III selesai. Total paragraf tersalin: {p_counter}.")

    print("5. Menambahkan BAB IV: Hasil Pengujian dan Pembahasan...")
    class DocBuilderWrapper:
        def __init__(self, document):
            self.doc = document
            
        def add_chapter_title(self, line1, line2):
            p = self.doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(14)
            p.paragraph_format.space_after = Pt(14)
            p.paragraph_format.line_spacing = 1.15
            r1 = p.add_run(line1 + "\n")
            r1.bold = True
            r1.font.name = 'Times New Roman'
            r1.font.size = Pt(14)
            if line2:
                r2 = p.add_run(line2)
                r2.bold = True
                r2.font.name = 'Times New Roman'
                r2.font.size = Pt(14)
            return p

        def add_h2(self, text):
            p = self.doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(12)
            p.paragraph_format.space_after = Pt(4)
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
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.first_line_indent = Inches(0.39)
            run = p.add_run(text)
            run.font.name = 'Times New Roman'
            run.font.size = Pt(12)
            return p

        def add_bullet(self, title, text):
            p = self.doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.left_indent = Inches(0.39)
            p.paragraph_format.first_line_indent = Inches(-0.25)
            r_pre = p.add_run(title + " ")
            r_pre.bold = True
            r_pre.font.name = 'Times New Roman'
            r_pre.font.size = Pt(12)
            r_txt = p.add_run(text)
            r_txt.font.name = 'Times New Roman'
            r_txt.font.size = Pt(12)
            return p

        def add_table_custom(self, table_data, col_widths, caption=None):
            if caption:
                p_cap = self.doc.add_paragraph()
                p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_cap.paragraph_format.space_before = Pt(10)
                p_cap.paragraph_format.space_after = Pt(4)
                r_cap = p_cap.add_run(caption)
                r_cap.bold = True
                r_cap.font.name = 'Times New Roman'
                r_cap.font.size = Pt(11)

            t = self.doc.add_table(rows=len(table_data), cols=len(col_widths))
            # Grid borders
            tblPr = t._tbl.tblPr
            borders_xml = parse_xml(
                f'<w:tblBorders {nsdecls("w")}>\n'
                f'  <w:top w:val="single" w:sz="6" w:space="0" w:color="000000"/>\n'
                f'  <w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/>\n'
                f'  <w:left w:val="none"/>\n'
                f'  <w:right w:val="none"/>\n'
                f'  <w:insideH w:val="single" w:sz="4" w:space="0" w:color="D3D3D3"/>\n'
                f'  <w:insideV w:val="none"/>\n'
                f'</w:tblBorders>'
            )
            tblPr.append(borders_xml)

            for row_idx, row in enumerate(t.rows):
                is_header = (row_idx == 0)
                for col_idx, cell in enumerate(row.cells):
                    cell.width = col_widths[col_idx]
                    tcPr = cell._tc.get_or_add_tcPr()
                    tcMar = parse_xml(
                        f'<w:tcMar {nsdecls("w")}>\n'
                        f'  <w:top w:w="35" w:type="dxa"/>\n'
                        f'  <w:bottom w:w="35" w:type="dxa"/>\n'
                        f'  <w:left w:w="50" w:type="dxa"/>\n'
                        f'  <w:right w:w="50" w:type="dxa"/>\n'
                        f'</w:tcMar>'
                    )
                    tcPr.append(tcMar)
                    if is_header:
                        shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="F2F2F2"/>')
                        tcPr.append(shd)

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
            return t

    wrapper = DocBuilderWrapper(doc)
    add_bab4_content(wrapper)

    print("6. Menambahkan BAB V: Penutup (Kesimpulan dan Saran)...")
    add_bab5_content(wrapper)

    print("7. Menambahkan DAFTAR PUSTAKA...")
    add_daftar_pustaka_content(wrapper)

    print("8. Menyimpan dokumen final...")
    doc.save(OUTPUT_DOCX)
    print(f"=== SUKSES! DRAF NASKAH SKRIPSI LENGKAP TERSIMPAN: {OUTPUT_DOCX} ===")

if __name__ == "__main__":
    main()
