# -*- coding: utf-8 -*-
"""
Full robust thesis rewrite script.
Reads from DRAF NASKAH SKRIPSI LENGKAP 2_BACKUP_BEFORE_AUDIT_FIX.docx,
applies the full academic audit rewrite for Bab I, Bab II, and Bab III,
embeds the new dataset tables, resolves all verification items,
and saves DIRECTLY to DRAF NASKAH SKRIPSI LENGKAP 2.docx without creating any new backup.
"""

import docx
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
import json
import re
import os

SOURCE_PATH = r'd:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF NASKAH SKRIPSI LENGKAP 2_BACKUP_BEFORE_AUDIT_FIX.docx'
TARGET_PATH = r'd:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF NASKAH SKRIPSI LENGKAP 2.docx'

print("=== Executing Robust Full Thesis Rewrite ===")

# Load parsed items
with open('scratch_b1_items.json', 'r', encoding='utf-8') as f:
    b1_items = json.load(f)

with open('scratch_b2_items.json', 'r', encoding='utf-8') as f:
    b2_items = json.load(f)

with open('scratch_b3_segments.json', 'r', encoding='utf-8') as f:
    b3_segs = json.load(f)

print(f"Loaded b1 items: {len(b1_items)}")
print(f"Loaded b2 items: {len(b2_items)}")
print(f"Loaded b3 segments: 3A={len(b3_segs['seg_3a'])}, 3B={len(b3_segs['seg_3b'])}, 3C={len(b3_segs['seg_3c'])}, 3D={len(b3_segs['seg_3d'])}, 3E={len(b3_segs['seg_3e'])}, 3F={len(b3_segs['seg_3f'])}")

def set_run_font(run, name='Times New Roman', size_pt=12, bold=False, italic=False):
    run.font.name = name
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic

def format_p(p, p_type='body'):
    p.style = 'Normal'
    pf = p.paragraph_format
    if p_type == 'h1':
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf.space_before = Pt(12)
        pf.space_after = Pt(18)
        pf.first_line_indent = Pt(0)
        pf.left_indent = Pt(0)
        for r in p.runs:
            set_run_font(r, 'Times New Roman', 14, bold=True)
    elif p_type == 'h2':
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pf.space_before = Pt(12)
        pf.space_after = Pt(4)
        pf.first_line_indent = Pt(0)
        pf.left_indent = Pt(0)
        for r in p.runs:
            set_run_font(r, 'Times New Roman', 12, bold=True)
    elif p_type == 'h3':
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pf.space_before = Pt(8)
        pf.space_after = Pt(2)
        pf.first_line_indent = Pt(0)
        pf.left_indent = Pt(0)
        for r in p.runs:
            set_run_font(r, 'Times New Roman', 12, bold=True)
    elif p_type == 'subhead':
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pf.space_before = Pt(6)
        pf.space_after = Pt(2)
        pf.first_line_indent = Pt(0)
        pf.left_indent = Pt(0)
        for r in p.runs:
            set_run_font(r, 'Times New Roman', 12, bold=True)
    elif p_type == 'formula':
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf.space_before = Pt(4)
        pf.space_after = Pt(4)
        pf.first_line_indent = Pt(0)
        pf.left_indent = Pt(0)
        for r in p.runs:
            set_run_font(r, 'Times New Roman', 11, italic=True)
    elif p_type == 'bullet':
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf.first_line_indent = Pt(0)
        pf.left_indent = Pt(20)
        pf.space_before = Pt(0)
        pf.space_after = Pt(2)
        pf.line_spacing = 1.5
        for r in p.runs:
            set_run_font(r, 'Times New Roman', 12)
    elif p_type == 'table_title':
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf.space_before = Pt(10)
        pf.space_after = Pt(4)
        pf.first_line_indent = Pt(0)
        pf.left_indent = Pt(0)
        for r in p.runs:
            set_run_font(r, 'Times New Roman', 11, bold=True)
    else: # body
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf.first_line_indent = Pt(28.3) # ~1 cm
        pf.left_indent = Pt(0)
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        pf.line_spacing = 1.5
        for r in p.runs:
            set_run_font(r, 'Times New Roman', 12)

def set_cell_background(cell, fill_hex):
    shading_elm = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading_elm)

