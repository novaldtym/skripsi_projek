import docx

doc = docx.Document(r"c:\Users\nouval\Downloads\DRAF NASKAH SKRIPSI LENGKAP bersih.docx")

targets = [123, 131, 207, 412, 430, 547, 560, 574, 575, 589, 598, 599, 600, 601]

for idx in targets:
    if idx < len(doc.paragraphs):
        print(f"--- [p.{idx}] ---")
        print(doc.paragraphs[idx].text)

print("\n--- TABLE 10 (TABEL 4.3) ROWS ---")
tbl10 = doc.tables[9] # Table 10 is index 9
for r_idx, row in enumerate(tbl10.rows):
    print(f"Row {r_idx}: {[c.text.strip() for c in row.cells]}")
