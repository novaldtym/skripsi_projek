# -*- coding: utf-8 -*-
"""
Skrip Finalisasi dan Sinkronisasi Naskah Skripsi Bab I, II, dan III
Memperbaiki sisa diksi:
1. Menghilangkan penyebutan nama broker ritel ("Exness" -> "feed pasar MetaTrader 5 penyedia likuiditas internasional").
2. Menghilangkan sisa terminologi Triple-Barrier / 3-kelas pada Bab I dan Bab II (menjadi klasifikasi arah harga horizon T+5).
3. Mengoreksi boundary purging dari 32 bar menjadi 10 bar (5 bar antarsplit).
4. Menyinkronkan seluruh teks DOCX ke Markdown DRAF_LENGKAP_BAB_1_2_3_SKRIPSI_65_FITUR.md.
"""

import os
import sys
import docx
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')

DOCX_PATH = r"d:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF_LENGKAP_BAB_1_2_3_SKRIPSI_65_FITUR.docx"
MD_PATH   = r"d:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF_LENGKAP_BAB_1_2_3_SKRIPSI_65_FITUR.md"

doc = docx.Document(DOCX_PATH)

def set_run_text(p, text, bold=False, italic=False):
    if len(p.runs) == 0:
        r = p.add_run(text)
    else:
        r = p.runs[0]
        r.text = text
        for extra in p.runs[1:]:
            extra.text = ""
    r.font.name = "Times New Roman"
    r.font.size = Pt(12)
    r.font.bold = bold
    r.font.italic = italic

def set_numbered_text(p, num_prefix, body_text):
    if len(p.runs) >= 2:
        r0 = p.runs[0]
        r0.text = num_prefix
        r0.font.name = "Times New Roman"
        r0.font.size = Pt(12)
        r0.font.bold = True
        
        r1 = p.runs[1]
        r1.text = body_text
        r1.font.name = "Times New Roman"
        r1.font.size = Pt(12)
        r1.font.bold = False
        for extra in p.runs[2:]:
            extra.text = ""
    else:
        p.text = ""
        r0 = p.add_run(num_prefix)
        r0.font.name = "Times New Roman"
        r0.font.size = Pt(12)
        r0.font.bold = True
        r1 = p.add_run(body_text)
        r1.font.name = "Times New Roman"
        r1.font.size = Pt(12)
        r1.font.bold = False

# P8: Kelemahan pertama literatur terdahulu
p8_text = (
    "Pertama, formulasi prediksi sering kali diarahkan pada regresi harga nominal tunggal (Close_(t+1)) atau klasifikasi "
    "biner titik waktu tetap tanpa horizon pergerakan yang jelas. Hal ini mengabaikan struktur mikro volatilitas dan risiko "
    "fluktuasi intrabar sebelum target waktu tercapai."
)
set_run_text(doc.paragraphs[8], p8_text)

# P47: 1. Manfaat Teoretis
p47_text = (
    "Memberikan kontribusi ilmiah dalam bidang data science dan applied machine learning mengenai metodologi prediksi "
    "deret waktu finansial yang menerapkan pencegahan lookahead bias, formalisasi matematis konsep aksi harga mikrostruktur "
    "yang terukur dan deterministik, serta penerapan klasifikasi arah pergerakan harga terstruktur berbasis horizon T+5 "
    "dengan selective prediction reject option."
)
set_numbered_text(doc.paragraphs[47], "1. ", f"Manfaat Teoretis: {p47_text}")

# P51: Tahapan CRISP-DM 1 (Research Understanding)
p51_text = (
    "Pemahaman Masalah (Business/Research Understanding): Mengidentifikasi masalah kebocoran data (leakage) pada peramalan finansial, "
    "merumuskan target klasifikasi arah pergerakan harga pada horizon 75 menit (T+5), dan menetapkan konfigurasi model serta protokol evaluasi data science."
)
set_numbered_text(doc.paragraphs[51], "1. ", p51_text)

# P52: Tahapan CRISP-DM 2 (Data Understanding)
p52_text = (
    "Pemahaman Data (Data Understanding): Mengumpulkan data deret waktu XAUUSD M15, H1, H4, dan DXY M15 melalui terminal MetaTrader 5 "
    "dari feed pasar penyedia likuiditas internasional secara kronologis berurutan."
)
set_numbered_text(doc.paragraphs[52], "2. ", p52_text)

# P53: Tahapan CRISP-DM 3 (Data Preparation)
p53_text = (
    "Persiapan Data (Data Preparation): Menyelaraskan linimasa antartimeframe, merekayasa 65 fitur stasioner bebas lookahead bias, "
    "melakukan pelabelan arah pergerakan harga T+5, membagi dataset secara kronologis berurutan (train/val/test), serta menerapkan boundary purging 10 bar antarsplit."
)
set_numbered_text(doc.paragraphs[53], "3. ", p53_text)

# P60: Sistematika Bab II
p60_text = (
    "• BAB II TINJAUAN PUSTAKA: Membahas landasan teori XAUUSD, DXY, multi-timeframe, formalisasi matematis Smart Money Concepts, "
    "formulasi target klasifikasi arah pergerakan harga horizon 75 menit (T+5), algoritma LightGBM Baseline dan Tuned, selective prediction "
    "with reject option, metrik evaluasi pembelajaran mesin, feature gain dan ablasi domain, serta studi penelitian terdahulu."
)
set_run_text(doc.paragraphs[60], p60_text)

# P115: Matriks Penelitian Terdahulu Narasi
p115_text = (
    "Tabel 2.1 menyajikan pemetaan komparatif posisi penelitian terhadap literatur terdahulu, menyoroti orisinalitas dalam integrasi "
    "65 fitur multidomain kausal, formulasi target klasifikasi arah pergerakan harga horizon 75 menit (T+5) bebas lookahead bias, dan mekanisme selective prediction."
)
set_run_text(doc.paragraphs[115], p115_text)

