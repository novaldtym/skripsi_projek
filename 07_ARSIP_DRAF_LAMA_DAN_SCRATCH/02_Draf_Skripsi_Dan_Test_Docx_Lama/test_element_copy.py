import docx
from docx.oxml import parse_xml
import lxml.etree as etree

src = docx.Document('d:/SKRIPSI INFORMATIKA/01_DOKUMEN_SKRIPSI/Naskah_Draf_Utama/DRAF_LENGKAP_BAB_1_2_3_SKRIPSI_65_FITUR_FIX.docx')
dst = docx.Document()

# Copy first 10 body elements
for elem in src._body._element[:15]:
    # clone element
    clone = parse_xml(etree.tostring(elem, encoding='unicode'))
    dst._body._element.append(clone)

dst.save('d:/SKRIPSI INFORMATIKA/test_copy_elem.docx')
print('test_copy_elem.docx saved with', len(dst.paragraphs), 'paragraphs and', len(dst.tables), 'tables')