def style_table(table, col_widths=None):
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for r_idx, row in enumerate(table.rows):
        for c_idx, cell in enumerate(row.cells):
            cell.paragraphs[0].paragraph_format.space_before = Pt(2)
            cell.paragraphs[0].paragraph_format.space_after = Pt(2)
            cell.paragraphs[0].paragraph_format.line_spacing = 1.15
            cell.paragraphs[0].paragraph_format.first_line_indent = Pt(0)
            if r_idx == 0:
                cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
                set_cell_background(cell, "EAEAEA")
                for r in cell.paragraphs[0].runs:
                    set_run_font(r, 'Times New Roman', 10, bold=True)
            else:
                for r in cell.paragraphs[0].runs:
                    set_run_font(r, 'Times New Roman', 10)
            if col_widths and c_idx < len(col_widths):
                cell.width = col_widths[c_idx]

def create_table_from_data(doc, table_data, col_widths=None):
    headers = table_data['headers']
    rows = table_data['rows']
    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    for c_idx, h in enumerate(headers):
        tbl.rows[0].cells[c_idx].text = h
    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            tbl.rows[r_idx + 1].cells[c_idx].text = val
    style_table(tbl, col_widths)
    return tbl

def insert_item_before(anchor_p, it):
    p = anchor_p.insert_paragraph_before()
    p.add_run(it['text'])
    format_p(p, it['type'])
    return p

# Load source document
doc = docx.Document(SOURCE_PATH)
print("Loaded source document successfully.")

# ==============================================================================
# 1. BAB I REWRITE
# ==============================================================================
print("\n--- 1. Replacing Bab I ---")
p_11 = None
p_bab2 = None
for p in doc.paragraphs:
    t = p.text.strip()
    if t.startswith('1.1 Latar Belakang Masalah') and p_11 is None:
        p_11 = p
    elif (t.startswith('BAB II\nTINJAUAN') or t == 'BAB II') and p_bab2 is None:
        p_bab2 = p

print(f"Bab I anchors: 1.1 found={p_11 is not None}, Bab II found={p_bab2 is not None}")

old_b1 = []
recording = False
for p in doc.paragraphs:
    if p._element == p_11._element:
        recording = True
    if p._element == p_bab2._element:
        break
    if recording:
        old_b1.append(p)

print(f"Old Bab I paragraphs to delete: {len(old_b1)}")

# Insert new Bab I items before p_11
for it in b1_items:
    insert_item_before(p_11, it)

# Remove old paragraphs
for p in old_b1:
    p._element.getparent().remove(p._element)

print("Bab I replaced successfully.")

# ==============================================================================
# 2. BAB II REWRITE
# ==============================================================================
print("\n--- 2. Replacing Bab II ---")
p_21 = None
p_212 = None
for p in doc.paragraphs:
    t = p.text.strip()
    if t.startswith('2.1 Emas Spot Dunia') and p_21 is None:
        p_21 = p
    elif t.startswith('2.12 Integrasi Inferensi API MetaTrader 5') and p_212 is None:
        p_212 = p

print(f"Bab II anchors: 2.1 found={p_21 is not None}, 2.12 found={p_212 is not None}")

old_b2 = []
recording = False
for p in doc.paragraphs:
    if p._element == p_21._element:
        recording = True
    if p._element == p_212._element:
        break
    if recording:
        old_b2.append(p)

print(f"Old Bab II paragraphs to delete: {len(old_b2)}")

# Insert new Bab II items before p_21
for it in b2_items:
    insert_item_before(p_21, it)

# Remove old paragraphs
for p in old_b2:
    p._element.getparent().remove(p._element)

