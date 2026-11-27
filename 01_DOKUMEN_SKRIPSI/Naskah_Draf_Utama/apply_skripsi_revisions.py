# -*- coding: utf-8 -*-
"""
Script Eksekusi Revisi Naskah Skripsi BAB I - III
Target File: d:/SKRIPSI INFORMATIKA/01_DOKUMEN_SKRIPSI/Naskah_Draf_Utama/DRAF_LENGKAP_BAB_1_2_3_SKRIPSI_65_FITUR_FIX.docx
"""

import os
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import parse_xml
import latex2mathml.converter
import lxml.etree as etree

# Path XSLT Microsoft Office untuk konversi MathML ke OMML Word
XSLT_PATH = r"C:/Program Files/Microsoft Office/root/Office16/MML2OMML.XSL"
xslt_doc = etree.parse(XSLT_PATH)
transform_omml = etree.XSLT(xslt_doc)

def latex_to_omml(latex_code):
    mathml = latex2mathml.converter.convert(latex_code)
    tree = etree.fromstring(mathml.encode('utf-8'))
    omml = transform_omml(tree)
    return etree.tostring(omml, encoding='unicode')

def add_math_to_p(p, latex_code, eq_number=None, indent=0.39):
    """Menambahkan rumus OMML matematika Word ke dalam paragraf p."""
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.left_indent = Inches(indent)
    if eq_number:
        p.paragraph_format.tab_stops.add_tab_stop(Inches(5.50), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
    
    omml_str = latex_to_omml(latex_code)
    p._p.append(parse_xml(omml_str))
    
    if eq_number:
        r = p.add_run(f"\t({eq_number})")
        r.font.name = 'Times New Roman'
        r.font.size = Pt(11)

def format_p(p, text, font_size=12, italic=False, bold=False, indent=0.39, space_after=4):
    p.paragraph_format.left_indent = Inches(indent)
    p.paragraph_format.first_line_indent = Inches(0)
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    r = p.add_run(text)
    r.font.name = 'Times New Roman'
    r.font.size = Pt(font_size)
    r.font.italic = italic
    r.bold = bold
    return p

def main():
    target_docx = r"d:/SKRIPSI INFORMATIKA/01_DOKUMEN_SKRIPSI/Naskah_Draf_Utama/DRAF_LENGKAP_BAB_1_2_3_SKRIPSI_65_FITUR_FIX.docx"
    doc = docx.Document(target_docx)
    print(f"Total awal paragraf: {len(doc.paragraphs)}")

    # 1. PENGGANTIAN KATA DAN ISTILAH AKADEMIK (SESUAI TABEL 2 AUDITOR)
    # Catatan: Rumusan Masalah (1.2) dan Tujuan (1.4) yang sudah diparafrase tetap dijaga utuh!
    replacements = [
        ("Sebagai respon terhadap", "Sebagai respons terhadap"),
        ("sebagai respon terhadap", "sebagai respons terhadap"),
        ("Kecacatan metodologis paling fatal", "Permasalahan metodologis yang serius"),
        ("kecacatan metodologis paling fatal", "permasalahan metodologis yang serius"),
        ("Dilarang secara ilmiah", "Berpotensi menimbulkan permasalahan metodologis"),
        ("dilarang secara ilmiah", "berpotensi menimbulkan permasalahan metodologis"),
        ("100% bebas leakage", "Dirancang untuk mencegah kebocoran informasi berdasarkan prosedur temporal yang diterapkan"),
        ("100% bebas kebocoran", "Dirancang untuk mencegah kebocoran informasi berdasarkan prosedur temporal yang diterapkan"),
        ("Zero lookahead bias", "Pencegahan penggunaan informasi masa depan berdasarkan prosedur temporal yang ditetapkan"),
        ("zero lookahead bias", "pencegahan penggunaan informasi masa depan berdasarkan prosedur temporal yang ditetapkan"),
        ("Probabilitas terkalibrasi", "Probabilitas keluaran model"),
        ("probabilitas terkalibrasi", "probabilitas keluaran model"),
        ("manipulasi bandar", "pola pergerakan harga yang memenuhi kriteria penembusan semu"),
        ("Manipulasi bandar", "Pola pergerakan harga yang memenuhi kriteria penembusan semu"),
        ("Membentengi modal", "Mengurangi prediksi pada sampel dengan tingkat keyakinan rendah"),
        ("membentengi modal", "mengurangi prediksi pada sampel dengan tingkat keyakinan rendah"),
        ("overfitting-proof", "mengurangi risiko overfitting"),
        ("Overfitting-proof", "Mengurangi risiko overfitting"),
        ("terpenuhi secara sempurna", "telah memenuhi kriteria yang ditetapkan"),
        ("Terpenuhi secara sempurna", "Telah memenuhi kriteria yang ditetapkan"),
        ("Kebutuhan mutlak", "Salah satu pendekatan yang perlu dipertimbangkan"),
        ("Menuntaskan kesenjangan", "Menjawab kesenjangan penelitian"),
        ("menuntaskan kesenjangan", "menjawab kesenjangan penelitian"),
        ("Terobosan komputasi", "Pendekatan optimasi komputasi"),
        ("terobosan komputasi", "pendekatan optimasi komputasi"),
        ("Solusi terpadu", "Pendekatan yang diusulkan dalam penelitian"),
        ("solusi terpadu", "pendekatan yang diusulkan dalam penelitian"),
        ("Presisi tinggi", "Tingkat ketepatan prediksi berdasarkan metrik evaluasi"),
        ("Memaksa pohon keputusan", "Membatasi kompleksitas pohon keputusan"),
        ("Selalu terlambat", "Berpotensi mengalami keterlambatan dalam merespons perubahan pasar"),
    ]

    for p in doc.paragraphs:
        # Jangan sentuh paragraf Rumusan Masalah dan Tujuan yang sudah diparafrase user
        if "1.2 Rumusan Masalah" in p.text or "1.4 Tujuan Penelitian" in p.text:
            continue
        for old_s, new_s in replacements:
            if old_s in p.text:
                for r in p.runs:
                    if old_s in r.text:
                        r.text = r.text.replace(old_s, new_s)
                # Fallback if split across runs
                if old_s in p.text:
                    p.text = p.text.replace(old_s, new_s)

    print("Penggantian istilah akademik selesai.")

    # 2. SUBBAB 3.5: FORMULASI TARGET PREDIKSI (KLASIFIKASI BINER T+5 & DEFINISI KELAS 0)
    for i, p in enumerate(doc.paragraphs):
        if p.text.strip().startswith("3.5 Formulasi Target Prediksi"):
            print(f"Ditemukan 3.5 pada paragraf {i}")
            # Paragraf target formula ada di i+2
            p_target = doc.paragraphs[i+2]
            p_target.text = ""
            add_math_to_p(p_target, r"Y_t = \begin{cases} 1, & C_{t+5} > C_t \\ 0, & C_{t+5} \le C_t \end{cases}", eq_number="3.2")
            
            # Perjelas keterangan kelas 0
            if i+3 < len(doc.paragraphs):
                p_desc = doc.paragraphs[i+3]
                p_desc.text = (
                    "Keterangan:\n"
                    "• Y_t: label target biner pada waktu observasi t\n"
                    "• C_t: harga penutupan lilin M15 pada waktu observasi t\n"
                    "• C_(t+5): harga penutupan lima lilin M15 (horizon 75 menit) setelah waktu observasi\n"
                    "• Y_t = 1: harga mengalami kenaikan (apresiasi arah harga / Bullish)\n"
                    "• Y_t = 0: harga tidak mengalami kenaikan (stagnan atau mengalami penurunan / Non-increasing)\n\n"
                    "Kelas 0 mencakup dua kondisi, yaitu harga penutupan pada waktu t+5 lebih rendah daripada harga penutupan pada waktu t, "
                    "atau kedua harga tersebut bernilai sama. Oleh karena itu, kelas 0 dalam penelitian ini secara metodologis diinterpretasikan "
                    "sebagai kategori non-increasing atau tidak mengalami peningkatan, bukan hanya sebagai kondisi bearish."
                )
            break

    # 3. SUBBAB 3.8.2: PENELUSURAN POHON KEPUTUSAN (RUMUS UMUM BOOSTING 3.4) [GAMBAR 6]
    for i, p in enumerate(doc.paragraphs):
        if p.text.strip().startswith("3.8.2 Penelusuran Pohon Keputusan"):
            print(f"Ditemukan 3.8.2 pada paragraf {i}")
            # Sisipkan rumus umum dan keterangan sebelum rincian pohon
            # doc.paragraphs[i+1] adalah pengantar pohon
            p_intro = doc.paragraphs[i+1]
            p_intro.text = (
                "Dalam proses inferensi klasifikasi biner dengan fungsi objektif logistik pada LightGBM, skor prediksi mentah (raw margin logit) "
                "dihitung melalui akumulasi aditif bertahap dari seluruh pohon keputusan yang telah dilatih. Formulasi umum akumulasi margin ansambel "
                "dinyatakan sebagai berikut:"
            )
            # Sisipkan paragraf rumus (3.4)
            p_formula = p_intro.insert_paragraph_before()
            p_intro_label = p_formula.insert_paragraph_before()
            format_p(p_intro_label, "Gunakan rumus umum akumulasi boosting:", font_size=12, italic=True)
            add_math_to_p(p_formula, r"F_M(x) = F_0 + \eta \sum_{m=1}^M f_m(x)", eq_number="3.4")
            
            p_ket = p_formula.insert_paragraph_before()
            format_p(p_ket, (
                "Keterangan:\n"
                "• F_M(x): skor mentah (raw margin logit) setelah seluruh M pohon keputusan diproses\n"
                "• F_0: bias awal model (skor dasar ansambel / prior log-odds)\n"
                "• η: laju pembelajaran (learning rate)\n"
                "• M: total jumlah pohon keputusan dalam model ansambel (M = 300 pada LightGBM Tuned)\n"
                "• f_m(x): nilai daun keluaran pohon keputusan ke-m untuk vektor fitur input x\n\n"
                "Nilai bias awal F_0 bergantung pada konfigurasi dan distribusi kelas pada data pelatihan. Setiap pohon keputusan menghasilkan nilai daun "
                "yang ditambahkan secara bertahap pada skor model. Sebagai ilustrasi matematis langkah-demi-langkah, berikut ditunjukkan proses penelusuran "
                "tiga pohon keputusan representatif untuk menjelaskan mekanisme agregasi daun:"
            ), font_size=11)
            break

    # 4. SUBBAB 3.8.3: PENJELASAN ILUSTRASI MATEMATIS TIGA POHON
    for i, p in enumerate(doc.paragraphs):
        if p.text.strip().startswith("3.8.3 Akumulasi Skor Logit"):
            print(f"Ditemukan 3.8.3 pada paragraf {i}")
            if i+2 < len(doc.paragraphs):
                p_accum = doc.paragraphs[i+2]
                p_accum.text = (
                    "F_3(x) = F_0 + [ η × f_1(x) ] + [ η × f_2(x) ] + [ η × f_3(x) ]\n"
                    "F_3(x) = 0.00 + [ 0.10 × 0.3200 ] + [ 0.10 × 0.2450 ] + [ 0.10 × 0.1850 ]\n"
                    "F_3(x) = 0.00 + 0.0320 + 0.0245 + 0.0185 = +0.0750.\n\n"
                    "Nilai F_3(x) = +0.0750 tersebut merupakan skor sementara dari ilustrasi tiga pohon keputusan, bukan skor akhir dari keseluruhan "
                    "model LightGBM Tuned. Model aktual menggunakan seluruh M = 300 pohon keputusan sesuai konfigurasi pelatihan dan menghitung skor "
                    "akhir margin logit berdasarkan akumulasi seluruh daun pohon yang terbentuk (pada contoh vektor x_t menghasilkan F_total(x) = +0.5250)."
                )
            break

    # 5. SUBBAB 3.8.5: SELECTIVE PREDICTION WITH REJECT OPTION [GAMBAR 5]
    for i, p in enumerate(doc.paragraphs):
        if p.text.strip().startswith("3.8.5 Evaluasi Aturan Prediksi Selektif"):
            print(f"Ditemukan 3.8.5 pada paragraf {i}")
            if i+1 < len(doc.paragraphs):
                p_sel = doc.paragraphs[i+1]
                p_sel.text = (
                    "Mekanisme selective prediction with reject option digunakan untuk menentukan apakah model mengeluarkan prediksi kelas "
                    "atau menolak memberikan prediksi. Keputusan didasarkan pada probabilitas kelas tertinggi yang dihasilkan model dan ambang keyakinan τ."
                )
                
                # Sisipkan formula P_max dan Decision(x) (3.7)
                p_dec = p_sel.insert_paragraph_before()
                p_pmax = p_dec.insert_paragraph_before()
                
                add_math_to_p(p_pmax, r"P_{\max}(x) = \max(P(Y = 1 \mid x), P(Y = 0 \mid x))")
                add_math_to_p(p_dec, r"Decision(x) = \begin{cases} 1, & P(Y = 1 \mid x) \ge \tau \\ 0, & P(Y = 0 \mid x) \ge \tau \\ Reject, & P_{\max}(x) < \tau \end{cases}", eq_number="3.7")
                
                p_ket_sel = p_dec.insert_paragraph_before()
                format_p(p_ket_sel, (
                    "Keterangan:\n"
                    "• P_max(x): probabilitas kelas tertinggi yang dihasilkan oleh model\n"
                    "• τ: ambang keyakinan selektif (selective confidence threshold, 0.50 ≤ τ < 1.0)\n"
                    "• Decision(x) = 1: model mengeluarkan prediksi arah harga Naik (Bullish / Kelas 1)\n"
                    "• Decision(x) = 0: model mengeluarkan prediksi arah harga Tidak Naik (Non-increasing / Kelas 0)\n"
                    "• Decision(x) = Reject: model menolak memberikan prediksi (opsi tolak / abstain / standby) karena probabilitas kedua kelas "
                    "tidak mencapai ambang keyakinan minimum τ\n\n"
                    "Nilai ambang τ digunakan untuk mengatur tingkat keyakinan minimum sebelum model mengeluarkan prediksi. Sebagai contoh kalkulasi:\n"
                    "1. Pada ambang normal τ = 0.60: Karena P(Y=1|x) = 0.6283 ≥ 0.60, model menerbitkan prediksi kelas 1.\n"
                    "2. Pada ambang konservatif τ = 0.65: Karena P_max(x) = 0.6283 < 0.65, model menghasilkan keputusan reject (STANDBY), sehingga "
                    "mengurangi prediksi pada sampel yang memiliki ketidakpastian tinggi."
                ), font_size=11)
            break

    # 6. SUBBAB 3.9: METRIK EVALUASI KINERJA MODEL (DA, COVERAGE, SELECTIVE ACCURACY) [GAMBAR 4]
    for i, p in enumerate(doc.paragraphs):
        if p.text.strip().startswith("3.9 Metrik Evaluasi Kinerja Model"):
            print(f"Ditemukan 3.9 pada paragraf {i}")
            # doc.paragraphs[i+1] pengantar metrik
            p_eval_intro = doc.paragraphs[i+1]
            p_eval_intro.text = (
                "Kinerja klasifikasi dan kalibrasi probabilitas model dievaluasi secara komprehensif pada data uji out-of-sample (7.450 lilin M15) "
                "menggunakan metrik diskriminatif, metrik evaluasi probabilitas, dan metrik prediksi selektif sebagai berikut:"
            )
            
            # Kita sisipkan paragraf rumus-rumus evaluasi lengkap setelah paragraf 3.9
            # Cari posisi setelah item 6
            break

    # Cari paragraf 3.10 untuk menyisipkan formula evaluasi sebelum 3.10
    for i, p in enumerate(doc.paragraphs):
        if p.text.strip().startswith("3.10 Rancangan Pengujian Sistem"):
            print(f"Ditemukan 3.10 pada paragraf {i}, menyisipkan rumus evaluasi sebelum 3.10")
            
            # Sisipkan Directional Accuracy, Coverage, dan Selective Accuracy
            p_da_title = p.insert_paragraph_before()
            format_p(p_da_title, "Tambahkan rumus Directional Accuracy:", font_size=12, italic=True)
            p_da = p.insert_paragraph_before()
            add_math_to_p(p_da, r"DA = \frac{\sum_{i=1}^N 1(\hat{y}_i = y_i)}{N} \times 100\%", eq_number="3.8")
            
            p_cov_title = p.insert_paragraph_before()
            format_p(p_cov_title, "Jika menggunakan selective prediction, definisikan coverage:", font_size=12, italic=True)
            p_cov = p.insert_paragraph_before()
            add_math_to_p(p_cov, r"Coverage(\tau) = \frac{N_{accepted}(\tau)}{N} \times 100\%", eq_number="3.9")
            
            p_sa_title = p.insert_paragraph_before()
            format_p(p_sa_title, "dan akurasi pada sampel yang diterima:", font_size=12, italic=True)
            p_sa = p.insert_paragraph_before()
            add_math_to_p(p_sa, r"SelectiveAccuracy(\tau) = \frac{\sum_{i \in A_\tau} 1(\hat{y}_i = y_i)}{|A_\tau|} \times 100\%", eq_number="3.10")
            
            p_ket_da = p.insert_paragraph_before()
            format_p(p_ket_da, (
                "Keterangan:\n"
                "• N: total jumlah sampel pada dataset pengujian out-of-sample\n"
                "• N_accepted(τ): jumlah sampel yang memperoleh keputusan prediksi (tidak di-reject) pada ambang keyakinan τ\n"
                "• A_τ: himpunan indeks sampel yang diterima pada ambang τ, yaitu A_τ = {i | P_max(x_i) ≥ τ}\n"
                "• |A_τ|: kardinalitas atau banyaknya elemen dalam himpunan A_τ (|A_τ| = N_accepted(τ))\n"
                "• 𝟙(·): fungsi indikator bernilai 1 jika kondisi di dalamnya benar dan bernilai 0 jika salah\n"
                "• ŷ_i: label prediksi arah harga yang diterbitkan model\n"
                "• y_i: label ground truth arah harga aktual pada sampel ke-i\n\n"
                "Selain metrik prediksi selektif di atas, evaluasi kinerja model juga mencakup:\n"
                "1. Logarithmic Loss (Log Loss): Penalti ketidakpastian probabilitas prediksi terhadap label ground truth:\n"
                "   LogLoss = - (1/N) ∑ [ y_i ln(p_i) + (1 - y_i) ln(1 - p_i) ]\n"
                "2. Brier Score: Rata-rata kuadrat deviasi antara estimasi probabilitas p_i dengan label biner y_i:\n"
                "   Brier = (1/N) ∑ ( p_i - y_i )²\n"
                "3. Macro F1-Score: Rata-rata harmonis tak terbobot dari F1-score masing-masing kelas guna mengantisipasi ketidakseimbangan kelas:\n"
                "   MacroF1 = ( F1_0 + F1_1 ) / 2, dengan F1_k = 2 × (Precision_k × Recall_k) / (Precision_k + Recall_k)\n"
                "4. Area Under the ROC Curve (ROC-AUC): Mengukur daya diskriminasi global model pada seluruh rentang ambang keputusan.\n"
                "5. Normalized Relative Feature Gain & Leave-One-Domain-Out Ablation: Mengukur persentase penurunan loss yang disumbangkan oleh "
                "kelompok fitur kanonikal dan menguji sensitivitas model ketika satu kelompok fitur dihilangkan."
            ), font_size=11)
            break

    # 7. BAB II: MENAMBAHKAN LANDASAN TEORI INDIKATOR TEKNIS (EMA, RSI, STOCHRSI, BOLLINGER BANDS, ATR, ADX)
    # [GAMBAR 2 & 3]
    for i, p in enumerate(doc.paragraphs):
        if p.text.strip().startswith("2.4 Teori Mikrostruktur Pasar"):
            print(f"Ditemukan 2.4 pada paragraf {i}, menyisipkan Subbab Indikator Teknis sebelum 2.4")
            
            p_sub_title = p.insert_paragraph_before()
            format_p(p_sub_title, "2.4 Landasan Teori Indikator Teknis dan Osilator Momentum Deret Waktu Finansial", font_size=13, bold=True, space_after=6)
            
            p_desc1 = p.insert_paragraph_before()
            format_p(p_desc1, (
                "Indikator teknis dan osilator momentum merupakan transformasi matematis terhadap deret harga historis (Open, High, Low, Close) "
                "yang dirancang untuk mengekstrak informasi mengenai kecepatan perubahan harga, tingkat volatilitas relatif, dan kejenuhan tren. "
                "Dalam arsitektur 65 fitur kanonikal penelitian ini, indikator teknis dihitung secara kausal menggunakan data yang telah tertutup "
                "pada waktu observasi t untuk menghindari lookahead bias. Landasan matematis indikator teknis utama dirumuskan sebagai berikut:"
            ), font_size=12)
            
            # 1. EMA
            p_ema_h = p.insert_paragraph_before()
            format_p(p_ema_h, "1. Exponential Moving Average (EMA)", font_size=12, bold=True)
            p_ema_p = p.insert_paragraph_before()
            format_p(p_ema_p, "Exponential Moving Average (EMA) memberikan bobot secara eksponensial lebih besar pada observasi harga penutupan terkini dibandingkan rata-rata bergerak sederhana (SMA). Formulasi rekursif EMA adalah:", font_size=11)
            p_ema1 = p.insert_paragraph_before()
            add_math_to_p(p_ema1, r"EMA_n(t) = \alpha C_t + (1 - \alpha)EMA_n(t-1)", eq_number="2.5")
            p_ema2 = p.insert_paragraph_before()
            add_math_to_p(p_ema2, r"\alpha = \frac{2}{n + 1}", eq_number="2.6")
            p_ema_k = p.insert_paragraph_before()
            format_p(p_ema_k, "Keterangan: n adalah periode EMA; C_t adalah harga penutupan pada waktu t; dan α adalah faktor penghalusan (smoothing factor). Nilai awal EMA diinisialisasi menggunakan rata-rata sederhana pada periode warm-up.", font_size=11)
            
            # 2. RSI [Gambar 3]
            p_rsi_h = p.insert_paragraph_before()
            format_p(p_rsi_h, "2. Relative Strength Index (RSI)", font_size=12, bold=True)
            p_rsi_p = p.insert_paragraph_before()
            format_p(p_rsi_p, "Relative Strength Index (RSI) mengukur momentum pergerakan harga dengan membandingkan besaran kenaikan dan penurunan harga penutupan dalam rentang skala terstandardisasi 0 hingga 100:", font_size=11)
            
            p_rs1 = p.insert_paragraph_before()
            add_math_to_p(p_rs1, r"RS_t = C_t - C_{t-1}")
            p_rs2 = p.insert_paragraph_before()
            add_math_to_p(p_rs2, r"Gain_t = \max(RS_t, 0)")
            p_rs3 = p.insert_paragraph_before()
            add_math_to_p(p_rs3, r"Loss_t = \max(-RS_t, 0)")
            p_rsi_eq = p.insert_paragraph_before()
            add_math_to_p(p_rsi_eq, r"RSI_n(t) = 100 - \frac{100}{1 + RS_n(t)}", eq_number="2.7")
            p_rs_ratio = p.insert_paragraph_before()
            add_math_to_p(p_rs_ratio, r"RS_n(t) = \frac{AverageGain_n(t)}{AverageLoss_n(t)}", eq_number="2.8")
            
            p_rsi_k = p.insert_paragraph_before()
            format_p(p_rsi_k, "Keterangan: AverageGain_n(t) dan AverageLoss_n(t) adalah rata-rata kenaikan dan penurunan harga selama n periode yang dihitung menggunakan metode perataan eksponensial Wilder untuk menjamin stabilitas deret.", font_size=11)
            
            # 3. Stochastic RSI
            p_stoch_h = p.insert_paragraph_before()
            format_p(p_stoch_h, "3. Stochastic RSI", font_size=12, bold=True)
            p_stoch_p = p.insert_paragraph_before()
            format_p(p_stoch_p, "Stochastic RSI menerapkan formula osilator stokastik pada nilai RSI untuk meningkatkan sensitivitas terhadap kejenuhan momentum lokal:", font_size=11)
            p_stoch1 = p.insert_paragraph_before()
            add_math_to_p(p_stoch1, r"StochRSI_t = \frac{RSI_t - \min(RSI_n)}{\max(RSI_n) - \min(RSI_n) + \varepsilon}", eq_number="2.9")
            p_stoch2 = p.insert_paragraph_before()
            add_math_to_p(p_stoch2, r"StochRSI_{K,t} = StochRSI_t \times 100", eq_number="2.10")
            p_stoch3 = p.insert_paragraph_before()
            add_math_to_p(p_stoch3, r"StochRSI_{D,t} = SMA_m(StochRSI_{K,t})", eq_number="2.11")
            p_stoch_k = p.insert_paragraph_before()
            format_p(p_stoch_k, "Keterangan: K adalah nilai Stochastic RSI sebelum penghalusan; D adalah garis sinyal berupa rata-rata bergerak dari nilai K; dan m adalah periode penghalusan (m = 3).", font_size=11)
            
            # 4. Bollinger Bands [Gambar 2]
            p_bb_h = p.insert_paragraph_before()
            format_p(p_bb_h, "4. Bollinger Bands", font_size=12, bold=True)
            p_bb_p = p.insert_paragraph_before()
            format_p(p_bb_p, "Bollinger Bands membentuk saluran volatilitas dinamis yang mengukur deviasi harga relatif terhadap nilai tengahnya:", font_size=11)
            p_bb1 = p.insert_paragraph_before()
            add_math_to_p(p_bb1, r"BB_{Middle, t} = SMA_n(C_t)", eq_number="2.12")
            p_bb2 = p.insert_paragraph_before()
            add_math_to_p(p_bb2, r"BB_{Upper, t} = SMA_n(C_t) + k\sigma_n(t)", eq_number="2.13")
            p_bb3 = p.insert_paragraph_before()
            add_math_to_p(p_bb3, r"BB_{Lower, t} = SMA_n(C_t) - k\sigma_n(t)", eq_number="2.14")
            
            p_bb_trans = p.insert_paragraph_before()
            format_p(p_bb_trans, "Dengan demikian, posisi harga relatif dan lebar saluran volatilitas dihitung sebagai:", font_size=11)
            p_bb4 = p.insert_paragraph_before()
            add_math_to_p(p_bb4, r"BB\_Pos_t = \frac{C_t - BB_{Lower, t}}{BB_{Upper, t} - BB_{Lower, t} + \varepsilon}", eq_number="2.15")
            p_bb5 = p.insert_paragraph_before()
            add_math_to_p(p_bb5, r"BB\_Bandwidth_t = \frac{BB_{Upper, t} - BB_{Lower, t}}{BB_{Middle, t} + \varepsilon}", eq_number="2.16")
            
            p_bb_k = p.insert_paragraph_before()
            format_p(p_bb_k, "Keterangan: n adalah periode perhitungan (n = 20); k adalah pengali simpangan baku (k = 2); σ_n(t) adalah simpangan baku harga penutupan pada jendela n; dan ε = 10⁻⁶ adalah konstanta stabilitas numerik.", font_size=11)
            
            # 5. ATR & ADX
            p_atr_h = p.insert_paragraph_before()
            format_p(p_atr_h, "5. Average True Range (ATR) dan Volatilitas Relatif", font_size=12, bold=True)
            p_atr1 = p.insert_paragraph_before()
            add_math_to_p(p_atr1, r"TR_t = \max(H_t - L_t, |H_t - C_{t-1}|, |L_t - C_{t-1}|)", eq_number="2.17")
            p_atr2 = p.insert_paragraph_before()
            add_math_to_p(p_atr2, r"ATR\_Pct_t = \frac{ATR_n(t)}{C_t}", eq_number="2.18")
            p_atr_k = p.insert_paragraph_before()
            format_p(p_atr_k, "Keterangan: TR_t adalah True Range; ATR_n(t) adalah Average True Range 14 periode; dan ATR_Pct_t adalah normalisasi volatilitas terhadap harga penutupan sehingga invarian terhadap skala nominal dolar.", font_size=11)

            # Sesuaikan nomor subbab berikutnya menjadi 2.5
            p.text = "2.5 Teori Mikrostruktur Pasar dan Smart Money Concepts (SMC) Kausal"
            break

    # Simpan kembali dokumen
    doc.save(target_docx)
    print(f"Pemutakhiran naskah skripsi berhasil disimpan ke: {target_docx}")
    print(f"Total akhir paragraf: {len(doc.paragraphs)}")

if __name__ == "__main__":
    main()

