# -*- coding: utf-8 -*-
import docx
import re

DOC_PATH = r'd:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF NASKAH SKRIPSI LENGKAP 2.docx'

doc = docx.Document(DOC_PATH)
print("=== VERIFICATION OF UPDATED THESIS DOCX ===")
print(f"Total paragraphs: {len(doc.paragraphs)}")
print(f"Total tables: {len(doc.tables)}")

# 1. Check Chapters
chapters = []
for i, p in enumerate(doc.paragraphs):
    t = p.text.strip()
    if any(t.startswith(x) for x in ['BAB I', 'BAB II', 'BAB III', 'BAB IV', 'BAB V', 'DAFTAR PUSTAKA']):
        if not any(x in t for x in ['PENDAHULUAN: Memuat', 'TINJAUAN PUSTAKA: Memuat', 'METODE PENELITIAN: Memuat', 'HASIL DAN PEMBAHASAN: Menyajikan', 'PENUTUP: Menyajikan']):
            chapters.append((i, t[:40]))

print("\n--- Chapters Found ---")
for idx, ch in chapters:
    print(f"  P{idx:3d}: {ch}")

# 2. Check Headings
print("\n--- Subheadings Sample ---")
for i, p in enumerate(doc.paragraphs):
    t = p.text.strip()
    if re.match(r'^[1-3]\.[0-9]+(\.[0-9]+)?\s+', t):
        print(f"  P{i:3d}: {t[:60]}")

# 3. Check for any remaining [VERIFIKASI or old erroneous strings
text_all = '\n'.join(p.text for p in doc.paragraphs)
for t in doc.tables:
    for row in t.rows:
        text_all += '\n' + ' '.join(c.text for c in row.cells)

print("\n--- String Integrity Audit ---")
banned = [
    r'\[VERIFIKASI',
    r'50\.000',
    r'56\.087',
    r'51\.108',
    r'70:15:15',
    r'klasifikasi biner',
    r'num_leaves\s*=\s*24',
    r'num_leaves\s*:\s*24',
    r'alpha\s*=\s*0[,.]1'
]

for b in banned:
    matches = list(re.finditer(b, text_all, re.IGNORECASE))
    print(f"  Check '{b}': {len(matches)} matches (Should be 0)")
    for m in matches[:3]:
        start = max(0, m.start() - 40)
        end = min(len(text_all), m.end() + 40)
        print(f"    Context: {repr(text_all[start:end])}")

# 4. Check canonical numbers
canonical = [
    '56.205',
    '51.061',
    '96 bar',
    '5.000',
    '97',
    '220',
    '0.025',
    'num_leaves',
    'ZoneSL',
    'Triple Barrier'
]

print("\n--- Canonical Numbers Audit ---")
for c in canonical:
    count = len(list(re.finditer(re.escape(c), text_all, re.IGNORECASE)))
    print(f"  Present '{c}': {count} occurrences")

# 5. Check all tables summaries
print("\n--- All Tables Audit ---")
for idx, t in enumerate(doc.tables):
    rows = len(t.rows)
    cols = len(t.columns)
    first_cell = t.rows[0].cells[0].text.strip().replace('\n', ' ') if rows > 0 and cols > 0 else ''
    print(f"  Table {idx:2d}: {rows:2d} rows x {cols:2d} cols | Header: {first_cell[:50]}")

print("\n=== Verification Completed! ===")
