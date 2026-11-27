import docx

doc = docx.Document('d:/SKRIPSI INFORMATIKA/DRAF NASKAH SKRIPSI LENGKAP 1.docx')

print("--- COVER & TITLE (0-46) ---")
for i in range(47):
    t = doc.paragraphs[i].text.strip()
    if t:
        print(f"P{i:2d}: {t}")

print("\n--- PENGESAHAN (47-87) ---")
for i in range(47, 88):
    t = doc.paragraphs[i].text.strip()
    if t:
        print(f"P{i:2d}: {t}")

print("\n--- PERNYATAAN (88-144) ---")
for i in range(88, 145):
    t = doc.paragraphs[i].text.strip()
    if t:
        print(f"P{i:2d}: {t}")

print("\n--- ABSTRAK (145-200) ---")
for i in range(145, 201):
    t = doc.paragraphs[i].text.strip()
    if t:
        print(f"P{i:2d}: {t[:70]}")

