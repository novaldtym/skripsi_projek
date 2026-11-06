# -*- coding: utf-8 -*-
"""
Script Pembangun Master Naskah Lengkap Skripsi (BAB I, BAB II, dan BAB III)
Judul: Penerapan Algoritma LightGBM untuk Prediksi Probabilitas Arah Harga XAUUSD
       Berbasis Multi-Timeframe, Indeks Dolar AS (DXY), dan Makroekonomi
Penyusun: Nouval Ditya Maheswara (NIM: 123230165)
Program Studi Informatika, Fakultas Teknik Industri, UPN "Veteran" Yogyakarta
"""

import os
import sys
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.enum.table import WD_TABLE_ALIGNMENT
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

def set_cell_margins(cell, top=40, bottom=40, left=50, right=50):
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

class MasterSkripsiBuilder:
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
        normal_style.paragraph_format.line_spacing = 1.5
        normal_style.paragraph_format.space_after = Pt(4)
        normal_style.paragraph_format.space_before = Pt(0)

    def add_chapter_title(self, line1, line2):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(18)
        p.paragraph_format.line_spacing = 1.5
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
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.5
        run = p.add_run(text)
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        return p

    def add_h3(self, text):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.5
        run = p.add_run(text)
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        return p

    def add_h4(self, text):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(2)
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
        p.paragraph_format.first_line_indent = Inches(0.39) # 1.0 cm
        run = p.add_run(text)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        return p

    def add_p_no_indent(self, text):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(4)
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
        r_pre = p.add_run(num_str + " ")
        r_pre.bold = True
        r_pre.font.name = 'Times New Roman'
        r_pre.font.size = Pt(12)
        r_txt = p.add_run(text)
        r_txt.font.name = 'Times New Roman'
        r_txt.font.size = Pt(12)
        return p

    def add_subbullet(self, num_str, text):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.left_indent = Inches(0.65)
        p.paragraph_format.first_line_indent = Inches(-0.20)
        r_pre = p.add_run(num_str + " ")
        r_pre.bold = True
        r_pre.font.name = 'Times New Roman'
        r_pre.font.size = Pt(12)
        r_txt = p.add_run(text)
        r_txt.font.name = 'Times New Roman'
        r_txt.font.size = Pt(12)
        return p

    def add_equation_box(self, runs_data, eq_number=None, explanation_list=None):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.5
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
            
        if explanation_list:
            p_dim = self.doc.add_paragraph()
            p_dim.paragraph_format.left_indent = Inches(0.39)
            p_dim.paragraph_format.line_spacing = 1.15
            p_dim.paragraph_format.space_before = Pt(1)
            p_dim.paragraph_format.space_after = Pt(4)
            r_dim = p_dim.add_run("di mana:\n")
            r_dim.font.name = 'Times New Roman'
            r_dim.font.size = Pt(10.5)
            r_dim.font.italic = True
            for exp in explanation_list:
                r_e = p_dim.add_run("  \u2022 " + exp + "\n")
                r_e.font.name = 'Times New Roman'
                r_e.font.size = Pt(10)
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
            r_cap.font.size = Pt(10.5)

        t = self.doc.add_table(rows=len(table_data), cols=len(col_widths))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        apply_table_grid_borders(t)

        for row_idx, row in enumerate(t.rows):
            is_header = (row_idx == 0)
            for col_idx, cell in enumerate(row.cells):
                cell.width = col_widths[col_idx]
                set_cell_margins(cell, top=35, bottom=35, left=45, right=45)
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
                r_c.font.size = Pt(8.5 if not is_header else 9.5)
                if is_header:
                    r_c.bold = True

        p_spacer = self.doc.add_paragraph()
        p_spacer.paragraph_format.space_before = Pt(0)
        p_spacer.paragraph_format.space_after = Pt(4)

print("MasterSkripsiBuilder class defined successfully.")

# Main execution function
def build_all_documents():
    print("[1/5] Menginisialisasi MasterSkripsiBuilder...")
    b = MasterSkripsiBuilder()

    print("[2/5] Menambahkan Konten BAB I...")
    from skripsi_content_bab1 import add_bab1_to_doc
    add_bab1_to_doc(b)

    print("[3/5] Menambahkan Konten BAB II...")
    from skripsi_content_bab2 import add_bab2_to_doc
    add_bab2_to_doc(b)

    print("[4/5] Menambahkan Konten BAB III...")
    from skripsi_content_bab3 import add_bab3_to_doc
    add_bab3_to_doc(b)

    output_dir = r"d:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama"
    docx_path = os.path.join(output_dir, "DRAF_LENGKAP_BAB_1_2_3_SKRIPSI_65_FITUR_FINAL.docx")
    print(f"[5/5] Menyimpan dokumen Word (.docx) ke: {docx_path}")
    b.doc.save(docx_path)
    print(f" Dokumen Word Berhasil Dibuat: {docx_path} ({os.path.getsize(docx_path)} bytes)")

    # Export to markdown
    md_consolidated = os.path.join(output_dir, "DRAF_LENGKAP_BAB_1_2_3_SKRIPSI_65_FITUR.md")
    md_bab2 = os.path.join(output_dir, "DRAF_BAB_2_SKRIPSI_TINJAUAN_PUSTAKA.md")
    md_bab3 = os.path.join(output_dir, "DRAF_BAB_3_SKRIPSI_METODE_PENELITIAN.md")

    # Generate Markdown representation
    lines_all = []
    lines_b2 = []
    lines_b3 = []

    current_chapter = 1

    for p in b.doc.paragraphs:
        txt = p.text.strip()
        if not txt:
            continue
        
        # Determine formatting
        md_text = txt
        if txt.startswith("BAB I"):
            current_chapter = 1
            md_text = "# " + txt.replace("\n", " - ")
        elif txt.startswith("BAB II"):
            current_chapter = 2
            md_text = "\n\n# " + txt.replace("\n", " - ")
        elif txt.startswith("BAB III"):
            current_chapter = 3
            md_text = "\n\n# " + txt.replace("\n", " - ")
        elif any(txt.startswith(f"{current_chapter}.{i} ") for i in range(1, 20)):
            md_text = "\n## " + txt
        elif any(txt.startswith(f"{current_chapter}.{i}.{j} ") for i in range(1, 20) for j in range(1, 20)):
            md_text = "\n### " + txt
        elif p.paragraph_format.left_indent is not None and p.paragraph_format.first_line_indent is not None:
            md_text = "- " + txt
        else:
            md_text = txt

        lines_all.append(md_text)
        if current_chapter == 2:
            lines_b2.append(md_text)
        elif current_chapter == 3:
            lines_b3.append(md_text)

    # Save Markdown files
    with open(md_consolidated, 'w', encoding='utf-8') as f:
        f.write("\n\n".join(lines_all))
    print(f" Dokumen Markdown Terkonsolidasi Berhasil Dibuat: {md_consolidated}")

    with open(md_bab2, 'w', encoding='utf-8') as f:
        f.write("\n\n".join(lines_b2))
    print(f" Dokumen Markdown Bab II Berhasil Dibuat: {md_bab2}")

    with open(md_bab3, 'w', encoding='utf-8') as f:
        f.write("\n\n".join(lines_b3))
    print(f" Dokumen Markdown Bab III Berhasil Dibuat: {md_bab3}")

if __name__ == '__main__':
    build_all_documents()
