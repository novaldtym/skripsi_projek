# -*- coding: utf-8 -*-
"""
Script Pembangun Master Naskah Skripsi Lengkap (BAB I - BAB V) Sesuai Template Resmi UPNVY 2026.
Target Output: d:/SKRIPSI INFORMATIKA/DRAF NASKAH SKRIPSI LENGKAP 1.docx
"""

import os
import zipfile
import shutil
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
XSLT_PATH = r"C:/Program Files/Microsoft Office/root/Office16/MML2OMML.XSL"

xslt_doc = etree.parse(XSLT_PATH)
transform_omml = etree.XSLT(xslt_doc)

def latex_to_omml(latex_code):
    mathml = latex2mathml.converter.convert(latex_code)
    tree = etree.fromstring(mathml.encode('utf-8'))
    omml = transform_omml(tree)
    return etree.tostring(omml, encoding='unicode')

def apply_table_grid_borders(table):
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

def set_cell_shading(cell, color_hex):
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shd)

def create_base_docx_from_dotx():
    """Mengubah template dotx resmi menjadi docx valid dengan mempertahankan seluruh style dan front matter."""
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
    print("Base DOCX template berhasil diinisialisasi dari DOTX resmi.")

print("Setup helper functions complete.")

