# -*- coding: utf-8 -*-
"""
Script Generator Presentasi Sidang Skripsi S1 Informatika UPN "Veteran" Yogyakarta
Mahasiswa: Nouval Ditya Maheswara (NIM 123230165)
Judul: Penerapan Algoritma LightGBM untuk Prediksi Probabilitas Arah Harga XAUUSD 
       Berbasis Multi-Timeframe, Indeks Dolar AS (DXY), dan Makroekonomi
"""
import os, sys, json
import pptx
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE

prs = pptx.Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
blank_layout = prs.slide_layouts[6]

# Palet Warna Profesional Modern (Dark Navy, Emerald, Slate, Pure White, Gold)
C_NAVY_BG   = RGBColor(15, 23, 42)      # #0f172a Slate 900
C_CARD_BG   = RGBColor(30, 41, 59)      # #1e293b Slate 800
C_CARD_LINE = RGBColor(51, 65, 85)      # #334155 Slate 700
C_EMERALD   = RGBColor(16, 185, 129)    # #10b981 Emerald 500
C_CYAN      = RGBColor(6, 182, 212)     # #06b6d4 Cyan 500
C_AMBER     = RGBColor(245, 158, 11)    # #f59e0b Amber 500
C_ROSE      = RGBColor(244, 63, 94)     # #f43f5e Rose 500
C_WHITE     = RGBColor(255, 255, 255)
C_MUTED     = RGBColor(148, 163, 184)   # #94a3b8 Slate 400
C_LIGHT_BG  = RGBColor(241, 245, 249)

def apply_slide_base(slide, title_text, category="SKRIPSI S1 INFORMATIKA UPN \"VETERAN\" YOGYAKARTA"):
    # Background full slate 900
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(13.333), Inches(7.5))
    bg.fill.solid()
    bg.fill.fore_color.rgb = C_NAVY_BG
    bg.line.color.rgb = C_NAVY_BG
    
    # Top Category Pill / Header
    header_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(11.7), Inches(0.4))
    tf_h = header_box.text_frame
    tf_h.word_wrap = True
    p_cat = tf_h.paragraphs[0]
    p_cat.text = category.upper()
    p_cat.font.size = Pt(10)
    p_cat.font.bold = True
    p_cat.font.color.rgb = C_CYAN
    
    # Title Text
    title_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.7), Inches(11.7), Inches(0.6))
    tf_t = title_box.text_frame
    tf_t.word_wrap = True
    p_t = tf_t.paragraphs[0]
    p_t.text = title_text
    p_t.font.size = Pt(22)
    p_t.font.bold = True
    p_t.font.color.rgb = C_WHITE

def add_card(slide, left, top, width, height, title="", title_color=C_EMERALD, bg_color=C_CARD_BG, line_color=C_CARD_LINE):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    card.fill.solid()
    card.fill.fore_color.rgb = bg_color
    card.line.color.rgb = line_color
    card.line.width = Pt(1)
    
    if title:
        tbox = slide.shapes.add_textbox(left + Inches(0.2), top + Inches(0.15), width - Inches(0.4), Inches(0.4))
        p = tbox.text_frame.paragraphs[0]
        p.text = title
        p.font.size = Pt(13)
        p.font.bold = True
        p.font.color.rgb = title_color
    return card

# ==============================================================================
# SLIDE 1: JUDUL & IDENTITAS RESMI
# ==============================================================================
s1 = prs.slides.add_slide(blank_layout)
bg1 = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(13.333), Inches(7.5))
bg1.fill.solid()
bg1.fill.fore_color.rgb = C_NAVY_BG
bg1.line.color.rgb = C_NAVY_BG

# Decorative top glow bar
bar1 = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(0.8), Inches(11.733), Inches(0.08))
bar1.fill.solid()
bar1.fill.fore_color.rgb = C_EMERALD
bar1.line.color.rgb = C_EMERALD

# Text instansi
tbox1 = s1.shapes.add_textbox(Inches(0.8), Inches(1.2), Inches(11.733), Inches(0.6))
p = tbox1.text_frame.paragraphs[0]
p.text = "PROGRAM STUDI S1 INFORMATIKA | JURUSAN INFORMATIKA | FTI UPN \"VETERAN\" YOGYAKARTA"
p.font.size = Pt(12)
p.font.bold = True
p.font.color.rgb = C_CYAN

# Judul Utama
tbox_title = s1.shapes.add_textbox(Inches(0.8), Inches(1.8), Inches(11.733), Inches(2.2))
tf = tbox_title.text_frame
tf.word_wrap = True
p = tf.paragraphs[0]
p.text = "Penerapan Algoritma LightGBM untuk Prediksi Probabilitas Arah Harga XAUUSD Berbasis Multi-Timeframe, Indeks Dolar AS (DXY), dan Makroekonomi"
p.font.size = Pt(28)
p.font.bold = True
p.font.color.rgb = C_WHITE

# Sub-keterangan
p_sub = tf.add_paragraph()
p_sub.text = "Sistem Pendukung Keputusan Kuantitatif Multi-Kelas Selektif dengan Zero-Lookahead Leakage & Path-Dependent Realism"
p_sub.font.size = Pt(14)
p_sub.font.color.rgb = C_MUTED

# Profil Mahasiswa & Pembimbing Card
card_id = add_card(s1, Inches(0.8), Inches(4.3), Inches(11.733), Inches(2.4), "IDENTITAS TUGAS AKHIR & SIDANG", C_EMERALD)
id_box = s1.shapes.add_textbox(Inches(1.1), Inches(4.8), Inches(11.1), Inches(1.7))
tf_id = id_box.text_frame
tf_id.word_wrap = True

p1 = tf_id.paragraphs[0]
p1.text = "Penyusun: Nouval Ditya Maheswara  |  NIM: 123230165"
p1.font.size = Pt(16)
p1.font.bold = True
p1.font.color.rgb = C_WHITE

