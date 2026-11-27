"""
Fix residual issues:
1. P455-P458: 3.3.3 pembagian dataset body — update angka dan teks
2. P469: 3.5.5 Decision Timing — replace
"""
from docx import Document
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

TARGET = r'd:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF NASKAH SKRIPSI LENGKAP 2.docx'
doc = Document(TARGET)
paras = doc.paragraphs

def safe_set_para_text(p, new_text):
    if not new_text.strip():
        return
    runs = p.runs
    saved = {}
    if runs:
        r0 = runs[0]
        saved['bold'] = r0.bold
        saved['italic'] = r0.italic
        saved['font_name'] = r0.font.name
        saved['font_size'] = r0.font.size
    p_elem = p._element
    for r in p_elem.findall(qn('w:r')):
        p_elem.remove(r)
    new_r = OxmlElement('w:r')
    if saved:
        rPr = OxmlElement('w:rPr')
        if saved.get('font_name'):
            rFonts = OxmlElement('w:rFonts')
            rFonts.set(qn('w:ascii'), saved['font_name'])
            rFonts.set(qn('w:hAnsi'), saved['font_name'])
            rPr.append(rFonts)
        if saved.get('font_size'):
            try:
                sz = OxmlElement('w:sz')
                sz.set(qn('w:val'), str(int(saved['font_size'].pt * 2)))
                rPr.append(sz)
            except:
                pass
        if len(rPr):
            new_r.insert(0, rPr)
    t = OxmlElement('w:t')
    t.text = new_text
    if new_text.startswith(' ') or new_text.endswith(' '):
        t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
    new_r.append(t)
    p_elem.append(new_r)

# Fix 1: P455-P458 — pembagian dataset dengan angka kanonikal
print("Fixing P455-P458 (pembagian dataset)...")
safe_set_para_text(paras[455], "Dataset dibagi secara kronologis untuk mempertahankan urutan waktu antara data pelatihan dan data pengujian. Pembagian dilakukan dengan menempatkan data pelatihan pada bagian awal periode pengamatan, diikuti oleh bagian jeda antarsplit (purging buffer), kemudian data uji out-of-sample, dan forward buffer untuk melengkapi pembentukan label.")
safe_set_para_text(paras[456], "1. Data Latih (Training Set): Sebanyak 51.061 bar M15 (sekitar 90,85% dari total snapshot) dialokasikan sebagai data pelatihan model, mencakup periode awal dataset secara kronologis.")
safe_set_para_text(paras[457], "2. Purging Buffer: Sebanyak 96 bar M15 (0,17%) dikeluarkan pada batas partisi antara data pelatihan dan data uji untuk mengurangi risiko tumpang tindih rentang informasi label.")
safe_set_para_text(paras[458], "3. Data Uji Out-of-Sample (OOS): Sebanyak 5.000 bar M15 akhir (sekitar 8,90%) digunakan sebagai data pengujian. Data ini tidak digunakan dalam proses pelatihan maupun penyetelan hiperparameter model. Selain itu, disediakan forward buffer 48 bar (0,08%) untuk melengkapi horizon pembentukan label pada observasi OOS terakhir. Total keseluruhan snapshot: 51.061 + 96 + 5.000 + 48 = 56.205 bar M15.")

# Fix 2: P469 — Decision Timing
print("Fixing P469 (3.5.5 Decision Timing)...")
safe_set_para_text(paras[469], "Waktu keputusan model dibedakan dari waktu pembentukan data fitur. Apabila prediksi dilakukan pada awal pembentukan bar t, maka fitur yang digunakan harus berasal dari informasi yang telah tersedia sebelum bar tersebut dimulai. Dengan demikian, data OHLC bar yang sedang berjalan tidak dapat digunakan sebagai fitur pada keputusan awal bar. Secara konseptual, vektor fitur untuk keputusan pada waktu t dinyatakan sebagai fungsi dari data yang telah tersedia hingga bar sebelumnya: X_t = f(D <= t-1). Label target tetap dibentuk menggunakan lintasan harga setelah waktu keputusan sampai batas horizon 48 bar M15. Penyelarasan data DXY dilakukan dengan pendekatan backward as-of alignment sehingga data intermarket yang digunakan tidak berasal dari waktu setelah keputusan prediksi.")

# Fix 3: Also check P276-P277 Sistematika (might need more paragraphs)
print("Checking P276-P277 Sistematika...")
print(f"P276: {paras[276].text[:80]}")
print(f"P277: {paras[277].text[:80]}")
print(f"P278: {paras[278].text[:80]}")
print(f"P279: {paras[279].text[:80]}")

# Fix 4: Verify table objective fix
print("\nChecking table objective fixes...")
for ti, table in enumerate(doc.tables):
    for ri, row in enumerate(table.rows):
        for ci, cell in enumerate(row.cells):
            txt = cell.text.strip()
            if 'objective' in txt.lower() or 'multiclass' in txt.lower() or 'binary' in txt.lower():
                print(f"  Table {ti} Row {ri} Cell {ci}: {txt[:60]}")

doc.save(TARGET)
print("\nSaved. Done.")
