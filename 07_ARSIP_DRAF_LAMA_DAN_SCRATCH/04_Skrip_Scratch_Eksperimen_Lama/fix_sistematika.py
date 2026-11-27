"""
Fix P278-P281 Sistematika Penulisan (BAB II-V descriptions)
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
            except: pass
        if len(rPr):
            new_r.insert(0, rPr)
    t = OxmlElement('w:t')
    t.text = new_text
    t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
    new_r.append(t)
    p_elem.append(new_r)

# P278-P281 Sistematika BAB II-V
sistematika_texts = {
    278: "BAB II TINJAUAN PUSTAKA DAN LANDASAN TEORI, membahas teori yang mendasari penelitian, karakteristik deret waktu finansial, informasi intermarket DXY, analisis multi-timeframe, indikator teknikal, SMC, integritas temporal, algoritma LightGBM, model pembanding, prediksi selektif, metrik evaluasi, serta penelitian terdahulu.",
    279: "BAB III METODE PENELITIAN, menjelaskan kerangka kerja penelitian, pengumpulan data, prapemrosesan, penyelarasan temporal, pembentukan fitur, formulasi label, konfigurasi model, proses pelatihan, dan rancangan evaluasi.",
    280: "BAB IV HASIL DAN PEMBAHASAN, menyajikan hasil pengolahan data, pelatihan model, evaluasi kinerja, pengujian prediksi selektif, analisis kontribusi fitur, dan pembahasan hasil eksperimen.",
    281: "BAB V PENUTUP, berisi kesimpulan berdasarkan tujuan dan rumusan masalah serta saran untuk penelitian selanjutnya.",
}

for idx, text in sistematika_texts.items():
    if idx < len(paras):
        print(f"Fixing P{idx}: {paras[idx].text[:50]}...")
        safe_set_para_text(paras[idx], text)

# Also fix 2.5 intro — there were only 2 paras replaced but we need 2
print("\nChecking 2.5 intro P332-P333:")
print(f"P332: {paras[332].text[:80]}")
print(f"P333: {paras[333].text[:80]}")

BAB2_25_P2 = "Penggunaan istilah seperti akumulasi institusional, distribusi institusional, atau perburuan likuiditas perlu dibatasi. Data OHLC saja tidak cukup untuk memastikan identitas atau niat pelaku pasar. Oleh karena itu, fitur SMC dalam penelitian ini diperlakukan sebagai indikator pola geometri dan struktur harga, bukan sebagai bukti aktivitas institusional."

if paras[332].text.strip().startswith("Penelitian ini menggunakan sejumlah pola"):
    # P332 already replaced, check P333
    if not paras[333].text.strip().startswith("Penggunaan istilah"):
        safe_set_para_text(paras[333], BAB2_25_P2)
        print("Fixed P333 (2.5 second para)")

doc.save(TARGET)

# Final verification
doc2 = Document(TARGET)
print(f"\nFinal: {len(doc2.paragraphs)} paragraphs, {len(doc2.tables)} tables")

# Spot check key paragraphs
checks = [225, 239, 246, 259, 284, 292, 332, 430, 440, 455, 460, 464, 526]
for idx in checks:
    print(f"P{idx}: {doc2.paragraphs[idx].text[:75]}")
print("\nAll done.")