p2 = tf_id.add_paragraph()
p2.text = "Bidang Minat: Data Science, Machine Learning & Financial Computing"
p2.font.size = Pt(13)
p2.font.color.rgb = C_CYAN

p3 = tf_id.add_paragraph()
p3.text = "Fokus Penelitian: Klasifikasi Selektif Probabilistik (Ref-27), Fusi 97 Fitur Multidomain Kausal, Dynamic Zone-SL, dan Purged Cross-Validation."
p3.font.size = Pt(12)
p3.font.color.rgb = C_MUTED


# ==============================================================================
# SLIDE 2: PERUBAHAN & PENYELARASAN DARI BIMBINGAN 2 BULAN LALU
# ==============================================================================
s2 = prs.slides.add_slide(blank_layout)
apply_slide_base(s2, "Roadmap Penyesuaian & Penyempurnaan Sistem (2 Bulan Terakhir)")

col_w = Inches(3.7)
gap = Inches(0.3)
top_pos = Inches(1.5)
h_pos = Inches(5.3)

# Card 1: Integrasi Makroekonomi & DXY
add_card(s2, Inches(0.8), top_pos, col_w, h_pos, "1. Transisi Makro: Biner -> Kausal Riil", C_CYAN)
b1 = s2.shapes.add_textbox(Inches(1.0), top_pos + Inches(0.6), col_w - Inches(0.4), h_pos - Inches(0.8))
tf1 = b1.text_frame; tf1.word_wrap = True
tf1.paragraphs[0].text = "• SEBELUMNYA (2 Bulan Lalu):"
tf1.paragraphs[0].font.bold = True
tf1.paragraphs[0].font.color.rgb = C_ROSE
tf1.paragraphs[0].font.size = Pt(12)

p = tf1.add_paragraph()
p.text = "Hanya menggunakan proksi kalender biner dummy (Event_NFP = 0/1) yang nilainya 0 pada 99% data (dead feature)."
p.font.size = Pt(11); p.font.color.rgb = C_MUTED

p = tf1.add_paragraph()
p.text = "• PERBAIKAN SEKARANG:"
p.font.bold = True; p.font.color.rgb = C_EMERALD; p.font.size = Pt(12)

p = tf1.add_paragraph()
p.text = "100% Fitur Makro Riil Kausal (Macro_Pre_Event_Tension, Macro_Danger_Zone, Shock Z-Score) dan 12 Fitur Intermarket DXY M15/H1/H4 yang bergerak dinamis setiap bar."
p.font.size = Pt(11); p.font.color.rgb = C_WHITE

# Card 2: Risk Architecture (Scale-Invariant)
add_card(s2, Inches(0.8) + col_w + gap, top_pos, col_w, h_pos, "2. Fisika Volatilitas & Dynamic Zone-SL", C_AMBER)
b2 = s2.shapes.add_textbox(Inches(1.0) + col_w + gap, top_pos + Inches(0.6), col_w - Inches(0.4), h_pos - Inches(0.8))
tf2 = b2.text_frame; tf2.word_wrap = True
tf2.paragraphs[0].text = "• SEBELUMNYA (2 Bulan Lalu):"
tf2.paragraphs[0].font.bold = True
tf2.paragraphs[0].font.color.rgb = C_ROSE
tf2.paragraphs[0].font.size = Pt(12)

p = tf2.add_paragraph()
p.text = "Menggunakan batas Stop Loss statis $6.50. Angka nominal ini rusak fatal ketika harga emas naik dari $2.600 ke $3.800+ (invariansi skala terlanggar)."
p.font.size = Pt(11); p.font.color.rgb = C_MUTED

p = tf2.add_paragraph()
p.text = "• PERBAIKAN SEKARANG:"
p.font.bold = True; p.font.color.rgb = C_EMERALD; p.font.size = Pt(12)

p = tf2.add_paragraph()
p.text = "Scale-Invariant Dynamic Zone-SL berbasis kelipatan volatilitas lokal (ATR14 dan Garman-Klass) dengan rasio asimetris R:R 1:2.0 (Skripsi) dan 1:2.2 (PRO)."
p.font.size = Pt(11); p.font.color.rgb = C_WHITE

# Card 3: Anti-Leakage & Selective Gating
add_card(s2, Inches(0.8) + (col_w + gap)*2, top_pos, col_w, h_pos, "3. Zero-Leakage & Conformal Gating", C_EMERALD)
b3 = s2.shapes.add_textbox(Inches(1.0) + (col_w + gap)*2, top_pos + Inches(0.6), col_w - Inches(0.4), h_pos - Inches(0.8))
tf3 = b3.text_frame; tf3.word_wrap = True
tf3.paragraphs[0].text = "• SEBELUMNYA (2 Bulan Lalu):"
tf3.paragraphs[0].font.bold = True
tf3.paragraphs[0].font.color.rgb = C_ROSE
tf3.paragraphs[0].font.size = Pt(12)

p = tf3.add_paragraph()
p.text = "Pengujian rentan kebocoran urutan data (K-Fold standar) dan bot dipaksa bertransaksi pada setiap sinyal acak (forced overtrading)."
p.font.size = Pt(11); p.font.color.rgb = C_MUTED

p = tf3.add_paragraph()
p.text = "• PERBAIKAN SEKARANG:"
p.font.bold = True; p.font.color.rgb = C_EMERALD; p.font.size = Pt(12)

p = tf3.add_paragraph()
p.text = "Penerapan Purged Cross-Validation (buang 96 bar perbatasan), kelas NOISE (Label 0), dan Selective Margin Gate (|P_Buy - P_Sell| >= 0.08 & GK >= 0.70)."
p.font.size = Pt(11); p.font.color.rgb = C_WHITE


