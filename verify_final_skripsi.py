import docx
import re
import lxml.etree as etree

W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

doc = docx.Document('d:/SKRIPSI INFORMATIKA/DRAF NASKAH SKRIPSI LENGKAP 1.docx')

print("=" * 60)
print("AUDIT VERIFIKASI NASKAH SKRIPSI FINAL")
print("=" * 60)
print(f"Total Paragraf: {len(doc.paragraphs)}")
print(f"Total Tabel: {len(doc.tables)}")
print(f"Total Inline Shapes / Gambar: {len(doc.inline_shapes)}")

# 1. Cek Metadata Front Matter
print("\n--- 1. VERIFIKASI METADATA FRONT MATTER ---")
print("P0 (Cover Judul):", doc.paragraphs[0].text[:80])
print("P13 (Nama Mhs Cover):", doc.paragraphs[13].text)
print("P14 (NIM Cover):", doc.paragraphs[14].text)
print("P23 (Halaman Judul):", doc.paragraphs[23].text[:80])
print("P51 (Pengesahan Judul):", doc.paragraphs[51].text[:80])
print("P147 (Abstrak ID Paragraf 1):", doc.paragraphs[147].text[:80])
print("P173 (Abstract EN Paragraf 1):", doc.paragraphs[173].text[:80])

# 2. Cek Bab I - V Headings
print("\n--- 2. VERIFIKASI STRUKTUR BAB & SUBBAB ---")
for p in doc.paragraphs:
    t = p.text.strip()
    if any(t.startswith(x) for x in ['BAB I\n', 'BAB II\n', 'BAB III\n', 'BAB IV\n', 'BAB V\n', 'DAFTAR PUSTAKA', '1.1 ', '1.2 ', '1.7 ', '2.1 ', '2.4 ', '3.1 ', '4.1 ', '4.3 ', '5.1 ']):
        print(f"  [OK] {t[:75]}")

# 3. Cek Subbab 1.7 Sistematika Penulisan
print("\n--- 3. VERIFIKASI 1.7 SISTEMATIKA PENULISAN ---")
found_17 = False
for i, p in enumerate(doc.paragraphs):
    if "1.7 Sistematika Penulisan" in p.text:
        found_17 = True
        print(f"  Ditemukan pada Paragraf {i}: {p.text}")
        for j in range(i+1, min(i+8, len(doc.paragraphs))):
            print(f"    P{j}: {doc.paragraphs[j].text[:80]}")
        break
print("  Status 1.7:", "TERSEDIA LENGKAP" if found_17 else "TIDAK DITEMUKAN!")

# 4. Cek Gambar 3.1 Flowchart
print("\n--- 4. VERIFIKASI GAMBAR 3.1 FLOWCHART PENELITIAN ---")
found_fig31 = False
for i, p in enumerate(doc.paragraphs):
    if "Gambar 3.1" in p.text:
        found_fig31 = True
        print(f"  Ditemukan Caption pada Paragraf {i}: {p.text}")
        if i > 0:
            xml_prev = etree.tostring(doc.paragraphs[i-1]._p, encoding='unicode')
            if 'blip' in xml_prev or 'drawing' in xml_prev:
                print(f"  Paragraf {i-1} memuat elemen gambar drawing/blip valid: TRUE")
        break
print("  Status Gambar 3.1:", "TERSEDIA & TERTANAM" if found_fig31 else "TIDAK DITEMUKAN!")

# 5. Cek Rumus & Dot Leaders
print("\n--- 5. VERIFIKASI LAYOUT PERSAMAAN & DOT LEADERS ---")
dot_leaders_found = 0
eq_centered_count = 0
literal_dots_in_eq = 0

for i, p in enumerate(doc.paragraphs):
    xml_str = etree.tostring(p._p, encoding='unicode')
    # Cek dot leader attribute
    if 'leader="dot"' in xml_str:
        dot_leaders_found += 1
        print(f"  [PERINGATAN] Dot leader ditemukan di P{i}: {p.text[:60]}")
    # Cek apakah paragraf persamaan
    if re.search(r'\([1-5]\.\d+\)', p.text):
        eq_centered_count += 1
        if '.......' in p.text:
            literal_dots_in_eq += 1
            print(f"  [PERINGATAN] Literal dots di P{i}: {p.text[:60]}")

print(f"  Total Persamaan Terdeteksi: {eq_centered_count}")
print(f"  Total Dot Leaders (leader='dot'): {dot_leaders_found} (Harus 0)")
print(f"  Total Literal Dots (......): {literal_dots_in_eq} (Harus 0)")

# Sampel 5 persamaan
print("\nSampel 5 Format Persamaan:")
eq_samples = [p for p in doc.paragraphs if re.search(r'\([1-5]\.\d+\)', p.text)][:5]
for p in eq_samples:
    print(f"  Text: {repr(p.text[:70])}")
    print(f"  Tabs: {[(t.position.inches, str(t.alignment)) for t in p.paragraph_format.tab_stops]}")

print("\n" + "=" * 60)
print("HASIL VERIFIKASI KESELURUHAN SELESAI")
print("=" * 60)
