from docx import Document

doc = Document(r'd:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF NASKAH SKRIPSI LENGKAP bersih.docx')
print(f'Total paragraf: {len(doc.paragraphs)}')
print(f'Total tabel: {len(doc.tables)}')

for i, p in enumerate(doc.paragraphs):
    txt = p.text.strip()
    if txt:
        print(f'P{i}|{p.style.name}|{txt[:100]}')
