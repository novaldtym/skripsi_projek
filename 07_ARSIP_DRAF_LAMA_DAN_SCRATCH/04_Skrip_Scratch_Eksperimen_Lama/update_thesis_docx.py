# -*- coding: utf-8 -*-
"""
Skrip Pembaruan Naskah Skripsi Bab 1, 2, 3:
DRAF_LENGKAP_BAB_1_2_3_SKRIPSI_65_FITUR.docx

Menyelaraskan naskah dengan konsensus final terkini (BUKU_BESAR_ACUAN_UTAMA_SKRIPSI.md):
1. Penegasan Arsitektur Tunggal Monolitik 65 Fitur Kanonikal (Single Monolithic Architecture).
2. Penegasan Parameter Triple-Barrier Tetap (TP +$8.50, SL -$6.50, Horizon 75 Menit, RRR 1:1.31, Lot 0.01) dan Eliminasi Trailing Stop Prematur.
3. Integrasi Mekanisme Pengamanan Sesi Bursa (Session Toxicity Gating).
4. Penegasan Protokol Kausalitas (Zero Lookahead, Closed Candle t-1, Delayed Activation t-2, Boundary Purging 32-bar, Zero Online Retraining).
5. Posisi Komparasi Lanjutan (Varian 73 Fitur & Konsensus Ganda untuk Analisis Opportunity Cost of Over-Filtering di Bab IV).

Seluruh format dasar template (font Times New Roman, ukuran huruf, spasi, margin, indentasi, dan struktur tabel) dijaga 100% utuh tanpa modifikasi struktural.
"""

import sys
import docx
from docx.shared import Pt, Inches

