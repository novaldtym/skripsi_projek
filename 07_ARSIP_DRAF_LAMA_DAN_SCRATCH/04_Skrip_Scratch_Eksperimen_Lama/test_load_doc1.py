# -*- coding: utf-8 -*-
import docx

doc = docx.Document(r"d:\SKRIPSI INFORMATIKA\DRAF NASKAH SKRIPSI LENGKAP 1.docx")
print("Total paras:", len(doc.paragraphs))
print("Total tables:", len(doc.tables))
print("Doc loaded successfully.")

