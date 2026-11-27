import docx
from docx.oxml import parse_xml
import lxml.etree as etree

doc = docx.Document('d:/SKRIPSI INFORMATIKA/01_DOKUMEN_SKRIPSI/Naskah_Draf_Utama/DRAF_LENGKAP_BAB_1_2_3_SKRIPSI_65_FITUR_FIX.docx')
p = doc.paragraphs[75]
print('Before children:', [c.tag.split('}')[-1] for c in p._p])

# In Word processing XML, a tab character in a run is <w:r><w:tab/></w:r>
tab_run = parse_xml('<w:r xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:tab/></w:r>')
p._p.insert(1, tab_run)

pPr = p._p.get_or_add_pPr()
for ot in pPr.xpath('./w:tabs'):
    pPr.remove(ot)

new_tabs = parse_xml('<w:tabs xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:tab w:val="center" w:pos="4392"/><w:tab w:val="right" w:pos="8784"/></w:tabs>')
pPr.append(new_tabs)

print('After children:', [c.tag.split('}')[-1] for c in p._p])
print('P text now:', repr(p.text))
print('P tabs:', [(t.position.inches, str(t.alignment)) for t in p.paragraph_format.tab_stops])

