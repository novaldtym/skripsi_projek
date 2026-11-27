import docx

doc = docx.Document(r"c:\Users\nouval\Downloads\DRAF NASKAH SKRIPSI LENGKAP bersih.docx")

terms = ['56.205', '50.000', '56.087', '51.061', '5.000', '97', 'Triple-Barrier', 'purging', 'embargo', 'Tabel 4.1', 'Tabel 4.2', 'Tabel 4.3', 'Tabel 4.4', 'Tabel 4.5', 'BAB V', 'Kesimpulan']

for t in terms:
    matches = []
    for idx, p in enumerate(doc.paragraphs):
        if t.lower() in p.text.lower():
            matches.append((idx, p.text.strip()))
    print(f'=== Term "{t}": {len(matches)} occurrences ===')
    for m in matches[:3]:
        print(f'  [p.{m[0]}] {m[1][:140]}...')

print("\n=== BAB V KESIMPULAN PARAGRAPHS ===")
in_bab5 = False
for idx, p in enumerate(doc.paragraphs):
    if 'BAB V' in p.text:
        in_bab5 = True
    if in_bab5:
        print(f'[p.{idx}] {p.text.strip()[:140]}')
        if 'DAFTAR PUSTAKA' in p.text:
            break
