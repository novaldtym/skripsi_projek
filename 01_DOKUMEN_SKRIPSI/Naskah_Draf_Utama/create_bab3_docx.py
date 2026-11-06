# -*- coding: utf-8 -*-
"""
Script Generator Dokumen Word & Markdown BAB III SKRIPSI
Judul: Penerapan Algoritma LightGBM untuk Prediksi Probabilitas Arah Harga XAUUSD
       Berbasis Multi-Timeframe, Indeks Dolar AS (DXY), dan Makroekonomi
Penyusun: Nouval Ditya Maheswara (NIM: 123230165)
Program Studi Informatika, FTI, UPN "Veteran" Yogyakarta
Standar Tipografi: IEEE/UPNVY (Margin 4-4-3-3, TNR 12pt, Spasi 1.5, Justified)
"""

import os
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def set_cell_shading(cell, color_hex):
    shading_elm = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading_elm)

def create_bab3_document():
    doc = docx.Document()
    
    # 1. Konfigurasi Margin Halaman UPNVY (Top 4cm, Left 4cm, Bottom 3cm, Right 3cm)
    for section in doc.sections:
        section.top_margin = Inches(1.57)      # 4.0 cm
        section.left_margin = Inches(1.57)     # 4.0 cm
        section.bottom_margin = Inches(1.18)   # 3.0 cm
        section.right_margin = Inches(1.18)    # 3.0 cm

    # Konfigurasi Normal Style
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Times New Roman'
    normal_style.font.size = Pt(12)
    normal_style.font.color.rgb = RGBColor(0, 0, 0)
    normal_style.paragraph_format.line_spacing = 1.5
    normal_style.paragraph_format.space_after = Pt(4)
    normal_style.paragraph_format.space_before = Pt(0)

    def add_title(text):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(18)
        p.paragraph_format.line_spacing = 1.5
        run = p.add_run(text)
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(14)
        return p

    def add_heading_1(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.left_indent = Inches(0)
        run = p.add_run(text)
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        return p

    def add_heading_2(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.left_indent = Inches(0)
        run = p.add_run(text)
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        return p

    def add_heading_3(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.left_indent = Inches(0)
        run = p.add_run(text)
        run.bold = True
        run.font.italic = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        return p

    def add_body_p(text):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.first_line_indent = Inches(0.39) # 1.0 cm indent
        run = p.add_run(text)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        return p

    def add_list_item(num_str, text):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.left_indent = Inches(0.39)
        p.paragraph_format.first_line_indent = Inches(-0.25)
        run_num = p.add_run(num_str + " ")
        run_num.bold = True
        run_num.font.name = 'Times New Roman'
        run_num.font.size = Pt(12)
        run_txt = p.add_run(text)
        run_txt.font.name = 'Times New Roman'
        run_txt.font.size = Pt(12)
        return p

    # =========================================================================
    # JUDUL BAB
    # =========================================================================
    add_title("BAB III\nMETODE PENELITIAN")

    # =========================================================================
    # 3.1 KERANGKA KERJA PENELITIAN
    # =========================================================================
    add_heading_1("3.1 Kerangka Kerja Penelitian")
    add_body_p(
        "Penelitian ini dilaksanakan dengan mengadopsi kerangka kerja standar industri Cross-Industry Standard Process for Data Mining "
        "(CRISP-DM) yang diadaptasi secara khusus untuk domain komputasi finansial dan sistem perdagangan algoritmik kausal (Algorithmic Trading). "
        "Kerangka kerja ini membagi alur penelitian ke dalam enam fase terstruktur dan berurutan secara ilmiah:"
    )
    add_list_item(
        "1. Fase Pemahaman Domain dan Formulasi Masalah (Business & Domain Understanding):",
        "Menganalisis karakteristik mikrostruktur pasar emas XAUUSD, mengidentifikasi kelemahan analisis teknikal konvensional, merumuskan batas horizon "
        "prediksi diskrit 75 menit (T+5), serta mendefinisikan arsitektur Tiga Layer Sistem guna memisahkan inferensi machine learning dari manajemen risiko finansial."
    )
    add_list_item(
        "2. Fase Pemahaman dan Pengumpulan Data (Data Understanding & Collection):",
        "Mengumpulkan data sekunder deret waktu historis tick-level dan candle-level melalui antarmuka API MetaTrader 5 untuk instrumen XAUUSD "
        "(timeframe M15, H1, H4) dan Indeks Dolar AS (DXY M15), serta memetakan jadwal peristiwa makroekonomi global (NFP, CPI, FOMC)."
    )
    add_list_item(
        "3. Fase Pra-pengolahan Data dan Rekayasa Fitur (Data Preparation & Feature Engineering):",
        "Membersihkan anomali data, melakukan sinkronisasi stempel waktu lintas pasar menggunakan metode forward fill (ffill) tanpa future backfill, "
        "merekayasa 65 variabel fitur prediktif multidomain kausal berbasis boundary purging, memformulasikan target biner arah penutupan harga, "
        "dan membagi dataset secara kronologis (time-series split) menjadi data latih dan data uji out-of-sample."
    )
    add_list_item(
        "4. Fase Pemodelan dan Pelatihan Model (Modeling & Hyperparameter Tuning):",
        "Melatih model klasifikasi LightGBM dengan skema Leaf-wise Tree Growth berimbang (balanced class weights), menyetel hyperparameter defensif "
        "anti-overfitting, serta melatih model pembanding (XGBoost dan Random Forest) pada kondisi benchmark yang setara dan adil (fair evaluation)."
    )
    add_list_item(
        "5. Fase Evaluasi Statistik dan Analisis Kepentingan Fitur (Evaluation):",
        "Mengevaluasi kinerja diskriminatif model pada data uji out-of-sample menggunakan metrik klasifikasi statistik (ROC-AUC, Log Loss, Brier Score, "
        "Precision, Recall, F1-Score), menganalisis kurva ambang keyakinan selektif (selective thresholding), serta menghitung atribusi kontribusi fitur "
        "berdasarkan Normalized Relative Feature Gain."
    )
    add_list_item(
        "6. Fase Penerapan dan Pengujian Pasar Riil (Deployment & Live Forward Testing):",
        "Mengintegrasikan model terbaik yang telah dibekukan (v5.2 Frozen Protocol) ke dalam skrip eksekusi bot MetaTrader 5 API pada akun terstandardisasi "
        "$500.00 USD, mencatat data primer log transaksi operasional secara real-time, menguji mekanisme Dynamic Risk Policy, dan mengevaluasi kinerja finansial riil."
    )

    # =========================================================================
    # 3.2 PENGUMPULAN DATA
    # =========================================================================
    add_heading_1("3.2 Pengumpulan Data (Data Collection)")
    add_body_p(
        "Data yang digunakan dalam penelitian ini terdiri atas dua kategori utama: data sekunder deret waktu historis untuk pelatihan/validasi model "
        "dan data sekunder kalender makroekonomi untuk rekayasa fitur proksi siklus."
    )
    
    add_heading_2("3.2.1 Instrumen dan Sumber Data Deret Waktu Finansial")
    add_body_p(
        "Data deret waktu finansial dihimpun secara otomatis melalui terminal perdagangan MetaTrader 5 (MT5) yang terhubung ke server broker teregulasi "
        "menggunakan modul resmi Python MetaTrader5. Karakteristik dataset historis mentah yang dikumpulkan mencakup:"
    )
    add_list_item(
        "1. XAUUSD Timeframe M15 (Primary Operational Timeframe):",
        "Sebanyak 50.000 candle bar M15 (mencakup rentang waktu sekitar 24 bulan perdagangan aktif / 2 tahun kalender penuh dari kuartal 2024 hingga 2026). "
        "Setiap bar candle memuat atribut Open, High, Low, Close, Tick Volume, Spread, dan Unix Timestamp."
    )
    add_list_item(
        "2. XAUUSD Timeframe H1 & H4 (Multi-Timeframe Macro Context):",
        "Sebanyak 10.000 candle bar H1 dan 5.000 candle bar H4 yang ditarik secara sinkron untuk mengekstraksi jangkar tren jangka panjang (EMA 50 dan EMA 200)."
    )
    add_list_item(
        "3. Indeks Dolar Amerika Serikat / DXY M15 (Intermarket Currency Transmission):",
        "Sebanyak 50.000 candle bar M15 instrumen Indeks Dolar AS (DXY) yang tersinkronisasi sempurna pada zona waktu server broker yang sama."
    )

    add_heading_2("3.2.2 Proksi Kalender Siklus Makroekonomi (Calendar-Based Macro-Event Proxy)")
    add_body_p(
        "Untuk mencegah bias kebocoran angka aktual saat pelatihan model (Layer A), informasi berita makroekonomi tidak diinputkan sebagai angka deviasi konsensus, "
        "melainkan diklasifikasikan sebagai Calendar-Based Macro-Event Proxy (proksi berbasis jadwal penanggalan kalender):"
    )
    add_list_item(
        "1. Is_NFP_Week (Pekan Non-Farm Payrolls):",
        "Bernilai 1 jika tanggal lilin berada di antara tanggal 1 hingga 7 pada bulan bersangkutan dan hari lilin berada di antara hari Senin hingga Jumat pertama."
    )
    add_list_item(
        "2. Is_CPI_Day (Hari Rilis Indeks Harga Konsumen):",
        "Bernilai 1 jika tanggal lilin berada di antara tanggal 10 hingga 15 setiap bulannya pada hari kerja aktif."
    )
    add_list_item(
        "3. Is_FOMC_Week (Pekan Rapat Kebijakan The Fed):",
        "Bernilai 1 jika tanggal lilin berada pada pekan ketiga setiap bulan berjalan."
    )

    # =========================================================================
    # 3.3 PRA-PENGOLAHAN DATA & PENYELARASAN WAKTU
    # =========================================================================
    add_heading_1("3.3 Pra-pengolahan Data dan Penyelarasan Waktu (Data Preprocessing & Synchronization)")
    add_body_p(
        "Data finansial dari berbagai sumber instrumen (XAUUSD dan DXY) memiliki jam operasional yang tidak selalu identik secara mutlak, "
        "terutama saat pembukaan sesi awal pekan atau saat terjadi pemeliharaan server broker (rollover). Oleh karena itu, tahapan pra-pengolahan data "
        "dilakukan dengan protokol kebersihan temporal yang ketat:"
    )
    add_list_item(
        "1. Penanganan Nilai Hilang (Missing Values) & Penyelarasan Temporal Kausal:",
        "Dataset XAUUSD M15 ditetapkan sebagai indeks acuan utama (primary reference index). Data DXY diselaraskan ke indeks waktu XAUUSD menggunakan metode "
        "forward fill (ffill) kausal. Nilai DXY pada waktu t hanya diisi oleh nilai penutupan terakhir yang telah tersedia di masa lalu, tanpa melakukan backward fill (bfill) "
        "yang dapat memicu kebocoran data masa depan."
    )
    add_list_item(
        "2. Pembagian Dataset Secara Kronologis (Chronological Time-Series Split):",
        "Dataset bersih hasil rekayasa fitur dibagi secara berurutan waktu (tanpa pengacakan masa depan / no future shuffling) dengan proporsi 80 : 20:\n"
        "- Data Latih (Training Set ~80%): Digunakan untuk pelatihan algoritma dan optimasi pohon keputusan (~40.000 candle bar M15).\n"
        "- Data Uji Independen (Out-of-Sample Test Set ~20%): Digunakan untuk validasi murni performa generalisasi model pada data yang belum pernah dilihat (~10.000 candle bar M15)."
    )

    # =========================================================================
    # 3.4 REKAYASA FITUR MULTIDOMAIN (MASTER 65 FITUR)
    # =========================================================================
    add_heading_1("3.4 Rekayasa Fitur Multidomain (Feature Engineering - Master 65 Fitur Kanonikal v5.2)")
    add_body_p(
        "Penelitian ini merancang arsitektur rekayasa fitur terpadu yang memadukan 65 variabel prediktif kausal dari 9 kelompok domain pasar yang heterogen. "
        "Seluruh fitur dirancang berbasis boundary purging yang menjamin 100% ketiadaan lookahead bias. Tabel 3.1 menyajikan Master Daftar 65 Fitur Kanonikal "
        "lengkap beserta formulasi matematis dan mekanisme kausalitasnya."
    )

    # TABEL 3.1 MASTER 65 FITUR
    p_t31 = doc.add_paragraph()
    p_t31.paragraph_format.space_before = Pt(8)
    p_t31.paragraph_format.space_after = Pt(3)
    r_t31 = p_t31.add_run("Tabel 3.1 Master 65 Fitur Kanonikal Multidomain (v5.2 Frozen Protocol) Bebas Lookahead Bias")
    r_t31.bold = True
    r_t31.font.name = 'Times New Roman'
    r_t31.font.size = Pt(10)

    # 65 Fitur Table
    feats_data = [
        ["No", "Nama Fitur", "Domain / Kelompok", "Formulasi Matematis", "Mekanisme Proteksi Kausal"],
        # 1-3
        ["1", "Body_Ratio", "Geometri Candlestick", "|Close - Open| / (High - Low + 1e-6)", "Dihitung setelah candle t ditutup sempurna"],
        ["2", "Lower_Wick_Ratio", "Geometri Candlestick", "(min(Open, Close) - Low) / (High - Low + 1e-6)", "Kausal murni bar t"],
        ["3", "Upper_Wick_Ratio", "Geometri Candlestick", "(High - max(Open, Close)) / (High - Low + 1e-6)", "Kausal murni bar t"],
        # 4-15
        ["4", "FVG_Bull", "Smart Money Concepts", "I(Low_t > High_{t-2})", "Membandingkan low bar saat ini terhadap high 2 bar sebelumnya"],
        ["5", "FVG_Bear", "Smart Money Concepts", "I(High_t < Low_{t-2})", "Membandingkan high bar saat ini terhadap low 2 bar sebelumnya"],
        ["6", "Dist_Support", "Struktur Pasar SMC", "(Close_t - min(Low_{t-20:t-1})) / Close_t", "Menggunakan shift-1 rolling min 20 bar"],
        ["7", "Dist_Resistance", "Struktur Pasar SMC", "(max(High_{t-20:t-1}) - Close_t) / Close_t", "Menggunakan shift-1 rolling max 20 bar"],
        ["8", "BOS_Bull", "Struktur Pasar SMC", "I(Close_t > Swing_High_20)", "Breakout struktur puncak kausal shift-1"],
        ["9", "BOS_Bear", "Struktur Pasar SMC", "I(Close_t < Swing_Low_20)", "Breakout struktur dasar kausal shift-1"],
        ["10", "CHoCH_Bull", "Struktur Pasar SMC", "I(Close_t > Swing_High_20 and Trend_20 < 0)", "Konfirmasi pembalikan tren berlawanan"],
        ["11", "CHoCH_Bear", "Struktur Pasar SMC", "I(Close_t < Swing_Low_20 and Trend_20 > 0)", "Konfirmasi pembalikan tren berlawanan"],
        ["12", "Liquidity_Sweep_High", "Likuiditas SMC", "I(High_t > Swing_High_20 and Close_t < Swing_High_20)", "Penolakan harga atas kausal bar t"],
        ["13", "Liquidity_Sweep_Low", "Likuiditas SMC", "I(Low_t < Swing_Low_20 and Close_t > Swing_Low_20)", "Penolakan harga bawah kausal bar t"],
        ["14", "Order_Block_Bull", "Institusional SMC", "I(Bear_Candle_{t-2} and Impulsive_Bull_Bar_{t})", "Delayed confirmation t-2 sebelum ekspansi"],
        ["15", "Order_Block_Bear", "Institusional SMC", "I(Bull_Candle_{t-2} and Impulsive_Bear_Bar_{t})", "Delayed confirmation t-2 sebelum ekspansi"],
        # 16-19
        ["16", "Fibo_Pos_100", "Fibonacci Retracement", "(Close_t - Roll_Low_100) / (Roll_Range_100 + 1e-6)", "Rolling window 100 candle historis"],
        ["17", "Fibo_Dist_382", "Fibonacci Retracement", "(Close_t - Fibo_382) / Close_t", "Jarak relatif ke level rasio 38.2%"],
        ["18", "Fibo_Dist_500", "Fibonacci Retracement", "(Close_t - Fibo_500) / Close_t", "Jarak relatif ke level ekuilibrium 50.0%"],
        ["19", "Fibo_Dist_618", "Fibonacci Retracement", "(Close_t - Fibo_618) / Close_t", "Jarak relatif ke zona emas Golden Pocket 61.8%"],
        # 20-31
        ["20", "RSI_14", "Osilator Momentum", "100 - (100 / (1 + RS_{14}))", "Formula standar Wilder 14 periode"],
        ["21", "BB_Bandwidth", "Volatilitas Pasar", "(4 * std_{20}) / (SMA_{20} + 1e-9)", "Lebar pita volatilitas Bollinger Bands"],
        ["22", "BB_Pos", "Volatilitas Pasar", "(Close_t - Lower_BB) / (4 * std_{20} + 1e-6)", "Posisi harga relatif di dalam pita BB"],
        ["23", "XAU_Return_1", "Momentum Imbal Hasil", "(Close_t - Close_{t-1}) / Close_{t-1}", "Laju perubahan 1 bar M15"],
        ["24", "XAU_Return_3", "Momentum Imbal Hasil", "(Close_t - Close_{t-3}) / Close_{t-3}", "Laju perubahan 3 bar M15 (45 menit)"],
        ["25", "XAU_Return_5", "Momentum Imbal Hasil", "(Close_t - Close_{t-5}) / Close_{t-5}", "Laju perubahan 5 bar M15 (75 menit)"],
        ["26", "Consecutive_Bull", "Persistensi Tren", "Jumlah lilin hijau berurutan tanpa jeda", "Dihitung kausal bar berjalan"],
        ["27", "Consecutive_Bear", "Persistensi Tren", "Jumlah lilin merah berurutan tanpa jeda", "Dihitung kausal bar berjalan"],
        ["28", "ATR_14", "Volatilitas Fisik", "Rolling mean 14 True Range (TR)", "Formula Average True Range 14 bar"],
        ["29", "ADX_14", "Kekuatan Tren", "Average Directional Index 14 periode", "Mengukur kekuatan tren absolut tanpa arah"],
        ["30", "Volume_Ratio", "Dinamika Volume", "Tick_Volume_t / (Mean_Volume_{20} + 1e-6)", "Rasio volume terhadap rata-rata 20 bar"],
        ["31", "Swing_High_20", "Anchor Harga Ekstrem", "Rolling max(High_{t-20:t-1})", "Shift-1 batas plafon tertinggi historis"],
        # 32-37
        ["32", "Zone_A_Bounce_Bull", "Zona Spasial SMC", "I(Dist_Support <= 0.0015 and Lower_Wick >= 0.20)", "Pantulan presisi di lantai support"],
        ["33", "Zone_A_Bounce_Bear", "Zona Spasial SMC", "I(Dist_Resistance <= 0.0015 and Upper_Wick >= 0.20)", "Pantulan presisi di plafon resistensi"],
        ["34", "Zone_B_Prox_Bull", "Zona Spasial SMC", "I(Dist_Support <= 0.0040 and Lower_Wick >= 0.18)", "Kedekatan proksimal zona demand"],
        ["35", "Zone_B_Prox_Bear", "Zona Spasial SMC", "I(Dist_Resistance <= 0.0040 and Upper_Wick >= 0.18)", "Kedekatan proksimal zona supply"],
        ["36", "Zone_Clearance_Safe_Bull", "Ruang Gerak Spasial", "I(Dist_Resistance >= 0.0018)", "Ruang aman ke resistensi atas >= 18 pip"],
        ["37", "Zone_Clearance_Safe_Bear", "Ruang Gerak Spasial", "I(Dist_Support >= 0.0018)", "Ruang aman ke support bawah >= 18 pip"],
        # 38-43
        ["38", "EMA_9_Cross_26_Bull", "Ribbon Dinamis M15", "I(EMA_{9} > EMA_{26})", "Status persilangan pita EMA 9 dan EMA 26"],
        ["39", "Dist_EMA9_M15", "Ribbon Dinamis M15", "(Close_t - EMA_{9}) / Close_t", "Deviasi harga relatif terhadap EMA 9"],
        ["40", "Dist_EMA26_M15", "Ribbon Dinamis M15", "(Close_t - EMA_{26}) / Close_t", "Deviasi harga relatif terhadap EMA 26"],
        ["41", "Spread_EMA_9_26", "Ribbon Dinamis M15", "(EMA_{9} - EMA_{26}) / Close_t", "Keregangan pita indikator momentum"],
        ["42", "Pullback_EMA_Bull", "Ribbon Dinamis M15", "I(EMA_Cross=1 and Low <= EMA9 and Close > EMA9)", "Pantulan pullback terkonfirmasi saat tren naik"],
        ["43", "Pullback_EMA_Bear", "Ribbon Dinamis M15", "I(EMA_Cross=0 and High >= EMA9 and Close < EMA9)", "Pantulan pullback terkonfirmasi saat tren turun"],
        # 44-56
        ["44", "DXY_Return_1", "Intermarket DXY", "Laju perubahan return 1 bar DXY", "Disinkronkan via forward fill kausal"],
        ["45", "DXY_Return_3", "Intermarket DXY", "Laju perubahan return 3 bar DXY", "Disinkronkan via forward fill kausal"],
        ["46", "DXY_Trend", "Intermarket DXY", "I(DXY_Close > Rolling_Mean_20(DXY))", "Arah tren makro Dolar AS"],
        ["47", "XAU_DXY_Ratio", "Intermarket Rasio", "XAU_Close / (DXY_Close + 1e-6)", "Rasio kekuatan komparatif Emas vs Dolar"],
        ["48", "XAU_DXY_Ratio_Return", "Intermarket Rasio", "Pct_change_3(XAU_DXY_Ratio)", "Momentum perubahan rasio intermarket"],
        ["49", "DXY_Dist_Resistance", "Struktur DXY POI", "(DXY_Swing_High_20 - DXY_Close) / DXY_Close", "Jarak Dolar ke benteng resistensi DXY"],
        ["50", "DXY_Dist_Support", "Struktur DXY POI", "(DXY_Close - DXY_Swing_Low_20) / DXY_Close", "Jarak Dolar ke lantai support DXY"],
        ["51", "DXY_At_Supply_POI", "Struktur DXY POI", "I(DXY_Dist_Resistance <= 0.0010)", "Dolar membentur benteng supply (Bullish Emas)"],
        ["52", "DXY_At_Demand_POI", "Struktur DXY POI", "I(DXY_Dist_Support <= 0.0010)", "Dolar menyentuh lantai demand (Bearish Emas)"],
        ["53", "DXY_RSI_14", "Osilator DXY", "RSI 14 periode dari Indeks Dolar", "Kondisi jenuh beli/jual Indeks Dolar"],
        ["54", "DXY_BOS_Bull", "Struktur DXY POI", "I(DXY_Close > DXY_Swing_High_20)", "Penembusan struktur bullish DXY"],
        ["55", "DXY_BOS_Bear", "Struktur DXY POI", "I(DXY_Close < DXY_Swing_Low_20)", "Penembusan struktur bearish DXY"],
        ["56", "SMT_Divergence_Bull", "Smart Money Tool", "I(XAU_Low < Min_Low_10 and DXY_High <= Max_High_10)", "Manipulasi divergensi bandar (Sinyal Beli)"],
        # 57-62
        ["57", "SMT_Divergence_Bear", "Smart Money Tool", "I(XAU_High > Max_High_10 and DXY_Low >= Min_Low_10)", "Manipulasi divergensi bandar (Sinyal Jual)"],
        ["58", "Trend_H1_Bull", "Multi-Timeframe H1", "I(Close_{H1, t-1} > EMA_{50, H1})", "Shift-1 candle H1 tertutup sempurna"],
        ["59", "Trend_H1_Strong", "Multi-Timeframe H1", "I(EMA_{50, H1} > EMA_{200, H1})", "Golden cross tren mayor 1 jam"],
        ["60", "H1_Dist_EMA50", "Multi-Timeframe H1", "(Close_{H1, t-1} - EMA_{50, H1}) / Close_{H1, t-1}", "Deviasi harga 1 jam terhadap EMA 50"],
        ["61", "Trend_H4_Bull", "Multi-Timeframe H4", "I(Close_{H4, t-1} > EMA_{50, H4})", "Shift-1 candle H4 tertutup sempurna"],
        ["62", "Trend_H4_Strong", "Multi-Timeframe H4", "I(EMA_{50, H4} > EMA_{200, H4})", "Golden cross tren mayor harian 4 jam"],
        # 63-65
        ["63", "H4_Dist_EMA50", "Multi-Timeframe H4", "(Close_{H4, t-1} - EMA_{50, H4}) / Close_{H4, t-1}", "Deviasi harga 4 jam terhadap EMA 50"],
        ["64", "Is_NFP_Week", "Proksi Kalender Makro", "I(Day <= 7 and Weekday <= 4)", "Pekan rilis data ketenagakerjaan AS"],
        ["65", "Is_CPI_Day", "Proksi Kalender Makro", "I(10 <= Day <= 15)", "Hari rilis inflasi konsumen AS (CPI)"]
    ]

    t31 = doc.add_table(rows=len(feats_data), cols=5)
    t31.alignment = WD_TABLE_ALIGNMENT.CENTER
    t31.autofit = False

    col_widths_31 = [Inches(0.4), Inches(1.5), Inches(1.3), Inches(2.2), Inches(1.6)]
    for r_idx, row in enumerate(t31.rows):
        is_hdr = (r_idx == 0)
        for c_idx, cell in enumerate(row.cells):
            cell.width = col_widths_31[c_idx]
            cell.text = feats_data[r_idx][c_idx]
            set_cell_margins(cell, top=40, bottom=40, left=60, right=60)
            p_c = cell.paragraphs[0]
            p_c.alignment = WD_ALIGN_PARAGRAPH.CENTER if (is_hdr or c_idx == 0) else WD_ALIGN_PARAGRAPH.LEFT
            p_c.paragraph_format.line_spacing = 1.0
            p_c.paragraph_format.space_before = Pt(1)
            p_c.paragraph_format.space_after = Pt(1)
            for r in p_c.runs:
                r.font.name = 'Times New Roman'
                r.font.size = Pt(8.5)
                if is_hdr:
                    r.bold = True
                    r.font.size = Pt(9)
            if is_hdr:
                set_cell_shading(cell, "EAECEE")
            elif r_idx % 2 == 1:
                set_cell_shading(cell, "F8F9F9")

    # =========================================================================
    # 3.5 FORMULASI TARGET PREDIKSI
    # =========================================================================
    add_heading_1("3.5 Formulasi Target Prediksi (Labeling Formulation)")
    add_body_p(
        "Target prediksi didefinisikan secara baku sebagai klasifikasi biner arah penutupan harga pada horizon waktu terstandardisasi 75 menit "
        "(ekuivalen 5 candle bar M15 / T+5). Pembentukan label dilakukan secara deterministik murni berdasarkan data historis harga penutupan pasar:"
    )
    add_body_p(
        "$$Y_t = \\begin{cases} 1, & \\text{jika } Close_{t+5} > Close_t \\\\ 0, & \\text{jika } Close_{t+5} \\le Close_t \\end{cases}$$"
    )
    add_body_p(
        "Dalam implementasi kode Python, pembentukan kolom label dieksekusi dengan pergeseran temporal kausal:"
    )
    add_body_p(
        "df['Target_Dir'] = (df['close'].shift(-5) > df['close']).astype(int)"
    )
    add_body_p(
        "Label bernilai 1 merepresentasikan terjadinya apresiasi harga (arah naik / Bullish) pada penutupan 75 menit ke depan, "
        "sedangkan label 0 merepresentasikan depresiasi atau stagnansi harga (arah turun / Bearish). Nilai masa depan Close_{t+5} ini "
        "murni digunakan sebagai variabel dependen (ground truth) saat pelatihan model dan dilarang keras merembes ke dalam matriks fitur X_t."
    )

    # =========================================================================
    # 3.6 PEMODELAN DAN PELATIHAN MACHINE LEARNING
    # =========================================================================
    add_heading_1("3.6 Pemodelan dan Pelatihan Machine Learning (Modeling & Tuning)")
    add_body_p(
        "Model klasifikasi utama yang dibangun adalah Light Gradient Boosting Machine (LightGBM). Guna membuktikan keunggulan komparatifnya "
        "secara objektif, dibangun pula dua model pembanding berbasis pohon lainnya: Extreme Gradient Boosting (XGBoost) dan Random Forest (RF)."
    )

    add_heading_2("3.6.1 Arsitektur Model Utama LightGBM dan Regularisasi Defensif")
    add_body_p(
        "Mengingat karakteristik deret waktu finansial yang sarat derau, pelatihan LightGBM tidak menggunakan parameter bawaan (default), "
        "melainkan menerapkan konfigurasi hyperparameter defensif yang dibatasi secara ketat guna mencegah overfitting:"
    )
    add_list_item("1. n_estimators = 800:", "Jumlah pohon boosting maksimal untuk menjamin konvergensi loss.")
    add_list_item("2. learning_rate = 0.015:", "Laju pembelajaran konservatif untuk transisi bobot yang stabil.")
    add_list_item("3. max_depth = 5:", "Kedalaman pohon dibatasi maksimal 5 tingkat guna mencegah pembentukan pohon yang terlalu spesifik.")
    add_list_item("4. num_leaves = 24:", "Jumlah daun dibatasi jauh di bawah batas teoritis (2^5 = 32) untuk menekan memorisasi derau lokal.")
    add_list_item("5. min_child_samples = 50:", "Setiap daun wajib memuat sekurang-kurangnya 50 sampel data sebelum diizinkan membelah.")
    add_list_item("6. subsample = 0.8 & colsample_bytree = 0.8:", "Mengaktifkan row bagging dan feature bagging 80% per iterasi.")
    add_list_item("7. reg_alpha = 0.1 & reg_lambda = 1.0:", "Penalti regularisasi L1 dan L2 untuk meredam bobot daun ekstrem.")
    add_list_item("8. class_weight = 'balanced':", "Pembobotan otomatis untuk menjaga keseimbangan sensitivitas prediksi kelas 0 dan 1.")

    add_heading_2("3.6.2 Model Pembanding (Benchmark Models)")
    add_body_p(
        "Model pembanding dilatih pada dataset yang identik dengan protokol evaluasi yang setara:"
    )
    add_list_item("1. XGBoost Classifier:", "Dikonfigurasi dengan n_estimators=600, max_depth=5, learning_rate=0.02, subsample=0.8, colsample_bytree=0.8, reg_alpha=0.1, reg_lambda=1.0.")
    add_list_item("2. Random Forest Classifier:", "Dikonfigurasi dengan n_estimators=500, max_depth=8, min_samples_split=50, min_samples_leaf=25, max_features='sqrt', bootstrap=True.")

    add_heading_2("3.6.3 Protokol Pembekuan Model (v5.2 Model Protocol Freeze)")
    add_body_p(
        "Setelah proses validasi pada data latih dan validasi selesai, bobot model LightGBM terbaik diekspor ke dalam berkas biner serialisasi joblib "
        "('model_lightgbm_xauusd_m15_v52.pkl'). Model ini secara resmi dibekukan (Model Protocol Freeze): tidak ada retraining adaptif dinamis, "
        "tidak ada perubahan parameter secara live, dan tidak ada continuous learning selama pengujian forward testing pasar riil berjalan. "
        "Hal ini menjamin integritas pembuktian ilmiah bahwa model yang diuji di pasar riil adalah artefak yang konsisten dan dapat direplikasi."
    )

    # =========================================================================
    # 3.7 PERANCANGAN ARSITEKTUR TIGA LAYER SISTEM
    # =========================================================================
    add_heading_1("3.7 Perancangan Arsitektur Tiga Layer Sistem (System Architecture Design)")
    add_body_p(
        "Untuk mencegah kerancuan metodologis antara kecerdasan inferensi machine learning dan kebijakan eksekusi risiko finansial, "
        "penelitian ini merancang sistem perdagangan ke dalam arsitektur Tiga Layer Sistem (Three-Layer Decoupled Architecture):"
    )

    add_heading_2("3.7.1 Layer A: Machine Learning Core (Lapisan Inferensi AI Kausal)")
    add_body_p(
        "Layer A beroperasi murni sebagai mesin inferensi komputasi cerdas. Setiap kali candle M15 ditutup sempurna, Layer A menarik data candle terbaru, "
        "mengekstrak 65 fitur kanonikal, dan menghitung estimasi probabilitas arah pergerakan harga pada horizon 75 menit: P(Up) = P(Y_t=1 | X_t) "
        "dan P(Down) = 1 - P(Up). Layer A tidak memiliki hak untuk mengeksekusi order perdagangan atau menentukan ukuran lot."
    )

    add_heading_2("3.7.2 Layer B: Selective Confidence & Safety Gate (Lapisan Penyaring Keyakinan & Pengaman)")
    add_body_p(
        "Layer B bertindak sebagai gerbang penyaring sinyal berkualitas tinggi (Decision Gate) sebelum sinyal diteruskan ke terminal eksekusi:"
    )
    add_list_item(
        "1. Ambang Keyakinan Selektif (Selective Threshold):",
        "Sinyal beli hanya diterbitkan jika P(Up) >= 60% (Normal Entry) atau P(Up) >= 65% (Sniper Entry). Sinyal jual diterbitkan jika P(Down) >= 60% atau >= 65%. "
        "Jika probabilitas berada di rentang abu-abu (40% < P < 60%), sistem memutuskan STANDBY."
    )
    add_list_item(
        "2. Live Macro News Guard:",
        "Sistem membekukan eksekusi 30 menit sebelum hingga 30 menit setelah jadwal rilis berita berkategori High-Impact (NFP, CPI, FOMC) guna menghindari slippage ekstrem."
    )
    add_list_item(
        "3. Max Spread & Zone Clearance Filter:",
        "Eksekusi dibatalkan jika spread broker melebar melampaui batas wajar (> 3.5 pip) atau jika jarak harga ke benteng resistensi/support terdekat tidak memadai."
    )

    add_heading_2("3.7.3 Layer C: Capital Preservation & Dynamic Execution Policy (Lapisan Manajemen Risiko)")
    add_body_p(
        "Layer C mengelola eksekusi perdagangan riil melalui MetaTrader 5 Python API dengan protokol proteksi modal asimetris:"
    )
    add_list_item("1. Ukuran Posisi Tetap (Micro Lot 0.01):", "Risiko per posisi dibatasi secara ketat pada ukuran lot minimum terkontrol.")
    add_list_item("2. Fixed Stop Loss Terukur (-$6.50):", "Batas kerugian maksimal dipatok pada jarak 65 pip (-$6.50 USD per 0.01 lot) dari harga entry.")
    add_list_item("3. Adaptive Take Profit (+8.50 s/d +$11.00):", "Target laba ditetapkan pada 85 pip (+8.50) untuk entri normal dan 110 pip (+11.00) untuk entri sniper.")
    add_list_item("4. Auto Break-Even Protection (+$0.20):", "Ketika posisi mencapai laba berjalan (floating profit) +$2.50 (+25 pip), Stop Loss otomatis digeser ke level impas +$0.20 guna menjamin posisi bebas risiko rugi.")
    add_list_item("5. Multi-Tier Trailing Lock:", "Penguncian keuntungan bertingkat saat harga bergerak mendekati target Take Profit.")

    # =========================================================================
    # 3.8 LINGKUNGAN PENGEMBANGAN PERANGKAT LUNAK & KOMPUTASI
    # =========================================================================
    add_heading_1("3.8 Lingkungan Pengembangan Perangkat Lunak dan Spesifikasi Komputasi")
    add_body_p(
        "Pengembangan sistem, pelatihan model, dan pengujian operasional dilaksanakan pada lingkungan komputasi terstandarisasi:"
    )
    add_list_item("1. Perangkat Keras (Hardware):", "Prosesor AMD Ryzen / Intel Core multi-core 64-bit, RAM 16 GB DDR4/DDR5, Penyimpanan SSD NVMe berkecepatan tinggi.")
    add_list_item("2. Sistem Operasi (Operating System):", "Microsoft Windows 11 Pro 64-bit.")
    add_list_item("3. Bahasa Pemrograman & Pustaka Utama:", "Python 3.11/3.13 dengan dependensi: lightgbm (v4.x), xgboost (v2.x), scikit-learn (v1.4+), MetaTrader5 (v5.0+), pandas, numpy, joblib, dan openpyxl.")
    add_list_item("4. Platform Perdagangan & Broker:", "Terminal MetaTrader 5 Exness Terminal 64-bit terhubung ke server perdagangan live.")

    # =========================================================================
    # 3.9 METODE PENGUJIAN DAN METRIK EVALUASI
    # =========================================================================
    add_heading_1("3.9 Metode Pengujian dan Metrik Evaluasi")
    add_body_p(
        "Pengujian dan evaluasi efektivitas sistem dirancang secara berjenjang melalui dua metodologi pengujian komplementer:"
    )

    add_heading_2("3.9.1 Pengujian Statistik Out-of-Sample (Machine Learning Evaluation)")
    add_body_p(
        "Kinerja diskriminatif model LightGBM, XGBoost, dan Random Forest dievaluasi pada dataset uji independen out-of-sample (~10.000 candle bar M15) "
        "menggunakan formula metrik klasifikasi statistik terstandarisasi:"
    )
    add_list_item("1. ROC-AUC:", "Mengukur kemampuan model memisahkan kelas naik dan turun pada seluruh spektrum ambang batas probabilitas.")
    add_list_item("2. Logarithmic Loss (Log Loss):", "Mengukur penalti ketidakpastian estimasi probabilitas: LogLoss = -1/N sum [y_i ln(p_i) + (1 - y_i) ln(1 - p_i)].")
    add_list_item("3. Brier Score:", "Mengukur kuadrat rata-rata selisih probabilitas terkalibrasi terhadap label riil: Brier = 1/N sum (p_i - y_i)^2.")
    add_list_item("4. Precision, Recall, & F1-Score:", "Dievaluasi pada subset probabilitas terdefinisi (threshold >= 50%, >= 60%, dan >= 65%).")

    add_heading_2("3.9.2 Pengujian Pasar Riil Berjalan (Live Forward Testing)")
    add_body_p(
        "Validasi akhir dilakukan melalui pengujian pasar riil berjalan (live forward testing) otomatis menggunakan MetaTrader 5 API pada akun terstandarisasi "
        "dengan saldo evaluasi awal $500.00 USD. Selama fase pengujian berjalan, sistem telah mencatat lebih dari 40 transaksi riil secara transparan "
        "ke dalam berkas log 'evaluasi_skenario_trade.csv'. Setiap transaksi dicatat secara lengkap mencakup: tiket posisi, stempel waktu entry dan exit, "
        "tipe transaksi (BUY/SELL), harga entry, harga exit, perolehan pip, laba/rugi bersih dalam dolar AS ($), probabilitas estimasi model saat entry, "
        "serta analisis diagnostik pasca-transaksi (Post-Trade Evaluator Engine) guna menganalisis akar penyebab tercapainya Take Profit maupun terpicunya Stop Loss."
    )

    # Simpan file docx
    docx_path = r"d:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF_BAB_3_SKRIPSI_METODE_PENELITIAN.docx"
    doc.save(docx_path)
    print(f"[SUCCESS] Bab III Word Document berhasil disimpan: {docx_path}")

    # Simpan versi Markdown
    md_path = r"d:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF_BAB_3_SKRIPSI_METODE_PENELITIAN.md"
    md_lines = []
    for p in doc.paragraphs:
        t = p.text.strip()
        if not t:
            continue
        if t.startswith("BAB III"):
            md_lines.append("# " + t.replace("\n", " - "))
        elif t.startswith("3.1") or t.startswith("3.2") or t.startswith("3.3") or t.startswith("3.4") or t.startswith("3.5") or t.startswith("3.6") or t.startswith("3.7") or t.startswith("3.8") or t.startswith("3.9"):
            if len(t.split()[0].split('.')) == 2:
                md_lines.append("\n## " + t)
            elif len(t.split()[0].split('.')) == 3:
                md_lines.append("\n### " + t)
        elif p.paragraph_format.left_indent is not None and p.paragraph_format.first_line_indent is not None:
            md_lines.append("- " + t)
        else:
            md_lines.append(t + "\n")
            
    with open(md_path, 'w', encoding='utf-8') as f:
        f.write("\n\n".join(md_lines))
    print(f"[SUCCESS] Bab III Markdown Document berhasil disimpan: {md_path}")

if __name__ == '__main__':
    create_bab3_document()