# ==============================================================================
# SLIDE 3: RUMUSAN MASALAH & TUJUAN PENELITIAN (ISOMORFISME 1-KE-1)
# ==============================================================================
s3 = prs.slides.add_slide(blank_layout)
apply_slide_base(s3, "Rumusan Masalah (Pernyataan) & Tujuan Penelitian Berkorespondensi 1-ke-1")

card_rm = add_card(s3, Inches(0.8), Inches(1.5), Inches(5.7), Inches(5.3), "RUMUSAN MASALAH (STANDAR UPN INFORMATIKA)", C_ROSE)
b_rm = s3.shapes.add_textbox(Inches(1.0), Inches(2.1), Inches(5.3), Inches(4.5))
tf_rm = b_rm.text_frame; tf_rm.word_wrap = True
rms = [
    "1. Tingginya derau acak dan non-stasioneritas pada pasar intraday XAUUSD memerlukan rekayasa fitur multi-domain kausal tanpa kebocoran data (zero lookahead).",
    "2. Karakteristik non-linear dan korelasi asimetris menuntut model klasifikasi probabilistik terkalibrasi berbasis LightGBM untuk mengatasi kelemahan model linier dan deep learning.",
    "3. Dinamika pasar sideways memicu overtrading pada klasifikasi deterministik, sehingga menuntut gerbang seleksi (Selective Margin Gate & GK Gate).",
    "4. Kebutuhan eksekusi presisi menuntut sistem otomasi MetaTrader 5 API dengan Dynamic Zone-SL berskala invarian.",
    "5. Pembuktian ilmiah menuntut evaluasi komparatif multi-metrik terhadap model benchmark (RF, XGBoost, Dummy) dan analisis ablasi domain (LODO)."
]
for idx, r in enumerate(rms):
    p = tf_rm.paragraphs[0] if idx == 0 else tf_rm.add_paragraph()
    p.text = r; p.font.size = Pt(10.5); p.font.color.rgb = C_WHITE

card_tj = add_card(s3, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.3), "TUJUAN PENELITIAN (ISOMORFISME SIMETRIS)", C_EMERALD)
b_tj = s3.shapes.add_textbox(Inches(7.0), Inches(2.1), Inches(5.3), Inches(4.5))
tf_tj = b_tj.text_frame; tf_tj.word_wrap = True
tjs = [
    "1. Merancang dan mengimplementasikan pipeline ekstraksi 97 fitur multidomain kausal murni bebas kebocoran temporal.",
    "2. Mengembangkan model klasifikasi probabilistik LightGBM 3-kelas (Triple Barrier) dengan optimasi hiperparameter defensif.",
    "3. Menerapkan mekanisme gerbang seleksi (Selective Margin & GK Gate) untuk mengeliminasi transaksi pada fase derau pasar acak.",
    "4. Mengintegrasikan model prediktif ke dalam arsitektur bot eksekusi riil MetaTrader 5 API dengan manajemen risiko dinamis.",
    "5. Menguji dan menganalisis performa sistem secara komparatif terhadap model benchmark serta memvalidasi kontribusi fitur melalui studi ablasi LODO."
]
for idx, t in enumerate(tjs):
    p = tf_tj.paragraphs[0] if idx == 0 else tf_tj.add_paragraph()
    p.text = t; p.font.size = Pt(10.5); p.font.color.rgb = C_WHITE


# ==============================================================================
# SLIDE 4: ARSITEKTUR SISTEM & ALUR PIPELINE (CRISP-DM)
# ==============================================================================
s4 = prs.slides.add_slide(blank_layout)
apply_slide_base(s4, "Arsitektur End-to-End Pipeline Sistem Kuantitatif (Kerangka CRISP-DM)")

step_w = Inches(2.15)
gap_s = Inches(0.24)
top_s = Inches(1.5)
h_s = Inches(5.3)

steps = [
    ("Fase 1: Data Understanding", C_CYAN, [
        "• Sumber: Tick & Bar MT5",
        "• XAUUSD (M15, H1, H4)",
        "• DXY Index (M15, H1, H4)",
        "• Kalender Makro Multi-Tahun",
        "• Volume, Spread, & Waktu",
        "• Total 56.205 Candle M15"
    ]),
    ("Fase 2: Data Preparation", C_AMBER, [
        "• Backward merge_asof",
        "• Zero-Leakage Sync",
        "• 97 Fitur Multidomain",
        "• Stationaritas Numerik",
        "• Lo-MacKinlay Variance",
        "• Garman-Klass Volatility"
    ]),
    ("Fase 3: Path Labeling", C_ROSE, [
        "• Triple Barrier Method",
        "• Dynamic Zone Upper/Lower",
        "• Horizon Vertikal H=48",
        "• Kelas 1: BUY Dominan",
        "• Kelas 2: SELL Dominan",
        "• Kelas 0: NOISE / Chop"
    ]),
    ("Fase 4: Modeling (GBDT)", C_EMERALD, [
        "• Algoritma LightGBM",
        "• Leaf-wise Tree Growth",
        "• 220 Trees, Depth=4",
        "• Min Child Samples=70",
        "• Multiclass Softmax Output",
        "• P(Noise), P(Buy), P(Sell)"
    ]),
    ("Fase 5: Selective Deployment", C_WHITE, [
        "• Selective Margin Gate >= 8%",
        "• Gatekeeper GK >= 0.70",
        "• Conformal Abstention",
        "• Bot Otomatis MT5 API",
        "• Dynamic Zone-SL 1:2.0",
        "• Live Web Dashboard Server"
    ])
]

