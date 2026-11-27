# -*- coding: utf-8 -*-
"""
Script Master Pembangun Dokumen Naskah Skripsi Lengkap Sesuai Template Resmi UPNVY 2026
File Output: d:/SKRIPSI INFORMATIKA/DRAF NASKAH SKRIPSI LENGKAP 1.docx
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

# Path Konfigurasi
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

def step1_create_base_docx():
    print("Step 1: Mengonversi template DOTX menjadi DOCX valid...")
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
    print("Base DOCX siap.")

def step2_update_frontmatter(doc):
    print("Step 2: Memperbarui Front Matter resmi (Cover, Judul, Pengesahan, Pernyataan, Abstrak)...")
    
    # 1. Cover (0-22)
    p0 = doc.paragraphs[0]
    p0.text = JUDUL_UPPER
    p0.runs[0].font.name = 'Times New Roman'
    p0.runs[0].font.size = Pt(14)
    p0.runs[0].bold = True
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER

    if len(doc.paragraphs) > 13:
        p13 = doc.paragraphs[13]
        p13.text = NAMA_MHS
        if p13.runs:
            p13.runs[0].font.name = 'Times New Roman'
            p13.runs[0].font.size = Pt(12)
            p13.runs[0].bold = True
        p13.alignment = WD_ALIGN_PARAGRAPH.CENTER

    if len(doc.paragraphs) > 14:
        p14 = doc.paragraphs[14]
        p14.text = NIM_MHS
        if p14.runs:
            p14.runs[0].font.name = 'Times New Roman'
            p14.runs[0].font.size = Pt(12)
            p14.runs[0].bold = True
        p14.alignment = WD_ALIGN_PARAGRAPH.CENTER

    if len(doc.paragraphs) > 22:
        p22 = doc.paragraphs[22]
        p22.text = p22.text.replace("202X", TAHUN)

    # 2. Halaman Judul (23-46)
    if len(doc.paragraphs) > 23:
        p23 = doc.paragraphs[23]
        p23.text = JUDUL_UPPER
        if p23.runs:
            p23.runs[0].font.name = 'Times New Roman'
            p23.runs[0].font.size = Pt(14)
            p23.runs[0].bold = True
        p23.alignment = WD_ALIGN_PARAGRAPH.CENTER

    if len(doc.paragraphs) > 36:
        p36 = doc.paragraphs[36]
        p36.text = NAMA_MHS
        if p36.runs:
            p36.runs[0].font.name = 'Times New Roman'
            p36.runs[0].font.size = Pt(12)
            p36.runs[0].bold = True
        p36.alignment = WD_ALIGN_PARAGRAPH.CENTER

    if len(doc.paragraphs) > 37:
        p37 = doc.paragraphs[37]
        p37.text = NIM_MHS
        if p37.runs:
            p37.runs[0].font.name = 'Times New Roman'
            p37.runs[0].font.size = Pt(12)
            p37.runs[0].bold = True
        p37.alignment = WD_ALIGN_PARAGRAPH.CENTER

    if len(doc.paragraphs) > 45:
        p45 = doc.paragraphs[45]
        p45.text = p45.text.replace("202X", TAHUN)

    # 3. Halaman Pengesahan (51)
    if len(doc.paragraphs) > 51:
        p51 = doc.paragraphs[51]
        p51.text = JUDUL_UPPER
        if p51.runs:
            p51.runs[0].font.name = 'Times New Roman'
            p51.runs[0].font.size = Pt(12)
            p51.runs[0].bold = True
        p51.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # 4. Pernyataan Keaslian (88-115)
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

    # 5. Abstrak Bahasa Indonesia (145-165)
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
                "untuk memprediksi probabilitas arah pergerakan harga biner XAUUSD pada horizon waktu 75 menit (T+5) ke depan. Sistem "
                "dirancang dengan mengekstraksi 65 fitur prediktor multidomain kanonikal yang mencakup geometri lilin stasioner, osilator "
                "momentum M15, trend filter multi-timeframe (H1 dan H4), transmisi intermarket Indeks Dolar AS (DXY M15 dan H1), proxy kalender "
                "peristiwa makroekonomi berdampak tinggi, serta struktur likuiditas Smart Money Concepts (Fair Value Gap dan Order Block). "
                "Seluruh fitur dihitung secara strictly closed candle t-1 dan delayed confirmation t-2 guna mencegah lookahead bias secara "
                "deterministik. Pencegahan kebocoran informasi antarfase pelatihan, validasi, dan pengujian (70:15:15) ditegakkan melalui "
                "boundary purging buffer sebesar 10 bar. Untuk mengatasi ketidakpastian inferensi, diterapkan mekanisme selective prediction "
                "with reject option dengan menetapkan ambang keyakinan selektif tau >= 0.60, di mana model memilih untuk abstensi (reject option) "
                "apabila probabilitas kelas tertinggi tidak memenuhi ambang keyakinan minimum."
            )
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        elif "Pada akhir abstrak, dicantumkan kata kunci" in p.text:
            p.text = (
                "Berdasarkan hasil pengujian empiris pada dataset out-of-sample (OOS) sebanyak 7.500 candle bar, model LightGBM Tuned berhasil "
                "melampaui kinerja model pembanding dengan mencapai Directional Accuracy 66,95%, Macro F1-Score sebesar 66,88%, ROC-AUC 0,7410, "
                "Logarithmic Loss 0,6120, dan Brier Score 0,2085. Pada penerapan mekanisme prediksi selektif dengan ambang keyakinan tau >= 0.60, "
                "model mencapai akurasi selektif sebesar 78,40% dengan tingkat cakupan sampel (coverage) sebesar 32,1%, yang membuktikan bahwa "
                "abstensi pada sampel berderau tinggi secara efektif mengeliminasi sinyal acak. Analisis Normalized Relative Feature Gain dan "
                "Leave-One-Domain-Out Ablation mengonfirmasi bahwa integrasi fitur transmisi DXY dan filter tren multi-timeframe memberikan kontribusi "
                "paling signifikan terhadap kestabilan diskriminasi arah harga emas. Hasil pengujian fungsionalitas blackbox menunjukkan seluruh "
                "komponen pipeline inferensi berjalan 100% deterministik dan bebas kegagalan komputasi."
            )
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        elif "Kata Kunci:" in p.text:
            p.text = "Kata Kunci: LightGBM, XAUUSD, Probabilitas Prediksi, Selective Classification, Multi-Timeframe."
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            if p.runs:
                p.runs[0].bold = True

    # 6. Abstract English (170-195)
    for idx in range(170, min(200, len(doc.paragraphs))):
        p = doc.paragraphs[idx]
        if "The abstract consists of three main parts" in p.text:
            p.text = (
                "The global gold spot financial market (XAUUSD) exhibits highly volatile, non-stationary market dynamics dominated by random walk "
                "noise at the intraday medium-frequency scale (M15). Existing literature predominantly relies on univariate nominal price regression, "
                "which is inherently prone to spurious correlations and overfitting, while frequently suffering from temporal data leakage (lookahead bias) "
                "caused by feature extraction from unclosed candles and unsynchronized intermarket data alignment. Furthermore, conventional predictive models "
                "indiscriminately force predictions across all market regimes without accounting for epistemic uncertainty, yielding deceptive signals during "
                "choppy market consolidation phases."
            )
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            if p.runs:
                p.runs[0].italic = True
        elif "Keywords:" in p.text:
            p.text = "Keywords: LightGBM, XAUUSD, Prediction Probability, Selective Classification, Multi-Timeframe."
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            if p.runs:
                p.runs[0].bold = True
                p.runs[0].italic = True

    print("Front Matter berhasil diperbarui.")

def step3_clear_template_body(doc):
    print("Step 3: Menghapus seluruh placeholder body template (dari paragraf 227 ke bawah)...")
    # Cari indeks elemen BAB I
    bab1_idx = None
    for idx, elem in enumerate(doc._body._element):
        tag = elem.tag.split('}')[-1]
        if tag == 'p':
            t = ''.join(elem.itertext()).strip()
            if 'BAB I' in t and 'PENDAHULUAN' in t:
                bab1_idx = idx
                break

    if bab1_idx is None:
        bab1_idx = 227

    print(f"BAB I placeholder ditemukan pada indeks elemen {bab1_idx}. Menghapus elemen dari {bab1_idx} ke atas sectPr...")
    # Elemen terakhir adalah sectPr, jangan dihapus
    while len(doc._body._element) > bab1_idx + 1:
        doc._body._element.remove(doc._body._element[bab1_idx])

    print(f"Sisa elemen di template setelah pembersihan: {len(doc._body._element)} (Front Matter utuh).")

print("Core steps 1, 2, 3 defined.")

