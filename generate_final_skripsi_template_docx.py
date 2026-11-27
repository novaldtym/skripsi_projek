# -*- coding: utf-8 -*-
"""
Pembangun Dokumen Naskah Skripsi Lengkap Sesuai Template Resmi UPNVY 2026
File Output: d:/SKRIPSI INFORMATIKA/DRAF NASKAH SKRIPSI LENGKAP 1.docx
Mencakup:
1. Front Matter (Cover, Judul, Pengesahan, Abstrak ID & EN, Kata Pengantar, Daftar Isi/Tabel/Gambar)
2. BAB I PENDAHULUAN (Lengkap dengan 1.7 Sistematika Penulisan)
3. BAB II TINJAUAN PUSTAKA (Lengkap dengan Teori Indikator Teknis, Rumus Center Rata Kanan No Dots)
4. BAB III METODOLOGI PENELITIAN (Lengkap dengan Gambar 3.1 Flowchart, Tabel 65 Fitur, Rumus Center No Dots)
5. BAB IV HASIL PENGUJIAN DAN PEMBAHASAN (Tabel Komparasi Baseline vs Tuned, Selective Prediction, Ablation)
6. BAB V PENUTUP (Kesimpulan & Saran)
7. DAFTAR PUSTAKA
"""

import os
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
import latex2mathml.converter
import lxml.etree as etree

# Path XSLT Microsoft Office
XSLT_PATH = r"C:/Program Files/Microsoft Office/root/Office16/MML2OMML.XSL"
xslt_doc = etree.parse(XSLT_PATH)
transform_omml = etree.XSLT(xslt_doc)

def latex_to_omml(latex_code):
    mathml = latex2mathml.converter.convert(latex_code)
    tree = etree.fromstring(mathml.encode('utf-8'))
    omml = transform_omml(tree)
    return etree.tostring(omml, encoding='unicode')

def apply_table_borders(table):
    tblPr = table._tbl.tblPr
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

def set_cell_shading(cell, color_hex):
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shd)

def set_cell_margins(cell, top=35, bottom=35, left=50, right=50):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>\n'
        f'  <w:top w:w="{top}" w:type="dxa"/>\n'
        f'  <w:bottom w:w="{bottom}" w:type="dxa"/>\n'
        f'  <w:left w:w="{left}" w:type="dxa"/>\n'
        f'  <w:right w:w="{right}" w:type="dxa"/>\n'
        f'</w:tcMar>'
    )
    tcPr.append(tcMar)

print("Base setup loaded.")