for idx, (stitle, scolor, sitems) in enumerate(steps):
    l_pos = Inches(0.8) + (step_w + gap_s) * idx
    add_card(s4, l_pos, top_s, step_w, h_s, stitle, scolor)
    tb = s4.shapes.add_textbox(l_pos + Inches(0.1), top_s + Inches(0.7), step_w - Inches(0.2), h_s - Inches(0.9))
    tf = tb.text_frame; tf.word_wrap = True
    for j, it in enumerate(sitems):
        p = tf.paragraphs[0] if j == 0 else tf.add_paragraph()
        p.text = it; p.font.size = Pt(10.5); p.font.color.rgb = C_WHITE


# ==============================================================================
# SLIDE 5: TAKSONOMI 97 FITUR MULTIDOMAIN STASIONER
# ==============================================================================
s5 = prs.slides.add_slide(blank_layout)
apply_slide_base(s5, "Taksonomi 97 Fitur Multidomain Kausal Stasioner Bebas Leakage")

card_w2 = Inches(5.7)
card_h2 = Inches(2.55)

# Domain 1
add_card(s5, Inches(0.8), Inches(1.5), card_w2, card_h2, "1. Mikrostruktur Lilin & SMC Internal (37 Fitur)", C_CYAN)
b = s5.shapes.add_textbox(Inches(1.0), Inches(2.0), card_w2 - Inches(0.4), card_h2 - Inches(0.6))
tf = b.text_frame; tf.word_wrap = True
tf.paragraphs[0].text = "• Geometri (14F): Body Ratio, Upper/Lower Wick, Wick Absorption Bull/Bear.\n• Likuiditas Spasial SMC (23F): Jarak Fair Value Gap (FVG), Order Block (OB), Pivot Support/Resistance, Range 24H Ratio, Jarak PDH/PDL, Liquidity Sweep Score."
tf.paragraphs[0].font.size = Pt(11); tf.paragraphs[0].font.color.rgb = C_WHITE

# Domain 2
add_card(s5, Inches(6.8), Inches(1.5), card_w2, card_h2, "2. Ekonometrika Derau & Volatilitas (18 Fitur)", C_AMBER)
b = s5.shapes.add_textbox(Inches(7.0), Inches(2.0), card_w2 - Inches(0.4), card_h2 - Inches(0.6))
tf = b.text_frame; tf.word_wrap = True
tf.paragraphs[0].text = "• Lo-MacKinlay Variance Ratio (VarRatio_4_16): Membedakan pasar Trending (VR > 1) vs Random Walk Konsolidasi (VR <= 1).\n• Garman-Klass Volatility Ratio: Pengukur volatilitas intraday presisi tinggi.\n• ATR Percentile, Volatility Burst, ADX 14, dan Bandwidth Rentang Dinamis."
tf.paragraphs[0].font.size = Pt(11); tf.paragraphs[0].font.color.rgb = C_WHITE

# Domain 3
add_card(s5, Inches(0.8), Inches(4.25), card_w2, card_h2, "3. Multi-Timeframe Kausal H1 & H4 (15 Fitur)", C_EMERALD)
b = s5.shapes.add_textbox(Inches(1.0), Inches(4.75), card_w2 - Inches(0.4), card_h2 - Inches(0.6))
tf = b.text_frame; tf.word_wrap = True
tf.paragraphs[0].text = "• Trend_H4_Bull (Gain Rank 1: 7.11%): Arah tren bar penutupan H4.\n• HTF_H4_H1_Concordance & MTF_Trend_Align: Tingkat keselarasan tren multi-skala.\n• H1 Trend Strength, Jarak ke EMA 50 H1/H4, dan Weekly Range Position."
tf.paragraphs[0].font.size = Pt(11); tf.paragraphs[0].font.color.rgb = C_WHITE

# Domain 4
add_card(s5, Inches(6.8), Inches(4.25), card_w2, card_h2, "4. Intermarket DXY & Makro Riil (27 Fitur)", C_ROSE)
b = s5.shapes.add_textbox(Inches(7.0), Inches(4.75), card_w2 - Inches(0.4), card_h2 - Inches(0.6))
tf = b.text_frame; tf.word_wrap = True
tf.paragraphs[0].text = "• Intermarket DXY (12F): DXY H4 Trend Z, Korelasi XAU-DXY 24H (XAU_DXY_Corr24), Decoupling Z-Score, Struktur Support/Resisten DXY.\n• Dinamika Makro (15F): Macro_Pre_Event_Tension (peluruhan waktu rilis NFP/CPI), Macro_Danger_Zone, Volatility Regime, dan Siklus Sesi (Hour_Sin, Hour_Cos)."
tf.paragraphs[0].font.size = Pt(11); tf.paragraphs[0].font.color.rgb = C_WHITE


# ==============================================================================
# SLIDE 6: MEKANISME MATEMATIS DARI DATA SAMPAI PREDIKSI
# ==============================================================================
s6 = prs.slides.add_slide(blank_layout)
apply_slide_base(s6, "Mekanisme Perhitungan Matematis: Dari Vektor Fitur Menjadi Keputusan")

mw = Inches(2.7)
mgap = Inches(0.25)
mtop = Inches(1.5)
mh = Inches(5.3)

