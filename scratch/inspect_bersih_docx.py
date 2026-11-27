# -*- coding: utf-8 -*-
import os, sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from docx import Document
from lxml import etree

DOCX_PATH = r"d:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF NASKAH SKRIPSI LENGKAP bersih.docx"
doc = Document(DOCX_PATH)

print(f"TOTAL PARAGRAPHS: {len(doc.paragraphs)} | TOTAL TABLES: {len(doc.tables)}")
omath_ns = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
w_ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

out_lines = []
for i, p in enumerate(doc.paragraphs):
    has_omath = len(p._element.findall(f".//{omath_ns}oMath"))
    has_draw = len(p._element.findall(f".//{w_ns}drawing"))
    has_fld = len(p._element.findall(f".//{w_ns}fldChar")) + len(p._element.findall(f".//{w_ns}instrText"))
    st_name = p.style.name if p.style else ""
    txt = p.text.replace("\n", " ").strip()
    flags = []
    if has_omath: flags.append(f"OMATH={has_omath}")
    if has_draw: flags.append(f"DRAW={has_draw}")
    if has_fld: flags.append(f"FLD={has_fld}")
    fl_s = f" [{' '.join(flags)}]" if flags else ""
    out_lines.append(f"P{i:03d} [{st_name}]{fl_s}: {txt[:180]}")

    if has_omath and i < 530:
        # Print simplified XML text inside oMath for first few examples
        math_texts = ["".join(m.itertext()) for m in p._element.findall(f".//{omath_ns}oMath")]
        out_lines.append(f"     -> oMath raw text: {math_texts}")

with open(r"d:\SKRIPSI INFORMATIKA\scratch\bersih_paragraphs_map.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(out_lines))
print("Wrote scratch/bersih_paragraphs_map.txt")

tbl_lines = []
for ti, t in enumerate(doc.tables):
    rows = len(t.rows)
    cols = len(t.columns)
    tbl_lines.append(f"=== TABLE {ti} ({rows}x{cols}) ===")
    for ri in range(min(rows, 5)):
        vals = [c.text.replace("\n", " / ").strip()[:60] for c in t.rows[ri].cells]
        tbl_lines.append(f"  R{ri}: {vals}")
    if rows > 5:
        vals_last = [c.text.replace("\n", " / ").strip()[:60] for c in t.rows[-1].cells]
        tbl_lines.append(f"  ... R{rows-1}: {vals_last}")

with open(r"d:\SKRIPSI INFORMATIKA\scratch\bersih_tables_map.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(tbl_lines))
print("Wrote scratch/bersih_tables_map.txt")

# Check XSL for OMML & python packages
for xsl in [
    r"C:\Program Files\Microsoft Office\root\Office16\MML2OMML.XSL",
    r"C:\Program Files (x86)\Microsoft Office\root\Office16\MML2OMML.XSL",
]:
    print("XSL", xsl, os.path.exists(xsl))
for pkg in ["latex2mathml", "mathml2omml", "sympy"]:
    try:
        __import__(pkg)
        print("PKG", pkg, "OK")
    except Exception:
        print("PKG", pkg, "MISSING")
