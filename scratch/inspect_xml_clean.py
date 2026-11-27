import re
from docx import Document
from lxml import etree

doc = Document(r"d:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF NASKAH SKRIPSI LENGKAP bersih.docx")

def clean_xml(el):
    s = etree.tostring(el, encoding="unicode")
    return re.sub(r'\s+xmlns:[a-z0-9]+="[^"]+"', "", s)

for idx in [241, 259, 293, 518]:
    print(f"=== P{idx} CLEAN ===")
    print(clean_xml(doc.paragraphs[idx]._element)[:1200])

print("=== TABLE 8 R0 C0 ===")
print(clean_xml(doc.tables[8].rows[0].cells[0]._tc)[:900])
print("=== TABLE 8 R1 C0 ===")
print(clean_xml(doc.tables[8].rows[1].cells[0]._tc)[:900])
print("=== TABLE 1 R65 C0 ===")
print(clean_xml(doc.tables[1].rows[65].cells[0]._tc)[:600])