# P123: Bab III Pengumpulan Data
p123_text = (
    "Data deret waktu dikumpulkan dari feed pasar MetaTrader 5 penyedia likuiditas internasional, mencakup: "
    "(1) XAUUSD M15 sebanyak 50.000 candle bar; (2) XAUUSD H1 sebanyak 10.000 candle bar; (3) XAUUSD H4 sebanyak 5.000 candle bar; "
    "serta (4) DXY M15 sebanyak 50.000 candle bar. Seluruh data diselaraskan ke sumbu waktu M15 menggunakan metode forward-fill kausal."
)
set_run_text(doc.paragraphs[123], p123_text)

# P156: Prosedur Tahap 1
set_numbered_text(doc.paragraphs[156], "1. ", 
    "Mengumpulkan data historis XAUUSD M15, H1, H4, dan DXY M15 dari feed pasar MetaTrader 5 penyedia likuiditas internasional sebanyak 50.000 candle bar."
)

# Simpan DOCX
doc.save(DOCX_PATH)
print("SUCCESS: Updated DRAF_LENGKAP_BAB_1_2_3_SKRIPSI_65_FITUR.docx cleanly!")

# Sekarang buat Markdown DRAF_LENGKAP_BAB_1_2_3_SKRIPSI_65_FITUR.md yang sinkron 100%
md_lines = []

current_table_idx = 0
table_rendered = [False] * len(doc.tables)

for idx, p in enumerate(doc.paragraphs):
    text = p.text.strip()
    if not text:
        continue
    
    # Deteksi Heading
    if text.startswith("BAB I") or text.startswith("BAB II") or text.startswith("BAB III"):
        md_lines.append(f"\n# {text}\n")
    elif text.startswith("1.") or text.startswith("2.") or text.startswith("3."):
        if len(text.split()[0]) <= 5 and text[1] == '.': # e.g. 1.1, 2.4, 3.10
            md_lines.append(f"\n## {text}\n")
        elif len(text.split()[0]) <= 8 and text.count('.') == 2: # e.g. 2.4.1
            md_lines.append(f"\n### {text}\n")
        else:
            md_lines.append(f"{text}\n")
    elif text.startswith("•") or text.startswith("-"):
        md_lines.append(f"- {text.lstrip('•- ')}\n")
    elif text.startswith("a.") or text.startswith("b.") or text.startswith("c.") or text.startswith("d."):
        md_lines.append(f"  - **{text[:2]}** {text[2:].strip()}\n")
    else:
        md_lines.append(f"{text}\n")
    
    # Sisipkan Tabel pada posisi yang tepat
    if "Tabel 2.1" in text and not table_rendered[0]:
        t = doc.tables[0]
        md_lines.append("\n**Tabel 2.1 Matriks Perbandingan Penelitian Terdahulu dan Posisi Penelitian Ini**\n")
        md_lines.append("| " + " | ".join([c.text.strip().replace('\n', ' ') for c in t.rows[0].cells]) + " |")
        md_lines.append("| " + " | ".join(["---"] * len(t.columns)) + " |")
        for row in t.rows[1:]:
            md_lines.append("| " + " | ".join([c.text.strip().replace('\n', ' ') for c in row.cells]) + " |")
        md_lines.append("\n")
        table_rendered[0] = True
        
    elif "Tabel 3.1" in text and not table_rendered[1]:
        t = doc.tables[1]
        md_lines.append("\n**Tabel 3.1 Taksonomi Lengkap 65 Fitur Kanonikal Multidomain**\n")
        md_lines.append("| " + " | ".join([c.text.strip().replace('\n', ' ') for c in t.rows[0].cells]) + " |")
        md_lines.append("| " + " | ".join(["---"] * len(t.columns)) + " |")
        for row in t.rows[1:]:
            md_lines.append("| " + " | ".join([c.text.strip().replace('\n', ' ') for c in row.cells]) + " |")
        md_lines.append("\n")
        table_rendered[1] = True

    elif "Tabel 3.2" in text and not table_rendered[2]:
        t = doc.tables[2]
        md_lines.append("\n**Tabel 3.2 Konfigurasi Hyperparameter LightGBM Baseline**\n")
        md_lines.append("| " + " | ".join([c.text.strip().replace('\n', ' ') for c in t.rows[0].cells]) + " |")
        md_lines.append("| " + " | ".join(["---"] * len(t.columns)) + " |")
        for row in t.rows[1:]:
            md_lines.append("| " + " | ".join([c.text.strip().replace('\n', ' ') for c in row.cells]) + " |")
        md_lines.append("\n")
        table_rendered[2] = True

    elif "Tabel 3.3" in text and not table_rendered[3]:
        t = doc.tables[3]
        md_lines.append("\n**Tabel 3.3 Konfigurasi Hyperparameter LightGBM Tuned**\n")
        md_lines.append("| " + " | ".join([c.text.strip().replace('\n', ' ') for c in t.rows[0].cells]) + " |")
        md_lines.append("| " + " | ".join(["---"] * len(t.columns)) + " |")
        for row in t.rows[1:]:
            md_lines.append("| " + " | ".join([c.text.strip().replace('\n', ' ') for c in row.cells]) + " |")
        md_lines.append("\n")
        table_rendered[3] = True

with open(MD_PATH, "w", encoding="utf-8") as f:
    f.writelines("\n".join(md_lines))

print(f"SUCCESS: Synchronized {MD_PATH} cleanly ({len(md_lines)} lines)!")