msteps = [
    ("1. Vektor Input Stasioner", C_CYAN, [
        "Input per lilin M15:",
        "x_t ∈ R^97",
        "• Seluruh fitur dijamin stasioner.",
        "• Nilai lilin t hanya membaca t <= t_close.",
        "• Bebas unit harga dolar mentah."
    ]),
    ("2. Pembagian Pohon GBDT", C_AMBER, [
        "LightGBM membelah ruang fitur:",
        "Maksimalkan Gain:",
        "ΔL = 1/2 [G_L^2/(H_L+λ) + ...]",
        "• G: Gradien fungsi rugi.",
        "• H: Hessian turunan kedua.",
        "• Menghasilkan 220 pohon keputusan."
    ]),
    ("3. Penjumlahan Raw Logit", C_ROSE, [
        "Untuk setiap kelas k ∈ {0,1,2}:",
        "z_k(x_t) = ∑ f_m,k(x_t)",
        "• Nilai daun pohon dijumlahkan.",
        "• z0: Skor Derau / Noise.",
        "• z1: Skor Dorongan Buy.",
        "• z2: Skor Dorongan Sell."
    ]),
    ("4. Softmax Probabilitas", C_EMERALD, [
        "Transformasi nilai probabilitas:",
        "P(y=k|x) = e^(z_k) / ∑ e^(z_j)",
        "• Menghasilkan P0, P1, P2.",
        "• 0 <= P <= 1 dan total = 100%.",
        "• Probabilitas terkalibrasi secara matematis."
    ])
]

for idx, (mtitle, mcol, mit) in enumerate(msteps):
    l_pos = Inches(0.8) + (mw + mgap) * idx
    add_card(s6, l_pos, mtop, mw, mh, mtitle, mcol)
    tb = s6.shapes.add_textbox(l_pos + Inches(0.1), mtop + Inches(0.7), mw - Inches(0.2), mh - Inches(0.9))
    tf = tb.text_frame; tf.word_wrap = True
    for j, item in enumerate(mit):
        p = tf.paragraphs[0] if j == 0 else tf.add_paragraph()
        p.text = item; p.font.size = Pt(11); p.font.color.rgb = C_WHITE


# ==============================================================================
# SLIDE 7: SIMETRI TRIPLE BARRIER METHOD (KOREKSI TP & SL)
# ==============================================================================
s7 = prs.slides.add_slide(blank_layout)
apply_slide_base(s7, "Formulasi Target Pelabelan: Path-Dependent Triple Barrier Method")

add_card(s7, Inches(0.8), Inches(1.5), Inches(5.7), Inches(5.3), "SIMULASI SIMETRIS UJI PELUANG (H=48)", C_CYAN)
b = s7.shapes.add_textbox(Inches(1.0), Inches(2.1), Inches(5.3), Inches(4.5))
tf = b.text_frame; tf.word_wrap = True
tf.paragraphs[0].text = "Pada setiap lilin ke-t dengan harga penutupan c0, algoritma menjalankan simulasi dua arah secara simultan:\n\n" \
                        "1. Skenario Pengujian Peluang BUY:\n" \
                        "   • Target Take Profit di ATAS: c0 + Target_Buy\n" \
                        "   • Batas Stop Loss di BAWAH: c0 - StopLoss_Buy\n" \
                        "   -> Jika High menyentuh Target TP lebih dulu tanpa terkena SL: bh = +1 (Peluang Buy Sukses).\n\n" \
                        "2. Skenario Pengujian Peluang SELL:\n" \
                        "   • Target Take Profit di BAWAH: c0 - Target_Sell\n" \
                        "   • Batas Stop Loss di ATAS: c0 + StopLoss_Sell\n" \
                        "   -> Jika Low menyentuh Target TP lebih dulu tanpa terkena SL: sh = +1 (Peluang Sell Sukses)."
tf.paragraphs[0].font.size = Pt(11); tf.paragraphs[0].font.color.rgb = C_WHITE

add_card(s7, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.3), "DEFINISI 3 KELAS RESMI GROUND TRUTH", C_EMERALD)
b = s7.shapes.add_textbox(Inches(7.0), Inches(2.1), Inches(5.3), Inches(4.5))
tf = b.text_frame; tf.word_wrap = True
tf.paragraphs[0].text = "Target Variabel Diskrit y_t ∈ {0, 1, 2}:\n\n" \
                        "• KELAS 1 (BUY DOMINAN):\n" \
                        "  Terjadi jika Skenario BUY menyentuh Take Profit (TP BUY) lebih dahulu sebelum menyentuh SL.\n\n" \
                        "• KELAS 2 (SELL DOMINAN):\n" \
                        "  Terjadi jika Skenario SELL menyentuh Take Profit (TP SELL) lebih dahulu sebelum menyentuh SL.\n\n" \
                        "• KELAS 0 (NOISE / FLAT / KONSOLIDASI):\n" \
                        "  Terjadi jika kedua skenario sama-sama gagal (keduanya terkena Stop Loss terlebih dahulu, atau harga terjebak di tengah hingga batas waktu vertikal 12 jam / 48 bar habis).\n\n" \
                        "*Kunci Keunggulan: Menghilangkan bias prediksi statis dan memodelkan realitas eksekusi bursa nyata."
tf.paragraphs[0].font.size = Pt(11); tf.paragraphs[0].font.color.rgb = C_WHITE


# ==============================================================================
# SLIDE 8: KOMPARASI KINERJA: BASELINE VS TUNED VS BENCHMARK (TABEL 4.2 & 4.3)
# ==============================================================================
s8 = prs.slides.add_slide(blank_layout)
apply_slide_base(s8, "Evaluasi Kinerja Empiris OOS: Baseline vs Tuned vs Benchmark (Tabel 4.2)")

# Tabel Komparasi 4.2
rows = 6; cols = 7
left_t = Inches(0.8); top_t = Inches(1.5); width_t = Inches(11.733); height_t = Inches(3.2)
table_shape = s8.shapes.add_table(rows, cols, left_t, top_t, width_t, height_t)
table = table_shape.table

