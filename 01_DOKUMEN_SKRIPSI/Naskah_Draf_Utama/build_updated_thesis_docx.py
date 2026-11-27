# -*- coding: utf-8 -*-
"""
Script Pemutakhiran Naskah Draf Skripsi (BAB I, BAB II, dan BAB III)
Sesuai Revisi Auditor Skripsi dan Rekomendasi Format Rumus (Gambar 2 - 6).
File Target: DRAF_LENGKAP_BAB_1_2_3_SKRIPSI_65_FITUR_FIX.docx
"""

import os
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import parse_xml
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

def add_math_paragraph(p, latex_code, eq_number=None):
    """Mengubah paragraf p menjadi paragraf rumus matematika OMML berstandar Word."""
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.left_indent = Inches(0.39)
    if eq_number:
        p.paragraph_format.tab_stops.add_tab_stop(Inches(5.50), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
    
    omml_str = latex_to_omml(latex_code)
    p._p.append(parse_xml(omml_str))
    
    if eq_number:
        r = p.add_run(f"\t({eq_number})")
        r.font.name = 'Times New Roman'
        r.font.size = Pt(11)

def format_text_paragraph(p, text, font_size=12, italic=False, bold=False, indent=0.39, space_after=4):
    p.paragraph_format.left_indent = Inches(indent)
    p.paragraph_format.first_line_indent = Inches(0)
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    r = p.add_run(text)
    r.font.name = 'Times New Roman'
    r.font.size = Pt(font_size)
    r.font.italic = italic
    r.font.bold = bold
    return p

print("Helper functions ready.")

