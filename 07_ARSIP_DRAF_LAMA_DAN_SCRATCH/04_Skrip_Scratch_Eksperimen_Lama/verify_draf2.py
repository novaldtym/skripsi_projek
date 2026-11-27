# -*- coding: utf-8 -*-
import docx

doc = docx.Document(r"d:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF NASKAH SKRIPSI LENGKAP 2.docx")
print("=== VERIFIKASI DRAF NASKAH SKRIPSI LENGKAP 2.docx ===")
print("Total Paragraphs:", len(doc.paragraphs))
print("Total Tables:", len(doc.tables))
print("Table 3.1 Rows:", len(doc.tables[1].rows), "Cols:", len(doc.tables[1].columns))
print("Table 3.1 Row 1:", [c.text for c in doc.tables[1].rows[1].cells])
print("Table 3.1 Row 97:", [c.text for c in doc.tables[1].rows[97].cells])

text_full = " ".join(p.text for p in doc.paragraphs)
for kw in ["97 fitur", "Triple-Barrier", "Reject Option", "Chow", "Radar Cuaca"]:
    count = text_full.lower().count(kw.lower())
    print(f"Keyword '{kw}': {count} occurrences")

