# -*- coding: utf-8 -*-
"""
Menyalin (duplikasi backup) DRAF NASKAH SKRIPSI LENGKAP bersih.docx terlebih dahulu,
lalu menyelaraskan seluruh teks, tabel (Table 0..12), persamaan matematis native Word OMML (<m:oMath>),
serta Daftar Pustaka ke protokol resmi SKRIPSI REF-31 (DOSSIER_AUDIT_MODEL_SKRIPSI_REF31.md)
TANPA merusak struktur heading, margin, gaya paragraf, gambar, atau desain open-table.
"""
import os
import sys
import shutil
import unicodedata
from copy import deepcopy
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from docx import Document
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn
from lxml import etree
import latex2mathml.converter

DIR_UTAMA = r"d:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama"
SRC_DOCX = os.path.join(DIR_UTAMA, "DRAF NASKAH SKRIPSI LENGKAP bersih.docx")
BACKUP_DOCX = os.path.join(DIR_UTAMA, "DRAF NASKAH SKRIPSI LENGKAP bersih_BACKUP_PRA_REF31.docx")
XSL_PATH = r"C:\Program Files\Microsoft Office\root\Office16\MML2OMML.XSL"

MML2OMML_XSLT = etree.XSLT(etree.parse(XSL_PATH))
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"


def set_para_text_keep_style(p, new_text):
    """Mengganti teks paragraf dengan mempertahankan pPr dan properti font run pertama."""
    p_el = p._element
    first_rPr = None
    for ch in list(p_el):
        if ch.tag == f"{{{W_NS}}}r":
            rPr = ch.find(f"{{{W_NS}}}rPr")
            if rPr is not None and first_rPr is None:
                first_rPr = deepcopy(rPr)
            p_el.remove(ch)
        elif ch.tag != f"{{{W_NS}}}pPr":
            p_el.remove(ch)

    r_el = etree.SubElement(p_el, f"{{{W_NS}}}r")
    if first_rPr is not None:
        r_el.append(first_rPr)
    lines = new_text.split("\n")
    for idx_l, ln in enumerate(lines):
        if idx_l > 0:
            etree.SubElement(r_el, f"{{{W_NS}}}br")
        segs = ln.split("\t")
        for idx_s, seg in enumerate(segs):
            if idx_s > 0:
                etree.SubElement(r_el, f"{{{W_NS}}}tab")
            t_el = etree.SubElement(r_el, f"{{{W_NS}}}t")
            if seg.startswith(" ") or seg.endswith(" ") or "  " in seg:
                t_el.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
            t_el.text = seg


def set_numbered_para_keep_style(p, prefix_bold, body_text):
    """Mengisi paragraf bernomor (1. / 2. / 3. / 4.) dengan awalan bold lalu isi normal."""
    p_el = p._element
    for ch in list(p_el):
        if ch.tag != f"{{{W_NS}}}pPr":
            p_el.remove(ch)
    r_pre = etree.SubElement(p_el, f"{{{W_NS}}}r")
    rPr_pre = parse_xml(f'<w:rPr xmlns:w="{W_NS}"><w:b/></w:rPr>')
    r_pre.append(rPr_pre)
    t_pre = etree.SubElement(r_pre, f"{{{W_NS}}}t")
    t_pre.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t_pre.text = prefix_bold

    r_body = etree.SubElement(p_el, f"{{{W_NS}}}r")
    t_body = etree.SubElement(r_body, f"{{{W_NS}}}t")
    if body_text.startswith(" ") or body_text.endswith(" "):
        t_body.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t_body.text = body_text


def set_omml_equation(p, latex_expr, eq_num_str):
    """Mengubah paragraf menjadi persamaan OMML Microsoft Word murni dengan penomoran rata kanan."""
    p_el = p._element
    # Preserve or enforce centered + right-tab equation layout like P259/P518
    pPr = p_el.find(f"{{{W_NS}}}pPr")
    if pPr is None:
        pPr = OxmlElement("w:pPr")
        p_el.insert(0, pPr)
    # Remove old tabs/ind if irregular, standardize to center=4392, right=8784
    for tag_rm in ("tabs", "ind"):
        old_el = pPr.find(f"{{{W_NS}}}{tag_rm}")
        if old_el is not None:
            pPr.remove(old_el)
    tabs_el = parse_xml(
        f'<w:tabs xmlns:w="{W_NS}"><w:tab w:val="center" w:pos="4392"/><w:tab w:val="right" w:pos="8784"/></w:tabs>'
    )
    ind_el = parse_xml(f'<w:ind xmlns:w="{W_NS}" w:left="562"/>')
    pPr.append(tabs_el)
    pPr.append(ind_el)

    # Clear existing runs/math/proofErr
    for ch in list(p_el):
        if ch.tag != f"{{{W_NS}}}pPr":
            p_el.remove(ch)

    # Tab 1 -> center equation
    r_tab1 = etree.SubElement(p_el, f"{{{W_NS}}}r")
    etree.SubElement(r_tab1, f"{{{W_NS}}}tab")

    # Convert LaTeX -> MathML -> Word OMML
    mml_str = latex2mathml.converter.convert(latex_expr)
    omml_root = MML2OMML_XSLT(etree.fromstring(mml_str.encode("utf-8"))).getroot()
    p_el.append(omml_root)

    # Tab 2 + equation number
    if eq_num_str:
        r_tab2 = etree.SubElement(p_el, f"{{{W_NS}}}r")
        etree.SubElement(r_tab2, f"{{{W_NS}}}tab")
        r_num = etree.SubElement(p_el, f"{{{W_NS}}}r")
        t_num = etree.SubElement(r_num, f"{{{W_NS}}}t")
        t_num.text = eq_num_str


def set_cell_text_keep_style(cell, new_text):
    """Menimpa teks sel tabel sambil menjaga tcPr, pPr, dan ukuran/tebal font run pertama."""
    p0 = cell.paragraphs[0]
    p_el = p0._element
    first_rPr = None
    for ch in list(p_el):
        if ch.tag == f"{{{W_NS}}}r":
            rPr = ch.find(f"{{{W_NS}}}rPr")
            if rPr is not None and first_rPr is None:
                first_rPr = deepcopy(rPr)
            p_el.remove(ch)
        elif ch.tag == f"{{{W_NS}}}proofErr":
            p_el.remove(ch)
    # Remove any extra paragraphs in cell
    tc_el = cell._tc
    for extra_p in tc_el.findall(f"{{{W_NS}}}p")[1:]:
        tc_el.remove(extra_p)

    r_el = etree.SubElement(p_el, f"{{{W_NS}}}r")
    if first_rPr is not None:
        r_el.append(first_rPr)
    t_el = etree.SubElement(r_el, f"{{{W_NS}}}t")
    if new_text.startswith(" ") or new_text.endswith(" "):
        t_el.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t_el.text = new_text


def resize_table_rows(tbl, target_data_rows, template_row_idx=1):
    """Menambah (clone) atau memangkas baris tabel tanpa merusak style open-table."""
    tbl_el = tbl._tbl
    cur_rows = len(tbl.rows)
    desired_total = target_data_rows + 1
    while len(tbl.rows) < desired_total:
        new_tr = deepcopy(tbl.rows[template_row_idx]._tr)
        tbl_el.append(new_tr)
    while len(tbl.rows) > desired_total:
        last_tr = tbl.rows[-1]._tr
        tbl_el.remove(last_tr)


def write_table_rows(tbl, header_vals, data_rows):
    resize_table_rows(tbl, len(data_rows), template_row_idx=min(1, len(tbl.rows) - 1))
    if header_vals:
        for ci, val in enumerate(header_vals):
            set_cell_text_keep_style(tbl.rows[0].cells[ci], str(val))
    for ri, row_vals in enumerate(data_rows, start=1):
        for ci, val in enumerate(row_vals):
            set_cell_text_keep_style(tbl.rows[ri].cells[ci], str(val))


# =============================================================================
# 67 FITUR KANONIKAL REF-31 (URUTAN & EJAAN EKSKAK DARI ref31_engine.py)
# =============================================================================
FEATURES_67_ROWS = [
    # Domain 1: Mikrostruktur M15, SMC Kausal, & Momentum (32)
    ("1", "Body_Ratio", "|Close_t - Open_t| / (High_t - Low_t + eps)", "Mikrostruktur M15: Rasio kepadatan tubuh lilin"),
    ("2", "Lower_Wick_Ratio", "[min(Open_t, Close_t) - Low_t] / (High_t - Low_t + eps)", "Mikrostruktur M15: Rasio sumbu penolakan bawah"),
    ("3", "Upper_Wick_Ratio", "[High_t - max(Open_t, Close_t)] / (High_t - Low_t + eps)", "Mikrostruktur M15: Rasio sumbu penolakan atas"),
    ("4", "Wick_Absorption_Bull", "(Lower_Wick / ATR_14) * clip(Volume_Ratio, 0.5, 2.5)", "Orderflow Kausal: Penyerapan likuiditas beli oleh sumbu bawah"),
    ("5", "Wick_Absorption_Bear", "(Upper_Wick / ATR_14) * clip(Volume_Ratio, 0.5, 2.5)", "Orderflow Kausal: Penyerapan likuiditas jual oleh sumbu atas"),
    ("6", "Dist_Active_FVG_Bull", "clip((Close_t - Active_Bull_FVG_Mid) / ATR_14, -10, 10)", "SMC Kausal: Jarak ternormalisasi ke zona Bullish FVG unmitigated"),
    ("7", "Dist_Active_FVG_Bear", "clip((Active_Bear_FVG_Mid - Close_t) / ATR_14, -10, 10)", "SMC Kausal: Jarak ternormalisasi ke zona Bearish FVG unmitigated"),
    ("8", "Dist_Active_OB_Bull", "clip((Close_t - Active_Bull_OB_Mid) / ATR_14, -10, 10)", "SMC Kausal: Jarak ke Bullish Order Block (delayed confirmation t-2)"),
    ("9", "Dist_Active_OB_Bear", "clip((Active_Bear_OB_Mid - Close_t) / ATR_14, -10, 10)", "SMC Kausal: Jarak ke Bearish Order Block (delayed confirmation t-2)"),
    ("10", "Dist_Support", "(Close_t - Swing_Low_20) / (Close_t + eps)", "Struktur Harga: Jarak relatif terhadap support lokal 20 bar"),
    ("11", "Dist_Resistance", "(Swing_High_20 - Close_t) / (Close_t + eps)", "Struktur Harga: Jarak relatif terhadap resisten lokal 20 bar"),
    ("12", "Swing_Range_Ratio", "(Swing_High_20 - Swing_Low_20) / (Close_t + eps)", "Struktur Harga: Lebar rentang ayunan 20 periode ternormalisasi"),
    ("13", "Pivot_Sup_Dist_ATR", "clip((Close_t - Confirmed_Pivot_Low) / ATR_14, -10, 10)", "Pivot Ladder Kausal: Jarak ke confirmed swing low dalam ATR"),
    ("14", "Pivot_Res_Dist_ATR", "clip((Confirmed_Pivot_High - Close_t) / ATR_14, -10, 10)", "Pivot Ladder Kausal: Jarak ke confirmed swing high dalam ATR"),
    ("15", "Struct_RR_Buy", "clip(ln((Pivot_Res_Dist + 0.35) / (Pivot_Sup_Dist + 0.35)), -2.5, 2.5)", "Struktur Harga: Rasio asimetri ruang gerak naik terhadap ruang turun"),
    ("16", "Sweep_Rej_Bull_Score", "clip((0.5 + Depth_Low) * (0.5 + Lower_Wick_Frac), 0.2, 3.0)", "SMC Kausal: Skor penolakan false break di bawah pivot low"),
    ("17", "Sweep_Rej_Bear_Score", "clip((0.5 + Depth_High) * (0.5 + Upper_Wick_Frac), 0.2, 3.0)", "SMC Kausal: Skor penolakan false break di atas pivot high"),
    ("18", "Fibo_Pos_100", "clip((Close_t - Low_100) / (High_100 - Low_100 + eps), -0.5, 1.5)", "Valuasi Harga: Posisi dalam rentang ayunan 100 bar"),
    ("19", "Fibo_Dist_382", "(Close_t - Fib_382_Level) / (Close_t + eps)", "Valuasi Harga: Deviasi terhadap level retracement 38.2%"),
    ("20", "RSI_14", "100 - [100 / (1 + AvgGain_14 / AvgLoss_14)]", "Momentum M15: Osilator Relative Strength Index 14 periode"),
    ("21", "Volume_Ratio", "TickVol_t / (SMA_20(TickVol) + eps)", "Aktivitas Volume: Rasio volume terhadap rerata 20 periode"),
    ("22", "Volume_Ratio_5", "TickVol_t / (SMA_5(TickVol) + eps)", "Aktivitas Volume: Lonjakan volume jangka pendek 5 bar"),
    ("23", "Volume_Flow_Dir", "clip(Signed_Body_Ratio * Volume_Ratio, -4, 4)", "Orderflow Kausal: Arus volume terarah mengikuti arah tubuh lilin"),
    ("24", "ATR_Pct", "ATR_14(t) / (Close_t + eps)", "Volatilitas M15: ATR 14 periode ternormalisasi terhadap harga"),
    ("25", "ADX_14", "SMA_14(|+DI_14 - -DI_14| / (+DI_14 + -DI_14) * 100)", "Kekuatan Tren: Average Directional Index 14 periode"),
    ("26", "Volatility_Burst_3", "clip(ATR_14(t) / (ATR_14(t-3) + eps), 0.2, 5.0)", "Volatilitas M15: Laju ekspansi volatilitas 3 bar terakhir"),
    ("27", "EMA_21_Dist_ATR", "(Close_t - EMA_21(t)) / (ATR_14(t) + eps)", "Jarak Tren M15: Deviasi harga ke EMA 21 dalam satuan ATR"),
    ("28", "EMA_50_Dist_ATR", "(Close_t - EMA_50(t)) / (ATR_14(t) + eps)", "Jarak Tren M15: Deviasi harga ke EMA 50 dalam satuan ATR"),
    ("29", "XAU_Return_1", "ln(Close_t / Close_(t-1))", "Momentum Stasioner: Log-return XAUUSD 1 bar (15 menit)"),
    ("30", "XAU_Return_3", "ln(Close_t / Close_(t-3))", "Momentum Stasioner: Log-return XAUUSD 3 bar (45 menit)"),
    ("31", "XAU_Return_5", "ln(Close_t / Close_(t-5))", "Momentum Stasioner: Log-return XAUUSD 5 bar (75 menit)"),
    ("32", "XAU_Return_10", "ln(Close_t / Close_(t-10))", "Momentum Stasioner: Log-return XAUUSD 10 bar (2,5 jam)"),
    # Domain 2: Multi-Timeframe H1/H4 & Rentang Struktural (13)
    ("33", "Trend_H1_Bull", "(EMA20_H1_closed - EMA20_H1_lag2) / Close_H1", "MTF H1 Kausal: Kemiringan cepat EMA-20 pada candle H1 tertutup"),
    ("34", "H1_Trend_Strength", "(Close_t - EMA50_H1_closed) / (ATR_14(t) + eps)", "MTF H1 Kausal: Kekuatan deviasi terhadap EMA-50 H1 (satuan ATR)"),
    ("35", "H1_Dist_EMA50", "(Close_t - EMA50_H1_closed) / (Close_t + eps)", "MTF H1 Kausal: Jarak persentase harga ke EMA-50 H1 tertutup"),
    ("36", "Trend_H4_Bull", "Sign(Close_H4_closed - EMA50_H4_closed) * Mag_H4", "MTF H4 Kausal: Jangkar orientasi tren 4 Jam (closed bar)"),
    ("37", "H4_Dist_EMA50", "(Close_t - EMA50_H4_closed) / (Close_t + eps)", "MTF H4 Kausal: Jarak persentase harga ke EMA-50 H4 tertutup"),
    ("38", "MTF_Trend_Align", "clip(H1_Trend_Strength * Trend_H4_Bull, -6.0, 6.0)", "MTF Kausal: Konkordansi kekuatan tren H1 dengan tren H4"),
    ("39", "HTF_H4_H1_Concordance", "clip(tanh(H1_Trend_Strength) * (2*Trend_H4_Bull - 1), -1, 1)", "MTF Kausal: Penyelarasan terikat [-1, +1] antara tren H1 & H4"),
    ("40", "Range_24H_Ratio", "(Close_t - Low_96) / (High_96 - Low_96 + eps)", "Rentang Struktural: Posisi relatif harga pada rentang 24 jam (96 bar)"),
    ("41", "Dist_24H_High", "(High_96 - Close_t) / (ATR_14(t) + eps)", "Rentang Struktural: Jarak ke puncak tertinggi 24 jam (satuan ATR)"),
    ("42", "Dist_24H_Low", "(Close_t - Low_96) / (ATR_14(t) + eps)", "Rentang Struktural: Jarak ke dasar terendah 24 jam (satuan ATR)"),
    ("43", "Weekly_Range_Pos", "(Close_t - Low_672) / (High_672 - Low_672 + eps)", "Rentang Struktural: Posisi relatif dalam jendela perdagangan mingguan"),
    ("44", "Dist_PDH", "(PDH_prev_UTC_day - Close_t) / (ATR_14(t) + eps)", "Likuiditas Harian: Jarak kausal ke Previous Daily High (satuan ATR)"),
    ("45", "Dist_PDL", "(Close_t - PDL_prev_UTC_day) / (ATR_14(t) + eps)", "Likuiditas Harian: Jarak kausal ke Previous Daily Low (satuan ATR)"),
    # Domain 3: Intermarket Indeks Dolar AS / DXY Kausal (12)
    ("46", "DXY_Struct_Bias", "clip((DXY_t - DXY_Low40) / (DXY_High40 - DXY_Low40 + eps), 0, 1)", "Intermarket DXY: Posisi struktural Indeks Dolar pada rentang 40 bar"),
    ("47", "DXY_Dist_Support", "(DXY_t - DXY_Low20) / (DXY_t + eps)", "Intermarket DXY: Jarak DXY ke support lokal 20 bar (as-of alignment)"),
    ("48", "DXY_Dist_Resistance", "(DXY_High20 - DXY_t) / (DXY_t + eps)", "Intermarket DXY: Jarak DXY ke resisten lokal 20 bar"),
    ("49", "DXY_RSI_14", "100 - [100 / (1 + DXY_AvgGain14 / DXY_AvgLoss14)]", "Intermarket DXY: Osilator momentum RSI-14 pada kuotasi DXY"),
    ("50", "DXY_H1_Trend_Z", "Backward merge_asof[(DXY_H1_c - EMA20_H1) / ATR_H1]", "Intermarket DXY: Z-Score tren DXY timeframe H1 kausal"),
    ("51", "DXY_H4_Trend_Z", "Backward merge_asof[(DXY_H4_c - EMA20_H4) / ATR_H4]", "Intermarket DXY: Z-Score tren DXY timeframe H4 kausal"),
    ("52", "XAU_DXY_Corr24", "clip(RollingCorr_24(PctChg_XAU, PctChg_DXY), -1, 1)", "Intermarket DXY: Korelasi bergulir 24 bar XAUUSD terhadap DXY"),
    ("53", "XAU_DXY_Decouple_Z", "clip((Ret6_XAU/Vol6_XAU) + (Ret6_DXY/Vol6_DXY), -5, 5)", "Intermarket DXY: Z-Score divergensi kopling terbalik 6 bar"),
    ("54", "DXY_ATR_Impulse_6", "clip((DXY_t - DXY_(t-6)) / DXY_ATR14, -5, 5)", "Intermarket DXY: Impuls pergerakan DXY 6 bar ternormalisasi ATR"),
    ("55", "DXY_Sweep_High_Rec12", "Max_12((DXY_High > DXY_Hi20) & (DXY_Close < DXY_Hi20))", "Intermarket DXY: Deteksi false-break puncak DXY dalam 12 bar"),
    ("56", "DXY_Sweep_Low_Rec12", "Max_12((DXY_Low < DXY_Lo20) & (DXY_Close > DXY_Lo20))", "Intermarket DXY: Deteksi false-break dasar DXY dalam 12 bar"),
    ("57", "DXY_BB_Pos_20", "clip((DXY_t - BB_Lo20) / (4 * Std_DXY20 + eps), -0.5, 1.5)", "Intermarket DXY: Posisi relatif DXY pada kanal Bollinger 20 bar"),
    # Domain 4: Makroekonomi, Volatilitas Garman-Klass, & Sesi (10)
    ("58", "Macro_Pre_Event_Tension", "Akumulasi kedekatan 4 jam pra-event NFP/CPI/FOMC (UTC)", "Proksi Makroekonomi: Ketegangan volatilitas menjelang rilis AS"),
    ("59", "Macro_Danger_Zone", "Indikator jendela rilis +-30 menit peristiwa makro (UTC)", "Proksi Makroekonomi: Penanda zona bahaya rilis berita dampak tinggi"),
    ("60", "Macro_Volatility_Regime", "ATR_14(t) / (ATR_384(t) + eps)", "Rezim Makro: Rasio volatilitas jangka pendek vs basis 4 hari (384 bar)"),
    ("61", "GK_Vol_Ratio", "clip(sqrt(Mean_16(GK_Var)) / sqrt(Mean_96(GK_Var)), 0.1, 6.0)", "Volatilitas Efisien: Rasio Garman-Klass 16 bar terhadap 96 bar"),
    ("62", "VarRatio_4_16", "clip(Var(r_4, 64) / (4 * Var(r_1, 64) + eps), 0.1, 4.0)", "Struktur Deret Waktu: Rasio varians pemisahan trending vs mean-revert"),
    ("63", "VWAP_Session_Z", "clip((Close_t - VWAP_Harian_UTC) / ATR_14(t), -8, 8)", "Likuiditas Sesi: Deviasi harga terhadap VWAP sesi harian (satuan ATR)"),
    ("64", "Hour_Sin", "sin(2 * pi * Hour_UTC / 24)", "Siklus Waktu Sesi: Pengkodean sinus jam perdagangan (kontinu)"),
    ("65", "Hour_Cos", "cos(2 * pi * Hour_UTC / 24)", "Siklus Waktu Sesi: Pengkodean kosinus jam perdagangan (kontinu)"),
    ("66", "Day_Sin", "sin(2 * pi * DayOfWeek / 7)", "Siklus Waktu Sesi: Pengkodean sinus hari perdagangan mingguan"),
    ("67", "Day_Cos", "cos(2 * pi * DayOfWeek / 7)", "Siklus Waktu Sesi: Pengkodean kosinus hari perdagangan mingguan"),
]
assert len(FEATURES_67_ROWS) == 67


