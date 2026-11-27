import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from docx import Document
from lxml import etree
import latex2mathml.converter

doc = Document(r"d:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF NASKAH SKRIPSI LENGKAP bersih.docx")
for ti in [4, 5, 6, 7, 8, 9, 10, 11, 12]:
    t = doc.tables[ti]
    print(f"=== TABLE {ti} ({len(t.rows)}x{len(t.columns)}) ===")
    for ri, r in enumerate(t.rows):
        print(f"  R{ri}:", [c.text.strip().replace("\n", " / ") for c in r.cells])

print("=== P518 CHILDREN ===")
for ch in doc.paragraphs[518]._element:
    print(etree.QName(ch.tag).localname, etree.tostring(ch, encoding="unicode")[:300])

print("=== P293 CHILDREN ===")
for ch in doc.paragraphs[293]._element:
    print(etree.QName(ch.tag).localname, etree.tostring(ch, encoding="unicode")[:240])

# Test latex2mathml -> OMML
xslt = etree.XSLT(etree.parse(r"C:\Program Files\Microsoft Office\root\Office16\MML2OMML.XSL"))
mml = latex2mathml.converter.convert(r"SL_{\text{Buy}, t} = \max\left(1.2 \cdot \text{ZoneSL}_{\text{Buy}, t},\; 10.0\right)")
omml = xslt(etree.fromstring(mml.encode("utf-8"))).getroot()
print("OMML_TEST_TAG:", omml.tag, "TEXT:", "".join(omml.itertext()))