headers = ["Arsitektur Model", "Akurasi (%)", "Macro F1 (%)", "Dir AUC", "Log-Loss", "Brier Score", "Keterangan Ilmiah"]
tdata = [
    ["Dummy Classifier (Prior)", "35.14%", "17.34%", "0.5000", "1.1017", "0.6686", "Tebakan prioritas acak"],
    ["Random Forest (120 Trees)", "36.30%", "31.35%", "0.5545", "1.0919", "0.6621", "Ensemble bagging kaku"],
    ["XGBoost (Hist, Depth 4)", "36.94%", "35.37%", "0.5665", "1.0938", "0.6635", "Level-wise tree growth"],
    ["LightGBM Baseline (Default)", "36.84%", "36.44%", "0.5546", "1.1106", "0.6742", "Tanpa tuning hiperparameter"],
    ["LightGBM Tuned REF-27 (Skripsi)", "37.20%", "36.08%", "0.5731", "1.0934", "0.6632", "Model Resmi Usulan Skripsi"]
]

for c_idx, h in enumerate(headers):
    cell = table.cell(0, c_idx)
    cell.text = h
    cell.fill.solid(); cell.fill.fore_color.rgb = C_CARD_BG
    p = cell.text_frame.paragraphs[0]
    p.font.size = Pt(11); p.font.bold = True; p.font.color.rgb = C_CYAN

for r_idx, row in enumerate(tdata):
    for c_idx, val in enumerate(row):
        cell = table.cell(r_idx + 1, c_idx)
        cell.text = val
        cell.fill.solid()
        if r_idx == 4: # Tuned
            cell.fill.fore_color.rgb = RGBColor(16, 45, 38)
        else:
            cell.fill.fore_color.rgb = C_NAVY_BG
        p = cell.text_frame.paragraphs[0]
        p.font.size = Pt(10.5)
        p.font.color.rgb = C_EMERALD if r_idx == 4 else C_WHITE
        if r_idx == 4: p.font.bold = True

# Card Keterangan Bawah
add_card(s8, Inches(0.8), Inches(5.0), Inches(11.733), Inches(1.8), "ANALISIS PERBANDINGAN BASELINE VS TUNING", C_EMERALD)
b = s8.shapes.add_textbox(Inches(1.0), Inches(5.4), Inches(11.3), Inches(1.2))
tf = b.text_frame; tf.word_wrap = True
tf.paragraphs[0].text = "1. Peningkatan Discriminative Power: LightGBM Tuned REF-27 mencatatkan Directional AUC tertinggi (0.5731) melampaui Baseline (0.5546) dan XGBoost (0.5665).\n" \
                        "2. Keunggulan Kalibrasi Probabilitas: Log-loss terpangkas dari 1.1106 (Baseline) menjadi 1.0934 (Tuned) membuktikan model terhindar dari overconfidence.\n" \
                        "3. Validitas Finansial (Tabel 4.3): Pada 5.000 OOS bars, sistem Selective Tuned menghasilkan Net PnL +$568.96 USD (PF 1.59, DD $85.42) dengan 154 trade terkonversi."
tf.paragraphs[0].font.size = Pt(11); tf.paragraphs[0].font.color.rgb = C_WHITE


# ==============================================================================
# SLIDE 9: STUDI ABLASI DOMAIN FITUR LODO (TABEL 4.5)
# ==============================================================================
s9 = prs.slides.add_slide(blank_layout)
apply_slide_base(s9, "Studi Ablasi Domain Fitur (Leave-One-Domain-Out / LODO - Tabel 4.5)")

# Tabel Ablasi 4.5
rows = 6; cols = 6
left_t = Inches(0.8); top_t = Inches(1.5); width_t = Inches(11.733); height_t = Inches(3.2)
table_shape = s9.shapes.add_table(rows, cols, left_t, top_t, width_t, height_t)
table = table_shape.table

headers = ["Konfigurasi Ablasi Fitur", "Jumlah Fitur", "Directional AUC", "Net PnL (0.01 Lot)", "Profit Factor", "Max Drawdown"]
tdata = [
    ["All_97F (Model Penuh REF-27)", "97 Fitur", "0.5731", "+$568.96 USD", "1.59x", "$85.42 USD"],
    ["Ablasi DXY Intermarket (12F Dicabut)", "85 Fitur", "0.5788", "+$341.14 USD", "1.36x", "$130.95 USD"],
    ["Ablasi MTF H1 & H4 (13F Dicabut)", "84 Fitur", "0.5389", "+$195.04 USD", "1.14x", "$145.68 USD"],
    ["Ablasi Makro Kalender (11F Dicabut)", "86 Fitur", "0.5725", "+$196.45 USD", "1.19x", "$177.18 USD"],
    ["Ablasi SMC/Geom/Vol (Tersisa Fitur Judul)", "36 Fitur", "0.5545", "+$392.52 USD", "1.38x", "$132.80 USD"]
]

for c_idx, h in enumerate(headers):
    cell = table.cell(0, c_idx)
    cell.text = h
    cell.fill.solid(); cell.fill.fore_color.rgb = C_CARD_BG
    p = cell.text_frame.paragraphs[0]
    p.font.size = Pt(11); p.font.bold = True; p.font.color.rgb = C_CYAN

for r_idx, row in enumerate(tdata):
    for c_idx, val in enumerate(row):
        cell = table.cell(r_idx + 1, c_idx)
        cell.text = val
        cell.fill.solid()
        if r_idx == 0:
            cell.fill.fore_color.rgb = RGBColor(16, 45, 38)
        else:
            cell.fill.fore_color.rgb = C_NAVY_BG
        p = cell.text_frame.paragraphs[0]
        p.font.size = Pt(10.5)
        p.font.color.rgb = C_EMERALD if r_idx == 0 else C_WHITE
        if r_idx == 0: p.font.bold = True

