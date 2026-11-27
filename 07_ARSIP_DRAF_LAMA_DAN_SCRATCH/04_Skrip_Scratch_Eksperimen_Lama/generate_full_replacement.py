# -*- coding: utf-8 -*-
"""
Script to apply full academic audit revisions to DRAF NASKAH SKRIPSI LENGKAP 2.docx
Edits directly in place without creating new word backups.
"""

import docx
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
import json
import re
import os

DOC_PATH = r'd:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF NASKAH SKRIPSI LENGKAP 2.docx'

def set_run_font(run, name='Times New Roman', size_pt=12, bold=False, italic=False):
    run.font.name = name
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic

def format_p(p, p_type='body'):
    p.style = 'Normal'
    pf = p.paragraph_format
    if p_type == 'h1':
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf.space_before = Pt(12)
        pf.space_after = Pt(18)
        pf.first_line_indent = Pt(0)
        pf.left_indent = Pt(0)
        for r in p.runs:
            set_run_font(r, 'Times New Roman', 14, bold=True)
    elif p_type == 'h2':
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pf.space_before = Pt(12)
        pf.space_after = Pt(4)
        pf.first_line_indent = Pt(0)
        pf.left_indent = Pt(0)
        for r in p.runs:
            set_run_font(r, 'Times New Roman', 12, bold=True)
    elif p_type == 'h3':
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pf.space_before = Pt(8)
        pf.space_after = Pt(2)
        pf.first_line_indent = Pt(0)
        pf.left_indent = Pt(0)
        for r in p.runs:
            set_run_font(r, 'Times New Roman', 12, bold=True)
    elif p_type == 'subhead':
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pf.space_before = Pt(6)
        pf.space_after = Pt(2)
        pf.first_line_indent = Pt(0)
        pf.left_indent = Pt(0)
        for r in p.runs:
            set_run_font(r, 'Times New Roman', 12, bold=True)
    elif p_type == 'formula':
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf.space_before = Pt(4)
        pf.space_after = Pt(4)
        pf.first_line_indent = Pt(0)
        pf.left_indent = Pt(0)
        for r in p.runs:
            set_run_font(r, 'Times New Roman', 11, italic=True)
    elif p_type == 'bullet':
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf.first_line_indent = Pt(0)
        pf.left_indent = Pt(20)
        pf.space_before = Pt(0)
        pf.space_after = Pt(2)
        pf.line_spacing = 1.5
        for r in p.runs:
            set_run_font(r, 'Times New Roman', 12)
    elif p_type == 'table_title':
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf.space_before = Pt(10)
        pf.space_after = Pt(4)
        pf.first_line_indent = Pt(0)
        pf.left_indent = Pt(0)
        for r in p.runs:
            set_run_font(r, 'Times New Roman', 11, bold=True)
    else: # body
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf.first_line_indent = Pt(28.3) # ~1 cm indent
        pf.left_indent = Pt(0)
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        pf.line_spacing = 1.5
        for r in p.runs:
            set_run_font(r, 'Times New Roman', 12)

def set_cell_background(cell, fill_hex):
    shading_elm = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading_elm)

def style_table(table, col_widths=None):
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for r_idx, row in enumerate(table.rows):
        for c_idx, cell in enumerate(row.cells):
            cell.paragraphs[0].paragraph_format.space_before = Pt(2)
            cell.paragraphs[0].paragraph_format.space_after = Pt(2)
            cell.paragraphs[0].paragraph_format.line_spacing = 1.15
            cell.paragraphs[0].paragraph_format.first_line_indent = Pt(0)
            if r_idx == 0:
                cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
                set_cell_background(cell, "EAEAEA")
                for r in cell.paragraphs[0].runs:
                    set_run_font(r, 'Times New Roman', 10, bold=True)
            else:
                for r in cell.paragraphs[0].runs:
                    set_run_font(r, 'Times New Roman', 10)
            if col_widths and c_idx < len(col_widths):
                cell.width = col_widths[c_idx]

def create_table_from_data(doc, table_data, col_widths=None):
    headers = table_data['headers']
    rows = table_data['rows']
    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    for c_idx, h in enumerate(headers):
        tbl.rows[0].cells[c_idx].text = h
    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            tbl.rows[r_idx + 1].cells[c_idx].text = val
    style_table(tbl, col_widths)
    return tbl

print("Loaded base formatting utilities.")
