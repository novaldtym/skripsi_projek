# -*- coding: utf-8 -*-
"""
Script Pembangun Master Naskah Skripsi Lengkap (BAB I - BAB V)
Berdasarkan Template Resmi Laporan Tugas Akhir UPN "Veteran" Yogyakarta 2026.
File Output: d:/SKRIPSI INFORMATIKA/DRAF NASKAH SKRIPSI LENGKAP 1.docx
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
    shading_elm = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading_elm)

class SkripsiOfficialBuilder:
    def __init__(self, doc_path):
        self.doc = docx.Document(doc_path)
        
    def add_chapter_title(self, line1, line2):
        p = self.doc.add_paragraph()
        p.style = self.doc.styles['Heading 1'] if 'Heading 1' in self.doc.styles else None
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(12)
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
        p.style = self.doc.styles['Heading 2'] if 'Heading 2' in self.doc.styles else None
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.15
        run = p.add_run(text)
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        return p

    def add_h3(self, text):
        p = self.doc.add_paragraph()
        p.style = self.doc.styles['Heading 3'] if 'Heading 3' in self.doc.styles else None
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3)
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
        p.paragraph_format.first_line_indent = Inches(0.39) # 1.0 cm
        run = p.add_run(text)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        return p

    def add_p_no_indent(self, text):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(4)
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

    def add_equation_box(self, runs_data, eq_number=None):
        """Menulis persamaan rata tengah dengan nomor persamaan rata kanan TANPA TITIK-TITIK (NO DOTS)."""
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(5)
        p.paragraph_format.space_after = Pt(5)
        p.paragraph_format.line_spacing = 1.15
        # Tab 1: Center at 3.0 in, Tab 2: Right at 6.0 in, NO DOTS
        p.paragraph_format.tab_stops.add_tab_stop(Inches(3.0), WD_TAB_ALIGNMENT.CENTER)
        p.paragraph_format.tab_stops.add_tab_stop(Inches(6.0), WD_TAB_ALIGNMENT.RIGHT)
        
        p.add_run('\t')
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
            r = p.add_run(f"\t({eq_number})")
            r.font.name = 'Times New Roman'
            r.font.size = Pt(11)
        return p

    def add_math_equation(self, latex_code, eq_number=None):
        """Menulis rumus OMML Word native rata tengah dengan nomor persamaan rata kanan TANPA TITIK."""
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(5)
        p.paragraph_format.space_after = Pt(5)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.tab_stops.add_tab_stop(Inches(3.0), WD_TAB_ALIGNMENT.CENTER)
        p.paragraph_format.tab_stops.add_tab_stop(Inches(6.0), WD_TAB_ALIGNMENT.RIGHT)
        
        p.add_run('\t')
        omml_str = latex_to_omml(latex_code)
        p._p.append(parse_xml(omml_str))
        
        if eq_number:
            r = p.add_run(f"\t({eq_number})")
            r.font.name = 'Times New Roman'
            r.font.size = Pt(11)
        return p

    def add_table_custom(self, table_data, col_widths, caption=None):
        if caption:
            p_cap = self.doc.add_paragraph()
            p_cap.style = self.doc.styles['Caption'] if 'Caption' in self.doc.styles else None
            p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_cap.paragraph_format.space_before = Pt(10)
            p_cap.paragraph_format.space_after = Pt(4)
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
        return t

    def add_figure(self, img_path, caption, width=Inches(6.0)):
        p_img = self.doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.space_before = Pt(10)
        p_img.paragraph_format.space_after = Pt(4)
        run = p_img.add_run()
        run.add_picture(img_path, width=width)

        p_cap = self.doc.add_paragraph()
        p_cap.style = self.doc.styles['Caption'] if 'Caption' in self.doc.styles else None
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap.paragraph_format.space_before = Pt(2)
        p_cap.paragraph_format.space_after = Pt(10)
        r = p_cap.add_run(caption)
        r.font.name = 'Times New Roman'
        r.font.size = Pt(10.5)
        r.bold = True
        return p_cap

print("Builder class defined successfully.")