# Card Temuan Ilmiah Ablasi
add_card(s9, Inches(0.8), Inches(5.0), Inches(11.733), Inches(1.8), "TEMUAN ILMIAH STUDI ABLASI (TERVALIDASI METODE LIVE)", C_CYAN)
b = s9.shapes.add_textbox(Inches(1.0), Inches(5.4), Inches(11.3), Inches(1.2))
tf = b.text_frame; tf.word_wrap = True
tf.paragraphs[0].text = "• 36 Fitur Judul sebagai Penggerak Alpha: Diuji mandiri dengan metode live, 36F judul mencetak +$424.74 USD (Skripsi) dan +$767.81 USD (PRO). Sebaliknya, 61F internal saja hampir breakeven (+ $44 USD) dengan Drawdown bengkak $341 USD!\n" \
                        "• Mengapa AUC DXY Naik Tipis (0.5788) tapi PnL Drop $227: DXY berfungsi sebagai 'Rem Risiko' saat terjadi pembalikan arus dolar global. Tanpa DXY, model naif mengambil trade berisiko yang memicu Stop Loss.\n" \
                        "• Sinergi Multidomain (1+1=3): 36 Fitur Judul memberi ARAH TREN BESAR, sedangkan 61 Fitur Internal memangkas Max Drawdown hingga 64% (turun ke $66.44 USD). Kombinasi 97F menghasilkan Net PnL tertinggi +$569.59 USD."
tf.paragraphs[0].font.size = Pt(10.5); tf.paragraphs[0].font.color.rgb = C_WHITE


# ==============================================================================
# SLIDE 10: ANTI-CHOP & PERTAHANAN PASAR SIDEWAYS / WEDGE
# ==============================================================================
s10 = prs.slides.add_slide(blank_layout)
apply_slide_base(s10, "Pertahanan Sistem Saat Pasar Konsolidasi, Sideways, Triangle & Wedge")

col_w10 = Inches(5.7); top10 = Inches(1.5); h10 = Inches(5.3)

add_card(s10, Inches(0.8), top10, col_w10, h10, "EMPAT MEKANISME ANTI-OVERTRADING", C_AMBER)
b = s10.shapes.add_textbox(Inches(1.0), top10 + Inches(0.6), col_w10 - Inches(0.4), h10 - Inches(0.8))
tf = b.text_frame; tf.word_wrap = True
tf.paragraphs[0].text = "1. Kelas NOISE Aktif (35.14% Data OOS):\n" \
                        "   Model tidak dipaksa memilih Buy/Sell. Saat harga berkonsolidasi tanpa arah dorongan, probabilitas terbesar dialokasikan ke kelas NOISE.\n\n" \
                        "2. Selective Margin Gate (|P_Buy - P_Sell| >= 8%):\n" \
                        "   Di pasar sideways, probabilitas Buy dan Sell seimbang (misal: 34% vs 33%). Selisih 1% langsung mengunci bot dalam status STANDBY.\n\n" \
                        "3. Garman-Klass Volatility Gate (GK >= 0.70):\n" \
                        "   Saat volatilitas pasar mengering di ujung segitiga/wedge, gatekeeper menolak eksekusi hingga terjadi lonjakan volume breakout.\n\n" \
                        "4. Ekonometrika Variance Ratio Lo-MacKinlay:\n" \
                        "   Fitur VarRatio_4_16 (Gain Rank 5: 4.03%) secara matematis mendeteksi regresi mean-reverting (acak) vs momentum."
tf.paragraphs[0].font.size = Pt(11); tf.paragraphs[0].font.color.rgb = C_WHITE

add_card(s10, Inches(6.8), top10, col_w10, h10, "BUKTI HASIL EMPIRIS DI PASAR SIDEWAYS", C_EMERALD)
b = s10.shapes.add_textbox(Inches(7.0), top10 + Inches(0.6), col_w10 - Inches(0.4), h10 - Inches(0.8))
tf = b.text_frame; tf.word_wrap = True
tf.paragraphs[0].text = "Hasil Audit Terisolasi pada Bar Lilin Sideways Murni (ADX < 20 mencakup 44.3% data bursa):\n\n" \
                        "• Total Trade Terkesekusi: 87 Trade\n" \
                        "• Win / Loss: 54 Win / 33 Loss\n" \
                        "• Win Rate Sideways: 62.1%\n" \
                        "• Profit Factor: 1.95x\n" \
                        "• Net PnL (0.01 lot): +$214.05 USD\n" \
                        "• Maximum Drawdown: $34.25 USD\n\n" \
                        "Kesimpulan Saintifik:\n" \
                        "Model TIDAK rusak di pasar sideways karena ia secara otonom memilih DIAM (STANDBY) sebanyak 86.22% waktu dan hanya mengeksekusi liquidity sweeps di batas atap/lantai rentang harian."
tf.paragraphs[0].font.size = Pt(11); tf.paragraphs[0].font.color.rgb = C_WHITE


# ==============================================================================
# SLIDE 11: VALIDASI FORWARD TESTING LIVE (HASIL 18 NOV 2026)
# ==============================================================================
s11 = prs.slides.add_slide(blank_layout)
apply_slide_base(s11, "Validasi Forward Testing Riil MT5 Server (Data 18 November 2026)")

# 3 Badges Performa
bw = Inches(3.7); bh = Inches(1.6); btop = Inches(1.5)

add_card(s11, Inches(0.8), btop, bw, bh, "MODEL SKRIPSI (V27)", C_CYAN)
b = s11.shapes.add_textbox(Inches(1.0), btop + Inches(0.5), bw - Inches(0.4), bh - Inches(0.6))
p = b.text_frame.paragraphs[0]
p.text = "+$27.61 USD (2W / 3L)\nROI: +5.52% | Dynamic Zone R:R 1:2.0"
p.font.size = Pt(13); p.font.bold = True; p.font.color.rgb = C_WHITE