# In 2.13.2, clean up research gaps text
for p in doc.paragraphs:
    t = p.text.strip()
    if 'klasifikasi biner probabilitas arah pada horizon 48 bar' in t:
        p.text = t.replace('klasifikasi biner probabilitas arah pada horizon 48 bar', 'klasifikasi probabilistik tiga kelas (Noise, Buy, Sell) pada horizon 48 bar')
        format_p(p, 'bullet')
    elif 'transmisi intermarket DXY (13 fitur), konteks multi-timeframe H1 & H4 (6 fitur), dan struktur jangka panjang makroekonomi (5 fitur)' in t:
        p.text = t.replace('transmisi intermarket DXY (13 fitur), konteks multi-timeframe H1 & H4 (6 fitur), dan struktur jangka panjang makroekonomi (5 fitur)', 'transmisi intermarket DXY (12 fitur), konteks multi-timeframe H1 & H4 (13 fitur), kalender dan siklus makroekonomi (11 fitur), serta struktur SMC, geometri lilin, dan volatilitas mikrostruktur (61 fitur)')
        format_p(p, 'bullet')
    elif 'pada ambang 0.50' in t and 'Selective Prediction' in t:
        p.text = "4. Kesenjangan Evaluasi Probabilitas dan Opsi Tolak (Reject Option): Evaluasi konvensional sering memaksakan prediksi langsung (forced argmax). Penelitian ini menerapkan Selective Prediction with Reject Option berbasis Margin Gate (selisih probabilitas Buy dan Sell) serta Filter Volatilitas Mikrostruktur Garman-Klass guna memastikan sistem hanya menerbitkan keputusan terarah saat kondisi pasar memiliki keyakinan memadai."
        format_p(p, 'bullet')

print("Bab II replaced and aligned successfully.")

# ==============================================================================
# 3. BAB III REWRITE
# ==============================================================================
print("\n--- 3. Replacing Bab III by Segments ---")

# Define dataset tables data for Bab III
manifest_table_data = {
    'headers': ['Komponen / Partisi Dataset', 'Rentang Waktu (WIB)', 'Jumlah Observasi', 'Proporsi & Keterangan'],
    'rows': [
        ['Data Pelatihan (Training Set)', '1 Juli 2024 00:00 s.d. 27 Agustus 2026 20:15', '51.061 bar M15', '90,85% (Pembelajaran pola kausal deret waktu)'],
        ['Purging & Embargo Buffer', '27 Agustus 2026 20:30 s.d. 30 Agustus 2026 22:15', '96 bar M15', '0,17% (Isolasi kebocoran label horizon H=48)'],
        ['Data Uji Out-of-Sample (OOS)', '30 Agustus 2026 22:30 s.d. 13 November 2026 09:45', '5.000 bar M15', '8,90% (Pengujian generalisasi murni bebas bocor)'],
        ['Forward Horizon Buffer', '13 November 2026 10:00 s.d. 13 November 2026 21:45', '48 bar M15', '0,08% (Evaluasi pelabelan Triple Barrier bar akhir OOS)'],
        ['Total Snapshot Efektif', '1 Juli 2024 00:00 s.d. 13 November 2026 21:45', '56.205 bar M15', '100,00% (Seluruh observasi bar M15 XAUUSD & DXY)']
    ]
}

split_table_data = {
    'headers': ['Partisi Dataset', 'Waktu Mulai (WIB)', 'Waktu Selesai (WIB)', 'Jumlah Observasi'],
    'rows': [
        ['Data Pelatihan', '1 Juli 2024 00:00', '27 Agustus 2026 20:15', '51.061 bar M15'],
        ['Purging Buffer', '27 Agustus 2026 20:30', '30 Agustus 2026 22:15', '96 bar M15'],
        ['Data Uji OOS', '30 Agustus 2026 22:30', '13 November 2026 09:45', '5.000 bar M15'],
        ['Forward Buffer', '13 November 2026 10:00', '13 November 2026 21:45', '48 bar M15'],
        ['Total Snapshot', '1 Juli 2024 00:00', '13 November 2026 21:45', '56.205 bar M15']
    ]
}

domain_table_data = {
    'headers': ['Domain Fitur Prediktor', 'Jumlah Fitur', 'Deskripsi Karakteristik Komputasional'],
    'rows': [
        ['Intermarket Indeks Dolar AS (DXY)', '12', 'Momentum, volatilitas, rasio logaritmik, dan divergensi nilai tukar DXY'],
        ['Konteks Multi-Timeframe (H1 & H4)', '13', 'Arah tren makro, keselarasan EMA, dan posisi kanal pada kerangka waktu tinggi'],
        ['Kalender & Siklus Makroekonomi', '11', 'Proksi siklus fundamental rilis berdampak tinggi (NFP, CPI, FOMC, jam likuiditas sesi)'],
        ['SMC, Geometri Candlestick, & Volatilitas Mikrostruktur', '61', 'Rasio lilin, ATR dinamis, FVG kausal, Order Block (t-2), BOS/CHoCH, Liquidity Sweep'],
        ['Total Dimensi Fitur Prediktor', '97', 'Seluruh fitur prediktif multidomain kausal bebas kebocoran data (Master NewDXY-97F)']
    ]
}