def main():
    # 1. Pastikan backup pra-REF31 ada dan SELALU baca dari backup agar idempoten
    if not os.path.exists(BACKUP_DOCX):
        shutil.copy2(SRC_DOCX, BACKUP_DOCX)
        print(f"[1/4] Backup duplikat aman dibuat: {BACKUP_DOCX}")
    else:
        print(f"[1/4] Membaca baseline bersih dari backup aman: {BACKUP_DOCX}")

    doc = Document(BACKUP_DOCX)
    P = doc.paragraphs

    # =========================================================================
    # 2. PERBAIKAN PARAGRAF TEKS (ABSTRAK, BAB I - BAB V, DAFTAR PUSTAKA)
    # =========================================================================
    text_updates = {
        0: "PENERAPAN ALGORITMA LIGHTGBM UNTUK KLASIFIKASI PROBABILISTIK ARAH HARGA XAUUSD BERBASIS MULTI-TIMEFRAME, INTERMARKET DXY, DAN PROKSI MAKROEKONOMI",
        27: "PENERAPAN ALGORITMA LIGHTGBM UNTUK KLASIFIKASI PROBABILISTIK ARAH HARGA XAUUSD BERBASIS MULTI-TIMEFRAME, INTERMARKET DXY, DAN PROKSI MAKROEKONOMI",
        66: "Sebagai mahasiswa Program Studi Informatika Fakultas Teknik Industri Universitas Pembangunan Nasional “Veteran” Yogyakarta, yang bertanda tangan di bawah ini, saya:",
        72: "Penerapan Algoritma LightGBM untuk Klasifikasi Probabilistik Arah Harga XAUUSD Berbasis Multi-Timeframe, Intermarket DXY, dan Proksi Makroekonomi",
        100: "Penerapan Algoritma LightGBM untuk Klasifikasi Probabilistik Arah Harga XAUUSD Berbasis Multi-Timeframe, Intermarket DXY, dan Proksi Makroekonomi",

        # ABSTRAK & ABSTRACT
        123: (
            "Penelitian ini menerapkan arsitektur pembelajaran mesin berbasis algoritma Light Gradient Boosting Machine (LightGBM) "
            "untuk klasifikasi probabilistik tiga kelas arah pergerakan harga (Noise, Buy, Sell) instrumen XAUUSD pada horizon 48 bar M15 "
            "(12 jam bursa) menggunakan metode Path-Dependent Scale-Invariant Triple Barrier (skema dasar B1, rasio risiko terhadap imbalan 1:1,5). "
            "Sistem mengekstraksi 67 fitur prediktor multidomain kanonikal (protokol REF-31) yang mencakup 32 fitur mikrostruktur M15, momentum, dan "
            "pola geometri Smart Money Concepts (SMC) kausal; 13 fitur konteks multi-timeframe (H1 dan H4) beserta rentang struktural; 12 fitur transmisi "
            "intermarket Indeks Dolar AS (DXY kausal); serta 10 fitur proksi kalender peristiwa makroekonomi, volatilitas Garman-Klass, dan sesi. "
            "Setiap fitur dihitung setelah candle terkait dinyatakan tertutup (closed candle), diselaraskan secara kronologis (backward as-of alignment), "
            "dan dipisahkan dengan boundary purging buffer sebesar 96 bar M15. Untuk menyaring ketidakpastian inferensi, diterapkan mekanisme selective "
            "prediction with reject option berbasis margin selisih probabilitas |P(Buy) - P(Sell)| >= 0,05 dan batas minimum P(Buy) >= 0,36 atau "
            "P(Sell) >= 0,35, serta beralih ke status STANDBY apabila kriteria tidak terpenuhi."
        ),
        124: (
            "Pada data uji out-of-sample (OOS) kanonikal sebanyak 5.000 bar M15 (6 September–20 November 2026) dari total snapshot 56.670 bar, "
            "model usulan LightGBM Tuned (REF-31, 67 fitur) mencapai Accuracy 40,26%, Macro F1-Score 37,19%, One-vs-Rest (OvR) ROC-AUC 0,5489, "
            "Directional ROC-AUC 0,5294 (sedikit di bawah LightGBM Baseline 0,5305), Logarithmic Loss 1,0780, dan Multiclass Brier Score 0,6538, "
            "serta mengungguli versi 97 fitur terdahulu pada partisi dan aturan yang identik (Macro F1 35,99%, OvR-AUC 0,5464). Pada simulasi DSS "
            "kausal dengan eksekusi pembukaan bar berikutnya (open[t+1]), spread broker aktual, dan asumsi slippage $0,20/transaksi, gerbang selektif "
            "meloloskan 48,2% bar uji (2.408 dari 5.000 bar) dan mengeksekusi 288 transaksi simulasi dengan Win Rate 45,83%, net PnL +$471,95 "
            "(PF 1,23; MaxDD $139,64). Evaluasi Walk-Forward 4-Fold (20.000 bar dengan Fold 4 berimpit pada Canonical 5K OOS) membukukan 1.262 transaksi "
            "(+$1.663,93, WR 43,90%, 10/11 bulan hijau) serta mengalahkan 98,0% simulasi uji permutasi arah terkontrol (N = 5.000, p-value = 0,0202). "
            "Pengujian Prefix Invariance dan Future Perturbation mencatat deviasi 0,000e+00 pada seluruh 67 fitur, sedangkan analisis ablasi LODO "
            "memperlihatkan dampak penghilangan yang beragam antardomain dengan penurunan kinerja paling besar terjadi saat domain MTF & rentang struktural dihilangkan."
        ),
        131: (
            "This study implements a Light Gradient Boosting Machine (LightGBM) architecture for three-class probabilistic classification of XAUUSD M15 "
            "directional movements (Noise, Buy, Sell) over a 48-bar horizon (12 trading hours) using the Path-Dependent Scale-Invariant Triple Barrier "
            "method (base scheme B1, 1:1.5 Risk-to-Reward). The pipeline extracts 67 canonical multidomain features (REF-31 protocol): 32 M15 microstructure, "
            "momentum, and causal price-geometry Smart Money Concepts (SMC) features; 13 multi-timeframe (H1/H4) and structural range features; 12 causal "
            "US Dollar Index (DXY) intermarket features; and 10 macroeconomic calendar proxy, Garman-Klass volatility, and session features. All predictors "
            "are computed strictly after candle closure using backward as-of alignment and a 96-bar boundary purging buffer. Selective prediction with a "
            "reject option is applied using |P(Buy) - P(Sell)| >= 0.05 and minimum directional probability (P(Buy) >= 0.36 or P(Sell) >= 0.35), issuing STANDBY otherwise."
        ),
        132: (
            "Evaluated on a canonical 5,000-bar out-of-sample (OOS) block (September 6–November 20, 2026) within a 56,670-bar chronological snapshot, "
            "Tuned LightGBM (REF-31, 67 features) attains 40.26% Accuracy, 37.19% Macro F1-Score, 0.5489 OvR ROC-AUC, 0.5294 Directional ROC-AUC "
            "(slightly below Default Baseline 0.5305), 1.0780 Log Loss, and 0.6538 Brier Score, outperforming the prior 97-feature baseline under identical "
            "conditions (35.99% Macro F1, 0.5464 OvR-AUC). Under strict next-bar open execution (open[t+1]) with actual broker spread and $0.20 assumed slippage, "
            "the selective gate passes 48.2% of bars (2,408/5,000) and executes 288 simulated DSS trades at 45.83% Win Rate and +$471.95 net PnL "
            "(PF 1.23, MaxDD $139.64). Across a 20,000-bar 4-Fold Walk-Forward evaluation (where Fold 4 coincides with Canonical 5K OOS), REF-31 yields "
            "1,262 trades (+$1,663.93, 43.90% WR, 10/11 positive months) and outperforms 98.0% of controlled direction-permutation trials (N = 5,000, p = 0.0202). "
            "Prefix invariance and future perturbation tests yield 0.000e+00 deviation, while LODO ablation reveals heterogeneous domain effects with the "
            "largest drop observed upon removing MTF and structural range features."
        ),

        # BAB I: PENDAHULUAN
        185: (
            "Dalam praktik analisis pergerakan harga finansial, indikator teknis konvensional seperti Relative Strength Index (RSI), Moving Average "
            "Convergence Divergence (MACD), dan Bollinger Bands sering digunakan pada peramalan harga emas (Dael, 2026; Zhang, 2024), namun cenderung "
            "mengalami keterlambatan (lagging) pada pasar intraday berfrekuensi tinggi (Deep et al., 2024). Sebagai pelengkap, pendekatan Smart Money "
            "Concepts (SMC) memetakan pola struktur harga seperti Fair Value Gap (FVG), Order Block (OB), dan Liquidity Sweep. Karena data OHLC semata "
            "tidak memuat identitas pelaku pasar maupun aliran order institusional, penelitian ini memformulasikan pola SMC secara deterministik-matematis "
            "berbasis aturan lilin tertutup murni sebagai indikator geometri struktur harga, bukan sebagai klaim atas aktivitas institusional tertentu."
        ),
        186: (
            "Selain mikrostruktur internal XAUUSD, dinamika harga emas berdenominasi Dolar AS juga berkaitan dengan Indeks Dolar Amerika Serikat (DXY) "
            "sebagai konteks intermarket yang hubungannya dapat bergeser mengikuti rezim pasar (Herley et al., 2024), serta konteks kerangka waktu lebih "
            "tinggi (H1 dan H4) dan jadwal rilis peristiwa ekonomi berdampak tinggi. Untuk menjaga kausalitas temporal (López de Prado, 2018), setiap fitur "
            "prediktor dihitung hanya menggunakan informasi yang telah tersedia setelah candle M15 terkait dinyatakan tertutup (indeks t), sedangkan "
            "data H1, H4, dan DXY diselaraskan secara backward as-of setelah intervalnya selesai terbentuk dan keputusannya diterapkan pada periode berikutnya (t+1)."
        ),
        187: (
            "Kelemahan lain pada pemodelan deret waktu finansial konvensional terletak pada penggunaan regresi titik nominal atau klasifikasi arah "
            "satu langkah ke depan yang sensitif terhadap fluktuasi acak dan mengabaikan lintasan harga (path-dependency). Penelitian ini merumuskan target "
            "prediksi sebagai klasifikasi probabilistik tiga kelas (Noise = 0, Buy = 1, Sell = 2) dengan metode Path-Dependent Scale-Invariant Triple Barrier "
            "(López de Prado, 2018; Bieganowski & Ślepaczuk, 2024) berhorizon H = 48 bar M15 (12 jam bursa). Guna memitigasi tumpang tindih rentang label "
            "antara data latih dan data uji, pemisahan kronologis menerapkan boundary purging buffer sebesar 96 bar M15 (dua kali horizon H)."
        ),
        188: (
            "Persoalan penting berikutnya adalah keharusan memaksakan prediksi pada setiap langkah waktu meskipun pasar sedang berkonsolidasi tanpa arah. "
            "Penelitian ini menerapkan paradigma Selective Prediction with Reject Option (Chow, 1970; Hendrickx et al., 2024) yang membedakan keluaran "
            "probabilitas model dari keputusan akhir DSS: sistem menerbitkan sinyal BUY atau SELL hanya bila selisih probabilitas antar-arah melampaui "
            "margin minimum (|P(Buy) - P(Sell)| >= 0,05) dan probabilitas dominan memenuhi ambang kelayakan (P(Buy) >= 0,36 atau P(Sell) >= 0,35), "
            "dan beralih ke status abstensi STANDBY apabila kondisi tersebut tidak terpenuhi."
        ),
        189: (
            "Sejumlah penelitian terdahulu telah mengeksplorasi algoritma pembelajaran mesin untuk peramalan harga emas, antara lain Jabeur et al. (2024) "
            "yang menerapkan XGBoost dan nilai interaksi SHAP pada data harian, Zhang (2024) yang membandingkan Random Forest, SVR, dan XGBoost pada "
            "imbal hasil relatif emas, serta Dael (2026) yang menerapkan walk-forward validation berbasis fitur teknikal. Berdasarkan literatur yang ditinjau, "
            "belum banyak penelitian yang mengintegrasikan secara bersamaan formulasi Triple Barrier tiga kelas berhorizon 48 bar M15, formalisasi deterministik "
            "pola geometri SMC kausal bersama konteks H1/H4, intermarket DXY, dan proksi kalender makroekonomi, protokol pencegahan kebocoran temporal beserta "
            "pengujian paritas serta perturbasi masa depan, dan mekanisme Selective Prediction with Reject Option dalam satu kerangka komputasi terpadu."
        ),
        190: (
            "Berdasarkan kesenjangan tersebut, penelitian ini menerapkan algoritma Light Gradient Boosting Machine (LightGBM) untuk klasifikasi probabilistik "
            "arah harga XAUUSD M15 berbasis 67 fitur kanonikal multidomain (REF-31). LightGBM dipilih karena efisiensi komputasinya pada data tabular melalui "
            "teknik Gradient-based One-Side Sampling (GOSS) dan Exclusive Feature Bundling (EFB) (Ke et al., 2017; Grinsztajn et al., 2022). Kinerja model "
            "usulan (LightGBM Tuned REF-31) dibandingkan secara terkendali dengan LightGBM Baseline, XGBoost, Random Forest, Dummy Classifier, serta "
            "arsitektur terdahulu 97 fitur pada partisi yang identik. Selanjutnya, kontribusi relatif fitur dan dampak empiris penghilangan masing-masing domain "
            "dianalisis menggunakan Normalized Relative Feature Gain serta studi ablasi Leave-One-Domain-Out (LODO)."
        ),
        193: (
            "1. Penelitian ini memerlukan perancangan model klasifikasi probabilistik tiga kelas untuk mengidentifikasi arah pergerakan harga XAUUSD pada "
            "timeframe M15 melalui algoritma LightGBM, dengan memanfaatkan 67 fitur multidomain (REF-31) yang diselaraskan berdasarkan ketersediaan "
            "informasi pada waktu prediksi."
        ),
        194: (
            "2. Kinerja generalisasi model LightGBM Tuned perlu dievaluasi dan dibandingkan dengan LightGBM Baseline, XGBoost, Random Forest, Dummy Classifier, "
            "serta konfigurasi 97 fitur menggunakan data pengujian kronologis yang terpisah dari data pelatihan melalui purging buffer."
        ),
        195: (
            "3. Keluaran probabilitas model memerlukan mekanisme prediksi selektif untuk menentukan keputusan BUY, SELL, atau STANDBY berdasarkan ambang "
            "probabilitas dan selisih probabilitas antar-arah."
        ),
        196: (
            "4. Kontribusi relatif dan dampak penghilangan setiap domain fitur perlu dianalisis menggunakan Normalized Relative Feature Gain dan "
            "Leave-One-Domain-Out (LODO) Ablation."
        ),
        199: (
            "1. Objek penelitian adalah instrumen emas spot dunia terhadap Dolar AS (XAUUSD) pada kerangka waktu utama 15 menit (M15). Data historis diperoleh "
            "dari terminal MetaTrader 5 broker Exness dengan rentang 1 Juli 2024 s.d. 26 November 2026 (total pool tertutup 57.009 bar, mencakup snapshot "
            "kanonikal utama 56.670 bar hingga 23 November 2026 serta sampel unseen terbaru pasca-OOS hingga 26 November 2026). Data Indeks Dolar AS (DXY) "
            "berasal dari server broker yang sama dan diselaraskan secara backward as-of alignment."
        ),
        200: (
            "2. Target prediksi berupa klasifikasi probabilistik tiga kelas, yakni Noise (0), Buy (1), dan Sell (2), yang dibentuk dengan metode "
            "Path-Dependent Scale-Invariant Triple Barrier (skema dasar B1 R:R 1:1,5) berbatas bawah SL_t = max(1,2 * ZoneSL_t, $10,00), batas atas "
            "TP_base = max(1,5 * SL_t, ATR_14,t), dan horizon waktu H = 48 bar M15 (12 jam bursa). Pada simulasi DSS, diterapkan penyesuaian Dynamic TP "
            "(1,65x SL atau 1,25x SL) dan aturan cooldown 6 bar yang dijabarkan secara eksplisit pada Bab III."
        ),
        202: (
            "4. Fitur prediktor dibatasi pada inventaris 67 Fitur Kanonikal Multidomain (protokol REF-31) yang disaring dari rancangan awal 97 fitur dengan "
            "mengeliminasi fitur lemah/redundan (8 fitur drop dan pengkonsolidasian fitur DXY/MTF) serta membandingkan performanya secara terkendali di Bab IV. "
            "Keempat domain meliputi: Mikrostruktur Internal M15, SMC Kausal, dan Momentum (32 fitur); Konteks Multi-Timeframe H1/H4 dan Rentang Struktural "
            "(13 fitur); Transmisi Intermarket DXY Kausal (12 fitur); serta Proksi Makroekonomi, Volatilitas Garman-Klass, dan Sesi (10 fitur)."
        ),
        203: (
            "5. Fitur proksi makroekonomi, volatilitas, dan sesi (10 fitur) dibentuk dari 3 fitur proksi kalender dan rezim volatilitas makro berbasis "
            "jadwal rilis kalender ekonomi UTC (Macro_Pre_Event_Tension, Macro_Danger_Zone, Macro_Volatility_Regime — bukan nilai rilis aktual), 2 fitur "
            "struktur volatilitas (GK_Vol_Ratio dan VarRatio_4_16), serta 5 fitur likuiditas dan siklus waktu (VWAP_Session_Z, Hour_Sin, Hour_Cos, Day_Sin, Day_Cos)."
        ),
        204: (
            "6. Setiap fitur dihitung dari informasi yang telah tersedia setelah candle M15 terkait dinyatakan tertutup (indeks waktu t), sedangkan data "
            "H1/H4 dan DXY diselaraskan secara kausal setelah interval bar terkait selesai tanpa menggunakan backward fill (.bfill())."
        ),
        205: (
            "7. Snapshot kanonikal utama berjumlah 56.670 bar M15 yang dibagi secara kronologis menjadi: Data Latih 51.526 bar (90,92%, 1 Juli 2024–3 September 2026), "
            "Purging Buffer 96 bar (0,17%, 3–6 September 2026), Data Uji Out-of-Sample Kanonikal (5K OOS) 5.000 bar (8,82%, 6 September–20 November 2026), "
            "dan Forward Horizon Buffer 48 bar (0,08%, 20–23 November 2026). Pengujian tambahan mencakup Walk-Forward 4-Fold (20.000 bar, di mana Fold 4 berimpit "
            "dengan Canonical 5K OOS) serta uji unseen pasca-OOS (387 bar, 20–26 November 2026)."
        ),
        206: (
            "8. Evaluasi klasifikasi menggunakan metrik standar data science: Accuracy, Macro F1-Score, One-vs-Rest (OvR) ROC-AUC, Directional ROC-AUC, "
            "serta kualitas estimasi probabilitas melalui Logarithmic Loss dan Multiclass Brier Score. Evaluasi keputusan selektif DSS (simulasi pada pembukaan "
            "bar berikutnya open[t+1] dengan asumsi biaya eksekusi) diukur melalui coverage bar, jumlah transaksi simulasi, Win Rate, Profit Factor, Max Drawdown, "
            "dan uji permutasi arah terkontrol."
        ),
        208: (
            "10. Keluaran sistem berfungsi murni sebagai Decision Support System (DSS) berbasis estimasi probabilitas (bukan jaminan profit finansial). "
            "Seluruh angka PnL pada laporan merupakan hasil simulasi dengan asumsi biaya dan eksekusi tertentu, bukan hasil perdagangan aktual."
        ),
        212: (
            "1. Merancang dan mengimplementasikan model klasifikasi probabilistik tiga kelas berbasis LightGBM untuk prediksi arah harga XAUUSD M15 "
            "menggunakan 67 fitur multidomain (REF-31) yang diselaraskan secara temporal."
        ),
        213: (
            "2. Mengevaluasi dan membandingkan kinerja generalisasi LightGBM Tuned dengan model pembanding (LightGBM Baseline, XGBoost, Random Forest, "
            "Dummy Classifier, serta konfigurasi 97 fitur) pada pengujian kronologis ber-purging."
        ),
        214: (
            "3. Mengevaluasi mekanisme prediksi selektif dalam menghasilkan keputusan BUY, SELL, atau STANDBY berdasarkan ambang probabilitas keluaran "
            "model serta menganalisis dampak simulasi keputusannya."
        ),
        215: (
            "4. Menganalisis kontribusi relatif fitur dan dampak penghilangan setiap domain melalui Normalized Relative Feature Gain serta Leave-One-Domain-Out (LODO) Ablation."
        ),
        218: (
            "Manfaat Teoretis: Secara teoretis, penelitian ini diharapkan memberikan kontribusi pada penerapan algoritma pembelajaran mesin untuk klasifikasi "
            "deret waktu finansial, khususnya melalui integrasi fitur multidomain, penyelarasan informasi lintas timeframe dan instrumen, serta penerapan "
            "mekanisme pemisahan data kronologis ber-purging. Penelitian ini juga memberikan gambaran empiris mengenai pengaruh masing-masing domain fitur "
            "terhadap kinerja diskriminatif dan hasil prediksi selektif model LightGBM pada instrumen XAUUSD."
        ),
        219: (
            "Manfaat Praktis: Penelitian ini menghasilkan purwarupa Decision Support System (DSS) berbasis inferensi estimasi probabilitas LightGBM beserta "
            "antarmuka evaluasi interaktif berbasis Streamlit/Web Evaluator (dengan input sampel CSV OOS maupun snapshot MT5 dan penjelasan lokal TreeSHAP) "
            "untuk membantu analis meninjau peluang arah harga secara terukur dengan batas risiko B1 terdefinisi. Keluaran tidak dimaksudkan sebagai jaminan profit."
        ),
        222: (
            "1. Fase Pemahaman Masalah (Business & Research Understanding): Menganalisis karakteristik non-stasioner dan derau intraday XAUUSD, merumuskan "
            "masalah klasifikasi probabilistik tiga kelas Triple Barrier berhorizon 48 bar M15, serta membatasi lingkup penelitian pada evaluasi data science DSS."
        ),
        223: (
            "2. Fase Pemahaman Data (Data Understanding): Mengumpulkan data sekunder historis XAUUSD (M15, H1, H4) dan Indeks Dolar AS (DXY M15, H1, H4) "
            "dari terminal MetaTrader 5 broker Exness, membangun jadwal kalender proksi makroekonomi UTC deterministik, dan memeriksa kelengkapan/missing-value data."
        ),
        224: (
            "3. Fase Penyiapan Data & Rekayasa Fitur (Data Preparation & Feature Engineering): Menyelaraskan data antartimeframe dan intermarket secara "
            "backward as-of setelah bar tertutup, merekayasa 67 Fitur Kanonikal Multidomain (REF-31), melabeli target Triple Barrier B1 (H = 48), dan "
            "membagi snapshot 56.670 bar secara kronologis (51.526 latih / 96 purging / 5.000 OOS / 48 forward buffer)."
        ),
        225: (
            "4. Fase Pemodelan (Modeling & Hyperparameter Tuning): Melatih LightGBM Baseline, melakukan penyetelan hyperparameter defensif pada validasi "
            "kronologis pra-split (41.430 latih / 96 purge / 10.000 validasi pra-OOS) untuk menghasilkan LightGBM Tuned REF-31, serta melatih model "
            "pembanding (XGBoost, Random Forest, Dummy Classifier, dan LightGBM Tuned 97F) pada data latih yang sama."
        ),
        226: (
            "5. Fase Evaluasi Model & Studi Ablasi (Evaluation & Feature Ablation): Mengukur kinerja klasifikasi dan kualitas estimasi probabilitas pada "
            "Canonical 5K OOS serta Walk-Forward 4-Fold 20K (dengan Fold 4 = 5K OOS), mengevaluasi Selective Prediction (Rule Edge >= 0,05 & Ambang Probabilitas), "
            "melaksanakan uji permutasi arah terkontrol (N = 5.000), menghitung Feature Gain, dan mengevaluasi dampak empiris penghilangan domain melalui LODO."
        ),
        227: (
            "6. Fase Penerapan & Verifikasi Anti-Leakage (Deployment & Verification): Membekukan bobot model ke dalam berkas serialisasi joblib, memverifikasi "
            "protokol anti-leakage (Prefix Invariance, Future Perturbation, Slice Parity 1.200 bar, dan Pure NumPy parity), melakukan stress test, serta "
            "menguji purwarupa Streamlit/Web Evaluator."
        ),
        232: (
            "BAB III METODE PENELITIAN, menjelaskan alur kerja penelitian komprehensif, sumber dan akuisisi data, protokol partisi kronologis dan purging "
            "buffer, taksonomi 67 Fitur Kanonikal Multidomain (REF-31), formulasi pelabelan Triple Barrier tiga kelas, konfigurasi hiperparameter model, "
            "perancangan evaluasi prediksi selektif dan ablasi LODO, serta arsitektur sistem inferensi MetaTrader 5 API."
        ),
        233: (
            "BAB IV HASIL PENGUJIAN DAN PEMBAHASAN, menyajikan statistik deskriptif data, hasil validasi tuning pra-split, komparasi model Canonical 5K OOS "
            "(termasuk perbandingan 97F vs 67F), evaluasi Walk-Forward 4-Fold 20K, trade-off gerbang selektif, analisis Feature Gain dan LODO 5K/20K, hasil "
            "uji anti-leakage dan stress test (permintaan permutasi 5.000x, Wick Shock, Friction $1,00, Monte Carlo, dan unseen), serta pembahasan objektif."
        ),

        # BAB II: TINJAUAN PUSTAKA
        243: "dimana R_t menyatakan imbal hasil logaritmik pada periode t;",
        244: "P_t menyatakan harga penutupan pada periode t;",
        245: "P_(t-1) menyatakan harga penutupan pada periode sebelumnya (t - 1).",
        256: (
            "Indikator teknis dan osilator momentum merupakan transformasi matematis terhadap deret harga historis (Open, High, Low, Close) "
            "yang dirancang untuk mengekstrak kecepatan perubahan harga, volatilitas relatif, dan kejenuhan tren. Dalam arsitektur 67 fitur kanonikal REF-31, "
            "indikator dihitung setelah candle M15 terkait dinyatakan tertutup pada indeks waktu t untuk menjaga kausalitas temporal."
        ),
        290: (
            "Penelitian ini menggunakan pola struktur harga yang dikenal dalam pendekatan Smart Money Concepts (SMC). Pola tersebut diterjemahkan "
            "ke dalam rumus deterministik berbasis kondisi harga OHLC tertutup dengan aturan waktu konfirmasi dan batas usia zona aktif yang terdefinisi. "
            "Karena data OHLC semata tidak mencerminkan identitas maupun order flow institusional secara langsung, istilah SMC dalam penelitian ini "
            "ditempatkan murni sebagai representasi geometri spasial struktur harga, bukan sebagai bukti aktivitas institusional."
        ),
        292: (
            "Fair Value Gap merepresentasikan ketidakseimbangan harga dalam formasi tiga lilin berurutan di mana terdapat celah ruang kosong antara sumbu "
            "lilin pertama dan ketiga. Pada protokol kausal REF-31, deteksi celah aktif tersebut dipetakan menjadi jarak kontinu ternormalisasi ATR terhadap "
            "zona FVG yang belum termitigasi (unmitigated), sebagaimana dirumuskan dalam deteksi celah awal:"
        ),
        294: "di mana Bull_FVG_t bernilai 1 jika terdeteksi celah beli pada konfirmasi lilin tertutup t-1 relatif terhadap t-3 (atau definisi dasar Low_t > High_(t-2) pada lilin tertutup), lalu jaraknya terhadap Close_t diproyeksikan sebagai fitur kontinu Dist_Active_FVG_Bull.",
        296: "di mana Bear_FVG_t bernilai 1 jika terdeteksi celah jual pada lilin tertutup, lalu jaraknya terhadap Close_t diproyeksikan sebagai fitur kontinu Dist_Active_FVG_Bear.",
        298: (
            "Order Block (OB) merupakan zona harga konsolidasi terakhir sebelum terjadinya pergerakan impulsif berskala besar. Untuk mencegah kebocoran "
            "masa depan, penelitian ini menerapkan delayed confirmation (t-2 terhadap lilin pemicu impulsif t-1). Bullish OB terdeteksi apabila lilin jangkar "
            "merupakan lilin bearish yang diikuti oleh lilin konfirmasi bullish dengan rentang tubuh melebihi ambang 1,5 kali rata-rata tubuh 20 bar:"
        ),
        300: "di mana OB_Bull_t menandai zona dasar beli dengan delayed confirmation tanpa melihat lilin masa depan, dan jaraknya terhadap Close_t dicatat pada fitur Dist_Active_OB_Bull.",
        307: (
            "Pada penelitian ini, pencegahan kebocoran temporal diterapkan melalui perhitungan fitur berbasis informasi setelah candle tertutup, penyelarasan "
            "data intermarket/multi-timeframe secara backward as-of, serta pemisahan dataset secara kronologis. Penerapan purging mengeluarkan observasi di "
            "sekitar batas pemisahan (i_split - H + 1 hingga i_split + H, total 96 bar untuk H = 48) yang horizon labelnya berpotensi melintasi batas split. "
            "Langkah ini mengurangi risiko tumpang tindih label, namun bukti integritas fitur tetap diuji lebih lanjut melalui Prefix Invariance dan Future Perturbation."
        ),
        309: "di mana i_split adalah indeks pemisahan kronologis antara data latih dan data uji, sedangkan H adalah lebar horizon target Triple Barrier (H = 48 bar M15 / 12 jam), sehingga total jendela pembuangan mencapai 96 bar.",
        311: (
            "Penelitian ini memformulasikan prediksi arah harga sebagai permasalahan klasifikasi probabilistik tiga kelas menggunakan metode "
            "Path-Dependent Scale-Invariant Triple Barrier (skema dasar B1, R:R 1:1,5) pada horizon H = 48 bar. Berbeda dari regresi titik nominal maupun "
            "klasifikasi biner satu langkah, pelabelan ditentukan oleh barrier mana yang tersentuh lebih dulu dalam 48 bar setelah penutupan candle t:"
        ),
        313: (
            "Apabila batas atas TP_Buy tersentuh lebih dahulu daripada SL_Buy, label bernilai Buy (kelas 1); apabila TP_Sell tersentuh lebih dahulu daripada "
            "SL_Sell, label bernilai Sell (kelas 2). Apabila dalam satu candle yang sama batas SL dan TP keduanya terindikasi tersentuh (intrabar tie), "
            "protokol menetapkan aturan konservatif bahwa Stop Loss tersentuh lebih dahulu. Jika dalam horizon H = 48 bar tidak ada arah yang berhasil "
            "mencapai TP sebelum menyentuh SL (atau terjadi kebuntuan waktu), maka sampel diberi label Noise (kelas 0)."
        ),
        314: (
            "Pendekatan klasifikasi probabilistik tiga kelas berbasis lintasan (path-dependent) ini memetakan dinamika risiko-imbalan nyata secara lebih "
            "lengkap dibandingkan klasifikasi biner sederhana pada titik akhir (Close_(t+H) > Close_t), sebagaimana dirumuskan pada persamaan target:"
        ),
        316: "di mana Y_t = 1 (Buy) jika TP_Buy tersentuh lebih dulu daripada SL_Buy; Y_t = 2 (Sell) jika TP_Sell tersentuh lebih dulu daripada SL_Sell; dan Y_t = 0 (Noise) jika kedua arah gagal mencapai TP lebih dulu sebelum SL dalam H = 48 bar.",
        318: (
            "Algoritma berbasis pohon keputusan (Decision Trees) dan ansambel Gradient Boosted Decision Trees (GBDT) banyak digunakan pada data tabular "
            "heterogen karena memiliki invariansi terhadap transformasi skala monotonik fitur serta mampu menangkap interaksi non-linear. Meskipun demikian, "
            "model pohon tetap dapat mengalami overfitting pada data berderau tinggi bila kedalaman dan ukuran daun tidak dibatasi, serta performanya "
            "tetap bergantung pada karakteristik dataset sehingga perlu dibandingkan secara empiris (Grinsztajn et al., 2022)."
        ),
        322: "di mana L^(t) adalah fungsi objektif pada iterasi boosting ke-t; l(y_i, y_hat_i) adalah fungsi kerugian Multiclass Log-Loss (cross-entropy 3 kelas); dan Omega(f_t) adalah suku penalti regularisasi kompleksitas pohon.",
        329: "Untuk fungsi kerugian klasifikasi multikelas (3-Class Softmax Cross-Entropy), nilai gradien g_(i,k) dan bobot Hessian h_(i,k) untuk setiap sampel i dan kelas k dihitung secara analitik sebagai:",
        331: "di mana p_(i,k) adalah estimasi probabilitas Softmax model untuk kelas k pada sampel ke-i, dan 1(y_i = k) adalah fungsi indikator label kelas aktual k dalam {0, 1, 2}.",
        333: "di mana h_(i,k) merepresentasikan batas atas kelengkungan Hessian multikelas yang digunakan LightGBM untuk menstabilkan pembaruan bobot daun.",
        339: (
            "Efisiensi pelatihan LightGBM bertumpu pada dua teknik utama (Ke et al., 2017): (1) Gradient-based One-Side Sampling (GOSS) yang mempertahankan "
            "sampel bergradien besar dan mencuplik sampel bergradien kecil secara terbobot; serta (2) Exclusive Feature Bundling (EFB) yang menggabungkan "
            "fitur-fitur jarang aktif yang saling eksklusif untuk mempercepat pencarian titik pisah."
        ),
        341: (
            "Penelitian ini membandingkan LightGBM dalam dua konfigurasi sistematis: (1) LightGBM Baseline, menggunakan parameter default bawaan "
            "(n_estimators = 100, learning_rate = 0,10, num_leaves = 31, max_depth = -1, min_child_samples = 20, tanpa regularisasi L1/L2); serta "
            "(2) LightGBM Tuned (REF-31), menggunakan penyetelan defensif anti-overfitting yang divalidasi pada partisi pra-split historis "
            "(n_estimators = 220, learning_rate = 0,025, num_leaves = 16, max_depth = 4, min_child_samples = 70, subsample = 0,80, colsample_bytree = 0,60, "
            "reg_alpha = 2,0, reg_lambda = 6,0, serta min_split_gain = 0,02)."
        ),
        346: (
            "Sistem mengimplementasikan fungsi aktivasi Softmax tiga kelas untuk mengonversi vektor logit z = [z_0, z_1, z_2] menjadi estimasi probabilitas "
            "Noise (P_0), Buy (P_1), dan Sell (P_2), lalu menerapkan aturan prediksi selektif REF-31: keputusan BUY diterbitkan apabila "
            "P(Buy|x) - P(Sell|x) >= 0,05 dan P(Buy|x) >= 0,36; keputusan SELL diterbitkan apabila P(Sell|x) - P(Buy|x) >= 0,05 dan P(Sell|x) >= 0,35; "
            "serta memilih opsi abstensi STANDBY apabila kriteria tersebut tidak terpenuhi."
        ),
        348: "di mana P(Y = k | x) adalah estimasi probabilitas keluaran Softmax untuk kelas ke-k dalam {0 = Noise, 1 = Buy, 2 = Sell}, dan z_k(x) adalah skor logit akumulatif kelas ke-k.",
        349: (
            "Perlu ditegaskan bahwa keluaran Softmax merupakan estimasi probabilitas relatif model dan tidak otomatis menjamin keterkalibrasian sempurna. "
            "Oleh karena itu, klaim penelitian ini dibatasi pada kualitas estimasi probabilitas yang diukur melalui Log Loss dan Multiclass Brier Score, "
            "sedangkan evaluasi kalibrasi formal (seperti reliability diagram atau Expected Calibration Error) direkomendasikan sebagai pengembangan lanjutan."
        ),
        351: "di mana c_hat(x) adalah keputusan prediksi selektif; theta_edge = 0,05 adalah ambang selisih antar-arah; P_Buy_min = 0,36 dan P_Sell_min = 0,35 adalah ambang minimum arah; serta STANDBY (Reject) menunda keputusan saat pasar konsolidasi.",
        360: "4. Macro F1-Score: Rata-rata aritmetika tak terbobot dari F1-Score ketiga kelas (Kelas 0 Noise, Kelas 1 Buy, dan Kelas 2 Sell) guna mengevaluasi kinerja klasifikasi secara adil lintas ketimpangan kelas:",
        365: "6. Multiclass Brier Score: Penelitian ini menggunakan konvensi Brier Score multikelas berbasis penjumlahan selisih kuadrat vektor probabilitas Softmax terhadap vektor one-hot kelas aktual pada k dalam {0, 1, 2} (bernilai 0 jika sempurna hingga maksimum teoretis 2):",
        367: "7. One-vs-Rest (OvR) ROC-AUC & Directional ROC-AUC: Mengukur daya pisah ranking probabilitas lintas 3 kelas serta pemisahan probabilitas bersyarat Buy vs Sell pada sampel berarah (kelas 1 vs kelas 2):",
        373: (
            "Di samping analisis Normalized Relative Feature Gain, dilakukan pengujian ablasi Leave-One-Domain-Out (LODO) dengan menghilangkan satu "
            "kelompok domain fitur pada suatu waktu dan melatih ulang model pada kondisi identik. Pengujian ini bertujuan mengamati dampak empiris "
            "penghilangan masing-masing domain terhadap metrik klasifikasi (OvR-AUC, Macro F1, Log Loss) dan hasil simulasi DSS, tanpa mengasumsikan "
            "hubungan kausalitas mutlak maupun signifikansi statistik tanpa uji berulang."
        ),
        375: (
            "MetaTrader 5 (MT5) merupakan platform kuotasi dan eksekusi pasar finansial yang menyediakan antarmuka Python MetaTrader5 API. Dalam "
            "penelitian ini, pustaka tersebut digunakan secara sinkron melalui copy_rates_from_pos untuk akuisisi data historis dan demonstrasi snapshot "
            "bar tertutup pada purwarupa Decision Support System (DSS)."
        ),
        377: (
            "Tinjauan terhadap penelitian terdahulu dipetakan pada Tabel 2.1 dengan menelaah instrumen, algoritma, dimensi fitur, metrik evaluasi, serta "
            "keterbatasan metodologisnya. Secara umum, studi pada data harian atau fitur teknikal tunggal cenderung kurang menangkap dinamika likuiditas "
            "intraday M15 dan konteks intermarket secara bersamaan, sementara studi yang memakai label titik-akhir sederhana berisiko mengabaikan "
            "keterlibatan jalur risiko (path-dependent SL/TP) dan tidak menerapkan opsi tolak pada kondisi derau konsolidasi."
        ),
        382: (
            "1. Kesenjangan Formulasi Masalah (Regresi Nominal vs Klasifikasi Triple Barrier 3-Kelas): Banyak studi terdahulu memodelkan harga melalui "
            "regresi nominal atau klasifikasi biner satu langkah yang rentan terhadap lagged persistence. Penelitian ini memformulasikan tugas prediksi ke "
            "dalam klasifikasi probabilistik tiga kelas Path-Dependent Triple Barrier pada horizon H = 48 bar M15."
        ),
        383: (
            "2. Kesenjangan Integritas Temporal (Mitigasi Kebocoran Data): Pencampuran informasi intra-bar atau data intermarket tak tersinkron berisiko "
            "memicu kebocoran data. Penelitian ini menerapkan protokol pencegahan kebocoran temporal berbasis closed candle, backward as-of alignment, "
            "boundary purging 96 bar, serta memverifikasinya melalui uji Prefix Invariance dan Future Perturbation."
        ),
        384: (
            "3. Kesenjangan Dimensi Fitur Multidomain (67 Fitur REF-31): Alih-alih mengandalkan indikator teknikal XAUUSD secara terisolasi, penelitian ini "
            "mengintegrasikan 67 fitur terkurasi (32 M15/SMC kausal, 13 MTF H1/H4 & rentang, 12 intermarket DXY kausal, dan 10 proksi makro/GK/sesi)."
        ),
        385: (
            "4. Kesenjangan Keputusan Selektif dengan Reject Option: Model konvensional kerap memaksakan prediksi di setiap bar meskipun keyakinan "
            "arahnya rendah. Penelitian ini mengevaluasi Selective Prediction with Reject Option berbasis margin |P(Buy) - P(Sell)| >= 0,05 serta "
            "mengukur trade-off coverage terhadap hasil simulasi DSS."
        ),

        # BAB III: METODE PENELITIAN
        389: (
            "1. Fase Pemahaman Masalah (Business & Research Understanding): Menganalisis karakteristik non-stasioner dan derau intraday XAUUSD, "
            "merumuskan target klasifikasi probabilistik tiga kelas berbasis Path-Dependent Scale-Invariant Triple Barrier berhorizon H = 48 bar M15, "
            "serta membatasi lingkup penelitian pada evaluasi pembelajaran mesin dan Decision Support System (DSS)."
        ),
        390: (
            "2. Fase Pemahaman dan Pengumpulan Data (Data Understanding & Collection): Mengumpulkan data sekunder historis dari MetaTrader 5 API Exness "
            "untuk XAUUSD (M15, H1, H4) dan Indeks Dolar AS (DXY M15, H1, H4) dengan total pool tertutup 57.009 bar M15 (1 Juli 2024 s.d. 26 November 2026), "
            "mencakup snapshot kanonikal utama 56.670 bar, Walk-Forward 4-Fold (20.000 bar dengan Fold 4 berimpit pada Canonical 5K OOS), serta sampel unseen pasca-OOS."
        ),
        391: (
            "3. Fase Pra-pengolahan Data & Rekayasa Fitur (Data Preparation & Feature Engineering): Menyelaraskan data antar-instrumen dan multi-timeframe "
            "melalui backward as-of setelah bar tertutup tanpa .bfill(), memeriksa nilai hilang dan penggantian nol (missing-value audit: 0 NaN/Inf), "
            "merekayasa 67 Fitur Kanonikal Multidomain (REF-31), melabeli target Triple Barrier B1 (H = 48), dan mempartisi snapshot 56.670 bar secara kronologis "
            "(51.526 latih / 90,92%; 96 purging / 0,17%; 5.000 Canonical 5K OOS / 8,82%; dan 48 forward buffer / 0,08%)."
        ),
        392: (
            "4. Fase Pemodelan (Modeling & Hyperparameter Tuning): Melatih LightGBM Baseline (default), melakukan penyetelan hyperparameter defensif secara "
            "reproduktif pada validasi kronologis pra-split (41.430 latih / 96 purge / 10.000 validasi pra-OOS) untuk memperoleh LightGBM Tuned (REF-31), "
            "serta melatih model pembanding (XGBoost, Random Forest, Dummy Classifier, dan LightGBM Tuned 97F terdahulu) pada partisi latih 51.526 bar yang sama."
        ),
        393: (
            "5. Fase Evaluasi (Evaluation): Mengukur kinerja diskriminatif dan kualitas estimasi probabilitas pada Canonical 5K OOS serta Walk-Forward 4-Fold "
            "(20.000 bar) menggunakan Accuracy, Macro F1-Score, OvR ROC-AUC, Directional ROC-AUC, Log Loss, dan Multiclass Brier Score. Simulasi keputusan selektif "
            "DSS dijalankan pada pembukaan bar berikutnya (open[t+1]) dengan spread aktual dan asumsi slippage $0,20, disertai uji permutasi arah terkontrol (N = 5.000), "
            "Normalized Relative Feature Gain, dan Leave-One-Domain-Out (LODO) Ablation."
        ),
        394: (
            "6. Fase Penerapan & Verifikasi Anti-Leakage (Deployment & Verification): Membekukan bobot model (REF-31 Protocol Freeze) ke model_m15_skripsi_v31.pkl "
            "dan model_skripsi_ref31_canonical_5k.pkl, memverifikasi Prefix Invariance, Future Perturbation, Slice Parity 1.200 bar, dan Pure NumPy parity, "
            "serta menguji purwarupa Streamlit/Web Evaluator beserta TreeSHAP lokal."
        ),
        400: (
            "1. XAUUSD Timeframe M15 (Primary Timeframe): Snapshot kanonikal utama mencakup 56.670 bar M15 (1 Juli 2024 s.d. 23 November 2026 waktu server broker): "
            "51.526 bar latih (90,92%), 96 bar purging buffer (0,17%), 5.000 bar Canonical 5K OOS (8,82%, 6 September–20 November 2026), dan 48 bar forward horizon buffer "
            "(0,08%). Pool tertutup diperluas hingga 26 November 2026 15:45 (total 57.009 bar) untuk evaluasi Walk-Forward 4-Fold (20.000 bar, Fold 4 = Canonical 5K OOS) "
            "serta uji unseen pasca-OOS sepanjang 387 bar (20–26 November 2026; di mana 48 bar awal berimpit dengan forward buffer dan 339 bar sisanya murni pasca-snapshot)."
        ),
        401: "2. XAUUSD Timeframe H1 (Intermediate Context): Bar H1 XAUUSD pada rentang kronologis yang sama (~14.167 bar efektif untuk rentang kanonikal + riwayat konteks awal) ditarik dan digeser sesuai waktu penutupan bar (+1 jam) sebelum diselaraskan via backward merge_asof guna mencegah kebocoran intra-bar H1.",
        402: "3. XAUUSD Timeframe H4 (Macro Structural Context): Bar H4 XAUUSD pada rentang kronologis yang sama (~3.541 bar efektif + riwayat konteks awal) digeser sesuai waktu penutupan bar (+4 jam) sebelum diselaraskan via backward merge_asof.",
        403: "4. Indeks Dolar Amerika Serikat (DXY M15, H1, H4): Seluruh titik waktu M15 beserta konteks DXY H1 dan H4 diselaraskan secara kausal pada zona waktu broker yang sama menggunakan backward merge_asof (dengan pergeseran .shift(1) pada bar HTF DXY sebelum penggabungan).",
        405: (
            "Penelitian ini membentuk 3 variabel proksi makroekonomi berbasis jadwal kalender ekonomi AS deterministik dalam zona waktu UTC (tanpa mengakses "
            "angka rilis aktual berita maupun data eksternal pasca-waktu t) beserta rasio rezim volatilitas. Jadwal peristiwa 2024–2026 dibangkitkan secara "
            "algoritmis dalam fungsi _compute_causal_macro_features() dan dilampirkan dalam paket audit (macro_calendar_events_2024_2026.csv):"
        ),
        406: (
            "1. Macro_Pre_Event_Tension: Skor kontinu ketegangan pra-peristiwa yang terakumulasi halus dalam jendela 240 menit sebelum jadwal NFP (Jumat pertama "
            "pukul 08:30 ET), CPI/PPI pertengahan bulan (Selasa/Rabu tgl 11–15 pukul 08:30 ET), Klaim Pengangguran mingguan (Kamis), dan jadwal rilis Nov 2026 terverifikasi."
        ),
        407: "2. Macro_Danger_Zone: Penanda jendela risiko sekitar peristiwa terjadwal bernilai kontinu pada rentang -60 menit sebelum hingga +75 menit sesudah stempel waktu jadwal UTC.",
        408: "3. Macro_Volatility_Regime: Rasio volatilitas terkini ATR_14 terhadap basis volatilitas 4 hari ATR_384 (ekuivalen 96 jam M15) yang dimodulasi faktor ketegangan jadwal kalender makro.",
        411: (
            "Data XAUUSD M15 menjadi acuan indeks waktu penyelarasan. Setiap fitur prediktor dihitung menggunakan informasi yang tersedia setelah candle M15 terkait "
            "dinyatakan tertutup (indeks waktu t); keputusan prediksi diambil setelah penutupan candle t dan dieksekusi pada periode berikutnya (t+1). "
            "Data DXY diselaraskan dengan pd.merge_asof(..., direction='backward') disertai forward fill murni (ffill), sementara nilai NaN pada awal jendela rolling/SMC "
            "atau kondisi zona kosong diisi nilai netral/nol secara terkendali dan diaudit (0 NaN, 0 Inf; frekuensi nol tertinggi tercatat wajar pada indikator kejadian jarang "
            "seperti DXY_Sweep_Low_Rec12 sebesar 62,26% dan Dist_Active_OB_Bull sebesar 39,41% saat harga berada tepat di dalam zona atau netral)."
        ),
        414: "1. Data Latih (Training Set): Sebanyak 51.526 bar M15 (90,92%, indeks 0..51.525, periode 1 Juli 2024 00:00 s.d. 3 September 2026 22:30) dialokasikan sebagai data pelatihan model.",
        415: "2. Purging Buffer: Sebanyak 96 bar M15 (0,17%, indeks 51.526..51.621, periode 3 September 22:45 s.d. 6 September 23:30) dikeluarkan di batas split untuk menghindari irisan horizon 48 bar.",
        416: (
            "3. Data Uji Canonical 5K OOS & Forward Buffer: Sebanyak tepat 5.000 bar M15 (8,82%, indeks 51.622..56.621, periode 6 September 23:45 s.d. 20 November 2026 11:00) "
            "digunakan sebagai data uji utama, diikuti 48 bar forward horizon buffer (0,08%, indeks 56.622..56.669, s.d. 23 November 2026 00:00) agar seluruh observasi OOS "
            "memiliki data masa depan lengkap untuk pembentukan label. Evaluasi lanjutan Walk-Forward 4-Fold mencakup 4 blok kronologis berjumlah total 20.000 bar, di mana Fold 4 berimpit dengan Canonical 5K OOS."
        ),
        418: (
            "Pada pembentukan label Triple Barrier, target suatu observasi t bergantung pada lintasan harga selama horizon H = 48 bar M15 setelah penutupan t. "
            "Oleh karena itu, pemisahan kronologis menerapkan purging buffer 96 bar (ekuivalen i_split - H + 1 hingga i_split + H dengan H = 48) guna meminimalkan tumpang tindih label di batas partisi:"
        ),
        420: "di mana i_split adalah indeks batas pemisahan kronologis antardata latih dan data uji (sehingga total bar buangan N_purge = 48 + 48 = 96 bar M15).",
        421: "Rekayasa Fitur Multidomain (67 Fitur Kanonikal REF-31)",
        422: (
            "Rekayasa fitur mengubah deret harga OHLCV menjadi 67 fitur numerik kanonikal REF-31 yang terbagi ke dalam empat domain: 32 fitur Mikrostruktur M15, "
            "geometri SMC kausal, dan Momentum; 13 fitur Konteks Multi-Timeframe H1/H4 dan Rentang Struktural; 12 fitur Intermarket DXY Kausal; serta 10 fitur "
            "Proksi Makroekonomi, Volatilitas Garman-Klass, dan Sesi. Seluruh 67 fitur diaudit menggunakan Prefix Invariance dan Future Perturbation serta hanya memakai informasi yang tersedia setelah penutupan candle t."
        ),
        423: "Tabel 3.1 Taksonomi Lengkap 67 Fitur Kanonikal Multidomain (Protokol REF-31)",
        426: (
            "Target klasifikasi tiga kelas (Noise = 0, Buy = 1, Sell = 2) serta simulasi keputusan DSS dipisahkan secara eksplisit ke dalam lima komponen aturan "
            "berdasarkan baseline ZoneSL_V27 = clip((Close - Swing_Low_8) + 0,30*ATR_14, max(0,75*ATR_14, $2,50), max(1,50*ATR_14, max(0,75*ATR_14, $2,50))). "
            "Aturan pembentukan batas risiko dasar B1 (SL dan TP_base) dirumuskan sebagai berikut:"
        ),
        428: (
            "Pemisahan lengkap 5 aturan label & simulasi DSS protokol REF-31 sesuai implementasi kode sumber (ref31_engine.py):\n"
            "1. Aturan Pelabelan Triple Barrier (Y_t): Dihitung dari harga penutupan candle tertutup Close_t menelusuri lintasan t+1 hingga t+48. Jika dalam satu bar yang sama batas SL dan TP tersentuh sekaligus, berlaku aturan konservatif SL tersentuh lebih dulu. Label Buy (1) jika TP_Buy tersentuh lebih dulu (dan lebih cepat dibanding Sell jika keduanya TP); Sell (2) jika TP_Sell tersentuh lebih dulu; dan Noise (0) bila kedua arah gagal mencapai TP sebelum SL dalam 48 bar.\n"
            "2. Formula Risiko & Target Dasar (B1): SL_t = max(1,2 * ZoneSL_t, $10,00) dan TP_base,t = max(1,5 * SL_t, ATR_14,t) (R:R dasar 1:1,5).\n"
            "3. Aturan Dynamic TP pada Simulasi DSS: Pada saat simulasi keputusan aktif, target akhir TP_final disesuaikan oleh kondisi rezim:\n"
            "   • TrendBoost: TP_final = max(TP_base, 1,65 * SL) jika VarRatio_4_16 >= 1,05, MTF_Trend_Align searah sinyal (> 0 untuk Buy; < 0 untuk Sell), dan |P(Buy) - P(Sell)| >= 0,08.\n"
            "   • ChopLock: TP_final = min(TP_base, 1,25 * SL) jika GK_Vol_Ratio < 0,70 dan MTF_Trend_Align tidak searah dengan sinyal.\n"
            "   • Selain kedua kondisi di atas: TP_final = TP_base.\n"
            "4. Aturan Cooldown (2-Strike Cooldown 6-Bar): Apabila terjadi 2 kali kerugian bersih (net <= 0) beruntun pada arah yang sama, sistem menunda penerbitan sinyal arah tersebut selama 6 bar M15.\n"
            "5. Aturan Eksekusi & Biaya Simulasi Resmi (Sim C): Karena model mengevaluasi fitur setelah candle t tertutup, posisi simulasi dibuka pada harga pembukaan candle berikutnya (Open_(t+1)) dan dikenai biaya transaksi sebesar spread aktual bar masuk (spread_points * 0,001 USD/oz pada kuotasi 3 desimal) ditambah asumsi slippage tetap $0,20 per transaksi (rata-rata total biaya ~$0,371/transaksi). Skenario eksekusi alternatif pada Close_t dengan asumsi biaya tetap $0,35 (Sim A) turut dilaporkan di Bab IV sebagai perbandingan sensitivitas."
        ),
        430: (
            "Untuk memverifikasi transparansi perhitungan komputasional, subbab ini mendemonstrasikan ekstraksi fitur manual langkah demi langkah menggunakan "
            "sampel candle riil dari dataset Canonical 5K OOS (bar indeks 55.506, pukul 2026-11-04 08:15:00 waktu server broker, berasal dari berkas uji "
            "01_Data_Uji_Canonical_5K_OOS_5000_Bar_dan_Prediksi.csv). Tabel 3.2 menyajikan lima bar M15 berurutan beserta kuotasi DXY sinkron."
        ),
        435: "Pada bar evaluasi tertutup t (2026-11-04 08:15:00), tercatat atribut XAUUSD: Open_t = 4034.045, High_t = 4034.470, Low_t = 4026.587, Close_t = 4028.489, Close_(t-1) = 4033.962, serta konstanta eps = 1e-6:",
        436: "1. Rentang Lilin Total (Total Range): Total_Range = High_t - Low_t = 4034.470 - 4026.587 = 7.883 USD.",
        437: "2. Rentang Tubuh Lilin (Body Absolute): Body_Abs = |Close_t - Open_t| = |4028.489 - 4034.045| = 5.556 USD.",
        438: "3. Rasio Kepadatan Tubuh (Body_Ratio): Body_Ratio_t = 5.556 / (7.883 + 1e-6) = 0.7048.",
        439: "4. Rasio Sumbu Atas (Upper_Wick_Ratio): Upper_Wick = 4034.470 - 4034.045 = 0.425 USD; Upper_Wick_Ratio_t = 0.425 / 7.883 = 0.0539.",
        440: "5. Rasio Sumbu Bawah (Lower_Wick_Ratio): Lower_Wick = 4028.489 - 4026.587 = 1.902 USD; Lower_Wick_Ratio_t = 1.902 / 7.883 = 0.2413.",
        442: "True Range (TR_t) dihitung dari nilai maksimum antara (1) High_t - Low_t = 7.883, (2) |High_t - Close_(t-1)| = |4034.470 - 4033.962| = 0.508, dan (3) |Low_t - Close_(t-1)| = |4026.587 - 4033.962| = 7.375:",
        443: "TR_t = max(7.883, 0.508, 7.375) = 7.883 USD.",
        444: "Dalam pipeline real_macro_pipeline.py, ATR_14 dihitung melalui rata-rata bergerak sederhana 14 periode (rolling mean 14 bar True Range) yang pada bar t menghasilkan ATR_14 = 14.2799 USD.",
        445: "ATR_14,t = (1/14) * Sum_{k=0..13} TR_(t-k) = 14.2799 USD (dan menghasilkan batas risiko B1: SL_Buy,t = max(1,2 * ZoneSL_Buy, 10,0) = 25.7037 USD).",
        447: "ATR_Pct = ATR_14 / Close_t = 14.2799 / 4028.489 = 0.003545 (volatilitas relatif sebesar 0.3545% terhadap harga emas).",
        449: "Pelacakan struktur SMC kausal pada bar t mengevaluasi jarak terhadap zona FVG aktif serta Order Block terkonfirmasi dalam jendela MAX_AGE = 96 bar sebelumnya:",
        450: "1. Harga Low Lilin t (08:15:00): Low_t = 4026.587 USD; High_t = 4034.470 USD; Close_t = 4028.489 USD.",
        451: "2. Jarak Zona Bullish FVG Aktif (Dist_Active_FVG_Bull): Dari antrean FVG unmitigated yang terbentuk sebelumnya, jarak ternormalisasi ATR terhadap titik batas zona FVG beli aktif menghasilkan nilai +2.2636 ATR.",
        452: "Dist_Active_FVG_Bull_t = +2.2636 ATR (harga berada 2,26 ATR di atas zona FVG beli aktif yang belum termitigasi).",
        454: "Order Block kausal menerapkan delayed confirmation agar identifikasi hanya memakai candle yang telah resmi tertutup sebelum keputusan:",
        455: "1. Lilin Anchor Bearish (07:45:00): Close_(t-2) = 4022.558 < Open_(t-2) = 4025.715 (terpenuhi).",
        456: "2. Lilin Konfirmasi Bullish Ekspansif (08:00:00): Close_(t-1) = 4033.962 > Open_(t-1) = 4022.611 dengan rentang tubuh 11.351 USD (melampaui 1,25 kali rata-rata tubuh 20 bar).",
        457: "3. Evaluasi Posisi Harga terhadap Zona OB Aktif: Pada bar t (08:15:00), Low_t = 4026.587 dan Close_t = 4028.489 berada tepat di dalam rentang zona Bullish Order Block aktif [4020.438, 4028.938].",
        458: "4. Kesimpulan & Normalisasi OB (Dist_Active_OB_Bull): Karena harga sedang berada di dalam zona Bullish Order Block aktif (c >= z_lo dan l <= z_hi), jarak ternormalisasi bernilai 0.0000.",
        460: "Data Indeks Dolar DXY pada bar t (08:15:00) tercatat DXY_Close_t = 101.407 (turun tipis terhadap posisi konteks sebelumnya), dengan konteks tren H4 DXY_H4_Trend_Z = -1.4817 sigma.",
        461: "DXY_H4_Trend_Z = (DXY_H4_Close - EMA20_H4_DXY) / ATR14_H4_DXY = -1.4817 (tekanan dolar H4 melemah).",
        462: "Kopling terbalik 6-bar XAUUSD terhadap DXY (XAU_DXY_Decouple_Z) menjumlahkan imbal hasil 6 bar ternormalisasi volatilitas kedua instrumen yang pada bar t bernilai -0.6471:",
        463: "XAU_DXY_Decouple_Z_t = -0.6471, disertai rasio volatilitas Garman-Klass GK_Vol_Ratio = 1.4304, ADX_14 = 76.8001, Fibo_Dist_382 = +0.0111, dan Macro_Volatility_Regime = 1.7348.",
        473: "Penyetelan Hyperparameter dan Validasi Kronologis Pra-Split",
        474: (
            "Prosedur pemilihan hyperparameter dilakukan secara deterministik sebelum menyentuh data uji Canonical 5K OOS melalui validasi kronologis "
            "pra-split (41.430 bar latih [0..41.429], 96 bar purging buffer, dan 10.000 bar validasi historis [2 April–3 September 2026]). Pembatasan "
            "kapasitas pohon (max_depth = 4, num_leaves = 16, min_child_samples = 70) bersama regularisasi L1/L2 (reg_alpha = 2,0, reg_lambda = 6,0) dan "
            "min_split_gain = 0,02 berhasil menekan Log Loss validasi pra-split dari 1,1192 (Baseline) menjadi 1,0862 (Tuned). Konfigurasi lengkap dirangkum pada Tabel 3.5."
        ),
        479: (
            "1. XGBoost Classifier: Dikonfigurasi setara dengan kapasitas regularisasi LightGBM Tuned menggunakan n_estimators = 220, max_depth = 4, "
            "learning_rate = 0,025, subsample = 0,80, colsample_bytree = 0,60, reg_alpha = 2,0, reg_lambda = 6,0, tree_method = 'hist', "
            "eval_metric = 'mlogloss', dan random_state = 42."
        ),
        480: (
            "2. Random Forest Classifier & Dummy Classifier: Random Forest dikonfigurasi dengan n_estimators = 120, max_depth = 7, "
            "min_samples_leaf = 40, dan random_state = 42; sedangkan model acuan dasar menggunakan DummyClassifier(strategy='prior')."
        ),
        481: "Protokol Pembekuan Model (REF-31 Model Protocol Freeze)",
        482: (
            "Setelah pelatihan pada 51.526 bar selesai, bobot LightGBM Tuned (REF-31) diekspor dan dibekukan ke dalam berkas serialisasi joblib "
            "('model_skripsi_ref31_canonical_5k.pkl' khusus audit bebas-bocor <= 3 September 2026 serta 'model_m15_skripsi_v31.pkl' untuk deployment live). "
            "Tidak ada pelatihan ulang ataupun modifikasi bobot selama pengujian OOS maupun saat demonstrasi antarmuka."
        ),
        484: (
            "Subbab ini mendemonstrasikan penelusuran inferensi aktual menggunakan model beku 'model_skripsi_ref31_canonical_5k.pkl' terhadap vektor fitur "
            "riil x_t pada sampel 2026-11-04 08:15:00 (dari Tabel 3.3), mulai dari penelusuran simpul pohon pada dump model LightGBM, akumulasi skor logit "
            "tiga kelas, transformasi Softmax, hingga keputusan Selective Prediction."
        ),
        486: (
            "Nilai fitur riil pada observasi 2026-11-04 08:15:00 (bar indeks 55.506) yang dibaca oleh simpul pohon awal kelas Buy meliputi:\n"
            "• Fibo_Dist_382 = +0.0111\n"
            "• Day_Cos = -0.2225\n"
            "• ADX_14 = 76.8001\n"
            "• Dist_Support = +0.0238\n"
            "• Dist_PDH = -4.0046\n"
            "• Range_24H_Ratio = 0.0356\n"
            "• Weekly_Range_Pos = 0.7441\n"
            "• Macro_Volatility_Regime = 1.7348"
        ),
        490: (
            "Keterangan:\n"
            "• F_(M,k)(x): skor logit mentah akhir (raw margin) untuk kelas k dalam {0 = Noise, 1 = Buy, 2 = Sell} setelah M = 220 iterasi per kelas\n"
            "• F_(0,k): bias inisialisasi prior kelas k pada pohon awal dump LightGBM\n"
            "• w_(m,k)(x): nilai daun keluaran pohon iterasi ke-m kelas k pada dump model LightGBM (nilai daun pada dump sudah mencakup faktor learning rate eta = 0,025)"
        ),
        491: (
            "Berdasarkan dump model aktual (booster_.dump_model()) dari berkas 'model_skripsi_ref31_canonical_5k.pkl', berikut ditunjukkan penelusuran riil "
            "tiga pohon pertama milik kelas target Buy (k = 1, yaitu tree_index 1, 4, dan 7) untuk vektor sampel 2026-11-04 08:15:00:"
        ),
        492: (
            "1. Pohon Iterasi 1 Kelas Buy (tree_index = 1): Fibo_Dist_382 (0.0111) > 0.0021 (Kanan) -> Day_Cos (-0.2225) <= 0.8117 (Kiri) -> "
            "ADX_14 (76.8001) > 44.8843 (Kanan) -> Dist_Support (0.0238) > 0.0092 (Kanan). Mencapai daun dengan nilai w_(1,1) = -1.032171 "
            "(memuat inisialisasi prior log-odds kelas Buy)."
        ),
        493: (
            "2. Pohon Iterasi 2 Kelas Buy (tree_index = 4): Dist_PDH (-4.0046) <= -0.8008 (Kiri) -> Range_24H_Ratio (0.0356) > 0.0171 (Kanan) -> "
            "Macro_Volatility_Regime (1.7348) > 1.3315 (Kanan) -> ADX_14 (76.8001) > 55.9846 (Kanan). Mencapai daun dengan nilai w_(2,1) = -0.007807."
        ),
        494: (
            "3. Pohon Iterasi 3 Kelas Buy (tree_index = 7): Dist_PDH (-4.0046) <= -0.8008 (Kiri) -> Range_24H_Ratio (0.0356) > 0.0171 (Kanan) -> "
            "Weekly_Range_Pos (0.7441) > 0.7338 (Kanan) -> Macro_Volatility_Regime (1.7348) > 1.3392 (Kanan). Mencapai daun dengan nilai w_(3,1) = +0.001639."
        ),
        497: (
            "F_(3,1)(x) = -1.032171 + (-0.007807) + 0.001639 = -1.038339.\n\n"
            "Setelah mengakumulasi seluruh M = 220 pohon per kelas dari dump model beku REF-31 (total 660 pohon untuk 3 kelas), vektor logit mentah "
            "akhir untuk sampel 2026-11-04 08:15:00 tercatat tepat sebesar z = [z_0, z_1, z_2] = [-1.101699, -0.848767, -1.478206]."
        ),
        498: "Nilai z_1 = -0.848767 merupakan skor logit kelas Buy tertinggi dibandingkan kelas Noise (-1.101699) dan kelas Sell (-1.478206), yang selanjutnya dikonversi oleh Softmax.",
        500: "Vektor logit z = [-1.101699, -0.848767, -1.478206] ditransformasikan menjadi distribusi estimasi probabilitas tiga kelas melalui aktivasi Softmax:",
        502: "Dengan exp(-1.101699) = 0.332306, exp(-0.848767) = 0.427942, dan exp(-1.478206) = 0.228046, total penyebut bernilai 0.332306 + 0.427942 + 0.228046 = 0.988294.",
        503: "Hasil probabilitas Softmax aktual (cocok 100% dengan baris 55.506 pada CSV 5K OOS): P(Noise) = 0.336242 (33,62%), P(Buy) = 0.433011 (43,30%), dan P(Sell) = 0.230747 (23,07%).",
        505: (
            "Gerbang Selective Prediction REF-31 menghitung selisih probabilitas directional: Edge = |P(Buy|x) - P(Sell|x)| = |0.433011 - 0.230747| = 0.202264 (20,23%). "
            "Karena Edge 0,2023 >= 0,05 dan P(Buy|x) = 0,4330 >= 0,36, sistem menerbitkan sinyal BUY aktif untuk dieksekusi pada pembukaan bar berikutnya (t+1) "
            "dengan SL = $25,70 dan TP = $38,56 (label aktual sampel ini pada Canonical 5K OOS juga bernilai Buy = 1)."
        ),
        508: (
            "Keterangan:\n"
            "• Edge(x): selisih absolut keyakinan antara arah Buy dan Sell, yaitu |P(Buy|x) - P(Sell|x)|\n"
            "• Ambang resmi REF-31: theta_edge = 0,05 (5%), P_Buy_min = 0,36 (36%), dan P_Sell_min = 0,35 (35%)\n"
            "• Decision(x) = BUY / SELL / STANDBY: diterbitkan pada penutupan candle t dan dieksekusi simulasi pada pembukaan candle t+1"
        ),
        510: (
            "Kinerja klasifikasi dan kualitas estimasi probabilitas model dievaluasi pada data uji Canonical 5K OOS (5.000 lilin M15, 6 September–20 November 2026) "
            "serta Walk-Forward 4-Fold (20.000 lilin M15 di mana Fold 4 berimpit dengan 5K OOS) menggunakan metrik diskriminatif, probabilistik, dan simulasi selektif berikut:"
        ),
        511: "1. Confusion Matrix 3×3 & Metrik Klasifikasi: Menghitung tabulasi silang tiga kelas aktual [0, 1, 2] terhadap prediksi [0, 1, 2] untuk Accuracy dan Macro F1-Score.",
        514: "4. One-vs-Rest (OvR) ROC-AUC & Directional ROC-AUC: Mengukur daya pisah lintas 3 kelas serta pemisahan rasio probabilitas Buy versus Sell pada sampel berarah.",
        515: "5. Normalized Relative Feature Gain: Menghitung kontribusi relatif split gain dari seluruh 67 fitur kanonikal REF-31.",
        516: "6. Leave-One-Domain-Out (LODO) Ablation: Mengukur dampak empiris penghilangan satu domain fitur sekaligus terhadap metrik klasifikasi 5K serta simulasi DSS 5K dan 20K.",
        519: "Pada mekanisme selective prediction, proporsi bar uji yang lolos memenuhi kriteria gerbang seleksi (coverage) dirumuskan sebagai berikut:",
        523: (
            "Keterangan:\n"
            "• N: total jumlah sampel data uji (N = 5.000 pada Canonical OOS)\n"
            "• N_accepted(θ): jumlah bar yang memenuhi ambang gerbang selektif (berbeda dari jumlah transaksi simulasi yang dipengaruhi durasi posisi & cooldown)\n"
            "• A_θ: himpunan indeks observasi yang lolos ambang seleksi θ\n"
            "• 1(·): fungsi indikator bernilai 1 jika kondisi benar dan 0 jika salah\n"
            "• y_hat_i: label prediksi kelas; y_i: label ground truth aktual\n\n"
            "Metrik probabilistik dan uji acak terkontrol tambahan meliputi:\n"
            "1. Multiclass LogLoss = -(1/N) * Sum_i Sum_{k=0..2} 1(y_i = k) * ln(p_{i,k})\n"
            "2. Multiclass Brier Score (rentang [0, 2]) = (1/N) * Sum_i Sum_{k=0..2} (p_{i,k} - 1(y_i = k))^2\n"
            "3. Macro F1-Score 3 Kelas = (F1_0 + F1_1 + F1_2) / 3 serta OvR ROC-AUC & Directional ROC-AUC\n"
            "4. Controlled Direction-Permutation Null Test (N = 5.000 permutasi acak arah pada stempel waktu entry, SL, Dynamic TP, cooldown, dan biaya yang identik)."
        ),
        526: "Pengujian utama dilakukan pada Canonical 5K OOS (5.000 bar, 6 September–20 November 2026) yang dipisahkan oleh purging buffer 96 bar, diperluas ke Walk-Forward 4-Fold (20.000 bar, Fold 4 = 5K OOS), serta dievaluasi pada data unseen pasca-OOS (387 bar, 20–26 November 2026).",
        531: "Rancangan Antarmuka Purwarupa Pengujian Inferensi AI (Evaluator Model Sempro)",
        532: (
            "Sistem dilengkapi purwarupa antarmuka uji inferensi berbasis Python (Streamlit Decision Inspector & TradingView Web Workbench) yang terisolasi "
            "dari bot eksekusi komersial. Antarmuka menerima pemilihan atau unggahan paket CSV OOS maupun snapshot tertutup MT5, menampilkan grafik candlestick "
            "kausal dengan proyeksi Entry, SL, dan TP, distribusi Softmax serta indikator Edge >= 5%, penjelasan lokal TreeSHAP Top-10, dan replay forward 48 bar."
        ),
        535: "1. Mengumpulkan data historis XAUUSD (M15, H1, H4) dan DXY (M15, H1, H4) dari MT5 Exness (snapshot kanonikal 56.670 bar 1 Juli 2024–23 November 2026, diperluas hingga 26 November 2026).",
        537: "3. Mengalokasikan jendela pemanasan (warm-up window) minimal 384 bar (hingga 1.200 bar pada evaluasi slice) untuk konvergensi indikator jangka panjang (ATR-384, Weekly Range 480, serta konteks H1/H4).",
        538: "4. Merekayasa 67 Fitur Kanonikal Multidomain (REF-31) secara deterministik hanya dari informasi yang tersedia setelah candle t tertutup serta memeriksa ketiadaan NaN/Inf.",
        539: "5. Membentuk target tiga kelas (Noise, Buy, Sell) menggunakan Path-Dependent Scale-Invariant Triple Barrier B1 (H = 48 bar, SL-first intrabar conservative rule).",
        540: "6. Membagi 56.670 bar secara kronologis menjadi data latih (51.526 bar / 90,92%), purging buffer (96 bar / 0,17%), Canonical 5K OOS (5.000 bar / 8,82%), dan forward buffer (48 bar / 0,08%).",
        542: "8. Melatih LightGBM Baseline (default) pada 51.526 bar data latih.",
        543: "9. Melakukan penyetelan hyperparameter defensif pada validasi kronologis pra-split (41.430 latih / 96 purge / 10.000 validasi) untuk membangun LightGBM Tuned REF-31.",
        544: "10. Melatih model pembanding (XGBoost, Random Forest, Dummy Classifier, dan LightGBM Tuned 97F) pada partisi latih 51.526 bar yang identik.",
        545: "11. Membekukan bobot model REF-31 ke berkas serialisasi joblib ('model_skripsi_ref31_canonical_5k.pkl' & 'model_m15_skripsi_v31.pkl') beserta evaluator Pure NumPy.",
        546: "12. Mengevaluasi performa pada Canonical 5K OOS dan Walk-Forward 20K OOS (simulasi Sim C Next-Bar Open + spread aktual + $0,20 slippage), melakukan uji permutasi arah 5.000x, Feature Gain, dan LODO 5K/20K.",
        547: "13. Menjalankan suite anti-leakage (Prefix Invariance, Future Perturbation, Slice Parity), stress test (Wick Shock 1,5x, Friction $1,00, Monte Carlo 10.000x, Unseen), dan verifikasi purwarupa demo.",

        # BAB IV: HASIL PENGUJIAN DAN PEMBAHASAN
        551: (
            "Tahap akuisisi data sekunder deret waktu finansial dilakukan melalui MetaTrader 5 Python API terhubung ke server Exness untuk instrumen "
            "XAUUSD (M15, H1, H4) dan DXY (M15, H1, H4). Snapshot kanonikal utama berjumlah 56.670 bar M15 (1 Juli 2024 00:00 s.d. 23 November 2026 00:00; "
            "bagian hingga akhir OOS 20 November 2026 mencakup 56.622 bar), dan pool tertutup dibekukan hingga 26 November 2026 15:45 (total 57.009 bar) "
            "guna mendukung pengujian unseen serta verifikasi reproduktif dalam paket audit. Kuotasi XAUUSD server memakai presisi 3 desimal (point = 0,001; 0,01 lot = 1 oz)."
        ),
        552: (
            "Penyelarasan intermarket dan multi-timeframe menggunakan backward as-of merge setelah bar terkait selesai terbentuk (ffill kausal murni tanpa .bfill()). "
            "Audit nilai hilang/kosong pada matriks 67 fitur mengonfirmasi 0 nilai NaN maupun Inf, sementara persentase nilai nol alami pada fitur kejadian diskrit "
            "mencapai 62,26% pada DXY_Sweep_Low_Rec12 dan 39,41% pada Dist_Active_OB_Bull (saat harga berada di dalam zona atau netral). Partisi kronologis utama "
            "terbagi atas: Data Latih 51.526 bar (90,92%; distribusi y3: Noise 31,73%, Buy 35,56%, Sell 32,71%), Purging Buffer 96 bar (0,17%), Canonical 5K OOS "
            "5.000 bar (8,82%, 6 September–20 November 2026; y3: Noise 23,30%, Buy 32,28%, Sell 44,42%), serta Forward Horizon Buffer 48 bar (0,08%). "
            "Pengujian sekunder mencakup Walk-Forward 4-Fold (20.000 bar Jan–Nov 2026, Fold 4 = Canonical 5K OOS) dan sampel unseen 387 bar (20–26 November 2026)."
        ),
        554: (
            "Berdasarkan Tabel 4.1 (56.622 bar hingga akhir OOS 20 November 2026), kurtosis ekses imbal hasil logaritmik XAUUSD mencapai 45,74 (skewness -0,60) "
            "dan DXY mencapai 32,90, yang menunjukkan distribusi ekor tebal (fat-tails). Sementara itu, spread kuotasi broker rata-rata tercatat sebesar 135,18 poin "
            "(setara $0,135/oz pada presisi point = 0,001) dengan lonjakan maksimum 2.346,00 poin ($2,346/oz). Fakta spread riil ini mendasari penetapan model "
            "biaya Sim C resmi (spread aktual bar entry + asumsi slippage $0,20/trade, rata-rata total biaya $0,371/transaksi pada 0,01 lot)."
        ),
        557: (
            "Pelatihan dieksekusi pada Python 3.13 (LightGBM 4.7.0, XGBoost, Scikit-Learn). Penyetelan hyperparameter pada validasi kronologis pra-split "
            "(41.430 latih / 96 purge / 10.000 validasi [2 April–3 September 2026]) menurunkan Log Loss dari 1,1192 (Baseline) menjadi 1,0862 (Tuned REF-31) "
            "dan Brier Score dari 0,6824 menjadi 0,6594 (OvR-AUC naik dari 0,5281 ke 0,5358) sebelum model dilatih ulang pada seluruh 51.526 bar pra-split."
        ),
        558: (
            "Pada pelatihan final 51.526 bar, LightGBM Baseline tanpa pembatasan kedalaman pohon menunjukkan kecenderungan menghafal derau lokal (Log Loss OOS "
            "membengkak menjadi 1,0953 mendekati Dummy Prior 1,0976, dengan MaxDD DSS $559,90 pada Sim C). Sebaliknya, arsitektur defensif LightGBM Tuned REF-31 "
            "hanya membutuhkan waktu latih 1,75 detik serta mencatat Log Loss OOS 1,0780 dan Brier Score 0,6538."
        ),
        560: (
            "Evaluasi komparatif dieksekusi pada Canonical 5K OOS (5.000 bar, 6 September–20 November 2026) terhadap lima model pembanding pada partisi dan "
            "pelabelan yang identik, termasuk versi terdahulu 97 fitur (LightGBM Tuned 97F). Simulasi DSS resmi menggunakan protokol kausal Sim C "
            "(entry pada pembukaan bar berikutnya open[t+1] dengan spread aktual bar + asumsi slippage $0,20/transaksi). Hasil dirangkum pada Tabel 4.2."
        ),
        562: (
            "Berdasarkan Tabel 4.2, LightGBM Tuned REF-31 (67F) mencatat kinerja terbaik pada sebagian besar metrik klasifikasi dan kualitas probabilitas: "
            "Accuracy 40,26%, Macro F1-Score 37,19%, OvR ROC-AUC 0,5489, Log Loss terendah 1,0780, dan Brier Score terbaik 0,6538. Model usulan juga mengungguli "
            "arsitektur 97 fitur terdahulu pada kondisi eksperimen identik (Acc 39,34%, F1 35,99%, OvR-AUC 0,5464, Sim C PnL +$328,29, waktu latih 2,61s vs 1,75s). "
            "Namun demikian, nilai Directional ROC-AUC REF-31 sebesar 0,5294 masih sedikit lebih rendah daripada LightGBM Baseline (0,5305), sehingga penyetelan "
            "model tidak menghasilkan keunggulan mutlak di seluruh metrik. Confusion Matrix 3×3 (baris aktual [0,1,2], kolom prediksi [0,1,2]) adalah "
            "[[221, 496, 448], [196, 796, 622], [269, 956, 996]]. Pada simulasi DSS (dibedakan tegas dari 2.408 bar atau 48,2% coverage gerbang seleksi), aturan "
            "durasi posisi dan cooldown mengeksekusi 288 transaksi simulasi Sim C dengan WR 45,83%, net PnL +$471,95 (PF 1,23; MaxDD $139,64)—konsisten dengan "
            "referensi Sim A close[t] (289 transaksi, WR 46,02%, +$483,38). Pada Walk-Forward 4-Fold 20K (dengan Fold 4 berimpit pada 5K OOS), tercatat "
            "F1 +$487,18 (WR 41,95%), F2 +$223,34 (WR 42,07%), F3 +$484,50 (WR 46,76%), dan F4 +$471,95 -> total 1.262 transaksi, WR 43,90%, +$1.663,93 "
            "(PF 1,13; MaxDD $446,66; 10/11 bulan hijau, Oktober -$35,89). Pada Controlled Direction-Permutation Null Test (N = 5.000 permutasi arah pada 1.262 "
            "stempel waktu entry yang identik), diperoleh rata-rata -$109,81 (Std $874,94; 95% CI [-$1.884,91, +$1.599,42]), dan REF-31 mengungguli 98,0% "
            "permutasi acak (beat-rate = 2,00%; empirical p-value = 0,0202). Seluruh angka PnL bersifat hasil simulasi dengan asumsi eksekusi dan biaya tersebut."
        ),
        564: (
            "Untuk mengamati dampak penyaringan abstensi terhadap kualitas sinyal simulasi DSS, dilakukan variasi gerbang seleksi (Selective Gate Sweep) pada "
            "Canonical 5K OOS dan Walk-Forward 20K (dengan Fold 4 = 5K OOS) menggunakan protokol eksekusi Sim C (open[t+1] + spread aktual + $0,20 slippage). "
            "Hasil lengkap disajikan pada Tabel 4.3."
        ),
        565: "Tabel 4.3 Evaluasi Trade-off Gerbang Selektif (Edge & Ambang Keyakinan), Coverage, dan Hasil Simulasi DSS (Sim C)",
        566: (
            "Tabel 4.3 membedakan secara jelas coverage prediksi (jumlah bar yang lolos gerbang) dengan jumlah transaksi simulasi yang benar-benar terbuka. "
            "Tanpa filter (em >= 0,00, coverage 100% / 5.000 bar), simulasi 5K mengeksekusi 361 transaksi (+$333,49, MaxDD $290,33) namun di 20K OOS mengalami "
            "MaxDD $1.171,95 (13x rugi beruntun). Gerbang resmi REF-31 (em >= 0,05, P_Buy >= 0,36 / P_Sell >= 0,35) meloloskan 48,2% bar (2.408 dari 5.000 bar) "
            "dan menghasilkan 288 transaksi di 5K OOS (+$471,95, PF 1,23, MaxDD $139,64) serta menurunkan MaxDD 20K sebesar 62% menjadi $446,66 (MaxL 8x, +$1.663,93). "
            "Pengetatan berlebih pada em >= 0,08 justru melemahkan hasil 5K menjadi -$50,34, sedangkan em >= 0,12 menyusutkan cakupan bar ke 14,4%."
        ),
        568: (
            "Analisis Normalized Relative Feature Gain dihitung pada model Canonical Train (51.526 bar) untuk memetakan distribusi penurunan split loss lintas "
            "67 fitur (daftar lengkap 67 fitur tersedia pada lampiran paket audit CSV/XLSX, sedangkan Top-15 dirangkum pada Tabel 4.4)."
        ),
        570: (
            "Berdasarkan Tabel 4.4, fitur konteks jangka panjang dan volatilitas mendominasi peringkat gain teratas, antara lain Range_24H_Ratio (8,89%), "
            "Trend_H4_Bull (8,87%), ATR_Pct (7,31%), DXY_H4_Trend_Z (6,27%), dan Dist_PDH (5,00%). Lima belas fitur teratas menyumbang 68,43% total gain dan "
            "tersebar lintas keempat domain fitur (MTF H1/H4, Intermarket DXY, Proksi Makro/GK, dan Siklus Sesi)."
        ),
        572: (
            "Untuk mengkaji dampak empiris penghilangan masing-masing domain fitur terhadap klasifikasi dan simulasi DSS, dilakukan eksperimen ablasi "
            "Leave-One-Domain-Out (LODO) pada seluruh 5 varian untuk 5K OOS maupun 20K WFA secara lengkap menggunakan konfigurasi Sim C (Tabel 4.5)."
        ),
        574: (
            "Hasil LODO pada Tabel 4.5 menunjukkan dampak penghilangan yang tidak seragam antardomain: (1) penghilangan domain Multi-Timeframe H1/H4 & rentang "
            "memicu penurunan paling tajam pada klasifikasi maupun simulasi DSS (OvR-AUC jatuh ke 0,5211, Macro F1 ke 33,92%, PnL 5K menjadi -$28,94, serta "
            "bulan hijau 20K menyusut dari 10/11 ke 4/11 dengan MaxDD $1.011,71); (2) penghilangan Proksi Makro/Sesi menurunkan OvR-AUC dan Macro F1 paling dalam "
            "(0,5177 dan 33,67%); (3) penghilangan DXY sedikit meningkatkan metrik klasifikasi 5K (OvR-AUC 0,5558, Macro F1 37,27%) tetapi menurunkan hasil simulasi "
            "DSS (5K turun ke +$151,85 dan 20K ke +$886,92); (4) penghilangan seluruh 32 fitur M15/SMC justru meningkatkan PnL simulasi pada jendela ini (+$579,58 di 5K; "
            "+$2.164,76 di 20K) meskipun menurunkan kualitas metrik klasifikasi inti (OvR-AUC turun 0,5489 -> 0,5424; Macro F1 turun 37,19% -> 35,56%; LogLoss "
            "membengkak 1,0780 -> 1,0851) dan menggandakan rentetan rugi maksimum 20K dari 8x menjadi 16x. Oleh karena itu, temuan LODO dimaknai sebagai dampak "
            "empiris perbedaan peran domain (bukan klaim bahwa seluruh domain meningkatkan setiap metrik secara seragam maupun bukti signifikansi statistik tanpa pengujian berulang)."
        ),
        576: (
            "Pengujian verifikasi kode, anti-leakage, dan ketahanan simulasi dijalankan langsung terhadap snapshot beku terlampir melalui suite uji reproduktif: "
            "Prefix Invariance, Future Perturbation, Slice Parity 1.200 bar, Pure NumPy parity, Controlled Direction-Permutation Null Test (N = 5.000), "
            "Stress Test 1.5x Wick Shock, Friction $1,00/trade, Monte Carlo Bootstrap 10.000x, dan uji unseen pasca-OOS (Tabel 4.6)."
        ),
        578: (
            "Tabel 4.6 merangkum hasil uji terukur secara transparan: (1) Prefix Invariance dan Future Perturbation (korupsi harga/DXY/HTF seluruh bar setelah "
            "3 September 2026) menghasilkan deviasi tepat 0,000e+00 pada seluruh 67 fitur; (2) Slice Parity 1.200 bar dan Pure NumPy parity masing-masing mencatat "
            "selisih 6,383e-09 dan 0,000e+00; (3) pada Controlled Direction-Permutation Test (N = 5.000) pada 1.262 timestamp identik, REF-31 (+$1.663,93) melampaui "
            "98,0% permutasi acak (p-value = 0,0202); (4) pada Stress Test 1.5x Wick Shock dengan eksekusi ketat Sim C open[t+1], simulasi menunjukkan kerentanan "
            "di titik impas negatif (PnL -$92,96, WR 40,63%, PF 0,99), sedangkan pada kenaikan biaya tetap Friction $1,00/trade masih mencatat PnL +$877,47 (PF 1,07) "
            "dan Monte Carlo 10.000x mencatat 82,75% kuartal positif (median +$395,16; RoR modal $500 sebesar 5,42%); serta (5) pada periode unseen 387 bar "
            "(20–26 November 2026, dengan trade ledger CSV terlampir) tercatat 35 transaksi simulasi Sim C (WR 48,57%, +$103,89, PF 1,32, MaxDD $75,99; "
            "sub-blok 339 bar pasca-forward-buffer 23–26 Nov mencatat 28 transaksi, WR 46,43%, +$60,53). Seluruh hasil transaksi adalah simulasi di bawah asumsi biaya Sim C."
        ),
        580: (
            "Pembahasan temuan utama penelitian mencakup tiga aspek. Pertama, penegakan protokol pencegahan kebocoran temporal—penghitungan fitur pasca-penutupan candle, "
            "pergeseran waktu tutup HTF, backward as-of DXY, dan purging buffer 96 bar—yang lolos uji Prefix Invariance serta Future Perturbation (deviasi 0,000e+00) "
            "menghasilkan metrik klasifikasi OOS yang jujur (Accuracy 40,26%, Macro F1 37,19%, OvR-AUC 0,5489). Capaian moderat ini mencerminkan realitas derau tinggi "
            "data intraday XAUUSD dan kontras dengan laporan backtest berakurasi semu tinggi akibat kebocoran masa depan."
        ),
        581: (
            "Kedua, pembatasan kapasitas ansambel pada LightGBM Tuned REF-31 (max_depth = 4, num_leaves = 16, min_child_samples = 70, reg_alpha = 2,0, reg_lambda = 6,0) "
            "terverifikasi pada validasi pra-split (Log Loss turun 1,1192 -> 1,0862) serta mengungguli arsitektur 97 fitur sebelumnya dan pembanding lain pada sebagian "
            "besar metrik 5K OOS dengan latensi latih 1,75 detik, meskipun Directional ROC-AUC (0,5294) tetap sedikit di bawah Baseline (0,5305)."
        ),
        582: (
            "Ketiga, integrasi Selective Prediction with Reject Option berbasis margin |P(Buy) - P(Sell)| >= 0,05 berhasil menyaring 51,8% bar ambigu ke status STANDBY, "
            "mengendalikan rentetan rugi dan drawdown jangka panjang (MaxDD 20K turun 62% dari $1.171,95 ke $446,66 pada Sim C), serta melampaui 98,0% permutasi arah "
            "terkontrol (p = 0,0202). Namun, uji kejut 1.5x Wick Shock (-$92,96 / PF 0,99) menunjukkan keterbatasan ketahanan terhadap pelebaran sumbu ekstrem saat eksekusi next-open."
        ),

        # BAB V: PENUTUP
        585: (
            "Berdasarkan perancangan sistem, eksekusi eksperimen terkendali pada Canonical 5K OOS (serta Walk-Forward 4-Fold 20K dan unseen), uji anti-leakage, "
            "dan pembahasan pada bab sebelumnya, berikut disampaikan empat kesimpulan penelitian yang berkorespondensi langsung dengan keempat rumusan masalah:"
        ),
        591: (
            "1. Saran Metodologis dan Akademis: Penelitian lanjutan disarankan menambahkan pengujian kalibrasi probabilitas formal (reliability diagram dan Expected "
            "Calibration Error / Conformal Prediction), mengeksplorasi integrasi fitur sentimen teks rilis berita aktual sebagai pengayaan di luar proksi jadwal kalender, "
            "serta melakukan uji permutasi blok berulang untuk evaluasi signifikansi ablasi fitur LODO."
        ),
        592: (
            "2. Saran Teknis dan Implementasi Sistem: Pada penerapan uji jalan prospektif (paper trading), disarankan mengintegrasikan pencatatan live spread dan "
            "slippage aktual multi-broker secara waktu nyata serta menjalankan pipeline inferensi terisolasi pada lingkungan server terpadu dengan pemantauan latensi otomatis."
        ),
    }

    for p_idx, new_txt in text_updates.items():
        if p_idx < len(P):
            set_para_text_keep_style(P[p_idx], new_txt)

    # =========================================================================
    # 3. PERBAIKAN & KONVERSI RUMUS MENJADI NATIVE WORD OMML (<m:oMath>)
    # =========================================================================
    # Bab II (2.1)..(2.42) & Bab III (3.1)..(3.9)
    omml_updates = [
        # Bab II
        (241, r"R_t = \ln\left(\frac{P_t}{P_{t-1}}\right)", "(2.1)"),
        (259, r"\text{EMA}_n(t) = \alpha C_t + (1 - \alpha)\text{EMA}_n(t - 1)", "(2.2)"),
        (260, r"\alpha = \frac{2}{n + 1}", "(2.3)"),
        (264, r"\Delta C_t = C_t - C_{t-1}", "(2.4)"),
        (265, r"\text{Gain}_t = \max(\Delta C_t,\; 0)", "(2.5)"),
        (266, r"\text{Loss}_t = \max(-\Delta C_t,\; 0)", "(2.6)"),
        (267, r"\text{RS}_n(t) = \frac{\text{AverageGain}_n(t)}{\text{AverageLoss}_n(t) + \varepsilon}", "(2.7)"),
        (268, r"\text{RSI}_n(t) = 100 - \frac{100}{1 + \text{RS}_n(t)}", "(2.8)"),
        (272, r"\text{StochRSI}_t = \frac{\text{RSI}_t - \min(\text{RSI}_n)}{\max(\text{RSI}_n) - \min(\text{RSI}_n) + \varepsilon}", "(2.9)"),
        (273, r"\text{StochRSI}_{K,t} = \text{StochRSI}_t \times 100", "(2.10)"),
        (274, r"\text{StochRSI}_{D,t} = \text{SMA}_m(\text{StochRSI}_{K,t})", "(2.11)"),
        (278, r"\text{BB}_{\text{Middle},t} = \text{SMA}_n(C_t)", "(2.12)"),
        (279, r"\text{BB}_{\text{Upper},t} = \text{SMA}_n(C_t) + k\,\sigma_n(t)", "(2.13)"),
        (280, r"\text{BB}_{\text{Lower},t} = \text{SMA}_n(C_t) - k\,\sigma_n(t)", "(2.14)"),
        (282, r"\text{BB_Pos}_t = \frac{C_t - \text{BB}_{\text{Lower},t}}{\text{BB}_{\text{Upper},t} - \text{BB}_{\text{Lower},t} + \varepsilon}", "(2.15)"),
        (283, r"\text{BB_Bandwidth}_t = \frac{\text{BB}_{\text{Upper},t} - \text{BB}_{\text{Lower},t}}{\text{BB}_{\text{Middle},t} + \varepsilon}", "(2.16)"),
        (286, r"\text{TR}_t = \max\left(H_t - L_t,\; |H_t - C_{t-1}|,\; |L_t - C_{t-1}|\right)", "(2.17)"),
        (287, r"\text{ATR_Pct}_t = \frac{\text{ATR}_n(t)}{C_t + \varepsilon}", "(2.18)"),
        (293, r"\text{Bull_FVG}_t = \begin{cases} 1, & \text{Low}_t > \text{High}_{t-2} \\ 0, & \text{lainnya} \end{cases}", "(2.19)"),
        (295, r"\text{Bear_FVG}_t = \begin{cases} 1, & \text{High}_t < \text{Low}_{t-2} \\ 0, & \text{lainnya} \end{cases}", "(2.20)"),
        (299, r"\text{OB_Bull}_t = \begin{cases} 1, & (C_{t-2} < O_{t-2}) \land (C_{t-1} > O_{t-1}) \land (|C_{t-1} - O_{t-1}| \ge 1.5\,\overline{\text{Body}}_{20}) \\ 0, & \text{lainnya} \end{cases}", "(2.21)"),
        (308, r"\text{Purge_Set} = \left\{ i \;\middle|\; i_{\text{split}} - H + 1 \le i \le i_{\text{split}} + H \right\},\quad H = 48", "(2.22)"),
        (312, r"SL_t = \max(1.2 \cdot \text{ZoneSL}_t,\; 10.0),\quad TP_t = \max(1.5 \cdot SL_t,\; \text{ATR}_{14,t})", "(2.23)"),
        (315, r"Y_t = \begin{cases} 1\;(\text{Buy}), & \text{TP}_{\text{Buy}} \text{ tersentuh duluan} \\ 2\;(\text{Sell}), & \text{TP}_{\text{Sell}} \text{ tersentuh duluan} \\ 0\;(\text{Noise}), & \text{lainnya dalam } H = 48 \text{ bar} \end{cases}", "(2.24)"),
        (321, r"\mathcal{L}^{(t)} = \sum_{i=1}^{N} \ell\left(y_i,\; \hat{y}_i^{(t-1)} + f_t(x_i)\right) + \Omega(f_t)", "(2.25)"),
        (324, r"\Omega(f_t) = \gamma T + \frac{1}{2}\lambda \sum_{j=1}^{T} w_j^2 + \alpha \sum_{j=1}^{T} |w_j|", "(2.26)"),
        (327, r"\tilde{\mathcal{L}}^{(t)} \approx \sum_{i=1}^{N} \left[ g_i f_t(x_i) + \frac{1}{2} h_i f_t^2(x_i) \right] + \Omega(f_t)", "(2.27)"),
        (330, r"g_{i,k} = p_{i,k} - \mathbb{I}(y_i = k)", "(2.28)"),
        (332, r"h_{i,k} = 2\,p_{i,k}\,(1 - p_{i,k})", "(2.29)"),
        (335, r"w_j^* = -\frac{\sum_{i \in I_j} g_i}{\sum_{i \in I_j} h_i + \lambda}", "(2.30)"),
        (337, r"G = \frac{1}{2}\left[\frac{(\sum_{i \in L} g_i)^2}{\sum_{i \in L} h_i + \lambda} + \frac{(\sum_{i \in R} g_i)^2}{\sum_{i \in R} h_i + \lambda} - \frac{(\sum_{i \in I} g_i)^2}{\sum_{i \in I} h_i + \lambda}\right] - \gamma", "(2.31)"),
        (347, r"P(Y = k \mid x) = \frac{\exp(z_k(x))}{\sum_{j=0}^{2} \exp(z_j(x))},\quad k \in \{0, 1, 2\}", "(2.32)"),
        (350, r"\hat{c}(x) = \begin{cases} \text{BUY}, & P_1 - P_2 \ge 0.05 \land P_1 \ge 0.36 \\ \text{SELL}, & P_2 - P_1 \ge 0.05 \land P_2 \ge 0.35 \\ \text{STANDBY}, & \text{lainnya} \end{cases}", "(2.33)"),
        (355, r"\text{Accuracy} = \frac{1}{N}\sum_{i=1}^{N} \mathbb{I}(\hat{y}_i = y_i)", "(2.34)"),
        (357, r"\text{Precision}_k = \frac{TP_k}{TP_k + FP_k}", "(2.35)"),
        (359, r"\text{Recall}_k = \frac{TP_k}{TP_k + FN_k}", "(2.36)"),
        (361, r"F1_k = \frac{2 \times \text{Precision}_k \times \text{Recall}_k}{\text{Precision}_k + \text{Recall}_k},\quad k \in \{0, 1, 2\}", "(2.37)"),
        (362, r"\text{Macro F1} = \frac{F1_0 + F1_1 + F1_2}{3}", "(2.38)"),
        (364, r"\text{LogLoss} = -\frac{1}{N}\sum_{i=1}^{N}\sum_{k=0}^{2} \mathbb{I}(y_i = k)\ln(p_{i,k})", "(2.39)"),
        (366, r"\text{Brier} = \frac{1}{N}\sum_{i=1}^{N}\sum_{k=0}^{2} \left(p_{i,k} - \mathbb{I}(y_i = k)\right)^2", "(2.40)"),
        (368, r"\text{OvR_AUC} = \frac{1}{3}\sum_{k=0}^{2} \text{AUC}_k", "(2.41)"),
        (371, r"\text{Gain}_{\text{norm}}(f) = \frac{\sum \Delta L_f}{\sum \Delta L_{\text{total}}} \times 100\%", "(2.42)"),
        # Bab III
        (419, r"\text{Purge_Set} = \left\{ i \;\middle|\; i_{\text{split}} - 47 \le i \le i_{\text{split}} + 48 \right\},\quad N_{\text{purge}} = 96", "(3.1)"),
        (427, r"SL_{\text{Buy},t} = \max\left(1.2 \cdot \text{ZoneSL}_{\text{Buy},t},\; 10.0\right),\quad TP_{\text{base},t} = \max\left(1.5 \cdot SL_t,\; \text{ATR}_{14,t}\right)", "(3.2)"),
        (489, r"F_{M,k}(x) = F_{0,k} + \sum_{m=1}^{220} w_{m,k}(x)", "(3.3)"),
        (501, r"P(Y = k \mid x) = \frac{\exp(z_k)}{\sum_{j=0}^{2} \exp(z_j)},\quad k \in \{0, 1, 2\}", "(3.4)"),
        (506, r"\text{Edge}(x) = \left|P(\text{Buy} \mid x) - P(\text{Sell} \mid x)\right|", "(3.5)"),
        (507, r"\text{Decision}(x) = \begin{cases} \text{BUY}, & \text{Edge}(x) \ge 0.05 \land P(\text{Buy}\mid x) \ge 0.36 \\ \text{SELL}, & \text{Edge}(x) \ge 0.05 \land P(\text{Sell}\mid x) \ge 0.35 \\ \text{STANDBY}, & \text{lainnya} \end{cases}", "(3.6)"),
        (518, r"\text{DA} = \frac{\sum_{i=1}^{N} \mathbb{I}(\hat{y}_i = y_i)}{N} \times 100\%", "(3.7)"),
        (520, r"\text{Coverage}(\theta) = \frac{N_{\text{accepted}}(\theta)}{N} \times 100\%", "(3.8)"),
        (522, r"\text{SelectiveAccuracy}(\theta) = \frac{\sum_{i \in A_\theta} \mathbb{I}(\hat{y}_i = y_i)}{|A_\theta|} \times 100\%", "(3.9)"),
    ]

    for p_idx, ltx, num in omml_updates:
        set_omml_equation(P[p_idx], ltx, num)
    print(f"[2/4] {len(text_updates)} paragraf teks + {len(omml_updates)} persamaan Word OMML native berhasil disinkronkan.")

    # =========================================================================
    # 4. PERBAIKAN SELURUH TABEL (Table 0 .. Table 12) DENGAN GAYA TERJAGA
    # =========================================================================
    T = doc.tables

    # Table 0 (R14 State of the Art)
    t0_r14 = [
        "14",
        "Penelitian Ini (2026)",
        "XAUUSD M15 (56.670 Candle + 387 Unseen)",
        "LightGBM Baseline vs Tuned REF-31 (3-Class) & 97F",
        "67 Fitur Kanonikal Multidomain (REF-31)",
        "Acc, Macro F1, OvR-AUC, Dir-AUC, LogLoss, Brier, Sim C DSS",
        "Protokol kausal: closed candle, backward as-of DXY/HTF, Triple Barrier B1 (H=48), purging 96 bar, selective gate, Permutation Test (N=5.000).",
    ]
    for ci, v in enumerate(t0_r14):
        set_cell_text_keep_style(T[0].rows[14].cells[ci], v)

    # Table 1 (Tabel 3.1 Taksonomi 67 Fitur Kanonikal REF-31)
    write_table_rows(
        T[1],
        ["No", "Nama Fitur Kanonikal (REF-31)", "Formulasi Matematis / Definisi Kausal", "Kategori Informasi & Peranan"],
        FEATURES_67_ROWS,
    )

    # Table 2 (Tabel 3.2 Sampel Data Historis Riil 2026-11-04 07:15..08:15 dari Canonical 5K OOS)
    write_table_rows(
        T[2],
        ["Bar (t)", "Waktu Server", "Open ($)", "High ($)", "Low ($)", "Close ($)", "DXY Close", "Status Formasi Lilin"],
        [
            ("t-4", "2026-11-04 07:15", "4020.376", "4024.805", "4019.553", "4023.951", "101.465", "Lilin Bullish Awal"),
            ("t-3", "2026-11-04 07:30", "4024.011", "4028.545", "4021.828", "4025.766", "101.405", "Lilin Bullish Lanjutan"),
            ("t-2", "2026-11-04 07:45", "4025.715", "4028.938", "4020.438", "4022.558", "101.425", "Lilin Bearish Jangkar OB (t-2)"),
            ("t-1", "2026-11-04 08:00", "4022.611", "4038.636", "4021.115", "4033.962", "101.405", "Lilin Bullish Ekspansif"),
            ("t",   "2026-11-04 08:15", "4034.045", "4034.470", "4026.587", "4028.489", "101.407", "Lilin Evaluasi Tertutup (Sinyal BUY)"),
        ],
    )

    # Table 3 (Tabel 3.3 Rekapitulasi Vektor Fitur Riil Sampel 2026-11-04 08:15:00)
    write_table_rows(
        T[3],
        ["Kode Fitur", "Nama Variabel Fitur (REF-31)", "Nilai Numerik Riil (Bar t)", "Interpretasi Komputasional"],
        [
            ("F1", "Body_Ratio", "0.7048", "Tubuh lilin padat mencakup 70,48% rentang bar t"),
            ("F2", "Upper_Wick_Ratio", "0.0539", "Sumbu atas sangat pendek (5,39%)"),
            ("F3", "Lower_Wick_Ratio", "0.2413", "Sumbu penolakan bawah 24,13%"),
            ("F6", "Dist_Active_FVG_Bull", "+2.2636", "Harga berada 2,26 ATR di atas zona Bullish FVG aktif"),
            ("F8", "Dist_Active_OB_Bull", "0.0000", "Harga menyentuh tepat di dalam zona Bullish OB aktif"),
            ("F24", "ATR_Pct", "0.003545", "Volatilitas ATR_14 ($14,28) setara 0,3545% terhadap harga"),
            ("F36", "Trend_H4_Bull", "-0.0079", "Konteks arah tren H4 netral sedikit negatif"),
            ("F51", "DXY_H4_Trend_Z", "-1.4817", "Z-Score tren H4 Indeks Dolar melemah -1,48 sigma"),
            ("F53", "XAU_DXY_Decouple_Z", "-0.6471", "Kopling pengembalian 6-bar XAUUSD terhadap DXY"),
            ("F61", "GK_Vol_Ratio", "1.4304", "Rasio volatilitas Garman-Klass aktif (> 1,0)"),
        ],
    )

    # Table 4 (Tabel 3.4 LightGBM Baseline)
    set_cell_text_keep_style(T[4].rows[10].cells[2], "Tanpa penalti regularisasi daun (min_split_gain = 0.0)")

    # Table 5 (Tabel 3.5 Hyperparameter LightGBM Tuned REF-31)
    write_table_rows(
        T[5],
        ["Nama Hyperparameter", "Nilai Konfigurasi Tuned REF-31", "Justifikasi Defensif Anti-Overfitting (Pra-Split CV)"],
        [
            ("objective", "multiclass (num_class = 3)", "Klasifikasi probabilistik 3-kelas dengan fungsi rugi multiclass log-loss"),
            ("boosting_type", "gbdt", "Algoritma penambahan pohon berbasis gradien (Gradient Boosted Trees)"),
            ("n_estimators", "220", "Jumlah pohon boosting optimal (tervalidasi pra-split)"),
            ("learning_rate", "0.025", "Laju belajar lambat (4x lebih halus) untuk menjaga stabilitas estimasi probabilitas"),
            ("num_leaves", "16", "Dibatasi ketat selaras kedalaman pohon guna meredam kompleksitas cabang"),
            ("max_depth", "4", "Maksimal kedalaman 4 tingkat hierarki untuk mencegah memorisasi derau"),
            ("min_child_samples", "70", "Minimal 70 sampel per simpul daun guna meredam kebetulan statistik"),
            ("subsample (freq=1)", "0.80", "Pencuplikan acak 80% baris per pohon untuk variasi ansambel"),
            ("colsample_bytree", "0.60", "Pencuplikan acak 60% fitur (~40 dari 67 fitur) per pohon"),
            ("reg_alpha (L1) / reg_lambda (L2)", "2.00 / 6.00", "Penalti L1/L2 kuat menekan fitur lemah dan bobot daun ekstrem"),
            ("min_split_gain / random_state", "0.02 / 42", "Melarang pemisahan daun jika penurunan loss < 0.02 (reproducible seed=42)"),
        ],
    )

    # Table 6 (Tabel 3.6 Blackbox & Anti-Leakage Verification Design)
    write_table_rows(
        T[6],
        ["No", "Komponen yang Diuji", "Skenario Uji Fungsional & Kausal", "Hasil yang Diharapkan", "Kriteria Keberhasilan"],
        [
            ("1", "Koneksi MT5 API & Snapshot", "Akuisisi M15/H1/H4 XAUUSD & DXY + pembekuan snapshot", "Data lengkap tanpa nilai NaN/Inf setelah alignment", "0 NaN / 0 Inf"),
            ("2", "Prefix Invariance & Perturbasi", "Ubah seluruh bar > 3 Sep 2026 (2.5x) & potong prefix", "Nilai 67 fitur pada bar <= cutoff tidak berubah sama sekali", "Max diff == 0.000e+00"),
            ("3", "Audit Timestamp H1/H4/DXY", "Verifikasi backward merge_asof (+1h/+4h close shift)", "Tidak ada timestamp masa depan masuk ke jendela t", "100% kausal"),
            ("4", "Paritas Slice 1.200 Bar & NumPy", "Slice live 1.200 bar vs batch & Pure NumPy vs C++", "Vektor 67F dan probabilitas Softmax konsisten", "Slice < 1e-6; NumPy == 0"),
            ("5", "Aturan B1, DynTP, Cooldown, Sim C", "Verifikasi TP 1.65x/1.25x, 2-strike cooldown 6 bar, open[t+1]", "Eksekusi dan biaya spread+slippage terhitung tepat", "Cocok ledger CSV"),
            ("6", "Selective Gate REF-31", "Evaluasi Edge >= 0,05 & P_Buy >= 0,36 / P_Sell >= 0,35", "Menerbitkan BUY, SELL, atau STANDBY (Abstain)", "Logika selektif valid"),
            ("7", "Evaluator Offline & Demo Sempro", "Jalankan verify_audit_numbers.py & Streamlit/Web Evaluator", "Reproduksi penuh metrik & TreeSHAP tanpa MT5", "100% reproduktif"),
        ],
    )

    # Table 7 (Tabel 4.1 Statistik Deskriptif Dataset — 56.622 bar s.d. akhir OOS 20 Nov 2026)
    write_table_rows(
        T[7],
        ["Atribut Deret Waktu", "Rata-rata (Mean)", "Deviasi Standar (Std)", "Nilai Minimum", "Nilai Maksimum", "Kurtosis", "Skewness"],
        [
            ("XAUUSD Close ($)", "3.638,31", "815,70", "2.319,41", "5.585,97", "-1,22 (Platikurtik)", "0,07 (Simetris)"),
            ("XAUUSD Log-Return M15", "0,000008", "0,001461", "-0,036512", "+0,042955", "45,74 (Fat-Tails Ekstrem)", "-0,60 (Negatif)"),
            ("DXY Close (Poin)", "101,08", "3,18", "95,69", "110,09", "-0,12", "0,92 (Positif)"),
            ("DXY Log-Return M15", "-0,000000", "0,000424", "-0,010765", "+0,009225", "32,90 (Fat-Tails)", "-0,14 (Negatif)"),
            ("Spread Broker (Poin, 1 pt=$0,001)", "135,18 ($0,135)", "37,08 ($0,037)", "44,00 ($0,044)", "2.346,00 ($2,346)", "226,22 (Spike Ekstrem)", "5,08 (Right-skewed)"),
        ],
    )

    # Table 8 (Tabel 4.2 Komparasi Model Canonical 5K OOS — termasuk 97F Lama -> 7x8!)
    write_table_rows(
        T[8],
        ["Varian Model (3-Class)", "Acc (%)", "Macro F1 (%)", "OvR-AUC", "Dir-AUC", "Log Loss", "Brier [0..2]", "Sim C 5K (Tr / WR / PnL / DD)"],
        [
            ("Dummy (Prior, 67F)", "32,28", "16,27", "0,5000", "0,5000", "1,0976", "0,6661", "0 / — / $0,00 / $0"),
            ("Random Forest (120T, 67F)", "39,14", "35,90", "0,5326", "0,4996", "1,0809", "0,6555", "192 / 45,31% / +$258,36 / $209,16"),
            ("XGBoost (Depth 4, 67F)", "39,30", "36,41", "0,5465", "0,5176", "1,0783", "0,6542", "258 / 44,19% / +$234,79 / $171,43"),
            ("LightGBM Baseline (67F)", "39,36", "35,93", "0,5419", "0,5305", "1,0953", "0,6653", "339 / 39,53% / +$20,70 / $559,90"),
            ("LightGBM Tuned (97F Lama)", "39,34", "35,99", "0,5464", "0,5241", "1,0782", "0,6542", "288 / 45,14% / +$328,29 / $139,22"),
            ("LightGBM Tuned REF-31 (67F)", "40,26", "37,19", "0,5489", "0,5294", "1,0780", "0,6538", "288 / 45,83% / +$471,95 / $139,64"),
        ],
    )

    # Table 9 (Tabel 4.3 Selective Gate Sweep REF-31 Sim C Resmi)
    write_table_rows(
        T[9],
        ["Konfigurasi Gerbang Seleksi (REF-31)", "5K CovBars (%)", "5K Sim C (Tr / WR)", "5K Sim C PnL / PF / DD", "20K Sim C (Tr / WR / MaxL)", "20K Sim C PnL / PF / DD"],
        [
            ("Tanpa Gate (em>=0,00, p>=0,00)", "5.000 (100,0%)", "361 / 42,66%", "+$333,49 / 1,12 / $290,33", "1.508 / 42,64% / 13x", "+$631,16 / 1,04 / $1.171,95"),
            ("Gate Longgar (em>=0,03, p>=0,33)", "3.236 (64,7%)", "334 / 44,91%", "+$477,46 / 1,19 / $195,87", "1.367 / 43,89% / 10x", "+$1.364,68 / 1,10 / $653,80"),
            ("REF-31 Resmi (em>=0,05, p>=0,36/0,35)", "2.408 (48,2%)", "288 / 45,83%", "+$471,95 / 1,23 / $139,64", "1.262 / 43,90% / 8x", "+$1.663,93 / 1,13 / $446,66"),
            ("Gate Ketat (em>=0,08, p>=0,38)", "1.505 (30,1%)", "200 / 41,00%", "-$50,34 / 0,97 / $276,39", "1.011 / 41,94% / 10x", "+$563,04 / 1,05 / $501,41"),
            ("Gate Ekstrem (em>=0,12, p>=0,40)", "721 (14,4%)", "111 / 48,65%", "+$318,82 / 1,41 / $113,44", "705 / 43,97% / 8x", "+$1.053,51 / 1,14 / $416,04"),
        ],
    )

    # Table 10 (Tabel 4.4 Top-15 Normalized Relative Feature Gain REF-31)
    write_table_rows(
        T[10],
        ["Peringkat", "Nama Variabel Fitur", "Domain Fitur Kanonikal", "Normalized Gain (%)", "Akumulasi Gain (%)"],
        [
            ("1", "Range_24H_Ratio", "MTF & Rentang Struktural", "8,89%", "8,89%"),
            ("2", "Trend_H4_Bull", "MTF H1/H4 Kausal", "8,87%", "17,76%"),
            ("3", "ATR_Pct", "Mikrostruktur & Volatilitas M15", "7,31%", "25,07%"),
            ("4", "DXY_H4_Trend_Z", "Intermarket DXY Kausal", "6,27%", "31,34%"),
            ("5", "Dist_PDH", "MTF & Rentang Struktural", "5,00%", "36,34%"),
            ("6", "Hour_Sin", "Proksi Makro & Siklus Sesi", "4,89%", "41,24%"),
            ("7", "GK_Vol_Ratio", "Proksi Makro & Volatilitas GK", "3,77%", "45,01%"),
            ("8", "Macro_Volatility_Regime", "Proksi Makro & Volatilitas GK", "3,60%", "48,61%"),
            ("9", "MTF_Trend_Align", "MTF H1/H4 Kausal", "3,45%", "52,06%"),
            ("10", "Weekly_Range_Pos", "MTF & Rentang Struktural", "3,29%", "55,35%"),
            ("11", "H4_Dist_EMA50", "MTF H1/H4 Kausal", "2,98%", "58,33%"),
            ("12", "HTF_H4_H1_Concordance", "MTF H1/H4 Kausal", "2,90%", "61,23%"),
            ("13", "VarRatio_4_16", "Proksi Makro & Volatilitas GK", "2,72%", "63,95%"),
            ("14", "H1_Trend_Strength", "MTF H1/H4 Kausal", "2,24%", "66,19%"),
            ("15", "Day_Sin", "Proksi Makro & Siklus Sesi", "2,24%", "68,43%"),
        ],
    )

    # Table 11 (Tabel 4.5 LODO Ablation Lengkap 5K & 20K Sim C)
    write_table_rows(
        T[11],
        ["Konfigurasi Ablasi Domain", "Jumlah Fitur", "5K OvR-AUC / F1 / LL", "5K Sim C (Tr / WR / PnL / DD)", "20K Sim C (WR / PnL / DD / MaxL / WinM)", "Dampak Empiris"],
        [
            ("Model Penuh (All 67F)", "67 Fitur", "0,5489 / 37,19% / 1,0780", "288 / 45,83% / +$471,95 / $139,64", "43,90% / +$1.663,93 / $446,66 / 8x / 10/11", "Keseimbangan Metrik & Stabilitas Terbaik"),
            ("Tanpa Pilar DXY", "55 Fitur", "0,5558 / 37,27% / 1,0760", "297 / 43,10% / +$151,85 / $131,23", "43,28% / +$886,92 / $506,76 / 9x / 9/11", "Klasifikasi Naik Tipis; PnL 5K Turun -68%"),
            ("Tanpa Pilar MTF & Rentang", "52 Fitur", "0,5211 / 33,92% / 1,0849", "318 / 40,57% / -$28,94 / $223,24", "42,10% / +$462,96 / $1.011,71 / 15x / 4/11", "Penurunan Terbesar (Bulan Hijau 4/11)"),
            ("Tanpa Pilar Makro & Sesi", "57 Fitur", "0,5177 / 33,67% / 1,0897", "272 / 45,96% / +$426,27 / $230,91", "43,34% / +$1.240,00 / $606,60 / 11x / 7/11", "OvR-AUC & F1 Terendah; DD Naik"),
            ("Tanpa Pilar M15 & SMC", "35 Fitur", "0,5424 / 35,56% / 1,0851", "287 / 46,69% / +$579,58 / $160,19", "44,09% / +$2.164,76 / $402,89 / 16x / 10/11", "PnL Naik, Namun OvR/F1/LL Turun & MaxL 16x"),
        ],
    )

    # Table 12 (Tabel 4.6 Verifikasi Anti-Leakage, Permutasi, Stress Test & Unseen Sim C)
    write_table_rows(
        T[12],
        ["No", "Komponen / Pengujian Ketahanan", "Skenario Kasus Uji", "Hasil Terukur / Empiris (Frozen Pool)", "Status"],
        [
            ("1", "Prefix Invariance & Future Perturb", "Korupsi semua bar > 3 Sep 2026 (M15/H1/H4/DXY)", "Max diff = 0,000e+00 pada seluruh 67 fitur", "PASS"),
            ("2", "Missing-Value & Zero Audit", "Pemeriksaan NaN/Inf dan rasio nilai 0 alami pada 67F", "0 NaN / 0 Inf; 0 tertinggi: Sweep_Low 62,26%", "PASS"),
            ("3", "Uji Paritas Slice 1.200 Bar", "Bandingkan 67F slice 1.200 bar vs batch penuh", "Selisih numerik maksimum 6,383e-09 (< 1e-6)", "PASS"),
            ("4", "Paritas Evaluator Pure NumPy", "Bandingkan wrapper Pure NumPy vs C++ LightGBM", "Selisih probabilitas maksimum 0,000e+00", "PASS"),
            ("5", "Controlled Permutation Test (N=5000)", "Permutasi arah acak pada 1.262 timestamp entry identik", "Mean -$109,81 | 95% CI [-$1.884,91, +$1.599,42] | p=0,0202", "PASS"),
            ("6", "Stress Test 1.5x Wick Shock (Sim C)", "Pelebaran sumbu 1,5x pada 20K OOS eksekusi next-open", "Rentan pada eksekusi ketat: -$92,96 (WR 40,63%, PF 0,99)", "TERUKUR"),
            ("7", "Stress Test Friction $1,00 (Sim C)", "Kenaikan total biaya transaksi menjadi $1,00 per trade", "PnL 20K +$877,47 (WR 43,74%, PF 1,07, DD $474,79)", "PASS"),
            ("8", "Monte Carlo Bootstrap 10.000x", "Resampling blok kuartalan pada modal uji $500", "WinQ 82,75% | Med +$395,16 | P95DD $660,71 | RoR 5,42%", "PASS"),
            ("9", "Validasi Unseen (387 Bar 20–26 Nov)", "Evaluasi pasca-OOS (ledger CSV; 339 bar pasca-buf)", "387b: 35 tr, WR 48,57%, +$103,89 (DD $75,99) | 339b: +$60,53", "PASS"),
            ("10", "Reproduksibilitas Paket Offline", "Eksekusi verify_audit_numbers.py & Demo Sempro", "Cocok 100% tanpa dependensi MT5 eksternal", "PASS"),
        ],
    )
    print("[3/4] Seluruh 13 tabel (Table 0 .. Table 12) berhasil diselaraskan ke protokol REF-31 teraudit.")

    # =========================================================================
    # 5. GABUNGKAN & URUTKAN DAFTAR PUSTAKA A–Z TANPA TITIK GANDA '..'
    # =========================================================================
    raw_refs = []
    for idx in range(595, 638):
        txt = P[idx].text.strip()
        if not txt:
            continue
        while txt.endswith(".."):
            txt = txt[:-1]
        raw_refs.append(txt)

    seen_titles = set()
    clean_refs = []
    for r in raw_refs:
        if "Advances in Financial Machine Learning" in r and r.startswith("De Prado"):
            continue
        if r.startswith("De Prado, M. L. (2020)"):
            r = r.replace("De Prado, M. L. (2020)", "López de Prado, M. (2020)", 1)
        key = r[:40].lower()
        if key not in seen_titles:
            seen_titles.add(key)
            clean_refs.append(r)

    def _sort_key_ascii(s):
        return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii").lower()

    clean_refs.sort(key=_sort_key_ascii)
    for idx in range(595, 638):
        offset = idx - 595
        if offset < len(clean_refs):
            set_para_text_keep_style(P[idx], clean_refs[offset])
        else:
            set_para_text_keep_style(P[idx], "")

    set_para_text_keep_style(P[173], "Tabel 2.1 Matriks Komparasi Penelitian Terdahulu (State-of-the-Art)\tBab II")
    set_para_text_keep_style(P[174], "Tabel 3.1 – 3.6 Taksonomi 67 Fitur REF-31, Sampel Riil, Hyperparameter & Verifikasi\tBab III")
    set_para_text_keep_style(P[175], "Tabel 4.1 – 4.6 Statistik Deskriptif, Benchmark, Gate Sweep, Gain, LODO & Stress Test\tBab IV")

    # =========================================================================
    # 6. FORMAT 4 POIN KESIMPULAN TERPISAH (P586, P587, P588 + CLONED POIN 4)
    # =========================================================================
    c1 = (
        "Model klasifikasi probabilistik tiga kelas berbasis LightGBM (REF-31) dengan target Path-Dependent Scale-Invariant Triple Barrier (skema dasar B1, "
        "H = 48 bar M15) dan 67 fitur multidomain berhasil dirancang menggunakan penyelarasan temporal setelah penutupan candle. Protokol pencegahan kebocoran "
        "temporal (purging 96 bar, backward as-of HTF/DXY) lolos uji Prefix Invariance dan Future Perturbation (max diff = 0,000e+00), serta mencatat paritas "
        "slice 1.200 bar sebesar 6,383e-09 dan Pure NumPy 0,000e+00."
    )
    c2 = (
        "Pada Canonical 5K OOS (5.000 bar, 6 September–20 November 2026), LightGBM Tuned REF-31 meraih Accuracy 40,26%, Macro F1-Score 37,19%, OvR ROC-AUC 0,5489, "
        "Log Loss 1,0780, dan Multiclass Brier Score 0,6538—unggul atas model pembanding serta versi 97 fitur terdahulu (Macro F1 35,99%) pada sebagian besar metrik "
        "(namun Directional ROC-AUC 0,5294 sedikit di bawah Baseline 0,5305). Pada evaluasi Walk-Forward 4-Fold 20K (dengan Fold 4 berimpit pada 5K OOS) dan "
        "eksekusi Sim C (open[t+1] + spread aktual + $0,20 slippage), model membukukan 1.262 transaksi simulasi (+$1.663,93, WR 43,90%, 10/11 bulan hijau) serta "
        "mengungguli 98,0% permutasi arah terkontrol (N = 5.000, p-value = 0,0202); namun pada uji kejut 1.5x Wick Shock Sim C mencatat -$92,96 (PF 0,99)."
    )
    c3 = (
        "Mekanisme Selective Prediction with Reject Option (|P(Buy) - P(Sell)| >= 0,05, P(Buy) >= 0,36 / P(Sell) >= 0,35) meloloskan 48,2% bar uji "
        "(2.408 dari 5.000 bar) dan menghasilkan 288 transaksi simulasi Sim C di 5K OOS (WR 45,83%, net PnL +$471,95, PF 1,23, MaxDD $139,64), "
        "sekaligus menekan Max Drawdown simulasi 20K sebesar 62% ($1.171,95 -> $446,66) dibandingkan tanpa gerbang seleksi."
    )
    c4 = (
        "Analisis Normalized Relative Feature Gain memperlihatkan dominasi fitur konteks skala besar dan volatilitas (Range_24H_Ratio 8,89%, Trend_H4_Bull 8,87%, "
        "ATR_Pct 7,31%, DXY_H4_Trend_Z 6,27%, Dist_PDH 5,00%). Pengujian LODO pada 5K dan 20K menunjukkan dampak penghilangan yang beragam: eliminasi MTF & rentang "
        "menimbulkan penurunan terberat (5K PnL -$28,94, bulan hijau 4/11), eliminasi DXY menurunkan PnL DSS meski metrik klasifikasi 5K sedikit meningkat, sedangkan "
        "eliminasi M15/SMC meningkatkan PnL simulasi sambil menurunkan OvR-AUC/Macro F1 dan menggandakan rentetan rugi maksimum 20K (8x -> 16x)."
    )
    set_numbered_para_keep_style(P[586], "1. ", c1)
    set_numbered_para_keep_style(P[587], "2. ", c2)
    set_numbered_para_keep_style(P[588], "3. ", c3)
    p588_clone_el = deepcopy(P[588]._element)
    P[588]._element.addnext(p588_clone_el)
    from docx.text.paragraph import Paragraph as DocxParagraph
    set_numbered_para_keep_style(DocxParagraph(p588_clone_el, doc._body), "4. ", c4)

    doc.save(SRC_DOCX)
    print(f"[4/4] Dokumen utama berhasil diperbarui & disimpan: {SRC_DOCX}")


if __name__ == "__main__":
    main()
