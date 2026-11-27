import docx
import os
import shutil

p_src = r"d:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF NASKAH SKRIPSI LENGKAP bersih.docx"
p_dl  = r"c:\Users\nouval\Downloads\DRAF NASKAH SKRIPSI LENGKAP bersih.docx"

# Backup first
shutil.copy2(p_src, p_src.replace(".docx", "_BACKUP_BAB1_REVISION.docx"))
print("Backup created successfully.")

doc = docx.Document(p_src)

# Check paragraphs from 182 to 244
print(f"Total paragraphs in doc: {len(doc.paragraphs)}")
for idx in range(182, 244):
    print(f"p.{idx} [{doc.paragraphs[idx].style.name}]: {doc.paragraphs[idx].text[:60]}")