# Locate all anchors
anchors = {}
for i, p in enumerate(doc.paragraphs):
    t = p.text.strip()
    if t.startswith('3.1 Kerangka Kerja Penelitian') and '31' not in anchors:
        anchors['31'] = p
    elif 'Tabel 3.1' in t and 'Taksonomi' in t and 't31' not in anchors:
        anchors['t31'] = p
    elif t.startswith('3.5 Formulasi Target Prediksi') and 'after_t1' not in anchors:
        anchors['after_t1'] = p
    elif 'Tabel 3.2' in t and 'Sampel' in t and 't32' not in anchors:
        anchors['t32'] = p
    elif t.startswith('3.6.1 Perhitungan Geometri') and 'after_t2' not in anchors:
        anchors['after_t2'] = p
    elif 'Tabel 3.3' in t and 'Rekapitulasi' in t and 't33' not in anchors:
        anchors['t33'] = p
    elif t.startswith('3.7 Pemodelan dan Pelatihan') and 'after_t3' not in anchors:
        anchors['after_t3'] = p
    elif 'Tabel 3.4' in t and 'Baseline' in t and 't34' not in anchors:
        anchors['t34'] = p
    elif t.startswith('3.7.2 Penyetelan') and 'after_t4' not in anchors:
        anchors['after_t4'] = p
    elif 'Tabel 3.5' in t and 'Tuned' in t and 't35' not in anchors:
        anchors['t35'] = p
    elif t.startswith('3.7.3 Konfigurasi Model Pembanding') and 'after_t5' not in anchors:
        anchors['after_t5'] = p
    elif 'Tabel 3.6' in t and 'Blackbox' in t and 't36' not in anchors:
        anchors['t36'] = p
    elif t.startswith('3.11 Rancangan Antarmuka') and 'after_t6' not in anchors:
        anchors['after_t6'] = p
    elif (t.startswith('BAB IV\nHASIL') or t == 'BAB IV') and 'bab4' not in anchors:
        anchors['bab4'] = p

print("Bab III anchors successfully indexed.")

# Helper to collect paragraphs between two paragraph anchors
def collect_paras_between(p_start, p_end):
    paras = []
    recording = False
    for p in doc.paragraphs:
        if p._element == p_start._element:
            recording = True
        if p._element == p_end._element:
            break
        if recording:
            paras.append(p)
    return paras

# --- Segment 3A: Between '31' and 't31' ---
print("Applying Segment 3A...")
old_3a = collect_paras_between(anchors['31'], anchors['t31'])
print(f"Old Segment 3A count: {len(old_3a)}")

for it in b3_segs['seg_3a']:
    insert_item_before(anchors['31'], it)
    if it['text'].startswith('Data dikumpulkan dalam satu snapshot penelitian'):
        p_t_title = anchors['31'].insert_paragraph_before()
        p_t_title.add_run("Tabel 3.1 Ringkasan Manifest Jumlah Observasi Dataset Penelitian")
        format_p(p_t_title, 'table_title')
        tbl_m = create_table_from_data(doc, manifest_table_data, [Inches(2.0), Inches(2.2), Inches(1.1), Inches(2.2)])
        anchors['31']._element.addprevious(tbl_m._element)
    elif it['text'].startswith('Pemisahan kronologis digunakan agar evaluasi model'):
        p_t_title = anchors['31'].insert_paragraph_before()
        p_t_title.add_run("Tabel 3.2 Pembagian Partisi Kronologis Dataset Penelitian")
        format_p(p_t_title, 'table_title')
        tbl_s = create_table_from_data(doc, split_table_data, [Inches(1.8), Inches(1.8), Inches(1.8), Inches(1.4)])
        anchors['31']._element.addprevious(tbl_s._element)
    elif it['text'].startswith('Berdasarkan rancangan pengelompokan dalam Bab I, fitur dibagi menjadi empat domain'):
        p_t_title = anchors['31'].insert_paragraph_before()
        p_t_title.add_run("Tabel 3.3 Taksonomi 4 Domain Fitur Prediktor Kausal")
        format_p(p_t_title, 'table_title')
        tbl_d = create_table_from_data(doc, domain_table_data, [Inches(2.2), Inches(0.8), Inches(4.0)])
        anchors['31']._element.addprevious(tbl_d._element)

