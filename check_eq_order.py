import docx
import re

doc = docx.Document('d:/SKRIPSI INFORMATIKA/01_DOKUMEN_SKRIPSI/Naskah_Draf_Utama/DRAF_LENGKAP_BAB_1_2_3_SKRIPSI_65_FITUR_FIX.docx')
for i, p in enumerate(doc.paragraphs):
    m = re.findall(r'\(([1-5]\.\d+)\)', p.text)
    if m:
        t = p.text.strip().replace('\t', ' [TAB] ')
        print(f'P{i:3d}: eq={m} text={t[:80]}')