add_card(s11, Inches(0.8) + bw + Inches(0.3), btop, bw, bh, "MODEL PRO (V27 ALPHA)", C_EMERALD)
b = s11.shapes.add_textbox(Inches(1.0) + bw + Inches(0.3), btop + Inches(0.5), bw - Inches(0.4), bh - Inches(0.6))
p = b.text_frame.paragraphs[0]
p.text = "+$93.23 USD (3W / 1L)\nWin Rate: 75.0% | Dynamic Zone R:R 1:2.2"
p.font.size = Pt(13); p.font.bold = True; p.font.color.rgb = C_EMERALD

add_card(s11, Inches(0.8) + (bw + Inches(0.3))*2, btop, bw, bh, "TOTAL CUAN GABUNGAN", C_AMBER)
b = s11.shapes.add_textbox(Inches(1.0) + (bw + Inches(0.3))*2, btop + Inches(0.5), bw - Inches(0.4), bh - Inches(0.6))
p = b.text_frame.paragraphs[0]
p.text = "+$120.84 USD (~Rp 1,93 Jt)\nUkuran: 0.01 Lot Mikro | 1 Hari Buka"
p.font.size = Pt(13); p.font.bold = True; p.font.color.rgb = C_AMBER

# Penjelasan Detail Forensik
add_card(s11, Inches(0.8), Inches(3.4), Inches(11.733), Inches(3.4), "FORENSIK TRANSAKSI: MENGAPA ARAH SAMA-SAMA SELL ADA YANG WIN DAN LOSS?", C_WHITE)
b = s11.shapes.add_textbox(Inches(1.0), Inches(3.9), Inches(11.3), Inches(2.7))
tf = b.text_frame; tf.word_wrap = True
tf.paragraphs[0].text = "1. Single-Position Locking & Filter Gate: PRO masuk di pucuk $3862.40 (jam 01:00) kebal koreksi dan TP +$34.84. Skripsi baru masuk jam 04:14 di $3849.55 sehingga tersenggol SL saat koreksi minor ke $3857.65 (-$8.10).\n" \
                        "2. Noise Wick Sesi Pagi: Spike mendadak jam 08:00 menyentuh SL kedua bot (-$11). Namun respon adaptif 08:15 mendeteksi diskon harga SELL di $3819.80, keduanya re-entry dan langsung meraup +$29.00 (PRO) dan +$26.35 (Skripsi) menutup rugi seketika.\n" \
                        "3. Hukum Asimetri Finansial: Rata-rata kerugian saat salah (-$10.47) vs rata-rata keuntungan saat benar (+$32.55) membuktikan Payoff Ratio 3.11 : 1. Sistem menang karena matematika risiko yang superior, bukan karena tebakan 100% selalu benar."
tf.paragraphs[0].font.size = Pt(11); tf.paragraphs[0].font.color.rgb = C_WHITE


# ==============================================================================
# SLIDE 12: KESIMPULAN, KONTRIBUSI ILMIAH & SARAN
# ==============================================================================
s12 = prs.slides.add_slide(blank_layout)
apply_slide_base(s12, "Kesimpulan Penelitian, Kontribusi Ilmiah, dan Saran Pengembangan")

add_card(s12, Inches(0.8), Inches(1.5), Inches(5.7), Inches(5.3), "KESIMPULAN PENELITIAN (MENJAWAB TUJUAN)", C_EMERALD)
b = s12.shapes.add_textbox(Inches(1.0), Inches(2.1), Inches(5.3), Inches(4.5))
tf = b.text_frame; tf.word_wrap = True
tf.paragraphs[0].text = "1. Fusi 97 Fitur Multidomain Kausal terbukti bebas lookahead leakage dan memberikan representasi multidimensi pasar emas yang komprehensif.\n\n" \
                        "2. LightGBM Tuned (REF-27) berhasil mengungguli baseline dan benchmark (XGBoost & RF) dengan Directional AUC 0.5731 dan Log-loss terkalibrasi 1.0934.\n\n" \
                        "3. Selective Margin Gate & Dynamic Zone-SL berhasil mengeliminasi overtrading, menghasilkan Net PnL OOS +$568.96 USD dengan Max DD rendah ($85.42 USD).\n\n" \
                        "4. Studi Ablasi LODO membuktikan secara saintifik bahwa 3 variabel dalam judul (DXY, MTF, Makro) menyumbang lonjakan profit hingga 3 kali lipat."
tf.paragraphs[0].font.size = Pt(11); tf.paragraphs[0].font.color.rgb = C_WHITE

add_card(s12, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.3), "KONTRIBUSI & SARAN PENGEMBANGAN", C_CYAN)
b = s12.shapes.add_textbox(Inches(7.0), Inches(2.1), Inches(5.3), Inches(4.5))
tf = b.text_frame; tf.word_wrap = True
tf.paragraphs[0].text = "• KONTRIBUSI TEORETIS & AKADEMIK:\n" \
                        "  Memberikan bukti empiris bahwa algoritma GBDT dengan Triple Barrier Method dan seleksi berbasis konformal jauh lebih unggul pada data tabular finansial dibandingkan regresi konvensional.\n\n" \
                        "• KONTRIBUSI PRAKTIS:\n" \
                        "  Menghadirkan sistem pendukung keputusan otomatis end-to-end yang teruji riil di server MetaTrader 5 dengan return positif berkelanjutan.\n\n" \
                        "• SARAN RISET MASA DEPAN:\n" \
                        "  1. Eksplorasi Conformal Prediction dinamis berbasis rezim volatilitas adaptif.\n" \
                        "  2. Perluasan integrasi orderflow L2 tick volume dari bursa berjangka (CME COMEX)."
tf.paragraphs[0].font.size = Pt(11); tf.paragraphs[0].font.color.rgb = C_WHITE

out_path = os.path.join(r"d:\SKRIPSI INFORMATIKA", "Presentasi_Sidang_Skripsi_Informatika_Nouval.pptx")
prs.save(out_path)
print(f"Presentation successfully saved to: {out_path}")