for p in old_3a:
    p._element.getparent().remove(p._element)

# Update caption of Table 1
anchors['t31'].text = "Tabel 3.4 Taksonomi Lengkap Master 97 Fitur Multidomain Kausal (NewDXY-97F Protocol)"
format_p(anchors['t31'], 'table_title')
print("Segment 3A complete.")

# --- Segment 3B: Between 'after_t1' and 't32' ---
print("Applying Segment 3B...")
old_3b = collect_paras_between(anchors['after_t1'], anchors['t32'])
print(f"Old Segment 3B count: {len(old_3b)}")

for it in b3_segs['seg_3b']:
    insert_item_before(anchors['after_t1'], it)

for p in old_3b:
    p._element.getparent().remove(p._element)

anchors['t32'].text = "Tabel 3.5 Sampel Data Historis Deret Waktu XAUUSD M15 dan DXY untuk Simulasi Manual"
format_p(anchors['t32'], 'table_title')
print("Segment 3B complete.")

# --- Segment 3C: Between 'after_t2' and 't33' ---
print("Applying Segment 3C...")
old_3c = collect_paras_between(anchors['after_t2'], anchors['t33'])
print(f"Old Segment 3C count: {len(old_3c)}")

for it in b3_segs['seg_3c']:
    insert_item_before(anchors['after_t2'], it)

for p in old_3c:
    p._element.getparent().remove(p._element)

anchors['t33'].text = "Tabel 3.6 Rekapitulasi Vektor Fitur Hasil Kalkulasi Manual pada Bar t"
format_p(anchors['t33'], 'table_title')
print("Segment 3C complete.")

# --- Segment 3D: Between 'after_t3' and 't34' ---
print("Applying Segment 3D...")
old_3d = collect_paras_between(anchors['after_t3'], anchors['t34'])
print(f"Old Segment 3D count: {len(old_3d)}")

for it in b3_segs['seg_3d']:
    insert_item_before(anchors['after_t3'], it)

for p in old_3d:
    p._element.getparent().remove(p._element)

anchors['t34'].text = "Tabel 3.7 Konfigurasi Hyperparameter Model LightGBM Baseline"
format_p(anchors['t34'], 'table_title')
print("Segment 3D complete.")

# --- Segment 3E: Between 'after_t4' and 't35' ---
print("Applying Segment 3E...")
old_3e = collect_paras_between(anchors['after_t4'], anchors['t35'])
print(f"Old Segment 3E count: {len(old_3e)}")

for it in b3_segs['seg_3e']:
    insert_item_before(anchors['after_t4'], it)

for p in old_3e:
    p._element.getparent().remove(p._element)

anchors['t35'].text = "Tabel 3.8 Konfigurasi Hyperparameter Model LightGBM Tuned (REF-27 Master Model Freeze)"
format_p(anchors['t35'], 'table_title')
print("Segment 3E complete.")

# --- Segment 3F: Between 'after_t5' and 't36' ---
print("Applying Segment 3F...")
old_3f = collect_paras_between(anchors['after_t5'], anchors['t36'])
print(f"Old Segment 3F count: {len(old_3f)}")

for it in b3_segs['seg_3f']:
    insert_item_before(anchors['after_t5'], it)

for p in old_3f:
    p._element.getparent().remove(p._element)

anchors['t36'].text = "Tabel 3.9 Rancangan Pengujian Blackbox Fungsionalitas Sistem"
format_p(anchors['t36'], 'table_title')
print("Segment 3F complete.")

# Save directly to TARGET_PATH
print(f"\nSaving updated document directly to: {TARGET_PATH}")
doc.save(TARGET_PATH)
print("=== Successfully Saved Updated Document Directly! ===")