def update_docx():
    target_path = r"d:\SKRIPSI INFORMATIKA\01_DOKUMEN_SKRIPSI\Naskah_Draf_Utama\DRAF_LENGKAP_BAB_1_2_3_SKRIPSI_65_FITUR.docx"
    doc = docx.Document(target_path)
    
    print(f"Loaded document with {len(doc.paragraphs)} paragraphs and {len(doc.tables)} tables.")
    
    # --- HELPER FUNCTIONS ---
    def set_single_run_text(p, text, italic=False, bold=False):
        """Sets text for a paragraph with a single run while preserving font styling."""
        if len(p.runs) == 0:
            r = p.add_run(text)
        else:
            r = p.runs[0]
            r.text = text
            for extra_r in p.runs[1:]:
                extra_r.text = ""
        r.font.name = "Times New Roman"
        r.font.size = Pt(12)
        if bold:
            r.font.bold = True
        if italic:
            r.font.italic = True

    def set_numbered_run_text(p, number_prefix, body_text):
        """Sets text for numbered items (bold prefix + normal body) preserving font styling."""
        if len(p.runs) >= 2:
            r0 = p.runs[0]
            r0.text = number_prefix
            r0.font.name = "Times New Roman"
            r0.font.size = Pt(12)
            r0.font.bold = True
            
            r1 = p.runs[1]
            r1.text = body_text
            r1.font.name = "Times New Roman"
            r1.font.size = Pt(12)
            r1.font.bold = False
            
            for extra_r in p.runs[2:]:
                extra_r.text = ""
        else:
            p.text = ""
            r0 = p.add_run(number_prefix)
            r0.font.name = "Times New Roman"
            r0.font.size = Pt(12)
            r0.font.bold = True
            
            r1 = p.add_run(body_text)
            r1.font.name = "Times New Roman"
            r1.font.size = Pt(12)
            r1.font.bold = False

    # --- BAB I UPDATES ---
    
    # Paragraph 11: Keempat kelemahan penelitian terdahulu (Trailing stop prematur)
    p11_text = (
        "Keempat, evaluasi model sering kali dikaburkan oleh aturan trading bot heuristik eksternal yang agresif "
        "(seperti trailing stop sempit dan filter aturan if-else ad-hoc), sehingga performa yang tercatat bukan mencerminkan "
        "kapabilitas murni algoritma machine learning. Secara empiris, penggunaan trailing stop prematur kerap memicu "
        "stop-out dini (wick stop-out) akibat fluktuasi harga sesaat sebelum harga menyelesaikan trajektori target, "
        "mendistorsi validitas pengujian kausalitas model."
    )
    set_single_run_text(doc.paragraphs[11], p11_text)
    
    # Paragraph 12: Solusi yang diusulkan (Arsitektur Tunggal Monolitik 65 Fitur)
    p12_text = (
        "Untuk menjawab kesenjangan tersebut, penelitian ini mengusulkan penerapan arsitektur tunggal monolitik "
        "berbasis algoritma Light Gradient Boosting Machine (LightGBM) untuk memprediksi probabilitas arah pergerakan harga "
        "XAUUSD pada timeframe M15 secara mandiri. Arsitektur monolitik tunggal ini memproses 65 fitur kanonikal multidomain "
        "secara terpadu tanpa melibatkan model bertingkat (cascading / stacking) maupun manipulasi filter eksternal, "
        "mencakup domain geometri candlestick, SMC kausal deterministik, zona struktur harga terintegrasi langsung dalam model "
        "(In-Model Intelligence), indikator teknikal momentum-volatilitas, konteks multi-timeframe (H1 dan H4), "
        "intermarket DXY, serta proksi makroekonomi jangka panjang."
    )
    set_single_run_text(doc.paragraphs[12], p12_text)
    
    # Paragraph 14: Penutup Bab I (Session Toxicity Gating & Preview Komparasi Lanjutan)
    p14_text = (
        "Penelitian ini membandingkan kinerja model monolitik LightGBM Baseline (konfigurasi bawaan) dengan LightGBM Tuned "
        "(hasil regularisasi dan optimasi hyperparameter), serta model pembanding XGBoost dan Random Forest. Selain itu, "
        "diterapkan mekanisme selective prediction dengan reject option yang dipersenjatai Session Toxicity Gating guna "
        "menyaring jam-jam rawan pelebaran spread mikro pasar, serta analisis normalized relative feature gain dan "
        "leave-one-domain-out ablation untuk menguji kontribusi relatif antardomain fitur. Pada tahap pembahasan lanjutan, "
        "arsitektur monolitik ini juga dikomparasikan terhadap varian ekspansi fitur geometri kemiringan kanal (73 fitur) "
        "serta model konsensus ganda guna mengevaluasi fenomena trade-off opportunity cost of over-filtering."
    )
    set_single_run_text(doc.paragraphs[14], p14_text)
    
    # Paragraph 23: Batasan Masalah Butir 2 (Triple-Barrier Tetap tanpa Trailing Stop)
    p23_body = (
        "Target penelitian diformulasikan secara ketat sebagai klasifikasi multi-kelas 3-class berbasis Triple-Barrier Method "
        "(López de Prado, 2018) pada horizon 5 candle M15 (75 menit) dengan batasan disiplin tetap: batas atas Take Profit "
        "(+$8.50 USD atau 85 pips) dan batas bawah Stop Loss (-$6.50 USD atau 65 pips), menghasilkan rasio Risk-to-Reward (RRR) "
        "terstandarisasi 1 : 1.31. Evaluasi meniadakan trailing stop dinamis guna mencegah pemotongan dini akibat derau sesaat. "
        "Tiga kelas target didefinisikan sebagai: Kelas 1 (BUY Alpha) jika High mencapai TP beli sebelum Low menyentuh SL; "
        "Kelas 2 (SELL Alpha) jika Low mencapai TP jual sebelum High menyentuh SL; dan Kelas 0 (NOISE / STANDBY) jika harga "
        "menyentuh batas risiko terlebih dahulu atau melewati batas waktu 75 menit tanpa menyentuh barrier profit."
    )
    set_numbered_run_text(doc.paragraphs[23], "2. ", p23_body)
    
    # Paragraph 24: Batasan Masalah Butir 3 (Arsitektur Tunggal Monolitik)
    p24_body = (
        "Algoritma utama yang diteliti dibangun dalam arsitektur tunggal monolitik (Single Monolithic Model) berbasis LightGBM "
        "Classifier yang beroperasi secara mandiri tanpa stacking multi-tahap, dievaluasi dalam dua konfigurasi: "
        "LightGBM Baseline (parameter default bawaan) dan LightGBM Tuned (parameter hasil optimasi dan regularisasi ketat). "
        "Model benchmark yang digunakan sebagai pembanding adalah Extreme Gradient Boosting (XGBoost) Classifier dan Random Forest Classifier."
    )
    set_numbered_run_text(doc.paragraphs[24], "3. ", p24_body)
    
    # Paragraph 38: Batasan Masalah Butir 10 (Forward Testing Murni & Session Toxicity Gating)
    p38_body = (
        "Pengujian operasional (forward testing) melalui MetaTrader 5 diposisikan sebagai studi observasional untuk memvalidasi "
        "inferensi deterministik model monolitik secara real-time dengan prinsip Zero Heuristic Intervention (In-Model Intelligence murni) "
        "pada volume terstandarisasi 0.01 lot. Pengujian operasional ini dilengkapi mekanisme Session Toxicity Gating sebagai modul proteksi "
        "risiko bursa guna menahan pemicuan transaksi pada periode rollover antar-sesi (00:00–02:00 New York / 06:00–07:00 WIB) yang ditandai "
        "oleh lonjakan ekstrem spread broker dan anomali likuiditas."
    )
    set_numbered_run_text(doc.paragraphs[38], "10. ", p38_body)

    # --- BAB II UPDATES ---
    
    # Paragraph 88: Sub-bab 2.6 Formulasi Target Triple-Barrier
    p88_text = (
        "Penelitian ini mengadopsi Triple-Barrier Method (López de Prado, 2018) untuk melenyapkan Path-Independence Fallacy "
        "pada pelabelan titik waktu tetap konvensional. Target ditentukan secara disiplin menggunakan batas Take Profit tetap "
        "(+$8.50 USD / 85 pips), Stop Loss tetap (-$6.50 USD / 65 pips), dan batas waktu horizontal 5 candle M15 (75 menit) "
        "tanpa intervensi trailing stop prematur:"
    )
    set_single_run_text(doc.paragraphs[88], p88_text)
    
    # Paragraph 92: Sub-bab 2.6 Penegasan RRR dan Breathing Buffer
    p92_text = (
        "Formulasi ini menghasilkan Risk-to-Reward Ratio (RRR) positif 1 : 1.31 ($8.50 TP vs $6.50 SL). Penetapan barrier tetap "
        "tanpa trailing stop dinamis memberikan ruang pernapasan (breathing buffer) bagi harga emas untuk melakukan retracement wajar "
        "di dalam rentang 75 menit sebelum melanjutkan pergerakan ke target Take Profit, sehingga mengeliminasi fenomena wick stop-out "
        "yang kerap merusak performa strategi intraday."
    )
    set_single_run_text(doc.paragraphs[92], p92_text)
    
    # Paragraph 94: Sub-bab 2.7 LightGBM Monolitik
    p94_text = (
        "LightGBM merupakan algoritma ensemble pohon keputusan berbasis Gradient-based One-Side Sampling (GOSS) dan Exclusive "
        "Feature Bundling (EFB) dengan pertumbuhan pohon leaf-wise secara mendalam. Dalam penelitian ini, LightGBM dikonstruksi sebagai "
        "arsitektur tunggal monolitik end-to-end yang secara mandiri memetakan 65 fitur kanonikal multidomain ke dalam distribusi "
        "probabilitas kelas tanpa memerlukan pemodelan bertingkat (cascading) atau sistem penengah eksternal, meminimalkan "
        "multiclass log loss secara optimal dan efisien."
    )
    set_single_run_text(doc.paragraphs[94], p94_text)
    
    # Paragraph 105, 106, 107: Sub-bab 2.9 Selective Prediction dengan Reject Option & Session Toxicity Gating
    p105_text = (
        "Mekanisme Selective Prediction with Reject Option menetapkan aturan keputusan berbasis ambang batas keyakinan theta, "
        "yang diselaraskan dengan filter Session Toxicity Gating untuk memitigasi derau volatilitas pada jam-jam rawan bursa:"
    )
    set_single_run_text(doc.paragraphs[105], p105_text)
    
    p106_text = "Decision(x) = BUY jika P(Y=1 | x) ≥ θ dan Gate(t) = 1 ;   SELL jika P(Y=2 | x) ≥ θ dan Gate(t) = 1 ;   STANDBY lainnya\t(2.4)"
    set_single_run_text(doc.paragraphs[106], p106_text)
    
    p107_text = (
        "di mana Gate(t) bernilai 0 (tertutup / STANDBY) selama jendela waktu rollover spread tinggi (00:00–02:00 waktu server bursa / "
        "06:00–07:00 WIB) dan bernilai 1 (terbuka) pada jam likuiditas aktif normal. Pengujian ambang batas keyakinan theta dievaluasi "
        "secara komprehensif pada rentang nilai theta in {0.50, 0.55, 0.58, 0.60, 0.62, 0.65}."
    )
    set_single_run_text(doc.paragraphs[107], p107_text)
    
    # Table 0: Tabel 2.1 Matriks Penelitian Terdahulu (Row 4 - Penelitian Ini)
    t0 = doc.tables[0]
    t0.rows[4].cells[0].text = "Penelitian Ini (2026)"
    t0.rows[4].cells[1].text = "LightGBM Multiclass Tuned (Monolitik 65F)"
    t0.rows[4].cells[2].text = "XAUUSD M15"
    t0.rows[4].cells[3].text = "65 Fitur Multidomain Stasioner"
    t0.rows[4].cells[4].text = (
        "Mengatasi Path-Independence Fallacy (Triple-Barrier 75m), zero lookahead bias, arsitektur monolitik "
        "in-model intelligence dengan Session Toxicity Gating tanpa bot filter eksternal."
    )
    for c in t0.rows[4].cells:
        for p in c.paragraphs:
            p.runs[0].font.name = "Times New Roman"
            p.runs[0].font.size = Pt(10)

    # --- BAB III UPDATES ---
    
    # Paragraph 131: Sub-bab 3.5 Formulasi Target
    p131_text = (
        "Target penelitian menggunakan formulasi Triple-Barrier Method 3-kelas secara disiplin: Kelas 1 (BUY Alpha) jika High "
        "mencapai TP +$8.50 USD sebelum Low menyentuh SL -$6.50 USD dalam kurun 5 candle (75 menit); Kelas 2 (SELL Alpha) jika Low "
        "mencapai TP -$8.50 USD sebelum High menyentuh SL +$6.50 USD dalam 5 candle; dan Kelas 0 (NOISE / STANDBY) jika harga menyentuh "
        "batas risiko terlebih dahulu atau melewati batas waktu 75 menit. Seluruh barrier bersifat tetap tanpa trailing stop, menjamin "
        "kepastian rasio risiko 1 : 1.31 pada setiap observasi."
    )
    set_single_run_text(doc.paragraphs[131], p131_text)
    
    # Paragraph 133: Sub-bab 3.6 Pemodelan Monolitik
    p133_text = (
        "Eksperimen pemodelan berpusat pada perancangan arsitektur tunggal monolitik (Single Monolithic Architecture) berbasis LightGBM "
        "Classifier. Seluruh 65 fitur masukan diumpankan secara simultan ke dalam struktur pohon leaf-wise tunggal guna mengekstraksi "
        "relasi interaksi non-linear antardomain secara terpadu tanpa melibatkan tahapan klasifikasi bertingkat. Evaluasi komparatif dilakukan "
        "antara konfigurasi LightGBM Baseline dan LightGBM Tuned:"
    )
    set_single_run_text(doc.paragraphs[133], p133_text)
    
    # Paragraph 141: Sub-bab 3.7 Selective Prediction dengan Reject Option
    p141_text = (
        "Probabilitas posterior setiap kelas dihitung melalui fungsi Softmax dari margin pohon. Keputusan transaksi hanya dipicu "
        "jika probabilitas kelas terarah melampaui ambang batas keyakinan (P(BUY) >= theta atau P(SELL) >= theta) dan lolos dari "
        "verifikasi Session Toxicity Gating. Modul Session Toxicity Gating secara deterministik menahan pemicuan posisi (memaksa status STANDBY) "
        "pada jendela waktu rollover pergantian sesi (00:00–02:00 waktu server MT5 / 06:00–07:00 WIB) guna melindungi model dari lonjakan "
        "spread artifisial broker. Ambang batas keyakinan diuji secara sistematis pada rentang nilai theta in {0.50, 0.55, 0.58, 0.60, 0.62, 0.65}."
    )
    set_single_run_text(doc.paragraphs[141], p141_text)
    
    # Paragraph 153: Sub-bab 3.10 Butir 6
    p153_body = (
        "Pengujian Operasional Forward Testing Murni (Zero Heuristic Intervention / In-Model Intelligence) melalui terminal MetaTrader 5 "
        "dengan proteksi Session Toxicity Gating sebagai studi observasional real-time."
    )
    set_numbered_run_text(doc.paragraphs[153], "6. ", p153_body)
    
    # Paragraph 158: Sub-bab 3.11 Butir 3
    p158_body = (
        "Mengekstraksi 65 fitur kanonikal multidomain stasioner secara kausal hanya menggunakan closed candle lampau (t-1) "
        "dan delayed activation t-2 untuk Order Block."
    )
    set_numbered_run_text(doc.paragraphs[158], "3. ", p158_body)
    
    # Paragraph 159: Sub-bab 3.11 Butir 4
    p159_body = (
        "Menerapkan pelabelan target Triple-Barrier Method 3-kelas dengan barrier tetap (TP +$8.50, SL -$6.50, horizon 75 menit) "
        "tanpa trailing stop dinamis."
    )
    set_numbered_run_text(doc.paragraphs[159], "4. ", p159_body)
    
    # Paragraph 161: Sub-bab 3.11 Butir 6
    p161_body = "Melatih model arsitektur tunggal monolitik LightGBM Baseline dengan parameter bawaan."
    set_numbered_run_text(doc.paragraphs[161], "6. ", p161_body)
    
    # Paragraph 162: Sub-bab 3.11 Butir 7
    p162_body = "Melakukan optimasi hyperparameter dan regularisasi ketat untuk membangun model monolitik LightGBM Tuned."
    set_numbered_run_text(doc.paragraphs[162], "7. ", p162_body)
    
    # Paragraph 165: Sub-bab 3.11 Butir 10
    p165_body = "Menguji pengaruh ambang keyakinan selective prediction (Reject Option) terintegrasi Session Toxicity Gating."
    set_numbered_run_text(doc.paragraphs[165], "10. ", p165_body)
    
    # Paragraph 167: Sub-bab 3.11 Butir 12
    p167_body = (
        "Mengintegrasikan model beku ke terminal MetaTrader 5 untuk pengujian operasional murni (In-Model Intelligence) "
        "dengan modul Session Toxicity Gating secara forward testing."
    )
    set_numbered_run_text(doc.paragraphs[167], "12. ", p167_body)

    # Save document
    doc.save(target_path)
    print("SUCCESS: Document successfully updated and saved to:", target_path)

if __name__ == "__main__":
    update_docx()
